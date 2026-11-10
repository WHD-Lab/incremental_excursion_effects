"""Private-run adapter checks using only the existing artificial fixture."""

from pathlib import Path
from copy import deepcopy
import hashlib
import json
import zipfile

import pandas as pd
import numpy as np
import pytest

from application_lowsalt4life import compare_pooled as cli


FIXTURE = cli.SYNTHETIC_FIXTURE


def fixture_args(out: Path) -> list[str]:
    return ["--input", str(FIXTURE), "--out", str(out), "--synthetic-check",
            "--invalid-prob-action", "drop"]


def test_defaults_match_prespecified_ordered_pooled_analysis():
    args = cli.parse_args(["--input", "unused.csv", "--out", "unused"])
    assert (args.seed, args.outer_folds, args.inner_folds, args.ridge) == (20260702, 5, 3, 1e-6)
    assert args.outcome == "both"
    assert args.engagement_history == "ordered"
    assert args.invalid_prob_action == "error"
    assert args.expect_primary_participants is None
    assert args.expect_primary_starts is None


@pytest.mark.parametrize("option", ["--expect-primary-participants", "--expect-primary-starts"])
@pytest.mark.parametrize("value", ["0", "-1"])
def test_expected_counts_must_be_positive(option, value):
    with pytest.raises(SystemExit):
        cli.parse_args(["--input", "unused.csv", "--out", "unused", option, value])


def test_nonempty_output_is_preserved_before_any_data_read(tmp_path, monkeypatch):
    out = tmp_path / "existing"
    out.mkdir()
    marker = out / "existing.txt"
    marker.write_text("keep existing results")
    monkeypatch.setattr(cli, "load_engagement_audit", lambda *a: pytest.fail("Do not read inputs before path validation."))
    assert cli.main(fixture_args(out)) == 2
    assert marker.read_text() == "keep existing results"
    assert list(out.iterdir()) == [marker]


@pytest.mark.parametrize("location", ["input", "output"])
def test_private_repository_locations_are_rejected_before_read(tmp_path, monkeypatch, location):
    repository = tmp_path / "repository"
    repository.mkdir()
    monkeypatch.setattr(cli, "REPOSITORY", repository)
    source = (repository if location == "input" else tmp_path) / "artificial.csv"
    source.write_bytes(FIXTURE.read_bytes())
    out = (repository if location == "output" else tmp_path) / "result"
    monkeypatch.setattr(cli, "load_engagement_audit", lambda *a: pytest.fail("Do not read private data."))
    assert cli.main(["--input", str(source), "--out", str(out)]) == 2
    assert not out.exists()


def test_synthetic_flag_rejects_another_file_even_with_identical_bytes(tmp_path, monkeypatch):
    source = tmp_path / "copy.csv"
    source.write_bytes(FIXTURE.read_bytes())
    out = tmp_path / "result"
    monkeypatch.setattr(cli, "load_engagement_audit", lambda *a: pytest.fail("The synthetic gate must run first."))
    assert cli.main(["--input", str(source), "--out", str(out), "--synthetic-check"]) == 2
    assert not out.exists()


@pytest.mark.parametrize("option,value", [("--expect-primary-participants", "3"), ("--expect-primary-starts", "13")])
def test_changed_retained_counts_stop_before_any_core_fit(tmp_path, monkeypatch, option, value):
    out = tmp_path / "result"
    monkeypatch.setattr(cli, "_run_pooled", lambda *a, **k: pytest.fail("A cohort mismatch must stop before fitting."))
    assert cli.main([*fixture_args(out), option, value]) == 1
    report = json.loads((out / "pooled_manifest.json").read_text())
    assert report["status"] == "blocked"
    assert report["stage"] == "cohort_expectation"
    assert report["retained_primary_counts"] == {"participants": 2, "starts": 12}
    assert not (out / "pooled_review_bundle.zip").exists()
    assert not (out / "engagement").exists()


def test_probability_error_stays_in_private_log_without_share_archive(tmp_path, capsys):
    out = tmp_path / "result"
    raw = pd.read_csv(FIXTURE)
    raw.loc[raw["pid"].eq("P200"), "prob_sent"] = 1.0
    source = tmp_path / "invalid_fixed_probability.csv"
    raw.to_csv(source, index=False)
    assert cli.main(["--input", str(source), "--out", str(out), "--invalid-prob-action", "error"]) == 1
    assert (out / "pooled_error.log").exists()
    assert json.loads((out / "pooled_manifest.json").read_text())["status"] == "failed"
    assert not (out / "pooled_review_bundle.zip").exists()
    captured = capsys.readouterr()
    assert str(source) not in captured.err
    assert "Traceback" not in captured.err
    assert "prob_sent" not in captured.err


