"""Deterministic aggregate-only checks for matched-recursive paper rendering."""

from copy import deepcopy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life.render_recursive import (
    DIRECTIONS, METHODS, OUTCOME_CODES, PHASES, PLOT_COLUMNS,
    render_recursive_csvs, write_recursive_outputs,
)


def aggregate_results(outcomes=("engagement", "sbp")):
    results = {}
    scales = {"direct": 2., "plain": 1., "unit_prefix": .8, "past_score_post_f": .7}
    for outcome in outcomes:
        estimates, curves = [], []
        multiplier = 1 if outcome == "engagement" else 100
        for pi, phase in enumerate(PHASES):
            for direction in DIRECTIONS:
                for mi, method in enumerate(METHODS):
                    estimate = multiplier * (.02 + .01 * pi + .001 * (mi - 1))
                    se = multiplier * (.02 - .0002) / 1.96 * scales[method]
                    if direction == "current_policy":
                        estimate, se = 0., 0.
                    row = {
                        "family": "full_utility", "outcome": OUTCOME_CODES[outcome],
                        "phase": phase, "direction": direction, "estimator": method,
                        "estimate": estimate, "se": se, "ci_low": estimate - 1.96 * se,
                        "ci_high": estimate + 1.96 * se, "n_participants": 8,
                        "n_participants_with_starts": 4, "n_starts": 6,
                        "status": "ok" if se > 0 else "degenerate_zero_variance",
                        "se_ratio_vs_plain": scales[method] if se > 0 else np.nan,
                        "variance_ratio_vs_plain": scales[method]**2 if se > 0 else np.nan,
                    }
                    estimates.append(row)
                    for prior in ("0", "1", "missing"):
                        curves.append({**row, "prior_engagement": prior,
                                       "n_participants_with_starts": 2, "n_starts": 2})
        results[outcome] = {
            "estimates": pd.DataFrame(estimates), "curve_estimates": pd.DataFrame(curves),
            "metadata": {"fitting_method": "matched_recursive_complete_utility"},
            # Private audit seams must never be traversed or serialized.
            "participant_totals": {"pid": "PRIVATE_IDENTIFIER_MUST_NOT_BE_EXPORTED"},
        }
    return results


def test_both_outcome_tables_retain_exact_cells_labels_and_readable_precision(tmp_path):
    results = aggregate_results()
    files = write_recursive_outputs(results, tmp_path)
    assert files and all(name.startswith("paper/") for name in files)
    assert all((tmp_path / name).is_file() for name in files)
    main = (tmp_path / "paper/lowsalt4life_table_augmented_direct.tex").read_text()
    assert "0.0002" in main
    assert "Observed future-average app opening" in main and "SBP improvement" in main
    assert "recursive" in main.lower()
    cells = pd.read_csv(tmp_path / "paper/table_cells.csv")
    assert len(cells) == 54
    assert set(cells["direction"]) == {"dosage", "context_reallocation", "prior_engagement"}
    assert not cells["direction"].eq("current_policy").any()
    for row in cells.to_dict("records"):
        source = results[row["outcome"]]["estimates"]
        selected = source.loc[source["phase"].eq(row["phase"])
                              & source["direction"].eq(row["direction"])
                              & source["estimator"].eq(row["estimator"])].iloc[0]
        assert row["estimate"] == pytest.approx(selected["estimate"], rel=1e-14)
        assert row["se"] == pytest.approx(selected["se"], rel=1e-14)
    for name in files:
        assert "PRIVATE_IDENTIFIER_MUST_NOT_BE_EXPORTED" not in (tmp_path / name).read_text()
    notes = (tmp_path / "paper/TABLE_NOTES.txt").read_text()
    assert "baseline SBP - final SBP" in notes and "calendar-day" in notes
    assert "not claimed to attain an efficiency bound" in notes


def test_figure_uses_same_source_intervals_existing_columns_styles_and_offsets(tmp_path):
    results = aggregate_results(("engagement",))
    write_recursive_outputs(results, tmp_path)
    path = tmp_path / "paper/lowsalt4life_prior_engagement_curve_opened.dat"
    data = pd.read_csv(path, sep=r"\s+")
    assert tuple(data.columns) == PLOT_COLUMNS
    np.testing.assert_allclose(data["x_value"], [.96, 1.96, 2.96])
    source = results["engagement"]["curve_estimates"]
    source = source.loc[source["prior_engagement"].eq("1") & source["direction"].eq("dosage")
                        & source["estimator"].eq("plain")]
    np.testing.assert_allclose(data["estimate"], source["estimate"])
    np.testing.assert_allclose(data["ci_low_delta"], source["estimate"] - source["ci_low"])
    np.testing.assert_allclose(data["ci_high_delta"], source["ci_high"] - source["estimate"])
    np.testing.assert_array_equal(data["n_participants"], source["n_participants_with_starts"])
    np.testing.assert_array_equal(data["n_participants"], source["n_participants_with_starts"])
    pgf = (tmp_path / "paper/lowsalt4life_prior_engagement_curve_pgfplots.tex").read_text()
    assert "mark=square*" in pgf and "black!35, only marks" in pgf
    assert "recursive augmented" in pgf and "tail" not in pgf
    assert str(tmp_path) not in pgf


