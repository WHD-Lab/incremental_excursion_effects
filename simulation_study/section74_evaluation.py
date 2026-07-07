"""Section 7.4 value evaluation and gradient pseudo-outcomes.

This module owns the in-memory evaluation seam for pessimistic policy
improvement: exact finite-state value recursion, exact gradient/metric
calculation, gradient pseudo-outcomes, empirical metric estimation, and
treatment-probability shift summaries. Monte Carlo orchestration and artifact
writing stay in ``simulate_section74_pessimistic_policy_improvement.py``.
"""

from __future__ import annotations

import numpy as np

if __package__:
    from .section74_policy import policy_features, tilted_prob
    from .section72_73_common import (
        SimConfig,
        crossfit_tail_predictions,
        full_utility,
        next_burden,
        next_state_prob_scalar,
        reward_prob,
        tail_utilities,
        treatment_prob,
    )
else:
    from section74_policy import policy_features, tilted_prob
    from section72_73_common import (
        SimConfig,
        crossfit_tail_predictions,
        full_utility,
        next_burden,
        next_state_prob_scalar,
        reward_prob,
        tail_utilities,
        treatment_prob,
    )


def exact_gradient_metric(
    exact: dict[str, object], cfg: SimConfig
) -> tuple[np.ndarray, np.ndarray]:
    """Exact policy-gradient vector and randomized-design metric."""
    states = exact["states"]
    dist = exact["dist"]
    q = exact["q"]
    gamma = np.zeros(5, dtype=float)
    mat = np.zeros((5, 5), dtype=float)
    for u in range(cfg.horizon):
        time_idx = u + 1
        states_arr = np.array(states, dtype=int)
        p = treatment_prob(time_idx, states_arr, cfg)
        feats = policy_features(states_arr, time_idx, cfg)
        contrasts = q[u, :, 1] - q[u, :, 0]
        weights = dist[u, :] * p * (1 - p)
        gamma += np.sum(weights[:, None] * feats * contrasts[:, None], axis=0)
        for j in range(len(states)):
            mat += weights[j] * np.outer(feats[j], feats[j])
    return gamma, mat


