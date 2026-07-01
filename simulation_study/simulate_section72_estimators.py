from __future__ import annotations

import argparse
from pathlib import Path

from section72_73_common import baseline_config, run_mc, summarise_replicates, write_csv


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the Section 7.2 baseline estimator comparison."
    )
    parser.add_argument("--n", type=int, default=300, help="Sample size per replicate.")
    parser.add_argument("--r", type=int, default=200, help="Number of Monte Carlo replicates.")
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
        default=Path("simulation_study") / "output" / "section72",
        help="Output directory for CSV summaries.",
    )
    return parser.parse_args()


def write_tex_table(path: Path, rows: list[dict[str, float | str]], n_folds: int) -> None:
    labels = {
        "direct": "Direct score",
        "aug_full_crossfit": f"Augmented, full ({n_folds}-fold)",
        "aug_tail_crossfit": f"Augmented, tail ({n_folds}-fold)",
        "aug_tail_oracle": "Oracle tail regression",
    }
    lines = [
        r"\begin{tabular}{lcccccc}",
        r"\hline",
        r"Estimator & Bias & MC s.d. & RMSE & Mean s.e. & Coverage & Rel. eff. \\",
        r"\hline",
    ]
    for row in rows:
        bias = float(row["bias"])
        bias_text = f"{bias:.4f}" if bias >= 0 else f"${bias:.4f}$"
        lines.append(
            f"{labels[str(row['estimator'])]} & {bias_text} & "
            f"{float(row['mc_sd']):.4f} & {float(row['rmse']):.4f} & "
            f"{float(row['mean_se']):.4f} & {float(row['coverage']):.3f} & "
            f"{float(row['rel_eff_vs_direct']):.2f} \\\\"
        )
    lines.extend([r"\hline", r"\end{tabular}"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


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
    summary = summarise_replicates(records, exact["theta"])

    truth_rows = [
        {
            "config": cfg.name,
            "n": args.n,
            "r": args.r,
            "seed": args.seed,
            "folds": args.folds,
            "theta_true": float(exact["theta"]),
            "horizon": cfg.horizon,
            "burden_max": cfg.burden_max,
            "utility": cfg.utility,
            "utility_gamma": cfg.utility_gamma,
        }
    ]

    write_csv(args.out / "section72_truth.csv", truth_rows)
    write_csv(args.out / "section72_replicates.csv", records)
    write_csv(args.out / "section72_summary.csv", summary)
    write_tex_table(args.out / "section72_summary.tex", summary, args.folds)


if __name__ == "__main__":
    main()
