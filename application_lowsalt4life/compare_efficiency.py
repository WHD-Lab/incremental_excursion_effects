"""Local-only estimator comparison; exports aggregates, never participant records.

Run as ``python -m application_lowsalt4life.compare_efficiency`` from the
repository root. Real-data runs require private input and output paths outside
the repository. No network services or model APIs are used.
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
from .efficiency_comparison import run_comparison
from .engagement_audit import load_engagement_audit, write_engagement_audit


REPOSITORY = Path(__file__).resolve().parents[1]
SYNTHETIC_FIXTURE = (
    REPOSITORY / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv"
)
ESTIMATE_COLUMNS = [
    "family", "phase", "direction", "estimator", "estimate", "se",
    "ci_low", "ci_high", "n_participants", "n_participants_with_starts",
    "n_starts", "status", "se_ratio_vs_plain", "variance_ratio_vs_plain",
]
DIFFERENCE_COLUMNS = [
    "family", "phase", "direction", "estimator", "reference",
    "estimate_difference", "se_difference", "ci_low", "ci_high", "status",
]
PAPER_METHOD_LABELS = {
    "plain": "Full-utility augmentation",
    "unit_prefix": "Full utility + past-score",
    "past_score_post_f": "Full utility + past-score + post-start F",
}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True,
                        help="New or empty directory for aggregate results.")
    parser.add_argument("--seed", type=int, default=20261020)
    parser.add_argument("--outer-folds", type=int, default=5)
    parser.add_argument("--inner-folds", type=int, default=3)
    parser.add_argument("--ridge", type=float, default=1e-6)
    parser.add_argument("--policy-reference-probability", type=float, default=0.8)
    parser.add_argument("--policy-smoothing-width", type=float, default=0.05)
    parser.add_argument("--invalid-prob-action", choices=["error", "drop"],
                        default="error")
    parser.add_argument(
        "--engagement-history", choices=["completed", "previous"], default="completed",
        help="Use the previous opportunity's engagement only after its 30-minute "
             "window closes (completed), or require all previous outcomes to be "
             "available and stop on overlapping windows (previous).",
    )
    parser.add_argument(
        "--audit-only", action="store_true",
        help="Write the local engagement data audit without fitting estimators.",
    )
    parser.add_argument(
        "--synthetic-check", action="store_true",
        help="Only for the repository's artificial fixture. Allows the "
             "explicit zero-calibration/zero-F fallback for two participants.",
    )
    return parser.parse_args(argv)


def validate_paths(args: argparse.Namespace) -> None:
    input_path = args.input.resolve()
    output_path = args.out.resolve()
    if args.synthetic_check:
        if input_path != SYNTHETIC_FIXTURE.resolve():
            raise ValueError("--synthetic-check requires the repository fixture.")
    elif input_path.is_relative_to(REPOSITORY) or output_path.is_relative_to(REPOSITORY):
        raise ValueError(
            "For a private run, use input and output locations outside the repository."
        )
    if not input_path.is_file():
        raise ValueError("The selected input file does not exist.")
    if output_path.exists() and (not output_path.is_dir() or any(output_path.iterdir())):
        raise ValueError("Choose a new or empty output directory; existing results are preserved.")


def _source_hashes() -> dict[str, str]:
    return {
        name: hashlib.sha256(
            (Path(__file__).parent / name).read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        for name in (
            "analysis.py", "efficiency_comparison.py", "compare_efficiency.py",
            "engagement_audit.py",
        )
    }


def write_outputs(result: dict, out: Path, args: argparse.Namespace) -> None:
    """Explicitly export only summary tables and non-identifying run metadata."""
    estimates = result["estimates"].loc[:, ESTIMATE_COLUMNS]
    differences = result["paired_differences"].loc[:, DIFFERENCE_COLUMNS]
    estimates.to_csv(out / "efficiency_estimates.csv", index=False)
    differences.to_csv(out / "efficiency_paired_differences.csv", index=False)
    estimates.loc[estimates["direction"].eq("dosage")].to_csv(
        out / "efficiency_primary_dosage.csv", index=False
    )
    candidates = estimates.loc[
        estimates["family"].eq("full_utility")
        & estimates["direction"].eq("dosage")
        & estimates["estimator"].isin(PAPER_METHOD_LABELS)
    ].copy()
    candidates["estimator_label"] = candidates["estimator"].map(PAPER_METHOD_LABELS)
    unit_se = candidates.loc[candidates["estimator"].eq("unit_prefix")].set_index("phase")["se"]
    denominator = candidates["phase"].map(unit_se)
    candidates["se_ratio_vs_past_score"] = candidates["se"].div(denominator.where(denominator.gt(0)))
    candidates.to_csv(out / "efficiency_paper_candidates.csv", index=False)

    # The core supplies aggregate training-fold diagnostics, with no IDs or
    # contributions. Keep this schema explicit to prevent accidental exports
    # when in-memory results gain new fields.
    diagnostic_columns = [
        name for name in (
            "family", "phase", "direction", "fold", "outer_fold", "n_train", "n_valid",
            "n_inner_folds", "n_training_participants", "n_training_with_starts",
            "lambda", "raw_lambda", "status", "control_variance",
            "calibration_covariance", "calibration_variance",
            "zero_variance",
        ) if name in result["calibration_diagnostics"].columns
    ]
    result["calibration_diagnostics"].loc[:, diagnostic_columns].to_csv(
        out / "efficiency_calibration.csv", index=False
    )
    future_columns = [
        "outer_fold", "model", "direction", "status",
        "n_training_participants", "n_training_pairs", "design_rank",
        "n_coefficients", "rank_deficient", "target_rms",
        "training_residual_rms", "response_source",
    ]
    result["future_score_diagnostics"].loc[:, future_columns].to_csv(
        out / "efficiency_future_score.csv", index=False
    )
    manifest = {
        "schema_version": 3,
        "status": "complete",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "input_kind": "synthetic_fixture" if args.synthetic_check else "private_local_file",
        "privacy": "Input filename, path, hash, participant IDs, fitted models, "
                   "and participant contributions are intentionally not exported.",
        "settings": {
            key: getattr(args, key) for key in (
                "seed", "outer_folds", "inner_folds", "ridge",
                "policy_reference_probability", "policy_smoothing_width",
                "invalid_prob_action", "synthetic_check",
                "audit_only", "engagement_history",
            )
        },
        "software": {"numpy": np.__version__, "pandas": pd.__version__,
                     "python": sys.version.split()[0]},
        "source_sha256": _source_hashes(),
        "source_hash_convention": "SHA-256 of source bytes with CRLF normalized to LF for Windows/macOS portability",
        "analysis": result["metadata"],
    }
    note = (
        "LowSalt4Life estimator comparison\n\n"
        "Target: average over eligible starting decisions within each phase of "
        "the future-average recorded app-opening derivative, in App + JITAI.\n"
        "full_utility: complete utility at every decision; valid augmentation "
        "without removing a prefix divided by a future observation count.\n"
        "legacy_tail: original remaining-reward construction; diagnostic only "
        "until its observation-process/predictability assumption is justified.\n"
        "Past-score and future-score controls cannot fix a target mismatch in legacy_tail.\n"
        "unit_prefix is the historical code key for the past-score correction.\n"
        "past_score_post_f adds the post-start future-score correction; "
        "past_score_post_f_restricted restricts only the F regression.\n"
        "F responses use inner-held-out full-utility Q contrasts; validation "
        "participants are excluded from every fit used for their corrections.\n"
        "No pre-start controls are added; this phase ratio is not claimed efficient.\n\n"
        "Input checks reject undefined future-average utilities. "
        "In completed-history mode, previous-opportunity engagement is missing "
        "until its 30-minute window closes; no older outcome is substituted. "
        "Cumulative engagement history uses completed windows only. "
        "The prior-engagement direction is zero while that previous result "
        "is unavailable, so it differs from the historical direction at those "
        "decisions. The dosage direction and future utility are unchanged. "
        "Previous-history mode instead rejects such overlapping windows. "
        "Both modes exclude same-timestamp assignments from past-score controls. "
        "All analysis rows are retained.\n"
        "date_created must represent assignment time, and outcomes and their "
        "observed/missing status must be available at the 30-minute endpoint, "
        "before any assignment at exactly that endpoint. Timestamp handling "
        "does not establish the conditional randomization law for tied assignments.\n\n"
        "Read ENGAGEMENT_DATA_AUDIT.txt and engagement_data_audit.json for "
        "raw/retained outcome coverage, assignment groups, and follow-up. "
        "Passing internal checks cannot establish that all source decisions "
        "or all app activity are present in this extract.\n\n"
        "Read efficiency_paper_candidates.csv first: the three primary methods "
        "for dosage by phase, ready for aggregate review before updating the paper. "
        "efficiency_primary_dosage.csv also retains calibration, restricted F, "
        "direct score and legacy-tail diagnostics. The broader table includes "
        "the other prespecified directions. SE ratios below one indicate lower "
        "estimated standard errors, not proven gains in true efficiency. Paired "
        "differences use within-participant covariance, not independent SEs.\n"
        "Calibration uses inner held-out participants and a coefficient bounded "
        "to [0,1]; fallback and boundary cases appear in efficiency_calibration.csv.\n"
        "F training diagnostics appear in efficiency_future_score.csv.\n"
        "Wald intervals require independent participant trajectories and stable "
        "fitted nuisance/calibration limits; they are not exact small-sample intervals.\n\n"
        "Review all aggregates for small-cell disclosure before sharing. "
        "No participant-level outputs or fitted models are saved. If an error "
        "log exists, keep it private and inspect it locally.\n"
    )
    if args.synthetic_check:
        note += (
            "\nSYNTHETIC EXECUTION CHECK ONLY: this fixture has two fixed-arm "
            "participants. Nested training is unavailable, so lambda=0 and F=0 "
            "are explicit fallbacks. Fixed copies of these artificial trajectories "
            "exercise the full fitting path in deterministic tests. The fixture "
            "numbers are not scientific results "
            "or evidence about precision or coverage.\n"
        )
    (out / "READ_ME.txt").write_text(note, encoding="utf-8")
    # A complete manifest is the last artifact: interrupted/failed exports
    # must not be mistaken for a complete paper-review bundle.
    output_names = (
        "efficiency_estimates.csv", "efficiency_paired_differences.csv",
        "efficiency_primary_dosage.csv", "efficiency_paper_candidates.csv",
        "efficiency_calibration.csv", "efficiency_future_score.csv", "READ_ME.txt",
        "engagement_data_audit.json", "ENGAGEMENT_DATA_AUDIT.txt",
    )
    manifest["output_sha256"] = {
        name: hashlib.sha256((out / name).read_bytes()).hexdigest()
        for name in output_names
    }
    (out / "efficiency_manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        validate_paths(args)
    except ValueError as exc:
        # These messages are authored above and never interpolate a private path.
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
        audit = load_engagement_audit(args.input)
        write_engagement_audit(audit, args.out)
        if audit["blocking_issues"]:
            print(
                "Engagement data checks found blocking issues. Inspect "
                "ENGAGEMENT_DATA_AUDIT.txt locally before fitting.",
                file=sys.stderr,
            )
            return 1
        if args.audit_only:
            print("Wrote the local engagement audit; no estimators were fitted.")
            return 0
        prepared = prepare_data(
            args.input, args.policy_reference_probability,
            args.policy_smoothing_width, args.invalid_prob_action,
        )
        result = run_comparison(
            prepared, seed=args.seed, outer_folds=args.outer_folds,
            inner_folds=args.inner_folds, ridge=args.ridge,
            allow_small_sample=args.synthetic_check,
            engagement_history=args.engagement_history,
        )
        result["metadata"]["n_dropped_invalid_prob_rows"] = int(
            prepared.attrs.get("n_dropped_invalid_prob_rows", 0)
        )
        result["metadata"]["engagement_data_audit"] = {
            "status": audit["status"],
            "completeness_status": audit["completeness_status"],
            "warning_count": len(audit["warnings"]),
        }
        write_outputs(result, args.out, args)
    except Exception:
        # Tracebacks can contain data or paths. Keep them in the analyst's
        # private staging directory, never in console output or the manifest.
        (args.out / "comparison_error.log").write_text(
            traceback.format_exc(), encoding="utf-8"
        )
        print("Comparison failed. Inspect comparison_error.log locally in the "
              "selected output directory; do not share it without review.",
              file=sys.stderr)
        return 1
    print("Wrote aggregate comparison tables and run notes to the selected output directory.")
    if args.synthetic_check:
        print("Synthetic execution check only; nested calibration/F training unavailable in this tiny fixture.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
