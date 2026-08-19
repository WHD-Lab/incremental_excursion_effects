from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life.analysis import (
    DIRECTION_ORDER,
    DIRECT_ESTIMATOR,
    EXPLORATORY_TREATMENT,
    MESSAGE_TYPE_GROCERY,
    PRIMARY_TREATMENT,
    TAIL_ESTIMATOR,
    make_all_estimates,
    make_prior_engagement_curve_estimates,
    prepare_analysis_frame,
    prepare_data,
)
from application_lowsalt4life.analyze_engage_distal import write_outputs


FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "application_lowsalt4life"
    / "data"
    / "synthetic"
    / "engage_distal_synthetic.csv"
)


def test_synthetic_lowsalt4life_dataset_prepares_analysis_frame():
    raw = pd.read_csv(FIXTURE, parse_dates=["date_created"])

    df = prepare_analysis_frame(
        raw,
        policy_reference_probability=0.8,
        policy_smoothing_width=0.05,
        invalid_prob_action="drop",
    )

    assert len(df) == 24
    assert df.attrs["n_dropped_invalid_prob_rows"] == 1
    assert df["phase"].value_counts().to_dict() == {
        "month_0_2": 8,
        "month_3_4": 8,
        "month_5_6": 8,
    }
    assert set(DIRECTION_ORDER) == {
        "dosage",
        "current_policy",
        "context_reallocation",
        "prior_engagement",
    }

    first = df[(df["pid"] == "P100") & (df["days_in_study"] == 10)].iloc[0]
    assert first["utility_longrun_app_open"] == pytest.approx(4.0 / 6.0)
    assert first["score_dosage"] == pytest.approx(0.25)
    assert first["denom_net_dosage"] == pytest.approx(1.1925)
    assert first["denom_move_dosage"] == pytest.approx(1.1925)
    assert first["denom_kl_sq_dosage"] == pytest.approx(1.1925)
    assert first["g_current_policy"] == pytest.approx(-1.0)
    assert first["g_context_reallocation"] == pytest.approx(1.0)
    assert first["g_prior_engagement"] == pytest.approx(0.0)

    second = df[(df["pid"] == "P100") & (df["days_in_study"] == 20)].iloc[0]
    assert second["g_context_reallocation"] == pytest.approx(-1.0)
    assert second["g_prior_engagement"] == pytest.approx(1.0)

    primary = df[df["treatment"] == PRIMARY_TREATMENT]
    assert primary["g_current_policy"].eq(0.0).all()


def test_synthetic_lowsalt4life_dataset_produces_expected_estimate_table_shape():
    df = prepare_data(
        FIXTURE,
        policy_reference_probability=0.8,
        policy_smoothing_width=0.05,
        invalid_prob_action="drop",
    )

    estimates = make_all_estimates(df, n_bootstrap=5, seed=20260706)

    assert len(estimates) == 180
    assert estimates["treatment"].unique().tolist() == [
        PRIMARY_TREATMENT,
        EXPLORATORY_TREATMENT,
    ]
    assert set(estimates["estimator"]) == {TAIL_ESTIMATOR, DIRECT_ESTIMATOR}
    assert (
        estimates[
            (estimates["treatment"] == PRIMARY_TREATMENT)
            & (estimates["utility"] == "longrun_app_open")
            & (estimates["estimator"] == TAIL_ESTIMATOR)
        ].shape[0]
        == 36
    )
    assert estimates[
        (estimates["utility"] == "sbp_improvement_10mmhg")
        | (estimates["treatment"] == EXPLORATORY_TREATMENT)
    ]["estimator"].eq(DIRECT_ESTIMATOR).all()
    assert set(estimates["message_type"]) == {
        "All",
        MESSAGE_TYPE_GROCERY,
        "userArrivedAtRestaurant",
    }

    main = estimates[
        (estimates["phase"] == "month_0_2")
        & (estimates["message_type"] == "All")
        & (estimates["utility"] == "longrun_app_open")
        & (estimates["direction"] == "dosage")
        & (estimates["treatment"] == PRIMARY_TREATMENT)
        & (estimates["estimator"] == TAIL_ESTIMATOR)
    ].iloc[0]
    assert main["n_decision_points"] == 4
    assert main["n_participants"] == 2
    assert main["mean_prob_sent"] == pytest.approx(0.8)
    assert main["d_net"] == pytest.approx(0.88)
    assert main["d_move"] == pytest.approx(0.88)
    assert main["kl_norm"] == pytest.approx(np.sqrt(0.88))
    assert main["theta_per_net_reportable"]
    assert main["theta_per_move_reportable"]
    assert main["theta_per_kl_reportable"]
    assert np.isfinite(main["theta_per_move_se"])
    assert np.isfinite(main["theta_per_move_ci_low"])
    assert np.isfinite(main["theta_per_move_ci_high"])
    assert np.isfinite(main["estimate"])

    fixed_policy = estimates[
        (estimates["phase"] == "month_0_2")
        & (estimates["message_type"] == "All")
        & (estimates["utility"] == "longrun_app_open")
        & (estimates["direction"] == "current_policy")
        & (estimates["treatment"] == PRIMARY_TREATMENT)
        & (estimates["estimator"] == TAIL_ESTIMATOR)
    ].iloc[0]
    assert not fixed_policy["theta_per_net_reportable"]
    assert not fixed_policy["theta_per_move_reportable"]
    assert not fixed_policy["theta_per_kl_reportable"]


