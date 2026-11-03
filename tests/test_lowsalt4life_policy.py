"""Deterministic policy-plumbing and optimization checks, without simulations.

All trajectory tests copy or trim the existing public artificial fixture.
Optimization tests use fixed vectors/matrices and deterministic grids.
"""

from pathlib import Path
import json

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life.analysis import PRIMARY_TREATMENT, prepare_analysis_frame
from application_lowsalt4life.policy_estimation import (
    DIRECTION_ORDER,
    estimate_policy_inputs,
)
from application_lowsalt4life.policy_optimization import (
    adaptive_probability_extrema,
    chi_square_quantile,
    chi_square_quantile_3,
    feasible_policy_features,
    optimize_policy,
)
from application_lowsalt4life import analyze_policy as cli
from application_lowsalt4life import compare_efficiency as comparison_cli


FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "application_lowsalt4life"
    / "data"
    / "synthetic"
    / "engage_distal_synthetic.csv"
)
ESTIMATORS = ("direct", "plain", "unit_prefix", "calibrated_prefix")


def _raw_fixture(copies=3):
    raw = pd.read_csv(FIXTURE, parse_dates=["date_created"])
    raw = raw.loc[raw["treatment"].eq(PRIMARY_TREATMENT)].copy()
    pieces = []
    for copy in range(copies):
        piece = raw.copy()
        piece["pid"] = piece["pid"].astype(str) + f"_copy{copy}"
        piece["rand_id"] += copy * 10000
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
def operational_policy_result():
    raw = _raw_fixture()
    # One participant has no eligible decision after the operational start.
    raw.loc[raw["pid"].eq("P200_copy2"), "app_open_value"] = np.nan
    keep = ~raw["pid"].eq("P200_copy2") | raw["days_in_study"].lt(60)
    prepared = _prepare(raw.loc[keep].copy())
    result = estimate_policy_inputs(
        prepared, start_day=60, seed=932, outer_folds=3, inner_folds=2
    )
    return prepared, result


def test_policy_has_three_prespecified_directions():
    assert tuple(DIRECTION_ORDER) == (
        "dosage",
        "context_reallocation",
        "prior_engagement",
    )
    assert "current_policy" not in DIRECTION_ORDER
    states = np.asarray(feasible_policy_features(), dtype=float)
    assert states.shape == (6, 3)
    assert {tuple(row) for row in states} == {
        (1.0, context, prior)
        for context in (-1.0, 1.0)
        for prior in (-1.0, 0.0, 1.0)
    }


def test_one_operational_start_keeps_prestart_prior_history(operational_policy_result):
    prepared, result = operational_policy_result
    rows = result["operational_rows"]
    assert rows["pid"].nunique() == 5
    assert rows.groupby("pid")["start_idx"].nunique().eq(1).all()
    assert rows.groupby("pid").size().eq(4).all()
    assert rows["observed_start_day"].eq(70).all()
    for pid, group in rows.groupby("pid", sort=False):
        expected_index = prepared.index[
            prepared["pid"].eq(pid) & prepared["days_in_study"].ge(60)
        ][0]
        assert group["start_idx"].eq(expected_index).all()
        first = group.sort_values("days_in_study").iloc[0]
        assert first["future_idx"] == expected_index
        # Day20 engagement is available before day70 and must survive trimming.
        expected_prior = -1.0 if pid.startswith("P200") else 1.0
        assert first["g_prior_engagement"] == expected_prior
        assert first["g_prior_engagement"] == prepared.loc[
            expected_index, "g_prior_engagement"
        ]


def test_no_start_participants_have_zero_contributions_in_population_mean(
    operational_policy_result,
):
    _, result = operational_policy_result
    pids = list(result["participant_ids"])
    assert len(pids) == 6
    inactive = pids.index("P200_copy2")
    for estimator in ESTIMATORS:
        values = np.asarray(result["participant_contributions"][estimator])
        assert values.shape == (6, 3)
        np.testing.assert_array_equal(values[inactive], np.zeros(3))
        np.testing.assert_allclose(result["gradients"][estimator], values.mean(axis=0))
    table = result["gradient_table"]
    assert table["n_participants"].eq(6).all()
    assert table["n_active"].eq(5).all()
    assert table["n_no_start"].eq(1).all()


