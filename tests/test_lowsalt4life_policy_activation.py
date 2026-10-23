"""Operational activation gradients use public synthetic trajectories only."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import analysis
from application_lowsalt4life import efficiency_comparison as comparison
from application_lowsalt4life import policy_activation as activation


FIXTURE = (Path(__file__).resolve().parents[1]
           / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv")


def _raw(arm=analysis.PRIMARY_TREATMENT):
    data = pd.read_csv(FIXTURE, parse_dates=["date_created"])
    data = data.loc[data["treatment"].eq(arm)].copy()
    # The public fixture also deliberately contains an invalid-probability
    # record; use its valid trajectories for estimation checks.
    data = data.loc[data["prob_sent"].between(0, 1, inclusive="neither")].copy()
    pieces = []
    for copy in range(3):
        block = data.copy()
        block["pid"] = block["pid"].astype(str) + f"_artificial_{copy}"
        block["rand_id"] += copy * 10000
        block["age"] += copy
        block["baseline_sbp"] += 2 * copy
        block["last_sbp"] += copy
        # One participant stops before later activation thresholds; its earlier
        # observations still train Q and it remains in each cohort denominator.
        if copy == 2:
            first_pid = block["pid"].iloc[0]
            block = block.loc[~block["pid"].eq(first_pid) | block["days_in_study"].lt(60)]
        pieces.append(block)
    return pd.concat(pieces, ignore_index=True)


def _prepare(raw):
    frame = analysis.normalize_decision_points(raw, "error")
    frame = frame.sort_values(["pid", "_input_row"], kind="mergesort").reset_index(drop=True)
    frame = analysis.add_phase(frame)
    frame = analysis.add_direction_columns(frame, 0.8, 0.05)
    return analysis.add_future_utilities_and_scores(frame)


def _run(prepared, *, arm=analysis.PRIMARY_TREATMENT, outcome="longrun_app_open", **kwargs):
    return activation.estimate_activation_inputs(
        prepared, arm=arm, outcome=outcome, seed=731, outer_folds=3, **kwargs,
    )


@pytest.fixture(scope="module", params=[
    (arm, outcome) for arm in (analysis.PRIMARY_TREATMENT, analysis.EXPLORATORY_TREATMENT)
    for outcome in comparison.OUTCOME_CODES
])
def result(request):
    arm, outcome = request.param
    prepared = _prepare(_raw(arm))
    return prepared, _run(prepared, arm=arm, outcome=outcome)


def test_operational_start_is_once_per_person_and_preserves_prestart_history(result):
    prepared, computed = result
    for day, detail in computed["by_activation"].items():
        rows = detail["operational_rows"]
        assert rows.groupby("pid")["start_idx"].nunique().eq(1).all()
        for pid, group in rows.groupby("pid", sort=False):
            person = prepared.loc[prepared["pid"].eq(pid)]
            first = person.loc[person["days_in_study"].ge(day)].iloc[0]
            assert group["observed_start_day"].eq(first["days_in_study"]).all()
            assert len(group) == len(person.loc[person["days_in_study"].ge(first["days_in_study"])])
            assert group.iloc[0]["g_prior_engagement"] == first["g_prior_engagement"]
        assert detail["metadata"]["n_post_activation_decisions"] == len(rows)
    assert computed["by_activation"][60.0]["metadata"]["n_no_start"] == 1


def test_joint_covariance_and_metric_use_full_cohort_once(result):
    _, computed = result
    directions = computed["direction_order"]
    n = computed["metadata"]["n_participants"]
    saw_off_diagonal = False
    for day, detail in computed["by_activation"].items():
        rows = detail["operational_rows"]
        h = rows[[f"g_{name}" for name in directions]].to_numpy()
        p = rows["prob_sent"].to_numpy()
        expected_metric = h.T @ ((p * (1-p))[:, None] * h) / n
        np.testing.assert_allclose(detail["metric"], expected_metric, atol=1e-12)
        for method, contributions in detail["participant_contributions"].items():
            expected_covariance = np.cov(contributions, rowvar=False, ddof=1) / n
            np.testing.assert_allclose(detail["gradients"][method], contributions.mean(axis=0))
            np.testing.assert_allclose(detail["covariances"][method], expected_covariance)
            saw_off_diagonal |= np.any(np.abs(expected_covariance - np.diag(np.diag(expected_covariance))) > 1e-8)
            if day > 0:
                active_pids = set(rows["pid"])
                for index, pid in enumerate(computed["participant_ids"]):
                    if pid not in active_pids:
                        np.testing.assert_array_equal(contributions[index], np.zeros(len(directions)))
    assert saw_off_diagonal


def test_direct_gradient_matches_manual_complete_utility_score(result):
    prepared, computed = result
    for detail in computed["by_activation"].values():
        manual = []
        for pid in computed["participant_ids"]:
            rows = detail["operational_rows"].loc[lambda x: x["pid"].eq(pid)]
            if rows.empty:
                manual.append(np.zeros(len(computed["direction_order"])))
                continue
            start = prepared.loc[prepared["pid"].eq(pid) & prepared["days_in_study"].eq(rows.iloc[0]["observed_start_day"])].iloc[0]
            utility = (start["utility_longrun_app_open"] if computed["metadata"]["outcome"] == "longrun_app_open"
                       else (start["baseline_sbp"] - start["last_sbp"]) / 10)
            h = rows[[f"g_{name}" for name in computed["direction_order"]]].to_numpy()
            manual.append(h.T @ ((rows["sent_value"].to_numpy() - rows["prob_sent"].to_numpy()) * utility))
        np.testing.assert_allclose(detail["participant_contributions"]["direct"], manual)


def test_adaptive_feature_and_inference_qualification(result):
    prepared, computed = result
    adaptive = computed["metadata"]["treatment"] == analysis.EXPLORATORY_TREATMENT
    assert len(computed["direction_order"]) == (4 if adaptive else 3)
    assert computed["metadata"]["inference_available"] is (not adaptive)
    assert computed["metadata"]["independent_participant_inference_valid"] is (not adaptive)
    if adaptive:
        assert computed["direction_order"][-1] == "current_policy"
        assert "counterfactual policies" in computed["metadata"]["inference_scope"]
        rows = computed["by_activation"][0.0]["operational_rows"]
        np.testing.assert_allclose(rows["g_current_policy"], np.clip((rows["prob_sent"] - .8) / .05, -1, 1))
        assert computed["gradient_table"]["status"].eq("adaptive_descriptive_only").all()
    pd.testing.assert_frame_equal(prepared, _prepare(_raw(computed["metadata"]["treatment"])))


def test_all_activation_scenarios_share_paper_q_basis_and_participant_fits():
    prepared = _prepare(_raw())
    computed = _run(prepared)
    frame = comparison._validated_primary_frame(prepared, engagement_history="ordered")
    paper_cache = comparison._participant_cache(frame, outcome="longrun_app_open")
    for fold, audit in computed["fold_models"].items():
        training = np.flatnonzero(computed["fold_ids"] != fold)
        expected = comparison._fit_coefficients(paper_cache, training, 1e-6)["full_utility"]
        np.testing.assert_allclose(audit["coefficients"], expected, rtol=1e-5, atol=1e-7)
        assert not set(audit["training_pids"]).intersection(audit["validation_pids"])
    changed = _raw()
    pid = computed["participant_ids"][0]
    changed.loc[changed["pid"].eq(pid), "app_open_value"] = 1 - changed.loc[changed["pid"].eq(pid), "app_open_value"]
    other = _run(_prepare(changed))
    own_fold = int(computed["fold_ids"][0])
    np.testing.assert_array_equal(computed["fold_models"][own_fold]["coefficients"], other["fold_models"][own_fold]["coefficients"])


def test_ordered_same_day_visits_are_accepted_without_claiming_clock_verification():
    raw = _raw()
    # Preserve visit sequence while assigning two visits one calendar day.
    for _, group in raw.groupby("pid", sort=False):
        raw.loc[group.index[1], "date_created"] = group.iloc[0]["date_created"]
        raw.loc[group.index[1], "days_in_study"] = group.iloc[0]["days_in_study"]
    computed = _run(_prepare(raw))
    assert "assumed finalized" in computed["metadata"]["history_assumptions"]
    assert "do not verify" in computed["metadata"]["history_assumptions"]


def test_zero_working_regressions_recover_the_complete_utility_score(monkeypatch):
    monkeypatch.setattr(activation, "_fit", lambda cached, training, ridge: np.zeros(cached[0].gram.shape[0]))
    computed = _run(_prepare(_raw()))
    for detail in computed["by_activation"].values():
        np.testing.assert_allclose(detail["participant_contributions"]["plain"],
                                   detail["participant_contributions"]["direct"])


def test_terminal_endpoint_is_response_only_in_the_sbp_working_regression():
    original = _prepare(_raw())
    changed = original.copy()
    changed["last_sbp"] += 17
    caches = [activation._cache(
        activation._validated_frame(frame, analysis.PRIMARY_TREATMENT,
                                    "sbp_improvement_10mmhg", .8, .05),
        "sbp_improvement_10mmhg",
    ) for frame in (original, changed)]
    for before, after in zip(*caches):
        np.testing.assert_array_equal(before.design, after.design)
        np.testing.assert_allclose(after.utility, before.utility - 1.7)
        assert not np.array_equal(before.rhs, after.rhs)


@pytest.mark.parametrize("column,value,error", [
    ("g_prior_engagement", 17, "policy features/history"),
    ("g_current_policy", 17, "policy features/history"),
    ("g_context_reallocation", 0, "policy features/history"),
    ("prob_sent", 1, "strictly between"),
])
def test_invalid_features_and_probabilities_are_not_silently_repaired(column, value, error):
    frame = _prepare(_raw())
    frame.loc[frame.index[0], column] = value
    with pytest.raises(ValueError, match=error):
        _run(frame)


def test_unknown_context_and_undefined_future_engagement_block_instead_of_selecting_rows():
    frame = _prepare(_raw())
    bad = frame.copy()
    bad.loc[0, "message_type"] = "unknown"
    with pytest.raises(ValueError, match="only grocery"):
        _run(bad)
    raw = _raw()
    last = raw.groupby("pid", sort=False).tail(1).index[0]
    raw.loc[last, "app_open_value"] = np.nan
    with pytest.raises(ValueError, match="must be finite|positive future outcome counts"):
        _run(_prepare(raw))


@pytest.mark.parametrize("column", ["baseline_sbp", "last_sbp"])
def test_sbp_missing_or_inconsistent_endpoints_never_change_cohort(column):
    prepared = _prepare(_raw())
    bad = prepared.copy()
    bad.loc[0, column] = np.nan
    with pytest.raises(ValueError, match="must be finite"):
        _run(bad, outcome="sbp_improvement_10mmhg")
    bad.loc[0, column] = prepared.loc[0, column] + 1
    with pytest.raises(ValueError, match="constant within participant"):
        _run(bad, outcome="sbp_improvement_10mmhg")


def test_never_activated_scenario_has_zero_gradient_metric_and_contributions():
    computed = _run(_prepare(_raw()), activation_days=(999.0,))
    detail = computed["by_activation"][999.0]
    assert detail["metadata"]["n_active"] == 0
    assert detail["metadata"]["n_no_start"] == computed["metadata"]["n_participants"]
    np.testing.assert_array_equal(detail["metric"], np.zeros((3, 3)))
    for method in activation.ESTIMATOR_ORDER:
        np.testing.assert_array_equal(detail["gradients"][method], np.zeros(3))
        np.testing.assert_array_equal(detail["covariances"][method], np.zeros((3, 3)))
        np.testing.assert_array_equal(detail["participant_contributions"][method], np.zeros((6, 3)))


def test_two_person_fixture_requires_explicit_smoke_mode_and_has_no_scientific_inference():
    raw = pd.read_csv(FIXTURE, parse_dates=["date_created"])
    prepared = _prepare(raw.loc[raw["treatment"].eq(analysis.PRIMARY_TREATMENT)])
    with pytest.raises(ValueError, match="two-person"):
        _run(prepared)
    computed = _run(prepared, allow_small_sample=True)
    assert not computed["metadata"]["inference_available"]
    assert computed["gradient_table"]["se"].isna().all()
    assert computed["gradient_table"]["status"].eq("synthetic_inference_unavailable").all()