def test_audit_only_never_fits_or_writes_scientific_results(tmp_path, monkeypatch):
    out = tmp_path / "audit"
    monkeypatch.setattr(cli, "_run_pooled", lambda *a, **k: pytest.fail("Audit-only must not fit."))
    assert cli.main([*fixture_args(out), "--audit-only"]) == 0
    assert {path.name for path in out.iterdir()} == {"ENGAGEMENT_DATA_AUDIT.txt", "engagement_data_audit.json", "sbp_data_audit.json"}


def test_review_zip_contains_only_explicit_allowlisted_aggregates(tmp_path):
    (tmp_path / "safe.csv").write_text("estimate,se\n1,2\n")
    (tmp_path / "private_error.log").write_text("private records must not be packaged")
    (tmp_path / "participant_totals.csv").write_text("pid,numerator\nPRIVATE,7\n")
    cli._write_review_bundle(tmp_path, ["safe.csv"], {"schema_version": 1, "status": "complete"})
    manifest = json.loads((tmp_path / "pooled_manifest.json").read_text())
    with zipfile.ZipFile(tmp_path / "pooled_review_bundle.zip") as archive:
        assert set(archive.namelist()) == {"safe.csv", "pooled_manifest.json"}
        assert json.loads(archive.read("pooled_manifest.json")) == manifest
    digest = hashlib.sha256((tmp_path / "pooled_review_bundle.zip").read_bytes()).hexdigest()
    assert (tmp_path / "pooled_review_bundle.sha256").read_text().split()[0] == digest
    assert set(manifest["output_sha256"]) == {"safe.csv"}


@pytest.mark.parametrize("name", ["../escape.csv", "/absolute.csv", "private_error.log",
                                  "C:/absolute.csv", "C:relative.csv", r"..\escape.csv"])
def test_review_zip_rejects_unapproved_paths(tmp_path, name):
    with pytest.raises(ValueError, match="allowlist"):
        cli._write_review_bundle(tmp_path, [name], {"status": "complete"})
    assert not (tmp_path / "pooled_review_bundle.zip").exists()


def test_both_outcome_fixture_run_exports_hashed_aggregate_bundle(tmp_path, capsys):
    out = tmp_path / "pooled"
    assert cli.main([*fixture_args(out), "--expect-primary-participants", "2", "--expect-primary-starts", "12"]) == 0
    manifest = json.loads((out / "pooled_manifest.json").read_text())
    assert manifest["status"] == "complete"
    assert manifest["common_participant_cohort_and_folds"] is True
    assert manifest["shared_q_fits_across_methods"] is True
    assert manifest["settings"]["engagement_history"] == "ordered"
    assert manifest["settings"]["seed"] == 20260702
    assert manifest["n_dropped_invalid_prob_rows"] == 0  # The fixture's invalid row is adaptive.
    assert manifest["pooled_reference_verification"]["status"] == "not_applicable_synthetic_fixture"
    assert manifest["same_q_f_fits_for_marginals_and_curves"] is True
    assert manifest["stratum_specific_fitting"] is False
    assert manifest["outcomes"]["engagement"] == manifest["outcomes"]["sbp"]
    assert manifest["outcomes"]["engagement"]["n_primary_participants"] == 2
    for outcome in ("engagement", "sbp"):
        tab = pd.read_csv(out / outcome / "pooled_primary_comparison.csv")
        assert len(tab) == 12
        assert set(tab.estimator) == set(cli.METHOD_LABELS)
        assert tab.se.isna().all()
        assert tab.n_participants.eq(2).all()
        child = json.loads((out / outcome / "pooled_manifest.json").read_text())
        assert child["scientific_inference_available"] is False
        assert child["analysis"]["fitting_method"] == "pooled_complete_utility"
        assert "no additional fitting" in child["analysis"]["curve_fitting"]
        assert child["same_q_f_fits_for_marginals_and_curves"] is True
        assert child["stratum_specific_fitting"] is False
        assert "cohort_fold_identity" not in child["analysis"]
        estimates = pd.read_csv(out / outcome / "efficiency_estimates.csv")
        assert set(estimates.estimator) == {
            *cli.METHOD_LABELS, "calibrated_prefix", "past_score_post_f_restricted",
        }
        assert set(estimates.family) == ({"full_utility", "legacy_tail"} if outcome == "engagement" else {"full_utility"})
        assert not pd.read_csv(out / outcome / "efficiency_calibration.csv").empty
        assert not pd.read_csv(out / outcome / "efficiency_future_score.csv").empty
    for name, digest in manifest["output_sha256"].items():
        assert hashlib.sha256((out / name).read_bytes()).hexdigest() == digest
    with zipfile.ZipFile(out / "pooled_review_bundle.zip") as archive:
        assert set(archive.namelist()) == {*manifest["output_sha256"], "pooled_manifest.json"}
        for name in archive.namelist():
            assert not name.endswith(".log")
            text = archive.read(name).decode()
            assert str(FIXTURE) not in text
            for identifier in ("P100", "P101", "P102", "P200", "P201"):
                assert identifier not in text
    captured = capsys.readouterr()
    assert "Synthetic execution check" in captured.out
    assert not captured.err


