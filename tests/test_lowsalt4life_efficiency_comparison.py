"""Deterministic validation using the existing public, artificial fixture.

Copies of fixture trajectories exercise participant holdouts; no Monte Carlo
data generator or private application data are used.
"""

from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life.analysis import (
    PRIMARY_TREATMENT,
    _tail_feature_matrix,
    prepare_analysis_frame,
)
from application_lowsalt4life.efficiency_comparison import (
    augmented_pair_contributions,
    calibrate_ratio_prefix,
    future_score_contributions,
    future_score_targets,
    prefix_contributions,
    run_comparison,
    summarize_participant_totals,
)
from application_lowsalt4life import compare_efficiency as cli
from application_lowsalt4life import efficiency_comparison as comparison


FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "application_lowsalt4life"
    / "data"
    / "synthetic"
    / "engage_distal_synthetic.csv"
)


def _raw_fixed_fixture(copies=1):
    raw = pd.read_csv(FIXTURE, parse_dates=["date_created"])
    raw = raw.loc[raw["treatment"].eq(PRIMARY_TREATMENT)].copy()
    pieces = []
    for copy in range(copies):
        piece = raw.copy()
        piece["pid"] = piece["pid"].astype(str) + f"_copy{copy}"
        piece["rand_id"] += 10000 * copy
        pieces.append(piece)
    return pd.concat(pieces, ignore_index=True)


def _prepare(raw):
    return prepare_analysis_frame(
        raw,
        policy_reference_probability=0.8,
        policy_smoothing_width=0.05,
        invalid_prob_action="error",
    )


@pytest.fixture(scope="module")
def comparison_with_uneven_counts():
    raw = _raw_fixed_fixture(copies=4)
    # A deterministic omission in the public fixture makes starting-point
    # counts unequal, so participant ratio calculations cannot collapse to
    # ordinary unweighted participant means.
    omit = (raw["pid"].eq("P200_copy0") & raw["days_in_study"].eq(20)) | (
        raw["pid"].eq("P200_copy2") & raw["days_in_study"].ge(120)
    )
    raw.loc[
        raw["pid"].eq("P201_copy1") & raw["days_in_study"].eq(70),
        "app_open_value",
    ] = np.nan
    prepared = _prepare(raw.loc[~omit].copy())
    result = run_comparison(
        prepared, seed=803, outer_folds=2, inner_folds=2
    )
    return prepared, result


def test_prefix_is_exclusive_resets_at_start_and_has_no_current_direction_factor():
    controls = prefix_contributions(
        actions=np.array([1.0, 0.0, 1.0, 0.0, 1.0]),
        probabilities=np.array([0.2, 0.6, 0.3, 0.6, 0.3]),
        directions=np.array([2.0, -1.0, 0.0, -1.0, 0.0]),
        contrasts=np.array([3.0, 5.0, 7.0, 5.0, 7.0]),
        start_ids=np.array([10, 10, 10, 20, 20]),
    )
    # Prior score prefixes are [0, 1.6, 2.2] and [0, .6].
    # Current direction is zero for the two nonzero positive controls.
    np.testing.assert_allclose(controls, [0.0, -4.8, 10.78, 0.0, 2.94])


def test_future_score_targets_are_strictly_future_and_reset_for_interleaved_starts():
    # Start 10 uses positions 0, 2, 4; start 20 uses 1, 3. These need not
    # have the same Q contrast, even when they share a future decision.
    probability = np.array([0.2, 0.5, 0.4, 0.8, 0.25])
    direction = np.array([[2.0, -1.0], [1.0, 2.0], [0.0, 3.0], [-2.0, 1.0], [4.0, 0.0]])
    contrast = np.array([3.0, 5.0, 7.0, 11.0, 13.0])
    result = future_score_targets(
        probability, direction, contrast, np.array([10, 20, 10, 20, 10])
    )
    # Current p(1-p)g*delta is excluded. Last observed pairs have J=0
    # as a training response; this does not force their fitted F to zero.
    np.testing.assert_allclose(
        result,
        [[9.75, 5.04], [-3.52, 1.76], [9.75, 0.0], [0.0, 0.0], [0.0, 0.0]],
    )


