"""Deterministic checks only: no sampled trajectories or Monte Carlo studies."""
from dataclasses import replace
import hashlib
from itertools import product
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from simulation_study.efficiency_ladder_design import (
    METHODS, LadderConfig, exact_ladder_diagnostics, oracle_components,
    proposed_primary_configs,
)
from simulation_study.export_efficiency_design import main as export_design


def enumerate_gaussian_mixtures(cfg):
    """Independent oracle: enumerate actions and integrate Gaussian noises.

    Conditional on an action sequence every score is affine in independent
    standard Gaussians. Its first two moments are therefore exact dot products.
    """
    means = {key: 0.0 for key in METHODS}
    seconds = {key: 0.0 for key in METHODS}
    for actions in product((0, 1), repeat=cfg.horizon):
        probability = np.prod([cfg.p if a else 1 - cfg.p for a in actions])
        width = cfg.horizon + 3  # constant, initial state, T innovations, endpoint noise
        state = np.zeros(width)
        state[1] = cfg.initial_state_sd
        prior_score = 0.0
        corrections = {name: np.zeros(width) for name in METHODS}
        for k, action in enumerate(actions, 1):
            e = action - cfg.p
            d = cfg.rho ** (cfg.horizon - k)
            delta = d * cfg.kappa * state
            delta = delta.copy()
            delta[0] += d * cfg.b
            value = d * cfg.rho * state * (k >= cfg.start)
            imbalance = (1 - 2 * cfg.p) * delta * (k >= cfg.start)
            prefix = prior_score * delta
            # Derive F by summing each later tilted contribution, rather than
            # calling the production closed-form oracle function.
            multiplier = sum(cfg.p * (1 - cfg.p) * cfg.kappa
                             * cfg.rho ** (cfg.horizon - j)
                             * cfg.rho ** (j - k - 1)
                             for j in range(max(cfg.start, k + 1), cfg.horizon + 1))
            future = multiplier * cfg.kappa * state
            future = future.copy()
            future[0] += multiplier * cfg.b
            corrections["value_baseline"] += value * e
            corrections["tail"] += (value + imbalance) * e
            corrections["prefix"] += (value + imbalance + prefix) * e
            corrections["full"] += (value + imbalance + prefix + future) * e
            state = (cfg.rho + cfg.kappa * e) * state
            state[0] += cfg.b * e
            state[k + 1] += cfg.state_noise_sd
            prior_score += e * (k >= cfg.start)
        state[-1] += cfg.measurement_noise_sd
        direct = prior_score * state
        for name in METHODS:
            score = direct - corrections[name]
            means[name] += probability * score[0]
            seconds[name] += probability * np.dot(score, score)
    return means, {name: seconds[name] - means[name]**2 for name in METHODS}


@pytest.mark.parametrize("p,kappa,start,rho", [
    (.8, -.3, 3, .99), (.5, -.3, 2, .98), (.8, .3, 1, .95),
    (.8, 0.0, 4, .99), (.2, .1, 2, 0.0),
])
def test_exact_moments_match_exhaustive_gaussian_integration(p, kappa, start, rho):
    cfg = LadderConfig(horizon=4, start=start, p=p, kappa=kappa, rho=rho)
    actual = exact_ladder_diagnostics(cfg)
    means, variances = enumerate_gaussian_mixtures(cfg)
    for name in METHODS:
        np.testing.assert_allclose(means[name], actual["theta"], atol=1e-13)
        np.testing.assert_allclose(variances[name], actual["variances"][name],
                                   rtol=1e-12, atol=1e-13)
    np.testing.assert_allclose(actual["theta_moment_check"], actual["theta"], atol=1e-13)


def test_three_regimes_have_the_intended_oracle_distinction():
    result = {name: exact_ladder_diagnostics(cfg)
              for name, cfg in proposed_primary_configs().items()}
    assert result["small_gap"]["variance_ratios_to_bound"]["tail"] < 1.02
    assert result["prefix_sufficient"]["variance_ratios_to_bound"]["tail"] > 1.25
    assert result["prefix_sufficient"]["gaps"]["prefix"] == 0.0
    assert result["future_correction"]["variance_ratios_to_bound"]["prefix"] > 1.1
    assert result["future_correction"]["gaps"]["full"] == 0.0


