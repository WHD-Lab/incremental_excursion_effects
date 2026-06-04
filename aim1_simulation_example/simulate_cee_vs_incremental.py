import argparse
import csv
import math
import shutil
from functools import lru_cache
from pathlib import Path

import numpy as np


def log_beta(a: int, b: int) -> float:
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


@lru_cache(maxsize=None)
def thompson_prob_beta_greater(alpha1: int, beta1: int, alpha0: int, beta0: int) -> float:
    """
    Closed-form finite-sum for P(theta1 > theta0) where:
      theta1 ~ Beta(alpha1, beta1), theta0 ~ Beta(alpha0, beta0)
    with integer shape parameters.
    """
    if alpha1 <= 0 or beta1 <= 0 or alpha0 <= 0 or beta0 <= 0:
        raise ValueError("Beta parameters must be positive integers.")

    base_denom = log_beta(alpha0, beta0)
    total = 0.0
    for k in range(alpha1):
        numer_log = log_beta(alpha0 + k, beta1 + beta0)
        denom_log = (
            math.log(beta1 + k)
            + log_beta(1 + k, beta1)
            + base_denom
        )
        total += math.exp(numer_log - denom_log)
    return min(max(total, 0.0), 1.0)


def reward_probability(s: np.ndarray, a: np.ndarray, u: np.ndarray, b0: float, b1: float, d0: float, d1: float) -> np.ndarray:
    baseline = np.where(s == 0, b0, b1)
    treat_effect = np.where(s == 0, d0, d1 * u)
    p = baseline + a * treat_effect
    return np.clip(p, 1e-6, 1 - 1e-6)