def test_future_score_control_uses_current_residual_without_an_extra_direction():
    # Current direction need not be nonzero: F represents a contrast in
    # later sensitivity, which already contains the later g values.
    action = np.array([0.0, 1.0, 1.0])
    probability = np.array([0.2, 0.6, 0.3])
    contrasts = np.array([[3.0, -2.0], [5.0, 7.0], [-4.0, 0.0]])
    result = future_score_contributions(action, probability, contrasts)
    np.testing.assert_allclose(result, [[-0.6, 0.4], [2.0, 2.8], [-2.8, 0.0]])


def test_fixed_future_score_controls_center_under_exact_known_randomization():
    # Enumerate the two possible current assignments; no sampled data are
    # used. A misspecified predictable action contrast remains centered.
    for probability in (0.2, 0.8):
        control = future_score_contributions(
            np.array([0.0, 1.0]), np.full(2, probability),
            np.array([[11.0, -3.0], [11.0, -3.0]]),
        )
        np.testing.assert_allclose(
            np.array([1.0 - probability, probability]) @ control,
            np.zeros(2), atol=1e-14,
        )


def test_future_count_counterexample_requires_full_utility_augmentation():
    # Exhaust all four equally likely assignments, with no data generation:
    # Y1=1; Y2=0 is observed only if A2=1; U1=1/(1+A2).
    actions = np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])
    utility = 1.0 / (1.0 + actions[:, 1])
    direct = utility * (actions - 0.5).sum(axis=1)
    flat_action = actions.ravel()
    probabilities = np.full(8, 0.5)
    directions = np.ones(8)
    full = augmented_pair_contributions(
        flat_action,
        probabilities,
        directions,
        np.repeat(utility, 2),
        np.tile([0.75, 1.0], 4),
        np.tile([0.75, 0.5], 4),
    ).reshape(4, 2).sum(axis=1)
    legacy = augmented_pair_contributions(
        flat_action,
        probabilities,
        directions,
        np.column_stack([utility, np.zeros(4)]).ravel(),
        np.tile([0.75, 0.0], 4),
        np.tile([0.75, 0.0], 4),
    ).reshape(4, 2).sum(axis=1)
    prefix = prefix_contributions(
        flat_action,
        probabilities,
        directions,
        np.tile([0.0, -0.5], 4),
        np.repeat(np.arange(4), 2),
    ).reshape(4, 2).sum(axis=1)
    assert direct.mean() == pytest.approx(-1.0 / 8.0)
    assert full.mean() == pytest.approx(direct.mean())
    assert legacy.mean() == pytest.approx(0.0)
    assert prefix.mean() == pytest.approx(0.0)
    assert (full - prefix).mean() == pytest.approx(-1.0 / 8.0)
    assert np.var(prefix) > 0.0


def test_ratio_calibration_uses_participant_count_residuals():
    numerator = np.array([2.0, 3.0, 7.0, 8.0])
    control = np.array([1.0, -1.0, 2.0, 0.0])
    count = np.array([1.0, 2.0, 3.0, 4.0])
    result = calibrate_ratio_prefix(numerator, control, count)
    # theta=2 and zbar=.2 give X-theta*M=[0,-1,1,0] and
    # Z-zbar*M=[.8,-1.4,1.4,-.8]: slope=2.8/5.2=7/13.
    assert result["theta"] == pytest.approx(2.0)
    assert result["raw_lambda"] == pytest.approx(7.0 / 13.0)
    assert result["lambda"] == pytest.approx(7.0 / 13.0)
    # Adding a constant to every starting-point contribution changes the
    # ratio's mean, but not its participant influence residuals.
    shifted = calibrate_ratio_prefix(numerator + 11.0 * count, control, count)
    assert shifted["theta"] == pytest.approx(13.0)
    assert shifted["lambda"] == pytest.approx(result["lambda"])


@pytest.mark.parametrize(("multiplier", "expected"), [(2.0, 1.0), (-1.0, 0.0)])
def test_ratio_calibration_clips_population_projection(multiplier, expected):
    controls = np.array([-2.0, -1.0, 1.0, 2.0])
    result = calibrate_ratio_prefix(
        3.0 + multiplier * controls, controls, np.ones(4)
    )
    assert result["raw_lambda"] == pytest.approx(multiplier)
    assert result["lambda"] == pytest.approx(expected)


def test_ratio_calibration_detects_zero_ratio_control_variance():
    counts = np.array([1.0, 2.0, 3.0, 4.0])
    result = calibrate_ratio_prefix(
        np.array([2.0, 3.0, 7.0, 8.0]), 0.25 * counts, counts
    )
    # Raw control totals vary, but their ratio influence residual is zero.
    assert result["lambda"] == 0.0
    assert result["calibration_variance"] == pytest.approx(0.0)
    assert result["status"] != "ok"


