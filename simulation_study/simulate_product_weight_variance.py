"""Bias/variance diagnostic for product weights versus tail-regression scores.

This PR4 diagnostic studies the long-term average utility

    U_L = L^{-1} sum_{u=1}^L Y_{u+1}

for study horizons L supplied on the command line. Each requested horizon is
treated as a study ending at that horizon, so the outcome window always runs to
the end of the study.

The table intentionally separates two estimands:

1. Product-weight estimators target the finite stochastic boundary-policy value
   E_q(U_L), where q treats with high probability in latent state Z=1 and low
   probability in latent state Z=0.
2. The tail-regression estimator targets the local derivative of E(U_L) along
   the signed latent-state direction g(Z)=+1 for Z=1 and g(Z)=-1 for Z=0.

Bias is computed only against each estimator's own target. The cross-estimand
comparison is variance: as L grows, the product-weight estimators can have
orders-of-magnitude larger Monte Carlo variance than the derivative estimator
with tail regressions.

The product-weight control-variate estimator uses valid history-based
martingale controls. For predictable features phi_u(H_u),

    C_i = sum_u W_{i,u-1} phi_u(H_{iu}) {R_{iu} - 1},
    R_{iu} = q_u(A_{iu}|H_{iu}) / p_u(A_{iu}|H_{iu}).

Because E{R_u - 1 | H_u}=0, E(C_i)=0 for any such features. Cross-fitted
regression of W_L U_L on C estimates variance-reducing coefficients without
changing the target E_q(U_L).

Run from the repository root, for example:

    uv run python simulation_study/simulate_product_weight_variance.py \
        --horizons 5,10,25,50,100 \
        --n 300 \
        --r 1000 \
        --folds 5 \
        --seed 20260702 \
        --out simulation_study/output/product_weight_variance
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

if __package__:
    from .provenance import shared_source_hashes, study_source_hashes
    from .section72_73_common import (
        SimConfig,
        baseline_config,
        crossfit_tail_predictions,
        exact_recursions,
        next_burden,
        next_state_prob_scalar,
        reward_prob,
        simulate_dataset,
        state_indexer,
        tail_utilities,
        treatment_prob,
        utility_weights,
    )
else:
    from provenance import shared_source_hashes, study_source_hashes
    from section72_73_common import (
        SimConfig,
        baseline_config,
        crossfit_tail_predictions,
        exact_recursions,
        next_burden,
        next_state_prob_scalar,
        reward_prob,
        simulate_dataset,
        state_indexer,
        tail_utilities,
        treatment_prob,
        utility_weights,
    )


from incremental_effects.inference import standard_error
from incremental_effects.continuation import ridge_regression
from incremental_effects.scores import augmented_contributions


def parse_int_grid(raw: str) -> list[int]:
    """Parse a comma-separated grid of positive integer study horizons."""
    values = [int(x.strip()) for x in raw.split(",") if x.strip()]
    if not values:
        raise argparse.ArgumentTypeError("At least one horizon is required.")
    if any(x <= 0 for x in values):
        raise argparse.ArgumentTypeError("All horizons must be positive.")
    return sorted(set(values))


def boundary_policy_probs(latent_state: np.ndarray, q_high: float, q_low: float) -> np.ndarray:
    """Pr_q(A=1 | Z): mostly treat in latent state 1, mostly not in state 0."""
    return np.where(latent_state == 1, q_high, q_low).astype(float)


def boundary_policy_prob_for_state(state: tuple[int, int, int], q_high: float, q_low: float) -> float:
    """Scalar version of the stochastic boundary policy."""
    return q_high if state[0] == 1 else q_low


def signed_state_direction(latent_state: np.ndarray) -> np.ndarray:
    """Local derivative direction: increase treatment in Z=1 and decrease it in Z=0."""
    return np.where(latent_state == 1, 1.0, -1.0)


def product_weight(actions: np.ndarray, behavior_probs: np.ndarray, boundary_probs: np.ndarray) -> np.ndarray:
    """Compute W_L = prod_u q_u(A_u|H_u) / p_u(A_u|H_u)."""
    ratios = np.where(
        actions == 1,
        boundary_probs / behavior_probs,
        (1.0 - boundary_probs) / (1.0 - behavior_probs),
    )
    return np.prod(ratios, axis=1)


def effective_sample_size(weights: np.ndarray) -> float:
    """Kish effective sample size for nonnegative product weights."""
    denom = float(np.sum(weights**2))
    if denom == 0.0:
        return 0.0
    return float(np.sum(weights) ** 2 / denom)


def make_fold_ids(n: int, folds: int, rng: np.random.Generator) -> np.ndarray:
    """Preserve this study's archived shuffle of balanced participant labels."""
    if folds < 2:
        raise ValueError("folds must be at least 2.")
    if n < folds:
        raise ValueError("n must be at least as large as folds.")
    # The common helper assigns labels through the inverse permutation. Both
    # give balanced folds, but only this ordering reproduces the archived run.
    labels = np.arange(n) % folds
    return labels[rng.permutation(n)]


