"""Private-run adapter checks using only the existing artificial fixture."""

from pathlib import Path
import hashlib
import json
import zipfile

import pandas as pd
import pytest

from application_lowsalt4life import compare_recursive as cli


FIXTURE = cli.SYNTHETIC_FIXTURE


def fixture_args(out: Path) -> list[str]:
    return ["--input", str(FIXTURE), "--out", str(out), "--synthetic-check",
            "--invalid-prob-action", "drop"]


def test_defaults_match_prespecified_ordered_recursive_analysis():
    args = cli.parse_args(["--input", "unused.csv", "--out", "unused"])
    assert (args.seed, args.outer_folds, args.ridge) == (20260702, 5, 1e-6)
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
    monkeypatch.setattr(cli, "_run_recursive", lambda *a, **k: pytest.fail("A cohort mismatch must stop before fitting."))
    assert cli.main([*fixture_args(out), option, value]) == 1
    report = json.loads((out / "recursive_manifest.json").read_text())
    assert report["status"] == "blocked"
    assert report["stage"] == "cohort_expectation"
    assert report["retained_primary_counts"] == {"participants": 2, "starts": 12}
    assert not (out / "recursive_review_bundle.zip").exists()
    assert not (out / "engagement").exists()


def test_probability_error_stays_in_private_log_without_share_archive(tmp_path, capsys):
    out = tmp_path / "result"
    raw = pd.read_csv(FIXTURE)
    raw.loc[raw["pid"].eq("P200"), "prob_sent"] = 1.0
    source = tmp_path / "invalid_fixed_probability.csv"
    raw.to_csv(source, index=False)
    assert cli.main(["--input", str(source), "--out", str(out), "--invalid-prob-action", "error"]) == 1
    assert (out / "recursive_error.log").exists()
    assert json.loads((out / "recursive_manifest.json").read_text())["status"] == "failed"
    assert not (out / "recursive_review_bundle.zip").exists()
    captured = capsys.readouterr()
    assert str(source) not in captured.err
    assert "Traceback" not in captured.err
    assert "prob_sent" not in captured.err


def test_audit_only_never_fits_or_writes_scientific_results(tmp_path, monkeypatch):
    out = tmp_path / "audit"
    monkeypatch.setattr(cli, "_run_recursive", lambda *a, **k: pytest.fail("Audit-only must not fit."))
    assert cli.main([*fixture_args(out), "--audit-only"]) == 0
    assert {path.name for path in out.iterdir()} == {"ENGAGEMENT_DATA_AUDIT.txt", "engagement_data_audit.json", "sbp_data_audit.json"}


def test_review_zip_contains_only_explicit_allowlisted_aggregates(tmp_path):
    (tmp_path / "safe.csv").write_text("estimate,se\n1,2\n")
    (tmp_path / "private_error.log").write_text("private records must not be packaged")
    (tmp_path / "participant_totals.csv").write_text("pid,numerator\nPRIVATE,7\n")
    cli._write_review_bundle(tmp_path, ["safe.csv"], {"schema_version": 1, "status": "complete"})
    manifest = json.loads((tmp_path / "recursive_manifest.json").read_text())
    with zipfile.ZipFile(tmp_path / "recursive_review_bundle.zip") as archive:
        assert set(archive.namelist()) == {"safe.csv", "recursive_manifest.json"}
        assert json.loads(archive.read("recursive_manifest.json")) == manifest
    digest = hashlib.sha256((tmp_path / "recursive_review_bundle.zip").read_bytes()).hexdigest()
    assert (tmp_path / "recursive_review_bundle.sha256").read_text().split()[0] == digest
    assert set(manifest["output_sha256"]) == {"safe.csv"}


@pytest.mark.parametrize("name", ["../escape.csv", "/absolute.csv", "private_error.log",
                                  "C:/absolute.csv", "C:relative.csv", r"..\escape.csv"])
def test_review_zip_rejects_unapproved_paths(tmp_path, name):
    with pytest.raises(ValueError, match="allowlist"):
        cli._write_review_bundle(tmp_path, [name], {"status": "complete"})
    assert not (tmp_path / "recursive_review_bundle.zip").exists()


