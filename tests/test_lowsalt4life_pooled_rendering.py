"""Aggregate-only pooled paper inputs, with no study-data or model fitting."""

from copy import deepcopy

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life.render_pooled import (
    FITTING_METHOD, METHOD_LABELS, render_pooled_csvs, write_pooled_outputs,
)
from application_lowsalt4life.render_recursive import DIRECTIONS, METHODS, OUTCOME_CODES, PHASES


def aggregate_results(outcomes=("engagement", "sbp")):
    results = {}
    for outcome in outcomes:
        records, curves = [], []
        unit = 1 if outcome == "engagement" else 100
        for pi, phase in enumerate(PHASES):
            for direction in DIRECTIONS:
                for mi, method in enumerate(METHODS):
                    ratio = {"direct": 2., "plain": 1., "unit_prefix": .6,
                             "past_score_post_f": .8}[method]
                    estimate, se = unit * (.02 + .01 * pi + .001 * (mi - 1)), unit * (.02 - .0002) / 1.96 * ratio
                    if direction == "current_policy":
                        estimate, se = 0., 0.
                    row = {
                        "family": "full_utility", "outcome": OUTCOME_CODES[outcome],
                        "phase": phase, "direction": direction, "estimator": method,
                        "estimate": estimate, "se": se, "ci_low": estimate - 1.96 * se,
                        "ci_high": estimate + 1.96 * se, "n_participants": 8,
                        "n_participants_with_starts": 4, "n_starts": 6,
                        "status": "ok" if se > 0 else "degenerate_zero_variance",
                        "se_ratio_vs_plain": ratio if se > 0 else np.nan,
                        "variance_ratio_vs_plain": ratio**2 if se > 0 else np.nan,
                        "estimator_label": "Recursive or arbitrary input label is not trusted",
                    }
                    records.append(row)
                    for prior in ("0", "1", "missing"):
                        curves.append({**row, "prior_engagement": prior,
                                       "n_participants_with_starts": 2, "n_starts": 2})
        results[outcome] = {
            "estimates": pd.DataFrame(records), "curve_estimates": pd.DataFrame(curves),
            "metadata": {"fitting_method": FITTING_METHOD},
            "participant_totals": {"pid": "PRIVATE_IDENTIFIER_DO_NOT_EXPORT"},
        }
    return results


def test_pooled_primary_remains_base_even_when_c_has_lower_se(tmp_path):
    results = aggregate_results()
    files = write_pooled_outputs(results, tmp_path)
    assert len(files) == 21 and all(name.startswith("paper/") for name in files)
    cells = pd.read_csv(tmp_path / "paper/table_cells.csv")
    assert len(cells) == 54
    assert set(cells.loc[cells["table"].eq("main"), "estimator"]) == {"plain", "direct"}
    assert set(cells.loc[cells["table"].eq("efficiency"), "estimator"]) == {"plain", "unit_prefix", "past_score_post_f"}
    assert cells.loc[cells["estimator"].eq("unit_prefix"), "se_ratio_vs_plain"].eq(.6).all()
    assert "0.0002" in (tmp_path / "paper/lowsalt4life_table_augmented_direct.tex").read_text()
    for name in files:
        content = (tmp_path / name).read_text()
        assert "Recursive" not in content and "PRIVATE_IDENTIFIER_DO_NOT_EXPORT" not in content
    notes = (tmp_path / "paper/TABLE_NOTES.txt").read_text()
    assert "(baseline SBP - final SBP)/10" in notes
    assert "No models are refitted" in notes and "calendar-day" in notes
    assert "not an efficiency bound" in notes


def test_broader_pooled_diagnostics_are_preserved_by_cli_not_mislabeled_in_tables(tmp_path):
    results = aggregate_results(("engagement",))
    source = results["engagement"]["estimates"]
    extra = source.loc[source["estimator"].eq("plain")].copy()
    extra["family"] = "legacy_tail"
    extra["status"] = "assumption_dependent_diagnostic"
    calibrated = source.loc[source["estimator"].eq("plain")].copy()
    calibrated["estimator"] = "calibrated_prefix"
    results["engagement"]["estimates"] = pd.concat([source, extra, calibrated], ignore_index=True)
    write_pooled_outputs(results, tmp_path)
    rendered = pd.read_csv(tmp_path / "paper/all_estimates.csv")
    assert len(rendered) == 48 and rendered["family"].eq("full_utility").all()
    assert set(rendered["estimator"]) == set(METHODS)


