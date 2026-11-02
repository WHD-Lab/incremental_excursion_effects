"""Source fingerprints for application adapters and their numerical dependencies.

Application filenames remain relative to this package for compatibility with
existing manifests. Shared-core keys are repository-relative. These hashes
identify source code only; this module never reads participant data.
"""
from __future__ import annotations

import hashlib
from pathlib import Path


SHARED_SOURCE_FILES = frozenset(
    f"incremental_effects/{name}"
    for name in ("__init__.py", "continuation.py", "inference.py", "scores.py")
)


def source_path(name: str) -> Path:
    """Resolve a known application or shared-core source manifest key."""
    package = Path(__file__).resolve().parent
    if name in SHARED_SOURCE_FILES:
        return package.parent / name
    if Path(name).name != name or not name.endswith(".py"):
        raise ValueError("source names must be application filenames or known shared-core paths")
    return package / name


def source_hashes(names, *, normalize_newlines: bool = True) -> dict[str, str]:
    """Hash adapter sources plus the shared estimator/inference implementation."""
    result = {}
    for name in sorted(set(names) | SHARED_SOURCE_FILES | {"provenance.py"}):
        raw = source_path(name).read_bytes()
        if normalize_newlines:
            raw = raw.replace(b"\r\n", b"\n")
        result[name] = hashlib.sha256(raw).hexdigest()
    return result
