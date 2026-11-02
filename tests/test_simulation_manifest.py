"""Inventory checks must inspect evidence without executing experiments."""
import copy
import json
from pathlib import Path

import pytest

from simulation_study import manifest


@pytest.fixture
def small_inventory(tmp_path):
    # Importing this file would fail: validation must only inspect its AST.
    (tmp_path / "study.py").write_text(
        "raise RuntimeError('study must not run')\ndef generate():\n    pass\n",
        encoding="utf-8",
    )
    output = tmp_path / "saved"
    output.mkdir()
    (output / "settings.json").write_text(
        json.dumps({"seed": 7, "script_sha256": "frozen-original-source-hash"}),
        encoding="utf-8",
    )
    (output / "summary.csv").write_text("estimate\n1\n", encoding="utf-8")
    data = {
        "schema_version": 1,
        "scope": "Fixture",
        "provenance": "Original run hashes remain historical.",
        "engines": {
            "fit": {"role": "estimation", "description": "fixture", "sources": ["study.py"]},
            "wald": {"role": "inference", "description": "fixture", "sources": []},
            "none": {"role": "inference", "description": "exact", "sources": []},
        },
        "families": [{
            "id": "fixture", "title": "Fixture", "status": "supporting",
            "output_class": "fitted_monte_carlo", "target": "Test target",
            "entrypoint": "study.py", "generator": "study.py:generate",
            "estimation_engine": "fit", "estimation_sources": ["study.py"],
            "inference_engine": "wald", "settings_source": "saved/settings.json",
            "output_directory": "saved", "artifacts": ["summary.csv"],
        }],
    }
    return tmp_path, data


def test_complete_inventory_covers_all_families_and_preserves_distinctions():
    data = manifest.load_manifest()
    assert len(data["families"]) == 5
    assert manifest.check_manifest(data) == []
    families = {family["id"]: family for family in data["families"]}
    assert families["section71_future_path"]["estimation_engine"] == "oracle"
    assert families["section72_structured"]["estimation_engine"] == "shared_incremental"
    assert families["efficiency_ladder_exact"]["inference_engine"] == "none"
    locations = {
        "section71_future_path": "future_path",
        "section72_structured": "estimator_comparison",
        "section73_signed": "signed_directions",
        "efficiency_ladder": "efficiency_ladder",
        "efficiency_ladder_exact": "efficiency_design",
    }
    assert set(families) == set(locations)
    assert data["latest_run"]["status"] == "verified"
    for family in families.values():
        assert family["output_directory"] == f"results/simulations/{locations[family['id']]}"
        assert "baseline_output_directory" not in family
        assert "baseline_settings_source" not in family
        assert family["verification_report"].endswith(f"comparisons/{family['id']}.json")
    assert data["latest_run"]["run_manifest"] == "results/manifest.json"
    assert data["latest_run"]["verification_report"] == "results/provenance/cleanup_verification.json"


