"""Optional pooled-estimator curves reuse existing participant-fold fits."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import analysis
from application_lowsalt4life import efficiency_comparison as comparison


FIXTURE = (Path(__file__).resolve().parents[1]
           / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv")
OUTCOMES = ("longrun_app_open", "sbp_improvement_10mmhg")
CURVE_METHODS = {"direct", "plain", "unit_prefix", "past_score_post_f"}


def _raw():
    frame = pd.read_csv(FIXTURE, parse_dates=["date_created"])
    frame = frame.loc[frame.treatment.eq(analysis.PRIMARY_TREATMENT)].copy()
    frame[["baseline_sbp", "last_sbp"]] = frame[["baseline_sbp", "last_sbp"]].astype(float)
    blocks = []
    for copy, length in enumerate((6, 4, 2)):
        block = frame.groupby("pid", sort=False).head(length).copy()
        block["pid"] += f"_artificial_{copy}"
        block["baseline_sbp"] += 3 * copy
        block["last_sbp"] += 2 * copy
        blocks.append(block)
    return pd.concat(blocks, ignore_index=True)


def _prepare(raw):
    frame = analysis.normalize_decision_points(raw, "error")
    frame = frame.sort_values(["pid", "_input_row"], kind="mergesort").reset_index(drop=True)
    frame = analysis.add_phase(frame)
    frame = analysis.add_direction_columns(frame, 0.8, 0.05)
    frame = analysis.add_future_utilities_and_scores(frame)
    return analysis.add_distal_utilities(frame)


def _run(frame, *, outcome="longrun_app_open", include_curves=False):
    return comparison.run_comparison(frame, seed=719, outer_folds=2, inner_folds=2,
                                      engagement_history="ordered", outcome=outcome,
                                      include_curves=include_curves)


def _assert_same_models(before, after):
    """Compare every coefficient, inner fit, participant split, and model tag."""
    if isinstance(before, np.ndarray):
        np.testing.assert_array_equal(before, after)
    elif isinstance(before, dict):
        assert set(before) == set(after)
        for key in before:
            _assert_same_models(before[key], after[key])
    elif isinstance(before, (tuple, list)):
        assert type(before) is type(after) and len(before) == len(after)
        for first, second in zip(before, after):
            _assert_same_models(first, second)
    else:
        assert before == after


@pytest.fixture(scope="module")
def prepared():
    return _prepare(_raw())


@pytest.fixture(scope="module", params=OUTCOMES)
def paired_results(prepared, request):
    return request.param, _run(prepared, outcome=request.param), _run(
        prepared, outcome=request.param, include_curves=True)


def test_enabling_curves_leaves_every_existing_output_and_fit_exact(paired_results):
    outcome, baseline, curves = paired_results
    for key in ("estimates", "paired_differences", "participant_totals",
                "calibration_diagnostics", "future_score_diagnostics"):
        pd.testing.assert_frame_equal(baseline[key], curves[key], check_exact=True)
    _assert_same_models(baseline["fold_models"], curves["fold_models"])
    assert baseline["cohort_fold_identity"] == curves["cohort_fold_identity"]
    assert curves["metadata"]["n_primary_participants"] == 6
    assert curves["metadata"]["n_primary_starts"] == 24
    expected = {"full_utility", "legacy_tail"} if outcome == OUTCOMES[0] else {"full_utility"}
    assert set(curves["estimates"].family) == expected
    assert set(curves["curve_estimates"].family) == {"full_utility"}
    assert set(curves["curve_estimates"].estimator) == CURVE_METHODS
    assert set(curves["curve_estimates"].direction) == set(comparison.DIRECTIONS)
    assert set(curves["curve_estimates"].prior_engagement) == {"0", "1", "missing"}


@pytest.mark.parametrize("outcome", OUTCOMES)
def test_curve_request_does_not_add_any_q_or_f_fits(prepared, monkeypatch, outcome):
    counts = {"q": 0, "f": 0}
    original_q = comparison._fit_coefficients
    original_f = comparison._fit_future_score_models

    def count_q(*args, **kwargs):
        counts["q"] += 1
        return original_q(*args, **kwargs)

    def count_f(*args, **kwargs):
        counts["f"] += 1
        return original_f(*args, **kwargs)

    monkeypatch.setattr(comparison, "_fit_coefficients", count_q)
    monkeypatch.setattr(comparison, "_fit_future_score_models", count_f)
    _run(prepared, outcome=outcome, include_curves=False)
    baseline_counts = dict(counts)
    counts.update(q=0, f=0)
    _run(prepared, outcome=outcome, include_curves=True)
    assert counts == baseline_counts
    assert counts["f"] == 2
    assert counts["q"] > counts["f"]  # includes the unchanged inner-fold Q fits


def test_curves_use_all_cohort_ratio_influence_and_se_ratios(paired_results):
    _, _, result = paired_results
    curves, totals = result["curve_estimates"], result["curve_participant_totals"]
    assert len(curves) == 3 * len(comparison.PHASES) * len(comparison.DIRECTIONS) * 4
    assert curves.n_participants.eq(6).all()
    assert totals.denominator.eq(0).any()
    assert totals.loc[totals.denominator.eq(0), "numerator"].eq(0).all()
    for _, row in curves.iterrows():
        selected = totals.loc[
            totals.phase.eq(row.phase) & totals.direction.eq(row.direction)
            & totals.estimator.eq(row.estimator)
            & totals.prior_engagement.eq(row.prior_engagement)
        ]
        assert len(selected) == 6
        x, count = selected.numerator.to_numpy(), selected.denominator.to_numpy()
        assert row.n_starts == count.sum()
        assert row.n_participants_with_starts == np.count_nonzero(count)
        if count.sum() == 0:
            assert row.status == "no_starts"
            assert np.isnan(row.estimate) and np.isnan(row.se)
            continue
        estimate = x.sum() / count.sum()
        assert row.estimate == pytest.approx(estimate)
        if np.count_nonzero(count) < 2:
            assert row.status == "insufficient_phase_participants"
            continue
        se = np.std((x - estimate * count) / count.mean(), ddof=1) / np.sqrt(len(x))
        assert row.se == pytest.approx(se)
        assert row.ci_low == pytest.approx(estimate - 1.96 * se)
        assert row.ci_high == pytest.approx(estimate + 1.96 * se)
        plain = curves.loc[curves.phase.eq(row.phase) & curves.direction.eq(row.direction)
                           & curves.prior_engagement.eq(row.prior_engagement)
                           & curves.estimator.eq("plain")].iloc[0]
        if plain.se > 0:
            assert row.se_ratio_vs_plain == pytest.approx(se / plain.se)
            assert row.variance_ratio_vs_plain == pytest.approx((se / plain.se) ** 2)


def test_curve_partition_reconstructs_existing_full_utility_phase_totals(paired_results):
    _, _, result = paired_results
    curves = result["curve_participant_totals"]
    columns = ["pid", "phase", "direction", "estimator"]
    partition = curves.groupby(columns)[["numerator", "denominator"]].sum().sort_index()
    original = result["participant_totals"].loc[
        lambda frame: frame.family.eq("full_utility") & frame.estimator.isin(CURVE_METHODS)
    ].set_index(columns)[["numerator", "denominator"]].sort_index()
    np.testing.assert_allclose(partition, original, rtol=0, atol=1e-12)
    # Missing prior engagement occurs initially, so these later cells are empty.
    empty = result["curve_estimates"].loc[
        lambda frame: frame.prior_engagement.eq("missing") & frame.phase.eq(comparison.PHASES[-1])
    ]
    assert len(empty) == len(comparison.DIRECTIONS) * 4
    assert empty.n_starts.eq(0).all() and empty.status.eq("no_starts").all()


def test_heldout_endpoint_change_cannot_change_own_curve_training_models(prepared):
    before = _run(prepared, outcome=OUTCOMES[1], include_curves=True)
    fold = sorted(before["fold_models"])[0]
    heldout = before["fold_models"][fold]["validation_pids"]
    training = before["fold_models"][fold]["training_pids"]
    raw = _raw()
    raw.loc[raw.pid.isin(heldout), "last_sbp"] += 7
    altered = _prepare(raw)
    # The historical global adjustment moves training responses after reprepare.
    assert not np.array_equal(
        prepared.loc[prepared.pid.isin(training), "utility_sbp_improvement_10mmhg"],
        altered.loc[altered.pid.isin(training), "utility_sbp_improvement_10mmhg"])
    after = _run(altered, outcome=OUTCOMES[1], include_curves=True)
    assert before["cohort_fold_identity"] == after["cohort_fold_identity"]
    _assert_same_models(before["fold_models"][fold], after["fold_models"][fold])
    selected = before["curve_participant_totals"].pid.isin(heldout)
    selected &= before["curve_participant_totals"].estimator.eq("direct")
    assert not np.array_equal(before["curve_participant_totals"].loc[selected, "numerator"],
                              after["curve_participant_totals"].loc[selected, "numerator"])
