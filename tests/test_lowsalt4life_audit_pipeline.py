"""Check that local preflight audits run before any estimator is fitted."""

import json
from pathlib import Path
import sys

import pandas as pd
import pytest

from application_lowsalt4life import analyze_engage_distal as historical
from application_lowsalt4life import compare_efficiency as comparison


FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv"
)


def no_fit(*args, **kwargs):
    pytest.fail("The data audit must run before preparation or estimation.")


def test_comparison_audit_only_uses_original_rows_without_fitting(tmp_path, monkeypatch):
    monkeypatch.setattr(comparison, "prepare_data", no_fit)
    monkeypatch.setattr(comparison, "run_comparison", no_fit)
    out = tmp_path / "audit"
    assert comparison.main([
        "--input", str(FIXTURE), "--out", str(out),
        "--synthetic-check", "--audit-only",
    ]) == 0
    assert {p.name for p in out.iterdir()} == {
        "engagement_data_audit.json", "ENGAGEMENT_DATA_AUDIT.txt",
    }
    report = json.loads((out / "engagement_data_audit.json").read_text())
    assert report["counts"]["n_rows"] == 25
    assert report["counts"]["n_invalid_probabilities"] == 1
    assert report["future_averages"]["valid_probability"]["n_starts"] == 24
    assert report["completeness_status"] == "unverified"


def test_historical_audit_only_also_precedes_data_preparation(tmp_path, monkeypatch):
    monkeypatch.setattr(historical, "prepare_data", no_fit)
    out = tmp_path / "historical_audit"
    monkeypatch.setattr(sys, "argv", [
        "analyze_engage_distal", "--input", str(FIXTURE),
        "--out", str(out), "--audit-only",
    ])
    historical.main()
    report = json.loads((out / "engagement_data_audit.json").read_text())
    assert report["counts"]["n_rows"] == 25
    assert report["completeness_status"] == "unverified"
    assert not (out / "lowsalt4life_run_manifest.json").exists()


@pytest.mark.parametrize("runner", ["historical", "comparison"])
def test_reused_randomization_ids_pass_audit_in_both_runners(tmp_path, monkeypatch, runner):
    raw = pd.read_csv(FIXTURE)
    raw["rand_id"] = 1
    source = tmp_path / "artificial_fixture_copy.csv"
    raw.to_csv(source, index=False)
    out = tmp_path / runner
    argv = ["--input", str(source), "--out", str(out), "--audit-only"]
    if runner == "comparison":
        monkeypatch.setattr(comparison, "REPOSITORY", tmp_path / "repository")
        monkeypatch.setattr(comparison, "prepare_data", no_fit)
        assert comparison.main(argv) == 0
    else:
        monkeypatch.setattr(historical, "prepare_data", no_fit)
        monkeypatch.setattr(sys, "argv", ["analyze_engage_distal", *argv])
        historical.main()
    report = json.loads((out / "engagement_data_audit.json").read_text())
    assert report["status"] == "ok"
    assert "reused_randomization_ids" in report["warnings"]
    assert report["counts"]["n_reused_randomization_id_rows"] == 24
    assert report["counts"]["n_identical_input_records"] == 0


@pytest.mark.parametrize("runner", ["historical", "comparison"])
def test_trailing_missing_engagement_stops_both_runners_before_fitting(
    tmp_path, monkeypatch, capsys, runner
):
    raw = pd.read_csv(FIXTURE)
    index = raw.index[raw["pid"].eq("P100")][-1]
    raw.loc[index, "app_open_value"] = float("nan")
    source = tmp_path / "artificial_fixture_copy.csv"
    raw.to_csv(source, index=False)
    out = tmp_path / runner
    argv = ["--input", str(source), "--out", str(out), "--invalid-prob-action", "drop"]
    if runner == "comparison":
        monkeypatch.setattr(comparison, "REPOSITORY", tmp_path / "repository")
        monkeypatch.setattr(comparison, "prepare_data", no_fit)
        assert comparison.main(argv) == 1
    else:
        monkeypatch.setattr(historical, "prepare_data", no_fit)
        monkeypatch.setattr(sys, "argv", ["analyze_engage_distal", *argv])
        with pytest.raises(SystemExit, match="blocking issues"):
            historical.main()
    report = json.loads((out / "engagement_data_audit.json").read_text())
    assert "undefined_future_average_raw" in report["blocking_issues"]
    assert {p.name for p in out.iterdir()} == {
        "engagement_data_audit.json", "ENGAGEMENT_DATA_AUDIT.txt",
    }
    output = capsys.readouterr()
    assert "P100" not in output.out + output.err
    assert str(source) not in output.out + output.err
