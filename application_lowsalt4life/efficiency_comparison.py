"""In-memory, participant-cross-fitted application efficiency comparisons.

The primary ``full_utility`` family regresses the same complete future-average
utility U_s for every (start s, future decision u) pair. Its centered-score
augmentation does not require the realized future outcome-count denominator
to be predictable. ``legacy_tail`` reproduces the existing truncated-tail
target and is an assumption-dependent diagnostic when that denominator is
determined by subsequent follow-up or missingness.

All starts must have a defined utility. In particular, this module rejects
zero future outcome counts instead of selecting starts using that future
event. Identification still requires a well-defined stopped-trajectory
utility, predictable starting-time selection, and the sequential
randomization model. Cross-fitting does not establish those assumptions.

This module performs no file access. Participant totals and fitted models
are returned only as in-memory audit seams and MUST NOT be exported.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import numpy as np
import pandas as pd

from application_lowsalt4life import analysis


FAMILIES = ("full_utility", "legacy_tail")
METHODS = ("plain", "unit_prefix", "calibrated_prefix")
F_METHODS = ("past_score_post_f", "past_score_post_f_restricted")
PHASES = tuple(analysis.PHASE_LABELS)
DIRECTIONS = tuple(analysis.DIRECTION_ORDER)


def _finite_vectors(*values: np.ndarray) -> list[np.ndarray]:
    arrays = [np.asarray(value, dtype=float) for value in values]
    if not arrays or arrays[0].ndim != 1:
        raise ValueError("inputs must be one-dimensional arrays")
    if any(a.shape != arrays[0].shape for a in arrays):
        raise ValueError("inputs must have identical shapes")
    if any(not np.all(np.isfinite(a)) for a in arrays):
        raise ValueError("inputs must be finite")
    return arrays


def prefix_contributions(
    actions: np.ndarray,
    probabilities: np.ndarray,
    directions: np.ndarray,
    contrasts: np.ndarray,
    start_ids: np.ndarray,
) -> np.ndarray:
    """Return each pair's prefix control, preserving the supplied pair order.

    Pairs for each start must appear in chronological future-decision order.
    Different starts may be interleaved. The prefix resets for each start and
    excludes the current pair. There is NO additional current-direction
    factor: the direction already enters each earlier centered score.
    """
    action, prob, g, delta = _finite_vectors(
        actions, probabilities, directions, contrasts
    )
    starts = np.asarray(start_ids)
    if starts.shape != action.shape:
        raise ValueError("start_ids must match the pair arrays")
    if not np.all((action == 0) | (action == 1)):
        raise ValueError("actions must be binary")
    if not np.all((prob > 0) & (prob < 1)):
        raise ValueError("probabilities must lie strictly between zero and one")
    running: dict[object, float] = {}
    result = np.empty(action.size, dtype=float)
    for index, start in enumerate(starts):
        previous = running.get(start, 0.0)
        residual = action[index] - prob[index]
        result[index] = previous * delta[index] * residual
        running[start] = previous + g[index] * residual
    return result


def augmented_pair_contributions(
    actions: np.ndarray,
    probabilities: np.ndarray,
    directions: np.ndarray,
    targets: np.ndarray,
    q0: np.ndarray,
    q1: np.ndarray,
) -> np.ndarray:
    """Evaluate g[e(target-Q(A))+p(1-p){Q(1)-Q(0)}] for each pair.

    For the primary family ``targets`` repeats the complete U_s at every
    future decision. The legacy diagnostic instead uses its truncated target.
    Keeping these targets distinct is essential with a future-dependent
    denominator.
    """
    action, prob, g, target, zero, one = _finite_vectors(
        actions, probabilities, directions, targets, q0, q1
    )
    if not np.all((action == 0) | (action == 1)):
        raise ValueError("actions must be binary")
    if not np.all((prob > 0) & (prob < 1)):
        raise ValueError("probabilities must lie strictly between zero and one")
    contrast = one - zero
    observed = zero + action * contrast
    return g * ((action - prob) * (target - observed) + prob * (1 - prob) * contrast)


def future_score_targets(
    probabilities: np.ndarray,
    directions: np.ndarray,
    contrasts: np.ndarray,
    start_ids: np.ndarray,
) -> np.ndarray:
    """Build J(s,k) = sum_{u>k} p_u(1-p_u) g_u delta(s,u).

    Directions must be a pair-by-direction matrix. Pairs for each start are
    chronological and may be interleaved. The current pair is excluded.
    These realized future sums are training RESPONSES, never predictors.
    """
    prob, delta = _finite_vectors(probabilities, contrasts)
    g = np.asarray(directions, dtype=float)
    starts = np.asarray(start_ids)
    if g.ndim != 2 or g.shape[0] != prob.size or not np.isfinite(g).all():
        raise ValueError("directions must be a finite pair-by-direction matrix")
    if starts.shape != prob.shape:
        raise ValueError("start_ids must match the pair arrays")
    if not np.all((prob > 0) & (prob < 1)):
        raise ValueError("probabilities must lie strictly between zero and one")
    result = np.zeros_like(g)
    running: dict[object, np.ndarray] = {}
    increments = (prob * (1 - prob) * delta)[:, None] * g
    for index in range(prob.size - 1, -1, -1):
        start = starts[index]
        later = running.get(start, np.zeros(g.shape[1]))
        result[index] = later
        running[start] = later + increments[index]
    return result


def future_score_contributions(
    actions: np.ndarray,
    probabilities: np.ndarray,
    contrasts: np.ndarray,
) -> np.ndarray:
    """Return (A_k-p_k) F(s,k), with no additional current g_k factor.

    The fitted contrast is evaluated from predictable history. In particular,
    a retrospectively final recorded row does not trigger a zero correction.
    """
    action, prob = _finite_vectors(actions, probabilities)
    f = np.asarray(contrasts, dtype=float)
    if f.ndim != 2 or f.shape[0] != action.size or not np.isfinite(f).all():
        raise ValueError("contrasts must be a finite pair-by-direction matrix")
    if not np.all((action == 0) | (action == 1)):
        raise ValueError("actions must be binary")
    if not np.all((prob > 0) & (prob < 1)):
        raise ValueError("probabilities must lie strictly between zero and one")
    return (action - prob)[:, None] * f


def calibrate_ratio_prefix(
    numerators: np.ndarray,
    controls: np.ndarray,
    counts: np.ndarray,
    *,
    bounds: tuple[float, float] = (0.0, 1.0),
    min_support: int = 2,
) -> dict[str, float | int | str]:
    """Calibrate the empirical participant-level phase-ratio variance.

    X_i and Z_i are sums over starts; M_i counts those starts. Every training
    participant is included, with zero totals when M_i=0. Both vectors are
    ratio-residualized:

      R_X = X - (sum X / sum M) M,
      R_Z = Z - (sum Z / sum M) M.

    The slope is Cov(R_X,R_Z)/Var(R_Z), with an intercept, clipped to bounds.
    Residualizing Z accounts for the empirical ratio denominator. In the
    population E[Z]=0, so it agrees with calibration against the raw control.
    Validation MUST still subtract the uncentered Z, not R_Z.
    """
    x, z, m = _finite_vectors(numerators, controls, counts)
    limits = np.asarray(bounds, dtype=float)
    if limits.shape != (2,) or not np.all(np.isfinite(limits)):
        raise ValueError("bounds must contain two finite numbers")
    if not limits[0] <= 0 <= limits[1]:
        raise ValueError("bounds must be ordered and include zero")
    if not isinstance(min_support, (int, np.integer)) or min_support < 2:
        raise ValueError("min_support must be an integer of at least two")
    if np.any(m < 0):
        raise ValueError("counts must be nonnegative")
    if np.any((m == 0) & ((x != 0) | (z != 0))):
        raise ValueError("participants with no starts must have zero totals")
    result: dict[str, float | int | str] = {
        "lambda": 0.0,
        "raw_lambda": 0.0,
        "theta": float("nan"),
        "theta_control": float("nan"),
        "calibration_variance": 0.0,
        "calibration_covariance": 0.0,
        "n_training_participants": int(x.size),
        "n_training_with_starts": int(np.count_nonzero(m)),
        "n_training_starts": float(m.sum()),
        "status": "unsupported_phase",
    }
    if m.sum() <= 0:
        return result
    theta = float(x.sum() / m.sum())
    theta_control = float(z.sum() / m.sum())
    result.update(theta=theta, theta_control=theta_control)
    if np.count_nonzero(m) < min_support:
        return result
    rx = x - theta * m
    rz = z - theta_control * m
    rx -= rx.mean()
    rz -= rz.mean()
    variance = float(np.mean(rz**2))
    covariance = float(np.mean(rx * rz))
    tolerance = max(
        np.finfo(float).tiny,
        100 * np.finfo(float).eps * float(np.mean(z**2)),
    )
    result.update(
        calibration_variance=variance, calibration_covariance=covariance
    )
    if variance <= tolerance:
        result["status"] = "constant_ratio_control"
        return result
    raw = covariance / variance
    result.update(
        raw_lambda=raw,
        **{"lambda": float(np.clip(raw, *limits))},
        status="ok",
    )
    return result


def summarize_participant_totals(
    numerators: np.ndarray,
    counts: np.ndarray,
    *,
    allow_inference: bool = True,
) -> dict[str, float | int | str]:
    """Estimate sum(X)/sum(M) with its participant-level ratio Wald SE."""
    x, m = _finite_vectors(numerators, counts)
    if np.any(m < 0):
        raise ValueError("counts must be nonnegative")
    if np.any((m == 0) & (x != 0)):
        raise ValueError("participants with no starts must have zero totals")
    result: dict[str, float | int | str] = {
        "estimate": float("nan"),
        "se": float("nan"),
        "ci_low": float("nan"),
        "ci_high": float("nan"),
        "n_participants": int(x.size),
        "n_participants_with_starts": int(np.count_nonzero(m)),
        "n_starts": int(m.sum()),
        "status": "no_starts",
    }
    if x.size == 0 or m.sum() <= 0:
        return result
    estimate = float(x.sum() / m.sum())
    result["estimate"] = estimate
    if not allow_inference:
        result["status"] = "synthetic_smoke_only"
        return result
    if x.size < 2 or np.count_nonzero(m) < 2:
        result["status"] = "insufficient_phase_participants"
        return result
    influence = (x - estimate * m) / m.mean()
    se = float(np.std(influence, ddof=1) / np.sqrt(x.size))
    result.update(
        se=se,
        ci_low=estimate - 1.96 * se,
        ci_high=estimate + 1.96 * se,
        status="ok" if se > 0 else "degenerate_zero_variance",
    )
    return result


@dataclass
class _ParticipantPairs:
    pid: object
    base: np.ndarray
    gram: np.ndarray
    rhs: np.ndarray
    targets: np.ndarray
    residual: np.ndarray
    probability: np.ndarray
    action: np.ndarray
    future_directions: np.ndarray
    prefix_scores: np.ndarray
    pair_phases: np.ndarray
    counts: np.ndarray
    direct: np.ndarray
    start_ids: np.ndarray
    future_positions: np.ndarray
    future_base: np.ndarray


def _validated_primary_frame(
    prepared: pd.DataFrame, *, engagement_history: str = "completed",
) -> pd.DataFrame:
    if engagement_history not in {"completed", "previous"}:
        raise ValueError("engagement_history must be 'completed' or 'previous'")
    required = {
        "pid", "treatment", "sent_value", "prob_sent", "app_open_value",
        "days_in_study", "date_created", "age", "gender", "message_type", "phase",
        "_prior_app_open_value", "_future_app_sum", "_future_app_count",
        "utility_longrun_app_open",
        *(f"g_{direction}" for direction in DIRECTIONS),
    }
    missing = sorted(required.difference(prepared.columns))
    if missing:
        raise ValueError(f"prepared frame is missing required columns: {missing}")
    frame = prepared.loc[
        prepared["treatment"].eq(analysis.PRIMARY_TREATMENT)
    ].copy()
    if frame.empty:
        raise ValueError("no primary fixed-arm participants are available")
    if frame["pid"].isna().any():
        raise ValueError("primary-arm participant identifiers must be nonmissing")
    primary_pids = set(frame["pid"])
    same_people = prepared.loc[prepared["pid"].isin(primary_pids)]
    if same_people.groupby("pid", sort=False)["treatment"].nunique(dropna=False).gt(1).any():
        raise ValueError("a primary participant cannot have multiple treatment labels")
    if not frame["phase"].isin(PHASES).all():
        raise ValueError("all primary-arm starts must have a recognized phase")
    future_counts = pd.to_numeric(
        frame["_future_app_count"], errors="coerce"
    ).to_numpy(dtype=float)
    unusable_count = int(np.count_nonzero(
        ~np.isfinite(future_counts) | (future_counts <= 0)
    ))
    if unusable_count:
        raise ValueError(
            f"{unusable_count} primary starts have zero, negative or nonfinite "
            "future outcome counts; future-dependent dropping is not permitted"
        )
    numeric = [
        "sent_value", "prob_sent", "days_in_study", "age",
        "_future_app_sum", "_future_app_count", "utility_longrun_app_open",
        *(f"g_{direction}" for direction in DIRECTIONS),
    ]
    for column in numeric:
        values = pd.to_numeric(frame[column], errors="coerce").to_numpy(dtype=float)
        if not np.all(np.isfinite(values)):
            if column in {"_future_app_count", "utility_longrun_app_open"}:
                raise ValueError(
                    "all starts need a finite utility and positive future outcome "
                    "count; future-dependent dropping is not permitted"
                )
            raise ValueError(f"primary-arm {column} must be finite")
        frame[column] = values
    if not frame["sent_value"].isin([0, 1]).all():
        raise ValueError("primary-arm actions must be binary")
    if not frame["prob_sent"].between(0, 1, inclusive="neither").all():
        raise ValueError("primary-arm probabilities must lie strictly between 0 and 1")
    if (frame["_future_app_count"] <= 0).any():
        raise ValueError("zero future outcome counts cannot be dropped or analyzed")
    outcome = pd.to_numeric(frame["app_open_value"], errors="coerce")
    if (frame["app_open_value"].notna() & outcome.isna()).any():
        raise ValueError("observed app-opening outcomes must be numeric")
    if not outcome.dropna().isin([0, 1]).all():
        raise ValueError("observed app-opening outcomes must be finite binary values")
    frame["app_open_value"] = outcome
    timestamps = pd.to_datetime(frame["date_created"], errors="coerce", utc=True)
    invalid_timestamps = int(timestamps.isna().sum())
    if invalid_timestamps:
        raise ValueError(
            f"{invalid_timestamps} primary decisions have invalid or missing timestamps"
        )
    frame["date_created"] = timestamps
    frame = frame.reset_index(drop=True)
    history_diagnostics = {
        "premature_previous_outcome_count": 0,
        "masked_previous_outcome_count": 0,
        "prior_engagement_direction_changed_count": 0,
        "closed_previous_outcome_count": 0,
        "same_timestamp_group_count": 0,
        "same_timestamp_row_count": 0,
        "n_primary_rows": int(len(frame)),
    }
    for _, group in frame.groupby("pid", sort=False):
        if np.any(np.diff(group["days_in_study"].to_numpy()) < 0):
            raise ValueError("prepared participant rows must be chronologically ordered")
        elapsed = group["date_created"].diff()
        if elapsed.lt(pd.Timedelta(0)).any():
            raise ValueError("primary decision timestamps must be chronological per participant")
        previous_outcome = group["app_open_value"].shift()
        previous_closed = elapsed.ge(pd.Timedelta(minutes=30))
        pending_previous = previous_outcome.notna() & ~previous_closed
        history_diagnostics["premature_previous_outcome_count"] += int(pending_previous.sum())
        history_diagnostics["closed_previous_outcome_count"] += int(
            (previous_outcome.notna() & previous_closed).sum()
        )
        tied = group["date_created"].duplicated(keep=False)
        history_diagnostics["same_timestamp_row_count"] += int(tied.sum())
        history_diagnostics["same_timestamp_group_count"] += int(
            group.loc[tied, "date_created"].nunique()
        )
        if engagement_history == "completed":
            # Keep the immediately previous opportunity, without backfilling
            # an older closed outcome when that previous window is pending.
            available_previous = previous_outcome.where(previous_closed)
            available_direction = np.select(
                [available_previous.eq(1), available_previous.eq(0)], [1.0, -1.0], default=0.0,
            )
            history_diagnostics["masked_previous_outcome_count"] += int(pending_previous.sum())
            history_diagnostics["prior_engagement_direction_changed_count"] += int(
                np.count_nonzero(group["g_prior_engagement"].to_numpy() != available_direction)
            )
            frame.loc[group.index, "_prior_app_open_value"] = available_previous
            frame.loc[group.index, "g_prior_engagement"] = available_direction
        expected_count = group["app_open_value"].notna().to_numpy()[::-1].cumsum()[::-1]
        expected_sum = (
            group["app_open_value"].fillna(0).to_numpy()[::-1].cumsum()[::-1]
        )
        if np.any(expected_count == 0):
            raise ValueError("zero future outcome counts require an explicit utility convention")
        if not (
            np.array_equal(group["_future_app_count"], expected_count)
            and np.allclose(group["_future_app_sum"], expected_sum, rtol=0, atol=1e-12)
            and np.allclose(
                group["utility_longrun_app_open"], expected_sum / expected_count,
                rtol=0, atol=1e-12,
            )
        ):
            raise ValueError("prepared future utilities/counts are inconsistent with outcomes")
    premature_prior_outcomes = history_diagnostics["premature_previous_outcome_count"]
    if engagement_history == "previous" and premature_prior_outcomes:
        raise ValueError(
            f"{premature_prior_outcomes} primary decisions occur before the previous "
            "30-minute app-opening window closes; prior engagement is not "
            "established as predictable"
        )
    frame.attrs["engagement_history_diagnostics"] = history_diagnostics
    return frame


def _participant_cache(frame: pd.DataFrame) -> list[_ParticipantPairs]:
    """Build each participant's pair features once, plus regression statistics."""
    cached = []
    phase_ids = {phase: index for index, phase in enumerate(PHASES)}
    for pid, group in frame.groupby("pid", sort=False):
        index = group.index.to_numpy()
        start, future = np.triu_indices(len(group))
        pairs = pd.DataFrame(
            {"start_idx": index[start], "future_idx": index[future]}
        )
        features = analysis._tail_feature_matrix(frame, pairs)
        # The existing feature map is [B, A, A*B_without_intercept] = [B,A*B].
        width = features.shape[1] // 2
        if features.shape[1] != 2 * width:
            raise ValueError("the application feature map must have [B,A*B] form")
        base = features[:, :width].copy()
        action = group["sent_value"].to_numpy(dtype=float)
        prob = group["prob_sent"].to_numpy(dtype=float)
        if not np.allclose(features[:, width:], action[future, None] * base):
            raise ValueError("the application action-interaction feature map changed")
        g = group[[f"g_{direction}" for direction in DIRECTIONS]].to_numpy(dtype=float)
        e = action - prob
        increments = g * e[:, None]
        timestamps = group["date_created"].to_numpy(dtype="datetime64[ns]")
        strictly_earlier = np.searchsorted(timestamps, timestamps, side="left")
        closed = np.searchsorted(
            timestamps, timestamps - np.timedelta64(30, "m"), side="right",
        )
        before = np.vstack((np.zeros((1, len(DIRECTIONS))), np.cumsum(increments, axis=0)))
        # Assignment order within a tied timestamp is not established by a
        # sort key. Exclude the whole tied block from predictable controls.
        prefix = before[np.maximum(start, strictly_earlier[future])] - before[start]
        outcome = group["app_open_value"]
        observed = np.r_[0.0, outcome.notna().to_numpy().cumsum()]
        opened = np.r_[0.0, outcome.fillna(0).to_numpy().cumsum()]
        since_start_end = np.maximum(start, closed[future])
        # Only outcomes whose full 30-minute windows have closed enter this
        # map. Since-start totals exclude assignments before the start even
        # when their windows close after the start.
        # Scaling uses a fixed 180-day constant, never the eventual row count.
        future_base = np.column_stack(
            (
                base, prefix / np.sqrt(180.0),
                opened[closed[future]] / 180.0,
                observed[closed[future]] / 180.0,
                (opened[since_start_end] - opened[start]) / 180.0,
                (observed[since_start_end] - observed[start]) / 180.0,
            )
        )
        utility = group["utility_longrun_app_open"].to_numpy(dtype=float)
        future_sum = group["_future_app_sum"].to_numpy(dtype=float)
        future_count = group["_future_app_count"].to_numpy(dtype=float)
        targets = np.column_stack(
            (utility[start], future_sum[future] / future_count[start])
        )
        phases = group["phase"].map(phase_ids).to_numpy(dtype=int)
        counts = np.bincount(phases, minlength=len(PHASES)).astype(float)
        direct = np.zeros((len(PHASES), len(DIRECTIONS)))
        future_score = np.cumsum(increments[::-1], axis=0)[::-1]
        np.add.at(direct, phases, utility[:, None] * future_score)
        cached.append(
            _ParticipantPairs(
                pid=pid, base=base, gram=features.T @ features,
                rhs=features.T @ targets, targets=targets,
                residual=e[future], probability=prob[future], action=action[future],
                future_directions=g[future], prefix_scores=prefix,
                pair_phases=phases[start], counts=counts, direct=direct,
                start_ids=start, future_positions=future,
                future_base=future_base,
            )
        )
    return cached