def test_participant_ratio_standard_error_with_uneven_start_counts():
    result = summarize_participant_totals(
        np.array([2.0, 3.0, 7.0, 8.0]),
        np.array([1.0, 2.0, 3.0, 4.0]),
    )
    assert result["estimate"] == pytest.approx(2.0)
    # Participant influence values [0,-.4,.4,0], not row-level errors.
    assert result["se"] == pytest.approx(np.sqrt(2.0 / 75.0))
    assert result["n_participants"] == 4
    assert result["n_starts"] == 10


def test_zero_future_observation_count_is_rejected_instead_of_dropped():
    raw = _raw_fixed_fixture(copies=4)
    pid = raw["pid"].iloc[0]
    final_index = raw.loc[raw["pid"].eq(pid), "days_in_study"].idxmax()
    raw.loc[final_index, "app_open_value"] = np.nan
    prepared = _prepare(raw)
    assert prepared.loc[prepared["pid"].eq(pid), "_future_app_count"].iloc[-1] == 0
    with pytest.raises(ValueError, match="(?i)(count|denominator|utility|finite)"):
        run_comparison(prepared, outer_folds=2, inner_folds=2)


def test_zero_start_participants_remain_and_unsupported_phase_falls_back():
    raw = _raw_fixed_fixture(copies=3)
    keep = raw["days_in_study"].lt(120) | raw["pid"].eq("P200_copy0")
    prepared = _prepare(raw.loc[keep].copy())
    result = run_comparison(
        prepared, seed=222, outer_folds=3, inner_folds=2
    )
    totals = result["participant_totals"]
    phase = totals.loc[totals["phase"].eq("month_5_6")]
    empty = phase.loc[~phase["pid"].eq("P200_copy0")]
    assert empty["pid"].nunique() == 5
    assert empty[["numerator", "denominator", "control", "future_control"]].eq(0.0).all().all()
    assert phase.groupby(["family", "direction", "estimator"])["pid"].nunique().eq(6).all()

    calibration = result["calibration_diagnostics"]
    calibration = calibration.loc[calibration["phase"].eq("month_5_6")]
    assert calibration["lambda"].eq(0.0).all()
    assert calibration["status"].eq("unsupported_phase").all()
    estimates = result["estimates"]
    estimates = estimates.loc[estimates["phase"].eq("month_5_6")]
    assert estimates["n_participants"].eq(6).all()
    assert estimates["n_participants_with_starts"].eq(1).all()
    assert estimates["n_starts"].eq(2).all()
    assert estimates["se"].isna().all()


def test_mixed_treatment_labels_within_primary_participant_are_rejected():
    prepared = _prepare(_raw_fixed_fixture(copies=3))
    prepared.loc[prepared.index[0], "treatment"] = "App + Optimized JITAI"
    with pytest.raises(ValueError, match="(?i)(multiple treatment|mixed|label)"):
        run_comparison(prepared, outer_folds=3, inner_folds=2)


@pytest.mark.parametrize("gap_minutes", [0, 29])
def test_previous_engagement_window_must_close_before_next_decision(gap_minutes):
    raw = _raw_fixed_fixture(copies=3)
    indices = raw.index[raw["pid"].eq("P200_copy0")]
    first, second = indices[:2]
    raw.loc[second, "date_created"] = (
        raw.loc[first, "date_created"] + pd.Timedelta(minutes=gap_minutes)
    )
    raw.loc[second, "days_in_study"] = raw.loc[first, "days_in_study"]
    with pytest.raises(ValueError, match="(?i)(30-minute|prior engagement)"):
        run_comparison(_prepare(raw), outer_folds=3, inner_folds=2,
                       engagement_history="previous")


def test_exactly_thirty_minutes_between_decisions_is_accepted():
    raw = _raw_fixed_fixture(copies=3)
    indices = raw.index[raw["pid"].eq("P200_copy0")]
    first, second = indices[:2]
    raw.loc[second, "date_created"] = (
        raw.loc[first, "date_created"] + pd.Timedelta(minutes=30)
    )
    raw.loc[second, "days_in_study"] = raw.loc[first, "days_in_study"]
    prepared = _prepare(raw)
    result = run_comparison(prepared, outer_folds=3, inner_folds=2)
    assert result["metadata"]["n_primary_starts"] == len(prepared)
    assert result["metadata"]["engagement_window_minutes"] == 30
    assert result["metadata"]["engagement_timing_checked"] is True