@pytest.mark.parametrize("fitter", ("matched_recursive_complete_utility", "pooled_working", None))
def test_recursive_or_unknown_provenance_is_never_relabelled_pooled(tmp_path, fitter):
    results = aggregate_results(("engagement",))
    results["engagement"]["metadata"]["fitting_method"] = fitter
    with pytest.raises(ValueError, match="pooled complete-utility provenance"):
        write_pooled_outputs(results, tmp_path)
    assert not (tmp_path / "paper").exists()


def test_figure_uses_same_source_values_conditional_denominators_and_active_counts(tmp_path):
    results = aggregate_results(("engagement",))
    write_pooled_outputs(results, tmp_path)
    data = pd.read_csv(tmp_path / "paper/lowsalt4life_prior_engagement_curve_opened.dat", sep=r"\s+")
    source = results["engagement"]["curve_estimates"]
    source = source.loc[source["prior_engagement"].eq("1") & source["direction"].eq("dosage")
                        & source["estimator"].eq("plain")]
    np.testing.assert_allclose(data["estimate"], source["estimate"])
    np.testing.assert_allclose(data["ci_low_delta"], source["estimate"] - source["ci_low"])
    np.testing.assert_allclose(data["ci_high_delta"], source["ci_high"] - source["estimate"])
    np.testing.assert_array_equal(data["n_participants"], source["n_participants_with_starts"])
    np.testing.assert_array_equal(data["n_decision_points"], source["n_starts"])
    assert source["n_participants"].eq(8).all()
    pgf = (tmp_path / "paper/lowsalt4life_prior_engagement_curve_pgfplots.tex").read_text()
    assert "pooled augmented" in pgf and "black!35, only marks" in pgf
    assert str(tmp_path) not in pgf


def test_curves_from_different_fits_are_detected_by_their_weighted_means(tmp_path):
    results = aggregate_results(("engagement",))
    frame = results["engagement"]["curve_estimates"]
    # Shift all interval fields together: this remains a valid individual
    # estimate but no longer partitions the marginal estimate from the same fits.
    frame.loc[0, ["estimate", "ci_low", "ci_high"]] += .1
    with pytest.raises(ValueError, match="same-fit marginal"):
        write_pooled_outputs(results, tmp_path)


@pytest.mark.parametrize("problem", ("duplicate", "ratio", "cohort", "nonfinite", "private_column", "missing_curve"))
def test_invalid_aggregate_cells_do_not_produce_paper_inputs(tmp_path, problem):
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
        results["engagement"]["curve_estimates"] = results["engagement"]["curve_estimates"].iloc[1:]
    with pytest.raises(ValueError):
        write_pooled_outputs(results, tmp_path)
    assert not (tmp_path / "paper").exists()


def test_csv_roundtrip_is_byte_identical_for_all_generated_inputs(tmp_path):
    results = aggregate_results()
    sources = {}
    for outcome, result in results.items():
        source = tmp_path / "source" / outcome
        source.mkdir(parents=True)
        result["estimates"].drop(columns="outcome").to_csv(source / "estimates.csv", index=False)
        result["curve_estimates"].drop(columns="outcome").to_csv(source / "curves.csv", index=False)
        sources[outcome] = {"estimates": source / "estimates.csv", "curve_estimates": source / "curves.csv",
                            "metadata": result["metadata"]}
    files = write_pooled_outputs(results, tmp_path / "memory")
    assert files == render_pooled_csvs(sources, tmp_path / "csv")
    assert all((tmp_path / "memory" / name).read_bytes() == (tmp_path / "csv" / name).read_bytes() for name in files)


def test_synthetic_cells_have_no_fabricated_intervals_and_existing_outputs_are_preserved(tmp_path):
    results = aggregate_results(("engagement",))
    for key in ("estimates", "curve_estimates"):
        frame = results["engagement"][key].copy()
        frame["status"] = "synthetic_smoke_only"
        frame.loc[:, ["se", "ci_low", "ci_high", "se_ratio_vs_plain", "variance_ratio_vs_plain"]] = np.nan
        results["engagement"][key] = frame
    write_pooled_outputs(results, tmp_path)
    assert "synthetic" in (tmp_path / "paper/lowsalt4life_table_augmented_direct.tex").read_text()
    for path in (tmp_path / "paper").glob("*.dat"):
        assert len(path.read_text().splitlines()) == 1
    original = (tmp_path / "paper/table_cells.csv").read_bytes()
    with pytest.raises(ValueError, match="new or empty"):
        write_pooled_outputs(results, tmp_path)
    assert (tmp_path / "paper/table_cells.csv").read_bytes() == original
