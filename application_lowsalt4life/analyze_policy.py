"""Prepare a first-order LowSalt4Life policy update in a separate local run.

No network calls, simulation, participant exports, or manuscript writes.
Use explicit private input/output paths outside the repository.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import traceback

import numpy as np
import pandas as pd

from .analysis import prepare_data
from .compare_efficiency import validate_paths
from .policy_estimation import estimate_policy_inputs
from .policy_optimization import optimize_policy


POLICY_DIRECTIONS = ("dosage", "context_reallocation", "prior_engagement")
ESTIMATORS = ("direct", "plain", "unit_prefix", "calibrated_prefix")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True,
                        help="New or empty private output directory.")
    parser.add_argument("--start-day", type=float, default=60.0)
    parser.add_argument("--estimator", choices=ESTIMATORS, default="unit_prefix",
                        help="Prespecify before looking at application results.")
    parser.add_argument("--kl-budget", type=float, default=0.01,
                        help="Empirical local path-KL budget per participant, in nats.")
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--probability-min", type=float, default=0.1)
    parser.add_argument("--probability-max", type=float, default=0.9)
    parser.add_argument("--seed", type=int, default=20261020)
    parser.add_argument("--outer-folds", type=int, default=5)
    parser.add_argument("--inner-folds", type=int, default=3)
    parser.add_argument("--ridge", type=float, default=1e-6)
    parser.add_argument("--invalid-prob-action", choices=["error", "drop"], default="error")
    parser.add_argument(
        "--synthetic-check", action="store_true",
        help="Only the existing artificial fixture; suppresses scientific recommendations.",
    )
    return parser.parse_args(argv)


def state_probabilities(eta: np.ndarray) -> pd.DataFrame:
    """Six possible policy-feature patterns; these are not participant records."""
    rows = []
    for context, context_value in (("grocery", 1.0), ("restaurant", -1.0)):
        for engagement, prior_value in (
            ("previous_not_opened", -1.0),
            ("unavailable_or_window_unfinished", 0.0),
            ("previous_opened", 1.0),
        ):
            shift = float(np.array([1.0, context_value, prior_value]) @ eta)
            q = float(1.0 / (1.0 + np.exp(-(np.log(4.0) + shift))))
            rows.append({
                "context": context, "prior_engagement": engagement,
                "log_odds_change": shift, "baseline_probability": 0.8,
                "updated_probability": q, "probability_change": q - 0.8,
            })
    return pd.DataFrame(rows)


def observed_shift_summary(
    operational_rows: pd.DataFrame, eta: np.ndarray, n_participants: int
) -> dict[str, float | int | str | None]:
    """Reduce private historical rows to population/decision-level summaries."""
    if operational_rows.empty:
        return {
            "n_post_activation_decisions": 0,
            "empirical_reference_path_kl": 0.0,
            "mean_sum_probability_change_per_participant": 0.0,
            "mean_probability_change_per_decision": None,
            "median_absolute_probability_change": None,
            "p90_absolute_probability_change": None,
            "max_absolute_probability_change": None,
        }
    h = operational_rows[[f"g_{name}" for name in POLICY_DIRECTIONS]].to_numpy(float)
    p = operational_rows["prob_sent"].to_numpy(float)
    q = 1.0 / (1.0 + np.exp(-(np.log(p / (1 - p)) + h @ eta)))
    change = q - p
    kl = p * np.log(p / q) + (1 - p) * np.log((1 - p) / (1 - q))
    return {
        "n_post_activation_decisions": int(len(p)),
        "empirical_reference_path_kl": float(np.maximum(kl, 0.0).sum() / n_participants),
        "mean_sum_probability_change_per_participant": float(change.sum() / n_participants),
        "mean_probability_change_per_decision": float(change.mean()),
        "median_absolute_probability_change": float(np.median(np.abs(change))),
        "p90_absolute_probability_change": float(np.quantile(np.abs(change), 0.9)),
        "max_absolute_probability_change": float(np.max(np.abs(change))),
        "interpretation": "Computed at logged histories; neither future-state predictions "
                          "nor evidence of finite policy-value improvement.",
    }


def run_policy_analysis(prepared: pd.DataFrame, args: argparse.Namespace) -> dict:
    estimation = estimate_policy_inputs(
        prepared, start_day=args.start_day, seed=args.seed,
        outer_folds=args.outer_folds, inner_folds=args.inner_folds,
        ridge=args.ridge, allow_small_sample=args.synthetic_check,
    )
    recommendation = optimize_policy(
        estimation["gradients"][args.estimator],
        estimation["covariances"][args.estimator],
        estimation["metric"], kl_budget=args.kl_budget, alpha=args.alpha,
        probability_bounds=(args.probability_min, args.probability_max),
        baseline_probability=0.8,
        allow_recommendation=(
            bool(estimation["metadata"]["inference_available"])
            and not args.synthetic_check
        ),
    )
    eta = np.asarray(recommendation["eta"], dtype=float)
    recommendation.update({
        "primary_estimator": args.estimator,
        "coefficient_order": list(POLICY_DIRECTIONS),
        "activation": f"First eligible decision on or after day {args.start_day:g}; "
                      "retain the baseline policy before activation.",
        "population": "All fixed-arm participants represented in the input; "
                      "those with no activation contribute zero.",
        "utility": "Future average of recorded app openings from activation to "
                   "end of observed follow-up; zero for no activation.",
        "policy_formula": "logit(q) = logit(0.8) + eta_dosage "
                          "+ eta_context * context + eta_prior * prior_engagement",
        "feature_definitions": {
            "context": "+1 grocery, -1 restaurant",
            "prior_engagement": "+1 previous eligible outcome opened, -1 not opened; "
                                "0 if unavailable or its 30-minute window is unfinished",
        },
        "scope": "First-order recommendation only; no finite policy-value certificate "
                 "and no policy deployed.",
        "observed_probability_shifts": observed_shift_summary(
            estimation["operational_rows"], eta,
            int(estimation["metadata"]["n_participants"]),
        ),
    })
    return {
        "estimation": estimation, "recommendation": recommendation,
        "state_probabilities": state_probabilities(eta),
    }


def write_outputs(result: dict, out: Path, args: argparse.Namespace) -> None:
    """Whitelist aggregate tables; never serialize the entire estimation result."""
    estimation = result["estimation"]
    schemas = {
        "gradient_table": (
            "policy_gradients.csv",
            ["estimator", "direction", "estimate", "se", "ci_low", "ci_high",
             "status", "n_participants", "n_active", "n_no_start"],
        ),
        "covariance_long": (
            "policy_covariance.csv",
            ["estimator", "direction_row", "direction_column", "covariance", "status"],
        ),
        "metric_long": (
            "policy_metric.csv", ["direction_row", "direction_column", "value"],
        ),
    }
    for key, (filename, columns) in schemas.items():
        estimation[key].loc[:, columns].to_csv(out / filename, index=False)
    calibration_columns = [
        column for column in (
            "outer_fold", "direction", "lambda", "raw_lambda", "status",
            "n_training_participants", "n_active_training",
            "calibration_variance", "calibration_covariance",
        ) if column in estimation["calibration_diagnostics"].columns
    ]
    estimation["calibration_diagnostics"].loc[:, calibration_columns].to_csv(
        out / "policy_calibration.csv", index=False
    )
    result["state_probabilities"].to_csv(out / "policy_state_probabilities.csv", index=False)
    (out / "policy_recommendation.json").write_text(
        json.dumps(result["recommendation"], indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    source_names = (
        "analysis.py", "efficiency_comparison.py", "compare_efficiency.py",
        "policy_estimation.py", "policy_optimization.py", "analyze_policy.py",
    )
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "input_kind": "synthetic_fixture" if args.synthetic_check else "private_local_file",
        "settings": {
            key: getattr(args, key) for key in (
                "start_day", "estimator", "kl_budget", "alpha",
                "probability_min", "probability_max", "seed", "outer_folds",
                "inner_folds", "ridge", "invalid_prob_action", "synthetic_check",
            )
        },
        "software": {"numpy": np.__version__, "pandas": pd.__version__,
                     "python": sys.version.split()[0]},
        "source_sha256": {
            name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
            for name in source_names
        },
        "analysis": estimation["metadata"],
        "privacy": "No input path, filename, participant IDs, row-level probabilities, "
                   "fitted models, or individual contributions are exported.",
    }
    (out / "policy_manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    note = (
        "LowSalt4Life operational-start policy analysis\n\n"
        "Read policy_recommendation.json first: it reports update or abstain, "
        "the coefficients, simultaneous first-order lower confidence bound, "
        "empirical local KL, and aggregate probability shifts.\n"
        "No policy has been deployed. A positive first-order bound is not a "
        "certificate of improved finite policy value.\n\n"
        "The objective starts at the first eligible decision on/after the "
        "prespecified day. It averages over ALL fixed-arm participants "
        "represented in the input, with "
        "zero utility/contributions for those without activation. This is not "
        "the phase-pooled objective from the efficiency comparison.\n\n"
        "A decision-level CSV cannot represent enrolled participants who have "
        "no rows at all. A complete enrollment roster would be needed to "
        "target that broader population.\n\n"
        "The default primary estimator is unit_prefix. Other gradient estimates "
        "are sensitivity diagnostics. Prespecify estimator, start day, features "
        "and tuning choices before examining private results; do not select "
        "whichever estimator yields the largest positive bound.\n"
        "The confidence penalty uses the FULL covariance of the estimated "
        "gradient, not marginal SEs and not an additional division by n.\n"
        "The fixed three-dimensional Wald calculation requires independent "
        "participants and stable nuisance limits. Rank-deficient covariance or "
        "metric yields abstention. No ridge is used to invent certainty.\n\n"
        "The KL-optimal direction is uniformly shrunk if necessary to keep "
        "all six feature-pattern probabilities within the chosen bounds. "
        "Probabilities are not clipped after optimization. This is a feasible "
        "conservative update, not necessarily the optimum with both constraints.\n"
        "The local KL budget uses an estimated metric. Reference-path KL and "
        "probability summaries use observed histories; they do not predict "
        "histories under the changed policy or certify population KL.\n\n"
        "Review aggregate exports for small-cell disclosure before sharing. "
        "Keep policy_error.log private if a failure creates one.\n"
    )
    if args.synthetic_check:
        note += (
            "\nSYNTHETIC EXECUTION CHECK ONLY. This fixture has two fixed-arm "
            "participants. It cannot support a three-dimensional confidence "
            "ellipsoid or a scientific policy recommendation. The update is zero.\n"
        )
    (out / "READ_ME.txt").write_text(note, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        validate_paths(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except OSError:
        print("Could not access the selected input or output location.", file=sys.stderr)
        return 2
    try:
        args.out.mkdir(parents=True, exist_ok=True)
    except OSError:
        print("Could not create the selected output directory.", file=sys.stderr)
        return 2
    try:
        prepared = prepare_data(args.input, 0.8, 0.05, args.invalid_prob_action)
        result = run_policy_analysis(prepared, args)
        result["estimation"]["metadata"]["n_dropped_invalid_prob_rows"] = int(
            prepared.attrs.get("n_dropped_invalid_prob_rows", 0)
        )
        write_outputs(result, args.out, args)
    except Exception:
        (args.out / "policy_error.log").write_text(
            traceback.format_exc(), encoding="utf-8"
        )
        print("Policy analysis failed. Inspect policy_error.log locally in the "
              "selected output directory; review it before sharing.", file=sys.stderr)
        return 1
    print("Wrote aggregate policy-analysis outputs to the selected output directory.")
    if args.synthetic_check:
        print("Synthetic execution check only; no scientific policy recommendation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
