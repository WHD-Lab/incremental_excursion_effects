"""Deterministic, aggregate-only local policy optimization.

The default feature order is dosage, grocery-versus-restaurant context, and prior
engagement. Additional prespecified features require explicit probability support.
Inputs are an estimated gradient vector, the covariance
of THAT ESTIMATOR (already divided by its effective sample size), and the local
randomized-design KL metric. This module reads no files and fits no models.

The optimizer first solves the pessimistic KL-ball problem exactly, up to
numerical tolerance. It then shrinks the whole coefficient vector, if needed,
to respect operational probability bounds for every feasible feature pattern.
This second step is conservative: it preserves the sign of the simultaneous
linearized lower bound but need not maximize it over the joint constrained set.
Probabilities are never clipped after optimization.

The confidence statement concerns the first-order value change only. It assumes
a valid joint gradient CLT and covariance estimator; this module cannot verify
those assumptions or establish finite policy-value improvement.
"""

from __future__ import annotations

import math

import numpy as np


FEATURE_ORDER = ("dosage", "context_reallocation", "prior_engagement")
ADAPTIVE_FEATURE_ORDER = (*FEATURE_ORDER, "current_policy")
DIMENSION = len(FEATURE_ORDER)
_RANK_RTOL = 1e-12
_OPTIMIZER_RTOL = 1e-13


def feasible_policy_features() -> np.ndarray:
    """All six patterns [1, context, prior], with context +/-1 and prior -1/0/+1."""
    return np.asarray(
        [[1.0, context, prior] for context in (-1.0, 1.0) for prior in (-1.0, 0.0, 1.0)],
        dtype=float,
    )


def _chi_square_cdf_3(value: float) -> float:
    if value <= 0:
        return 0.0
    half = 0.5 * value
    if half < 1.0:
        # A positive series avoids cancellation in erf(z)-2*z*exp(-z*z)/sqrt(pi).
        term = 1.0
        total = term
        for index in range(1, 200):
            term *= half / (1.5 + index)
            total += term
            if term <= total * 1e-16:
                break
        return float(
            math.exp(1.5 * math.log(half) - half - math.lgamma(2.5)) * total
        )
    root = math.sqrt(half)
    return float(math.erf(root) - 2.0 * root * math.exp(-half) / math.sqrt(math.pi))


def chi_square_quantile_3(probability: float) -> float:
    """Invert the chi-square CDF with three degrees of freedom without SciPy."""
    probability = float(probability)
    if not math.isfinite(probability) or not 0.0 < probability < 1.0:
        raise ValueError("probability must lie strictly between zero and one")
    lower, upper = 0.0, 3.0
    while _chi_square_cdf_3(upper) < probability:
        upper *= 2.0
    for _ in range(300):
        middle = 0.5 * (lower + upper)
        if _chi_square_cdf_3(middle) < probability:
            lower = middle
        else:
            upper = middle
        if upper - lower <= _OPTIMIZER_RTOL * max(upper, np.finfo(float).tiny):
            break
    return float(0.5 * (lower + upper))


def _chi_square_cdf(value: float, dimension: int) -> float:
    """Regularized gamma CDF, using a positive series or continued fraction."""
    if value <= 0:
        return 0.0
    shape, argument = 0.5 * dimension, 0.5 * value
    log_factor = shape * math.log(argument) - argument - math.lgamma(shape)
    if argument < shape + 1.0:
        term = total = 1.0 / shape
        for index in range(1, 10000):
            term *= argument / (shape + index)
            total += term
            if term <= total * 1e-16:
                return min(1.0, max(0.0, math.exp(log_factor) * total))
        raise ArithmeticError("chi-square series failed to converge")
    tiny = np.finfo(float).tiny / np.finfo(float).eps
    b = argument + 1.0 - shape
    c, d = 1.0 / tiny, 1.0 / b
    fraction = d
    for index in range(1, 10000):
        numerator = -index * (index - shape)
        b += 2.0
        d = numerator * d + b
        if abs(d) < tiny:
            d = math.copysign(tiny, d)
        c = b + numerator / c
        if abs(c) < tiny:
            c = math.copysign(tiny, c)
        d = 1.0 / d
        change = d * c
        fraction *= change
        if abs(change - 1.0) <= 1e-15:
            return min(1.0, max(0.0, 1.0 - math.exp(log_factor) * fraction))
    raise ArithmeticError("chi-square continued fraction failed to converge")


