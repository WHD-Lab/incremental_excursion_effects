"""Render matched-recursive paper inputs from aggregate estimates only.

The renderer accepts no participant input and never traverses the core's private
audit seams. It writes new paper/ artifacts; it does not edit the manuscript.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
import math

import numpy as np
import pandas as pd


OUTCOMES = ("engagement", "sbp")
OUTCOME_CODES = {"engagement": "longrun_app_open", "sbp": "sbp_improvement_10mmhg"}
OUTCOME_LABELS = {"engagement": "Observed future-average app opening",
                  "sbp": "SBP improvement (10 mmHg units)"}
PHASES = ("month_0_2", "month_3_4", "month_5_6")
PHASE_LABELS = dict(zip(PHASES, ("0--2", "3--4", "5--6")))
DIRECTIONS = ("dosage", "context_reallocation", "prior_engagement", "current_policy")
SIGNED_DIRECTIONS = DIRECTIONS[1:3]
DIRECTION_LABELS = {"dosage": "Dosage", "context_reallocation": "Grocery vs restaurant",
                    "prior_engagement": "Prior engagement", "current_policy": "Logged policy"}
METHODS = ("direct", "plain", "unit_prefix", "past_score_post_f")
METHOD_LABELS = {
    "direct": "Direct score",
    "plain": "Recursive complete-utility augmentation",
    "unit_prefix": "Recursive complete-utility augmentation + C",
    "past_score_post_f": "Recursive complete-utility augmentation + C + post-start F",
}
ESTIMATE_COLUMNS = (
    "family", "phase", "direction", "estimator", "estimate", "se", "ci_low", "ci_high",
    "n_participants", "n_participants_with_starts", "n_starts", "status",
    "se_ratio_vs_plain", "variance_ratio_vs_plain",
)
NUMBERS = ("estimate", "se", "ci_low", "ci_high", "se_ratio_vs_plain", "variance_ratio_vs_plain")
COUNTS = ("n_participants", "n_participants_with_starts", "n_starts")
STATUSES = {"ok", "no_starts", "synthetic_smoke_only", "insufficient_phase_participants",
            "degenerate_zero_variance"}
PLOT_COLUMNS = ("x_value", "phase_index", "estimate", "ci_low_delta", "ci_high_delta",
                "n_decision_points", "n_participants")
PLOT_SPECS = (
    ("1", "plain", "opened", "Prior app opening, recursive augmented", -.04,
     "black, mark=*, mark options={solid, fill=black, draw=black}, solid"),
    ("0", "plain", "not_opened", "No prior app opening, recursive augmented", .04,
     "black!60, mark=square*, mark options={solid, fill=white, draw=black!60}, dashed"),
    ("1", "direct", "direct_opened", "Prior app opening, direct", -.12,
     "black!35, only marks, mark=o, mark options={solid, fill=white, draw=black!35}"),
    ("0", "direct", "direct_not_opened", "No prior app opening, direct", .12,
     "black!45, only marks, mark=square, mark options={solid, fill=white, draw=black!45}"),
)
NOTES = """Matched-recursive LowSalt4Life paper inputs

The primary estimator is recursive complete-utility augmentation, not the earlier
pooled working continuation regression or a selected lowest-SE estimator. At each
ordered visit the backward recursion predicts the same complete terminal utility
for a given start. The +C and +C+post-start-F methods reuse those Q fits and folds.
The predictable feature basis differs from the earlier pooled Q specification;
differences from those earlier outputs do not isolate the effect of recursion.
The controls are post-start controls for phase-pooled random-start ratios; these
methods are not claimed to attain an efficiency bound. SE ratios have uncorrected
recursive augmentation as their denominator and describe estimated precision.

Engagement is the average of observed app-opening outcomes from each start to the
end of recorded follow-up, not daily engagement or all app-use events. Missing
engagement outcomes are not zeros. SBP is one fixed participant terminal utility,
(baseline SBP - final SBP)/10, at every start; positive means improvement. Its
derivative units are 10 mmHg improvement per unit log-odds tilt. No fitted global
endpoint residualization is used. Both outcomes use complete-utility backward
recursion and fixed App + JITAI participants with matched starts and folds.

