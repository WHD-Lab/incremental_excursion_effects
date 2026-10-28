"""Independent array-contract checks for the shared estimation core.

All examples are fixed arrays. No simulation driver, DGP, or oracle is used.
"""

import ast
from pathlib import Path

import numpy as np
import pytest

from incremental_effects import continuation, scores


@pytest.fixture
def trajectories():
    n, horizon, width = 15, 4, 4
    index = np.arange(n * horizon).reshape(n, horizon)
    states = np.stack(
        [np.sin((index + 1) / (j + 1)) + index / (17 + j)
         for j in range(width)], axis=-1,
    )
    actions = ((index // horizon + 2 * index % horizon) % 3 == 0).astype(float)
    probabilities = .15 + .7 * ((index * 7 + 3) % 19) / 18
    rewards = np.cos(index / 3) + index / 29
    terminal = np.linspace(-.7, 1.2, n)
    folds = np.arange(n) % 3
    return states, actions, probabilities, rewards, terminal, folds


def features(state, action, time):
    """Four history columns and a treatment interaction; no simulation state."""
    return np.column_stack(
        [np.ones(len(state)), state, action, state[:, 1] * action]
    )


def manual_backward(states, actions, probabilities, rewards, terminal, additions):
    """Small reference fit, using separate counterfactual design matrices."""
    n, horizon = actions.shape
    next_value = terminal.copy()
    coefficients = [None] * horizon
    predictions = tuple(np.empty_like(rewards) for _ in range(3))
    for time in reversed(range(horizon)):
        coefficient = np.linalg.lstsq(
            features(states[:, time], actions[:, time], time),
            rewards[:, time] + next_value,
            rcond=None,
        )[0]
        coefficients[time] = coefficient
        for output, action in zip(
            predictions, (actions[:, time], np.zeros(n), np.ones(n))
        ):
            output[:, time] = features(states[:, time], action, time) @ coefficient
        p = probabilities[:, time]
        if rewards.ndim == 3:
            p = p[:, None]
        next_value = (
            (1 - p) * predictions[1][:, time]
            + p * predictions[2][:, time] + additions[:, time]
        )
    return coefficients, predictions


@pytest.mark.parametrize("vector", [False, True])
def test_scores_match_independent_signed_direction_algebra(trajectories, vector):
    _, actions, probabilities, rewards, utility, _ = trajectories
    n, horizon = actions.shape
    g = np.sin(np.arange(n * horizon).reshape(n, horizon) / 5) * 2 - .4
    directions = np.stack([g, -2 * g, np.ones_like(g)], axis=-1) if vector else g
    q0, q1 = .2 * rewards - .1, -.3 * rewards + .8
    q_obs = (1 - actions) * q0 + actions * q1
    tails = scores.tail_utilities(rewards, np.array([.5, -.2, .7, 1.3]))
    direct, augmented, past = [], [], []
    for person in range(n):
        total_score = np.zeros(3) if vector else 0.
        aug = np.zeros(3) if vector else 0.
        correction = np.zeros(3) if vector else 0.
        for time in range(horizon):
            e = actions[person, time] - probabilities[person, time]
            delta = q1[person, time] - q0[person, time]
            correction = correction + total_score * delta * e
            total_score = total_score + directions[person, time] * e
            aug = aug + directions[person, time] * (
                e * (tails[person, time] - q_obs[person, time])
                + probabilities[person, time] * (1 - probabilities[person, time]) * delta
            )
        direct.append(utility[person] * total_score)
        augmented.append(aug)
        past.append(correction)
    np.testing.assert_allclose(
        scores.direct_contributions(actions, probabilities, utility, directions), direct,
        rtol=1e-13, atol=1e-13,
    )
    np.testing.assert_allclose(
        scores.augmented_contributions(
            actions, probabilities, tails, q_obs, q0, q1, directions
        ), augmented, rtol=1e-13, atol=1e-13,
    )
    np.testing.assert_allclose(
        scores.past_score_control(actions, probabilities, q0, q1, directions), past,
        rtol=1e-13, atol=1e-13,
    )


def test_terminal_full_utility_and_tail_scores_have_same_scalar_contract(trajectories):
    _, actions, probabilities, _, utility, _ = trajectories
    q0 = np.full(actions.shape, -.3)
    q1 = np.full(actions.shape, .4)
    q_obs = (1 - actions) * q0 + actions * q1
    full = scores.augmented_contributions(actions, probabilities, utility, q_obs, q0, q1)
    repeated = scores.augmented_contributions(
        actions, probabilities, np.broadcast_to(utility[:, None], actions.shape),
        q_obs, q0, q1,
    )
    np.testing.assert_array_equal(full, repeated)


@pytest.mark.parametrize("vector", [False, True])
def test_future_control_uses_every_supplied_decision(trajectories, vector):
    _, actions, probabilities, future, _, _ = trajectories
    if vector:
        future = np.stack([future, -future / 3], axis=-1)
    expected = np.asarray([
        sum((actions[i, t] - probabilities[i, t]) * future[i, t]
            for t in range(actions.shape[1]))
        for i in range(len(actions))
    ])
    np.testing.assert_allclose(
        scores.future_score_control(actions, probabilities, future), expected,
        rtol=1e-13, atol=1e-13,
    )


def test_tail_utilities_preserve_signed_stage_weights(trajectories):
    _, _, _, outcomes, _, _ = trajectories
    weights = np.array([.5, -.2, .7, 1.3])
    expected = np.array([
        [sum(row[j] * weights[j] for j in range(t, len(weights)))
         for t in range(len(weights))]
        for row in outcomes
    ])
    np.testing.assert_allclose(scores.tail_utilities(outcomes, weights), expected)


@pytest.mark.parametrize("vector", [False, True])
def test_backward_fitting_accepts_arbitrary_histories_and_varying_design(trajectories, vector):
    states, actions, probabilities, rewards, terminal, _ = trajectories
    additions = .11 * rewards
    if vector:
        rewards = np.stack([rewards, rewards ** 2 / 7], axis=-1)
        terminal = np.stack([terminal, -terminal], axis=-1)
        additions = np.stack([additions, -additions / 2], axis=-1)
    expected_coefficients, expected_predictions = manual_backward(
        states, actions, probabilities, rewards, terminal, additions
    )
    fitted = continuation.fit_continuation(
        states, actions, probabilities, features,
        rewards=rewards, terminal=terminal, post_fit_additions=additions,
        calculate_ranks=True,
    )
    for actual, expected in zip(fitted.coefficients, expected_coefficients):
        np.testing.assert_allclose(actual, expected, rtol=1e-10, atol=1e-11)
    for actual, expected in zip(fitted.training_predictions, expected_predictions):
        np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=1e-12)
    for actual, expected in zip(
        continuation.predict_continuation(fitted, states, actions, features),
        expected_predictions,
    ):
        np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=1e-12)
    assert len(fitted.design_ranks) == actions.shape[1]


