"""Integrity checks read saved results; they never fit models or rerun a study."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("current_results_verify", ROOT / "results/verify.py")
verifier = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verifier)


@pytest.fixture
def bundle(tmp_path):
    path = tmp_path / "simulations/example/summary.csv"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"estimate\n1.25\n")
    manifest = {
        "schema_version": 1, "curated_date": "2026-11-02", "source_commit": "abc1234",
        "runs": [{"id": "example", "directory": "simulations/example",
                  "generation_date": "2026-10-27", "kind": "simulation"}],
        "artifacts": [{"path": "simulations/example/summary.csv",
                       "original_path": "old_run/summary.csv", "hash_mode": "raw",
                       "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}],
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return tmp_path, manifest


def _save(root, manifest):
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_current_inventory_is_complete_and_unchanged():
    report = verifier.verify_results(ROOT / "results")
    assert report["ok"], "\n".join(report["errors"])
    assert report["verified"] == report["artifacts"] > 0


def test_verification_is_read_only_and_cli_reports_counts(bundle, monkeypatch, capsys):
    root, _ = bundle
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    def forbidden(*args, **kwargs):
        raise AssertionError("result verification must not write files")
    monkeypatch.setattr(Path, "write_bytes", forbidden)
    monkeypatch.setattr(Path, "write_text", forbidden)
    monkeypatch.setattr(Path, "mkdir", forbidden)
    assert verifier.main(["--root", str(root)]) == 0
    assert "Verified 1 artifacts across 1 saved runs" in capsys.readouterr().out
    assert before == {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("problem", ["changed", "missing", "unrecorded", "directory"])
def test_detects_mutation_absence_and_unrecorded_payload(bundle, problem):
    root, manifest = bundle
    path = root / manifest["artifacts"][0]["path"]
    if problem == "changed":
        path.write_bytes(b"estimate\n99\n")
    elif problem == "missing":
        path.unlink()
    elif problem == "unrecorded":
        path.with_name("unrecorded.csv").write_bytes(b"new\n1\n")
    else:
        manifest["runs"][0]["directory"] = "simulations/absent"
        _save(root, manifest)
    report = verifier.verify_results(root)
    expected = {"changed": "checksum mismatch", "missing": "missing artifact",
                "unrecorded": "unrecorded scientific artifact", "directory": "missing run directory"}
    assert not report["ok"]
    assert any(expected[problem] in message for message in report["errors"])


@pytest.mark.parametrize("path", ["../escape.csv", "/absolute.csv", "C:/absolute.csv",
                                  "C:relative.csv", r"..\escape.csv", "a/../escape.csv",
                                  "./summary.csv", "a//summary.csv", "file.csv:stream"])
@pytest.mark.parametrize("field", ["artifact", "run"])
def test_rejects_unsafe_portable_paths(bundle, path, field):
    root, manifest = bundle
    if field == "artifact":
        manifest["artifacts"][0]["path"] = path
    else:
        manifest["runs"][0]["directory"] = path
    _save(root, manifest)
    report = verifier.verify_results(root)
    assert not report["ok"]
    assert any("invalid path" in message or "invalid directory" in message for message in report["errors"])


def test_symlink_escape_is_rejected_before_reading_payload(bundle, tmp_path):
    root, manifest = bundle
    target = tmp_path.parent / (tmp_path.name + "-outside.csv")
    target.write_bytes(b"outside\n")
    link = root / "simulations/example/link.csv"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("Creating symlinks is unavailable in this environment")
    manifest["artifacts"][0]["path"] = link.relative_to(root).as_posix()
    _save(root, manifest)
    report = verifier.verify_results(root)
    assert not report["ok"]
    assert any("outside the results directory" in message for message in report["errors"])


@pytest.mark.parametrize("problem", ["duplicate_path", "duplicate_run", "digest", "mode"])
def test_rejects_duplicate_records_and_invalid_hash_contracts(bundle, problem):
    root, manifest = bundle
    if problem == "duplicate_path":
        manifest["artifacts"].append(dict(manifest["artifacts"][0]))
    elif problem == "duplicate_run":
        manifest["runs"].append(dict(manifest["runs"][0]))
    elif problem == "digest":
        manifest["artifacts"][0]["sha256"] = "not-a-sha256"
    else:
        manifest["artifacts"][0]["hash_mode"] = "unknown"
    _save(root, manifest)
    assert not verifier.verify_results(root)["ok"]


def test_text_hashes_are_portable_but_raw_hashes_detect_newlines(bundle):
    root, manifest = bundle
    path = root / manifest["artifacts"][0]["path"]
    path.write_bytes(b"estimate\r\n1.25\r\n")
    assert not verifier.verify_results(root)["ok"]
    manifest["artifacts"][0]["hash_mode"] = "lf_text"
    _save(root, manifest)
    assert verifier.verify_results(root)["ok"]


def test_text_hash_preserves_crlf_across_stream_boundaries(tmp_path):
    path = tmp_path / "large.csv"
    raw = b"x" * (1024 * 1024 - 1) + b"\r\ny\r"
    path.write_bytes(raw)
    assert verifier._sha256(path, "lf_text") == hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def test_cli_returns_failure_for_invalid_manifest(bundle, capsys):
    root, _ = bundle
    (root / "manifest.json").write_text('{"schema_version":1,"schema_version":2}')
    assert verifier.main(["--root", str(root)]) == 1
    assert "duplicate JSON key" in capsys.readouterr().out