def exact_boundary_policy_value(cfg: SimConfig, q_high: float, q_low: float) -> float:
    """Exact finite-state value E_q(U_L) under the stochastic boundary policy."""
    states, mapping = state_indexer(cfg)
    dist = np.zeros(len(states), dtype=float)
    weights = utility_weights(cfg)

    for state in states:
        if state[1] == 0 and state[2] == 0:
            dist[mapping[state]] = cfg.initial_state_prob if state[0] == 1 else 1.0 - cfg.initial_state_prob

    value = 0.0
    for u in range(cfg.horizon):
        time_idx = u + 1
        next_dist = np.zeros_like(dist)
        for state in states:
            state_idx = mapping[state]
            mass = dist[state_idx]
            if mass == 0.0:
                continue
            state_arr = np.array([state], dtype=int)
            q_treat = boundary_policy_prob_for_state(state, q_high=q_high, q_low=q_low)
            for action, p_action in ((1, q_treat), (0, 1.0 - q_treat)):
                p_y1 = float(reward_prob(time_idx, state_arr, np.array([action]), cfg)[0])
                value += mass * p_action * weights[u] * p_y1
                for y_next, p_y in ((1, p_y1), (0, 1.0 - p_y1)):
                    p_next_s = next_state_prob_scalar(time_idx, state, action, y_next, cfg)
                    new_burden = next_burden(state[2], action, cfg)
                    next_dist[mapping[(0, y_next, new_burden)]] += (
                        mass * p_action * p_y * (1.0 - p_next_s)
                    )
                    next_dist[mapping[(1, y_next, new_burden)]] += mass * p_action * p_y * p_next_s
        dist = next_dist
    return float(value)


def exact_signed_derivative_truth(cfg: SimConfig) -> float:
    """Exact local derivative truth for g(Z)=+1 if Z=1 and -1 if Z=0."""
    exact = exact_recursions(cfg)
    states = exact["states"]
    dist = exact["dist"]
    q_table = exact["q"]
    theta = 0.0
    for u in range(cfg.horizon):
        time_idx = u + 1
        for state_idx, state in enumerate(states):
            mass = float(dist[u, state_idx])
            if mass == 0.0:
                continue
            state_tuple = tuple(int(x) for x in state)
            state_arr = np.array([state_tuple], dtype=int)
            p_obs = float(treatment_prob(time_idx, state_arr, cfg)[0])
            g = 1.0 if state_tuple[0] == 1 else -1.0
            theta += mass * g * p_obs * (1.0 - p_obs) * (
                float(q_table[u, state_idx, 1]) - float(q_table[u, state_idx, 0])
            )
    return float(theta)


def exact_baseline_weight_moments(
    horizon: int, q_high: float, q_low: float
) -> tuple[float | str, float | str]:
    """Exact E(W_L^2) and large-sample ESS fraction for the baseline p=0.5 DGP.

    With q_low=1-q_high, the one-step second moment is constant across states:
    E[(q(A|Z)/p(A|Z))^2 | H] = q_high^2/0.5 + (1-q_high)^2/0.5.
    """
    if not np.isclose(q_low, 1.0 - q_high):
        return "", ""
    one_step_second_moment = q_high**2 / 0.5 + (1.0 - q_high) ** 2 / 0.5
    second_moment = one_step_second_moment**horizon
    return float(second_moment), float(1.0 / second_moment)