Visit order is the supplied chronological sequence. The analysis assumes each
previous visit's engagement outcome and observed/missing status are finalized
before the next assignment; calendar-day dates cannot verify this assumption.
Intervals are pointwise participant-level phase-ratio Wald 95% intervals, without
multiplicity adjustment. Signed directions are raw policy derivatives, not
subgroup effects or movement/KL-standardized ratios. The structural-zero logged-
policy direction is omitted from printed tables. Four decimal places are used
for engagement, two for SBP and SE ratios; CSVs retain full precision.

Figure 2 inputs are dosage derivatives by prior engagement 0/1, using base and
direct contributions from the same fitted analysis. Missing-prior starts remain
in the aggregate CSV, but form neither displayed stratum. Unsupported, synthetic,
absent, or zero-variance cells are labeled visibly and omitted from plotted
intervals; a missing interval is never replaced by a zero-width interval.
The .dat participant count is the number with starts in that phase/stratum;
aggregate CSVs additionally retain the full inference-cohort participant count.

These files are review inputs, not automatically inserted paper results. Keep
outputs local until disclosure review. No participant records, contributions,
IDs, fitted models, private input paths, or input fingerprints are exported.
"""


def _number(value: float, digits: int) -> str:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("A formatted numerical cell is not finite")
    if round(number, digits) == 0:
        number = 0.0
    return f"{number:.{digits}f}"


def _unavailable(row: dict, kind: str, digits: int) -> str:
    status = row["status"]
    if status in {"no_starts", "missing_aggregate_row"}:
        return r"\textit{no starts}" if status == "no_starts" else r"\textit{not provided}"
    label = "synthetic" if status == "synthetic_smoke_only" else "no inference"
    estimate = _number(row["estimate"], digits)
    return r"\shortstack{" + estimate + r"\\\scriptsize " + label + "}"


def _cell(row: dict, kind: str, digits: int) -> str:
    if row["status"] != "ok":
        return _unavailable(row, kind, digits)
    estimate = _number(row["estimate"], digits)
    if kind == "interval":
        return "$" + estimate + r"\;[" + _number(row["ci_low"], digits) + ", " + _number(row["ci_high"], digits) + "]$"
    return "$" + estimate + r"\;(" + _number(row["se"], digits) + ")$"


def _validate_frame(value: object, outcome: str, *, curve: bool) -> pd.DataFrame:
    if not isinstance(value, pd.DataFrame):
        raise ValueError("Renderer requires an aggregate estimate dataframe")
    required = set(ESTIMATE_COLUMNS) | ({"prior_engagement"} if curve else set())
    if not required.issubset(value.columns) or set(value.columns) - required - {"outcome", "estimator_label"}:
        raise ValueError("Unexpected aggregate estimate schema")
    # CLI CSVs include a derived display label. Never trust or re-export it;
    # canonical labels are recomputed from the validated estimator code.
    frame = value.drop(columns="estimator_label", errors="ignore").copy()
    if "outcome" in frame and not frame["outcome"].eq(OUTCOME_CODES[outcome]).all():
        raise ValueError("Aggregate outcome does not match the selected outcome")
    frame["outcome"] = outcome
    if not frame["family"].eq("full_utility").all():
        raise ValueError("Recursive paper inputs require the complete-utility family")
    if (not frame["phase"].isin(PHASES).all()
            or not frame["direction"].isin(DIRECTIONS).all()
            or not frame["estimator"].isin(METHODS).all()
            or not frame["status"].isin(STATUSES).all()):
        raise ValueError("Unexpected aggregate category or status")
    keys = ["phase", "direction", "estimator"]
    if curve:
        frame["prior_engagement"] = frame["prior_engagement"].astype(str)
        if not frame["prior_engagement"].isin(("0", "1", "missing")).all():
            raise ValueError("Unexpected prior-engagement stratum")
        keys += ["prior_engagement"]
    if frame.duplicated(keys).any():
        raise ValueError("Duplicate aggregate estimate key")
    for name in (*COUNTS, *NUMBERS):
        frame[name] = pd.to_numeric(frame[name], errors="raise")
    count_array = frame.loc[:, list(COUNTS)].to_numpy(dtype=float)
    if (not np.isfinite(count_array).all() or (count_array < 0).any()
            or (count_array != np.floor(count_array)).any()):
        raise ValueError("Aggregate sample counts must be finite nonnegative integers")
    if ((frame["n_participants_with_starts"] > frame["n_participants"])
            | (frame["n_participants_with_starts"] > frame["n_starts"])).any():
        raise ValueError("Aggregate sample counts are inconsistent")
    if np.isinf(frame.loc[:, list(NUMBERS)].to_numpy(dtype=float)).any():
        raise ValueError("Aggregate numerical fields cannot contain infinity")
    for row in frame.to_dict("records"):
        status = row["status"]
        if status == "no_starts":
            if row["n_starts"] != 0 or any(math.isfinite(float(row[key])) for key in ("estimate", "se", "ci_low", "ci_high")):
                raise ValueError("No-start cells must have no numerical estimate or interval")
        elif not math.isfinite(float(row["estimate"])) or row["n_starts"] <= 0:
            raise ValueError("An observed aggregate estimate is not finite")
        if status in {"ok", "degenerate_zero_variance"}:
            if not all(math.isfinite(float(row[key])) for key in ("se", "ci_low", "ci_high")):
                raise ValueError("An inferential aggregate cell is not finite")
            if row["ci_low"] > row["estimate"] or row["estimate"] > row["ci_high"]:
                raise ValueError("Aggregate confidence bounds do not contain the estimate")
            if row["se"] < 0 or (status == "ok" and row["se"] <= 0):
                raise ValueError("Invalid aggregate standard error")
            if status == "degenerate_zero_variance" and row["se"] != 0:
                raise ValueError("A zero-variance cell must have a zero standard error")
    # Core frames include outcome early; the CLI's CSV schema appends it here.
    # Canonical ordering makes re-rendering exported aggregates byte-for-byte
    # identical to rendering the original in-memory aggregate frames.
    columns = ["family", "outcome", *(name for name in ESTIMATE_COLUMNS if name != "family")]
    if curve:
        columns.append("prior_engagement")
    return frame.loc[:, columns]


def _lookups(results: Mapping[str, dict]) -> tuple[dict, dict, pd.DataFrame, pd.DataFrame, bool]:
    if not results or not set(results).issubset(OUTCOMES):
        raise ValueError("Select engagement, SBP, or both aggregate outcomes")
    estimates, curves = [], []
    for outcome in OUTCOMES:
        if outcome not in results:
            continue
        result = results[outcome]
        if result.get("metadata", {}).get("fitting_method") != "matched_recursive_complete_utility":
            raise ValueError("Renderer requires matched-recursive complete-utility provenance")
        estimates.append(_validate_frame(result.get("estimates"), outcome, curve=False))
        curves.append(_validate_frame(result.get("curve_estimates"), outcome, curve=True))
    full = pd.concat(estimates, ignore_index=True)
    strata = pd.concat(curves, ignore_index=True)
    if full["n_participants"].nunique() != 1 or (not strata.empty and strata["n_participants"].nunique() != 1):
        raise ValueError("Aggregate outcomes do not use a common participant count")
    if not strata.empty and full["n_participants"].iloc[0] != strata["n_participants"].iloc[0]:
        raise ValueError("Figure and marginal aggregates have different participant counts")
    synthetic = bool(full["status"].eq("synthetic_smoke_only").any())
    policy_rows = full.loc[full["direction"].eq("current_policy")]
    if (policy_rows["estimate"].dropna().abs() > 1e-12).any():
        raise ValueError("The omitted fixed-arm logged-policy direction must be structurally zero")
    lookup = {(r["outcome"], r["phase"], r["direction"], r["estimator"]): r
              for r in full.to_dict("records")}
    curve_lookup = {(r["outcome"], r["phase"], r["direction"], r["estimator"], r["prior_engagement"]): r
                    for r in strata.to_dict("records")}
    for outcome in results:
        for phase in PHASES:
            group = full.loc[full["outcome"].eq(outcome) & full["phase"].eq(phase)]
            if group.empty and synthetic:
                continue
            if group.empty or any(group[c].nunique() != 1 for c in COUNTS):
                raise ValueError("Compared methods or directions have different sample counts")
            for direction in DIRECTIONS:
                base = lookup.get((outcome, phase, direction, "plain"))
                for method in METHODS:
                    row = lookup.get((outcome, phase, direction, method))
                    if row is None or base is None:
                        if synthetic:
                            continue
                        raise ValueError("Required recursive aggregate estimate is missing")
                    if math.isfinite(float(base["se"])) and base["se"] > 0 and math.isfinite(float(row["se"])):
                        expected = row["se"] / base["se"]
                        if (not math.isclose(float(row["se_ratio_vs_plain"]), expected, rel_tol=1e-10, abs_tol=1e-12)
                                or not math.isclose(float(row["variance_ratio_vs_plain"]), expected**2, rel_tol=1e-10, abs_tol=1e-12)):
                            raise ValueError("Aggregate SE ratios disagree with the source standard errors")
                    for prior in ("0", "1", "missing"):
                        cell = curve_lookup.get((outcome, phase, direction, method, prior))
                        if cell is None and not synthetic:
                            raise ValueError("Required prior-engagement aggregate estimate is missing")
                    cells = [curve_lookup.get((outcome, phase, direction, method, prior)) for prior in ("0", "1", "missing")]
                    if all(c is not None for c in cells):
                        if sum(c["n_starts"] for c in cells) != row["n_starts"]:
                            raise ValueError("Prior-engagement strata do not partition the marginal starts")
    if set(results) == set(OUTCOMES):
        for phase in PHASES:
            left = lookup.get(("engagement", phase, "dosage", "plain"))
            right = lookup.get(("sbp", phase, "dosage", "plain"))
            if left is not None and right is not None and any(left[c] != right[c] for c in COUNTS):
                raise ValueError("Outcome cohorts or starting decisions differ")
    for _, group in strata.groupby(["outcome", "phase", "prior_engagement"], sort=False):
        if any(group[c].nunique() != 1 for c in COUNTS):
            raise ValueError("Compared prior-engagement methods have different sample counts")
    return lookup, curve_lookup, full, strata, synthetic


def _missing_row() -> dict:
    return {**{key: None for key in ESTIMATE_COLUMNS}, "status": "missing_aggregate_row"}


def _table(lookup: dict, outcomes: list[str], table: str, cells: list[dict] | None) -> str:
    widths = {"main": 3, "efficiency": 6, "signed": 4}
    width = widths[table]
    lines = [r"\begin{tabular}{" + {"main": "lcc", "efficiency": "lccccc", "signed": "llcc"}[table] + "}", r"\toprule"]
    if table == "main":
        lines += [r"Months & \shortstack{Recursive complete-utility\\augmentation (95\% CI)} & Direct (95\% CI) \\"]
    elif table == "efficiency":
        lines += [r"& \multicolumn{3}{c}{Estimate (SE)} & \multicolumn{2}{c}{SE / recursive augmented SE} \\",
                  r"\cmidrule(lr){2-4}\cmidrule(lr){5-6}",
                  r"Months & Recursive augmented & $+C$ & $+C+F_{\rm post}$ & $+C$ & $+C+F_{\rm post}$ \\"]
    else:
        lines += [r"Direction & Months & Recursive augmented (95\% CI) & Direct (95\% CI) \\"]
    lines.append(r"\midrule")
    for oi, outcome in enumerate(outcomes):
        if oi:
            lines.append(r"\midrule")
        lines.append(r"\multicolumn{" + str(width) + r"}{l}{\textit{" + OUTCOME_LABELS[outcome] + r"}} \\")
        digits = 4 if outcome == "engagement" else 2
        directions = SIGNED_DIRECTIONS if table == "signed" else ("dosage",)
        methods = ("plain", "unit_prefix", "past_score_post_f") if table == "efficiency" else ("plain", "direct")
        for direction in directions:
            for pi, phase in enumerate(PHASES):
                rows = []
                for method in methods:
                    row = lookup.get((outcome, phase, direction, method), _missing_row())
                    rows.append(row)
                    if cells is not None:
                        cells.append({**row, "table": table, "outcome": outcome, "phase": phase,
                                      "direction": direction, "estimator": method,
                                      "estimator_label": METHOD_LABELS[method]})
                values = [PHASE_LABELS[phase]]
                if table == "signed":
                    values.insert(0, DIRECTION_LABELS[direction] if pi == 0 else "")
                values += [_cell(row, "estimate_se" if table == "efficiency" else "interval", digits) for row in rows]
                if table == "efficiency":
                    values += [_number(row["se_ratio_vs_plain"], 2) if row["status"] == "ok" else "--" for row in rows[1:]]
                lines.append(" & ".join(values) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", ""]
    return "\n".join(lines)


def write_recursive_outputs(results: Mapping[str, dict], out: Path) -> list[str]:
    """Write allowlisted paper inputs and return their root-relative filenames."""
    lookup, curve_lookup, full, strata, synthetic = _lookups(results)
    output = Path(out) / "paper"
    if output.exists() and any(output.iterdir()):
        raise ValueError("Recursive paper output directory must be new or empty")
    outcomes = [name for name in OUTCOMES if name in results]
    cells: list[dict] = []
    contents = {}
    table_files = {"main": "augmented_direct", "efficiency": "efficiency_comparison", "signed": "signed_directions"}
    for table, filename in table_files.items():
        contents[f"lowsalt4life_table_{filename}.tex"] = _table(lookup, outcomes, table, cells)
        for outcome in outcomes:
            contents[f"lowsalt4life_table_{outcome}_{filename}.tex"] = _table(lookup, [outcome], table, None)
    full["estimator_label"] = full["estimator"].map(METHOD_LABELS)
    strata["estimator_label"] = strata["estimator"].map(METHOD_LABELS)
    contents["all_estimates.csv"] = full.to_csv(index=False)
    contents["all_prior_engagement_estimates.csv"] = strata.to_csv(index=False)
    contents["table_cells.csv"] = pd.DataFrame(cells).to_csv(index=False)
    notes = NOTES + ("\nSYNTHETIC EXECUTION CHECK: these numerical estimates are not study results.\n" if synthetic else "")
    contents["TABLE_NOTES.txt"] = notes
    contents["table_captions.tex"] = (
        r"\providecommand{\LowSaltRecursiveMainCaption}{Fixed App + JITAI dosage derivatives by starting-time phase, comparing recursive complete-utility augmentation with direct score. Engagement uses the observed future-average app-opening utility; SBP uses the fixed terminal utility $(\mathrm{baseline\ SBP}-\mathrm{final\ SBP})/10$. Pointwise intervals use participant-level phase-ratio standard errors. The ordered-visit analysis assumes prior engagement is finalized before the next assignment.}" "\n"
        r"\providecommand{\LowSaltRecursiveEfficiencyCaption}{Matched recursive complete-utility augmentation, plus past-score control $C$, and plus $C$ and post-start future-score control $F$, using shared Q fits and folds. Entries show estimates (participant phase-ratio SEs) and SE ratios to uncorrected recursive augmentation. Both outcomes use complete-utility backward recursion under the ordered-availability assumption. SBP is fixed baseline-minus-final SBP divided by 10. Post-start controls are not claimed to attain the random-start ratio efficiency bound.}" "\n"
        r"\providecommand{\LowSaltRecursiveSignedCaption}{Raw signed-direction derivatives for observed future-average engagement and fixed baseline-minus-final SBP divided by 10. Recursive complete-utility augmentation and direct score use the same phase starts. Intervals use participant-level phase-ratio SEs under the ordered-availability assumption; directions are not subgroup contrasts or standardized ratios.}" "\n"
    )
    figure_cells = []
    if "engagement" in results:
        plot_lines = [r"\providecommand{\LowSaltRecursiveFigureDataPath}{paper}"]
        for prior, method, suffix, label, offset, style in PLOT_SPECS:
            filename = f"lowsalt4life_prior_engagement_curve_{suffix}.dat"
            data = [" ".join(PLOT_COLUMNS)]
            for index, phase in enumerate(PHASES, 1):
                row = curve_lookup.get(("engagement", phase, "dosage", method, prior), _missing_row())
                figure_cells.append({**row, "phase": phase, "prior_engagement": prior, "estimator": method,
                                     "estimator_label": METHOD_LABELS[method], "plotted": row["status"] == "ok"})
                if row["status"] != "ok":
                    continue
                values = (index + offset, index, row["estimate"], row["estimate"] - row["ci_low"],
                          row["ci_high"] - row["estimate"], row["n_starts"], row["n_participants_with_starts"])
                data.append(" ".join(format(float(value), ".17g") for value in values))
            contents[filename] = "\n".join(data) + "\n"
            plot_lines += [r"\addplot+[", "    " + style + ",", r"    thick,", r"    error bars/.cd,",
                           r"    y dir=both,", r"    y explicit", r"] table[", r"    x=x_value,", r"    y=estimate,",
                           r"    y error plus=ci_high_delta,", r"    y error minus=ci_low_delta",
                           r"] {\LowSaltRecursiveFigureDataPath/" + filename + "};",
                           r"\addlegendentry{" + label + "}"]
        contents["lowsalt4life_prior_engagement_curve_pgfplots.tex"] = "\n".join(plot_lines) + "\n"
        contents["figure2_cells.csv"] = pd.DataFrame(figure_cells).to_csv(index=False)
        contents["figure2_caption.tex"] = (
            r"\providecommand{\LowSaltRecursiveFigureCaption}{Fixed App + JITAI dosage derivatives for observed future-average app opening by prior engagement and starting phase. Dark curves show recursive complete-utility augmentation; lighter jittered points show direct score from the same fits and starts. Vertical bars are participant-level phase-ratio 95\% Wald intervals. Prior outcomes are assumed available before the next ordered assignment; dates do not verify that timing. Missing-prior starts form neither displayed stratum. Unsupported or synthetic cells have no plotted interval; these post-start estimates are not claimed efficient.}" "\n"
        )
    output.mkdir(parents=True, exist_ok=True)
    for name, content in contents.items():
        (output / name).write_text(content, encoding="utf-8", newline="\n")
    return sorted("paper/" + name for name in contents)


def render_recursive_csvs(sources: Mapping[str, Mapping[str, object]], out: Path) -> list[str]:
    """Render explicit aggregate CSV paths with required recursive provenance.

    Each outcome maps estimates/curve_estimates to CSV paths and metadata to a
    dict containing fitting_method='matched_recursive_complete_utility'. No
    neighboring files are searched or read.
    """
    results = {}
    for outcome, source in sources.items():
        results[outcome] = {
            "estimates": pd.read_csv(Path(source["estimates"]), float_precision="round_trip"),
            "curve_estimates": pd.read_csv(Path(source["curve_estimates"]), dtype={"prior_engagement": str}, float_precision="round_trip"),
            "metadata": source["metadata"],
        }
    return write_recursive_outputs(results, out)
