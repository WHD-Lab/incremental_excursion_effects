"""Compare eight transcribed paper tables with saved results; never run studies."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time


ROOT = Path(__file__).resolve().parents[4]
BUNDLE = Path(__file__).resolve().parents[1]
NUMBER = re.compile(r"(?<![A-Za-z])[-+]?(?:\d+\.\d+|\d+)(?:[eE][-+]?\d+)?")


def records(directory, filename):
    with (directory / filename).open(newline="") as stream:
        return list(csv.DictReader(stream))


def find(rows, **criteria):
    matches = [row for row in rows if all(str(row[key]) == str(value) for key, value in criteria.items())]
    if len(matches) != 1:
        raise ValueError(f"Expected one row for {criteria}; found {len(matches)}")
    return matches[0]


def val(row, key, factor=1):
    return factor * float(row[key])


def ratio(row):
    return [val(row, key) for key in ("variance_ratio", "variance_ratio_ci_lower", "variance_ratio_ci_upper")]


def reduction(row):
    point, low, high = ratio(row)
    return [100 * (1 - point), 100 * (1 - high), 100 * (1 - low)]


def expected_rows(label, directory):
    if label == "tab:finite-tilt-check":
        row = find(records(directory, "appendix_direction_summary.csv"), direction="type_personalized")
        return [[val(row, key) for key in ("derivative", "d_net", "d_move", "kl_norm")]
                + [val(row, "value_plus") - val(row, "value_zero")]]
    summary = records(directory, "summary.csv")
    paired = records(directory, "paired_comparisons.csv")
    expected = []
    if label in {"tab:core-efficiency-gains", "tab:core-efficiency-coverage"}:
        for scenario in ("small_gap", "prefix_sufficient", "future_correction"):
            for n in (100, 300):
                if label.endswith("gains"):
                    expected.append([n] + reduction(find(paired, scenario=scenario, n=n, estimator="prefix", reference="tail"))
                                    + reduction(find(paired, scenario=scenario, n=n, estimator="full", reference="prefix")))
                else:
                    rows = [find(summary, scenario=scenario, n=n, estimator=method) for method in ("tail", "prefix", "full")]
                    expected.append([n] + [val(row, "coverage", 100) for row in rows]
                                    + [val(rows[2], "empirical_variance_ratio_to_bound")])
    elif label == "tab:core-efficiency-secondary":
        for estimator, reference in (("full_post", "prefix"), ("full", "full_post"),
                                     ("full_restricted_f", "full"), ("prefix_calibrated", "prefix")):
            expected.append(sum((ratio(find(paired, scenario="future_correction", n=n,
                                            estimator=estimator, reference=reference)) for n in (100, 300)), []))
    elif label == "tab:prefix-small-gap":
        for scenario in ("baseline", "strong_carryover"):
            for estimator in ("plain_tail", "current_cv", "prefix_unit", "prefix_calibrated"):
                row = find(summary, scenario=scenario, estimator=estimator)
                values = [val(row, "bias", 1000), val(row, "bias_mcse", 1000),
                          val(row, "mc_sd", 1000), val(row, "coverage", 100)]
                values += [1] if estimator == "plain_tail" else ratio(find(paired, scenario=scenario, estimator=estimator, reference="plain_tail"))
                expected.append(values)
    elif label == "tab:prefix-persistent":
        oracle = records(directory, "oracle_diagnostics.csv")
        for scenario, strength in (("modest", .1), ("moderate", .25), ("strong", .5)):
            row = find(oracle, scenario=scenario)
            values = [strength, val(row, "theta"), 100 * (1 - val(row, "oracle_prefix_variance") / val(row, "oracle_tail_variance"))]
            for estimator in ("current_cv", "prefix_unit", "prefix_calibrated"):
                values += reduction(find(paired, scenario=scenario, estimator=estimator, reference="plain_tail"))
            expected.append(values)
    elif label in {"tab:prefix-noisy", "tab:prefix-noisy-inference"}:
        for strength, code in ((.25, "025"), (.5, "050")):
            for learner in ("current_proxy", "omit_current"):
                for noise, noise_code in ((0., "000"), (.3, "030"), (.6, "060")):
                    scenario = f"b{code}_obs{noise_code}__{learner}"
                    values = [strength, noise]
                    if label == "tab:prefix-noisy":
                        for estimator in ("prefix_unit", "prefix_calibrated"):
                            values += reduction(find(paired, scenario=scenario, estimator=estimator, reference="plain_tail"))
                        values += ratio(find(paired, scenario=scenario, estimator="prefix_calibrated", reference="prefix_unit"))
                    else:
                        for estimator in ("prefix_unit", "prefix_calibrated"):
                            row = find(summary, scenario=scenario, estimator=estimator)
                            values += [val(row, "bias", 1000), val(row, "bias_mcse", 1000)]
                        values += [val(find(summary, scenario=scenario, estimator=method), "coverage", 100)
                                   for method in ("plain_tail", "prefix_unit", "prefix_calibrated")]
                    expected.append(values)
    else:
        raise ValueError(f"Unknown inline table {label}")
    return expected


def displayed_rows(spec):
    text = (ROOT / spec["manuscript"]).read_text()
    after_label = text.split("\\label{" + spec["label"] + "}", 1)[1]
    table = after_label.split("\\begin{tabular}", 1)[1].split("\\end{tabular}", 1)[0]
    if spec["label"] == "tab:finite-tilt-check":
        lines = [line for line in table.splitlines() if line.startswith("Type-personalized &")]
    else:
        body = table.split("\\midrule", 1)[1].split("\\bottomrule", 1)[0]
        lines = [line for line in body.splitlines() if "&" in line]
    return [{"text": line.strip(), "numbers": NUMBER.findall(line)} for line in lines]


def compare(spec, directory):
    actual = displayed_rows(spec)
    expected = expected_rows(spec["label"], directory)
    issues = []
    if len(actual) != len(expected):
        issues.append({"kind": "row_count", "displayed": len(actual), "expected": len(expected)})
    count = 0
    for row_number, (display, values) in enumerate(zip(actual, expected), 1):
        if len(display["numbers"]) != len(values):
            issues.append({"kind": "cell_count", "row": row_number,
                           "displayed": len(display["numbers"]), "expected": len(values), "text": display["text"]})
            continue
        for number, (token, value) in enumerate(zip(display["numbers"], values), 1):
            digits = len(token.split(".", 1)[1]) if "." in token else 0
            rounded = format(value, f".{digits}f")
            count += 1
            # Signed zero at machine precision is displayed as zero in the paper.
            if float(rounded) != float(token):
                issues.append({"kind": "rounded_value", "row": row_number, "number": number,
                               "displayed": token, "from_results": rounded, "unrounded": value,
                               "table_row": display["text"]})
    return {"rows": len(actual), "numeric_cells_checked": count, "matches": not issues, "discrepancies": issues}


def generated_comparison(ref):
    old, new = ROOT / ref["old_path"], ROOT / ref["new_path"]
    result = {"family": ref["family"], "kind": ref["kind"], "file": ref["new_path"],
              "old_file": ref["old_path"], "exists": new.is_file()}
    if not new.is_file():
        return result
    result["bytes_equal"] = hashlib.sha256(old.read_bytes()).digest() == hashlib.sha256(new.read_bytes()).digest()
    if new.suffix == ".tex":
        previous, current = old.read_text(), new.read_text()
        result["text_equal"] = previous == current
        if ref["kind"] == "table":
            extract = lambda text: [float(number) for line in text.splitlines() if "&" in line
                                    for number in NUMBER.findall(line.split("&", 1)[1])]
            old_numbers, new_numbers = extract(previous), extract(current)
            result["numeric_table_tokens_equal"] = old_numbers == new_numbers
            result["numeric_table_token_count"] = len(new_numbers)
            normalize_zero = lambda text: re.sub(r"-0\.0+(?![0-9])", lambda match: match[0][1:], text)
            if not result["text_equal"] and normalize_zero(previous) == normalize_zero(current):
                result["difference_class"] = "signed_zero_formatting_only"
            elif not result["text_equal"] and ref["family"] == "section71_future_path":
                result["difference_class"] = "preexisting_generator_vs_archive_notation_difference"
        elif not result["text_equal"] and ref["family"] == "section71_future_path":
            result["difference_class"] = "preexisting_generator_vs_archive_caption_difference"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait", action="store_true", help="Wait for completed run receipts; never execute studies.")
    args = parser.parse_args()
    mapping = json.loads((BUNDLE / "paper_inputs.json").read_text())
    families = {family["id"]: family for family in mapping["families"]}
    baseline = {spec["label"]: compare(spec, ROOT / families[spec["family"]]["old_output_directory"])
                for spec in mapping["inline_tables"]}
    previous_state = None
    while True:
        pending, tables = set(), []
        for spec in mapping["inline_tables"]:
            family = spec["family"]
            receipt_paths = [BUNDLE / "receipts" / f"{family}.json",
                             BUNDLE / "comparisons" / f"{family}.execution.json"]
            receipts = [json.loads(path.read_text()) for path in receipt_paths if path.exists()]
            receipt = next((item for item in receipts if item.get("status") in {"complete", "completed"}),
                           receipts[0] if receipts else {})
            fresh = None
            if receipt.get("status") in {"complete", "completed"}:
                fresh = compare(spec, ROOT / families[family]["new_output_directory"])
            else:
                pending.add(family)
            old = baseline[spec["label"]]
            tables.append({"label": spec["label"], "family": family, "manuscript": spec["manuscript"],
                           "line": spec["line"], "display_rule": spec["display_rule"], "archived": old,
                           "fresh": fresh,
                           "interpretation": "Preexisting manuscript/archive discrepancy" if not old["matches"]
                           else ("Fresh rerun discrepancy" if fresh is not None and not fresh["matches"]
                                 else "Displayed numbers match" if fresh is not None else "Waiting for fresh output")})
        preexisting = sum(len(table["archived"]["discrepancies"]) for table in tables)
        fresh_count = sum(len(table["fresh"]["discrepancies"]) for table in tables if table["fresh"] is not None)
        generated = [generated_comparison(ref) for ref in mapping["generated_inputs"]]
        missing_generated = [ref["file"] for ref in generated if not ref["exists"]]
        ready = not pending and not missing_generated
        generated_tables_equal = all(ref.get("numeric_table_tokens_equal", False)
                                     for ref in generated if ref["kind"] == "table")
        result = {"schema_version": 1, "checked_at": datetime.now(timezone.utc).isoformat(),
                  "status": "complete" if ready else "pending", "pending_families": sorted(pending),
                  "generated_inputs": generated, "missing_generated_inputs": missing_generated,
                  "all_generated_table_numbers_equal": generated_tables_equal if not missing_generated else None,
                  "inline_tables": tables, "archived_numeric_cells_checked": sum(table["archived"]["numeric_cells_checked"] for table in tables),
                  "fresh_numeric_cells_checked": sum(table["fresh"]["numeric_cells_checked"] for table in tables if table["fresh"] is not None),
                  "preexisting_discrepancy_count": preexisting, "fresh_discrepancy_count": fresh_count,
                  "all_archived_displays_match": preexisting == 0,
                  "all_fresh_inline_displays_match": fresh_count == 0 if ready else None,
                  "all_fresh_displays_match": fresh_count == 0 and generated_tables_equal if ready else None,
                  "section71_rendering_provenance": mapping["section71_rendering_provenance"],
                  "source_files": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                                   for name in ("supplement.tex", "efficiency_benchmarks.tex")},
                  "notes": ["Checks every numeric token in the eight mapped inline tables at its displayed decimal precision, including sample sizes and design-grid labels.",
                            "Percentage-reduction confidence endpoints are reversed when converting variance-ratio intervals.",
                            "Generated TeX table numeric tokens are compared after the first label column, treating signed zero as numerical equality; family reports provide additional detailed comparisons. Narrative numerical prose is not exhaustively validated here.",
                            "Section71 caption/notation changes predate the provenance-only refactor; Section73 standardization may differ literally only as 0.0000 versus -0.0000 for a null net movement.",
                            "Manuscript pointers and transcribed values remain unchanged; no simulation or resampling is run by this helper."]}
        destination = BUNDLE / "comparisons/paper_display.json"
        temporary = destination.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        temporary.replace(destination)
        state = (tuple(sorted(pending)), tuple(missing_generated), preexisting, fresh_count)
        if state != previous_state:
            print(json.dumps({"pending_families": sorted(pending), "preexisting_discrepancies": preexisting,
                              "missing_generated_inputs": missing_generated,
                              "fresh_discrepancies": fresh_count, "archived_numeric_cells_checked": result["archived_numeric_cells_checked"],
                              "fresh_numeric_cells_checked": result["fresh_numeric_cells_checked"]}), flush=True)
            previous_state = state
        if ready or not args.wait:
            return 0
        time.sleep(15)


if __name__ == "__main__":
    raise SystemExit(main())
