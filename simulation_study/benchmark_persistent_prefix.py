"""Frozen sensitivity benchmark for persistent response and a distal endpoint.

This exploratory mechanism study follows the small-gap binary benchmarks.
Its exact grid and design record are saved BEFORE any Monte Carlo fitting.
It does not write manuscript files or replace earlier simulation results.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

from incremental_effects.inference import interval_covers, standard_error

from .provenance import shared_source_hashes

from .benchmark_prefix_control import METHODS, paired_comparisons, summarize
from .persistent_state_design import (
    PersistentStateConfig, as_sim_config, complete_grid, exact_diagnostics,
    oracle_contributions, simulate, terminal_weights,
)
from .prefix_control import estimator_tail_prefix_crossfit
from .section72_73_common import (
    estimator_tail_control_variate_crossfit, file_sha256, make_fold_ids,
    write_csv, write_run_manifest,
)

_SETTINGS: dict = {}
SCENARIO_CODES = {"modest": 10, "moderate": 25, "strong": 50}


def selected_configs() -> dict[str, PersistentStateConfig]:
    return {
        name: PersistentStateConfig(b=code / 100)
        for name, code in SCENARIO_CODES.items()
    }


def initialize_worker(settings: dict) -> None:
    global _SETTINGS
    _SETTINGS = settings


def run_replicate(job: tuple[str, int]) -> tuple[list[dict], list[dict]]:
    scenario, replicate = job
    settings = _SETTINGS
    cfg = settings["configs"][scenario]
    seeds = np.random.SeedSequence(
        [settings["seed"], SCENARIO_CODES[scenario], replicate]
    ).generate_state(3)
    data = simulate(settings["n"], cfg, np.random.default_rng(int(seeds[0])))
    folds = make_fold_ids(
        settings["n"], settings["folds"], np.random.default_rng(int(seeds[1]))
    )
    weights = terminal_weights(cfg)
    common_cfg = as_sim_config(cfg)
    bundle = estimator_tail_prefix_crossfit(
        data, weights, common_cfg, folds, inner_folds=settings["inner_folds"],
        calibration_seed=int(seeds[2]), coefficient_bounds=(0.0, 1.0),
    )
    contributions = dict(bundle["contributions"])
    _, contributions["current_cv"] = estimator_tail_control_variate_crossfit(
        data, weights, common_cfg, folds
    )
    oracle = oracle_contributions(data, cfg)
    contributions["oracle_tail"] = oracle["tail"]
    contributions["oracle_prefix_unit"] = oracle["prefix"]
    truth = settings["oracle"][scenario]["theta"]
    rows = []
    for method in METHODS:
        estimate = float(np.mean(contributions[method]))
        se = standard_error(contributions[method])
        rows.append({
            "scenario": scenario, "replicate": replicate,
            "data_seed": int(seeds[0]), "fold_seed": int(seeds[1]),
            "calibration_seed": int(seeds[2]), "estimator": method,
            "truth": truth, "estimate": estimate, "se": se,
            "covered": int(interval_covers(estimate, se, truth, critical_value=1.96)),
        })
    diagnostics = [
        {"scenario": scenario, "replicate": replicate, **entry}
        for entry in bundle["fold_diagnostics"]
    ]
    return rows, diagnostics


def design_record(configs: dict, args: argparse.Namespace) -> dict:
    paths = [
        Path(__file__),
        Path(__file__).with_name("persistent_state_design.py"),
        Path(__file__).with_name("prefix_control.py"),
        Path(__file__).with_name("section72_73_common.py"),
        Path(__file__).with_name("benchmark_prefix_control.py"),
    ]
    return {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "Written before Monte Carlo estimator fitting",
        "purpose": "Exploratory mechanism study following earlier small-gap results",
        "selection": (
            "Mechanism chosen using analytic population diagnostics, not fitted-estimator "
            "Monte Carlo performance. Report the complete 36-cell oracle grid and all "
            "three selected treatment strengths; no post-simulation scenario selection."
        ),
        "mechanism": (
            "Forty randomized practice/treatment opportunities affect an observed "
            "persistent performance state. Terminal performance is measured with noise."
        ),
        "equations": {
            "randomization": "A_k independently Bernoulli(p)",
            "state": "X_{k+1}=rho*X_k+b*(A_k-p)+eta_k; eta_k~N(0,sigma_w^2)",
            "initial": "X_1~N(0,1), observed before randomization",
            "endpoint": "U=X_{T+1}+epsilon; epsilon~N(0,sigma_m^2)",
            "independence": "Initial state, all innovations, measurement noise and assignments independent",
            "target": "Derivative of E[U] under a common log-odds tilt at every decision, evaluated at zero",
        },
        "scientific_scope": (
            "Stylized sensitivity analysis, not empirically calibrated to a specific trial. "
            "The state is measured without error; no saturation, adherence failure, "
            "availability constraints, treatment-effect heterogeneity or nonlinear dynamics. "
            "Normal outcomes are continuous standardized performance measures, not probabilities. "
            "This is a finite-moment Gaussian benchmark, not a bounded-utility example. "
            "Only the predecision states and terminal U are observed; X after the last "
            "action is latent. Centering A by p changes the reference trajectory, "
            "not the treatment contrast."
        ),
        "features": (
            "All feasible methods share the existing linear continuation learner; "
            "the current_cv comparator retains ridge penalty 25. Features are observed "
            "current state, predecision accumulated score and "
            "baseline state plus action interactions. Prefix score is also available to "
            "the generic CV, so its ability to learn the prefix effect is not artificially limited."
        ),
        "calibration": "Unchanged nested participant cross-fitting; scalar clipped to [0,1]",
        "pairing": "Identical trajectories, outer folds and continuation fits across paired methods",
        "efficiency_model": (
            "Full-history nonparametric environment with known randomization; "
            "not the smaller parametric linear-Gaussian model"
        ),
        "sources": [
            "https://academic.oup.com/biometrics/article/81/4/ujaf134/8285892",
            "https://www.ini.rub.de/upload/file/1704361485_9a2e18da0ee9dafe4753/2006-cheng-sabes.pdf",
        ],
        "source_interpretation": (
            "Qian motivates distal treatment questions and mediated cumulative effects. "
            "Cheng and Sabes motivate linear state dynamics, retention, learning noise "
            "and output noise. Neither source calibrates this simulation. In the latter "
            "paper the learning state is latent; observing our predecision state exactly "
            "is an additional idealization."
        ),
        "configs": {name: asdict(cfg) for name, cfg in configs.items()},
        "parameters": {key: str(value) if isinstance(value, Path) else value
                       for key, value in vars(args).items()},
        "source_hashes": {**{str(path.relative_to(Path.cwd())): file_sha256(path)
                            for path in paths}, **shared_source_hashes()},
    }


def plot_comparisons(paired: list[dict], oracle: dict, out: Path) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.7), constrained_layout=True)
    methods = ("current_cv", "prefix_unit", "prefix_calibrated")
    labels = ("Current ridge CV", "Unit prefix", "Calibrated prefix")
    for ax, (scenario, cfg) in zip(axes, selected_configs().items()):
        selected = {row["estimator"]: row for row in paired
                    if row["scenario"] == scenario}
        for j, method in enumerate(methods):
            row = selected[method]
            color = "#176f71" if method == "prefix_calibrated" else "#727885"
            ax.hlines(j, row["variance_ratio_ci_lower"], row["variance_ratio_ci_upper"],
                      color=color, linewidth=2)
            ax.plot(row["variance_ratio"], j, "o", color=color, markersize=6)
        ax.axvline(1, color="#999999", linestyle="--", linewidth=1)
        ax.set_yticks(range(3), labels)
        ax.set_ylim(2.5, -.5)
        ax.set_xlim(0, max(1.3, max(selected[m]["variance_ratio_ci_upper"]
                                  for m in methods) * 1.08))
        gain = 100 * (1 - oracle[scenario]["oracle_prefix_variance"]
                      / oracle[scenario]["oracle_tail_variance"])
        ax.set_title(f"{scenario.capitalize()} session effect: b = {cfg.b:.2f}\n"
                     f"Oracle variance reduction: {gain:.1f}%")
        ax.set_xlabel("Sampling variance / plain-tail variance")
        ax.grid(axis="x", alpha=.18)
    fig.suptitle("Persistent response, distal outcome: paired Monte Carlo results\n"
                 "95% bootstrap intervals; illustrative mechanism, not trial-calibrated")
    paths = [out / "variance_comparison.png", out / "variance_comparison.svg"]
    for path in paths:
        fig.savefig(path, dpi=180)
    plt.close(fig)
    return paths


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=300)
    parser.add_argument("--r", type=int, default=1000)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--inner-folds", type=int, default=3)
    parser.add_argument("--seed", type=int, default=20261021)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--bootstrap-reps", type=int, default=2000)
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--out", type=Path,
                        default=Path("simulation_study/output/persistent_prefix_20261020"))
    args = parser.parse_args()
    if args.r < 3 or args.workers < 1 or args.bootstrap_reps < 100:
        parser.error("Require r>=3, workers>=1 and bootstrap-reps>=100")
    if not 2 <= args.folds <= args.n or args.inner_folds < 2:
        parser.error("Require 2<=folds<=n and inner-folds>=2")
    if args.inner_folds > args.n - int(np.ceil(args.n / args.folds)):
        parser.error("Too few outer training participants for inner folds")
    return args


def main() -> None:
    args = parse_args()
    started = time.perf_counter()
    for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[name] = "1"
    # Atomic directory creation prevents accidental reuse of an earlier design freeze.
    args.out.mkdir(parents=True, exist_ok=False)
    configs = selected_configs()
    oracle = {name: exact_diagnostics(cfg) for name, cfg in configs.items()}
    freeze = args.out / "design_freeze.json"
    design = design_record(configs, args)
    freeze.write_text(json.dumps(design, indent=2) + "\n", encoding="utf-8")
    grid_rows = []
    for cfg in complete_grid():
        diagnostic = exact_diagnostics(cfg)
        grid_rows.append({
            **asdict(cfg),
            **{key: val for key, val in diagnostic.items() if key != "by_time"},
            "oracle_variance_reduction_percent": 100 * (
                1 - diagnostic["oracle_prefix_variance"] / diagnostic["oracle_tail_variance"]
            ),
            "selected_for_mc": int(cfg in configs.values()),
        })
    grid_path = args.out / "complete_oracle_grid.csv"
    write_csv(grid_path, grid_rows)
    settings = {
        "configs": configs, "oracle": oracle, "n": args.n, "folds": args.folds,
        "inner_folds": args.inner_folds, "seed": args.seed,
    }
    print(f"Design frozen; {len(grid_rows)} oracle scenarios saved before fitting.", flush=True)
    jobs = [(name, rep) for rep in range(1, args.r + 1) for name in configs]
    pool = None
    if args.workers == 1:
        initialize_worker(settings)
        iterator = map(run_replicate, jobs)
    else:
        pool = ProcessPoolExecutor(max_workers=args.workers,
                                   initializer=initialize_worker, initargs=(settings,))
        iterator = pool.map(run_replicate, jobs, chunksize=5)
    records, diagnostics = [], []
    rp, dp = args.out / "replicates.csv", args.out / "calibration_folds.csv"
    try:
        with rp.open("w", newline="", encoding="utf-8") as rf, \
                dp.open("w", newline="", encoding="utf-8") as df:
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
                if completed % 100 == 0 or completed == len(jobs):
                    rf.flush()
                    df.flush()
                    print(f"{completed}/{len(jobs)} datasets; "
                          f"{time.perf_counter() - started:.1f}s", flush=True)
    finally:
        if pool is not None:
            pool.shutdown(wait=True, cancel_futures=True)
    summary = summarize(records, oracle, args.n)
    paired = paired_comparisons(records, seed=args.seed + 88231,
                                bootstrap_reps=args.bootstrap_reps)
    calibration_summary = []
    for name in configs:
        lambdas = np.array([row["lambda"] for row in diagnostics if row["scenario"] == name])
        calibration_summary.append({
            "scenario": name, "mean_lambda": float(lambdas.mean()),
            "median_lambda": float(np.median(lambdas)),
            "fraction_zero": float(np.mean(lambdas == 0)),
            "fraction_one": float(np.mean(lambdas == 1)),
        })
    outputs = [freeze, grid_path, rp, dp]
    for filename, rows in (
        ("summary.csv", summary), ("paired_comparisons.csv", paired),
        ("calibration_summary.csv", calibration_summary),
        ("oracle_diagnostics.csv", [
            {"scenario": name, **{key: val for key, val in values.items() if key != "by_time"}}
            for name, values in oracle.items()
        ]),
        ("oracle_gap_by_time.csv", [
            {"scenario": name, **row}
            for name, values in oracle.items() for row in values["by_time"]
        ]),
    ):
        path = args.out / filename
        write_csv(path, rows)
        outputs.append(path)
    if args.plot:
        outputs.extend(plot_comparisons(paired, oracle, args.out))
    # Refuse to attest to a frozen design if source changed while the run was active.
    for path, expected in design["source_hashes"].items():
        if file_sha256(Path(path)) != expected:
            raise RuntimeError(f"Source changed during benchmark: {path}")
    write_run_manifest(
        args.out / "run_manifest.json", script_path=Path(__file__),
        command="python -m simulation_study.benchmark_persistent_prefix " + " ".join(sys.argv[1:]),
        parameters={**design["parameters"], "elapsed_seconds": time.perf_counter() - started},
        scientific_design=design, outputs=outputs,
    )
    print(json.dumps({"output": str(args.out), "datasets": len(jobs)}, indent=2))


if __name__ == "__main__":
    main()
