"""Fixed-array and exhaustive checks; no stochastic data generation."""
from itertools import product

import numpy as np
import pytest

from simulation_study.efficiency_ladder_estimation import (
    TwoPassFit, crossfit_two_pass, evaluate_two_pass, fit_derivative_pass, fit_two_pass,
)
from simulation_study.efficiency_ladder_design import LadderConfig, oracle_components


@pytest.fixture
def fixed_data():
    actions = np.tile(np.array(list(product((0, 1), repeat=3)), dtype=float), (2, 1))
    baseline = np.linspace(-1.2, 1.4, len(actions))
    states = np.column_stack((baseline, .9 * baseline + .2 * (actions[:, 0] - .8),
                              .7 * baseline + .1 * actions[:, 0] + .3 * actions[:, 1]))
    utility = (1 + .5 * baseline + .8 * actions[:, 2] - .3 * baseline * actions[:, 2]
               + .13 * (np.arange(len(actions)) % 3) + .2 * states[:, 1])
    return states, actions, utility, np.arange(len(actions)) % 4


def fixed_fit(p=.8, start=2):
    q = np.array([[.3, .2, .4, .1], [-.1, .4, .6, -.2], [.5, -.3, .8, .3]])
    derivative = np.array([[.2, .4, .1, -.05], [.3, -.1, -.2, .08], [0, 0, 0, 0]])
    return TwoPassFit(p, start, "full", q, derivative, (4, 4, 4),
                      (False, False, False), (False, False, True))


def test_score_algebra_and_exclusive_prefix(fixed_data):
    states, actions, utility, _ = fixed_data
    fitted = fixed_fit()
    result = evaluate_two_pass(states, actions, utility, fitted)
    predictions, scores, controls = (result[k] for k in ("predictions", "contributions", "controls"))
    e = actions - fitted.p
    qobs = np.where(actions == 1, predictions["q1"], predictions["q0"])
    full_utility_augmentation = np.sum(
        (e * (utility[:, None] - qobs) + fitted.p * (1 - fitted.p) * predictions["delta"])[:, 1:],
        axis=1,
    )
    np.testing.assert_allclose(scores["tail"], full_utility_augmentation)
    expected_prefix = np.column_stack((np.zeros(len(states)), np.zeros(len(states)), e[:, 1]))
    np.testing.assert_allclose(result["prefix_score"], expected_prefix)
    np.testing.assert_allclose(scores["tail"] - scores["prefix"],
                               np.sum(expected_prefix * predictions["delta"] * e, axis=1))
    np.testing.assert_allclose(scores["prefix"] - scores["full"],
                               np.sum(predictions["future"] * e, axis=1))
    np.testing.assert_allclose(scores["prefix"] - scores["full_post"],
                               np.sum(predictions["future"][:, 1:] * e[:, 1:], axis=1))
    np.testing.assert_allclose(scores["full_post"] - scores["full"], controls["pre_start_future"])
    np.testing.assert_allclose(controls["future"],
                               controls["pre_start_future"] + controls["post_start_future"])
    assert np.any(controls["pre_start_future"] != 0)
    np.testing.assert_allclose(controls["pre_start_future"], predictions["future"][:, 0] * e[:, 0])


def test_arbitrary_fixed_controls_have_exact_zero_design_mean():
    actions = np.array(list(product((0, 1), repeat=3)), dtype=float)
    states = np.column_stack((np.ones(8), .5 + actions[:, 0],
                              .3 + actions[:, 0] - .2 * actions[:, 1]))
    utility = 1 + actions[:, 0] * actions[:, 2] + .2 * actions[:, 1]
    fitted = fixed_fit()
    probability = np.prod(np.where(actions == 1, fitted.p, 1 - fitted.p), axis=1)
    result = evaluate_two_pass(states, actions, utility, fitted)
    target = probability @ result["contributions"]["direct"]
    for control in result["controls"].values():
        np.testing.assert_allclose(probability @ control, 0, atol=1e-14)
    for contribution in result["contributions"].values():
        np.testing.assert_allclose(probability @ contribution, target, atol=1e-14)


