from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

if __package__:
    from .section74_evaluation import (
        crossfit_gradient_contributions,
        estimate_metric,
        exact_gradient_metric,
        gradient_contributions,
        probability_shift_stats,
        value_under_eta,
    )
    from .section74_policy import (
        chi_square_quantile,
        lcb_linear,
        pessimistic_update,
        regularize,
        trust_region_update,
    )
    from .section72_73_common import (
        SimConfig,
        baseline_config,
        exact_recursions,
        make_fold_ids,
        null_gradient_config,
        simulate_dataset,
        write_csv,
        write_run_manifest,
    )
else:
    from section74_evaluation import (
        crossfit_gradient_contributions,
        estimate_metric,
        exact_gradient_metric,
        gradient_contributions,
        probability_shift_stats,
        value_under_eta,
    )
    from section74_policy import (
        chi_square_quantile,
        lcb_linear,
        pessimistic_update,
        regularize,
        trust_region_update,
    )
    from section72_73_common import (
        SimConfig,
        baseline_config,
        exact_recursions,
        make_fold_ids,
        null_gradient_config,
        simulate_dataset,
        write_csv,
        write_run_manifest,
    )


from incremental_effects.inference import contribution_covariance


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Section 7.4 pessimistic natural-gradient policy-improvement simulation."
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


def reference_candidates(
    gamma_true: np.ndarray, mat_true: np.ndarray, c_val: float,
) -> tuple[tuple[str, np.ndarray, float], ...]:
    """A zero oracle update is an abstention, not a recommendation."""
    eta_oracle = trust_region_update(gamma_true, mat_true, c_val)
    recommend = float(np.any(eta_oracle != 0.0) and eta_oracle @ gamma_true > 0.0)
    return (
        ("no_update", np.zeros_like(gamma_true), 0.0),
        ("oracle", eta_oracle, recommend),
    )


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
                    for method, eta_candidate, recommend in reference_candidates(
                        gamma_true, mat_true, c_val,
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
                        sigma_hat = contribution_covariance(contrib)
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
        "uv run python simulation_study/"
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
        source_paths=(Path(__file__).with_name("section74_evaluation.py"),
                      Path(__file__).with_name("section74_policy.py")),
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
                    "baseline Section 7.2 data-generating mechanism with "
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
