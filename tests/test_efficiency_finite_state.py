from collections import defaultdict
from fractions import Fraction as F
from itertools import product

import numpy as np

from simulation_study.section72_73_common import (
    SimConfig,
    efficient_influence_variance,
    exact_recursions,
    state_indexer,
    transition_rows,
    treatment_prob,
    utility_weights,
)


HALF = F(1, 2)
QUARTER = F(1, 4)


def expectation(rows, value):
    return sum(probability * value(state) for state, probability in rows)


def conditional_mean(rows, value, key):
    numerators = {}
    denominators = {}
    for state, probability in rows:
        group = key(state)
        numerators[group] = numerators.get(group, F(0)) + probability * value(state)
        denominators[group] = denominators.get(group, F(0)) + probability
    return {group: numerators[group] / denominators[group] for group in numerators}


def canonical_gradient(rows):
    """Compute D*=E(R|H1)-theta+sum_k[E(R|H{k+1})-E(R|Hk,Ak)]."""

    def raw_score(state):
        a1, a2, outcome = state
        return outcome * ((a1 - HALF) + (a2 - HALF))

    theta = expectation(rows, raw_score)
    mu1 = theta
    mu2 = conditional_mean(rows, raw_score, lambda s: (s[0],))
    nu1 = conditional_mean(rows, raw_score, lambda s: (s[0],))
    mu3 = conditional_mean(rows, raw_score, lambda s: s)
    nu2 = conditional_mean(rows, raw_score, lambda s: (s[0], s[1]))

    def gradient(state):
        return (
            mu1
            - theta
            + mu2[(state[0],)]
            - nu1[(state[0],)]
            + mu3[state]
            - nu2[(state[0], state[1])]
        )

    return theta, gradient


def deterministic_case():
    rows = [((a1, a2, a1 * a2), QUARTER) for a1, a2 in product((0, 1), repeat=2)]
    theta, corrected = canonical_gradient(rows)

    def old_candidate(state):
        a1, a2, outcome = state
        m1 = F(a1, 2)
        m2 = F(a1 * a2)
        coordinate_1 = (a1 - HALF) * (outcome - m1) + QUARTER * HALF
        coordinate_2 = (a2 - HALF) * (outcome - m2) + QUARTER * a1
        return coordinate_1 + coordinate_2 - theta

    return {
        "rows": rows,
        "theta": theta,
        "old_inner_product": expectation(
            rows, lambda state: old_candidate(state) * (state[1] - HALF)
        ),
        "corrected_values": [corrected(state) for state, _ in rows],
        "corrected_inner_products": [
            expectation(rows, lambda state, j=j: corrected(state) * (state[j] - HALF))
            for j in (0, 1)
        ],
    }


def interior_bernoulli_case():
    rows = []
    for a1, a2 in product((0, 1), repeat=2):
        outcome_mean = F(1, 5) + F(2, 5) * a1 * a2
        rows.append(((a1, a2, 1), QUARTER * outcome_mean))
        rows.append(((a1, a2, 0), QUARTER * (1 - outcome_mean)))

    theta, corrected = canonical_gradient(rows)

    def old_candidate(state):
        a1, a2, outcome = state
        m1 = F(1, 5) + F(1, 5) * a1
        m2 = F(1, 5) + F(2, 5) * a1 * a2
        coordinate_1 = (a1 - HALF) * (outcome - m1) + QUARTER * F(1, 5)
        coordinate_2 = (a2 - HALF) * (outcome - m2) + QUARTER * F(2, 5) * a1
        return coordinate_1 + coordinate_2 - theta

    def closed_form(state):
        a1, a2, outcome = state
        outcome_mean = F(1, 5) + F(2, 5) * a1 * a2
        return (outcome - outcome_mean) * ((a1 - HALF) + (a2 - HALF))

    return {
        "rows": rows,
        "theta": theta,
        "old_inner_product": expectation(
            rows, lambda state: old_candidate(state) * (state[1] - HALF)
        ),
        "corrected_values": [corrected(state) for state, _ in rows],
        "closed_form_values": [closed_form(state) for state, _ in rows],
        "corrected_inner_products": [
            expectation(rows, lambda state, j=j: corrected(state) * (state[j] - HALF))
            for j in (0, 1)
        ],
    }


def test_deterministic_counterexample_exposes_old_candidate_bias():
    case = deterministic_case()

    assert case["theta"] == F(1, 4)
    assert case["old_inner_product"] == F(1, 16)


def test_deterministic_corrected_gradient_is_zero_and_orthogonal():
    case = deterministic_case()

    assert case["corrected_values"] == [F(0), F(0), F(0), F(0)]
    assert case["corrected_inner_products"] == [F(0), F(0)]


