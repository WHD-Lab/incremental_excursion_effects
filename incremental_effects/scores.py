"""Participant contributions, independent of data-generating mechanisms."""
from __future__ import annotations

import numpy as np


def assignment_arrays(actions, probabilities):
    """Validate binary assignments and broadcast known probabilities to (n,T)."""
    actions = np.asarray(actions, dtype=float)
    if actions.ndim != 2 or min(actions.shape) < 1 or not np.all(np.isin(actions, (0, 1))):
        raise ValueError("actions must be a nonempty binary (n,T) array")
    try:
        probabilities = np.broadcast_to(np.asarray(probabilities, dtype=float), actions.shape)
    except ValueError as exc:
        raise ValueError("probabilities must broadcast to (n,T)") from exc
    if not np.all(np.isfinite(probabilities)) or np.any((probabilities <= 0) | (probabilities >= 1)):
        raise ValueError("known probabilities must lie strictly between zero and one")
    return actions, probabilities


def direction_array(directions, shape):
    """Broadcast a scalar tilt or validate ordered vector tilt coordinates."""
    if directions is None:
        return np.ones(shape)
    values = np.asarray(directions, dtype=float)
    if values.ndim <= 2:
        try:
            values = np.broadcast_to(values, shape)
        except ValueError as exc:
            raise ValueError("scalar directions must broadcast to (n,T)") from exc
    elif values.ndim != 3 or values.shape[:2] != shape or values.shape[2] < 1:
        raise ValueError("vector directions must have shape (n,T,d)")
    if not np.all(np.isfinite(values)):
        raise ValueError("directions must be finite and predictable")
    return values


def _stage_array(value, shape, name):
    value = np.asarray(value, dtype=float)
    if value.shape == (shape[0],):
        value = np.broadcast_to(value[:, None], shape)
    if value.shape != shape or not np.all(np.isfinite(value)):
        raise ValueError(f"{name} must be finite with shape (n,) or (n,T)")
    return value


def _directed_sum(terms, directions):
    if directions.ndim == 2:
        return np.sum(directions * terms, axis=1)
    # Accumulate in time order, also matching the historical vector policy API.
    result = np.zeros((len(terms), directions.shape[2]))
    for k in range(terms.shape[1]):
        result += directions[:, k] * terms[:, k, None]
    return result


def direct_contributions(actions, probabilities, utility, directions=None):
    """Return U times the accumulated assignment score, one row per person."""
    actions, probabilities = assignment_arrays(actions, probabilities)
    utility = np.asarray(utility, dtype=float)
    if utility.shape != (len(actions),) or not np.all(np.isfinite(utility)):
        raise ValueError("utility must be a finite participant vector")
    directions = direction_array(directions, actions.shape)
    score = _directed_sum(actions - probabilities, directions)
    return utility * score if score.ndim == 1 else utility[:, None] * score


def augmented_contributions(actions, probabilities, utility_or_tails,
                            q_obs, q0, q1, directions=None):
    """Known-design residual-plus-contrast score, scalar or vector direction.

    For complete-utility augmentation pass U (n,); for a predictable-prefix
    tail representation pass the corresponding realized tails (n,T). Q must
    match that choice. Feature maps/directions must use predecision history.
    """
    actions, probabilities = assignment_arrays(actions, probabilities)
    utility = _stage_array(utility_or_tails, actions.shape, "utility_or_tails")
    q_obs, q0, q1 = (_stage_array(q, actions.shape, name)
                     for q, name in ((q_obs, "q_obs"), (q0, "q0"), (q1, "q1")))
    terms = ((actions - probabilities) * (utility - q_obs)
             + probabilities * (1 - probabilities) * (q1 - q0))
    return _directed_sum(terms, direction_array(directions, actions.shape))


