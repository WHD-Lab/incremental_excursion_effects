"""Exercise the replication gate with saved public aggregates and fixture copies.

Child-process mocks test sequencing, not scientific replication of private data.
"""

import json
from pathlib import Path
import shutil

import pandas as pd
import pytest

from application_lowsalt4life import reproduce_paper as pipeline
from application_lowsalt4life.replication_verification import HISTORICAL_FILENAMES


def _arguments(tmp_path, *extra):
    source = tmp_path / "artificial_input.csv"
    source.write_bytes(pipeline.FIXTURE.read_bytes())
    return ["--input", str(source), "--out", str(tmp_path / "run"), *extra]


def _copy_public_reference(arguments, cwd):
    output = Path(arguments[arguments.index("--out") + 1])
    output.mkdir()
    reference = cwd.parent / "outputs"
    for name in HISTORICAL_FILENAMES:
        shutil.copyfile(reference / name, output / name)
    return output


def test_replication_uses_frozen_original_code_and_stops_after_match_by_default(tmp_path, monkeypatch):
    calls = []

    def child(arguments, cwd, log):
        calls.append(arguments)
        assert arguments[1] == "application_lowsalt4life.analyze_engage_distal"
        assert cwd == tmp_path / "run/reference/source"
        original = (cwd / "application_lowsalt4life/analyze_engage_distal.py").read_text()
        assert "load_engagement_audit" not in original
        assert arguments[arguments.index("--seed") + 1] == "20260702"
        assert arguments[arguments.index("--invalid-prob-action") + 1] == "drop"
        assert "--engagement-history" not in arguments
        assert "--outcome" not in arguments
        _copy_public_reference(arguments, cwd)
        return 0

    monkeypatch.setattr(pipeline, "_run_child", child)
    assert pipeline.main(_arguments(tmp_path)) == 0
    assert len(calls) == 1
    out = tmp_path / "run"
    report = json.loads((out / "replication_report.json").read_text())
    workflow = json.loads((out / "replication_workflow.json").read_text())
    assert report["status"] == "matched"
    assert report["summary"]["files_checked"] == 37
    assert workflow["status"] == "historical_replicated"
    assert workflow["new_analysis_status"] == "not_requested"
    assert workflow["input_unchanged_during_workflow"]
    text = (out / "replication_workflow.json").read_text()
    assert "artificial_input.csv" not in text and str(tmp_path) not in text
    assert "input_fingerprint" not in text


def test_new_analysis_starts_only_after_all_saved_outputs_match(tmp_path, monkeypatch):
    calls = []

    def child(arguments, cwd, log):
        calls.append(arguments[1])
        if len(calls) == 1:
            _copy_public_reference(arguments, cwd)
        else:
            assert arguments[1] == "application_lowsalt4life.compare_efficiency"
            assert (tmp_path / "run/replication_report.json").exists()
            assert arguments[arguments.index("--seed") + 1] == "20260702"
            assert arguments[arguments.index("--invalid-prob-action") + 1] == "drop"
            assert arguments[arguments.index("--engagement-history") + 1] == "completed"
            assert arguments[arguments.index("--outcome") + 1] == "both"
            output = Path(arguments[arguments.index("--out") + 1])
            output.mkdir()
            (output / "efficiency_manifest.json").write_text('{"status":"complete"}')
        return 0

    monkeypatch.setattr(pipeline, "_run_child", child)
    assert pipeline.main(_arguments(tmp_path, "--then-compare", "--outcome", "both")) == 0
    assert len(calls) == 2
    workflow = json.loads((tmp_path / "run/replication_workflow.json").read_text())
    assert workflow["status"] == "complete"
    assert workflow["replication_status"] == "matched"


