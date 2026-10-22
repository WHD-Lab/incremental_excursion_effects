"""Audit coverage using only deterministic public fixture modifications."""

from pathlib import Path
import json

import numpy as np
import pandas as pd

from application_lowsalt4life.engagement_audit import (
    audit_engagement_frame, load_engagement_audit, write_engagement_audit,
)


FIXTURE = (Path(__file__).resolve().parents[1] / "application_lowsalt4life"
           / "data/synthetic/engage_distal_synthetic.csv")


def fixture():
    return pd.read_csv(FIXTURE)


def test_fixture_coverage_does_not_certify_external_completeness():
    report = load_engagement_audit(FIXTURE)
    assert report["status"] == "ok"
    assert report["completeness_status"] == "unverified"
    assert report["counts"]["n_rows"] == 25
    assert report["counts"]["n_participants"] == 5
    assert report["counts"]["n_invalid_probabilities"] == 1
    assert report["followup"]["n_participants_with_recorded_day_ge_120"] == 4
    assert "invalid_probabilities" in report["warnings"]


def test_missing_outcome_is_excluded_from_future_count_not_counted_as_zero():
    raw = fixture().query("pid == 'P200'").copy()
    raw.loc[raw["days_in_study"].eq(20), "app_open_value"] = np.nan
    report = audit_engagement_frame(raw)
    assert report["status"] == "ok"
    assert report["counts"]["n_missing_engagement"] == 1
    assert report["future_averages"]["raw"]["observed_future_count"]["max"] == 5
    assert "missing_engagement" in report["warnings"]


def test_trailing_missing_outcome_blocks_undefined_future_utility():
    raw = fixture().query("pid == 'P200'").copy()
    raw.loc[raw["days_in_study"].eq(150), "app_open_value"] = np.nan
    report = audit_engagement_frame(raw)
    assert report["status"] == "blocked"
    assert report["future_averages"]["raw"]["n_undefined_future_averages"] == 1
    assert "undefined_future_average_raw" in report["blocking_issues"]


def test_probability_exclusion_can_make_remaining_future_utility_undefined():
    raw = fixture().query("pid == 'P200'").tail(2).copy()
    raw.loc[raw["days_in_study"].eq(130), "app_open_value"] = np.nan
    raw.loc[raw["days_in_study"].eq(150), "prob_sent"] = 1.0
    report = audit_engagement_frame(raw)
    assert report["future_averages"]["raw"]["n_undefined_future_averages"] == 0
    assert report["future_averages"]["valid_probability"]["n_undefined_future_averages"] == 1
    assert "undefined_future_average_valid_probability" in report["blocking_issues"]


def test_identical_records_and_nonbinary_values_block_without_exporting_records():
    raw = fixture().query("pid == 'P200'").copy()
    raw.loc[raw.index[0], "app_open_value"] = 2
    raw = pd.concat([raw, raw.iloc[[1]]], ignore_index=True)
    report = audit_engagement_frame(raw)
    assert "identical_input_records" in report["blocking_issues"]
    assert report["counts"]["n_identical_input_records"] == 2
    assert "invalid_engagement_values" in report["blocking_issues"]
    text = json.dumps(report, allow_nan=False)
    assert "P200" not in text and "2026-" not in text


def test_missing_columns_and_missing_ids_are_explicit():
    report = audit_engagement_frame(pd.DataFrame({"pid": []}))
    assert report["blocking_issues"] == ["missing_required_columns"]
    raw = fixture()
    raw.loc[0, "pid"] = " "
    assert "missing_participant_ids" in audit_engagement_frame(raw)["blocking_issues"]


def test_sent_only_and_unobserved_unsent_engagement_are_separate_warnings():
    raw = fixture().query("pid == 'P200'").copy()
    sent_only = audit_engagement_frame(raw.loc[raw["sent_value"].eq(1)])
    assert "no_untreated_rows" in sent_only["warnings"]
    assert sent_only["completeness_status"] == "unverified"
    raw.loc[raw["sent_value"].eq(0), "app_open_value"] = np.nan
    report = audit_engagement_frame(raw)
    assert "engagement_only_observed_when_sent" in report["warnings"]


def test_written_audit_contains_aggregate_checks_not_input_identity(tmp_path):
    report = load_engagement_audit(FIXTURE)
    write_engagement_audit(report, tmp_path)
    saved = json.loads((tmp_path / "engagement_data_audit.json").read_text())
    assert saved == report
    text = (tmp_path / "ENGAGEMENT_DATA_AUDIT.txt").read_text()
    assert "UNVERIFIED" in text
    assert "P200" not in text and str(FIXTURE) not in text


def test_omitted_rows_cannot_be_detected_without_a_reference_log():
    # A structurally clean but truncated extract must not be certified complete.
    raw = fixture().query("pid == 'P200' and days_in_study < 60")
    report = audit_engagement_frame(raw)
    assert report["status"] == "ok"
    assert report["completeness_status"] == "unverified"
    assert report["followup"]["n_participants_with_recorded_day_ge_120"] == 0


def test_bad_outcome_text_is_not_silently_treated_as_missing():
    raw = fixture().query("pid == 'P200'").copy()
    raw["app_open_value"] = raw["app_open_value"].astype(object)
    raw.loc[raw.index[0], "app_open_value"] = "not-a-binary-outcome"
    report = audit_engagement_frame(raw)
    assert "invalid_engagement_values" in report["blocking_issues"]
    assert report["counts"]["n_missing_engagement"] == 0


