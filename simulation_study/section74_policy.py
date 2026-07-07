"""Policy geometry and pessimistic updates for Section 7.4.

This module owns the in-process policy-improvement seam: chi-square cutoffs,
finite-dimensional policy features, log-odds tilts, trust-region updates, and
the deterministic pessimistic lower-confidence update. It intentionally does
not know about Monte Carlo records or manuscript artifact writing.
"""

from __future__ import annotations

import math

import numpy as np

if __package__:
    from .section72_73_common import SimConfig, clip_prob, expit, treatment_prob
else:
    from section72_73_common import SimConfig, clip_prob, expit, treatment_prob


def regularized_lower_gamma(shape: float, x: float) -> float:
    """Regularized lower incomplete gamma P(shape, x)."""
    if shape <= 0:
        raise ValueError("shape must be positive")
    if x < 0:
        raise ValueError("x must be nonnegative")
    if x == 0:
        return 0.0
    eps = 1e-14
    fpmin = 1e-300
    log_scale = -x + shape * math.log(x) - math.lgamma(shape)
    if x < shape + 1:
        term = 1.0 / shape
        total = term
        ap = shape
        for _ in range(10000):
            ap += 1.0
            term *= x / ap
            total += term
            if abs(term) <= abs(total) * eps:
                return float(total * math.exp(log_scale))
        raise RuntimeError("regularized gamma series did not converge")

    b = x + 1.0 - shape
    c = 1.0 / fpmin
    d = 1.0 / max(b, fpmin)
    h = d
    for i in range(1, 10000):
        an = -i * (i - shape)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) <= eps:
            return float(1.0 - math.exp(log_scale) * h)
    raise RuntimeError("regularized gamma continued fraction did not converge")


def chi_square_cdf(x: float, df: int) -> float:
    if df <= 0:
        raise ValueError("df must be positive")
    return regularized_lower_gamma(0.5 * df, 0.5 * x)


def chi_square_quantile(prob: float, df: int, tol: float = 1e-12) -> float:
    """Numerically invert the chi-square CDF without relying on SciPy."""
    if not 0 < prob < 1:
        raise ValueError("prob must lie in (0, 1)")
    if df <= 0:
        raise ValueError("df must be positive")
    lo = 0.0
    hi = float(max(df, 1))
    while chi_square_cdf(hi, df) < prob:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if chi_square_cdf(mid, df) < prob:
            lo = mid
        else:
            hi = mid
        if hi - lo <= tol * max(1.0, hi):
            break
    return float(0.5 * (lo + hi))


def policy_features(states: np.ndarray, time_idx: int, cfg: SimConfig) -> np.ndarray:
    s = states[:, 0].astype(float)
    lag_y = states[:, 1].astype(float)
    burden = states[:, 2].astype(float) / max(cfg.burden_max, 1)
    time_scaled = np.full(
        states.shape[0], (time_idx - 1) / max(cfg.horizon - 1, 1), dtype=float
    )
    return np.column_stack([np.ones(states.shape[0]), s, lag_y, burden, time_scaled])


def tilted_prob(
    time_idx: int, states: np.ndarray, cfg: SimConfig, eta: np.ndarray
) -> np.ndarray:
    p = treatment_prob(time_idx, states, cfg)
    logits = np.log(p / (1 - p)) + policy_features(states, time_idx, cfg) @ eta
    return clip_prob(expit(logits))


def regularize(mat: np.ndarray, ridge: float = 1e-8) -> np.ndarray:
    return 0.5 * (mat + mat.T) + ridge * np.eye(mat.shape[0])


def metric_norm(eta: np.ndarray, mat: np.ndarray) -> float:
    return float(eta @ mat @ eta)


def trust_region_update(gamma: np.ndarray, mat: np.ndarray, c_val: float) -> np.ndarray:
    mat_reg = regularize(mat)
    direction = np.linalg.solve(mat_reg, gamma)
    denom = metric_norm(direction, mat_reg)
    if denom <= 0 or not np.isfinite(denom):
        return np.zeros_like(gamma)
    return math.sqrt(c_val / denom) * direction


