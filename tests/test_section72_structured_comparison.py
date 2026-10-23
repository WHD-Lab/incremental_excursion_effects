"""Matched Section 7.2 continuation and structured-control regressions."""

from dataclasses import replace
from itertools import product
import csv
import hashlib
import json

import numpy as np
import pytest

import simulation_study.section72_structured_comparison as structured
import simulation_study.section72_73_common as common
from simulation_study.prefix_control import prefix_control_contribution
from simulation_study.section72_73_common import (
    baseline_config,
    estimator_aug_tail_crossfit,
    make_fold_ids,
    simulate_dataset,
    utility_weights,
)


@pytest.fixture
def example():
    cfg = replace(baseline_config(), horizon=5)
    rng = np.random.default_rng(173)
    data = simulate_dataset(48, cfg, rng)
    folds = make_fold_ids(48, 3, rng)
    return data, utility_weights(cfg), cfg, folds


def test_one_shared_recursion_preserves_historical_tail_exactly(example, monkeypatch):
    data, weights, cfg, folds = example
    calls = []
    original = structured._tail_predictions_for_split

    def counted(*args):
        calls.append((args[-2].copy(), args[-1].copy()))
        return original(*args)

    monkeypatch.setattr(structured, "_tail_predictions_for_split", counted)
    result = structured.crossfit_structured_tail(data, weights, cfg, folds)
    _, historical = estimator_aug_tail_crossfit(data, weights, cfg, folds)
    assert len(calls) == len(np.unique(folds))
    for train, valid in calls:
        assert not np.any(train & valid)
        np.testing.assert_array_equal(train, ~valid)
    np.testing.assert_array_equal(
        result["contributions"]["aug_tail_crossfit"], historical
    )


def test_reported_methods_subtract_same_raw_controls(example):
    data, weights, cfg, folds = example
    result = structured.crossfit_structured_tail(data, weights, cfg, folds)
    qobs, q0, q1 = result["predictions"]
    assert qobs.shape == q0.shape == q1.shape == data["actions"].shape
    c = prefix_control_contribution(data["actions"], data["probs"], q0, q1)
    f = np.sum(result["future"] * (data["actions"] - data["probs"]), axis=1)
    values = result["contributions"]
    np.testing.assert_array_equal(
        values["tail_prefix_crossfit"], values["aug_tail_crossfit"] - c
    )
    np.testing.assert_array_equal(
        values["tail_prefix_f_crossfit"], values["tail_prefix_crossfit"] - f
    )
    # Raw controls preserve their training-derived level on held-out people.
    assert abs(c.mean()) > 1e-8
    assert abs(f.mean()) > 1e-8
    np.testing.assert_array_equal(result["future"][:, -1], 0)


def test_derivative_recursion_uses_strictly_future_response():
    cfg = replace(baseline_config(), horizon=2)
    actions = np.array(list(product([0, 1], repeat=2)))
    states = np.zeros((4, 2, 3), dtype=int)
    states[:, 1, 0] = actions[:, 0]
    train = {
        "states": states,
        "actions": actions,
        "probs": np.full((4, 2), 0.5),
        "outcomes": np.zeros((4, 2), dtype=int),
    }
    q0 = np.zeros((4, 2))
    q1 = np.column_stack([np.full(4, 500.0), 4 + 8 * states[:, 1, 0]])
    qobs = np.where(actions == 1, q1, q0)
    coefficients, _ = structured.fit_derivative_continuation(
        train, (qobs, q0, q1), cfg
    )
    future = structured.evaluate_derivative_continuation(states, coefficients, cfg)
    np.testing.assert_array_equal(coefficients[-1], 0)
    np.testing.assert_allclose(future[:, 0], 2.0, atol=1e-14, rtol=0)
    np.testing.assert_array_equal(future[:, 1], 0)
    # The current Q contrast contributes to D_current, never to F_current.
    q1[:, 0] = -700
    changed, _ = structured.fit_derivative_continuation(
        train, (np.where(actions == 1, q1, q0), q0, q1), cfg
    )
    np.testing.assert_array_equal(coefficients, changed)