def test_nonorthogonal_terms_reproduce_each_gap():
    result = exact_ladder_diagnostics(LadderConfig())
    gram = np.asarray(result["term_gram"])
    gaps = result["gaps"]
    np.testing.assert_allclose(gaps["value_baseline"], gram.sum())
    np.testing.assert_allclose(gaps["tail"], gram[1:, 1:].sum())
    np.testing.assert_allclose(gaps["prefix"], gram[2, 2])
    assert 0 < result["pre_start_future_gap"] < gaps["prefix"]


def test_balance_switches_off_imbalance_but_does_not_imply_stability():
    result = exact_ladder_diagnostics(LadderConfig(p=.5, rho=.99))
    assert result["variances"]["value_baseline"] == result["variances"]["tail"]
    assert result["second_moment_multiplier"] > 1
    assert result["fourth_moment_multiplier"] > 1
    assert np.isfinite(result["terminal_state_fourth_moment"])


def test_partial_correction_can_increase_variance():
    result = exact_ladder_diagnostics(LadderConfig(kappa=.3))
    assert result["variances"]["tail"] > result["variances"]["value_baseline"]
    assert result["variances"]["full"] < result["variances"]["tail"]


def test_prefix_calibration_cannot_absorb_all_future_variation():
    result = exact_ladder_diagnostics(LadderConfig())
    calibration = result["prefix_calibration"]
    assert 0 < calibration["unconstrained_gap"] < result["gaps"]["prefix"]
    assert calibration["clipped_gap"] >= calibration["unconstrained_gap"]
    additive = exact_ladder_diagnostics(LadderConfig(kappa=0))
    assert additive["prefix_calibration"]["raw_lambda"] == 1
    assert additive["prefix_calibration"]["unconstrained_gap"] == 0


def test_terminal_future_and_no_pre_start_future_when_start_one():
    cfg = LadderConfig(rho=0)
    assert np.all(oracle_components(np.array([-1, 0, 2]), cfg.horizon, cfg)["future"] == 0)
    assert exact_ladder_diagnostics(replace(cfg, start=1))["pre_start_future_gap"] == 0


@pytest.mark.parametrize("kwargs", [
    {"horizon": 0}, {"start": 0}, {"start": 41}, {"p": 0},
    {"measurement_noise_sd": -1}, {"rho": np.inf},
])
def test_invalid_parameters_rejected(kwargs):
    with pytest.raises(ValueError):
        LadderConfig(**kwargs)


def test_export_replays_both_tables_and_preserves_completed_run(tmp_path):
    out = tmp_path / "exact"
    export_design(["--out", str(out)])
    reference = Path(__file__).resolve().parents[1] / "results/simulations/efficiency_design"
    record = json.loads((out / "design_record.json").read_text(encoding="utf-8"))
    recorded = json.loads((reference / "design_record.json").read_text(encoding="utf-8"))
    assert record["exact_configurations_computed"] == recorded["exact_configurations_computed"] == 18
    assert record["results"].keys() == recorded["results"].keys()
    for name, result in record["results"].items():
        expected = recorded["results"][name]
        assert result["config"] == expected["config"]
        assert result["variances"] == pytest.approx(expected["variances"], rel=1e-10)
    for name in ("oracle_design.csv", "rho_design_comparison.csv"):
        pd.testing.assert_frame_equal(pd.read_csv(out / name), pd.read_csv(reference / name),
                                      check_exact=False, rtol=1e-10, atol=1e-10)
        assert record["output_hashes"][name] == hashlib.sha256((out / name).read_bytes()).hexdigest()

    before = {path.name: path.read_bytes() for path in out.iterdir()}
    with pytest.raises(SystemExit) as rejected:
        export_design(["--out", str(out)])
    assert rejected.value.code == 2
    assert before == {path.name: path.read_bytes() for path in out.iterdir()}
