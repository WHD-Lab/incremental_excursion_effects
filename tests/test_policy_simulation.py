import numpy as np
import pytest

from simulation_study.section72_73_common import (
    SimConfig,
    exact_recursions,
    make_fold_ids,
    next_burden,
    next_state_prob_scalar,
    reward_prob,
    simulate_dataset,
)
from simulation_study.section74_policy import (
    metric_norm,
    pessimistic_update,
    tilted_prob,
    trust_region_update,
)
from simulation_study.section74_evaluation import (
    crossfit_gradient_contributions,
    value_under_eta,
)
from simulation_study.simulate_section74_pessimistic_policy_improvement import (
    reference_candidates,
)


def slow_value_under_eta(
    eta: np.ndarray,
    exact: dict[str, object],
    cfg: SimConfig,
) -> float:
    states = exact["states"]
    mapping = exact["mapping"]
    weights = exact["weights"]
    dist = np.zeros(len(states), dtype=float)
    for state in states:
        if state[1] == 0 and state[2] == 0:
            dist[mapping[state]] = (
                cfg.initial_state_prob if state[0] == 1 else 1 - cfg.initial_state_prob
            )

    value = 0.0
    states_arr = np.array(states, dtype=int)
    for u in range(cfg.horizon):
        q_eta = tilted_prob(u + 1, states_arr, cfg, eta)
        next_dist = np.zeros_like(dist)
        for state_idx, state in enumerate(states):
            state_arr = np.array([state], dtype=int)
            for action, p_action in ((0, 1 - q_eta[state_idx]), (1, q_eta[state_idx])):
                py = float(reward_prob(u + 1, state_arr, np.array([action]), cfg)[0])
                value += dist[state_idx] * p_action * py * weights[u]
                if u == cfg.horizon - 1:
                    continue
                for y_next, p_y in ((0, 1 - py), (1, py)):
                    p_next = next_state_prob_scalar(u + 1, state, action, y_next, cfg)
                    burden = next_burden(state[2], action, cfg)
                    next_dist[mapping[(0, y_next, burden)]] += (
                        dist[state_idx] * p_action * p_y * (1 - p_next)
                    )
                    next_dist[mapping[(1, y_next, burden)]] += (
                        dist[state_idx] * p_action * p_y * p_next
                    )
        dist = next_dist
    return float(value)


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


@pytest.mark.parametrize(
    "eta",
    [
        np.zeros(5),
        np.array([0.08, -0.03, 0.02, -0.01, 0.04]),
        np.array([-0.05, 0.04, -0.02, 0.03, -0.01]),
    ],
)
def test_value_under_eta_matches_slow_finite_state_recursion(
    small_section72_config: SimConfig,
    eta: np.ndarray,
):
    exact = exact_recursions(small_section72_config)

    np.testing.assert_allclose(
        value_under_eta(eta, exact, small_section72_config),
        slow_value_under_eta(eta, exact, small_section72_config),
        atol=2e-14,
        rtol=0.0,
    )


def test_crossfit_gradient_contributions_have_expected_shape_and_are_finite(
    small_section72_config: SimConfig,
):
    rng = np.random.default_rng(20260701)
    exact = exact_recursions(small_section72_config)
    data = simulate_dataset(40, small_section72_config, rng)
    folds = make_fold_ids(40, 5, rng)

    contributions = crossfit_gradient_contributions(
        data,
        small_section72_config,
        exact["weights"],
        folds,
    )

    assert contributions.shape == (40, 5)
    assert np.all(np.isfinite(contributions))


def test_trust_region_update_uses_full_metric_radius():
    gamma = np.array([2.0, 0.0])
    metric = np.diag([4.0, 1.0])

    eta = trust_region_update(gamma, metric, c_val=9.0)

    np.testing.assert_allclose(eta, np.array([1.5, 0.0]))
    assert metric_norm(eta, metric) == pytest.approx(9.0)


def test_pessimistic_update_returns_positive_lcb_when_uncertainty_is_zero():
    gamma = np.array([1.0, 0.0])
    metric = np.eye(2)
    sigma = np.zeros((2, 2))

    eta, lcb = pessimistic_update(
        gamma,
        metric,
        sigma,
        n=100,
        chi_sq=1.0,
        c_val=0.04,
        optimizer_tol=1e-12,
    )

    np.testing.assert_allclose(eta, np.array([0.2, 0.0]), atol=1e-8, rtol=0.0)
    assert metric_norm(eta, metric) == pytest.approx(0.04)
    assert 0.199 < lcb < 0.2


@pytest.mark.parametrize(
    "gamma,c_val,expected_recommend",
    [
        (np.zeros(2), 0.04, 0.0),
        (np.array([1.0, 0.0]), 0.0, 0.0),
        (np.array([1.0, 0.0]), 0.04, 1.0),
    ],
)
def test_oracle_recommends_only_a_nonzero_improving_update(
    gamma, c_val, expected_recommend,
):
    candidates = reference_candidates(gamma, np.eye(2), c_val)
    no_update, oracle = candidates

    assert no_update[0] == "no_update" and no_update[2] == 0.0
    np.testing.assert_array_equal(no_update[1], np.zeros(2))
    assert oracle[0] == "oracle" and oracle[2] == expected_recommend
    if expected_recommend:
        assert oracle[1] @ gamma > 0
    else:
        np.testing.assert_array_equal(oracle[1], np.zeros(2))
