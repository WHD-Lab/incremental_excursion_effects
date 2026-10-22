"""Compare aggregate historical outputs without disclosing rows or input paths."""

from __future__ import annotations

from collections import Counter
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
from pathlib import Path

import numpy as np


_TABLES = (
    "alternative_directions", "direct_score_sensitivity", "main", "message_type",
    "optimized_exploratory", "optimized_message_type", "optimized_standardization",
    "optimized_standardized_estimates", "pjitai_secondary", "primary_compact",
    "sbp_direct", "sbp_dosage", "standardization", "standardized_estimates",
)
HISTORICAL_FILENAMES = tuple(sorted([
    "lowsalt4life_all_estimates.csv", "lowsalt4life_prior_engagement_curve.csv",
    "lowsalt4life_prior_engagement_curve_formatted.csv",
    "lowsalt4life_prior_engagement_curve_pgfplots.tex",
    "lowsalt4life_run_manifest.json",
    *(f"lowsalt4life_prior_engagement_curve_{name}.dat" for name in (
        "opened", "not_opened", "direct_opened", "direct_not_opened")),
    *(f"lowsalt4life_table_{name}.{extension}" for name in _TABLES
      for extension in ("csv", "tex")),
]))
_PRIVATE_MANIFEST_KEYS = {"input_file", "input_path", "input_path_note"}
_DISPLAY_COLUMN = "Estimate (95% CI)"
DISPLAY_COMPATIBLE_FILENAMES = tuple(
    f"lowsalt4life_table_{name}.csv" for name in _TABLES
    if name not in {"alternative_directions", "pjitai_secondary", "primary_compact", "sbp_dosage"}
)


def _count_column(column: str) -> bool:
    normalized = column.strip().casefold().replace(" ", "_")
    return normalized.startswith("n_") or normalized in {
        "n", "decision_points", "participants", "phase_index",
    }


def _read_csv(raw: bytes) -> tuple[list[str], np.ndarray]:
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("invalid CSV shape")
    return rows[0], np.asarray(rows[1:], dtype=object).reshape(-1, len(rows[0]))


def _csv_comparison(
    expected: bytes, actual: bytes, rtol: float, atol: float, *, filename: str | None = None,
) -> dict:
    columns, left = _read_csv(expected)
    actual_columns, right = _read_csv(actual)
    result = {"rows": int(left.shape[0]), "columns": len(columns),
              "actual_rows": int(right.shape[0]), "actual_columns": len(actual_columns)}
    if len(set(columns)) != len(columns) or len(set(actual_columns)) != len(actual_columns):
        return {**result, "status": "mismatch", "reason": "duplicate_columns"}
    # A historical writer added this redundant display field after the saved
    # broad CSVs were generated. Accept only that documented appended field.
    if (filename in DISPLAY_COMPATIBLE_FILENAMES and _DISPLAY_COLUMN not in columns
            and actual_columns == [*columns, _DISPLAY_COLUMN]
            and left.shape[0] == right.shape[0]
            and "Estimate" in columns and "95% CI" in columns):
        derived = right[:, columns.index("Estimate")] + " " + right[:, columns.index("95% CI")]
        invalid = derived != right[:, -1]
        if np.any(invalid):
            return {**result, "status": "mismatch", "reason": "invalid_added_display_column",
                    "mismatched_columns": [_DISPLAY_COLUMN],
                    "differing_cells": int(np.count_nonzero(invalid))}
        result["validated_added_columns"] = [_DISPLAY_COLUMN]
        actual_columns, right = actual_columns[:-1], right[:, :-1]
    if columns != actual_columns or left.shape != right.shape:
        return {**result, "status": "mismatch", "reason": "shape_or_column_order",
                "missing_columns": [column for column in columns if column not in actual_columns],
                "unexpected_column_count": sum(column not in columns for column in actual_columns)}
    mismatches, numeric_columns = [], []
    max_absolute = max_relative = 0.0
    differing_cells = overflow_discrepancies = 0
    for index, column in enumerate(columns):
        a, b = left[:, index], right[:, index]
        missing_a, missing_b = a == "", b == ""
        if not np.array_equal(missing_a, missing_b):
            mismatches.append(column)
            differing_cells += int(np.count_nonzero(missing_a != missing_b))
            continue
        a, b = a[~missing_a], b[~missing_a]
        try:
            numeric_a = a.astype(float)
        except ValueError:
            unequal = a != b
        else:
            numeric_columns.append(column)
            try:
                numeric_b = b.astype(float)
            except ValueError:
                unequal = np.ones(a.size, dtype=bool)
            else:
                # Nonfinite values must agree, including sign and NaN positions.
                with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
                    unequal = ~np.isclose(numeric_b, numeric_a, rtol=rtol, atol=atol,
                                          equal_nan=True)
                    finite = np.isfinite(numeric_a) & np.isfinite(numeric_b)
                    absolute = np.abs(numeric_a[finite] - numeric_b[finite])
                if _count_column(column):
                    # Decimal preserves even discrepancies below float precision.
                    counts = [(Decimal(x), Decimal(y)) for x, y in zip(a, b)]
                    unequal = np.asarray([
                        not (x.is_finite() and y.is_finite()
                             and x == x.to_integral_value() and y == y.to_integral_value()
                             and x == y) for x, y in counts
                    ], dtype=bool)
                overflow_discrepancies += int(np.count_nonzero(~np.isfinite(absolute)))
                finite_difference = np.isfinite(absolute)
                absolute = absolute[finite_difference]
                if absolute.size:
                    max_absolute = max(max_absolute, float(absolute.max()))
                    denominator = np.maximum(np.abs(numeric_a[finite][finite_difference]), atol)
                    with np.errstate(over="ignore", divide="ignore"):
                        relative = np.divide(absolute, denominator,
                                             out=np.zeros_like(absolute), where=denominator > 0)
                    relative = relative[np.isfinite(relative)]
                    if relative.size:
                        max_relative = max(max_relative, float(relative.max()))
        if np.any(unequal):
            mismatches.append(column)
            differing_cells += int(np.count_nonzero(unequal))
    return {
        **result, "status": "mismatch" if mismatches else "numeric_match",
        "mismatched_columns": mismatches, "differing_cells": differing_cells,
        "numeric_columns": numeric_columns,
        "overflow_discrepancies": overflow_discrepancies,
        "max_finite_absolute_difference": max_absolute,
        "max_finite_relative_difference": max_relative,
    }


