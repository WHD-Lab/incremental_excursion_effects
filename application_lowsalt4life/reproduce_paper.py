"""Reproduce saved paper findings locally before an optional new comparison.

Freeze original scripts and aggregate references from a Git commit. No network
services are used, and no input fingerprint or participant data are exported.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import traceback

import numpy as np
import pandas as pd

from .replication_verification import HISTORICAL_FILENAMES, verify_replication


REPOSITORY = Path(__file__).resolve().parents[1]
FIXTURE = REPOSITORY / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv"
PAPER_REFERENCE = "b4f35a5b5f170d9f853000487d21fc7585923f6f"
HISTORICAL_SOURCES = (
    "application_lowsalt4life/__init__.py",
    "application_lowsalt4life/analysis.py",
    "application_lowsalt4life/analyze_engage_distal.py",
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="New or empty private run folder.")
    parser.add_argument("--reference-ref", default=PAPER_REFERENCE,
                        help="Frozen paper reference Git commit (hex SHA).")
    parser.add_argument("--then-compare", action="store_true",
                        help="Run the new comparison only if all historical outputs match.")
    parser.add_argument(
        "--outcome", choices=["engagement", "sbp", "both"], default="engagement",
        help="Outcome for the new comparison only; frozen historical replication "
             "still checks all original engagement and SBP artifacts.",
    )
    parser.add_argument(
        "--engagement-history", choices=["ordered", "completed", "previous"], default="ordered",
        help="Engagement history for the new comparison only; frozen historical "
             "replication is unchanged. Default: ordered visits, assuming each "
             "previous 30-minute engagement outcome is finalized before the next visit.",
    )
    parser.add_argument("--synthetic-check", action="store_true",
                        help="Only for the repository fixture; it cannot replicate real paper results.")
    return parser.parse_args(argv)


def _validate_paths(args: argparse.Namespace) -> None:
    args.input, args.out = args.input.resolve(), args.out.resolve()
    if not re.fullmatch(r"[0-9a-fA-F]{7,40}", args.reference_ref):
        raise ValueError("Use a hexadecimal Git commit for the paper reference.")
    if args.synthetic_check:
        if args.input != FIXTURE.resolve():
            raise ValueError("Synthetic-check mode requires the existing repository fixture.")
    elif args.input.is_relative_to(REPOSITORY) or args.out.is_relative_to(REPOSITORY):
        raise ValueError("Private input and output must be outside the repository.")
    if not args.input.is_file():
        raise ValueError("The selected input file does not exist.")
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        raise ValueError("Choose a new or empty output folder; existing results are preserved.")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_bytes(*args: str) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=REPOSITORY, check=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout


def _freeze_reference(reference: Path, commit: str) -> dict:
    resolved = _git_bytes("rev-parse", "--verify", commit + "^{commit}").decode().strip()
    source = reference / "source"
    outputs = reference / "outputs"
    source_hashes = {}
    for name in HISTORICAL_SOURCES:
        target = source / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(_git_bytes("show", resolved + ":" + name))
        source_hashes[name] = _sha256(target)
    outputs.mkdir(parents=True)
    for name in HISTORICAL_FILENAMES:
        path = "application_lowsalt4life/output/" + name
        (outputs / name).write_bytes(_git_bytes("show", resolved + ":" + path))
    environment = reference / "environment"
    environment.mkdir()
    for name in ("pyproject.toml", "uv.lock"):
        target = environment / name
        target.write_bytes(_git_bytes("show", resolved + ":" + name))
        source_hashes[name] = _sha256(target)
    return {"commit": resolved, "historical_source_sha256": source_hashes}


def _run_child(arguments: list[str], cwd: Path, log: Path) -> int:
    with log.open("w", encoding="utf-8") as handle:
        return subprocess.run(
            [sys.executable, *arguments], cwd=cwd,
            stdout=handle, stderr=subprocess.STDOUT, check=False,
        ).returncode


def _write_report(report: dict, out: Path) -> None:
    (out / "replication_report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    lines = [
        "LowSalt4Life historical replication", "",
        "Status: " + report["status"],
        "Reference commit: " + report["reference_commit"], "",
        "Every expected historical CSV, LaTeX table, plot-data file, and original",
        "manifest setting must match before the new analysis may start.",
        "Counts and text must match; numerical comparisons use the recorded tolerances.",
        "Reproduction does not resolve existing causal-target or inference qualifications.",
        "",
    ]
    for item in report.get("files", []):
        line = f"{item['file']}: {item['status']}"
        if item.get("validated_added_columns"):
            line += " (validated redundant display column: " + ", ".join(
                item["validated_added_columns"]
            ) + ")"
        if item.get("reason"):
            line += " (" + item["reason"] + ")"
        lines.append(line)
    if any(item.get("validated_added_columns") for item in report.get("files", [])):
        lines.extend([
            "",
            "The frozen writer appends Estimate (95% CI) to ten broad CSVs;",
            "the saved reference CSVs predate that redundant display column.",
            "Every original column is checked under the same rules, and the added",
            "column must exactly concatenate Estimate, a space, and 95% CI.",
            "Historical outputs are not rewritten; tolerances are unchanged.",
        ])
    lines.extend(["", "Review JSON details locally. Execution/error logs remain private."])
    (out / "REPLICATION_READ_ME.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_workflow(workflow: dict, out: Path) -> None:
    # Contains settings and aggregate verification only, never an input hash/path.
    (out / "replication_workflow.json").write_text(
        json.dumps(workflow, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        _validate_paths(args)
    except (OSError, ValueError) as exc:
        # Only locally authored validation strings are printed.
        print(str(exc) if isinstance(exc, ValueError) else "Could not access the selected paths.",
              file=sys.stderr)
        return 2
    try:
        args.out.mkdir(parents=True, exist_ok=True)
    except OSError:
        print("Could not create the selected private output folder.", file=sys.stderr)
        return 2
    workflow = {
        "schema_version": 1, "status": "preparing_reference",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "then_compare_requested": args.then_compare,
        "input_kind": "synthetic_fixture" if args.synthetic_check else "private_local_file",
        "input_privacy": "Input paths, names, fingerprints and participant records are not exported.",
        "software": {"python": sys.version.split()[0], "numpy": np.__version__,
                     "pandas": pd.__version__},
        "workflow_source_sha256": {
            name: hashlib.sha256((Path(__file__).parent / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for name in ("reproduce_paper.py", "replication_verification.py")
        },
        "historical_settings": {"seed": 20260702, "n_bootstrap_compatibility": 1000,
                                "policy_reference_probability": 0.8,
                                "policy_smoothing_width": 0.05, "invalid_prob_action": "drop"},
        "new_analysis_settings": {"engagement_history": args.engagement_history,
                                  "outcome": args.outcome},
        "new_analysis_status": "not_requested" if not args.then_compare else "not_started",
    }
    try:
        reference = args.out / "reference"
        workflow["reference"] = _freeze_reference(reference, args.reference_ref)
        # This fingerprint stays in memory and is never written to any report.
        input_fingerprint = _sha256(args.input)
        historical = args.out / "historical"
        code = _run_child([
            "-m", "application_lowsalt4life.analyze_engage_distal",
            "--input", str(args.input), "--out", str(historical),
            "--seed", "20260702", "--n-bootstrap", "1000",
            "--policy-reference-probability", "0.8", "--policy-smoothing-width", "0.05",
            "--invalid-prob-action", "drop",
        ], reference / "source", args.out / "historical_execution.log")
        if code != 0:
            workflow["status"] = "historical_run_failed"
            _write_workflow(workflow, args.out)
            print("Historical run failed; inspect historical_execution.log locally. New analysis was not started.",
                  file=sys.stderr)
            return 1
        workflow["input_unchanged_during_workflow"] = _sha256(args.input) == input_fingerprint
        if not workflow["input_unchanged_during_workflow"]:
            workflow["status"] = "input_changed"
            _write_workflow(workflow, args.out)
            print("The local input changed during replication. New analysis was not started.", file=sys.stderr)
            return 1
        report = verify_replication(historical, reference / "outputs")
        report["reference_commit"] = workflow["reference"]["commit"]
        _write_report(report, args.out)
        workflow["replication_status"] = report["status"]
        if report["status"] != "matched":
            workflow["status"] = "replication_mismatch"
            _write_workflow(workflow, args.out)
            print("Historical replication did not match all saved outputs. Review REPLICATION_READ_ME.txt; new analysis was not started.",
                  file=sys.stderr)
            return 1
        workflow["status"] = "historical_replicated"
        print("Historical replication PASSED: all 37 saved paper artifacts match.")
        if not args.then_compare:
            _write_workflow(workflow, args.out)
            return 0
        if _sha256(args.input) != input_fingerprint:
            workflow.update(status="input_changed", input_unchanged_during_workflow=False)
            _write_workflow(workflow, args.out)
            print("The local input changed before comparison; no new analysis was started.", file=sys.stderr)
            return 1
        workflow["new_analysis_status"] = "running"
        new_args = [
            "-m", "application_lowsalt4life.compare_efficiency",
            "--input", str(args.input), "--out", str(args.out / "efficiency"),
            "--seed", "20260702", "--outer-folds", "5", "--inner-folds", "3",
            "--ridge", "1e-6", "--policy-reference-probability", "0.8",
            "--policy-smoothing-width", "0.05", "--invalid-prob-action", "drop",
            "--engagement-history", args.engagement_history,
            "--outcome", args.outcome,
        ]
        if args.synthetic_check:
            new_args.append("--synthetic-check")
        code = _run_child(new_args, REPOSITORY, args.out / "comparison_execution.log")
        workflow["input_unchanged_during_workflow"] = _sha256(args.input) == input_fingerprint
        complete = args.out / "efficiency/efficiency_manifest.json"
        new_complete = (
            code == 0 and complete.is_file()
            and json.loads(complete.read_text(encoding="utf-8")).get("status") == "complete"
        )
        if new_complete and workflow["input_unchanged_during_workflow"]:
            workflow.update(status="complete", new_analysis_status="complete")
            _write_workflow(workflow, args.out)
            print("New efficiency comparison completed after verified historical replication.")
            return 0
        workflow.update(status="historical_replicated_new_analysis_stopped",
                        new_analysis_status="failed" if code else "incomplete")
        _write_workflow(workflow, args.out)
        print("Historical replication PASSED, but the new comparison stopped. Inspect its local audit/logs; do not change the sample merely to proceed.",
              file=sys.stderr)
        return 1
    except Exception:
        (args.out / "workflow_error.log").write_text(traceback.format_exc(), encoding="utf-8")
        already_replicated = workflow.get("replication_status") == "matched"
        workflow["status"] = "historical_replicated_new_analysis_stopped" if already_replicated else "failed"
        if already_replicated:
            workflow["new_analysis_status"] = "failed"
        _write_workflow(workflow, args.out)
        prefix = "Historical replication PASSED, but the new analysis stopped." if already_replicated else "Workflow stopped."
        print(prefix + " Inspect workflow_error.log locally; do not share unreviewed logs.",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
