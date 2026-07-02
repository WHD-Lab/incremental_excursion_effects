from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

from section72_73_common import (
    SimConfig,
    baseline_config,
    clip_prob,
    crossfit_tail_predictions,
    exact_recursions,
    expit,
    full_utility,
    make_fold_ids,
    next_burden,
    next_state_prob_scalar,
    null_gradient_config,
    reward_prob,
    simulate_dataset,
    tail_utilities,
    treatment_prob,
    write_csv,
    write_run_manifest,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Section 6.4 pessimistic natural-gradient policy-improvement simulation."
    )
    parser.add_argument(
        "--n-grid",
        type=str,
        default="300,100,50",
        help="Comma-separated sample sizes per replicate.",
    )
    parser.add_argument("--r", type=int, default=1000, help="Number of Monte Carlo replicates.")
    parser.add_argument("--seed", type=int, default=20260601, help="Random seed.")
    parser.add_argument(
        "--scenarios",
        type=str,
        default="nonnull,null",
        help="Comma-separated scenarios to run: nonnull and/or null.",
    )
    parser.add_argument(
        "--folds",
        type=int,
        default=5,
        help="Number of individual-level cross-fitting folds.",
    )
    parser.add_argument("--alpha", type=float, default=0.05, help="Gradient ellipsoid error level.")
    parser.add_argument(
        "--c-grid",
        type=str,
        default="0.002,0.005,0.01,0.02,0.05",
        help="Comma-separated trust-region radii.",
    )
    parser.add_argument(
        "--main-c",
        type=float,
        default=0.01,
        help="Trust-region radius shown in the manuscript table; the full grid is retained in CSV outputs.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("simulation_study") / "output" / "section74_final",
        help="Output directory for CSV summaries.",
    )
    parser.add_argument(
        "--optimizer-tol",
        type=float,
        default=1e-10,
        help="Absolute tolerance for deterministic pessimistic optimizer.",
    )
    return parser.parse_args()


def scenario_config(name: str) -> SimConfig:
    if name == "nonnull":
        return baseline_config()
    if name == "null":
        return null_gradient_config()
    raise ValueError(f"Unknown scenario '{name}'. Use 'nonnull' and/or 'null'.")


def scenario_label(name: str) -> str:
    return {"nonnull": "Non-null", "null": "Null"}.get(name, name)


def regularized_lower_gamma(shape: float, x: float) -> float:
    """Regularized lower incomplete gamma P(shape, x)."""
    if shape <= 0:
        raise ValueError("shape must be positive")
    if x < 0:
        raise ValueError("x must be nonnegative")
    if x == 0:
        return 0.0
    eps = 1e-14
    fpmin = 1e-300
    log_scale = -x + shape * math.log(x) - math.lgamma(shape)
    if x < shape + 1:
        term = 1.0 / shape
        total = term
        ap = shape
        for _ in range(10000):
            ap += 1.0
            term *= x / ap
            total += term
            if abs(term) <= abs(total) * eps:
                return float(total * math.exp(log_scale))
        raise RuntimeError("regularized gamma series did not converge")

    b = x + 1.0 - shape
    c = 1.0 / fpmin
    d = 1.0 / max(b, fpmin)
    h = d
    for i in range(1, 10000):
        an = -i * (i - shape)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) <= eps:
            return float(1.0 - math.exp(log_scale) * h)
    raise RuntimeError("regularized gamma continued fraction did not converge")


def chi_square_cdf(x: float, df: int) -> float:
    if df <= 0:
        raise ValueError("df must be positive")
    return regularized_lower_gamma(0.5 * df, 0.5 * x)


def chi_square_quantile(prob: float, df: int, tol: float = 1e-12) -> float:
    """Numerically invert the chi-square CDF without relying on SciPy."""
    if not 0 < prob < 1:
        raise ValueError("prob must lie in (0, 1)")
    if df <= 0:
        raise ValueError("df must be positive")
    lo = 0.0
    hi = float(max(df, 1))
    while chi_square_cdf(hi, df) < prob:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if chi_square_cdf(mid, df) < prob:
            lo = mid
        else:
            hi = mid
        if hi - lo <= tol * max(1.0, hi):
            break
    return float(0.5 * (lo + hi))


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
    return 0.5 * (mat + mat.T) + ridge * np.eye(mat.shape[0])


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


