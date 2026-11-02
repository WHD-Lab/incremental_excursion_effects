#!/usr/bin/env python3
"""Generate LowSalt4Life application tables from a decision-point CSV.

The repository intentionally does not contain real LowSalt4Life data. This
script expects a private CSV named ``engage_distal.csv`` with one row per
eligible decision point. It writes aggregate CSV and LaTeX tables that can be
included in the manuscript after the private analysis is run.

The data contract and estimator calculations live in ``analysis.py``. This
script is the CLI and artifact-writing adapter.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

# Preserve the historical direct-script invocation now that the numerical
# implementation lives in a sibling package. Module invocation is preferred.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from application_lowsalt4life.provenance import source_hashes

import pandas as pd

if __package__:
    from .engagement_audit import load_engagement_audit, write_engagement_audit
    from .analysis import (
        DIRECTION_LABELS,
        DIRECTION_ORDER,
        DIRECT_ESTIMATOR,
        EXPLORATORY_TREATMENT,
        MESSAGE_TYPE_GROCERY,
        MESSAGE_TYPE_RESTAURANT,
        PRIMARY_TREATMENT,
        PRIOR_ENGAGEMENT_ORDER,
        TAIL_ESTIMATOR,
        UTILITY_SPECS,
        make_all_estimates,
        make_prior_engagement_curve_estimates,
        prepare_data,
    )
else:
    from engagement_audit import load_engagement_audit, write_engagement_audit
    from analysis import (
        DIRECTION_LABELS,
        DIRECTION_ORDER,
        DIRECT_ESTIMATOR,
        EXPLORATORY_TREATMENT,
        MESSAGE_TYPE_GROCERY,
        MESSAGE_TYPE_RESTAURANT,
        PRIMARY_TREATMENT,
        PRIOR_ENGAGEMENT_ORDER,
        TAIL_ESTIMATOR,
        UTILITY_SPECS,
        make_all_estimates,
        make_prior_engagement_curve_estimates,
        prepare_data,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("application_lowsalt4life/data/private/engage_distal.csv"),
        help="Private merged decision-point CSV.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("application_lowsalt4life/output"),
        help="Directory for aggregate CSV and LaTeX tables.",
    )
    parser.add_argument(
        "--n-bootstrap",
        type=int,
        default=1000,
        help=(
            "Deprecated compatibility option. Reported intervals use "
            "participant-level Wald standard errors from the asymptotic "
            "linear expansion."
        ),
    )
    parser.add_argument("--seed", type=int, default=20260702)
    parser.add_argument(
        "--audit-only", action="store_true",
        help="Write the local engagement data audit without fitting estimators.",
    )
    parser.add_argument(
        "--policy-reference-probability",
        type=float,
        default=0.8,
        help="Reference probability for the smoothed current-policy direction.",
    )
    parser.add_argument(
        "--policy-smoothing-width",
        type=float,
        default=0.05,
        help=(
            "Ramp width for the smoothed current-policy direction: "
            "clip((prob_sent - reference) / width, -1, 1)."
        ),
    )
    parser.add_argument(
        "--invalid-prob-action",
        choices=["drop", "error"],
        default="drop",
        help=(
            "How to handle rows with prob_sent not strictly between 0 and 1. "
            "Log-odds tilts require local positivity, so the default drops "
            "those rows and records the count in the manifest."
        ),
    )
    return parser.parse_args()


def latex_escape(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text


def fmt_num(value: object, digits: int = 3) -> str:
    if pd.isna(value):
        return "TBD"
    return f"{float(value):.{digits}f}"


def fmt_ratio_ci(
    estimate: object,
    low: object,
    high: object,
    reportable: object,
    digits: int = 3,
) -> str:
    if not bool(reportable):
        return "NR"
    if pd.isna(estimate) or pd.isna(low) or pd.isna(high):
        return "TBD"
    return f"{float(estimate):.{digits}f} ({float(low):.{digits}f}, {float(high):.{digits}f})"


def format_results_for_latex(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["Estimate"] = out["estimate"].map(lambda x: fmt_num(x, 3))
    out["SE"] = out["se"].map(lambda x: fmt_num(x, 3))
    out["95% CI"] = [
        "TBD" if pd.isna(low) or pd.isna(high) else f"({low:.3f}, {high:.3f})"
        for low, high in zip(out["ci_low"], out["ci_high"])
    ]
    out["N"] = out["n_decision_points"].map(
        lambda x: "TBD" if pd.isna(x) else f"{int(x)}"
    )
    out["Participants"] = out["n_participants"].map(
        lambda x: "TBD" if pd.isna(x) else f"{int(x)}"
    )
    out["Treatment"] = out["treatment"]
    out["Phase"] = out["phase_label"]
    out["Estimator"] = out["estimator_label"]
    out["Prior engagement"] = out["prior_engagement_label"]
    out["Direction"] = out["direction_label"]
    out["Utility"] = out["utility_label"]
    out["D net"] = out["d_net"].map(lambda x: fmt_num(x, 3))
    out["D+"] = out["d_pos"].map(lambda x: fmt_num(x, 3))
    out["D-"] = out["d_neg"].map(lambda x: fmt_num(x, 3))
    out["D move"] = out["d_move"].map(lambda x: fmt_num(x, 3))
    out["KL norm"] = out["kl_norm"].map(lambda x: fmt_num(x, 3))
    out["Net ratio"] = [
        fmt_ratio_ci(est, low, high, reportable)
        for est, low, high, reportable in zip(
            out["theta_per_net"],
            out["theta_per_net_ci_low"],
            out["theta_per_net_ci_high"],
            out["theta_per_net_reportable"],
        )
    ]
    out["Move ratio"] = [
        fmt_ratio_ci(est, low, high, reportable)
        for est, low, high, reportable in zip(
            out["theta_per_move"],
            out["theta_per_move_ci_low"],
            out["theta_per_move_ci_high"],
            out["theta_per_move_reportable"],
        )
    ]
    out["KL ratio"] = [
        fmt_ratio_ci(est, low, high, reportable)
        for est, low, high, reportable in zip(
            out["theta_per_kl"],
            out["theta_per_kl_ci_low"],
            out["theta_per_kl_ci_high"],
            out["theta_per_kl_reportable"],
        )
    ]
    out["Message type"] = out["message_type"].replace(
        {
            MESSAGE_TYPE_GROCERY: "Grocery store",
            MESSAGE_TYPE_RESTAURANT: "Restaurant",
        }
    )
    structural_fixed_policy = (
        (out["treatment"] == PRIMARY_TREATMENT)
        & (out["direction"] == "current_policy")
    )
    dash_columns = [
        "Estimate",
        "SE",
        "95% CI",
        "D net",
        "D+",
        "D-",
        "D move",
        "KL norm",
        "Net ratio",
        "Move ratio",
        "KL ratio",
    ]
    out.loc[structural_fixed_policy, dash_columns] = "--"
    return out


def write_latex_table(
    path: Path,
    df: pd.DataFrame,
    columns: list[str],
    alignment: str | None = None,
) -> None:
    if alignment is None:
        alignment = "l" * (len(columns) - 4) + "rrrr"
    if len(alignment) != len(columns):
        raise ValueError("alignment must have one entry per table column")
    lines = [rf"\begin{{tabular}}{{{alignment}}}", r"\hline"]
    lines.append(" & ".join(latex_escape(col) for col in columns) + r" \\")
    lines.append(r"\hline")
    for _, row in df.iterrows():
        lines.append(" & ".join(latex_escape(row[col]) for col in columns) + r" \\")
    lines.append(r"\hline")
    lines.append(r"\end{tabular}")
    path.write_text("\n".join(lines) + "\n")


def write_outputs(estimates: pd.DataFrame, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    estimates.to_csv(out_dir / "lowsalt4life_all_estimates.csv", index=False)

    formatted = format_results_for_latex(estimates)
    formatted["Estimate (95% CI)"] = (
        formatted["Estimate"] + " " + formatted["95% CI"]
    )

    # Stable, manuscript-facing tables. The broader tables below remain useful
    # as aggregate analysis artifacts, but the paper includes only these focused
    # summaries. The pJITAI table is deliberately kept to a fixed shape so that
    # uncertainty-aware estimates can replace the current descriptive intervals
    # without expanding the application section.
    primary_dosage = formatted[
        (formatted["treatment"] == PRIMARY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["utility"] == UTILITY_SPECS[0].name)
        & (formatted["direction"] == "dosage")
    ]
    primary_tail = primary_dosage[
        primary_dosage["estimator"] == TAIL_ESTIMATOR
    ][
        ["phase", "Phase", "Estimate (95% CI)", "N", "Participants"]
    ].rename(
        columns={
            "Estimate (95% CI)": "Tail estimate (95% CI)",
            "N": "Decision points",
        }
    )
    primary_direct = primary_dosage[
        primary_dosage["estimator"] == DIRECT_ESTIMATOR
    ][["phase", "Estimate (95% CI)"]].rename(
        columns={"Estimate (95% CI)": "Direct estimate (95% CI)"}
    )
    primary_compact = primary_tail.merge(
        primary_direct,
        on="phase",
        validate="one_to_one",
    )
    primary_compact.to_csv(
        out_dir / "lowsalt4life_table_primary_compact.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_primary_compact.tex",
        primary_compact,
        [
            "Phase",
            "Tail estimate (95% CI)",
            "Direct estimate (95% CI)",
            "Decision points",
            "Participants",
        ],
        alignment="lrrrr",
    )

    alternative_directions = formatted[
        (formatted["treatment"] == PRIMARY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["utility"] == UTILITY_SPECS[0].name)
        & (formatted["estimator"] == TAIL_ESTIMATOR)
        & (formatted["direction"].isin(["context_reallocation", "prior_engagement"]))
    ].copy()
    alternative_directions = alternative_directions.rename(
        columns={
            "Estimate (95% CI)": "Raw estimate (95% CI)",
            "Move ratio": "Movement ratio (95% CI)",
            "KL ratio": "KL ratio (95% CI)",
        }
    )
    alternative_table = alternative_directions[
        [
            "phase",
            "direction",
            "Phase",
            "Direction",
            "Raw estimate (95% CI)",
            "Movement ratio (95% CI)",
            "KL ratio (95% CI)",
        ]
    ]
    alternative_table.to_csv(
        out_dir / "lowsalt4life_table_alternative_directions.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_alternative_directions.tex",
        alternative_table,
        [
            "Phase",
            "Direction",
            "Raw estimate (95% CI)",
            "Movement ratio (95% CI)",
            "KL ratio (95% CI)",
        ],
        alignment="llrrr",
    )

    sbp_dosage = formatted[
        (formatted["treatment"] == PRIMARY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["utility"] == UTILITY_SPECS[1].name)
        & (formatted["estimator"] == DIRECT_ESTIMATOR)
        & (formatted["direction"] == "dosage")
    ].copy()
    sbp_table = sbp_dosage[
        [
            "phase",
            "direction",
            "Phase",
            "Estimate (95% CI)",
            "N",
            "Participants",
        ]
    ]
    sbp_table.to_csv(
        out_dir / "lowsalt4life_table_sbp_dosage.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_sbp_dosage.tex",
        sbp_table,
        ["Phase", "Estimate (95% CI)", "N", "Participants"],
        alignment="lrrr",
    )

    pjitai_focus = formatted[
        (formatted["treatment"] == EXPLORATORY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["direction"].isin(["dosage", "current_policy"]))
    ]
    pjitai_app = pjitai_focus[
        pjitai_focus["utility"] == UTILITY_SPECS[0].name
    ][
        [
            "phase",
            "direction",
            "Phase",
            "Direction",
            "Estimate (95% CI)",
            "N",
            "Participants",
        ]
    ].rename(columns={"Estimate (95% CI)": "App opening (95% CI)"})
    pjitai_sbp = pjitai_focus[
        pjitai_focus["utility"] == UTILITY_SPECS[1].name
    ][["phase", "direction", "Estimate (95% CI)"]].rename(
        columns={"Estimate (95% CI)": "SBP improvement (95% CI)"}
    )
    pjitai_secondary = pjitai_app.merge(
        pjitai_sbp,
        on=["phase", "direction"],
        validate="one_to_one",
    )
    pjitai_secondary.to_csv(
        out_dir / "lowsalt4life_table_pjitai_secondary.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_pjitai_secondary.tex",
        pjitai_secondary,
        [
            "Phase",
            "Direction",
            "App opening (95% CI)",
            "SBP improvement (95% CI)",
            "N",
            "Participants",
        ],
        alignment="llrrrr",
    )

    primary_main = formatted[
        (formatted["treatment"] == PRIMARY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["utility"] == UTILITY_SPECS[0].name)
        & (formatted["estimator"] == TAIL_ESTIMATOR)
        & (formatted["direction"].isin(DIRECTION_ORDER))
    ]
    primary_main.to_csv(out_dir / "lowsalt4life_table_main.csv", index=False)
    write_latex_table(
        out_dir / "lowsalt4life_table_main.tex",
        primary_main,
        [
            "Phase",
            "Direction",
            "Estimate",
            "SE",
            "95% CI",
            "N",
            "Participants",
        ],
    )

    primary_direct_sensitivity = formatted[
        (formatted["treatment"] == PRIMARY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["utility"] == UTILITY_SPECS[0].name)
        & (formatted["estimator"] == DIRECT_ESTIMATOR)
        & (formatted["direction"].isin(DIRECTION_ORDER))
    ]
    primary_direct_sensitivity.to_csv(
        out_dir / "lowsalt4life_table_direct_score_sensitivity.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_direct_score_sensitivity.tex",
        primary_direct_sensitivity,
        [
            "Phase",
            "Direction",
            "Estimate",
            "SE",
            "95% CI",
            "N",
            "Participants",
        ],
    )

    primary_sbp_direct = formatted[
        (formatted["treatment"] == PRIMARY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["utility"] == UTILITY_SPECS[1].name)
        & (formatted["estimator"] == DIRECT_ESTIMATOR)
        & (formatted["direction"].isin(DIRECTION_ORDER))
    ]
    primary_sbp_direct.to_csv(
        out_dir / "lowsalt4life_table_sbp_direct.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_sbp_direct.tex",
        primary_sbp_direct,
        [
            "Phase",
            "Direction",
            "Estimate",
            "SE",
            "95% CI",
            "N",
            "Participants",
        ],
    )

    primary_standardization = (
        formatted[
            (formatted["treatment"] == PRIMARY_TREATMENT)
            & (formatted["message_type"] == "All")
            & (formatted["utility"] == UTILITY_SPECS[0].name)
            & (formatted["estimator"] == TAIL_ESTIMATOR)
            & (formatted["direction"].isin(DIRECTION_ORDER))
        ]
        .copy()
        .drop_duplicates(["phase", "direction"])
    )
    primary_standardization.to_csv(
        out_dir / "lowsalt4life_table_standardization.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_standardization.tex",
        primary_standardization,
        [
            "Phase",
            "Direction",
            "D net",
            "D+",
            "D-",
            "D move",
            "KL norm",
        ],
    )

    primary_standardized_estimates = formatted[
        (formatted["treatment"] == PRIMARY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["utility"] == UTILITY_SPECS[0].name)
        & (formatted["estimator"] == TAIL_ESTIMATOR)
        & (formatted["direction"].isin(DIRECTION_ORDER))
    ].copy()
    primary_standardized_estimates.to_csv(
        out_dir / "lowsalt4life_table_standardized_estimates.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_standardized_estimates.tex",
        primary_standardized_estimates,
        [
            "Phase",
            "Utility",
            "Direction",
            "Net ratio",
            "Move ratio",
            "KL ratio",
        ],
    )

    primary_message_type = formatted[
        (formatted["treatment"] == PRIMARY_TREATMENT)
        & (formatted["message_type"].isin([MESSAGE_TYPE_GROCERY, MESSAGE_TYPE_RESTAURANT]))
        & (formatted["utility"] == UTILITY_SPECS[0].name)
        & (formatted["estimator"] == TAIL_ESTIMATOR)
        & (formatted["direction"].isin(DIRECTION_ORDER))
    ]
    primary_message_type = primary_message_type.copy()
    primary_message_type["Utility"] = primary_message_type["utility"].replace(
        {
            "longrun_app_open": "App opening",
            "sbp_improvement_10mmhg": "SBP improvement",
        }
    )
    primary_message_type.to_csv(
        out_dir / "lowsalt4life_table_message_type.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_message_type.tex",
        primary_message_type,
        [
            "Phase",
            "Message type",
            "Utility",
            "Direction",
            "Estimate",
            "SE",
            "95% CI",
            "N",
            "Participants",
        ],
    )

    exploratory_main = formatted[
        (formatted["treatment"] == EXPLORATORY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["direction"].isin(DIRECTION_ORDER))
    ]
    exploratory_main.to_csv(
        out_dir / "lowsalt4life_table_optimized_exploratory.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_optimized_exploratory.tex",
        exploratory_main,
        [
            "Phase",
            "Utility",
            "Direction",
            "Estimate",
            "SE",
            "95% CI",
            "N",
            "Participants",
        ],
    )

    exploratory_standardization = (
        formatted[
            (formatted["treatment"] == EXPLORATORY_TREATMENT)
            & (formatted["message_type"] == "All")
            & (formatted["utility"] == UTILITY_SPECS[0].name)
            & (formatted["direction"].isin(DIRECTION_ORDER))
        ]
        .copy()
        .drop_duplicates(["phase", "direction"])
    )
    exploratory_standardization.to_csv(
        out_dir / "lowsalt4life_table_optimized_standardization.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_optimized_standardization.tex",
        exploratory_standardization,
        [
            "Phase",
            "Direction",
            "D net",
            "D+",
            "D-",
            "D move",
            "KL norm",
        ],
    )

    exploratory_standardized_estimates = formatted[
        (formatted["treatment"] == EXPLORATORY_TREATMENT)
        & (formatted["message_type"] == "All")
        & (formatted["direction"].isin(DIRECTION_ORDER))
    ].copy()
    exploratory_standardized_estimates.to_csv(
        out_dir / "lowsalt4life_table_optimized_standardized_estimates.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_optimized_standardized_estimates.tex",
        exploratory_standardized_estimates,
        [
            "Phase",
            "Utility",
            "Direction",
            "Net ratio",
            "Move ratio",
            "KL ratio",
        ],
    )

    exploratory_message_type = formatted[
        (formatted["treatment"] == EXPLORATORY_TREATMENT)
        & (formatted["message_type"].isin([MESSAGE_TYPE_GROCERY, MESSAGE_TYPE_RESTAURANT]))
        & (formatted["direction"].isin(DIRECTION_ORDER))
    ]
    exploratory_message_type = exploratory_message_type.copy()
    exploratory_message_type["Utility"] = exploratory_message_type["utility"].replace(
        {
            "longrun_app_open": "App opening",
            "sbp_improvement_10mmhg": "SBP improvement",
        }
    )
    exploratory_message_type.to_csv(
        out_dir / "lowsalt4life_table_optimized_message_type.csv",
        index=False,
    )
    write_latex_table(
        out_dir / "lowsalt4life_table_optimized_message_type.tex",
        exploratory_message_type,
        [
            "Phase",
            "Message type",
            "Utility",
            "Direction",
            "Estimate",
            "SE",
            "95% CI",
            "N",
            "Participants",
        ],
    )


def plot_number(value: object) -> str:
    if pd.isna(value):
        return "nan"
    return f"{float(value):.8g}"


def write_plot_data(path: Path, rows: pd.DataFrame, x_offset: float = 0.0) -> None:
    columns = [
        "x_value",
        "phase_index",
        "estimate",
        "ci_low_delta",
        "ci_high_delta",
        "n_decision_points",
        "n_participants",
    ]
    lines = [" ".join(columns)]
    for _, row in rows.iterrows():
        estimate = float(row["estimate"])
        ci_low = float(row["ci_low"]) if pd.notna(row["ci_low"]) else float("nan")
        ci_high = float(row["ci_high"]) if pd.notna(row["ci_high"]) else float("nan")
        se = float(row["se"]) if pd.notna(row["se"]) else float("nan")
        if pd.notna(ci_low) and pd.notna(ci_high):
            ci_low_delta = max(0.0, estimate - ci_low)
            ci_high_delta = max(0.0, ci_high - estimate)
        elif pd.notna(se):
            ci_low_delta = 1.96 * se
            ci_high_delta = 1.96 * se
        else:
            ci_low_delta = 0.0
            ci_high_delta = 0.0
        values = {
            "x_value": float(row["phase_index"]) + x_offset,
            "phase_index": int(row["phase_index"]),
            "estimate": estimate,
            "ci_low_delta": ci_low_delta,
            "ci_high_delta": ci_high_delta,
            "n_decision_points": int(row["n_decision_points"]),
            "n_participants": int(row["n_participants"]),
        }
        lines.append(" ".join(plot_number(values[column]) for column in columns))
    path.write_text("\n".join(lines) + "\n")


def write_prior_engagement_curve_outputs(
    curve_estimates: pd.DataFrame, out_dir: Path
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    curve_estimates.to_csv(
        out_dir / "lowsalt4life_prior_engagement_curve.csv",
        index=False,
    )
    formatted = format_results_for_latex(curve_estimates)
    formatted.to_csv(
        out_dir / "lowsalt4life_prior_engagement_curve_formatted.csv",
        index=False,
    )

    plot_specs = [
        {
            "prior_engagement": "opened",
            "estimator": TAIL_ESTIMATOR,
            "file": "lowsalt4life_prior_engagement_curve_opened.dat",
            "label": "Prior app opening, tail",
            "style": "black, mark=*, mark options={solid, fill=black, draw=black}, solid",
            "x_offset": -0.04,
        },
        {
            "prior_engagement": "not_opened",
            "estimator": TAIL_ESTIMATOR,
            "file": "lowsalt4life_prior_engagement_curve_not_opened.dat",
            "label": "No prior app opening, tail",
            "style": "black!60, mark=square*, mark options={solid, fill=white, draw=black!60}, dashed",
            "x_offset": 0.04,
        },
        {
            "prior_engagement": "opened",
            "estimator": DIRECT_ESTIMATOR,
            "file": "lowsalt4life_prior_engagement_curve_direct_opened.dat",
            "label": "Prior app opening, direct",
            "style": "black!35, only marks, mark=o, mark options={solid, fill=white, draw=black!35}",
            "x_offset": -0.12,
        },
        {
            "prior_engagement": "not_opened",
            "estimator": DIRECT_ESTIMATOR,
            "file": "lowsalt4life_prior_engagement_curve_direct_not_opened.dat",
            "label": "No prior app opening, direct",
            "style": "black!45, only marks, mark=square, mark options={solid, fill=white, draw=black!45}",
            "x_offset": 0.12,
        },
    ]
    for spec in plot_specs:
        rows = curve_estimates[
            (curve_estimates["prior_engagement"] == spec["prior_engagement"])
            & (curve_estimates["estimator"] == spec["estimator"])
        ].sort_values("phase_index")
        write_plot_data(out_dir / spec["file"], rows, x_offset=spec["x_offset"])

    lines: list[str] = []
    for spec in plot_specs:
        lines.extend(
            [
                r"\addplot+[",
                f"    {spec['style']},",
                r"    thick,",
                r"    error bars/.cd,",
                r"    y dir=both,",
                r"    y explicit",
                r"] table[",
                r"    x=x_value,",
                r"    y=estimate,",
                r"    y error plus=ci_high_delta,",
                r"    y error minus=ci_low_delta",
                rf"] {{application_lowsalt4life/output/{spec['file']}}};",
                rf"\addlegendentry{{{spec['label']}}}",
            ]
        )
    (out_dir / "lowsalt4life_prior_engagement_curve_pgfplots.tex").write_text(
        "\n".join(lines) + "\n"
    )


def write_manifest(
    df: pd.DataFrame, out_dir: Path, args: argparse.Namespace,
    audit: dict | None = None,
) -> None:
    manifest = {
        "source_sha256": source_hashes(("analysis.py", "analyze_engage_distal.py", "engagement_audit.py")),
        "source_hash_convention": "SHA-256 with CRLF normalized to LF.",
        "input_file": args.input.name,
        "input_path_note": "The private input path is intentionally not recorded.",
        "n_rows": int(len(df)),
        "n_participants": int(df["pid"].nunique()),
        "n_dropped_invalid_prob_rows": int(
            df.attrs.get("n_dropped_invalid_prob_rows", 0)
        ),
        "n_bootstrap": int(args.n_bootstrap),
        "interval_method": (
            "participant-level Wald intervals using empirical variances of "
            "the asymptotic influence contributions"
        ),
        "primary_app_opening_estimator": (
            "participant-cross-fitted tail-regression augmented estimator"
        ),
        "direct_score_sensitivity": (
            "direct score estimates are retained for compact appendix "
            "sensitivity tables and figure overlays"
        ),
        "secondary_sbp_estimator": (
            "direct score only; SBP is a secondary distal endpoint display"
        ),
        "seed": int(args.seed),
        "policy_reference_probability": float(args.policy_reference_probability),
        "policy_smoothing_width": float(args.policy_smoothing_width),
        "treatments": sorted(df["treatment"].dropna().unique().tolist()),
        "message_types": sorted(df["message_type"].dropna().unique().tolist()),
        "primary_treatment_arm": PRIMARY_TREATMENT,
        "exploratory_treatment_arm": EXPLORATORY_TREATMENT,
        "distal_endpoint_scaling": (
            "Final SBP is baseline-residualized and multiplied by -0.1, so "
            "positive values correspond to lower final SBP in 10-mmHg units."
        ),
        "directions": DIRECTION_LABELS,
        "utilities": {spec.name: spec.label for spec in UTILITY_SPECS},
    }
    if audit is not None:
        manifest["engagement_data_audit"] = {
            "status": audit["status"],
            "completeness_status": audit["completeness_status"],
            "warning_count": len(audit["warnings"]),
        }
    (out_dir / "lowsalt4life_run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )


def main() -> None:
    args = parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        audit = load_engagement_audit(args.input)
        write_engagement_audit(audit, args.out)
    except (OSError, ValueError):
        raise SystemExit("Could not audit the selected input; inspect the file locally.") from None
    if audit["blocking_issues"]:
        raise SystemExit(
            "Engagement data checks found blocking issues. Inspect "
            "ENGAGEMENT_DATA_AUDIT.txt locally before fitting."
        )
    if args.audit_only:
        print("Wrote the local engagement audit; no estimators were fitted.")
        return
    df = prepare_data(
        args.input,
        args.policy_reference_probability,
        args.policy_smoothing_width,
        args.invalid_prob_action,
    )
    estimates = make_all_estimates(df, args.n_bootstrap, args.seed)
    curve_estimates = make_prior_engagement_curve_estimates(
        df, args.n_bootstrap, args.seed
    )
    write_outputs(estimates, args.out)
    write_prior_engagement_curve_outputs(curve_estimates, args.out)
    write_manifest(df, args.out, args, audit)
    dropped = int(df.attrs.get("n_dropped_invalid_prob_rows", 0))
    if dropped:
        print(
            "Dropped "
            f"{dropped} rows with prob_sent not strictly between 0 and 1; "
            "log-odds tilts require local positivity."
        )
    print(f"Wrote LowSalt4Life application tables to {args.out}")


if __name__ == "__main__":
    main()
