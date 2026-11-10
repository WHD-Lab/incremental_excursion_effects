"""Aggregate export, inference labeling and local activation-runner checks."""

import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd
import pytest

from application_lowsalt4life import analyze_activation_policy as cli


def _args(tmp_path, *extra):
    return cli.parse_args([
        "--input", str(cli.SYNTHETIC_FIXTURE), "--out", str(tmp_path / "result"),
        "--synthetic-check", "--invalid-prob-action", "drop", *extra,
    ])


def _fake_estimate(prepared, *, arm, outcome, activation_days, **kwargs):
    adaptive = arm == cli.ARM_NAMES["adaptive"]
    directions = ("dosage", "context_reallocation", "prior_engagement")
    if adaptive:
        directions += ("current_policy",)
    dimension, n = len(directions), 20
    records = []
    for p in ((0.3, 0.8, 0.9) if adaptive else (0.8,)):
        for context in (-1.0, 1.0):
            for prior in (-1.0, 0.0, 1.0):
                records.append({"pid": "PRIVATE_PARTICIPANT_SENTINEL", "prob_sent": p,
                                "g_dosage": 1.0, "g_context_reallocation": context,
                                "g_prior_engagement": prior,
                                "g_current_policy": np.clip((p - 0.8) / 0.05, -1, 1)})
    by_activation = {}
    for day in activation_days:
        metadata = {"n_participants": n, "n_active": n - 1, "n_no_start": 1,
                    "inference_available": not adaptive, "activation_day": day,
                    "treatment": arm, "outcome": outcome,
                    "independent_participant_inference_valid": not adaptive,
                    "PRIVATE_METADATA": "PRIVATE_PARTICIPANT_SENTINEL"}
        by_activation[float(day)] = {
            "gradients": {"plain": np.linspace(0.5, 0.2, dimension), "direct": np.full(dimension, 0.3)},
            "covariances": {"plain": np.eye(dimension) * 1e-4, "direct": np.eye(dimension) * 2e-4},
            "metric": np.eye(dimension) * 5,
            "metadata": metadata,
            "operational_rows": pd.DataFrame(records),
            "participant_contributions": np.ones((n, dimension)),
        }
    return {
        "by_activation": by_activation, "direction_order": directions,
        "participant_ids": [f"PRIVATE_PARTICIPANT_SENTINEL_{i}" for i in range(n)],
        "fold_ids": [i % 5 for i in range(n)],
        "fold_models": {"PRIVATE_MODEL_SENTINEL": [1, 2]},
        "metadata": {"n_participants": n, "treatment": arm, "outcome": outcome,
                     "PRIVATE_METADATA": "PRIVATE_PARTICIPANT_SENTINEL"},
    }


def test_defaults_and_family_adjustment_cover_outcomes_and_activation_choices(tmp_path):
    args = _args(tmp_path)
    assert args.activation_days == [0, 60, 120]
    assert args.primary_kl_budget == 0.01
    assert args.seed == 20260702
    assert cli.comparison_alpha(args) == pytest.approx(0.05 / 6)
    # All budgets use the same ellipsoid, so adding budgets does not dilute alpha.
    args.kl_budgets.append(0.03)
    assert cli.comparison_alpha(args) == pytest.approx(0.05 / 6)
    args.outcome = "engagement"
    assert cli.comparison_alpha(args) == pytest.approx(0.05 / 3)


def test_reference_diagnostic_is_q_to_p_kl_not_reverse():
    p = np.array([0.2, 0.7])
    rows = pd.DataFrame({"prob_sent": p, "g_dosage": np.ones(2)})
    eta = np.array([0.6])
    result = cli.observed_shift_summary(rows, eta, ("dosage",), 3)
    q = 1 / (1 + np.exp(-(np.log(p / (1 - p)) + 0.6)))
    forward = np.sum(q * np.log(q / p) + (1 - q) * np.log((1 - q) / (1 - p))) / 3
    reverse = np.sum(p * np.log(p / q) + (1 - p) * np.log((1 - p) / (1 - q))) / 3
    assert result["empirical_reference_path_kl"] == pytest.approx(forward)
    assert not np.isclose(forward, reverse, rtol=1e-4)


