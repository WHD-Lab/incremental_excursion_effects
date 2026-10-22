"""Availability checks using fixed edits/copies of the existing artificial fixture."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import analysis
from application_lowsalt4life import efficiency_comparison as comparison


FIXTURE = (Path(__file__).resolve().parents[1]
           / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv")


def _raw(minutes, copies=1):
    raw = pd.read_csv(FIXTURE)
    raw = raw.loc[raw["pid"].eq("P200")].iloc[:len(minutes)].copy()
    raw["date_created"] = pd.Timestamp("2026-01-10T00:00:00Z") + pd.to_timedelta(minutes, unit="m")
    raw["days_in_study"] = 10 + np.asarray(minutes) / 1440
    return pd.concat([raw.assign(pid=f"artificial_copy_{index}")
                      for index in range(copies)], ignore_index=True)


def _prepare(raw):
    return analysis.prepare_analysis_frame(raw, 0.8, 0.05, "error")


def _cache(raw):
    frame = comparison._validated_primary_frame(_prepare(raw))
    return frame, comparison._participant_cache(frame)[0]


def _pair(person, start, current):
    return (person.start_ids == start) & (person.future_positions == current)


@pytest.mark.parametrize("gap", [0, 29])
def test_pending_immediate_previous_is_masked_without_changing_rows_utility_or_other_directions(gap):
    prepared = _prepare(_raw([0, gap, 60, 120, 180, 240]))
    original = prepared.copy(deep=True)
    frame = comparison._validated_primary_frame(prepared)
    assert pd.isna(frame.loc[1, "_prior_app_open_value"])
    assert frame.loc[1, "g_prior_engagement"] == 0
    assert original.loc[1, "_prior_app_open_value"] == 1
    unchanged = ["pid", "sent_value", "app_open_value", "prob_sent", "phase",
                 "_future_app_sum", "_future_app_count", "utility_longrun_app_open",
                 "g_dosage", "g_current_policy", "g_context_reallocation"]
    pd.testing.assert_frame_equal(frame[unchanged], original[unchanged], check_dtype=False)
    pd.testing.assert_frame_equal(prepared, original)
    diagnostics = frame.attrs["engagement_history_diagnostics"]
    assert diagnostics["premature_previous_outcome_count"] == 1
    assert diagnostics["masked_previous_outcome_count"] == 1
    assert diagnostics["prior_engagement_direction_changed_count"] == 1
    assert diagnostics["n_primary_rows"] == len(prepared)


@pytest.mark.parametrize("gap", [0, 29])
def test_explicit_previous_history_keeps_historical_short_gap_rejection(gap):
    prepared = _prepare(_raw([0, gap, 60, 120, 180, 240]))
    with pytest.raises(ValueError, match="30-minute"):
        comparison._validated_primary_frame(prepared, engagement_history="previous")


def test_exactly_thirty_minutes_closes_previous_window():
    frame, _ = _cache(_raw([0, 30, 60, 90, 120, 150]))
    assert frame.loc[1, "_prior_app_open_value"] == 1
    assert frame.loc[1, "g_prior_engagement"] == 1
    assert frame.attrs["engagement_history_diagnostics"]["masked_previous_outcome_count"] == 0


def test_closed_older_engagement_does_not_backfill_pending_immediate_previous():
    frame, person = _cache(_raw([0, 40, 50, 90, 120, 150]))
    assert pd.isna(frame.loc[2, "_prior_app_open_value"])
    assert frame.loc[2, "g_prior_engagement"] == 0
    # The older closed response remains available to the cumulative F features.
    np.testing.assert_allclose(person.future_base[_pair(person, 0, 2), -4:-2] * 180,
                               [[1, 1]])


@pytest.mark.parametrize("outcome_position,value", [(1, 1), (1, np.nan), (2, 0), (2, np.nan)])
def test_pending_previous_or_current_outcome_value_and_missingness_cannot_change_predictors(
    outcome_position, value,
):
    raw = _raw([0, 40, 50, 90, 120, 150])
    _, original = _cache(raw)
    changed = raw.copy()
    changed.loc[outcome_position, "app_open_value"] = value
    frame, altered = _cache(changed)
    at_current = original.future_positions == 2
    np.testing.assert_array_equal(original.base[at_current], altered.base[at_current])
    np.testing.assert_array_equal(original.future_base[at_current], altered.future_base[at_current])
    np.testing.assert_array_equal(original.prefix_scores[at_current], altered.prefix_scores[at_current])
    assert frame.loc[2, "g_prior_engagement"] == 0
    assert not np.array_equal(original.targets, altered.targets)


def test_timestamp_safe_prefix_excludes_all_tied_actions_even_when_start_is_inside_tied_group():
    raw = _raw([0, 0, 0, 30, 60, 90])
    frame, original = _cache(raw)
    times = frame["date_created"].to_numpy()
    increments = (frame[[f"g_{name}" for name in comparison.DIRECTIONS]].to_numpy()
                  * (frame["sent_value"] - frame["prob_sent"]).to_numpy()[:, None])
    expected = []
    for start, current in zip(original.start_ids, original.future_positions):
        available = [index for index in range(start, current) if times[index] < times[current]]
        expected.append(increments[available].sum(axis=0) if available else np.zeros(4))
    np.testing.assert_allclose(original.prefix_scores, expected, rtol=0, atol=1e-15)
    np.testing.assert_array_equal(original.prefix_scores[original.future_positions < 3], 0)
    assert np.any(original.prefix_scores[original.future_positions == 3] != 0)
    changed = raw.copy()
    changed.loc[0, "sent_value"] = 0
    _, altered = _cache(changed)
    at_tied_decisions = original.future_positions < 3
    np.testing.assert_array_equal(original.future_base[at_tied_decisions],
                                  altered.future_base[at_tied_decisions])
    diagnostics = frame.attrs["engagement_history_diagnostics"]
    assert diagnostics["same_timestamp_row_count"] == 3
    assert diagnostics["same_timestamp_group_count"] == 1


def test_since_start_completed_totals_exclude_prestart_assignment_with_later_window_closure():
    _, person = _cache(_raw([0, 20, 35, 60, 90, 120]))
    # At minute35, the minute0 response is closed but precedes the minute20 start.
    # Feature order: all opened/count, since-start opened/count.
    np.testing.assert_allclose(person.future_base[_pair(person, 1, 2), -4:] * 180,
                               [[1, 1, 0, 0]])
    # At minute60 the minute20 response is also closed (and is zero).
    np.testing.assert_allclose(person.future_base[_pair(person, 1, 3), -4:] * 180,
                               [[1, 2, 0, 1]])


def test_default_comparison_reports_availability_rules_and_retains_counts_and_dosage_score():
    prepared = _prepare(_raw([0, 0, 29, 60, 90, 120], copies=4))
    result = comparison.run_comparison(prepared, seed=701, outer_folds=2, inner_folds=2)
    metadata = result["metadata"]
    assert metadata["engagement_history"] == "completed"
    assert metadata["n_primary_starts"] == len(prepared)
    assert metadata["engagement_history_diagnostics"]["same_timestamp_row_count"] == 8
    assert metadata["engagement_history_diagnostics"]["prior_engagement_direction_changed_count"] == 8
    assert "no older-outcome backfill" in metadata["engagement_history_definition"]
    assert "supporting prior-engagement direction" in metadata["prior_engagement_direction_note"]
    assert "no full C-efficiency claim" in metadata["past_score_history_definition"]
    totals = result["participant_totals"]
    direct = totals.loc[(totals["estimator"] == "direct") & (totals["direction"] == "dosage")]
    expected = prepared.assign(
        contribution=prepared["utility_longrun_app_open"] * prepared["score_dosage"]
    ).groupby(["pid", "phase"])["contribution"].sum()
    expected_counts = prepared.groupby(["pid", "phase"]).size()
    for row in direct.itertuples():
        assert row.numerator == pytest.approx(expected.get((row.pid, row.phase), 0))
        assert row.denominator == expected_counts.get((row.pid, row.phase), 0)


def test_completed_and_previous_modes_agree_when_every_previous_window_is_closed():
    prepared = _prepare(_raw([0, 60, 120, 180, 240, 300], copies=4))
    completed = comparison.run_comparison(prepared, seed=702, outer_folds=2, inner_folds=2)
    previous = comparison.run_comparison(prepared, seed=702, outer_folds=2, inner_folds=2,
                                         engagement_history="previous")
    pd.testing.assert_frame_equal(completed["estimates"], previous["estimates"])
    pd.testing.assert_frame_equal(completed["participant_totals"], previous["participant_totals"])


def test_unknown_history_mode_is_rejected():
    with pytest.raises(ValueError, match="engagement_history"):
        comparison.run_comparison(_prepare(_raw([0, 60])), engagement_history="latest")
