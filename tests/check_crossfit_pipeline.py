"""Deterministic checks for the individual-level cross-fitting implementation."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "simulation_study"))

from section72_73_common import (  # noqa: E402
    SimConfig,
    crossfit_tail_predictions,
    estimator_aug_full_crossfit,
    estimator_aug_tail_crossfit,
    exact_recursions,
    make_fold_ids,
    simulate_dataset,
)
from simulate_section73_long_horizon import (  # noqa: E402
    OmittedModeratorConfig,
    crossfit_tail_predictions as crossfit_tail_predictions_73,
    simulate_dataset as simulate_dataset_73,
    utility_weights as utility_weights_73,
)


def main() -> None:
    cfg = SimConfig(
        name="section72_baseline",
        horizon=8,
        burden_max=2,
        initial_state_prob=0.5,
        utility="uniform",
        utility_gamma=1.0,
    )
    rng = np.random.default_rng(20260701)
    data = simulate_dataset(40, cfg, rng)
    fold_ids = make_fold_ids(40, 5, rng)
    if set(fold_ids.tolist()) != set(range(5)):
        raise AssertionError("fold labels are incomplete")
    if np.max(np.bincount(fold_ids)) - np.min(np.bincount(fold_ids)) > 1:
        raise AssertionError("fold sizes are not balanced")

    weights = exact_recursions(cfg)["weights"]
    predictions = crossfit_tail_predictions(data, weights, cfg, fold_ids)

    # Changing held-out outcomes must not change any nuisance prediction for
    # that fold. This checks the whole backward recursion, not only one fit.
    changed = {key: value.copy() for key, value in data.items()}
    held_out = fold_ids == 0
    changed["outcomes"][held_out, :] = 1 - changed["outcomes"][held_out, :]
    changed_predictions = crossfit_tail_predictions(changed, weights, cfg, fold_ids)
    for original, updated in zip(predictions, changed_predictions):
        np.testing.assert_allclose(original[held_out], updated[held_out], atol=0.0, rtol=0.0)

    cfg73 = OmittedModeratorConfig(horizon=8, burden_max=3, utility_gamma=0.98)
    data73 = simulate_dataset_73(40, cfg73, rng)
    folds73 = make_fold_ids(40, 5, rng)
    predictions73 = crossfit_tail_predictions_73(
        data73, utility_weights_73(cfg73), cfg73, folds73
    )
    changed73 = {key: value.copy() for key, value in data73.items()}
    held_out73 = folds73 == 0
    changed73["outcomes"][held_out73, :] = 1 - changed73["outcomes"][held_out73, :]
    changed_predictions73 = crossfit_tail_predictions_73(
        changed73, utility_weights_73(cfg73), cfg73, folds73
    )
    for original, updated in zip(predictions73, changed_predictions73):
        np.testing.assert_allclose(
            original[held_out73], updated[held_out73], atol=0.0, rtol=0.0
        )

    for estimator in (estimator_aug_full_crossfit, estimator_aug_tail_crossfit):
        estimate, contributions = estimator(data, weights, cfg, fold_ids)
        if not np.isfinite(estimate) or not np.all(np.isfinite(contributions)):
            raise AssertionError(f"{estimator.__name__} returned a non-finite value")
        np.testing.assert_allclose(estimate, np.mean(contributions), atol=1e-14, rtol=0.0)

    for bad_folds in (1, 41):
        try:
            make_fold_ids(40, bad_folds, rng)
        except ValueError:
            pass
        else:
            raise AssertionError(f"n_folds={bad_folds} should have failed")

    print("cross-fitting pipeline checks passed")


if __name__ == "__main__":
    main()