def test_missing_decision_timestamp_is_rejected():
    prepared = _prepare(_raw_fixed_fixture(copies=3))
    prepared.loc[prepared.index[0], "date_created"] = pd.NaT
    with pytest.raises(ValueError, match="(?i)timestamp"):
        run_comparison(prepared, outer_folds=3, inner_folds=2)


def test_outer_holdout_outcomes_cannot_change_own_models_or_calibration():
    raw = _raw_fixed_fixture(copies=4)
    prepared = _prepare(raw)
    original = run_comparison(
        prepared, seed=417, outer_folds=2, inner_folds=2
    )
    fold = sorted(original["fold_models"])[0]
    model = original["fold_models"][fold]
    heldout = set(model["validation_pids"])
    assert heldout
    assert not heldout.intersection(model["training_pids"])
    assert model["inner_models"]
    for inner in model["inner_models"]:
        assert not heldout.intersection(inner["training_pids"])
        assert not heldout.intersection(inner["validation_pids"])
        assert not set(inner["training_pids"]).intersection(inner["validation_pids"])

    changed_raw = raw.copy()
    terminal_rows = changed_raw.loc[changed_raw["pid"].isin(heldout)].groupby(
        "pid", sort=False
    )["days_in_study"].idxmax()
    changed_raw.loc[terminal_rows, "app_open_value"] = (
        1.0 - changed_raw.loc[terminal_rows, "app_open_value"]
    )
    changed = run_comparison(
        _prepare(changed_raw), seed=417, outer_folds=2, inner_folds=2
    )
    changed_model = changed["fold_models"][fold]
    for family in ("full_utility", "legacy_tail"):
        np.testing.assert_allclose(
            model["coefficients"][family],
            changed_model["coefficients"][family],
            rtol=0.0,
            atol=0.0,
        )
    for specification in ("full", "restricted"):
        np.testing.assert_array_equal(
            model["future_score_models"][specification]["coefficients"],
            changed_model["future_score_models"][specification]["coefficients"],
        )
    keys = ["outer_fold", "family", "phase", "direction"]
    before = original["calibration_diagnostics"]
    after = changed["calibration_diagnostics"]
    before = before.loc[before["outer_fold"].eq(fold)].sort_values(keys)
    after = after.loc[after["outer_fold"].eq(fold)].sort_values(keys)
    pd.testing.assert_frame_equal(
        before.reset_index(drop=True), after.reset_index(drop=True)
    )


def test_direct_benchmark_matches_unaugmented_full_utility_score(
    comparison_with_uneven_counts,
):
    prepared, result = comparison_with_uneven_counts
    direct = result["participant_totals"]
    direct = direct.loc[
        direct["family"].eq("full_utility") & direct["estimator"].eq("direct")
    ]
    assert not direct.empty
    for row in direct.itertuples(index=False):
        observations = prepared.loc[
            prepared["pid"].eq(row.pid) & prepared["phase"].eq(row.phase)
        ]
        expected = (
            observations["utility_longrun_app_open"]
            * observations[f"score_{row.direction}"]
        ).sum()
        assert row.numerator == pytest.approx(expected)
        assert row.denominator == len(observations)


def test_paired_inference_uses_actual_participant_differences(
    comparison_with_uneven_counts,
):
    _, result = comparison_with_uneven_counts
    totals = result["participant_totals"]
    pairs = result["paired_differences"]
    assert not pairs.empty
    assert {"past_score_post_f", "past_score_post_f_restricted"}.issubset(
        set(pairs["estimator"])
    )
    saw_covariance_matter = False
    for row in pairs.itertuples(index=False):
        subset = totals.loc[
            totals["family"].eq(row.family)
            & totals["phase"].eq(row.phase)
            & totals["direction"].eq(row.direction)
        ]
        left = subset.loc[subset["estimator"].eq(row.estimator)].set_index("pid")
        right = subset.loc[subset["estimator"].eq(row.reference)].set_index("pid")
        assert set(left.index) == set(right.index)
        right = right.loc[left.index]
        np.testing.assert_array_equal(left["denominator"], right["denominator"])
        counts = left["denominator"].to_numpy(dtype=float)
        differences = (
            left["numerator"].to_numpy(dtype=float)
            - right["numerator"].to_numpy(dtype=float)
        )
        expected = differences.sum() / counts.sum()
        influence = (differences - expected * counts) / counts.mean()
        expected_se = np.std(influence, ddof=1) / np.sqrt(len(counts))
        assert row.estimate_difference == pytest.approx(expected, abs=1e-12)
        assert row.se_difference == pytest.approx(expected_se, abs=1e-12)
        assert row.ci_low == pytest.approx(expected - 1.96 * expected_se)
        assert row.ci_high == pytest.approx(expected + 1.96 * expected_se)

        separate_variances = []
        for values in (left["numerator"], right["numerator"]):
            values = values.to_numpy(dtype=float)
            theta = values.sum() / counts.sum()
            residual = (values - theta * counts) / counts.mean()
            separate_variances.append(np.var(residual, ddof=1) / len(counts))
        independent_se = np.sqrt(sum(separate_variances))
        saw_covariance_matter |= not np.isclose(
            expected_se, independent_se, rtol=1e-4, atol=1e-8
        )
    assert saw_covariance_matter