def test_mismatched_outcome_fold_identities_stop_without_matched_release(tmp_path, monkeypatch):
    original = cli._run_pooled

    def change_identity(prepared, *, args, outcome):
        result = original(prepared, args=args, outcome=outcome)
        if outcome == "sbp":
            result["cohort_fold_identity"] = (("artificial_changed_identity", 0),)
        return result

    monkeypatch.setattr(cli, "_run_pooled", change_identity)
    out = tmp_path / "mismatched"
    assert cli.main(fixture_args(out)) == 1
    assert json.loads((out / "pooled_manifest.json").read_text())["status"] == "failed"
    assert not (out / "pooled_review_bundle.zip").exists()
    assert not (out / "engagement").exists()


def test_writer_excludes_private_audit_seams_and_unapproved_columns(tmp_path):
    args = cli.parse_args([*fixture_args(tmp_path / "result"), "--outcome", "engagement"])
    prepared = cli.prepare_data(FIXTURE, 0.8, 0.05, "drop", "ordered")
    result = cli._run_pooled(prepared, args=args, outcome="engagement")
    secret = "PRIVATE_AUDIT_SENTINEL"
    for name in ("estimates", "paired_differences", "curve_estimates", "calibration_diagnostics", "future_score_diagnostics"):
        result[name]["participant_id"] = secret
    result["metadata"]["participant_ids"] = secret
    result["metadata"]["coefficients"] = secret
    result["participant_totals"] = secret
    result["fold_models"] = secret
    out = tmp_path / "aggregate"
    names = cli._write_outcome(result, out, outcome="engagement", args=args)
    for name in names:
        assert secret not in (out / name).read_text()
    metadata = json.loads((out / "pooled_manifest.json").read_text())["analysis"]
    assert "fitting_method" in metadata
    assert "participant_ids" not in metadata and "coefficients" not in metadata


def test_actual_cli_csvs_rerender_identical_paper_inputs(tmp_path):
    from application_lowsalt4life.render_pooled import render_pooled_csvs

    out = tmp_path / "pooled"
    assert cli.main(fixture_args(out)) == 0
    sources = {}
    for outcome in ("engagement", "sbp"):
        child = json.loads((out / outcome / "pooled_manifest.json").read_text())
        sources[outcome] = {
            "estimates": out / outcome / "efficiency_estimates.csv",
            "curve_estimates": out / outcome / "pooled_curve_estimates.csv",
            "metadata": child["analysis"],
        }
    rerendered = tmp_path / "rerendered"
    names = render_pooled_csvs(sources, rerendered)
    assert names
    assert {path.relative_to(rerendered).as_posix() for path in (rerendered / "paper").iterdir()} == set(names)
    for name in names:
        assert (out / name).read_bytes() == (rerendered / name).read_bytes(), name


def reference_result_frames() -> dict:
    return {
        outcome: {
            key: pd.read_csv(cli.REFERENCE_DIRECTORY / outcome / filename, float_precision="round_trip")
            for key, filename in (("estimates", "efficiency_estimates.csv"),
                                  ("paired_differences", "efficiency_paired_differences.csv"))
        }
        for outcome in cli.OUTCOME_CODES
    }


