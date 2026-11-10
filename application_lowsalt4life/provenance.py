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


def source_path(name: str, *, repository_root: Path | None = None) -> Path:
    """Resolve a source manifest key in the running or a supplied checkout."""
    if repository_root is None:
        repository_root = Path(__file__).resolve().parents[1]
    if name in SHARED_SOURCE_FILES:
        return repository_root / name
    if Path(name).name != name or not name.endswith(".py"):
        raise ValueError("source names must be application filenames or known shared-core paths")
    return repository_root / "application_lowsalt4life" / name


def source_digest(raw: bytes) -> str:
    """SHA-256 of Python source bytes after converting CRLF to LF."""
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def source_hashes(names, *, normalize_newlines: bool = True) -> dict[str, str]:
    """Hash adapter sources plus the shared estimator/inference implementation."""
    result = {}
    for name in sorted(set(names) | SHARED_SOURCE_FILES | {"provenance.py"}):
        raw = source_path(name).read_bytes()
        result[name] = source_digest(raw) if normalize_newlines else hashlib.sha256(raw).hexdigest()
    return result
