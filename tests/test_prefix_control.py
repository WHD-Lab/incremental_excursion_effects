from dataclasses import replace
from itertools import product

import numpy as np
import pytest

import simulation_study.prefix_control as prefix_module
from simulation_study.prefix_control import (
    _calibrate_prefix,
    estimator_tail_prefix_crossfit,
    prefix_control_contribution,
)
from simulation_study.section72_73_common import (
    baseline_config,
    crossfit_tail_predictions,
    estimator_aug_tail_crossfit,
    make_fold_ids,
    simulate_dataset,
    tail_pseudooutcome,
    utility_weights,
)


@pytest.fixture
def example():
    cfg = replace(baseline_config(), horizon=5)
    rng = np.random.default_rng(173)
    data = simulate_dataset(48, cfg, rng)
    folds = make_fold_ids(48, 3, rng)
    return data, utility_weights(cfg), cfg, folds


def test_prefix_excludes_current_score_and_uses_treatment_contrast():
    actions = np.array([[1, 0, 1], [0, 0, 1]])
    probs = np.full((2, 3), 0.5)
    q0 = np.full((2, 3), 8.0)
    q1 = q0 + [2.0, 3.0, 4.0]
    np.testing.assert_allclose(
        prefix_control_contribution(actions, probs, q0, q1),
        [-0.75, -1.25],
        atol=0,
        rtol=0,
    )


def test_predictable_prefix_control_has_exact_zero_design_mean():
    # Enumerate a history-dependent randomized design, rather than invoking a
    # Monte Carlo test whose outcome depends on a tolerance or random seed.
    actions = np.array(list(product([0, 1], repeat=4)))
    probs = np.full(actions.shape, 0.2)
    probs[:, 1:] += 0.2 * actions[:, :-1]
    history_count = np.zeros_like(probs)
    history_count[:, 1:] = np.cumsum(actions[:, :-1], axis=1)
    contrast = 2 + history_count
    z = prefix_control_contribution(actions, probs, np.zeros_like(probs), contrast)
    path_probability = np.prod(np.where(actions == 1, probs, 1 - probs), axis=1)
    assert np.dot(path_probability, z) == pytest.approx(0.0, abs=1e-15)


@pytest.mark.parametrize("slope, expected", [(-2.0, 0.0), (0.4, 0.4), (2.0, 1.0)])
def test_calibration_includes_intercept_and_clips_slope(slope, expected):
    z = np.array([1.0, 2.0, 4.0, 7.0])
    result = _calibrate_prefix(100 + slope * z, z, (0, 1))
    assert result["raw_lambda"] == pytest.approx(slope)
    assert result["lambda"] == pytest.approx(expected)
    assert result["calibration_variance_adjusted"] <= (
        result["calibration_variance_plain"] + 1e-12
    )


def test_calibration_zero_variance_abstains():
    result = _calibrate_prefix(np.arange(6.0), np.full(6, 3.0), (0, 1))
    assert result["zero_variance"]
    assert result["raw_lambda"] == 0
    assert result["lambda"] == 0


def test_all_estimators_share_legacy_tail_fit_and_raw_control(example, monkeypatch):
    data, weights, cfg, folds = example
    calls = []
    original = prefix_module._tail_predictions_for_split

    def count_outer_fits(*args):
        calls.append(args[-1].copy())
        return original(*args)

    monkeypatch.setattr(prefix_module, "_tail_predictions_for_split", count_outer_fits)
    # Force a nonzero coefficient so the raw-control assertion is not vacuous
    # when the small sample's estimated coefficients happen to clip to zero.
    monkeypatch.setattr(
        prefix_module, "_calibrate_prefix",
        lambda *args: {"lambda": 0.4, "raw_lambda": 0.4},
    )
    result = estimator_tail_prefix_crossfit(data, weights, cfg, folds)
    _, legacy = estimator_aug_tail_crossfit(data, weights, cfg, folds)
    predictions = crossfit_tail_predictions(data, weights, cfg, folds)
    z = prefix_control_contribution(data["actions"], data["probs"], *predictions[1:])
    assert len(calls) == len(np.unique(folds))
    np.testing.assert_array_equal(result["contributions"]["plain_tail"], legacy)
    np.testing.assert_allclose(result["contributions"]["prefix_unit"], legacy - z)
    for diagnostic in result["fold_diagnostics"]:
        valid = folds == diagnostic["fold"]
        np.testing.assert_allclose(
            result["contributions"]["prefix_calibrated"][valid],
            legacy[valid] - diagnostic["lambda"] * z[valid],
        )
    for name, values in result["contributions"].items():
        assert result["estimates"][name] == pytest.approx(values.mean())


@pytest.mark.parametrize("changed_field", ["outcomes", "states", "actions", "probs"])
def test_outer_validation_cannot_change_its_calibration(example, changed_field):
    data, weights, cfg, folds = example
    original = estimator_tail_prefix_crossfit(
        data, weights, cfg, folds, calibration_seed=920
    )
    changed = {key: value.copy() for key, value in data.items()}
    valid = folds == 0
    if changed_field == "states":
        changed["states"][valid] = 0
    elif changed_field == "probs":
        changed["probs"][valid] = 0.8
    else:
        changed[changed_field][valid] = 1 - changed[changed_field][valid]
    updated = estimator_tail_prefix_crossfit(
        changed, weights, cfg, folds, calibration_seed=920
    )
    # Contributions may change because they evaluate the changed histories;
    # the training-derived calibration for these people must not change.
    assert original["fold_diagnostics"][0] == updated["fold_diagnostics"][0]


def test_coefficient_uses_honest_inner_out_of_fold_predictions(example):
    data, weights, cfg, folds = example
    seed = 943
    result = estimator_tail_prefix_crossfit(
        data, weights, cfg, folds, inner_folds=3, calibration_seed=seed
    )
    train_data = {key: value[folds != 0] for key, value in data.items()}
    rng = np.random.default_rng(np.random.SeedSequence([seed, 0]))
    inner_ids = make_fold_ids(len(train_data["actions"]), 3, rng)
    predictions = crossfit_tail_predictions(train_data, weights, cfg, inner_ids)
    phi = tail_pseudooutcome(train_data, weights, predictions)
    z = prefix_control_contribution(
        train_data["actions"], train_data["probs"], *predictions[1:]
    )
    expected = np.cov(phi, z, ddof=0)[0, 1] / np.var(z)
    assert result["fold_diagnostics"][0]["raw_lambda"] == pytest.approx(expected)


def test_zero_utility_remains_zero_and_calibration_abstains(example):
    data, weights, cfg, folds = example
    zero = {key: value.copy() for key, value in data.items()}
    zero["outcomes"].fill(0)
    result = estimator_tail_prefix_crossfit(zero, weights, cfg, folds)
    for contribution in result["contributions"].values():
        np.testing.assert_array_equal(contribution, np.zeros(len(folds)))
    assert all(item["zero_variance"] for item in result["fold_diagnostics"])
    assert all(item["lambda"] == 0 for item in result["fold_diagnostics"])


@pytest.mark.parametrize(
    "kwargs",
    [
        {"inner_folds": 1},
        {"inner_folds": 100},
        {"coefficient_bounds": (0.1, 1.0)},
        {"coefficient_bounds": (1.0, 0.0)},
    ],
)
def test_invalid_calibration_configuration_rejected(example, kwargs):
    data, weights, cfg, folds = example
    with pytest.raises(ValueError):
        estimator_tail_prefix_crossfit(data, weights, cfg, folds, **kwargs)
