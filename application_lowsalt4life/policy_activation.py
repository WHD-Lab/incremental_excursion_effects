"""Pooled complete-utility gradients for alternative activation thresholds.

Each analysis activates once, at the first eligible visit on or after its
threshold, and continues through remaining recorded follow-up. All participants
in the selected arm remain in the population mean: those without an activation
have zero gradient and KL-metric contributions. This is not the paper's ratio
over all eligible starts in a calendar phase.

One pooled Q fit per participant fold uses all start/future-decision pairs,
exactly the full-utility working-regression basis used in the paper. The same
held-out fit supplies every activation analysis. No prefix, C, or F correction
is applied. Engagement uses complete observed future-average utility; SBP uses
one fixed (baseline - final)/10 utility. Neither endpoint nor future outcome
counts enter predictors.

The adaptive arm adds logged-policy amplification. Its arithmetic is exploratory
around the realized logged reference: pooled adaptation couples participants
and potentially their counterfactual policies, so independent-participant
inference and a cohort adaptive-policy derivative are not established here.

No files are read or written. Participant identifiers, rows, contributions,
fold identities, and models are PRIVATE in-memory audit seams, never exports.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import analysis
from .efficiency_comparison import (
    OUTCOME_CODES, SBP_REPEATED_VALUE_ATOL, augmented_pair_contributions,
)


POLICY_DIRECTIONS = ("dosage", "context_reallocation", "prior_engagement")
ADAPTIVE_POLICY_DIRECTIONS = (*POLICY_DIRECTIONS, "current_policy")
ACTIVATION_DAYS = (0.0, 60.0, 120.0)
ESTIMATOR_ORDER = ("plain", "direct")
PRIVATE_KEYS = ("participant_ids", "fold_ids", "fold_models", "operational_rows",
                "participant_contributions")


def policy_directions(arm: str) -> tuple[str, ...]:
    if arm == analysis.PRIMARY_TREATMENT:
        return POLICY_DIRECTIONS
    if arm == analysis.EXPLORATORY_TREATMENT:
        return ADAPTIVE_POLICY_DIRECTIONS
    raise ValueError("arm must be the fixed or personalized JITAI arm")


def _validated_frame(
    prepared: pd.DataFrame, arm: str, outcome: str,
    reference_probability: float, smoothing_width: float,
) -> pd.DataFrame:
    """Validate the selected arm without replacing its treatment or probabilities."""
    required = {
        "pid", "treatment", "sent_value", "prob_sent", "app_open_value",
        "days_in_study", "date_created", "age", "gender", "message_type", "phase",
        "_prior_app_open_value", *(f"g_{name}" for name in ADAPTIVE_POLICY_DIRECTIONS),
    }
    engagement = outcome == "longrun_app_open"
    required.update({"_future_app_sum", "_future_app_count", "utility_longrun_app_open"}
                    if engagement else {"baseline_sbp", "last_sbp"})
    missing = sorted(required.difference(prepared.columns))
    if missing:
        raise ValueError(f"prepared frame is missing required columns: {missing}")
    if not prepared.index.is_unique:
        raise ValueError("prepared decision-point indices must be unique")
    frame = prepared.loc[prepared["treatment"].eq(arm)].copy()
    if frame.empty:
        raise ValueError("no participants are available in the selected arm")
    if frame["pid"].isna().any():
        raise ValueError("selected-arm participant identifiers must be nonmissing")
    represented = prepared.loc[prepared["pid"].isin(set(frame["pid"]))]
    if represented.groupby("pid", sort=False)["treatment"].nunique(dropna=False).gt(1).any():
        raise ValueError("a selected participant cannot have multiple treatment labels")
    if not frame["phase"].isin(analysis.PHASE_LABELS).all():
        raise ValueError("all selected-arm starts must have a recognized phase")
    if not frame["message_type"].isin(
        [analysis.MESSAGE_TYPE_GROCERY, analysis.MESSAGE_TYPE_RESTAURANT]
    ).all():
        raise ValueError("only grocery and restaurant policy contexts are defined")
    numeric = ["sent_value", "prob_sent", "days_in_study", "age",
               *(f"g_{name}" for name in ADAPTIVE_POLICY_DIRECTIONS)]
    numeric.extend(["_future_app_sum", "_future_app_count", "utility_longrun_app_open"]
                   if engagement else ["baseline_sbp", "last_sbp"])
    for name in numeric:
        values = pd.to_numeric(frame[name], errors="coerce").to_numpy(dtype=float)
        if not np.all(np.isfinite(values)):
            raise ValueError(f"selected-arm {name} must be finite; no rows are silently removed")
        frame[name] = values
    if not frame["sent_value"].isin([0, 1]).all():
        raise ValueError("selected-arm actions must be binary")
    probability = frame["prob_sent"].to_numpy()
    if np.any((probability <= 0) | (probability >= 1)):
        raise ValueError("selected-arm probabilities must lie strictly between zero and one")
    if arm == analysis.PRIMARY_TREATMENT and not np.allclose(
        probability, 0.8, rtol=0, atol=1e-10
    ):
        raise ValueError("the fixed-arm policy requires logged probability 0.8")
    app = pd.to_numeric(frame["app_open_value"], errors="coerce")
    if (frame["app_open_value"].notna() & app.isna()).any() or not app.dropna().isin([0, 1]).all():
        raise ValueError("observed engagement must be finite binary outcomes")
    frame["app_open_value"] = app
    timestamps = pd.to_datetime(frame["date_created"], errors="coerce", utc=True)
    if timestamps.isna().any():
        raise ValueError("selected-arm decisions need valid calendar dates")
    frame["date_created"] = timestamps.dt.normalize()
    frame = frame.reset_index(drop=True)
    for _, group in frame.groupby("pid", sort=False):
        if (group["days_in_study"].diff().lt(0).any()
                or group["date_created"].diff().lt(pd.Timedelta(0)).any()):
            raise ValueError("supplied participant visit order must be chronological")
        previous = group["app_open_value"].shift()
        expected_prior = np.select([previous.eq(1), previous.eq(0)], [1.0, -1.0], default=0.0)
        supplied_previous = pd.to_numeric(group["_prior_app_open_value"], errors="coerce")
        expected_context = np.where(group["message_type"].eq(analysis.MESSAGE_TYPE_GROCERY), 1.0, -1.0)
        expected_amplification = np.clip(
            (group["prob_sent"].to_numpy() - reference_probability) / smoothing_width, -1, 1,
        )
        if not (
            group["g_dosage"].eq(1).all()
            and np.array_equal(group["g_context_reallocation"], expected_context)
            and np.array_equal(group["g_prior_engagement"], expected_prior)
            and np.allclose(supplied_previous, previous, rtol=0, atol=0, equal_nan=True)
            and np.allclose(group["g_current_policy"], expected_amplification, rtol=0, atol=1e-12)
        ):
            raise ValueError("prepared policy features/history do not match the ordered visit sequence")
        if engagement:
            count = group["app_open_value"].notna().to_numpy()[::-1].cumsum()[::-1]
            total = group["app_open_value"].fillna(0).to_numpy()[::-1].cumsum()[::-1]
            if np.any(count <= 0):
                raise ValueError("all pooled-training starts need positive future outcome counts; no starts are dropped")
            if not (np.array_equal(group["_future_app_count"], count)
                    and np.allclose(group["_future_app_sum"], total, rtol=0, atol=1e-12)
                    and np.allclose(group["utility_longrun_app_open"], total / count, rtol=0, atol=1e-12)):
                raise ValueError("prepared future utilities/counts are inconsistent with observed outcomes")
        else:
            for name in ("baseline_sbp", "last_sbp"):
                values = group[name].to_numpy()
                if not np.allclose(values, values[0], rtol=0, atol=SBP_REPEATED_VALUE_ATOL):
                    raise ValueError(f"{name} must be constant within participant; no participants are dropped")
                frame.loc[group.index, name] = values[0]
    return frame


@dataclass
class _Participant:
    pid: object
    group: pd.DataFrame
    base: np.ndarray
    design: np.ndarray
    gram: np.ndarray
    rhs: np.ndarray
    starts: np.ndarray
    futures: np.ndarray
    utility: np.ndarray


def _cache(frame: pd.DataFrame, outcome: str) -> list[_Participant]:
    cached = []
    for pid, group in frame.groupby("pid", sort=False):
        starts, futures = np.triu_indices(len(group))
        index = group.index.to_numpy()
        pairs = pd.DataFrame({"start_idx": index[starts], "future_idx": index[futures]})
        design = analysis._tail_feature_matrix(frame, pairs)
        width = design.shape[1] // 2
        base = design[:, :width].copy()
        action = group["sent_value"].to_numpy()
        if design.shape[1] != 2 * width or not np.allclose(design[:, width:], action[futures, None] * base):
            raise ValueError("the pooled continuation basis must have [B,A*B] form")
        if outcome == "sbp_improvement_10mmhg":
            base = np.column_stack((base, group["baseline_sbp"].to_numpy()[futures] / 100.0))
            design = np.column_stack((base, action[futures, None] * base))
            utility = (group["baseline_sbp"].to_numpy() - group["last_sbp"].to_numpy()) / 10.0
        else:
            utility = group["utility_longrun_app_open"].to_numpy()
        cached.append(_Participant(
            pid, group, base, design, design.T @ design,
            design.T @ utility[starts], starts, futures, utility,
        ))
    return cached


def _fit(cached: list[_Participant], training: np.ndarray, ridge: float) -> np.ndarray:
    gram = sum((cached[i].gram for i in training))
    rhs = sum((cached[i].rhs for i in training))
    penalty = ridge * np.eye(gram.shape[0])
    penalty[0, 0] = 0
    try:
        coefficients = np.linalg.solve(gram + penalty, rhs)
    except np.linalg.LinAlgError:
        coefficients, *_ = np.linalg.lstsq(gram + penalty, rhs, rcond=None)
    if not np.all(np.isfinite(coefficients)):
        raise ValueError("pooled continuation coefficients must be finite")
    return coefficients


def estimate_activation_inputs(
    prepared: pd.DataFrame, *, arm: str = analysis.PRIMARY_TREATMENT,
    outcome: str = "longrun_app_open", activation_days: tuple[float, ...] = ACTIVATION_DAYS,
    seed: int = 20260702, outer_folds: int = 5, ridge: float = 1e-6,
    policy_reference_probability: float = 0.8, policy_smoothing_width: float = 0.05,
    allow_small_sample: bool = False,
) -> dict:
    """Return aggregate gradients/estimator covariance and PRIVATE audit seams.

    Covariances are already divided by the full arm-cohort size, exactly once.
    Adaptive-arm matrices are nominal descriptive calculations, without an
    independent-participant inference or adaptive-policy interpretation claim.
    """
    directions = policy_directions(arm)
    if outcome not in OUTCOME_CODES:
        raise ValueError("outcome must be longrun_app_open or sbp_improvement_10mmhg")
    days = np.asarray(activation_days, dtype=float)
    if days.ndim != 1 or not len(days) or not np.all(np.isfinite(days)) or np.any(days < 0) or len(set(days)) != len(days):
        raise ValueError("activation_days must contain unique finite nonnegative thresholds")
    if not isinstance(seed, (int, np.integer)) or isinstance(seed, bool) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    if not isinstance(outer_folds, (int, np.integer)) or isinstance(outer_folds, bool) or outer_folds < 2:
        raise ValueError("outer_folds must be an integer of at least two")
    if not np.isfinite(ridge) or ridge < 0:
        raise ValueError("ridge must be finite and nonnegative")
    if not np.isfinite(policy_reference_probability) or not 0 < policy_reference_probability < 1:
        raise ValueError("policy_reference_probability must lie strictly between zero and one")
    if not np.isfinite(policy_smoothing_width) or policy_smoothing_width <= 0:
        raise ValueError("policy_smoothing_width must be finite and positive")
    frame = _validated_frame(prepared, arm, outcome, policy_reference_probability, policy_smoothing_width)
    cached = _cache(frame, outcome)
    n, d = len(cached), len(directions)
    if n < 2 or (n < 3 and not allow_small_sample):
        raise ValueError("at least three participants are required; two-person synthetic checks need allow_small_sample=True")
    smoke = n < 3
    pids = np.asarray([person.pid for person in cached], dtype=object)
    fold_map = analysis._assign_pid_folds(pids, outer_folds, int(seed))
    folds = np.asarray([fold_map[pid] for pid in pids])
    coefficients_by_person, fold_models = {}, {}
    for fold in np.unique(folds):
        training, validation = np.flatnonzero(folds != fold), np.flatnonzero(folds == fold)
        coef = _fit(cached, training, ridge)
        fold_models[int(fold)] = {"training_pids": tuple(pids[training]), "validation_pids": tuple(pids[validation]), "coefficients": coef.copy()}
        coefficients_by_person.update({int(i): coef for i in validation})
    adaptive = arm == analysis.EXPLORATORY_TREATMENT
    metadata = {
        "analysis_engine": "pooled_complete_utility_activation", "treatment": arm,
        "outcome": outcome, "n_participants": n, "n_eligible_decisions": int(len(frame)),
        "direction_order": list(directions), "activation_days": list(map(float, days)),
        "seed": int(seed), "outer_folds_requested": int(outer_folds),
        "outer_folds_used": int(len(np.unique(folds))), "ridge": float(ridge),
        "policy_reference_probability": float(policy_reference_probability),
        "policy_smoothing_width": float(policy_smoothing_width),
        "inference_available": not smoke and not adaptive,
        "independent_participant_inference_valid": not adaptive,
        "smoke_test": smoke,
        "inference_scope": ("Exploratory calculations around the realized logged reference; pooled adaptation couples participants and counterfactual policies. Neither participant-independent inference nor a cohort adaptive-policy derivative is established."
                            if adaptive else "Participant-cross-fitted, fixed-reference local derivatives under the paper's observation/stopping and regularity assumptions."),
        "activation_rule": "First eligible visit on or after each threshold, with no upper phase window; continue through remaining recorded follow-up. The thresholds are alternative scenarios, not one phase-changing schedule.",
        "population_denominator": "All represented participants in the selected arm; no activation contributes zero. No eligible-start-count ratio.",
        "utility_definition": ("Average observed app-opening outcomes from activation through recorded follow-up; not daily engagement."
                               if outcome == "longrun_app_open" else "One fixed (baseline_sbp - last_sbp)/10 utility, positive for improvement; no fitted endpoint residualizer."),
        "continuation_fit": "Pooled full-utility responses over all start/future pairs, one held-out fit per outer fold shared across activation scenarios; no C/F or prefix removal.",
        "history_assumptions": "Supplied within-participant row order is chronological, including same-day visits; prior engagement and observed/missing status are assumed finalized before the next assignment. Calendar dates do not verify this assumption.",
        "covariance_scale": "Covariance OF estimated gradient: sample participant-contribution covariance divided by full arm n, exactly once.",
        "metric_scale": "Mean participant total of future p(1-p) h h'; no division by active participant count.",
        "audit_only_keys_never_export": list(PRIVATE_KEYS),
    }
    by_activation, gradient_rows = {}, []
    for threshold in days:
        contributions = {method: np.zeros((n, d)) for method in ESTIMATOR_ORDER}
        metric_total, active, rows = np.zeros((d, d)), 0, []
        for i, person in enumerate(cached):
            positions = np.flatnonzero(person.group["days_in_study"].to_numpy() >= threshold)
            if not len(positions):
                continue
            active += 1
            start = int(positions[0])
            selected = person.starts == start
            future = person.futures[selected]
            group = person.group.iloc[future]
            h = group[[f"g_{name}" for name in directions]].to_numpy()
            action, probability = group["sent_value"].to_numpy(), group["prob_sent"].to_numpy()
            base = person.base[selected]
            coef = coefficients_by_person[i]
            width = base.shape[1]
            q0 = base @ coef[:width]
            q1 = q0 + base @ coef[width:]
            utility = np.full(len(future), person.utility[start])
            common = augmented_pair_contributions(action, probability, np.ones(len(future)), utility, q0, q1)
            contributions["plain"][i] = h.T @ common
            contributions["direct"][i] = h.T @ ((action - probability) * utility)
            metric_total += h.T @ ((probability * (1 - probability))[:, None] * h)
            block = group[["pid", "days_in_study", "date_created", "sent_value", "prob_sent", *(f"g_{name}" for name in directions)]].copy()
            block["start_idx"] = person.group.index[start]
            block["future_idx"] = group.index
            block["observed_start_day"] = float(person.group.iloc[start]["days_in_study"])
            rows.append(block)
        operational = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=["pid", "days_in_study", "date_created", "sent_value", "prob_sent", *(f"g_{name}" for name in directions), "start_idx", "future_idx", "observed_start_day"])
        gradients = {method: values.mean(axis=0) for method, values in contributions.items()}
        covariances = {method: np.cov(values, rowvar=False, ddof=1) / n for method, values in contributions.items()}
        detail = dict(metadata, activation_day=float(threshold), n_active=active,
                      n_no_start=n - active, n_post_activation_decisions=int(len(operational)))
        status = "synthetic_inference_unavailable" if smoke else ("adaptive_descriptive_only" if adaptive else "ok")
        for method in ESTIMATOR_ORDER:
            for j, direction in enumerate(directions):
                gradient_rows.append({"activation_day": float(threshold), "treatment": arm, "outcome": outcome,
                                      "estimator": method, "direction": direction, "estimate": float(gradients[method][j]),
                                      "se": float(np.sqrt(max(0.0, covariances[method][j, j]))) if not smoke else np.nan,
                                      "n_participants": n, "n_active": active, "n_no_start": n-active, "status": status})
        by_activation[float(threshold)] = {
            "gradients": gradients, "covariances": covariances, "metric": metric_total / n,
            "metadata": detail, "operational_rows": operational,
            "participant_contributions": contributions,
        }
    return {"by_activation": by_activation, "gradient_table": pd.DataFrame(gradient_rows),
            "direction_order": directions, "metadata": metadata,
            "participant_ids": pids, "fold_ids": folds, "fold_models": fold_models}
