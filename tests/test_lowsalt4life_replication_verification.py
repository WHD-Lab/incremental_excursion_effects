"""Deterministic checks with artificial aggregate files only."""

import json
import shutil

import pandas as pd
import pytest

from application_lowsalt4life.replication_verification import (
    DISPLAY_COMPATIBLE_FILENAMES, HISTORICAL_FILENAMES, verify_replication,
)


@pytest.fixture
def bundles(tmp_path):
    reference, reproduced = tmp_path / "reference", tmp_path / "reproduced"
    for directory in (reference, reproduced):
        directory.mkdir()
        for name in HISTORICAL_FILENAMES:
            if name.endswith(".csv"):
                value = "phase,estimate,se\nearly,1.0,\nlate,2.0,0.2\n"
            elif name.endswith(".json"):
                value = json.dumps({"input_file": "never-share-this.csv", "seed": 42,
                                    "n_rows": 2, "directions": {"dosage": "Dosage"}})
            else:
                value = "public aggregate 1.000 2.000\n"
            (directory / name).write_text(value)
    return reproduced, reference


def _record(report, name="lowsalt4life_all_estimates.csv"):
    return next(row for row in report["files"] if row["file"] == name)


def test_complete_identical_bundle_matches_and_report_has_no_paths_or_values(bundles):
    report = verify_replication(*bundles)
    assert report["status"] == "matched"
    assert len(HISTORICAL_FILENAMES) == report["summary"]["files_checked"] == 37
    assert report["summary"]["status_counts"] == {"exact_bytes": 37}
    assert len(report["source_sha256"]) == len(report["reproduced_output_sha256"]) == 37
    encoded = json.dumps(report, allow_nan=False)
    assert str(bundles[0]) not in encoded
    assert "never-share-this" not in encoded


def test_small_numeric_change_matches_but_reports_byte_difference(bundles):
    (bundles[0] / "lowsalt4life_all_estimates.csv").write_text(
        "phase,estimate,se\nearly,1.0000000001,\nlate,2.0,0.2\n")
    report = verify_replication(*bundles)
    assert report["status"] == "matched"
    assert _record(report)["status"] == "numeric_match"
    assert not _record(report)["exact_bytes"]
    assert _record(report)["max_finite_absolute_difference"] > 0


@pytest.mark.parametrize("column", ["n_decision_points", "n_participants", "Decision points",
                                   "Participants", "N", "phase_index", "n_starts",
                                   "n_custom_count"])
@pytest.mark.parametrize("actual", ["9617.000001", "9617.0000000000000001"])
def test_counts_reject_fractional_changes_even_below_numeric_tolerance(bundles, column, actual):
    name = "lowsalt4life_all_estimates.csv"
    (bundles[1] / name).write_text(f"{column}\n9617\n")
    (bundles[0] / name).write_text(f"{column}\n{actual}\n")
    report = verify_replication(*bundles)
    assert report["status"] == "mismatch"
    assert _record(report)["mismatched_columns"] == [column]


def test_equivalent_integral_count_format_is_allowed(bundles):
    name = "lowsalt4life_all_estimates.csv"
    (bundles[1] / name).write_text("n_participants\n9617\n")
    (bundles[0] / name).write_text("n_participants\n9617.0\n")
    assert verify_replication(*bundles)["status"] == "matched"


@pytest.mark.parametrize("changed", [
    "phase,estimate,se\nearly,1.01,\nlate,2.0,0.2\n",
    "phase,estimate,se\nearly,1.0,0\nlate,2.0,0.2\n",
    "phase,se,estimate\nearly,,1.0\nlate,0.2,2.0\n",
    "phase,estimate,se\nlate,2.0,0.2\nearly,1.0,\n",
    "phase,estimate,se\nearly,1.0,\n",
    "phase,estimate,se\nearly,changed,\nlate,2.0,0.2\n",
])
def test_numeric_missingness_schema_order_and_shape_changes_fail(bundles, changed):
    (bundles[0] / "lowsalt4life_all_estimates.csv").write_text(changed)
    report = verify_replication(*bundles)
    assert report["status"] == _record(report)["status"] == "mismatch"


@pytest.mark.parametrize("name", ["lowsalt4life_table_main.tex",
                                  "lowsalt4life_prior_engagement_curve_opened.dat"])
def test_crlf_and_trailing_whitespace_match_but_changed_rendered_number_fails(bundles, name):
    path = bundles[0] / name
    path.write_bytes(b"public aggregate 1.000 2.000 \t\r\n")
    assert verify_replication(*bundles)["status"] == "matched"
    path.write_text("public aggregate 1.000 2.001\n")
    assert verify_replication(*bundles)["status"] == "mismatch"


def test_manifest_scientific_settings_match_and_additive_audit_metadata_is_ignored(bundles):
    path = bundles[0] / "lowsalt4life_run_manifest.json"
    data = json.loads(path.read_text())
    data.update(input_file="another-private-file.csv", software={"numpy": "test"})
    path.write_text(json.dumps(data))
    (bundles[0] / "new_audit.csv").write_text("ignored\n")
    assert verify_replication(*bundles)["status"] == "matched"
    data["directions"]["new_direction"] = "extra"
    path.write_text(json.dumps(data))
    report = verify_replication(*bundles)
    assert report["status"] == "mismatch"
    assert _record(report, path.name)["mismatched_fields"] == ["directions"]


@pytest.mark.parametrize("field", ["seed", "n_rows"])
def test_changed_scientific_manifest_setting_fails(bundles, field):
    path = bundles[0] / "lowsalt4life_run_manifest.json"
    data = json.loads(path.read_text())
    data[field] += 1
    path.write_text(json.dumps(data))
    report = verify_replication(*bundles)
    assert report["status"] == "mismatch"
    assert _record(report, path.name)["mismatched_fields"] == [field]


