"""An observed continuous-state mechanism with an analytic prefix gap.

At decision k the observed state follows

    X[k+1] = rho * X[k] + b * (A[k] - p) + eta[k+1],

where A[k] is randomized independently with probability p, X[1] is standard
normal, and eta has variance sigma_w**2. The distal utility is the final
state plus independent measurement noise of variance sigma_m**2. Centering A
at the fixed trial probability is part of the structural intercept: a policy
perturbation changes assignment probabilities, not this centering constant.

This is a mechanism benchmark, not an empirical calibration of a clinical
endpoint. The state, accumulated score and baseline state are all observed
before treatment. True continuation means are linear in the observed state
and current action, hence belong to the existing OLS feature span.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np

from simulation_study.section72_73_common import SimConfig


@dataclass(frozen=True)
class PersistentStateConfig:
    horizon: int = 40
    p: float = 0.5
    rho: float = 0.95
    b: float = 0.10
    sigma_w: float = 0.10
    sigma_m: float = 0.50

    def __post_init__(self) -> None:
        if not isinstance(self.horizon, (int, np.integer)) or self.horizon < 1:
            raise ValueError("horizon must be a positive integer")
        values = (self.p, self.rho, self.b, self.sigma_w, self.sigma_m)
        if not all(np.isfinite(value) for value in values):
            raise ValueError("design parameters must be finite")
        if not 0 < self.p < 1:
            raise ValueError("p must lie strictly between zero and one")
        if not 0 <= self.rho <= 1:
            raise ValueError("rho must lie between zero and one")
        if self.sigma_w < 0 or self.sigma_m < 0:
            raise ValueError("noise standard deviations must be nonnegative")


def as_sim_config(cfg: PersistentStateConfig) -> SimConfig:
    """Adapt the interface for existing regression estimators only.

    Use simulate(), terminal_weights() and exact_diagnostics() in this module,
    not the common binary-state generator, utility_weights or exact_recursions.
    The common estimator consumes only the horizon from this adapter.
    """
    return SimConfig(
        name="persistent_state_distal",
        horizon=cfg.horizon,
        burden_max=0,
        initial_state_prob=0.5,
        utility="terminal",
        utility_gamma=1.0,
    )


def terminal_weights(cfg: PersistentStateConfig) -> np.ndarray:
    weights = np.zeros(cfg.horizon, dtype=float)
    weights[-1] = 1.0
    return weights


def simulate(
    n: int, cfg: PersistentStateConfig, rng: np.random.Generator
) -> dict[str, np.ndarray]:
    """Generate the four-array format accepted by the learned estimators.

    The state columns are current X, the accumulated *predecision* centered
    assignment score, and baseline X[1]. Redundant columns at early times are
    intentional; the existing least-squares solver supports deficient rank.
    Outcomes before the final time are zero because the utility is distal.
    """
    if not isinstance(n, (int, np.integer)) or n < 1:
        raise ValueError("n must be a positive integer")
    states = np.empty((n, cfg.horizon, 3), dtype=float)
    actions = np.empty((n, cfg.horizon), dtype=int)
    probabilities = np.full((n, cfg.horizon), cfg.p, dtype=float)
    outcomes = np.zeros((n, cfg.horizon), dtype=float)
    baseline = rng.normal(size=n)
    current = baseline.copy()
    prefix_score = np.zeros(n, dtype=float)
    for k in range(cfg.horizon):
        states[:, k, 0] = current
        states[:, k, 1] = prefix_score
        states[:, k, 2] = baseline
        action = rng.binomial(1, cfg.p, size=n)
        actions[:, k] = action
        residual = action - cfg.p
        current = (
            cfg.rho * current
            + cfg.b * residual
            + rng.normal(scale=cfg.sigma_w, size=n)
        )
        prefix_score += residual
    outcomes[:, -1] = current + rng.normal(scale=cfg.sigma_m, size=n)
    return {
        "states": states,
        "actions": actions,
        "probs": probabilities,
        "outcomes": outcomes,
    }


def exact_diagnostics(cfg: PersistentStateConfig) -> dict[str, object]:
    """Return analytic target, efficiency bound and oracle prefix-gap terms.

    For k=1,...,T, d_k=rho**(T-k), v=p(1-p):
      theta = v*b*sum(d_k)
      V_K = v * [sigma_w**2 * sum(k*d_k**2) + T*sigma_m**2]
      C2 = v**2*b**2 * sum((k-1)*d_k**2).

    Future local derivatives are deterministic, so their history-composition
    contrast F is identically zero. The oracle prefix estimator attains V_K.
    These are variances of participant contributions, before division by n.
    """
    k = np.arange(1, cfg.horizon + 1)
    decay = cfg.rho ** (cfg.horizon - k)
    v = cfg.p * (1 - cfg.p)
    delta = cfg.b * decay
    theta_terms = v * delta
    innovation_terms = v * cfg.sigma_w**2 * k * decay**2
    measurement_terms = np.zeros(cfg.horizon, dtype=float)
    measurement_terms[-1] = v * cfg.horizon * cfg.sigma_m**2
    c2_terms = v**2 * (k - 1) * delta**2
    efficient = float(np.sum(innovation_terms + measurement_terms))
    c2 = float(np.sum(c2_terms))
    # X[1] is observed, so its variation contributes to Var(U) but not V_K.
    endpoint_variance = float(
        cfg.rho ** (2 * cfg.horizon)
        + (cfg.b**2 * v + cfg.sigma_w**2) * np.sum(decay**2)
        + cfg.sigma_m**2
    )
    by_time = [
        {
            "time": int(k[index]),
            "decay": float(decay[index]),
            "delta": float(delta[index]),
            "theta_contribution": float(theta_terms[index]),
            "innovation_variance": float(innovation_terms[index]),
            "measurement_variance": float(measurement_terms[index]),
            "efficient_variance": float(
                innovation_terms[index] + measurement_terms[index]
            ),
            "c2": float(c2_terms[index]),
            "cf": 0.0,
            "f2": 0.0,
        }
        for index in range(cfg.horizon)
    ]
    return {
        "theta": float(np.sum(theta_terms)),
        "efficient_variance": efficient,
        "oracle_tail_variance": efficient + c2,
        "oracle_prefix_variance": efficient,
        "c2": c2,
        "cf": 0.0,
        "f2": 0.0,
        "endpoint_variance": endpoint_variance,
        "by_time": by_time,
    }


def oracle_contributions(
    data: dict[str, np.ndarray], cfg: PersistentStateConfig
) -> dict[str, np.ndarray]:
    """Return oracle tail, prefix control and efficient participant scores.

    ``prefix`` is tail minus control. ``efficient`` is derived independently
    from observed transition residuals and includes theta, making its mean
    comparable to estimator contributions rather than centered at zero.
    No unobserved innovation arrays are required.
    """
    actions = np.asarray(data["actions"])
    states = np.asarray(data["states"])
    outcomes = np.asarray(data["outcomes"])
    probabilities = np.asarray(data["probs"])
    if actions.ndim != 2 or actions.shape[1] != cfg.horizon:
        raise ValueError("actions must have shape (n, cfg.horizon)")
    if states.shape != (*actions.shape, 3) or outcomes.shape != actions.shape:
        raise ValueError("states or outcomes have incompatible shapes")
    if probabilities.shape != actions.shape or not np.all(probabilities == cfg.p):
        raise ValueError("oracle requires the configured constant randomization law")
    e = actions - cfg.p
    score = np.cumsum(e, axis=1)
    decay = cfg.rho ** np.arange(cfg.horizon - 1, -1, -1)
    delta = cfg.b * decay
    conditional_mean = states[:, :, 0] * (cfg.rho * decay)
    q_observed = conditional_mean + delta * e
    utility = outcomes[:, -1]
    v = cfg.p * (1 - cfg.p)
    tail = np.sum(
        e * (utility[:, None] - q_observed) + v * delta,
        axis=1,
    )
    control = np.sum(
        score[:, :-1] * delta[1:] * e[:, 1:], axis=1
    )
    observed_innovations = (
        states[:, 1:, 0]
        - cfg.rho * states[:, :-1, 0]
        - cfg.b * e[:, :-1]
    )
    final_residual = (
        utility - cfg.rho * states[:, -1, 0] - cfg.b * e[:, -1]
    )
    efficient = (
        v * np.sum(delta)
        + np.sum(
            observed_innovations * decay[:-1] * score[:, :-1], axis=1
        )
        + final_residual * score[:, -1]
    )
    return {
        "tail": tail,
        "control": control,
        "prefix": tail - control,
        "efficient": efficient,
    }


def complete_grid() -> list[PersistentStateConfig]:
    """The prespecified 36-setting analytic grid, at T=40 and p=0.5."""
    return [
        PersistentStateConfig(
            horizon=40, p=0.5, b=b, rho=rho,
            sigma_w=sigma_w, sigma_m=sigma_m,
        )
        for b, rho, sigma_w, sigma_m in product(
            (0.10, 0.25, 0.50), (0.80, 0.95, 0.99),
            (0.10, 0.25), (0.50, 1.00),
        )
    ]
