"""Noisy observations of the persistent-state distal-outcome mechanism.

The latent transition and terminal outcome are those in
``persistent_state_design``. At decision k only W[k] = X[k] + nu[k] is
observed, with independent Gaussian sensor noise, including at baseline.
Learned regressions receive W[k], the predecision assignment-score prefix,
and W[1]. With sensor noise these features need not span the true
continuation mean: the latter generally depends on the complete observed
history. The ``omit_current`` learner also removes W[k] from its features.

The simulator returns no latent states or filtered beliefs. Known-parameter
Kalman calculations below are used only for oracle scores and the efficiency
bound for the complete *observed* history. They are not learned inputs.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from simulation_study import persistent_state_design as persistent
from simulation_study.section72_73_common import SimConfig


@dataclass(frozen=True)
class NoisyStateConfig(persistent.PersistentStateConfig):
    b: float = 0.25
    sigma_obs: float = 0.30

    def __post_init__(self) -> None:
        super().__post_init__()
        if not np.isfinite(self.sigma_obs) or self.sigma_obs < 0:
            raise ValueError("sigma_obs must be finite and nonnegative")


def base_config(cfg: NoisyStateConfig) -> persistent.PersistentStateConfig:
    """Return the latent mechanism's configuration without sensor noise."""
    return persistent.PersistentStateConfig(
        horizon=cfg.horizon,
        p=cfg.p,
        rho=cfg.rho,
        b=cfg.b,
        sigma_w=cfg.sigma_w,
        sigma_m=cfg.sigma_m,
    )


def as_sim_config(cfg: NoisyStateConfig) -> SimConfig:
    """Adapt only the estimator interface, not the common binary generator."""
    return persistent.as_sim_config(base_config(cfg))


def terminal_weights(cfg: NoisyStateConfig) -> np.ndarray:
    return persistent.terminal_weights(base_config(cfg))


def simulate(
    n: int,
    cfg: NoisyStateConfig,
    rng: np.random.Generator,
    observation_rng: np.random.Generator | None = None,
) -> dict[str, np.ndarray]:
    """Return observed data, with optional separate sensor-noise randomness.

    The latent mechanism is generated before sensor noise is drawn. Resetting
    the latent RNG across sensor-noise settings therefore preserves actions,
    process innovations and terminal outcomes. Resetting a separate sensor
    RNG additionally couples the standardized observation noises across
    settings. Draws are consumed even when sigma_obs is zero.

    State columns are current W, the predecision centered-assignment sum, and
    baseline W[1]. The final latent state is never exposed; the terminal
    outcome combines it with independent terminal variation.
    """
    data = persistent.simulate(n, base_config(cfg), rng)
    sensor_rng = rng if observation_rng is None else observation_rng
    noise = sensor_rng.normal(size=(n, cfg.horizon))
    observed = data["states"][:, :, 0] + cfg.sigma_obs * noise
    states = data["states"].copy()
    states[:, :, 0] = observed
    states[:, :, 2] = observed[:, :1]
    data["states"] = states
    return data


def working_data(
    data: dict[str, np.ndarray], learner: str
) -> dict[str, np.ndarray]:
    """Copy observed data into one prespecified working feature set.

    ``current_proxy`` retains (W[k], G[k-1], W[1]).
    ``omit_current`` uses (0, G[k-1], W[1]); baseline remains available.
    Neither variant supplies the full-history Kalman posterior to fitting.
    Always use the original data, not this restricted copy, for oracle scores.
    """
    if learner not in {"current_proxy", "omit_current"}:
        raise ValueError("learner must be current_proxy or omit_current")
    required = ("states", "actions", "probs", "outcomes")
    copied = {key: np.array(data[key], copy=True) for key in required}
    if copied["states"].ndim != 3 or copied["states"].shape[-1] != 3:
        raise ValueError("states must have shape (n, horizon, 3)")
    if learner == "omit_current":
        copied["states"][:, :, 0] = 0
    return copied


