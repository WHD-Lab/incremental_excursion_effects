"""Matched, stop-aware backward continuation comparisons for LowSalt4Life.

Only prepared frames are accepted; this module performs no file access. The
complete utility is a terminal response: engagement retains its observed future
average, and SBP uses (baseline-final)/10. An observed trajectory's ending routes
TRAINING responses to U_s (ordinary pass) or zero (derivative pass). It never
selects a held-out predictor, prediction mask, participant, or starting point.

Ordinary and derivative regressions are separate backward passes. All three
augmented estimators share the same ordinary Q fits. Features are the existing
predictable F base, including earlier outcome/count and score summaries, with
all treatment interactions. This differs from the earlier pooled Q feature map;
the comparison does not isolate recursion from that specification change.

Stages unsupported by an outer training sample use Q=F=0 at validation. This
predictable fallback preserves the score target, without a consistency or
efficiency promise. Controls are post-start only, for phase-pooled ratio targets.
Participant totals, fitted models, and cohort identity are PRIVATE in-memory
audit seams and must never be serialized or included in a sharing archive.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from application_lowsalt4life import analysis
from application_lowsalt4life import efficiency_comparison as pooled


METHODS = ("direct", "plain", "unit_prefix", "past_score_post_f")
PHASES, DIRECTIONS = pooled.PHASES, pooled.DIRECTIONS
FITTING_METHOD = "matched_recursive_complete_utility"


def _ridge_fit(features, response, ridge):
    """Ridge with an unpenalized intercept and exact constant responses."""
    y = np.asarray(response, dtype=float)
    scalar = y.ndim == 1
    y = y[:, None] if scalar else y
    constant = np.all(y == y[0], axis=0)
    coefficients = np.zeros((features.shape[1], y.shape[1]))
    coefficients[0, constant] = y[0, constant]
    if not np.all(constant):
        regularizer = ridge * np.eye(features.shape[1])
        regularizer[0, 0] = 0
        gram, rhs = features.T @ features + regularizer, features.T @ y[:, ~constant]
        try:
            coefficients[:, ~constant] = np.linalg.solve(gram, rhs)
        except np.linalg.LinAlgError:
            coefficients[:, ~constant] = np.linalg.lstsq(gram, rhs, rcond=None)[0]
    if not np.all(np.isfinite(coefficients)):
        raise ArithmeticError("nonfinite backward-regression coefficients")
    status = "constant_response" if np.all(constant) else "ok"
    return (coefficients[:, 0] if scalar else coefficients), status


def _training_layout(cached, indices):
    indices = np.asarray(indices)
    if (indices.ndim != 1 or not len(indices) or not np.issubdtype(indices.dtype, np.integer)
            or len(np.unique(indices)) != len(indices)
            or np.any((indices < 0) | (indices >= len(cached)))):
        raise ValueError("training indices must be distinct valid participant indices")
    layouts = []
    width, n_directions = None, None
    for index in indices:
        person = cached[int(index)]
        base = np.asarray(person.future_base, dtype=float)
        starts, stages = np.asarray(person.start_ids), np.asarray(person.future_positions)
        action, probability = np.asarray(person.action), np.asarray(person.probability)
        directions, targets = np.asarray(person.future_directions), np.asarray(person.targets)
        n = len(base)
        if (base.ndim != 2 or n < 1 or base.shape[1] < 1
                or not np.all(base[:, 0] == 1)
                or any(value.shape != (n,) for value in (starts, stages, action, probability))
                or directions.ndim != 2 or directions.shape[0] != n
                or targets.ndim != 2 or targets.shape[0] != n or targets.shape[1] < 1):
            raise ValueError("invalid participant pair layout or missing intercept")
        if (not np.issubdtype(starts.dtype, np.integer)
                or not np.issubdtype(stages.dtype, np.integer)
                or np.any(starts < 0) or np.any(stages < starts)):
            raise ValueError("start and stage indices must be ordered nonnegative integers")
        if (not all(np.isfinite(value).all() for value in
                    (base, action, probability, directions, targets))
                or not np.isin(action, (0, 1)).all()
                or np.any((probability <= 0) | (probability >= 1))):
            raise ValueError("pair values must be finite with binary actions and valid probabilities")
        if width is None:
            width, n_directions = base.shape[1], directions.shape[1]
        if base.shape[1] != width or directions.shape[1] != n_directions:
            raise ValueError("all participants must share feature and direction dimensions")
        lookup = {(int(s), int(u)): row for row, (s, u) in enumerate(zip(starts, stages))}
        if len(lookup) != n:
            raise ValueError("duplicate start-stage pairs are not permitted")
        for start in np.unique(starts):
            rows = np.flatnonzero(starts == start)
            if not np.array_equal(np.sort(stages[rows]), np.arange(start, stages[rows].max() + 1)):
                raise ValueError("each start must contain its complete consecutive observed stages")
            if not np.all(targets[rows, 0] == targets[rows[0], 0]):
                raise ValueError("the complete terminal utility must be identical at every stage of a start")
        next_rows = np.array([lookup.get((int(s), int(u) + 1), -1) for s, u in zip(starts, stages)])
        layouts.append({"index": int(index), "person": person, "base": base,
                        "stages": stages, "next_rows": next_rows,
                        "value": np.zeros(n), "delta": np.zeros(n),
                        "derivative": np.zeros((n, n_directions))})
    return layouts, width, n_directions


def fit_backward(cached, training_indices, ridge=1e-6):
    """Fit genuine backward Q then derivative continuations on training people.

    At each observed (s,u), Q's response is the next fitted design average if
    there is a next observed visit; otherwise it is complete U_s. R's response
    is the next derivative continuation, or zero on the stopping branch.
    F_u is the fitted R action contrast, extracted before adding the current
    p_u(1-p_u)g_u deltaQ_u term to the derivative design average.
    """
    if not np.isfinite(ridge) or ridge < 0:
        raise ValueError("ridge must be finite and nonnegative")
    layouts, width, n_directions = _training_layout(cached, training_indices)
    maximum = max(int(layout["stages"].max()) for layout in layouts)
    models, diagnostics = {}, {}
    for stage in range(maximum, -1, -1):
        pieces = [(layout, np.flatnonzero(layout["stages"] == stage)) for layout in layouts]
        pieces = [(layout, rows) for layout, rows in pieces if len(rows)]
        if not pieces:
            continue
        feature_parts, responses = [], []
        n_stopping = 0
        for layout, rows in pieces:
            person, base = layout["person"], layout["base"][rows]
            feature_parts.append(np.column_stack((base, person.action[rows, None] * base)))
            next_rows = layout["next_rows"][rows]
            continued = next_rows >= 0
            response = np.asarray(person.targets)[rows, 0].copy()
            response[continued] = layout["value"][next_rows[continued]]
            n_stopping += int(np.count_nonzero(~continued))
            responses.append(response)
        features = np.vstack(feature_parts)
        q, status = _ridge_fit(features, np.concatenate(responses), ridge)
        models[stage] = {"q_coefficients": q}
        for layout, rows in pieces:
            base, person = layout["base"][rows], layout["person"]
            delta = base @ q[width:]
            layout["delta"][rows] = delta
            layout["value"][rows] = base @ q[:width] + person.probability[rows] * delta
        diagnostics[stage] = {
            "stage_index": stage, "n_training_participants": len(pieces),
            "n_training_pairs": len(features), "n_stopping_response_pairs": n_stopping,
            "n_continuation_response_pairs": len(features) - n_stopping,
            "n_features": int(features.shape[1]), "design_rank": int(np.linalg.matrix_rank(features)),
            "q_fit_status": status,
        }
    for stage in range(maximum, -1, -1):
        if stage not in models:
            continue
        pieces = [(layout, np.flatnonzero(layout["stages"] == stage)) for layout in layouts]
        pieces = [(layout, rows) for layout, rows in pieces if len(rows)]
        feature_parts, responses = [], []
        for layout, rows in pieces:
            person, base = layout["person"], layout["base"][rows]
            feature_parts.append(np.column_stack((base, person.action[rows, None] * base)))
            next_rows = layout["next_rows"][rows]
            continued = next_rows >= 0
            response = np.zeros((len(rows), n_directions))
            response[continued] = layout["derivative"][next_rows[continued]]
            responses.append(response)
        response = np.vstack(responses)
        r, status = _ridge_fit(np.vstack(feature_parts), response, ridge)
        models[stage]["f_coefficients"] = r
        for layout, rows in pieces:
            person, base = layout["person"], layout["base"][rows]
            p = person.probability[rows, None]
            layout["derivative"][rows] = (
                base @ r[:width] + p * (base @ r[width:])
                + p * (1 - p) * person.future_directions[rows] * layout["delta"][rows, None])
        diagnostics[stage].update(
            f_fit_status="constant_zero_response" if np.all(response == 0) else status,
            terminal_training_f_zero=bool(np.all(r == 0)) if np.all(response == 0) else False,
            all_f_responses_zero=bool(np.all(response == 0)),
        )
    return {"stage_models": models, "diagnostics": [diagnostics[u] for u in sorted(diagnostics)],
            "base_width": width, "n_directions": n_directions}


def evaluate_backward(person, fitted):
    """Predict only from current-stage/predecision features, without U or stopping."""
    base, stages = np.asarray(person.future_base), np.asarray(person.future_positions)
    width, n_directions = fitted["base_width"], fitted["n_directions"]
    if (base.ndim != 2 or base.shape[1] != width or stages.shape != (len(base),)
            or not np.isfinite(base).all()):
        raise ValueError("validation features must be finite and match the fitted base")
    q0, q1 = np.zeros(len(base)), np.zeros(len(base))
    future, fallback = np.zeros((len(base), n_directions)), np.ones(len(base), dtype=bool)
    for stage in np.unique(stages):
        model = fitted["stage_models"].get(int(stage))
        if model is None:
            continue
        rows = stages == stage
        q, r = model["q_coefficients"], model["f_coefficients"]
        q0[rows] = base[rows] @ q[:width]
        q1[rows] = q0[rows] + base[rows] @ q[width:]
        future[rows] = base[rows] @ r[width:]
        fallback[rows] = False
    return {"q0": q0, "q1": q1, "future": future, "fallback_mask": fallback}


def _start_scores(person, predictions):
    """Reduce pair contributions to each observed start, with shared Q/F."""
    starts = person.start_ids
    n_starts = int(starts.max()) + 1
    q0, q1, future = predictions["q0"], predictions["q1"], predictions["future"]
    delta, e, p = q1 - q0, person.residual, person.probability
    target = person.targets[:, 0]
    pair = person.future_directions * (
        e * (target - q0 - person.action * delta) + p * (1 - p) * delta)[:, None]
    prefix = person.prefix_scores * (delta * e)[:, None]
    f_control = future * e[:, None]
    result = {}
    for name, contribution in (("plain", pair), ("unit_prefix", pair - prefix),
                               ("past_score_post_f", pair - prefix - f_control)):
        result[name] = np.zeros((n_starts, len(DIRECTIONS)))
        np.add.at(result[name], starts, contribution)
    diagonal = person.start_ids == person.future_positions
    increments = person.future_directions[diagonal] * person.residual[diagonal, None]
    suffix_score = np.cumsum(increments[::-1], axis=0)[::-1]
    result["direct"] = person.targets[diagonal, 0, None] * suffix_score
    return result


def _aggregate(cached, start_scores, strata, folds, outcome, smoke):
    estimates, curves, paired, private_totals, private_curves = [], [], [], [], []
    n = len(cached)
    for stratum in (None, "0", "1", "missing"):
        for pi, phase in enumerate(PHASES):
            counts = np.zeros(n)
            numerators = {method: np.zeros((n, len(DIRECTIONS))) for method in METHODS}
            for i, person in enumerate(cached):
                diagonal = person.start_ids == person.future_positions
                mask = person.pair_phases[diagonal] == pi
                if stratum is not None:
                    mask &= strata[i] == stratum
                counts[i] = np.count_nonzero(mask)
                for method in METHODS:
                    numerators[method][i] = start_scores[i][method][mask].sum(axis=0)
            for di, direction in enumerate(DIRECTIONS):
                summaries = {method: pooled.summarize_participant_totals(
                    values[:, di], counts, allow_inference=not smoke)
                    for method, values in numerators.items()}
                plain_se = summaries["plain"]["se"]
                for method in METHODS:
                    summary = summaries[method]
                    ratio = float(summary["se"] / plain_se) if np.isfinite(plain_se) and plain_se > 0 else float("nan")
                    row = {"family": "full_utility", "outcome": outcome, "phase": phase,
                           "direction": direction, "estimator": method, **summary,
                           "se_ratio_vs_plain": ratio, "variance_ratio_vs_plain": ratio ** 2}
                    if stratum is None:
                        estimates.append(row)
                    else:
                        curves.append({**row, "prior_engagement": stratum})
                    for i, person in enumerate(cached):
                        private = {"pid": person.pid, "outer_fold": int(folds[i]),
                            "family": "full_utility", "outcome": outcome, "phase": phase,
                            "direction": direction, "estimator": method,
                            "numerator": float(numerators[method][i, di]),
                            "denominator": float(counts[i])}
                        if stratum is None:
                            private_totals.append(private)
                        else:
                            private_curves.append({**private, "prior_engagement": stratum})
                if stratum is None:
                    for method, reference in (("plain", "direct"), ("unit_prefix", "plain"),
                                               ("past_score_post_f", "plain"),
                                               ("past_score_post_f", "unit_prefix")):
                        difference = numerators[method][:, di] - numerators[reference][:, di]
                        result = pooled.summarize_participant_totals(difference, counts, allow_inference=not smoke)
                        paired.append({"family": "full_utility", "outcome": outcome, "phase": phase,
                            "direction": direction, "estimator": method, "reference": reference,
                            "estimate_difference": result["estimate"], "se_difference": result["se"],
                            "ci_low": result["ci_low"], "ci_high": result["ci_high"],
                            "n_participants": n, "n_starts": result["n_starts"], "status": result["status"]})
    return {"estimates": pd.DataFrame(estimates), "curve_estimates": pd.DataFrame(curves),
            "paired_differences": pd.DataFrame(paired),
            "participant_totals": pd.DataFrame(private_totals),
            "curve_participant_totals": pd.DataFrame(private_curves)}


def run_comparison(prepared_df, *, seed=20260702, outer_folds=5, ridge=1e-6,
                   outcome="longrun_app_open", engagement_history="ordered", allow_small_sample=False):
    """Compare direct, recursive base, base-C, and base-C-F on the same starts.

    Models and both phase/stratum participant totals are PRIVATE audit seams.
    Every public table is aggregated across the complete primary cohort.
    """
    if not isinstance(seed, (int, np.integer)) or isinstance(seed, bool) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    if not isinstance(outer_folds, (int, np.integer)) or isinstance(outer_folds, bool) or outer_folds < 2:
        raise ValueError("outer_folds must be an integer of at least two")
    if not np.isfinite(ridge) or ridge < 0:
        raise ValueError("ridge must be finite and nonnegative")
    frame = pooled._validated_primary_frame(prepared_df, outcome=outcome, engagement_history=engagement_history)
    cached = pooled._participant_cache(frame, outcome=outcome, engagement_history=engagement_history)
    n = len(cached)
    if n < 2 or (n < 3 and not allow_small_sample):
        raise ValueError("at least three primary participants required; two-person synthetic smoke needs allow_small_sample=True")
    smoke = n < 3
    pids = np.asarray([person.pid for person in cached], dtype=object)
    fold_map = analysis._assign_pid_folds(pids, outer_folds, int(seed))
    folds = np.asarray([fold_map[pid] for pid in pids])
    start_scores, strata = [None] * n, []
    for _, group in frame.groupby("pid", sort=False):
        previous = group["_prior_app_open_value"]
        strata.append(np.select([previous.eq(0), previous.eq(1)], ["0", "1"], default="missing"))
    diagnostics, fold_models = [], {}
    fallback_participants, fallback_pairs, fallback_starts = 0, 0, 0
    for fold in np.unique(folds):
        training, validation = np.flatnonzero(folds != fold), np.flatnonzero(folds == fold)
        fitted = fit_backward(cached, training, ridge)
        validation_by_stage, fallback_by_stage = {}, {}
        for index in validation:
            person = cached[index]
            prediction = evaluate_backward(person, fitted)
            mask = prediction["fallback_mask"]
            fallback_pairs += int(mask.sum())
            fallback_starts += len(np.unique(person.start_ids[mask]))
            fallback_participants += int(mask.any())
            for stage in np.unique(person.future_positions):
                rows = person.future_positions == stage
                validation_by_stage[int(stage)] = validation_by_stage.get(int(stage), 0) + int(rows.sum())
                fallback_by_stage[int(stage)] = fallback_by_stage.get(int(stage), 0) + int(mask[rows].sum())
            start_scores[index] = _start_scores(person, prediction)
        supported = {row["stage_index"]: row for row in fitted["diagnostics"]}
        for stage in sorted(set(supported) | set(validation_by_stage)):
            row = supported.get(stage, {"stage_index": stage, "n_training_participants": 0,
                "n_training_pairs": 0, "n_stopping_response_pairs": 0,
                "n_continuation_response_pairs": 0, "n_features": 2 * fitted["base_width"],
                "design_rank": 0, "q_fit_status": "unsupported_stage_zero",
                "f_fit_status": "unsupported_stage_zero", "terminal_training_f_zero": True,
                "all_f_responses_zero": True})
            diagnostics.append({"outer_fold": int(fold), **row,
                "n_validation_pairs": validation_by_stage.get(stage, 0),
                "n_validation_fallback_pairs": fallback_by_stage.get(stage, 0)})
        fold_models[int(fold)] = {"training_pids": tuple(pids[training]),
            "validation_pids": tuple(pids[validation]), **fitted}
    result = _aggregate(cached, start_scores, strata, folds, outcome, smoke)
    metadata = {
        "fitting_method": FITTING_METHOD, "estimation_engine": "matched_recursive",
        "outcome_code": outcome, "primary_family": "full_utility", "families": ["full_utility"],
        "methods": list(METHODS), "seed": int(seed), "outer_folds_requested": int(outer_folds),
        "outer_folds_used": len(np.unique(folds)), "ridge": float(ridge),
        "n_primary_participants": n, "n_primary_starts": len(frame),
        "phase_start_counts": {phase: int(frame["phase"].eq(phase).sum()) for phase in PHASES},
        "prior_engagement_start_counts": {key: int(sum(np.count_nonzero(values == key) for values in strata))
                                           for key in ("0", "1", "missing")},
        "synthetic_smoke_only": smoke, "scientific_inference_available": not smoke,
        "ordinary_continuation": "backward by observed visit index: next fitted design average on continued training trajectories, complete U_s on training stopping branches",
        "derivative_continuation": "separate backward pass: next derivative continuation on continued training trajectories, zero on stopping branches; extract F before adding current p(1-p)g deltaQ",
        "shared_q": "one ordinary backward fit per outer training fold, shared unchanged by all directions and base/C/C+F; no refitting within moderator strata",
        "working_features": "existing predictable F base: start/current context and previous engagement, accumulated earlier direction scores and observed engagement sums/counts (overall and since start), fixed scaling; all action interactions; baseline SBP for SBP only",
        "feature_change_from_pooled": "Q now uses the larger predictable history base previously used for F; this comparison does not isolate recursion alone",
        "forbidden_predictors": "no current/future engagement, realized future count, final SBP, eventual duration, terminal indicator, or held-out last-row mask",
        "stopping_policy": "observed continuation/stopping routes TRAINING responses only; held-out Q/F use stage and predecision history without terminal substitution or masking",
        "unsupported_stage_policy": "Q=F=0 at stages absent from the outer training sample; pair score becomes direct score; no participant/start exclusion or efficiency guarantee",
        "validation_fallback_count": fallback_pairs, "n_validation_fallback_pairs": fallback_pairs,
        "n_validation_fallback_starts": fallback_starts,
        "n_validation_fallback_participants": fallback_participants,
        "fallback_count_scope": "each held-out start/future pair counted once, not multiplied by method, direction, phase, or stratum",
        "future_score_scope": "post-start controls only; no pre-start projection or full-efficiency claim for random-start phase ratios or moderator strata",
        "phase_aggregation": "ratio of participant numerator and eligible start-count totals; every primary participant, including zero-start participants, enters each phase/stratum Wald calculation",
        "curve_aggregation": "same held-out per-start contributions and same fits, grouped by pre-start previous engagement (0,1,missing); separate ratio denominator per group",
        "engagement_history": engagement_history,
        "engagement_history_diagnostics": frame.attrs["engagement_history_diagnostics"],
        "engagement_timing_checked": engagement_history != "ordered",
        "engagement_availability_verified": False,
        "engagement_availability_assumption": "ASSUMED, not clock-verified: prior visits' engagement outcome and observed/missing status finalized before the next assignment; dates are calendar labels and source order is the actual visit sequence" if engagement_history == "ordered" else "availability follows the explicitly selected clock-history validation rule",
        "inference_assumptions": "independent primary-arm trajectories; sequential randomization; well-defined stopped-trajectory complete utility; predictable starts, histories, and direction; stable square-integrable working limits. A single dataset's SE ratios are descriptive, not Monte Carlo efficiency ratios",
        "utility_definition": "complete observed future app-opening average U_s, repeated as terminal utility for each start; no utility prefix is removed" if outcome == "longrun_app_open" else "(baseline_sbp-last_sbp)/10, positive improvement; fixed baseline term, historical global OLS adjustment not reused",
        "future_count_note": "complete-utility augmentation avoids requiring the realized-count-scaled removed prefix to be predictable; observation/stopping identification assumptions remain" if outcome == "longrun_app_open" else "terminal SBP does not require future engagement counts; missing engagement remains unavailable history",
        "stage_index_zero_based": True,
        "audit_only_keys_never_export": ["participant_totals", "curve_participant_totals", "fold_models", "cohort_fold_identity"],
    }
    if outcome == "sbp_improvement_10mmhg":
        metadata["sbp_data_audit"] = frame.attrs["sbp_data_audit"]
    result.update(metadata=metadata, fit_diagnostics=pd.DataFrame(diagnostics),
        future_score_diagnostics=pd.DataFrame(diagnostics), calibration_diagnostics=pd.DataFrame(),
        fold_models=fold_models, cohort_fold_identity=tuple(zip(pids, map(int, folds))))
    return result
