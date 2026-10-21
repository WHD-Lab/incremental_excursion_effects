"""Cross-fitted prefix controls for the common upward future-path direction.

The three estimators share the same outer-fold continuation fits. Calibration
uses inner out-of-fold pseudo-outcomes, so no outer validation trajectory is
used to choose its coefficient. Calibration can reduce population variance;
neither cross-fitting nor clipping guarantees a finite-sample improvement.
"""

from __future__ import annotations

from typing import TypedDict

import numpy as np

from simulation_study.section72_73_common import (
    SimConfig,
    _tail_predictions_for_split,
    crossfit_tail_predictions,
    make_fold_ids,
    tail_pseudooutcome,
)


class PrefixResult(TypedDict):
    contributions: dict[str, np.ndarray]
    estimates: dict[str, float]
    fold_diagnostics: list[dict[str, int | float | bool]]


def prefix_control_contribution(
    actions: np.ndarray,
    probabilities: np.ndarray,
    q0: np.ndarray,
    q1: np.ndarray,
) -> np.ndarray:
    """Return sum_k G_{k-1} (Q_k(1)-Q_k(0)) (A_k-p_k) per person.

    This helper assumes start time one and g_k=1 throughout. The cumulative
    score excludes the current decision. Q must be trained independently of
    the evaluated trajectory for the fitted control to retain conditional
    mean zero under the known design.
    """
    arrays = [np.asarray(value, dtype=float) for value in (actions, probabilities, q0, q1)]
    if arrays[0].ndim != 2 or any(value.shape != arrays[0].shape for value in arrays):
        raise ValueError("actions, probabilities, q0 and q1 must share shape (n, T)")
    residual = arrays[0] - arrays[1]
    prefix = np.zeros_like(residual)
    prefix[:, 1:] = np.cumsum(residual[:, :-1], axis=1)
    return np.sum(prefix * (arrays[3] - arrays[2]) * residual, axis=1)


def _calibrate_prefix(
    pseudooutcome: np.ndarray,
    control: np.ndarray,
    coefficient_bounds: tuple[float, float],
) -> dict[str, float | bool]:
    """Fit an intercept and scalar slope, retaining only the bounded slope."""
    phi = np.asarray(pseudooutcome, dtype=float)
    z = np.asarray(control, dtype=float)
    if phi.ndim != 1 or phi.shape != z.shape or phi.size < 2:
        raise ValueError("calibration requires at least two paired scalar observations")
    if not np.all(np.isfinite(phi)) or not np.all(np.isfinite(z)):
        raise ValueError("calibration pseudo-outcomes and controls must be finite")
    phi_centered = phi - phi.mean()
    z_centered = z - z.mean()
    variance = float(np.mean(z_centered**2))
    covariance = float(np.mean(z_centered * phi_centered))
    # A relative check also catches numerical variance around a nonzero constant
    # without treating an otherwise well-scaled, small-unit control as constant.
    tolerance = max(
        np.finfo(float).tiny,
        100 * np.finfo(float).eps * float(np.mean(z**2)),
    )
    zero_variance = variance <= tolerance
    raw_coefficient = 0.0 if zero_variance else covariance / variance
    coefficient = float(np.clip(raw_coefficient, *coefficient_bounds))
    return {
        "lambda": coefficient,
        "raw_lambda": raw_coefficient,
        "calibration_variance": variance,
        "calibration_covariance": covariance,
        "calibration_intercept": float(phi.mean() - coefficient * z.mean()),
        "calibration_control_mean": float(z.mean()),
        "calibration_phi_mean": float(phi.mean()),
        "calibration_variance_plain": float(np.mean(phi_centered**2)),
        "calibration_variance_adjusted": float(
            np.mean((phi_centered - coefficient * z_centered) ** 2)
        ),
        "zero_variance": bool(zero_variance),
    }


