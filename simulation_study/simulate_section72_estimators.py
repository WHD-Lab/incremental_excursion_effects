from __future__ import annotations

import argparse
from pathlib import Path

if __package__:
    from .section72_73_common import (
        baseline_config,
        run_mc,
        summarise_replicates,
        write_csv,
        write_run_manifest,
    )
else:
    from section72_73_common import (
        baseline_config,
        run_mc,
        summarise_replicates,
        write_csv,
        write_run_manifest,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the Section 7.2 baseline estimator comparison."
    )
    parser.add_argument("--n", type=int, default=300, help="Sample size per replicate.")
    parser.add_argument("--r", type=int, default=1000, help="Number of Monte Carlo replicates.")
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
        default=Path("simulation_study") / "output" / "section72_final",
        help="Output directory for CSV summaries.",
    )
    return parser.parse_args()


def write_tex_table(path: Path, rows: list[dict[str, float | str]], n_folds: int) -> None:
    labels = {
        "direct": "Direct score",
        "aug_full_crossfit": f"Augmented, full ({n_folds}-fold)",
        "aug_tail_crossfit": f"Augmented, tail ({n_folds}-fold)",
        "tail_cv_crossfit": f"Tail + control variates ({n_folds}-fold)",
        "aug_tail_oracle": "Oracle tail regression",
    }
    lines = [
        r"\begin{tabular}{lccccccc}",
        r"\hline",
        r"Estimator & Bias & MC s.d. & RMSE & Mean s.e. & Coverage & Rel. eff. & Eff. ratio \\",
        r"\hline",
    ]
    for row in rows:
        bias = float(row["bias"])
        bias_text = f"{bias:.4f}" if bias >= 0 else f"${bias:.4f}$"
        lines.append(
            f"{labels[str(row['estimator'])]} & {bias_text} & "
            f"{float(row['mc_sd']):.4f} & {float(row['rmse']):.4f} & "
            f"{float(row['mean_se']):.4f} & {float(row['coverage']):.3f} & "
            f"{float(row['rel_eff_vs_direct']):.2f} & "
            f"{float(row['var_ratio_vs_eff_bound']):.2f} \\\\"
        )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_caption(path: Path, *, n: int, r: int, horizon: int, folds: int) -> None:
    path.write_text(
        "\\newcommand{\\SectionTwoCaption}{Finite-sample performance of the "
        "proposed estimators in the baseline "
        f"micro-randomized trial setting, based on {r} Monte Carlo replicates "
        f"with $n={n}$ individuals and $T={horizon}$ decision times. "
        f"Non-oracle nuisance regressions use {folds}-fold cross-fitting by "
        "individual. The efficiency ratio is the Monte Carlo variance divided "
        "by the exact semiparametric efficiency bound; values near one are "
        "near the bound.}\n",
        encoding="utf-8",
    )


def main() -> None:
    args = parse_args()
    cfg = baseline_config()
    exact, records = run_mc(
        n=args.n,
        r=args.r,
        seed=args.seed,
        cfg=cfg,
        n_folds=args.folds,
    )
    summary = summarise_replicates(
        records,
        exact["theta"],
        efficiency_variance=exact["efficiency_variance"],
        n=args.n,
    )

    truth_rows = [
        {
            "config": cfg.name,
            "n": args.n,
            "r": args.r,
            "seed": args.seed,
            "folds": args.folds,
            "theta_true": float(exact["theta"]),
            "efficiency_variance": float(exact["efficiency_variance"]),
            "efficiency_bound_se": float((exact["efficiency_variance"] / args.n) ** 0.5),
            "horizon": cfg.horizon,
            "burden_max": cfg.burden_max,
            "utility": cfg.utility,
            "utility_gamma": cfg.utility_gamma,
        }
    ]

    truth_path = args.out / "section72_truth.csv"
    replicates_path = args.out / "section72_replicates.csv"
    summary_path = args.out / "section72_summary.csv"
    table_path = args.out / "section72_summary.tex"
    caption_path = args.out / "section72_caption.tex"
    write_csv(truth_path, truth_rows)
    write_csv(replicates_path, records)
    write_csv(summary_path, summary)
    write_tex_table(table_path, summary, args.folds)
    write_caption(
        caption_path,
        n=args.n,
        r=args.r,
        horizon=cfg.horizon,
        folds=args.folds,
    )
    command = (
        "uv run python simulation_study/simulate_section72_estimators.py "
        f"--r {args.r} --n {args.n} --folds {args.folds} --seed {args.seed} "
        f"--out {args.out}"
    )
    write_run_manifest(
        args.out / "run_manifest.json",
        script_path=Path("simulation_study/simulate_section72_estimators.py"),
        command=command,
        parameters={
            "n": args.n,
            "replicates": args.r,
            "seed": args.seed,
            "folds": args.folds,
            "horizon": cfg.horizon,
        },
        scientific_design={
            "utility": "uniform average of outcomes over the full horizon",
            "direction": "common future-path log-odds tilt g_u(H_u)=1",
            "nuisance_estimation": (
                "individual-level cross-fitting of the complete backward recursion"
            ),
            "control_variate_refinement": (
                "ridge-stabilized centered treatment-score control variates fit to "
                "the cross-fitted tail pseudo-outcome"
            ),
            "oracle_role": "benchmark only",
        },
        outputs=[
            truth_path,
            replicates_path,
            summary_path,
            table_path,
            caption_path,
        ],
    )


if __name__ == "__main__":
    main()
