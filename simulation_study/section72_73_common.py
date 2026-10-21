from __future__ import annotations

import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class SimConfig:
    name: str
    horizon: int
    burden_max: int
    initial_state_prob: float
    utility: str
    utility_gamma: float


def expit(x: np.ndarray | float) -> np.ndarray | float:
    return 1.0 / (1.0 + np.exp(-x))


def clip_prob(x: np.ndarray | float) -> np.ndarray | float:
    return np.clip(x, 1e-6, 1 - 1e-6)


def baseline_config() -> SimConfig:
    return SimConfig(
        name="section72_baseline",
        horizon=100,
        burden_max=2,
        initial_state_prob=0.5,
        utility="uniform",
        utility_gamma=1.0,
    )


def null_gradient_config() -> SimConfig:
    """Section 7.4 null design with no action effect on future utility."""
    return SimConfig(
        name="section74_null_gradient",
        horizon=100,
        burden_max=2,
        initial_state_prob=0.5,
        utility="uniform",
        utility_gamma=1.0,
    )


def harder_config() -> SimConfig:
    return SimConfig(
        name="section73_long_horizon",
        horizon=100,
        burden_max=4,
        initial_state_prob=0.5,
        utility="geometric",
        utility_gamma=0.97,
    )


def all_states(cfg: SimConfig) -> list[tuple[int, int, int]]:
    return [
        (s, l, b)
        for s in (0, 1)
        for l in (0, 1)
        for b in range(cfg.burden_max + 1)
    ]


def utility_weights(cfg: SimConfig) -> np.ndarray:
    if cfg.utility == "uniform":
        w = np.ones(cfg.horizon, dtype=float)
    elif cfg.utility == "geometric":
        w = cfg.utility_gamma ** np.arange(cfg.horizon, dtype=float)
    else:
        raise ValueError(f"Unknown utility type: {cfg.utility}")
    return w / w.sum()


def treatment_prob(time_idx: int, states: np.ndarray, cfg: SimConfig) -> np.ndarray:
    s = states[:, 0]
    b = states[:, 2]
    if cfg.name in {"section72_baseline", "section74_null_gradient"}:
        return np.full(states.shape[0], 0.5, dtype=float)
    if cfg.name == "prefix_strong_carryover":
        return 0.75 + 0.10 * s
    time_scaled = (time_idx - 1) / max(cfg.horizon - 1, 1)
    logits = -0.2 + 0.45 * s - 0.35 * (b >= 2) + 0.25 * time_scaled
    return clip_prob(expit(logits))


def reward_prob(time_idx: int, states: np.ndarray, actions: np.ndarray, cfg: SimConfig) -> np.ndarray:
    s = states[:, 0]
    l = states[:, 1]
    b = states[:, 2]
    if cfg.name == "section74_null_gradient":
        return clip_prob(0.25 + 0.14 * s + 0.08 * l)
    if cfg.name == "prefix_strong_carryover":
        return 0.10 + 0.70 * s + 0.05 * l + 0.02 * actions
    if cfg.name == "section72_baseline":
        mu = (
            0.25
            + 0.14 * s
            + 0.08 * l
            + actions * (0.10 - 0.06 * s + 0.06 * l - 0.04 * (b == cfg.burden_max))
        )
        return clip_prob(mu)
    time_scaled = (time_idx - 1) / max(cfg.horizon - 1, 1)
    logits = (
        -0.8
        + 0.9 * s
        + 0.5 * l
        - 0.25 * b
        + actions * (0.65 - 0.45 * s + 0.35 * l - 0.18 * b + 0.25 * time_scaled)
    )
    return clip_prob(expit(logits))


def next_burden(burden: int, action: int, cfg: SimConfig) -> int:
    if action == 1:
        return min(cfg.burden_max, burden + 1)
    return max(0, burden - 1)


