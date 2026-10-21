"""Local policy-gradient inputs at one operational start per participant.

The start is the first observed eligible decision on or after ``start_day``.
Participants without such a decision contribute zero to the gradient and KL
metric. Thus all fixed-arm participants remain in the population deployment
denominator; this is not a ratio conditional on having an eligible start.

Only complete-utility augmentation is used. For each selected participant,
the observed future-average engagement utility at the selected start is
repeated as the response for every subsequent decision. Later decisions with
missing outcomes remain in score sums. A selected start with zero observed
future outcomes is rejected, not dropped.

This module reads and writes no files. Participant contributions, operational
rows, participant identifiers, and fitted-model audits are in-memory seams
only and must never be exported.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import numpy as np
import pandas as pd

from application_lowsalt4life import analysis
from application_lowsalt4life.efficiency_comparison import (
    augmented_pair_contributions,
    calibrate_ratio_prefix,
)


DIRECTION_ORDER = ("dosage", "context_reallocation", "prior_engagement")
ESTIMATOR_ORDER = ("direct", "plain", "unit_prefix", "calibrated_prefix")
BASELINE_PROBABILITY = 0.8
PROBABILITY_TOLERANCE = 1e-10
ENGAGEMENT_WINDOW_MINUTES = 30
_BASE_WIDTH = 15
_FEATURE_WIDTH = 2 * _BASE_WIDTH


def _validated_policy_frame(prepared: pd.DataFrame) -> pd.DataFrame:
    required = {
        "pid", "treatment", "sent_value", "prob_sent", "app_open_value",
        "days_in_study", "date_created", "age", "gender", "message_type",
        "phase", "_prior_app_open_value", "_future_app_sum",
        "_future_app_count", "utility_longrun_app_open",
        *(f"g_{direction}" for direction in DIRECTION_ORDER),
    }
    missing = sorted(required.difference(prepared.columns))
    if missing:
        raise ValueError(f"prepared frame is missing required columns: {missing}")
    if not prepared.index.is_unique:
        raise ValueError("prepared decision-point indices must be unique")
    frame = prepared.loc[prepared["treatment"].eq(analysis.PRIMARY_TREATMENT)].copy()
    if frame.empty:
        raise ValueError("no primary fixed-arm participants are available")
    if frame["pid"].isna().any():
        raise ValueError("primary participant identifiers must be nonmissing")
    same_people = prepared.loc[prepared["pid"].isin(set(frame["pid"]))]
    if same_people.groupby("pid", sort=False)["treatment"].nunique(dropna=False).gt(1).any():
        raise ValueError("a primary participant cannot have multiple treatment labels")
    if not frame["phase"].isin(analysis.PHASE_LABELS).all():
        raise ValueError("primary decisions must have recognized phases")
    allowed_contexts = {
        analysis.MESSAGE_TYPE_GROCERY, analysis.MESSAGE_TYPE_RESTAURANT
    }
    invalid_contexts = int((~frame["message_type"].isin(allowed_contexts)).sum())
    if invalid_contexts:
        raise ValueError(
            f"{invalid_contexts} primary decisions have unknown policy contexts; "
            "only grocery and restaurant contexts are defined"
        )
    numeric = [
        "sent_value", "prob_sent", "days_in_study", "age",
        "_future_app_sum", "_future_app_count",
        *(f"g_{direction}" for direction in DIRECTION_ORDER),
    ]
    for column in numeric:
        values = pd.to_numeric(frame[column], errors="coerce").to_numpy(dtype=float)
        if not np.all(np.isfinite(values)):
            raise ValueError(f"primary-arm {column} must be finite")
        frame[column] = values
    if not frame["sent_value"].isin([0, 1]).all():
        raise ValueError("primary actions must be binary")
    if not np.allclose(
        frame["prob_sent"], BASELINE_PROBABILITY,
        rtol=0, atol=PROBABILITY_TOLERANCE,
    ):
        raise ValueError("the operational policy requires fixed-arm probability 0.8")
    if (frame["_future_app_count"] < 0).any():
        raise ValueError("future outcome counts must be nonnegative")
    outcomes = pd.to_numeric(frame["app_open_value"], errors="coerce")
    if (frame["app_open_value"].notna() & outcomes.isna()).any():
        raise ValueError("observed app-opening outcomes must be numeric")
    if not outcomes.dropna().isin([0, 1]).all():
        raise ValueError("observed app-opening outcomes must be finite binary values")
    frame["app_open_value"] = outcomes
    timestamps = pd.to_datetime(frame["date_created"], errors="coerce", utc=True)
    if timestamps.isna().any():
        raise ValueError(
            f"{int(timestamps.isna().sum())} primary decisions have invalid or missing timestamps"
        )
    frame["date_created"] = timestamps
    utility = pd.to_numeric(frame["utility_longrun_app_open"], errors="coerce")
    frame["utility_longrun_app_open"] = utility
    premature = 0
    for _, group in frame.groupby("pid", sort=False):
        if np.any(np.diff(group["days_in_study"].to_numpy()) < 0):
            raise ValueError("prepared participant rows must be chronologically ordered")
        elapsed = group["date_created"].diff()
        if elapsed.lt(pd.Timedelta(0)).any():
            raise ValueError("primary timestamps must be chronological per participant")
        prior = group["app_open_value"].shift()
        premature += int(
            (prior.notna() & elapsed.lt(pd.Timedelta(minutes=ENGAGEMENT_WINDOW_MINUTES))).sum()
        )
        expected_count = group["app_open_value"].notna().to_numpy()[::-1].cumsum()[::-1]
        expected_sum = group["app_open_value"].fillna(0).to_numpy()[::-1].cumsum()[::-1]
        positive = expected_count > 0
        if not (
            np.array_equal(group["_future_app_count"], expected_count)
            and np.allclose(group["_future_app_sum"], expected_sum, rtol=0, atol=1e-12)
            and np.allclose(
                group["utility_longrun_app_open"].to_numpy()[positive],
                expected_sum[positive] / expected_count[positive],
                rtol=0, atol=1e-12,
            )
        ):
            raise ValueError("prepared future utilities/counts are inconsistent with outcomes")
        expected_prior = np.select(
            [prior.eq(1).to_numpy(), prior.eq(0).to_numpy()],
            [1.0, -1.0], default=0.0,
        )
        observed_prior = pd.to_numeric(
            group["_prior_app_open_value"], errors="coerce"
        ).to_numpy(dtype=float)
        expected_context = np.where(
            group["message_type"].eq(analysis.MESSAGE_TYPE_GROCERY), 1.0, -1.0
        )
        if not (
            np.all(group["g_dosage"].to_numpy() == 1)
            and np.array_equal(group["g_context_reallocation"], expected_context)
            and np.array_equal(group["g_prior_engagement"], expected_prior)
            and np.allclose(observed_prior, prior.to_numpy(), equal_nan=True)
        ):
            raise ValueError("prepared directions/history do not match the prespecified policy features")
    if premature:
        raise ValueError(
            f"{premature} primary decisions occur before the previous 30-minute "
            "app-opening window closes; prior engagement is not established as predictable"
        )
    return frame


@dataclass
class _OperationalParticipant:
    pid: object
    active: bool
    base: np.ndarray
    gram: np.ndarray
    rhs: np.ndarray
    action: np.ndarray
    probability: np.ndarray
    features: np.ndarray
    prefix: np.ndarray
    utility: float
    direct: np.ndarray
    metric: np.ndarray


def _operational_cache(
    frame: pd.DataFrame, start_day: float
) -> tuple[list[_OperationalParticipant], pd.DataFrame]:
    cached = []
    row_blocks = []
    zero_selected_counts = 0
    for pid, group in frame.groupby("pid", sort=False):
        positions = np.flatnonzero(group["days_in_study"].to_numpy() >= start_day)
        if not len(positions):
            cached.append(
                _OperationalParticipant(
                    pid=pid, active=False, base=np.empty((0, _BASE_WIDTH)),
                    gram=np.zeros((_FEATURE_WIDTH, _FEATURE_WIDTH)),
                    rhs=np.zeros(_FEATURE_WIDTH),
                    action=np.empty(0), probability=np.empty(0),
                    features=np.empty((0, 3)), prefix=np.empty((0, 3)),
                    utility=0.0, direct=np.zeros(3), metric=np.zeros((3, 3)),
                )
            )
            continue
        position = int(positions[0])
        start = group.iloc[position]
        if start["_future_app_count"] <= 0:
            zero_selected_counts += 1
            continue
        utility = float(start["utility_longrun_app_open"])
        if not np.isfinite(utility):
            raise ValueError("selected operational starts must have finite full utilities")
        future = group.iloc[position:]
        start_index = group.index[position]
        pairs = pd.DataFrame(
            {"start_idx": start_index, "future_idx": future.index.to_numpy()}
        )
        design = analysis._tail_feature_matrix(frame, pairs)
        if design.shape[1] != _FEATURE_WIDTH:
            raise ValueError("the application continuation feature map has changed")
        base = design[:, :_BASE_WIDTH].copy()
        action = future["sent_value"].to_numpy(dtype=float)
        probability = future["prob_sent"].to_numpy(dtype=float)
        if not np.allclose(design[:, _BASE_WIDTH:], action[:, None] * base):
            raise ValueError("the application feature map must have [B,A*B] form")
        h = future[[f"g_{direction}" for direction in DIRECTION_ORDER]].to_numpy(dtype=float)
        increments = h * (action - probability)[:, None]
        prefix = np.vstack((np.zeros((1, 3)), np.cumsum(increments, axis=0)[:-1]))
        metric = h.T @ ((probability * (1 - probability))[:, None] * h)
        cached.append(
            _OperationalParticipant(
                pid=pid, active=True, base=base, gram=design.T @ design,
                rhs=design.T @ np.full(len(future), utility),
                action=action, probability=probability, features=h, prefix=prefix,
                utility=utility, direct=utility * increments.sum(axis=0), metric=metric,
            )
        )
        block = future[
            ["pid", "days_in_study", "prob_sent", *(f"g_{d}" for d in DIRECTION_ORDER)]
        ].copy()
        block["start_idx"] = start_index
        block["future_idx"] = future.index.to_numpy()
        block["observed_start_day"] = float(start["days_in_study"])
        row_blocks.append(block.reset_index(drop=True))
    if zero_selected_counts:
        raise ValueError(
            f"{zero_selected_counts} selected operational starts have zero future "
            "outcome counts; these participants cannot be silently dropped"
        )
    operational_columns = [
        "pid", "days_in_study", "prob_sent",
        *(f"g_{d}" for d in DIRECTION_ORDER),
        "start_idx", "future_idx", "observed_start_day",
    ]
    operational = (
        pd.concat(row_blocks, ignore_index=True)
        if row_blocks else pd.DataFrame(columns=operational_columns)
    )
    return cached, operational


def _fit_operational(
    cached: list[_OperationalParticipant], training: np.ndarray, ridge: float
) -> np.ndarray:
    if len(training) == 0:
        raise ValueError("a continuation fit requires training participants")
    if not any(cached[index].active for index in training):
        # A fixed zero regression remains a valid design-centered augmentation.
        return np.zeros(_FEATURE_WIDTH)
    gram = sum(cached[index].gram for index in training)
    rhs = sum(cached[index].rhs for index in training)
    penalty = ridge * np.eye(_FEATURE_WIDTH)
    penalty[0, 0] = 0
    try:
        coefficient = np.linalg.solve(gram + penalty, rhs)
    except np.linalg.LinAlgError:
        coefficient, *_ = np.linalg.lstsq(gram + penalty, rhs, rcond=None)
    if not np.all(np.isfinite(coefficient)):
        raise ValueError("continuation fitting produced nonfinite coefficients")
    return coefficient


def _evaluate_operational(
    person: _OperationalParticipant, coefficients: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    if not person.active:
        return np.zeros(3), np.zeros(3)
    q0 = person.base @ coefficients[:_BASE_WIDTH]
    contrast = person.base @ coefficients[_BASE_WIDTH:]
    common = augmented_pair_contributions(
        person.action, person.probability, np.ones(len(person.action)),
        np.full(len(person.action), person.utility), q0, q0 + contrast,
    )
    x = (person.features * common[:, None]).sum(axis=0)
    z = (
        person.prefix
        * (contrast * (person.action - person.probability))[:, None]
    ).sum(axis=0)
    return x, z


def estimate_policy_inputs(
    prepared_df: pd.DataFrame,
    *,
    start_day: float = 60,
    seed: int = 20261020,
    outer_folds: int = 5,
    inner_folds: int = 3,
    ridge: float = 1e-6,
    allow_small_sample: bool = False,
) -> dict[str, object]:
    """Return gradients, joint estimator covariances, and local KL metric.

    ``covariances[method]`` is Cov(Gamma_hat), already divided by the number
    of all primary participants. ``metric`` is the mean, over that same
    population, of sum p(1-p) h h' after the operational start. There is no
    division by the number with an observed operational start.

    With explicit two-person smoke mode, public Wald/covariance tables are
    marked unavailable. In-memory covariance arrays exist for deterministic
    audit only; callers must forbid optimization recommendations when
    metadata["inference_available"] is false.
    """
    if not np.isfinite(start_day) or start_day < 0:
        raise ValueError("start_day must be finite and nonnegative")
    if not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    if any(
        not isinstance(k, (int, np.integer)) or k < 2
        for k in (outer_folds, inner_folds)
    ):
        raise ValueError("outer_folds and inner_folds must be integers of at least two")
    if not np.isfinite(ridge) or ridge < 0:
        raise ValueError("ridge must be finite and nonnegative")
    frame = _validated_policy_frame(prepared_df)
    cached, operational = _operational_cache(frame, float(start_day))
    n = len(cached)
    if n < 2 or (n < 3 and not allow_small_sample):
        raise ValueError(
            "at least three primary participants are required; the two-person "
            "synthetic fixture needs allow_small_sample=True"
        )
    smoke = n < 3
    pids = np.asarray([person.pid for person in cached], dtype=object)
    active = np.asarray([person.active for person in cached], dtype=bool)
    fold_map = analysis._assign_pid_folds(pids, outer_folds, int(seed))
    folds = np.asarray([fold_map[pid] for pid in pids])
    contributions = {method: np.zeros((n, 3)) for method in ESTIMATOR_ORDER}
    contributions["direct"] = np.stack([person.direct for person in cached])
    diagnostics, fold_audit = [], {}
    for fold in np.unique(folds):
        training = np.flatnonzero(folds != fold)
        validation = np.flatnonzero(folds == fold)
        inner_x = np.zeros((len(training), 3))
        inner_z = np.zeros_like(inner_x)
        inner_models = []
        if len(training) >= 2:
            inner_seed = int(
                np.random.SeedSequence([int(seed), int(fold), 7603]).generate_state(1)[0]
            )
            inner_map = analysis._assign_pid_folds(
                pids[training], inner_folds, inner_seed
            )
            inner_ids = np.asarray([inner_map[pid] for pid in pids[training]])
            for inner_fold in np.unique(inner_ids):
                train_inner = training[inner_ids != inner_fold]
                valid_positions = np.flatnonzero(inner_ids == inner_fold)
                valid_inner = training[valid_positions]
                coefficient = _fit_operational(cached, train_inner, ridge)
                for position, index in zip(valid_positions, valid_inner):
                    inner_x[position], inner_z[position] = _evaluate_operational(
                        cached[index], coefficient
                    )
                inner_models.append(
                    {
                        "training_pids": tuple(pids[train_inner]),
                        "validation_pids": tuple(pids[valid_inner]),
                        "n_active_training": int(active[train_inner].sum()),
                        "coefficients": coefficient,
                    }
                )
        lambdas = np.zeros(3)
        for coordinate, direction in enumerate(DIRECTION_ORDER):
            # M=1 for every participant: this is ordinary centered covariance,
            # not a ratio restricted to the subset with an operational start.
            calibration = calibrate_ratio_prefix(
                inner_x[:, coordinate], inner_z[:, coordinate],
                np.ones(len(training)),
            )
            if len(training) < 2:
                calibration["status"] = "calibration_unavailable_small_sample"
            lambdas[coordinate] = calibration["lambda"]
            diagnostics.append(
                {
                    "outer_fold": int(fold), "direction": direction,
                    "n_active_training": int(active[training].sum()),
                    **calibration,
                }
            )
        coefficient = _fit_operational(cached, training, ridge)
        fold_audit[int(fold)] = {
            "training_pids": tuple(pids[training]),
            "validation_pids": tuple(pids[validation]),
            "n_active_training": int(active[training].sum()),
            "coefficients": coefficient,
            "inner_models": inner_models,
        }
        for index in validation:
            x, z = _evaluate_operational(cached[index], coefficient)
            contributions["plain"][index] = x
            contributions["unit_prefix"][index] = x - z
            contributions["calibrated_prefix"][index] = x - lambdas * z

    gradients = {method: values.mean(axis=0) for method, values in contributions.items()}
    covariances = {
        method: np.cov(values, rowvar=False, ddof=1) / n
        for method, values in contributions.items()
    }
    metric = np.stack([person.metric for person in cached]).mean(axis=0)
    n_active = int(active.sum())
    gradient_rows, covariance_rows, metric_rows = [], [], []
    for method in ESTIMATOR_ORDER:
        covariance = covariances[method]
        for coordinate, direction in enumerate(DIRECTION_ORDER):
            estimate = float(gradients[method][coordinate])
            se = (
                float(np.sqrt(max(0.0, covariance[coordinate, coordinate])))
                if not smoke else float("nan")
            )
            status = (
                "synthetic_smoke_only" if smoke
                else "no_eligible_starts" if n_active == 0
                else "degenerate_zero_variance" if se == 0
                else "ok"
            )
            gradient_rows.append(
                {
                    "estimator": method, "direction": direction,
                    "estimate": estimate, "se": se,
                    "ci_low": estimate - 1.96 * se,
                    "ci_high": estimate + 1.96 * se,
                    "status": status, "n_participants": n,
                    "n_active": n_active, "n_no_start": n - n_active,
                }
            )
            for other, direction_other in enumerate(DIRECTION_ORDER):
                covariance_rows.append(
                    {
                        "estimator": method, "direction_row": direction,
                        "direction_column": direction_other,
                        "covariance": (
                            float(covariance[coordinate, other])
                            if not smoke else float("nan")
                        ),
                        "status": "synthetic_smoke_only" if smoke else "ok",
                    }
                )
    for row, direction in enumerate(DIRECTION_ORDER):
        for column, direction_other in enumerate(DIRECTION_ORDER):
            metric_rows.append(
                {
                    "direction_row": direction,
                    "direction_column": direction_other,
                    "value": float(metric[row, column]),
                }
            )
    status_counts = Counter(row["status"] for row in diagnostics)
    metadata = {
        "primary_arm": analysis.PRIMARY_TREATMENT,
        "direction_order": list(DIRECTION_ORDER),
        "estimator_order": list(ESTIMATOR_ORDER),
        "baseline_probability": BASELINE_PROBABILITY,
        "probability_tolerance": PROBABILITY_TOLERANCE,
        "start_day": float(start_day),
        "operational_start": "first observed eligible decision on or after start_day",
        "target": (
            "population mean local future-average recorded-engagement derivative; "
            "one operational start per participant, zero if none"
        ),
        "population": (
            "all fixed-arm participants represented in the supplied input; "
            "participants absent entirely require a separate enrollment roster"
        ),
        "n_participants": n, "n_active": n_active, "n_no_start": n - n_active,
        "n_operational_decisions": int(len(operational)),
        "seed": int(seed), "outer_folds_requested": int(outer_folds),
        "outer_folds_used": int(len(np.unique(folds))),
        "inner_folds_requested": int(inner_folds), "ridge": float(ridge),
        "calibration_bounds": [0.0, 1.0],
        "calibration": (
            "coordinatewise nested participant cross-fitting; centered covariance "
            "of full-population participant X and Z, including inactive zeros; "
            "validation subtracts raw uncentered controls"
        ),
        "calibration_status_counts": dict(status_counts),
        "calibration_fallback_count": int(sum(
            count for status, count in status_counts.items() if status != "ok"
        )),
        "inference_available": not smoke,
        "scientific_inference_available": not smoke,
        "synthetic_smoke_only": smoke,
        "engagement_window_minutes": ENGAGEMENT_WINDOW_MINUTES,
        "engagement_timing_checked": True,
        "selected_start_count_policy": (
            "require positive future observed-outcome count at the selected start; "
            "later zero-count decisions remain in scores; no-start participants are zero"
        ),
        "covariance_scaling": "joint participant covariance divided by all-participant n",
        "metric_scaling": "mean of sum p(1-p) h h' over all primary participants",
        "inference_assumptions": (
            "independent participants, sequential fixed-arm randomization, a "
            "well-defined stopped-trajectory utility, predictable operational "
            "start/features, and stable square-integrable nuisance/calibration limits"
        ),
        "prospective_prior_engagement": (
            "use zero when the previous 30-minute outcome is unavailable or its "
            "window has not closed; observed data must pass the timing guard"
        ),
        "audit_only_keys_never_export": [
            "participant_contributions", "participant_ids", "operational_rows", "fold_audit"
        ],
    }
    return {
        "gradient_table": pd.DataFrame(gradient_rows),
        "covariance_long": pd.DataFrame(covariance_rows),
        "metric_long": pd.DataFrame(metric_rows),
        "gradients": gradients,
        "covariances": covariances,
        "metric": metric,
        "calibration_diagnostics": pd.DataFrame(diagnostics),
        "metadata": metadata,
        "participant_contributions": contributions,
        "participant_ids": pids,
        "operational_rows": operational,
        "fold_audit": fold_audit,
    }
