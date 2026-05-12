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
        "--out",
        type=Path,
        default=Path("simulation_study") / "output" / "section72",
        help="Output directory for CSV summaries.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = baseline_config()
    exact, records = run_mc(n=args.n, r=args.r, seed=args.seed, cfg=cfg)
    summary = summarise_replicates(records, exact["theta"])

    truth_rows = [
        {
            "config": cfg.name,
            "n": args.n,
            "r": args.r,
            "seed": args.seed,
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


if __name__ == "__main__":
    main()
