"""Read-only checks for the curated scientific results and their provenance.

Run ``python results/verify.py`` from the repository root. The manifest's
paths are relative to this directory; ``--root`` can check a copied bundle.
Generation manifests are historical evidence and are never rewritten here.
This verifier uses only the Python standard library and reads no study inputs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re


RESULTS_ROOT = Path(__file__).resolve().parent
PAYLOAD_DIRECTORIES = ("simulations", "application", "provenance/simulation_20261027")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _safe_path(root: Path, relative: str) -> Path:
    """Resolve a portable, canonical path without allowing a bundle escape."""
    if not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative:
        raise ValueError("path must be a nonempty POSIX relative path")
    posix, windows = PurePosixPath(relative), PureWindowsPath(relative)
    if (posix.is_absolute() or windows.drive or windows.root
            or ".." in posix.parts or relative in (".", "")
            or relative != posix.as_posix()):
        raise ValueError("path must be a canonical relative path without traversal or drive")
    candidate = root / relative
    if not candidate.resolve().is_relative_to(root):
        raise ValueError("path resolves outside the results directory")
    return candidate


def _sha256(path: Path, mode: str) -> str:
    """Hash raw bytes or CRLF-normalized text without loading large archives."""
    digest = hashlib.sha256()
    carry = b""
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            if mode == "lf_text":
                chunk = carry + chunk
                chunk, carry = (chunk[:-1], b"\r") if chunk.endswith(b"\r") else (chunk, b"")
                chunk = chunk.replace(b"\r\n", b"\n")
            digest.update(chunk)
    digest.update(carry)
    return digest.hexdigest()


def verify_results(root: Path = RESULTS_ROOT) -> dict:
    """Return failures and checked counts; never create or modify any file.

    Both declared files and undeclared scientific payloads are checked. A valid
    digest alone is insufficient if a run directory is missing, a path escapes
    the bundle, or an extra file appears outside the recorded artifact list.
    """
    root = Path(root).resolve()
    errors = []
    report = {"ok": False, "runs": 0, "artifacts": 0, "verified": 0, "errors": errors}
    try:
        manifest_path = _safe_path(root, "manifest.json")
        with manifest_path.open(encoding="utf-8") as handle:
            manifest = json.load(handle, object_pairs_hook=_unique_object)
    except (OSError, RuntimeError, ValueError) as exc:
        errors.append(f"cannot read manifest.json: {exc}")
        return report
    if not isinstance(manifest, dict):
        errors.append("manifest must be a JSON object")
        return report
    if type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1:
        errors.append("schema_version must be 1")
    for key in ("curated_date", "source_commit"):
        if not isinstance(manifest.get(key), str) or not manifest[key]:
            errors.append(f"{key} must be a nonempty string")

    runs = manifest.get("runs")
    if not isinstance(runs, list) or not runs:
        errors.append("runs must be a nonempty list")
        runs = []
    run_ids, run_directories = set(), set()
    for index, run in enumerate(runs):
        label = f"run {index}"
        if not isinstance(run, dict):
            errors.append(f"{label} must be an object")
            continue
        for key in ("id", "generation_date", "kind"):
            value = run.get(key)
            if not isinstance(value, str) or not value:
                errors.append(f"{label}: {key} must be a nonempty string")
        run_id = run.get("id")
        if isinstance(run_id, str):
            if run_id in run_ids:
                errors.append(f"duplicate run id: {run_id}")
            run_ids.add(run_id)
        relative = run.get("directory")
        try:
            path = _safe_path(root, relative)
            if relative in run_directories:
                errors.append(f"duplicate run directory: {relative}")
            run_directories.add(relative)
            if not path.is_dir():
                errors.append(f"missing run directory: {relative}")
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append(f"{label}: invalid directory {relative!r}: {exc}")
    report["runs"] = len(runs)

    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        errors.append("artifacts must be a nonempty list")
        artifacts = []
    recorded = set()
    for index, artifact in enumerate(artifacts):
        label = f"artifact {index}"
        if not isinstance(artifact, dict):
            errors.append(f"{label} must be an object")
            continue
        relative = artifact.get("path")
        try:
            path = _safe_path(root, relative)
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append(f"{label}: invalid path {relative!r}: {exc}")
            continue
        if relative in recorded:
            errors.append(f"duplicate artifact path: {relative}")
            continue
        recorded.add(relative)
        if not isinstance(artifact.get("original_path"), str) or not artifact["original_path"]:
            errors.append(f"{relative}: original_path must be a nonempty string")
        expected, mode = artifact.get("sha256"), artifact.get("hash_mode")
        if not isinstance(expected, str) or not _DIGEST.fullmatch(expected):
            errors.append(f"{relative}: sha256 must contain 64 lowercase hexadecimal characters")
            continue
        if mode not in ("raw", "lf_text"):
            errors.append(f"{relative}: hash_mode must be raw or lf_text")
            continue
        if not path.is_file():
            errors.append(f"missing artifact file: {relative}")
            continue
        try:
            actual = _sha256(path, mode)
        except OSError as exc:
            errors.append(f"cannot read artifact {relative}: {exc}")
            continue
        if actual != expected:
            errors.append(f"checksum mismatch: {relative}")
        else:
            report["verified"] += 1
    report["artifacts"] = len(artifacts)

    for relative_directory in PAYLOAD_DIRECTORIES:
        try:
            directory = _safe_path(root, relative_directory)
            if not directory.exists():
                continue
            pending, visited = [directory], set()
            while pending:
                current = pending.pop()
                resolved = current.resolve()
                if resolved in visited:
                    errors.append(f"duplicate or cyclic payload directory: {current.relative_to(root).as_posix()}")
                    continue
                visited.add(resolved)
                # Inspect each directory before descending. Unlike an eager
                # rglob, this never enumerates an escaping symlink/junction.
                for candidate in sorted(current.iterdir()):
                    relative = candidate.relative_to(root).as_posix()
                    try:
                        _safe_path(root, relative)
                    except (OSError, RuntimeError, ValueError) as exc:
                        errors.append(f"unsafe payload path {relative}: {exc}")
                        continue
                    if candidate.is_dir():
                        pending.append(candidate)
                    elif candidate.is_file() and relative not in recorded:
                        errors.append(f"unrecorded scientific artifact: {relative}")
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append(f"cannot inspect payload directory {relative_directory}: {exc}")
    report["ok"] = not errors
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=RESULTS_ROOT,
                        help="Results directory containing manifest.json (default: this script's directory).")
    report = verify_results(parser.parse_args(argv).root)
    if report["ok"]:
        print(f"Verified {report['artifacts']} artifacts across {report['runs']} saved runs.")
        return 0
    print(f"Results verification failed: {len(report['errors'])} issue(s); "
          f"{report['verified']}/{report['artifacts']} artifact checksums matched.")
    for error in report["errors"]:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