def test_check_is_read_only_does_not_import_study_or_compare_frozen_hashes(small_inventory, monkeypatch):
    root, data = small_inventory
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}

    def forbidden(*args, **kwargs):
        raise AssertionError("inventory must not write files")

    monkeypatch.setattr(Path, "write_text", forbidden)
    monkeypatch.setattr(Path, "write_bytes", forbidden)
    monkeypatch.setattr(Path, "mkdir", forbidden)
    assert manifest.check_manifest(data, root) == []
    assert {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("field,value,message", [
    ("generator", "study.py:missing", "missing generator symbol"),
    ("entrypoint", "missing.py", "missing file"),
    ("entrypoint", "../outside.py", "repository-relative path"),
    ("entrypoint", "/tmp/outside.py", "repository-relative path"),
    ("inference_engine", "unknown", "unknown inference engine"),
    ("inference_engine", "fit", "unknown inference engine"),
    ("artifacts", ["missing.csv"], "missing file"),
    ("artifacts", ["../study.py"], "repository-relative path"),
    ("output_directory", "absent", "missing output directory"),
    ("settings_source", None, "missing saved settings must be explained"),
])
def test_bad_reference_is_reported(small_inventory, field, value, message):
    root, data = small_inventory
    data["families"][0][field] = value
    assert any(message in error for error in manifest.check_manifest(data, root))


def test_invalid_saved_json_and_duplicate_family_are_reported(small_inventory):
    root, data = small_inventory
    (root / "saved/settings.json").write_text("unfinished {", encoding="utf-8")
    data["families"].append(copy.deepcopy(data["families"][0]))
    errors = manifest.check_manifest(data, root)
    assert any("cannot read saved JSON" in error for error in errors)
    assert any("duplicate family id" in error for error in errors)


def test_exact_calculation_cannot_claim_sampled_inference(small_inventory):
    root, data = small_inventory
    data["families"][0]["output_class"] = "exact_calculation"
    assert any("exact calculations" in error for error in manifest.check_manifest(data, root))
    data["families"][0].update(generator=None, inference_engine="none")
    assert manifest.check_manifest(data, root) == []


def test_cli_prints_pipeline_and_check_failure(small_inventory, monkeypatch, capsys):
    root, data = small_inventory
    monkeypatch.setattr(manifest, "load_manifest", lambda: data)
    assert manifest.main([]) == 0
    output = capsys.readouterr().out
    assert "fixture" in output and "supporting" in output
    assert "--details" in output and len(output.splitlines()) <= 6
    assert manifest.main(["--details"]) == 0
    output = capsys.readouterr().out
    assert "Data: study.py:generate" in output
    assert "Estimation: fit via study.py" in output
    assert "Inference: wald" in output
    assert "Settings: saved/settings.json" in output
    assert "Results: saved/" in output

    actual_check = manifest.check_manifest
    monkeypatch.setattr(manifest, "check_manifest", lambda value: actual_check(value, root))
    assert manifest.main(["--check"]) == 0
    assert "Read-only check" in capsys.readouterr().out
    (root / "saved/summary.csv").unlink()
    assert manifest.main(["--check"]) == 1
    assert "missing file" in capsys.readouterr().out


@pytest.fixture
def inventory_with_run_metadata(small_inventory):
    root, data = small_inventory
    baseline = root / "baseline"
    baseline.mkdir()
    (baseline / "settings.json").write_text('{"seed": 3}')
    evidence = root / "evidence"
    evidence.mkdir()
    for name in ("comparison", "receipt", "integrity", "run_manifest", "sources"):
        (evidence / f"{name}.json").write_text('{}')
    (evidence / "sources.tar.gz").write_bytes(b"fixture archive")
    data["families"][0].update(
        baseline_output_directory="baseline",
        baseline_settings_source="baseline/settings.json",
        verification_report="evidence/comparison.json",
        execution_receipt="evidence/receipt.json",
    )
    data["latest_run"] = {
        "id": "fixture_run", "status": "verified", "family_count": 1,
        "bundle_directory": "evidence", "run_manifest": "evidence/run_manifest.json",
        "verification_report": "evidence/integrity.json",
        "source_snapshots": {"initial": {"sources": "evidence/sources.json",
            "archive": "evidence/sources.tar.gz", "sha256": "a" * 64}},
    }
    return root, data


def test_optional_run_metadata_is_read_only_and_preserves_unknown_baseline(inventory_with_run_metadata, monkeypatch):
    root, data = inventory_with_run_metadata
    data["families"][0].update(baseline_settings_source=None, notes="Original seed was not recorded.")
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    def forbidden(*args, **kwargs):
        raise AssertionError("metadata checks must not write")
    monkeypatch.setattr(Path, "write_text", forbidden)
    monkeypatch.setattr(Path, "write_bytes", forbidden)
    assert manifest.check_manifest(data, root) == []
    assert {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()} == before
    details = manifest.render_inventory(data)
    assert "Latest run: fixture_run (verified; 1 families)" in details
    assert "Baseline results: baseline/" in details
    assert "Baseline settings: not recorded" in details
    assert "Verification: evidence/comparison.json" in details


@pytest.mark.parametrize("field,value,message", [
    ("baseline_output_directory", "../elsewhere", "repository-relative path"),
    ("baseline_output_directory", "missing", "missing baseline output directory"),
    ("baseline_settings_source", "absent.json", "missing file"),
    ("verification_report", "absent.json", "missing file"),
    ("execution_receipt", "../receipt.json", "repository-relative path"),
])
def test_invalid_optional_family_references_are_reported(inventory_with_run_metadata, field, value, message):
    root, data = inventory_with_run_metadata
    data["families"][0][field] = value
    assert any(message in error for error in manifest.check_manifest(data, root))


def test_partial_baseline_metadata_is_rejected(inventory_with_run_metadata):
    root, data = inventory_with_run_metadata
    del data["families"][0]["baseline_settings_source"]
    assert any("must appear together" in error for error in manifest.check_manifest(data, root))


@pytest.mark.parametrize("field,value,message", [
    ("family_count", 13, "family_count must match"),
    ("status", "running", "status must be verified"),
    ("verification_report", "absent.json", "missing file"),
    ("bundle_directory", "absent", "missing bundle directory"),
    ("source_snapshots", [], "source_snapshots must be an object"),
])
def test_invalid_latest_run_is_reported(inventory_with_run_metadata, field, value, message):
    root, data = inventory_with_run_metadata
    data["latest_run"][field] = value
    assert any(message in error for error in manifest.check_manifest(data, root))


def test_invalid_snapshot_digest_and_json_are_reported(inventory_with_run_metadata):
    root, data = inventory_with_run_metadata
    data["latest_run"]["source_snapshots"]["initial"]["sha256"] = "not a digest"
    (root / "evidence/comparison.json").write_text("unfinished {")
    errors = manifest.check_manifest(data, root)
    assert any("SHA256 digest" in error for error in errors)
    assert any("cannot read saved JSON" in error for error in errors)


def test_run_metadata_does_not_expand_default_cli(inventory_with_run_metadata, monkeypatch, capsys):
    _, data = inventory_with_run_metadata
    monkeypatch.setattr(manifest, "load_manifest", lambda: data)
    assert manifest.main([]) == 0
    output = capsys.readouterr().out
    assert len(output.splitlines()) <= 6
    assert "Baseline results" not in output and "Latest run:" not in output