def test_joint_covariance_is_empirical_contribution_covariance_divided_by_n(
    operational_policy_result,
):
    _, result = operational_policy_result
    saw_nonzero_off_diagonal = False
    for estimator in ESTIMATORS:
        values = np.asarray(result["participant_contributions"][estimator])
        expected = np.cov(values, rowvar=False, ddof=1) / len(values)
        actual = np.asarray(result["covariances"][estimator])
        np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)
        off_diagonal = expected - np.diag(np.diag(expected))
        saw_nonzero_off_diagonal |= np.any(np.abs(off_diagonal) > 1e-8)
        table = result["gradient_table"]
        table = table.loc[table["estimator"].eq(estimator)].set_index("direction")
        np.testing.assert_allclose(
            table.loc[list(DIRECTION_ORDER), "se"], np.sqrt(np.diag(expected))
        )
    assert saw_nonzero_off_diagonal


def test_local_kl_metric_includes_no_start_participants_in_denominator(
    operational_policy_result,
):
    _, result = operational_policy_result
    rows = result["operational_rows"]
    features = rows[[f"g_{direction}" for direction in DIRECTION_ORDER]].to_numpy()
    probability = rows["prob_sent"].to_numpy()
    weights = probability * (1.0 - probability)
    total = features.T @ (weights[:, None] * features)
    expected = total / len(result["participant_ids"])
    np.testing.assert_allclose(result["metric"], expected, rtol=1e-12, atol=1e-12)
    assert not np.allclose(result["metric"], total / rows["pid"].nunique())


def test_later_zero_outcome_count_does_not_remove_future_assignment_scores():
    raw = _raw_fixture()
    terminal = raw["pid"].eq("P200_copy0") & raw["days_in_study"].eq(150)
    raw.loc[terminal, "app_open_value"] = np.nan
    prepared = _prepare(raw)
    result = estimate_policy_inputs(
        prepared, seed=142, outer_folds=3, inner_folds=2
    )
    rows = result["operational_rows"]
    participant_rows = rows.loc[rows["pid"].eq("P200_copy0")]
    assert len(participant_rows) == 4
    assert participant_rows["days_in_study"].max() == 150
    start = prepared.loc[
        prepared["pid"].eq("P200_copy0") & prepared["days_in_study"].ge(60)
    ].iloc[0]
    expected = np.array([
        start["utility_longrun_app_open"] * start[f"score_{direction}"]
        for direction in DIRECTION_ORDER
    ])
    position = list(result["participant_ids"]).index("P200_copy0")
    np.testing.assert_allclose(
        result["participant_contributions"]["direct"][position], expected
    )
    assert expected[0] == pytest.approx(-2.0 / 15.0)


def test_selected_start_requires_a_defined_utility():
    raw = _raw_fixture()
    selected_future = raw["pid"].eq("P200_copy0") & raw["days_in_study"].ge(60)
    raw.loc[selected_future, "app_open_value"] = np.nan
    with pytest.raises(ValueError, match="(?i)(count|utility|outcome)"):
        estimate_policy_inputs(_prepare(raw), outer_folds=3, inner_folds=2)


def test_no_activated_participants_gives_zero_gradient_and_abstention():
    prepared = _prepare(_raw_fixture())
    result = estimate_policy_inputs(
        prepared, start_day=999, outer_folds=3, inner_folds=2
    )
    assert result["operational_rows"].empty
    np.testing.assert_array_equal(result["metric"], np.zeros((3, 3)))
    for estimator in ESTIMATORS:
        np.testing.assert_array_equal(result["gradients"][estimator], np.zeros(3))
        np.testing.assert_array_equal(
            result["covariances"][estimator], np.zeros((3, 3))
        )
    recommendation = optimize_policy(
        result["gradients"]["unit_prefix"],
        result["covariances"]["unit_prefix"],
        result["metric"],
        kl_budget=0.01,
    )
    assert not recommendation["recommended"]
    np.testing.assert_array_equal(recommendation["eta"], np.zeros(3))


