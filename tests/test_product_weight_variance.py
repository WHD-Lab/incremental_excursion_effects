import copy
import hashlib
from dataclasses import replace

import numpy as np
import pytest

from simulation_study.section72_73_common import (
    SimConfig,
    baseline_config,
    make_fold_ids as common_fold_ids,
    simulate_dataset,
)
from simulation_study.simulate_product_weight_variance import (
    effective_sample_size,
    exact_baseline_weight_moments,
    exact_boundary_policy_value,
    exact_product_weighted_utility_variance,
    make_fold_ids,
    product_controls,
    product_estimators,
    product_weight,
    se_from_contrib,
    signed_tail_regression_estimator,
)


def one_step_baseline_config() -> SimConfig:
    return SimConfig(
        name="section72_baseline",
        horizon=1,
        burden_max=2,
        initial_state_prob=0.5,
        utility="uniform",
        utility_gamma=1.0,
    )


def test_product_weight_is_one_when_boundary_policy_matches_behavior_policy():
    actions = np.array([[0, 1, 1], [1, 0, 1]], dtype=int)
    behavior_probs = np.full(actions.shape, 0.5, dtype=float)
    boundary_probs = np.full(actions.shape, 0.5, dtype=float)

    weights = product_weight(actions, behavior_probs, boundary_probs)

    np.testing.assert_allclose(weights, np.ones(actions.shape[0]), atol=0.0, rtol=0.0)
    assert effective_sample_size(weights) == pytest.approx(float(actions.shape[0]))


def test_extreme_two_step_product_weights_reduce_effective_sample_size():
    actions = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=int)
    behavior_probs = np.full(actions.shape, 0.5, dtype=float)
    boundary_probs = np.full(actions.shape, 0.9, dtype=float)

    weights = product_weight(actions, behavior_probs, boundary_probs)

    np.testing.assert_allclose(weights, np.array([0.04, 0.36, 0.36, 3.24]))
    assert effective_sample_size(weights) == pytest.approx(16.0 / 10.7584)


def test_baseline_weight_moments_match_two_step_literal():
    second_moment, ess_fraction = exact_baseline_weight_moments(
        horizon=2,
        q_high=0.9,
        q_low=0.1,
    )

    assert second_moment == pytest.approx(2.6896)
    assert ess_fraction == pytest.approx(1.0 / 2.6896)


def test_one_step_boundary_policy_value_matches_known_literal():
    cfg = one_step_baseline_config()

    value = exact_boundary_policy_value(cfg, q_high=0.5, q_low=0.5)

    assert value == pytest.approx(0.355)


def test_one_step_product_weight_variance_matches_known_literal_when_q_equals_p():
    cfg = one_step_baseline_config()

    variance = exact_product_weighted_utility_variance(cfg, q_high=0.5, q_low=0.5)

    assert variance == pytest.approx(0.355 * 0.645)


def test_product_controls_have_zero_population_mean_for_one_step_histories():
    rows = []
    for latent_state in (0, 1):
        for action in (0, 1):
            rows.append((latent_state, action))
    states = np.array([[[latent_state, 0, 0]] for latent_state, _ in rows], dtype=int)
    actions = np.array([[action] for _, action in rows], dtype=int)
    behavior_probs = np.full(actions.shape, 0.5, dtype=float)
    boundary_probs = np.where(states[:, :, 0] == 1, 0.8, 0.2).astype(float)
    row_probabilities = np.full(len(rows), 0.25, dtype=float)

    controls, names = product_controls(
        states=states,
        actions=actions,
        behavior_probs=behavior_probs,
        boundary_probs=boundary_probs,
        burden_max=2,
    )

    assert names[0] == "intercept"
    np.testing.assert_allclose(
        row_probabilities @ controls,
        np.zeros(len(names)),
        atol=1e-15,
        rtol=0.0,
    )


def test_archived_first_production_replicate_preserves_fold_order_and_estimates():
    # Archived product-weight run: seed 20260702, n=300, horizon=5, replicate=1.
    # These golden values come from the original a73cb6c driver and saved CSV,
    # whose manifest script hash is d0a52eda1abc3b4487586106fad98b56cd8ac68f42a7ff16970978993ba934fe.
    seed = np.random.default_rng(20260702).integers(1, 2**63 - 1)
    rng = np.random.default_rng(seed)
    cfg = replace(baseline_config(), horizon=5)
    data = simulate_dataset(300, cfg, rng)
    other_rng = copy.deepcopy(rng)
    folds = make_fold_ids(300, 5, rng)

    assert hashlib.sha256(folds.astype("<i8").tobytes()).hexdigest() == (
        "b1d9a46b3d95a27a867d5aeb1cf5f7746af67ea3c0420d54340e50d9f00565b7"
    )
    np.testing.assert_array_equal(np.bincount(folds), np.full(5, 60))
    assert np.count_nonzero(folds != common_fold_ids(300, 5, other_rng)) == 248

    _, contributions, _ = product_estimators(data, cfg, .95, .05, folds, 1e-8)
    contributions["derivative_tail"] = signed_tail_regression_estimator(data, cfg, folds)
    expected = {
        "product_cv": (0.3074096683621313, 0.0514767409445377),
        "derivative_tail": (0.0178935932211113, 0.0112453305945517),
    }
    for estimator, (estimate, se) in expected.items():
        np.testing.assert_allclose(contributions[estimator].mean(), estimate, atol=1e-12, rtol=1e-10)
        np.testing.assert_allclose(se_from_contrib(contributions[estimator]), se, atol=1e-12, rtol=1e-10)
