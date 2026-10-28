"""Validate completed reruns without importing or executing simulation code."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import difflib
import hashlib
import json
from pathlib import Path
import re
import time

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[4]
BUNDLE = Path(__file__).resolve().parents[1]
FAMILIES = ("section71_future_path", "appendix_utilities_tilts", "efficiency_ladder_exact", "historical_thompson")
ATOL, RTOL = 1e-10, 1e-9
TABLES = {
    "section71_future_path": [
        ("tables/sim_replicates.csv", ["replicate"], 1000),
        ("tables/sim_summary.csv", ["key"], 5),
        ("tables/sim_time_series_summary.csv", ["time"], 100),
    ],
    "appendix_utilities_tilts": [
        ("appendix_utility_summary.csv", ["horizon", "start", "utility", "direction"], 6),
        ("appendix_direction_summary.csv", ["horizon", "start", "utility", "direction"], 10),
        ("appendix_horizon_start_summary.csv", ["horizon", "start"], 6),
        ("appendix_value_curves.csv", ["horizon", "start", "utility", "direction", "epsilon"], 35),
    ],
    "efficiency_ladder_exact": [
        ("oracle_design.csv", ["scenario"], 6),
        ("rho_design_comparison.csv", ["scenario", "rho"], 18),
    ],
    "historical_thompson": [
        ("tables/sim_summary.csv", ["quantity"], 10),
        ("tables/sim_time_series_summary.csv", ["time"], 100),
        ("tables/sim_time_series_replicate_curves.csv", ["replicate", "time", "quantity"], 500000),
    ],
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scalar(value):
    if isinstance(value, np.generic):
        value = value.item()
    return None if isinstance(value, float) and not np.isfinite(value) else value


def tex_numeric_cells(text):
    """Extract displayed numeric table cells, excluding numbers inside prose."""
    values = []
    for line in text.splitlines():
        if "&" not in line:
            continue
        for cell in line.split("&"):
            cell = cell.strip().removesuffix("\\\\").strip()
            if re.fullmatch(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", cell):
                values.append(cell)
    return values


def compare_csv(old, new, filename, keys, expected):
    previous = pd.read_csv(old / filename, float_precision="round_trip")
    actual = pd.read_csv(new / filename, float_precision="round_trip")
    report = {"file": filename, "keys": keys, "old_rows": len(previous), "new_rows": len(actual),
              "expected_rows": expected, "row_count_ok": len(actual) == expected,
              "columns_equal": list(actual.columns) == list(previous.columns),
              "duplicate_keys": int(actual.duplicated(keys).sum()),
              "file_bytes_equal": digest(old / filename) == digest(new / filename)}
    a, b = actual.set_index(keys).sort_index(), previous.set_index(keys).sort_index()
    report["identity_set_equal"] = a.index.equals(b.index)
    if not report["columns_equal"] or not report["identity_set_equal"] or report["duplicate_keys"]:
        return report
    differences, maximum, mismatches = {}, 0.0, 0
    for column in a.columns:
        av, bv = a[column], b[column]
        if pd.api.types.is_numeric_dtype(av) and pd.api.types.is_numeric_dtype(bv):
            x, y = av.to_numpy(float), bv.to_numpy(float)
            finite = np.isfinite(x) & np.isfinite(y)
            delta = np.abs(x[finite] - y[finite])
            maxdiff = float(delta.max()) if len(delta) else 0.0
            maximum = max(maximum, maxdiff)
            # Central finite differences subtract almost equal policy values.
            atol = 5e-9 if "fd_error" in column or column == "finite_difference" else ATOL
            equal = np.isclose(x, y, atol=atol, rtol=RTOL, equal_nan=True)
            bad = np.flatnonzero(~equal)
            mismatches += len(bad)
            if maxdiff or len(bad):
                details = {"max_abs_difference": maxdiff, "different_at_tolerance": len(bad),
                           "absolute_tolerance": atol,
                           "rounded_4_decimal_changes": int(np.sum(np.round(x[finite], 4) != np.round(y[finite], 4)))}
                details["examples"] = [{"key": [scalar(v) for v in (a.index[j] if isinstance(a.index[j], tuple) else (a.index[j],))],
                                        "old": scalar(y[j]), "new": scalar(x[j])} for j in bad[:5]]
                differences[column] = details
        else:
            equal = av.eq(bv) | (av.isna() & bv.isna())
            if not bool(equal.all()):
                count = int((~equal).sum())
                mismatches += count
                differences[column] = {"different_at_tolerance": count}
    report.update(column_differences=differences, maximum_absolute_numeric_difference=maximum,
                  cells_different_at_tolerance=mismatches)
    return report


def settings_and_counts(family, old, new):
    name = "design_record.json" if family == "efficiency_ladder_exact" else "run_manifest.json"
    fresh = json.loads((new / name).read_text())
    historical = json.loads((old / name).read_text()) if (old / name).exists() else None
    checks = {}
    if family == "section71_future_path":
        checks["recorded_config_matches"] = fresh["config"] == historical["config"]
        checks["directions_match"] = fresh["directions"] == historical["directions"]
        reps = pd.read_csv(new / "tables/sim_replicates.csv", float_precision="round_trip")
        summary = pd.read_csv(new / "tables/sim_summary.csv", float_precision="round_trip")
        checks["replicate_ids_1_through_1000"] = sorted(reps.replicate.tolist()) == list(range(1, 1001))
        checks["summaries_recomputed_from_replicates"] = all(
            abs(reps[row.key].mean() - row.mean) <= 5.01e-9
            and abs(reps[row.key].std(ddof=1) - row.mc_sd) <= 5.01e-9 for row in summary.itertuples())
        fd = fresh["finite_difference_check"]
        errors = {key: abs(fd["central_differences"][key] - value)
                  for key, value in fd["recursion_derivatives"].items()}
        checks["finite_difference_errors_below_1e_7"] = max(errors.values()) < 1e-7
        details = {"config": fresh["config"], "directions": fresh["directions"], "finite_difference_errors": errors}
    elif family == "appendix_utilities_tilts":
        checks["recorded_parameters_match"] = fresh["parameters"] == historical["parameters"]
        horizon = pd.read_csv(new / "appendix_horizon_start_summary.csv")
        pairs = sorted(zip(horizon.horizon.tolist(), horizon.start.tolist()))
        checks["horizon_start_grid_complete"] = pairs == sorted(tuple(x) for x in historical["parameters"]["horizons_and_starts"])
        details = {"parameters": fresh["parameters"]}
    elif family == "efficiency_ladder_exact":
        configs = {key: value["config"] for key, value in fresh["results"].items()}
        checks["recorded_main_configs_match"] = configs == {key: value["config"] for key, value in historical["results"].items()}
        checks["eighteen_unique_exact_configs"] = fresh["exact_configurations_computed"] == 18
        details = {"main_configs": configs, "exact_configurations_computed": fresh["exact_configurations_computed"]}
    else:
        expected = {"n": 300, "horizon": 100, "replicates": 1000, "seed": 20260423}
        checks["explicit_fresh_config_matches"] = fresh["config"] == expected
        curves = pd.read_csv(new / "tables/sim_time_series_replicate_curves.csv", float_precision="round_trip")
        checks["replicate_ids_1_through_1000"] = sorted(curves.replicate.unique().tolist()) == list(range(1, 1001))
        checks["times_1_through_100"] = sorted(curves.time.unique().tolist()) == list(range(1, 101))
        checks["five_quantities_per_replicate_time"] = bool((curves.groupby(["replicate", "time"]).size() == 5).all())
        checks["expected_quantities"] = set(curves.quantity) == {"p_pos", "p_neg", "inc_g1", "inc_deploy", "inc_oracle"}
        details = {"config": fresh["config"], "setting_provenance": fresh["setting_provenance"],
                   "original_seed_verified": False,
                   "interpretation": "Fresh explicit seed 20260423 is the historical default; differences alone cannot establish a regression because the original run seed is unknown."}
    hashes = fresh.get("outputs", fresh.get("output_hashes", {}))
    hash_checks = {path: (new / path).is_file() and digest(new / path) == expected for path, expected in hashes.items()}
    return checks, details, hash_checks


def compare_family(family, record, receipt):
    old, new = ROOT / record["previous_output_directory"], ROOT / record["new_output_directory"]
    tables = [compare_csv(old, new, *spec) for spec in TABLES[family]]
    checks, settings, hashes = settings_and_counts(family, old, new)
    paper = []
    for path in sorted(new.rglob("*.tex")):
        relative = path.relative_to(new)
        if (old / relative).is_file():
            current, previous = path.read_text(), (old / relative).read_text()
            old_numbers, new_numbers = tex_numeric_cells(previous), tex_numeric_cells(current)
            paper.append({"file": str(relative), "text_equal": current == previous,
                          "numeric_table_cells_equal": old_numbers == new_numbers if old_numbers or new_numbers else None,
                          "numeric_table_cell_count": len(new_numbers),
                          "diff": list(difflib.unified_diff(previous.splitlines(), current.splitlines(),
                                                           fromfile="old", tofile="new", lineterm=""))[:80]})
    media = {str(path.relative_to(new)): digest(path) == digest(old / path.relative_to(new))
             for path in new.rglob("*.pdf") if (old / path.relative_to(new)).is_file()}
    receipt_hashes = {path: (new / path).is_file() and digest(new / path) == expected
                      for path, expected in receipt.get("outputs", {}).items()}
    complete = all(checks.values()) and all(hashes.values()) and all(receipt_hashes.values()) and all(
        table["row_count_ok"] and table["columns_equal"] and table["identity_set_equal"]
        and table["duplicate_keys"] == 0 for table in tables)
    mismatches = sum(table.get("cells_different_at_tolerance", 0) for table in tables)
    result = {"family": family, "validated_at": datetime.now(timezone.utc).isoformat(),
              "status": "validated" if complete else "validation_failed", "receipt_status": receipt["status"],
              "new_directory": record["new_output_directory"], "historical_directory": record["previous_output_directory"],
              "comparison_tolerance": {"absolute": ATOL, "relative": RTOL, "finite_difference_absolute": 5e-9},
              "completeness_checks": checks, "settings": settings, "run_manifest_outputs_match": hashes,
              "receipt_outputs_match": receipt_hashes,
              "tables": tables, "paper_outputs": paper, "paper_pdf_hashes_equal": media,
              "cells_different_at_tolerance": mismatches,
              "all_paper_tex_unchanged": all(item["text_equal"] for item in paper) if paper else None,
              "all_paper_table_numbers_unchanged": all(item["numeric_table_cells_equal"] for item in paper
                                                       if item["numeric_table_cells_equal"] is not None)
                  if any(item["numeric_table_cells_equal"] is not None for item in paper) else None,
              "notes": ["No simulation was executed by this comparison helper; historical artifacts and frozen source were not modified."]}
    if mismatches and family != "historical_thompson":
        result["status"] = "numerical_differences_require_review"
    elif mismatches:
        result["notes"].append("Historical prototype differences are reported without assuming its original unrecorded seed.")
    destination = BUNDLE / "comparisons" / f"{family}.json"
    temporary = destination.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    temporary.replace(destination)
    print(json.dumps({"family": family, "status": result["status"], "cells_different_at_tolerance": mismatches,
                      "all_paper_tex_unchanged": result["all_paper_tex_unchanged"], "comparison": str(destination)}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("families", nargs="*", choices=FAMILIES)
    parser.add_argument("--wait", action="store_true", help="Wait for receipts; never starts studies.")
    args = parser.parse_args()
    remaining = list(args.families or FAMILIES)
    plan = json.loads((BUNDLE / "plan.json").read_text())
    records = {record["id"]: record for record in plan["families"]}
    while remaining:
        for family in remaining[:]:
            receipt_path = BUNDLE / "receipts" / f"{family}.json"
            if not receipt_path.exists():
                continue
            receipt = json.loads(receipt_path.read_text())
            if receipt["status"] == "completed":
                compare_family(family, records[family], receipt)
                remaining.remove(family)
            elif receipt["status"] == "failed":
                raise RuntimeError(f"{family} execution failed; inspect receipt and log")
        if remaining:
            if not args.wait:
                print(json.dumps({"awaiting_completed_receipts": remaining}), flush=True)
                return 0
            time.sleep(15)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