def next_state_prob_scalar(time_idx: int, state: tuple[int, int, int], action: int, y_next: int, cfg: SimConfig) -> float:
    s, _, burden = state
    new_b = next_burden(burden, action, cfg)
    if cfg.name == "section74_null_gradient":
        p = 0.20 + 0.45 * s + 0.18 * y_next
        return float(clip_prob(p))
    if cfg.name == "prefix_strong_carryover":
        return float(0.985 + 0.01 * action if s else 0.005 + 0.03 * action)
    if cfg.name == "section72_baseline":
        p = 0.20 + 0.45 * s + 0.18 * y_next - 0.08 * action + 0.06 * (new_b == 0)
        return float(clip_prob(p))
    time_scaled = time_idx / max(cfg.horizon, 1)
    logits = -1.0 + 1.1 * s + 0.7 * y_next - 0.20 * action - 0.15 * new_b + 0.20 * time_scaled
    return float(clip_prob(expit(logits)))


def transition_rows(
    time_idx: int,
    state: tuple[int, int, int],
    action: int,
    cfg: SimConfig,
) -> list[tuple[float, int, tuple[int, int, int]]]:
    """Enumerate the one-step law of (Y_{t+1}, H_{t+1}) after a fixed action."""
    state_arr = np.array([state], dtype=int)
    py = float(reward_prob(time_idx, state_arr, np.array([action]), cfg)[0])
    rows: list[tuple[float, int, tuple[int, int, int]]] = []
    for y_next, p_y in ((1, py), (0, 1 - py)):
        p_next_s = next_state_prob_scalar(time_idx, state, action, y_next, cfg)
        new_b = next_burden(state[2], action, cfg)
        rows.append((p_y * (1 - p_next_s), y_next, (0, y_next, new_b)))
        rows.append((p_y * p_next_s, y_next, (1, y_next, new_b)))
    return rows


def simulate_dataset(n: int, cfg: SimConfig, rng: np.random.Generator) -> dict[str, np.ndarray]:
    states = np.zeros((n, cfg.horizon, 3), dtype=int)
    actions = np.zeros((n, cfg.horizon), dtype=int)
    outcomes = np.zeros((n, cfg.horizon), dtype=int)
    probs = np.zeros((n, cfg.horizon), dtype=float)

    current_states = np.column_stack(
        [
            rng.binomial(1, cfg.initial_state_prob, size=n).astype(int),
            np.zeros(n, dtype=int),
            np.zeros(n, dtype=int),
        ]
    )

    for u in range(cfg.horizon):
        time_idx = u + 1
        states[:, u, :] = current_states
        p = treatment_prob(time_idx, current_states, cfg)
        a = rng.binomial(1, p).astype(int)
        y = rng.binomial(1, reward_prob(time_idx, current_states, a, cfg)).astype(int)
        probs[:, u] = p
        actions[:, u] = a
        outcomes[:, u] = y

        next_states = np.zeros_like(current_states)
        for i in range(n):
            s, _, burden = current_states[i]
            new_b = next_burden(int(burden), int(a[i]), cfg)
            p_next_s = next_state_prob_scalar(time_idx, tuple(current_states[i]), int(a[i]), int(y[i]), cfg)
            next_s = int(rng.binomial(1, p_next_s))
            next_states[i] = (next_s, int(y[i]), new_b)
        current_states = next_states

    return {
        "states": states,
        "actions": actions,
        "outcomes": outcomes,
        "probs": probs,
    }


def state_indexer(cfg: SimConfig) -> tuple[list[tuple[int, int, int]], dict[tuple[int, int, int], int]]:
    states = all_states(cfg)
    mapping = {state: idx for idx, state in enumerate(states)}
    return states, mapping