def test_synthetic_lowsalt4life_dataset_produces_prior_engagement_curve():
    df = prepare_data(
        FIXTURE,
        policy_reference_probability=0.8,
        policy_smoothing_width=0.05,
        invalid_prob_action="drop",
    )

    curve = make_prior_engagement_curve_estimates(
        df, n_bootstrap=5, seed=20260706
    )

    assert len(curve) == 12
    assert set(curve["prior_engagement"]) == {"opened", "not_opened"}
    assert set(curve["estimator"]) == {TAIL_ESTIMATOR, DIRECT_ESTIMATOR}
    assert curve["treatment"].unique().tolist() == [PRIMARY_TREATMENT]
    assert curve["utility"].unique().tolist() == ["longrun_app_open"]
    assert curve["direction"].unique().tolist() == ["dosage"]
    assert curve["phase_index"].tolist() == [1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3]

    opened_first = curve[
        (curve["phase"] == "month_0_2")
        & (curve["prior_engagement"] == "opened")
        & (curve["estimator"] == TAIL_ESTIMATOR)
    ].iloc[0]
    assert opened_first["prior_engagement_label"] == "Prior app opening"
    assert opened_first["n_decision_points"] == 1
    assert np.isfinite(opened_first["estimate"])


def test_lowsalt4life_writes_focused_manuscript_tables(tmp_path):
    df = prepare_data(
        FIXTURE,
        policy_reference_probability=0.8,
        policy_smoothing_width=0.05,
        invalid_prob_action="drop",
    )
    estimates = make_all_estimates(df, n_bootstrap=5, seed=20260706)

    write_outputs(estimates, tmp_path)

    primary = pd.read_csv(tmp_path / "lowsalt4life_table_primary_compact.csv")
    assert len(primary) == 3
    assert {
        "Tail estimate (95% CI)",
        "Direct estimate (95% CI)",
    }.issubset(primary.columns)

    alternatives = pd.read_csv(
        tmp_path / "lowsalt4life_table_alternative_directions.csv"
    )
    assert len(alternatives) == 6
    assert set(alternatives["direction"]) == {
        "context_reallocation",
        "prior_engagement",
    }

    sbp = pd.read_csv(tmp_path / "lowsalt4life_table_sbp_dosage.csv")
    assert len(sbp) == 3
    assert sbp["direction"].eq("dosage").all()

    pjitai = pd.read_csv(tmp_path / "lowsalt4life_table_pjitai_secondary.csv")
    assert len(pjitai) == 6
    assert set(pjitai["direction"]) == {"dosage", "current_policy"}
    assert {
        "App opening (95% CI)",
        "SBP improvement (95% CI)",
    }.issubset(pjitai.columns)


def test_lowsalt4life_rejects_unknown_invalid_probability_action():
    raw = pd.read_csv(FIXTURE, parse_dates=["date_created"])

    with pytest.raises(ValueError, match="invalid_prob_action"):
        prepare_analysis_frame(
            raw,
            policy_reference_probability=0.8,
            policy_smoothing_width=0.05,
            invalid_prob_action="keep",
        )


def test_lowsalt4life_rejects_nonpositive_policy_smoothing_width():
    raw = pd.read_csv(FIXTURE, parse_dates=["date_created"])

    with pytest.raises(ValueError, match="policy_smoothing_width"):
        prepare_analysis_frame(
            raw,
            policy_reference_probability=0.8,
            policy_smoothing_width=0.0,
            invalid_prob_action="drop",
        )