@pytest.mark.parametrize("problem", ("duplicate", "ratio", "cohort", "nonfinite", "private_column", "provenance"))
def test_renderer_rejects_ambiguous_or_mislabeled_scientific_inputs(tmp_path, problem):
    results = aggregate_results()
    frame = results["engagement"]["estimates"]
    if problem == "duplicate":
        results["engagement"]["estimates"] = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    elif problem == "ratio":
        frame.loc[0, "se_ratio_vs_plain"] = 100
    elif problem == "cohort":
        frame.loc[0, "n_starts"] += 1
    elif problem == "nonfinite":
        frame.loc[0, "estimate"] = np.inf
    elif problem == "private_column":
        frame["pid"] = "private"
    else:
        results["engagement"]["metadata"]["fitting_method"] = "pooled_working"
    with pytest.raises(ValueError):
        write_recursive_outputs(results, tmp_path)
    assert not (tmp_path / "paper").exists()


def test_missing_expected_scientific_row_is_rejected(tmp_path):
    results = aggregate_results(("engagement",))
    results["engagement"]["estimates"] = results["engagement"]["estimates"].iloc[1:]
    with pytest.raises(ValueError, match="missing"):
        write_recursive_outputs(results, tmp_path)


def test_nonmatching_outcomes_are_rejected_even_if_each_outcome_is_internally_consistent(tmp_path):
    results = aggregate_results()
    results["sbp"]["estimates"]["n_starts"] = 9
    results["sbp"]["curve_estimates"]["n_starts"] = 3
    with pytest.raises(ValueError, match="cohorts or starting"):
        write_recursive_outputs(results, tmp_path)


def test_synthetic_and_missing_phase_cells_are_visible_without_fabricated_intervals(tmp_path):
    results = aggregate_results(("engagement",))
    for key in ("estimates", "curve_estimates"):
        frame = results["engagement"][key]
        frame = frame.loc[~frame["phase"].eq("month_5_6")].copy()
        frame.loc[frame["status"].eq("ok"), "status"] = "synthetic_smoke_only"
        frame.loc[:, ["se", "ci_low", "ci_high", "se_ratio_vs_plain", "variance_ratio_vs_plain"]] = np.nan
        # Zero-variance rows must have finite numerical fields even in a
        # synthetic run; label those synthetic too so all inference is suppressed.
        frame["status"] = "synthetic_smoke_only"
        results["engagement"][key] = frame
    write_recursive_outputs(results, tmp_path)
    main = (tmp_path / "paper/lowsalt4life_table_augmented_direct.tex").read_text()
    assert "synthetic" in main and "not provided" in main
    plotted = pd.read_csv(tmp_path / "paper/figure2_cells.csv")
    assert len(plotted) == 12 and not plotted["plotted"].any()
    for path in (tmp_path / "paper").glob("*.dat"):
        assert len(path.read_text().splitlines()) == 1


def test_absent_prior_stratum_is_labeled_without_a_zero_width_plot_interval(tmp_path):
    results = aggregate_results(("engagement",))
    frame = results["engagement"]["curve_estimates"]
    missing = frame["prior_engagement"].eq("1")
    frame.loc[missing, "status"] = "no_starts"
    frame.loc[missing, ["n_starts", "n_participants_with_starts"]] = 0
    frame.loc[missing, ["estimate", "se", "ci_low", "ci_high", "se_ratio_vs_plain", "variance_ratio_vs_plain"]] = np.nan
    frame.loc[frame["prior_engagement"].eq("0"), "n_starts"] = 4
    write_recursive_outputs(results, tmp_path)
    data = (tmp_path / "paper/lowsalt4life_prior_engagement_curve_opened.dat").read_text()
    assert len(data.splitlines()) == 1
    cells = pd.read_csv(tmp_path / "paper/figure2_cells.csv")
    assert cells.loc[cells["prior_engagement"].eq(1), "status"].eq("no_starts").all()


def test_explicit_aggregate_csv_entry_point_matches_inmemory_tables(tmp_path):
    results = aggregate_results(("engagement",))
    source = tmp_path / "source"
    source.mkdir()
    for key in ("estimates", "curve_estimates"):
        results["engagement"][key].to_csv(source / f"{key}.csv", index=False)
    inputs = {"engagement": {"estimates": source / "estimates.csv",
                             "curve_estimates": source / "curve_estimates.csv",
                             "metadata": results["engagement"]["metadata"]}}
    render_recursive_csvs(inputs, tmp_path / "csv_render")
    write_recursive_outputs(results, tmp_path / "memory_render")
    assert (tmp_path / "csv_render/paper/lowsalt4life_table_augmented_direct.tex").read_bytes() == (
        tmp_path / "memory_render/paper/lowsalt4life_table_augmented_direct.tex").read_bytes()


def test_derived_csv_labels_are_recomputed_without_exporting_arbitrary_text(tmp_path):
    results = aggregate_results(("engagement",))
    results["engagement"]["estimates"]["estimator_label"] = "PRIVATE_LABEL_MUST_NOT_BE_EXPORTED"
    files = write_recursive_outputs(results, tmp_path)
    for name in files:
        assert "PRIVATE_LABEL_MUST_NOT_BE_EXPORTED" not in (tmp_path / name).read_text()
    estimates = pd.read_csv(tmp_path / "paper/all_estimates.csv")
    assert estimates.loc[estimates["estimator"].eq("plain"), "estimator_label"].eq(
        "Recursive complete-utility augmentation").all()


def test_renderer_preserves_existing_generated_outputs(tmp_path):
    results = aggregate_results(("engagement",))
    write_recursive_outputs(results, tmp_path)
    original = (tmp_path / "paper/table_cells.csv").read_bytes()
    with pytest.raises(ValueError, match="new or empty"):
        write_recursive_outputs(results, tmp_path)
    assert (tmp_path / "paper/table_cells.csv").read_bytes() == original