def test_adaptive_is_exploratory_and_never_a_certified_update(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "estimate_activation_inputs", _fake_estimate)
    args = _args(tmp_path)
    args.synthetic_check = False  # In-memory test of real-run labeling, no private input access.
    result = cli.run_activation_analysis(pd.DataFrame(), args)
    adaptive = result["updates"].query("arm == 'adaptive'")
    assert not adaptive["recommended"].any()
    assert set(adaptive["analysis_decision"]) == {"exploratory_only"}
    assert set(adaptive["inference_scope"]) == {"exploratory_nominal"}
    assert adaptive["candidate_available"].all()
    assert adaptive["linearized_improvement"].gt(0).all()
    fixed = result["updates"].query("arm == 'fixed'")
    assert fixed.query("candidate == 'pessimistic'")["recommended"].all()
    assert not fixed.query("candidate == 'plug_in'")["recommended"].any()
    assert set(fixed["analysis_decision"]) == {"update"}
    adaptive_features = result["coefficients"].query("arm == 'adaptive'")["direction"]
    assert "current_policy" in set(adaptive_features)
    assert "current_policy" not in set(result["coefficients"].query("arm == 'fixed'")["direction"])


def test_compact_table_is_five_columns_three_rows_and_nominal_for_adaptive(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "estimate_activation_inputs", _fake_estimate)
    args = _args(tmp_path)
    result = cli.run_activation_analysis(pd.DataFrame(), args)
    table = cli.compact_phase_table(result["updates"], arm="adaptive", outcome="engagement")
    assert list(table["phase"]) == ["0--2", "2--4", "4--6"]
    assert table.shape == (3, 5)
    tex = cli.render_compact_tex(table, adaptive=True)
    assert "Nominal gain" in tex and "Nominal LCB" in tex
    assert "resizebox" not in tex
    assert tex.count(r"\\") == 4
    assert "Exploratory" in tex


def test_plugin_candidate_never_inherits_pessimistic_certificate(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "estimate_activation_inputs", _fake_estimate)
    def fake_optimizer(gamma, covariance, metric, **kwargs):
        common = {"status": "available", "eta": [0.01] * len(gamma),
                  "linearized_improvement": 0.2, "linearized_se": 0.01,
                  "local_kl": 0.005, "probability_min": 0.7, "probability_max": 0.9}
        return {"recommended": True, "status": "recommended",
                "plug_in_candidate": {**common, "lcb_linear": -0.3},
                "pessimistic_candidate": {**common, "lcb_linear": 0.1}}
    monkeypatch.setattr(cli, "optimize_policy", fake_optimizer)
    args = _args(tmp_path, "--arm", "fixed", "--outcome", "engagement")
    args.synthetic_check = False
    updates = cli.run_activation_analysis(pd.DataFrame(), args)["updates"]
    plugin = updates.query("candidate == 'plug_in'")
    assert plugin["lcb_linear"].lt(0).all()
    assert not plugin["recommended"].any()
    assert set(plugin["decision"]) == {"candidate_only"}
    assert set(plugin["analysis_decision"]) == {"update"}
    assert updates.query("candidate == 'pessimistic'")["recommended"].all()


def test_invalid_uncertainty_is_unavailable_not_retain(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "estimate_activation_inputs", _fake_estimate)
    def fake_optimizer(*args, **kwargs):
        return {"recommended": False, "status": "rank_deficient_covariance",
                "candidate_evaluation_status": "rank_deficient_covariance",
                "plug_in_candidate": {"status": "not_available", "reason": "rank_deficient_covariance"},
                "pessimistic_candidate": {"status": "not_available", "reason": "rank_deficient_covariance"}}
    monkeypatch.setattr(cli, "optimize_policy", fake_optimizer)
    args = _args(tmp_path, "--arm", "fixed", "--outcome", "engagement")
    args.synthetic_check = False
    result = cli.run_activation_analysis(pd.DataFrame(), args)
    pessimistic = result["updates"].query("candidate == 'pessimistic'")
    assert set(pessimistic["decision"]) == {"unavailable"}
    assert set(pessimistic["candidate_reason"]) == {"rank_deficient_covariance"}
    assert set(pessimistic["optimizer_evaluation_status"]) == {"rank_deficient_covariance"}
    assert "Unavailable" in cli.render_compact_tex(
        cli.compact_phase_table(result["updates"], arm="fixed", outcome="engagement"), adaptive=False)


def test_fixed_reference_is_physical_point_eight_and_adaptive_reference_is_configurable(tmp_path):
    args = _args(tmp_path, "--policy-reference-probability", "0.7")
    with pytest.raises(ValueError, match="fixed.*0.8"):
        cli.validate_paths_and_settings(args)
    args.arm = "adaptive"
    cli.validate_paths_and_settings(args)