def test_observed_unfinished_prior_engagement_is_rejected_before_fitting():
    raw = _raw_fixture()
    first, second = raw.index[raw["pid"].eq("P200_copy0")][:2]
    raw.loc[second, "date_created"] = (
        raw.loc[first, "date_created"] + pd.Timedelta(minutes=29)
    )
    raw.loc[second, "days_in_study"] = raw.loc[first, "days_in_study"]
    with pytest.raises(ValueError, match="(?i)(30-minute|prior engagement)"):
        estimate_policy_inputs(_prepare(raw), outer_folds=3, inner_folds=2)


@pytest.mark.parametrize(
    ("column", "value", "message"),
    [
        ("prob_sent", 0.7, "(?i)(fixed|probability|0.8)"),
        ("message_type", "undefined_context", "(?i)(context|grocery|restaurant)"),
    ],
)
def test_operational_policy_rejects_baselines_outside_defined_class(column, value, message):
    raw = _raw_fixture()
    raw.loc[raw.index[0], column] = value
    with pytest.raises(ValueError, match=message):
        estimate_policy_inputs(_prepare(raw), outer_folds=3, inner_folds=2)


def _assert_coefficients_equal(left, right):
    if isinstance(left, dict):
        assert set(left) == set(right)
        for key in left:
            _assert_coefficients_equal(left[key], right[key])
    else:
        np.testing.assert_allclose(left, right, rtol=0.0, atol=0.0)


def test_policy_calibration_and_models_exclude_outer_validation_participants():
    raw = _raw_fixture(copies=4)
    result = estimate_policy_inputs(
        _prepare(raw), seed=91, outer_folds=2, inner_folds=2
    )
    fold = sorted(result["fold_audit"])[0]
    audit = result["fold_audit"][fold]
    heldout = set(audit["validation_pids"])
    assert not heldout.intersection(audit["training_pids"])
    assert audit["inner_models"]
    for inner in audit["inner_models"]:
        assert not heldout.intersection(inner["training_pids"])
        assert not heldout.intersection(inner["validation_pids"])
        assert not set(inner["training_pids"]).intersection(inner["validation_pids"])

    changed = raw.copy()
    final_rows = changed.loc[changed["pid"].isin(heldout)].groupby("pid")[
        "days_in_study"
    ].idxmax()
    changed.loc[final_rows, "app_open_value"] = (
        1.0 - changed.loc[final_rows, "app_open_value"]
    )
    second = estimate_policy_inputs(
        _prepare(changed), seed=91, outer_folds=2, inner_folds=2
    )
    _assert_coefficients_equal(
        audit["coefficients"], second["fold_audit"][fold]["coefficients"]
    )
    first_calibration = result["calibration_diagnostics"]
    second_calibration = second["calibration_diagnostics"]
    keys = ["outer_fold", "direction"]
    pd.testing.assert_frame_equal(
        first_calibration.loc[first_calibration["outer_fold"].eq(fold)]
        .sort_values(keys).reset_index(drop=True),
        second_calibration.loc[second_calibration["outer_fold"].eq(fold)]
        .sort_values(keys).reset_index(drop=True),
    )


def test_joint_ellipsoid_cutoff_and_isotropic_closed_form_optimum():
    cutoff = chi_square_quantile_3(0.95)
    assert cutoff == pytest.approx(7.814727903251179, rel=1e-9)
    gradient = np.array([1.0, 2.0, 2.0])
    covariance = 0.01 * np.eye(3)
    metric = 2.0 * np.eye(3)
    budget = 0.005
    result = optimize_policy(gradient, covariance, metric, kl_budget=budget)
    expected_eta = np.sqrt(2 * budget / 2.0) * gradient / np.linalg.norm(gradient)
    np.testing.assert_allclose(result["eta"], expected_eta, rtol=1e-7, atol=1e-9)
    eta = np.asarray(result["eta"])
    expected_se = np.sqrt(eta @ covariance @ eta)
    assert result["linearized_improvement"] == pytest.approx(gradient @ eta)
    assert result["linearized_se"] == pytest.approx(expected_se)
    assert result["lcb_linear"] == pytest.approx(
        gradient @ eta - np.sqrt(cutoff) * expected_se
    )
    assert result["chi_square_cutoff"] == pytest.approx(cutoff)
    assert result["local_kl"] == pytest.approx(budget)
    assert result["recommended"]


