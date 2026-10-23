"""Render pooled complete-utility tables and same-fit curves from aggregates.

Only numerical/schema formatting primitives are shared with render_recursive;
its provenance checks, labels, captions, and renderer are never called. Neither
renderer accepts participant records or edits the manuscript.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
import math

import pandas as pd

from .render_recursive import (
    COUNTS, DIRECTIONS, DIRECTION_LABELS, ESTIMATE_COLUMNS, METHODS, OUTCOMES,
    OUTCOME_LABELS, PHASES, PHASE_LABELS, PLOT_COLUMNS, SIGNED_DIRECTIONS,
    _cell, _number, _validate_frame,
)


FITTING_METHOD = "pooled_complete_utility"
METHOD_LABELS = {
    "direct": "Direct score",
    "plain": "Pooled complete-utility augmentation",
    "unit_prefix": "Pooled complete-utility augmentation + C",
    "past_score_post_f": "Pooled complete-utility augmentation + C + post-start F",
}
PLOT_SPECS = (
    ("1", "plain", "opened", "Prior app opening, pooled augmented", -.04,
     "black, mark=*, mark options={solid, fill=black, draw=black}, solid"),
    ("0", "plain", "not_opened", "No prior app opening, pooled augmented", .04,
     "black!60, mark=square*, mark options={solid, fill=white, draw=black!60}, dashed"),
    ("1", "direct", "direct_opened", "Prior app opening, direct", -.12,
     "black!35, only marks, mark=o, mark options={solid, fill=white, draw=black!35}"),
    ("0", "direct", "direct_not_opened", "No prior app opening, direct", .12,
     "black!45, only marks, mark=square, mark options={solid, fill=white, draw=black!45}"),
)
NOTES = """Pooled complete-utility LowSalt4Life paper inputs

The main table reports the pooled complete-utility augmented reference and direct
score. The supporting comparison reports that same augmentation, +past-score C,
and +C+post-start F. A lower SE in a supporting cell does not replace the main
reference estimator or establish a universal precision ordering. SE ratios use
uncorrected pooled augmentation as their denominator, not an efficiency bound.
The post-start controls do not claim full efficiency for a random-start ratio.

The Q models pool start/future-visit pairs with the complete utility U_s as the
response. They retain the established pooled feature specification. C and F use
the same outer Q fits and participant folds; F learning uses inner-held-out Q
contrasts. No models are refitted within prior-engagement strata. Table and
Figure 2 summaries use exactly the same held-out per-start contributions.

Engagement is the average of observed app-opening outcomes from the start through
recorded follow-up, not daily engagement or all app-use events. Missing outcomes
are not zeros. Regressing complete U_s avoids removing a prefix divided by a
future observation count; observation/stopping identification assumptions remain.
SBP is the fixed participant terminal utility (baseline SBP - final SBP)/10 at
every start, positive for improvement. Its derivative units are 10 mmHg
improvement per unit log-odds tilt. No fitted global endpoint residualization is
used. Both outcomes retain matched fixed App + JITAI participants and starts.

Supplied visit order is assumed chronological. The previous visit's engagement
outcome and observed/missing status are assumed finalized before the next
assignment; calendar-day dates cannot verify this. Pointwise 95% Wald intervals
use participant phase-ratio SEs, including zero-start participants in the full
cohort. Prior-engagement 0/1 curves use separate conditional start denominators;
missing-prior starts remain in source CSVs, outside those two displayed strata.

Signed directions are raw policy derivatives, not subgroup effects or movement/
KL-standardized ratios. The structural-zero logged-policy direction is excluded
from printed tables. Paper source CSVs preserve the four core complete-utility
methods; broader calibration, restricted-F, and legacy-tail diagnostics remain
in the outcome analysis CSVs. Engagement is printed to four decimal places;
SBP and SE ratios use two. CSVs retain full numerical precision.

Unsupported, synthetic, absent, and zero-variance cells are labeled visibly and
omitted from plotted intervals, never replaced by zero-width intervals. The .dat
participant count is the number with starts in that phase/stratum; source CSVs
also retain the full inference-cohort count. Dark Figure 2 curves use pooled
augmentation and lighter points use direct score, with the established styling.