def policy_value_components(
    exact: dict[str, object],
    cfg: SimConfig,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Precompute exact value recursion pieces for repeated eta evaluation."""
    states, mapping = exact["states"], exact["mapping"]
    n_states = len(states)
    initial_dist = np.zeros(n_states, dtype=float)
    for state in states:
        if state[1] == 0 and state[2] == 0:
            initial_dist[mapping[state]] = (
                cfg.initial_state_prob if state[0] == 1 else 1 - cfg.initial_state_prob
            )
    reward = np.zeros((cfg.horizon, n_states, 2), dtype=float)
    transition = np.zeros(
        (max(cfg.horizon - 1, 0), n_states, 2, n_states),
        dtype=float,
    )
    states_arr = np.array(states, dtype=int)
    for u in range(cfg.horizon):
        time_idx = u + 1
        for action in (0, 1):
            reward[u, :, action] = reward_prob(
                time_idx,
                states_arr,
                np.full(n_states, action, dtype=int),
                cfg,
            )
        if u == cfg.horizon - 1:
            continue
        for state_idx, state in enumerate(states):
            for action in (0, 1):
                py = reward[u, state_idx, action]
                for y_next, p_y in ((1, py), (0, 1 - py)):
                    p_next_s = next_state_prob_scalar(
                        time_idx, state, action, y_next, cfg
                    )
                    new_b = next_burden(state[2], action, cfg)
                    transition[u, state_idx, action, mapping[(0, y_next, new_b)]] += (
                        p_y * (1 - p_next_s)
                    )
                    transition[u, state_idx, action, mapping[(1, y_next, new_b)]] += (
                        p_y * p_next_s
                    )
    return initial_dist, reward, transition


def value_under_eta(eta: np.ndarray, exact: dict[str, object], cfg: SimConfig) -> float:
    """Exact finite-state value of the tilted policy indexed by eta."""
    if "_policy_value_components" not in exact:
        exact["_policy_value_components"] = policy_value_components(exact, cfg)
    initial_dist, reward, transition = exact["_policy_value_components"]
    states_arr = np.array(exact["states"], dtype=int)
    weights = exact["weights"]
    dist = initial_dist.copy()
    value = 0.0
    for u in range(cfg.horizon):
        q_eta = tilted_prob(u + 1, states_arr, cfg, eta)
        expected_reward = (1 - q_eta) * reward[u, :, 0] + q_eta * reward[u, :, 1]
        value += weights[u] * float(dist @ expected_reward)
        if u < cfg.horizon - 1:
            transition_eta = (
                (1 - q_eta)[:, None] * transition[u, :, 0, :]
                + q_eta[:, None] * transition[u, :, 1, :]
            )
            dist = dist @ transition_eta
    return float(value)


def oracle_q_for_dataset(
    dataset: dict[str, np.ndarray], exact: dict[str, object], cfg: SimConfig
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n = dataset["states"].shape[0]
    q_obs = np.zeros((n, cfg.horizon), dtype=float)
    q0 = np.zeros((n, cfg.horizon), dtype=float)
    q1 = np.zeros((n, cfg.horizon), dtype=float)
    mapping = exact["mapping"]
    q_table = exact["q"]
    for u in range(cfg.horizon):
        for i in range(n):
            idx = mapping[tuple(int(x) for x in dataset["states"][i, u, :])]
            q0[i, u] = q_table[u, idx, 0]
            q1[i, u] = q_table[u, idx, 1]
            q_obs[i, u] = q_table[u, idx, int(dataset["actions"][i, u])]
    return q_obs, q0, q1


def gradient_contributions(
    dataset: dict[str, np.ndarray], exact: dict[str, object], cfg: SimConfig
) -> np.ndarray:
    """Oracle-tail individual gradient pseudo-outcomes."""
    n = dataset["states"].shape[0]
    weights = exact["weights"]
    tails = tail_utilities(dataset["outcomes"], weights)
    q_obs, q0, q1 = oracle_q_for_dataset(dataset, exact, cfg)
    contrib = np.zeros((n, 5), dtype=float)
    for u in range(cfg.horizon):
        time_idx = u + 1
        feats = policy_features(dataset["states"][:, u, :], time_idx, cfg)
        a = dataset["actions"][:, u]
        p = dataset["probs"][:, u]
        term = (a - p) * (tails[:, u] - q_obs[:, u]) + p * (1 - p) * (
            q1[:, u] - q0[:, u]
        )
        contrib += feats * term[:, None]
    return contrib


def crossfit_gradient_contributions(
    dataset: dict[str, np.ndarray],
    cfg: SimConfig,
    weights: np.ndarray,
    fold_ids: np.ndarray,
) -> np.ndarray:
    """Cross-fitted tail-regression individual gradient pseudo-outcomes."""
    tails = tail_utilities(dataset["outcomes"], weights)
    q_obs, q0, q1 = crossfit_tail_predictions(
        dataset,
        weights,
        cfg,
        fold_ids,
    )
    contrib = np.zeros((dataset["states"].shape[0], 5), dtype=float)
    for u in range(cfg.horizon):
        feats = policy_features(dataset["states"][:, u, :], u + 1, cfg)
        a = dataset["actions"][:, u]
        p = dataset["probs"][:, u]
        scalar = (a - p) * (tails[:, u] - q_obs[:, u]) + p * (1 - p) * (
            q1[:, u] - q0[:, u]
        )
        contrib += feats * scalar[:, None]
    return contrib


def direct_gradient_contributions(
    dataset: dict[str, np.ndarray], cfg: SimConfig, weights: np.ndarray
) -> np.ndarray:
    """Direct-score individual gradient contributions."""
    n = dataset["states"].shape[0]
    utility = full_utility(dataset["outcomes"], weights)
    score = np.zeros((n, 5), dtype=float)
    for u in range(cfg.horizon):
        feats = policy_features(dataset["states"][:, u, :], u + 1, cfg)
        score += feats * (dataset["actions"][:, u] - dataset["probs"][:, u])[:, None]
    return utility[:, None] * score


def estimate_metric(dataset: dict[str, np.ndarray], cfg: SimConfig) -> np.ndarray:
    """Empirical randomized-design metric for the policy-feature class."""
    mat = np.zeros((5, 5), dtype=float)
    n = dataset["states"].shape[0]
    for u in range(cfg.horizon):
        feats = policy_features(dataset["states"][:, u, :], u + 1, cfg)
        p = dataset["probs"][:, u]
        for i in range(n):
            mat += p[i] * (1 - p[i]) * np.outer(feats[i], feats[i])
    return mat / n


def probability_shift_stats(
    dataset: dict[str, np.ndarray], cfg: SimConfig, eta: np.ndarray
) -> dict[str, float]:
    """Summarize absolute treatment-probability shifts induced by eta."""
    shifts = []
    for u in range(cfg.horizon):
        states_u = dataset["states"][:, u, :]
        p = dataset["probs"][:, u]
        q = tilted_prob(u + 1, states_u, cfg, eta)
        shifts.extend(np.abs(q - p))
    arr = np.array(shifts, dtype=float)
    return {
        "shift_mean": float(np.mean(arr)),
        "shift_median": float(np.median(arr)),
        "shift_p90": float(np.quantile(arr, 0.90)),
        "shift_max": float(np.max(arr)),
    }