def test_full_two_pass_recovers_exact_affine_continuations_on_complete_grid():
    # Exhaustive deterministic factorial, not sampled data. With no innovations
    # both backward regression responses lie exactly in the full feature space.
    cfg = LadderConfig(horizon=3, start=2, p=.5, rho=.8, b=.4, kappa=-.2,
                       state_noise_sd=0, measurement_noise_sd=0)
    factorial = np.array(list(product((-1, 1), (0, 1), (0, 1), (0, 1))), dtype=float)
    actions = factorial[:, 1:]
    states = np.zeros(actions.shape)
    current = factorial[:, 0].copy()
    for k in range(cfg.horizon):
        states[:, k] = current
        current = cfg.rho * current + (cfg.b + cfg.kappa * current) * (actions[:, k] - cfg.p)
    fitted = fit_two_pass(states, actions, current, p=cfg.p, start=cfg.start)
    predictions = evaluate_two_pass(states, actions, current, fitted)["predictions"]
    for k in range(cfg.horizon):
        exact = oracle_components(states[:, k], k + 1, cfg)
        for name in ("delta", "design_average", "future"):
            np.testing.assert_allclose(predictions[name][:, k], exact[name], atol=2e-14)


@pytest.mark.parametrize("derivative_model", ["full", "restricted"])
def test_outer_validation_outcomes_do_not_change_their_own_fits(fixed_data, derivative_model):
    states, actions, utility, folds = fixed_data
    original = crossfit_two_pass(states, actions, utility, folds, p=.8, start=2,
                                 derivative_model=derivative_model)
    changed_utility = utility.copy()
    changed_utility[folds == 0] += 50
    changed = crossfit_two_pass(states, actions, changed_utility, folds, p=.8, start=2,
                                derivative_model=derivative_model)
    original_fit, changed_fit = original["fold_fits"][0], changed["fold_fits"][0]
    np.testing.assert_array_equal(original_fit.q_coefficients, changed_fit.q_coefficients)
    np.testing.assert_array_equal(original_fit.derivative_coefficients, changed_fit.derivative_coefficients)
    for key in original["predictions"]:
        np.testing.assert_array_equal(original["predictions"][key][folds == 0],
                                      changed["predictions"][key][folds == 0])
    change = 50 * (actions[folds == 0, 1:] - .8).sum(axis=1)
    for name in original["contributions"]:
        np.testing.assert_allclose(changed["contributions"][name][folds == 0]
                                   - original["contributions"][name][folds == 0], change)


def test_restricting_both_passes_forces_zero_F_in_this_design(fixed_data):
    states, actions, utility, folds = fixed_data
    result = crossfit_two_pass(states, actions, utility, folds, p=.8, start=2, model="restricted")
    for fitted in result["fold_fits"].values():
        np.testing.assert_array_equal(fitted.derivative_coefficients[:, 1:], 0)
        assert all(fitted.constant_derivative_responses)
    np.testing.assert_array_equal(result["controls"]["future"], 0)
    np.testing.assert_array_equal(result["contributions"]["prefix"], result["contributions"]["full"])