def test_mixed_valid_timestamp_formats_are_not_rejected():
    raw = fixture().query("pid == 'P200'").copy()
    raw.loc[raw.index[0], "date_created"] = "2026-01-10T00:00:00Z"
    report = audit_engagement_frame(raw)
    assert report["counts"]["n_invalid_assignment_timestamps"] == 0
    assert report["status"] == "ok"


def test_phase_summary_exposes_unsent_outcome_missingness():
    raw = fixture().query("pid == 'P200'").copy()
    raw.loc[raw["days_in_study"].eq(20), "app_open_value"] = np.nan
    report = audit_engagement_frame(raw)
    phase = next(row for row in report["phases"] if row["phase"] == "month_0_2")
    assert phase["n_action_0_engagement_observed"] == 0
    assert phase["n_action_0_engagement_missing"] == 1
    assert phase["n_action_1_engagement_observed"] == 1
    assert phase["n_action_1_engagement_missing"] == 0


def test_probability_filter_reports_lost_outcomes_and_wholly_lost_participants():
    raw = fixture()
    # One original invalid row loses its entire participant; another invalid
    # row removes an outcome from a participant who remains in the analysis.
    raw.loc[raw["pid"].eq("P200") & raw["days_in_study"].eq(20), "prob_sent"] = 1
    report = audit_engagement_frame(raw)
    coverage = report["probability_filter"]
    assert coverage["raw"]["n_rows"] == 25
    assert coverage["retained"]["n_rows"] == 23
    assert coverage["removed"]["n_engagement_observed"] == 2
    assert coverage["removed"]["n_participants"] == 2
    assert coverage["retained"]["n_participants"] == 4
    assert coverage["n_participants_lost_entirely"] == 1


def test_same_day_suffix_outcomes_follow_source_order_not_randomization_ids():
    raw = fixture().query("pid == 'P200'").head(2).copy()
    raw["rand_id"] = [10, 2]
    raw["days_in_study"] = 10
    raw["date_created"] = "2026-01-10"
    raw["app_open_value"] = [1, np.nan]
    # The second source visit has no observed future outcome. Reversing an ID
    # cannot move it before the observed outcome at the first source visit.
    report = audit_engagement_frame(raw)
    raw["rand_id"] = [2, 10]
    reversed_ids = audit_engagement_frame(raw)
    assert report["future_averages"] == reversed_ids["future_averages"]
    assert report["future_averages"]["raw"]["n_undefined_future_averages"] == 1
    assert report["status"] == "blocked"


def test_repeated_calendar_dates_do_not_assert_simultaneous_visits(tmp_path):
    raw = fixture().query("pid == 'P200'").head(2).copy()
    raw["days_in_study"] = 10
    raw["date_created"] = "2026-01-10"
    report = audit_engagement_frame(raw)
    assert report["status"] == "ok"
    assert "duplicate_assignment_timestamps" in report["warnings"]
    assert report["counts"]["n_duplicate_assignment_timestamp_rows"] == 2
    identity = report["decision_identity"]
    assert identity["within_day_assignment_times_verified"] is False
    assert "Source input order" in identity["within_participant_row_order"]
    assert "Calendar date" in identity["date_created"]
    write_engagement_audit(report, tmp_path)
    text = (tmp_path / "ENGAGEMENT_DATA_AUDIT.txt").read_text()
    assert "repetition does not establish duplicate events, simultaneous assignments" in text
    assert "multiple rows at one timestamp" not in text


def test_malformed_randomization_ids_block_but_numeric_aliases_only_warn():
    raw = fixture().query("pid == 'P200'").copy()
    raw["rand_id"] = raw["rand_id"].astype(object)
    raw.loc[raw.index[0], "rand_id"] = "not-a-numeric-id"
    assert "invalid_randomization_ids" in audit_engagement_frame(raw)["blocking_issues"]
    raw.loc[raw.index[:2], "rand_id"] = ["001", 1]
    report = audit_engagement_frame(raw)
    assert report["status"] == "ok"
    assert "reused_randomization_ids" in report["warnings"]
    assert report["counts"]["n_reused_randomization_id_rows"] == 2
    assert report["counts"]["n_identical_input_records"] == 0


def test_reused_randomization_ids_at_distinct_decisions_do_not_block():
    raw = fixture()
    raw["rand_id"] = 1
    report = audit_engagement_frame(raw)
    assert report["status"] == "ok"
    assert "reused_randomization_ids" in report["warnings"]
    assert report["counts"]["n_reused_randomization_id_rows"] == 24
    assert report["counts"]["n_identical_input_records"] == 0
    assert report["future_averages"]["raw"]["n_starts"] == len(raw)
    assert report["decision_identity"]["unique_event_key_verified"] is False


def test_audit_preserves_all_records_when_identical_rows_require_review():
    raw = fixture().query("pid == 'P200'").copy()
    raw = pd.concat([raw, raw.iloc[[0]]], ignore_index=True)
    before = raw.copy(deep=True)
    report = audit_engagement_frame(raw)
    pd.testing.assert_frame_equal(raw, before)
    assert report["status"] == "blocked"
    assert report["counts"]["n_rows"] == len(raw)
    assert report["future_averages"]["raw"]["n_starts"] == len(raw)
    assert report["counts"]["n_identical_input_records"] == 2