def test_optimizer_uses_covariance_of_gradient_estimate_without_extra_n_scaling():
    gradient = np.array([0.8, 0.6, 0.4])
    # This matrix is already Var(Gamma_hat), including division by n=20.
    covariance = np.array([[0.20, 0.04, 0.0], [0.04, 0.10, 0.02], [0.0, 0.02, 0.15]]) / 20
    result = optimize_policy(
        gradient, covariance, np.eye(3), kl_budget=0.002
    )
    eta = np.asarray(result["eta"])
    assert np.linalg.norm(eta) > 0
    assert result["linearized_se"] == pytest.approx(
        np.sqrt(eta @ covariance @ eta)
    )
    assert not np.isclose(
        result["linearized_se"], np.sqrt(eta @ covariance @ eta / 20)
    )


def test_kl_optimum_dominates_a_deterministic_grid_when_probability_caps_inactive():
    gradient = np.array([0.9, -0.5, 0.7])
    covariance = np.array([[0.014, 0.003, 0.001], [0.003, 0.009, -0.002], [0.001, -0.002, 0.012]])
    metric = np.array([[1.2, 0.15, 0.0], [0.15, 0.8, 0.1], [0.0, 0.1, 1.1]])
    budget = 0.003
    result = optimize_policy(gradient, covariance, metric, kl_budget=budget)
    assert result["recommended"]
    assert result["probability_shrink"] == pytest.approx(1.0)
    cutoff = chi_square_quantile_3(0.95)
    # A fixed spherical grid, transformed to the metric ellipsoid. This is
    # numerical verification of an optimizer, not a sampling experiment.
    eigenvalues, eigenvectors = np.linalg.eigh(metric)
    invsqrt = (eigenvectors * (1 / np.sqrt(eigenvalues))) @ eigenvectors.T
    angles = np.linspace(0.0, np.pi, 41)
    azimuths = np.linspace(0.0, 2 * np.pi, 81, endpoint=False)
    theta, phi = np.meshgrid(angles, azimuths, indexing="ij")
    sphere = np.column_stack([
        (np.sin(theta) * np.cos(phi)).ravel(),
        (np.sin(theta) * np.sin(phi)).ravel(),
        np.cos(theta).ravel(),
    ])
    candidates = np.sqrt(2 * budget) * (sphere @ invsqrt.T)
    values = candidates @ gradient - np.sqrt(
        cutoff * np.einsum("ij,jk,ik->i", candidates, covariance, candidates)
    )
    assert result["lcb_linear"] >= values.max() - 1e-7
    assert result["local_kl"] <= budget * (1 + 1e-8)


def test_probability_feasibility_uses_common_logit_shrink_without_clipping():
    baseline = 0.8
    result = optimize_policy(
        np.array([0.0, 1.0, 1.0]),
        1e-4 * np.eye(3),
        np.eye(3),
        kl_budget=2.0,
        baseline_probability=baseline,
        probability_bounds=(0.1, 0.9),
    )
    eta = np.asarray(result["eta"])
    assert result["recommended"]
    assert 0 < result["probability_shrink"] < 1
    logit = np.log(baseline / (1 - baseline))
    probability = 1 / (1 + np.exp(-(logit + feasible_policy_features() @ eta)))
    assert probability.min() >= 0.1 - 1e-12
    assert probability.max() <= 0.9 + 1e-12
    assert probability.max() == pytest.approx(0.9)
    assert result["probability_min"] == pytest.approx(probability.min())
    assert result["probability_max"] == pytest.approx(probability.max())
    assert result["local_kl"] <= 2.0
    np.testing.assert_allclose(eta[1], eta[2])
    assert eta[0] == pytest.approx(0.0, abs=1e-10)


