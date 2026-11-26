"""Check shared fitting against an independently enumerated longitudinal law.

No study generator or truth recursion is used. Exhaustive paths supply exact
conditional means and an independently tilted intervention value. The law has
history-dependent randomization, signed vector directions, outcome feedback,
signed stage weights, and a terminal outcome.
"""
from itertools import product

import numpy as np
import pytest

from incremental_effects import continuation, scores


def enumerated_law(start):
    horizon = 3
    rows = []
    for baseline in (0, 1):
        for path in product((0, 1), repeat=2 * horizon):
            actions = np.array(path[::2])
            outcomes = np.array(path[1::2])
            probability = .4 if baseline else .6
            histories, probabilities, directions = [], [], []
            for time in range(horizon):
                prior_a = actions[time - 1] if time else 0
                prior_y = outcomes[time - 1] if time else 0
                p = .22 + .15 * baseline + .17 * prior_a + .08 * prior_y
                mu = .12 + .18 * baseline + .20 * actions[time] + .12 * prior_y + .05 * prior_a
                probability *= (p if actions[time] else 1 - p)
                probability *= (mu if outcomes[time] else 1 - mu)
                history = [baseline, *path[:2 * time]]
                histories.append(history + [0] * (2 * horizon + 1 - len(history)))
                probabilities.append(p)
                directions.append([
                    (-.4 + .7 * baseline - .6 * prior_a + .8 * prior_y) * (1 + .2 * time),
                    -.5 + .9 * prior_a + .3 * baseline - .2 * prior_y,
                ] if time >= start else [0., 0.])
            terminal = .4 * outcomes[-1] + .2 * actions[-2] * outcomes[-1] + .3 * baseline
            rows.append((histories, actions, outcomes, probabilities, directions, terminal, probability))
    histories, actions, outcomes, probabilities, directions, terminal, mass = map(np.array, zip(*rows))
    weights = np.array([.7, -.2, .6])
    weights[:start] = 0
    utility = outcomes @ weights + terminal
    np.testing.assert_allclose(mass.sum(), 1., atol=1e-15)
    return histories, actions, outcomes, probabilities, directions, terminal, mass, weights, utility


def conditional_predictions(histories, actions, mass, values, time):
    """Compute both action-specific conditional means by exhaustive grouping."""
    history = histories[:, time, :2 * time + 1]
    result = [np.empty_like(values, dtype=float), np.empty_like(values, dtype=float)]
    for key in np.unique(history, axis=0):
        same_history = np.all(history == key, axis=1)
        for action in (0, 1):
            selected = same_history & (actions[:, time] == action)
            result[action][same_history] = np.average(values[selected], axis=0, weights=mass[selected])
    return result


def saturated_features(history, action, time):
    # Encode the whole observed binary history, followed by the current action.
    bits = np.column_stack([history[:, :2 * time + 1], action]).astype(int)
    index = bits @ (2 ** np.arange(bits.shape[1]))
    return np.eye(2 ** bits.shape[1])[index]


