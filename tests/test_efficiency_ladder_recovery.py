"""Deterministic checkpoint tables and mocks; no generated study data."""
import json
from pathlib import Path

import pytest

from simulation_study import recover_efficiency_ladder as recovery


def fixed_job(cell, replicate, seed, truth):
    context = recovery._context(cell, replicate, seed)
    stats = {key: 1. for key in recovery.STATISTICS}
    stats.update(truth=truth, estimate=truth + (replicate - .5) * .01,
                 se=1 / cell["n"] ** .5, contribution_sd=1.)
    return {"replicates": [{**context, **stats, "estimator": method, "status": "ok",
                            "error": "", "covered": 1} for method in recovery.benchmark.METHODS],
            "computation": {**context, "status": "ok", "error": "", "replicate_total_seconds": .1},
            "fold_diagnostics": [{**context, "stage": "fixed_mock", "q_fit_seconds": 0.}]}


def original_output(tmp_path, monkeypatch, completed=3, lag=1):
    source = tmp_path / "original"
    source.mkdir()
    plan = recovery.benchmark.build_plan(replicates=2, output=source)
    exact = {name: {"theta": 2., "efficient_variance": 1.} for name in recovery.benchmark.SCENARIO_CODES}
    monkeypatch.setattr(recovery.benchmark, "exact_diagnostics_for_plan", lambda plan: exact)
    manifest = {**plan, "status": "running", "failed_jobs": 0,
                "successful_jobs": completed - lag, "unattempted_jobs": 12 - completed + lag,
                "sources": recovery.benchmark._source_records()}
    (source / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (source / "oracle_design.json").write_text(json.dumps(exact), encoding="utf-8")
    (source / "run_manifest.json.pending").write_text("preserve pending file", encoding="utf-8")
    lines = []
    for cell, replicate in list(recovery._jobs(plan))[:completed]:
        lines.append(json.dumps(fixed_job(cell, replicate, plan["seed"], 2.)))
    (source / "checkpoint.jsonl").write_bytes(("\r\n".join(lines) + "\r\n").encode())
    return source, tmp_path / "recovered", plan


def forbidden(*args, **kwargs):
    raise AssertionError("dry run must not execute or write")


def test_realistic_lag_is_reconciled_without_writing_or_running(tmp_path, monkeypatch, capsys):
    source, output, _ = original_output(tmp_path, monkeypatch)
    before = recovery._file_records(source)
    monkeypatch.setattr(recovery, "execute_recovery", forbidden)
    monkeypatch.setattr(recovery.benchmark, "run_replicate", forbidden)
    monkeypatch.setattr(recovery.benchmark, "generate_dataset", forbidden)
    assert recovery.main(["--from-output", str(source), "--out", str(output)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["validated_successful_jobs"] == 3
    assert result["remaining_jobs"] == 9
    assert result["manifest_lag_jobs"] == 1
    assert not output.exists()
    assert recovery._file_records(source) == before


def test_recovery_executes_only_missing_jobs_and_preserves_bytes(tmp_path, monkeypatch):
    source, output, plan = original_output(tmp_path, monkeypatch)
    prefix = (source / "checkpoint.jsonl").read_bytes()
    before = recovery._file_records(source)
    calls = []
    def fake_run(scenario, n, replicate, *, cfg, seed, truth):
        calls.append((scenario, n, replicate, seed))
        cell = next(c for c in plan["cells"] if c["scenario"] == scenario and c["n"] == n)
        return fixed_job(cell, replicate, seed, truth)
    monkeypatch.setattr(recovery.benchmark, "run_replicate", fake_run)
    monkeypatch.setattr(recovery.benchmark, "generate_dataset", forbidden)
    info = recovery.inspect_recovery(source, output)
    assert recovery.execute_recovery(info) == 0
    expected = [(c["scenario"], c["n"], r, plan["seed"]) for c, r in list(recovery._jobs(plan))[3:]]
    assert calls == expected
    assert (output / "checkpoint.jsonl").read_bytes().startswith(prefix)
    assert recovery._file_records(source) == before
    manifest = recovery._read_json(output / "run_manifest.json")
    assert manifest["status"] == "complete"
    assert manifest["successful_jobs"] == 12
    assert manifest["unattempted_jobs"] == manifest["failed_jobs"] == 0
    assert manifest["recovery"]["reconciled_flushed_jobs"] == 1
    assert manifest["sources"] == recovery.benchmark._source_records()
    assert all((output / name).is_file() for name in recovery.REPORT_NAMES)
    assert all(p["status"] == "complete" for p in manifest["cell_progress"].values())


@pytest.mark.parametrize("corruption", ["seed", "missing_method", "nonfinite", "failed", "truth", "order", "partial"])
def test_bad_checkpoint_refused(tmp_path, monkeypatch, corruption):
    source, output, _ = original_output(tmp_path, monkeypatch)
    checkpoint = source / "checkpoint.jsonl"
    jobs = [json.loads(line) for line in checkpoint.read_text().splitlines()]
    row = jobs[0]["replicates"][0]
    if corruption == "seed":
        row["seed"] += 1
    elif corruption == "missing_method":
        jobs[0]["replicates"].pop()
    elif corruption == "nonfinite":
        row["estimate"] = float("nan")
    elif corruption == "failed":
        row["status"] = "failed"
    elif corruption == "truth":
        row["truth"] += 1
    elif corruption == "order":
        jobs[0], jobs[1] = jobs[1], jobs[0]
    content = "\n".join(json.dumps(job) for job in jobs) + ("" if corruption == "partial" else "\n")
    checkpoint.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        recovery.inspect_recovery(source, output)
    assert not output.exists()


@pytest.mark.parametrize("field,value", [("status", "complete"), ("failed_jobs", 1),
                                         ("seed", 2), ("successful_jobs", 0), ("sources", [])])
def test_changed_manifest_refused(tmp_path, monkeypatch, field, value):
    source, output, _ = original_output(tmp_path, monkeypatch)
    path = source / "run_manifest.json"
    manifest = recovery._read_json(path)
    manifest[field] = value
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError):
        recovery.inspect_recovery(source, output)


def test_transient_sharing_violation_retries_boundedly(tmp_path, monkeypatch):
    source, destination = tmp_path / "pending", tmp_path / "manifest"
    source.write_text("retained")
    real_replace = Path.replace
    calls, sleeps = [], []
    def flaky(path, target):
        calls.append(target)
        if len(calls) < 3:
            raise PermissionError("temporary reader lock")
        return real_replace(path, target)
    monkeypatch.setattr(Path, "replace", flaky)
    monkeypatch.setattr(recovery.time, "sleep", sleeps.append)
    recovery._replace_with_retry(source, destination)
    assert destination.read_text() == "retained"
    assert sleeps == [.05, .1]


def test_persistent_lock_retains_pending_data(tmp_path, monkeypatch):
    source, destination = tmp_path / "pending", tmp_path / "manifest"
    source.write_text("retained")
    calls = []
    def locked(*args):
        calls.append(1)
        raise PermissionError("persistent lock")
    monkeypatch.setattr(Path, "replace", locked)
    monkeypatch.setattr(recovery.time, "sleep", lambda seconds: None)
    with pytest.raises(PermissionError):
        recovery._replace_with_retry(source, destination)
    assert len(calls) == 8
    assert source.read_text() == "retained"


def test_failed_missing_job_retained_and_execution_stops(tmp_path, monkeypatch):
    source, output, _ = original_output(tmp_path, monkeypatch)
    calls = []
    def failed(*args, **kwargs):
        calls.append(args)
        raise ValueError("deterministic failure fixture")
    monkeypatch.setattr(recovery.benchmark, "run_replicate", failed)
    assert recovery.execute_recovery(recovery.inspect_recovery(source, output)) == 1
    manifest = recovery._read_json(output / "run_manifest.json")
    assert len(calls) == 1
    assert manifest["status"] == "failed"
    assert manifest["successful_jobs"] == 3
    assert manifest["failed_jobs"] == 1
    assert manifest["unattempted_jobs"] == 8
    last = json.loads((output / "checkpoint.jsonl").read_text().splitlines()[-1])
    assert len(last["replicates"]) == 8
    assert all(row["status"] == "failed" for row in last["replicates"])


def test_original_mutation_after_inspection_refused(tmp_path, monkeypatch):
    source, output, _ = original_output(tmp_path, monkeypatch)
    info = recovery.inspect_recovery(source, output)
    (source / "extra.txt").write_text("writer still active")
    with pytest.raises(ValueError, match="changed after"):
        recovery.execute_recovery(info)
    assert not output.exists()