@pytest.mark.parametrize("singular", ["covariance", "metric"])
def test_rank_deficiency_abstains_without_regularizing(singular):
    covariance, metric = np.eye(3) * 0.01, np.eye(3)
    if singular == "covariance":
        covariance[2, 2] = 0.0
    else:
        metric[2, 2] = 0.0
    result = optimize_policy(
        np.ones(3), covariance, metric, kl_budget=0.01
    )
    assert not result["recommended"]
    np.testing.assert_array_equal(result["eta"], np.zeros(3))
    assert "rank" in result["status"] or "singular" in result["status"]


@pytest.mark.parametrize("gradient", [np.zeros(3), np.array([0.01, -0.01, 0.02])])
def test_no_positive_joint_lower_bound_returns_zero_update(gradient):
    result = optimize_policy(gradient, np.eye(3), np.eye(3), kl_budget=0.01)
    assert not result["recommended"]
    np.testing.assert_array_equal(result["eta"], np.zeros(3))


def test_two_participant_smoke_input_never_recommends_a_policy():
    prepared = _prepare(_raw_fixture(copies=1))
    with pytest.raises(ValueError, match="(?i)(participant|small|three|3)"):
        estimate_policy_inputs(prepared)
    result = estimate_policy_inputs(prepared, allow_small_sample=True)
    assert result["metadata"]["inference_available"] is False
    assert result["gradient_table"]["se"].isna().all()
    optimized = optimize_policy(
        result["gradients"]["plain"],
        result["covariances"]["plain"],
        result["metric"],
        kl_budget=0.01,
        allow_recommendation=False,
    )
    assert not optimized["recommended"]
    np.testing.assert_array_equal(optimized["eta"], np.zeros(3))
    assert optimized["status"] == "insufficient_information"


def test_policy_cli_synthetic_check_exports_aggregates_and_abstains(tmp_path, capsys):
    output = tmp_path / "policy"
    legacy_directory = FIXTURE.parents[2] / "output"
    legacy_existed = legacy_directory.exists()
    legacy_before = {
        path.name: path.read_bytes()
        for path in legacy_directory.iterdir()
        if path.is_file()
    } if legacy_existed else {}
    args = [
        "--input", str(FIXTURE), "--out", str(output),
        "--synthetic-check", "--invalid-prob-action", "drop",
    ]
    assert cli.main(args) == 0
    assert {path.name for path in output.iterdir()} == {
        "policy_gradients.csv",
        "policy_covariance.csv",
        "policy_metric.csv",
        "policy_calibration.csv",
        "policy_state_probabilities.csv",
        "policy_recommendation.json",
        "policy_manifest.json",
        "READ_ME.txt",
    }
    recommendation = json.loads((output / "policy_recommendation.json").read_text())
    manifest = json.loads((output / "policy_manifest.json").read_text())
    assert not recommendation["recommended"]
    assert recommendation["eta"] == [0.0, 0.0, 0.0]
    assert recommendation["status"] == "insufficient_information"
    assert recommendation["primary_estimator"] == "unit_prefix"
    assert manifest["settings"]["start_day"] == 60.0
    assert manifest["settings"]["estimator"] == "unit_prefix"
    assert manifest["settings"]["kl_budget"] == 0.01
    assert manifest["settings"]["alpha"] == 0.05
    assert manifest["analysis"]["n_dropped_invalid_prob_rows"] == 1
    assert manifest["analysis"]["inference_available"] is False
    states = pd.read_csv(output / "policy_state_probabilities.csv")
    assert len(states) == 6
    np.testing.assert_allclose(states["updated_probability"], 0.8)
    gradients = pd.read_csv(output / "policy_gradients.csv")
    assert set(gradients["estimator"]) == set(ESTIMATORS)
    assert set(gradients["direction"]) == set(DIRECTION_ORDER)
    assert gradients["se"].isna().all()
    covariance = pd.read_csv(output / "policy_covariance.csv")
    assert len(covariance) == len(ESTIMATORS) * 9
    assert (
        covariance["direction_row"] != covariance["direction_column"]
    ).any()
    for path in output.iterdir():
        text = path.read_text(encoding="utf-8")
        assert str(FIXTURE) not in text
        for pid in ("P100", "P101", "P102", "P200", "P201"):
            assert pid not in text
        if path.suffix == ".csv":
            columns = pd.read_csv(path).columns
            assert not set(columns).intersection(
                {"pid", "participant_id", "start_idx", "future_idx", "coefficients"}
            )
    assert legacy_directory.exists() == legacy_existed
    legacy_after = {
        path.name: path.read_bytes()
        for path in legacy_directory.iterdir()
        if path.is_file()
    } if legacy_directory.exists() else {}
    assert legacy_after == legacy_before
    captured = capsys.readouterr()
    assert "no scientific policy recommendation" in captured.out
    assert not captured.err