def test_derivative_only_restriction_reuses_Q_and_retains_nonzero_F(fixed_data):
    states, actions, utility, _ = fixed_data
    # Fixed interaction added to the supplied array: the original additive
    # fixture has a constant F contrast even with the full derivative basis.
    states = states.copy()
    states[:, 2] += .2 * states[:, 1] * actions[:, 1]
    original = fit_two_pass(states, actions, utility, p=.8, start=2)
    restricted = fit_derivative_pass(states, actions, original, derivative_model="restricted")
    direct = fit_two_pass(states, actions, utility, p=.8, start=2,
                          model="full", derivative_model="restricted")
    assert restricted.q_coefficients is original.q_coefficients
    assert restricted.design_ranks == original.design_ranks
    assert restricted.constant_q_responses == original.constant_q_responses
    assert restricted.q_fit_seconds == original.q_fit_seconds
    assert restricted.model == "full"
    assert restricted.derivative_model == "restricted"
    assert restricted.derivative_coefficients.shape == (states.shape[1], 3)
    np.testing.assert_array_equal(direct.q_coefficients, original.q_coefficients)
    np.testing.assert_array_equal(direct.derivative_coefficients, restricted.derivative_coefficients)
    original_scores = evaluate_two_pass(states, actions, utility, original)
    restricted_scores = evaluate_two_pass(states, actions, utility, restricted)
    for name in ("q0", "q1", "delta", "design_average"):
        np.testing.assert_array_equal(original_scores["predictions"][name],
                                      restricted_scores["predictions"][name])
    for name in ("direct", "value_baseline", "tail", "prefix"):
        np.testing.assert_array_equal(original_scores["contributions"][name],
                                      restricted_scores["contributions"][name])
    # Restricting only the F basis removes state-varying action contrasts, not
    # the F correction itself. This differs from restricting both passes.
    future = restricted_scores["predictions"]["future"]
    assert np.any(np.abs(future) > 1e-8)
    np.testing.assert_array_equal(future, np.broadcast_to(future[0], future.shape))
    assert np.any(np.abs(restricted_scores["controls"]["pre_start_future"]) > 1e-8)
    assert np.any(np.abs(restricted_scores["controls"]["post_start_future"]) > 1e-8)
    assert not np.allclose(future, original_scores["predictions"]["future"])


def test_derivative_only_crossfit_changes_only_F(fixed_data):
    states, actions, utility, folds = fixed_data
    full = crossfit_two_pass(states, actions, utility, folds, p=.8, start=2)
    restricted = crossfit_two_pass(states, actions, utility, folds, p=.8, start=2,
                                   derivative_model="restricted")
    for name in ("direct", "value_baseline", "tail", "prefix"):
        np.testing.assert_array_equal(full["contributions"][name], restricted["contributions"][name])
    for label, fitted in restricted["fold_fits"].items():
        train, valid = folds != label, folds == label
        reused = fit_derivative_pass(states[train], actions[train], full["fold_fits"][label],
                                     derivative_model="restricted")
        expected = evaluate_two_pass(states[valid], actions[valid], utility[valid], reused)
        np.testing.assert_array_equal(fitted.q_coefficients, full["fold_fits"][label].q_coefficients)
        np.testing.assert_array_equal(fitted.derivative_coefficients, reused.derivative_coefficients)
        for name in ("full", "full_post"):
            np.testing.assert_array_equal(restricted["contributions"][name][valid],
                                          expected["contributions"][name])


def test_stage_diagnostics_keep_Q_and_derivative_cost_separate(fixed_data, monkeypatch):
    # A fixed clock verifies attribution and aggregation without asserting wall
    # times or using timings as statistical evidence.
    ticks = iter(range(1000))
    monkeypatch.setattr("simulation_study.efficiency_ladder_estimation.perf_counter",
                        lambda: next(ticks))
    states, actions, utility, folds = fixed_data
    result = crossfit_two_pass(states, actions, utility, folds, p=.8, start=2,
                               derivative_model="restricted")
    assert result["metadata"]["q_model"] == "full"
    assert result["metadata"]["derivative_model"] == "restricted"
    for row in result["fold_diagnostics"]:
        fitted = result["fold_fits"][row["fold"]]
        assert row["q_feature_count"] == row["feature_count"] == 4
        assert row["derivative_feature_count"] == 3
        assert row["q_minimum_design_rank"] == row["minimum_design_rank"] == min(fitted.design_ranks)
        assert row["derivative_minimum_design_rank"] == min(fitted.derivative_design_ranks)
        assert row["q_rank_deficient_times"] == sum(rank < 4 for rank in fitted.design_ranks)
        assert row["derivative_rank_deficient_times"] == sum(rank < 3 for rank in fitted.derivative_design_ranks)
        for name in result["timings"]:
            assert row[name] == 1
    for elapsed in result["timings"].values():
        assert elapsed == len(np.unique(folds))


