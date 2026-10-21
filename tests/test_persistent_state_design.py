from dataclasses import replace
from itertools import product

import numpy as np
import pytest

from simulation_study.persistent_state_design import (
    PersistentStateConfig,
    as_sim_config,
    complete_grid,
    exact_diagnostics,
    oracle_contributions,
    simulate,
    terminal_weights,
)
from simulation_study.prefix_control import estimator_tail_prefix_crossfit
from simulation_study.section72_73_common import make_fold_ids


def moment_exact_paths(cfg):
    """Enumerate treatment paths and noise signs matching Gaussian moments.

    The oracle contributions are linear in independent Gaussian innovations.
    Replacing each innovation by equiprobable +/- its SD therefore preserves
    every first and second moment tested here, without Monte Carlo error.
    """
    treatment_paths = list(product((0, 1), repeat=cfg.horizon))
    noise_signs = list(product((-1.0, 1.0), repeat=cfg.horizon + 2))
    n = len(treatment_paths) * len(noise_signs)
    states = np.zeros((n, cfg.horizon, 3))
    actions = np.zeros((n, cfg.horizon), dtype=int)
    outcomes = np.zeros((n, cfg.horizon))
    path_weights = np.zeros(n)
    row = 0
    for path in treatment_paths:
        treatment_mass = np.prod(
            [cfg.p if action else 1 - cfg.p for action in path]
        )
        for noise in noise_signs:
            x = baseline = noise[0]
            g = 0.0
            for k, action in enumerate(path):
                states[row, k] = [x, g, baseline]
                actions[row, k] = action
                x = (
                    cfg.rho * x + cfg.b * (action - cfg.p)
                    + cfg.sigma_w * noise[k + 1]
                )
                g += action - cfg.p
            outcomes[row, -1] = x + cfg.sigma_m * noise[-1]
            path_weights[row] = treatment_mass / len(noise_signs)
            row += 1
    return {
        "states": states,
        "actions": actions,
        "probs": np.full(actions.shape, cfg.p),
        "outcomes": outcomes,
    }, path_weights


@pytest.mark.parametrize("p", [0.5, 0.8])
def test_exact_projection_moments_match_independent_three_time_calculation(p):
    cfg = PersistentStateConfig(
        horizon=3, p=p, rho=0.7, b=0.35, sigma_w=0.2, sigma_m=0.4
    )
    data, weights = moment_exact_paths(cfg)
    scores = oracle_contributions(data, cfg)
    diagnostic = exact_diagnostics(cfg)
    v = p * (1 - p)
    theta = v * cfg.b * (cfg.rho**2 + cfg.rho + 1)
    bound = v * (
        cfg.sigma_w**2 * (cfg.rho**4 + 2 * cfg.rho**2 + 3)
        + 3 * cfg.sigma_m**2
    )
    gap = v**2 * cfg.b**2 * (cfg.rho**2 + 2)
    assert weights.sum() == pytest.approx(1)
    assert diagnostic["theta"] == pytest.approx(theta)
    assert diagnostic["efficient_variance"] == pytest.approx(bound)
    assert diagnostic["c2"] == pytest.approx(gap)
    for key in ("tail", "prefix", "efficient"):
        assert weights @ scores[key] == pytest.approx(theta, abs=1e-14)
    assert weights @ scores["control"] == pytest.approx(0, abs=1e-14)
    assert weights @ (scores["prefix"] - theta) ** 2 == pytest.approx(bound)
    assert weights @ (scores["tail"] - theta) ** 2 == pytest.approx(bound + gap)
    assert weights @ scores["control"] ** 2 == pytest.approx(gap)
    assert weights @ (
        scores["control"] * (scores["prefix"] - theta)
    ) == pytest.approx(0, abs=1e-14)
    np.testing.assert_allclose(scores["prefix"], scores["efficient"], atol=1e-14)
    endpoint = data["outcomes"][:, -1]
    assert weights @ endpoint**2 == pytest.approx(diagnostic["endpoint_variance"])


