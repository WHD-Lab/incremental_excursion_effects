"""Fixed arrays, fixed tables and mocks only: NEVER a Monte Carlo smoke test."""
from itertools import product
import json
from pathlib import Path

import numpy as np
import pytest

from simulation_study import benchmark_efficiency_ladder as benchmark
from simulation_study.efficiency_ladder_design import LadderConfig
from simulation_study.efficiency_ladder_reporting import (
    METHODS, contribution_diagnostics, summarize_computation, summarize_records,
)


def _forbidden(*args, **kwargs):
    raise AssertionError("dry-run invoked RNG, simulation, fitting, or filesystem writing")


@pytest.mark.parametrize("arguments", [[], ["--dry-run", "--out", "unused-output"]])
def test_dry_run_is_only_a_plan(monkeypatch, capsys, arguments):
    for name in ("execute_plan", "generate_dataset", "dataset_from_innovations", "run_replicate",
                 "_rng", "make_folds", "crossfit_two_pass", "fit_derivative_pass", "_write_json",
                 "claim_output_directory", "exact_ladder_diagnostics"):
        monkeypatch.setattr(benchmark, name, _forbidden)
    monkeypatch.setattr(np.random, "default_rng", _forbidden)
    monkeypatch.setattr(np.random, "SeedSequence", _forbidden)
    monkeypatch.setattr(Path, "mkdir", _forbidden)
    monkeypatch.setattr(Path, "open", _forbidden)
    monkeypatch.setattr(Path, "write_text", _forbidden)
    assert benchmark.main(arguments) == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["status"] == "prepared_only_not_executed"
    assert plan["replicates_per_cell"] == 1000
    assert plan["planned_replicate_jobs"] == 6000
    assert len(plan["cells"]) == 6
    assert {(row["scenario"], row["n"]) for row in plan["cells"]} == {
        (scenario, n) for scenario in benchmark.SCENARIO_CODES for n in (100, 300)}
    assert all(row["config"]["rho"] == .98 for row in plan["cells"])


def test_invalid_plan_settings_do_not_execute(monkeypatch):
    monkeypatch.setattr(benchmark, "execute_plan", _forbidden)
    with pytest.raises(ValueError, match="replicates"):
        benchmark.build_plan(replicates=1)
    with pytest.raises(ValueError, match="seed"):
        benchmark.build_plan(seed=-1)


def test_oracle_diagnostics_use_actual_planned_configs(monkeypatch):
    plan = benchmark.build_plan()
    for cell in plan["cells"]:
        cell["config"]["b"] = .123
    monkeypatch.setattr(benchmark, "exact_ladder_diagnostics", lambda cfg: {"b": cfg.b})
    assert all(value["b"] == .123 for value in benchmark.exact_diagnostics_for_plan(plan).values())
    plan["cells"][0]["config"]["b"] = .456
    with pytest.raises(ValueError, match="same DGP"):
        benchmark.exact_diagnostics_for_plan(plan)


def test_fixed_innovations_are_indexed_before_actions_and_hide_terminal_state():
    cfg = LadderConfig(horizon=3, start=2, rho=.7, b=.2, kappa=-.1,
                       p=.75, initial_state_sd=2, state_noise_sd=.1,
                       measurement_noise_sd=.4)
    initial = np.array([.2, -.3])
    transition = np.array([[.1, .2, .3], [-.1, -.2, -.3]])
    terminal = np.array([.5, -.4])
    uniforms = np.array([[.2, .8, .6], [.9, .2, .8]])
    result = benchmark.dataset_from_innovations(
        cfg, initial_standard=initial, state_standard=transition,
        measurement_standard=terminal, action_uniforms=uniforms)
    assert set(result) == {"states", "actions", "utility"}
    assert result["states"].shape == (2, 3)
    np.testing.assert_array_equal(result["actions"], [[1, 0, 1], [0, 1, 0]])
    np.testing.assert_allclose(result["states"][:, 0], [.4, -.6])
    # Independently evaluated numbers verify predecision rather than post-action indexing.
    np.testing.assert_allclose(result["states"][:, 1], [.33, -.625])
    np.testing.assert_allclose(result["states"][:, 2], [.12575, -.391875])
    np.testing.assert_allclose(result["utility"], [.36488125, -.643703125])
    changed = benchmark.dataset_from_innovations(
        cfg, initial_standard=initial, state_standard=transition,
        measurement_standard=terminal + 100, action_uniforms=uniforms)
    np.testing.assert_array_equal(result["states"], changed["states"])
    np.testing.assert_allclose(changed["utility"] - result["utility"], 40)


def test_invalid_fixed_innovations_rejected_without_sampling():
    cfg = LadderConfig(horizon=2, start=1)
    with pytest.raises(ValueError, match="uniforms"):
        benchmark.dataset_from_innovations(cfg, initial_standard=[0], state_standard=[[0, 0]],
                                           measurement_standard=[0], action_uniforms=[[.2, 1.]])


