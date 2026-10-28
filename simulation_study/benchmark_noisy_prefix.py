"""Paired robustness study: noisy interim state and omitted current predictor.

The 12-cell factorial is fixed before Monte Carlo fitting. The existing
estimators are unchanged. This driver never writes manuscript inputs.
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

from .benchmark_prefix_control import METHODS, summarize
from .noisy_prefix_design import (
    NoisyStateConfig, as_sim_config, exact_diagnostics, oracle_contributions,
    simulate, terminal_weights, working_data,
)
from .noisy_prefix_reporting import paired_comparisons, plot_comparisons
from .prefix_control import estimator_tail_prefix_crossfit
from .section72_73_common import (
    estimator_tail_control_variate_crossfit, file_sha256, make_fold_ids,
    write_csv, write_run_manifest,
)

LEARNERS = ("current_proxy", "omit_current")
_SETTINGS: dict = {}


def selected_configs() -> dict[str, NoisyStateConfig]:
    return {
        f"b{int(round(b * 100)):03d}_obs{int(round(noise * 100)):03d}":
        NoisyStateConfig(b=b, sigma_obs=noise)
        for b in (.25, .50) for noise in (0., .30, .60)
    }


def initialize_worker(settings: dict) -> None:
    global _SETTINGS
    _SETTINGS = settings


def run_replicate(job: tuple[str, int]) -> tuple[list[dict], list[dict]]:
    case, replicate = job
    settings = _SETTINGS
    cfg = settings["configs"][case]
    # Noise/model variants share latent trajectories, standard observation
    # errors, folds and calibration seeds. Each replicate is independent.
    seeds = np.random.SeedSequence(
        [settings["seed"], int(round(100 * cfg.b)), replicate]
    ).generate_state(4)
    observed = simulate(
        settings["n"], cfg, np.random.default_rng(int(seeds[0])),
        np.random.default_rng(int(seeds[1])),
    )
    folds = make_fold_ids(
        settings["n"], settings["folds"], np.random.default_rng(int(seeds[2]))
    )
    weights, common_cfg = terminal_weights(cfg), as_sim_config(cfg)
    oracle = oracle_contributions(observed, cfg)
    truth = settings["oracle"][case]["theta"]
    rows, diagnostics = [], []
    for learner in LEARNERS:
        data = working_data(observed, learner)
        bundle = estimator_tail_prefix_crossfit(
            data, weights, common_cfg, folds, inner_folds=settings["inner_folds"],
            calibration_seed=int(seeds[3]), coefficient_bounds=(0., 1.),
        )
        contributions = dict(bundle["contributions"])
        _, contributions["current_cv"] = estimator_tail_control_variate_crossfit(
            data, weights, common_cfg, folds
        )
        # Oracle diagnostics use the full observed history even when a working
        # learner deliberately discards the current proxy.
        contributions["oracle_tail"] = oracle["tail"]
        contributions["oracle_prefix_unit"] = oracle["prefix"]
        metadata = {
            "scenario": f"{case}__{learner}", "case": case, "learner": learner,
            "b": cfg.b, "sigma_obs": cfg.sigma_obs, "replicate": replicate,
        }
        for method in METHODS:
            values = contributions[method]
            estimate, se = float(np.mean(values)), standard_error(values)
            rows.append({
                **metadata, "data_seed": int(seeds[0]),
                "observation_seed": int(seeds[1]), "fold_seed": int(seeds[2]),
                "calibration_seed": int(seeds[3]), "estimator": method,
                "truth": truth, "estimate": estimate, "se": se,
                "covered": int(interval_covers(estimate, se, truth, critical_value=1.96)),
            })
        diagnostics.extend({**metadata, **entry} for entry in bundle["fold_diagnostics"])
    return rows, diagnostics


def design_record(configs: dict, args: argparse.Namespace) -> dict:
    paths = [
        Path(__file__), Path(__file__).with_name("noisy_prefix_design.py"),
        Path(__file__).with_name("noisy_prefix_reporting.py"),
        Path(__file__).with_name("persistent_state_design.py"),
        Path(__file__).with_name("prefix_control.py"),
        Path(__file__).with_name("section72_73_common.py"),
        Path(__file__).with_name("benchmark_prefix_control.py"),
    ]
    return {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "Written before this benchmark's Monte Carlo fitting",
        "purpose": "Test survival of gains and calibration versus unit subtraction under approximation",
        "selection": (
            "Complete 2x3x2 factorial fixed before examining fitted-estimator results. "
            "Treatment strengths .25/.50 are retained from the earlier demonstration; "
            "all noise levels and both working models are reported without selection."
        ),
        "latent_model": (
            "X1~N(0,1); Xnext=.95*X+b*(A-.5)+eta, eta~N(0,.1^2); "
            "U=X_after40+epsilon, epsilon~N(0,.5^2); A iid Bern(.5)."
        ),
        "observation_model": (
            "Wk=Xk+nu_k, independent nu_k~N(0,sigma_obs^2), including baseline W1. "
            "No latent state is supplied to any estimator, including oracle diagnostics."
        ),
        "target": "Common log-odds derivative of E[U]; unchanged by observation noise",
        "working_models": {
            "current_proxy": "Current W, predecision accumulated score, W1; existing action interactions",
            "omit_current": "Same inputs with current-W feature zeroed; score and W1 retained",
        },
        "misspecification": (
            "Current-proxy recursion is generally insufficient for the full observed history "
            "under noise. Omitting current W is an additional deliberate predictor restriction. "
            "The latent dynamics and endpoint remain linear; this is not a test of every "
            "nonlinear mechanism or arbitrary misspecification."
        ),
        "estimation": (
            "Unchanged OLS continuation learner, ridge comparator penalty25, five participant "
            "outer folds, nested three-fold scalar calibration constrained to [0,1]. "
            "Oracle lambda remains1; fitted controls need not have optimal coefficient1. "
            "Clipping cannot enlarge an attenuated correction."
        ),
        "pairing": (
            "Methods/learners share data and outer folds. Noise variants share latent draws, "
            "standardized observation errors, folds and calibration seeds within each b/replicate."
        ),
        "oracle": (
            "Known-parameter Kalman filtering of the full observed history supplies diagnostic Q; "
            "the efficiency bound is recomputed for observed histories. The latent-state bound "
            "is not reused. Oracle information is unavailable to learned estimators."
        ),
        "uncertainty": (
            "Paired percentile bootstrap of Monte Carlo replicate IDs; pointwise intervals. "
            "Report all estimators versus plain, plus calibrated/unit variance and MSE ratios."
        ),
        "scientific_scope": (
            "Illustrative persistent-response model, not empirical trial calibration. "
            "Normal errors, constant treatment effects and known nonadaptive randomization; "
            "finite-moment unbounded utility. Measurement error is independent and nondifferential."
        ),
        "configs": {name: asdict(cfg) for name, cfg in configs.items()},
        "learners": list(LEARNERS),
        "parameters": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
        "source_hashes": {**{str(p.relative_to(Path.cwd())): file_sha256(p) for p in paths},
                          **shared_source_hashes()},
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=300)
    parser.add_argument("--r", type=int, default=1000)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--inner-folds", type=int, default=3)
    parser.add_argument("--seed", type=int, default=20261022)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--bootstrap-reps", type=int, default=2000)
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--out", type=Path,
                        default=Path("simulation_study/output/noisy_prefix_20261020"))
    args = parser.parse_args()
    if args.r < 3 or args.workers < 1 or args.bootstrap_reps < 100:
        parser.error("Require r>=3, workers>=1, bootstrap-reps>=100")
    if not 2 <= args.folds <= args.n or args.inner_folds < 2:
        parser.error("Require 2<=folds<=n, inner-folds>=2")
    if args.inner_folds > args.n - int(np.ceil(args.n / args.folds)):
        parser.error("Too few outer training participants for inner folds")
    return args


def main() -> None:
    args = parse_args()
    started = time.perf_counter()
    for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[key] = "1"
    args.out.mkdir(parents=True, exist_ok=False)
    configs = selected_configs()
    oracle = {name: exact_diagnostics(cfg) for name, cfg in configs.items()}
    design = design_record(configs, args)
    freeze = args.out / "design_freeze.json"
    freeze.write_text(json.dumps(design, indent=2) + "\n", encoding="utf-8")
    oracle_path = args.out / "observed_oracle_diagnostics.csv"
    write_csv(oracle_path, [
        {"case": case, **asdict(configs[case]),
         **{k: v for k, v in diagnostic.items() if k != "by_time"}}
        for case, diagnostic in oracle.items()
    ])
    settings = {
        "configs": configs, "oracle": oracle, "n": args.n, "folds": args.folds,
        "inner_folds": args.inner_folds, "seed": args.seed,
    }
    jobs = [(case, rep) for rep in range(1, args.r + 1) for case in configs]
    print("Frozen 12-cell factorial; observed-history oracle saved before fitting.", flush=True)
    pool = None
    if args.workers == 1:
        initialize_worker(settings)
        iterator = map(run_replicate, jobs)
    else:
        pool = ProcessPoolExecutor(max_workers=args.workers,
                                   initializer=initialize_worker, initargs=(settings,))
        iterator = pool.map(run_replicate, jobs, chunksize=3)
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
                if completed % 200 == 0 or completed == len(jobs):
                    rf.flush()
                    df.flush()
                    print(f"{completed}/{len(jobs)} datasets, both learners; "
                          f"{time.perf_counter() - started:.1f}s", flush=True)
    finally:
        if pool is not None:
            pool.shutdown(wait=True, cancel_futures=True)
    expanded_oracle = {f"{case}__{learner}": value
                       for case, value in oracle.items() for learner in LEARNERS}
    summary = summarize(records, expanded_oracle, args.n)
    metadata = {row["scenario"]: {k: row[k] for k in ("case", "learner", "b", "sigma_obs")}
                for row in records}
    summary = [{**row, **metadata[row["scenario"]]} for row in summary]
    paired = paired_comparisons(records, seed=args.seed + 88231,
                                bootstrap_reps=args.bootstrap_reps)
    calibration = []
    for scenario in expanded_oracle:
        selected = [row for row in diagnostics if row["scenario"] == scenario]
        values = np.array([row["lambda"] for row in selected])
        raw = np.array([row["raw_lambda"] for row in selected])
        calibration.append({
            "scenario": scenario, **metadata[scenario],
            "mean_lambda": float(values.mean()), "median_lambda": float(np.median(values)),
            "fraction_zero": float(np.mean(values == 0)),
            "fraction_one": float(np.mean(values == 1)),
            "mean_raw_lambda": float(raw.mean()), "fraction_raw_above_one": float(np.mean(raw > 1)),
        })
    outputs = [freeze, oracle_path, rp, dp]
    for filename, rows in (
        ("summary.csv", summary), ("paired_comparisons.csv", paired),
        ("calibration_summary.csv", calibration),
        ("observed_oracle_by_time.csv", [
            {"case": case, **row} for case, value in oracle.items() for row in value["by_time"]
        ]),
    ):
        path = args.out / filename
        write_csv(path, rows)
        outputs.append(path)
    if args.plot:
        outputs.extend(plot_comparisons(paired, args.out))
    for path, expected in design["source_hashes"].items():
        if file_sha256(Path(path)) != expected:
            raise RuntimeError(f"Source changed during benchmark: {path}")
    write_run_manifest(
        args.out / "run_manifest.json", script_path=Path(__file__),
        command="python -m simulation_study.benchmark_noisy_prefix " + " ".join(sys.argv[1:]),
        parameters={**design["parameters"], "elapsed_seconds": time.perf_counter() - started},
        scientific_design=design, outputs=outputs,
    )
    print(json.dumps({"output": str(args.out), "datasets": len(jobs),
                      "estimator_records": len(records)}, indent=2))


if __name__ == "__main__":
    main()