def pessimistic_unit_direction(
    gamma_hat: np.ndarray,
    mat_hat: np.ndarray,
    sigma_hat: np.ndarray,
    n: int,
    chi_sq: float,
    optimizer_tol: float,
) -> tuple[np.ndarray, float]:
    """Solve the unit-radius pessimistic update deterministically.

    In whitened coordinates x = M^{1/2} eta, the unit-radius problem is
        max_{||x|| <= 1} a'x - rho * sqrt(x' B x).
    By a minimax identity, the optimal value is the Euclidean distance from
    the whitened gradient a to the ellipsoid {B^{1/2}z: ||z|| <= rho}.  The
    projection onto that ellipsoid is found by solving one scalar KKT equation.
    """
    mat_reg = regularize(mat_hat)
    sigma_reg = regularize(sigma_hat)
    try:
        chol = np.linalg.cholesky(mat_reg)
    except np.linalg.LinAlgError:
        mat_reg = regularize(mat_hat, ridge=1e-6)
        chol = np.linalg.cholesky(mat_reg)

    whitened_gamma = np.linalg.solve(chol, gamma_hat)
    chol_inv = np.linalg.solve(chol, np.eye(gamma_hat.size))
    whitened_sigma = regularize(chol_inv @ sigma_reg @ chol_inv.T, ridge=0.0)
    eigvals, eigvecs = np.linalg.eigh(whitened_sigma)
    eigvals = np.maximum(eigvals, 0.0)
    b = eigvecs.T @ whitened_gamma
    rho = math.sqrt(chi_sq / n)

    if np.linalg.norm(b) <= optimizer_tol:
        return np.zeros_like(gamma_hat), 0.0

    eig_tol = optimizer_tol * max(1.0, float(np.max(eigvals)))
    positive = eigvals > eig_tol
    projected = np.zeros_like(b)

    if rho > 0 and np.any(positive):
        scaled_sq = float(np.sum((b[positive] ** 2) / eigvals[positive]))
        zero_residual = float(np.linalg.norm(b[~positive]))
        if zero_residual <= optimizer_tol and scaled_sq <= rho**2 + optimizer_tol:
            return np.zeros_like(gamma_hat), 0.0

        def boundary_gap(mu: float) -> float:
            denom = eigvals[positive] + mu
            return float(np.sum((b[positive] ** 2) * eigvals[positive] / (denom**2)) - rho**2)

        lo = 0.0
        hi = max(1.0, float(np.max(eigvals[positive])))
        while boundary_gap(hi) > 0:
            hi *= 2.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if boundary_gap(mid) > 0:
                lo = mid
            else:
                hi = mid
            if hi - lo <= optimizer_tol * max(1.0, hi):
                break
        mu = 0.5 * (lo + hi)
        projected[positive] = b[positive] * eigvals[positive] / (eigvals[positive] + mu)

    residual = b - projected
    unit_value = float(np.linalg.norm(residual))
    if unit_value <= optimizer_tol:
        return np.zeros_like(gamma_hat), 0.0
    unit_x = eigvecs @ (residual / unit_value)
    unit_eta = np.linalg.solve(chol.T, unit_x)
    return unit_eta, unit_value


def pessimistic_update(
    gamma_hat: np.ndarray,
    mat_hat: np.ndarray,
    sigma_hat: np.ndarray,
    n: int,
    chi_sq: float,
    c_val: float,
    optimizer_tol: float,
) -> tuple[np.ndarray, float]:
    unit_eta, unit_lcb = pessimistic_unit_direction(
        gamma_hat,
        mat_hat,
        sigma_hat,
        n,
        chi_sq,
        optimizer_tol,
    )
    if unit_lcb <= optimizer_tol:
        return np.zeros_like(gamma_hat), 0.0
    eta = math.sqrt(c_val) * unit_eta
    lcb = lcb_linear(eta, gamma_hat, sigma_hat, n, chi_sq)
    if lcb <= optimizer_tol:
        return np.zeros_like(gamma_hat), 0.0
    return eta, float(lcb)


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