def test_refinements_subtract_raw_controls_and_keep_the_same_start_counts(
    comparison_with_uneven_counts,
):
    _, result = comparison_with_uneven_counts
    totals = result["participant_totals"]
    keys = ["pid", "family", "phase", "direction"]
    indexed = {
        name: totals.loc[totals["estimator"].eq(name)].set_index(keys).sort_index()
        for name in ("plain", "unit_prefix", "calibrated_prefix")
    }
    plain = indexed["plain"]
    for name in ("unit_prefix", "calibrated_prefix"):
        other = indexed[name]
        pd.testing.assert_index_equal(plain.index, other.index)
        np.testing.assert_array_equal(plain["denominator"], other["denominator"])
        coefficient = 1.0 if name == "unit_prefix" else other["lambda"]
        np.testing.assert_allclose(
            other["numerator"],
            plain["numerator"] - coefficient * other["control"],
            rtol=1e-10,
            atol=1e-10,
        )


def test_future_refinements_subtract_raw_controls_and_keep_identical_base(
    comparison_with_uneven_counts,
):
    _, result = comparison_with_uneven_counts
    totals = result["participant_totals"]
    totals = totals.loc[totals["family"].eq("full_utility")]
    keys = ["pid", "family", "phase", "direction"]
    past = totals.loc[totals["estimator"].eq("unit_prefix")].set_index(keys).sort_index()
    for method in ("past_score_post_f", "past_score_post_f_restricted"):
        future = totals.loc[totals["estimator"].eq(method)].set_index(keys).sort_index()
        pd.testing.assert_index_equal(past.index, future.index)
        np.testing.assert_array_equal(past["denominator"], future["denominator"])
        np.testing.assert_array_equal(past["control"], future["control"])
        np.testing.assert_allclose(
            future["numerator"], past["numerator"] - future["future_control"],
            rtol=1e-11, atol=1e-11,
        )
    legacy = result["estimates"].loc[result["estimates"]["family"].eq("legacy_tail")]
    assert not legacy["estimator"].str.contains("post_f").any()


def test_f_models_use_inner_heldout_q_responses_and_leave_the_final_q_fit_unchanged(
    comparison_with_uneven_counts,
):
    prepared, result = comparison_with_uneven_counts
    cache = comparison._participant_cache(comparison._validated_primary_frame(prepared))
    index_by_pid = {person.pid: index for index, person in enumerate(cache)}
    saw_nonzero_target = False
    for model in result["fold_models"].values():
        training = np.array([index_by_pid[pid] for pid in model["training_pids"]])
        final_q = comparison._fit_coefficients(cache, training, 1e-6)
        for family in ("full_utility", "legacy_tail"):
            np.testing.assert_array_equal(model["coefficients"][family], final_q[family])
        responses = {}
        for inner in model["inner_models"]:
            assert not set(inner["training_pids"]).intersection(inner["validation_pids"])
            inner_training = np.array([index_by_pid[pid] for pid in inner["training_pids"]])
            expected_q = comparison._fit_coefficients(cache, inner_training, 1e-6)
            np.testing.assert_array_equal(
                inner["coefficients"]["full_utility"], expected_q["full_utility"]
            )
            for pid in inner["validation_pids"]:
                index = index_by_pid[pid]
                person = cache[index]
                width = person.base.shape[1]
                delta = person.base @ expected_q["full_utility"][width:]
                weights = (
                    person.probability * (1.0 - person.probability) * delta
                )[:, None] * person.future_directions
                # Direct summation independently checks every J response,
                # excluding current and earlier pairs within the same start.
                response = np.stack([
                    weights[
                        (person.start_ids == start)
                        & (person.future_positions > current)
                    ].sum(axis=0)
                    for start, current in zip(person.start_ids, person.future_positions)
                ])
                responses[index] = response
                saw_nonzero_target |= bool(np.any(np.abs(response) > 1e-9))
        assert set(responses) == set(training)
        expected_models, _ = comparison._fit_future_score_models(
            cache, training, responses, 1e-6
        )
        for specification in ("full", "restricted"):
            np.testing.assert_allclose(
                model["future_score_models"][specification]["coefficients"],
                expected_models[specification]["coefficients"],
                rtol=1e-8, atol=1e-8,
            )
            assert expected_models[specification]["n_training_pairs"] == sum(
                len(value) for value in responses.values()
            )
        for family in ("full_utility", "legacy_tail"):
            np.testing.assert_array_equal(model["coefficients"][family], final_q[family])
    assert saw_nonzero_target