@pytest.mark.parametrize("start", [0, 1, 2])
def test_shared_backward_passes_equal_exhaustive_conditional_means(start):
    history, actions, outcomes, p, g, terminal, mass, weights, utility = enumerated_law(start)

    def exact_population_ols(x, y):
        root_mass = np.sqrt(mass)
        return np.linalg.lstsq(x * root_mass[:, None],
                               y * (root_mass if y.ndim == 1 else root_mass[:, None]), rcond=None)[0]

    fitted = continuation.fit_continuation(
        history, actions, p, saturated_features,
        rewards=outcomes * weights, terminal=terminal, fit_fn=exact_population_ols,
    )
    q_obs, q0, q1 = fitted.training_predictions
    tails = scores.tail_utilities(outcomes, weights) + terminal[:, None]
    for time in range(actions.shape[1]):
        expected0, expected1 = conditional_predictions(history, actions, mass, tails[:, time], time)
        np.testing.assert_allclose(q0[:, time], expected0, atol=2e-14, rtol=2e-14)
        np.testing.assert_allclose(q1[:, time], expected1, atol=2e-14, rtol=2e-14)
        np.testing.assert_allclose(q_obs[:, time], np.where(actions[:, time], expected1, expected0), atol=2e-14)

    derivative = continuation.fit_continuation(
        history, actions, p, saturated_features,
        post_fit_additions=g * (p * (1 - p) * (q1 - q0))[..., None],
        fit_fn=exact_population_ols,
    )
    future = derivative.training_predictions[2] - derivative.training_predictions[1]
    residual = actions - p
    local_scores = g * residual[..., None]
    for time in range(actions.shape[1]):
        response = utility[:, None] * local_scores[:, time + 1:].sum(axis=1)
        expected0, expected1 = conditional_predictions(history, actions, mass, response, time)
        np.testing.assert_allclose(future[:, time], expected1 - expected0, atol=3e-14, rtol=3e-14)

    # Reconstruct the efficient control directly from the complete raw score.
    raw = utility[:, None] * local_scores.sum(axis=1)
    efficient = raw.copy()
    for time in range(actions.shape[1]):
        expected0, expected1 = conditional_predictions(history, actions, mass, raw, time)
        efficient -= (expected1 - expected0) * residual[:, time, None]
    augmented = scores.augmented_contributions(actions, p, tails, q_obs, q0, q1, g)
    c_control = scores.past_score_control(actions, p, q0, q1, g)
    f_control = scores.future_score_control(actions, p, future)
    np.testing.assert_allclose(augmented - c_control - f_control, efficient, atol=5e-14, rtol=5e-14)
    np.testing.assert_allclose(mass @ c_control, 0., atol=2e-15)
    np.testing.assert_allclose(mass @ f_control, 0., atol=2e-15)


@pytest.mark.parametrize("start", [0, 1, 2])
def test_working_scores_equal_intervention_derivative_even_when_q_is_wrong(start):
    history, actions, outcomes, p, g, terminal, mass, weights, utility = enumerated_law(start)
    # These fixed regressions are deliberately unrelated to conditional means.
    q0 = 3. + .2 * history[:, :, 0] - np.arange(actions.shape[1])
    q1 = -.7 + .4 * history[:, :, 0] + .3 * np.arange(actions.shape[1])
    q_obs = np.where(actions, q1, q0)
    tails = scores.tail_utilities(outcomes, weights) + terminal[:, None]
    direct = scores.direct_contributions(actions, p, utility, g)
    augmented = scores.augmented_contributions(actions, p, tails, q_obs, q0, q1, g)
    np.testing.assert_allclose(mass @ augmented, mass @ direct, atol=2e-15)

    def intervention_value(coordinate, epsilon):
        tilted_odds = p / (1 - p) * np.exp(epsilon * g[:, :, coordinate])
        tilted = tilted_odds / (1 + tilted_odds)
        ratio = np.prod(np.where(actions, tilted / p, (1 - tilted) / (1 - p)), axis=1)
        return np.dot(mass * ratio, utility)

    step = 1e-4
    derivative = np.array([
        (intervention_value(j, -2 * step) - 8 * intervention_value(j, -step)
         + 8 * intervention_value(j, step) - intervention_value(j, 2 * step)) / (12 * step)
        for j in range(g.shape[2])
    ])
    np.testing.assert_allclose(mass @ direct, derivative, atol=3e-12, rtol=3e-10)
    # Post-start controls must preserve moderation by every starting history.
    starting_history = history[:, start, :2 * start + 1]
    for key in np.unique(starting_history, axis=0):
        selected = np.all(starting_history == key, axis=1)
        np.testing.assert_allclose(
            np.average(augmented[selected], axis=0, weights=mass[selected]),
            np.average(direct[selected], axis=0, weights=mass[selected]), atol=3e-15,
        )