def exact_recursions(cfg: SimConfig) -> dict[str, np.ndarray]:
    states, mapping = state_indexer(cfg)
    n_states = len(states)
    weights = utility_weights(cfg)

    q = np.zeros((cfg.horizon, n_states, 2), dtype=float)
    v = np.zeros((cfg.horizon + 1, n_states), dtype=float)
    score_value = np.zeros((cfg.horizon + 1, n_states), dtype=float)
    dist = np.zeros((cfg.horizon, n_states), dtype=float)

    for state in states:
        if state[1] == 0 and state[2] == 0:
            idx = mapping[state]
            dist[0, idx] = cfg.initial_state_prob if state[0] == 1 else 1 - cfg.initial_state_prob

    for u in range(cfg.horizon - 1, -1, -1):
        time_idx = u + 1
        for state in states:
            state_idx = mapping[state]
            state_arr = np.array([state], dtype=int)
            p_obs = float(treatment_prob(time_idx, state_arr, cfg)[0])
            for action in (0, 1):
                total = 0.0
                for transition_prob, y_next, next_state in transition_rows(
                    time_idx, state, action, cfg
                ):
                    next_idx = mapping[next_state]
                    future = v[u + 1, next_idx]
                    total += transition_prob * (weights[u] * y_next + future)
                q[u, state_idx, action] = total
            v[u, state_idx] = p_obs * q[u, state_idx, 1] + (1 - p_obs) * q[u, state_idx, 0]
            score_value[u, state_idx] = (
                p_obs
                * sum(
                    prob
                    * (
                        (1 - p_obs) * (weights[u] * y_next + v[u + 1, mapping[next_state]])
                        + score_value[u + 1, mapping[next_state]]
                    )
                    for prob, y_next, next_state in transition_rows(time_idx, state, 1, cfg)
                )
                + (1 - p_obs)
                * sum(
                    prob
                    * (
                        (0 - p_obs) * (weights[u] * y_next + v[u + 1, mapping[next_state]])
                        + score_value[u + 1, mapping[next_state]]
                    )
                    for prob, y_next, next_state in transition_rows(time_idx, state, 0, cfg)
                )
            )

    for u in range(cfg.horizon - 1):
        time_idx = u + 1
        for state in states:
            state_idx = mapping[state]
            mass = dist[u, state_idx]
            if mass == 0:
                continue
            state_arr = np.array([state], dtype=int)
            p_obs = float(treatment_prob(time_idx, state_arr, cfg)[0])
            for action, p_a in ((1, p_obs), (0, 1 - p_obs)):
                for transition_prob, _, next_state in transition_rows(
                    time_idx, state, action, cfg
                ):
                    dist[u + 1, mapping[next_state]] += mass * p_a * transition_prob

    theta = 0.0
    for u in range(cfg.horizon):
        time_idx = u + 1
        for state in states:
            state_idx = mapping[state]
            mass = dist[u, state_idx]
            if mass == 0:
                continue
            state_arr = np.array([state], dtype=int)
            p_obs = float(treatment_prob(time_idx, state_arr, cfg)[0])
            theta += mass * p_obs * (1 - p_obs) * (q[u, state_idx, 1] - q[u, state_idx, 0])

    return {
        "states": states,
        "mapping": mapping,
        "q": q,
        "v": v,
        "score_value": score_value,
        "dist": dist,
        "theta": float(theta),
        "weights": weights,
    }


