from __future__ import annotations

import argparse
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np

from section72_73_common import (
    SimConfig,
    baseline_config,
    clip_prob,
    exact_recursions,
    expit,
    full_utility,
    next_burden,
    next_state_prob_scalar,
    reward_prob,
    simulate_dataset,
    tail_utilities,
    treatment_prob,
    write_csv,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Section 7.4 pessimistic natural-gradient policy-improvement simulation."
    )
    parser.add_argument("--n", type=int, default=300, help="Sample size per replicate.")
    parser.add_argument("--r", type=int, default=200, help="Number of Monte Carlo replicates.")
    parser.add_argument("--seed", type=int, default=20260601, help="Random seed.")
    parser.add_argument("--alpha", type=float, default=0.05, help="Gradient ellipsoid error level.")
    parser.add_argument(
        "--c-grid",
        type=str,
        default="0.002,0.01,0.02",
        help="Comma-separated trust-region radii.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("simulation_study") / "output" / "section74",
        help="Output directory for CSV summaries.",
    )
    return parser.parse_args()


def chi_square_quantile_wilson_hilferty(prob: float, df: int) -> float:
    z = NormalDist().inv_cdf(prob)
    return float(df * (1 - 2 / (9 * df) + z * math.sqrt(2 / (9 * df))) ** 3)


def policy_features(states: np.ndarray, time_idx: int, cfg: SimConfig) -> np.ndarray:
    s = states[:, 0].astype(float)
    lag_y = states[:, 1].astype(float)
    burden = states[:, 2].astype(float) / max(cfg.burden_max, 1)
    time_scaled = np.full(states.shape[0], (time_idx - 1) / max(cfg.horizon - 1, 1), dtype=float)
    return np.column_stack([np.ones(states.shape[0]), s, lag_y, burden, time_scaled])


def tilted_prob(time_idx: int, states: np.ndarray, cfg: SimConfig, eta: np.ndarray) -> np.ndarray:
    p = treatment_prob(time_idx, states, cfg)
    logits = np.log(p / (1 - p)) + policy_features(states, time_idx, cfg) @ eta
    return clip_prob(expit(logits))


def regularize(mat: np.ndarray, ridge: float = 1e-8) -> np.ndarray:
    return mat + ridge * np.eye(mat.shape[0])


def metric_norm(eta: np.ndarray, mat: np.ndarray) -> float:
    return float(eta @ mat @ eta)


def trust_region_update(gamma: np.ndarray, mat: np.ndarray, c_val: float) -> np.ndarray:
    mat_reg = regularize(mat)
    direction = np.linalg.solve(mat_reg, gamma)
    denom = metric_norm(direction, mat_reg)
    if denom <= 0 or not np.isfinite(denom):
        return np.zeros_like(gamma)
    return math.sqrt(c_val / denom) * direction


def lcb_linear(eta: np.ndarray, gamma_hat: np.ndarray, sigma_hat: np.ndarray, n: int, chi_sq: float) -> float:
    var = max(float(eta @ regularize(sigma_hat) @ eta), 0.0)
    return float(eta @ gamma_hat - math.sqrt(chi_sq * var / n))


def candidate_directions(gamma_hat: np.ndarray, mat_hat: np.ndarray, rng: np.random.Generator, draws: int = 2000) -> np.ndarray:
    d = gamma_hat.size
    dirs = [np.eye(d)[j] for j in range(d)] + [-np.eye(d)[j] for j in range(d)]
    plug = trust_region_update(gamma_hat, mat_hat, 1.0)
    if np.linalg.norm(plug) > 0:
        dirs.append(plug / np.linalg.norm(plug))
    random_dirs = rng.normal(size=(draws, d))
    random_dirs /= np.linalg.norm(random_dirs, axis=1, keepdims=True)
    return np.vstack(dirs + [random_dirs])


def pessimistic_update(
    gamma_hat: np.ndarray,
    mat_hat: np.ndarray,
    sigma_hat: np.ndarray,
    n: int,
    chi_sq: float,
    c_val: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, float]:
    best_eta = np.zeros_like(gamma_hat)
    best_lcb = 0.0
    for direction in candidate_directions(gamma_hat, mat_hat, rng):
        denom = metric_norm(direction, mat_hat)
        if denom <= 0 or not np.isfinite(denom):
            continue
        eta = math.sqrt(c_val / denom) * direction
        score = lcb_linear(eta, gamma_hat, sigma_hat, n, chi_sq)
        if score > best_lcb:
            best_eta = eta
            best_lcb = score
    return best_eta, float(best_lcb)


