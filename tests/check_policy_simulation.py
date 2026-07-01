"""Deterministic numerical checks for the Section 7.4 simulation engine."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "simulation_study"))

from section72_73_common import (  # noqa: E402
    SimConfig,
    exact_recursions,
    make_fold_ids,
    next_burden,
    next_state_prob_scalar,
    reward_prob,
    simulate_dataset,
)
from simulate_section74_pessimistic_policy_improvement import (  # noqa: E402
    crossfit_gradient_contributions,
    tilted_prob,
    value_under_eta,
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
            for action, p_action in (
                (0, 1 - q_eta[state_idx]),
                (1, q_eta[state_idx]),
            ):
                py = float(
                    reward_prob(
                        u + 1,
                        state_arr,
                        np.array([action]),
                        cfg,
                    )[0]
                )
                value += dist[state_idx] * p_action * py * weights[u]
                if u == cfg.horizon - 1:
                    continue
                for y_next, p_y in ((0, 1 - py), (1, py)):
                    p_next = next_state_prob_scalar(
                        u + 1,
                        state,
                        action,
                        y_next,
                        cfg,
                    )
                    burden = next_burden(state[2], action, cfg)
                    next_dist[mapping[(0, y_next, burden)]] += (
                        dist[state_idx] * p_action * p_y * (1 - p_next)
                    )
                    next_dist[mapping[(1, y_next, burden)]] += (
                        dist[state_idx] * p_action * p_y * p_next
                    )
        dist = next_dist
    return float(value)


def main() -> None:
    cfg = SimConfig(
        name="section72_baseline",
        horizon=8,
        burden_max=2,
        initial_state_prob=0.5,
        utility="uniform",
        utility_gamma=1.0,
    )
    exact = exact_recursions(cfg)
    for eta in (
        np.zeros(5),
        np.array([0.08, -0.03, 0.02, -0.01, 0.04]),
        np.array([-0.05, 0.04, -0.02, 0.03, -0.01]),
    ):
        np.testing.assert_allclose(
            value_under_eta(eta, exact, cfg),
            slow_value_under_eta(eta, exact, cfg),
            atol=2e-14,
            rtol=0.0,
        )

    rng = np.random.default_rng(20260701)
    data = simulate_dataset(40, cfg, rng)
    folds = make_fold_ids(40, 5, rng)
    contributions = crossfit_gradient_contributions(
        data,
        cfg,
        exact["weights"],
        folds,
    )
    if contributions.shape != (40, 5):
        raise AssertionError("Unexpected vector-gradient contribution shape")
    if not np.all(np.isfinite(contributions)):
        raise AssertionError("Vector-gradient contributions must be finite")

    print("policy simulation checks passed")


if __name__ == "__main__":
    main()
