"""Deterministic, aggregate-only local policy optimization.

The feature order is dosage, grocery-versus-restaurant context, and prior
engagement. Inputs are an estimated three-dimensional gradient, the covariance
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


def _symmetric_matrix(value: np.ndarray, name: str) -> tuple[np.ndarray, int, bool]:
    matrix = np.asarray(value, dtype=float)
    if matrix.shape != (DIMENSION, DIMENSION):
        raise ValueError(f"{name} must have shape (3, 3)")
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
    inverse_chol = np.linalg.solve(chol, np.eye(DIMENSION))
    whitened_gradient = inverse_chol @ gradient
    whitened_covariance = inverse_chol @ covariance @ inverse_chol.T
    whitened_covariance = 0.5 * (whitened_covariance + whitened_covariance.T)
    eigenvalues, eigenvectors = np.linalg.eigh(whitened_covariance)
    if not np.all(np.isfinite(eigenvalues)) or np.any(eigenvalues <= 0):
        raise ArithmeticError("the whitened covariance is not positive definite")
    coordinates = eigenvectors.T @ whitened_gradient
    wald_statistic = float(np.sum(coordinates**2 / eigenvalues))
    if wald_statistic <= cutoff * (1.0 + _OPTIMIZER_RTOL):
        return np.zeros(DIMENSION), 0.0, 0.0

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
) -> dict[str, object]:
    """Produce a conservative feasible local update or an explicit abstention.

    ``covariance`` is Var(gradient_estimator), not its unscaled influence
    covariance. The KL constraint is eta' metric eta <= 2*kl_budget. A positive
    result uses the joint three-dimensional Wald ellipsoid, so the lower bound
    applies simultaneously to the data-selected coefficient vector.

    The caller must set ``allow_recommendation=False`` when scientific inference
    is unavailable, including the two-participant synthetic fixture. Zero,
    rank-deficient, indefinite, or numerically singular covariance/metric
    matrices are never repaired by ridge regularization or a pseudoinverse.
    """
    gamma = np.asarray(gradient, dtype=float)
    if gamma.shape != (DIMENSION,) or not np.all(np.isfinite(gamma)):
        raise ValueError("gradient must be a finite length-three vector")
    variance, covariance_rank, covariance_psd = _symmetric_matrix(covariance, "covariance")
    design_metric, metric_rank, metric_psd = _symmetric_matrix(metric, "metric")
    kl_budget, alpha, baseline_probability = (
        float(kl_budget), float(alpha), float(baseline_probability)
    )
    if not math.isfinite(kl_budget) or kl_budget < 0:
        raise ValueError("kl_budget must be finite and nonnegative")
    if not math.isfinite(alpha) or not 0 < alpha < 1:
        raise ValueError("alpha must lie strictly between zero and one")
    limits = np.asarray(probability_bounds, dtype=float)
    if limits.shape != (2,) or not np.all(np.isfinite(limits)):
        raise ValueError("probability_bounds must contain two finite probabilities")
    lower_probability, upper_probability = (float(limits[0]), float(limits[1]))
    if not 0 < lower_probability < upper_probability < 1:
        raise ValueError("probability_bounds must satisfy 0 < lower < upper < 1")
    if not math.isfinite(baseline_probability) or not (
        lower_probability <= baseline_probability <= upper_probability
    ):
        raise ValueError("baseline_probability must lie within probability_bounds")
    if not isinstance(allow_recommendation, (bool, np.bool_)):
        raise ValueError("allow_recommendation must be boolean")

    cutoff = chi_square_quantile_3(1.0 - alpha)
    result: dict[str, object] = {
        "status": "not_evaluated",
        "recommended": False,
        "eta": [0.0] * DIMENSION,
        "feature_order": list(FEATURE_ORDER),
        "kl_budget": kl_budget,
        "alpha": alpha,
        "chi_square_cutoff": cutoff,
        "covariance_scale": "covariance of the gradient estimator; no further division by n",
        "covariance_rank": covariance_rank,
        "metric_rank": metric_rank,
        "baseline_probability": baseline_probability,
        "probability_bounds": [lower_probability, upper_probability],
        "probability_min": baseline_probability,
        "probability_max": baseline_probability,
        "probability_shrink": 0.0,
        "linearized_improvement": 0.0,
        "linearized_se": 0.0,
        "lcb_linear": 0.0,
        "local_kl": 0.0,
        "kl_optimal_eta": [0.0] * DIMENSION,
        "kl_optimal_lcb": 0.0,
        "projection_kkt_residual": None,
        "optimization": "KL-ball optimum followed by conservative global-probability shrink",
        "guarantee": "simultaneous asymptotic lower bound on first-order improvement only",
    }
    if not allow_recommendation:
        result["status"] = "insufficient_information"
        return result
    if not covariance_psd:
        result["status"] = "invalid_covariance"
        return result
    if not metric_psd:
        result["status"] = "invalid_metric"
        return result
    if covariance_rank < DIMENSION:
        result["status"] = "rank_deficient_covariance"
        return result
    if metric_rank < DIMENSION:
        result["status"] = "rank_deficient_metric"
        return result
    if kl_budget == 0:
        result["status"] = "zero_kl_budget"
        return result

    try:
        direction, unit_lcb, kkt_residual = _unit_kl_direction(
            gamma, variance, design_metric, cutoff
        )
    except (np.linalg.LinAlgError, ArithmeticError, FloatingPointError):
        result["status"] = "numerical_failure"
        return result
    result["projection_kkt_residual"] = kkt_residual
    if unit_lcb <= 0:
        result["status"] = "no_positive_lower_bound"
        return result
    radius = math.sqrt(kl_budget) * math.sqrt(2.0)
    candidate = radius * direction
    optimal_lcb = radius * unit_lcb
    shifts = feasible_policy_features() @ candidate
    if not (
        np.all(np.isfinite(candidate))
        and np.all(np.isfinite(shifts))
        and math.isfinite(optimal_lcb)
    ):
        result["status"] = "numerical_failure"
        return result
    result["kl_optimal_eta"] = [float(value) for value in candidate]
    result["kl_optimal_lcb"] = float(optimal_lcb)
    lower_shift = _logit(lower_probability) - _logit(baseline_probability)
    upper_shift = _logit(upper_probability) - _logit(baseline_probability)
    shrink = 1.0
    if float(shifts.max()) > 0:
        shrink = min(shrink, upper_shift / float(shifts.max()))
    if float(shifts.min()) < 0:
        shrink = min(shrink, lower_shift / float(shifts.min()))
    shrink = max(0.0, float(shrink))
    if 0 < shrink < 1:
        shrink = float(np.nextafter(shrink, 0.0))
    if shrink == 0:
        result["status"] = "probability_bounds_preclude_update"
        return result
    eta = shrink * candidate
    predicted_change = float(eta @ gamma)
    predicted_variance = float(eta @ variance @ eta)
    used_kl = float(0.5 * (eta @ design_metric @ eta))
    if not all(math.isfinite(value) for value in (predicted_change, predicted_variance, used_kl)):
        result["status"] = "numerical_failure"
        return result
    if predicted_variance < 0:
        result["status"] = "numerical_failure"
        return result
    standard_error = math.sqrt(predicted_variance)
    penalty = math.sqrt(cutoff) * standard_error
    lower_bound = predicted_change - penalty
    if lower_bound <= _OPTIMIZER_RTOL * max(
        abs(predicted_change), penalty, np.finfo(float).tiny
    ):
        result["status"] = "no_positive_lower_bound"
        return result
    bounded_shifts = feasible_policy_features() @ eta
    probability_min = _expit(_logit(baseline_probability) + float(bounded_shifts.min()))
    probability_max = _expit(_logit(baseline_probability) + float(bounded_shifts.max()))
    if (
        used_kl > kl_budget * (1.0 + 1e-10)
        or probability_min < lower_probability - 1e-12
        or probability_max > upper_probability + 1e-12
    ):
        result["status"] = "numerical_failure"
        return result
    result.update(
        status="recommended",
        recommended=True,
        eta=[float(value) for value in eta],
        probability_shrink=shrink,
        probability_min=probability_min,
        probability_max=probability_max,
        linearized_improvement=predicted_change,
        linearized_se=standard_error,
        lcb_linear=lower_bound,
        local_kl=used_kl,
    )
    return result
