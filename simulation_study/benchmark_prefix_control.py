"""Paired benchmark of calibrated prefix controls; never writes manuscript inputs.

Run from the repository root, for example:
python -m simulation_study.benchmark_prefix_control --r 1000 --workers 4
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

from incremental_effects.inference import interval_covers, standard_error

from .provenance import shared_source_hashes

from .prefix_benchmark_design import (
    exact_prefix_diagnostics,
    oracle_prefix_contributions,
    simulate_dataset,
    strong_carryover_config,
)
from .prefix_control import estimator_tail_prefix_crossfit
from .section72_73_common import (
    baseline_config,
    estimator_tail_control_variate_crossfit,
    exact_recursions,
    file_sha256,
    make_fold_ids,
    write_csv,
    write_run_manifest,
)

METHODS = (
    "plain_tail",
    "current_cv",
    "prefix_calibrated",
    "prefix_unit",
    "oracle_tail",
    "oracle_prefix_unit",
)
_WORKER_CONFIG: dict = {}


def initialize_worker(config: dict) -> None:
    global _WORKER_CONFIG
    _WORKER_CONFIG = config


def run_replicate(job: tuple[str, int]) -> tuple[list[dict], list[dict]]:
    scenario, replicate = job
    settings = _WORKER_CONFIG
    cfg = settings["configs"][scenario]
    exact = settings["exact"][scenario]
    # Fixed scenario codes make streams invariant to scenario order and workers.
    scenario_code = {"baseline": 0, "strong_carryover": 1}[scenario]
    seeds = np.random.SeedSequence(
        [settings["seed"], scenario_code, replicate]
    ).generate_state(3)
    rng = np.random.default_rng(int(seeds[0]))
    data = simulate_dataset(settings["n"], cfg, rng)
    folds = make_fold_ids(
        settings["n"], settings["folds"], np.random.default_rng(int(seeds[1]))
    )
    bundle = estimator_tail_prefix_crossfit(
        data,
        exact["weights"],
        cfg,
        folds,
        inner_folds=settings["inner_folds"],
        calibration_seed=int(seeds[2]),
        coefficient_bounds=(0.0, 1.0),
    )
    contributions = dict(bundle["contributions"])
    _, contributions["current_cv"] = estimator_tail_control_variate_crossfit(
        data, exact["weights"], cfg, folds
    )
    oracle_tail, oracle_control = oracle_prefix_contributions(data, exact, cfg)
    contributions["oracle_tail"] = oracle_tail
    contributions["oracle_prefix_unit"] = oracle_tail - oracle_control
    rows = []
    for method in METHODS:
        values = contributions[method]
        estimate = float(np.mean(values))
        se = standard_error(values)
        rows.append(
            {
                "scenario": scenario,
                "replicate": replicate,
                "data_seed": int(seeds[0]),
                "fold_seed": int(seeds[1]),
                "calibration_seed": int(seeds[2]),
                "estimator": method,
                "truth": float(exact["theta"]),
                "estimate": estimate,
                "se": se,
                "covered": int(interval_covers(estimate, se, exact["theta"], critical_value=1.96)),
            }
        )
    diagnostics = [
        {"scenario": scenario, "replicate": replicate, **entry}
        for entry in bundle["fold_diagnostics"]
    ]
    return rows, diagnostics


def summarize(records: list[dict], oracle: dict, n: int) -> list[dict]:
    rows = []
    for scenario in dict.fromkeys(row["scenario"] for row in records):
        for method in METHODS:
            subset = [
                row for row in records
                if row["scenario"] == scenario and row["estimator"] == method
            ]
            estimates = np.array([row["estimate"] for row in subset])
            truth = float(subset[0]["truth"])
            error = estimates - truth
            variance = float(np.var(estimates, ddof=1))
            coverage = float(np.mean([row["covered"] for row in subset]))
            r = len(subset)
            rows.append(
                {
                    "scenario": scenario,
                    "estimator": method,
                    "replicates": r,
                    "n": n,
                    "truth": truth,
                    "mean_estimate": float(np.mean(estimates)),
                    "bias": float(np.mean(error)),
                    "bias_mcse": standard_error(estimates),
                    "mc_sd": float(np.sqrt(variance)),
                    "mc_variance": variance,
                    "rmse": float(np.sqrt(np.mean(error**2))),
                    "mean_se": float(np.mean([row["se"] for row in subset])),
                    "coverage": coverage,
                    "coverage_mcse": float(np.sqrt(coverage * (1 - coverage) / r)),
                    "variance_over_efficiency_bound": (
                        variance * n / oracle[scenario]["efficient_variance"]
                    ),
                }
            )
    return rows


def paired_comparisons(
    records: list[dict], *, seed: int, bootstrap_reps: int
) -> list[dict]:
    """Percentile bootstrap resamples matched Monte Carlo replicates, not people."""
    rng = np.random.default_rng(seed)
    rows = []
    for scenario in dict.fromkeys(row["scenario"] for row in records):
        selected = [row for row in records if row["scenario"] == scenario]
        by_method = {
            method: {
                int(row["replicate"]): row
                for row in selected if row["estimator"] == method
            }
            for method in METHODS
        }
        ids = sorted(by_method["plain_tail"])
        if any(sorted(values) != ids for values in by_method.values()):
            raise ValueError("All estimators must have the same replicate IDs")
        base = np.array([by_method["plain_tail"][i]["estimate"] for i in ids])
        truth = float(by_method["plain_tail"][ids[0]]["truth"])
        # One set of resamples preserves pairing across every reported method.
        indices = rng.integers(len(ids), size=(bootstrap_reps, len(ids)))
        base_var = float(np.var(base, ddof=1))
        boot_base = np.var(base[indices], axis=1, ddof=1)
        if base_var <= 0:
            raise ValueError("Variance comparison needs nondegenerate replicates")
        usable_bootstrap = boot_base > 0
        if not np.any(usable_bootstrap):
            raise ValueError("No nondegenerate bootstrap resamples")
        for method in METHODS:
            if method == "plain_tail":
                continue
            values = np.array([by_method[method][i]["estimate"] for i in ids])
            variance = float(np.var(values, ddof=1))
            boot_ratio = (
                np.var(values[indices[usable_bootstrap]], axis=1, ddof=1)
                / boot_base[usable_bootstrap]
            )
            lower, upper = np.quantile(boot_ratio, [0.025, 0.975])
            mse_diff = (values - truth)**2 - (base - truth)**2
            rows.append(
                {
                    "scenario": scenario,
                    "estimator": method,
                    "reference": "plain_tail",
                    "variance_ratio": variance / base_var,
                    "variance_ratio_ci_lower": float(lower),
                    "variance_ratio_ci_upper": float(upper),
                    "variance_reduction_percent": 100 * (1 - variance / base_var),
                    "paired_mse_difference": float(np.mean(mse_diff)),
                    "paired_mse_difference_mcse": standard_error(mse_diff),
                    "paired_estimate_difference": float(np.mean(values - base)),
                    "paired_estimate_difference_mcse": standard_error(values - base),
                    "bootstrap_replicates": bootstrap_reps,
                    "usable_bootstrap_replicates": int(usable_bootstrap.sum()),
                }
            )
    return rows


def plot_comparisons(rows: list[dict], out: Path) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    methods = ("current_cv", "prefix_unit", "prefix_calibrated")
    labels = ("Current CV refinement", "Unit prefix (diagnostic)", "Calibrated prefix")
    for ax, scenario, title in zip(
        axes,
        ("baseline", "strong_carryover"),
        ("Existing setting", "Strong carryover"),
    ):
        selected = {
            row["estimator"]: row for row in rows if row["scenario"] == scenario
        }
        for j, method in enumerate(methods):
            row = selected[method]
            ratio = row["variance_ratio"]
            color = "#176f71" if method == "prefix_calibrated" else "#686f7d"
            ax.hlines(j, row["variance_ratio_ci_lower"],
                      row["variance_ratio_ci_upper"], color=color, linewidth=1.5)
            ax.plot(ratio, j, "o", color=color)
        ax.axvline(1, color="#9b9b9b", linestyle="--", linewidth=1)
        ax.set_yticks(range(len(methods)), labels)
        ax.invert_yaxis()
        ax.set_title(title)
        ax.set_xlabel("Sampling variance / plain-tail variance")
        ax.grid(axis="x", alpha=0.18)
    fig.suptitle("Paired Monte Carlo comparison (95% bootstrap intervals)")
    outputs = [out / "variance_comparison.png", out / "variance_comparison.svg"]
    for path in outputs:
        fig.savefig(path, dpi=180)
    plt.close(fig)
    return outputs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=300)
    parser.add_argument("--r", type=int, default=1000)
    parser.add_argument("--horizon", type=int, default=100)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--inner-folds", type=int, default=3)
    parser.add_argument("--seed", type=int, default=20261020)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--bootstrap-reps", type=int, default=2000)
    parser.add_argument("--plot", action="store_true")
    parser.add_argument(
        "--out", type=Path,
        default=Path("simulation_study/output/prefix_benchmark_20261020"),
    )
    args = parser.parse_args()
    if args.r < 3 or args.workers < 1 or args.horizon < 1:
        parser.error("r >= 3, workers >= 1, and horizon >= 1 are required")
    if not 2 <= args.folds <= args.n or args.inner_folds < 2:
        parser.error("Need 2 <= folds <= n and inner-folds >= 2")
    if args.inner_folds > args.n - int(np.ceil(args.n / args.folds)):
        parser.error("Too many inner folds for the smallest outer training set")
    if args.bootstrap_reps < 100:
        parser.error("At least 100 bootstrap replicates are required")
    return args


def main() -> None:
    args = parse_args()
    started = time.perf_counter()
    # Avoid BLAS oversubscription in spawned processes; estimator math is unchanged.
    for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[name] = "1"
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / "replicates.csv").exists():
        raise FileExistsError("Choose a fresh output directory; results are not overwritten")
    configs = {
        "baseline": replace(baseline_config(), horizon=args.horizon),
        "strong_carryover": strong_carryover_config(horizon=args.horizon),
    }
    exact = {name: exact_recursions(cfg) for name, cfg in configs.items()}
    oracle = {
        name: exact_prefix_diagnostics(cfg, exact[name])
        for name, cfg in configs.items()
    }
    settings = {
        "configs": configs, "exact": exact, "n": args.n, "folds": args.folds,
        "inner_folds": args.inner_folds, "seed": args.seed,
    }
    # Interleave settings, so progress/checkpoints cover both throughout the run.
    jobs = [(name, rep) for rep in range(1, args.r + 1) for name in configs]
    records, diagnostics = [], []
    replicate_path = args.out / "replicates.csv"
    diagnostic_path = args.out / "calibration_folds.csv"
    pool = None
    if args.workers == 1:
        initialize_worker(settings)
        iterator = map(run_replicate, jobs)
    else:
        pool = ProcessPoolExecutor(
            max_workers=args.workers, initializer=initialize_worker, initargs=(settings,)
        )
        iterator = pool.map(run_replicate, jobs, chunksize=5)
    try:
        with replicate_path.open("w", newline="", encoding="utf-8") as rf, \
                diagnostic_path.open("w", newline="", encoding="utf-8") as df:
            rw = dw = None
            for completed, (rows, folds) in enumerate(iterator, 1):
                if rw is None:
                    rw = csv.DictWriter(rf, fieldnames=list(rows[0]), lineterminator="\n")
                    dw = csv.DictWriter(df, fieldnames=list(folds[0]), lineterminator="\n")
                    rw.writeheader()
                    dw.writeheader()
                rw.writerows(rows)
                dw.writerows(folds)
                records.extend(rows)
                diagnostics.extend(folds)
                if completed % 50 == 0 or completed == len(jobs):
                    rf.flush()
                    df.flush()
                    print(
                        f"{completed}/{len(jobs)} datasets; "
                        f"{time.perf_counter() - started:.1f}s elapsed", flush=True,
                    )
    finally:
        if pool is not None:
            pool.shutdown(wait=True, cancel_futures=True)
    summary = summarize(records, oracle, args.n)
    paired = paired_comparisons(
        records, seed=args.seed + 88231, bootstrap_reps=args.bootstrap_reps
    )
    outputs = [replicate_path, diagnostic_path]
    for filename, rows in (
        ("summary.csv", summary),
        ("paired_comparisons.csv", paired),
        ("oracle_diagnostics.csv", [
            {"scenario": k, **{name: value for name, value in v.items()
                              if name != "by_time"}}
            for k, v in oracle.items()
        ]),
        ("oracle_gap_by_time.csv", [
            {"scenario": key, **row}
            for key, value in oracle.items() for row in value["by_time"]
        ]),
    ):
        path = args.out / filename
        write_csv(path, rows)
        outputs.append(path)
    if args.plot:
        outputs.extend(plot_comparisons(paired, args.out))
    code_paths = [
        Path(__file__),
        Path(__file__).with_name("prefix_control.py"),
        Path(__file__).with_name("prefix_benchmark_design.py"),
        Path(__file__).with_name("section72_73_common.py"),
    ]
    design = {
        "configs": {key: asdict(value) for key, value in configs.items()},
        "target": "t=1, g=1, uniform average of outcomes on a fixed decision grid",
        "strong_carryover_prespecified": {
            "treatment_probability": "0.75 + 0.10*S",
            "reward_probability": "0.10 + 0.70*S + 0.05*lagY + 0.02*A",
            "state_transition_from_0": "0.005 + 0.03*A",
            "state_transition_from_1": "0.985 + 0.01*A",
            "rationale": "Treatment establishes/maintains a persistent beneficial state.",
        },
        "calibration": "Scalar constrained to [0,1], nested participant cross-fitting.",
        "comparison": "Identical trajectories and outer folds for all methods.",
        "uncertainty": "Paired percentile bootstrap over Monte Carlo replicate IDs.",
        "oracle_rows": "Diagnostics only; true nuisance functions are unavailable in practice.",
        "source_hashes": {**{str(path.relative_to(Path.cwd())): file_sha256(path)
                            for path in code_paths}, **shared_source_hashes()},
    }
    write_run_manifest(
        args.out / "run_manifest.json", script_path=Path(__file__),
        command="python -m simulation_study.benchmark_prefix_control " + " ".join(sys.argv[1:]),
        parameters={
            **{key: value for key, value in vars(args).items() if key != "out"},
            "out": str(args.out),
            "elapsed_seconds": time.perf_counter() - started,
        },
        scientific_design=design, outputs=outputs,
    )
    print(json.dumps({"output": str(args.out), "datasets": len(jobs)}, indent=2))


if __name__ == "__main__":
    main()