def efficient_influence_variance(exact: dict[str, np.ndarray], cfg: SimConfig) -> float:
    """Exact Var(D*) for the common-direction Section 7.2 finite-state design.

    The efficient martingale increments depend on the accumulated treatment
    score but not on the accumulated reward, so the forward pass only tracks
    the first two score-prefix moments within each finite state.
    """
    states = exact["states"]
    mapping = exact["mapping"]
    weights = exact["weights"]
    v = exact["v"]
    score_value = exact["score_value"]
    theta = float(exact["theta"])

    variance = 0.0
    mass = np.zeros(len(states), dtype=float)
    score_sum = np.zeros(len(states), dtype=float)
    score_sq_sum = np.zeros(len(states), dtype=float)
    for state in states:
        if state[1] == 0 and state[2] == 0:
            state_idx = mapping[state]
            state_mass = cfg.initial_state_prob if state[0] == 1 else 1 - cfg.initial_state_prob
            mu_initial = score_value[0, state_idx]
            variance += state_mass * (mu_initial - theta) ** 2
            mass[state_idx] = state_mass

    for u in range(cfg.horizon):
        time_idx = u + 1
        next_mass = np.zeros_like(mass)
        next_score_sum = np.zeros_like(score_sum)
        next_score_sq_sum = np.zeros_like(score_sq_sum)
        for state_idx, state_mass in enumerate(mass):
            if state_mass == 0:
                continue
            state = states[state_idx]
            p_obs = float(treatment_prob(time_idx, np.array([state], dtype=int), cfg)[0])
            for action, action_prob in ((1, p_obs), (0, 1 - p_obs)):
                action_score = action - p_obs
                b_mean = c_mean = b2_mean = bc_mean = c2_mean = 0.0
                for transition_prob, y_next, next_state in transition_rows(
                    time_idx, state, action, cfg
                ):
                    next_idx = mapping[next_state]
                    b_val = float(weights[u]) * y_next + v[u + 1, next_idx]
                    c_val = score_value[u + 1, next_idx]
                    b_mean += transition_prob * b_val
                    c_mean += transition_prob * c_val
                    b2_mean += transition_prob * b_val**2
                    bc_mean += transition_prob * b_val * c_val
                    c2_mean += transition_prob * c_val**2

                    next_mass[next_idx] += state_mass * action_prob * transition_prob
                    next_score_sum[next_idx] += (
                        score_sum[state_idx] + action_score * state_mass
                    ) * action_prob * transition_prob
                    next_score_sq_sum[next_idx] += (
                        score_sq_sum[state_idx]
                        + 2 * action_score * score_sum[state_idx]
                        + action_score**2 * state_mass
                    ) * action_prob * transition_prob

                var_b = max(0.0, b2_mean - b_mean**2)
                cov_bc = bc_mean - b_mean * c_mean
                var_c = max(0.0, c2_mean - c_mean**2)
                shifted_score_sum = score_sum[state_idx] + action_score * state_mass
                shifted_score_sq_sum = (
                    score_sq_sum[state_idx]
                    + 2 * action_score * score_sum[state_idx]
                    + action_score**2 * state_mass
                )
                variance += action_prob * (
                    var_b * shifted_score_sq_sum
                    + 2 * cov_bc * shifted_score_sum
                    + var_c * state_mass
                )
        mass = next_mass
        score_sum = next_score_sum
        score_sq_sum = next_score_sq_sum
    return float(variance)


def full_utility(outcomes: np.ndarray, weights: np.ndarray) -> np.ndarray:
    return outcomes @ weights


def tail_utilities(outcomes: np.ndarray, weights: np.ndarray) -> np.ndarray:
    n, t_horizon = outcomes.shape
    tails = np.zeros((n, t_horizon), dtype=float)
    running = np.zeros(n, dtype=float)
    for u in range(t_horizon - 1, -1, -1):
        running = running + weights[u] * outcomes[:, u]
        tails[:, u] = running
    return tails


def feature_matrix(states: np.ndarray, actions: np.ndarray, time_idx: int, horizon: int) -> np.ndarray:
    s = states[:, 0].astype(float)
    l = states[:, 1].astype(float)
    b = states[:, 2].astype(float)
    a = actions.astype(float)
    t = np.full(states.shape[0], (time_idx - 1) / max(horizon - 1, 1), dtype=float)
    return np.column_stack(
        [
            np.ones(states.shape[0], dtype=float),
            s,
            l,
            b,
            a,
            s * a,
            l * a,
            b * a,
            t,
        ]
    )