def test_derivative_evaluation_returns_action_contrast():
    cfg = replace(baseline_config(), horizon=2)
    states = np.array([[[0, 1, 2], [1, 0, 1]], [[1, 1, 0], [0, 0, 0]]])
    coefficients = np.zeros((2, 9))
    coefficients[:, :4] = [100, 200, 300, 400]
    coefficients[:, 4:8] = [1, 2, 3, 4]
    coefficients[:, 8] = 500
    contrast = structured.evaluate_derivative_continuation(states, coefficients, cfg)
    expected = 1 + 2 * states[:, :, 0] + 3 * states[:, :, 1] + 4 * states[:, :, 2]
    np.testing.assert_allclose(contrast, expected, rtol=0, atol=1e-12)


def test_held_out_outcomes_cannot_change_their_own_q_or_f(example):
    data, weights, cfg, folds = example
    original = structured.crossfit_structured_tail(data, weights, cfg, folds)
    valid = folds == np.unique(folds)[0]
    changed_data = {key: value.copy() for key, value in data.items()}
    changed_data["outcomes"][valid] = 1 - changed_data["outcomes"][valid]
    changed = structured.crossfit_structured_tail(changed_data, weights, cfg, folds)
    for before, after in zip(original["predictions"], changed["predictions"]):
        np.testing.assert_array_equal(before[valid], after[valid])
    np.testing.assert_array_equal(original["future"][valid], changed["future"][valid])
    assert not np.array_equal(
        original["contributions"]["aug_tail_crossfit"][valid],
        changed["contributions"]["aug_tail_crossfit"][valid],
    )


def test_held_out_current_actions_do_not_select_their_q_contrast_or_f(example):
    data, weights, cfg, folds = example
    before = structured.crossfit_structured_tail(data, weights, cfg, folds)
    valid = folds == np.unique(folds)[0]
    changed_data = {key: value.copy() for key, value in data.items()}
    changed_data["actions"][valid] = 1 - changed_data["actions"][valid]
    after = structured.crossfit_structured_tail(changed_data, weights, cfg, folds)
    for q in (1, 2):
        np.testing.assert_array_equal(before["predictions"][q][valid], after["predictions"][q][valid])
    np.testing.assert_array_equal(before["future"][valid], after["future"][valid])


@pytest.mark.parametrize("bad", ["fold_shape", "one_fold", "weights", "nonfinite", "action"])
def test_invalid_data_are_rejected(example, bad):
    data, weights, cfg, folds = example
    data = {key: value.copy() for key, value in data.items()}
    if bad == "fold_shape":
        folds = folds[:-1]
    elif bad == "one_fold":
        folds = np.zeros_like(folds)
    elif bad == "weights":
        weights = weights[:-1]
    elif bad == "nonfinite":
        data["outcomes"] = data["outcomes"].astype(float)
        data["outcomes"][0, 0] = np.nan
    else:
        data["actions"][0, 0] = 2
    with pytest.raises(ValueError):
        structured.crossfit_structured_tail(data, weights, cfg, folds)


@pytest.fixture
def matched_records():
    cfg = replace(baseline_config(), horizon=4)
    n, seed, folds, replicates = 36, 20260511, 3, 2
    exact, historical = common.run_mc(n, replicates, seed, cfg, n_folds=folds)
    master = np.random.default_rng(seed)
    records = []
    for replicate in range(1, replicates + 1):
        result = structured.run_replicate(
            replicate=replicate,
            replicate_seed=int(master.integers(1, 2**31 - 1)),
            n=n, cfg=cfg, folds=folds, exact=exact,
        )
        records.extend(result["records"])
        assert len(result["diagnostics"]) == folds
        assert all(row["q_shared"] for row in result["diagnostics"])
        assert all(row["terminal_f_exact_zero"] for row in result["diagnostics"])
    return records, historical, exact, n, replicates