def test_review_archive_is_allowlisted_aggregate_only_and_hashes_verify(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "estimate_activation_inputs", _fake_estimate)
    args = _args(tmp_path)
    result = cli.run_activation_analysis(pd.DataFrame(), args)
    args.out.mkdir()
    (args.out / "PRIVATE_error.log").write_text("PRIVATE_PARTICIPANT_SENTINEL")
    (args.out / "PRIVATE_input.csv").write_text("pid,PRIVATE_PARTICIPANT_SENTINEL")
    cli.write_outputs(result, args.out, args=args, audit_files=[])
    with zipfile.ZipFile(args.out / "activation_policy_review_bundle.zip") as archive:
        names = archive.namelist()
        manifest = json.loads(archive.read("activation_manifest.json"))
        assert set(names) == {*manifest["output_sha256"], "activation_manifest.json"}
        for name, digest in manifest["output_sha256"].items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
        combined = "\n".join(archive.read(name).decode() for name in names)
        for private in ("PRIVATE_PARTICIPANT_SENTINEL", "PRIVATE_MODEL_SENTINEL", "PRIVATE_error.log", "PRIVATE_input.csv"):
            assert private not in combined
        assert str(args.input) not in combined
        assert str(args.out) not in combined
        assert "input_sha256" not in combined
    assert (args.out / "PRIVATE_error.log").exists()
    assert manifest["adaptive_formal_recommendations_available"] is False
    assert manifest["settings"]["primary_kl_budget"] == 0.01
    assert manifest["source_hash_mode"] == "lf_text"
    assert manifest["source_sha256"] == cli.source_hashes(cli.SOURCE_NAMES)
    assert manifest["output_hash_mode"] == "raw_bytes"


def test_cli_preserves_existing_output_and_does_not_fit(tmp_path, monkeypatch):
    args = _args(tmp_path)
    args.out.mkdir()
    marker = args.out / "previous.txt"
    marker.write_text("preserve")
    monkeypatch.setattr(cli, "estimate_activation_inputs", lambda *a, **k: pytest.fail("Should not fit"))
    status = cli.main(["--input", str(args.input), "--out", str(args.out), "--synthetic-check", "--invalid-prob-action", "drop"])
    assert status == 2
    assert marker.read_text() == "preserve"
    assert list(args.out.iterdir()) == [marker]


def test_expected_cohort_mismatch_stops_before_fitting(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "estimate_activation_inputs", lambda *a, **k: pytest.fail("Should not fit"))
    args = _args(tmp_path)
    status = cli.main(["--input", str(args.input), "--out", str(args.out),
                       "--synthetic-check", "--invalid-prob-action", "drop", "--expect-primary-participants", "999"])
    assert status == 1
    assert not (args.out / "activation_policy_review_bundle.zip").exists()
    manifest = json.loads((args.out / "activation_manifest.json").read_text())
    assert manifest["stage"] == "cohort_expectation"


def test_failure_message_never_echoes_private_exception(tmp_path, monkeypatch, capsys):
    def fail(*args, **kwargs):
        raise ValueError("PRIVATE_PARTICIPANT_SENTINEL")
    monkeypatch.setattr(cli, "estimate_activation_inputs", fail)
    args = _args(tmp_path)
    status = cli.main(["--input", str(args.input), "--out", str(args.out), "--synthetic-check", "--invalid-prob-action", "drop"])
    assert status == 1
    captured = capsys.readouterr()
    assert "PRIVATE_PARTICIPANT_SENTINEL" not in captured.out + captured.err
    assert "PRIVATE_PARTICIPANT_SENTINEL" in (args.out / "policy_error.log").read_text()
    assert not (args.out / "activation_policy_review_bundle.zip").exists()


def test_synthetic_end_to_end_suppresses_scientific_recommendations(tmp_path):
    args = _args(tmp_path)
    status = cli.main(["--input", str(args.input), "--out", str(args.out),
                       "--synthetic-check", "--invalid-prob-action", "drop", "--outer-folds", "2"])
    assert status == 0
    updates = pd.read_csv(args.out / "policy_updates.csv")
    assert not updates["recommended"].any()
    assert set(updates.query("arm == 'fixed'")["analysis_decision"]) == {"synthetic_only"}
    assert set(updates.query("arm == 'adaptive'")["analysis_decision"]) == {"exploratory_only"}
    with zipfile.ZipFile(args.out / "activation_policy_review_bundle.zip") as archive:
        manifest = json.loads(archive.read("activation_manifest.json"))
        assert manifest["status"] == "complete"
        assert manifest["input_kind"] == "synthetic_fixture"


@pytest.mark.parametrize("flags", [
    ["--activation-days", "0", "60", "60"],
    ["--activation-days", "60", "0"],
    ["--primary-kl-budget", "0.3"],
    ["--kl-budgets", "0.01", "nan"],
    ["--alpha", "0"],
    ["--probability-min", "0.9", "--probability-max", "0.8"],
])
def test_invalid_analysis_plan_is_rejected_before_fitting(tmp_path, flags):
    args = _args(tmp_path, *flags)
    with pytest.raises(ValueError):
        cli.validate_paths_and_settings(args)