def exact_product_weighted_utility_variance(cfg: SimConfig, q_high: float, q_low: float) -> float:
    """Exact Var_P{W_L U_L} for the raw product-weight contribution.

    The recursion tracks moments of the cumulative utility under the squared
    product weight W_L^2. This avoids relying on finite Monte Carlo samples to
    discover very rare high-weight trajectories.
    """
    states, mapping = state_indexer(cfg)
    m0 = np.zeros(len(states), dtype=float)
    m1 = np.zeros(len(states), dtype=float)
    m2 = np.zeros(len(states), dtype=float)
    weights = utility_weights(cfg)

    for state in states:
        if state[1] == 0 and state[2] == 0:
            m0[mapping[state]] = cfg.initial_state_prob if state[0] == 1 else 1.0 - cfg.initial_state_prob

    for u in range(cfg.horizon):
        time_idx = u + 1
        next_m0 = np.zeros_like(m0)
        next_m1 = np.zeros_like(m1)
        next_m2 = np.zeros_like(m2)
        for state in states:
            state_idx = mapping[state]
            if m0[state_idx] == 0.0:
                continue
            state_arr = np.array([state], dtype=int)
            p_obs = float(treatment_prob(time_idx, state_arr, cfg)[0])
            q_treat = boundary_policy_prob_for_state(state, q_high=q_high, q_low=q_low)
            for action, p_action in ((1, p_obs), (0, 1.0 - p_obs)):
                q_action = q_treat if action == 1 else 1.0 - q_treat
                ratio_sq = (q_action / p_action) ** 2
                p_y1 = float(reward_prob(time_idx, state_arr, np.array([action]), cfg)[0])
                for y_next, p_y in ((1, p_y1), (0, 1.0 - p_y1)):
                    p_next_s = next_state_prob_scalar(time_idx, state, action, y_next, cfg)
                    new_burden = next_burden(state[2], action, cfg)
                    delta = weights[u] * y_next
                    for next_s, p_s in ((0, 1.0 - p_next_s), (1, p_next_s)):
                        next_idx = mapping[(next_s, y_next, new_burden)]
                        factor = p_action * p_y * p_s * ratio_sq
                        next_m0[next_idx] += factor * m0[state_idx]
                        next_m1[next_idx] += factor * (m1[state_idx] + delta * m0[state_idx])
                        next_m2[next_idx] += factor * (
                            m2[state_idx]
                            + 2.0 * delta * m1[state_idx]
                            + delta**2 * m0[state_idx]
                        )
        m0, m1, m2 = next_m0, next_m1, next_m2

    mean = exact_boundary_policy_value(cfg, q_high=q_high, q_low=q_low)
    second_moment = float(np.sum(m2))
    return float(max(second_moment - mean**2, 0.0))


def product_controls(
    states: np.ndarray,
    actions: np.ndarray,
    behavior_probs: np.ndarray,
    boundary_probs: np.ndarray,
    burden_max: int,
) -> tuple[np.ndarray, list[str]]:
    """Build zero-mean martingale controls from predictable history features.

    The returned controls are C = sum_u W_{u-1} phi_u(H_u) {R_u - 1}.
    Each column has mean zero in the population for any predictable feature phi.
    """
    n, horizon = actions.shape
    z = states[:, :, 0].astype(float)
    lag_y = states[:, :, 1].astype(float)
    burden = states[:, :, 2].astype(float) / max(burden_max, 1)
    time_scaled = np.broadcast_to(
        np.linspace(0.0, 1.0, horizon, dtype=float), (n, horizon)
    )

    feature_blocks = [
        ("intercept", np.ones((n, horizon), dtype=float)),
        ("z", z),
        ("lag_y", lag_y),
        ("burden", burden),
        ("time", time_scaled),
        ("z_x_lag_y", z * lag_y),
        ("z_x_burden", z * burden),
        ("lag_y_x_burden", lag_y * burden),
        ("z_x_time", z * time_scaled),
    ]
    names = [name for name, _ in feature_blocks]
    features = np.stack([block for _, block in feature_blocks], axis=2)

    ratios = np.where(
        actions == 1,
        boundary_probs / behavior_probs,
        (1.0 - boundary_probs) / (1.0 - behavior_probs),
    )

    controls = np.zeros((n, len(names)), dtype=float)
    w_previous = np.ones(n, dtype=float)
    for u in range(horizon):
        controls += (w_previous * (ratios[:, u] - 1.0))[:, None] * features[:, u, :]
        w_previous *= ratios[:, u]
    return controls, names


