"""Recompute the recorded exact ladder tables into a new output directory.

This script runs deterministic oracle moment calculations, never Monte Carlo.
Configurations and row order come from the saved design evidence, not defaults.
Example: python /tmp/rerun_exact_ladder.py --source-root /path/to/snapshot --out /path/to/new/output
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, fields
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys


SAVED_DIRECTORY = Path("simulation_study/output/efficiency_ladder_design_20261020")
TABLES = ("oracle_design.csv", "rho_design_comparison.csv")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_table(path):
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        return list(reader.fieldnames), list(reader)


def summary_row(scenario, result, role=None):
    row = {"scenario": scenario, **result["config"],
           "theta": result["theta"], "efficient_variance": result["efficient_variance"]}
    if role is not None:
        row = {"role": role, **row}
    for method, value in result["variances"].items():
        row[f"{method}_variance"] = value
    for method, value in result["variance_ratios_to_bound"].items():
        row[f"{method}_ratio_to_bound"] = value
    gram = result["term_gram"]
    row.update(
        imbalance_norm_squared=gram[0][0], prefix_norm_squared=gram[1][1],
        future_norm_squared=gram[2][2], prefix_future_inner_product=gram[1][2],
        pre_start_future_gap=result["pre_start_future_gap"],
        pre_start_future_fraction=(result["pre_start_future_gap"] / gram[2][2]
                                   if gram[2][2] > 0 else None),
        oracle_prefix_lambda_unconstrained=result["prefix_calibration"]["raw_lambda"],
        oracle_prefix_lambda_clipped=result["prefix_calibration"]["clipped_lambda"],
    )
    bound = result["efficient_variance"]
    for label in ("unconstrained", "clipped"):
        row[f"oracle_calibrated_{label}_ratio"] = (
            (bound + result["prefix_calibration"][f"{label}_gap"]) / bound
            if bound > 0 else None
        )
    for key in ("second_moment_multiplier", "fourth_moment_multiplier",
                "terminal_state_second_moment", "terminal_state_fourth_moment"):
        row[key] = result[key]
    return row


def compare_table(recorded, fresh):
    differences = []
    max_absolute = 0.0
    for index, (old, new) in enumerate(zip(recorded, fresh), start=1):
        for key, previous in old.items():
            value = new[key]
            if previous == "" and value is None:
                continue
            if isinstance(value, str):
                same = previous == value
            else:
                old_number = float(previous)
                delta = abs(old_number - value)
                max_absolute = max(max_absolute, delta)
                same = math.isclose(old_number, value, rel_tol=1e-10, abs_tol=1e-10)
            if not same:
                differences.append({"row": index, "column": key, "saved": previous, "fresh": value})
    return {"rows": len(fresh), "maximum_absolute_numeric_difference": max_absolute,
            "tolerance": {"relative": 1e-10, "absolute": 1e-10},
            "differences_outside_tolerance": differences}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    root, out = args.source_root.resolve(), args.out.resolve()
    saved = root / SAVED_DIRECTORY
    if out.exists():
        parser.error("--out must be a new directory; saved results are never overwritten")
    if out == saved or saved in out.parents:
        parser.error("--out must not be inside the saved design directory")
    sys.path.insert(0, str(root))
    from simulation_study.efficiency_ladder_design import LadderConfig, exact_ladder_diagnostics

    record_path = saved / "design_record.json"
    recorded = json.loads(record_path.read_text(encoding="utf-8"))
    names = [field.name for field in fields(LadderConfig)]
    outputs, comparisons, computed, results = {}, {}, {}, {}
    for filename in TABLES:
        columns, old_rows = read_table(saved / filename)
        rows = []
        for old in old_rows:
            config = {key: int(old[key]) if key in {"horizon", "start"} else float(old[key])
                      for key in names}
            cfg = LadderConfig(**config)
            if filename == "oracle_design.csv":
                if recorded["results"][old["scenario"]]["config"] != asdict(cfg):
                    raise ValueError(f"Saved JSON/CSV configuration mismatch for {old['scenario']}")
            key = tuple(config.items())
            if key not in computed:
                computed[key] = exact_ladder_diagnostics(cfg)
            result = computed[key]
            row = summary_row(old["scenario"], result, old.get("role"))
            if set(row) != set(columns):
                raise ValueError(f"Unexpected saved table columns for {filename}")
            rows.append(row)
            if filename == "oracle_design.csv":
                results[old["scenario"]] = result
        outputs[filename] = (columns, rows)
        comparisons[filename] = compare_table(old_rows, rows)

    out.mkdir(parents=True, exist_ok=False)
    for filename, (columns, rows) in outputs.items():
        with (out / filename).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
    source = root / "simulation_study/efficiency_ladder_design.py"
    helper = Path(__file__).resolve()
    fresh_record = {key: value for key, value in recorded.items()
                    if key not in {"created_utc", "status", "sources", "results", "output_files"}}
    fresh_record.update(
        created_utc=datetime.now(timezone.utc).isoformat(),
        status="Complete deterministic rerun of the recorded exact design; no Monte Carlo or fitted-estimator run",
        command=sys.argv,
        source_root=str(root),
        sources=[{"name": "simulation_study/efficiency_ladder_design.py", "sha256": digest(source)},
                 {"name": str(helper), "sha256": digest(helper)}],
        historical_inputs=[{"name": str(SAVED_DIRECTORY / name), "sha256": digest(saved / name)}
                           for name in ("design_record.json", *TABLES)],
        results=results,
        exact_configurations_computed=len(computed),
        comparison_to_saved=comparisons,
        output_files=[*TABLES, "design_record.json"],
        output_hashes={name: digest(out / name) for name in TABLES},
    )
    (out / "design_record.json").write_text(json.dumps(fresh_record, indent=2, allow_nan=False) + "\n",
                                          encoding="utf-8")
    print(json.dumps({"output": str(out), "exact_configurations_computed": len(computed),
                      "comparison_to_saved": comparisons}, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