def test_policy_cli_preserves_existing_outputs_and_rejects_wrong_smoke_file(
    tmp_path, monkeypatch
):
    def must_not_read(*args, **kwargs):
        pytest.fail("Path validation must precede reading participant data.")

    monkeypatch.setattr(cli, "prepare_data", must_not_read)
    existing = tmp_path / "existing"
    existing.mkdir()
    marker = existing / "keep.txt"
    marker.write_text("existing results", encoding="utf-8")
    assert cli.main(
        ["--input", str(FIXTURE), "--out", str(existing), "--synthetic-check"]
    ) == 2
    assert marker.read_text() == "existing results"
    assert list(existing.iterdir()) == [marker]

    copied_fixture = tmp_path / "copied_fixture.csv"
    copied_fixture.write_bytes(FIXTURE.read_bytes())
    output = tmp_path / "wrong_smoke"
    assert cli.main(
        ["--input", str(copied_fixture), "--out", str(output), "--synthetic-check"]
    ) == 2
    assert not output.exists()


@pytest.mark.parametrize("location", ["input", "output"])
def test_policy_cli_private_repository_paths_are_blocked_before_read(
    tmp_path, monkeypatch, location
):
    repository = tmp_path / "repository"
    repository.mkdir()
    monkeypatch.setattr(comparison_cli, "REPOSITORY", repository)
    source = (repository if location == "input" else tmp_path) / "artificial.csv"
    source.write_bytes(FIXTURE.read_bytes())
    output = (repository if location == "output" else tmp_path) / "policy"

    def must_not_read(*args, **kwargs):
        pytest.fail("Private paths in the repository must fail before reading.")

    monkeypatch.setattr(cli, "prepare_data", must_not_read)
    assert cli.main(["--input", str(source), "--out", str(output)]) == 2
    assert not output.exists()


