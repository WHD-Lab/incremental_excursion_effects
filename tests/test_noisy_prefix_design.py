from dataclasses import replace

import numpy as np
import pytest

from simulation_study import persistent_state_design as persistent
from simulation_study.noisy_prefix_design import (
    NoisyStateConfig,
    as_sim_config,
    base_config,
    exact_diagnostics,
    filter_observed_history,
    oracle_contributions,
    simulate,
    terminal_weights,
    working_data,
)
from simulation_study.prefix_control import estimator_tail_prefix_crossfit
from simulation_study.section72_73_common import make_fold_ids


def test_zero_sensor_noise_recovers_existing_observed_state_scores_and_bound():
    cfg = NoisyStateConfig(horizon=7, p=0.8, sigma_obs=0)
    old = persistent.simulate(35, base_config(cfg), np.random.default_rng(18))
    new = simulate(35, cfg, np.random.default_rng(18), np.random.default_rng(71))
    for key in old:
        np.testing.assert_array_equal(new[key], old[key])
    old_scores = persistent.oracle_contributions(old, base_config(cfg))
    new_scores = oracle_contributions(new, cfg)
    for key in old_scores:
        np.testing.assert_allclose(new_scores[key], old_scores[key], atol=1e-14)
    old_exact = persistent.exact_diagnostics(base_config(cfg))
    new_exact = exact_diagnostics(cfg)
    for key in (
        "theta", "efficient_variance", "oracle_tail_variance",
        "oracle_prefix_variance", "c2", "cf", "f2", "endpoint_variance",
    ):
        assert new_exact[key] == pytest.approx(old_exact[key], abs=1e-14)


def test_sensor_noise_changes_only_observed_features_with_common_random_numbers():
    cfg = NoisyStateConfig(horizon=6, sigma_obs=0.3)
    latent = persistent.simulate(28, base_config(cfg), np.random.default_rng(51))
    low = simulate(28, cfg, np.random.default_rng(51), np.random.default_rng(72))
    high = simulate(
        28, replace(cfg, sigma_obs=0.6),
        np.random.default_rng(51), np.random.default_rng(72),
    )
    assert set(low) == {"states", "actions", "probs", "outcomes"}
    for key in ("actions", "probs", "outcomes"):
        np.testing.assert_array_equal(low[key], latent[key])
        np.testing.assert_array_equal(high[key], latent[key])
    np.testing.assert_allclose(
        high["states"][:, :, 0] - latent["states"][:, :, 0],
        2 * (low["states"][:, :, 0] - latent["states"][:, :, 0]),
        atol=1e-14,
    )
    np.testing.assert_array_equal(
        low["states"][:, :, 2],
        np.repeat(low["states"][:, :1, 0], cfg.horizon, axis=1),
    )
    assert np.any(low["states"][:, 0, 2] != latent["states"][:, 0, 2])
    e = low["actions"] - cfg.p
    expected_prefix = np.column_stack(
        (np.zeros(e.shape[0]), np.cumsum(e[:, :-1], axis=1))
    )
    np.testing.assert_array_equal(low["states"][:, :, 1], expected_prefix)
    np.testing.assert_array_equal(low["outcomes"][:, :-1], 0)
    np.testing.assert_array_equal(terminal_weights(cfg), [0, 0, 0, 0, 0, 1])


def test_default_sensor_rng_still_preserves_latent_draws_across_noise_scales():
    cfg = NoisyStateConfig(horizon=4, sigma_obs=0)
    zero = simulate(20, cfg, np.random.default_rng(8))
    noisy = simulate(20, replace(cfg, sigma_obs=0.6), np.random.default_rng(8))
    for key in ("actions", "probs", "outcomes"):
        np.testing.assert_array_equal(zero[key], noisy[key])


@pytest.mark.parametrize("learner", ["current_proxy", "omit_current"])
def test_working_features_copy_data_and_never_supply_oracle_beliefs(learner):
    cfg = NoisyStateConfig(horizon=5)
    data = simulate(20, cfg, np.random.default_rng(82))
    original = {key: value.copy() for key, value in data.items()}
    working = working_data(data, learner)
    assert set(working) == set(data)
    for key in data:
        assert not np.shares_memory(working[key], data[key])
    np.testing.assert_array_equal(working["states"][:, :, 1:], data["states"][:, :, 1:])
    if learner == "omit_current":
        np.testing.assert_array_equal(working["states"][:, :, 0], 0)
    else:
        np.testing.assert_array_equal(working["states"], data["states"])
        assert not np.allclose(
            working["states"][:, :, 0],
            filter_observed_history(data, cfg)["mean"],
        )
    for key in data:
        np.testing.assert_array_equal(data[key], original[key])