def test_full_utility_regressions_do_not_accumulate_across_time(trajectories):
    states, actions, probabilities, _, utility, _ = trajectories
    targets = np.broadcast_to(utility[:, None], actions.shape)
    fitted = continuation.fit_continuation(
        states, actions, probabilities, features, rewards=targets, recursive=False,
    )
    for time, actual in enumerate(fitted.coefficients):
        expected = np.linalg.lstsq(
            features(states[:, time], actions[:, time], time), utility, rcond=None
        )[0]
        np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)


def test_crossfit_predictions_exclude_held_out_rewards_and_terminal_outcomes(trajectories):
    states, actions, probabilities, rewards, terminal, folds = trajectories
    original = continuation.crossfit_continuation(
        states, actions, probabilities, folds, features, rewards=rewards, terminal=terminal,
    )
    held_out = folds == 1
    changed_rewards, changed_terminal = rewards.copy(), terminal.copy()
    changed_rewards[held_out] += 1000
    changed_terminal[held_out] -= 300
    changed = continuation.crossfit_continuation(
        states, actions, probabilities, folds, features,
        rewards=changed_rewards, terminal=changed_terminal,
    )
    for initial, updated in zip(original, changed):
        np.testing.assert_array_equal(initial[held_out], updated[held_out])
    train = ~held_out
    fitted = continuation.fit_continuation(
        states[train], actions[train], probabilities[train], features,
        rewards=rewards[train], terminal=terminal[train],
    )
    manual = continuation.predict_continuation(
        fitted, states[held_out], actions[held_out], features,
    )
    for actual, expected in zip(original, manual):
        np.testing.assert_array_equal(actual[held_out], expected)


def test_scalar_history_terminal_only_and_custom_learner_callbacks(trajectories):
    states, actions, _, _, terminal, _ = trajectories
    history = states[:, :, 0]
    callback_times = []

    def basis(state, action, time):
        return np.column_stack([np.ones(len(state)), state, action, state * action])

    def ridge(x, y):
        return np.linalg.solve(x.T @ x + .1 * np.eye(x.shape[1]), x.T @ y)

    def prediction(state, action, time, coefficient):
        callback_times.append(time)
        return basis(state, action, time) @ coefficient

    fitted = continuation.fit_continuation(
        history, actions, .35, basis, terminal=terminal,
        fit_fn=ridge, predict_fn=prediction,
    )
    next_value = terminal.copy()
    for time in reversed(range(actions.shape[1])):
        coefficient = ridge(basis(history[:, time], actions[:, time], time), next_value)
        np.testing.assert_allclose(fitted.coefficients[time], coefficient)
        next_value = (
            .35 * (basis(history[:, time], np.ones(len(actions)), time) @ coefficient)
            + .65 * (basis(history[:, time], np.zeros(len(actions)), time) @ coefficient)
        )
    assert set(callback_times) == set(range(actions.shape[1]))
    assert len(callback_times) == 3 * actions.shape[1]


@pytest.mark.parametrize("probabilities", [0., 1., np.nan, np.array([.3, .4])])
def test_invalid_known_design_is_rejected_before_estimation(trajectories, probabilities):
    states, actions, _, rewards, terminal, _ = trajectories
    with pytest.raises(ValueError):
        scores.direct_contributions(actions, probabilities, terminal)
    with pytest.raises(ValueError):
        continuation.fit_continuation(
            states, actions, probabilities, features, rewards=rewards,
        )


@pytest.mark.parametrize("fold_kind", ["one_fold", "wrong_length", "noninteger"])
def test_crossfitting_requires_complete_independent_participant_splits(trajectories, fold_kind):
    states, actions, probabilities, rewards, _, folds = trajectories
    invalid = {
        "one_fold": np.zeros(len(actions), dtype=int),
        "wrong_length": folds[:-1],
        "noninteger": folds.astype(float),
    }[fold_kind]
    with pytest.raises(ValueError):
        continuation.crossfit_continuation(
            states, actions, probabilities, invalid, features, rewards=rewards,
        )


def test_core_has_no_dependency_on_simulation_or_application_models():
    package = Path(continuation.__file__).parent
    for path in package.glob('*.py'):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = [node.module or '']
            else:
                continue
            assert not any(
                name.startswith(('simulation_study', 'aim1_simulation_example',
                                 'application_lowsalt4life'))
                for name in modules
            ), f'{path.name} imports a scientific model: {modules}'
