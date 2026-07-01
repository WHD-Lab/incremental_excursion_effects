#!/usr/bin/env python3
"""Exact finite-state checks for the longitudinal canonical gradient.

The calculations use fractions, so every assertion is exact rather than a
Monte Carlo approximation.
"""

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
    # There are no baseline covariates or time-1-to-time-2 covariates:
    # H1 is empty, H2=(A1), and H3=(A1,A2,U).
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


def deterministic_counterexample():
    rows = [((a1, a2, a1 * a2), QUARTER) for a1, a2 in product((0, 1), repeat=2)]
    theta, corrected = canonical_gradient(rows)

    def old_candidate(state):
        a1, a2, outcome = state
        m1 = F(a1, 2)
        m2 = F(a1 * a2)
        coordinate_1 = (a1 - HALF) * (outcome - m1) + QUARTER * HALF
        coordinate_2 = (a2 - HALF) * (outcome - m2) + QUARTER * a1
        return coordinate_1 + coordinate_2 - theta

    old_inner_product = expectation(
        rows, lambda state: old_candidate(state) * (state[1] - HALF)
    )
    corrected_inner_products = [
        expectation(rows, lambda state, j=j: corrected(state) * (state[j] - HALF))
        for j in (0, 1)
    ]

    assert theta == F(1, 4)
    assert old_inner_product == F(1, 16)
    assert all(corrected(state) == 0 for state, _ in rows)
    assert corrected_inner_products == [F(0), F(0)]
    return theta, old_inner_product, corrected_inner_products


def interior_bernoulli_check():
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

    old_inner_product = expectation(
        rows, lambda state: old_candidate(state) * (state[1] - HALF)
    )
    corrected_inner_products = [
        expectation(rows, lambda state, j=j: corrected(state) * (state[j] - HALF))
        for j in (0, 1)
    ]

    def closed_form(state):
        a1, a2, outcome = state
        outcome_mean = F(1, 5) + F(2, 5) * a1 * a2
        return (outcome - outcome_mean) * ((a1 - HALF) + (a2 - HALF))

    assert theta == F(1, 10)
    assert old_inner_product == F(1, 40)
    assert all(corrected(state) == closed_form(state) for state, _ in rows)
    assert corrected_inner_products == [F(0), F(0)]
    return theta, old_inner_product, corrected_inner_products


if __name__ == "__main__":
    deterministic = deterministic_counterexample()
    interior = interior_bernoulli_check()
    print(
        "deterministic:",
        f"theta={deterministic[0]},",
        f"old <D,Z2>={deterministic[1]},",
        f"new <D,(Z1,Z2)>={deterministic[2]}",
    )
    print(
        "interior Bernoulli:",
        f"theta={interior[0]},",
        f"old <D,Z2>={interior[1]},",
        f"new <D,(Z1,Z2)>={interior[2]}",
    )
    print("all exact finite-state efficiency checks passed")
