"""Cross-fitted prefix controls for the common upward future-path direction.

The three estimators share the same outer-fold continuation fits. Calibration
uses inner out-of-fold pseudo-outcomes, so no outer validation trajectory is
used to choose its coefficient. Calibration can reduce population variance;
neither cross-fitting nor clipping guarantees a finite-sample improvement.
"""

from __future__ import annotations

from typing import TypedDict

import numpy as np

from incremental_effects.scores import calibrate_control, past_score_control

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


def prefix_control_contribution(actions, probabilities, q0, q1):
    """Historical upward-direction adapter for the shared past-score control."""
    return past_score_control(actions, probabilities, q0, q1)


def _calibrate_prefix(pseudooutcome, control, coefficient_bounds):
    return calibrate_control(pseudooutcome, control, coefficient_bounds)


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
