"""LowSalt4Life data preparation and derivative estimation.

This module owns the in-memory analysis seam for the private LowSalt4Life
decision-point data. It validates the expected data contract, constructs the
future utilities and score columns, and returns aggregate direct-score
estimates. It intentionally does not write manuscript artifacts; the CLI
adapter in ``analyze_engage_distal.py`` handles output files.

The estimator is the direct score estimator for the future-path incremental
excursion effect. For a starting decision point t and adapted direction g, the
contribution is

    U_t * sum_{u >= t} g_u(H_u) {A_u - p_u},

where U_t is either the future average of app_open_value or a scaled distal
endpoint. The paper-facing distal endpoint is final systolic blood pressure,
reported as a 10-mmHg SBP-improvement utility. The final SBP level is first
residualized on baseline SBP as a precision control and then multiplied by
-0.1, so positive derivatives correspond to lower final SBP.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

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
    "last_sbp",
}

MESSAGE_TYPE_GROCERY = "userArrivedAtGroceryStore"
MESSAGE_TYPE_RESTAURANT = "userArrivedAtRestaurant"
PRIMARY_TREATMENT = "App + JITAI"
EXPLORATORY_TREATMENT = "App + Optimized JITAI"
FOCUS_TREATMENT = PRIMARY_TREATMENT
TREATMENT_ORDER = [PRIMARY_TREATMENT, EXPLORATORY_TREATMENT]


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
        name="sbp_improvement_10mmhg",
        label="Final SBP improvement (10 mmHg)",
        column="utility_sbp_improvement_10mmhg",
        baseline_column="baseline_sbp",
        family="distal",
    ),
]


DIRECTION_LABELS = {
    "dosage": "Dosage tilt",
    "current_policy": "Amplify logged policy",
    "context_reallocation": "Grocery vs restaurant",
    "prior_engagement": "Prior engagement",
}

DIRECTION_ORDER = list(DIRECTION_LABELS)


PHASE_LABELS = {
    "month_0_2": "First 2 months",
    "month_3_4": "Months 3--4",
    "month_5_6": "Months 5--6",
}


def normalize_decision_points(
    df: pd.DataFrame, invalid_prob_action: str
) -> pd.DataFrame:
    """Validate and sort raw eligible decision-point rows.

    ``invalid_prob_action`` is ``"drop"`` or ``"error"``. The returned frame
    records ``n_dropped_invalid_prob_rows`` in ``attrs`` for the run manifest.
    """
    if invalid_prob_action not in {"drop", "error"}:
        raise ValueError("invalid_prob_action must be 'drop' or 'error'.")

    missing = sorted(REQUIRED_COLUMNS.difference(df.columns))
    if missing:
        raise ValueError(f"Input data are missing required columns: {missing}")

    df = df.copy()
    numeric_columns = [
        "rand_id",
        "age",
        "days_in_study",
        "sent_value",
        "app_open_value",
        "prob_sent",
        "baseline_sbp",
        "last_sbp",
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

    df["_input_row"] = np.arange(len(df))
    sort_columns = ["pid", "days_in_study", "date_created", "rand_id", "_input_row"]
    return df.sort_values(sort_columns, kind="mergesort").reset_index(drop=True)


def load_data(path: Path, invalid_prob_action: str) -> pd.DataFrame:
    """Read and validate a LowSalt4Life decision-point CSV."""
    if not path.exists():
        raise FileNotFoundError(
            f"Input file not found: {path}. Place engage_distal.csv at the private "
            "ignored path or pass --input."
        )
    df = pd.read_csv(path, parse_dates=["date_created"], low_memory=False)
    return normalize_decision_points(df, invalid_prob_action)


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


def add_direction_columns(
    df: pd.DataFrame,
    policy_reference_probability: float,
    policy_smoothing_width: float,
) -> pd.DataFrame:
    """Add prespecified direction functions that are adapted to each row.

    The logged probability, message context, and prior engagement are all
    available before treatment assignment at the current decision point. The
    prior-engagement direction intentionally uses the previous eligible
    decision point's engagement outcome, not the current post-treatment value.
    """
    if not 0 < policy_reference_probability < 1:
        raise ValueError("policy_reference_probability must be strictly between 0 and 1.")
    if policy_smoothing_width <= 0:
        raise ValueError("policy_smoothing_width must be positive.")

    df = df.copy()
    df["g_dosage"] = 1.0
    df["g_current_policy"] = np.clip(
        (df["prob_sent"] - policy_reference_probability) / policy_smoothing_width,
        -1.0,
        1.0,
    )
    df["g_context_reallocation"] = np.select(
        [
            df["message_type"].eq(MESSAGE_TYPE_GROCERY),
            df["message_type"].eq(MESSAGE_TYPE_RESTAURANT),
        ],
        [1.0, -1.0],
        default=0.0,
    )

    prior_open = df.groupby("pid", sort=False)["app_open_value"].shift(1)
    df["_prior_app_open_value"] = prior_open
    df["g_prior_engagement"] = np.select(
        [prior_open.eq(1), prior_open.eq(0)],
        [1.0, -1.0],
        default=0.0,
    )
    return df


def reverse_cumsum(series: pd.Series) -> pd.Series:
    return series.iloc[::-1].cumsum().iloc[::-1]


def add_future_utilities_and_scores(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    app_value = df["app_open_value"].where(df["app_open_value"].notna(), 0.0)
    app_count = df["app_open_value"].notna().astype(float)
    df["_future_app_sum"] = app_value.groupby(df["pid"], sort=False).transform(
        reverse_cumsum
    )
    df["_future_app_count"] = app_count.groupby(df["pid"], sort=False).transform(
        reverse_cumsum
    )
    df["utility_longrun_app_open"] = df["_future_app_sum"] / df["_future_app_count"]
    df.loc[df["_future_app_count"] == 0, "utility_longrun_app_open"] = np.nan

    for direction in DIRECTION_ORDER:
        centered_score = (df["sent_value"] - df["prob_sent"]) * df[f"g_{direction}"]
        df[f"score_{direction}"] = centered_score.groupby(
            df["pid"], sort=False
        ).transform(reverse_cumsum)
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
    adjusted_sbp = baseline_adjusted_utility(df, "last_sbp", "baseline_sbp")
    df["utility_sbp_improvement_10mmhg"] = -0.1 * adjusted_sbp
    return df


def _add_analysis_columns(
    df: pd.DataFrame,
    policy_reference_probability: float,
    policy_smoothing_width: float,
) -> pd.DataFrame:
    df = add_phase(df)
    df = add_direction_columns(
        df,
        policy_reference_probability,
        policy_smoothing_width,
    )
    df = add_future_utilities_and_scores(df)
    return add_distal_utilities(df)


def prepare_analysis_frame(
    df: pd.DataFrame,
    policy_reference_probability: float,
    policy_smoothing_width: float,
    invalid_prob_action: str,
) -> pd.DataFrame:
    """Prepare raw in-memory decision points for estimation."""
    normalized = normalize_decision_points(df, invalid_prob_action)
    return _add_analysis_columns(
        normalized,
        policy_reference_probability,
        policy_smoothing_width,
    )


def prepare_data(
    path: Path,
    policy_reference_probability: float,
    policy_smoothing_width: float,
    invalid_prob_action: str,
) -> pd.DataFrame:
    """Read a decision-point CSV and prepare it for estimation."""
    df = load_data(path, invalid_prob_action)
    return _add_analysis_columns(
        df,
        policy_reference_probability,
        policy_smoothing_width,
    )


def estimate_from_subset(
    subset: pd.DataFrame, utility_column: str, score_column: str
) -> float:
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
    return float(np.nanstd(boot, ddof=1)), float(
        np.nanquantile(boot, 0.025)
    ), float(np.nanquantile(boot, 0.975))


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
    n_participants = int(
        subset.loc[
            subset[[utility.column, score_column]].notna().all(axis=1), "pid"
        ].nunique()
    )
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


def make_all_estimates(df: pd.DataFrame, n_bootstrap: int, seed: int) -> pd.DataFrame:
    """Estimate all paper-facing LowSalt4Life rows from a prepared frame."""
    rng = np.random.default_rng(seed)
    observed_treatments = set(df["treatment"].dropna())
    treatments = [arm for arm in TREATMENT_ORDER if arm in observed_treatments]
    if not treatments:
        raise ValueError(
            "Expected at least one paper-facing treatment arm "
            f"from {TREATMENT_ORDER!r}; observed {sorted(observed_treatments)!r}."
        )
    phases = ["month_0_2", "month_3_4", "month_5_6"]
    message_types = [
        MESSAGE_TYPE_GROCERY,
        MESSAGE_TYPE_RESTAURANT,
    ]

    rows: list[dict[str, object]] = []
    for treatment in treatments:
        for phase in phases:
            for utility in UTILITY_SPECS:
                for direction in DIRECTION_ORDER:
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
                for utility in UTILITY_SPECS:
                    for direction in DIRECTION_ORDER:
                        rows.append(
                            summarize_subset(
                                df,
                                utility,
                                direction,
                                treatment,
                                phase,
                                message_type,
                                n_bootstrap,
                                rng,
                            )
                        )
    return pd.DataFrame(rows)