These files are review inputs, not automatically inserted paper results. Review
locally before sharing. No participant records, IDs, individual contributions,
fitted models, private paths, or private input fingerprints are exported.
"""


def _primary_frame(value: object, outcome: str, *, curve: bool) -> pd.DataFrame:
    if not isinstance(value, pd.DataFrame) or not {"family", "estimator"}.issubset(value.columns):
        raise ValueError("Pooled renderer requires an aggregate estimate dataframe")
    selected = value.loc[value["family"].eq("full_utility") & value["estimator"].isin(METHODS)]
    return _validate_frame(selected, outcome, curve=curve)


def _validated_results(results: Mapping[str, dict]) -> tuple[dict, dict, pd.DataFrame, pd.DataFrame, bool]:
    if not results or not set(results).issubset(OUTCOMES):
        raise ValueError("Select engagement, SBP, or both aggregate outcomes")
    full, strata = [], []
    for outcome in OUTCOMES:
        if outcome not in results:
            continue
        result = results[outcome]
        if result.get("metadata", {}).get("fitting_method") != FITTING_METHOD:
            raise ValueError("Pooled renderer requires pooled complete-utility provenance")
        full.append(_primary_frame(result.get("estimates"), outcome, curve=False))
        strata.append(_primary_frame(result.get("curve_estimates"), outcome, curve=True))
    full = pd.concat(full, ignore_index=True)
    strata = pd.concat(strata, ignore_index=True)
    if full.empty or full["n_participants"].nunique() != 1:
        raise ValueError("Pooled outcomes must retain a common participant count")
    if not strata.empty and (strata["n_participants"].nunique() != 1
                            or strata["n_participants"].iloc[0] != full["n_participants"].iloc[0]):
        raise ValueError("Marginal and conditional aggregates have different participant cohorts")
    if (full.loc[full["direction"].eq("current_policy"), "estimate"].dropna().abs() > 1e-12).any():
        raise ValueError("The omitted fixed-arm logged-policy direction must be structurally zero")
    synthetic = bool(full["status"].eq("synthetic_smoke_only").any())
    lookup = {(r["outcome"], r["phase"], r["direction"], r["estimator"]): r for r in full.to_dict("records")}
    curve_lookup = {(r["outcome"], r["phase"], r["direction"], r["estimator"], r["prior_engagement"]): r
                    for r in strata.to_dict("records")}
    for outcome in results:
        for phase in PHASES:
            group = full.loc[full["outcome"].eq(outcome) & full["phase"].eq(phase)]
            if group.empty and synthetic:
                continue
            if group.empty or any(group[c].nunique() != 1 for c in COUNTS):
                raise ValueError("Compared pooled methods or directions have different starts")
            for direction in DIRECTIONS:
                base = lookup.get((outcome, phase, direction, "plain"))
                for method in METHODS:
                    row = lookup.get((outcome, phase, direction, method))
                    if row is None or base is None:
                        if synthetic:
                            continue
                        raise ValueError("A required pooled aggregate row is missing")
                    if math.isfinite(float(base["se"])) and base["se"] > 0 and math.isfinite(float(row["se"])):
                        expected = row["se"] / base["se"]
                        if (not math.isclose(float(row["se_ratio_vs_plain"]), expected, rel_tol=1e-10, abs_tol=1e-12)
                                or not math.isclose(float(row["variance_ratio_vs_plain"]), expected**2, rel_tol=1e-10, abs_tol=1e-12)):
                            raise ValueError("Pooled SE ratios disagree with their source standard errors")
                    cells = [curve_lookup.get((outcome, phase, direction, method, prior)) for prior in ("0", "1", "missing")]
                    if not all(cell is not None for cell in cells):
                        if synthetic:
                            continue
                        raise ValueError("A required pooled conditional aggregate is missing")
                    if sum(cell["n_starts"] for cell in cells) != row["n_starts"]:
                        raise ValueError("Prior-engagement strata do not partition the marginal starts")
                    positive = [cell for cell in cells if cell["n_starts"] > 0]
                    if row["n_starts"] > 0 and positive:
                        average = sum(cell["n_starts"] * cell["estimate"] for cell in positive) / row["n_starts"]
                        if not math.isclose(average, row["estimate"], rel_tol=1e-10, abs_tol=1e-10):
                            raise ValueError("Conditional estimates do not reproduce the same-fit marginal mean")
    for _, group in strata.groupby(["outcome", "phase", "prior_engagement"], sort=False):
        if any(group[c].nunique() != 1 for c in COUNTS):
            raise ValueError("Compared conditional methods have different sample counts")
    if set(results) == set(OUTCOMES):
        for phase in PHASES:
            left = lookup.get(("engagement", phase, "dosage", "plain"))
            right = lookup.get(("sbp", phase, "dosage", "plain"))
            if left is not None and right is not None and any(left[c] != right[c] for c in COUNTS):
                raise ValueError("Pooled outcomes do not use matching cohorts and starts")
    return lookup, curve_lookup, full, strata, synthetic


def _missing_row() -> dict:
    return {**{key: None for key in ESTIMATE_COLUMNS}, "status": "missing_aggregate_row"}


def _table(lookup: dict, outcomes: list[str], table: str, cells: list[dict] | None) -> str:
    width = {"main": 3, "efficiency": 6, "signed": 4}[table]
    lines = [r"\begin{tabular}{" + {"main": "lcc", "efficiency": "lccccc", "signed": "llcc"}[table] + "}", r"\toprule"]
    if table == "main":
        lines += [r"Months & \shortstack{Pooled complete-utility\\augmentation (95\% CI)} & Direct (95\% CI) \\"]
    elif table == "efficiency":
        lines += [r"& \multicolumn{3}{c}{Estimate (SE)} & \multicolumn{2}{c}{SE / pooled augmented SE} \\",
                  r"\cmidrule(lr){2-4}\cmidrule(lr){5-6}",
                  r"Months & Pooled augmented & $+C$ & $+C+F_{\rm post}$ & $+C$ & $+C+F_{\rm post}$ \\"]
    else:
        lines += [r"Direction & Months & Pooled augmented (95\% CI) & Direct (95\% CI) \\"]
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
                                      "direction": direction, "estimator": method, "estimator_label": METHOD_LABELS[method]})
                values = [PHASE_LABELS[phase]]
                if table == "signed":
                    values.insert(0, DIRECTION_LABELS[direction] if pi == 0 else "")
                values += [_cell(row, "estimate_se" if table == "efficiency" else "interval", digits) for row in rows]
                if table == "efficiency":
                    values += [_number(row["se_ratio_vs_plain"], 2) if row["status"] == "ok" else "--" for row in rows[1:]]
                lines.append(" & ".join(values) + r" \\")
    return "\n".join([*lines, r"\bottomrule", r"\end{tabular}", ""])


def write_pooled_outputs(results: Mapping[str, dict], out: Path) -> list[str]:
    """Write 21 aggregate paper inputs for both outcomes; return relative paths."""
    lookup, curves, full, strata, synthetic = _validated_results(results)
    output = Path(out) / "paper"
    if output.exists() and any(output.iterdir()):
        raise ValueError("Pooled paper output directory must be new or empty")
    outcomes = [name for name in OUTCOMES if name in results]
    contents, cells = {}, []
    for table, filename in {"main": "augmented_direct", "efficiency": "efficiency_comparison", "signed": "signed_directions"}.items():
        contents[f"lowsalt4life_table_{filename}.tex"] = _table(lookup, outcomes, table, cells)
        for outcome in outcomes:
            contents[f"lowsalt4life_table_{outcome}_{filename}.tex"] = _table(lookup, [outcome], table, None)
    full["estimator_label"] = full["estimator"].map(METHOD_LABELS)
    strata["estimator_label"] = strata["estimator"].map(METHOD_LABELS)
    contents["all_estimates.csv"] = full.to_csv(index=False)
    contents["all_prior_engagement_estimates.csv"] = strata.to_csv(index=False)
    contents["table_cells.csv"] = pd.DataFrame(cells).to_csv(index=False)
    contents["TABLE_NOTES.txt"] = NOTES + ("\nSYNTHETIC EXECUTION CHECK: these are not study results.\n" if synthetic else "")
    contents["table_captions.tex"] = (
        r"\providecommand{\LowSaltPooledMainCaption}{Fixed App + JITAI dosage derivatives by starting phase, comparing pooled complete-utility augmentation and direct score. Engagement is the observed future-average app-opening utility; SBP is fixed $(\mathrm{baseline\ SBP}-\mathrm{final\ SBP})/10$. Pointwise 95\% intervals use participant phase-ratio SEs under the ordered-availability assumption.}" "\n"
        r"\providecommand{\LowSaltPooledEfficiencyCaption}{Pooled complete-utility augmentation, plus past-score $C$, and plus $C$ and post-start future-score $F$, sharing Q fits and participant folds. Entries give estimates (phase-ratio SEs) and SE ratios to uncorrected pooled augmentation. Engagement uses its complete recorded future-average utility and SBP its fixed baseline-minus-final utility divided by 10. Previous engagement is assumed available before the next ordered assignment. These are post-start controls, not random-start ratio efficiency-bound estimates; the main reference is not selected by minimum SE.}" "\n"
        r"\providecommand{\LowSaltPooledSignedCaption}{Raw signed-direction derivatives for observed future-average engagement and fixed baseline-minus-final SBP divided by 10. Pooled complete-utility augmentation and direct score use matching phase starts. Intervals use participant phase-ratio SEs under ordered availability; these directions are not subgroup contrasts or standardized ratios.}" "\n"
    )
    if "engagement" in results:
        plot_lines, figure_cells = [r"\providecommand{\LowSaltPooledFigureDataPath}{paper}"], []
        for prior, method, suffix, label, offset, style in PLOT_SPECS:
            filename = f"lowsalt4life_prior_engagement_curve_{suffix}.dat"
            data = [" ".join(PLOT_COLUMNS)]
            for index, phase in enumerate(PHASES, 1):
                row = curves.get(("engagement", phase, "dosage", method, prior), _missing_row())
                figure_cells.append({**row, "phase": phase, "prior_engagement": prior, "estimator": method,
                                     "estimator_label": METHOD_LABELS[method], "plotted": row["status"] == "ok"})
                if row["status"] == "ok":
                    values = (index + offset, index, row["estimate"], row["estimate"] - row["ci_low"],
                              row["ci_high"] - row["estimate"], row["n_starts"], row["n_participants_with_starts"])
                    data.append(" ".join(format(float(value), ".17g") for value in values))
            contents[filename] = "\n".join(data) + "\n"
            plot_lines += [r"\addplot+[", "    " + style + ",", r"    thick,", r"    error bars/.cd,",
                           r"    y dir=both,", r"    y explicit", r"] table[", r"    x=x_value,", r"    y=estimate,",
                           r"    y error plus=ci_high_delta,", r"    y error minus=ci_low_delta",
                           r"] {\LowSaltPooledFigureDataPath/" + filename + "};", r"\addlegendentry{" + label + "}"]
        contents["lowsalt4life_prior_engagement_curve_pgfplots.tex"] = "\n".join(plot_lines) + "\n"
        contents["figure2_cells.csv"] = pd.DataFrame(figure_cells).to_csv(index=False)
        contents["figure2_caption.tex"] = (
            r"\providecommand{\LowSaltPooledFigureCaption}{Fixed App + JITAI dosage derivatives for the observed future-average app-opening utility, by prior engagement and starting phase. Dark curves are pooled complete-utility augmentation; lighter jittered points are direct score, grouped from the same held-out contributions and Q fits without stratum refitting. Bars are participant phase-ratio 95\% Wald intervals with stratum-specific start denominators and the full participant cohort. Prior engagement is assumed finalized before the next ordered assignment; dates do not verify timing. Missing-prior starts form neither displayed stratum. Unsupported or synthetic cells have no plotted interval; no efficiency-bound claim is made.}" "\n"
        )
    output.mkdir(parents=True, exist_ok=True)
    for name, content in contents.items():
        (output / name).write_text(content, encoding="utf-8", newline="\n")
    return sorted("paper/" + name for name in contents)


def render_pooled_csvs(sources: Mapping[str, Mapping[str, object]], out: Path) -> list[str]:
    """Render explicitly selected aggregate CSVs with supplied pooled provenance."""
    results = {}
    for outcome, source in sources.items():
        results[outcome] = {
            "estimates": pd.read_csv(Path(source["estimates"]), float_precision="round_trip"),
            "curve_estimates": pd.read_csv(Path(source["curve_estimates"]), dtype={"prior_engagement": str}, float_precision="round_trip"),
            "metadata": source["metadata"],
        }
    return write_pooled_outputs(results, out)
