from fractions import Fraction as F
from itertools import product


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