def test_discrepancy_report_remains_json_safe_for_large_finite_cells(bundles):
    name = "lowsalt4life_all_estimates.csv"
    (bundles[1] / name).write_text("estimate\n1e308\n")
    (bundles[0] / name).write_text("estimate\n-1e308\n")
    report = verify_replication(*bundles)
    assert report["status"] == "mismatch"
    assert _record(report)["overflow_discrepancies"] == 1
    json.dumps(report, allow_nan=False)


@pytest.mark.parametrize("directory", [0, 1])
def test_missing_required_file_is_a_failure(bundles, directory):
    (bundles[directory] / HISTORICAL_FILENAMES[0]).unlink()
    report = verify_replication(*bundles)
    assert report["status"] == "mismatch"
    assert _record(report)["status"] == ("missing_reproduced" if directory == 0 else "missing_reference")


@pytest.mark.parametrize("tolerance", [-1, float("nan"), float("inf")])
def test_tolerances_must_be_finite_and_nonnegative(bundles, tolerance):
    with pytest.raises(ValueError):
        verify_replication(*bundles, rtol=tolerance)


@pytest.mark.parametrize("name", DISPLAY_COMPATIBLE_FILENAMES)
def test_known_appended_display_column_is_validated_and_reported(bundles, name):
    (bundles[1] / name).write_text('phase,Estimate,95% CI,n_participants\nearly,0.055,"(0.014, 0.096)",94\n')
    (bundles[0] / name).write_text('phase,Estimate,95% CI,n_participants,Estimate (95% CI)\nearly,0.055,"(0.014, 0.096)",94,"0.055 (0.014, 0.096)"\n')
    report = verify_replication(*bundles)
    assert report["status"] == "matched"
    assert _record(report, name)["validated_added_columns"] == ["Estimate (95% CI)"]
    assert _record(report, name)["status"] == "numeric_match"


@pytest.mark.parametrize("header,row", [
    ('phase,Estimate,95% CI,n_participants,Estimate (95% CI)', 'early,0.055,"(0.014, 0.096)",94,wrong'),
    ('phase,Estimate,95% CI,n_participants,Estimate (95% CI)', 'early,0.055,"(0.014, 0.096)",94.000001,"0.055 (0.014, 0.096)"'),
    ('phase,Estimate,95% CI,n_participants,Estimate (95% CI)', 'early,0.075,"(0.014, 0.096)",94,"0.075 (0.014, 0.096)"'),
    ('Estimate (95% CI),phase,Estimate,95% CI,n_participants', '"0.055 (0.014, 0.096)",early,0.055,"(0.014, 0.096)",94'),
    ('phase,Estimate,95% CI,n_participants,Estimate (95% CI),extra', 'early,0.055,"(0.014, 0.096)",94,"0.055 (0.014, 0.096)",value'),
    ('phase,Estimate,95% CI,n_participants,Estimate', 'early,0.055,"(0.014, 0.096)",94,0.055'),
])
def test_compatibility_rejects_bad_display_original_data_and_arbitrary_columns(bundles, header, row):
    name = "lowsalt4life_table_main.csv"
    (bundles[1] / name).write_text('phase,Estimate,95% CI,n_participants\nearly,0.055,"(0.014, 0.096)",94\n')
    (bundles[0] / name).write_text(f"{header}\n{row}\n")
    assert verify_replication(*bundles)["status"] == "mismatch"


def test_display_column_compatibility_is_not_applied_to_other_csvs(bundles):
    name = "lowsalt4life_all_estimates.csv"
    (bundles[1] / name).write_text('Estimate,95% CI\n0.055,"(0.014, 0.096)"\n')
    (bundles[0] / name).write_text('Estimate,95% CI,Estimate (95% CI)\n0.055,"(0.014, 0.096)","0.055 (0.014, 0.096)"\n')
    assert verify_replication(*bundles)["status"] == "mismatch"


def test_current_writer_recreates_public_saved_outputs_with_only_validated_display_additions(tmp_path):
    from application_lowsalt4life.analyze_engage_distal import write_outputs
    from application_lowsalt4life.reproduce_paper import PAPER_REFERENCE, _freeze_reference

    # Historical results live in Git; keeping them in the working result tree
    # would obscure the current complete-utility analysis. The frozen lookup
    # deliberately retains the historical paths at PAPER_REFERENCE.
    frozen = tmp_path / "frozen-paper-reference"
    _freeze_reference(frozen, PAPER_REFERENCE)
    reference = frozen / "outputs"
    reproduced = tmp_path / "public-replayed-output"
    reproduced.mkdir()
    for name in HISTORICAL_FILENAMES:
        shutil.copyfile(reference / name, reproduced / name)
    estimates = pd.read_csv(reference / "lowsalt4life_all_estimates.csv", float_precision="round_trip")
    write_outputs(estimates, reproduced)
    report = verify_replication(reproduced, reference)
    assert report["status"] == "matched"
    additions = {row["file"] for row in report["files"] if row.get("validated_added_columns")}
    assert additions == set(DISPLAY_COMPATIBLE_FILENAMES)
    # Git supplies LF bytes; the current writer may use the host's newlines.
    # The same verified comparison accepts these display-only differences.
    counts = report["summary"]["status_counts"]
    assert set(counts) <= {"exact_bytes", "numeric_match", "normalized_text_match"}
    assert sum(counts.values()) == len(HISTORICAL_FILENAMES)
    assert counts["numeric_match"] >= len(DISPLAY_COMPATIBLE_FILENAMES)