def past_score_control(actions, probabilities, q0, q1, directions=None, *, contrasts=None):
    """Sum G_(k-1) Delta_Q_k (A_k-p_k), with exclusive score prefix."""
    actions, probabilities = assignment_arrays(actions, probabilities)
    q0 = _stage_array(q0, actions.shape, "q0")
    q1 = _stage_array(q1, actions.shape, "q1")
    residual = actions - probabilities
    directions = direction_array(directions, actions.shape)
    score = residual * directions if directions.ndim == 2 else residual[..., None] * directions
    prefix = np.zeros_like(score)
    prefix[:, 1:] = np.cumsum(score[:, :-1], axis=1)
    delta = q1 - q0 if contrasts is None else _stage_array(contrasts, actions.shape, "contrasts")
    if prefix.ndim == 2:
        return np.sum(prefix * delta * residual, axis=1)
    return np.sum(prefix * delta[..., None] * residual[..., None], axis=1)


def future_score_control(actions, probabilities, future):
    """Return the predictable future-gradient control to subtract from a score.

    This function returns the control itself with a positive sign; callers
    subtract it from their participant contribution exactly once.
    """
    actions, probabilities = assignment_arrays(actions, probabilities)
    future = np.asarray(future, dtype=float)
    if (future.ndim not in (2, 3) or future.shape[:2] != actions.shape
            or (future.ndim == 3 and future.shape[2] < 1)
            or not np.all(np.isfinite(future))):
        raise ValueError("future must be finite with shape (n,T) or (n,T,d)")
    residual = actions - probabilities
    return np.sum(future * (residual if future.ndim == 2 else residual[..., None]), axis=1)


def tail_utilities(outcomes, weights):
    """Sum weighted realized rewards from each decision through the horizon.

    Weights retain their original scale and may be signed. Treating these tails
    as equivalent to a full utility requires a predictable discarded prefix;
    this arithmetic helper cannot establish that scientific condition.
    """
    outcomes, weights = np.asarray(outcomes, dtype=float), np.asarray(weights, dtype=float)
    if outcomes.ndim != 2 or weights.shape != (outcomes.shape[1],):
        raise ValueError("outcomes must have shape (n,T), weights (T,)")
    if not np.all(np.isfinite(outcomes)) or not np.all(np.isfinite(weights)):
        raise ValueError("outcomes and weights must be finite")
    result = np.zeros_like(outcomes)
    running = np.zeros(len(outcomes))
    for k in range(outcomes.shape[1] - 1, -1, -1):
        running = running + weights[k] * outcomes[:, k]
        result[:, k] = running
    return result


def calibrate_control(pseudooutcome, control, coefficient_bounds=(0., 1.)):
    """Training-only scalar projection; validation must subtract the raw control."""
    phi, z = np.asarray(pseudooutcome, dtype=float), np.asarray(control, dtype=float)
    bounds = np.asarray(coefficient_bounds, dtype=float)
    if phi.ndim != 1 or phi.shape != z.shape or phi.size < 2:
        raise ValueError("calibration requires at least two paired scalar observations")
    if not np.all(np.isfinite(phi)) or not np.all(np.isfinite(z)):
        raise ValueError("calibration pseudo-outcomes and controls must be finite")
    if bounds.shape != (2,) or not np.all(np.isfinite(bounds)) or bounds[0] > bounds[1]:
        raise ValueError("coefficient bounds must be finite and ordered")
    phi_centered, z_centered = phi - phi.mean(), z - z.mean()
    variance = float(np.mean(z_centered**2))
    covariance = float(np.mean(z_centered * phi_centered))
    tolerance = max(np.finfo(float).tiny, 100 * np.finfo(float).eps * float(np.mean(z**2)))
    zero_variance = variance <= tolerance
    raw = 0.0 if zero_variance else covariance / variance
    coefficient = float(np.clip(raw, *bounds))
    return {"lambda": coefficient, "raw_lambda": raw,
            "calibration_variance": variance, "calibration_covariance": covariance,
            "calibration_intercept": float(phi.mean() - coefficient * z.mean()),
            "calibration_control_mean": float(z.mean()), "calibration_phi_mean": float(phi.mean()),
            "calibration_variance_plain": float(np.mean(phi_centered**2)),
            "calibration_variance_adjusted": float(np.mean((phi_centered - coefficient * z_centered)**2)),
            "zero_variance": bool(zero_variance)}