def test_last_recorded_decision_is_not_used_to_zero_the_fitted_future_control():
    prepared = _prepare(_raw_fixed_fixture())
    person = comparison._participant_cache(comparison._validated_primary_frame(prepared))[0]
    width = person.future_base.shape[1]
    constant_contrast = np.arange(1, len(comparison.DIRECTIONS) + 1, dtype=float)
    full = np.zeros((2 * width, len(comparison.DIRECTIONS)))
    full[width] = constant_contrast
    restricted = np.zeros((width + 1, len(comparison.DIRECTIONS)))
    restricted[-1] = constant_contrast
    models = {"full": {"coefficients": full}, "restricted": {"coefficients": restricted}}
    actual = comparison._evaluate_future_score(person, models)
    contribution = person.residual[:, None] * constant_contrast
    expected = np.zeros((len(comparison.PHASES), len(comparison.DIRECTIONS)))
    np.add.at(expected, person.pair_phases, contribution)
    incorrectly_masked = np.zeros_like(expected)
    mask = person.future_positions != person.future_positions.max()
    np.add.at(incorrectly_masked, person.pair_phases[mask], contribution[mask])
    assert not np.allclose(expected, incorrectly_masked)
    for specification in models:
        np.testing.assert_allclose(actual[specification], expected)


def test_f_predictors_do_not_use_later_followup_or_current_outcomes_and_assignments():
    raw = _raw_fixed_fixture()
    original = comparison._participant_cache(
        comparison._validated_primary_frame(_prepare(raw))
    )[0]
    indices = raw.index[raw["pid"].eq(original.pid)]
    current = 1
    changed = raw.copy()
    changed.loc[indices[current], "sent_value"] = 1.0 - changed.loc[indices[current], "sent_value"]
    changed.loc[indices[current], "app_open_value"] = 1.0 - changed.loc[indices[current], "app_open_value"]
    # Remove later visits entirely. At this decision the eventual follow-up
    # length and last-record status are unknown, and cannot be predictors.
    changed = changed.drop(index=indices[current + 1:])
    altered = comparison._participant_cache(
        comparison._validated_primary_frame(_prepare(changed))
    )[0]
    for start in range(current + 1):
        before = (original.start_ids == start) & (original.future_positions == current)
        after = (altered.start_ids == start) & (altered.future_positions == current)
        np.testing.assert_array_equal(original.future_base[before], altered.future_base[after])


def test_fitted_prefix_totals_match_exclusive_within_start_scores(
    comparison_with_uneven_counts,
):
    prepared, result = comparison_with_uneven_counts
    totals = result["participant_totals"]
    totals = totals.loc[totals["estimator"].eq("unit_prefix")]
    for (pid, family), group in totals.groupby(["pid", "family"], sort=False):
        indices = prepared.index[prepared["pid"].eq(pid)].to_numpy()
        fold = int(group["outer_fold"].iloc[0])
        coefficients = result["fold_models"][fold]["coefficients"][family]
        expected = {
            (row.phase, row.direction): 0.0
            for row in group.itertuples(index=False)
        }
        for position, start_index in enumerate(indices):
            future_indices = indices[position:]
            pairs = pd.DataFrame(
                {"start_idx": start_index, "future_idx": future_indices}
            )
            q1 = _tail_feature_matrix(prepared, pairs, action_override=1.0)
            q0 = _tail_feature_matrix(prepared, pairs, action_override=0.0)
            contrasts = (q1 - q0) @ coefficients
            phase = prepared.loc[start_index, "phase"]
            for direction in group["direction"].unique():
                prefix = 0.0
                for future_index, contrast in zip(future_indices, contrasts):
                    row = prepared.loc[future_index]
                    residual = row["sent_value"] - row["prob_sent"]
                    expected[(phase, direction)] += prefix * contrast * residual
                    prefix += row[f"g_{direction}"] * residual
        for row in group.itertuples(index=False):
            assert row.control == pytest.approx(
                expected[(row.phase, row.direction)], abs=1e-10
            )


