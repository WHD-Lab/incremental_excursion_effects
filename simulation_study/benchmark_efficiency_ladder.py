"""Prepared six-cell experiment: default is PLAN ONLY, execution needs --run.

No simulation, fitting, RNG construction, or filesystem writing occurs on
import or in the default/--dry-run path. This driver is deliberately separate
from manuscript inputs and from historical completed experiments.

Future execution (NOT part of preparation):
    python -m simulation_study.benchmark_efficiency_ladder --run --r 1000 \
        --seed 20261021 --out simulation_study/output/efficiency_ladder_NEW
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
from time import perf_counter

import numpy as np

from incremental_effects.inference import interval_covers, standard_error

from .provenance import shared_source_hashes

from .efficiency_ladder_design import (
    LadderConfig, exact_ladder_diagnostics, proposed_primary_configs,
)
from .efficiency_ladder_estimation import (
    crossfit_two_pass, evaluate_two_pass, fit_derivative_pass,
)
from .efficiency_ladder_reporting import (
    METHODS, NORMAL_975, contribution_diagnostics, summarize_computation,
    summarize_records,
)
from .prefix_control import _calibrate_prefix


SCENARIO_CODES = {"small_gap": 0, "prefix_sufficient": 1, "future_correction": 2}
SAMPLE_SIZES = (100, 300)
OUTER_FOLDS, INNER_FOLDS = 5, 3
REPO_ROOT = Path(__file__).resolve().parents[1]
HISTORICAL_MANIFESTS = tuple(
    f"simulation_study/output/{name}_20261020/run_manifest.json"
    for name in ("prefix_benchmark", "persistent_prefix", "noisy_prefix")
)
EXACT_DESIGN_RECORD = "simulation_study/output/efficiency_ladder_design_20261020/design_record.json"


def build_plan(*, replicates=1000, seed=20261021, output=None):
    """Describe the proposed experiment, without randomness, fitting or writing."""
    if not isinstance(replicates, int) or replicates < 2:
        raise ValueError("replicates must be an integer >=2")
    if not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    configs = proposed_primary_configs()
    return {
        "status": "prepared_only_not_executed",
        "cells": [{"scenario": scenario, "n": n, "config": asdict(cfg)}
                  for scenario, cfg in configs.items() for n in SAMPLE_SIZES],
        "replicates_per_cell": replicates, "planned_replicate_jobs": 6 * replicates,
        "seed": seed, "outer_folds": OUTER_FOLDS, "inner_folds": INNER_FOLDS,
        "primary_methods": ["tail", "prefix", "full"],
        "reference_methods": ["direct", "value_baseline"],
        "secondary_methods": ["full_post", "full_restricted_f", "prefix_calibrated"],
        "output_directory_if_executed": str(output) if output is not None else None,
        "execution": "Explicit --run and --out NEW_OR_EMPTY_DIRECTORY required; sequential, fail fast with failure rows retained.",
        "shared_fit": "One set of ordinary Q fits per outer split; all primary and secondary validation scores use those fits. F-only restriction refits only the derivative recursion.",
        "calibration": "Each outer training set uses independent 3-fold inner cross-fitting; Cov(tail,prefix_control)/Var(prefix_control), clipped to [0,1]. Outer validation scores and controls never select the coefficient.",
        "inference": "Participant empirical-score standard errors, normal 95% intervals; empirical coverage and paired pointwise log-delta Monte Carlo intervals will assess behavior, not guarantee it.",
        "timing": "Q fit, F fit, prefix evaluation, restricted F, and nested calibration recorded separately. Calibration currently computes complete inner two-pass fits, so its measured cost includes their unused derivative scores.",
        "deferred": ["generic ridge control-variate benchmark", "additional parameter or noisy-state cells", "parallel production execution"],
        "existing_evidence": {"manifests": list(HISTORICAL_MANIFESTS),
                              "exact_design_record": EXACT_DESIGN_RECORD,
                              "reuse": "References only; these studies will not be rerun or pooled with new cells."},
        "provenance": "Exploratory design selected after earlier pilots and exact-moment comparisons; this preparation is not a completed experiment or retrospective prespecification.",
        "scope": "Stylized continuous-state, fixed-horizon distal outcome with known constant p and g=1 from t onward. No calibrated engagement mechanism, no proxy-state efficiency claim, no private data.",
    }


def dataset_from_innovations(cfg, *, initial_standard, state_standard,
                             measurement_standard, action_uniforms):
    """Deterministic state recursion; exposes only predecision states and U.

    Supplied arrays allow exact fixture tests without sampling. The terminal
    latent state is used only inside U and is never returned as a covariate.
    Normality/independence are properties of the random generator, not asserted
    for arbitrary fixed arrays passed to this deterministic helper.
    """
    initial, state_z, terminal_z, uniforms = (
        np.asarray(value, dtype=float) for value in
        (initial_standard, state_standard, measurement_standard, action_uniforms))
    n = initial.size
    if (initial.shape != (n,) or n < 1 or state_z.shape != (n, cfg.horizon)
            or terminal_z.shape != (n,) or uniforms.shape != state_z.shape):
        raise ValueError("innovations must have shapes (n,), (n,T), (n,), (n,T)")
    if not all(np.all(np.isfinite(x)) for x in (initial, state_z, terminal_z, uniforms)):
        raise ValueError("innovations must be finite")
    if np.any((uniforms < 0) | (uniforms >= 1)):
        raise ValueError("action uniforms must lie in [0,1)")
    states = np.empty(state_z.shape)
    actions = (uniforms < cfg.p).astype(float)
    current = cfg.initial_state_sd * initial
    for k in range(cfg.horizon):
        states[:, k] = current
        current = (cfg.rho * current + (cfg.b + cfg.kappa * current)
                   * (actions[:, k] - cfg.p) + cfg.state_noise_sd * state_z[:, k])
    return {"states": states, "actions": actions,
            "utility": current + cfg.measurement_noise_sd * terminal_z}


def generate_dataset(n, cfg, rng):
    """Random sampling entry point, called exclusively by an explicit run."""
    return dataset_from_innovations(
        cfg, initial_standard=rng.standard_normal(n),
        state_standard=rng.standard_normal((n, cfg.horizon)),
        measurement_standard=rng.standard_normal(n),
        action_uniforms=rng.random((n, cfg.horizon)),
    )


def _rng(seed, scenario, n, replicate, stream, outer_fold=0):
    """Named independent streams, invariant to job order and previous failures."""
    return np.random.default_rng(np.random.SeedSequence(
        [seed, SCENARIO_CODES[scenario], n, replicate, stream, outer_fold]))


def make_folds(n, count, rng):
    if not 2 <= count <= n:
        raise ValueError("need between two and n folds")
    ids = np.empty(n, dtype=int)
    ids[rng.permutation(n)] = np.arange(n) % count
    return ids


def evaluate_shared_comparisons(states, actions, utility, folds, *, cfg,
                                inner_fold_ids):
    """Fit/evaluate shared comparisons using supplied outer and nested folds.

    This deterministic entry point constructs no RNG. Each inner-fold vector
    has the row order of its outer training subset. Calibration sees only that
    subset; it subtracts the raw outer validation control, without centering.
    """
    started = perf_counter()
    states, actions, utility, folds = (np.asarray(x) for x in (states, actions, utility, folds))
    primary = crossfit_two_pass(states, actions, utility, folds,
                                p=cfg.p, start=cfg.start, model="full")
    contributions = dict(primary["contributions"])
    contributions["full_restricted_f"] = np.empty(len(states))
    contributions["prefix_calibrated"] = np.empty(len(states))
    diagnostics = [{"stage": "outer_full", "outer_fold": row["fold"], **row}
                   for row in primary["fold_diagnostics"]]
    timings = dict(primary["timings"])
    timings.update(restricted_f_fit_seconds=0., restricted_f_evaluation_seconds=0.,
                   calibration_total_seconds=0., calibration_q_fit_seconds=0.,
                   calibration_derivative_fit_seconds=0., calibration_coefficient_seconds=0.,
                   restricted_f_rank_deficient_times=0)
    for label, fitted in primary["fold_fits"].items():
        valid = folds == label
        train = ~valid
        restricted = fit_derivative_pass(states[train], actions[train], fitted,
                                         derivative_model="restricted")
        if restricted.q_coefficients is not fitted.q_coefficients:
            raise RuntimeError("F-only restriction must preserve the ordinary Q fit")
        evaluation_started = perf_counter()
        restricted_result = evaluate_two_pass(states[valid], actions[valid], utility[valid], restricted)
        restricted_evaluation_seconds = perf_counter() - evaluation_started
        contributions["full_restricted_f"][valid] = restricted_result["contributions"]["full"]
        timings["restricted_f_fit_seconds"] += restricted.derivative_fit_seconds
        timings["restricted_f_evaluation_seconds"] += restricted_evaluation_seconds
        restricted_rank_deficient_times = sum(
            rank < restricted.derivative_coefficients.shape[1]
            for rank in restricted.derivative_design_ranks)
        timings["restricted_f_rank_deficient_times"] += restricted_rank_deficient_times
        diagnostics.append({"stage": "restricted_f", "outer_fold": label,
                            "n_train": int(train.sum()), "n_valid": int(valid.sum()),
                            "q_reused": True, "derivative_model": "restricted",
                            "derivative_fit_seconds": restricted.derivative_fit_seconds,
                            "derivative_minimum_design_rank": min(restricted.derivative_design_ranks),
                            "derivative_rank_deficient_times": restricted_rank_deficient_times,
                            "evaluation_seconds": restricted_evaluation_seconds})
        calibration_started = perf_counter()
        inner = crossfit_two_pass(states[train], actions[train], utility[train],
                                  inner_fold_ids[label], p=cfg.p, start=cfg.start, model="full")
        coefficient_started = perf_counter()
        calibration = _calibrate_prefix(inner["contributions"]["tail"],
                                         inner["controls"]["prefix"], (0., 1.))
        contributions["prefix_calibrated"][valid] = (
            primary["contributions"]["tail"][valid]
            - calibration["lambda"] * primary["controls"]["prefix"][valid])
        coefficient_seconds = perf_counter() - coefficient_started
        timings["calibration_coefficient_seconds"] += coefficient_seconds
        timings["calibration_q_fit_seconds"] += inner["timings"]["q_fit_seconds"]
        timings["calibration_derivative_fit_seconds"] += inner["timings"]["derivative_fit_seconds"]
        timings["calibration_total_seconds"] += perf_counter() - calibration_started
        diagnostics.extend({"stage": "calibration_inner", "outer_fold": label, **row}
                           for row in inner["fold_diagnostics"])
        diagnostics.append({"stage": "calibration_coefficient", "outer_fold": label,
                            "n_train": int(train.sum()), "n_valid": int(valid.sum()),
                            "coefficient_seconds": coefficient_seconds, **calibration})
    for name in ("q_rank_deficient_times", "derivative_rank_deficient_times"):
        timings[name] = sum(row[name] for row in primary["fold_diagnostics"])
    timings["comparison_total_seconds"] = perf_counter() - started
    if set(contributions) != set(METHODS):
        raise RuntimeError("estimation/reporting method names disagree")
    return {"contributions": contributions, "fold_diagnostics": diagnostics,
            "timings": timings}


def run_replicate(scenario, n, replicate, *, cfg, seed, truth):
    """One future Monte Carlo job; never called by dry-run or preparation tests."""
    started = perf_counter()
    data = generate_dataset(n, cfg, _rng(seed, scenario, n, replicate, 0))
    folds = make_folds(n, OUTER_FOLDS, _rng(seed, scenario, n, replicate, 1))
    inner = {label: make_folds(int((folds != label).sum()), INNER_FOLDS,
                               _rng(seed, scenario, n, replicate, 2, int(label)))
             for label in np.unique(folds)}
    generation_and_fold_seconds = perf_counter() - started
    result = evaluate_shared_comparisons(**{k: data[k] for k in ("actions", "utility")},
                                         states=data["states"], folds=folds, cfg=cfg,
                                         inner_fold_ids=inner)
    context = {"scenario": scenario, "n": n, "replicate": replicate,
               "seed": seed, "scenario_code": SCENARIO_CODES[scenario]}
    rows = []
    for method in METHODS:
        values = result["contributions"][method]
        diagnostics = contribution_diagnostics(values)
        estimate, se = float(np.mean(values)), standard_error(values)
        if not np.isfinite(estimate) or not np.isfinite(se):
            raise ValueError(f"nonfinite estimate/standard error for {method}")
        rows.append({**context, "estimator": method, "status": "ok", "error": "",
                     "truth": truth, "estimate": estimate, "se": se,
                     "covered": int(interval_covers(estimate, se, truth, critical_value=NORMAL_975)), **diagnostics})
    return {"replicates": rows,
            "fold_diagnostics": [{**context, **row} for row in result["fold_diagnostics"]],
            "computation": {**context, "status": "ok", "error": "",
                            "generation_and_fold_seconds": generation_and_fold_seconds,
                            **result["timings"], "replicate_total_seconds": perf_counter() - started}}


def _hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _source_records():
    paths = ["simulation_study/benchmark_efficiency_ladder.py",
             "simulation_study/efficiency_ladder_reporting.py",
             "simulation_study/efficiency_ladder_design.py",
             "simulation_study/efficiency_ladder_estimation.py",
             "simulation_study/prefix_control.py", "simulation_study/section72_73_common.py",
             "tests/test_efficiency_ladder_benchmark.py",
             "tests/test_efficiency_ladder_design.py", "tests/test_efficiency_ladder_estimation.py"]
    records = [{"path": name, "sha256": _hash(REPO_ROOT / name)} for name in paths]
    records.extend({"path": name, "sha256": digest}
                   for name, digest in shared_source_hashes().items())
    return records


def _evidence_records():
    return [{"path": name, "sha256": _hash(REPO_ROOT / name) if (REPO_ROOT / name).is_file() else None,
             "status": "reference_only_not_rerun" if (REPO_ROOT / name).is_file() else "missing_reference"}
            for name in (*HISTORICAL_MANIFESTS, EXACT_DESIGN_RECORD)]


def _write_json(path, value):
    # Only replaces a file within this runner's newly claimed output directory.
    temporary = path.with_suffix(path.suffix + ".pending")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def claim_output_directory(path):
    """Never overwrite or append to an existing nonempty experiment directory."""
    path = Path(path)
    if path.is_symlink():
        raise ValueError("output directory must not be a symlink")
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise ValueError("output directory must be new or empty; existing results are never overwritten")
    path.mkdir(parents=True, exist_ok=True)
    # Exclusive creation arbitrates two runners that race for the same empty dir.
    with (path / ".efficiency_ladder_run_claim").open("x", encoding="utf-8") as stream:
        stream.write("This directory is claimed by one efficiency-ladder run.\n")
    return path


def _write_csv(path, records):
    records = list(records)
    fields = list(dict.fromkeys(key for row in records for key in row))
    with path.open("x", encoding="utf-8", newline="") as stream:
        if fields:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(records)


def _checkpoint_jobs(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def _finish_reports(out, *, replicates):
    checkpoint = out / "checkpoint.jsonl"
    rows, computation, fold_fields = [], [], []
    for job in _checkpoint_jobs(checkpoint):
        rows.extend(job["replicates"])
        computation.append(job["computation"])
        for row in job["fold_diagnostics"]:
            fold_fields.extend(key for key in row if key not in fold_fields)
    oracle_path = out / "oracle_design.json"
    oracle = json.loads(oracle_path.read_text(encoding="utf-8")) if oracle_path.is_file() else None
    summary, paired = summarize_records(rows, expected_replicates=replicates, oracle_design=oracle)
    for filename, records in (("replicates.csv", rows), ("summary.csv", summary),
                              ("paired_comparisons.csv", paired),
                              ("computation.csv", computation),
                              ("computation_summary.csv", summarize_computation(computation))):
        _write_csv(out / filename, records)
    with (out / "fold_diagnostics.csv").open("x", encoding="utf-8", newline="") as stream:
        if fold_fields:
            writer = csv.DictWriter(stream, fieldnames=fold_fields)
            writer.writeheader()
            for job in _checkpoint_jobs(checkpoint):
                writer.writerows(job["fold_diagnostics"])


def exact_diagnostics_for_plan(plan):
    """Derive targets from actual planned DGPs; reject ambiguous scenario labels."""
    configs = {}
    for cell in plan["cells"]:
        cfg = LadderConfig(**cell["config"])
        if cell["scenario"] in configs and configs[cell["scenario"]] != cfg:
            raise ValueError("one scenario label must describe the same DGP at both sample sizes")
        configs[cell["scenario"]] = cfg
    return {name: exact_ladder_diagnostics(cfg) for name, cfg in configs.items()}


def execute_plan(plan, output):
    """Explicit execution only. Fail fast, retain failed job and completed work."""
    out = claim_output_directory(output)
    manifest = {**plan, "status": "running", "created_utc": datetime.now(timezone.utc).isoformat(),
                "sources": _source_records(), "historical_evidence": _evidence_records(),
                "runtime": {"python": sys.version, "numpy": np.__version__, "platform": platform.platform()},
                "seed_recipe": "SeedSequence([seed, scenario_code, n, zero_based_replicate, stream, outer_fold]); streams 0=data,1=outer folds,2=inner folds.",
                "successful_jobs": 0, "failed_jobs": 0, "unattempted_jobs": plan["planned_replicate_jobs"],
                "cell_progress": {f"{cell['scenario']}:{cell['n']}": {
                    "planned_replicates": plan["replicates_per_cell"],
                    "successful_replicates": 0, "failed_replicates": 0,
                    "unattempted_replicates": plan["replicates_per_cell"], "status": "unattempted"}
                    for cell in plan["cells"]},
                "failure_policy": "Fail fast, retain one failure row for every method in the failed job; no complete-case performance summary for its incomplete cell. Unattempted cells remain explicit in manifest cells.",
                "output_directory": str(out.resolve())}
    _write_json(out / "run_manifest.json", manifest)
    exact = exact_diagnostics_for_plan(plan)
    _write_json(out / "oracle_design.json", exact)
    failure = False
    with (out / "checkpoint.jsonl").open("x", encoding="utf-8") as checkpoint:
        for cell in plan["cells"]:
            scenario, n = cell["scenario"], cell["n"]
            progress = manifest["cell_progress"][f"{scenario}:{n}"]
            cfg, truth = LadderConfig(**cell["config"]), exact[scenario]["theta"]
            for replicate in range(plan["replicates_per_cell"]):
                started = perf_counter()
                try:
                    job = run_replicate(scenario, n, replicate, cfg=cfg, seed=plan["seed"], truth=truth)
                    # Verify serializability before claiming completion.
                    serialized = json.dumps(job, allow_nan=False)
                except (Exception, KeyboardInterrupt) as exc:
                    message = f"{type(exc).__name__}: {exc}"
                    context = {"scenario": scenario, "n": n, "replicate": replicate,
                               "seed": plan["seed"], "scenario_code": SCENARIO_CODES[scenario],
                               "status": "failed", "error": message, "truth": truth}
                    job = {"replicates": [{**context, "estimator": method} for method in METHODS],
                           "fold_diagnostics": [],
                           "computation": {**context, "replicate_total_seconds": perf_counter() - started}}
                    serialized = json.dumps(job, allow_nan=False)
                    failure = True
                    manifest["status"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
                    manifest["last_error"] = message
                    manifest["failed_jobs"] += 1
                checkpoint.write(serialized + "\n")
                checkpoint.flush()
                if not failure:
                    manifest["successful_jobs"] += 1
                    progress["successful_replicates"] += 1
                else:
                    progress["failed_replicates"] += 1
                manifest["unattempted_jobs"] -= 1
                progress["unattempted_replicates"] -= 1
                progress["status"] = ("failed" if failure else "complete"
                                      if progress["unattempted_replicates"] == 0 else "running")
                manifest["last_attempted_job"] = {"scenario": scenario, "n": n, "replicate": replicate}
                _write_json(out / "run_manifest.json", manifest)
                if failure:
                    break
            if failure:
                break
            print(f"Completed {scenario}, n={n}, {plan['replicates_per_cell']} paired replicates", flush=True)
    try:
        _finish_reports(out, replicates=plan["replicates_per_cell"])
        manifest["status"] = manifest["status"] if failure else "complete"
        manifest["completed_utc"] = datetime.now(timezone.utc).isoformat()
        manifest["output_hashes"] = [{"path": path.name, "sha256": _hash(path)}
                                      for path in sorted(out.iterdir())
                                      if path.is_file() and path.name != "run_manifest.json"]
    except Exception as exc:
        manifest["status"] = "reporting_failed"
        manifest["reporting_error"] = f"{type(exc).__name__}: {exc}"
        failure = True
    _write_json(out / "run_manifest.json", manifest)
    return 1 if failure else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true", help="Explicitly authorize Monte Carlo execution")
    mode.add_argument("--dry-run", action="store_true", help="Print plan only (also the default)")
    parser.add_argument("--r", type=int, default=1000, help="Planned replicates per cell")
    parser.add_argument("--seed", type=int, default=20261021)
    parser.add_argument("--out", type=Path, help="New or empty output directory; used only with --run")
    args = parser.parse_args(argv)
    try:
        plan = build_plan(replicates=args.r, seed=args.seed, output=args.out)
    except ValueError as exc:
        parser.error(str(exc))
    if not args.run:
        print(json.dumps(plan, indent=2, allow_nan=False))
        return 0
    if args.out is None:
        parser.error("--run requires --out pointing to a new or empty directory")
    return execute_plan(plan, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