def lcb_linear(
    eta: np.ndarray,
    gamma_hat: np.ndarray,
    sigma_hat: np.ndarray,
    n: int,
    chi_sq: float,
) -> float:
    var = max(float(eta @ regularize(sigma_hat) @ eta), 0.0)
    return float(eta @ gamma_hat - math.sqrt(chi_sq * var / n))


def pessimistic_unit_direction(
    gamma_hat: np.ndarray,
    mat_hat: np.ndarray,
    sigma_hat: np.ndarray,
    n: int,
    chi_sq: float,
    optimizer_tol: float,
) -> tuple[np.ndarray, float]:
    """Solve the unit-radius pessimistic update deterministically.

    In whitened coordinates x = M^{1/2} eta, the unit-radius problem is
        max_{||x|| <= 1} a'x - rho * sqrt(x' B x).
    By a minimax identity, the optimal value is the Euclidean distance from
    the whitened gradient a to the ellipsoid {B^{1/2}z: ||z|| <= rho}. The
    projection onto that ellipsoid is found by solving one scalar KKT equation.
    """
    mat_reg = regularize(mat_hat)
    sigma_reg = regularize(sigma_hat)
    try:
        chol = np.linalg.cholesky(mat_reg)
    except np.linalg.LinAlgError:
        mat_reg = regularize(mat_hat, ridge=1e-6)
        chol = np.linalg.cholesky(mat_reg)

    whitened_gamma = np.linalg.solve(chol, gamma_hat)
    chol_inv = np.linalg.solve(chol, np.eye(gamma_hat.size))
    whitened_sigma = regularize(chol_inv @ sigma_reg @ chol_inv.T, ridge=0.0)
    eigvals, eigvecs = np.linalg.eigh(whitened_sigma)
    eigvals = np.maximum(eigvals, 0.0)
    b = eigvecs.T @ whitened_gamma
    rho = math.sqrt(chi_sq / n)

    if np.linalg.norm(b) <= optimizer_tol:
        return np.zeros_like(gamma_hat), 0.0

    eig_tol = optimizer_tol * max(1.0, float(np.max(eigvals)))
    positive = eigvals > eig_tol
    projected = np.zeros_like(b)

    if rho > 0 and np.any(positive):
        scaled_sq = float(np.sum((b[positive] ** 2) / eigvals[positive]))
        zero_residual = float(np.linalg.norm(b[~positive]))
        if zero_residual <= optimizer_tol and scaled_sq <= rho**2 + optimizer_tol:
            return np.zeros_like(gamma_hat), 0.0

        def boundary_gap(mu: float) -> float:
            denom = eigvals[positive] + mu
            return float(
                np.sum((b[positive] ** 2) * eigvals[positive] / (denom**2))
                - rho**2
            )

        lo = 0.0
        hi = max(1.0, float(np.max(eigvals[positive])))
        while boundary_gap(hi) > 0:
            hi *= 2.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if boundary_gap(mid) > 0:
                lo = mid
            else:
                hi = mid
            if hi - lo <= optimizer_tol * max(1.0, hi):
                break
        mu = 0.5 * (lo + hi)
        projected[positive] = b[positive] * eigvals[positive] / (
            eigvals[positive] + mu
        )

    residual = b - projected
    unit_value = float(np.linalg.norm(residual))
    if unit_value <= optimizer_tol:
        return np.zeros_like(gamma_hat), 0.0
    unit_x = eigvecs @ (residual / unit_value)
    unit_eta = np.linalg.solve(chol.T, unit_x)
    return unit_eta, unit_value


def pessimistic_update(
    gamma_hat: np.ndarray,
    mat_hat: np.ndarray,
    sigma_hat: np.ndarray,
    n: int,
    chi_sq: float,
    c_val: float,
    optimizer_tol: float,
) -> tuple[np.ndarray, float]:
    unit_eta, unit_lcb = pessimistic_unit_direction(
        gamma_hat,
        mat_hat,
        sigma_hat,
        n,
        chi_sq,
        optimizer_tol,
    )
    if unit_lcb <= optimizer_tol:
        return np.zeros_like(gamma_hat), 0.0
    eta = math.sqrt(c_val) * unit_eta
    lcb = lcb_linear(eta, gamma_hat, sigma_hat, n, chi_sq)
    if lcb <= optimizer_tol:
        return np.zeros_like(gamma_hat), 0.0
    return eta, float(lcb)