def _fit_coefficients(
    cached: list[_ParticipantPairs], indices: np.ndarray, ridge: float
) -> dict[str, np.ndarray]:
    if len(indices) == 0:
        raise ValueError("a continuation fit cannot have an empty training sample")
    gram = sum((cached[index].gram for index in indices))
    rhs = sum((cached[index].rhs for index in indices))
    regularizer = ridge * np.eye(gram.shape[0])
    regularizer[0, 0] = 0
    try:
        coefficients = np.linalg.solve(gram + regularizer, rhs)
    except np.linalg.LinAlgError:
        coefficients, *_ = np.linalg.lstsq(gram + regularizer, rhs, rcond=None)
    if not np.all(np.isfinite(coefficients)):
        raise ValueError("continuation regression produced nonfinite coefficients")
    return {family: coefficients[:, index].copy() for index, family in enumerate(FAMILIES)}


def _evaluate(
    person: _ParticipantPairs, coefficients: dict[str, np.ndarray]
) -> tuple[np.ndarray, np.ndarray]:
    shape = (len(FAMILIES), len(PHASES), len(DIRECTIONS))
    x = np.zeros(shape)
    z = np.zeros(shape)
    width = person.base.shape[1]
    for family_index, family in enumerate(FAMILIES):
        coef = coefficients[family]
        contrast = person.base @ coef[width:]
        q0 = person.base @ coef[:width]
        common = augmented_pair_contributions(
            person.action, person.probability, np.ones_like(person.action),
            person.targets[:, family_index], q0, q0 + contrast,
        )
        np.add.at(
            x[family_index], person.pair_phases,
            person.future_directions * common[:, None],
        )
        np.add.at(
            z[family_index], person.pair_phases,
            person.prefix_scores * (contrast * person.residual)[:, None],
        )
    return x, z