def _filter_moments(cfg: NoisyStateConfig) -> dict[str, np.ndarray]:
    """Deterministic Kalman covariance recursion, indexed by observation."""
    prior = np.empty(cfg.horizon, dtype=float)
    posterior = np.empty(cfg.horizon, dtype=float)
    innovation = np.empty(cfg.horizon, dtype=float)
    gain = np.empty(cfg.horizon, dtype=float)
    observation_variance = cfg.sigma_obs**2
    prior[0] = 1.0
    for k in range(cfg.horizon):
        if k:
            prior[k] = cfg.rho**2 * posterior[k - 1] + cfg.sigma_w**2
        innovation[k] = prior[k] + observation_variance
        # An exact observation reveals X even in a degenerate transition.
        # This branch also avoids 0/0 when both noise sources vanish.
        if observation_variance == 0:
            gain[k] = 1.0
            posterior[k] = 0.0
        else:
            gain[k] = prior[k] / innovation[k]
            posterior[k] = prior[k] * observation_variance / innovation[k]
    return {
        "prior_variance": prior,
        "variance": posterior,
        "innovation_variance": innovation,
        "gain": gain,
    }


def _filter_inputs(
    data: dict[str, np.ndarray], cfg: NoisyStateConfig
) -> tuple[np.ndarray, np.ndarray]:
    actions = np.asarray(data["actions"])
    states = np.asarray(data["states"])
    probabilities = np.asarray(data["probs"])
    if actions.ndim != 2 or actions.shape[1] != cfg.horizon:
        raise ValueError("actions must have shape (n, cfg.horizon)")
    if states.shape != (*actions.shape, 3):
        raise ValueError("states must have shape (n, cfg.horizon, 3)")
    if probabilities.shape != actions.shape or not np.all(probabilities == cfg.p):
        raise ValueError("oracle requires the configured constant randomization law")
    if not np.all((actions == 0) | (actions == 1)):
        raise ValueError("actions must be binary")
    if not np.all(np.isfinite(states[:, :, 0])):
        raise ValueError("observations must be finite")
    return states[:, :, 0], actions - cfg.p


def filter_observed_history(
    data: dict[str, np.ndarray], cfg: NoisyStateConfig
) -> dict[str, np.ndarray]:
    """Filter X[k] using W[1:k] and A[1:k-1], with known true parameters.

    ``mean`` has shape (n,T). Covariance arrays have shape (T,); ``variance``
    is the posterior variance, and ``innovation_variance`` is the variance
    of W[k] given the past before observing W[k]. Outcomes and current or
    future actions never enter the posterior mean at decision k.
    """
    observed, e = _filter_inputs(data, cfg)
    moments = _filter_moments(cfg)
    means = np.empty(observed.shape, dtype=float)
    means[:, 0] = moments["gain"][0] * observed[:, 0]
    for k in range(1, cfg.horizon):
        prediction = cfg.rho * means[:, k - 1] + cfg.b * e[:, k - 1]
        means[:, k] = prediction + moments["gain"][k] * (
            observed[:, k] - prediction
        )
    return {"mean": means, **moments}


