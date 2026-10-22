"""Outcome selection, isolated failures and privacy using the artificial fixture."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import compare_efficiency as cli


REPOSITORY = Path(__file__).resolve().parents[1]
FIXTURE = cli.SYNTHETIC_FIXTURE


def _manifest(path):
    result = json.loads(path.read_text())
    for name, expected in result["output_sha256"].items():
        assert hashlib.sha256((path.parent / name).read_bytes()).hexdigest() == expected
    return result


def _fixture_args(tmp_path, outcome):
    return ["--input", str(FIXTURE), "--out", str(tmp_path / "run"),
            "--outcome", outcome, "--invalid-prob-action", "drop", "--synthetic-check"]


def _private_artificial_args(tmp_path, *, missing_sbp=False, missing_final_engagement=False,
                             missing_sbp_column=False):
    raw = pd.read_csv(FIXTURE)
    raw = raw.loc[raw.treatment.eq("App + JITAI")].copy()
    raw = pd.concat([raw.assign(pid=raw.pid.astype(str) + f"_copy{i}")
                     for i in range(3)], ignore_index=True)
    if missing_sbp:
        raw["last_sbp"] = raw["last_sbp"].astype(float)
        raw.loc[raw.pid.eq("P200_copy0"), "last_sbp"] = np.nan
    if missing_final_engagement:
        raw["app_open_value"] = raw["app_open_value"].astype(float)
        raw.loc[raw.pid.eq("P200_copy0") & raw.days_in_study.eq(150), "app_open_value"] = np.nan
    if missing_sbp_column:
        raw = raw.drop(columns="last_sbp")
    source = tmp_path / "artificial.csv"
    raw.to_csv(source, index=False)
    return ["--input", str(source), "--out", str(tmp_path / "run"), "--outcome", "both",
            "--outer-folds", "2", "--inner-folds", "2", "--seed", "701"]


def test_both_outcomes_complete_with_common_folds_distinct_manifests_and_combined_table(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("The new comparison must not fit the historical full-extract BP residualizer.")
    monkeypatch.setattr(cli.analysis, "baseline_adjusted_utility", forbidden)
    assert cli.main(_fixture_args(tmp_path, "both")) == 0
    out = tmp_path / "run"
    root = _manifest(out / "efficiency_manifest.json")
    assert root["status"] == "complete" and root["common_participant_folds"] is True
    combined = pd.read_csv(out / "outcome_comparison.csv")
    assert len(combined) == 18
    assert set(combined.outcome) == {"engagement", "sbp"}
    assert combined.groupby(["outcome", "phase"]).size().eq(3).all()
    for outcome, code in cli.OUTCOME_CODES.items():
        manifest = _manifest(out / outcome / "efficiency_manifest.json")
        assert manifest["status"] == "complete"
        assert manifest["settings"]["outcome"] == outcome
        assert manifest["analysis"]["outcome_code"] == code
        assert manifest["analysis"]["n_primary_starts"] == 12
        table = pd.read_csv(out / outcome / "efficiency_estimates.csv")
        if outcome == "sbp":
            assert table.family.eq("full_utility").all()
            assert (out / outcome / "SBP_DATA_AUDIT.txt").is_file()
        for path in (out / outcome).glob("*.csv"):
            assert not {"pid", "participant_id", "numerator", "denominator", "coefficients"}.intersection(
                pd.read_csv(path).columns
            )
    for path in out.rglob("*.json"):
        text = path.read_text()
        assert str(FIXTURE) not in text
        assert not any(pid in text for pid in ("P100", "P101", "P200", "P201"))


def test_sbp_selection_writes_only_sbp_and_does_not_create_engagement_folder(tmp_path):
    assert cli.main(_fixture_args(tmp_path, "sbp")) == 0
    out = tmp_path / "run"
    manifest = _manifest(out / "efficiency_manifest.json")
    assert manifest["analysis"]["outcome_code"] == "sbp_improvement_10mmhg"
    assert not (out / "engagement").exists()
    audit = json.loads((out / "sbp_data_audit.json").read_text())
    assert audit["status"] == "ok"
    assert audit["sample"] == "retained_after_explicit_probability_filter"


def test_missing_sbp_stops_only_sbp_and_preserves_complete_engagement(tmp_path):
    assert cli.main(_private_artificial_args(tmp_path, missing_sbp=True)) == 1
    out = tmp_path / "run"
    manifest = _manifest(out / "efficiency_manifest.json")
    assert manifest["status"] == "partial"
    assert manifest["outcomes"]["engagement"]["status"] == "complete"
    assert manifest["outcomes"]["sbp"]["status"] == "failed"
    assert not (out / "sbp/efficiency_manifest.json").exists()
    assert json.loads((out / "sbp/sbp_data_audit.json").read_text())["status"] == "blocked"
    assert not any(name.endswith(".log") for name in manifest["output_sha256"])
    assert set(pd.read_csv(out / "outcome_comparison.csv").outcome) == {"engagement"}


def test_undefined_future_engagement_does_not_block_valid_distal_sbp(tmp_path):
    assert cli.main(_private_artificial_args(tmp_path, missing_final_engagement=True)) == 1
    out = tmp_path / "run"
    manifest = _manifest(out / "efficiency_manifest.json")
    assert manifest["status"] == "partial"
    assert manifest["outcomes"]["engagement"]["status"] == "failed"
    assert manifest["outcomes"]["sbp"]["status"] == "complete"
    sbp = _manifest(out / "sbp/efficiency_manifest.json")
    audit = sbp["analysis"]["engagement_data_audit"]
    assert not audit["blocking_issues_relevant_to_selected_outcome"]
    assert "undefined_future_average_raw" in audit["engagement_utility_issues_inapplicable_to_sbp"]
    assert sbp["analysis"]["n_primary_starts"] == 36


def test_absent_sbp_column_blocks_only_sbp_and_preserves_engagement(tmp_path):
    assert cli.main(_private_artificial_args(tmp_path, missing_sbp_column=True)) == 1
    out = tmp_path / "run"
    manifest = _manifest(out / "efficiency_manifest.json")
    assert manifest["status"] == "partial"
    assert manifest["outcomes"]["engagement"]["status"] == "complete"
    assert manifest["outcomes"]["sbp"]["status"] == "failed"
    audit = json.loads((out / "sbp/sbp_data_audit.json").read_text())
    assert audit["raw_before_probability_filter"]["missing_required_columns"] == ["last_sbp"]
    assert audit["counts"]["n_nonfinite_last_sbp_rows"] == 36


def test_sbp_audit_only_does_not_prepare_or_fit_any_outcome(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Audit-only mode must not prepare outcomes or fit models.")
    monkeypatch.setattr(cli, "prepare_data", forbidden)
    monkeypatch.setattr(cli, "run_comparison", forbidden)
    assert cli.main([*_fixture_args(tmp_path, "both"), "--audit-only"]) == 0
    out = tmp_path / "run"
    assert (out / "sbp_data_audit.json").is_file()
    assert not (out / "efficiency_manifest.json").exists()


def test_engagement_nested_fit_aggregates_are_unchanged_from_published_history_fix(tmp_path):
    reference = "42c33ad2a44e851cec58eb8970ba4237ed3d6eae"
    available = subprocess.run(["git", "cat-file", "-e", reference], cwd=REPOSITORY,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if available.returncode:
        pytest.skip("Published reference commit is unavailable in this checkout.")
    frozen = tmp_path / "reference"
    for name in ("__init__.py", "analysis.py", "efficiency_comparison.py"):
        target = frozen / "application_lowsalt4life" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output([
            "git", "show", reference + ":application_lowsalt4life/" + name,
        ], cwd=REPOSITORY))
    script = '''
import sys
from pathlib import Path
import pandas as pd
from application_lowsalt4life.analysis import prepare_analysis_frame
from application_lowsalt4life.efficiency_comparison import run_comparison
raw=pd.read_csv(sys.argv[1])
raw=raw.loc[raw.treatment.eq("App + JITAI")].copy()
raw=pd.concat([raw.assign(pid=raw.pid.astype(str)+f"_copy{i}") for i in range(4)],ignore_index=True)
prepared=prepare_analysis_frame(raw,.8,.05,"error")
result=run_comparison(prepared,seed=701,outer_folds=2,inner_folds=2)
out=Path(sys.argv[2]); out.mkdir()
for name in ("estimates","paired_differences","calibration_diagnostics","future_score_diagnostics"):
    result[name].to_csv(out/(name+".csv"),index=False)
'''
    outputs = []
    for label, cwd in (("old", frozen), ("new", REPOSITORY)):
        output = tmp_path / label
        subprocess.run([sys.executable, "-c", script, str(FIXTURE), str(output)],
                       cwd=cwd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        outputs.append(output)
    for path in outputs[0].glob("*.csv"):
        assert path.read_bytes() == (outputs[1] / path.name).read_bytes()
