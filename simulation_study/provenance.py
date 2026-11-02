"""Source identities for future runs using the shared statistical engine.

Saved historical manifests describe the code used at generation; never rewrite
their source hashes to match a refactor.
"""
from pathlib import Path
import hashlib


def shared_source_paths() -> tuple[Path, ...]:
    root = Path(__file__).resolve().parents[1]
    return tuple(sorted((root / "incremental_effects").glob("*.py")))


def shared_source_hashes() -> dict[str, str]:
    root = Path(__file__).resolve().parents[1]
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in shared_source_paths()}


def study_source_hashes(*paths: Path) -> dict[str, str]:
    """Hash explicitly declared study adapters plus the shared engine.

    This records current source for a new run; it does not rewrite or validate
    frozen manifests. Callers supply every study-specific imported dependency.
    Paths are repository-relative with forward slashes on every platform.
    """
    root = Path(__file__).resolve().parents[1]
    sources = {Path(__file__).resolve(), *(Path(path).resolve() for path in paths)}
    return {**{path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
               for path in sorted(sources)}, **shared_source_hashes()}