def test_runner_retains_historical_replica_stream_and_common_methods(matched_records):
    records, historical, _, _, replicates = matched_records
    unchanged = {"direct", "aug_full_crossfit", "aug_tail_crossfit", "aug_tail_oracle"}
    previous = {
        (row["replicate"], row["estimator"]): row
        for row in historical if row["estimator"] in unchanged
    }
    assert len(records) == 6 * replicates
    assert {row["estimator"] for row in records} == set(structured.METHODS)
    for row in records:
        if row["estimator"] in unchanged:
            assert row == previous[row["replicate"], row["estimator"]]
    assert "tail_cv_crossfit" not in {row["estimator"] for row in records}


def test_summary_keeps_six_methods_and_complete_paired_replicates(matched_records):
    records, _, exact, n, replicates = matched_records
    summary, paired = structured.summarize_comparison(
        records, exact=exact, n=n, replicates=replicates
    )
    assert [row["estimator"] for row in summary] == list(structured.METHODS)
    assert len(paired) == len(structured.PAIRS)
    assert all(row["status"] == "complete" for row in summary + paired)
    assert all(row["paired_successful_replicates"] == replicates for row in paired)
    assert {(row["estimator"], row["reference"]) for row in paired} == set(structured.PAIRS)
    for row in summary:
        selected = [record for record in records if record["estimator"] == row["estimator"]]
        assert row["coverage"] == np.mean([record["covered"] for record in selected])
        assert row["mc_sd"] == np.std([record["estimate"] for record in selected], ddof=1)


@pytest.mark.parametrize("defect", ["missing", "duplicate", "nonfinite"])
def test_summary_rejects_incomplete_or_invalid_matched_run(matched_records, defect):
    records, _, exact, n, replicates = matched_records
    records = [dict(record) for record in records]
    if defect == "missing":
        records.pop()
    elif defect == "duplicate":
        records.append(records[-1].copy())
    else:
        records[-1]["estimate"] = float("nan")
    with pytest.raises(ValueError):
        structured.summarize_comparison(records, exact=exact, n=n, replicates=replicates)


def test_cli_writes_matched_table_and_verifiable_manifest(tmp_path, monkeypatch):
    cfg = replace(baseline_config(), horizon=4)
    monkeypatch.setattr(structured.common, "baseline_config", lambda: cfg)
    output = tmp_path / "new_comparison"
    arguments = ["--n", "36", "--r", "2", "--seed", "20260511", "--folds", "3",
                 "--out", str(output)]
    structured.main(arguments)
    manifest = json.loads((output / "run_manifest.json").read_text())
    assert manifest["parameters"]["horizon"] == cfg.horizon
    assert manifest["scientific_design"]["methods"] == list(structured.METHODS)
    assert "no calibration or generic ridge CV" in manifest["scientific_design"]["controls"]
    assert len(manifest["outputs"]) == 9
    for filename, expected in manifest["outputs"].items():
        assert hashlib.sha256((output / filename).read_bytes()).hexdigest() == expected
    assert json.loads((output / "run_status.json").read_text())["status"] == "complete"
    with (output / "section72_replicates.csv").open(newline="") as handle:
        records = list(csv.DictReader(handle))
    assert len(records) == 12
    assert {row["estimator"] for row in records} == set(structured.METHODS)
    table = (output / "section72_summary.tex").read_text()
    assert "Recursive tail $+C$" in table
    assert "Recursive tail $+C+F$" in table
    assert "Tail + control variates" not in table
    assert table.count(" \\\\") == 7  # one header and six estimator rows
    assert (output / "section72_caption.tex").read_text().endswith("}\n")
    # Completed scientific outputs cannot accidentally replace prior results.
    with pytest.raises(SystemExit):
        structured.main(arguments)
