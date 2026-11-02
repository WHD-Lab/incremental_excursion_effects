"""Read-only inventory of simulation generators, engines, and saved evidence.

Run ``python -m simulation_study.manifest`` for the inventory, or append
``--check`` to verify its references. Neither command imports study modules,
constructs random generators, fits estimators, or writes output. Validation
does not compare frozen run hashes against the current, refactored source.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path, PurePosixPath


REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = Path(__file__).with_suffix(".json")
STATUSES = {"current", "supporting", "exact", "historical"}
OUTPUT_CLASSES = {
    "oracle_monte_carlo", "fitted_monte_carlo", "exact_calculation",
    "mixed_target_monte_carlo", "policy_monte_carlo", "historical_monte_carlo",
}


def load_manifest(path: Path = MANIFEST_PATH) -> dict:
    """Read the inventory, independently of the working directory."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def check_manifest(manifest: dict, root: Path = REPO_ROOT) -> list[str]:
    """Return reference/schema errors without importing or running any study.

    Checks the declared source files and generator symbols, settings JSON,
    output directories, selected saved artifacts, and optional baseline and
    verification references. Engine declarations are
    an inventory, not a proof of runtime call paths or numerical equivalence.
    """
    errors: list[str] = []
    root = Path(root).resolve()
    parsed: dict[Path, ast.Module | None] = {}

    def path_for(value, label):
        if (not isinstance(value, str) or not value or "\\" in value
                or ":" in value or PurePosixPath(value).is_absolute()
                or ".." in Path(value).parts):
            errors.append(f"{label}: expected a repository-relative path")
            return None
        path = (root / value).resolve()
        if not path.is_relative_to(root):
            errors.append(f"{label}: path escapes the repository")
            return None
        return path

    def file_for(value, label, *, source=False):
        path = path_for(value, label)
        if path is None:
            return None
        if not path.is_file():
            errors.append(f"{label}: missing file {value}")
            return None
        if source and path not in parsed:
            try:
                parsed[path] = ast.parse(path.read_text(encoding="utf-8-sig"), filename=value)
            except (OSError, SyntaxError, UnicodeError) as exc:
                parsed[path] = None
                errors.append(f"{label}: cannot parse Python source: {exc}")
        elif not source and path.suffix == ".json":
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    errors.append(f"{label}: saved JSON must be an object")
            except (OSError, ValueError, UnicodeError) as exc:
                errors.append(f"{label}: cannot read saved JSON: {exc}")
        return path

    def source_list(values, label):
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            errors.append(f"{label}: expected a list of source paths")
            return
        for value in values:
            file_for(value, label, source=True)

    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        return ["manifest: expected an object with schema_version=1"]
    engines, families = manifest.get("engines"), manifest.get("families")
    if not isinstance(engines, dict) or not isinstance(families, list):
        return ["manifest: engines must be an object and families must be a list"]
    for name, engine in engines.items():
        if (not isinstance(engine, dict) or not isinstance(engine.get("role"), str)
                or engine["role"] not in {"estimation", "inference"}):
            errors.append(f"engine {name}: invalid role")
            continue
        source_list(engine.get("sources"), f"engine {name}")

    seen: set[str] = set()
    for family in families:
        if not isinstance(family, dict):
            errors.append("family: expected an object")
            continue
        name = family.get("id")
        if not isinstance(name, str) or not name:
            errors.append("family: missing id")
            continue
        if name in seen:
            errors.append(f"{name}: duplicate family id")
        seen.add(name)
        for key in ("title", "target"):
            if not isinstance(family.get(key), str) or not family[key]:
                errors.append(f"{name}: missing {key}")
        if not isinstance(family.get("status"), str) or family["status"] not in STATUSES:
            errors.append(f"{name}: invalid status")
        if (not isinstance(family.get("output_class"), str)
                or family["output_class"] not in OUTPUT_CLASSES):
            errors.append(f"{name}: invalid output_class")
        file_for(family.get("entrypoint"), f"{name} entrypoint", source=True)
        source_list(family.get("estimation_sources"), f"{name} estimation sources")
        for role in ("estimation", "inference"):
            key = family.get(f"{role}_engine")
            engine = engines.get(key) if isinstance(key, str) else None
            if not isinstance(engine, dict) or engine.get("role") != role:
                errors.append(f"{name}: unknown {role} engine {key!r}")
        generator = family.get("generator")
        if generator is None:
            if family.get("output_class") != "exact_calculation":
                errors.append(f"{name}: sampled family needs a generator reference")
        elif not isinstance(generator, str) or ":" not in generator:
            errors.append(f"{name}: generator must be path.py:symbol")
        else:
            source, symbol = generator.rsplit(":", 1)
            path = file_for(source, f"{name} generator", source=True)
            tree = parsed.get(path)
            if tree is not None and not any(
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                and node.name == symbol for node in tree.body
            ):
                errors.append(f"{name}: missing generator symbol {symbol!r} in {source}")
        if family.get("output_class") == "exact_calculation":
            if generator is not None or family.get("inference_engine") != "none":
                errors.append(f"{name}: exact calculations must have no generator or sampling inference")
        settings = family.get("settings_source")
        if settings is not None:
            file_for(settings, f"{name} settings")
        elif not family.get("notes"):
            errors.append(f"{name}: missing saved settings must be explained in notes")
        output = path_for(family.get("output_directory"), f"{name} output")
        if output is not None and not output.is_dir():
            errors.append(f"{name}: missing output directory {family['output_directory']}")
        artifacts = family.get("artifacts")
        if not isinstance(artifacts, list) or not artifacts:
            errors.append(f"{name}: expected at least one saved artifact")
        elif output is not None:
            for artifact in artifacts:
                relative = path_for(artifact, f"{name} artifact")
                if relative is not None:
                    file_for((output.relative_to(root) / artifact).as_posix(), f"{name} artifact")
        baseline_fields = {"baseline_output_directory", "baseline_settings_source"}
        if baseline_fields & family.keys():
            if not baseline_fields <= family.keys():
                errors.append(f"{name}: baseline output and settings fields must appear together")
            baseline = path_for(family.get("baseline_output_directory"), f"{name} baseline output")
            if baseline is not None and not baseline.is_dir():
                errors.append(f"{name}: missing baseline output directory")
            settings = family.get("baseline_settings_source")
            if settings is not None:
                file_for(settings, f"{name} baseline settings")
            elif not family.get("notes"):
                errors.append(f"{name}: missing baseline settings must be explained in notes")
        for field in ("verification_report", "execution_receipt"):
            if field in family:
                file_for(family[field], f"{name} {field}")
    latest = manifest.get("latest_run")
    if "latest_run" in manifest:
        if not isinstance(latest, dict):
            errors.append("latest_run: expected an object")
        else:
            if not isinstance(latest.get("id"), str) or not latest["id"]:
                errors.append("latest_run: missing id")
            if latest.get("status") != "verified":
                errors.append("latest_run: status must be verified")
            if latest.get("family_count") != len(families):
                errors.append("latest_run: family_count must match the inventory")
            directory = path_for(latest.get("bundle_directory"), "latest_run bundle")
            if directory is not None and not directory.is_dir():
                errors.append("latest_run: missing bundle directory")
            for field in ("run_manifest", "verification_report"):
                file_for(latest.get(field), f"latest_run {field}")
            snapshots = latest.get("source_snapshots", {})
            if not isinstance(snapshots, dict):
                errors.append("latest_run: source_snapshots must be an object")
            else:
                for variant, snapshot in snapshots.items():
                    label = f"latest_run snapshot {variant}"
                    if not isinstance(snapshot, dict):
                        errors.append(f"{label}: expected an object")
                        continue
                    for field in ("sources", "archive"):
                        file_for(snapshot.get(field), f"{label} {field}")
                    digest = snapshot.get("sha256")
                    if (not isinstance(digest, str) or len(digest) != 64
                            or any(character not in "0123456789abcdef" for character in digest)):
                        errors.append(f"{label}: expected a lowercase SHA256 digest")
    return errors


