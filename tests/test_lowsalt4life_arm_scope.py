"""Selected-arm runs on altered copies of the public fixture."""

import json

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import analyze_activation_policy as activation
from application_lowsalt4life import compare_pooled, compare_recursive
from application_lowsalt4life.engagement_audit import load_engagement_audit


@pytest.mark.parametrize("cli", [activation, compare_pooled, compare_recursive])
def test_fixed_arm_run_ignores_an_adaptive_terminal_outcome_and_invalid_probability(cli, tmp_path, monkeypatch):
    raw = pd.read_csv(cli.SYNTHETIC_FIXTURE)
    raw.loc[raw["pid"].eq("P100") & raw["days_in_study"].eq(150), "app_open_value"] = np.nan
    source, out = tmp_path / "synthetic.csv", tmp_path / "result"
    raw.to_csv(source, index=False)
    monkeypatch.setattr(cli, "SYNTHETIC_FIXTURE", source)
    args = ["--input", str(source), "--out", str(out), "--synthetic-check",
            "--outcome", "engagement", "--invalid-prob-action", "error"]
    if cli is activation:
        args += ["--arm", "fixed"]
    assert cli.main(args) == 0
    audit = json.loads((out / "engagement_data_audit.json").read_text())
    assert "undefined_future_average_raw" in audit["blocking_issues"]
    assert audit["analysis_scope"]["status"] == "ok"


@pytest.mark.parametrize("arm,outcome,succeeds", [
    ("adaptive", "engagement", True),
    ("both", "engagement", False),
    ("fixed", "engagement", False),
    ("both", "sbp", True),
    ("fixed", "both", False),
])
def test_activation_preflight_respects_arms_and_outcomes(arm, outcome, succeeds, tmp_path):
    raw = pd.read_csv(activation.SYNTHETIC_FIXTURE)
    raw.loc[raw["pid"].eq("P200") & raw["days_in_study"].eq(150), "app_open_value"] = np.nan
    source, out = tmp_path / "synthetic.csv", tmp_path / "audit"
    raw.to_csv(source, index=False)
    status = activation.main(["--input", str(source), "--out", str(out), "--audit-only",
                              "--arm", arm, "--outcome", outcome])
    assert status == (0 if succeeds else 1)
    scope = json.loads((out / "engagement_data_audit.json").read_text())["analysis_scope"]
    assert scope["status"] == ("ok" if succeeds else "blocked")


def test_adaptive_only_run_still_checks_explicit_fixed_arm_counts(tmp_path, monkeypatch):
    raw = pd.read_csv(activation.SYNTHETIC_FIXTURE)
    raw.loc[raw["pid"].eq("P200") & raw["days_in_study"].eq(150), "app_open_value"] = np.nan
    source = tmp_path / "synthetic.csv"
    raw.to_csv(source, index=False)
    monkeypatch.setattr(activation, "SYNTHETIC_FIXTURE", source)
    args = ["--input", str(source), "--synthetic-check", "--arm", "adaptive",
            "--outcome", "engagement", "--invalid-prob-action", "drop",
            "--expect-primary-participants", "2", "--expect-primary-starts"]
    assert activation.main([*args, "12", "--out", str(tmp_path / "correct")]) == 0
    assert activation.main([*args, "13", "--out", str(tmp_path / "incorrect")]) == 1
    manifest = json.loads((tmp_path / "incorrect" / "activation_manifest.json").read_text())
    assert manifest["stage"] == "cohort_expectation"


@pytest.mark.parametrize("issue", ["missing_treatment_labels", "conflicting_treatment_labels", "missing_selected_arm"])
def test_arm_filter_preserves_allocation_checks(issue, tmp_path):
    raw = pd.read_csv(activation.SYNTHETIC_FIXTURE)
    if issue == "missing_treatment_labels":
        raw.loc[0, "treatment"] = None
    elif issue == "conflicting_treatment_labels":
        raw.loc[0, "pid"] = "P200"  # A fixed participant also has an adaptive record.
    else:
        raw = raw.loc[raw["treatment"].eq(activation.ARM_NAMES["adaptive"])]
    source = tmp_path / "synthetic.csv"
    raw.to_csv(source, index=False)
    audit = load_engagement_audit(source, treatments=(activation.ARM_NAMES["fixed"],))
    assert issue in audit["analysis_scope"]["blocking_issues"]