def test_two_participant_fixture_requires_explicit_smoke_mode():
    prepared = _prepare(_raw_fixed_fixture())
    with pytest.raises(ValueError, match="(?i)(participant|small|three|3)"):
        run_comparison(prepared, seed=29)

    result = run_comparison(prepared, seed=29, allow_small_sample=True)
    diagnostics = result["calibration_diagnostics"]
    assert not diagnostics.empty
    assert diagnostics["lambda"].eq(0.0).all()
    assert diagnostics["status"].str.contains("unavailable|smoke", case=False).all()
    assert result["estimates"]["se"].isna().all()
    assert result["estimates"]["status"].eq("synthetic_smoke_only").all()
    assert result["paired_differences"]["se_difference"].isna().all()
    assert result["paired_differences"]["status"].eq("synthetic_smoke_only").all()
    future_diagnostics = result["future_score_diagnostics"]
    assert future_diagnostics["n_training_pairs"].eq(0).all()
    assert future_diagnostics["status"].str.contains("unavailable").all()
    assert future_diagnostics["response_source"].eq("unavailable").all()
    assert result["participant_totals"]["future_control"].eq(0.0).all()

    totals = result["participant_totals"]
    keys = ["pid", "family", "phase", "direction"]
    plain = totals.loc[totals["estimator"].eq("plain")].set_index(keys)
    calibrated = totals.loc[
        totals["estimator"].eq("calibrated_prefix")
    ].set_index(keys)
    calibrated = calibrated.loc[plain.index]
    np.testing.assert_allclose(plain["numerator"], calibrated["numerator"])


def test_cli_synthetic_check_exports_only_aggregate_results(tmp_path, capsys):
    output = tmp_path / "comparison"
    legacy_dir = FIXTURE.parents[2] / "output"
    legacy_existed = legacy_dir.exists()
    legacy_before = {
        path.name: path.read_bytes()
        for path in legacy_dir.iterdir()
        if path.is_file()
    } if legacy_existed else {}
    code = cli.main(
        [
            "--input", str(FIXTURE),
            "--out", str(output),
            "--synthetic-check",
            "--invalid-prob-action", "drop",
        ]
    )
    assert code == 0
    assert {path.name for path in output.iterdir()} == {
        "efficiency_estimates.csv",
        "efficiency_paired_differences.csv",
        "efficiency_primary_dosage.csv",
        "efficiency_calibration.csv",
        "efficiency_future_score.csv",
        "efficiency_paper_candidates.csv",
        "efficiency_manifest.json",
        "READ_ME.txt",
        "engagement_data_audit.json",
        "ENGAGEMENT_DATA_AUDIT.txt",
    }
    manifest = json.loads((output / "efficiency_manifest.json").read_text())
    assert manifest["input_kind"] == "synthetic_fixture"
    assert manifest["schema_version"] == 5
    assert manifest["status"] == "complete"
    assert manifest["settings"]["engagement_history"] == "ordered"
    assert manifest["settings"]["outcome"] == "engagement"
    assert manifest["settings"]["synthetic_check"] is True
    assert manifest["analysis"]["n_dropped_invalid_prob_rows"] == 1
    assert manifest["analysis"]["engagement_data_audit"]["completeness_status"] == "unverified"
    assert "input" not in manifest
    assert set(manifest["output_sha256"]) == {
        path.name for path in output.iterdir() if path.name != "efficiency_manifest.json"
    }
    for name, expected in manifest["output_sha256"].items():
        assert hashlib.sha256((output / name).read_bytes()).hexdigest() == expected
    candidates = pd.read_csv(output / "efficiency_paper_candidates.csv")
    assert candidates["family"].eq("full_utility").all()
    assert candidates["direction"].eq("dosage").all()
    assert set(candidates["estimator"]) == {"plain", "unit_prefix", "past_score_post_f"}
    assert candidates["se"].isna().all()
    assert "estimator_label" in candidates
    assert "se_ratio_vs_plain" in candidates
    assert "variance_ratio_vs_plain" in candidates
    assert "se_ratio_vs_past_score" in candidates
    calibration = pd.read_csv(output / "efficiency_calibration.csv")
    assert calibration["lambda"].eq(0.0).all()
    assert "outer_fold" in calibration or "fold" in calibration
    for path in output.iterdir():
        text = path.read_text(encoding="utf-8")
        assert str(FIXTURE) not in text
        for pid in ("P100", "P101", "P102", "P200", "P201"):
            assert pid not in text
        if path.suffix == ".csv":
            columns = pd.read_csv(path).columns
            assert not set(columns).intersection(
                {"pid", "numerator", "denominator", "participant_id", "coefficients"}
            )
    assert legacy_dir.exists() == legacy_existed
    legacy_after = {
        path.name: path.read_bytes()
        for path in legacy_dir.iterdir()
        if path.is_file()
    } if legacy_dir.exists() else {}
    assert legacy_after == legacy_before
    console = capsys.readouterr()
    assert "Synthetic execution check" in console.out
    assert not console.err


