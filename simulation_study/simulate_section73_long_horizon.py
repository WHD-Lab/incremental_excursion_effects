from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shlex
from dataclasses import dataclass
from pathlib import Path

import numpy as np

if __package__:
    from .section72_73_common import (
        clip_prob,
        expit,
        fit_ols,
        make_fold_ids,
        se_from_contrib,
        write_csv,
        write_run_manifest,
    )
else:
    from section72_73_common import (
        clip_prob,
        expit,
        fit_ols,
        make_fold_ids,
        se_from_contrib,
        write_csv,
        write_run_manifest,
    )

from incremental_effects.continuation import crossfit_continuation
from incremental_effects.inference import interval_covers
from incremental_effects.scores import (
    augmented_contributions,
    direct_contributions,
    tail_utilities,
)

@dataclass(frozen=True)
class OmittedModeratorConfig:
    name: str = "section73_omitted_moderators"
    horizon: int = 100
    burden_max: int = 3
    utility_gamma: float = 0.98


DENOMINATOR_TOL = 1e-12
NET_RATIO_MIN_MOVE_FRACTION = 0.10


def utility_weights(cfg: OmittedModeratorConfig) -> np.ndarray:
    weights = cfg.utility_gamma ** np.arange(cfg.horizon, dtype=float)
    return weights / weights.sum()


def all_states(cfg: OmittedModeratorConfig) -> list[tuple[int, int, int, int, int]]:
    return [
        (s1, s2, s3, lag_y, burden)
        for s1 in (0, 1)
        for s2 in (0, 1)
        for s3 in (0, 1)
        for lag_y in (0, 1)
        for burden in range(cfg.burden_max + 1)
    ]


def treatment_prob(states: np.ndarray) -> np.ndarray:
    s1 = states[:, 0]
    return clip_prob(expit(-0.5 + 1.0 * s1))


def treatment_effect(states: np.ndarray, time_idx: int, cfg: OmittedModeratorConfig) -> np.ndarray:
    s1 = states[:, 0]
    s2 = states[:, 1]
    s3 = states[:, 2]
    lag_y = states[:, 3]
    burden = states[:, 4]
    time_scaled = (time_idx - 1) / max(cfg.horizon - 1, 1)
    return (
        0.12
        + 0.05 * s1
        + 0.65 * s2
        + 0.00 * s3
        + 0.08 * lag_y
        - 0.10 * burden
        + 0.10 * time_scaled
    )


def reward_prob(time_idx: int, states: np.ndarray, actions: np.ndarray, cfg: OmittedModeratorConfig) -> np.ndarray:
    s1 = states[:, 0]
    s2 = states[:, 1]
    lag_y = states[:, 3]
    burden = states[:, 4]
    time_scaled = (time_idx - 1) / max(cfg.horizon - 1, 1)
    logits = (
        -1.15
        + 0.55 * s1
        + 0.40 * s2
        + 0.55 * lag_y
        - 0.22 * burden
        + 0.15 * time_scaled
        + actions * treatment_effect(states, time_idx, cfg)
    )
    return clip_prob(expit(logits))


def next_burden(burden: int, action: int, cfg: OmittedModeratorConfig) -> int:
    if action == 1:
        return min(cfg.burden_max, burden + 1)
    return max(0, burden - 1)


def next_state_probs(
    time_idx: int,
    state: tuple[int, int, int, int, int],
    action: int,
    y_next: int,
    cfg: OmittedModeratorConfig,
) -> tuple[float, float, float]:
    s1, s2, _, _, burden = state
    new_burden = next_burden(burden, action, cfg)
    p1 = clip_prob(expit(-0.35 + 1.10 * s1 + 0.40 * y_next - 0.25 * action - 0.12 * new_burden))
    p2 = clip_prob(expit(-0.45 + 0.95 * s2 + 0.55 * y_next + 0.15 * s1 - 0.08 * action))
    p3 = 0.5
    return float(p1), float(p2), float(p3)


