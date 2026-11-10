"""Portable activation provenance and byte-exact checks for new aggregate exports."""
import hashlib
import json
from pathlib import Path
import shutil

import pytest

from application_lowsalt4life import render_activation_policy as renderer
from application_lowsalt4life.provenance import SHARED_SOURCE_FILES, source_path


SAVED = Path(__file__).resolve().parents[1] / "results/application/activation_policy"


def prepare_review(tmp_path, mode, recorded_newline, checkout_newline):
    bundle = tmp_path / "bundle"
    shutil.copytree(SAVED, bundle)
    checkout = tmp_path / "checkout"
    manifest_path = bundle / "activation_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    names = set(renderer.SOURCE_FILES)
    if mode is not None:
        names.update(SHARED_SOURCE_FILES | {"provenance.py"})
        manifest["source_hash_mode"] = mode
        manifest["output_hash_mode"] = "raw_bytes"
        manifest["output_sha256"] = {
            name: hashlib.sha256((bundle / name).read_bytes()).hexdigest()
            for name in manifest["output_sha256"]
        }
    hashes = {}
    for name in names:
        source = f"# {name}\nraise AssertionError('verification must not import analysis sources')\n".encode()
        path = source_path(name, repository_root=checkout)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source.replace(b"\n", checkout_newline))
        hashes[name] = hashlib.sha256(source.replace(b"\n", recorded_newline)).hexdigest()
    manifest["source_sha256"] = hashes
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return bundle, checkout


@pytest.mark.parametrize(("mode", "recorded", "checked_out"), [
    (None, b"\n", b"\r\n"),
    (None, b"\r\n", b"\n"),
    ("lf_text", b"\n", b"\r\n"),
])
def test_analysis_source_checkout_accepts_equivalent_text(tmp_path, mode, recorded, checked_out):
    bundle, checkout = prepare_review(tmp_path, mode, recorded, checked_out)
    _, frames = renderer.load_review(bundle, analysis_source_root=checkout)
    assert len(frames["updates"]) == 72


@pytest.mark.parametrize("mode", [None, "lf_text"])
def test_changed_source_rejected_in_both_modes(tmp_path, mode):
    bundle, checkout = prepare_review(tmp_path, mode, b"\n", b"\r\n")
    path = source_path("policy_activation.py", repository_root=checkout)
    path.write_bytes(path.read_bytes().replace(b"AssertionError", b"RuntimeError"))
    with pytest.raises(ValueError, match="source version.*policy_activation"):
        renderer.load_review(bundle, analysis_source_root=checkout)


def test_legacy_aggregate_rejects_scientific_content_changes(tmp_path):
    bundle, checkout = prepare_review(tmp_path, None, b"\n", b"\r\n")
    path = bundle / "policy_updates.csv"
    path.write_bytes(path.read_bytes().replace(b"fixed,", b"adaptive,"))
    with pytest.raises(ValueError, match="aggregate hash mismatch: policy_updates.csv"):
        renderer.load_review(bundle, analysis_source_root=checkout)


def test_new_manifest_requires_lf_digest_and_outputs_still_require_exact_bytes(tmp_path):
    bundle, checkout = prepare_review(tmp_path, "lf_text", b"\r\n", b"\r\n")
    with pytest.raises(ValueError, match="source version"):
        renderer.load_review(bundle, analysis_source_root=checkout)

    manifest_path = bundle / "activation_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for name in manifest["source_sha256"]:
        raw = source_path(name, repository_root=checkout).read_bytes()
        manifest["source_sha256"][name] = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    output = bundle / "policy_updates.csv"
    raw = output.read_bytes()
    output.write_bytes(raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw.replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="aggregate hash mismatch: policy_updates.csv"):
        renderer.load_review(bundle, analysis_source_root=checkout)
