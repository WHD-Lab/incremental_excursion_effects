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
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in shared_source_paths()}
