"""In-memory, participant-cross-fitted application efficiency comparisons.

The primary ``full_utility`` family regresses the same complete future-average
utility U_s for every (start s, future decision u) pair. Its centered-score
augmentation does not require the realized future outcome-count denominator
to be predictable. ``legacy_tail`` reproduces the existing truncated-tail
target and is an assumption-dependent diagnostic when that denominator is
determined by subsequent follow-up or missingness.

All starts must have a defined utility. For engagement this module rejects
zero future outcome counts instead of selecting starts using that future
event. The SBP option repeats one fixed baseline-minus-final utility at every
pair, uses only the full-utility family, and requires both endpoints for every
primary participant. Identification still requires a well-defined stopped-trajectory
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
from incremental_effects.continuation import ridge_from_moments
from incremental_effects.inference import standard_error, wald_interval
from incremental_effects.scores import augmented_contributions, future_score_control


FAMILIES = ("full_utility", "legacy_tail")
OUTCOME_CODES = ("longrun_app_open", "sbp_improvement_10mmhg")
SBP_REPEATED_VALUE_ATOL = 1e-10
METHODS = ("plain", "unit_prefix", "calibrated_prefix")
F_METHODS = ("past_score_post_f", "past_score_post_f_restricted")
PHASES = tuple(analysis.PHASE_LABELS)
DIRECTIONS = tuple(analysis.DIRECTION_ORDER)


def _outcome_families(outcome: str) -> tuple[str, ...]:
    if outcome not in OUTCOME_CODES:
        raise ValueError("outcome must be 'longrun_app_open' or 'sbp_improvement_10mmhg'")
    return FAMILIES if outcome == "longrun_app_open" else ("full_utility",)


def audit_sbp_endpoints(frame: pd.DataFrame) -> dict:
    """Report only aggregate endpoint validity; never remove rows or expose IDs."""
    required = {"pid", "treatment", "baseline_sbp", "last_sbp"}
    missing = sorted(required.difference(frame.columns))
    report = {
        "schema_version": 1, "status": "blocked" if missing else "ok",
        "primary_arm": analysis.PRIMARY_TREATMENT,
        "missing_required_columns": missing, "counts": {},
        "blocking_issues": ["missing_required_columns"] if missing else [],
        "consistency_atol_mmhg": SBP_REPEATED_VALUE_ATOL,
        "utility_definition": "(baseline_sbp - last_sbp) / 10; positive means lower final SBP",
        "sample_policy": "Every retained primary row needs both endpoints; no silent complete-case selection",
    }
    if missing:
        return report
    primary = frame.loc[frame["treatment"].eq(analysis.PRIMARY_TREATMENT)]
    counts = report["counts"]
    counts.update(n_primary_rows=int(len(primary)),
                  n_primary_participants=int(primary["pid"].nunique()),
                  n_missing_pid_rows=int(primary["pid"].isna().sum()))
    if not len(primary):
        report["blocking_issues"].append("no_primary_participants")
    if counts["n_missing_pid_rows"]:
        report["blocking_issues"].append("missing_primary_participant_ids")
    for column in ("baseline_sbp", "last_sbp"):
        values = pd.to_numeric(primary[column], errors="coerce").astype(float)
        finite = np.isfinite(values.to_numpy())
        counts[f"n_missing_{column}_rows"] = int(primary[column].isna().sum())
        counts[f"n_invalid_{column}_rows"] = int((primary[column].notna() & values.isna()).sum())
        counts[f"n_nonfinite_{column}_rows"] = int(np.count_nonzero(~finite))
        inconsistent = 0
        for _, group in primary.assign(_endpoint_value=values).groupby("pid", sort=False):
            observed = group["_endpoint_value"].to_numpy(dtype=float)
            observed = observed[np.isfinite(observed)]
            if observed.size and not np.allclose(observed, observed[0], rtol=0,
                                                 atol=SBP_REPEATED_VALUE_ATOL):
                inconsistent += 1
        counts[f"n_inconsistent_{column}_participants"] = inconsistent
        if counts[f"n_nonfinite_{column}_rows"]:
            report["blocking_issues"].append(f"nonfinite_{column}")
        if inconsistent:
            report["blocking_issues"].append(f"inconsistent_{column}")
    if report["blocking_issues"]:
        report["status"] = "blocked"
    return report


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
    if action.size == 0:
        return np.empty(0)
    # A one-stage array returns one contribution per pair, without aggregating
    # overlapping starts. Independence is invoked only after participant sums.
    return augmented_contributions(
        action[:, None], prob[:, None], target, observed[:, None],
        zero[:, None], one[:, None], g[:, None],
    )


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
    if action.size == 0:
        return np.empty_like(f)
    return future_score_control(action[:, None], prob[:, None], f[:, None, :])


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
    se = standard_error(influence)
    ci_low, ci_high = wald_interval(estimate, se, critical_value=1.96)
    result.update(
        se=se,
        ci_low=ci_low,
        ci_high=ci_high,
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
    families: tuple[str, ...] = FAMILIES


def _validated_primary_frame(
    prepared: pd.DataFrame, *, engagement_history: str = "completed",
    outcome: str = "longrun_app_open",
) -> pd.DataFrame:
    _outcome_families(outcome)
    engagement_utility = outcome == "longrun_app_open"
    if engagement_history not in {"completed", "previous", "ordered"}:
        raise ValueError("engagement_history must be 'completed', 'previous' or 'ordered'")
    required = {
        "pid", "treatment", "sent_value", "prob_sent", "app_open_value",
        "days_in_study", "date_created", "age", "gender", "message_type", "phase",
        "_prior_app_open_value",
        *(f"g_{direction}" for direction in DIRECTIONS),
    }
    required.update(
        {"_future_app_sum", "_future_app_count", "utility_longrun_app_open"}
        if engagement_utility else {"baseline_sbp", "last_sbp"}
    )
    missing = sorted(required.difference(prepared.columns))
    if missing:
        raise ValueError(f"prepared frame is missing required columns: {missing}")
    frame = prepared.loc[
        prepared["treatment"].eq(analysis.PRIMARY_TREATMENT)
    ].copy()
    if frame.empty:
        raise ValueError("no primary fixed-arm participants are available")
    if not engagement_utility:
        sbp_audit = audit_sbp_endpoints(frame)
        if sbp_audit["blocking_issues"]:
            raise ValueError(
                "SBP endpoint checks failed: " + ", ".join(sbp_audit["blocking_issues"])
                + "; no participants or starts are silently removed"
            )
        frame.attrs["sbp_data_audit"] = sbp_audit
    if frame["pid"].isna().any():
        raise ValueError("primary-arm participant identifiers must be nonmissing")
    primary_pids = set(frame["pid"])
    same_people = prepared.loc[prepared["pid"].isin(primary_pids)]
    if same_people.groupby("pid", sort=False)["treatment"].nunique(dropna=False).gt(1).any():
        raise ValueError("a primary participant cannot have multiple treatment labels")
    if not frame["phase"].isin(PHASES).all():
        raise ValueError("all primary-arm starts must have a recognized phase")
    if engagement_utility:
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
        *(f"g_{direction}" for direction in DIRECTIONS),
    ]
    numeric.extend(
        ["_future_app_sum", "_future_app_count", "utility_longrun_app_open"]
        if engagement_utility else ["baseline_sbp", "last_sbp"]
    )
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
    if engagement_utility and (frame["_future_app_count"] <= 0).any():
        raise ValueError("zero future outcome counts cannot be dropped or analyzed")
    app_outcome = pd.to_numeric(frame["app_open_value"], errors="coerce")
    if (frame["app_open_value"].notna() & app_outcome.isna()).any():
        raise ValueError("observed app-opening outcomes must be numeric")
    if not app_outcome.dropna().isin([0, 1]).all():
        raise ValueError("observed app-opening outcomes must be finite binary values")
    frame["app_open_value"] = app_outcome
    timestamps = pd.to_datetime(frame["date_created"], errors="coerce", utc=True)
    invalid_timestamps = int(timestamps.isna().sum())
    if invalid_timestamps:
        raise ValueError(
            f"{invalid_timestamps} primary decisions have invalid or missing timestamps"
        )
    # Ordered mode interprets dates as calendar labels, never elapsed clocks.
    frame["date_created"] = timestamps.dt.normalize() if engagement_history == "ordered" else timestamps
    frame = frame.reset_index(drop=True)
    history_diagnostics = ({
        "n_previous_opportunities": 0,
        "previous_observed_outcome_count": 0,
        "previous_missing_outcome_count": 0,
        "prior_engagement_direction_changed_count": 0,
        "same_calendar_date_group_count": 0,
        "same_calendar_date_row_count": 0,
        "n_primary_rows": int(len(frame)),
    } if engagement_history == "ordered" else {
        "premature_previous_outcome_count": 0,
        "masked_previous_outcome_count": 0,
        "prior_engagement_direction_changed_count": 0,
        "closed_previous_outcome_count": 0,
        "same_timestamp_group_count": 0,
        "same_timestamp_row_count": 0,
        "n_primary_rows": int(len(frame)),
    })
    for _, group in frame.groupby("pid", sort=False):
        if not engagement_utility:
            for column in ("baseline_sbp", "last_sbp"):
                values = group[column].to_numpy(dtype=float)
                if not np.allclose(values, values[0], rtol=0, atol=SBP_REPEATED_VALUE_ATOL):
                    raise ValueError(
                        f"primary-arm {column} must be constant within each participant "
                        f"(absolute tolerance {SBP_REPEATED_VALUE_ATOL:g} mmHg); "
                        "no participants or starts are silently removed"
                    )
                # Canonicalize permitted floating-point repetition noise so
                # each participant has one fixed terminal utility.
                frame.loc[group.index, column] = values[0]
        if np.any(np.diff(group["days_in_study"].to_numpy()) < 0):
            raise ValueError("prepared participant rows must be chronologically ordered")
        elapsed = group["date_created"].diff()
        if elapsed.lt(pd.Timedelta(0)).any():
            raise ValueError("primary decision calendar dates/timestamps must be chronological per participant")
        previous_outcome = group["app_open_value"].shift()
        tied = group["date_created"].duplicated(keep=False)
        if engagement_history == "ordered":
            previous_closed = pd.Series(True, index=group.index)
            history_diagnostics["n_previous_opportunities"] += max(0, len(group) - 1)
            history_diagnostics["previous_observed_outcome_count"] += int(previous_outcome.notna().sum())
            history_diagnostics["previous_missing_outcome_count"] += (
                max(0, len(group) - 1) - int(previous_outcome.notna().sum())
            )
            history_diagnostics["same_calendar_date_row_count"] += int(tied.sum())
            history_diagnostics["same_calendar_date_group_count"] += int(
                group.loc[tied, "date_created"].nunique()
            )
        else:
            previous_closed = elapsed.ge(pd.Timedelta(minutes=30))
            pending_previous = previous_outcome.notna() & ~previous_closed
            history_diagnostics["premature_previous_outcome_count"] += int(pending_previous.sum())
            history_diagnostics["closed_previous_outcome_count"] += int(
                (previous_outcome.notna() & previous_closed).sum()
            )
            history_diagnostics["same_timestamp_row_count"] += int(tied.sum())
            history_diagnostics["same_timestamp_group_count"] += int(
                group.loc[tied, "date_created"].nunique()
            )
        if engagement_history in {"completed", "ordered"}:
            # Keep the immediately previous opportunity, without backfilling.
            # Availability follows the mode's clock rule or explicit assumption.
            available_previous = previous_outcome.where(previous_closed)
            available_direction = np.select(
                [available_previous.eq(1), available_previous.eq(0)], [1.0, -1.0], default=0.0,
            )
            if engagement_history == "completed":
                history_diagnostics["masked_previous_outcome_count"] += int(pending_previous.sum())
            history_diagnostics["prior_engagement_direction_changed_count"] += int(
                np.count_nonzero(group["g_prior_engagement"].to_numpy() != available_direction)
            )
            frame.loc[group.index, "_prior_app_open_value"] = available_previous
            frame.loc[group.index, "g_prior_engagement"] = available_direction
        if not engagement_utility:
            continue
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
    premature_prior_outcomes = history_diagnostics.get("premature_previous_outcome_count", 0)
    if engagement_history == "previous" and premature_prior_outcomes:
        raise ValueError(
            f"{premature_prior_outcomes} primary decisions occur before the previous "
            "30-minute app-opening window closes; prior engagement is not "
            "established as predictable"
        )
    frame.attrs["engagement_history_diagnostics"] = history_diagnostics
    frame.attrs["engagement_history_mode"] = engagement_history
    return frame


def _participant_cache(
    frame: pd.DataFrame, *, outcome: str = "longrun_app_open",
    engagement_history: str | None = None,
) -> list[_ParticipantPairs]:
    """Build each participant's pair features once, plus regression statistics."""
    families = _outcome_families(outcome)
    if engagement_history is None:
        engagement_history = frame.attrs.get("engagement_history_mode", "completed")
    if engagement_history not in {"completed", "previous", "ordered"}:
        raise ValueError("engagement_history must be 'completed', 'previous' or 'ordered'")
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
        if outcome == "sbp_improvement_10mmhg":
            # Baseline SBP is available before every assignment. The final
            # endpoint is a response only, never a Q or F predictor.
            base = np.column_stack((base, group["baseline_sbp"].to_numpy()[future] / 100.0))
            features = np.column_stack((base, action[future, None] * base))
        g = group[[f"g_{direction}" for direction in DIRECTIONS]].to_numpy(dtype=float)
        e = action - prob
        increments = g * e[:, None]
        before = np.vstack((np.zeros((1, len(DIRECTIONS))), np.cumsum(increments, axis=0)))
        if engagement_history == "ordered":
            # Known visit sequence and assumed outcome finalization before the
            # next assignment include earlier same-calendar-day visits.
            closed = np.arange(len(group))
            prefix = before[future] - before[start]
        else:
            timestamps = group["date_created"].to_numpy(dtype="datetime64[ns]")
            strictly_earlier = np.searchsorted(timestamps, timestamps, side="left")
            closed = np.searchsorted(
                timestamps, timestamps - np.timedelta64(30, "m"), side="right",
            )
            # Clock modes do not establish within-timestamp assignment order.
            prefix = before[np.maximum(start, strictly_earlier[future])] - before[start]
        app_outcome = group["app_open_value"]
        observed = np.r_[0.0, app_outcome.notna().to_numpy().cumsum()]
        opened = np.r_[0.0, app_outcome.fillna(0).to_numpy().cumsum()]
        since_start_end = np.maximum(start, closed[future])
        # The mode supplies outcome availability: assumed pre-next-visit
        # finalization in ordered mode, clock-based closure in other modes.
        # Since-start totals always exclude assignments before the start.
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
        if outcome == "longrun_app_open":
            utility = group["utility_longrun_app_open"].to_numpy(dtype=float)
            future_sum = group["_future_app_sum"].to_numpy(dtype=float)
            future_count = group["_future_app_count"].to_numpy(dtype=float)
            targets = np.column_stack(
                (utility[start], future_sum[future] / future_count[start])
            )
        else:
            utility = (group["baseline_sbp"].to_numpy(dtype=float)
                       - group["last_sbp"].to_numpy(dtype=float)) / 10.0
            targets = utility[start, None]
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
                future_base=future_base, families=families,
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
    coefficients = ridge_from_moments(gram, rhs, ridge)
    if not np.all(np.isfinite(coefficients)):
        raise ValueError("continuation regression produced nonfinite coefficients")
    families = cached[int(indices[0])].families
    return {family: coefficients[:, index].copy() for index, family in enumerate(families)}


