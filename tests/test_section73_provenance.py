"""Saved-data reporting must preserve its original scientific run identity."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import pytest

from simulation_study import simulate_section73_long_horizon as study
from simulation_study import render_section73_augmented as renderer


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_default_renderer_reads_retained_results_and_writes_to_scratch(monkeypatch):
    calls = []
    monkeypatch.setattr(sys, "argv", ["render_section73_augmented"])
    monkeypatch.setattr(renderer, "render", lambda source, out: calls.append((source, out)))
    renderer.main()
    root = Path(renderer.__file__).resolve().parents[1]
    assert calls == [(root / "results/simulations/signed_directions",
                      root / "scratch/signed_directions_render")]


@pytest.fixture
def saved_run(tmp_path):
    cfg = study.OmittedModeratorConfig(horizon=2, burden_max=1, utility_gamma=.9)
    exact = study.exact_recursions(cfg)
    args = argparse.Namespace(n=17, r=3, seed=91, folds=2)
    truth_path = tmp_path / "section73_truth.csv"
    study.write_csv(truth_path, study.truth_rows_from_exact(exact, cfg, args))
    records = [dict(replicate=rep, target=target, estimator=method,
                    estimate=truth + (rep-2)*.01*(index+1), se=.02, covered=1.)
               for rep in range(1, 4) for target, truth in exact["truths"].items()
               for index, method in enumerate(("direct", "aug_tail_crossfit", "aug_tail_oracle"))]
    replicates_path = tmp_path / "section73_replicates.csv"
    study.write_csv(replicates_path, records)
    manifest = {"parameters": {"n": 17, "replicates": 3, "seed": 91, "folds": 2, "horizon": 2},
                "outputs": {truth_path.name: digest(truth_path), replicates_path.name: digest(replicates_path)}}
    (tmp_path / "run_manifest.json").write_text(json.dumps(manifest))
    return tmp_path


def test_reporting_uses_saved_metadata_and_preserves_original_files(saved_run, monkeypatch):
    protected = [saved_run/name for name in ("run_manifest.json", "section73_truth.csv", "section73_replicates.csv")]
    before = [p.read_bytes() for p in protected]
    monkeypatch.setattr(study, "parse_args", lambda: argparse.Namespace(
        standardization_only=True, out=saved_run, n=300, r=1000, seed=20260511, folds=5))
    study.main()
    assert before == [p.read_bytes() for p in protected]
    rows = study.read_records_csv(saved_run / "section73_standardization.csv")
    assert {row["n"] for row in rows} == {"17"}
    assert {row["r"] for row in rows} == {"3"}
    assert {row["seed"] for row in rows} == {"91"}
    assert {row["folds"] for row in rows} == {"2"}
    assert {row["horizon"] for row in rows} == {"2"}
    derived = json.loads((saved_run / "standardization_manifest.json").read_text())
    assert derived["scientific_design"]["original_truth_hash_matches"] is True
    assert derived["scientific_design"]["original_manifest_sha256"] == digest(protected[0])
    assert len(derived["outputs"]) == 4
    assert derived["shared_estimation_sources"]
    assert derived["source_hashes"]["simulation_study/section72_73_common.py"]
    assert derived["source_hashes"]["simulation_study/provenance.py"]
    assert derived["source_hashes"]["incremental_effects/inference.py"]
    assert all("\\" not in path for path in derived["source_hashes"])
    for path, expected in derived["outputs"].items():
        assert digest(saved_run / path) == expected


def test_prior_truth_hash_mismatch_is_disclosed_not_rewritten(saved_run):
    manifest_path = saved_run / "run_manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["outputs"]["section73_truth.csv"] = "historical-hash-before-old-reporting"
    manifest_path.write_text(json.dumps(manifest))
    original = manifest_path.read_bytes()
    study.render_saved_standardization(saved_run)
    derived = json.loads((saved_run / "standardization_manifest.json").read_text())
    assert derived["scientific_design"]["original_truth_hash_matches"] is False
    assert manifest_path.read_bytes() == original


def test_tampered_replicates_fail_before_writing_reports(saved_run):
    path = saved_run / "section73_replicates.csv"
    path.write_text(path.read_text() + "\n")
    with pytest.raises(ValueError, match="replicate hash"):
        study.render_saved_standardization(saved_run)
    assert not (saved_run / "section73_standardization.csv").exists()


def test_conflicting_run_metadata_fails_before_writing_reports(saved_run):
    path = saved_run / "run_manifest.json"
    manifest = json.loads(path.read_text())
    manifest["parameters"]["n"] = 18
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="truth metadata"):
        study.render_saved_standardization(saved_run)
    assert not (saved_run / "section73_standardization.csv").exists()
