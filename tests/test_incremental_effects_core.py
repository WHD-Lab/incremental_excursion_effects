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


@pytest.mark.parametrize("vector", [False, True])
@pytest.mark.parametrize("unpenalized_intercept", [False, True])
def test_dense_and_cached_ridge_share_the_recorded_numerical_solution(vector, unpenalized_intercept):
    """Cached participant cross-products must not alter regression or batching."""
    x = np.array([[1., -2., 3.], [1., 1., 4.], [1., 3., -1.], [1., 4., 2.]])
    y = np.array([1., 5., -3., 2.])
    if vector:
        y = np.column_stack([y, -y / 2 + 3])
    gram, rhs = x.T @ x, x.T @ y
    regularizer = .3 * np.eye(x.shape[1])
    if unpenalized_intercept:
        regularizer[0, 0] = 0.
    expected = np.linalg.solve(gram + regularizer, rhs)
    np.testing.assert_array_equal(
        continuation.ridge_from_moments(
            gram, rhs, .3, unpenalized_intercept=unpenalized_intercept), expected)
    np.testing.assert_array_equal(
        continuation.ridge_regression(
            x, y, .3, unpenalized_intercept=unpenalized_intercept), expected)
    # No input mutation: these moments may also serve other score comparisons.
    np.testing.assert_array_equal(gram, x.T @ x)
    np.testing.assert_array_equal(rhs, x.T @ y)


def test_ridge_singular_fallbacks_preserve_each_adapter_convention():
    x = np.array([[1., 0., 0.], [1., 0., 0.], [1., 0., 0.]])
    y = np.array([1., 3., 5.])
    gram, rhs = x.T @ x, x.T @ y
    with pytest.raises(np.linalg.LinAlgError):
        continuation.ridge_regression(x, y, 0.)
    np.testing.assert_array_equal(
        continuation.ridge_from_moments(gram, rhs, 0.),
        np.linalg.lstsq(gram, rhs, rcond=None)[0])
    np.testing.assert_array_equal(
        continuation.ridge_regression(x, y, 0., singular_fallback="pinv"),
        np.linalg.pinv(gram) @ rhs)


@pytest.mark.parametrize("features,response", [
    (np.empty((0, 2)), np.empty(0)), (np.empty((3, 0)), np.ones(3)),
    (np.ones((3, 2)), np.empty((3, 0))), (np.ones((3, 2)), np.ones(2)),
    (np.ones((3, 2)), [0., np.nan, 1.]), ([[1., np.inf]], [1.]),
])
def test_regression_solvers_reject_invalid_training_arrays(features, response):
    with pytest.raises(ValueError):
        continuation.least_squares(features, response, preserve_constant=True)
    with pytest.raises(ValueError):
        continuation.ridge_regression(features, response, .1)


@pytest.mark.parametrize("gram,rhs,penalty", [
    (np.ones((2, 3)), np.ones(2), .1), (np.empty((0, 0)), np.empty(0), .1),
    (np.eye(2), np.ones(3), .1), (np.eye(2), np.empty((2, 0)), .1),
    (np.eye(2), [np.nan, 1.], .1), (np.eye(2), np.ones(2), -.1),
    (np.eye(2), np.ones(2), [1.]), (np.eye(2), np.ones(2), np.inf),
])
def test_cached_ridge_rejects_invalid_moments(gram, rhs, penalty):
    with pytest.raises(ValueError):
        continuation.ridge_from_moments(gram, rhs, penalty)


def test_empty_vector_coordinate_cannot_silently_produce_empty_scores(trajectories):
    states, actions, probabilities, _, _, _ = trajectories
    empty = np.empty((*actions.shape, 0))
    with pytest.raises(ValueError):
        scores.future_score_control(actions, probabilities, empty)
    with pytest.raises(ValueError):
        continuation.fit_continuation(states, actions, probabilities, features, rewards=empty)


def test_postfit_derivative_addition_enters_only_the_preceding_regression():
    """The current local derivative must not contaminate its own F contrast."""
    states = np.zeros((4, 2))
    actions = np.array([[0., 0.], [0., 1.], [1., 0.], [1., 1.]])
    additions = np.array([[3., 1.], [4., 1.], [5., 7.], [6., 7.]])
    basis = lambda state, action, time: np.column_stack([np.ones(len(action)), action])
    fitted = continuation.fit_continuation(
        states, actions, .5, basis, post_fit_additions=additions,
        fit_fn=lambda x, y: continuation.least_squares(x, y, preserve_constant=True))
    q_obs, q0, q1 = fitted.training_predictions
    np.testing.assert_array_equal(q_obs[:, 1], np.zeros(4))
    np.testing.assert_allclose(q1[:, 0] - q0[:, 0], 6.)
    changed = additions.copy()
    changed[:, 0] += 1000.
    repeated = continuation.fit_continuation(
        states, actions, .5, basis, post_fit_additions=changed,
        fit_fn=lambda x, y: continuation.least_squares(x, y, preserve_constant=True))
    for actual, expected in zip(repeated.training_predictions, fitted.training_predictions):
        np.testing.assert_array_equal(actual, expected)
