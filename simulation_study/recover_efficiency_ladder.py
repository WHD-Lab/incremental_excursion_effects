"""Recover an interrupted, successful checkpoint into a NEW output directory.

Default/--dry-run validates and prints the recovery plan only. --run explicitly
executes only missing jobs, using the unchanged benchmark implementation and
original seeds. The interrupted directory is never modified.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import shutil
import time

from incremental_effects.inference import interval_covers

from . import benchmark_efficiency_ladder as benchmark


STATISTICS = (
    "estimate", "se", "truth", "contribution_sd", "contribution_abs_max",
    "contribution_centered_abs_p99", "contribution_standardized_abs_max",
    "contribution_excess_kurtosis", "contribution_top_one_percent_variance_share",
)
REPORT_NAMES = ("replicates.csv", "summary.csv", "paired_comparisons.csv",
                "computation.csv", "computation_summary.csv", "fold_diagnostics.csv")


def _reject_constant(value):
    raise ValueError(f"nonfinite JSON constant: {value}")


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant)


def _finite_tree(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("checkpoint contains a nonfinite number")
    if isinstance(value, dict):
        for child in value.values():
            _finite_tree(child)
    elif isinstance(value, list):
        for child in value:
            _finite_tree(child)


def _jobs(plan):
    for cell in plan["cells"]:
        for replicate in range(plan["replicates_per_cell"]):
            yield cell, replicate


def _context(cell, replicate, seed):
    return {"scenario": cell["scenario"], "n": cell["n"], "replicate": replicate,
            "seed": seed, "scenario_code": benchmark.SCENARIO_CODES[cell["scenario"]]}


def validate_job(job, cell, replicate, plan, exact):
    """Reject incomplete methods, changed identities/seeds/targets, or bad numbers."""
    _finite_tree(job)
    context = _context(cell, replicate, plan["seed"])
    rows = job["replicates"]
    if len(rows) != len(benchmark.METHODS) or {r["estimator"] for r in rows} != set(benchmark.METHODS):
        raise ValueError("checkpoint must contain every method exactly once")
    for row in [*rows, job["computation"], *job["fold_diagnostics"]]:
        if any(row.get(key) != value for key, value in context.items()):
            raise ValueError("checkpoint job order, identity, or seed mismatch")
    if job["computation"].get("status") != "ok" or not job["fold_diagnostics"]:
        raise ValueError("checkpoint contains failed or incomplete computation")
    truth = exact[cell["scenario"]]["theta"]
    for row in rows:
        if row.get("status") != "ok" or row.get("error"):
            raise ValueError("checkpoint contains a failed method")
        if any(not isinstance(row.get(key), (int, float)) or not math.isfinite(row[key])
               for key in STATISTICS):
            raise ValueError("checkpoint lacks finite contribution statistics")
        if row["truth"] != truth or row["se"] < 0:
            raise ValueError("checkpoint target or standard error is invalid")
        if not math.isclose(row["se"] * math.sqrt(cell["n"]), row["contribution_sd"],
                            rel_tol=1e-12, abs_tol=1e-14):
            raise ValueError("checkpoint standard error and contribution SD disagree")
        covered = int(interval_covers(row["estimate"], row["se"], truth,
                                      critical_value=benchmark.NORMAL_975))
        if row.get("covered") != covered:
            raise ValueError("checkpoint coverage indicator is inconsistent")


def _file_records(directory):
    return [{"path": path.name, "sha256": benchmark._hash(path)}
            for path in sorted(directory.iterdir()) if path.is_file()]


def inspect_recovery(source, output):
    """Read and validate the full original checkpoint; do not create any files."""
    source, output = Path(source).resolve(), Path(output).resolve()
    if output == source or source in output.parents:
        raise ValueError("recovery output must be separate from the original directory")
    if output.is_symlink() or (output.exists() and (not output.is_dir() or any(output.iterdir()))):
        raise ValueError("recovery output must be new or empty")
    manifest = _read_json(source / "run_manifest.json")
    if manifest.get("status") != "running" or manifest.get("failed_jobs") != 0:
        raise ValueError("recovery requires an interrupted running manifest with no failed jobs")
    plan = benchmark.build_plan(replicates=manifest["replicates_per_cell"], seed=manifest["seed"],
                                output=manifest.get("output_directory_if_executed"))
    if any(manifest.get(key) != value for key, value in plan.items() if key != "status"):
        raise ValueError("original plan differs from the unchanged six-cell benchmark plan")
    if manifest.get("sources") != benchmark._source_records():
        raise ValueError("original source hashes no longer match; refusing changed estimators")
    exact = _read_json(source / "oracle_design.json")
    recomputed = benchmark.exact_diagnostics_for_plan(plan)
    if json.dumps(exact, sort_keys=True) != json.dumps(recomputed, sort_keys=True):
        raise ValueError("saved oracle design differs from the original exact design")
    original_files = _file_records(source)
    expected = iter(_jobs(plan))
    count = 0
    with (source / "checkpoint.jsonl").open("rb") as stream:
        for line in stream:
            if not line.endswith(b"\n"):
                raise ValueError("checkpoint has an incomplete final line")
            try:
                cell, replicate = next(expected)
            except StopIteration as exc:
                raise ValueError("checkpoint has more jobs than planned") from exc
            job = json.loads(line, parse_constant=_reject_constant)
            validate_job(job, cell, replicate, plan, exact)
            count += 1
    recorded = manifest["successful_jobs"]
    if count not in (recorded, recorded + 1):
        raise ValueError("checkpoint/manifest discrepancy exceeds one flushed job")
    if manifest["unattempted_jobs"] != plan["planned_replicate_jobs"] - recorded:
        raise ValueError("original manifest progress totals are inconsistent")
    if _file_records(source) != original_files:
        raise ValueError("original directory changed during validation; stop its writer first")
    return {"source": source, "output": output, "manifest": manifest, "plan": plan,
            "exact": exact, "original_files": original_files, "validated_jobs": count,
            "remaining_jobs": plan["planned_replicate_jobs"] - count,
            "manifest_lag_jobs": count - recorded}


def _replace_with_retry(temporary, destination):
    """Bounded retry for transient Windows reader/antivirus sharing violations."""
    delays = (.05, .1, .2, .4, .8, 1., 1.)
    for attempt in range(len(delays) + 1):
        try:
            temporary.replace(destination)
            return
        except PermissionError:
            if attempt == len(delays):
                raise
            time.sleep(delays[attempt])


def _write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".pending")
    with temporary.open("w", encoding="utf-8") as stream:
        stream.write(json.dumps(value, indent=2, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    _replace_with_retry(temporary, path)


def _progress(plan, completed):
    progress = {}
    for cell in plan["cells"]:
        success = min(completed, plan["replicates_per_cell"])
        completed -= success
        remaining = plan["replicates_per_cell"] - success
        progress[f"{cell['scenario']}:{cell['n']}"] = {
            "planned_replicates": plan["replicates_per_cell"],
            "successful_replicates": success, "failed_replicates": 0,
            "unattempted_replicates": remaining,
            "status": "complete" if not remaining else "running" if success else "unattempted"}
    return progress


def _atomic_reports(out, replicates):
    staging = out / "report_staging"
    staging.mkdir()
    # The original helper reads its local checkpoint and exact-design files.
    # Hard links avoid copying the large checkpoint, with a portable fallback.
    for name in ("checkpoint.jsonl", "oracle_design.json"):
        try:
            os.link(out / name, staging / name)
        except OSError:
            shutil.copyfile(out / name, staging / name)
    benchmark._finish_reports(staging, replicates=replicates)
    for name in REPORT_NAMES:
        _replace_with_retry(staging / name, out / name)


def execute_recovery(info):
    """Reuse validated completed work and execute only the original missing jobs."""
    source, plan, exact = info["source"], info["plan"], info["exact"]
    if _file_records(source) != info["original_files"]:
        raise ValueError("original output changed after inspection")
    out = benchmark.claim_output_directory(info["output"])
    shutil.copyfile(source / "checkpoint.jsonl", out / "checkpoint.jsonl")
    source_checkpoint_hash = benchmark._hash(source / "checkpoint.jsonl")
    if benchmark._hash(out / "checkpoint.jsonl") != source_checkpoint_hash:
        raise IOError("copied checkpoint is not byte-identical")
    shutil.copyfile(source / "oracle_design.json", out / "oracle_design.json")
    completed = info["validated_jobs"]
    manifest = {**info["manifest"], "status": "running", "output_directory": str(out.resolve()),
                "successful_jobs": completed, "failed_jobs": 0,
                "unattempted_jobs": info["remaining_jobs"], "cell_progress": _progress(plan, completed),
                "recovery": {"original_directory": str(source), "original_files": info["original_files"],
                    "started_utc": datetime.now(timezone.utc).isoformat(),
                    "reused_successful_jobs": completed, "original_manifest_successful_jobs": info["manifest"]["successful_jobs"],
                    "reconciled_flushed_jobs": info["manifest_lag_jobs"],
                    "copied_checkpoint_sha256": source_checkpoint_hash,
                    "copied_checkpoint_bytes": (out / "checkpoint.jsonl").stat().st_size,
                    "script": {"path": "simulation_study/recover_efficiency_ladder.py",
                               "sha256": benchmark._hash(Path(__file__))},
                    "method": "Byte-identical checkpoint prefix; only missing jobs use original run_replicate and seeds."}}
    _write_json(out / "run_manifest.json", manifest)
    failure = False
    with (out / "checkpoint.jsonl").open("a", encoding="utf-8", newline="\n") as checkpoint:
        for index, (cell, replicate) in enumerate(_jobs(plan)):
            if index < completed:
                continue
            scenario, n = cell["scenario"], cell["n"]
            progress = manifest["cell_progress"][f"{scenario}:{n}"]
            started = time.perf_counter()
            try:
                job = benchmark.run_replicate(scenario, n, replicate,
                    cfg=benchmark.LadderConfig(**cell["config"]), seed=plan["seed"], truth=exact[scenario]["theta"])
                validate_job(job, cell, replicate, plan, exact)
                serialized = json.dumps(job, allow_nan=False)
            except (Exception, KeyboardInterrupt) as exc:
                message = f"{type(exc).__name__}: {exc}"
                context = {**_context(cell, replicate, plan["seed"]), "status": "failed",
                           "error": message, "truth": exact[scenario]["theta"]}
                job = {"replicates": [{**context, "estimator": method} for method in benchmark.METHODS],
                       "fold_diagnostics": [], "computation": {**context,
                       "replicate_total_seconds": time.perf_counter() - started}}
                serialized = json.dumps(job, allow_nan=False)
                failure = True
                manifest["status"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
                manifest["last_error"] = message
                manifest["failed_jobs"] += 1
                progress["failed_replicates"] += 1
            checkpoint.write(serialized + "\n")
            checkpoint.flush()
            os.fsync(checkpoint.fileno())
            if not failure:
                manifest["successful_jobs"] += 1
                progress["successful_replicates"] += 1
            manifest["unattempted_jobs"] -= 1
            progress["unattempted_replicates"] -= 1
            progress["status"] = ("failed" if failure else "complete" if not progress["unattempted_replicates"] else "running")
            manifest["last_attempted_job"] = {"scenario": scenario, "n": n, "replicate": replicate}
            _write_json(out / "run_manifest.json", manifest)
            if failure:
                break
            if not progress["unattempted_replicates"]:
                print(f"Completed {scenario}, n={n}; total {manifest['successful_jobs']}/{plan['planned_replicate_jobs']}", flush=True)
    try:
        _atomic_reports(out, plan["replicates_per_cell"])
        if _file_records(source) != info["original_files"]:
            raise ValueError("original directory changed during recovery")
        if not failure and (manifest["successful_jobs"] != plan["planned_replicate_jobs"] or manifest["unattempted_jobs"]):
            raise ValueError("cannot mark an incomplete recovery complete")
        manifest["status"] = manifest["status"] if failure else "complete"
        manifest["completed_utc"] = datetime.now(timezone.utc).isoformat()
        manifest["output_hashes"] = [record for record in _file_records(out)
                                      if record["path"] != "run_manifest.json"]
    except Exception as exc:
        manifest["status"] = "reporting_failed"
        manifest["reporting_error"] = f"{type(exc).__name__}: {exc}"
        failure = True
    _write_json(out / "run_manifest.json", manifest)
    return int(failure)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-output", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    info = inspect_recovery(args.from_output, args.out)
    print(json.dumps({"status": "validated_recovery_plan", "original_directory": str(info["source"]),
                     "new_directory": str(info["output"]), "validated_successful_jobs": info["validated_jobs"],
                     "remaining_jobs": info["remaining_jobs"], "manifest_lag_jobs": info["manifest_lag_jobs"],
                     "source_hashes_verified": True, "original_files_unchanged": True,
                     "execution_requested": args.run}, indent=2), flush=True)
    return execute_recovery(info) if args.run else 0


if __name__ == "__main__":
    raise SystemExit(main())