def test_common_fold_fits_and_contributions_match_manual_splits(fixed_data):
    states, actions, utility, folds = fixed_data
    result = crossfit_two_pass(states, actions, utility, folds, p=.8, start=2)
    for label in np.unique(folds):
        train, valid = folds != label, folds == label
        fitted = fit_two_pass(states[train], actions[train], utility[train], p=.8, start=2)
        expected = evaluate_two_pass(states[valid], actions[valid], utility[valid], fitted)
        for name in result["contributions"]:
            np.testing.assert_array_equal(result["contributions"][name][valid], expected["contributions"][name])
    for name, values in result["contributions"].items():
        assert result["estimates"][name] == pytest.approx(values.mean())
        assert result["standard_errors"][name] == pytest.approx(values.std(ddof=1) / np.sqrt(len(values)))


def test_observed_proxy_is_the_only_state_used(fixed_data):
    states, actions, utility, folds = fixed_data
    # Deterministic measurement distortion of the supplied fixture, not a new
    # measurement-error simulation. There is no latent input available to core.
    observed_proxy = states + .2 * np.cos(np.arange(states.size).reshape(states.shape))
    result = crossfit_two_pass(observed_proxy, actions, utility, folds, p=.8, start=2)
    valid = folds == 0
    manual = fit_two_pass(observed_proxy[~valid], actions[~valid], utility[~valid], p=.8, start=2)
    np.testing.assert_array_equal(result["fold_fits"][0].q_coefficients, manual.q_coefficients)
    np.testing.assert_array_equal(result["fold_fits"][0].derivative_coefficients, manual.derivative_coefficients)


def test_balance_and_terminal_start_have_correct_zero_components(fixed_data):
    states, actions, utility, folds = fixed_data
    balanced = crossfit_two_pass(states, actions, utility, folds, p=.5, start=2)
    np.testing.assert_array_equal(balanced["controls"]["imbalance"], 0)
    terminal = crossfit_two_pass(states, actions, utility, folds, p=.8, start=3)
    np.testing.assert_array_equal(terminal["controls"]["prefix"], 0)
    np.testing.assert_array_equal(terminal["predictions"]["future"][:, -1], 0)
    np.testing.assert_array_equal(terminal["controls"]["post_start_future"], 0)
    np.testing.assert_array_equal(terminal["contributions"]["full_post"], terminal["contributions"]["prefix"])
    initial = crossfit_two_pass(states, actions, utility, folds, p=.8, start=1)
    np.testing.assert_array_equal(initial["controls"]["pre_start_future"], 0)
    np.testing.assert_array_equal(initial["contributions"]["full_post"], initial["contributions"]["full"])


@pytest.mark.parametrize("change", ["nonfinite", "nonbinary", "bad_utility", "single_fold", "float_folds", "bad_p", "bad_start", "bad_model", "bad_derivative_model"])
def test_invalid_inputs_rejected(fixed_data, change):
    states, actions, utility, folds = (x.copy() for x in fixed_data)
    settings = {"p": .8, "start": 2, "model": "full"}
    if change == "nonfinite": states[0, 0] = np.nan
    elif change == "nonbinary": actions[0, 0] = .3
    elif change == "bad_utility": utility = utility[:, None]
    elif change == "single_fold": folds[:] = 0
    elif change == "float_folds": folds = folds.astype(float)
    elif change == "bad_p": settings["p"] = 1
    elif change == "bad_start": settings["start"] = 0
    elif change == "bad_model": settings["model"] = "unknown"
    elif change == "bad_derivative_model": settings["derivative_model"] = "unknown"
    with pytest.raises(ValueError):
        crossfit_two_pass(states, actions, utility, folds, **settings)


def test_reusable_derivative_pass_rejects_different_horizon(fixed_data):
    states, actions, utility, _ = fixed_data
    fitted = fit_two_pass(states, actions, utility, p=.8, start=2)
    with pytest.raises(ValueError, match="horizon"):
        fit_derivative_pass(states[:, :-1], actions[:, :-1], fitted)