def _future_model_matrix(person: _ParticipantPairs, model: str) -> np.ndarray:
    if model == "full":
        return np.column_stack(
            (person.future_base, person.action[:, None] * person.future_base)
        )
    if model == "restricted":
        return np.column_stack((person.future_base, person.action))
    raise ValueError("unknown future-score model")


def _fit_future_score_models(
    cached: list[_ParticipantPairs],
    indices: np.ndarray,
    targets: dict[int, np.ndarray],
    ridge: float,
) -> tuple[dict[str, dict[str, object]], list[dict[str, object]]]:
    """Fit F only, reusing inner-held-out full-utility Q contrasts for J."""
    expected = {int(index) for index in indices}
    if (targets and set(targets) != expected) or (len(indices) >= 2 and not targets):
        raise ValueError("future-score responses must cover every outer training participant")
    models, diagnostics = {}, []
    for model in ("full", "restricted"):
        width = _future_model_matrix(cached[indices[0]], model).shape[1]
        gram = np.zeros((width, width))
        rhs = np.zeros((width, len(DIRECTIONS)))
        target_squares = np.zeros(len(DIRECTIONS))
        n_rows = 0
        for index in indices:
            features = _future_model_matrix(cached[index], model)
            response = targets.get(int(index))
            if response is None:
                continue
            gram += features.T @ features
            rhs += features.T @ response
            target_squares += np.sum(response**2, axis=0)
            n_rows += len(response)
        regularizer = ridge * np.eye(width)
        regularizer[0, 0] = 0.0
        if n_rows:
            try:
                coefficients = np.linalg.solve(gram + regularizer, rhs)
            except np.linalg.LinAlgError:
                coefficients, *_ = np.linalg.lstsq(gram + regularizer, rhs, rcond=None)
            status = "ok"
        else:
            # No in-sample-Q substitution: the two-person smoke fixture has
            # no inner held-out Q responses. Its F control is explicitly zero.
            coefficients = np.zeros_like(rhs)
            status = "future_score_unavailable_small_sample_zero_control"
        if not np.isfinite(coefficients).all():
            raise ValueError("future-score regression produced nonfinite coefficients")
        rank = int(np.linalg.matrix_rank(gram))
        models[model] = {
            "coefficients": coefficients, "status": status,
            "base_width": int(cached[indices[0]].future_base.shape[1]),
            "n_training_pairs": n_rows, "design_rank": rank,
            "n_coefficients": width,
        }
        squared_error = np.maximum(
            0.0,
            target_squares - 2 * np.sum(coefficients * rhs, axis=0)
            + np.sum(coefficients * (gram @ coefficients), axis=0),
        )
        for di, direction in enumerate(DIRECTIONS):
            diagnostics.append({
                "model": model, "direction": direction, "status": status,
                "n_training_participants": int(len(indices)),
                "n_training_pairs": int(n_rows), "design_rank": rank,
                "n_coefficients": width,
                "rank_deficient": bool(rank < width),
                "target_rms": float(np.sqrt(target_squares[di] / n_rows)) if n_rows else float("nan"),
                "training_residual_rms": float(np.sqrt(squared_error[di] / n_rows)) if n_rows else float("nan"),
                "response_source": "inner_heldout_q" if n_rows else "unavailable",
            })
    return models, diagnostics


