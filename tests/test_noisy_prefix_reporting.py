"""Check the pairing and Monte Carlo uncertainty used in noisy-state reports."""
import copy

import numpy as np
import pytest

from simulation_study.benchmark_prefix_control import METHODS
from simulation_study.noisy_prefix_reporting import paired_comparisons, plot_comparisons


def records(*, identical=False, full_grid=False, count=24):
    output = []
    settings = (
        [(learner, b, noise) for learner in ("current_proxy", "omit_current")
         for b in (0.25, 0.5) for noise in (0.0, 0.3, 0.6)]
        if full_grid else [("current_proxy", 0.25, 0.3)]
    )
    for learner, b, noise in settings:
        scenario = f"{learner}_{b}_{noise}"
        truth = 0.4
        for replicate in range(count):
            base_error = (replicate - (count - 1) / 2) / count
            for method_index, method in enumerate(METHODS):
                scale = 1.0 if identical else 1.0 - 0.1 * method_index
                estimate = truth + scale * base_error
                output.append({
                    "scenario": scenario, "learner": learner,
                    "b": b, "sigma_obs": noise, "replicate": replicate,
                    "estimator": method, "truth": truth, "estimate": estimate,
                    "se": 0.2, "covered": int(abs(estimate - truth) <= 1.96 * 0.2),
                })
    return output


def test_identical_paired_methods_have_exact_zero_differences():
    result = paired_comparisons(records(identical=True), seed=113, bootstrap_reps=300)
    assert len(result) == 6
    assert sum(row["reference"] == "plain_tail" for row in result) == 5
    assert any(
        row["estimator"] == "prefix_calibrated" and row["reference"] == "prefix_unit"
        for row in result
    )
    for row in result:
        for key in (
            "variance_ratio", "variance_ratio_ci_lower", "variance_ratio_ci_upper",
            "mse_ratio", "mse_ratio_ci_lower", "mse_ratio_ci_upper",
        ):
            assert row[key] == 1
        for key in (
            "paired_variance_difference", "paired_variance_difference_mcse",
            "paired_mse_difference", "paired_mse_difference_mcse",
            "paired_estimate_difference", "paired_estimate_difference_mcse",
        ):
            assert row[key] == 0
        assert row["paired_replicates"] == 24
        assert row["usable_bootstrap_replicates"] == 300


def test_known_scale_ratio_preserves_pairing_in_bootstrap_and_direct_comparison():
    result = paired_comparisons(records(), seed=27, bootstrap_reps=250)
    for row in result:
        scale = 1 - 0.1 * METHODS.index(row["estimator"])
        reference_scale = 1 - 0.1 * METHODS.index(row["reference"])
        ratio = (scale / reference_scale)**2
        for key in (
            "variance_ratio", "variance_ratio_ci_lower", "variance_ratio_ci_upper",
            "mse_ratio", "mse_ratio_ci_lower", "mse_ratio_ci_upper",
        ):
            assert row[key] == pytest.approx(ratio, abs=1e-14)
        assert row["paired_estimate_difference_mcse"] > 0


def test_bias_changes_mse_comparison_without_changing_variance():
    data = records(identical=True)
    shift = 0.2
    for row in data:
        if row["estimator"] == "current_cv":
            row["estimate"] += shift
    result = paired_comparisons(data, seed=135, bootstrap_reps=250)
    comparison = next(row for row in result if row["estimator"] == "current_cv")
    errors = np.array([
        row["estimate"] - row["truth"] for row in data
        if row["estimator"] == "plain_tail"
    ])
    assert comparison["variance_ratio"] == pytest.approx(1)
    assert comparison["mse_ratio"] == pytest.approx(
        1 + shift**2 / np.mean(errors**2)
    )
    assert comparison["paired_mse_difference"] == pytest.approx(shift**2)
    assert comparison["paired_mse_difference_mcse"] == pytest.approx(
        2 * shift * np.std(errors, ddof=1) / np.sqrt(len(errors))
    )
    assert comparison["paired_estimate_difference"] == pytest.approx(shift)
    assert comparison["paired_estimate_difference_mcse"] == pytest.approx(0, abs=1e-16)


def test_input_order_and_other_scenarios_do_not_change_results():
    data = records(full_grid=True)
    expected = paired_comparisons(data, seed=13, bootstrap_reps=150)
    np.random.default_rng(18).shuffle(data)
    assert paired_comparisons(data, seed=13, bootstrap_reps=150) == expected
    scenario = expected[0]["scenario"]
    single = [row for row in data if row["scenario"] == scenario]
    assert paired_comparisons(single, seed=13, bootstrap_reps=150) == [
        row for row in expected if row["scenario"] == scenario
    ]


@pytest.mark.parametrize("mutation,match", [
    ("duplicate", "Duplicate"),
    ("missing", "same replicate IDs"),
    ("truth", "Inconsistent truth"),
    ("metadata", "Inconsistent scenario metadata"),
    ("nonfinite", "finite"),
    ("unknown", "Unknown estimator"),
])
def test_invalid_pairings_are_rejected(mutation, match):
    data = records()
    if mutation == "duplicate":
        data.append(copy.copy(data[0]))
    elif mutation == "missing":
        data.pop()
    elif mutation == "truth":
        data[0]["truth"] += 0.1
    elif mutation == "metadata":
        data[0]["sigma_obs"] += 0.1
    elif mutation == "nonfinite":
        data[0]["estimate"] = np.nan
    elif mutation == "unknown":
        data[0]["estimator"] = "unknown"
    with pytest.raises(ValueError, match=match):
        paired_comparisons(data, seed=0, bootstrap_reps=100)


@pytest.mark.parametrize("constant", [0.1, 0.5])
def test_constant_reference_is_rejected(constant):
    data = records()
    for row in data:
        if row["estimator"] == "prefix_unit":
            row["estimate"] = constant
    with pytest.raises(ValueError, match="nondegenerate replicates"):
        paired_comparisons(data, seed=0, bootstrap_reps=100)


def test_degenerate_bootstrap_draws_are_counted_in_small_sample():
    result = paired_comparisons(
        records(identical=True, count=3), seed=115, bootstrap_reps=500
    )
    for row in result:
        assert 0 < row["usable_variance_bootstrap_replicates"] < 500
        assert 0 < row["usable_mse_bootstrap_replicates"] <= 500
        assert row["variance_ratio_ci_lower"] == row["variance_ratio_ci_upper"] == 1


def test_plots_create_both_comparisons_with_pointwise_labels(tmp_path):
    result = paired_comparisons(records(full_grid=True), seed=2, bootstrap_reps=100)
    paths = plot_comparisons(result, tmp_path)
    assert {path.name for path in paths} == {
        "noisy_variance_comparison.png", "noisy_variance_comparison.svg",
        "calibrated_vs_unit.png", "calibrated_vs_unit.svg",
    }
    assert all(path.stat().st_size > 1000 for path in paths)
    svg = (tmp_path / "calibrated_vs_unit.svg").read_text(encoding="utf-8")
    assert "Pointwise 95%" in svg
    assert "Interim measurement-noise SD (state units)" in svg
    assert "Calibrated prefix variance / unit prefix variance" in svg


def test_plot_refuses_missing_facet(tmp_path):
    result = paired_comparisons(records(full_grid=True), seed=2, bootstrap_reps=100)
    result = [
        row for row in result
        if not (row["b"] == 0.5 and row["sigma_obs"] == 0.6)
    ]
    with pytest.raises(ValueError, match="Missing plotted comparison"):
        plot_comparisons(result, tmp_path)
