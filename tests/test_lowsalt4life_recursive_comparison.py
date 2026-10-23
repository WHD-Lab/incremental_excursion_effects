"""Recursive application fits on hand examples and the public artificial fixture."""

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import analysis
from application_lowsalt4life import efficiency_comparison as shared
from application_lowsalt4life import recursive_comparison as recursive


FIXTURE = (Path(__file__).resolve().parents[1]
           / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv")
SBP = "sbp_improvement_10mmhg"


def _hand_people():
    # Unequal cell frequencies distinguish a Bellman fit from raw full-U OLS.
    assignments = [(0, 0)] * 3 + [(0, 1), (1, 0)] + [(1, 1)] * 3
    people = []
    for a0, a1 in assignments:
        utility = 4.0 * (1 + a0) * a1
        people.append(SimpleNamespace(
            future_base=np.array([[1.0, 0.0], [1.0, float(a0)]]),
            start_ids=np.array([0, 0]), future_positions=np.array([0, 1]),
            targets=np.full((2, 1), utility), action=np.array([a0, a1]),
            probability=np.full(2, 0.5),
            future_directions=np.array([[10.0, 20.0, -10.0], [1.0, 2.0, -1.0]]),
        ))
    return people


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


def _run(prepared, **kwargs):
    return recursive.run_comparison(prepared, seed=719, outer_folds=2,
                                    engagement_history="ordered", **kwargs)


@pytest.fixture(scope="module")
def prepared():
    return _prepare(_raw())


@pytest.fixture(scope="module")
def engagement_result(prepared):
    return _run(prepared)


def test_actual_backward_q_uses_next_design_average_not_raw_utility():
    people = _hand_people()
    fitted = recursive.fit_backward(people, np.arange(len(people)), ridge=0)
    assert set(fitted["stage_models"]) == {0, 1}
    predictions = recursive.evaluate_backward(people[0], fitted)
    # At stage1, Q(0)=0,Q(1)=4(1+L), so V1=2(1+L).
    # At stage0, L=A0 and the recursive Q is therefore 2+2*A0.
    assert predictions["q0"][0] == pytest.approx(2.0, abs=1e-12)
    assert predictions["q1"][0] == pytest.approx(4.0, abs=1e-12)
    stage0_actions = np.array([person.action[0] for person in people])
    utilities = np.array([person.targets[0, 0] for person in people])
    raw_full = np.linalg.lstsq(np.c_[np.ones(len(people)), stage0_actions], utilities,
                              rcond=None)[0]
    np.testing.assert_allclose(raw_full, [1, 5], atol=1e-12, rtol=0)
    assert not np.isclose(predictions["q0"][0], raw_full[0])
    np.testing.assert_allclose(predictions["q0"][1:], 0, atol=1e-12)
    np.testing.assert_allclose(predictions["q1"][1:], 4, atol=1e-12)


def test_derivative_pass_uses_strictly_future_local_derivative():
    people = _hand_people()
    fitted = recursive.fit_backward(people, np.arange(len(people)), ridge=0)
    values = recursive.evaluate_backward(people[0], fitted)
    # D1=.25*4(1+A0)*[1,2,-1], whose stage0 action contrast is [1,2,-1].
    np.testing.assert_allclose(values["future"][0], [1, 2, -1], atol=1e-12, rtol=0)
    np.testing.assert_array_equal(values["future"][1], 0)
    np.testing.assert_array_equal(fitted["stage_models"][1]["f_coefficients"], 0)
    changed = deepcopy(people)
    for person in changed:
        person.future_directions[0] *= -500
    changed_fit = recursive.fit_backward(changed, np.arange(len(changed)), ridge=0)
    # Changing the current delta's multiplier cannot change F at this stage.
    for stage in (0, 1):
        np.testing.assert_array_equal(fitted["stage_models"][stage]["f_coefficients"],
                                      changed_fit["stage_models"][stage]["f_coefficients"])


def test_next_continuation_lookup_stays_with_same_start_even_when_rows_interleave():
    people = _hand_people()
    for person in people:
        base = np.c_[person.future_base, np.zeros(2)]
        # Insert another start between the first start's two stage rows.
        person.future_base = np.stack([base[0], [1, base[1, 1], 1], base[1]])
        person.start_ids = np.array([0, 1, 0])
        person.future_positions = np.array([0, 1, 1])
        person.targets = np.array([[person.targets[0, 0]],
                                   [person.targets[1, 0] + 100],
                                   [person.targets[1, 0]]])
        person.action = person.action[[0, 1, 1]]
        person.probability = person.probability[[0, 1, 1]]
        person.future_directions = person.future_directions[[0, 1, 1]]
    fitted = recursive.fit_backward(people, np.arange(len(people)), ridge=0)
    values = recursive.evaluate_backward(people[0], fitted)
    assert values["q0"][0] == pytest.approx(2, abs=1e-10)
    assert values["q1"][0] == pytest.approx(4, abs=1e-10)
    assert values["q0"][1] == pytest.approx(100, abs=1e-10)
    assert values["q1"][1] == pytest.approx(104, abs=1e-10)


def test_query_eventual_length_and_last_flag_never_select_current_predictions():
    people = _hand_people()
    fitted = recursive.fit_backward(people, np.arange(len(people)), ridge=0)
    before = deepcopy(fitted)
    short = SimpleNamespace(future_base=np.array([[1.0, 0.0]]),
                            future_positions=np.array([0]))
    longer = SimpleNamespace(future_base=np.array([[1.0, 0.0], [1.0, 1.0], [1.0, 0.0]]),
                             future_positions=np.array([0, 1, 2]))
    one = recursive.evaluate_backward(short, fitted)
    three = recursive.evaluate_backward(longer, fitted)
    for key in ("q0", "q1", "future"):
        np.testing.assert_array_equal(one[key][0], three[key][0])
    # A held-out participant's final observed visit still receives trained F.
    np.testing.assert_allclose(one["future"][0], [1, 2, -1], atol=1e-12, rtol=0)
    np.testing.assert_array_equal(three["fallback_mask"], [False, False, True])
    assert three["q0"][2] == three["q1"][2] == 0
    np.testing.assert_array_equal(three["future"][2], 0)
    for stage in fitted["stage_models"]:
        for key in ("q_coefficients", "f_coefficients"):
            np.testing.assert_array_equal(before["stage_models"][stage][key],
                                          fitted["stage_models"][stage][key])


def test_only_selected_training_people_enter_both_backward_passes():
    people = _hand_people()
    extra = deepcopy(people[0])
    first = recursive.fit_backward([*people, extra], np.arange(len(people)), ridge=0)
    extra.targets[:] = 100000
    extra.future_base[:] = -700
    extra.future_directions[:] = 900
    second = recursive.fit_backward([*people, extra], np.arange(len(people)), ridge=0)
    for stage in first["stage_models"]:
        for key in ("q_coefficients", "f_coefficients"):
            np.testing.assert_array_equal(first["stage_models"][stage][key],
                                          second["stage_models"][stage][key])


@pytest.mark.parametrize("defect", ["gap", "duplicate_pair", "changing_utility", "duplicate_person"])
def test_malformed_training_layout_cannot_silently_change_terminal_response(defect):
    people = _hand_people()
    indices = np.arange(len(people))
    if defect == "gap":
        people[0].future_positions[1] = 2
    elif defect == "duplicate_pair":
        people[0].future_positions[1] = 0
    elif defect == "changing_utility":
        people[0].targets[1, 0] += 1
    else:
        indices = np.r_[indices, 0]
    with pytest.raises(ValueError):
        recursive.fit_backward(people, indices, ridge=0)


@pytest.mark.parametrize("outcome", ["longrun_app_open", SBP])
def test_run_retains_all_rows_participants_and_both_utility_targets(prepared, outcome):
    result = _run(prepared, outcome=outcome)
    assert result["metadata"]["n_primary_starts"] == len(prepared)
    assert result["metadata"]["n_primary_participants"] == prepared.pid.nunique() == 6
    estimates = result["estimates"]
    assert set(estimates.estimator) == {"direct", "plain", "unit_prefix", "past_score_post_f"}
    assert set(estimates.family) == {"full_utility"}
    assert estimates.n_participants.eq(6).all()
    assert estimates.groupby("phase").n_starts.first().sum() == len(prepared)
    # Several people have zero starts in later phases, and remain in the SE.
    totals = result["participant_totals"]
    assert totals.denominator.eq(0).any()
    assert totals.loc[totals.denominator.eq(0), "numerator"].eq(0).all()


def test_ratio_inference_uses_all_people_including_zero_start_people(engagement_result):
    result = engagement_result
    for _, row in result["estimates"].iterrows():
        totals = result["participant_totals"]
        selected = totals.loc[
            totals.phase.eq(row.phase) & totals.direction.eq(row.direction)
            & totals.estimator.eq(row.estimator)
        ]
        x = selected.numerator.to_numpy()
        count = selected.denominator.to_numpy()
        estimate = x.sum() / count.sum()
        se = np.std((x - estimate * count) / count.mean(), ddof=1) / np.sqrt(len(x))
        assert row.estimate == pytest.approx(estimate)
        assert row.se == pytest.approx(se)
        assert row.n_participants == len(x) == 6
        assert row.n_starts == count.sum()


def test_all_methods_directions_and_strata_share_one_fit_per_outer_fold(prepared, monkeypatch):
    original = recursive.fit_backward
    calls = []

    def counted(cached, training_indices, ridge=1e-6):
        calls.append(np.asarray(training_indices).copy())
        return original(cached, training_indices, ridge)

    monkeypatch.setattr(recursive, "fit_backward", counted)
    result = _run(prepared)
    assert len(calls) == result["metadata"]["outer_folds_used"] == 2
    assert len(result["curve_estimates"]) == 3 * len(shared.PHASES) * len(shared.DIRECTIONS) * 4
    identity = dict(result["cohort_fold_identity"])
    for fold, model in result["fold_models"].items():
        assert set(model["training_pids"]).isdisjoint(model["validation_pids"])
        assert all(identity[pid] == fold for pid in model["validation_pids"])
        assert set(model["training_pids"]) | set(model["validation_pids"]) == set(prepared.pid)


def test_per_start_scores_use_shared_q_and_raw_c_f_without_current_g_multiplier(prepared):
    frame = shared._validated_primary_frame(prepared, engagement_history="ordered")
    cached = shared._participant_cache(frame, engagement_history="ordered")
    fitted = recursive.fit_backward(cached, np.arange(1, len(cached)))
    person = cached[0]
    predictions = recursive.evaluate_backward(person, fitted)
    scores = recursive._start_scores(person, predictions)
    for di in range(len(shared.DIRECTIONS)):
        plain = shared.augmented_pair_contributions(
            person.action, person.probability, person.future_directions[:, di],
            person.targets[:, 0], predictions["q0"], predictions["q1"])
        prefix = shared.prefix_contributions(
            person.action, person.probability, person.future_directions[:, di],
            predictions["q1"] - predictions["q0"], person.start_ids)
        future = predictions["future"][:, di] * person.residual
        for start in np.unique(person.start_ids):
            rows = person.start_ids == start
            assert scores["plain"][start, di] == pytest.approx(plain[rows].sum())
            assert scores["unit_prefix"][start, di] == pytest.approx((plain - prefix)[rows].sum())
            assert scores["past_score_post_f"][start, di] == pytest.approx(
                (plain - prefix - future)[rows].sum())


def test_all_unsupported_stages_reduce_to_direct_without_dropping_starts(prepared):
    frame = shared._validated_primary_frame(prepared, engagement_history="ordered")
    person = shared._participant_cache(frame, engagement_history="ordered")[0]
    empty_fit = {"stage_models": {}, "base_width": person.future_base.shape[1],
                 "n_directions": len(shared.DIRECTIONS)}
    predictions = recursive.evaluate_backward(person, empty_fit)
    assert predictions["fallback_mask"].all()
    scores = recursive._start_scores(person, predictions)
    for method in ("plain", "unit_prefix", "past_score_post_f"):
        np.testing.assert_allclose(scores[method], scores["direct"], rtol=0, atol=1e-15)


def test_group_curves_use_same_cohort_and_participant_ratio_influence(engagement_result):
    result = engagement_result
    curves, totals = result["curve_estimates"], result["curve_participant_totals"]
    assert set(curves.prior_engagement) == {"0", "1", "missing"}
    assert set(curves.direction) == set(shared.DIRECTIONS)
    assert set(curves.estimator) == {"direct", "plain", "unit_prefix", "past_score_post_f"}
    assert curves.n_participants.eq(6).all()
    for _, row in curves.iterrows():
        selected = totals.loc[
            totals.phase.eq(row.phase) & totals.direction.eq(row.direction)
            & totals.estimator.eq(row.estimator)
            & totals.prior_engagement.eq(row.prior_engagement)
        ]
        assert len(selected) == 6
        x, count = selected.numerator.to_numpy(), selected.denominator.to_numpy()
        if count.sum() == 0:
            assert row.status == "no_starts"
            continue
        estimate = x.sum() / count.sum()
        assert row.estimate == pytest.approx(estimate)
        if np.count_nonzero(count) >= 2:
            se = np.std((x - estimate * count) / count.mean(), ddof=1) / np.sqrt(len(x))
            assert row.se == pytest.approx(se)
    # The disjoint prior-state curves reconstruct each unstratified total.
    keys = ["pid", "phase", "direction", "estimator"]
    regrouped = totals.groupby(keys)[["numerator", "denominator"]].sum().sort_index()
    unstratified = result["participant_totals"].set_index(keys)[["numerator", "denominator"]].sort_index()
    np.testing.assert_allclose(regrouped, unstratified, rtol=0, atol=1e-12)


def test_sbp_direct_score_has_fixed_positive_improvement_scale(prepared, engagement_result):
    result = _run(prepared, outcome=SBP)
    assert result["cohort_fold_identity"] == engagement_result["cohort_fold_identity"]
    primary = shared._validated_primary_frame(prepared, outcome=SBP,
                                               engagement_history="ordered")
    expected = shared._participant_cache(primary, outcome=SBP)
    direct = result["participant_totals"].loc[
        lambda table: table.estimator.eq("direct")
    ]
    for person in expected:
        for phase_index, phase in enumerate(shared.PHASES):
            for direction_index, direction in enumerate(shared.DIRECTIONS):
                value = direct.loc[direct.pid.eq(person.pid) & direct.phase.eq(phase)
                                   & direct.direction.eq(direction), "numerator"].iloc[0]
                assert value == pytest.approx(person.direct[phase_index, direction_index])
    first_person = expected[0]
    assert first_person.direct[0, 0] == pytest.approx(-1.26)


def test_fresh_heldout_sbp_change_cannot_change_own_q_or_f_models(prepared):
    before = _run(prepared, outcome=SBP)
    fold = sorted(before["fold_models"])[0]
    model = before["fold_models"][fold]
    raw = _raw()
    raw.loc[raw.pid.isin(model["validation_pids"]), "last_sbp"] += 7
    changed_prepared = _prepare(raw)
    # Re-preparation changes historical global residualization, which the
    # recursive fixed-change-score analysis must not use as its response.
    training = prepared.pid.isin(model["training_pids"])
    assert not np.array_equal(
        prepared.loc[training, "utility_sbp_improvement_10mmhg"].to_numpy(),
        changed_prepared.loc[training, "utility_sbp_improvement_10mmhg"].to_numpy())
    after = _run(changed_prepared, outcome=SBP)
    assert before["cohort_fold_identity"] == after["cohort_fold_identity"]
    for stage, fitted in model["stage_models"].items():
        for key in ("q_coefficients", "f_coefficients"):
            np.testing.assert_array_equal(fitted[key], after["fold_models"][fold]["stage_models"][stage][key])
    heldout = before["participant_totals"].pid.isin(model["validation_pids"])
    direct = before["participant_totals"].estimator.eq("direct")
    assert not np.array_equal(before["participant_totals"].loc[heldout & direct, "numerator"],
                              after["participant_totals"].loc[heldout & direct, "numerator"])


def test_current_or_future_engagement_never_enters_current_prediction_features(prepared):
    raw = _raw()
    pid = raw.pid.iloc[0]
    current_row = raw.loc[raw.pid.eq(pid)].index[1]
    raw.loc[current_row, "app_open_value"] = 1 - raw.loc[current_row, "app_open_value"]
    altered = _prepare(raw)
    caches = []
    for frame in (prepared, altered):
        primary = shared._validated_primary_frame(frame, engagement_history="ordered")
        caches.append(shared._participant_cache(primary, engagement_history="ordered"))
    before, after = caches[0][0], caches[1][0]
    selected = before.future_positions == 1
    np.testing.assert_array_equal(before.future_base[selected], after.future_base[selected])
    assert not np.array_equal(before.targets, after.targets)
    fitted = recursive.fit_backward(caches[0], np.arange(1, len(caches[0])))
    first, changed = recursive.evaluate_backward(before, fitted), recursive.evaluate_backward(after, fitted)
    for key in ("q0", "q1", "future"):
        np.testing.assert_array_equal(first[key][selected], changed[key][selected])


@pytest.mark.parametrize("column", ["baseline_sbp", "last_sbp"])
def test_missing_sbp_rejects_run_without_dropping_records(prepared, column):
    invalid = prepared.copy()
    invalid.loc[invalid.index[0], column] = np.nan
    with pytest.raises(ValueError, match="no participants or starts are silently removed"):
        _run(invalid, outcome=SBP)


def test_missing_engagement_never_drops_terminal_sbp_starts():
    raw = _raw()
    raw["app_open_value"] = np.nan
    prepared = _prepare(raw)
    assert prepared["_future_app_count"].eq(0).all()
    result = _run(prepared, outcome=SBP)
    assert result["metadata"]["n_primary_starts"] == len(raw)
    assert result["metadata"]["n_primary_participants"] == raw.pid.nunique()
    assert np.isfinite(result["estimates"].estimate).all()
    with pytest.raises(ValueError, match="future outcome count"):
        _run(prepared)


def test_unknown_history_mode_is_rejected(prepared):
    with pytest.raises(ValueError, match="engagement_history"):
        recursive.run_comparison(prepared, outer_folds=2, engagement_history="unknown")
