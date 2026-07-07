from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life.analysis import (
    FOCUS_TREATMENT,
    MESSAGE_TYPE_GROCERY,
    make_all_estimates,
    prepare_analysis_frame,
    prepare_data,
)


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
        last_month_days=30.0,
        learned_threshold=0.8,
        invalid_prob_action="drop",
    )

    assert len(df) == 12
    assert df.attrs["n_dropped_invalid_prob_rows"] == 1
    assert df["phase"].value_counts().to_dict() == {
        "month_0_2": 4,
        "month_3_4": 4,
        "month_5_6": 4,
    }
    assert df.groupby("pid")["_learned_policy_sign"].first().to_dict() == {
        "P100": 1.0,
        "P101": -1.0,
    }
    assert df.loc[df["days_in_study"] >= 120, "g_learned_policy"].eq(0.0).all()

    first = df[(df["pid"] == "P100") & (df["days_in_study"] == 10)].iloc[0]
    assert first["utility_longrun_app_open"] == pytest.approx(4.0 / 6.0)
    assert first["score_dosage"] == pytest.approx(0.25)


def test_synthetic_lowsalt4life_dataset_produces_expected_estimate_table_shape():
    df = prepare_data(
        FIXTURE,
        last_month_days=30.0,
        learned_threshold=0.8,
        invalid_prob_action="drop",
    )

    estimates = make_all_estimates(df, n_bootstrap=5, seed=20260706)

    assert len(estimates) == 36
    assert estimates["treatment"].unique().tolist() == [FOCUS_TREATMENT]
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
    ].iloc[0]
    assert main["n_decision_points"] == 4
    assert main["n_participants"] == 2
    assert main["mean_prob_sent"] == pytest.approx(0.55)
    assert np.isfinite(main["estimate"])


def test_lowsalt4life_rejects_unknown_invalid_probability_action():
    raw = pd.read_csv(FIXTURE, parse_dates=["date_created"])

    with pytest.raises(ValueError, match="invalid_prob_action"):
        prepare_analysis_frame(
            raw,
            last_month_days=30.0,
            learned_threshold=0.8,
            invalid_prob_action="keep",
        )