def test_both_outcome_fixture_run_exports_hashed_aggregate_bundle(tmp_path, capsys):
    out = tmp_path / "recursive"
    assert cli.main([*fixture_args(out), "--expect-primary-participants", "2", "--expect-primary-starts", "12"]) == 0
    manifest = json.loads((out / "recursive_manifest.json").read_text())
    assert manifest["status"] == "complete"
    assert manifest["common_participant_cohort_and_folds"] is True
    assert manifest["shared_q_fits_across_methods"] is True
    assert manifest["settings"]["engagement_history"] == "ordered"
    assert manifest["settings"]["seed"] == 20260702
    assert manifest["n_dropped_invalid_prob_rows"] == 0  # The fixture's invalid row is adaptive.
    assert manifest["outcomes"]["engagement"] == manifest["outcomes"]["sbp"]
    assert manifest["outcomes"]["engagement"]["n_primary_participants"] == 2
    for outcome in ("engagement", "sbp"):
        tab = pd.read_csv(out / outcome / "recursive_primary_dosage.csv")
        assert len(tab) == 12
        assert set(tab.estimator) == set(cli.METHOD_LABELS)
        assert tab.se.isna().all()
        assert tab.n_participants.eq(2).all()
        child = json.loads((out / outcome / "recursive_manifest.json").read_text())
        assert child["scientific_inference_available"] is False
        assert child["validation_fallback_pair_count"] >= 0
        assert child["analysis"]["fitting_method"] == "matched_recursive_complete_utility"
        assert "backward" in child["analysis"]["ordinary_continuation"]
        assert "no participant/start exclusion" in child["analysis"]["unsupported_stage_policy"]
        assert "cohort_fold_identity" not in child["analysis"]
    for name, digest in manifest["output_sha256"].items():
        assert hashlib.sha256((out / name).read_bytes()).hexdigest() == digest
    with zipfile.ZipFile(out / "recursive_review_bundle.zip") as archive:
        assert set(archive.namelist()) == {*manifest["output_sha256"], "recursive_manifest.json"}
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
    original = cli._run_recursive

    def change_identity(prepared, *, args, outcome):
        result = original(prepared, args=args, outcome=outcome)
        if outcome == "sbp":
            result["cohort_fold_identity"] = (("artificial_changed_identity", 0),)
        return result

    monkeypatch.setattr(cli, "_run_recursive", change_identity)
    out = tmp_path / "mismatched"
    assert cli.main(fixture_args(out)) == 1
    assert json.loads((out / "recursive_manifest.json").read_text())["status"] == "failed"
    assert not (out / "recursive_review_bundle.zip").exists()
    assert not (out / "engagement").exists()


def test_writer_excludes_private_audit_seams_and_unapproved_columns(tmp_path):
    args = cli.parse_args([*fixture_args(tmp_path / "result"), "--outcome", "engagement"])
    prepared = cli.prepare_data(FIXTURE, 0.8, 0.05, "drop", "ordered")
    result = cli._run_recursive(prepared, args=args, outcome="engagement")
    secret = "PRIVATE_AUDIT_SENTINEL"
    for name in ("estimates", "paired_differences", "curve_estimates", "fit_diagnostics"):
        result[name]["participant_id"] = secret
    result["metadata"]["participant_ids"] = secret
    result["metadata"]["coefficients"] = secret
    result["participant_totals"] = secret
    result["fold_models"] = secret
    out = tmp_path / "aggregate"
    names = cli._write_outcome(result, out, outcome="engagement", args=args)
    for name in names:
        assert secret not in (out / name).read_text()
    metadata = json.loads((out / "recursive_manifest.json").read_text())["analysis"]
    assert "fitting_method" in metadata
    assert "participant_ids" not in metadata and "coefficients" not in metadata


def test_actual_cli_csvs_rerender_identical_paper_inputs(tmp_path):
    from application_lowsalt4life.render_recursive import render_recursive_csvs

    out = tmp_path / "recursive"
    assert cli.main(fixture_args(out)) == 0
    sources = {}
    for outcome in ("engagement", "sbp"):
        child = json.loads((out / outcome / "recursive_manifest.json").read_text())
        sources[outcome] = {
            "estimates": out / outcome / "recursive_estimates.csv",
            "curve_estimates": out / outcome / "recursive_curve_estimates.csv",
            "metadata": child["analysis"],
        }
    rerendered = tmp_path / "rerendered"
    names = render_recursive_csvs(sources, rerendered)
    assert names
    assert {path.relative_to(rerendered).as_posix() for path in (rerendered / "paper").iterdir()} == set(names)
    for name in names:
        assert (out / name).read_bytes() == (rerendered / name).read_bytes(), name