def test_cli_preserves_nonempty_output_and_rejects_other_synthetic_files(
    tmp_path, monkeypatch
):
    def must_not_read(*args, **kwargs):
        pytest.fail("Path validation must run before reading decision-point data.")

    monkeypatch.setattr(cli, "prepare_data", must_not_read)
    output = tmp_path / "existing"
    output.mkdir()
    marker = output / "existing.txt"
    marker.write_text("retain this result", encoding="utf-8")
    assert cli.main(
        ["--input", str(FIXTURE), "--out", str(output), "--synthetic-check"]
    ) == 2
    assert marker.read_text() == "retain this result"
    assert list(output.iterdir()) == [marker]

    duplicate = tmp_path / "fixture_copy.csv"
    duplicate.write_bytes(FIXTURE.read_bytes())
    other_output = tmp_path / "other"
    assert cli.main(
        ["--input", str(duplicate), "--out", str(other_output), "--synthetic-check"]
    ) == 2
    assert not other_output.exists()


@pytest.mark.parametrize("repository_location", ["input", "output"])
def test_cli_private_paths_inside_repository_are_blocked_before_read(
    tmp_path, monkeypatch, repository_location
):
    fake_repository = tmp_path / "repository"
    fake_repository.mkdir()
    monkeypatch.setattr(cli, "REPOSITORY", fake_repository)

    def must_not_read(*args, **kwargs):
        pytest.fail("Repository paths must be rejected before reading the CSV.")

    monkeypatch.setattr(cli, "prepare_data", must_not_read)
    input_path = (
        fake_repository / "input.csv"
        if repository_location == "input"
        else tmp_path / "input.csv"
    )
    input_path.write_bytes(FIXTURE.read_bytes())
    output = (
        fake_repository / "output"
        if repository_location == "output"
        else tmp_path / "output"
    )
    assert cli.main(["--input", str(input_path), "--out", str(output)]) == 2
    assert not output.exists()


def test_cli_probability_errors_stay_in_local_log(tmp_path, monkeypatch, capsys):
    # This is still the existing artificial fixture. Pretend its temporary
    # location is outside the repository to exercise production error handling.
    monkeypatch.setattr(cli, "REPOSITORY", tmp_path / "repository")
    source = tmp_path / "artificial_input.csv"
    source.write_bytes(FIXTURE.read_bytes())
    output = tmp_path / "output"
    args = cli.parse_args(["--input", str(source), "--out", str(output)])
    assert args.invalid_prob_action == "error"

    assert cli.main(["--input", str(source), "--out", str(output)]) == 1
    assert {path.name for path in output.iterdir()} == {
        "comparison_error.log", "engagement_data_audit.json", "ENGAGEMENT_DATA_AUDIT.txt",
    }
    log = (output / "comparison_error.log").read_text(encoding="utf-8")
    assert "prob_sent" in log
    assert "Traceback" in log
    captured = capsys.readouterr()
    assert not captured.out
    assert "Comparison failed" in captured.err
    assert str(source) not in captured.err
    assert "Traceback" not in captured.err
    assert "prob_sent" not in captured.err