def copy_reference(tmp_path: Path) -> Path:
    directory = tmp_path / "reference"
    for source in cli.REFERENCE_DIRECTORY.rglob("*"):
        if source.is_file():
            destination = directory / source.relative_to(cli.REFERENCE_DIRECTORY)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read_bytes())
    return directory


def test_reviewed_four_csv_reference_is_intact_and_compares_every_saved_row():
    reference = cli._load_reference()
    report = cli._verify_reference(reference_result_frames(), reference)
    assert report["status"] == "matched"
    assert {key: value["n_rows"] for key, value in report["tables"].items()} == {
        "engagement/efficiency_estimates.csv": 108,
        "engagement/efficiency_paired_differences.csv": 144,
        "sbp/efficiency_estimates.csv": 72,
        "sbp/efficiency_paired_differences.csv": 108,
    }
    assert report["numeric_tolerances"] == {"rtol": 1e-9, "atol": 1e-10}


def test_reference_numeric_tolerance_is_tight_but_allows_roundoff():
    expected = reference_result_frames()["engagement"]["estimates"]
    actual = expected.copy(deep=True)
    actual.loc[0, "estimate"] += 0.5e-10
    assert cli._compare_reference_frame(actual, expected, table="approved.csv")["status"] == "matched"
    actual.loc[0, "estimate"] += 1e-4
    with pytest.raises(cli.ReferenceMismatch) as raised:
        cli._compare_reference_frame(actual, expected, table="approved.csv")
    assert raised.value.report == {
        "status": "mismatch", "issue": "values_differ", "table": "approved.csv",
        "column": "estimate", "n_mismatched_cells": 1,
    }


@pytest.mark.parametrize("change,issue", [
    ("column_order", "columns_differ"), ("row_order", "values_differ"),
    ("shape", "shape_differs"), ("status", "values_differ"),
    ("category", "values_differ"), ("count", "values_differ"),
    ("missingness", "missingness_differs"), ("infinite", "nonfinite_numeric_value"),
])
def test_reference_rejects_changes_outside_numeric_tolerance(change, issue):
    expected = reference_result_frames()["engagement"]["estimates"]
    actual = expected.copy(deep=True)
    if change == "column_order":
        actual = actual.loc[:, list(reversed(actual.columns))]
    elif change == "row_order":
        actual = actual.iloc[::-1].reset_index(drop=True)
    elif change == "shape":
        actual = actual.iloc[:-1]
    elif change == "status":
        actual.loc[0, "status"] = "changed"
    elif change == "category":
        actual.loc[0, "estimator"] = "changed"
    elif change == "count":
        actual["n_starts"] = actual["n_starts"].astype(float)
        actual.loc[0, "n_starts"] += 1e-8
    elif change == "missingness":
        actual.loc[0, "estimate"] = np.nan
    else:
        actual.loc[0, "estimate"] = np.inf
    with pytest.raises(cli.ReferenceMismatch) as raised:
        cli._compare_reference_frame(actual, expected, table="approved.csv")
    assert raised.value.report["issue"] == issue


@pytest.mark.parametrize("field,value", [
    ("reference_id", "unreviewed"), ("source_commit", "unreviewed"),
    ("analysis_engine", "backward"), ("primary_family", "legacy_tail"),
    ("engagement_utility", "truncated"), ("sbp_utility", "fitted global OLS"),
])
def test_reference_identity_and_utility_contract_are_fixed(tmp_path, monkeypatch, field, value):
    directory = copy_reference(tmp_path)
    path = directory / "reference_manifest.json"
    manifest = json.loads(path.read_text())
    manifest[field] = value
    path.write_text(json.dumps(manifest))
    monkeypatch.setattr(cli, "REFERENCE_DIRECTORY", directory)
    with pytest.raises(cli.ReferenceMismatch, match="did not match"):
        cli._load_reference()


@pytest.mark.parametrize("tolerance", [1e-2, 1e-12, float("nan")])
def test_reference_manifest_cannot_change_fixed_tolerances(tmp_path, monkeypatch, tolerance):
    directory = copy_reference(tmp_path)
    path = directory / "reference_manifest.json"
    manifest = json.loads(path.read_text())
    manifest["numeric_tolerances"]["rtol"] = tolerance
    path.write_text(json.dumps(manifest))
    monkeypatch.setattr(cli, "REFERENCE_DIRECTORY", directory)
    with pytest.raises(cli.ReferenceMismatch) as raised:
        cli._load_reference()
    assert raised.value.report["issue"] == "invalid_reference_tolerance"