def test_noiseless_prefix_is_constant_despite_baseline_and_assignment_variation():
    cfg = PersistentStateConfig(
        horizon=6, p=0.8, rho=0.95, b=0.5, sigma_w=0, sigma_m=0
    )
    data = simulate(80, cfg, np.random.default_rng(451))
    scores = oracle_contributions(data, cfg)
    diagnostic = exact_diagnostics(cfg)
    assert diagnostic["efficient_variance"] == 0
    assert diagnostic["oracle_tail_variance"] > 0
    assert np.var(data["states"][:, 0, 0]) > 0
    np.testing.assert_allclose(scores["prefix"], diagnostic["theta"], atol=1e-13)
    np.testing.assert_allclose(scores["efficient"], diagnostic["theta"], atol=1e-13)


def test_generated_features_are_observed_before_current_assignment():
    cfg = PersistentStateConfig(horizon=8, p=0.8)
    data = simulate(30, cfg, np.random.default_rng(19))
    e = data["actions"] - cfg.p
    prefix = np.zeros_like(e)
    prefix[:, 1:] = np.cumsum(e[:, :-1], axis=1)
    np.testing.assert_array_equal(data["states"][:, :, 1], prefix)
    np.testing.assert_array_equal(
        data["states"][:, :, 2],
        np.repeat(data["states"][:, :1, 0], cfg.horizon, axis=1),
    )
    np.testing.assert_array_equal(data["outcomes"][:, :-1], 0)
    np.testing.assert_array_equal(terminal_weights(cfg), [0, 0, 0, 0, 0, 0, 0, 1])


def test_common_regressions_accept_continuous_and_redundant_state_features():
    cfg = PersistentStateConfig(horizon=5, b=0.25)
    rng = np.random.default_rng(23)
    data = simulate(60, cfg, rng)
    folds = make_fold_ids(60, 3, rng)
    result = estimator_tail_prefix_crossfit(
        data, terminal_weights(cfg), as_sim_config(cfg), folds
    )
    for contributions in result["contributions"].values():
        assert np.all(np.isfinite(contributions))
    assert all(0 <= row["lambda"] <= 1 for row in result["fold_diagnostics"])


def test_grid_is_complete_and_time_decomposition_sums_to_total():
    grid = complete_grid()
    assert len(grid) == len(set(grid)) == 36
    assert {(cfg.horizon, cfg.p) for cfg in grid} == {(40, 0.5)}
    assert {cfg.b for cfg in grid} == {0.1, 0.25, 0.5}
    assert {cfg.rho for cfg in grid} == {0.8, 0.95, 0.99}
    assert {cfg.sigma_w for cfg in grid} == {0.1, 0.25}
    assert {cfg.sigma_m for cfg in grid} == {0.5, 1.0}
    for cfg in grid:
        diagnostic = exact_diagnostics(cfg)
        assert diagnostic["cf"] == diagnostic["f2"] == 0
        assert diagnostic["oracle_prefix_variance"] == diagnostic["efficient_variance"]
        assert diagnostic["oracle_tail_variance"] == pytest.approx(
            diagnostic["efficient_variance"] + diagnostic["c2"]
        )
        for key in ("efficient_variance", "c2", "cf", "f2"):
            assert sum(row[key] for row in diagnostic["by_time"]) == pytest.approx(
                diagnostic[key]
            )


def test_single_decision_has_no_prefix_gap_and_zero_effect_has_no_control():
    one = PersistentStateConfig(horizon=1)
    diagnostic = exact_diagnostics(one)
    assert diagnostic["c2"] == 0
    assert diagnostic["efficient_variance"] == pytest.approx(
        one.p * (1 - one.p) * (one.sigma_w**2 + one.sigma_m**2)
    )
    data = simulate(20, one, np.random.default_rng(11))
    scores = oracle_contributions(data, one)
    np.testing.assert_array_equal(scores["control"], 0)
    np.testing.assert_allclose(scores["tail"], scores["efficient"], atol=1e-14)
    zero = replace(one, horizon=5, b=0)
    scores = oracle_contributions(simulate(20, zero, np.random.default_rng(12)), zero)
    assert exact_diagnostics(zero)["theta"] == 0
    np.testing.assert_array_equal(scores["control"], 0)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"horizon": 0}, {"p": 1.0}, {"rho": 1.1},
        {"sigma_w": -0.1}, {"sigma_m": -0.1}, {"b": float("nan")},
    ],
)
def test_invalid_design_parameters_rejected(kwargs):
    with pytest.raises(ValueError):
        PersistentStateConfig(**kwargs)