def simulate_dataset(n: int, cfg: OmittedModeratorConfig, rng: np.random.Generator) -> dict[str, np.ndarray]:
    states = np.zeros((n, cfg.horizon, 5), dtype=int)
    actions = np.zeros((n, cfg.horizon), dtype=int)
    outcomes = np.zeros((n, cfg.horizon), dtype=int)
    probs = np.zeros((n, cfg.horizon), dtype=float)

    current_states = np.column_stack(
        [
            rng.binomial(1, 0.5, size=n).astype(int),
            rng.binomial(1, 0.5, size=n).astype(int),
            rng.binomial(1, 0.5, size=n).astype(int),
            np.zeros(n, dtype=int),
            np.zeros(n, dtype=int),
        ]
    )

    for u in range(cfg.horizon):
        time_idx = u + 1
        states[:, u, :] = current_states
        p = treatment_prob(current_states)
        a = rng.binomial(1, p).astype(int)
        y = rng.binomial(1, reward_prob(time_idx, current_states, a, cfg)).astype(int)
        probs[:, u] = p
        actions[:, u] = a
        outcomes[:, u] = y

        next_states = np.zeros_like(current_states)
        for i in range(n):
            probs_next = next_state_probs(time_idx, tuple(int(x) for x in current_states[i]), int(a[i]), int(y[i]), cfg)
            next_s1 = int(rng.binomial(1, probs_next[0]))
            next_s2 = int(rng.binomial(1, probs_next[1]))
            next_s3 = int(rng.binomial(1, probs_next[2]))
            next_states[i] = (
                next_s1,
                next_s2,
                next_s3,
                int(y[i]),
                next_burden(int(current_states[i, 4]), int(a[i]), cfg),
            )
        current_states = next_states

    return {
        "states": states,
        "actions": actions,
        "outcomes": outcomes,
        "probs": probs,
    }


def state_indexer(
    cfg: OmittedModeratorConfig,
) -> tuple[list[tuple[int, int, int, int, int]], dict[tuple[int, int, int, int, int], int]]:
    states = all_states(cfg)
    mapping = {state: idx for idx, state in enumerate(states)}
    return states, mapping


def exact_recursions(cfg: OmittedModeratorConfig) -> dict[str, object]:
    states, mapping = state_indexer(cfg)
    n_states = len(states)
    weights = utility_weights(cfg)

    q = np.zeros((cfg.horizon, n_states, 2), dtype=float)
    v = np.zeros((cfg.horizon + 1, n_states), dtype=float)
    dist = np.zeros((cfg.horizon, n_states), dtype=float)

    for state in states:
        if state[3] == 0 and state[4] == 0:
            dist[0, mapping[state]] = 0.125

    for u in range(cfg.horizon - 1, -1, -1):
        time_idx = u + 1
        for state in states:
            state_idx = mapping[state]
            state_arr = np.array([state], dtype=int)
            p_obs = float(treatment_prob(state_arr)[0])
            for action in (0, 1):
                py = float(reward_prob(time_idx, state_arr, np.array([action]), cfg)[0])
                total = 0.0
                for y_next, p_y in ((1, py), (0, 1 - py)):
                    p1, p2, p3 = next_state_probs(time_idx, state, action, y_next, cfg)
                    new_burden = next_burden(state[4], action, cfg)
                    future = 0.0
                    for next_s1, w1 in ((0, 1 - p1), (1, p1)):
                        for next_s2, w2 in ((0, 1 - p2), (1, p2)):
                            for next_s3, w3 in ((0, 1 - p3), (1, p3)):
                                next_idx = mapping[(next_s1, next_s2, next_s3, y_next, new_burden)]
                                future += w1 * w2 * w3 * v[u + 1, next_idx]
                    total += p_y * (weights[u] * y_next + future)
                q[u, state_idx, action] = total
            v[u, state_idx] = p_obs * q[u, state_idx, 1] + (1 - p_obs) * q[u, state_idx, 0]

    for u in range(cfg.horizon - 1):
        time_idx = u + 1
        for state in states:
            state_idx = mapping[state]
            mass = dist[u, state_idx]
            if mass == 0:
                continue
            state_arr = np.array([state], dtype=int)
            p_obs = float(treatment_prob(state_arr)[0])
            for action, p_a in ((1, p_obs), (0, 1 - p_obs)):
                py = float(reward_prob(time_idx, state_arr, np.array([action]), cfg)[0])
                for y_next, p_y in ((1, py), (0, 1 - py)):
                    p1, p2, p3 = next_state_probs(time_idx, state, action, y_next, cfg)
                    new_burden = next_burden(state[4], action, cfg)
                    for next_s1, w1 in ((0, 1 - p1), (1, p1)):
                        for next_s2, w2 in ((0, 1 - p2), (1, p2)):
                            for next_s3, w3 in ((0, 1 - p3), (1, p3)):
                                next_idx = mapping[(next_s1, next_s2, next_s3, y_next, new_burden)]
                                dist[u + 1, next_idx] += mass * p_a * p_y * w1 * w2 * w3

    directions = {
        "g_s2": np.array([2 * state[1] - 1 for state in states], dtype=float),
        "g_s3": np.array([2 * state[2] - 1 for state in states], dtype=float),
    }
    truths: dict[str, float] = {}
    standardizations: dict[str, dict[str, float]] = {}
    for label, g_values in directions.items():
        theta = 0.0
        d_net = 0.0
        d_pos = 0.0
        d_neg = 0.0
        kl_sq = 0.0
        for u in range(cfg.horizon):
            time_idx = u + 1
            for state in states:
                state_idx = mapping[state]
                mass = dist[u, state_idx]
                if mass == 0:
                    continue
                p_obs = float(treatment_prob(np.array([state], dtype=int))[0])
                g_val = float(g_values[state_idx])
                weight = p_obs * (1 - p_obs)
                theta += mass * g_val * weight * (q[u, state_idx, 1] - q[u, state_idx, 0])
                d_net += mass * weight * g_val
                d_pos += mass * weight * max(g_val, 0.0)
                d_neg += mass * weight * max(-g_val, 0.0)
                kl_sq += mass * weight * g_val**2
        truths[label] = float(theta)
        d_move = d_pos + d_neg
        kl_norm = float(np.sqrt(kl_sq))
        standardizations[label] = {
            "d_net": float(d_net),
            "d_pos": float(d_pos),
            "d_neg": float(d_neg),
            "d_move": float(d_move),
            "kl_norm": kl_norm,
            "theta_per_net": float(theta / d_net) if abs(d_net) > 1e-12 else float("nan"),
            "theta_per_move": float(theta / d_move) if d_move > 0 else float("nan"),
            "theta_per_kl": float(theta / kl_norm) if kl_norm > 0 else float("nan"),
        }

    return {
        "states": states,
        "mapping": mapping,
        "q": q,
        "dist": dist,
        "weights": weights,
        "truths": truths,
        "standardizations": standardizations,
    }