def fit_control_variate_gamma(
    y: np.ndarray, controls: np.ndarray, ridge: float
) -> tuple[np.ndarray, np.ndarray]:
    """Fit coefficients for Y on raw zero-mean controls.

    Controls are scaled but not centered. Avoiding centering preserves the
    population zero-mean property of C after applying training-fold scales.
    The shared ridge primitive owns the solve and historical pseudoinverse
    fallback; scaling and the finite-policy control construction belong here.
    """
    scale = np.std(controls, axis=0, ddof=1)
    scale = np.where(scale > 1e-12, scale, 1.0)
    x = controls / scale
    design = np.column_stack([np.ones(y.shape[0], dtype=float), x])
    beta = ridge_regression(design, y, ridge, singular_fallback="pinv")
    return beta[1:], scale


def product_estimators(
    data: dict[str, np.ndarray],
    cfg: SimConfig,
    q_high: float,
    q_low: float,
    fold_ids: np.ndarray,
    ridge: float,
) -> tuple[dict[str, float], dict[str, np.ndarray], list[str]]:
    """Raw and martingale-control product-weight estimators for E_q(U_L)."""
    states = data["states"]
    actions = data["actions"]
    outcomes = data["outcomes"]
    behavior_probs = data["probs"]
    latent_state = states[:, :, 0]
    boundary_probs = boundary_policy_probs(latent_state, q_high=q_high, q_low=q_low)
    weights = product_weight(actions, behavior_probs, boundary_probs)
    utility = outcomes @ utility_weights(cfg)
    raw_contrib = weights * utility

    controls, control_names = product_controls(
        states=states,
        actions=actions,
        behavior_probs=behavior_probs,
        boundary_probs=boundary_probs,
        burden_max=cfg.burden_max,
    )
    adjusted_contrib = np.zeros_like(raw_contrib)
    for fold in np.unique(fold_ids):
        train = fold_ids != fold
        valid = fold_ids == fold
        gamma, scale = fit_control_variate_gamma(raw_contrib[train], controls[train], ridge=ridge)
        adjusted_contrib[valid] = raw_contrib[valid] - (controls[valid] / scale) @ gamma

    n = actions.shape[0]
    ess = effective_sample_size(weights)
    diagnostics = {
        "weight_mean": float(np.mean(weights)),
        "weight_sd": float(np.std(weights, ddof=1)),
        "weight_cv": float(np.std(weights, ddof=1) / np.mean(weights)),
        "weight_q50": float(np.quantile(weights, 0.50)),
        "weight_q90": float(np.quantile(weights, 0.90)),
        "weight_q99": float(np.quantile(weights, 0.99)),
        "weight_max": float(np.max(weights)),
        "ess": ess,
        "ess_fraction": float(ess / n),
    }
    contribs = {
        "product_raw": raw_contrib,
        "product_cv": adjusted_contrib,
    }
    return diagnostics, contribs, control_names


def signed_tail_regression_estimator(
    data: dict[str, np.ndarray],
    cfg: SimConfig,
    fold_ids: np.ndarray,
) -> np.ndarray:
    """Tail-regression augmented estimator for the signed local derivative."""
    weights = utility_weights(cfg)
    tails = tail_utilities(data["outcomes"], weights)
    q_obs, q0, q1 = crossfit_tail_predictions(data, weights, cfg, fold_ids)
    g = signed_state_direction(data["states"][:, :, 0])
    return augmented_contributions(data["actions"], data["probs"], tails, q_obs, q0, q1, g)


def se_from_contrib(contrib: np.ndarray) -> float:
    """Estimated standard error from individual-level contributions."""
    return standard_error(contrib)


def replicate_records(
    replicate: int,
    horizon: int,
    product_truth: float,
    derivative_truth: float,
    product_contribs: dict[str, np.ndarray],
    derivative_contrib: np.ndarray,
) -> list[dict[str, float | int | str]]:
    """Long-format replicate-level estimator records."""
    specs = [
        ("product_raw", "stochastic_policy_value", product_truth, product_contribs["product_raw"]),
        ("product_cv", "stochastic_policy_value", product_truth, product_contribs["product_cv"]),
        ("derivative_tail", "signed_local_derivative", derivative_truth, derivative_contrib),
    ]
    rows: list[dict[str, float | int | str]] = []
    for estimator, target, truth, contrib in specs:
        estimate = float(np.mean(contrib))
        rows.append(
            {
                "replicate": replicate,
                "horizon": horizon,
                "estimator": estimator,
                "target": target,
                "truth": truth,
                "estimate": estimate,
                "bias": estimate - truth,
                "estimated_se": se_from_contrib(contrib),
                "contribution_sd": float(np.std(contrib, ddof=1)),
            }
        )
    return rows


