from dataclasses import replace

import numpy as np
import pytest

from simulation_study.prefix_benchmark_design import (
    exact_prefix_diagnostics,
    oracle_prefix_contributions,
    simulate_dataset,
    strong_carryover_config,
)
from simulation_study.section72_73_common import (
    baseline_config,
    exact_recursions,
    harder_config,
    next_state_prob_scalar,
    reward_prob,
    simulate_dataset as original_simulate_dataset,
    state_indexer,
    transition_rows,
    treatment_prob,
    utility_weights,
)


def test_prespecified_strong_carryover_law():
    cfg = strong_carryover_config()
    states = np.array(state_indexer(cfg)[0])
    np.testing.assert_allclose(treatment_prob(1, states, cfg), 0.75 + 0.10 * states[:, 0])
    for action in (0, 1):
        expected = 0.10 + 0.70 * states[:, 0] + 0.05 * states[:, 1] + 0.02 * action
        np.testing.assert_allclose(
            reward_prob(1, states, np.full(len(states), action), cfg), expected
        )
        for state in states:
            expected_next = 0.985 + 0.01 * action if state[0] else 0.005 + 0.03 * action
            for y in (0, 1):
                assert next_state_prob_scalar(1, tuple(state), action, y, cfg) == expected_next


def test_baseline_probabilities_remain_unchanged():
    cfg = baseline_config()
    states = np.array(state_indexer(cfg)[0])
    s, lag, burden = states.T
    for time in (1, 50, 100):
        np.testing.assert_array_equal(treatment_prob(time, states, cfg), np.full(len(states), 0.5))
        for action in (0, 1):
            expected_reward = (
                0.25 + 0.14 * s + 0.08 * lag
                + action * (0.10 - 0.06 * s + 0.06 * lag - 0.04 * (burden == cfg.burden_max))
            )
            np.testing.assert_allclose(
                reward_prob(time, states, np.full(len(states), action), cfg), expected_reward
            )
            for state in states:
                next_b = min(cfg.burden_max, state[2] + 1) if action else max(0, state[2] - 1)
                for y in (0, 1):
                    expected_next = 0.20 + 0.45 * state[0] + 0.18 * y - 0.08 * action + 0.06 * (next_b == 0)
                    assert next_state_prob_scalar(time, tuple(state), action, y, cfg) == pytest.approx(expected_next)


@pytest.mark.parametrize("cfg", [baseline_config(), harder_config(), strong_carryover_config()])
def test_fast_simulator_preserves_original_seeded_trajectories(cfg):
    cfg = replace(cfg, horizon=5)
    original = original_simulate_dataset(80, cfg, np.random.default_rng(9013))
    fast = simulate_dataset(80, cfg, np.random.default_rng(9013))
    for key in original:
        np.testing.assert_array_equal(fast[key], original[key])


def _enumerate_trajectories(cfg):
    rows = []

    def visit(u, state, probability, history, actions, outcomes, probs):
        if u == cfg.horizon:
            rows.append((history, actions, outcomes, probs, probability))
            return
        p = float(treatment_prob(u + 1, np.array([state]), cfg)[0])
        for action, p_action in ((0, 1 - p), (1, p)):
            for p_transition, outcome, next_state in transition_rows(u + 1, state, action, cfg):
                visit(
                    u + 1, next_state, probability * p_action * p_transition,
                    history + [state], actions + [action], outcomes + [outcome], probs + [p],
                )

    visit(0, (0, 0, 0), 1 - cfg.initial_state_prob, [], [], [], [])
    visit(0, (1, 0, 0), cfg.initial_state_prob, [], [], [], [])
    dataset = {
        "states": np.asarray([row[0] for row in rows], dtype=int),
        "actions": np.asarray([row[1] for row in rows], dtype=int),
        "outcomes": np.asarray([row[2] for row in rows], dtype=int),
        "probs": np.asarray([row[3] for row in rows], dtype=float),
    }
    return dataset, np.asarray([row[4] for row in rows])


def _history_key(dataset, row, k):
    return (
        tuple(map(tuple, dataset["states"][row, :k + 1])),
        tuple(dataset["actions"][row, :k]),
        tuple(dataset["outcomes"][row, :k]),
    )