def fit_ols(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    return coef


def fit_ridge(x: np.ndarray, y: np.ndarray, penalty: float) -> np.ndarray:
    gram = x.T @ x
    ridge = penalty * np.eye(gram.shape[0], dtype=float)
    ridge[0, 0] = 0.0
    return np.linalg.solve(gram + ridge, x.T @ y)


def make_fold_ids(n: int, n_folds: int, rng: np.random.Generator) -> np.ndarray:
    if n_folds < 2:
        raise ValueError("n_folds must be at least 2")
    if n_folds > n:
        raise ValueError("n_folds cannot exceed the number of individuals")
    fold_ids = np.empty(n, dtype=int)
    fold_ids[rng.permutation(n)] = np.arange(n, dtype=int) % n_folds
    return fold_ids


def predict_ols(
    states: np.ndarray,
    actions: np.ndarray,
    time_idx: int,
    horizon: int,
    coef: np.ndarray,
) -> np.ndarray:
    return feature_matrix(states, actions, time_idx, horizon) @ coef


def oracle_q_for_observed_states(dataset: dict[str, np.ndarray], exact: dict[str, np.ndarray], cfg: SimConfig) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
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


def estimator_direct(dataset: dict[str, np.ndarray], weights: np.ndarray) -> tuple[float, np.ndarray]:
    utility = full_utility(dataset["outcomes"], weights)
    g = np.sum(dataset["actions"] - dataset["probs"], axis=1)
    contrib = utility * g
    return float(np.mean(contrib)), contrib


def estimator_aug_full_crossfit(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    cfg: SimConfig,
    fold_ids: np.ndarray,
) -> tuple[float, np.ndarray]:
    n = dataset["states"].shape[0]
    utility = full_utility(dataset["outcomes"], weights)
    contrib_total = np.zeros(n, dtype=float)
    for fold in np.unique(fold_ids):
        train = fold_ids != fold
        valid = fold_ids == fold
        n_valid = int(np.sum(valid))
        for u in range(cfg.horizon):
            time_idx = u + 1
            coef = fit_ols(
                feature_matrix(
                    dataset["states"][train, u, :],
                    dataset["actions"][train, u],
                    time_idx,
                    cfg.horizon,
                ),
                utility[train],
            )
            states_u = dataset["states"][valid, u, :]
            a_u = dataset["actions"][valid, u]
            p_u = dataset["probs"][valid, u]
            m_obs = predict_ols(states_u, a_u, time_idx, cfg.horizon, coef)
            m0 = predict_ols(
                states_u, np.zeros(n_valid, dtype=int), time_idx, cfg.horizon, coef
            )
            m1 = predict_ols(
                states_u, np.ones(n_valid, dtype=int), time_idx, cfg.horizon, coef
            )
            contrib_total[valid] += (
                (a_u - p_u) * (utility[valid] - m_obs)
                + p_u * (1 - p_u) * (m1 - m0)
            )
    return float(np.mean(contrib_total)), contrib_total


def crossfit_tail_predictions(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    cfg: SimConfig,
    fold_ids: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n = dataset["states"].shape[0]
    q_obs = np.zeros((n, cfg.horizon), dtype=float)
    q0 = np.zeros((n, cfg.horizon), dtype=float)
    q1 = np.zeros((n, cfg.horizon), dtype=float)
    for fold in np.unique(fold_ids):
        train = fold_ids != fold
        valid = fold_ids == fold
        n_train = int(np.sum(train))
        n_valid = int(np.sum(valid))
        v_next_train = np.zeros(n_train, dtype=float)
        for u in range(cfg.horizon - 1, -1, -1):
            time_idx = u + 1
            states_train = dataset["states"][train, u, :]
            actions_train = dataset["actions"][train, u]
            probs_train = dataset["probs"][train, u]
            z_train = weights[u] * dataset["outcomes"][train, u] + v_next_train
            coef = fit_ols(
                feature_matrix(states_train, actions_train, time_idx, cfg.horizon),
                z_train,
            )

            states_valid = dataset["states"][valid, u, :]
            actions_valid = dataset["actions"][valid, u]
            q_obs[valid, u] = predict_ols(
                states_valid, actions_valid, time_idx, cfg.horizon, coef
            )
            q0[valid, u] = predict_ols(
                states_valid, np.zeros(n_valid, dtype=int), time_idx, cfg.horizon, coef
            )
            q1[valid, u] = predict_ols(
                states_valid, np.ones(n_valid, dtype=int), time_idx, cfg.horizon, coef
            )

            q0_train = predict_ols(
                states_train, np.zeros(n_train, dtype=int), time_idx, cfg.horizon, coef
            )
            q1_train = predict_ols(
                states_train, np.ones(n_train, dtype=int), time_idx, cfg.horizon, coef
            )
            v_next_train = probs_train * q1_train + (1 - probs_train) * q0_train
    return q_obs, q0, q1


def estimator_aug_tail_crossfit(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    cfg: SimConfig,
    fold_ids: np.ndarray,
) -> tuple[float, np.ndarray]:
    tails = tail_utilities(dataset["outcomes"], weights)
    q_obs, q0, q1 = crossfit_tail_predictions(dataset, weights, cfg, fold_ids)
    contrib_total = np.sum(
        (dataset["actions"] - dataset["probs"]) * (tails - q_obs)
        + dataset["probs"] * (1 - dataset["probs"]) * (q1 - q0),
        axis=1,
    )
    return float(np.mean(contrib_total)), contrib_total


def _tail_predictions_for_split(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    cfg: SimConfig,
    train: np.ndarray,
    valid: np.ndarray,
) -> tuple[tuple[np.ndarray, np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray, np.ndarray]]:
    n_train = int(np.sum(train))
    n_valid = int(np.sum(valid))
    q_obs_train = np.zeros((n_train, cfg.horizon), dtype=float)
    q0_train_store = np.zeros((n_train, cfg.horizon), dtype=float)
    q1_train_store = np.zeros((n_train, cfg.horizon), dtype=float)
    q_obs_valid = np.zeros((n_valid, cfg.horizon), dtype=float)
    q0_valid = np.zeros((n_valid, cfg.horizon), dtype=float)
    q1_valid = np.zeros((n_valid, cfg.horizon), dtype=float)
    v_next_train = np.zeros(n_train, dtype=float)
    for u in range(cfg.horizon - 1, -1, -1):
        time_idx = u + 1
        states_train = dataset["states"][train, u, :]
        actions_train = dataset["actions"][train, u]
        probs_train = dataset["probs"][train, u]
        z_train = weights[u] * dataset["outcomes"][train, u] + v_next_train
        coef = fit_ols(
            feature_matrix(states_train, actions_train, time_idx, cfg.horizon),
            z_train,
        )

        q_obs_train[:, u] = predict_ols(
            states_train, actions_train, time_idx, cfg.horizon, coef
        )
        q0_train_store[:, u] = predict_ols(
            states_train, np.zeros(n_train, dtype=int), time_idx, cfg.horizon, coef
        )
        q1_train_store[:, u] = predict_ols(
            states_train, np.ones(n_train, dtype=int), time_idx, cfg.horizon, coef
        )

        states_valid = dataset["states"][valid, u, :]
        actions_valid = dataset["actions"][valid, u]
        q_obs_valid[:, u] = predict_ols(
            states_valid, actions_valid, time_idx, cfg.horizon, coef
        )
        q0_valid[:, u] = predict_ols(
            states_valid, np.zeros(n_valid, dtype=int), time_idx, cfg.horizon, coef
        )
        q1_valid[:, u] = predict_ols(
            states_valid, np.ones(n_valid, dtype=int), time_idx, cfg.horizon, coef
        )

        v_next_train = probs_train * q1_train_store[:, u] + (1 - probs_train) * q0_train_store[:, u]
    return (
        (q_obs_train, q0_train_store, q1_train_store),
        (q_obs_valid, q0_valid, q1_valid),
    )


def tail_pseudooutcome(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    predictions: tuple[np.ndarray, np.ndarray, np.ndarray],
) -> np.ndarray:
    tails = tail_utilities(dataset["outcomes"], weights)
    q_obs, q0, q1 = predictions
    return np.sum(
        (dataset["actions"] - dataset["probs"]) * (tails - q_obs)
        + dataset["probs"] * (1 - dataset["probs"]) * (q1 - q0),
        axis=1,
    )


def estimator_tail_control_variate_crossfit(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    cfg: SimConfig,
    fold_ids: np.ndarray,
) -> tuple[float, np.ndarray]:
    contrib_total = np.zeros(dataset["actions"].shape[0], dtype=float)
    for fold in np.unique(fold_ids):
        train = fold_ids != fold
        valid = fold_ids == fold
        train_predictions, valid_predictions = _tail_predictions_for_split(
            dataset, weights, cfg, train, valid
        )
        train_data = {key: value[train] for key, value in dataset.items()}
        valid_data = {key: value[valid] for key, value in dataset.items()}
        phi_train = tail_pseudooutcome(train_data, weights, train_predictions)
        phi_valid = tail_pseudooutcome(valid_data, weights, valid_predictions)

        cv_adjustment = np.zeros(int(np.sum(valid)), dtype=float)
        for u in range(cfg.horizon):
            time_idx = u + 1
            coef = fit_ridge(
                feature_matrix(
                    dataset["states"][train, u, :],
                    dataset["actions"][train, u],
                    time_idx,
                    cfg.horizon,
                ),
                phi_train,
                penalty=25.0,
            )
            states_valid = dataset["states"][valid, u, :]
            n_valid = states_valid.shape[0]
            contrast_valid = (
                predict_ols(
                    states_valid,
                    np.ones(n_valid, dtype=int),
                    time_idx,
                    cfg.horizon,
                    coef,
                )
                - predict_ols(
                    states_valid,
                    np.zeros(n_valid, dtype=int),
                    time_idx,
                    cfg.horizon,
                    coef,
                )
            )
            cv_adjustment += contrast_valid * (
                dataset["actions"][valid, u] - dataset["probs"][valid, u]
            )
        contrib_total[valid] = phi_valid - cv_adjustment
    return float(np.mean(contrib_total)), contrib_total


def estimator_aug_tail_oracle(dataset: dict[str, np.ndarray], exact: dict[str, np.ndarray], weights: np.ndarray, cfg: SimConfig) -> tuple[float, np.ndarray]:
    tails = tail_utilities(dataset["outcomes"], weights)
    q_obs, q0, q1 = oracle_q_for_observed_states(dataset, exact, cfg)
    contrib = np.sum(
        (dataset["actions"] - dataset["probs"]) * (tails - q_obs)
        + dataset["probs"] * (1 - dataset["probs"]) * (q1 - q0),
        axis=1,
    )
    return float(np.mean(contrib)), contrib


def se_from_contrib(contrib: np.ndarray) -> float:
    n = contrib.shape[0]
    return float(np.std(contrib, ddof=1) / math.sqrt(n))


def summarise_replicates(
    records: list[dict[str, float]],
    theta_true: float,
    *,
    efficiency_variance: float | None = None,
    n: int | None = None,
) -> list[dict[str, float | str]]:
    order = [
        "direct",
        "aug_full_crossfit",
        "aug_tail_crossfit",
        "tail_cv_crossfit",
        "aug_tail_oracle",
    ]
    present = {record["estimator"] for record in records}
    estimators = [name for name in order if name in present]
    direct_vals = np.array(
        [r["estimate"] for r in records if r["estimator"] == "direct"],
        dtype=float,
    )
    direct_var = float(np.var(direct_vals, ddof=1)) if direct_vals.size > 1 else float("nan")
    out = []
    for est in estimators:
        vals = np.array([r["estimate"] for r in records if r["estimator"] == est], dtype=float)
        ses = np.array([r["se"] for r in records if r["estimator"] == est], dtype=float)
        covered = np.array([r["covered"] for r in records if r["estimator"] == est], dtype=float)
        mc_sd = float(np.std(vals, ddof=1))
        variance_ratio = float("nan")
        if np.isfinite(direct_var) and direct_var > 0 and vals.size > 1:
            variance_ratio = direct_var / float(np.var(vals, ddof=1))
        eff_ratio = float("nan")
        eff_bound_se = float("nan")
        if (
            efficiency_variance is not None
            and n is not None
            and efficiency_variance > 0
            and vals.size > 1
        ):
            eff_bound_var = efficiency_variance / n
            eff_bound_se = math.sqrt(eff_bound_var)
            eff_ratio = float(np.var(vals, ddof=1) / eff_bound_var)
        out.append(
            {
                "estimator": est,
                "truth": theta_true,
                "mean_estimate": float(np.mean(vals)),
                "bias": float(np.mean(vals) - theta_true),
                "mc_sd": mc_sd,
                "rmse": float(np.sqrt(np.mean((vals - theta_true) ** 2))),
                "mean_se": float(np.mean(ses)),
                "coverage": float(np.mean(covered)),
                "rel_eff_vs_direct": variance_ratio,
                "eff_bound_se": eff_bound_se,
                "var_ratio_vs_eff_bound": eff_ratio,
            }
        )
    return out


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0].keys()),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def write_run_manifest(
    path: Path,
    *,
    script_path: Path,
    command: str,
    parameters: dict[str, object],
    scientific_design: dict[str, object],
    outputs: list[Path],
) -> None:
    manifest = {
        "script": str(script_path),
        "script_sha256": file_sha256(script_path),
        "command": command,
        "git_commit_at_generation": git_commit(),
        "runtime": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "parameters": parameters,
        "scientific_design": scientific_design,
        "outputs": {
            str(output.relative_to(path.parent)): file_sha256(output)
            for output in outputs
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def run_mc(
    n: int,
    r: int,
    seed: int,
    cfg: SimConfig,
    n_folds: int = 5,
) -> tuple[dict[str, object], list[dict[str, float]]]:
    rng = np.random.default_rng(seed)
    exact = exact_recursions(cfg)
    exact["efficiency_variance"] = efficient_influence_variance(exact, cfg)
    weights = exact["weights"]
    records: list[dict[str, float]] = []
    for rep in range(r):
        rep_rng = np.random.default_rng(rng.integers(1, 2**31 - 1))
        data = simulate_dataset(n, cfg, rep_rng)
        fold_ids = make_fold_ids(n, n_folds, rep_rng)
        est_direct, contrib_direct = estimator_direct(data, weights)
        est_full, contrib_full = estimator_aug_full_crossfit(data, weights, cfg, fold_ids)
        est_tail, contrib_tail = estimator_aug_tail_crossfit(data, weights, cfg, fold_ids)
        est_tail_cv, contrib_tail_cv = estimator_tail_control_variate_crossfit(
            data, weights, cfg, fold_ids
        )
        est_oracle, contrib_oracle = estimator_aug_tail_oracle(data, exact, weights, cfg)
        for name, estimate, contrib in (
            ("direct", est_direct, contrib_direct),
            ("aug_full_crossfit", est_full, contrib_full),
            ("aug_tail_crossfit", est_tail, contrib_tail),
            ("tail_cv_crossfit", est_tail_cv, contrib_tail_cv),
            ("aug_tail_oracle", est_oracle, contrib_oracle),
        ):
            se = se_from_contrib(contrib)
            records.append(
                {
                    "replicate": rep + 1,
                    "estimator": name,
                    "estimate": float(estimate),
                    "se": se,
                    "covered": float(abs(estimate - exact["theta"]) <= 1.96 * se),
                }
            )
    return exact, records