def summarize_estimates(
    rows: list[dict[str, float | int | str]],
    exact_product_raw_estimator_variance: dict[int, float],
) -> list[dict[str, float | int | str]]:
    """Summarize own-target bias and Monte Carlo variance by horizon/estimator."""
    horizons = sorted({int(row["horizon"]) for row in rows})
    estimators = ["product_raw", "product_cv", "derivative_tail"]
    summary: list[dict[str, float | int | str]] = []
    for horizon in horizons:
        derivative_vals = np.array(
            [
                float(row["estimate"])
                for row in rows
                if int(row["horizon"]) == horizon and row["estimator"] == "derivative_tail"
            ],
            dtype=float,
        )
        derivative_var = float(np.var(derivative_vals, ddof=1))
        for estimator in estimators:
            subset = [
                row
                for row in rows
                if int(row["horizon"]) == horizon and row["estimator"] == estimator
            ]
            vals = np.array([float(row["estimate"]) for row in subset], dtype=float)
            ses = np.array([float(row["estimated_se"]) for row in subset], dtype=float)
            truth = float(subset[0]["truth"])
            mc_var = float(np.var(vals, ddof=1))
            theory_estimator_var: float | str = ""
            if estimator == "product_raw":
                theory_estimator_var = exact_product_raw_estimator_variance[horizon]
            if estimator == "derivative_tail":
                mc_var_ratio = 1.0
                theory_var_ratio: float | str = ""
            elif derivative_var > 0.0:
                mc_var_ratio = mc_var / derivative_var
                if estimator == "product_raw":
                    theory_var_ratio = theory_estimator_var / derivative_var
                else:
                    theory_var_ratio = ""
            else:
                mc_var_ratio = float("nan")
                theory_var_ratio = float("nan") if estimator == "product_raw" else ""
            summary.append(
                {
                    "horizon": horizon,
                    "estimator": estimator,
                    "target": subset[0]["target"],
                    "replicates": len(subset),
                    "truth": truth,
                    "mean_estimate": float(np.mean(vals)),
                    "bias": float(np.mean(vals) - truth),
                    "abs_bias": float(abs(np.mean(vals) - truth)),
                    "mc_variance": mc_var,
                    "mc_sd": float(np.sqrt(mc_var)),
                    "theory_estimator_variance": theory_estimator_var,
                    "mean_estimated_se": float(np.mean(ses)),
                    "mc_variance_ratio_vs_derivative_tail": mc_var_ratio,
                    "theory_variance_ratio_vs_derivative_tail": theory_var_ratio,
                }
            )
    return summary