def chi_square_quantile(probability: float, dimension: int) -> float:
    """Chi-square quantile for the complete prespecified feature dimension."""
    probability = float(probability)
    if not math.isfinite(probability) or not 0 < probability < 1:
        raise ValueError("probability must lie strictly between zero and one")
    if isinstance(dimension, (bool, np.bool_)) or int(dimension) != dimension or dimension < 1:
        raise ValueError("dimension must be a positive integer")
    dimension = int(dimension)
    if dimension == 3:
        return chi_square_quantile_3(probability)
    lower, upper = 0.0, float(dimension)
    while _chi_square_cdf(upper, dimension) < probability:
        upper *= 2.0
    for _ in range(300):
        middle = 0.5 * (lower + upper)
        if _chi_square_cdf(middle, dimension) < probability:
            lower = middle
        else:
            upper = middle
        if upper - lower <= _OPTIMIZER_RTOL * max(upper, np.finfo(float).tiny):
            break
    return float(0.5 * (lower + upper))


def _symmetric_matrix(
    value: np.ndarray, name: str, dimension: int
) -> tuple[np.ndarray, int, bool]:
    matrix = np.asarray(value, dtype=float)
    if matrix.shape != (dimension, dimension):
        raise ValueError(f"{name} must have shape ({dimension}, {dimension})")
    if not np.all(np.isfinite(matrix)):
        raise ValueError(f"{name} must be finite")
    scale = float(np.max(np.abs(matrix)))
    if np.max(np.abs(matrix - matrix.T)) > 1e-10 * max(scale, np.finfo(float).tiny):
        raise ValueError(f"{name} must be symmetric")
    matrix = 0.5 * (matrix + matrix.T)
    eigenvalues = np.linalg.eigvalsh(matrix)
    tolerance = _RANK_RTOL * float(np.max(np.abs(eigenvalues)))
    rank = int(np.count_nonzero(eigenvalues > tolerance))
    positive_semidefinite = bool(np.all(eigenvalues >= -tolerance))
    return matrix, rank, positive_semidefinite


def _logit(probability: float) -> float:
    return math.log(probability) - math.log1p(-probability)


