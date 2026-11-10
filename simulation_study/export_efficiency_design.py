"""Recompute the two exact efficiency-design tables and their design record."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from . import efficiency_ladder_design as design


def _table_row(scenario: str, result: dict) -> dict:
    """Flatten the exact diagnostics into the retained CSV column order."""
    gram = result["term_gram"]
    future_gap = gram[2][2]
    pre_start = result["pre_start_future_gap"]
    calibration = result["prefix_calibration"]
    bound = result["efficient_variance"]
    row = {
        "scenario": scenario, **result["config"],
        "theta": result["theta"], "efficient_variance": bound,
        **{f"{key}_variance": value for key, value in result["variances"].items()},
        **{f"{key}_ratio_to_bound": value for key, value in result["variance_ratios_to_bound"].items()},
        "imbalance_norm_squared": gram[0][0], "prefix_norm_squared": gram[1][1],
        "future_norm_squared": future_gap, "prefix_future_inner_product": gram[1][2],
        "pre_start_future_gap": pre_start,
        "pre_start_future_fraction": pre_start / future_gap if future_gap > 0 else None,
        "oracle_prefix_lambda_unconstrained": calibration["raw_lambda"],
        "oracle_prefix_lambda_clipped": calibration["clipped_lambda"],
    }
    for label in ("unconstrained", "clipped"):
        calibrated_variance = bound + calibration[f"{label}_gap"]
        row[f"oracle_calibrated_{label}_ratio"] = calibrated_variance / bound if bound > 0 else None
    for key in ("second_moment_multiplier", "fourth_moment_multiplier",
                "terminal_state_second_moment", "terminal_state_fourth_moment"):
        row[key] = result[key]
    return row


def export_design(out: Path) -> None:
    """Write a fresh deterministic run. Publish its completion record last."""
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Choose a new output directory: {out}")
    selected_rows, rho_rows, selected_results = [], [], {}
    for rho in (0.95, 0.98, 0.99):
        groups = (("primary", design.proposed_primary_configs(rho)),
                  ("sensitivity", design.proposed_sensitivity_configs(rho)))
        for role, configs in groups:
            for scenario, config in configs.items():
                result = design.exact_ladder_diagnostics(config)
                row = _table_row(scenario, result)
                rho_rows.append(row)
                if rho == 0.98:
                    selected_rows.append({"role": role, **row})
                    selected_results[scenario] = result

    out.mkdir(parents=True, exist_ok=False)
    output_hashes = {}
    for name, rows in (("oracle_design.csv", selected_rows), ("rho_design_comparison.csv", rho_rows)):
        path = out / name
        with path.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        output_hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()

    record = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": "complete",
        "command": ["python", "-m", "simulation_study.export_efficiency_design", "--out", str(out)],
        "sources": [{"name": f"simulation_study/{path.name}",
                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                    for path in (Path(design.__file__), Path(__file__))],
        "exact_configurations_computed": len(rho_rows),
        "results": selected_results,
        "output_files": [*output_hashes, "design_record.json"],
        "output_hashes": output_hashes,
    }
    (out / "design_record.json").write_text(json.dumps(record, indent=2, allow_nan=False) + "\n",
                                          encoding="utf-8")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New directory for all three reports.")
    args = parser.parse_args(argv)
    try:
        export_design(args.out)
    except FileExistsError as error:
        parser.error(str(error))
    print(f"Wrote exact efficiency-design reports to {args.out}")


if __name__ == "__main__":
    main()
