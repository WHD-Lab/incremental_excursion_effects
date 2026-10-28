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
    assert len(data["families"]) == 13
    assert manifest.check_manifest(data) == []
    families = {family["id"]: family for family in data["families"]}
    assert families["section71_future_path"]["estimation_engine"] == "oracle"
    assert families["product_weight_variance"]["estimation_engine"] == "mixed_product_derivative"
    assert families["efficiency_ladder_exact"]["inference_engine"] == "none"
    assert families["historical_thompson"]["settings_source"] is None
    assert families["efficiency_ladder"]["output_directory"].endswith("_recovered")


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