def run_one_replicate(
    rng: np.random.Generator,
    n: int,
    t_horizon: int,
    b0: float,
    b1: float,
    d0: float,
    d1: float,
    clip_lo: float,
    clip_hi: float,
):
    # Latent type U_i in {-1,+1}
    u = np.where(rng.random(n) < 0.5, -1, 1).astype(int)

    # ------------------------------
    # MRT phase: A_it ~ Bernoulli(0.5)
    # ------------------------------
    s_mrt = rng.binomial(1, 0.5, size=(n, t_horizon)).astype(int)
    a_mrt = rng.binomial(1, 0.5, size=(n, t_horizon)).astype(int)
    y_mrt = np.zeros((n, t_horizon), dtype=int)

    for t in range(t_horizon):
        probs = reward_probability(s_mrt[:, t], a_mrt[:, t], u, b0, b1, d0, d1)
        y_mrt[:, t] = rng.binomial(1, probs)

    # Empirical CEE by state from MRT phase
    cee_est = {}
    for s in (0, 1):
        idx = s_mrt == s
        treated = (a_mrt == 1) & idx
        control = (a_mrt == 0) & idx
        treated_mean = y_mrt[treated].mean() if treated.sum() > 0 else np.nan
        control_mean = y_mrt[control].mean() if control.sum() > 0 else np.nan
        cee_est[s] = treated_mean - control_mean

    # ------------------------------
    # Deployment phase: individual TS
    # ------------------------------
    alpha = np.ones((n, 2, 2), dtype=int)  # (i, state, action)
    beta = np.ones((n, 2, 2), dtype=int)

    ts_rewards = np.zeros((n, t_horizon), dtype=int)
    ref_rewards = np.zeros((n, t_horizon), dtype=int)
    oracle_rewards = np.zeros((n, t_horizon), dtype=int)

    p_ts_trace = np.zeros((n, t_horizon), dtype=float)
    s_dep_trace = np.zeros((n, t_horizon), dtype=int)

    inc_vals_s0 = []
    inc_vals_s1 = []
    inc_series_s0 = []
    inc_series_s1 = []
    inc_series_s1_deployable_g = []
    inc_series_s1_oracle_g = []

    for t in range(t_horizon):
        s_dep = rng.binomial(1, 0.5, size=n).astype(int)
        s_dep_trace[:, t] = s_dep
        p_ts = np.zeros(n, dtype=float)

        for i in range(n):
            s = s_dep[i]
            p = thompson_prob_beta_greater(
                int(alpha[i, s, 1]),
                int(beta[i, s, 1]),
                int(alpha[i, s, 0]),
                int(beta[i, s, 0]),
            )
            p_ts[i] = min(clip_hi, max(clip_lo, p))

        p_ts_trace[:, t] = p_ts
        a_ts = rng.binomial(1, p_ts).astype(int)

        # True treatment effect tau(H_it) for proximal case
        tau_true = np.where(s_dep == 0, d0, d1 * u)
        inc_contrib = p_ts * (1.0 - p_ts) * tau_true
        if np.any(s_dep == 0):
            m0 = float(inc_contrib[s_dep == 0].mean())
            inc_vals_s0.append(m0)
            inc_series_s0.append(m0)
        else:
            inc_series_s0.append(np.nan)
        if np.any(s_dep == 1):
            m1 = float(inc_contrib[s_dep == 1].mean())
            inc_vals_s1.append(m1)
            inc_series_s1.append(m1)
            # Deployable directional derivative: g = sign of posterior mean contrast
            # g_hat(H_it) = sign( E[theta1|H] - E[theta0|H] )
            mean_theta1 = alpha[np.arange(n), s_dep, 1] / (
                alpha[np.arange(n), s_dep, 1] + beta[np.arange(n), s_dep, 1]
            )
            mean_theta0 = alpha[np.arange(n), s_dep, 0] / (
                alpha[np.arange(n), s_dep, 0] + beta[np.arange(n), s_dep, 0]
            )
            g_hat = np.sign(mean_theta1 - mean_theta0)
            inc_contrib_deployable_g = p_ts * (1.0 - p_ts) * tau_true * g_hat
            inc_series_s1_deployable_g.append(
                float(inc_contrib_deployable_g[s_dep == 1].mean())
            )
            # Oracle directional derivative (benchmark): g = U
            inc_contrib_oracle_g = p_ts * (1.0 - p_ts) * tau_true * u
            inc_series_s1_oracle_g.append(
                float(inc_contrib_oracle_g[s_dep == 1].mean())
            )
        else:
            inc_series_s1.append(np.nan)
            inc_series_s1_deployable_g.append(np.nan)
            inc_series_s1_oracle_g.append(np.nan)

        probs_ts = reward_probability(s_dep, a_ts, u, b0, b1, d0, d1)
        y_ts = rng.binomial(1, probs_ts)
        ts_rewards[:, t] = y_ts

        # Reference policy pi_ref = 0.5
        a_ref = rng.binomial(1, 0.5, size=n).astype(int)
        probs_ref = reward_probability(s_dep, a_ref, u, b0, b1, d0, d1)
        ref_rewards[:, t] = rng.binomial(1, probs_ref)

        # Oracle policy treats iff true effect is positive
        a_oracle = np.where(tau_true > 0, 1, 0).astype(int)
        probs_oracle = reward_probability(s_dep, a_oracle, u, b0, b1, d0, d1)
        oracle_rewards[:, t] = rng.binomial(1, probs_oracle)

        # Posterior update only for realized (state, action)
        for i in range(n):
            s = s_dep[i]
            a = a_ts[i]
            alpha[i, s, a] += int(y_ts[i])
            beta[i, s, a] += int(1 - y_ts[i])

    mean_ts = ts_rewards.mean()
    mean_ref = ref_rewards.mean()
    mean_oracle = oracle_rewards.mean()

    value_gain = mean_ts - mean_ref
    oracle_gain = mean_oracle - mean_ref
    inc_s0 = float(np.mean(inc_vals_s0)) if inc_vals_s0 else np.nan
    inc_s1 = float(np.mean(inc_vals_s1)) if inc_vals_s1 else np.nan

    mask_state1 = s_dep_trace == 1
    mask_u_pos = u[:, None] == 1
    mask_u_neg = u[:, None] == -1
    late = np.arange(t_horizon) >= (t_horizon // 2)
    late_mask = np.zeros_like(s_dep_trace, dtype=bool)
    late_mask[:, late] = True

    mean_p_s1_u_pos = p_ts_trace[mask_state1 & mask_u_pos].mean()
    mean_p_s1_u_neg = p_ts_trace[mask_state1 & mask_u_neg].mean()
    mean_p_s1_u_pos_late = p_ts_trace[mask_state1 & mask_u_pos & late_mask].mean()
    mean_p_s1_u_neg_late = p_ts_trace[mask_state1 & mask_u_neg & late_mask].mean()

    # Time trajectory in state=1 by latent type
    series_pos = []
    series_neg = []
    for t in range(t_horizon):
        m_pos = (s_dep_trace[:, t] == 1) & (u == 1)
        m_neg = (s_dep_trace[:, t] == 1) & (u == -1)
        series_pos.append(p_ts_trace[m_pos, t].mean() if m_pos.any() else np.nan)
        series_neg.append(p_ts_trace[m_neg, t].mean() if m_neg.any() else np.nan)

    # Person-specific estimated time-averaged CEE in state 1 from MRT data
    # (difference in person-level means among times with S=1 and A=1 vs A=0)
    cee_person_s1 = np.full(n, np.nan, dtype=float)
    for i in range(n):
        mask_s1 = s_mrt[i, :] == 1
        y_treat = y_mrt[i, (a_mrt[i, :] == 1) & mask_s1]
        y_ctrl = y_mrt[i, (a_mrt[i, :] == 0) & mask_s1]
        if y_treat.size > 0 and y_ctrl.size > 0:
            cee_person_s1[i] = float(y_treat.mean() - y_ctrl.mean())

    return {
        "cee_s0": cee_est[0],
        "cee_s1": cee_est[1],
        "inc_s0": inc_s0,
        "inc_s1": inc_s1,
        "value_gain_ts_vs_ref": value_gain,
        "oracle_gain_vs_ref": oracle_gain,
        "mean_p_s1_u_pos": mean_p_s1_u_pos,
        "mean_p_s1_u_neg": mean_p_s1_u_neg,
        "late_mean_p_s1_u_pos": mean_p_s1_u_pos_late,
        "late_mean_p_s1_u_neg": mean_p_s1_u_neg_late,
        "trajectory_pos": np.array(series_pos),
        "trajectory_neg": np.array(series_neg),
        "inc_series_s0": np.array(inc_series_s0),
        "inc_series_s1": np.array(inc_series_s1),
        "inc_series_s1_deployable_g": np.array(inc_series_s1_deployable_g),
        "inc_series_s1_oracle_g": np.array(inc_series_s1_oracle_g),
        "cee_person_s1": cee_person_s1,
    }


def mean_sd(values):
    arr = np.array(values, dtype=float)
    return float(np.nanmean(arr)), float(np.nanstd(arr, ddof=1))


def mean_se_band(matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mean = np.nanmean(matrix, axis=0)
    counts = np.sum(~np.isnan(matrix), axis=0)
    sd = np.nanstd(matrix, axis=0, ddof=1)
    se = np.divide(sd, np.sqrt(np.maximum(counts, 1)), where=counts > 0)
    return mean, mean - 1.96 * se, mean + 1.96 * se


def pointwise_sd(matrix: np.ndarray) -> np.ndarray:
    return np.nanstd(matrix, axis=0, ddof=1)


def write_summary_table(path: Path, metrics: dict):
    rows = [
        ("State-0 CEE", "cee_s0"),
        ("State-1 CEE", "cee_s1"),
        ("State-0 incremental effect under TS", "inc_s0"),
        ("State-1 incremental effect under TS", "inc_s1"),
        ("TS value gain vs 0.5 policy", "value_gain_ts_vs_ref"),
        ("Oracle gain vs 0.5 policy", "oracle_gain_vs_ref"),
        ("Mean p_TS in state 1, U=+1", "mean_p_s1_u_pos"),
        ("Mean p_TS in state 1, U=-1", "mean_p_s1_u_neg"),
        ("Late mean p_TS in state 1, U=+1", "late_mean_p_s1_u_pos"),
        ("Late mean p_TS in state 1, U=-1", "late_mean_p_s1_u_neg"),
    ]

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["quantity", "mean", "mc_sd"])
        for label, key in rows:
            m, s = mean_sd(metrics[key])
            writer.writerow([label, f"{m:.6f}", f"{s:.6f}"])


def write_summary_table_tex(path: Path, metrics: dict):
    rows = [
        ("State-0 CEE", "cee_s0"),
        ("State-1 CEE", "cee_s1"),
        ("State-0 incremental effect under TS", "inc_s0"),
        ("State-1 incremental effect under TS", "inc_s1"),
        ("TS value gain vs 0.5 policy", "value_gain_ts_vs_ref"),
        ("Oracle gain vs 0.5 policy", "oracle_gain_vs_ref"),
        ("Mean p_TS in state 1, U=+1", "mean_p_s1_u_pos"),
        ("Mean p_TS in state 1, U=-1", "mean_p_s1_u_neg"),
        ("Late mean p_TS in state 1, U=+1", "late_mean_p_s1_u_pos"),
        ("Late mean p_TS in state 1, U=-1", "late_mean_p_s1_u_neg"),
    ]
    lines = []
    lines.append("\\begin{tabular}{lrr}")
    lines.append("\\hline")
    lines.append("Quantity & Mean & MC SD \\\\")
    lines.append("\\hline")
    for label, key in rows:
        m, s = mean_sd(metrics[key])
        safe_label = label.replace("_", "\\_")
        lines.append(f"{safe_label} & {m:.4f} & {s:.4f} \\\\")
    lines.append("\\hline")
    lines.append("\\end{tabular}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=300)
    parser.add_argument("--t", type=int, default=100)
    parser.add_argument("--r", type=int, default=200, help="Monte Carlo replicates")
    parser.add_argument("--seed", type=int, default=20260423)
    parser.add_argument("--out", type=str, default=".")
    parser.add_argument(
        "--talk-fig-dir",
        type=str,
        default=None,
        help="Optional central folder where generated PDF/PNG figures are copied.",
    )
    parser.add_argument("--skip-plots", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    fig_dir = out_dir / "figures"
    tab_dir = out_dir / "tables"
    fig_dir.mkdir(parents=True, exist_ok=True)
    tab_dir.mkdir(parents=True, exist_ok=True)

    b0, b1 = 0.35, 0.50
    d0, d1 = 0.05, 0.20
    clip_lo, clip_hi = 0.1, 0.9

    metrics = {
        "cee_s0": [],
        "cee_s1": [],
        "inc_s0": [],
        "inc_s1": [],
        "value_gain_ts_vs_ref": [],
        "oracle_gain_vs_ref": [],
        "mean_p_s1_u_pos": [],
        "mean_p_s1_u_neg": [],
        "late_mean_p_s1_u_pos": [],
        "late_mean_p_s1_u_neg": [],
    }
    traj_pos_all = []
    traj_neg_all = []
    inc_s0_time_all = []
    inc_s1_time_all = []
    inc_s1_deployable_g_time_all = []
    inc_s1_oracle_g_time_all = []
    cee_person_s1_all = []

    rng = np.random.default_rng(args.seed)
    for rep in range(args.r):
        rep_rng = np.random.default_rng(rng.integers(1, 2**31 - 1))
        out = run_one_replicate(
            rep_rng,
            n=args.n,
            t_horizon=args.t,
            b0=b0,
            b1=b1,
            d0=d0,
            d1=d1,
            clip_lo=clip_lo,
            clip_hi=clip_hi,
        )
        for key in metrics:
            metrics[key].append(out[key])
        traj_pos_all.append(out["trajectory_pos"])
        traj_neg_all.append(out["trajectory_neg"])
        inc_s0_time_all.append(out["inc_series_s0"])
        inc_s1_time_all.append(out["inc_series_s1"])
        inc_s1_deployable_g_time_all.append(out["inc_series_s1_deployable_g"])
        inc_s1_oracle_g_time_all.append(out["inc_series_s1_oracle_g"])
        cee_person_s1_all.append(out["cee_person_s1"])
        if (rep + 1) % 20 == 0:
            print(f"Completed {rep + 1} / {args.r} replicates")

    # Time-series summaries used by manuscript plots and diagnostics.
    traj_pos_mat = np.vstack(traj_pos_all)
    traj_neg_mat = np.vstack(traj_neg_all)
    mean_traj_pos, lo_traj_pos, hi_traj_pos = mean_se_band(traj_pos_mat)
    mean_traj_neg, lo_traj_neg, hi_traj_neg = mean_se_band(traj_neg_mat)
    sd_traj_pos = pointwise_sd(traj_pos_mat)
    sd_traj_neg = pointwise_sd(traj_neg_mat)
    time = np.arange(1, args.t + 1)

    # Figure 1b: policy-local incremental effect over time (state 1), g=1
    inc_s1_mat = np.vstack(inc_s1_time_all)
    mean_inc_s1, lo_inc_s1, hi_inc_s1 = mean_se_band(inc_s1_mat)
    sd_inc_s1 = pointwise_sd(inc_s1_mat)

    # Figure 1c: side-by-side comparison for g=1 vs deployable g_hat(H)
    inc_s1_deployable_mat = np.vstack(inc_s1_deployable_g_time_all)
    mean_inc_s1_deployable, lo_inc_s1_deployable, hi_inc_s1_deployable = mean_se_band(
        inc_s1_deployable_mat
    )
    sd_inc_s1_deployable = pointwise_sd(inc_s1_deployable_mat)
    inc_s1_oracle_mat = np.vstack(inc_s1_oracle_g_time_all)
    mean_inc_s1_oracle, lo_inc_s1_oracle, hi_inc_s1_oracle = mean_se_band(
        inc_s1_oracle_mat
    )
    sd_inc_s1_oracle = pointwise_sd(inc_s1_oracle_mat)

    # Save pointwise summaries for manuscript plotting if needed.
    summary_csv = tab_dir / "sim_time_series_summary.csv"
    with summary_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "time",
                "p_pos_mean",
                "p_pos_lo",
                "p_pos_hi",
                "p_pos_sd",
                "p_neg_mean",
                "p_neg_lo",
                "p_neg_hi",
                "p_neg_sd",
                "inc_g1_mean",
                "inc_g1_lo",
                "inc_g1_hi",
                "inc_g1_sd",
                "inc_deploy_mean",
                "inc_deploy_lo",
                "inc_deploy_hi",
                "inc_deploy_sd",
                "inc_oracle_mean",
                "inc_oracle_lo",
                "inc_oracle_hi",
                "inc_oracle_sd",
            ]
        )
        for j, t_val in enumerate(time):
            w.writerow(
                [
                    int(t_val),
                    float(mean_traj_pos[j]),
                    float(lo_traj_pos[j]),
                    float(hi_traj_pos[j]),
                    float(sd_traj_pos[j]),
                    float(mean_traj_neg[j]),
                    float(lo_traj_neg[j]),
                    float(hi_traj_neg[j]),
                    float(sd_traj_neg[j]),
                    float(mean_inc_s1[j]),
                    float(lo_inc_s1[j]),
                    float(hi_inc_s1[j]),
                    float(sd_inc_s1[j]),
                    float(mean_inc_s1_deployable[j]),
                    float(lo_inc_s1_deployable[j]),
                    float(hi_inc_s1_deployable[j]),
                    float(sd_inc_s1_deployable[j]),
                    float(mean_inc_s1_oracle[j]),
                    float(lo_inc_s1_oracle[j]),
                    float(hi_inc_s1_oracle[j]),
                    float(sd_inc_s1_oracle[j]),
                ]
            )

    replicate_curve_csv = tab_dir / "sim_time_series_replicate_curves.csv"
    curve_specs = [
        ("p_pos", traj_pos_mat),
        ("p_neg", traj_neg_mat),
        ("inc_g1", inc_s1_mat),
        ("inc_deploy", inc_s1_deployable_mat),
        ("inc_oracle", inc_s1_oracle_mat),
    ]
    with replicate_curve_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["replicate", "time", "quantity", "value"])
        for label, mat in curve_specs:
            for rep_idx in range(mat.shape[0]):
                for time_idx, t_val in enumerate(time):
                    w.writerow([rep_idx + 1, int(t_val), label, float(mat[rep_idx, time_idx])])

    if not args.skip_plots:
        try:
            import matplotlib.pyplot as plt
        except ModuleNotFoundError:
            print("matplotlib not available; wrote summaries but skipped Python plots.")
            plt = None

        if plt is not None:
            def save_figure(fig, stem: str, *, tight: bool = True):
                if tight:
                    fig.tight_layout()
                fig.savefig(fig_dir / f"{stem}.pdf", bbox_inches="tight")
                fig.savefig(fig_dir / f"{stem}.png", dpi=220, bbox_inches="tight")
                plt.close(fig)

            def draw_policy_probs(stem: str, *, show_bands: bool):
                fig, ax = plt.subplots(figsize=(8, 4.8))
                if show_bands:
                    ax.fill_between(time, lo_traj_pos, hi_traj_pos, alpha=0.2, label="U=+1 95% band")
                    ax.fill_between(time, lo_traj_neg, hi_traj_neg, alpha=0.2, label="U=-1 95% band")
                ax.plot(time, mean_traj_pos, label="U=+1 mean", linewidth=2)
                ax.plot(time, mean_traj_neg, label="U=-1 mean", linewidth=2)
                ax.axvline(args.t // 2, color="gray", linestyle="--", linewidth=1)
                ax.set_ylim(0.05, 0.95)
                ax.set_xlabel("Decision time")
                ax.set_ylabel("TS treatment probability (state 1)")
                suffix = " with 95% bands" if show_bands else " without uncertainty bands"
                ax.set_title(f"TS probabilities in state 1 by latent type{suffix}")
                ax.legend(frameon=False)
                save_figure(fig, stem)

            def draw_direction(stem: str, mean_vals, lo_vals, hi_vals, title: str, color: str, *, show_band: bool):
                fig, ax = plt.subplots(figsize=(8, 4.8))
                if show_band:
                    ax.fill_between(
                        time,
                        lo_vals,
                        hi_vals,
                        alpha=0.22,
                        color=color,
                        label="Pointwise 95% Monte Carlo band",
                    )
                ax.plot(time, mean_vals, linewidth=2.4, color=color, label="Mean")
                ax.axhline(0.0, color="gray", linestyle="--", linewidth=1)
                ax.axvline(args.t // 2, color="gray", linestyle="--", linewidth=1)
                ax.set_xlabel("Decision time")
                ax.set_ylabel("State-1 policy-local incremental effect")
                ax.set_title(title)
                ax.legend(frameon=False)
                save_figure(fig, stem)

            draw_policy_probs("sim_policy_probs_by_type", show_bands=True)
            draw_policy_probs("sim_policy_probs_by_type_no_uncertainty", show_bands=False)

            draw_direction(
                "sim_incremental_g1_state1",
                mean_inc_s1,
                lo_inc_s1,
                hi_inc_s1,
                "State-1 incremental effect, g=1",
                "#4daf4a",
                show_band=True,
            )
            draw_direction(
                "sim_incremental_g1_state1_no_uncertainty",
                mean_inc_s1,
                lo_inc_s1,
                hi_inc_s1,
                "State-1 incremental effect, g=1",
                "#4daf4a",
                show_band=False,
            )
            draw_direction(
                "sim_incremental_deployable_g_state1",
                mean_inc_s1_deployable,
                lo_inc_s1_deployable,
                hi_inc_s1_deployable,
                "State-1 incremental effect, deployable g",
                "#1f78b4",
                show_band=True,
            )
            draw_direction(
                "sim_incremental_deployable_g_state1_no_uncertainty",
                mean_inc_s1_deployable,
                lo_inc_s1_deployable,
                hi_inc_s1_deployable,
                "State-1 incremental effect, deployable g",
                "#1f78b4",
                show_band=False,
            )
            draw_direction(
                "sim_incremental_oracle_g_state1",
                mean_inc_s1_oracle,
                lo_inc_s1_oracle,
                hi_inc_s1_oracle,
                "State-1 incremental effect, oracle g=U",
                "#984ea3",
                show_band=True,
            )
            draw_direction(
                "sim_incremental_oracle_g_state1_no_uncertainty",
                mean_inc_s1_oracle,
                lo_inc_s1_oracle,
                hi_inc_s1_oracle,
                "State-1 incremental effect, oracle g=U",
                "#984ea3",
                show_band=False,
            )

            fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharex=True, sharey=False)
            axes[0].fill_between(time, lo_inc_s1, hi_inc_s1, alpha=0.22, color="#4daf4a")
            axes[0].plot(time, mean_inc_s1, linewidth=2, color="#4daf4a")
            axes[0].axhline(0.0, color="gray", linestyle="--", linewidth=1)
            axes[0].axvline(args.t // 2, color="gray", linestyle="--", linewidth=1)
            axes[0].set_title("g=1 (global upward tilt)")
            axes[0].set_xlabel("Decision Time")
            axes[0].set_ylabel("State-1 policy-local effect")

            axes[1].fill_between(time, lo_inc_s1_deployable, hi_inc_s1_deployable, alpha=0.22, color="#1f78b4")
            axes[1].plot(time, mean_inc_s1_deployable, linewidth=2, color="#1f78b4")
            axes[1].axhline(0.0, color="gray", linestyle="--", linewidth=1)
            axes[1].axvline(args.t // 2, color="gray", linestyle="--", linewidth=1)
            axes[1].set_title("g=sign( E[theta1|H]-E[theta0|H] ) (deployable)")
            axes[1].set_xlabel("Decision Time")

            fig.suptitle("State-1 Policy-Local Incremental Effects: g Comparison", y=1.02)
            save_figure(fig, "sim_incremental_g_comparison", tight=True)

            fig = plt.figure(figsize=(11, 8.5))
            gs = fig.add_gridspec(2, 4, hspace=0.45, wspace=0.35)
            ax1 = fig.add_subplot(gs[0, 0:2])
            ax2 = fig.add_subplot(gs[0, 2:4])
            ax3 = fig.add_subplot(gs[1, 1:3])

            def draw_panel(ax, mean_vals, lo_vals, hi_vals, title, color):
                ax.fill_between(time, lo_vals, hi_vals, alpha=0.22, color=color)
                ax.plot(time, mean_vals, linewidth=2, color=color)
                ax.axhline(0.0, color="gray", linestyle="--", linewidth=1)
                ax.axvline(args.t // 2, color="gray", linestyle="--", linewidth=1)
                ax.set_title(title)
                ax.set_xlabel("Decision Time")
                ax.set_ylabel("State-1 policy-local effect")

            draw_panel(ax1, mean_inc_s1, lo_inc_s1, hi_inc_s1, "g=1 (global upward tilt)", "#4daf4a")
            draw_panel(
                ax2,
                mean_inc_s1_deployable,
                lo_inc_s1_deployable,
                hi_inc_s1_deployable,
                "g=sign(E[theta1|H]-E[theta0|H]) (deployable)",
                "#1f78b4",
            )
            draw_panel(
                ax3,
                mean_inc_s1_oracle,
                lo_inc_s1_oracle,
                hi_inc_s1_oracle,
                "g=U (oracle benchmark)",
                "#984ea3",
            )

            fig.suptitle("State-1 Policy-Local Incremental Effects: Three g Directions", y=0.98)
            save_figure(fig, "sim_incremental_g_three_panel", tight=False)

            def draw_two_panel(stem: str, *, show_bands: bool):
                fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6), sharex=True)

                if show_bands:
                    axes[0].fill_between(time, lo_traj_pos, hi_traj_pos, alpha=0.18, color="#1b9e77")
                    axes[0].fill_between(time, lo_traj_neg, hi_traj_neg, alpha=0.18, color="#d95f02")
                axes[0].plot(time, mean_traj_pos, linewidth=2, color="#1b9e77", label="$U=+1$")
                axes[0].plot(time, mean_traj_neg, linewidth=2, color="#d95f02", label="$U=-1$")
                axes[0].axvline(args.t // 2, color="gray", linestyle="--", linewidth=1)
                axes[0].set_ylim(0.05, 0.95)
                axes[0].set_xlabel("Decision time")
                axes[0].set_ylabel("Treatment probability")
                axes[0].set_title("Thompson sampling in state 1")
                axes[0].legend(frameon=False)

                if show_bands:
                    axes[1].fill_between(
                        time,
                        lo_inc_s1_deployable,
                        hi_inc_s1_deployable,
                        alpha=0.18,
                        color="#1f78b4",
                    )
                axes[1].plot(
                    time,
                    mean_inc_s1_deployable,
                    linewidth=2,
                    color="#1f78b4",
                    label="Deployable direction",
                )
                axes[1].axhline(0.0, color="gray", linestyle="--", linewidth=1)
                axes[1].axvline(args.t // 2, color="gray", linestyle="--", linewidth=1)
                axes[1].set_xlabel("Decision time")
                axes[1].set_ylabel("Incremental effect")
                suffix = "with 95% bands" if show_bands else "without uncertainty bands"
                axes[1].set_title(f"Time-varying incremental effect ({suffix})")
                axes[1].legend(frameon=False)

                save_figure(fig, stem)

            draw_two_panel("sim_two_panel_policy_incremental", show_bands=True)
            draw_two_panel("sim_two_panel_policy_incremental_no_uncertainty", show_bands=False)

            if args.talk_fig_dir is not None:
                talk_fig_dir = Path(args.talk_fig_dir).resolve()
                talk_fig_dir.mkdir(parents=True, exist_ok=True)
                copied = []
                for figure_path in sorted(fig_dir.glob("*")):
                    if figure_path.suffix.lower() in {".pdf", ".png"}:
                        dest = talk_fig_dir / figure_path.name
                        shutil.copy2(figure_path, dest)
                        copied.append(dest.name)
                manifest = talk_fig_dir / "README.md"
                manifest.write_text(
                    "# Policy Simulation Figures\n\n"
                    "Generated by `aim1_simulation_example/simulate_cee_vs_incremental.py`.\n\n"
                    "Source output folder: "
                    f"`{fig_dir.as_posix()}`\n\n"
                    "## Files\n\n"
                    + "\n".join(f"- `{name}`" for name in copied)
                    + "\n",
                    encoding="utf-8",
                )
                print(f"Copied {len(copied)} talk figure files to {talk_fig_dir}")

    # Figure 1b data for ggplot2 overlay (person-level vs run-level aggregate CEE in state 1)
    person_rows = []
    for rep, arr in enumerate(cee_person_s1_all):
        for pid, val in enumerate(arr):
            if not np.isnan(val):
                person_rows.append((rep, pid, float(val)))
    mc_rows = [(rep, float(metrics["cee_s1"][rep])) for rep in range(args.r)]

    person_csv = tab_dir / "cee_state1_person_level.csv"
    mc_csv = tab_dir / "cee_state1_mc_aggregate.csv"
    try:
        with person_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["replicate", "person_id", "cee_person_s1"])
            w.writerows(person_rows)

        with mc_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["replicate", "cee_s1_aggregate"])
            w.writerows(mc_rows)

        print(f"Wrote {person_csv.name} and {mc_csv.name} for ggplot2 Figure 1b.")
    except OSError as exc:
        print(f"Skipping auxiliary CEE CSV write due to OS error: {exc}")

    write_summary_table(tab_dir / "sim_summary.csv", metrics)
    write_summary_table_tex(tab_dir / "sim_summary.tex", metrics)

    print("\nKey Monte Carlo summaries:")
    for key in [
        "cee_s0",
        "cee_s1",
        "inc_s0",
        "inc_s1",
        "value_gain_ts_vs_ref",
        "oracle_gain_vs_ref",
    ]:
        m, s = mean_sd(metrics[key])
        print(f"{key:28s} mean={m: .4f}, sd={s: .4f}")

    print(f"\nWrote outputs to: {out_dir}")


if __name__ == "__main__":
    main()
