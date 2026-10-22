"""Distal-SBP comparisons on deterministic copies of the public artificial fixture."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import analysis
from application_lowsalt4life import efficiency_comparison as comparison


SBP = "sbp_improvement_10mmhg"
FIXTURE = (Path(__file__).resolve().parents[1]
           / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv")


def _raw(copies=1):
    frame = pd.read_csv(FIXTURE, parse_dates=["date_created"])
    frame = frame.loc[frame.treatment.eq(analysis.PRIMARY_TREATMENT)].copy()
    frame[["baseline_sbp", "last_sbp"]] = frame[["baseline_sbp", "last_sbp"]].astype(float)
    # Fixed offsets exercise the baseline feature without generating new data.
    return pd.concat([frame.assign(pid=frame.pid + f"_copy{index}",
                                   baseline_sbp=frame.baseline_sbp + 3 * index,
                                   last_sbp=frame.last_sbp + 2 * index)
                      for index in range(copies)], ignore_index=True)


def _prepare(raw):
    return analysis.prepare_analysis_frame(raw, 0.8, 0.05, "error")


def _cache(prepared):
    frame = comparison._validated_primary_frame(prepared, outcome=SBP)
    return frame, comparison._participant_cache(frame, outcome=SBP)


def _run(prepared, **kwargs):
    return comparison.run_comparison(prepared, outcome=SBP, seed=719,
                                     outer_folds=2, inner_folds=2, **kwargs)


@pytest.fixture(scope="module")
def sbp_result():
    prepared = _prepare(_raw(copies=4))
    return prepared, _run(prepared)


def test_terminal_sbp_response_and_hand_calculated_direct_score_sign_and_scale():
    prepared = _prepare(_raw())
    frame, cached = _cache(prepared)
    person = cached[0]
    assert person.families == ("full_utility",)
    assert person.targets.shape == (21, 1)
    np.testing.assert_allclose(person.targets, 0.7)
    # First participant: six assignments [1,0,1,1,0,1] at p=.8.
    # First-phase future scores are -.8 and -1, each multiplied by U=.7.
    assert person.direct[0, 0] == pytest.approx(-1.26)
    for cached_person in cached:
        group = frame.loc[frame.pid.eq(cached_person.pid)]
        utility = (group.baseline_sbp.iloc[0] - group.last_sbp.iloc[0]) / 10
        increments = group[[f"g_{name}" for name in comparison.DIRECTIONS]].to_numpy()
        increments *= (group.sent_value - group.prob_sent).to_numpy()[:, None]
        scores = np.cumsum(increments[::-1], axis=0)[::-1]
        for phase_index, phase in enumerate(comparison.PHASES):
            expected = utility * scores[group.phase.eq(phase)].sum(axis=0)
            np.testing.assert_allclose(cached_person.direct[phase_index], expected)
    changed = prepared.copy()
    changed.loc[changed.pid.eq(person.pid), "last_sbp"] -= 10
    _, changed_cache = _cache(changed)
    np.testing.assert_allclose(changed_cache[0].targets - person.targets, 1)
    # Terminal utility never uses the engagement remaining-reward response.
    engagement_cache = comparison._participant_cache(comparison._validated_primary_frame(prepared))
    assert not np.all(engagement_cache[0].targets[:, 1] == engagement_cache[0].targets[0, 1])


def test_baseline_is_a_predictor_but_final_sbp_and_historical_adjustment_are_not(sbp_result):
    prepared, original_result = sbp_result
    _, original_cache = _cache(prepared)
    changed = prepared.copy()
    changed["last_sbp"] -= 5
    changed["utility_sbp_improvement_10mmhg"] = np.arange(len(changed)) * 1000
    _, altered_cache = _cache(changed)
    for original, altered in zip(original_cache, altered_cache):
        np.testing.assert_array_equal(original.base, altered.base)
        np.testing.assert_array_equal(original.future_base, altered.future_base)
        np.testing.assert_allclose(altered.targets - original.targets, 0.5)
        baseline = prepared.loc[prepared.pid.eq(original.pid), "baseline_sbp"].iloc[0] / 100
        np.testing.assert_allclose(original.base[:, -1], baseline)
        np.testing.assert_allclose(original.future_base[:, original.base.shape[1] - 1], baseline)
    poisoned = prepared.copy()
    poisoned["utility_sbp_improvement_10mmhg"] = np.arange(len(poisoned)) * 1000
    pd.testing.assert_frame_equal(original_result["estimates"], _run(poisoned)["estimates"])


def test_repreparing_changed_heldout_final_sbp_cannot_change_own_training_models(sbp_result):
    prepared, original = sbp_result
    fold = sorted(original["fold_models"])[0]
    before = original["fold_models"][fold]
    heldout = set(before["validation_pids"])
    training = set(before["training_pids"])
    raw = _raw(copies=4)
    raw.loc[raw.pid.isin(heldout), "last_sbp"] += 7
    changed_prepared = _prepare(raw)
    # The historical global OLS adjustment can change training participants too.
    # The new SBP pipeline must ignore it even after a fresh raw-data preparation.
    assert np.any(prepared.loc[prepared.pid.isin(training), "utility_sbp_improvement_10mmhg"].to_numpy()
                  != changed_prepared.loc[changed_prepared.pid.isin(training),
                                          "utility_sbp_improvement_10mmhg"].to_numpy())
    changed = _run(changed_prepared)
    after = changed["fold_models"][fold]
    np.testing.assert_array_equal(before["coefficients"]["full_utility"],
                                  after["coefficients"]["full_utility"])
    for model in ("full", "restricted"):
        np.testing.assert_array_equal(before["future_score_models"][model]["coefficients"],
                                      after["future_score_models"][model]["coefficients"])
    for original_inner, changed_inner in zip(before["inner_models"], after["inner_models"]):
        np.testing.assert_array_equal(original_inner["coefficients"]["full_utility"],
                                      changed_inner["coefficients"]["full_utility"])
    before_calibration = original["calibration_diagnostics"]
    after_calibration = changed["calibration_diagnostics"]
    pd.testing.assert_frame_equal(before_calibration.loc[before_calibration.outer_fold.eq(fold)],
                                  after_calibration.loc[after_calibration.outer_fold.eq(fold)])


@pytest.mark.parametrize("engagement_history", ["completed", "previous"])
def test_trailing_missing_engagement_does_not_remove_sbp_starts(engagement_history):
    raw = _raw(copies=2)
    raw.loc[raw.days_in_study.ge(130), "app_open_value"] = np.nan
    prepared = _prepare(raw)
    assert prepared.loc[prepared.days_in_study.ge(130), "_future_app_count"].eq(0).all()
    result = _run(prepared, engagement_history=engagement_history)
    assert result["metadata"]["n_primary_starts"] == len(prepared)
    assert result["metadata"]["n_primary_participants"] == 4
    assert result["estimates"].groupby("phase").n_starts.first().sum() == len(prepared)
    with pytest.raises(ValueError, match="future outcome count"):
        comparison.run_comparison(prepared, outer_folds=2, inner_folds=2)


def test_sbp_does_not_require_any_future_engagement_utility_columns():
    raw = _raw(copies=2)
    raw["app_open_value"] = np.nan
    prepared = _prepare(raw).drop(columns=["_future_app_sum", "_future_app_count",
                                          "utility_longrun_app_open", "utility_sbp_improvement_10mmhg"])
    result = _run(prepared)
    assert result["metadata"]["n_primary_starts"] == len(prepared)
    assert result["estimates"].estimate.notna().all()


@pytest.mark.parametrize("column", ["baseline_sbp", "last_sbp"])
@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_missing_or_nonfinite_sbp_is_rejected_without_sample_selection(column, value):
    prepared = _prepare(_raw(copies=2))
    prepared.loc[prepared.index[0], column] = value
    report = comparison.audit_sbp_endpoints(prepared)
    assert report["status"] == "blocked"
    assert report["counts"][f"n_nonfinite_{column}_rows"] == 1
    with pytest.raises(ValueError, match="no participants or starts are silently removed"):
        _run(prepared)


@pytest.mark.parametrize("column", ["baseline_sbp", "last_sbp"])
def test_inconsistent_repeated_sbp_is_rejected_and_tolerance_is_explicit(column):
    prepared = _prepare(_raw(copies=2))
    prepared.loc[prepared.index[1], column] += 2e-10
    report = comparison.audit_sbp_endpoints(prepared)
    assert report["counts"][f"n_inconsistent_{column}_participants"] == 1
    with pytest.raises(ValueError, match=f"inconsistent_{column}"):
        _run(prepared)
    prepared.loc[prepared.index[1], column] -= 1.5e-10
    frame, people = _cache(prepared)
    assert frame.loc[frame.pid.eq(people[0].pid), column].nunique() == 1
    assert report["consistency_atol_mmhg"] == 1e-10


def test_public_endpoint_audit_never_exposes_values_or_ids_and_detects_missing_columns():
    raw = _raw()
    raw["pid"] = "PRIVATE_PARTICIPANT"
    raw["last_sbp"] = "PRIVATE_CELL"
    report = comparison.audit_sbp_endpoints(raw)
    assert report["status"] == "blocked"
    encoded = json.dumps(report, allow_nan=False)
    assert "PRIVATE_PARTICIPANT" not in encoded and "PRIVATE_CELL" not in encoded
    missing = comparison.audit_sbp_endpoints(raw.drop(columns="last_sbp"))
    assert missing["status"] == "blocked"
    assert missing["missing_required_columns"] == ["last_sbp"]


def test_sbp_unequal_phase_counts_retain_participants_without_starts():
    raw = _raw(copies=3)
    raw = raw.loc[~(raw.pid.eq("P200_copy0") & raw.days_in_study.ge(60))
                  & ~(raw.pid.eq("P201_copy1") & raw.days_in_study.eq(130))]
    prepared = _prepare(raw)
    result = _run(prepared)
    totals = result["participant_totals"]
    no_start = totals.loc[totals.pid.eq("P200_copy0") & totals.phase.eq("month_5_6")]
    assert no_start[["numerator", "denominator", "control", "future_control"]].eq(0).all().all()
    assert result["estimates"].n_participants.eq(6).all()
    assert result["estimates"].groupby("phase").n_starts.first().sum() == len(prepared)


def test_sbp_uses_one_full_utility_family_and_shared_q_for_all_refinements(sbp_result):
    prepared, result = sbp_result
    _, cached = _cache(prepared)
    people = {person.pid: index for index, person in enumerate(cached)}
    assert result["estimates"].family.eq("full_utility").all()
    assert len(result["estimates"]) == 72
    totals = result["participant_totals"].set_index(["pid", "phase", "direction", "estimator"])
    for model in result["fold_models"].values():
        training = np.asarray([people[pid] for pid in model["training_pids"]])
        expected_q = comparison._fit_coefficients(cached, training, 1e-6)
        assert set(model["coefficients"]) == {"full_utility"}
        np.testing.assert_array_equal(expected_q["full_utility"], model["coefficients"]["full_utility"])
        for pid in model["validation_pids"]:
            x, z = comparison._evaluate(cached[people[pid]], expected_q)
            future = comparison._evaluate_future_score(cached[people[pid]], model["future_score_models"])
            for phase_index, phase in enumerate(comparison.PHASES):
                for direction_index, direction in enumerate(comparison.DIRECTIONS):
                    key = (pid, phase, direction)
                    unit = totals.loc[(*key, "unit_prefix"), "numerator"]
                    assert unit == pytest.approx(x[0, phase_index, direction_index] - z[0, phase_index, direction_index])
                    for method, f_model in zip(comparison.F_METHODS, ("full", "restricted")):
                        assert totals.loc[(*key, method), "numerator"] == pytest.approx(
                            unit - future[f_model][phase_index, direction_index])
    metadata = result["metadata"]
    assert metadata["outcome_code"] == SBP
    assert metadata["families"] == ["full_utility"]
    assert metadata["diagnostic_family"] is None and metadata["legacy_tail_caveat"] is None
    assert "historical global OLS" in metadata["baseline_adjustment_policy"]
    assert "no utility prefix is removed" in metadata["terminal_target_note"]


def test_default_engagement_outcome_and_explicit_selector_are_identical():
    prepared = _prepare(_raw(copies=2))
    default = comparison.run_comparison(prepared, seed=719, outer_folds=2, inner_folds=2)
    explicit = comparison.run_comparison(prepared, seed=719, outer_folds=2, inner_folds=2,
                                          outcome="longrun_app_open")
    for key in ("estimates", "participant_totals", "calibration_diagnostics", "future_score_diagnostics"):
        pd.testing.assert_frame_equal(default[key], explicit[key])


def test_unknown_outcome_selector_is_rejected():
    with pytest.raises(ValueError, match="outcome must be"):
        comparison.run_comparison(_prepare(_raw()), outcome="unknown")
