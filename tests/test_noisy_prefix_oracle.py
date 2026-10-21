"""Independent observed-history oracle checks using exact Gaussian moments."""

from itertools import product

import numpy as np
import pytest

from simulation_study.noisy_prefix_design import (
    NoisyStateConfig,
    exact_diagnostics,
    filter_observed_history,
    oracle_contributions,
)


def _moment_exact_observed_paths(cfg):
    """Match Gaussian score moments by enumerating actions and noise signs.

    Conditional on a treatment path, each oracle contribution is affine in
    the independent Gaussian baseline, process, observation, and endpoint
    noises. Replacing these by symmetric two-point variables preserves its
    first and second moments. The posterior used below is still the Gaussian
    posterior; it is not the conditional mean under the two-point law.
    """
    action_paths = list(product((0, 1), repeat=cfg.horizon))
    noise_paths = list(product((-1.0, 1.0), repeat=2 * cfg.horizon + 2))
    n = len(action_paths) * len(noise_paths)
    states = np.zeros((n, cfg.horizon, 3))
    actions = np.zeros((n, cfg.horizon), dtype=int)
    outcomes = np.zeros((n, cfg.horizon))
    masses = np.zeros(n)
    row = 0
    for path in action_paths:
        action_mass = np.prod(
            [cfg.p if action else 1 - cfg.p for action in path]
        )
        for noise in noise_paths:
            current = noise[0]
            baseline_observation = current + cfg.sigma_obs * noise[1 + cfg.horizon]
            prefix_score = 0.0
            for k, action in enumerate(path):
                observed = current + cfg.sigma_obs * noise[1 + cfg.horizon + k]
                states[row, k] = [observed, prefix_score, baseline_observation]
                actions[row, k] = action
                current = (
                    cfg.rho * current
                    + cfg.b * (action - cfg.p)
                    + cfg.sigma_w * noise[1 + k]
                )
                prefix_score += action - cfg.p
            outcomes[row, -1] = current + cfg.sigma_m * noise[-1]
            masses[row] = action_mass / len(noise_paths)
            row += 1
    return {
        "states": states,
        "actions": actions,
        "probs": np.full(actions.shape, cfg.p),
        "outcomes": outcomes,
    }, masses


def _posterior_by_joint_gaussian_conditioning(data, cfg):
    """Condition the full multivariate Gaussian law, without Kalman recursion."""
    horizon = cfg.horizon
    # Remove the known action drift. The remaining latent process is a
    # Gaussian linear combination of X_1 and the independent process noises.
    drift = np.zeros(data["actions"].shape)
    for k in range(1, horizon):
        drift[:, k] = (
            cfg.rho * drift[:, k - 1]
            + cfg.b * (data["actions"][:, k - 1] - cfg.p)
        )
    loading = np.zeros((horizon, horizon))
    for k in range(horizon):
        loading[k, 0] = cfg.rho**k
        for j in range(1, k + 1):
            loading[k, j] = cfg.rho ** (k - j)
    component_variance = np.r_[1.0, np.full(horizon - 1, cfg.sigma_w**2)]
    latent_covariance = (loading * component_variance) @ loading.T
    observation_covariance = (
        latent_covariance + cfg.sigma_obs**2 * np.eye(horizon)
    )
    centered_observations = data["states"][:, :, 0] - drift
    means = np.zeros_like(drift)
    variances = np.zeros(horizon)
    for k in range(horizon):
        covariance = latent_covariance[:k + 1, k]
        coefficient = np.linalg.solve(
            observation_covariance[:k + 1, :k + 1], covariance
        )
        means[:, k] = (
            drift[:, k] + centered_observations[:, :k + 1] @ coefficient
        )
        variances[k] = latent_covariance[k, k] - covariance @ coefficient
    return means, variances


@pytest.mark.parametrize("p", [0.5, 0.8])
@pytest.mark.parametrize("sigma_obs", [0.0, 0.3, 0.6])
def test_observed_history_oracle_matches_independent_exact_moments(p, sigma_obs):
    cfg = NoisyStateConfig(
        horizon=3, p=p, rho=0.7, b=0.35,
        sigma_w=0.2, sigma_m=0.4, sigma_obs=sigma_obs,
    )
    data, masses = _moment_exact_observed_paths(cfg)
    means, variances = _posterior_by_joint_gaussian_conditioning(data, cfg)
    filtered = filter_observed_history(data, cfg)
    np.testing.assert_allclose(filtered["mean"], means, atol=2e-14, rtol=0)
    np.testing.assert_allclose(filtered["variance"], variances, atol=2e-14, rtol=0)

    e = data["actions"] - cfg.p
    cumulative_score = np.cumsum(e, axis=1)
    prefix_score = cumulative_score - e
    decay = cfg.rho ** np.arange(cfg.horizon - 1, -1, -1)
    delta = cfg.b * decay
    value = means * (cfg.rho * decay)
    q_observed = value + delta * e
    utility = data["outcomes"][:, -1]
    v = cfg.p * (1 - cfg.p)
    theta = v * np.sum(delta)
    tail = np.sum(
        e * (utility[:, None] - q_observed) + v * delta, axis=1
    )
    control = np.sum(prefix_score * delta * e, axis=1)

    # Independently project the full raw score onto every known-assignment
    # tangent complement. Future derivative contrasts are zero here. The
    # observed baseline contributes no additional term because E[U*S|W_1]
    # equals the constant theta.
    action_contrast = value + (1 - 2 * cfg.p) * delta + prefix_score * delta
    efficient = (
        utility * cumulative_score[:, -1]
        - theta
        - np.sum(action_contrast * e, axis=1)
    )
    oracle = oracle_contributions(data, cfg)
    diagnostic = exact_diagnostics(cfg)
    np.testing.assert_allclose(oracle["tail"], tail, atol=2e-14, rtol=0)
    np.testing.assert_allclose(oracle["control"], control, atol=2e-14, rtol=0)
    np.testing.assert_allclose(oracle["prefix"], theta + efficient, atol=2e-14, rtol=0)
    np.testing.assert_allclose(oracle["efficient"], theta + efficient, atol=2e-14, rtol=0)
    assert masses.sum() == pytest.approx(1, abs=2e-14)
    assert diagnostic["theta"] == pytest.approx(theta, abs=2e-14)
    assert masses @ efficient == pytest.approx(0, abs=2e-14)
    assert masses @ control == pytest.approx(0, abs=2e-14)
    assert masses @ (efficient * control) == pytest.approx(0, abs=2e-14)
    assert diagnostic["efficient_variance"] == pytest.approx(
        masses @ efficient**2, abs=2e-14
    )
    assert diagnostic["c2"] == pytest.approx(masses @ control**2, abs=2e-14)
    assert diagnostic["oracle_tail_variance"] == pytest.approx(
        masses @ (tail - theta)**2, abs=2e-14
    )
    assert diagnostic["oracle_prefix_variance"] == pytest.approx(
        masses @ efficient**2, abs=2e-14
    )
    assert diagnostic["cf"] == diagnostic["f2"] == 0