def test_policy_cli_keeps_data_errors_out_of_console(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(comparison_cli, "REPOSITORY", tmp_path / "repository")
    source = tmp_path / "artificial.csv"
    source.write_bytes(FIXTURE.read_bytes())
    output = tmp_path / "policy"
    args = cli.parse_args(["--input", str(source), "--out", str(output)])
    assert args.invalid_prob_action == "error"
    assert cli.main(["--input", str(source), "--out", str(output)]) == 1
    assert {path.name for path in output.iterdir()} == {"policy_error.log"}
    log = (output / "policy_error.log").read_text(encoding="utf-8")
    assert "prob_sent" in log
    assert "Traceback" in log
    captured = capsys.readouterr()
    assert not captured.out
    assert "Policy analysis failed" in captured.err
    assert str(source) not in captured.err
    assert "prob_sent" not in captured.err
    assert "Traceback" not in captured.err


@pytest.mark.parametrize(
    ("dimension", "expected"),
    [(1, 3.841458820694124), (2, 5.991464547107979),
     (4, 9.487729036781154), (9, 16.918977604620448),
     (100, 124.34211340400407)],
)
def test_joint_cutoff_uses_complete_policy_feature_dimension(dimension, expected):
    assert chi_square_quantile(0.95, dimension) == pytest.approx(expected, rel=1e-10)


def test_four_feature_policy_has_joint_closed_form_and_exact_probability_domain():
    gradient = np.array([1.0, 2.0, 2.0, 1.0])
    metric = 2.0 * np.eye(4)
    covariance = 0.01 * np.eye(4)
    budget = 0.0005
    result = optimize_policy(
        gradient, covariance, metric, kl_budget=budget,
        probability_bounds=(0.01, 0.99), amplification_probability_range=(0.2, 0.9),
    )
    expected = np.sqrt(budget) * gradient / np.linalg.norm(gradient)
    np.testing.assert_allclose(result["eta"], expected, rtol=1e-10, atol=1e-12)
    assert result["recommended"]
    assert result["wald_dimension"] == 4
    assert result["chi_square_cutoff"] == pytest.approx(9.487729036781154)
    assert result["local_kl"] == pytest.approx(budget)
    probability = np.linspace(0.2, 0.9, 20001)
    logits = np.log(probability / (1 - probability))
    amplification = np.clip((probability - 0.8) / 0.05, -1, 1)
    predicted = np.concatenate([
        1 / (1 + np.exp(-(logits + expected[0] + context * expected[1]
                         + prior * expected[2] + amplification * expected[3])))
        for context in (-1, 1) for prior in (-1, 0, 1)
    ])
    assert result["probability_min"] == pytest.approx(predicted.min(), abs=1e-10)
    assert result["probability_max"] == pytest.approx(predicted.max(), abs=1e-10)
    assert "declared" in result["probability_support_scope"]


def test_exact_adaptive_bounds_include_interior_stationary_extremum():
    # Endpoint/breakpoint checks miss a minimum near p=.82733. This minimum
    # determines whether the complete update respects the operational bound.
    candidate = np.array([-0.4, 0.0, 0.0, -0.35])
    exact_min, _ = adaptive_probability_extrema(candidate, (0.75, 0.85))
    endpoints = np.array([0.75, 0.8, 0.85])
    endpoint_logits = np.log(endpoints / (1 - endpoints)) + candidate[0] + candidate[3] * np.clip(
        (endpoints - 0.8) / 0.05, -1, 1
    )
    endpoint_min = float((1 / (1 + np.exp(-endpoint_logits))).min())
    assert exact_min < 0.727 < endpoint_min
    result = optimize_policy(
        candidate, np.eye(4) * 1e-8, np.eye(4),
        kl_budget=0.5 * float(candidate @ candidate),
        probability_bounds=(0.727, 0.95), amplification_probability_range=(0.75, 0.85),
    )
    assert result["recommended"]
    assert 0 < result["probability_shrink"] < 1
    assert result["probability_min"] == pytest.approx(0.727, abs=1e-12)
    grid = np.linspace(0.75, 0.85, 100001)
    eta = np.asarray(result["eta"])
    logits = np.log(grid / (1 - grid)) + eta[0] + eta[3] * np.clip((grid - 0.8) / 0.05, -1, 1)
    assert np.min(1 / (1 + np.exp(-logits))) >= 0.727 - 1e-12


def test_unavailable_inference_preserves_exploratory_candidates_without_recommendation():
    result = optimize_policy(
        np.array([1.0, 0.5, -0.3, 0.7]), np.eye(4) * 0.001, np.eye(4),
        kl_budget=0.005, probability_bounds=(0.01, 0.99),
        amplification_probability_range=(0.4, 0.9), allow_recommendation=False,
    )
    assert result["status"] == "insufficient_information"
    assert result["candidate_evaluation_status"] == "available"
    assert result["inference_available"] is False
    assert result["recommended"] is False
    np.testing.assert_array_equal(result["eta"], np.zeros(4))
    for name in ("plug_in_candidate", "pessimistic_candidate"):
        candidate = result[name]
        assert candidate["status"] == "available"
        assert np.linalg.norm(candidate["eta"]) > 0
        assert candidate["lcb_linear"] > 0
        assert candidate["local_kl"] <= 0.005 * (1 + 1e-10)
    assert "unavailable" in result["guarantee"]
    assert "descriptive" in result["guarantee"]


def test_finite_varying_probability_support_is_explicit_and_not_global():
    patterns = np.array([[1, -1], [1, 1], [1, 0]], dtype=float)
    probabilities = np.array([0.2, 0.8, 0.9])
    result = optimize_policy(
        np.array([2.0, 1.0]), np.eye(2) * 1e-4, np.eye(2), kl_budget=2,
        probability_bounds=(0.1, 0.95),
        support_patterns=patterns, support_probabilities=probabilities,
        feature_order=("dosage", "context"),
    )
    eta = np.asarray(result["eta"])
    q = 1 / (1 + np.exp(-(np.log(probabilities / (1 - probabilities)) + patterns @ eta)))
    assert result["recommended"]
    assert q.min() >= 0.1 - 1e-12
    assert q.max() <= 0.95 + 1e-12
    assert result["probability_max"] == pytest.approx(q.max())
    assert "finite" in result["probability_support_scope"]
    assert result["chi_square_cutoff"] == pytest.approx(5.991464547107979)


@pytest.mark.parametrize("singular", ["covariance", "metric"])
def test_four_dimensional_singular_geometry_never_drops_amplification(singular):
    covariance, metric = np.eye(4) * 0.01, np.eye(4)
    if singular == "covariance":
        covariance[3, 3] = 0
    else:
        metric[3, 3] = 0
    result = optimize_policy(
        np.ones(4), covariance, metric, kl_budget=0.01,
        amplification_probability_range=(0.5, 0.85),
    )
    assert not result["recommended"]
    assert result["status"] == f"rank_deficient_{singular}"
    assert result["wald_dimension"] == 4
    np.testing.assert_array_equal(result["eta"], np.zeros(4))


@pytest.mark.parametrize("singular", ["covariance", "metric"])
def test_descriptive_adaptive_failure_preserves_candidate_failure_reason(singular):
    covariance, metric = np.eye(4) * 0.01, np.eye(4)
    if singular == "covariance":
        covariance[3, 3] = 0
    else:
        metric[3, 3] = 0
    result = optimize_policy(
        np.ones(4), covariance, metric, kl_budget=0.01,
        amplification_probability_range=(0.5, 0.85), allow_recommendation=False,
    )
    assert result["status"] == "insufficient_information"
    assert result["candidate_evaluation_status"] == f"rank_deficient_{singular}"
    assert result["pessimistic_candidate"]["status"] == "not_available"
    assert result["pessimistic_candidate"]["reason"] == f"rank_deficient_{singular}"
    assert not result["recommended"]
    np.testing.assert_array_equal(result["eta"], np.zeros(4))
    if singular == "covariance":
        assert result["plug_in_candidate"]["status"] == "available"
    else:
        assert result["plug_in_candidate"]["reason"] == "rank_deficient_metric"


@pytest.mark.parametrize(
    "extra",
    [
        {},
        {"support_patterns": np.ones((3, 4))},
        {"support_patterns": np.ones((3, 3)), "support_probabilities": np.full(3, 0.8)},
        {"support_patterns": np.ones((3, 4)), "support_probabilities": np.array([0.8, np.nan, 0.8])},
        {"amplification_probability_range": (0.05, 0.85)},
        {"amplification_probability_range": (0.5, 0.85),
         "feature_order": ("dosage", "current_policy", "context_reallocation", "prior_engagement")},
    ],
)
def test_nondefault_policy_rejects_missing_or_invalid_probability_support(extra):
    with pytest.raises(ValueError):
        optimize_policy(np.ones(4), np.eye(4), np.eye(4), kl_budget=0.01, **extra)


def test_nuisance_features_cannot_inherit_context_prior_probability_support():
    with pytest.raises(ValueError, match="explicit probability support"):
        optimize_policy(
            np.ones(3), np.eye(3), np.eye(3), kl_budget=0.01,
            feature_order=("dosage", "age", "baseline_sbp"),
        )
