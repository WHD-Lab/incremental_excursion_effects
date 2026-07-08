"""LowSalt4Life data preparation and derivative estimation.

This module owns the in-memory analysis seam for the private LowSalt4Life
decision-point data. It validates the expected data contract, constructs the
future utilities and score columns, and returns aggregate derivative estimates.
It intentionally does not write manuscript artifacts; the CLI adapter in
``analyze_engage_distal.py`` handles output files.

The direct score estimator for the future-path incremental excursion effect has
starting-decision contribution

    U_t * sum_{u >= t} g_u(H_u) {A_u - p_u},

where U_t is either the future average of app_open_value or a scaled distal
endpoint. The paper-facing distal endpoint is final systolic blood pressure,
reported as a 10-mmHg SBP-improvement utility. The final SBP level is first
residualized on baseline SBP as a precision control and then multiplied by
-0.1, so positive derivatives correspond to lower final SBP.

For the primary long-run app-opening utility in the fixed App + JITAI arm, the
module also constructs participant-cross-fitted tail-regression augmented
pseudo-outcomes. These working regressions are used only for variance
reduction; identification still comes from the known randomized treatment
probabilities.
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

DIRECT_ESTIMATOR = "direct"
TAIL_ESTIMATOR = "tail"
ESTIMATOR_LABELS = {
    TAIL_ESTIMATOR: "Tail augmented",
    DIRECT_ESTIMATOR: "Direct score",
}
TAIL_AUGMENTED_UTILITY = "longrun_app_open"
TAIL_REGRESSION_FOLDS = 5
TAIL_REGRESSION_RIDGE = 1e-6


PHASE_LABELS = {
    "month_0_2": "First 2 months",
    "month_3_4": "Months 3--4",
    "month_5_6": "Months 5--6",
}

PRIOR_ENGAGEMENT_ORDER = ["opened", "not_opened"]
PRIOR_ENGAGEMENT_LABELS = {
    "All": "All",
    "opened": "Prior app opening",
    "not_opened": "No prior app opening",
}

DENOMINATOR_TOL = 1e-12
NET_RATIO_MIN_MOVE_FRACTION = 0.10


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

        policy_weight = df["prob_sent"] * (1.0 - df["prob_sent"])
        g_value = df[f"g_{direction}"]
        df[f"denom_net_{direction}"] = (policy_weight * g_value).groupby(
            df["pid"], sort=False
        ).transform(reverse_cumsum)
        df[f"denom_pos_{direction}"] = (
            policy_weight * g_value.clip(lower=0.0)
        ).groupby(df["pid"], sort=False).transform(reverse_cumsum)
        df[f"denom_neg_{direction}"] = (
            policy_weight * (-g_value).clip(lower=0.0)
        ).groupby(df["pid"], sort=False).transform(reverse_cumsum)
        df[f"denom_move_{direction}"] = (
            df[f"denom_pos_{direction}"] + df[f"denom_neg_{direction}"]
        )
        df[f"denom_kl_sq_{direction}"] = (policy_weight * g_value**2).groupby(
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


def _assign_pid_folds(
    pids: pd.Series | np.ndarray, n_folds: int, seed: int
) -> dict[object, int]:
    unique_pids = np.asarray(pd.Series(pids).dropna().unique(), dtype=object)
    if unique_pids.size == 0:
        return {}
    rng = np.random.default_rng(seed)
    shuffled = unique_pids.copy()
    rng.shuffle(shuffled)
    k = max(1, min(int(n_folds), shuffled.size))
    return {pid: int(i % k) for i, pid in enumerate(shuffled)}


def _fit_ridge(x: np.ndarray, y: np.ndarray, penalty: float) -> np.ndarray:
    mask = np.isfinite(y) & np.all(np.isfinite(x), axis=1)
    x_fit = x[mask]
    y_fit = y[mask]
    if x_fit.size == 0:
        return np.zeros(x.shape[1], dtype=float)

    ridge = penalty * np.eye(x_fit.shape[1], dtype=float)
    ridge[0, 0] = 0.0
    gram = x_fit.T @ x_fit
    rhs = x_fit.T @ y_fit
    try:
        return np.linalg.solve(gram + ridge, rhs)
    except np.linalg.LinAlgError:
        coef, *_ = np.linalg.lstsq(gram + ridge, rhs, rcond=None)
        return coef


def _tail_pair_frame(df: pd.DataFrame, pids: set[object]) -> pd.DataFrame:
    rows: list[pd.DataFrame] = []
    primary = df[(df["treatment"] == PRIMARY_TREATMENT) & (df["pid"].isin(pids))]
    for _, group in primary.groupby("pid", sort=False):
        group = group.reset_index()
        idx = group["index"].to_numpy(dtype=int)
        future_sum = group["_future_app_sum"].to_numpy(dtype=float)
        future_count = group["_future_app_count"].to_numpy(dtype=float)
        for start_pos, start_idx in enumerate(idx):
            denom = future_count[start_pos]
            if not np.isfinite(denom) or denom <= 0:
                continue
            future_positions = np.arange(start_pos, len(group), dtype=int)
            rows.append(
                pd.DataFrame(
                    {
                        "start_idx": start_idx,
                        "future_idx": idx[future_positions],
                        "tail_target": future_sum[future_positions] / denom,
                    }
                )
            )
    if not rows:
        return pd.DataFrame(columns=["start_idx", "future_idx", "tail_target"])
    return pd.concat(rows, ignore_index=True)


def _indicator(series: pd.Series, value: object) -> np.ndarray:
    return series.eq(value).astype(float).to_numpy()


def _scaled_numeric(series: pd.Series, divisor: float) -> np.ndarray:
    values = pd.to_numeric(series, errors="coerce").to_numpy(dtype=float) / divisor
    return np.nan_to_num(values, nan=0.0, posinf=0.0, neginf=0.0)


def _tail_feature_matrix(
    df: pd.DataFrame,
    pairs: pd.DataFrame,
    action_override: float | None = None,
) -> np.ndarray:
    if pairs.empty:
        return np.zeros((0, 1), dtype=float)

    start = df.loc[pairs["start_idx"].to_numpy()]
    future = df.loc[pairs["future_idx"].to_numpy()]

    if action_override is None:
        action = pd.to_numeric(future["sent_value"], errors="coerce").to_numpy(
            dtype=float
        )
    else:
        action = np.full(len(pairs), float(action_override), dtype=float)
    action = np.nan_to_num(action, nan=0.0, posinf=0.0, neginf=0.0)

    prob = _scaled_numeric(future["prob_sent"], 1.0)
    policy_weight = prob * (1.0 - prob)
    future_day = _scaled_numeric(future["days_in_study"], 180.0)
    start_day = _scaled_numeric(start["days_in_study"], 180.0)
    lag_day = future_day - start_day
    prior_open = _indicator(future["_prior_app_open_value"], 1.0)
    prior_closed = _indicator(future["_prior_app_open_value"], 0.0)
    gender_text = future["gender"].astype(str).str.lower()
    female = gender_text.str.startswith("f").astype(float).to_numpy()

    base = np.column_stack(
        [
            np.ones(len(pairs), dtype=float),
            prob,
            policy_weight,
            future_day,
            future_day**2,
            _indicator(future["message_type"], MESSAGE_TYPE_GROCERY),
            prior_open,
            prior_closed,
            _scaled_numeric(future["age"], 100.0),
            female,
            start_day,
            _indicator(start["phase"], "month_3_4"),
            _indicator(start["phase"], "month_5_6"),
            lag_day,
            (lag_day == 0.0).astype(float),
        ]
    )
    base = np.nan_to_num(base, nan=0.0, posinf=0.0, neginf=0.0)
    interactions = action[:, None] * base[:, 1:]
    return np.column_stack([base, action, interactions])


def add_tail_augmented_app_open_pseudooutcomes(
    df: pd.DataFrame,
    seed: int,
    n_folds: int = TAIL_REGRESSION_FOLDS,
    ridge: float = TAIL_REGRESSION_RIDGE,
) -> pd.DataFrame:
    """Add cross-fitted augmented pseudo-outcomes for primary-arm app opening.

    The working model is a pooled tail regression over pairs of starting and
    future decision points within a participant. For a start s and future
    decision u >= s, the regression target is the remaining app-opening tail
    from u onward divided by the number of observed app-opening outcomes from s
    onward. The fitted regression is evaluated only on held-out participants.
    """
    out = df.copy()
    for direction in DIRECTION_ORDER:
        out[f"tail_phi_{direction}"] = np.nan
    out["tail_fold"] = np.nan

    primary = out[out["treatment"] == PRIMARY_TREATMENT]
    fold_map = _assign_pid_folds(primary["pid"], n_folds, seed)
    if len(set(fold_map.values())) < 2:
        return out

    primary_pids = set(fold_map)
    for fold in sorted(set(fold_map.values())):
        valid_pids = {pid for pid, pid_fold in fold_map.items() if pid_fold == fold}
        train_pids = primary_pids.difference(valid_pids)
        train_pairs = _tail_pair_frame(out, train_pids)
        valid_pairs = _tail_pair_frame(out, valid_pids)
        if train_pairs.empty or valid_pairs.empty:
            continue

        x_train = _tail_feature_matrix(out, train_pairs)
        y_train = train_pairs["tail_target"].to_numpy(dtype=float)
        coef = _fit_ridge(x_train, y_train, ridge)

        x_obs = _tail_feature_matrix(out, valid_pairs)
        x0 = _tail_feature_matrix(out, valid_pairs, action_override=0.0)
        x1 = _tail_feature_matrix(out, valid_pairs, action_override=1.0)
        q_obs = x_obs @ coef
        q0 = x0 @ coef
        q1 = x1 @ coef

        future = out.loc[valid_pairs["future_idx"].to_numpy()]
        prob = pd.to_numeric(future["prob_sent"], errors="coerce").to_numpy(dtype=float)
        action = pd.to_numeric(future["sent_value"], errors="coerce").to_numpy(
            dtype=float
        )
        tail = valid_pairs["tail_target"].to_numpy(dtype=float)
        common = (action - prob) * (tail - q_obs) + prob * (1.0 - prob) * (q1 - q0)

        start_idx = valid_pairs["start_idx"].to_numpy(dtype=int)
        for direction in DIRECTION_ORDER:
            g_value = pd.to_numeric(
                future[f"g_{direction}"], errors="coerce"
            ).to_numpy(dtype=float)
            contributions = pd.DataFrame(
                {"start_idx": start_idx, "value": g_value * common}
            )
            totals = contributions.groupby("start_idx", sort=False)["value"].sum()
            out.loc[totals.index, f"tail_phi_{direction}"] = totals.to_numpy()

        valid_start_idx = primary.loc[primary["pid"].isin(valid_pids)].index
        out.loc[valid_start_idx, "tail_fold"] = fold

    return out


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


def estimate_from_subset(subset: pd.DataFrame, pseudo_column: str) -> float:
    usable = subset[[pseudo_column]].dropna()
    if usable.empty:
        return np.nan
    return float(np.mean(usable[pseudo_column]))


def normal_ci(estimate: float, se: float) -> tuple[float, float]:
    if not np.isfinite(estimate) or not np.isfinite(se):
        return np.nan, np.nan
    return float(estimate - 1.96 * se), float(estimate + 1.96 * se)


def net_ratio_reportable(d_net: float, d_move: float) -> bool:
    if not np.isfinite(d_net) or abs(d_net) <= DENOMINATOR_TOL:
        return False
    if (
        np.isfinite(d_move)
        and d_move > DENOMINATOR_TOL
        and abs(d_net) / d_move < NET_RATIO_MIN_MOVE_FRACTION
    ):
        return False
    return True


def ratio_delta_summaries(
    subset: pd.DataFrame,
    pseudo_column: str,
    direction: str,
) -> dict[str, object]:
    columns = [
        "pid",
        pseudo_column,
        f"denom_net_{direction}",
        f"denom_move_{direction}",
        f"denom_kl_sq_{direction}",
    ]
    usable = subset[columns].dropna(subset=[pseudo_column]).copy()

    empty = {
        "theta_delta_se": np.nan,
        "theta_delta_ci_low": np.nan,
        "theta_delta_ci_high": np.nan,
    }
    for scale in ("net", "move", "kl"):
        empty.update(
            {
                f"theta_per_{scale}_se": np.nan,
                f"theta_per_{scale}_ci_low": np.nan,
                f"theta_per_{scale}_ci_high": np.nan,
                f"theta_per_{scale}_reportable": False,
            }
        )
    if usable.empty:
        return empty

    usable["_x"] = usable[pseudo_column]
    usable["_m"] = 1.0
    totals = usable.groupby("pid", sort=False).agg(
        x=("_x", "sum"),
        m=("_m", "sum"),
        net=(f"denom_net_{direction}", "sum"),
        move=(f"denom_move_{direction}", "sum"),
        kl_sq=(f"denom_kl_sq_{direction}", "sum"),
    )
    n_participants = totals.shape[0]
    if n_participants < 2:
        return empty

    mean_m = float(totals["m"].mean())
    if mean_m <= 0 or not np.isfinite(mean_m):
        return empty

    theta = float(totals["x"].mean() / mean_m)

    def se_from_if(values: pd.Series | np.ndarray) -> float:
        arr = np.asarray(values, dtype=float)
        if arr.size < 2 or not np.all(np.isfinite(arr)):
            return np.nan
        return float(np.std(arr, ddof=1) / np.sqrt(arr.size))

    result = dict(empty)
    theta_if = (totals["x"] - theta * totals["m"]) / mean_m
    theta_se = se_from_if(theta_if)
    theta_low, theta_high = normal_ci(theta, theta_se)
    result.update(
        {
            "theta_delta_se": theta_se,
            "theta_delta_ci_low": theta_low,
            "theta_delta_ci_high": theta_high,
        }
    )

    for scale in ("net", "move"):
        mean_c_total = float(totals[scale].mean())
        c_mean = mean_c_total / mean_m
        ratio = theta / c_mean if abs(c_mean) > DENOMINATOR_TOL else np.nan
        if np.isfinite(ratio) and abs(mean_c_total) > DENOMINATOR_TOL:
            ratio_if = (totals["x"] - ratio * totals[scale]) / mean_c_total
            ratio_se = se_from_if(ratio_if)
            ratio_low, ratio_high = normal_ci(ratio, ratio_se)
        else:
            ratio_se, ratio_low, ratio_high = np.nan, np.nan, np.nan
        if scale == "net":
            d_move = float(totals["move"].mean() / mean_m)
            reportable = net_ratio_reportable(c_mean, d_move)
        else:
            reportable = bool(np.isfinite(c_mean) and c_mean > DENOMINATOR_TOL)
        result.update(
            {
                f"theta_per_{scale}_se": ratio_se,
                f"theta_per_{scale}_ci_low": ratio_low,
                f"theta_per_{scale}_ci_high": ratio_high,
                f"theta_per_{scale}_reportable": reportable,
            }
        )

    mean_kl_sq_total = float(totals["kl_sq"].mean())
    kl_sq_mean = mean_kl_sq_total / mean_m
    kl_norm = float(np.sqrt(kl_sq_mean)) if kl_sq_mean >= 0 else np.nan
    ratio_kl = theta / kl_norm if kl_norm > DENOMINATOR_TOL else np.nan
    if np.isfinite(ratio_kl):
        kl_if = (totals["kl_sq"] - kl_sq_mean * totals["m"]) / mean_m
        kl_norm_if = kl_if / (2.0 * kl_norm)
        ratio_kl_if = (theta_if - ratio_kl * kl_norm_if) / kl_norm
        ratio_kl_se = se_from_if(ratio_kl_if)
        ratio_kl_low, ratio_kl_high = normal_ci(ratio_kl, ratio_kl_se)
    else:
        ratio_kl_se, ratio_kl_low, ratio_kl_high = np.nan, np.nan, np.nan
    result.update(
        {
            "theta_per_kl_se": ratio_kl_se,
            "theta_per_kl_ci_low": ratio_kl_low,
            "theta_per_kl_ci_high": ratio_kl_high,
            "theta_per_kl_reportable": bool(
                np.isfinite(kl_norm) and kl_norm > DENOMINATOR_TOL
            ),
        }
    )
    return result


def summarize_subset(
    df: pd.DataFrame,
    utility: UtilitySpec,
    direction: str,
    treatment: str,
    phase: str,
    message_type: str | None,
    prior_engagement: str | None,
    estimator: str,
) -> dict[str, object]:
    subset = df[(df["treatment"] == treatment) & (df["phase"] == phase)]
    if message_type is not None:
        subset = subset[subset["message_type"] == message_type]
    if prior_engagement == "opened":
        subset = subset[subset["_prior_app_open_value"].eq(1)]
    elif prior_engagement == "not_opened":
        subset = subset[subset["_prior_app_open_value"].eq(0)]
    elif prior_engagement is not None:
        raise ValueError(f"Unknown prior engagement stratum: {prior_engagement}")

    score_column = f"score_{direction}"
    if estimator == DIRECT_ESTIMATOR:
        subset = subset.copy()
        pseudo_column = "_pseudo_contribution"
        subset[pseudo_column] = subset[utility.column] * subset[score_column]
    elif estimator == TAIL_ESTIMATOR:
        if utility.name != TAIL_AUGMENTED_UTILITY:
            raise ValueError("Tail augmentation is implemented only for app opening.")
        pseudo_column = f"tail_phi_{direction}"
    else:
        raise ValueError(f"Unknown estimator: {estimator}")

    estimate = estimate_from_subset(subset, pseudo_column)
    usable = subset[[pseudo_column]].dropna()
    n_decision_points = int(usable.shape[0])
    n_participants = int(subset.loc[usable.index, "pid"].nunique())
    mean_prob = float(subset["prob_sent"].mean()) if len(subset) else np.nan
    usable_index = usable.index
    d_net = (
        float(subset.loc[usable_index, f"denom_net_{direction}"].mean())
        if len(usable_index)
        else np.nan
    )
    d_pos = (
        float(subset.loc[usable_index, f"denom_pos_{direction}"].mean())
        if len(usable_index)
        else np.nan
    )
    d_neg = (
        float(subset.loc[usable_index, f"denom_neg_{direction}"].mean())
        if len(usable_index)
        else np.nan
    )
    d_move = (
        float(subset.loc[usable_index, f"denom_move_{direction}"].mean())
        if len(usable_index)
        else np.nan
    )
    kl_sq = (
        float(subset.loc[usable_index, f"denom_kl_sq_{direction}"].mean())
        if len(usable_index)
        else np.nan
    )
    kl_norm = float(np.sqrt(kl_sq)) if np.isfinite(kl_sq) and kl_sq >= 0 else np.nan

    def ratio_or_nan(denominator: float) -> float:
        if (
            not np.isfinite(estimate)
            or not np.isfinite(denominator)
            or abs(denominator) <= DENOMINATOR_TOL
        ):
            return np.nan
        return float(estimate / denominator)

    row = {
        "treatment": treatment,
        "phase": phase,
        "phase_label": PHASE_LABELS.get(phase, phase),
        "message_type": message_type or "All",
        "prior_engagement": prior_engagement or "All",
        "prior_engagement_label": PRIOR_ENGAGEMENT_LABELS[prior_engagement or "All"],
        "utility": utility.name,
        "utility_label": utility.label,
        "utility_family": utility.family,
        "estimator": estimator,
        "estimator_label": ESTIMATOR_LABELS[estimator],
        "direction": direction,
        "direction_label": DIRECTION_LABELS[direction],
        "estimate": estimate,
        "se": np.nan,
        "ci_low": np.nan,
        "ci_high": np.nan,
        "n_decision_points": n_decision_points,
        "n_participants": n_participants,
        "mean_prob_sent": mean_prob,
        "d_net": d_net,
        "d_pos": d_pos,
        "d_neg": d_neg,
        "d_move": d_move,
        "kl_norm": kl_norm,
        "theta_per_net": ratio_or_nan(d_net),
        "theta_per_move": ratio_or_nan(d_move),
        "theta_per_kl": ratio_or_nan(kl_norm),
    }
    row.update(ratio_delta_summaries(subset, pseudo_column, direction))
    row["se"] = row["theta_delta_se"]
    row["ci_low"] = row["theta_delta_ci_low"]
    row["ci_high"] = row["theta_delta_ci_high"]
    return row


def make_all_estimates(df: pd.DataFrame, n_bootstrap: int, seed: int) -> pd.DataFrame:
    """Estimate all paper-facing LowSalt4Life rows from a prepared frame.

    ``n_bootstrap`` and ``seed`` are retained for compatibility with earlier
    commands; the reported intervals use participant-level Wald standard errors.
    """
    _ = n_bootstrap
    df = add_tail_augmented_app_open_pseudooutcomes(df, seed=seed)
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

    def estimators_for(treatment: str, utility: UtilitySpec) -> list[str]:
        if treatment == PRIMARY_TREATMENT and utility.name == TAIL_AUGMENTED_UTILITY:
            return [TAIL_ESTIMATOR, DIRECT_ESTIMATOR]
        return [DIRECT_ESTIMATOR]

    rows: list[dict[str, object]] = []
    for treatment in treatments:
        for phase in phases:
            for utility in UTILITY_SPECS:
                for direction in DIRECTION_ORDER:
                    for estimator in estimators_for(treatment, utility):
                        rows.append(
                            summarize_subset(
                                df,
                                utility,
                                direction,
                                treatment,
                                phase,
                                None,
                                None,
                                estimator,
                            )
                        )
            for message_type in message_types:
                for utility in UTILITY_SPECS:
                    for direction in DIRECTION_ORDER:
                        for estimator in estimators_for(treatment, utility):
                            rows.append(
                                summarize_subset(
                                    df,
                                    utility,
                                    direction,
                                    treatment,
                                    phase,
                                    message_type,
                                    None,
                                    estimator,
                                )
                            )
    return pd.DataFrame(rows)


def make_prior_engagement_curve_estimates(
    df: pd.DataFrame, n_bootstrap: int, seed: int
) -> pd.DataFrame:
    """Estimate dosage-effect curves stratified by previous app opening.

    This is a compact application display of the conditional moderation target
    with a discrete decision-time summary. It uses the primary fixed-probability
    arm, the long-run app-opening utility, and the common dosage direction.
    """
    if PRIMARY_TREATMENT not in set(df["treatment"].dropna()):
        return pd.DataFrame()

    _ = n_bootstrap
    df = add_tail_augmented_app_open_pseudooutcomes(df, seed=seed)
    rows: list[dict[str, object]] = []
    utility = UTILITY_SPECS[0]
    for phase_index, phase in enumerate(PHASE_LABELS, start=1):
        for prior_engagement in PRIOR_ENGAGEMENT_ORDER:
            for estimator in [TAIL_ESTIMATOR, DIRECT_ESTIMATOR]:
                row = summarize_subset(
                    df,
                    utility,
                    "dosage",
                    PRIMARY_TREATMENT,
                    phase,
                    None,
                    prior_engagement,
                    estimator,
                )
                row["phase_index"] = phase_index
                rows.append(row)
    return pd.DataFrame(rows)
