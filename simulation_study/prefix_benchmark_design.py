"""Prespecified designs and exact diagnostics for the prefix-control benchmark.

The strong-carryover design represents a persistent beneficial state. Treatment
slightly improves the immediate reward and helps establish or maintain that
state. Its constants were chosen before comparing estimators. The original
Section 7.2 design is unchanged.

All diagnostics here concern starting time 1 and the common direction g = 1.
The efficiency benchmark is the unrestricted-history known-design bound, even
though these data-generating laws happen to have a finite Markov state.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from .section72_73_common import (
    SimConfig,
    efficient_influence_variance,
    exact_recursions,
    next_state_prob_scalar,
    reward_prob,
    state_indexer,
    tail_pseudooutcome,
    transition_rows,
    treatment_prob,
)


def strong_carryover_config(horizon: int = 100) -> SimConfig:
    """A persistent favorable state with treatment probabilities 0.75 or 0.85."""
    if horizon < 1:
        raise ValueError("horizon must be positive")
    return SimConfig(
        name="prefix_strong_carryover",
        horizon=horizon,
        burden_max=2,
        initial_state_prob=0.5,
        utility="uniform",
        utility_gamma=1.0,
    )


def _state_ids(states: np.ndarray, cfg: SimConfig) -> np.ndarray:
    """Indices for the ordering returned by common.all_states."""
    return (2 * states[..., 0] + states[..., 1]) * (cfg.burden_max + 1) + states[..., 2]


@lru_cache(maxsize=16)
def _probability_tables(cfg: SimConfig) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    states, _ = state_indexer(cfg)
    states_array = np.asarray(states, dtype=int)
    p = np.empty((cfg.horizon, len(states)))
    reward = np.empty((cfg.horizon, len(states), 2))
    next_state = np.empty((cfg.horizon, len(states), 2, 2))
    for u in range(cfg.horizon):
        p[u] = treatment_prob(u + 1, states_array, cfg)
        for action in (0, 1):
            reward[u, :, action] = reward_prob(
                u + 1, states_array, np.full(len(states), action, dtype=int), cfg
            )
            for state_idx, state in enumerate(states):
                for outcome in (0, 1):
                    next_state[u, state_idx, action, outcome] = next_state_prob_scalar(
                        u + 1, state, action, outcome, cfg
                    )
    for table in (p, reward, next_state):
        table.setflags(write=False)
    return p, reward, next_state


def simulate_dataset(
    n: int, cfg: SimConfig, rng: np.random.Generator
) -> dict[str, np.ndarray]:
    """Simulate the common DGP using finite-state lookup and vectorized draws.

    This preserves the original action/reward/transition laws, including
    dependence of the next state on the current reward. Only the implementation
    of the participant loop is changed.
    """
    if n < 1 or cfg.horizon < 1:
        raise ValueError("n and horizon must be positive")
    p_table, reward_table, next_table = _probability_tables(cfg)
    states = np.zeros((n, cfg.horizon, 3), dtype=int)
    actions = np.empty((n, cfg.horizon), dtype=int)
    outcomes = np.empty((n, cfg.horizon), dtype=int)
    probs = np.empty((n, cfg.horizon), dtype=float)
    current = np.column_stack(
        (
            rng.binomial(1, cfg.initial_state_prob, size=n),
            np.zeros(n, dtype=int),
            np.zeros(n, dtype=int),
        )
    )
    for u in range(cfg.horizon):
        states[:, u] = current
        ids = _state_ids(current, cfg)
        p = p_table[u, ids]
        action = rng.binomial(1, p)
        outcome = rng.binomial(1, reward_table[u, ids, action])
        actions[:, u] = action
        outcomes[:, u] = outcome
        probs[:, u] = p
        next_s = rng.binomial(1, next_table[u, ids, action, outcome])
        next_b = np.clip(current[:, 2] + 2 * action - 1, 0, cfg.burden_max)
        current = np.column_stack((next_s, outcome, next_b))
    return {"states": states, "actions": actions, "outcomes": outcomes, "probs": probs}


def oracle_prefix_contributions(
    dataset: dict[str, np.ndarray], exact: dict, cfg: SimConfig
) -> tuple[np.ndarray, np.ndarray]:
    """Return the oracle tail pseudo-outcome and its proposed prefix control."""
    ids = _state_ids(dataset["states"], cfg)
    time = np.arange(cfg.horizon)[None, :]
    q0 = exact["q"][time, ids, 0]
    q1 = exact["q"][time, ids, 1]
    q_obs = np.where(dataset["actions"] == 1, q1, q0)
    phi = tail_pseudooutcome(dataset, exact["weights"], (q_obs, q0, q1))
    score = dataset["actions"] - dataset["probs"]
    prefix = np.cumsum(score, axis=1) - score
    control = np.sum(prefix * (q1 - q0) * score, axis=1)
    return phi, control


def exact_prefix_diagnostics(cfg: SimConfig, exact: dict | None = None) -> dict:
    """Compute exact oracle variances via conditional prefix-score moments.

    c2, cf and f2 denote sums of E[sigma_k^2 C_k^2],
    E[sigma_k^2 C_k F_k] and E[sigma_k^2 F_k^2], respectively.
    Here C_k = (sum_{j<k} e_j) delta_k, and F_k is the treatment
    contrast in the expected future policy-score return.

    Tail variance = V_K + c2 + 2 cf + f2; unit prefix-corrected
    variance = V_K + f2. The population coefficient minimizes
    Var(phi - lambda Z), restricted to [0, 1] for the clipped result.
    """
    if exact is None:
        exact = exact_recursions(cfg)
    states, mapping = exact["states"], exact["mapping"]
    q, score_value = exact["q"], exact["score_value"]
    mass = np.array(exact["dist"][0], copy=True)
    first = np.zeros(len(states))
    second = np.zeros(len(states))
    by_time = []
    for u in range(cfg.horizon):
        next_mass = np.zeros_like(mass)
        next_first = np.zeros_like(first)
        next_second = np.zeros_like(second)
        c2 = cf = f2 = 0.0
        for idx, state in enumerate(states):
            if mass[idx] == 0:
                continue
            p = float(treatment_prob(u + 1, np.array([state]), cfg)[0])
            sigma2 = p * (1 - p)
            delta = q[u, idx, 1] - q[u, idx, 0]
            rows = {a: transition_rows(u + 1, state, a, cfg) for a in (0, 1)}
            future = {
                a: sum(
                    prob * score_value[u + 1, mapping[next_state]]
                    for prob, _, next_state in rows[a]
                )
                for a in (0, 1)
            }
            f = future[1] - future[0]
            c2 += sigma2 * delta**2 * second[idx]
            cf += sigma2 * delta * f * first[idx]
            f2 += sigma2 * f**2 * mass[idx]
            for action, action_prob in ((0, 1 - p), (1, p)):
                e = action - p
                for probability, _, next_state in rows[action]:
                    next_idx = mapping[next_state]
                    weight = action_prob * probability
                    next_mass[next_idx] += weight * mass[idx]
                    next_first[next_idx] += weight * (first[idx] + e * mass[idx])
                    next_second[next_idx] += weight * (
                        second[idx] + 2 * e * first[idx] + e**2 * mass[idx]
                    )
        by_time.append({"time": u + 1, "c2": float(c2), "cf": float(cf), "f2": float(f2)})
        mass, first, second = next_mass, next_first, next_second
    c2, cf, f2 = (sum(row[key] for row in by_time) for key in ("c2", "cf", "f2"))
    efficient = efficient_influence_variance(exact, cfg)
    raw = (c2 + cf) / c2 if c2 > 0 else 0.0
    coefficient = float(np.clip(raw, 0, 1))
    clipped = efficient + (1 - coefficient)**2 * c2 + 2 * (1 - coefficient) * cf + f2
    return {
        "theta": float(exact["theta"]),
        "c2": float(c2),
        "cf": float(cf),
        "f2": float(f2),
        "efficient_variance": float(efficient),
        "oracle_tail_variance": float(efficient + c2 + 2 * cf + f2),
        "oracle_prefix_variance": float(efficient + f2),
        "oracle_lambda_raw": float(raw),
        "oracle_lambda_clipped": coefficient,
        "oracle_clipped_variance": float(clipped),
        "by_time": by_time,
    }