def _manifest_comparison(expected: bytes, actual: bytes) -> dict:
    left, right = json.loads(expected), json.loads(actual)
    if not isinstance(left, dict) or not isinstance(right, dict):
        return {"status": "mismatch", "reason": "manifest_must_be_object"}

    def same(a: object, b: object) -> bool:
        if type(a) is not type(b):
            return False
        if isinstance(a, dict):
            return a.keys() == b.keys() and all(same(a[key], b[key]) for key in a)
        if isinstance(a, list):
            return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
        return a == b

    keys = sorted(set(left) - _PRIVATE_MANIFEST_KEYS)
    mismatches = [key for key in keys if key not in right or not same(left[key], right[key])]
    return {
        "status": "mismatch" if mismatches else "manifest_match",
        "mismatched_fields": mismatches, "scientific_fields_checked": len(keys),
    }


def _normalized_text(raw: bytes) -> str:
    return "\n".join(line.rstrip(" \t") for line in
                     raw.decode("utf-8").replace("\r\n", "\n").split("\n")).rstrip("\n")


def verify_replication(
    reproduced: Path, reference: Path, *, rtol: float = 1e-9, atol: float = 1e-10,
) -> dict:
    """Verify all 37 frozen public outputs; ignore additional audit files.

    CSV row/column order and empty-cell patterns are preserved. Counts (``n_*``,
    ``N``, ``Participants``, ``Decision points``) and ``phase_index`` require exact
    integral numeric equality. Other numeric cells use
    ``abs(actual-expected) <= atol + rtol*abs(expected)``; strings match exactly.
    TEX/DAT files match after CRLF/trailing-whitespace normalization.
    Ten named broad CSVs may append only ``Estimate (95% CI)``, validated as
    the exact concatenation of their existing ``Estimate`` and ``95% CI`` cells.
    All original columns still undergo the same verification.
    Every original non-private manifest field must match exactly; additive
    top-level audit/software metadata is allowed. No input file is accessed.
    Returned discrepancies identify files/columns/counts, never cell values.
    """
    if not np.isfinite([rtol, atol]).all() or min(rtol, atol) < 0:
        raise ValueError("rtol and atol must be finite and nonnegative")
    records = []
    reference_hashes, reproduced_hashes = {}, {}
    for name in HISTORICAL_FILENAMES:
        record = {"file": name}
        try:
            expected = (Path(reference) / name).read_bytes()
        except FileNotFoundError:
            records.append({**record, "status": "missing_reference"})
            continue
        except OSError:
            records.append({**record, "status": "unreadable_reference"})
            continue
        reference_hashes[name] = hashlib.sha256(expected).hexdigest()
        try:
            actual = (Path(reproduced) / name).read_bytes()
        except FileNotFoundError:
            records.append({**record, "status": "missing_reproduced"})
            continue
        except OSError:
            records.append({**record, "status": "unreadable_reproduced"})
            continue
        reproduced_hashes[name] = hashlib.sha256(actual).hexdigest()
        exact = actual == expected
        try:
            if name.endswith(".csv"):
                comparison = _csv_comparison(expected, actual, rtol, atol, filename=name)
            elif name.endswith(".json"):
                comparison = _manifest_comparison(expected, actual)
            else:
                matches = _normalized_text(expected) == _normalized_text(actual)
                comparison = {"status": "normalized_text_match" if matches else "mismatch"}
        except (ValueError, UnicodeError, csv.Error, OverflowError, InvalidOperation):
            comparison = {"status": "mismatch", "reason": "invalid_aggregate_format"}
        if exact and comparison["status"] != "mismatch":
            comparison["status"] = "exact_bytes"
        records.append({**record, **comparison, "exact_bytes": exact})
    counts = Counter(record["status"] for record in records)
    matches = {"exact_bytes", "numeric_match", "normalized_text_match", "manifest_match"}
    return {
        "schema_version": 1,
        "status": "matched" if all(row["status"] in matches for row in records) else "mismatch",
        "tolerances": {"rtol": float(rtol), "atol": float(atol)},
        "files": records,
        "summary": {"expected_files": len(HISTORICAL_FILENAMES),
                    "files_checked": len(reproduced_hashes), "status_counts": dict(counts)},
        "source_sha256": reference_hashes, "reproduced_output_sha256": reproduced_hashes,
    }