def _evaluate_future_score(
    person: _ParticipantPairs, models: dict[str, dict[str, object]]
) -> dict[str, np.ndarray]:
    result = {}
    for model, fitted in models.items():
        coefficients = fitted["coefficients"]
        if model == "full":
            contrast = person.future_base @ coefficients[person.future_base.shape[1]:]
        else:
            contrast = np.broadcast_to(coefficients[-1], (len(person.action), len(DIRECTIONS)))
        pairs = future_score_contributions(person.action, person.probability, contrast)
        totals = np.zeros((len(PHASES), len(DIRECTIONS)))
        np.add.at(totals, person.pair_phases, pairs)
        result[model] = totals
    return result


def run_comparison(
    prepared_df: pd.DataFrame,
    *,
    seed: int = 20261020,
    outer_folds: int = 5,
    inner_folds: int = 3,
    ridge: float = 1e-6,
    allow_small_sample: bool = False,
    engagement_history: str = "completed",
) -> dict[str, object]:
    """Compare full-utility and legacy-tail estimators on identical starts.

    The returned ``participant_totals`` and ``fold_models`` are in-memory
    audit seams containing participant information; callers must not export
    them. All other tables are aggregates. Two-person smoke mode requires
    explicit opt-in, sets unavailable calibration coefficients and F controls
    to zero, and suppresses scientific Wald inference. F responses use only
    inner-held-out full-utility Q contrasts; the full and restricted F fits
    share these responses and leave the Q fits unchanged. Completed-history
    mode masks an unavailable immediately previous engagement outcome in Q
    and its supporting direction; previous-history mode retains the old
    short-gap rejection. Neither mode changes rows or the future utility.
    """
    if not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    if any(
        not isinstance(k, (int, np.integer)) or k < 2
        for k in (outer_folds, inner_folds)
    ):
        raise ValueError("outer_folds and inner_folds must be integers of at least two")
    if not np.isfinite(ridge) or ridge < 0:
        raise ValueError("ridge must be finite and nonnegative")
    frame = _validated_primary_frame(prepared_df, engagement_history=engagement_history)
    cached = _participant_cache(frame)
    n = len(cached)
    if n < 2 or (n < 3 and not allow_small_sample):
        raise ValueError(
            "at least three primary participants are required; the two-person "
            "synthetic fixture needs allow_small_sample=True"
        )
    smoke = n < 3
    pids = np.asarray([person.pid for person in cached], dtype=object)
    fold_map = analysis._assign_pid_folds(pids, outer_folds, int(seed))
    folds = np.asarray([fold_map[pid] for pid in pids])
    counts = np.stack([person.counts for person in cached])
    shape = (n, len(FAMILIES), len(PHASES), len(DIRECTIONS))
    numerators = {method: np.zeros(shape) for method in (*METHODS, *F_METHODS)}
    controls = np.zeros(shape)
    future_controls = {model: np.zeros((n, len(PHASES), len(DIRECTIONS)))
                       for model in ("full", "restricted")}
    selected = np.zeros(shape)
    diagnostics = []
    future_diagnostics = []
    fold_models = {}
    for fold in np.unique(folds):
        training = np.flatnonzero(folds != fold)
        validation = np.flatnonzero(folds == fold)
        inner_x = np.zeros((len(training), *shape[1:]))
        inner_z = np.zeros_like(inner_x)
        inner_models = []
        future_targets = {}
        if len(training) >= 2:
            inner_seed = int(
                np.random.SeedSequence([int(seed), int(fold), 9241]).generate_state(1)[0]
            )
            inner_map = analysis._assign_pid_folds(
                pids[training], inner_folds, inner_seed
            )
            inner_ids = np.asarray([inner_map[pid] for pid in pids[training]])
            for inner_fold in np.unique(inner_ids):
                train_inner = training[inner_ids != inner_fold]
                valid_positions = np.flatnonzero(inner_ids == inner_fold)
                valid_inner = training[valid_positions]
                coef_inner = _fit_coefficients(cached, train_inner, ridge)
                for position, participant in zip(valid_positions, valid_inner):
                    inner_x[position], inner_z[position] = _evaluate(
                        cached[participant], coef_inner
                    )
                    person = cached[participant]
                    q = coef_inner["full_utility"]
                    contrast = person.base @ q[person.base.shape[1]:]
                    future_targets[int(participant)] = future_score_targets(
                        person.probability, person.future_directions,
                        contrast, person.start_ids,
                    )
                inner_models.append(
                    {
                        "training_pids": tuple(pids[train_inner]),
                        "validation_pids": tuple(pids[valid_inner]),
                        "coefficients": coef_inner,
                    }
                )
        lambdas = np.zeros(shape[1:])
        for fi, family in enumerate(FAMILIES):
            for pi, phase in enumerate(PHASES):
                for di, direction in enumerate(DIRECTIONS):
                    calibration = calibrate_ratio_prefix(
                        inner_x[:, fi, pi, di], inner_z[:, fi, pi, di],
                        counts[training, pi],
                    )
                    if len(training) < 2:
                        calibration["status"] = "calibration_unavailable_small_sample"
                    lambdas[fi, pi, di] = calibration["lambda"]
                    diagnostics.append(
                        {
                            "outer_fold": int(fold), "family": family,
                            "phase": phase, "direction": direction, **calibration,
                        }
                    )
        coefficients = _fit_coefficients(cached, training, ridge)
        future_models, future_rows = _fit_future_score_models(
            cached, training, future_targets, ridge
        )
        future_diagnostics.extend({"outer_fold": int(fold), **row} for row in future_rows)
        fold_models[int(fold)] = {
            "training_pids": tuple(pids[training]),
            "validation_pids": tuple(pids[validation]),
            "coefficients": coefficients,
            "inner_models": inner_models,
            "future_score_models": future_models,
        }
        for participant in validation:
            x, z = _evaluate(cached[participant], coefficients)
            numerators["plain"][participant] = x
            numerators["unit_prefix"][participant] = x - z
            numerators["calibrated_prefix"][participant] = x - lambdas * z
            f_totals = _evaluate_future_score(cached[participant], future_models)
            for method, model in zip(F_METHODS, ("full", "restricted")):
                numerators[method][participant, 0] = x[0] - z[0] - f_totals[model]
                future_controls[model][participant] = f_totals[model]
            controls[participant] = z
            selected[participant] = lambdas

    direct = np.stack([person.direct for person in cached])
    totals_rows, estimate_rows, paired_rows = [], [], []
    for fi, family in enumerate(FAMILIES):
        for pi, phase in enumerate(PHASES):
            m = counts[:, pi]
            for di, direction in enumerate(DIRECTIONS):
                method_totals = {
                    method: numerators[method][:, fi, pi, di] for method in METHODS
                }
                if family == "full_utility":
                    method_totals = {
                        "direct": direct[:, pi, di], **method_totals,
                        **{method: numerators[method][:, fi, pi, di] for method in F_METHODS},
                    }
                summaries = {
                    method: summarize_participant_totals(x, m, allow_inference=not smoke)
                    for method, x in method_totals.items()
                }
                plain_se = summaries["plain"]["se"]
                for method, x in method_totals.items():
                    summary = summaries[method].copy()
                    if family == "legacy_tail" and summary["status"] == "ok":
                        summary["status"] = "assumption_dependent_diagnostic"
                    ratio = (
                        float(summary["se"] / plain_se)
                        if np.isfinite(plain_se) and plain_se > 0
                        else float("nan")
                    )
                    estimate_rows.append(
                        {
                            "family": family, "phase": phase, "direction": direction,
                            "estimator": method, **summary,
                            "se_ratio_vs_plain": ratio,
                            "variance_ratio_vs_plain": ratio**2,
                        }
                    )
                    for participant in range(n):
                        totals_rows.append(
                            {
                                "pid": pids[participant],
                                "outer_fold": int(folds[participant]),
                                "family": family, "phase": phase,
                                "direction": direction, "estimator": method,
                                "numerator": float(x[participant]),
                                "denominator": float(m[participant]),
                                "control": float(controls[participant, fi, pi, di]),
                                "future_control": (
                                    float(future_controls[
                                        "full" if method == F_METHODS[0] else "restricted"
                                    ][participant, pi, di])
                                    if method in F_METHODS else 0.0
                                ),
                                "lambda": (
                                    float(selected[participant, fi, pi, di])
                                    if method == "calibrated_prefix"
                                    else (1.0 if method in ("unit_prefix", *F_METHODS) else 0.0)
                                ),
                            }
                        )
                comparisons = [
                    ("unit_prefix", "plain"), ("calibrated_prefix", "plain"),
                    ("calibrated_prefix", "unit_prefix"),
                ]
                if family == "full_utility":
                    comparisons.extend([
                        ("plain", "direct"),
                        (F_METHODS[0], "plain"),
                        (F_METHODS[0], "unit_prefix"),
                        (F_METHODS[0], "calibrated_prefix"),
                        (F_METHODS[1], "unit_prefix"),
                        (F_METHODS[1], F_METHODS[0]),
                    ])
                for method, reference in comparisons:
                    difference = method_totals[method] - method_totals[reference]
                    summary = summarize_participant_totals(
                        difference, m, allow_inference=not smoke
                    )
                    status = summary["status"]
                    if family == "legacy_tail" and status == "ok":
                        status = "assumption_dependent_diagnostic"
                    paired_rows.append(
                        {
                            "family": family, "phase": phase, "direction": direction,
                            "estimator": method, "reference": reference,
                            "estimate_difference": summary["estimate"],
                            "se_difference": summary["se"],
                            "ci_low": summary["ci_low"], "ci_high": summary["ci_high"],
                            "n_participants": n, "n_starts": summary["n_starts"],
                            "status": status,
                        }
                    )
    status_counts = Counter(row["status"] for row in diagnostics)
    future_status_counts = Counter(row["status"] for row in future_diagnostics)
    metadata = {
        "primary_arm": analysis.PRIMARY_TREATMENT,
        "utility": "future average of observed app-opening outcomes",
        "primary_family": "full_utility",
        "diagnostic_family": "legacy_tail",
        "seed": int(seed), "outer_folds_requested": int(outer_folds),
        "outer_folds_used": int(len(np.unique(folds))),
        "inner_folds_requested": int(inner_folds), "ridge": float(ridge),
        "coefficient_bounds": [0.0, 1.0],
        "n_primary_participants": n, "n_primary_starts": int(len(frame)),
        "synthetic_smoke_only": smoke,
        "scientific_inference_available": not smoke,
        "small_sample_warning": (
            "few independent participants; asymptotic Wald inference may be unstable"
            if n < 20 else None
        ),
        "calibration_status_counts": dict(status_counts),
        "calibration_fallback_count": int(sum(
            count for status, count in status_counts.items() if status != "ok"
        )),
        "future_score_status_counts": dict(future_status_counts),
        "future_score_fallback_count": int(sum(
            count for status, count in future_status_counts.items() if status != "ok"
        )),
        "future_score_models": {
            "full": "predictable base and all treatment-by-base interactions",
            "restricted": "same predictable base, treatment main effect only",
        },
        "future_score_features": (
            "Q start/current-history base using available previous engagement; "
            "accumulated scores at strictly earlier timestamps for each direction; "
            "app-opening sums/counts whose 30-minute windows are closed before the "
            "current assignment, with since-start totals restricted to assignments "
            "at or after the start; fixed 180 scaling; no future "
            "counts, future outcomes, eventual duration, or last-record indicator"
        ),
        "future_score_response": (
            "J(s,k)=sum_{u>k} p_u(1-p_u)g_u delta(s,u), using inner-held-out "
            "full-utility Q contrasts within the outer training participants"
        ),
        "future_score_control": (
            "subtract raw (A_k-p_k) fitted F(s,k) at k>=s; no extra current g; "
            "no retrospective final-row zero mask; unit past-score subtraction "
            "and final Q fits are common to both F comparators"
        ),
        "future_score_scope": (
            "full_utility only; post-start controls for a pooled random-count "
            "phase ratio; no pre-start correction or full-efficiency claim"
        ),
        "future_score_small_sample_fallback": (
            "zero F when inner participant Q fitting is unavailable; the "
            "two-person synthetic smoke run tests I/O, not learned F or inference"
        ),
        "degenerate_direction_count": int(sum(
            np.all(frame[f"g_{direction}"].to_numpy() == 0)
            for direction in DIRECTIONS
        )),
        "zero_future_count_policy": "reject; never drop starts based on future counts",
        "engagement_window_minutes": 30,
        "engagement_timing_checked": True,
        "engagement_history": engagement_history,
        "engagement_history_diagnostics": frame.attrs["engagement_history_diagnostics"],
        "engagement_history_definition": (
            "immediately previous opportunity's observed engagement is available "
            "only at or after its assignment timestamp plus 30 minutes; pending "
            "or missing previous outcomes are unavailable, with no older-outcome backfill"
            if engagement_history == "completed" else
            "historical previous-opportunity engagement; reject an observed previous "
            "outcome whose 30-minute window is still pending"
        ),
        "engagement_availability_assumptions": (
            "date_created records actual assignment time; the finalized 30-minute "
            "engagement outcome and its observed/missing status are available at "
            "assignment time plus 30 minutes. At an exact shared endpoint, window "
            "closure is assumed to precede the next assignment. Recorded row order "
            "still defines the immediately previous opportunity and utility when "
            "timestamps tie; excluding tied assignments from controls does not "
            "validate that sequence or the joint assignment law"
        ),
        "prior_engagement_direction_note": (
            "completed mode sets g_prior_engagement to +1/-1 for the available "
            "immediately previous outcome and zero otherwise; this can change the "
            "supporting prior-engagement direction relative to the historical "
            "analysis. Dosage, logged-policy and context directions, rows, starts "
            "and complete future utilities are unchanged"
        ),
        "past_score_history_definition": (
            "controls include scores from assignments at or after the start and "
            "strictly earlier timestamps than the current assignment; all same-time "
            "assignments are excluded. This timestamp-safe control need not equal "
            "the full index-ordered past-score C, and no full C-efficiency claim is made"
        ),
        "phase_aggregation": (
            "ratio of participant numerator and start-count totals; all primary "
            "participants, including zero-start participants, enter every phase"
        ),
        "calibration": (
            "nested participant folds; covariance/variance of ratio-residualized "
            "X and Z; clip [0,1]; subtract raw uncentered Z on validation"
        ),
        "inference_assumptions": (
            "independent primary-arm trajectories, sequential randomization, "
            "well-defined stopped-trajectory utility, predictable start selection, "
            "and stable square-integrable nuisance/calibration limits; phase ratios "
            "are not claimed exactly unbiased in finite samples"
        ),
        "legacy_tail_caveat": (
            "assumption-dependent diagnostic: the realized future outcome-count "
            "denominator need not be predictable, so truncating past utility "
            "need not preserve the full-utility target"
        ),
        "uncertainty_note": (
            "SE ratios are descriptive estimated variance comparisons, not "
            "Monte Carlo efficiency ratios or evidence of a guaranteed gain"
        ),
        "audit_only_keys_never_export": ["participant_totals", "fold_models"],
    }
    return {
        "estimates": pd.DataFrame(estimate_rows),
        "paired_differences": pd.DataFrame(paired_rows),
        "calibration_diagnostics": pd.DataFrame(diagnostics),
        "future_score_diagnostics": pd.DataFrame(future_diagnostics),
        "metadata": metadata,
        "participant_totals": pd.DataFrame(totals_rows),
        "fold_models": fold_models,
    }