def render_inventory(manifest: dict) -> str:
    """Show the scientific and code pipeline for every registered family."""
    families = manifest["families"]
    lines = [f"Simulation inventory: {len(families)} families", manifest["scope"], ""]
    latest = manifest.get("latest_run")
    if latest:
        lines.extend([
            f"Latest run: {latest['id']} ({latest['status']}; {latest['family_count']} families)",
            f"  Verification: {latest['verification_report']}",
            f"  Run manifest: {latest['run_manifest']}", "",
        ])
    for family in families:
        lines.extend([
            f"[{family['status']}] {family['id']} — {family['title']}",
            f"  Target: {family['target']}",
            f"  Entry: {family['entrypoint']}",
            f"  Data: {family['generator'] or 'exact calculation; no sampled trajectories'}",
            f"  Estimation: {family['estimation_engine']} via {', '.join(family['estimation_sources'])}",
            f"  Inference: {family['inference_engine']} | Output: {family['output_class']}",
            f"  Settings: {family['settings_source'] or 'not recorded in a saved manifest'}",
            f"  Results: {family['output_directory']}/ ({', '.join(family['artifacts'])})",
        ])
        if "baseline_output_directory" in family:
            lines.append(f"  Baseline results: {family['baseline_output_directory']}/")
            lines.append(f"  Baseline settings: {family.get('baseline_settings_source') or 'not recorded in a saved manifest'}")
        if family.get("verification_report"):
            lines.append(f"  Verification: {family['verification_report']}")
        if family.get("execution_receipt"):
            lines.append(f"  Execution: {family['execution_receipt']}")
        if family.get("notes"):
            lines.append(f"  Note: {family['notes']}")
        lines.append("")
    lines.append("Engine definitions:")
    for name, engine in manifest["engines"].items():
        sources = f" [{', '.join(engine['sources'])}]" if engine["sources"] else ""
        lines.append(f"  {name}: {engine['description']}{sources}")
    lines.extend(["", manifest["provenance"]])
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify references without running or importing studies.")
    parser.add_argument("--details", action="store_true", help="Show each generator, target, adapter and saved artifact.")
    args = parser.parse_args(argv)
    try:
        manifest = load_manifest()
    except (OSError, ValueError) as exc:
        print(f"Cannot read simulation manifest: {exc}")
        return 1
    if args.check:
        errors = check_manifest(manifest)
        if errors:
            print("Simulation manifest check failed:")
            for error in errors:
                print(f"  - {error}")
            return 1
        print(f"OK: {len(manifest['families'])} families; source references, saved settings, and selected artifacts exist.")
        print("Read-only check; no study was run and no historical source hashes were compared.")
    elif args.details:
        print(render_inventory(manifest))
    else:
        print(f"Simulation inventory: {len(manifest['families'])} families")
        print(f"{'Family':29} {'Status':11} {'Estimation':26} Inference")
        for family in manifest["families"]:
            print(f"{family['id']:29} {family['status']:11} "
                  f"{family['estimation_engine']:26} {family['inference_engine']}")
        print("\nUse --details for targets, generators, settings and results; --check validates references.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