def test_reference_hashes_detect_modified_aggregates(tmp_path, monkeypatch):
    directory = copy_reference(tmp_path)
    source = directory / "sbp/efficiency_estimates.csv"
    source.write_bytes(source.read_bytes() + b"\n")
    monkeypatch.setattr(cli, "REFERENCE_DIRECTORY", directory)
    with pytest.raises(cli.ReferenceMismatch) as raised:
        cli._load_reference()
    assert raised.value.report["issue"] == "reference_file_hash_mismatch"


def test_reference_hashes_are_portable_across_crlf_checkout(tmp_path, monkeypatch):
    directory = copy_reference(tmp_path)
    for path in directory.rglob("*"):
        if path.is_file():
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    monkeypatch.setattr(cli, "REFERENCE_DIRECTORY", directory)
    assert cli._load_reference()["reference_id"] == cli._REFERENCE_CONTRACT["reference_id"]


def test_private_run_reference_cohort_gate_stops_before_fitting(tmp_path, monkeypatch):
    source = tmp_path / "artificial_private_location.csv"
    source.write_bytes(FIXTURE.read_bytes())
    out = tmp_path / "changed_cohort"
    monkeypatch.setattr(cli, "_run_pooled", lambda *a, **k: pytest.fail("Reference mismatch must stop before fitting."))
    assert cli.main(["--input", str(source), "--out", str(out), "--invalid-prob-action", "drop"]) == 1
    manifest = json.loads((out / "pooled_manifest.json").read_text())
    assert manifest["status"] == "blocked" and manifest["stage"] == "pooled_reference"
    assert manifest["pooled_reference_verification"]["issue"] == "cohort_counts_differ_from_reviewed_run"
    assert not (out / "pooled_review_bundle.zip").exists()
    assert not (out / "engagement").exists()


def test_reference_preflight_requires_exact_settings_and_phase_counts(tmp_path, monkeypatch):
    prepared = cli.prepare_data(FIXTURE, .8, .05, "drop", "ordered")
    primary = prepared.loc[prepared["treatment"].eq(cli.analysis.PRIMARY_TREATMENT)]
    reference = deepcopy(cli._load_reference())
    reference["cohort"] = {"n_primary_participants": 2, "n_primary_starts": 12}
    reference["phase_start_counts"] = {phase: int(primary["phase"].eq(phase).sum()) for phase in cli.analysis.PHASE_LABELS}
    monkeypatch.setattr(cli, "_load_reference", lambda: deepcopy(reference))
    args = cli.parse_args(["--input", "unused", "--out", "unused", "--invalid-prob-action", "drop"])
    assert cli._reference_preflight(args, primary)["cohort"] == reference["cohort"]
    args.seed += 1
    with pytest.raises(cli.ReferenceMismatch) as raised:
        cli._reference_preflight(args, primary)
    assert raised.value.report["issue"] == "settings_differ_from_reviewed_run"
    args.seed -= 1
    reference["phase_start_counts"][next(iter(cli.analysis.PHASE_LABELS))] += 1
    with pytest.raises(cli.ReferenceMismatch) as raised:
        cli._reference_preflight(args, primary)
    assert raised.value.report["issue"] == "cohort_counts_differ_from_reviewed_run"


def test_marginal_or_paired_drift_blocks_archive_before_writing_outcomes(tmp_path, monkeypatch):
    def reject(results, reference):
        assert set(results) == {"engagement", "sbp"}
        raise cli.ReferenceMismatch("values_differ", table="sbp/efficiency_paired_differences.csv",
                                    column="estimate_difference", n_mismatched_cells=1)

    monkeypatch.setattr(cli, "_verify_reference", reject)
    out = tmp_path / "drift"
    assert cli.main(fixture_args(out)) == 1
    manifest = json.loads((out / "pooled_manifest.json").read_text())
    assert manifest["status"] == "blocked" and manifest["stage"] == "pooled_reference"
    assert not (out / "pooled_review_bundle.zip").exists()
    assert not (out / "pooled_error.log").exists()
    assert not (out / "engagement").exists()