def full_utility(outcomes: np.ndarray, weights: np.ndarray) -> np.ndarray:
    return outcomes @ weights


def direction_values(states: np.ndarray, direction: str) -> np.ndarray:
    if direction not in {"g_s2", "g_s3"}:
        raise ValueError("direction must be one of {'g_s2', 'g_s3'}")
    idx = 1 if direction == "g_s2" else 2
    return 2.0 * states[:, idx].astype(float) - 1.0


def feature_matrix(states: np.ndarray, actions: np.ndarray, time_idx: int, horizon: int) -> np.ndarray:
    s1 = states[:, 0].astype(float)
    s2 = states[:, 1].astype(float)
    s3 = states[:, 2].astype(float)
    lag_y = states[:, 3].astype(float)
    burden = states[:, 4].astype(float)
    action = actions.astype(float)
    time_scaled = np.full(states.shape[0], (time_idx - 1) / max(horizon - 1, 1), dtype=float)
    return np.column_stack(
        [
            np.ones(states.shape[0], dtype=float),
            s1,
            s2,
            s3,
            lag_y,
            burden,
            action,
            s1 * action,
            s2 * action,
            s3 * action,
            lag_y * action,
            burden * action,
            time_scaled,
        ]
    )


def predict_ols(states: np.ndarray, actions: np.ndarray, time_idx: int, horizon: int, coef: np.ndarray) -> np.ndarray:
    return feature_matrix(states, actions, time_idx, horizon) @ coef