def test_filter_uses_only_past_actions_and_current_or_past_observations():
    cfg = NoisyStateConfig(horizon=7)
    data = simulate(25, cfg, np.random.default_rng(22))
    reference = filter_observed_history(data, cfg)["mean"]
    for stop in range(cfg.horizon):
        changed = {key: value.copy() for key, value in data.items()}
        changed["states"][:, stop + 1 :, 0] += 100
        changed["states"][:, :, 1:] = -37
        changed["actions"][:, stop:] = 1 - changed["actions"][:, stop:]
        changed["outcomes"][:] = 1000
        actual = filter_observed_history(changed, cfg)["mean"]
        np.testing.assert_array_equal(actual[:, : stop + 1], reference[:, : stop + 1])
    changed = {key: value.copy() for key, value in data.items()}
    changed["states"][:, 2, 0] += 1
    actual = filter_observed_history(changed, cfg)["mean"]
    np.testing.assert_array_equal(actual[:, :2], reference[:, :2])
    assert np.all(actual[:, 2] > reference[:, 2])


def test_observed_history_bound_accounts_for_unresolved_terminal_state():
    cfg = NoisyStateConfig(horizon=1, rho=0.8, sigma_obs=0.6)
    diagnostic = exact_diagnostics(cfg)
    posterior = cfg.sigma_obs**2 / (1 + cfg.sigma_obs**2)
    expected = cfg.p * (1 - cfg.p) * (
        cfg.rho**2 * posterior + cfg.sigma_w**2 + cfg.sigma_m**2
    )
    assert diagnostic["efficient_variance"] == pytest.approx(expected)
    assert diagnostic["c2"] == 0
    assert diagnostic["efficient_variance"] > persistent.exact_diagnostics(
        base_config(cfg)
    )["efficient_variance"]
    data = simulate(30, cfg, np.random.default_rng(9))
    scores = oracle_contributions(data, cfg)
    np.testing.assert_allclose(scores["tail"], scores["efficient"], atol=1e-14)


def test_noiseless_state_filter_handles_degenerate_transition_variance():
    cfg = NoisyStateConfig(horizon=4, sigma_obs=0, sigma_w=0, sigma_m=0)
    data = simulate(30, cfg, np.random.default_rng(10))
    beliefs = filter_observed_history(data, cfg)
    np.testing.assert_allclose(beliefs["mean"], data["states"][:, :, 0], atol=1e-14)
    np.testing.assert_array_equal(beliefs["variance"], 0)
    assert np.all(np.isfinite(beliefs["gain"]))
    diagnostic = exact_diagnostics(cfg)
    assert diagnostic["efficient_variance"] == 0
    np.testing.assert_allclose(
        oracle_contributions(data, cfg)["prefix"], diagnostic["theta"], atol=1e-14
    )


def test_time_decomposition_and_target_are_consistent_across_sensor_noise():
    cfg = NoisyStateConfig(horizon=9)
    baseline = exact_diagnostics(replace(cfg, sigma_obs=0))
    bounds = []
    for sigma in (0, 0.3, 0.6):
        diagnostic = exact_diagnostics(replace(cfg, sigma_obs=sigma))
        bounds.append(diagnostic["efficient_variance"])
        for key in ("theta", "c2", "cf", "f2", "endpoint_variance"):
            assert diagnostic[key] == baseline[key]
        for key in ("efficient_variance", "c2", "cf", "f2"):
            assert sum(row[key] for row in diagnostic["by_time"]) == pytest.approx(
                diagnostic[key]
            )
        assert diagnostic["oracle_prefix_variance"] == diagnostic["efficient_variance"]
        assert diagnostic["oracle_tail_variance"] == pytest.approx(
            diagnostic["efficient_variance"] + diagnostic["c2"]
        )
    assert bounds[0] < bounds[1] < bounds[2]


@pytest.mark.parametrize("learner", ["current_proxy", "omit_current"])
def test_nested_prefix_estimator_accepts_both_working_feature_sets(learner):
    cfg = NoisyStateConfig(horizon=4)
    rng = np.random.default_rng(23)
    data = simulate(60, cfg, rng)
    folds = make_fold_ids(60, 3, rng)
    result = estimator_tail_prefix_crossfit(
        working_data(data, learner), terminal_weights(cfg), as_sim_config(cfg), folds
    )
    for contribution in result["contributions"].values():
        assert np.all(np.isfinite(contribution))
    assert all(0 <= row["lambda"] <= 1 for row in result["fold_diagnostics"])


@pytest.mark.parametrize("sigma", [-0.1, float("nan"), float("inf")])
def test_invalid_sensor_noise_rejected(sigma):
    with pytest.raises(ValueError, match="sigma_obs"):
        NoisyStateConfig(sigma_obs=sigma)


def test_unknown_working_feature_variant_rejected():
    with pytest.raises(ValueError, match="learner"):
        working_data({}, "filtered_oracle")