def fixed_records():
    errors = np.array([-3., -2., -1., 1., 2., 3.])
    rows = []
    for replicate, error in enumerate(errors):
        for method, scale in (("tail", 1.), ("prefix", .5)):
            rows.append({"scenario": "fixture", "n": 100, "replicate": replicate,
                         "estimator": method, "status": "ok", "truth": 2.,
                         "estimate": 2 + scale * error, "se": .8})
    return rows


def test_fixed_reporting_preserves_pairing_known_scale_and_bias_mcse():
    summary, paired = summarize_records(fixed_records(), expected_replicates=6,
                                       methods=("tail", "prefix"), pairs=(("prefix", "tail"),))
    plain = next(row for row in summary if row["estimator"] == "tail")
    assert plain["bias"] == 0
    assert plain["empirical_sd"] == pytest.approx(np.sqrt(28 / 5))
    assert plain["bias_mcse"] == pytest.approx(np.sqrt(28 / 5 / 6))
    assert plain["coverage"] == pytest.approx(2 / 6)
    assert plain["coverage_mcse"] == pytest.approx(np.sqrt((2 / 6) * (4 / 6) / 6))
    assert plain["mean_se_over_sd"] == pytest.approx(.8 / np.sqrt(28 / 5))
    row, = paired
    for measure in ("variance", "mse"):
        assert row[measure + "_ratio"] == .25
        assert row[measure + "_ratio_ci_lower"] == pytest.approx(.25)
        assert row[measure + "_ratio_ci_upper"] == pytest.approx(.25)
        assert row[measure + "_log_ratio_mcse"] == pytest.approx(0)
    assert row["paired_successful_replicates"] == 6


def test_saved_oracle_bound_normalizes_fitted_variance_and_mse():
    summary, _ = summarize_records(
        fixed_records(), expected_replicates=6, methods=("tail", "prefix"),
        oracle_design={"fixture": {"theta": 2., "efficient_variance": 4.}})
    plain = next(row for row in summary if row["estimator"] == "tail")
    assert plain["empirical_variance_ratio_to_bound"] == pytest.approx(100 * 28 / 5 / 4)
    assert plain["mse_ratio_to_bound"] == pytest.approx(100 * 28 / 6 / 4)


def test_pairing_matters_to_mc_interval_even_with_same_marginal_variances():
    rows = fixed_records()
    _, original = summarize_records(rows, expected_replicates=6, methods=("tail", "prefix"),
                                    pairs=(("prefix", "tail"),))
    replacement = [3., -3., 2., -2., 1., -1.]
    for row in rows:
        if row["estimator"] == "prefix":
            row["estimate"] = 2 + .5 * replacement[row["replicate"]]
    _, shuffled = summarize_records(rows, expected_replicates=6, methods=("tail", "prefix"),
                                    pairs=(("prefix", "tail"),))
    assert original[0]["variance_ratio"] == pytest.approx(shuffled[0]["variance_ratio"])
    assert shuffled[0]["variance_log_ratio_mcse"] > .1


@pytest.mark.parametrize("problem", ["failed", "missing", "nonfinite"])
def test_no_complete_case_selection_after_failure(problem):
    rows = fixed_records()
    if problem == "failed":
        rows[-1] = {k: v for k, v in rows[-1].items() if k not in ("estimate", "se")}
        rows[-1]["status"] = "failed"
    elif problem == "missing":
        rows.pop()
    else:
        rows[-1]["estimate"] = float("nan")
    summary, paired = summarize_records(rows, expected_replicates=6,
                                       methods=("tail", "prefix"), pairs=(("prefix", "tail"),))
    assert all(row["status"] == "incomplete_no_performance_summary" for row in summary)
    assert all("bias" not in row for row in summary)
    assert paired[0]["status"] == "incomplete_no_comparison"
    assert "variance_ratio" not in paired[0]
    assert paired[0]["paired_successful_replicates"] == 5


def test_duplicate_replicate_breaks_pairing_and_is_rejected():
    rows = fixed_records()
    with pytest.raises(ValueError, match="duplicate"):
        summarize_records(rows + [rows[0]], expected_replicates=6, methods=("tail", "prefix"))


def test_constant_estimates_do_not_produce_spurious_ratio_intervals():
    rows = fixed_records()
    for row in rows:
        row["estimate"] = 2.
    _, paired = summarize_records(rows, expected_replicates=6, methods=("tail", "prefix"),
                                  pairs=(("prefix", "tail"),))
    assert paired[0]["variance_ratio"] is None
    assert paired[0]["mse_ratio"] is None


def test_diagnostics_expose_heavy_contribution_tails_and_failures():
    score = np.array([0., 0., 0., 0., 100.])
    diagnostics = contribution_diagnostics(score)
    assert diagnostics["contribution_top_one_percent_variance_share"] == pytest.approx(.8)
    assert diagnostics["contribution_standardized_abs_max"] == 2.
    result, = summarize_computation([
        {"scenario": "fixture", "n": 100, "status": "ok", "q_fit_seconds": 2.,
         "derivative_fit_seconds": 3., "q_rank_deficient_times": 1},
        {"scenario": "fixture", "n": 100, "status": "failed", "q_fit_seconds": 900.},
    ])
    assert result["failed_replicates"] == 1
    assert result["mean_q_fit_seconds"] == 2.