def policy_value_components(
    exact: dict[str, object],
    cfg: SimConfig,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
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
                    p_next_s = next_state_prob_scalar(time_idx, state, action, y_next, cfg)
                    new_b = next_burden(state[2], action, cfg)
                    transition[u, state_idx, action, mapping[(0, y_next, new_b)]] += (
                        p_y * (1 - p_next_s)
                    )
                    transition[u, state_idx, action, mapping[(1, y_next, new_b)]] += (
                        p_y * p_next_s
                    )
    return initial_dist, reward, transition


def value_under_eta(eta: np.ndarray, exact: dict[str, object], cfg: SimConfig) -> float:
    if "_policy_value_components" not in exact:
        exact["_policy_value_components"] = policy_value_components(exact, cfg)
    initial_dist, reward, transition = exact["_policy_value_components"]
    states_arr = np.array(exact["states"], dtype=int)
    weights = exact["weights"]
    dist = initial_dist.copy()
    value = 0.0
    for u in range(cfg.horizon):
        q_eta = tilted_prob(u + 1, states_arr, cfg, eta)
        expected_reward = (
            (1 - q_eta) * reward[u, :, 0] + q_eta * reward[u, :, 1]
        )
        value += weights[u] * float(dist @ expected_reward)
        if u < cfg.horizon - 1:
            transition_eta = (
                (1 - q_eta)[:, None] * transition[u, :, 0, :]
                + q_eta[:, None] * transition[u, :, 1, :]
            )
            dist = dist @ transition_eta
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


def crossfit_gradient_contributions(
    dataset: dict[str, np.ndarray],
    cfg: SimConfig,
    weights: np.ndarray,
    fold_ids: np.ndarray,
) -> np.ndarray:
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
    keys = sorted(
        {
            (r["scenario"], r["n"], r["gradient_estimator"], r["method"], r["c"])
            for r in records
        }
    )
    out = []
    for scenario, n, gradient_estimator, method, c_val in keys:
        rows = [
            r
            for r in records
            if r["scenario"] == scenario
            and r["n"] == n
            and r["gradient_estimator"] == gradient_estimator
            and r["method"] == method
            and r["c"] == c_val
        ]
        rec = np.array([float(r["recommend"]) for r in rows])
        recommended = [r for r in rows if float(r["recommend"]) > 0]
        pos_given = float("nan")
        if recommended:
            pos_given = float(np.mean([float(r["candidate_linear_improvement"]) > 0 for r in recommended]))
        bad_recommend = np.array(
            [
                float(r["recommend"]) > 0
                and float(r["candidate_linear_improvement"]) <= 0
                for r in rows
            ],
            dtype=float,
        )
        coverage_values = np.array([float(r["ellipsoid_hit"]) for r in rows], dtype=float)
        finite_coverage = coverage_values[np.isfinite(coverage_values)]
        out.append(
            {
                "scenario": scenario,
                "n": n,
                "gradient_estimator": gradient_estimator,
                "method": method,
                "c": c_val,
                "recommend_rate": float(np.mean(rec)),
                "bad_recommend_rate": float(np.mean(bad_recommend)),
                "positive_linear_if_recommended": pos_given,
                "mean_lcb": float(np.mean([float(r["lcb"]) for r in rows])),
                "mean_candidate_linear_improvement": float(np.mean([float(r["candidate_linear_improvement"]) for r in rows])),
                "mean_applied_value_gain": float(np.mean([float(r["applied_value_gain"]) for r in rows])),
                "mean_shift_p90": float(np.mean([float(r["shift_p90"]) for r in rows])),
                "ellipsoid_coverage": (
                    float(np.mean(finite_coverage)) if finite_coverage.size else float("nan")
                ),
            }
        )
    return out


def summary_row(
    rows: list[dict[str, object]],
    *,
    scenario: str,
    n: int,
    gradient_estimator: str,
    method: str,
    c_val: float,
) -> dict[str, object]:
    matches = [
        row
        for row in rows
        if row["scenario"] == scenario
        and int(row["n"]) == n
        and row["gradient_estimator"] == gradient_estimator
        and row["method"] == method
        and math.isclose(float(row["c"]), c_val)
    ]
    if len(matches) != 1:
        raise RuntimeError(
            "Expected one summary row for "
            f"scenario={scenario}, n={n}, estimator={gradient_estimator}, "
            f"method={method}, c={c_val}"
        )
    return matches[0]


def write_tex_table(
    path: Path,
    rows: list[dict[str, object]],
    scenarios: list[str],
    n_grid: list[int],
    main_c: float,
) -> None:
    def probability_text(value: object) -> str:
        number = float(value)
        return f"{number:.3f}" if np.isfinite(number) else "--"

    lines = [
        r"\begin{tabular}{llrrrrrrrr}",
        r"\hline",
        (
            r"Scenario & $n$ & Oracle gain & Plug-in gain & "
            r"Plug-in bad rec. & LCB gain & LCB rec. & LCB bad rec. & "
            r"Cover & Shift p90 \\"
        ),
        r"\hline",
    ]
    for scenario in scenarios:
        for n in n_grid:
            oracle = summary_row(
                rows,
                scenario=scenario,
                n=n,
                gradient_estimator="truth",
                method="oracle",
                c_val=main_c,
            )
            plugin = summary_row(
                rows,
                scenario=scenario,
                n=n,
                gradient_estimator="crossfit_tail",
                method="plugin_ng",
                c_val=main_c,
            )
            pess = summary_row(
                rows,
                scenario=scenario,
                n=n,
                gradient_estimator="crossfit_tail",
                method="pessimistic_lcb",
                c_val=main_c,
            )
            lines.append(
                f"{scenario_label(scenario)} & {n} & "
                f"{1e4 * float(oracle['mean_applied_value_gain']):.3f} & "
                f"{1e4 * float(plugin['mean_applied_value_gain']):.3f} & "
                f"{probability_text(plugin['bad_recommend_rate'])} & "
                f"{1e4 * float(pess['mean_applied_value_gain']):.3f} & "
                f"{probability_text(pess['recommend_rate'])} & "
                f"{probability_text(pess['bad_recommend_rate'])} & "
                f"{probability_text(pess['ellipsoid_coverage'])} & "
                f"{float(pess['mean_shift_p90']):.3f} \\\\"
            )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_appendix_tex_table(
    path: Path,
    rows: list[dict[str, object]],
    scenarios: list[str],
    n_grid: list[int],
    c_grid: list[float],
) -> None:
    def probability_text(value: object) -> str:
        number = float(value)
        return f"{number:.3f}" if np.isfinite(number) else "--"

    lines = [
        r"\begin{tabular}{lrrrrrrrrrr}",
        r"\hline",
        (
            r"Scenario & $n$ & $c$ & Oracle gain & Plug-in gain & "
            r"Plug-in bad rec. & LCB gain & LCB rec. & LCB bad rec. & "
            r"Cover & Shift p90 \\"
        ),
        r"\hline",
    ]
    for scenario in scenarios:
        for n in n_grid:
            for c_val in c_grid:
                oracle = summary_row(
                    rows,
                    scenario=scenario,
                    n=n,
                    gradient_estimator="truth",
                    method="oracle",
                    c_val=c_val,
                )
                plugin = summary_row(
                    rows,
                    scenario=scenario,
                    n=n,
                    gradient_estimator="crossfit_tail",
                    method="plugin_ng",
                    c_val=c_val,
                )
                pess = summary_row(
                    rows,
                    scenario=scenario,
                    n=n,
                    gradient_estimator="crossfit_tail",
                    method="pessimistic_lcb",
                    c_val=c_val,
                )
                lines.append(
                    f"{scenario_label(scenario)} & {n} & {c_val:.3f} & "
                    f"{1e4 * float(oracle['mean_applied_value_gain']):.3f} & "
                    f"{1e4 * float(plugin['mean_applied_value_gain']):.3f} & "
                    f"{probability_text(plugin['bad_recommend_rate'])} & "
                    f"{1e4 * float(pess['mean_applied_value_gain']):.3f} & "
                    f"{probability_text(pess['recommend_rate'])} & "
                    f"{probability_text(pess['bad_recommend_rate'])} & "
                    f"{probability_text(pess['ellipsoid_coverage'])} & "
                    f"{float(pess['mean_shift_p90']):.3f} \\\\"
                )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_caption(
    path: Path,
    *,
    r: int,
    folds: int,
    alpha: float,
    optimizer_tol: float,
    main_c: float,
) -> None:
    tol_exp = int(round(math.log10(optimizer_tol))) if optimizer_tol > 0 else 0
    if optimizer_tol > 0 and math.isclose(optimizer_tol, 10.0**tol_exp):
        tol_text = f"10^{{{tol_exp}}}"
    else:
        tol_text = f"{optimizer_tol:.1e}"
    path.write_text(
        "\\newcommand{\\SectionFourCaption}{Operating characteristics of the "
        "primary feasible plug-in and pessimistic natural-gradient updates, "
        f"based on {r} Monte Carlo replicates in the non-null and null-gradient "
        f"scenarios. Feasible gradients use {folds}-fold "
        "individual-level cross-fitting. The pessimistic update uses the exact "
        f"$\\chi^2_{{5,{1 - alpha:.2f}}}$ cutoff and a deterministic optimizer "
        f"with tolerance ${tol_text}$. The table reports $c={main_c:.3f}$; the "
        "full trust-region radius grid is retained in the reproducible CSV "
        "outputs. Gains are multiplied by $10^4$; ``bad rec.'' is the Monte "
        "Carlo probability of recommending an update with nonpositive true "
        "linearized improvement; ``Shift p90'' is the mean 90th percentile "
        "absolute treatment-probability shift.}\n",
        encoding="utf-8",
    )


def main() -> None:
    args = parse_args()
    scenarios = [x.strip() for x in args.scenarios.split(",") if x.strip()]
    if not scenarios:
        raise ValueError("At least one scenario must be requested")
    if len(set(scenarios)) != len(scenarios):
        raise ValueError("Scenarios must be unique")
    cfgs = {scenario: scenario_config(scenario) for scenario in scenarios}
    n_grid = [int(x) for x in args.n_grid.split(",") if x.strip()]
    if not n_grid or any(n < args.folds for n in n_grid):
        raise ValueError("Every sample size must be at least the number of folds")
    c_grid = [float(x) for x in args.c_grid.split(",") if x.strip()]
    if not c_grid or any(c <= 0 for c in c_grid):
        raise ValueError("Trust-region radii must be positive")
    if not any(math.isclose(args.main_c, c_val) for c_val in c_grid):
        raise ValueError("--main-c must be one of the values in --c-grid")
    chi_sq = chi_square_quantile(1 - args.alpha, 5)

    truth_rows = []
    rng = np.random.default_rng(args.seed)
    records: list[dict[str, object]] = []

    for scenario in scenarios:
        cfg = cfgs[scenario]
        exact = exact_recursions(cfg)
        weights = exact["weights"]
        gamma_true, mat_true = exact_gradient_metric(exact, cfg)
        base_value = value_under_eta(np.zeros(5), exact, cfg)

        for n in n_grid:
            for c_val in c_grid:
                eta_oracle = trust_region_update(gamma_true, mat_true, c_val)
                truth_rows.append(
                    {
                        "scenario": scenario,
                        "config": cfg.name,
                        "n": n,
                        "r": args.r,
                        "folds": args.folds,
                        "alpha": args.alpha,
                        "chi_square_cutoff": chi_sq,
                        "c": c_val,
                        "base_value": base_value,
                        "oracle_linear_improvement": float(eta_oracle @ gamma_true),
                        "oracle_value_gain": value_under_eta(eta_oracle, exact, cfg)
                        - base_value,
                        **{
                            f"gamma_{j}": float(gamma_true[j])
                            for j in range(gamma_true.size)
                        },
                    }
                )

        for n in n_grid:
            for rep in range(args.r):
                rep_rng = np.random.default_rng(rng.integers(1, 2**31 - 1))
                data = simulate_dataset(n, cfg, rep_rng)
                fold_ids = make_fold_ids(n, args.folds, rep_rng)
                contribution_sets = {
                    "crossfit_tail": crossfit_gradient_contributions(
                        data,
                        cfg,
                        weights,
                        fold_ids,
                    ),
                    "oracle_tail": gradient_contributions(data, exact, cfg),
                }
                mat_hat = estimate_metric(data, cfg)

                for c_val in c_grid:
                    for method, eta_candidate, recommend in (
                        ("no_update", np.zeros(5), 0.0),
                        ("oracle", trust_region_update(gamma_true, mat_true, c_val), 1.0),
                    ):
                        shifts = probability_shift_stats(data, cfg, eta_candidate)
                        records.append(
                            {
                                "scenario": scenario,
                                "config": cfg.name,
                                "n": n,
                                "replicate": rep + 1,
                                "gradient_estimator": "truth",
                                "method": method,
                                "c": c_val,
                                "recommend": recommend,
                                "lcb": float("nan"),
                                "candidate_linear_improvement": float(
                                    eta_candidate @ gamma_true
                                ),
                                "applied_linear_improvement": float(
                                    eta_candidate @ gamma_true
                                ),
                                "candidate_value_gain": value_under_eta(
                                    eta_candidate,
                                    exact,
                                    cfg,
                                )
                                - base_value,
                                "applied_value_gain": value_under_eta(
                                    eta_candidate,
                                    exact,
                                    cfg,
                                )
                                - base_value,
                                "ellipsoid_hit": float("nan"),
                                **shifts,
                            }
                        )

                    for gradient_estimator, contrib in contribution_sets.items():
                        gamma_hat = np.mean(contrib, axis=0)
                        sigma_hat = np.cov(contrib, rowvar=False, ddof=1)
                        diff = gamma_true - gamma_hat
                        ellipsoid_hit = float(
                            n
                            * diff
                            @ np.linalg.solve(regularize(sigma_hat), diff)
                            <= chi_sq
                        )
                        eta_plugin = trust_region_update(gamma_hat, mat_hat, c_val)
                        eta_pess, lcb_pess = pessimistic_update(
                            gamma_hat,
                            mat_hat,
                            sigma_hat,
                            n,
                            chi_sq,
                            c_val,
                            args.optimizer_tol,
                        )
                        for method, eta_candidate, lcb_val, recommend in (
                            (
                                "plugin_ng",
                                eta_plugin,
                                lcb_linear(
                                    eta_plugin,
                                    gamma_hat,
                                    sigma_hat,
                                    n,
                                    chi_sq,
                                ),
                                1.0,
                            ),
                            (
                                "pessimistic_lcb",
                                eta_pess,
                                lcb_pess,
                                float(lcb_pess > 0),
                            ),
                        ):
                            eta_applied = (
                                eta_candidate if recommend > 0 else np.zeros(5)
                            )
                            shifts = probability_shift_stats(data, cfg, eta_applied)
                            records.append(
                                {
                                    "scenario": scenario,
                                    "config": cfg.name,
                                    "n": n,
                                    "replicate": rep + 1,
                                    "gradient_estimator": gradient_estimator,
                                    "method": method,
                                    "c": c_val,
                                    "recommend": recommend,
                                    "lcb": lcb_val,
                                    "candidate_linear_improvement": float(
                                        eta_candidate @ gamma_true
                                    ),
                                    "applied_linear_improvement": float(
                                        eta_applied @ gamma_true
                                    ),
                                    "candidate_value_gain": value_under_eta(
                                        eta_candidate,
                                        exact,
                                        cfg,
                                    )
                                    - base_value,
                                    "applied_value_gain": value_under_eta(
                                        eta_applied,
                                        exact,
                                        cfg,
                                    )
                                    - base_value,
                                    "ellipsoid_hit": ellipsoid_hit,
                                    **shifts,
                                }
                            )
                if (rep + 1) % 20 == 0 or rep + 1 == args.r:
                    print(
                        f"Completed scenario={scenario}, n={n}, "
                        f"replicate {rep + 1}/{args.r}"
                    )

    summary = summarise(records)
    truth_path = args.out / "section74_truth.csv"
    replicates_path = args.out / "section74_replicates.csv"
    summary_path = args.out / "section74_summary.csv"
    table_path = args.out / "section74_summary.tex"
    appendix_table_path = args.out / "section74_full_grid_summary.tex"
    caption_path = args.out / "section74_caption.tex"
    write_csv(truth_path, truth_rows)
    write_csv(replicates_path, records)
    write_csv(summary_path, summary)
    write_tex_table(table_path, summary, scenarios, n_grid, args.main_c)
    write_appendix_tex_table(appendix_table_path, summary, scenarios, n_grid, c_grid)
    write_caption(
        caption_path,
        r=args.r,
        folds=args.folds,
        alpha=args.alpha,
        optimizer_tol=args.optimizer_tol,
        main_c=args.main_c,
    )
    command = (
        "python3 simulation_study/"
        "simulate_section74_pessimistic_policy_improvement.py "
        f"--r {args.r} --n-grid {args.n_grid} --scenarios {args.scenarios} "
        f"--folds {args.folds} "
        f"--seed {args.seed} --alpha {args.alpha} --c-grid {args.c_grid} "
        f"--main-c {args.main_c} --out {args.out} "
        f"--optimizer-tol {args.optimizer_tol}"
    )
    write_run_manifest(
        args.out / "run_manifest.json",
        script_path=Path(
            "simulation_study/simulate_section74_pessimistic_policy_improvement.py"
        ),
        command=command,
        parameters={
            "sample_sizes": n_grid,
            "replicates": args.r,
            "seed": args.seed,
            "scenarios": scenarios,
            "folds": args.folds,
            "alpha": args.alpha,
            "trust_region_radii": c_grid,
            "manuscript_table_radius": args.main_c,
            "chi_square_cutoff": chi_sq,
            "optimizer_tolerance": args.optimizer_tol,
        },
        scientific_design={
            "utility": "uniform average of outcomes over the full horizon",
            "scenarios": {
                "nonnull": (
                    "baseline Section 6.2 data-generating mechanism with "
                    "nonzero action effects on immediate outcomes and state "
                    "transitions"
                ),
                "null": (
                    "matched design with the same randomized policy and utility "
                    "but no action effect on rewards or state transitions, so "
                    "the true policy-gradient vector is zero"
                ),
            },
            "policy_features": [
                "intercept",
                "current binary state",
                "lagged outcome",
                "scaled cumulative burden",
                "scaled decision time",
            ],
            "feasible_gradient": (
                "vector tail pseudo-outcome with the complete continuation "
                "recursion cross-fitted by individual"
            ),
            "oracle_tail_gradient": "benchmark only, retained in CSV summaries",
            "confidence_cutoff": "exact chi-square quantile from numerical CDF inversion",
            "pessimistic_optimizer": (
                "deterministic ellipsoid-projection solution of the whitened "
                "second-order cone problem"
            ),
        },
        outputs=[
            truth_path,
            replicates_path,
            summary_path,
            table_path,
            appendix_table_path,
            caption_path,
        ],
    )


if __name__ == "__main__":
    main()