def oracle_q_for_observed_states(
    dataset: dict[str, np.ndarray],
    exact: dict[str, object],
    cfg: OmittedModeratorConfig,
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


def estimator_direct(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    direction: str,
) -> tuple[float, np.ndarray]:
    utility = full_utility(dataset["outcomes"], weights)
    g = np.column_stack([direction_values(dataset["states"][:, u], direction)
                         for u in range(dataset["actions"].shape[1])])
    contrib = direct_contributions(dataset["actions"], dataset["probs"], utility, g)
    return float(np.mean(contrib)), contrib


def crossfit_tail_predictions(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    cfg: OmittedModeratorConfig,
    fold_ids: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return crossfit_continuation(
        dataset["states"], dataset["actions"], dataset["probs"], fold_ids,
        lambda states, actions, time: feature_matrix(states, actions, time + 1, cfg.horizon),
        rewards=dataset["outcomes"] * weights,
        fit_fn=fit_ols,
    )


def estimator_aug_tail_crossfit(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    direction: str,
    predictions: tuple[np.ndarray, np.ndarray, np.ndarray],
) -> tuple[float, np.ndarray]:
    tails = tail_utilities(dataset["outcomes"], weights)
    q_obs, q0, q1 = predictions
    g = np.column_stack(
        [
            direction_values(dataset["states"][:, u, :], direction)
            for u in range(dataset["states"].shape[1])
        ]
    )
    contrib_total = augmented_contributions(
        dataset["actions"], dataset["probs"], tails, q_obs, q0, q1, g)
    return float(np.mean(contrib_total)), contrib_total


def estimator_aug_tail_oracle(
    dataset: dict[str, np.ndarray],
    exact: dict[str, object],
    weights: np.ndarray,
    cfg: OmittedModeratorConfig,
    direction: str,
) -> tuple[float, np.ndarray]:
    tails = tail_utilities(dataset["outcomes"], weights)
    q_obs, q0, q1 = oracle_q_for_observed_states(dataset, exact, cfg)
    g = np.column_stack(
        [direction_values(dataset["states"][:, u, :], direction) for u in range(cfg.horizon)]
    )
    contrib = augmented_contributions(
        dataset["actions"], dataset["probs"], tails, q_obs, q0, q1, g)
    return float(np.mean(contrib)), contrib


def summarise_records(
    records: list[dict[str, float | str]],
    truths: dict[str, float],
) -> list[dict[str, float | str]]:
    targets = ["g_s2", "g_s3"]
    estimators = ["direct", "aug_tail_crossfit", "aug_tail_oracle"]
    out: list[dict[str, float | str]] = []
    for target in targets:
        target_records = [r for r in records if r["target"] == target]
        direct_vals = np.array(
            [float(r["estimate"]) for r in target_records if r["estimator"] == "direct"],
            dtype=float,
        )
        direct_var = float(np.var(direct_vals, ddof=1)) if direct_vals.size > 1 else float("nan")
        for estimator in estimators:
            vals = np.array(
                [float(r["estimate"]) for r in target_records if r["estimator"] == estimator],
                dtype=float,
            )
            ses = np.array(
                [float(r["se"]) for r in target_records if r["estimator"] == estimator],
                dtype=float,
            )
            covered = np.array(
                [float(r["covered"]) for r in target_records if r["estimator"] == estimator],
                dtype=float,
            )
            rel_eff = float("nan")
            if np.isfinite(direct_var) and direct_var > 0 and vals.size > 1:
                rel_eff = direct_var / float(np.var(vals, ddof=1))
            out.append(
                {
                    "target": target,
                    "estimator": estimator,
                    "truth": truths[target],
                    "mean_estimate": float(np.mean(vals)),
                    "bias": float(np.mean(vals) - truths[target]),
                    "mc_sd": float(np.std(vals, ddof=1)),
                    "rmse": float(np.sqrt(np.mean((vals - truths[target]) ** 2))),
                    "mean_se": float(np.mean(ses)),
                    "coverage": float(np.mean(covered)),
                    "rel_eff_vs_direct": rel_eff,
                }
            )
    return out


def scale_is_reportable(scale: str, standardization: dict[str, float]) -> bool:
    if scale == "net":
        d_net = float(standardization["d_net"])
        d_move = float(standardization["d_move"])
        if abs(d_net) <= DENOMINATOR_TOL:
            return False
        if d_move > DENOMINATOR_TOL and abs(d_net) / d_move < NET_RATIO_MIN_MOVE_FRACTION:
            return False
        return True
    key = "d_move" if scale == "move" else "kl_norm"
    return float(standardization[key]) > DENOMINATOR_TOL


def summarise_standardized_records(
    records: list[dict[str, float | str]],
    truths: dict[str, float],
    standardizations: dict[str, dict[str, float]],
) -> list[dict[str, float | str]]:
    targets = ["g_s2", "g_s3"]
    estimators = ["direct", "aug_tail_crossfit", "aug_tail_oracle"]
    scales = [
        ("net", "Net dosage", "d_net", "theta_per_net"),
        ("move", "Movement", "d_move", "theta_per_move"),
        ("kl", "KL norm", "kl_norm", "theta_per_kl"),
    ]
    out: list[dict[str, float | str]] = []
    for target in targets:
        target_records = [r for r in records if r["target"] == target]
        for scale, scale_label, denominator_key, truth_key in scales:
            standardization = standardizations[target]
            if not scale_is_reportable(scale, standardization):
                continue
            denominator = float(standardization[denominator_key])
            truth = float(standardization[truth_key])
            direct_vals = np.array(
                [
                    float(r["estimate"]) / denominator
                    for r in target_records
                    if r["estimator"] == "direct"
                ],
                dtype=float,
            )
            direct_var = (
                float(np.var(direct_vals, ddof=1)) if direct_vals.size > 1 else float("nan")
            )
            for estimator in estimators:
                vals = np.array(
                    [
                        float(r["estimate"]) / denominator
                        for r in target_records
                        if r["estimator"] == estimator
                    ],
                    dtype=float,
                )
                ses = np.array(
                    [
                        float(r["se"]) / abs(denominator)
                        for r in target_records
                        if r["estimator"] == estimator
                    ],
                    dtype=float,
                )
                covered = interval_covers(vals, ses, truth, critical_value=1.96)
                rel_eff = float("nan")
                if np.isfinite(direct_var) and direct_var > 0 and vals.size > 1:
                    rel_eff = direct_var / float(np.var(vals, ddof=1))
                out.append(
                    {
                        "target": target,
                        "scale": scale,
                        "scale_label": scale_label,
                        "estimator": estimator,
                        "truth": truth,
                        "mean_estimate": float(np.mean(vals)),
                        "bias": float(np.mean(vals) - truth),
                        "mc_sd": float(np.std(vals, ddof=1)),
                        "rmse": float(np.sqrt(np.mean((vals - truth) ** 2))),
                        "mean_se": float(np.mean(ses)),
                        "coverage": float(np.mean(covered)),
                        "rel_eff_vs_direct": rel_eff,
                    }
                )
    return out


def run_mc(
    n: int,
    r: int,
    seed: int,
    cfg: OmittedModeratorConfig,
    n_folds: int = 5,
) -> tuple[dict[str, object], list[dict[str, float | str]]]:
    rng = np.random.default_rng(seed)
    exact = exact_recursions(cfg)
    weights = exact["weights"]
    records: list[dict[str, float | str]] = []
    for rep in range(r):
        rep_rng = np.random.default_rng(rng.integers(1, 2**31 - 1))
        data = simulate_dataset(n, cfg, rep_rng)
        fold_ids = make_fold_ids(n, n_folds, rep_rng)
        predictions = crossfit_tail_predictions(data, weights, cfg, fold_ids)
        for target in ("g_s2", "g_s3"):
            estimates = [
                ("direct",) + estimator_direct(data, weights, target),
                ("aug_tail_crossfit",)
                + estimator_aug_tail_crossfit(data, weights, target, predictions),
                ("aug_tail_oracle",) + estimator_aug_tail_oracle(data, exact, weights, cfg, target),
            ]
            for estimator, estimate, contrib in estimates:
                se = se_from_contrib(contrib)
                records.append(
                    {
                        "replicate": rep + 1,
                        "target": target,
                        "estimator": estimator,
                        "estimate": float(estimate),
                        "se": se,
                        "covered": float(interval_covers(estimate, se, exact["truths"][target],
                                                          critical_value=1.96)),
                    }
                )
    return exact, records


def read_records_csv(path: Path) -> list[dict[str, float | str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the Section 7.3 omitted-moderator simulation."
    )
    parser.add_argument("--n", type=int, default=300, help="Sample size per replicate.")
    parser.add_argument("--r", type=int, default=1000, help="Number of Monte Carlo replicates (at least two).")
    parser.add_argument("--seed", type=int, default=20260511, help="Random seed.")
    parser.add_argument(
        "--folds",
        type=int,
        default=5,
        help="Number of individual-level cross-fitting folds.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("simulation_study") / "output" / "section73_final",
        help="New or empty directory for a simulation, or an existing run for --standardization-only.",
    )
    parser.add_argument(
        "--standardization-only",
        action="store_true",
        help="Write exact direction-scale tables without rerunning Monte Carlo replicates.",
    )
    args = parser.parse_args()
    if not args.standardization_only and (args.r < 2 or not 2 <= args.folds <= args.n or args.seed < 0):
        parser.error("require at least two replicates, 2 <= folds <= n, and a nonnegative seed")
    return args


def write_tex_table(path: Path, rows: list[dict[str, float | str]], n_folds: int) -> None:
    labels = {
        "direct": "Direct score",
        "aug_tail_crossfit": f"Augmented, tail ({n_folds}-fold)",
        "aug_tail_oracle": "Oracle tail regression",
    }
    target_labels = {"g_s2": r"$g^{(2)}$", "g_s3": r"$g^{(3)}$"}
    lines = [
        r"\begin{tabular}{llcccccc}",
        r"\hline",
        r"Target & Estimator & Truth & Bias & MC s.d. & RMSE & Coverage & Rel. eff. \\",
        r"\hline",
    ]
    for row in rows:
        truth = float(row["truth"])
        bias = float(row["bias"])
        truth_text = f"{truth:.4f}"
        bias_text = f"{bias:.4f}" if bias >= 0 else f"${bias:.4f}$"
        lines.append(
            f"{target_labels[str(row['target'])]} & {labels[str(row['estimator'])]} & "
            f"{truth_text} & {bias_text} & {float(row['mc_sd']):.4f} & "
            f"{float(row['rmse']):.4f} & {float(row['coverage']):.3f} & "
            f"{float(row['rel_eff_vs_direct']):.2f} \\\\"
        )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_caption(path: Path, *, n: int, r: int, horizon: int, folds: int) -> None:
    path.write_text(
        "\\newcommand{\\SectionThreeCaption}{Signed-direction simulation, based on "
        f"{r} Monte Carlo replicates with $n={n}$ individuals and "
        f"$T={horizon}$ decision times. The target $g^{{(2)}}=2S_2-1$ "
        "indexes a signed reallocation along a genuine omitted heterogeneity "
        "state, while $g^{(3)}=2S_3-1$ applies the same reallocation to a null "
        f"state; feasible tail regressions use {folds}-fold cross-fitting "
        "by individual.}\n",
        encoding="utf-8",
    )


def write_standardization_table(path: Path, rows: list[dict[str, object]]) -> None:
    target_labels = {"g_s2": r"$g^{(2)}$", "g_s3": r"$g^{(3)}$"}
    lines = [
        r"\begin{tabular}{lrrrrrr}",
        r"\hline",
        r"Target & Truth & $D_{\mathrm{net}}$ & $D_+$ & $D_-$ & $D_{\mathrm{move}}$ & $\|g\|_M$ \\",
        r"\hline",
    ]
    for row in rows:
        lines.append(
            f"{target_labels[str(row['target'])]} & "
            f"{float(row['theta_true']):.4f} & "
            f"{float(row['d_net']):.4f} & "
            f"{float(row['d_pos']):.4f} & "
            f"{float(row['d_neg']):.4f} & "
            f"{float(row['d_move']):.4f} & "
            f"{float(row['kl_norm']):.4f} \\\\"
        )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_standardized_tex_table(
    path: Path,
    rows: list[dict[str, float | str]],
    n_folds: int,
) -> None:
    labels = {
        "direct": "Direct score",
        "aug_tail_crossfit": f"Augmented, tail ({n_folds}-fold)",
        "aug_tail_oracle": "Oracle tail regression",
    }
    target_labels = {"g_s2": r"$g^{(2)}$", "g_s3": r"$g^{(3)}$"}
    scale_order = {"move": 0, "kl": 1}
    display_rows = [
        row
        for row in rows
        if str(row["scale"]) in scale_order
    ]
    display_rows.sort(
        key=lambda row: (
            str(row["target"]),
            scale_order[str(row["scale"])],
            ["direct", "aug_tail_crossfit", "aug_tail_oracle"].index(str(row["estimator"])),
        )
    )
    lines = [
        r"\begin{tabular}{lllcccccc}",
        r"\hline",
        r"Target & Scale & Estimator & Truth & Bias & MC s.d. & RMSE & Coverage & Rel. eff. \\",
        r"\hline",
    ]
    for row in display_rows:
        bias = float(row["bias"])
        bias_text = f"{bias:.4f}" if bias >= 0 else f"${bias:.4f}$"
        lines.append(
            f"{target_labels[str(row['target'])]} & {row['scale_label']} & "
            f"{labels[str(row['estimator'])]} & {float(row['truth']):.4f} & "
            f"{bias_text} & {float(row['mc_sd']):.4f} & {float(row['rmse']):.4f} & "
            f"{float(row['coverage']):.3f} & {float(row['rel_eff_vs_direct']):.2f} \\\\"
        )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def truth_rows_from_exact(
    exact: dict[str, object],
    cfg: OmittedModeratorConfig,
    args: argparse.Namespace,
) -> list[dict[str, object]]:
    return [
        {
            "config": cfg.name,
            "n": args.n,
            "r": args.r,
            "seed": args.seed,
            "folds": args.folds,
            "target": target,
            "theta_true": truth,
            "horizon": cfg.horizon,
            "burden_max": cfg.burden_max,
            "utility_gamma": cfg.utility_gamma,
            **exact["standardizations"][target],
        }
        for target, truth in exact["truths"].items()
    ]


def render_saved_standardization(out: Path) -> None:
    """Derive reports from a saved run without changing its truth or manifest.

    CLI simulation defaults are deliberately ignored. A separate derivation
    manifest records the original run, input bytes, and derived output hashes.
    """
    out = Path(out)
    manifest_path = out / "run_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    parameters = manifest["parameters"]
    for name in ("n", "replicates", "seed", "folds", "horizon"):
        value = parameters.get(name)
        if isinstance(value, bool) or not isinstance(value, int) or value < (0 if name == "seed" else 1):
            raise ValueError(f"saved manifest needs valid integer {name}")
    if not 2 <= parameters["folds"] <= parameters["n"]:
        raise ValueError("saved participant folds must be between 2 and n")
    truth_path, replicates_path = out / "section73_truth.csv", out / "section73_replicates.csv"
    saved_truth = read_records_csv(truth_path)
    if len(saved_truth) != 2 or {row["target"] for row in saved_truth} != {"g_s2", "g_s3"}:
        raise ValueError("saved truth must contain exactly both signed directions")
    first = saved_truth[0]
    cfg = OmittedModeratorConfig(horizon=parameters["horizon"],
        burden_max=int(first["burden_max"]), utility_gamma=float(first["utility_gamma"]))
    if cfg.burden_max < 1 or not np.isfinite(cfg.utility_gamma) or not 0 < cfg.utility_gamma <= 1:
        raise ValueError("invalid saved design settings")
    expected = {"n": parameters["n"], "r": parameters["replicates"],
                "seed": parameters["seed"], "folds": parameters["folds"],
                "horizon": cfg.horizon, "burden_max": cfg.burden_max}
    for row in saved_truth:
        if (any(int(row[key]) != value for key, value in expected.items())
                or row["config"] != cfg.name or float(row["utility_gamma"]) != cfg.utility_gamma):
            raise ValueError("saved truth metadata disagrees with the original run")
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    replicate_hash = digest(replicates_path)
    if replicate_hash != manifest["outputs"].get(replicates_path.name):
        raise ValueError("saved replicate hash does not match the original run manifest")
    exact = exact_recursions(cfg)
    if any(not np.isclose(float(row["theta_true"]), exact["truths"][row["target"]],
                          rtol=1e-10, atol=1e-12) for row in saved_truth):
        raise ValueError("saved truth disagrees with the recorded design")
    records = read_records_csv(replicates_path)
    methods = {"direct", "aug_tail_crossfit", "aug_tail_oracle"}
    identities = {(int(row["replicate"]), row["target"], row["estimator"]) for row in records}
    planned = {(rep, target, method) for rep in range(1, parameters["replicates"] + 1)
               for target in exact["truths"] for method in methods}
    if len(records) != len(planned) or identities != planned:
        raise ValueError("saved replicate rows must be complete, unique and paired")
    if any(not np.isfinite(float(row[key])) for row in records for key in ("estimate", "se")):
        raise ValueError("saved replicate estimates and SEs must be finite")
    if any(float(row["se"]) < 0 for row in records):
        raise ValueError("saved standard errors must be nonnegative")
    saved_args = argparse.Namespace(n=parameters["n"], r=parameters["replicates"],
                                   seed=parameters["seed"], folds=parameters["folds"])
    truth_rows = truth_rows_from_exact(exact, cfg, saved_args)
    summary = summarise_standardized_records(records, exact["truths"], exact["standardizations"])
    paths = [out / name for name in ("section73_standardization.csv", "section73_standardization.tex",
             "section73_standardized_summary.csv", "section73_standardized_summary.tex")]
    write_csv(paths[0], truth_rows)
    write_standardization_table(paths[1], truth_rows)
    write_csv(paths[2], summary)
    write_standardized_tex_table(paths[3], summary, parameters["folds"])
    # The old reporting path already changed the committed truth file. Record
    # that fact honestly rather than modifying the original generation record.
    write_run_manifest(out / "standardization_manifest.json", script_path=Path(__file__).resolve(),
        command=shlex.join(["python", "-m", "simulation_study.simulate_section73_long_horizon",
                            "--standardization-only", "--out", str(out)]),
        parameters=parameters,
        scientific_design={"operation": "derive exact scales from the saved run; no simulation",
            "original_manifest_sha256": digest(manifest_path),
            "inputs": {truth_path.name: digest(truth_path), replicates_path.name: replicate_hash},
            "original_truth_sha256": manifest["outputs"].get(truth_path.name),
            "original_truth_hash_matches": digest(truth_path) == manifest["outputs"].get(truth_path.name)},
        outputs=paths)


def main() -> None:
    args = parse_args()
    if args.standardization_only:
        render_saved_standardization(args.out)
        return

    if args.out.is_symlink() or (args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir()))):
        raise SystemExit("--out must be a new or empty directory")
    args.out.mkdir(parents=True, exist_ok=True)
    replicates_path = args.out / "section73_replicates.csv"
    # Reserve a required output for the lifetime of the run. Exclusive creation
    # also protects two runners that both observed the same empty directory.
    try:
        replicates_path.touch(exist_ok=False)
    except FileExistsError:
        raise SystemExit("--out is already claimed by another run") from None
    cfg = OmittedModeratorConfig()

    exact, records = run_mc(
        n=args.n,
        r=args.r,
        seed=args.seed,
        cfg=cfg,
        n_folds=args.folds,
    )
    summary = summarise_records(records, exact["truths"])
    standardized_summary = summarise_standardized_records(
        records,
        exact["truths"],
        exact["standardizations"],
    )
    truth_rows = truth_rows_from_exact(exact, cfg, args)
    truth_path = args.out / "section73_truth.csv"
    standardization_path = args.out / "section73_standardization.csv"
    summary_path = args.out / "section73_summary.csv"
    table_path = args.out / "section73_summary.tex"
    standardization_tex = args.out / "section73_standardization.tex"
    standardized_summary_path = args.out / "section73_standardized_summary.csv"
    standardized_table_path = args.out / "section73_standardized_summary.tex"
    caption_path = args.out / "section73_caption.tex"
    write_csv(truth_path, truth_rows)
    write_csv(standardization_path, truth_rows)
    write_csv(replicates_path, records)
    write_csv(summary_path, summary)
    write_csv(standardized_summary_path, standardized_summary)
    write_tex_table(table_path, summary, args.folds)
    write_standardization_table(standardization_tex, truth_rows)
    write_standardized_tex_table(
        standardized_table_path,
        standardized_summary,
        args.folds,
    )
    write_caption(
        caption_path,
        n=args.n,
        r=args.r,
        horizon=cfg.horizon,
        folds=args.folds,
    )
    command = (
        "uv run python simulation_study/simulate_section73_long_horizon.py "
        f"--r {args.r} --n {args.n} --folds {args.folds} --seed {args.seed} "
        f"--out {args.out}"
    )
    # Publish the manifest only after all nine output files have been written
    # and hashed. A partial run cannot be mistaken for a completed bundle.
    pending_manifest = args.out / "run_manifest.pending"
    write_run_manifest(
        pending_manifest,
        script_path=Path("simulation_study/simulate_section73_long_horizon.py"),
        command=command,
        parameters={
            "n": args.n,
            "replicates": args.r,
            "seed": args.seed,
            "folds": args.folds,
            "horizon": cfg.horizon,
        },
        scientific_design={
            "utility": (
                f"geometrically weighted full-horizon outcome average, gamma={cfg.utility_gamma}"
            ),
            "directions": {
                "g_s2": "signed state-dependent direction 2*S2-1 for a genuine omitted heterogeneity state",
                "g_s3": "signed state-dependent direction 2*S3-1 for a null state",
            },
            "nuisance_estimation": (
                "individual-level cross-fitting of the complete backward recursion"
            ),
            "oracle_role": "benchmark only",
        },
        outputs=[
            truth_path,
            standardization_path,
            replicates_path,
            summary_path,
            table_path,
            standardization_tex,
            standardized_summary_path,
            standardized_table_path,
            caption_path,
        ],
    )
    pending_manifest.replace(args.out / "run_manifest.json")


if __name__ == "__main__":
    main()
