"""Deterministic design diagnostics for the proposed tail/prefix/F study.

This module generates no data and runs no Monte Carlo. It computes oracle
variances in the unrestricted-history, known-randomization model from exact
polynomial moments. The linear state law is a deliberately stylized continuous
outcome mechanism; it is not calibrated to app engagement.

Indexing follows the paper: L_1 is observed initially, action k changes
L_{k+1}, and U=L_{T+1}+measurement error. Only L_1,...,L_T are observed before
the respective decisions; L_{T+1} is not an additional observed covariate.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from math import comb, isfinite

import numpy as np


METHODS = ("direct", "value_baseline", "tail", "prefix", "full")
TERMS = ("imbalance", "prefix", "future")


@dataclass(frozen=True)
class LadderConfig:
    horizon: int = 40
    start: int = 21
    p: float = 0.8
    b: float = 0.5
    kappa: float = -0.3
    rho: float = 0.98
    state_noise_sd: float = 0.10
    measurement_noise_sd: float = 1.0
    initial_state_sd: float = 1.0

    def __post_init__(self) -> None:
        if (not isinstance(self.horizon, int) or isinstance(self.horizon, bool)
                or self.horizon < 1):
            raise ValueError("horizon must be a positive integer")
        if (not isinstance(self.start, int) or isinstance(self.start, bool)
                or not 1 <= self.start <= self.horizon):
            raise ValueError("start must be an integer in [1, horizon]")
        values = (self.p, self.b, self.kappa, self.rho, self.state_noise_sd,
                  self.measurement_noise_sd, self.initial_state_sd)
        if not all(isfinite(x) for x in values):
            raise ValueError("all numerical parameters must be finite")
        if not 0 < self.p < 1:
            raise ValueError("p must be strictly between zero and one")
        if min(self.state_noise_sd, self.measurement_noise_sd,
               self.initial_state_sd) < 0:
            raise ValueError("noise standard deviations must be nonnegative")


def proposed_primary_configs(rho: float = 0.98) -> dict[str, LadderConfig]:
    """Three mechanism regimes, still a proposal rather than a run freeze.

    Labels describe the intended oracle contrast, not promised feasible gains.
    Their actual gap magnitudes are returned by exact_ladder_diagnostics.
    """
    base = LadderConfig(rho=rho)
    return {
        "small_gap": replace(base, b=0.1, kappa=0.0),
        "prefix_sufficient": replace(base, kappa=0.0),
        "future_correction": base,
    }


def proposed_sensitivity_configs(rho: float = 0.98) -> dict[str, LadderConfig]:
    base = LadderConfig(rho=rho)
    return {
        "balanced": replace(base, p=0.5),
        "cancellation": replace(base, kappa=0.3),
        "start_at_one": replace(base, start=1),
    }


def oracle_components(state, time: int, cfg: LadderConfig) -> dict[str, np.ndarray]:
    """True continuation contrast, design average, and future-gradient contrast.

    F_k includes effects through all tilted actions strictly after k, including
    k < start. It is zero at the terminal decision. This explicit terminal
    branch avoids the undefined rho**(-1) times zero when rho is zero.
    """
    if not 1 <= time <= cfg.horizon:
        raise ValueError("time must be in [1, horizon]")
    state = np.asarray(state, dtype=float)
    d = cfg.rho ** (cfg.horizon - time)
    contrast = cfg.b + cfg.kappa * state
    count = cfg.horizon - max(time, cfg.start - 1)
    future_factor = (cfg.p * (1 - cfg.p) * cfg.kappa
                     * cfg.rho ** (cfg.horizon - time - 1) * count
                     if count else 0.0)
    return {
        "delta": d * contrast,
        "design_average": d * cfg.rho * state,
        "future": future_factor * contrast,
    }


def _coefficients(time: int, cfg: LadderConfig) -> tuple[dict, dict]:
    """Coefficient arrays for polynomials in L (rows) and prior G (columns)."""
    d = cfg.rho ** (cfg.horizon - time)
    active = float(time >= cfg.start)
    value = np.zeros((2, 2))
    value[1, 0] = active * d * cfg.rho
    imbalance = np.zeros((2, 2))
    imbalance[:, 0] = active * (1 - 2 * cfg.p) * d * np.array([cfg.b, cfg.kappa])
    prefix = np.zeros((2, 2))
    prefix[:, 1] = d * np.array([cfg.b, cfg.kappa])
    future = np.zeros((2, 2))
    vals = oracle_components(np.array([0.0, 1.0]), time, cfg)["future"]
    future[:, 0] = [vals[0], vals[1] - vals[0]]
    controls = {
        "direct": np.zeros((2, 2)),
        "value_baseline": value,
        "tail": value + imbalance,
        "prefix": value + imbalance + prefix,
        "full": value + imbalance + prefix + future,
    }
    return controls, {"imbalance": imbalance, "prefix": prefix, "future": future}


def _inner_product(a: np.ndarray, b: np.ndarray, moments: np.ndarray) -> float:
    return float(sum(a[i, j] * b[k, l] * moments[i + k, j + l]
                     for i in range(2) for j in range(2)
                     for k in range(2) for l in range(2)))


def _advance_moments(moments: np.ndarray, active: bool, cfg: LadderConfig) -> np.ndarray:
    """Exact E[L^i G^j], 0<=i<=4, 0<=j<=2, after one decision.

    Expands L'=(rho+kappa*e)L+b*e+w and G'=G+active*e.
    Gaussian innovation moments needed here are 1, variance, and 3*variance^2.
    There is no stationarity approximation or quadrature error.
    """
    updated = np.zeros_like(moments)
    gaussian_even = (1.0, cfg.state_noise_sd**2, 3 * cfg.state_noise_sd**4)
    for action, probability in ((0, 1 - cfg.p), (1, cfg.p)):
        e = action - cfg.p
        a, shift = cfg.rho + cfg.kappa * e, cfg.b * e
        for i in range(5):
            for j in range(3):
                total = 0.0
                for noise_pairs in range(i // 2 + 1):
                    remaining = i - 2 * noise_pairs
                    noise_factor = comb(i, 2 * noise_pairs) * gaussian_even[noise_pairs]
                    for lpower in range(remaining + 1):
                        lfactor = (noise_factor * comb(remaining, lpower) * a**lpower
                                   * shift**(remaining - lpower))
                        for gpower in range(j + 1):
                            total += (lfactor * comb(j, gpower)
                                      * (float(active) * e)**(j - gpower)
                                      * moments[lpower, gpower])
                updated[i, j] += probability * total
    return updated


def exact_ladder_diagnostics(cfg: LadderConfig) -> dict:
    """Exact oracle variances and nonorthogonal L/C/F decomposition.

    For any predictable correction c, Var(R-sum c_k e_k) equals
    Var(R)+sum E[p(1-p){c_k^2-2 c_k b*_k}], where b*=Delta_k R.
    Equivalently its gap over V_K is sum E[p(1-p)(b*-c)^2].
    L, C and F need not be mutually orthogonal, so intermediate steps may
    increase variance. We report their full weighted Gram matrix.
    """
    moments = np.zeros((5, 3))
    moments[0, 0] = 1.0
    moments[2, 0] = cfg.initial_state_sd**2
    moments[4, 0] = 3 * cfg.initial_state_sd**4
    sigma2 = cfg.p * (1 - cfg.p)
    projection = 0.0
    gaps = {name: 0.0 for name in METHODS}
    gram = np.zeros((3, 3))
    by_time = []
    for time in range(1, cfg.horizon + 1):
        controls, terms = _coefficients(time, cfg)
        optimum = controls["full"]
        projection += sigma2 * _inner_product(optimum, optimum, moments)
        row = {"time": time, "state_second_moment": float(moments[2, 0]),
               "state_fourth_moment": float(moments[4, 0])}
        for name in METHODS:
            residual = optimum - controls[name]
            gap = sigma2 * _inner_product(residual, residual, moments)
            gaps[name] += gap
            row[f"{name}_gap"] = gap
        for i, first in enumerate(TERMS):
            for j, second in enumerate(TERMS):
                value = sigma2 * _inner_product(terms[first], terms[second], moments)
                gram[i, j] += value
                row[f"{first}_{second}"] = value
        by_time.append(row)
        moments = _advance_moments(moments, time >= cfg.start, cfg)
    theta = sigma2 * cfg.b * sum(cfg.rho ** (cfg.horizon - k)
                                for k in range(cfg.start, cfg.horizon + 1))
    direct_variance = (moments[2, 2] + cfg.measurement_noise_sd**2 * moments[0, 2]
                       - theta**2)
    bound = float(direct_variance - projection)
    tolerance = 1e-10 * max(1.0, abs(direct_variance), abs(projection))
    if bound < -tolerance:
        raise ArithmeticError("negative efficient variance: moment calculation failed")
    bound = max(0.0, bound)
    variances = {name: float(bound + gaps[name]) for name in METHODS}
    ratios = {name: value / bound if bound > 0 else None
              for name, value in variances.items()}
    c2, cf, f2 = float(gram[1, 1]), float(gram[1, 2]), float(gram[2, 2])
    raw_lambda = 1 + cf / c2 if c2 > 0 else 0.0
    clipped_lambda = float(np.clip(raw_lambda, 0, 1))
    calibrated_gap = lambda weight: ((1 - weight)**2 * c2
                                     + 2 * (1 - weight) * cf + f2)
    calibration = {
        "raw_lambda": raw_lambda, "clipped_lambda": clipped_lambda,
        "unconstrained_gap": max(0.0, calibrated_gap(raw_lambda)),
        "clipped_gap": max(0.0, calibrated_gap(clipped_lambda)),
        "scope": "Oracle scalar calibration of prefix only, not fitted calibration.",
    }
    factor = lambda power: sum(prob * (cfg.rho + cfg.kappa * (a - cfg.p))**power
                               for a, prob in ((0, 1 - cfg.p), (1, cfg.p)))
    return {
        "config": asdict(cfg), "theta": float(theta),
        "theta_moment_check": float(moments[1, 1]),
        "efficient_variance": bound, "variances": variances,
        "variance_ratios_to_bound": ratios,
        "gaps": {name: float(value) for name, value in gaps.items()},
        "term_order": list(TERMS), "term_gram": gram.tolist(),
        "prefix_calibration": calibration,
        "by_time": by_time,
        "pre_start_future_gap": sum(r["future_future"] for r in by_time
                                    if r["time"] < cfg.start),
        "second_moment_multiplier": float(factor(2)),
        "fourth_moment_multiplier": float(factor(4)),
        "terminal_state_second_moment": float(moments[2, 0]),
        "terminal_state_fourth_moment": float(moments[4, 0]),
        "scope": ("Exact finite-horizon oracle moments; unrestricted-history known-design "
                  "bound with observed predecision states. No feasible estimation or "
                  "Monte Carlo evidence. A multiplier >=1 does not invalidate the finite "
                  "horizon; it precludes the usual corresponding stationary-moment argument."),
    }