def _evaluate(
    person: _ParticipantPairs, coefficients: dict[str, np.ndarray]
) -> tuple[np.ndarray, np.ndarray]:
    shape = (len(person.families), len(PHASES), len(DIRECTIONS))
    x = np.zeros(shape)
    z = np.zeros(shape)
    width = person.base.shape[1]
    for family_index, family in enumerate(person.families):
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
        if n_rows:
            coefficients = ridge_from_moments(gram, rhs, ridge)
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


def _same_fit_curve_summaries(
    frame: pd.DataFrame, cached: list[_ParticipantPairs], folds: np.ndarray,
    fold_models: dict[int, dict[str, object]], *, outcome: str, smoke: bool,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Regroup the existing full-utility held-out scores without fitting models.

    Every curve stratum retains every primary participant in its ratio SE,
    including participants with no starts in that phase/stratum. The second
    returned table is a PRIVATE participant-level audit seam, never an export.
    """
    methods = ("direct", "plain", "unit_prefix", "past_score_post_f")
    strata = ("0", "1", "missing")
    n = len(cached)
    counts = np.zeros((n, len(PHASES), len(strata)))
    totals = {method: np.zeros((n, len(PHASES), len(strata), len(DIRECTIONS)))
              for method in methods}
    groups = list(frame.groupby("pid", sort=False))
    for index, person in enumerate(cached):
        _, group = groups[index]
        previous = group["_prior_app_open_value"]
        start_strata = np.select([previous.eq(0), previous.eq(1)], [0, 1], default=2)
        diagonal = person.start_ids == person.future_positions
        start_phases = person.pair_phases[diagonal]
        np.add.at(counts[index], (start_phases, start_strata), 1)
        fitted = fold_models[int(folds[index])]
        coef = fitted["coefficients"]["full_utility"]
        width = person.base.shape[1]
        q0 = person.base @ coef[:width]
        contrast = person.base @ coef[width:]
        common = augmented_pair_contributions(
            person.action, person.probability, np.ones_like(person.action),
            person.targets[:, person.families.index("full_utility")], q0, q0 + contrast,
        )
        pairs = person.future_directions * common[:, None]
        prefix = person.prefix_scores * (contrast * person.residual)[:, None]
        f_coef = fitted["future_score_models"]["full"]["coefficients"]
        f_contrast = person.future_base @ f_coef[person.future_base.shape[1]:]
        future = future_score_contributions(person.action, person.probability, f_contrast)
        pair_strata = start_strata[person.start_ids]
        for method, values in (("plain", pairs), ("unit_prefix", pairs - prefix),
                               ("past_score_post_f", pairs - prefix - future)):
            np.add.at(totals[method][index], (person.pair_phases, pair_strata), values)
        increments = person.future_directions[diagonal] * person.residual[diagonal, None]
        suffix_score = np.cumsum(increments[::-1], axis=0)[::-1]
        direct = person.targets[diagonal, person.families.index("full_utility"), None] * suffix_score
        np.add.at(totals["direct"][index], (start_phases, start_strata), direct)
    rows, private_rows = [], []
    for pi, phase in enumerate(PHASES):
        for si, stratum in enumerate(strata):
            denominator = counts[:, pi, si]
            for di, direction in enumerate(DIRECTIONS):
                summaries = {method: summarize_participant_totals(
                    totals[method][:, pi, si, di], denominator, allow_inference=not smoke)
                    for method in methods}
                plain_se = summaries["plain"]["se"]
                for method in methods:
                    summary = summaries[method]
                    ratio = (float(summary["se"] / plain_se)
                             if np.isfinite(plain_se) and plain_se > 0 else float("nan"))
                    rows.append({"family": "full_utility", "outcome": outcome,
                        "phase": phase, "direction": direction, "estimator": method,
                        "prior_engagement": stratum, **summary,
                        "se_ratio_vs_plain": ratio, "variance_ratio_vs_plain": ratio ** 2})
                    for index, person in enumerate(cached):
                        private_rows.append({"pid": person.pid, "outer_fold": int(folds[index]),
                            "family": "full_utility", "outcome": outcome, "phase": phase,
                            "direction": direction, "estimator": method,
                            "prior_engagement": stratum,
                            "numerator": float(totals[method][index, pi, si, di]),
                            "denominator": float(denominator[index])})
    return pd.DataFrame(rows), pd.DataFrame(private_rows)


def run_comparison(
    prepared_df: pd.DataFrame,
    *,
    seed: int = 20261020,
    outer_folds: int = 5,
    inner_folds: int = 3,
    ridge: float = 1e-6,
    allow_small_sample: bool = False,
    engagement_history: str = "completed",
    outcome: str = "longrun_app_open",
    include_curves: bool = False,
) -> dict[str, object]:
    """Compare estimators of the selected utility on identical starting decisions.

    The returned ``participant_totals``, ``fold_models``, ``cohort_fold_identity``
    and optional ``curve_participant_totals`` are private in-memory audit seams;
    callers must not export them. The remaining tables are aggregates.
    Two-person smoke mode requires
    explicit opt-in, sets unavailable calibration coefficients and F controls
    to zero, and suppresses scientific Wald inference. F responses use only
    inner-held-out full-utility Q contrasts; the full and restricted F fits
    share these responses and leave the Q fits unchanged. Completed-history
    mode masks an unavailable immediately previous engagement outcome in Q
    and its supporting direction; previous-history mode retains the old
    short-gap rejection. Neither mode changes rows or the future utility.
    Ordered mode instead uses the supplied visit sequence and the unverified
    assumption that each engagement outcome is finalized before the next
    assignment; its dates are calendar labels and supply no elapsed times.
    Engagement retains full-utility and diagnostic legacy-tail families. SBP
    uses only full-utility responses (baseline_sbp-last_sbp)/10, with baseline
    as a predictor and the final endpoint excluded from prediction features.
    When include_curves=True, regroup the same full-utility outer-validation
    scores by phase and prior engagement for direct/plain/C/C+post-start F.
    No extra fitting, model selection, or stratum-specific fitting occurs.
    The optional curve_participant_totals and cohort_fold_identity are PRIVATE
    in-memory audit seams and must never be exported.
    """
    if not isinstance(include_curves, bool):
        raise ValueError("include_curves must be a boolean")
    if not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    if any(
        not isinstance(k, (int, np.integer)) or k < 2
        for k in (outer_folds, inner_folds)
    ):
        raise ValueError("outer_folds and inner_folds must be integers of at least two")
    if not np.isfinite(ridge) or ridge < 0:
        raise ValueError("ridge must be finite and nonnegative")
    families = _outcome_families(outcome)
    frame = _validated_primary_frame(
        prepared_df, engagement_history=engagement_history, outcome=outcome,
    )
    cached = _participant_cache(frame, outcome=outcome)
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
    shape = (n, len(families), len(PHASES), len(DIRECTIONS))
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
        for fi, family in enumerate(families):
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
    for fi, family in enumerate(families):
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
        "outcome_code": outcome,
        "utility": ("future average of observed app-opening outcomes"
                    if outcome == "longrun_app_open" else "final SBP improvement in 10-mmHg units"),
        "utility_definition": (
            "average of observed app-opening outcomes from each start through recorded follow-up"
            if outcome == "longrun_app_open" else
            "(baseline_sbp - last_sbp) / 10; one fixed terminal utility per participant, "
            "repeated at every start and future decision; positive values mean lower final SBP"
        ),
        "outcome_scale": ("app-opening probability" if outcome == "longrun_app_open"
                          else "10 mmHg improvement in final systolic blood pressure"),
        "baseline_adjustment_policy": (
            "not applicable to the engagement utility" if outcome == "longrun_app_open" else
            "fixed baseline-minus-final change score; no fitted endpoint residualization. "
            "Baseline SBP/100 enters Q and F predictors, with interactions in Q "
            "and the full F model (the restricted F model keeps a treatment main effect); "
            "final SBP is response-only. The historical global OLS residualized utility "
            "is not reused. Adding the fixed baseline term to -last_sbp/10 preserves the population "
            "future-policy derivative under the stated randomization/start assumptions, "
            "but finite estimates differ from the historical fitted adjustment"
        ),
        "primary_family": "full_utility",
        "diagnostic_family": "legacy_tail" if outcome == "longrun_app_open" else None,
        "families": list(families),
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
        "zero_future_count_policy": (
            "reject; never drop starts based on future counts" if outcome == "longrun_app_open" else
            "not required for terminal SBP; missing engagement is unavailable history, "
            "not a reason to remove participants or starting decisions"
        ),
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
        ) if outcome == "longrun_app_open" else None,
        "uncertainty_note": (
            "SE ratios are descriptive estimated variance comparisons, not "
            "Monte Carlo efficiency ratios or evidence of a guaranteed gain"
        ),
        "audit_only_keys_never_export": ["participant_totals", "fold_models"],
    }
    if outcome == "sbp_improvement_10mmhg":
        metadata.update(
            sbp_data_audit=frame.attrs["sbp_data_audit"],
            sbp_repeated_values=(
                f"both endpoints must be finite on every row and constant within "
                f"participant at absolute tolerance {SBP_REPEATED_VALUE_ATOL:g} mmHg "
                "(relative tolerance zero); use the first repeated value after validation"
            ),
            terminal_target_note=(
                "full terminal utility at every pair; no utility prefix is removed, "
                "so no engagement future-count/predictable-prefix equivalence is required. "
                "Past-score and post-start F controls use the same fitted Q functions; "
                "the pooled phase ratio is not claimed fully efficient"
            ),
        )
    if engagement_history == "ordered":
        availability_assumption = (
            "ASSUMED, not verified from clock times: each visit's finalized engagement "
            "outcome and its observed/missing status are available before the next "
            "randomized visit. date_created is a calendar-day label, not an assignment "
            "timestamp; no 30-minute separation is inferred from it"
        )
        metadata.update(
            engagement_timing_checked=False,
            engagement_availability_verified=False,
            engagement_availability_assumption=availability_assumption,
            engagement_availability_assumptions=availability_assumption,
            date_created_resolution="calendar_day",
            visit_sequence_assumption=(
                "the supplied retained row order within each participant is the actual "
                "randomized-visit sequence; shared calendar dates can represent several "
                "ordered visits and do not establish simultaneous assignments. The "
                "sequential randomization law is assumed, not verified by this ordering"
            ),
            engagement_history_definition=(
                "immediately previous observed engagement by the supplied visit sequence; "
                "missing previous outcomes stay unavailable with no older-outcome backfill; "
                "no elapsed-time masking under the assumed pre-next-visit finalization"
            ),
            prior_engagement_direction_note=(
                "g_prior_engagement is recomputed from the supplied visit sequence as "
                "+1/-1 for the immediately previous observed outcome and zero otherwise, "
                "including earlier same-day visits under the explicit availability "
                "assumption. This differs from clock-masked history analyses; dosage, "
                "logged-policy and context directions are otherwise unchanged"
            ),
            past_score_history_definition=(
                "controls include every earlier assignment index at or after the start "
                "in the supplied visit sequence, including earlier visits on the same "
                "calendar day; the current assignment is excluded and each start resets "
                "the prefix. No full-efficiency claim is made for the pooled phase ratio"
            ),
            future_score_features=(
                "Q start/current-history base; accumulated earlier assignment scores by "
                "visit sequence; observed engagement sums/counts from earlier visits, "
                "including same-day visits, assuming outcomes finalized before the next "
                "assignment; since-start totals exclude pre-start assignments; current "
                "and future outcomes are excluded. Fixed 180 scaling; baseline SBP is "
                "also included for the SBP outcome; no elapsed-time verification"
            ),
        )
    metadata.update(
        fitting_method="pooled_complete_utility",
        estimation_engine="pooled_complete_utility",
        curve_estimates_included=include_curves,
        curve_fitting=(
            "full-utility direct/plain/unit-prefix/post-start-F scores regrouped "
            "from the same outer validation Q/F fits; no additional fitting or "
            "stratum-specific fitting; no horizon, utility, cohort, or feature change"
        ),
        curve_aggregation=(
            "separate participant numerator/start-count ratios by phase and "
            "start-time previous engagement (0,1,missing); every primary "
            "participant, including zero-count participants, enters each ratio SE"
        ),
    )
    metadata["audit_only_keys_never_export"] = [
        *metadata["audit_only_keys_never_export"], "curve_participant_totals", "cohort_fold_identity",
    ]
    result = {
        "estimates": pd.DataFrame(estimate_rows),
        "paired_differences": pd.DataFrame(paired_rows),
        "calibration_diagnostics": pd.DataFrame(diagnostics),
        "future_score_diagnostics": pd.DataFrame(future_diagnostics),
        "metadata": metadata,
        "participant_totals": pd.DataFrame(totals_rows),
        "fold_models": fold_models,
        "cohort_fold_identity": tuple(zip(pids, map(int, folds))),
    }
    if include_curves:
        result["curve_estimates"], result["curve_participant_totals"] = _same_fit_curve_summaries(
            frame, cached, folds, fold_models, outcome=outcome, smoke=smoke,
        )
    return result