@pytest.mark.parametrize("cfg", [baseline_config(), strong_carryover_config()])
def test_exact_moments_and_variances_match_full_history_enumeration(cfg):
    cfg = replace(cfg, horizon=3)
    dataset, probability = _enumerate_trajectories(cfg)
    weights = utility_weights(cfg)
    utility = dataset["outcomes"] @ weights
    score = dataset["actions"] - dataset["probs"]
    raw = utility * score.sum(axis=1)
    theta = probability @ raw
    phi = raw.copy()
    efficient = raw - theta
    prefix_control = np.zeros_like(raw)
    c2 = cf = f2 = 0.0
    for k in range(cfg.horizon):
        group = {}
        future_score_return = utility * score[:, k + 1:].sum(axis=1)
        for row, mass in enumerate(probability):
            key = (_history_key(dataset, row, k), int(dataset["actions"][row, k]))
            totals = group.setdefault(key, np.zeros(4))
            totals += mass * np.array([1, utility[row], raw[row], future_score_return[row]])
        means = {key: totals[1:] / totals[0] for key, totals in group.items()}
        for row, mass in enumerate(probability):
            h = _history_key(dataset, row, k)
            m0, r0, f0 = means[(h, 0)]
            m1, r1, f1 = means[(h, 1)]
            p = dataset["probs"][row, k]
            e = score[row, k]
            delta = m1 - m0
            current = (1 - p) * m1 + p * m0
            c = score[row, :k].sum() * delta
            f = f1 - f0
            phi[row] -= current * e
            efficient[row] -= (r1 - r0) * e
            prefix_control[row] += c * e
            c2 += mass * p * (1 - p) * c**2
            cf += mass * p * (1 - p) * c * f
            f2 += mass * p * (1 - p) * f**2
    exact = exact_recursions(cfg)
    actual = exact_prefix_diagnostics(cfg, exact)
    oracle_phi, oracle_control = oracle_prefix_contributions(dataset, exact, cfg)
    np.testing.assert_allclose(oracle_phi, phi, atol=2e-14, rtol=0)
    np.testing.assert_allclose(oracle_control, prefix_control, atol=2e-14, rtol=0)
    np.testing.assert_allclose([actual["c2"], actual["cf"], actual["f2"]], [c2, cf, f2], atol=2e-14, rtol=0)
    assert actual["theta"] == pytest.approx(theta, abs=2e-14)
    assert probability @ prefix_control == pytest.approx(0, abs=2e-14)
    assert probability @ phi == pytest.approx(theta, abs=2e-14)
    assert actual["efficient_variance"] == pytest.approx(probability @ efficient**2, abs=2e-14)
    assert actual["oracle_tail_variance"] == pytest.approx(probability @ (phi - theta)**2, abs=2e-14)
    assert actual["oracle_prefix_variance"] == pytest.approx(probability @ (phi - prefix_control - theta)**2, abs=2e-14)
    coefficient = actual["oracle_lambda_clipped"]
    expected = probability @ (phi - coefficient * prefix_control - theta)**2
    assert actual["oracle_clipped_variance"] == pytest.approx(expected, abs=2e-14)
    assert expected <= min(actual["oracle_tail_variance"], actual["oracle_prefix_variance"]) + 2e-14


def test_fast_simulator_empirical_transition_probabilities():
    cfg = strong_carryover_config(horizon=2)
    data = simulate_dataset(80000, cfg, np.random.default_rng(52791))
    for state in (0, 1):
        for action in (0, 1):
            for outcome in (0, 1):
                mask = (
                    (data["states"][:, 0, 0] == state)
                    & (data["actions"][:, 0] == action)
                    & (data["outcomes"][:, 0] == outcome)
                )
                count = int(mask.sum())
                assert count > 100
                expected = next_state_prob_scalar(1, (state, 0, 0), action, outcome, cfg)
                actual = data["states"][mask, 1, 0].mean()
                tolerance = 6 * np.sqrt(expected * (1 - expected) / count) + 2 / count
                assert abs(actual - expected) < tolerance
    np.testing.assert_array_equal(data["states"][:, 1, 1], data["outcomes"][:, 0])
    np.testing.assert_array_equal(data["states"][:, 1, 2], data["actions"][:, 0])