def exact_gradient_metric(exact: dict[str, object], cfg: SimConfig) -> tuple[np.ndarray, np.ndarray]:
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


def value_under_eta(eta: np.ndarray, exact: dict[str, object], cfg: SimConfig) -> float:
    states, mapping = exact["states"], exact["mapping"]
    weights = exact["weights"]
    n_states = len(states)
    dist = np.zeros((cfg.horizon, n_states), dtype=float)
    for state in states:
        if state[1] == 0 and state[2] == 0:
            dist[0, mapping[state]] = cfg.initial_state_prob if state[0] == 1 else 1 - cfg.initial_state_prob
    value = 0.0
    states_arr = np.array(states, dtype=int)
    for u in range(cfg.horizon):
        time_idx = u + 1
        q_eta = tilted_prob(time_idx, states_arr, cfg, eta)
        for state_idx, state in enumerate(states):
            mass = dist[u, state_idx]
            if mass == 0:
                continue
            state_arr = np.array([state], dtype=int)
            for action, p_a in ((1, q_eta[state_idx]), (0, 1 - q_eta[state_idx])):
                py = float(reward_prob(time_idx, state_arr, np.array([action]), cfg)[0])
                value += mass * p_a * py * weights[u]
                if u == cfg.horizon - 1:
                    continue
                for y_next, p_y in ((1, py), (0, 1 - py)):
                    p_next_s = next_state_prob_scalar(time_idx, state, action, y_next, cfg)
                    new_b = next_burden(state[2], action, cfg)
                    dist[u + 1, mapping[(0, y_next, new_b)]] += mass * p_a * p_y * (1 - p_next_s)
                    dist[u + 1, mapping[(1, y_next, new_b)]] += mass * p_a * p_y * p_next_s
    return float(value)


def oracle_q_for_dataset(dataset: dict[str, np.ndarray], exact: dict[str, object], cfg: SimConfig) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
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


def gradient_contributions(dataset: dict[str, np.ndarray], exact: dict[str, object], cfg: SimConfig) -> np.ndarray:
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
        term = (a - p) * (tails[:, u] - q_obs[:, u]) + p * (1 - p) * (q1[:, u] - q0[:, u])
        contrib += feats * term[:, None]
    return contrib


def direct_gradient_contributions(dataset: dict[str, np.ndarray], cfg: SimConfig, weights: np.ndarray) -> np.ndarray:
    n = dataset["states"].shape[0]
    utility = full_utility(dataset["outcomes"], weights)
    score = np.zeros((n, 5), dtype=float)
    for u in range(cfg.horizon):
        feats = policy_features(dataset["states"][:, u, :], u + 1, cfg)
        score += feats * (dataset["actions"][:, u] - dataset["probs"][:, u])[:, None]
    return utility[:, None] * score


def estimate_metric(dataset: dict[str, np.ndarray], cfg: SimConfig) -> np.ndarray:
    mat = np.zeros((5, 5), dtype=float)
    n = dataset["states"].shape[0]
    for u in range(cfg.horizon):
        feats = policy_features(dataset["states"][:, u, :], u + 1, cfg)
        p = dataset["probs"][:, u]
        for i in range(n):
            mat += p[i] * (1 - p[i]) * np.outer(feats[i], feats[i])
    return mat / n


def probability_shift_stats(dataset: dict[str, np.ndarray], cfg: SimConfig, eta: np.ndarray) -> dict[str, float]:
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