def exact_diagnostics(cfg: NoisyStateConfig) -> dict[str, object]:
    """Return the target and complete-observed-history oracle variances.

    Write P[k]=Var(X[k]|H[k]), R[k+1]=rho**2*P[k]+sigma_w**2,
    d[k]=rho**(T-k), and v=p(1-p). The known-randomization efficiency bound is

      v * {sum_{k<T} k*d[k]**2*(R[k+1]-P[k+1])
           + T*(rho**2*P[T]+sigma_w**2+sigma_m**2)}.

    The target v*b*sum(d[k]) and prefix gap
    C2=v**2*b**2*sum((k-1)*d[k]**2) are unchanged by sensor noise.
    Future local derivatives are deterministic, so F=0. These are variances
    of individual contributions before division by sample size.
    """
    diagnostic = persistent.exact_diagnostics(base_config(cfg))
    moments = _filter_moments(cfg)
    k = np.arange(1, cfg.horizon + 1)
    decay = cfg.rho ** (cfg.horizon - k)
    v = cfg.p * (1 - cfg.p)
    observed_terms = np.zeros(cfg.horizon, dtype=float)
    observed_terms[:-1] = (
        v * k[:-1] * decay[:-1] ** 2
        * (moments["prior_variance"][1:] - moments["variance"][1:])
    )
    # The final state has no separate sensor reading. Its conditional
    # uncertainty and terminal measurement variation are seen through U.
    terminal_state_terms = np.zeros(cfg.horizon, dtype=float)
    terminal_state_terms[-1] = v * cfg.horizon * (
        cfg.rho**2 * moments["variance"][-1] + cfg.sigma_w**2
    )
    measurement_terms = np.zeros(cfg.horizon, dtype=float)
    measurement_terms[-1] = v * cfg.horizon * cfg.sigma_m**2
    efficient_terms = observed_terms + terminal_state_terms + measurement_terms
    efficient = float(np.sum(efficient_terms))
    diagnostic["efficient_variance"] = efficient
    diagnostic["oracle_prefix_variance"] = efficient
    diagnostic["oracle_tail_variance"] = efficient + diagnostic["c2"]
    diagnostic["sigma_obs"] = cfg.sigma_obs
    for index, row in enumerate(diagnostic["by_time"]):
        row.update(
            {
                "posterior_variance": float(moments["variance"][index]),
                "observation_innovation_variance": float(
                    moments["innovation_variance"][index]
                ),
                "kalman_gain": float(moments["gain"][index]),
                "observed_history_variance": float(observed_terms[index]),
                "terminal_state_variance": float(terminal_state_terms[index]),
                "innovation_variance": float(
                    observed_terms[index] + terminal_state_terms[index]
                ),
                "measurement_variance": float(measurement_terms[index]),
                "efficient_variance": float(efficient_terms[index]),
            }
        )
    return diagnostic


def oracle_contributions(
    data: dict[str, np.ndarray], cfg: NoisyStateConfig
) -> dict[str, np.ndarray]:
    """Return oracle tail, prefix control and efficient contribution arrays.

    Supply the original observed data even when fitting ``omit_current``.
    Conditional means are obtained from the complete observed history.
    ``efficient`` includes theta, so it is directly comparable to estimator
    contributions; its centered version is the efficient influence function.
    """
    beliefs = filter_observed_history(data, cfg)["mean"]
    actions = np.asarray(data["actions"])
    outcomes = np.asarray(data["outcomes"])
    if outcomes.shape != actions.shape or not np.all(np.isfinite(outcomes)):
        raise ValueError("outcomes must be finite with shape (n, cfg.horizon)")
    e = actions - cfg.p
    score = np.cumsum(e, axis=1)
    decay = cfg.rho ** np.arange(cfg.horizon - 1, -1, -1)
    delta = cfg.b * decay
    q_observed = cfg.rho * decay * beliefs + delta * e
    utility = outcomes[:, -1]
    v = cfg.p * (1 - cfg.p)
    tail = np.sum(e * (utility[:, None] - q_observed) + v * delta, axis=1)
    control = np.sum(score[:, :-1] * delta[1:] * e[:, 1:], axis=1)
    belief_innovations = (
        beliefs[:, 1:] - cfg.rho * beliefs[:, :-1] - cfg.b * e[:, :-1]
    )
    final_residual = utility - cfg.rho * beliefs[:, -1] - cfg.b * e[:, -1]
    efficient = (
        v * np.sum(delta)
        + np.sum(belief_innovations * decay[:-1] * score[:, :-1], axis=1)
        + final_residual * score[:, -1]
    )
    return {
        "tail": tail,
        "control": control,
        "prefix": tail - control,
        "efficient": efficient,
    }