def _expit(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exponential = math.exp(value)
    return exponential / (1.0 + exponential)


def _unit_kl_direction(
    gradient: np.ndarray,
    covariance: np.ndarray,
    metric: np.ndarray,
    cutoff: float,
) -> tuple[np.ndarray, float, float]:
    """Return a metric-unit optimum, its LCB, and the relative KKT residual.

    With M=L L', x=L' eta, a=L^{-1} Gamma, and B=L^{-1} V L^{-T},
    the unit-ball objective is a'x-sqrt(cutoff)*sqrt(x'Bx).
    Its maximum equals the distance from a to {B^{1/2}z: ||z||<=sqrt(cutoff)}.
    For eigenvalues d_j of B and coordinates b_j of a, the projection uses
    y_j=d_j*b_j/(d_j+mu), where
        sum_j d_j*b_j^2/(d_j+mu)^2 = cutoff.
    The normalized residual a-y is the maximizing x. Full rank is required.
    """
    chol = np.linalg.cholesky(metric)
    inverse_chol = np.linalg.solve(chol, np.eye(gradient.size))
    whitened_gradient = inverse_chol @ gradient
    whitened_covariance = inverse_chol @ covariance @ inverse_chol.T
    whitened_covariance = 0.5 * (whitened_covariance + whitened_covariance.T)
    eigenvalues, eigenvectors = np.linalg.eigh(whitened_covariance)
    if not np.all(np.isfinite(eigenvalues)) or np.any(eigenvalues <= 0):
        raise ArithmeticError("the whitened covariance is not positive definite")
    coordinates = eigenvectors.T @ whitened_gradient
    wald_statistic = float(np.sum(coordinates**2 / eigenvalues))
    if wald_statistic <= cutoff * (1.0 + _OPTIMIZER_RTOL):
        return np.zeros(gradient.size), 0.0, 0.0

    def boundary_value(multiplier: float) -> float:
        return float(np.sum((coordinates / (eigenvalues + multiplier)) ** 2 * eigenvalues))

    upper = max(
        float(np.max(eigenvalues)),
        float(np.linalg.norm(coordinates)) * math.sqrt(float(np.max(eigenvalues)) / cutoff),
    )
    if not math.isfinite(upper):
        raise ArithmeticError("the projection bracket is not finite")
    while boundary_value(upper) > cutoff:
        upper *= 2.0
        if not math.isfinite(upper):
            raise ArithmeticError("the projection bracket is not finite")
    lower = 0.0
    for _ in range(300):
        middle = 0.5 * (lower + upper)
        if boundary_value(middle) > cutoff:
            lower = middle
        else:
            upper = middle
        if upper - lower <= _OPTIMIZER_RTOL * max(upper, np.finfo(float).tiny):
            break
    multiplier = 0.5 * (lower + upper)
    # This form avoids subtracting nearly equal projected coordinates.
    residual = coordinates * (multiplier / (eigenvalues + multiplier))
    distance = float(np.linalg.norm(residual))
    if distance == 0 or not math.isfinite(distance):
        raise ArithmeticError("the projection residual is numerically degenerate")
    direction = np.linalg.solve(chol.T, eigenvectors @ (residual / distance))
    metric_norm = float(direction @ metric @ direction)
    if not math.isfinite(metric_norm) or metric_norm <= 0:
        raise ArithmeticError("the metric norm is numerically degenerate")
    direction /= math.sqrt(metric_norm)
    kkt_residual = abs(boundary_value(multiplier) / cutoff - 1.0)
    return direction, distance, float(kkt_residual)


def adaptive_probability_extrema(
    eta: np.ndarray,
    probability_interval: tuple[float, float],
    *,
    reference_probability: float = 0.8,
    smoothing_width: float = 0.05,
) -> tuple[float, float]:
    """Exact probability extrema on a declared baseline-probability interval.

    Features are [1, context, prior, clip((p-reference)/width,-1,1)].
    Context ranges over +/-1 and prior over -1/0/+1. The range is a caller-
    declared domain, not a claim about possible future histories. Besides
    endpoints and clipping breakpoints, all stationary points of the updated
    logit are included. Checking only a probability grid can miss these points.
    """
    eta = np.asarray(eta, dtype=float)
    interval = np.asarray(probability_interval, dtype=float)
    if eta.shape != (4,) or not np.all(np.isfinite(eta)):
        raise ValueError("adaptive coefficients must be a finite length-four vector")
    if interval.shape != (2,) or not np.all(np.isfinite(interval)):
        raise ValueError("probability_interval must contain two finite probabilities")
    low, high = map(float, interval)
    if not 0 < low <= high < 1:
        raise ValueError("probability_interval must satisfy 0 < lower <= upper < 1")
    reference_probability, smoothing_width = float(reference_probability), float(smoothing_width)
    if not math.isfinite(reference_probability) or not 0 < reference_probability < 1:
        raise ValueError("reference_probability must lie strictly between zero and one")
    if not math.isfinite(smoothing_width) or smoothing_width <= 0:
        raise ValueError("smoothing_width must be finite and positive")
    critical = [low, high]
    left, right = reference_probability - smoothing_width, reference_probability + smoothing_width
    critical.extend(p for p in (left, reference_probability, right) if low < p < high)
    amplification = float(eta[3])
    if amplification < 0:
        product = -smoothing_width / amplification
        if product <= 0.25:
            root = math.sqrt(max(0.0, 1.0 - 4.0 * product))
            first = 2.0 * product / (1.0 + root)
            for probability in (first, 1.0 - first):
                if low < probability < high and left < probability < right:
                    critical.append(probability)
    logits = [
        _logit(p) + float(eta[0])
        + amplification * float(np.clip((p - reference_probability) / smoothing_width, -1, 1))
        for p in critical
    ]
    half_width = abs(float(eta[1])) + abs(float(eta[2]))
    return _expit(min(logits) - half_width), _expit(max(logits) + half_width)


def _probability_domain(
    dimension: int,
    baseline_probability: float,
    probability_bounds: tuple[float, float],
    support_patterns: np.ndarray | None,
    support_probabilities: np.ndarray | None,
    amplification_probability_range: tuple[float, float] | None,
    reference_probability: float,
    smoothing_width: float,
):
    """Return support, extrema evaluator, and a truthful scope description."""
    lower_probability, upper_probability = probability_bounds
    if (support_patterns is None) != (support_probabilities is None):
        raise ValueError("support_patterns and support_probabilities must be supplied together")
    interval = None
    if amplification_probability_range is not None:
        if dimension != 4:
            raise ValueError("amplification_probability_range requires four ordered policy features")
        interval = tuple(map(float, amplification_probability_range))
        # The public helper performs the full interval/feature-definition validation.
        adaptive_probability_extrema(
            np.zeros(4), interval,
            reference_probability=reference_probability, smoothing_width=smoothing_width,
        )
        if not lower_probability <= interval[0] <= interval[1] <= upper_probability:
            raise ValueError("baseline probability interval must lie within probability_bounds")
    if support_patterns is None:
        if interval is None:
            if dimension != 3:
                raise ValueError("nondefault features require explicit probability support")
            patterns = feasible_policy_features()
            probabilities = np.full(len(patterns), baseline_probability)
        else:
            patterns = np.empty((0, dimension))
            probabilities = np.empty(0)
    else:
        patterns = np.asarray(support_patterns, dtype=float)
        probabilities = np.asarray(support_probabilities, dtype=float)
        if patterns.ndim != 2 or patterns.shape[1] != dimension or not len(patterns):
            raise ValueError("support_patterns must be a nonempty matrix with one column per feature")
        if not np.all(np.isfinite(patterns)):
            raise ValueError("support_patterns must be finite")
        if probabilities.shape != (len(patterns),) or not np.all(np.isfinite(probabilities)):
            raise ValueError("support_probabilities must be a finite vector matching support_patterns")
        if np.any(probabilities < lower_probability) or np.any(probabilities > upper_probability):
            raise ValueError("all baseline support probabilities must lie within probability_bounds")
    logit_probabilities = np.asarray([_logit(float(p)) for p in probabilities])

    def extrema(eta: np.ndarray) -> tuple[float, float]:
        minima, maxima = [], []
        if len(patterns):
            logits = logit_probabilities + patterns @ eta
            minima.append(_expit(float(logits.min())))
            maxima.append(_expit(float(logits.max())))
        if interval is not None:
            low, high = adaptive_probability_extrema(
                eta, interval,
                reference_probability=reference_probability, smoothing_width=smoothing_width,
            )
            minima.append(low)
            maxima.append(high)
        return min(minima), max(maxima)

    if interval is not None:
        scope = "all six context/prior patterns over the declared baseline-probability interval"
    elif support_patterns is None:
        scope = "all six context/prior patterns at the fixed baseline probability"
    else:
        scope = "provided finite feature/probability support only"
    return patterns, probabilities, extrema, interval, scope


def _bounded_candidate(
    candidate: np.ndarray,
    gamma: np.ndarray,
    variance: np.ndarray,
    metric: np.ndarray,
    cutoff: float,
    probability_bounds: tuple[float, float],
    patterns: np.ndarray,
    probabilities: np.ndarray,
    extrema,
    interval: tuple[float, float] | None,
    covariance_available: bool,
) -> dict[str, object]:
    """Conservatively shrink the entire logit update, without clipping."""
    lower_probability, upper_probability = probability_bounds
    shrink = 1.0
    if len(patterns):
        shifts = patterns @ candidate
        logits = np.asarray([_logit(float(p)) for p in probabilities])
        upper_shifts = _logit(upper_probability) - logits
        lower_shifts = _logit(lower_probability) - logits
        positive, negative = shifts > 0, shifts < 0
        if np.any(positive):
            shrink = min(shrink, float(np.min(upper_shifts[positive] / shifts[positive])))
        if np.any(negative):
            shrink = min(shrink, float(np.min(lower_shifts[negative] / shifts[negative])))
    shrink = max(0.0, shrink)
    if interval is not None:
        low, high = extrema(shrink * candidate)
        if low < lower_probability or high > upper_probability:
            feasible, infeasible = 0.0, shrink
            for _ in range(80):
                middle = 0.5 * (feasible + infeasible)
                low, high = extrema(middle * candidate)
                if low >= lower_probability and high <= upper_probability:
                    feasible = middle
                else:
                    infeasible = middle
            shrink = feasible
    if 0 < shrink < 1:
        shrink = float(np.nextafter(shrink, 0.0))
    eta = shrink * candidate
    predicted_change = float(eta @ gamma)
    used_kl = float(0.5 * (eta @ metric @ eta))
    probability_min, probability_max = extrema(eta)
    standard_error, lower_bound = None, None
    if covariance_available:
        predicted_variance = float(eta @ variance @ eta)
        if not math.isfinite(predicted_variance) or predicted_variance < 0:
            raise ArithmeticError("candidate variance is numerically invalid")
        standard_error = math.sqrt(predicted_variance)
        lower_bound = predicted_change - math.sqrt(cutoff) * standard_error
    if not all(math.isfinite(x) for x in (predicted_change, used_kl, probability_min, probability_max)):
        raise ArithmeticError("candidate is not finite")
    if probability_min < lower_probability - 1e-12 or probability_max > upper_probability + 1e-12:
        raise ArithmeticError("candidate violates the supplied probability domain")
    return {
        "status": "available",
        "eta": [float(x) for x in eta],
        "probability_shrink": shrink,
        "probability_min": probability_min,
        "probability_max": probability_max,
        "linearized_improvement": predicted_change,
        "linearized_se": standard_error,
        "lcb_linear": lower_bound,
        "local_kl": used_kl,
    }


def optimize_policy(
    gradient: np.ndarray,
    covariance: np.ndarray,
    metric: np.ndarray,
    *,
    kl_budget: float,
    alpha: float = 0.05,
    probability_bounds: tuple[float, float] = (0.1, 0.9),
    baseline_probability: float = 0.8,
    allow_recommendation: bool = True,
    feature_order: tuple[str, ...] | list[str] | None = None,
    support_patterns: np.ndarray | None = None,
    support_probabilities: np.ndarray | None = None,
    amplification_probability_range: tuple[float, float] | None = None,
    reference_probability: float = 0.8,
    smoothing_width: float = 0.05,
) -> dict[str, object]:
    """Conservative feasible local update, with separate exploratory candidates.

    ``covariance`` is Var(gradient_estimator), already divided by sample size.
    The KL constraint is eta' metric eta <= 2*kl_budget. The Wald ellipsoid uses
    the full feature dimension. Singular covariance/metric matrices are never
    repaired or silently projected to a selected subspace.

    Outside the default three-feature fixed-probability policy, pass explicit
    finite support or the exact four-feature amplification probability interval.
    Probability feasibility is certified only over that declared domain, not
    over unknown future histories. The interval feature order must be dosage,
    context, prior engagement, logged-policy amplification.

    ``allow_recommendation=False`` suppresses any formal recommendation and
    returns eta=0, while retaining the plug-in and nominal pessimistic candidates
    for exploratory analyses. Their nominal lower bounds are not an inference
    guarantee when the caller declares inference unavailable.
    """
    gamma = np.asarray(gradient, dtype=float)
    if gamma.ndim != 1 or not gamma.size or not np.all(np.isfinite(gamma)):
        raise ValueError("gradient must be a nonempty finite vector")
    dimension = gamma.size
    variance, covariance_rank, covariance_psd = _symmetric_matrix(covariance, "covariance", dimension)
    design_metric, metric_rank, metric_psd = _symmetric_matrix(metric, "metric", dimension)
    kl_budget, alpha, baseline_probability = float(kl_budget), float(alpha), float(baseline_probability)
    if not math.isfinite(kl_budget) or kl_budget < 0:
        raise ValueError("kl_budget must be finite and nonnegative")
    if not math.isfinite(alpha) or not 0 < alpha < 1:
        raise ValueError("alpha must lie strictly between zero and one")
    limits = np.asarray(probability_bounds, dtype=float)
    if limits.shape != (2,) or not np.all(np.isfinite(limits)):
        raise ValueError("probability_bounds must contain two finite probabilities")
    lower_probability, upper_probability = map(float, limits)
    if not 0 < lower_probability < upper_probability < 1:
        raise ValueError("probability_bounds must satisfy 0 < lower < upper < 1")
    if not math.isfinite(baseline_probability) or not lower_probability <= baseline_probability <= upper_probability:
        raise ValueError("baseline_probability must lie within probability_bounds")
    if not isinstance(allow_recommendation, (bool, np.bool_)):
        raise ValueError("allow_recommendation must be boolean")
    names = tuple(feature_order) if feature_order is not None else (
        FEATURE_ORDER if dimension == 3 else ADAPTIVE_FEATURE_ORDER if dimension == 4
        else tuple(f"feature_{index}" for index in range(dimension))
    )
    if len(names) != dimension or len(set(names)) != dimension or not all(isinstance(name, str) and name for name in names):
        raise ValueError("feature_order must contain one distinct nonempty name per feature")
    if amplification_probability_range is not None and (
        names[:3] != FEATURE_ORDER or names[3:] not in (("current_policy",), ("policy_amplification",))
    ):
        raise ValueError("amplification interval requires dosage, context, prior, amplification feature order")
    if dimension == 3 and names != FEATURE_ORDER and support_patterns is None:
        raise ValueError("nondefault feature definitions require explicit probability support")
    patterns, probabilities, extrema, interval, probability_scope = _probability_domain(
        dimension, baseline_probability, (lower_probability, upper_probability),
        support_patterns, support_probabilities, amplification_probability_range,
        reference_probability, smoothing_width,
    )
    cutoff = chi_square_quantile(1.0 - alpha, dimension)
    zero_min, zero_max = extrema(np.zeros(dimension))
    unavailable = {"status": "not_available", "reason": "not_evaluated"}
    result: dict[str, object] = {
        "status": "not_evaluated", "recommended": False, "eta": [0.0] * dimension,
        "feature_order": list(names), "kl_budget": kl_budget, "alpha": alpha,
        "chi_square_cutoff": cutoff, "wald_dimension": dimension,
        "covariance_scale": "covariance of the gradient estimator; no further division by n",
        "covariance_rank": covariance_rank, "metric_rank": metric_rank,
        "baseline_probability": baseline_probability,
        "probability_bounds": [lower_probability, upper_probability],
        "probability_min": zero_min, "probability_max": zero_max, "probability_shrink": 0.0,
        "probability_support_scope": probability_scope,
        "amplification_probability_range": list(interval) if interval is not None else None,
        "linearized_improvement": 0.0, "linearized_se": 0.0,
        "lcb_linear": 0.0, "local_kl": 0.0,
        "kl_optimal_eta": [0.0] * dimension, "kl_optimal_lcb": 0.0,
        "projection_kkt_residual": None,
        "optimization": "KL-ball optimum followed by conservative probability-domain shrink",
        "guarantee": (
            "simultaneous asymptotic lower bound on first-order improvement only; conditional on caller assumptions"
            if allow_recommendation else "unavailable; candidates and their nominal bounds are descriptive only"
        ),
        "inference_available": bool(allow_recommendation),
        "candidate_evaluation_status": "not_evaluated",
        "plug_in_candidate": dict(unavailable), "pessimistic_candidate": dict(unavailable),
    }

    def stop(status: str) -> dict[str, object]:
        result["status"] = status if allow_recommendation else "insufficient_information"
        result["candidate_evaluation_status"] = (
            "available" if status == "insufficient_information"
            and result["pessimistic_candidate"]["status"] == "available" else status
        )
        for name in ("plug_in_candidate", "pessimistic_candidate"):
            if result[name]["status"] == "not_available":
                result[name]["reason"] = status
        return result

    if not metric_psd:
        return stop("invalid_metric")
    if metric_rank < dimension:
        return stop("rank_deficient_metric")
    covariance_available = covariance_psd and covariance_rank == dimension
    if kl_budget == 0:
        return stop("zero_kl_budget")
    radius = math.sqrt(kl_budget) * math.sqrt(2.0)
    try:
        natural = np.linalg.solve(design_metric, gamma)
        norm = float(gamma @ natural)
        plug_in = radius * natural / math.sqrt(norm) if norm > 0 else np.zeros(dimension)
        result["plug_in_candidate"] = _bounded_candidate(
            plug_in, gamma, variance, design_metric, cutoff,
            (lower_probability, upper_probability), patterns, probabilities, extrema,
            interval, covariance_available,
        )
    except (np.linalg.LinAlgError, ArithmeticError, FloatingPointError, OverflowError):
        return stop("numerical_failure")
    if not covariance_psd:
        return stop("invalid_covariance")
    if covariance_rank < dimension:
        return stop("rank_deficient_covariance")
    try:
        direction, unit_lcb, kkt_residual = _unit_kl_direction(gamma, variance, design_metric, cutoff)
        result["projection_kkt_residual"] = kkt_residual
        candidate = radius * direction
        if not np.all(np.isfinite(candidate)) or not math.isfinite(unit_lcb):
            raise ArithmeticError("candidate is not finite")
        result["kl_optimal_eta"] = [float(value) for value in candidate]
        result["kl_optimal_lcb"] = float(radius * unit_lcb)
        bounded = _bounded_candidate(
            candidate, gamma, variance, design_metric, cutoff,
            (lower_probability, upper_probability), patterns, probabilities, extrema,
            interval, True,
        )
        result["pessimistic_candidate"] = bounded
    except (np.linalg.LinAlgError, ArithmeticError, FloatingPointError, OverflowError):
        return stop("numerical_failure")
    if not allow_recommendation:
        return stop("insufficient_information")
    if bounded["local_kl"] > kl_budget * (1.0 + 1e-10):
        return stop("numerical_failure")
    if unit_lcb <= 0:
        return stop("no_positive_lower_bound")
    if bounded["probability_shrink"] == 0:
        return stop("probability_bounds_preclude_update")
    lower_bound = float(bounded["lcb_linear"])
    predicted_change = float(bounded["linearized_improvement"])
    penalty = math.sqrt(cutoff) * float(bounded["linearized_se"])
    if lower_bound <= _OPTIMIZER_RTOL * max(abs(predicted_change), penalty, np.finfo(float).tiny):
        return stop("no_positive_lower_bound")
    result.update(bounded)
    result.update(status="recommended", recommended=True, candidate_evaluation_status="available")
    return result