@pytest.fixture
def fixed_comparison_data():
    actions = np.tile(np.array(list(product((0, 1), repeat=3)), dtype=float), (3, 1))
    base = np.linspace(-1.2, 1.3, len(actions))
    states = np.column_stack((base, .8 * base + .3 * actions[:, 0],
                              .6 * base + .2 * actions[:, 0] - .1 * actions[:, 1]))
    utility = (1. + base + .5 * actions[:, 0] - .3 * base * actions[:, 2]
               + .2 * actions[:, 2] + .1 * (np.arange(len(base)) % 5))
    folds = np.arange(len(actions)) % 3
    inner = {label: np.arange(int((folds != label).sum())) % 2 for label in np.unique(folds)}
    cfg = LadderConfig(horizon=3, start=2, p=.8)
    return states, actions, utility, folds, inner, cfg


def test_fixed_array_integration_reuses_q_and_keeps_outer_validation_out_of_calibration(
        monkeypatch, fixed_comparison_data):
    states, actions, utility, folds, inner, cfg = fixed_comparison_data
    monkeypatch.setattr(np.random, "default_rng", _forbidden)
    original_refit = benchmark.fit_derivative_pass
    refits = []

    def checked_refit(*args, **kwargs):
        fitted = args[2]
        result = original_refit(*args, **kwargs)
        assert result.q_coefficients is fitted.q_coefficients
        refits.append(result)
        return result

    monkeypatch.setattr(benchmark, "fit_derivative_pass", checked_refit)
    result = benchmark.evaluate_shared_comparisons(states, actions, utility, folds,
                                                  cfg=cfg, inner_fold_ids=inner)
    changed = utility.copy()
    changed[folds == 0] += 1000
    alternative = benchmark.evaluate_shared_comparisons(states, actions, changed, folds,
                                                       cfg=cfg, inner_fold_ids=inner)
    assert len(refits) == 6  # once per outer split per fixed evaluation
    assert set(result["contributions"]) == set(METHODS)
    diagnostic = lambda data: next(row for row in data["fold_diagnostics"]
                                   if row["stage"] == "calibration_coefficient" and row["outer_fold"] == 0)
    for field in ("lambda", "raw_lambda", "calibration_variance", "calibration_covariance"):
        assert diagnostic(result)[field] == diagnostic(alternative)[field]
    # All fitted controls for validation fold 0 must be unchanged when only its U changes.
    for method in METHODS:
        control = result["contributions"]["direct"] - result["contributions"][method]
        alt_control = alternative["contributions"]["direct"] - alternative["contributions"][method]
        np.testing.assert_allclose(control[folds == 0], alt_control[folds == 0], atol=2e-12)
    outer = [row for row in result["fold_diagnostics"] if row["stage"] == "outer_full"]
    assert result["timings"]["q_fit_seconds"] == sum(row["q_fit_seconds"] for row in outer)
    assert "restricted_f_fit_seconds" in result["timings"]


def test_new_nonempty_output_directory_is_refused_without_overwrite(tmp_path):
    existing = tmp_path / "existing"
    existing.mkdir()
    result = existing / "summary.csv"
    result.write_text("saved results\n", encoding="utf-8")
    with pytest.raises(ValueError, match="never overwritten"):
        benchmark.claim_output_directory(existing)
    assert result.read_text(encoding="utf-8") == "saved results\n"
    fresh = benchmark.claim_output_directory(tmp_path / "fresh")
    assert (fresh / ".efficiency_ladder_run_claim").is_file()
    with pytest.raises(ValueError, match="new or empty"):
        benchmark.claim_output_directory(fresh)


def test_checkpoint_reporting_keeps_failure_and_missing_cells_explicit(tmp_path):
    rows = fixed_records()
    # Reporting only, on supplied tables; no generator/fit/RNG/--run path.
    for row in rows:
        row["estimator"] = "tail" if row["estimator"] == "tail" else "prefix"
    rows[-1]["status"] = "failed"
    rows[-1]["error"] = "fixture failure"
    with (tmp_path / "checkpoint.jsonl").open("w", encoding="utf-8") as stream:
        stream.write(json.dumps({"replicates": rows, "fold_diagnostics": [],
                                 "computation": {"scenario": "fixture", "n": 100,
                                                 "status": "failed", "error": "fixture failure"}}) + "\n")
    benchmark._finish_reports(tmp_path, replicates=6)
    assert "fixture failure" in (tmp_path / "replicates.csv").read_text(encoding="utf-8")
    assert "incomplete_no_comparison" in (tmp_path / "paired_comparisons.csv").read_text(encoding="utf-8")
    assert "missing_replicates" in (tmp_path / "summary.csv").read_text(encoding="utf-8")