def summarise(records: list[dict[str, object]]) -> list[dict[str, object]]:
    keys = sorted({(r["method"], r["c"]) for r in records})
    out = []
    for method, c_val in keys:
        rows = [r for r in records if r["method"] == method and r["c"] == c_val]
        rec = np.array([float(r["recommend"]) for r in rows])
        recommended = [r for r in rows if float(r["recommend"]) > 0]
        pos_given = float("nan")
        if recommended:
            pos_given = float(np.mean([float(r["candidate_linear_improvement"]) > 0 for r in recommended]))
        out.append(
            {
                "method": method,
                "c": c_val,
                "recommend_rate": float(np.mean(rec)),
                "positive_linear_if_recommended": pos_given,
                "mean_lcb": float(np.mean([float(r["lcb"]) for r in rows])),
                "mean_candidate_linear_improvement": float(np.mean([float(r["candidate_linear_improvement"]) for r in rows])),
                "mean_applied_value_gain": float(np.mean([float(r["applied_value_gain"]) for r in rows])),
                "mean_shift_p90": float(np.mean([float(r["shift_p90"]) for r in rows])),
                "ellipsoid_coverage": float(np.mean([float(r["ellipsoid_hit"]) for r in rows])),
            }
        )
    return out


def main() -> None:
    args = parse_args()
    cfg = baseline_config()
    c_grid = [float(x) for x in args.c_grid.split(",") if x.strip()]
    chi_sq = chi_square_quantile_wilson_hilferty(1 - args.alpha, 5)
    exact = exact_recursions(cfg)
    gamma_true, mat_true = exact_gradient_metric(exact, cfg)
    base_value = value_under_eta(np.zeros(5), exact, cfg)

    truth_rows = []
    for c_val in c_grid:
        eta_oracle = trust_region_update(gamma_true, mat_true, c_val)
        truth_rows.append(
            {
                "config": cfg.name,
                "n": args.n,
                "r": args.r,
                "alpha": args.alpha,
                "chi_square_approx": chi_sq,
                "c": c_val,
                "base_value": base_value,
                "oracle_linear_improvement": float(eta_oracle @ gamma_true),
                "oracle_value_gain": value_under_eta(eta_oracle, exact, cfg) - base_value,
                **{f"gamma_{j}": float(gamma_true[j]) for j in range(gamma_true.size)},
            }
        )

    rng = np.random.default_rng(args.seed)
    records: list[dict[str, object]] = []
    for rep in range(args.r):
        rep_rng = np.random.default_rng(rng.integers(1, 2**31 - 1))
        data = simulate_dataset(args.n, cfg, rep_rng)
        contrib = gradient_contributions(data, exact, cfg)
        gamma_hat = np.mean(contrib, axis=0)
        sigma_hat = np.cov(contrib, rowvar=False, ddof=1)
        mat_hat = estimate_metric(data, cfg)
        diff = gamma_true - gamma_hat
        ellipsoid_hit = float(args.n * diff @ np.linalg.solve(regularize(sigma_hat), diff) <= chi_sq)

        for c_val in c_grid:
            methods = {
                "no_update": (np.zeros(5), 0.0, 0.0),
                "oracle": (trust_region_update(gamma_true, mat_true, c_val), float("nan"), 1.0),
                "plugin_ng": (trust_region_update(gamma_hat, mat_hat, c_val), float("nan"), 1.0),
            }
            eta_pess, lcb_pess = pessimistic_update(gamma_hat, mat_hat, sigma_hat, args.n, chi_sq, c_val, rep_rng)
            methods["pessimistic_lcb"] = (eta_pess, lcb_pess, float(lcb_pess > 0))

            for method, (eta_candidate, lcb_val, recommend) in methods.items():
                if math.isnan(lcb_val):
                    lcb_val = lcb_linear(eta_candidate, gamma_hat, sigma_hat, args.n, chi_sq)
                eta_applied = eta_candidate if recommend > 0 else np.zeros(5)
                shifts = probability_shift_stats(data, cfg, eta_applied)
                records.append(
                    {
                        "replicate": rep + 1,
                        "method": method,
                        "c": c_val,
                        "recommend": recommend,
                        "lcb": lcb_val,
                        "candidate_linear_improvement": float(eta_candidate @ gamma_true),
                        "applied_linear_improvement": float(eta_applied @ gamma_true),
                        "candidate_value_gain": value_under_eta(eta_candidate, exact, cfg) - base_value,
                        "applied_value_gain": value_under_eta(eta_applied, exact, cfg) - base_value,
                        "ellipsoid_hit": ellipsoid_hit,
                        **shifts,
                    }
                )

    write_csv(args.out / "section74_truth.csv", truth_rows)
    write_csv(args.out / "section74_replicates.csv", records)
    write_csv(args.out / "section74_summary.csv", summarise(records))


if __name__ == "__main__":
    main()
