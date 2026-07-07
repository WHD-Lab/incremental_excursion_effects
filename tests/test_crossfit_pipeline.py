import numpy as np
import pytest

from simulation_study.section72_73_common import (
    SimConfig,
    crossfit_tail_predictions,
    estimator_aug_full_crossfit,
    estimator_aug_tail_crossfit,
    exact_recursions,
    make_fold_ids,
    simulate_dataset,
)
from simulation_study.simulate_section73_long_horizon import (
    OmittedModeratorConfig,
    crossfit_tail_predictions as crossfit_tail_predictions_73,
    simulate_dataset as simulate_dataset_73,
    utility_weights as utility_weights_73,
)


@pytest.fixture
def small_section72_config() -> SimConfig:
    return SimConfig(
        name="section72_baseline",
        horizon=8,
        burden_max=2,
        initial_state_prob=0.5,
        utility="uniform",
        utility_gamma=1.0,
    )


def test_make_fold_ids_returns_complete_balanced_folds():
    rng = np.random.default_rng(20260701)

    fold_ids = make_fold_ids(40, 5, rng)

    assert set(fold_ids.tolist()) == set(range(5))
    assert np.max(np.bincount(fold_ids)) - np.min(np.bincount(fold_ids)) <= 1


def test_section72_tail_crossfit_predictions_do_not_use_held_out_outcomes(
    small_section72_config: SimConfig,
):
    rng = np.random.default_rng(20260701)
    data = simulate_dataset(40, small_section72_config, rng)
    fold_ids = make_fold_ids(40, 5, rng)
    weights = exact_recursions(small_section72_config)["weights"]
    predictions = crossfit_tail_predictions(data, weights, small_section72_config, fold_ids)

    changed = {key: value.copy() for key, value in data.items()}
    held_out = fold_ids == 0
    changed["outcomes"][held_out, :] = 1 - changed["outcomes"][held_out, :]
    changed_predictions = crossfit_tail_predictions(
        changed,
        weights,
        small_section72_config,
        fold_ids,
    )

    for original, updated in zip(predictions, changed_predictions):
        np.testing.assert_allclose(original[held_out], updated[held_out], atol=0.0, rtol=0.0)


def test_section73_tail_crossfit_predictions_do_not_use_held_out_outcomes():
    rng = np.random.default_rng(20260701)
    cfg = OmittedModeratorConfig(horizon=8, burden_max=3, utility_gamma=0.98)
    data = simulate_dataset_73(40, cfg, rng)
    fold_ids = make_fold_ids(40, 5, rng)
    predictions = crossfit_tail_predictions_73(data, utility_weights_73(cfg), cfg, fold_ids)

    changed = {key: value.copy() for key, value in data.items()}
    held_out = fold_ids == 0
    changed["outcomes"][held_out, :] = 1 - changed["outcomes"][held_out, :]
    changed_predictions = crossfit_tail_predictions_73(
        changed,
        utility_weights_73(cfg),
        cfg,
        fold_ids,
    )

    for original, updated in zip(predictions, changed_predictions):
        np.testing.assert_allclose(original[held_out], updated[held_out], atol=0.0, rtol=0.0)


@pytest.mark.parametrize(
    "estimator",
    [estimator_aug_full_crossfit, estimator_aug_tail_crossfit],
)
def test_crossfit_estimator_mean_matches_its_contributions(
    small_section72_config: SimConfig,
    estimator,
):
    rng = np.random.default_rng(20260701)
    data = simulate_dataset(40, small_section72_config, rng)
    fold_ids = make_fold_ids(40, 5, rng)
    weights = exact_recursions(small_section72_config)["weights"]

    estimate, contributions = estimator(data, weights, small_section72_config, fold_ids)

    assert np.isfinite(estimate)
    assert np.all(np.isfinite(contributions))
    np.testing.assert_allclose(estimate, np.mean(contributions), atol=1e-14, rtol=0.0)


@pytest.mark.parametrize("bad_folds", [1, 41])
def test_make_fold_ids_rejects_invalid_fold_counts(bad_folds: int):
    rng = np.random.default_rng(20260701)

    with pytest.raises(ValueError):
        make_fold_ids(40, bad_folds, rng)
