#!/usr/bin/env python3
"""Generate LowSalt4Life application tables from the private merged dataset.

The repository intentionally does not contain real LowSalt4Life data. This
script expects a private CSV named ``engage_distal.csv`` with one row per
eligible decision point. It writes aggregate CSV and LaTeX tables that can be
included in the manuscript after the private analysis is run.

The estimator implemented here is the direct score estimator for the
future-path incremental excursion effect. For a starting decision point t and
direction g, the contribution is

    U_t * sum_{u >= t} g_u(H_u) {A_u - p_u},

where U_t is either the future average of app_open_value or a distal endpoint.
Distal endpoints are residualized on their baseline measurement as a precision
control; this preserves the derivative target because the treatment scores have
mean zero conditional on baseline variables under the randomized policy.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = {
    "pid",
    "rand_id",
    "age",
    "gender",
    "days_in_study",
    "date_created",
    "message_type",
    "sent_value",
    "app_open_value",
    "prob_sent",
    "treatment",
    "baseline_sbp",
    "baseline_sodium",
    "baseline_natokratio",
    "last_sbp",
    "last_sodium",
    "last_natokratio",
}

MESSAGE_TYPE_GROCERY = "userArrivedAtGroceryStore"
MESSAGE_TYPE_RESTAURANT = "userArrivedAtRestaurant"


@dataclass(frozen=True)
class UtilitySpec:
    name: str
    label: str
    column: str
    baseline_column: str | None
    family: str


UTILITY_SPECS = [
    UtilitySpec(
        name="longrun_app_open",
        label="Long-run average app opening",
        column="utility_longrun_app_open",
        baseline_column=None,
        family="primary",
    ),
    UtilitySpec(
        name="last_sbp",
        label="Final SBP",
        column="utility_last_sbp",
        baseline_column="baseline_sbp",
        family="distal",
    ),
    UtilitySpec(
        name="last_sodium",
        label="Final FFQ sodium",
        column="utility_last_sodium",
        baseline_column="baseline_sodium",
        family="distal",
    ),
    UtilitySpec(
        name="last_natokratio",
        label="Final sodium:potassium ratio",
        column="utility_last_natokratio",
        baseline_column="baseline_natokratio",
        family="distal",
    ),
]


DIRECTION_LABELS = {
    "dosage": "Dosage tilt",
    "learned_policy": "Toward learned policy",
    "grocery_reallocation": "Toward grocery messages",
    "restaurant_reallocation": "Toward restaurant messages",
}


PHASE_LABELS = {
    "month_0_2": "First 2 months",
    "month_3_4": "Months 3--4",
    "month_5_6": "Months 5--6",
}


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
        help="Participant-level bootstrap replicates for standard errors.",
    )
    parser.add_argument("--seed", type=int, default=20260702)
    parser.add_argument(
        "--last-month-days",
        type=float,
        default=30.0,
        help="Window used to summarize the late learned policy.",
    )
    parser.add_argument(
        "--learned-threshold",
        type=float,
        default=0.8,
        help="Reference probability for the learned-policy direction.",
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


def load_data(path: Path, invalid_prob_action: str) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Input file not found: {path}. Place engage_distal.csv at the private "
            "ignored path or pass --input."
        )
    df = pd.read_csv(path, parse_dates=["date_created"], low_memory=False)
    missing = sorted(REQUIRED_COLUMNS.difference(df.columns))
    if missing:
        raise ValueError(f"Input data are missing required columns: {missing}")

    numeric_columns = [
        "rand_id",
        "age",
        "days_in_study",
        "sent_value",
        "app_open_value",
        "prob_sent",
        "baseline_sbp",
        "baseline_sodium",
        "baseline_natokratio",
        "last_sbp",
        "last_sodium",
        "last_natokratio",
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    valid_prob = df["prob_sent"].between(0, 1, inclusive="neither")
    n_invalid_prob = int((~valid_prob).sum())
    if n_invalid_prob:
        if invalid_prob_action == "error":
            bad = df.loc[~valid_prob]
            raise ValueError(
                "All decision points are assumed eligible, so prob_sent must be "
                f"strictly between 0 and 1. Found {len(bad)} invalid rows."
            )
        df = df.loc[valid_prob].copy()
    df.attrs["n_dropped_invalid_prob_rows"] = n_invalid_prob

    if df.empty:
        raise ValueError(
            "No rows remain after enforcing prob_sent strictly between 0 and 1."
        )

    if not df["sent_value"].dropna().isin([0, 1]).all():
        raise ValueError("sent_value must be coded 0/1.")

    df = df.copy()
    df["_input_row"] = np.arange(len(df))
    sort_columns = ["pid", "days_in_study", "date_created", "rand_id", "_input_row"]
    df = df.sort_values(sort_columns, kind="mergesort").reset_index(drop=True)
    return df


def add_phase(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["phase"] = np.select(
        [
            df["days_in_study"] < 60,
            (df["days_in_study"] >= 60) & (df["days_in_study"] < 120),
            df["days_in_study"] >= 120,
        ],
        ["month_0_2", "month_3_4", "month_5_6"],
        default="unknown",
    )
    df["phase_label"] = df["phase"].map(PHASE_LABELS).fillna("Unknown phase")
    return df


def add_learned_policy_direction(
    df: pd.DataFrame, last_month_days: float, threshold: float
) -> pd.DataFrame:
    df = df.copy()
    max_day = df.groupby("pid")["days_in_study"].transform("max")
    in_final_window = df["days_in_study"] >= (max_day - last_month_days)
    final_mean = df.loc[in_final_window].groupby("pid")["prob_sent"].mean()
    raw_sign = final_mean.sub(threshold)
    sign = raw_sign.apply(lambda x: 1.0 if x > 0 else (-1.0 if x < 0 else 0.0))
    df["_learned_policy_sign"] = df["pid"].map(sign).fillna(0.0)
    df["_before_final_window"] = (~in_final_window).astype(float)
    df["g_learned_policy"] = df["_learned_policy_sign"] * df["_before_final_window"]
    return df


def add_direction_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["g_dosage"] = 1.0
    df["g_grocery_reallocation"] = np.select(
        [
            df["message_type"] == MESSAGE_TYPE_GROCERY,
            df["message_type"] == MESSAGE_TYPE_RESTAURANT,
        ],
        [1.0, -1.0],
        default=0.0,
    )
    df["g_restaurant_reallocation"] = -df["g_grocery_reallocation"]
    return df


def reverse_cumsum(series: pd.Series) -> pd.Series:
    return series.iloc[::-1].cumsum().iloc[::-1]


def add_future_utilities_and_scores(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    app_value = df["app_open_value"].where(df["app_open_value"].notna(), 0.0)
    app_count = df["app_open_value"].notna().astype(float)
    df["_future_app_sum"] = app_value.groupby(df["pid"], sort=False).transform(reverse_cumsum)
    df["_future_app_count"] = app_count.groupby(df["pid"], sort=False).transform(reverse_cumsum)
    df["utility_longrun_app_open"] = df["_future_app_sum"] / df["_future_app_count"]
    df.loc[df["_future_app_count"] == 0, "utility_longrun_app_open"] = np.nan

    for direction in DIRECTION_LABELS:
        centered_score = (df["sent_value"] - df["prob_sent"]) * df[f"g_{direction}"]
        df[f"score_{direction}"] = centered_score.groupby(df["pid"], sort=False).transform(
            reverse_cumsum
        )
    return df


def baseline_adjusted_utility(
    df: pd.DataFrame, outcome_column: str, baseline_column: str
) -> pd.Series:
    y = pd.to_numeric(df[outcome_column], errors="coerce")
    x = pd.to_numeric(df[baseline_column], errors="coerce")
    mask = y.notna() & x.notna()
    adjusted = pd.Series(np.nan, index=df.index, dtype=float)
    if mask.sum() < 3 or x.loc[mask].nunique() < 2:
        adjusted.loc[mask] = y.loc[mask]
        return adjusted

    design = np.column_stack([np.ones(mask.sum()), x.loc[mask].to_numpy()])
    beta, *_ = np.linalg.lstsq(design, y.loc[mask].to_numpy(), rcond=None)
    pred = design @ beta
    adjusted.loc[mask] = y.loc[mask].to_numpy() - (pred - pred.mean())
    return adjusted


def add_distal_utilities(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["utility_last_sbp"] = baseline_adjusted_utility(df, "last_sbp", "baseline_sbp")
    df["utility_last_sodium"] = baseline_adjusted_utility(
        df, "last_sodium", "baseline_sodium"
    )
    df["utility_last_natokratio"] = baseline_adjusted_utility(
        df, "last_natokratio", "baseline_natokratio"
    )
    return df


def prepare_data(
    path: Path,
    last_month_days: float,
    learned_threshold: float,
    invalid_prob_action: str,
) -> pd.DataFrame:
    df = load_data(path, invalid_prob_action)
    df = add_phase(df)
    df = add_learned_policy_direction(df, last_month_days, learned_threshold)
    df = add_direction_columns(df)
    df = add_future_utilities_and_scores(df)
    df = add_distal_utilities(df)
    return df


def estimate_from_subset(subset: pd.DataFrame, utility_column: str, score_column: str) -> float:
    usable = subset[[utility_column, score_column]].dropna()
    if usable.empty:
        return np.nan
    return float(np.mean(usable[utility_column] * usable[score_column]))


def bootstrap_se(
    subset: pd.DataFrame,
    utility_column: str,
    score_column: str,
    n_bootstrap: int,
    rng: np.random.Generator,
) -> tuple[float, float, float]:
    usable = subset[["pid", utility_column, score_column]].dropna()
    if usable.empty or n_bootstrap <= 0:
        return np.nan, np.nan, np.nan

    pids = usable["pid"].drop_duplicates().to_numpy()
    if len(pids) < 2:
        return np.nan, np.nan, np.nan

    by_pid = {
        pid: frame[[utility_column, score_column]].to_numpy(dtype=float)
        for pid, frame in usable.groupby("pid", sort=False)
    }
    boot = np.empty(n_bootstrap, dtype=float)
    for b in range(n_bootstrap):
        sampled = rng.choice(pids, size=len(pids), replace=True)
        products = []
        for pid in sampled:
            values = by_pid[pid]
            products.append(values[:, 0] * values[:, 1])
        boot[b] = np.mean(np.concatenate(products)) if products else np.nan
    return float(np.nanstd(boot, ddof=1)), float(np.nanquantile(boot, 0.025)), float(
        np.nanquantile(boot, 0.975)
    )


def summarize_subset(
    df: pd.DataFrame,
    utility: UtilitySpec,
    direction: str,
    treatment: str,
    phase: str,
    message_type: str | None,
    n_bootstrap: int,
    rng: np.random.Generator,
) -> dict[str, object]:
    subset = df[(df["treatment"] == treatment) & (df["phase"] == phase)]
    if message_type is not None:
        subset = subset[subset["message_type"] == message_type]

    score_column = f"score_{direction}"
    estimate = estimate_from_subset(subset, utility.column, score_column)
    se, low, high = bootstrap_se(subset, utility.column, score_column, n_bootstrap, rng)
    n_decision_points = int(subset[[utility.column, score_column]].dropna().shape[0])
    n_participants = int(subset.loc[subset[[utility.column, score_column]].notna().all(axis=1), "pid"].nunique())
    mean_prob = float(subset["prob_sent"].mean()) if len(subset) else np.nan
    return {
        "treatment": treatment,
        "phase": phase,
        "phase_label": PHASE_LABELS.get(phase, phase),
        "message_type": message_type or "All",
        "utility": utility.name,
        "utility_label": utility.label,
        "utility_family": utility.family,
        "direction": direction,
        "direction_label": DIRECTION_LABELS[direction],
        "estimate": estimate,
        "se": se,
        "ci_low": low,
        "ci_high": high,
        "n_decision_points": n_decision_points,
        "n_participants": n_participants,
        "mean_prob_sent": mean_prob,
    }


def make_all_estimates(
    df: pd.DataFrame, n_bootstrap: int, seed: int
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    treatments = [x for x in df["treatment"].dropna().drop_duplicates().sort_values()]
    phases = ["month_0_2", "month_3_4", "month_5_6"]
    main_directions = ["dosage", "learned_policy"]
    reallocation_directions = ["grocery_reallocation", "restaurant_reallocation"]
    message_types = [
        MESSAGE_TYPE_GROCERY,
        MESSAGE_TYPE_RESTAURANT,
    ]

    rows: list[dict[str, object]] = []
    for treatment in treatments:
        for phase in phases:
            for utility in UTILITY_SPECS:
                for direction in main_directions:
                    rows.append(
                        summarize_subset(
                            df,
                            utility,
                            direction,
                            treatment,
                            phase,
                            None,
                            n_bootstrap,
                            rng,
                        )
                    )
                for direction in reallocation_directions:
                    rows.append(
                        summarize_subset(
                            df,
                            utility,
                            direction,
                            treatment,
                            phase,
                            None,
                            n_bootstrap,
                            rng,
                        )
                    )
            for message_type in message_types:
                for direction in main_directions:
                    rows.append(
                        summarize_subset(
                            df,
                            UTILITY_SPECS[0],
                            direction,
                            treatment,
                            phase,
                            message_type,
                            n_bootstrap,
                            rng,
                        )
                    )
    return pd.DataFrame(rows)


def fmt_num(value: object, digits: int = 3) -> str:
    if pd.isna(value):
        return "TBD"
    return f"{float(value):.{digits}f}"


def format_results_for_latex(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["Estimate"] = out["estimate"].map(lambda x: fmt_num(x, 3))
    out["SE"] = out["se"].map(lambda x: fmt_num(x, 3))
    out["95% CI"] = [
        "TBD" if pd.isna(low) or pd.isna(high) else f"({low:.3f}, {high:.3f})"
        for low, high in zip(out["ci_low"], out["ci_high"])
    ]
    out["N"] = out["n_decision_points"].map(lambda x: "TBD" if pd.isna(x) else f"{int(x)}")
    out["Participants"] = out["n_participants"].map(
        lambda x: "TBD" if pd.isna(x) else f"{int(x)}"
    )
    out["Treatment"] = out["treatment"]
    out["Phase"] = out["phase_label"]
    out["Direction"] = out["direction_label"]
    out["Utility"] = out["utility_label"]
    out["Message type"] = out["message_type"].replace(
        {
            MESSAGE_TYPE_GROCERY: "Grocery store",
            MESSAGE_TYPE_RESTAURANT: "Restaurant",
        }
    )
    return out


def write_latex_table(path: Path, df: pd.DataFrame, columns: list[str]) -> None:
    alignment = "l" * (len(columns) - 4) + "rrrr"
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

    primary = formatted[
        (formatted["utility"] == "longrun_app_open")
        & (formatted["message_type"] == "All")
        & (formatted["direction"].isin(["dosage", "learned_policy"]))
    ]
    primary.to_csv(out_dir / "lowsalt4life_table_primary.csv", index=False)
    write_latex_table(
        out_dir / "lowsalt4life_table_primary.tex",
        primary,
        ["Treatment", "Phase", "Direction", "Estimate", "SE", "95% CI", "N", "Participants"],
    )

    distal = formatted[
        (formatted["utility_family"] == "distal")
        & (formatted["message_type"] == "All")
        & (formatted["direction"].isin(["dosage", "learned_policy"]))
    ]
    distal.to_csv(out_dir / "lowsalt4life_table_distal.csv", index=False)
    write_latex_table(
        out_dir / "lowsalt4life_table_distal.tex",
        distal,
        [
            "Treatment",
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

    message_type = formatted[
        (formatted["utility"] == "longrun_app_open")
        & (formatted["message_type"].isin([MESSAGE_TYPE_GROCERY, MESSAGE_TYPE_RESTAURANT]))
        & (formatted["direction"].isin(["dosage", "learned_policy"]))
    ]
    message_type.to_csv(out_dir / "lowsalt4life_table_message_type.csv", index=False)
    write_latex_table(
        out_dir / "lowsalt4life_table_message_type.tex",
        message_type,
        [
            "Treatment",
            "Phase",
            "Message type",
            "Direction",
            "Estimate",
            "SE",
            "95% CI",
            "N",
            "Participants",
        ],
    )

    reallocation = formatted[
        (formatted["utility"] == "longrun_app_open")
        & (formatted["message_type"] == "All")
        & (formatted["direction"].isin(["grocery_reallocation", "restaurant_reallocation"]))
    ]
    reallocation.to_csv(out_dir / "lowsalt4life_table_reallocation.csv", index=False)
    write_latex_table(
        out_dir / "lowsalt4life_table_reallocation.tex",
        reallocation,
        ["Treatment", "Phase", "Direction", "Estimate", "SE", "95% CI", "N", "Participants"],
    )


def write_manifest(df: pd.DataFrame, out_dir: Path, args: argparse.Namespace) -> None:
    manifest = {
        "input": str(args.input),
        "n_rows": int(len(df)),
        "n_participants": int(df["pid"].nunique()),
        "n_dropped_invalid_prob_rows": int(df.attrs.get("n_dropped_invalid_prob_rows", 0)),
        "n_bootstrap": int(args.n_bootstrap),
        "seed": int(args.seed),
        "last_month_days": float(args.last_month_days),
        "learned_threshold": float(args.learned_threshold),
        "treatments": sorted(df["treatment"].dropna().unique().tolist()),
        "message_types": sorted(df["message_type"].dropna().unique().tolist()),
        "directions": DIRECTION_LABELS,
        "utilities": {spec.name: spec.label for spec in UTILITY_SPECS},
    }
    (out_dir / "lowsalt4life_run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )


def main() -> None:
    args = parse_args()
    df = prepare_data(
        args.input,
        args.last_month_days,
        args.learned_threshold,
        args.invalid_prob_action,
    )
    estimates = make_all_estimates(df, args.n_bootstrap, args.seed)
    write_outputs(estimates, args.out)
    write_manifest(df, args.out, args)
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