@pytest.mark.parametrize("failure", ["historical_error", "numeric_mismatch", "input_changed"])
def test_historical_failure_mismatch_or_changed_input_prevents_new_analysis(
    tmp_path, monkeypatch, failure
):
    calls = []
    arguments = _arguments(tmp_path, "--then-compare")

    def child(args, cwd, log):
        calls.append(args)
        assert len(calls) == 1
        if failure == "historical_error":
            return 1
        output = _copy_public_reference(args, cwd)
        if failure == "numeric_mismatch":
            path = output / "lowsalt4life_all_estimates.csv"
            frame = pd.read_csv(path)
            frame.loc[0, "estimate"] += 1
            frame.to_csv(path, index=False)
        else:
            source = Path(arguments[arguments.index("--input") + 1])
            source.write_bytes(source.read_bytes() + b"\n")
        return 0

    monkeypatch.setattr(pipeline, "_run_child", child)
    assert pipeline.main(arguments) == 1
    assert len(calls) == 1
    workflow = json.loads((tmp_path / "run/replication_workflow.json").read_text())
    assert workflow["new_analysis_status"] == "not_started"
    assert workflow["status"] == {
        "historical_error": "historical_run_failed",
        "numeric_mismatch": "replication_mismatch",
        "input_changed": "input_changed",
    }[failure]


def test_new_comparison_failure_preserves_successful_replication(tmp_path, monkeypatch):
    calls = []

    def child(args, cwd, log):
        calls.append(args)
        if len(calls) == 1:
            _copy_public_reference(args, cwd)
            return 0
        return 1

    monkeypatch.setattr(pipeline, "_run_child", child)
    assert pipeline.main(_arguments(tmp_path, "--then-compare")) == 1
    workflow = json.loads((tmp_path / "run/replication_workflow.json").read_text())
    assert workflow["status"] == "historical_replicated_new_analysis_stopped"
    assert workflow["replication_status"] == "matched"
    assert json.loads((tmp_path / "run/replication_report.json").read_text())["status"] == "matched"


def test_existing_output_is_preserved_before_any_reference_or_input_read(tmp_path, monkeypatch):
    args = _arguments(tmp_path)
    out = tmp_path / "run"
    out.mkdir()
    marker = out / "existing.txt"
    marker.write_text("preserve")

    def forbidden(*args, **kwargs):
        pytest.fail("Existing output validation must happen before reading/fitting.")

    monkeypatch.setattr(pipeline, "_freeze_reference", forbidden)
    assert pipeline.main(args) == 2
    assert marker.read_text() == "preserve"


def test_repository_private_paths_fail_without_analysis(tmp_path, monkeypatch):
    args = _arguments(tmp_path)
    monkeypatch.setattr(pipeline, "REPOSITORY", tmp_path)
    assert pipeline.main(args) == 2
    assert not (tmp_path / "run").exists()


def test_unavailable_reference_cannot_start_analysis(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("An unavailable frozen reference must stop before analysis.")

    monkeypatch.setattr(pipeline, "_run_child", forbidden)
    assert pipeline.main(_arguments(tmp_path, "--reference-ref", "0" * 40)) == 1
    workflow = json.loads((tmp_path / "run/replication_workflow.json").read_text())
    assert workflow["status"] == "failed"


def test_exception_in_new_stage_does_not_erase_verified_replication(tmp_path, monkeypatch):
    calls = []

    def child(args, cwd, log):
        calls.append(args)
        if len(calls) == 1:
            _copy_public_reference(args, cwd)
            return 0
        raise OSError("Artificial child execution failure.")

    monkeypatch.setattr(pipeline, "_run_child", child)
    assert pipeline.main(_arguments(tmp_path, "--then-compare")) == 1
    workflow = json.loads((tmp_path / "run/replication_workflow.json").read_text())
    assert workflow["status"] == "historical_replicated_new_analysis_stopped"
    assert workflow["replication_status"] == "matched"
    assert workflow["new_analysis_status"] == "failed"


def test_readme_explains_validated_display_column_and_mismatch_reason(tmp_path):
    report = {
        "status": "mismatch", "reference_commit": pipeline.PAPER_REFERENCE,
        "files": [
            {"file": "lowsalt4life_table_main.csv", "status": "numeric_match",
             "validated_added_columns": ["Estimate (95% CI)"]},
            {"file": "lowsalt4life_table_message_type.csv", "status": "mismatch",
             "reason": "shape_or_column_order"},
        ],
    }
    pipeline._write_report(report, tmp_path)
    readme = (tmp_path / "REPLICATION_READ_ME.txt").read_text()
    assert "validated redundant display column: Estimate (95% CI)" in readme
    assert "(shape_or_column_order)" in readme
    assert "Every original column is checked under the same rules" in readme
    assert "tolerances are unchanged" in readme