def summarize_weights(rows: list[dict[str, float | int]]) -> list[dict[str, float | int | str]]:
    """Summarize product-weight diagnostics by horizon."""
    horizons = sorted({int(row["horizon"]) for row in rows})
    summary: list[dict[str, float | int | str]] = []
    for horizon in horizons:
        subset = [row for row in rows if int(row["horizon"]) == horizon]
        keys = [
            "weight_mean",
            "weight_sd",
            "weight_cv",
            "weight_q50",
            "weight_q90",
            "weight_q99",
            "weight_max",
            "ess_fraction",
        ]
        out: dict[str, float | int | str] = {"horizon": horizon, "replicates": len(subset)}
        for key in keys:
            vals = np.array([float(row[key]) for row in subset], dtype=float)
            out[f"{key}_mean"] = float(np.mean(vals))
            out[f"{key}_median"] = float(np.median(vals))
        theory_second_moment = subset[0]["weight_second_moment_theory"]
        theory_ess_fraction = subset[0]["ess_fraction_theory"]
        out["weight_second_moment_theory"] = theory_second_moment
        out["ess_fraction_theory"] = theory_ess_fraction
        summary.append(out)
    return summary


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    """Write a CSV file with a stable column order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_tex_table(
    path: Path,
    estimate_summary: list[dict[str, float | int | str]],
    weight_summary: list[dict[str, float | int | str]],
) -> None:
    """Write a compact table focused on own-target bias and MC variance."""
    ess_by_horizon = {
        int(row["horizon"]): row["ess_fraction_theory"] for row in weight_summary
    }
    label = {
        "product_raw": "Product",
        "product_cv": "Product+CV",
        "derivative_tail": "Derivative+tail",
    }
    lines = [
        "\\begin{tabular}{rlrrrrrrr}",
        "\\hline",
        "Horizon & Estimator & Truth & Bias & MC var. & Exact var. & MC ratio & Exact ratio & ESS frac. \\\\",
        "\\hline",
    ]
    for row in estimate_summary:
        horizon = int(row["horizon"])
        estimator = str(row["estimator"])
        ess = ess_by_horizon[horizon] if estimator.startswith("product") else ""
        ess_cell = "" if ess == "" else f"{float(ess):.2e}"
        theory_var = row["theory_estimator_variance"]
        theory_ratio = row["theory_variance_ratio_vs_derivative_tail"]
        theory_var_cell = "" if theory_var == "" else f"{float(theory_var):.3e}"
        theory_ratio_cell = "" if theory_ratio == "" else f"{float(theory_ratio):.1f}"
        lines.append(
            f"{horizon} & "
            f"{label[estimator]} & "
            f"{float(row['truth']):.4f} & "
            f"{float(row['bias']):.4f} & "
            f"{float(row['mc_variance']):.3e} & "
            f"{theory_var_cell} & "
            f"{float(row['mc_variance_ratio_vs_derivative_tail']):.1f} & "
            f"{theory_ratio_cell} & "
            f"{ess_cell} \\\\"
        )
    lines.extend(["\\hline", "\\end{tabular}"])
    path.write_text("\n".join(lines) + "\n")


def write_instability_tex_table(
    path: Path,
    estimate_summary: list[dict[str, float | int | str]],
    weight_summary: list[dict[str, float | int | str]],
    sample_size: int,
) -> None:
    """Write the appendix-facing product-weight instability diagnostic table."""
    ess_by_horizon = {
        int(row["horizon"]): float(row["ess_fraction_theory"]) for row in weight_summary
    }
    rows_by_horizon: dict[int, dict[str, float]] = {}
    for row in estimate_summary:
        horizon = int(row["horizon"])
        rows_by_horizon.setdefault(horizon, {})
        if row["estimator"] == "product_raw":
            rows_by_horizon[horizon]["product_exact_variance"] = float(row["theory_estimator_variance"])
            rows_by_horizon[horizon]["exact_variance_ratio"] = float(
                row["theory_variance_ratio_vs_derivative_tail"]
            )
        elif row["estimator"] == "derivative_tail":
            rows_by_horizon[horizon]["derivative_tail_variance"] = float(row["mc_variance"])

    lines = [
        "\\begin{tabular}{rrrrr}",
        "\\hline",
        "Horizon & Effective $n$ & Product var. & Tail-score var. & $\\log_{10}$ ratio \\\\",
        "\\hline",
    ]
    for horizon in sorted(rows_by_horizon):
        values = rows_by_horizon[horizon]
        effective_n = sample_size * ess_by_horizon[horizon]
        log_ratio = math.log10(values["exact_variance_ratio"])
        lines.append(
            f"{horizon} & "
            f"{effective_n:.2e} & "
            f"{values['product_exact_variance']:.2e} & "
            f"{values['derivative_tail_variance']:.2e} & "
            f"{log_ratio:.1f} \\\\"
        )
    lines.extend(["\\hline", "\\end{tabular}"])
    path.write_text("\n".join(lines) + "\n")


def sha256(path: Path) -> str:
    """SHA-256 hash for reproducibility manifests."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_commit() -> str | None:
    """Current git commit, if available."""
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--horizons", type=parse_int_grid, required=True, help="Comma-separated study horizons, e.g. 5,10,25,50,100.")
    parser.add_argument("--n", type=int, default=300, help="Number of individuals per Monte Carlo replicate.")
    parser.add_argument("--r", "--replicates", dest="replicates", type=int, default=1000, help="Monte Carlo replicates per horizon.")
    parser.add_argument("--folds", type=int, default=5, help="Cross-fitting folds for control variates and tail regressions.")
    parser.add_argument("--seed", type=int, default=20260702, help="Master random seed.")
    parser.add_argument("--q-high", type=float, default=0.95, help="Boundary policy Pr(A=1 | Z=1).")
    parser.add_argument("--q-low", type=float, default=0.05, help="Boundary policy Pr(A=1 | Z=0).")
    parser.add_argument("--ridge", type=float, default=1e-8, help="Small ridge penalty for control-variate coefficient fitting.")
    parser.add_argument("--out", type=Path, default=Path("simulation_study/output/product_weight_variance"))
    args = parser.parse_args()

    if not (0.0 < args.q_low < args.q_high < 1.0):
        raise ValueError("Require 0 < q_low < q_high < 1.")
    if args.n <= 1:
        raise ValueError("n must be greater than 1.")
    if args.replicates <= 1:
        raise ValueError("replicates must be greater than 1.")
    if args.folds < 2 or args.folds > args.n:
        raise ValueError("Require 2 <= folds <= n.")

    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    master_rng = np.random.default_rng(args.seed)
    estimate_rows: list[dict[str, float | int | str]] = []
    weight_rows: list[dict[str, float | int | str]] = []
    truth_rows: list[dict[str, float | int | str]] = []
    exact_product_raw_estimator_variance: dict[int, float] = {}
    control_names: list[str] | None = None

    for horizon in args.horizons:
        cfg = replace(baseline_config(), horizon=horizon)
        product_truth = exact_boundary_policy_value(cfg, q_high=args.q_high, q_low=args.q_low)
        derivative_truth = exact_signed_derivative_truth(cfg)
        exact_product_raw_estimator_variance[horizon] = (
            exact_product_weighted_utility_variance(cfg, q_high=args.q_high, q_low=args.q_low) / args.n
        )
        weight_second_moment_theory, ess_fraction_theory = exact_baseline_weight_moments(
            horizon=horizon, q_high=args.q_high, q_low=args.q_low
        )
        truth_rows.extend(
            [
                {
                    "horizon": horizon,
                    "target": "stochastic_policy_value",
                    "truth": product_truth,
                    "description": "E_q(U_L) under the stochastic boundary policy",
                },
                {
                    "horizon": horizon,
                    "target": "signed_local_derivative",
                    "truth": derivative_truth,
                    "description": "Derivative of E(U_L) along g(Z)=+1 for Z=1 and -1 for Z=0",
                },
            ]
        )

        for rep in range(1, args.replicates + 1):
            rng = np.random.default_rng(master_rng.integers(1, 2**63 - 1))
            data = simulate_dataset(args.n, cfg, rng)
            fold_ids = make_fold_ids(args.n, args.folds, rng)
            weight_diagnostics, product_contribs, names = product_estimators(
                data=data,
                cfg=cfg,
                q_high=args.q_high,
                q_low=args.q_low,
                fold_ids=fold_ids,
                ridge=args.ridge,
            )
            if control_names is None:
                control_names = names
            derivative_contrib = signed_tail_regression_estimator(data, cfg=cfg, fold_ids=fold_ids)
            estimate_rows.extend(
                replicate_records(
                    replicate=rep,
                    horizon=horizon,
                    product_truth=product_truth,
                    derivative_truth=derivative_truth,
                    product_contribs=product_contribs,
                    derivative_contrib=derivative_contrib,
                )
            )
            weight_rows.append(
                {
                    "replicate": rep,
                    "horizon": horizon,
                    **weight_diagnostics,
                    "weight_second_moment_theory": weight_second_moment_theory,
                    "ess_fraction_theory": ess_fraction_theory,
                }
            )
            if rep % 100 == 0:
                print(f"Completed horizon {horizon}: {rep}/{args.replicates} replicates")

    estimate_summary = summarize_estimates(estimate_rows, exact_product_raw_estimator_variance)
    weight_summary = summarize_weights(weight_rows)

    estimate_fields = [
        "replicate",
        "horizon",
        "estimator",
        "target",
        "truth",
        "estimate",
        "bias",
        "estimated_se",
        "contribution_sd",
    ]
    estimate_summary_fields = [
        "horizon",
        "estimator",
        "target",
        "replicates",
        "truth",
        "mean_estimate",
        "bias",
        "abs_bias",
        "mc_variance",
        "mc_sd",
        "theory_estimator_variance",
        "mean_estimated_se",
        "mc_variance_ratio_vs_derivative_tail",
        "theory_variance_ratio_vs_derivative_tail",
    ]
    weight_fields = [
        "replicate",
        "horizon",
        "weight_mean",
        "weight_sd",
        "weight_cv",
        "weight_q50",
        "weight_q90",
        "weight_q99",
        "weight_max",
        "ess",
        "ess_fraction",
        "weight_second_moment_theory",
        "ess_fraction_theory",
    ]
    weight_summary_fields = [
        "horizon",
        "replicates",
        "weight_mean_mean",
        "weight_mean_median",
        "weight_sd_mean",
        "weight_sd_median",
        "weight_cv_mean",
        "weight_cv_median",
        "weight_q50_mean",
        "weight_q50_median",
        "weight_q90_mean",
        "weight_q90_median",
        "weight_q99_mean",
        "weight_q99_median",
        "weight_max_mean",
        "weight_max_median",
        "ess_fraction_mean",
        "ess_fraction_median",
        "weight_second_moment_theory",
        "ess_fraction_theory",
    ]
    truth_fields = ["horizon", "target", "truth", "description"]

    write_csv(out / "product_weight_variance_replicates.csv", estimate_rows, estimate_fields)
    write_csv(out / "product_weight_variance_summary.csv", estimate_summary, estimate_summary_fields)
    write_csv(out / "product_weight_diagnostics_replicates.csv", weight_rows, weight_fields)
    write_csv(out / "product_weight_diagnostics_summary.csv", weight_summary, weight_summary_fields)
    write_csv(out / "product_weight_variance_truths.csv", truth_rows, truth_fields)
    write_tex_table(out / "product_weight_variance_summary.tex", estimate_summary, weight_summary)
    write_instability_tex_table(
        out / "product_weight_instability_summary.tex",
        estimate_summary,
        weight_summary,
        sample_size=args.n,
    )
    (out / "product_weight_variance_caption.tex").write_text(
        "\\newcommand{\\ProductWeightVarianceCaption}{Bias and Monte Carlo variance "
        "diagnostic for long-term average outcomes. Product rows target the finite "
        "stochastic boundary-policy value with treatment probability "
        f"{args.q_high:.2f} in latent state $Z_u=1$ and {args.q_low:.2f} in "
        "latent state $Z_u=0$; the derivative row targets the local signed-state "
        "derivative and uses tail regressions. Bias is computed against each "
        "row's own target. The exact variance column gives the finite-state "
        "raw product-weight estimator variance when available; ratio columns "
        "compare against the derivative-with-tail-regression Monte Carlo "
        "variance at the same horizon.}\n"
    )

    output_files = [
        out / "product_weight_variance_replicates.csv",
        out / "product_weight_variance_summary.csv",
        out / "product_weight_diagnostics_replicates.csv",
        out / "product_weight_diagnostics_summary.csv",
        out / "product_weight_variance_truths.csv",
        out / "product_weight_variance_summary.tex",
        out / "product_weight_instability_summary.tex",
        out / "product_weight_variance_caption.tex",
    ]
    manifest = {
        "shared_estimation_sources": shared_source_hashes(),
        "source_hashes": study_source_hashes(Path(__file__),
                                             Path(__file__).with_name("section72_73_common.py")),
        "script": "simulation_study/simulate_product_weight_variance.py",
        "script_sha256": sha256(Path(__file__).resolve()),
        "command": " ".join(["python3", *sys.argv]),
        "git_commit_at_generation": git_commit(),
        "python": sys.version,
        "platform": platform.platform(),
        "settings": {
            "dgp": "section72_baseline",
            "n": args.n,
            "replicates_per_horizon": args.replicates,
            "folds": args.folds,
            "seed": args.seed,
            "horizons": args.horizons,
            "q_high": args.q_high,
            "q_low": args.q_low,
            "ridge": args.ridge,
        },
        "scientific_note": (
            "Product-weight estimators target E_q(U_L). The derivative-tail estimator targets "
            "the local signed-state derivative. Bias is target-specific; variance ratios are "
            "reported to compare estimator stability as the long-term outcome horizon grows."
        ),
        "exact_product_raw_estimator_variance": {
            str(horizon): value for horizon, value in exact_product_raw_estimator_variance.items()
        },
        "product_control_variates": {
            "construction": "C_i=sum_u W_{i,u-1} phi_u(H_iu) {R_iu-1}",
            "orthogonality": "E{R_u-1|H_u}=0 implies E(C_i)=0 for predictable phi_u.",
            "features": control_names,
            "fit": f"{args.folds}-fold cross-fitted ridge regression without centering controls",
        },
        "boundary_policy": "q_u(1|Z_u=1)=q_high; q_u(1|Z_u=0)=q_low",
        "derivative_direction": "g_u(Z_u)=+1 if Z_u=1 and -1 if Z_u=0",
        "utility": "For each horizon L, U_L = L^{-1} sum_{u=1}^L Y_{u+1}; the window ends at the study horizon.",
        "outputs": {str(path.relative_to(out)): sha256(path) for path in output_files},
    }
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    print(json.dumps({"estimate_summary": estimate_summary, "weight_summary": weight_summary}, indent=2))


if __name__ == "__main__":
    main()