def estimator_tail_prefix_crossfit(
    dataset: dict[str, np.ndarray],
    weights: np.ndarray,
    cfg: SimConfig,
    fold_ids: np.ndarray,
    *,
    inner_folds: int = 3,
    calibration_seed: int = 20261020,
    coefficient_bounds: tuple[float, float] = (0.0, 1.0),
) -> PrefixResult:
    """Evaluate plain, unit-prefix and calibrated-prefix tail estimators.

    All inputs use the section72 common simulation format and the common
    direction g=1, starting at the first decision. For each outer training set:

    1. Fit complete continuation recursions on inner training folds and obtain
       held-out participant pseudo-outcomes and prefix controls.
    2. Estimate Cov(phi, Z)/Var(Z), including an intercept, and clip the slope
       to the prespecified interval (default [0, 1], which includes no update).
    3. Fit one complete recursion on the outer training set and evaluate all
       three estimators on the outer validation set.

    Validation subtracts lambda * Z, with Z uncentered. Centering the validation
    control using a training mean would destroy conditional unbiasedness.
    Inner fits and final outer fits differ; any asymptotic projection claim
    additionally requires stable nuisance and calibration limits.

    Returns contribution vectors, their empirical means, and one diagnostics
    record per outer fold. Diagnostics describe the inner calibration sample;
    they are not estimates of validation variance reductions.
    """
    weights = np.asarray(weights, dtype=float)
    fold_ids = np.asarray(fold_ids)
    if not isinstance(inner_folds, (int, np.integer)) or inner_folds < 2:
        raise ValueError("inner_folds must be an integer of at least two")
    if not isinstance(calibration_seed, (int, np.integer)) or calibration_seed < 0:
        raise ValueError("calibration_seed must be a nonnegative integer")
    bounds = np.asarray(coefficient_bounds, dtype=float)
    if bounds.shape != (2,) or not np.all(np.isfinite(bounds)):
        raise ValueError("coefficient_bounds must contain two finite values")
    if not bounds[0] <= 0.0 <= bounds[1]:
        raise ValueError("coefficient_bounds must be ordered and contain zero")
    if weights.shape != (cfg.horizon,) or not np.all(np.isfinite(weights)):
        raise ValueError("weights must be a finite vector of length cfg.horizon")
    required = ("states", "actions", "probs", "outcomes")
    if any(key not in dataset for key in required):
        raise ValueError(f"dataset must contain {required}")
    actions = np.asarray(dataset["actions"])
    if actions.ndim != 2 or actions.shape[1] != cfg.horizon:
        raise ValueError("actions must have shape (n, cfg.horizon)")
    n = actions.shape[0]
    if any(
        np.asarray(dataset[key]).shape != actions.shape
        for key in ("probs", "outcomes")
    ):
        raise ValueError("probs and outcomes must have the same shape as actions")
    states = np.asarray(dataset["states"])
    if states.ndim != 3 or states.shape[:2] != actions.shape or states.shape[2] != 3:
        raise ValueError("states must have shape (n, cfg.horizon, 3)")
    if fold_ids.shape != (n,) or not np.issubdtype(fold_ids.dtype, np.integer):
        raise ValueError("fold_ids must be an integer vector of length n")
    folds = np.unique(fold_ids)
    if folds.size < 2:
        raise ValueError("at least two outer folds are required")
    if any(np.count_nonzero(fold_ids != fold) < inner_folds for fold in folds):
        raise ValueError("each outer training set must contain at least inner_folds people")

    contributions = {
        name: np.zeros(n, dtype=float)
        for name in ("plain_tail", "prefix_unit", "prefix_calibrated")
    }
    diagnostics: list[dict[str, int | float | bool]] = []
    for fold_position, fold in enumerate(folds):
        train = fold_ids != fold
        valid = fold_ids == fold
        train_data = {key: np.asarray(dataset[key])[train] for key in required}
        valid_data = {key: np.asarray(dataset[key])[valid] for key in required}
        rng = np.random.default_rng(
            np.random.SeedSequence([int(calibration_seed), fold_position])
        )
        inner_ids = make_fold_ids(int(train.sum()), inner_folds, rng)
        inner_predictions = crossfit_tail_predictions(
            train_data, weights, cfg, inner_ids
        )
        calibration_phi = tail_pseudooutcome(train_data, weights, inner_predictions)
        calibration_z = prefix_control_contribution(
            train_data["actions"], train_data["probs"],
            inner_predictions[1], inner_predictions[2],
        )
        calibration = _calibrate_prefix(
            calibration_phi, calibration_z, (float(bounds[0]), float(bounds[1]))
        )

        # All three reported estimators share this one final outer-fold fit.
        _, validation_predictions = _tail_predictions_for_split(
            dataset, weights, cfg, train, valid
        )
        phi = tail_pseudooutcome(valid_data, weights, validation_predictions)
        z = prefix_control_contribution(
            valid_data["actions"], valid_data["probs"],
            validation_predictions[1], validation_predictions[2],
        )
        contributions["plain_tail"][valid] = phi
        contributions["prefix_unit"][valid] = phi - z
        contributions["prefix_calibrated"][valid] = phi - calibration["lambda"] * z
        diagnostics.append({
            "fold": int(fold),
            "n_train": int(train.sum()),
            "n_valid": int(valid.sum()),
            "inner_folds": int(inner_folds),
            **calibration,
        })

    return {
        "contributions": contributions,
        "estimates": {name: float(value.mean()) for name, value in contributions.items()},
        "fold_diagnostics": diagnostics,
    }