def test_interior_bernoulli_counterexample_exposes_old_candidate_bias():
    case = interior_bernoulli_case()

    assert case["theta"] == F(1, 10)
    assert case["old_inner_product"] == F(1, 40)


def test_interior_bernoulli_corrected_gradient_matches_closed_form():
    case = interior_bernoulli_case()

    assert case["corrected_values"] == case["closed_form_values"]
    assert case["corrected_inner_products"] == [F(0), F(0)]


def test_section72_efficient_variance_matches_brute_force_eif():
    cfg = SimConfig(
        name="section72_baseline",
        horizon=3,
        burden_max=2,
        initial_state_prob=0.5,
        utility="uniform",
        utility_gamma=1.0,
    )
    exact = exact_recursions(cfg)
    fast = efficient_influence_variance(exact, cfg)
    states, _ = state_indexer(cfg)
    weights = utility_weights(cfg)
    rows = []

    def recurse(time_idx, state, probability, actions, outcomes, history_states):
        if time_idx > cfg.horizon:
            utility = sum(weight * outcome for weight, outcome in zip(weights, outcomes))
            score = 0.0
            for k, (history_state, action) in enumerate(
                zip(history_states, actions), start=1
            ):
                p = float(treatment_prob(k, np.array([history_state], dtype=int), cfg)[0])
                score += action - p
            rows.append(
                (
                    tuple(history_states),
                    tuple(actions),
                    tuple(outcomes),
                    probability,
                    utility * score,
                )
            )
            return

        p = float(treatment_prob(time_idx, np.array([state], dtype=int), cfg)[0])
        for action, action_prob in ((1, p), (0, 1 - p)):
            for transition_prob, outcome, next_state in transition_rows(
                time_idx, state, action, cfg
            ):
                recurse(
                    time_idx + 1,
                    next_state,
                    probability * action_prob * transition_prob,
                    actions + [action],
                    outcomes + [outcome],
                    history_states + [state],
                )

    for initial_state in states:
        if initial_state[1] == 0 and initial_state[2] == 0:
            mass = (
                cfg.initial_state_prob
                if initial_state[0] == 1
                else 1 - cfg.initial_state_prob
            )
            recurse(1, initial_state, mass, [], [], [])

    theta = sum(probability * raw_score for *_, probability, raw_score in rows)
    mu_1_num = defaultdict(float)
    mu_1_den = defaultdict(float)
    nu_num = [defaultdict(float) for _ in range(cfg.horizon)]
    nu_den = [defaultdict(float) for _ in range(cfg.horizon)]
    mu_next_num = [defaultdict(float) for _ in range(cfg.horizon)]
    mu_next_den = [defaultdict(float) for _ in range(cfg.horizon)]

    for history_states, actions, outcomes, probability, raw_score in rows:
        initial_key = (history_states[0],)
        mu_1_num[initial_key] += probability * raw_score
        mu_1_den[initial_key] += probability
        for k in range(cfg.horizon):
            history_action_key = (history_states[: k + 1], actions[: k + 1])
            if k + 1 < cfg.horizon:
                next_history_key = (
                    history_states[: k + 2],
                    actions[: k + 1],
                    outcomes[: k + 1],
                )
            else:
                next_history_key = (history_states, actions, outcomes)
            nu_num[k][history_action_key] += probability * raw_score
            nu_den[k][history_action_key] += probability
            mu_next_num[k][next_history_key] += probability * raw_score
            mu_next_den[k][next_history_key] += probability

    mu_1 = {key: mu_1_num[key] / mu_1_den[key] for key in mu_1_num}
    nu = [
        {key: nu_num[k][key] / nu_den[k][key] for key in nu_num[k]}
        for k in range(cfg.horizon)
    ]
    mu_next = [
        {key: mu_next_num[k][key] / mu_next_den[k][key] for key in mu_next_num[k]}
        for k in range(cfg.horizon)
    ]

    brute = 0.0
    for history_states, actions, outcomes, probability, _ in rows:
        gradient = mu_1[(history_states[0],)] - theta
        for k in range(cfg.horizon):
            history_action_key = (history_states[: k + 1], actions[: k + 1])
            if k + 1 < cfg.horizon:
                next_history_key = (
                    history_states[: k + 2],
                    actions[: k + 1],
                    outcomes[: k + 1],
                )
            else:
                next_history_key = (history_states, actions, outcomes)
            gradient += mu_next[k][next_history_key] - nu[k][history_action_key]
        brute += probability * gradient**2

    np.testing.assert_allclose(fast, brute, atol=1e-12, rtol=1e-12)
