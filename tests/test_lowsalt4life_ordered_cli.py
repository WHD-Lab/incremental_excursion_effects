"""Source visit order must be restored before deriving any analysis history."""

import json

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import compare_efficiency as cli


def _source(tmp_path):
    raw = pd.read_csv(cli.SYNTHETIC_FIXTURE)
    raw = raw.loc[raw.pid.eq("P200")].copy()
    raw["rand_id"] = [60, 50, 40, 30, 20, 10]
    raw["days_in_study"] = [10, 10, 10, 11, 70, 130]
    raw["date_created"] = ["2026-01-10"] * 3 + ["2026-01-11", "2026-03-11", "2026-05-10"]
    raw = pd.concat([raw.assign(pid=f"artificial_{i}") for i in range(4)], ignore_index=True)
    path = tmp_path / "artificial.csv"
    raw.to_csv(path, index=False)
    return path, raw


def test_prepare_restores_source_sequence_before_lags_suffix_counts_utilities_and_scores(tmp_path):
    source, raw = _source(tmp_path)
    frame = cli.prepare_data(source, .8, .05, "error")
    assert frame.rand_id.tolist() == raw.rand_id.tolist()
    for _, group in frame.groupby("pid", sort=False):
        np.testing.assert_allclose(group._prior_app_open_value, [np.nan, 1, 0, 1, 1, 0], equal_nan=True)
        np.testing.assert_array_equal(group._future_app_count, [6, 5, 4, 3, 2, 1])
        np.testing.assert_allclose(group.utility_longrun_app_open, [4/6, 3/5, 3/4, 2/3, 1/2, 1])
        expected = (group.sent_value - group.prob_sent).to_numpy()[::-1].cumsum()[::-1]
        np.testing.assert_allclose(group.score_dosage, expected)
    metadata = frame.attrs["visit_order_preparation"]
    assert metadata["n_rows_repositioned_vs_legacy_rand_id_sort"] == 8
    assert metadata["n_participants_reordered_vs_legacy_rand_id_sort"] == 4
    assert metadata["histories_and_suffix_utilities_recomputed_after_order_restoration"]


def test_source_sequence_validation_does_not_silently_sort_decreasing_days(tmp_path):
    source, raw = _source(tmp_path)
    raw.loc[1, "date_created"] = "2026-01-09"
    raw.to_csv(source, index=False)
    with pytest.raises(ValueError, match="Source participant visit order must be chronological"):
        cli.prepare_data(source, .8, .05, "error")


def test_both_outputs_record_same_day_assumptions_and_recomputed_source_order(tmp_path):
    source, raw = _source(tmp_path)
    # An explicitly excluded invalid-probability row does not alter order among
    # retained rows or silently remove additional participants/starts.
    invalid = raw.iloc[[0]].assign(prob_sent=1)
    pd.concat([raw, invalid], ignore_index=True).to_csv(source, index=False)
    out = tmp_path / "both"
    assert cli.main(["--input", str(source), "--out", str(out), "--outcome", "both",
                     "--invalid-prob-action", "drop", "--outer-folds", "2",
                     "--inner-folds", "2", "--seed", "827"]) == 0
    root = json.loads((out / "efficiency_manifest.json").read_text())
    assert root["schema_version"] == 5 and root["status"] == "complete"
    assert root["settings"]["engagement_history"] == "ordered"
    assert root["common_participant_folds"]
    assert root["analysis_assumptions"]["previous_engagement_finalized_before_next_assignment"] == "assumed_for_paper"
    assert root["visit_order_preparation"]["n_participants_reordered_vs_legacy_rand_id_sort"] == 4
    for outcome in ("engagement", "sbp"):
        child = json.loads((out / outcome / "efficiency_manifest.json").read_text())
        analysis = child["analysis"]
        assert analysis["n_primary_starts"] == len(raw)
        assert analysis["n_dropped_invalid_prob_rows"] == 1
        assert analysis["engagement_timing_checked"] is False
        assert analysis["engagement_availability_verified"] is False
        assert analysis["engagement_history_diagnostics"]["same_calendar_date_row_count"] == 12
        assert analysis["visit_order_preparation"] == root["visit_order_preparation"]
        note = (out / outcome / "READ_ME.txt").read_text()
        assert "ASSUMED finalized" in note
        assert "date_created must represent assignment time" not in note
