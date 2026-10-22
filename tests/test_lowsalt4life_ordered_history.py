"""Known visit ordering with explicitly assumed pre-next-visit outcome availability."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import analysis
from application_lowsalt4life import efficiency_comparison as comparison


FIXTURE = (Path(__file__).resolve().parents[1]
           / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv")


def _raw(copies=1):
    raw = pd.read_csv(FIXTURE)
    raw = raw.loc[raw.pid.eq("P200")].copy()
    raw["date_created"] = pd.to_datetime(
        ["2026-01-10"] * 3 + ["2026-01-11", "2026-03-11", "2026-05-10"]
    )
    raw["days_in_study"] = [10, 10, 10, 11, 70, 130]
    # The declared source visit order intentionally differs from rand_id order.
    raw["rand_id"] = [60, 50, 40, 30, 20, 10]
    return pd.concat([raw.assign(pid=f"artificial_copy_{index}")
                      for index in range(copies)], ignore_index=True)


def _source_prepare(raw):
    frame = analysis.normalize_decision_points(raw, "error")
    # The new CLI owns this restoration. Do not use stale suffix utilities
    # after changing the order returned by the historical normalizer.
    frame = frame.sort_values(["pid", "_input_row"], kind="mergesort").reset_index(drop=True)
    frame = analysis.add_phase(frame)
    frame = analysis.add_direction_columns(frame, 0.8, 0.05)
    return analysis.add_future_utilities_and_scores(frame)


def _cache(prepared, outcome="longrun_app_open"):
    frame = comparison._validated_primary_frame(prepared, engagement_history="ordered", outcome=outcome)
    return frame, comparison._participant_cache(frame, outcome=outcome)[0]


def _pair(person, start, current):
    return (person.start_ids == start) & (person.future_positions == current)


def test_same_day_past_scores_include_earlier_visits_exclude_current_and_reset_at_start():
    prepared = _source_prepare(_raw())
    frame, person = _cache(prepared)
    assert frame.rand_id.tolist() == [60, 50, 40, 30, 20, 10]
    increments = frame[[f"g_{direction}" for direction in comparison.DIRECTIONS]].to_numpy()
    increments *= (frame.sent_value - frame.prob_sent).to_numpy()[:, None]
    for index, (start, current) in enumerate(zip(person.start_ids, person.future_positions)):
        np.testing.assert_allclose(person.prefix_scores[index], increments[start:current].sum(axis=0))
    assert person.prefix_scores[_pair(person, 0, 1), 0] == pytest.approx([0.2])
    assert person.prefix_scores[_pair(person, 1, 2), 0] == pytest.approx([-0.8])
    np.testing.assert_array_equal(person.prefix_scores[person.start_ids == person.future_positions], 0)
    changed = prepared.copy()
    changed.loc[1, "sent_value"] = 1
    _, altered = _cache(changed)
    np.testing.assert_array_equal(person.prefix_scores[person.future_positions == 1],
                                  altered.prefix_scores[altered.future_positions == 1])
    assert not np.array_equal(person.prefix_scores[_pair(person, 0, 2)],
                              altered.prefix_scores[_pair(altered, 0, 2)])


def test_f_outcome_history_includes_prior_same_day_visits_and_excludes_prestart_outcomes():
    _, person = _cache(_source_prepare(_raw()))
    # Outcomes are [1,0,1,...]. At visit2, visits0/1 are assumed finalized.
    np.testing.assert_allclose(person.future_base[_pair(person, 0, 2), -4:] * 180,
                               [[1, 2, 1, 2]])
    np.testing.assert_allclose(person.future_base[_pair(person, 1, 2), -4:] * 180,
                               [[1, 2, 0, 1]])
    np.testing.assert_allclose(person.future_base[_pair(person, 2, 2), -2:] * 180,
                               [[0, 0]])


@pytest.mark.parametrize("position,value", [(2, 0), (2, np.nan), (4, 1)])
def test_current_and_future_engagement_do_not_enter_current_q_f_features(position, value):
    raw = _raw()
    _, original = _cache(_source_prepare(raw))
    changed = raw.copy()
    changed.loc[position, "app_open_value"] = value
    _, altered = _cache(_source_prepare(changed))
    current = original.future_positions == 2
    np.testing.assert_array_equal(original.base[current], altered.base[current])
    np.testing.assert_array_equal(original.future_base[current], altered.future_base[current])
    assert not np.array_equal(original.targets, altered.targets)


def test_ordered_prior_engagement_is_unmasked_recomputed_and_not_backfilled():
    prepared = _source_prepare(_raw())
    prepared["_prior_app_open_value"] = np.nan
    prepared["g_prior_engagement"] = 7.0
    frame, _ = _cache(prepared)
    np.testing.assert_array_equal(frame.g_prior_engagement.to_numpy(), [0, 1, -1, 1, 1, -1])
    assert frame.loc[1, "_prior_app_open_value"] == 1
    assert frame.loc[2, "_prior_app_open_value"] == 0
    raw_missing = _raw()
    raw_missing.loc[1, "app_open_value"] = np.nan
    missing_frame, _ = _cache(_source_prepare(raw_missing))
    assert pd.isna(missing_frame.loc[2, "_prior_app_open_value"])
    assert missing_frame.loc[2, "g_prior_engagement"] == 0


def test_reordering_historical_prepared_rows_without_recomputing_utilities_is_rejected():
    stale = analysis.prepare_analysis_frame(_raw(), 0.8, 0.05, "error")
    stale = stale.sort_values(["pid", "_input_row"], kind="mergesort").reset_index(drop=True)
    with pytest.raises(ValueError, match="future utilities/counts are inconsistent"):
        comparison._validated_primary_frame(stale, engagement_history="ordered")


@pytest.mark.parametrize("outcome", comparison.OUTCOME_CODES)
def test_ordered_mode_preserves_rows_and_both_outcome_utilities(outcome):
    prepared = _source_prepare(_raw(copies=4))
    frame, person = _cache(prepared, outcome=outcome)
    assert len(frame) == len(prepared)
    group = frame.loc[frame.pid.eq(person.pid)]
    if outcome == "longrun_app_open":
        np.testing.assert_array_equal(person.targets[:, 0],
                                      group.utility_longrun_app_open.to_numpy()[person.start_ids])
    else:
        np.testing.assert_allclose(person.targets[:, 0], 0.7)
    result = comparison.run_comparison(prepared, seed=827, outer_folds=2, inner_folds=2,
                                       outcome=outcome, engagement_history="ordered")
    assert result["metadata"]["n_primary_starts"] == len(prepared)
    assert result["metadata"]["n_primary_participants"] == 4
    assert result["estimates"].groupby("phase").n_starts.first().sum() == len(prepared)
    metadata = result["metadata"]
    assert metadata["engagement_timing_checked"] is False
    assert metadata["engagement_availability_verified"] is False
    assert metadata["date_created_resolution"] == "calendar_day"
    assert "ASSUMED, not verified" in metadata["engagement_availability_assumption"]
    assert "do not establish simultaneous assignments" in metadata["visit_sequence_assumption"]
    diagnostics = metadata["engagement_history_diagnostics"]
    assert diagnostics["same_calendar_date_group_count"] == 4
    assert diagnostics["same_calendar_date_row_count"] == 12
    assert diagnostics["previous_observed_outcome_count"] == 20
    assert not any("timestamp" in key or "premature" in key or "masked" in key for key in diagnostics)


def test_ordered_mode_requires_chronological_calendar_labels_without_inventing_visit_times():
    prepared = _source_prepare(_raw())
    prepared.loc[1, "date_created"] = pd.Timestamp("2026-01-09")
    with pytest.raises(ValueError, match="calendar dates/timestamps must be chronological"):
        comparison._validated_primary_frame(prepared, engagement_history="ordered")


def test_unknown_cache_history_mode_is_rejected():
    prepared = _source_prepare(_raw())
    frame, _ = _cache(prepared)
    with pytest.raises(ValueError, match="engagement_history"):
        comparison._participant_cache(frame, engagement_history="unknown")
