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
from .provenance import source_hashes
import sys
import traceback

import numpy as np
import pandas as pd

from . import analysis
from .efficiency_comparison import audit_sbp_endpoints, run_comparison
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
OUTCOME_CODES = {
    "engagement": "longrun_app_open",
    "sbp": "sbp_improvement_10mmhg",
}
_ENGAGEMENT_ONLY_BLOCKERS = {
    "undefined_future_average_raw", "undefined_future_average_valid_probability",
}


def prepare_data(path: Path, policy_reference_probability: float,
                 policy_smoothing_width: float, invalid_prob_action: str,
                 engagement_history: str = "ordered", *,
                 treatments: tuple[str, ...] | None = None) -> pd.DataFrame:
    """Prepare comparison histories without fitting the historical SBP residualizer."""
    frame = pd.read_csv(path, parse_dates=["date_created"], low_memory=False)
    if treatments is not None:
        # The selected-arm audit checks the full input for conflicting labels
        # before normalization, probability exclusions or history construction.
        frame = frame.loc[frame["treatment"].isin(treatments)].copy()
    # The legacy normalizer requires the SBP column names even for engagement.
    # Represent an absent endpoint column as unknown, never as an imputed value,
    # so its audit blocks SBP while a valid engagement analysis can still run.
    for column in ("baseline_sbp", "last_sbp"):
        if column not in frame:
            frame[column] = np.nan
    frame = analysis.normalize_decision_points(frame, invalid_prob_action)
    if engagement_history == "ordered":
        legacy_order = frame["_input_row"].to_numpy().copy()
        # Restore the supplied visit sequence BEFORE any lags or suffix
        # utilities are computed. rand_id need not identify or order a visit.
        frame = frame.sort_values(["pid", "_input_row"], kind="mergesort").reset_index(drop=True)
        moved = frame["_input_row"].to_numpy() != legacy_order
        dates = pd.to_datetime(frame["date_created"], errors="coerce", utc=True).dt.normalize()
        if dates.isna().any() or frame["days_in_study"].isna().any():
            raise ValueError("Source visit order requires valid calendar dates and study days.")
        for _, group in frame.assign(_calendar_date=dates).groupby("pid", sort=False):
            if (group["_calendar_date"].diff().lt(pd.Timedelta(0)).any()
                    or group["days_in_study"].diff().lt(0).any()):
                raise ValueError("Source participant visit order must be chronological; rows are not silently reordered.")
        frame.attrs["visit_order_preparation"] = {
            "basis": "supplied source row order within participant, assumed chronological",
            "scope": ("all retained rows, before primary-arm selection" if treatments is None
                      else "retained rows of the requested treatment arms"),
            "n_rows_repositioned_vs_legacy_rand_id_sort": int(moved.sum()),
            "n_participants_reordered_vs_legacy_rand_id_sort": int(frame.loc[moved, "pid"].nunique()),
            "histories_and_suffix_utilities_recomputed_after_order_restoration": True,
        }
    frame = analysis.add_phase(frame)
    frame = analysis.add_direction_columns(
        frame, policy_reference_probability, policy_smoothing_width,
    )
    return analysis.add_future_utilities_and_scores(frame)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True,
                        help="New or empty directory for aggregate results.")
    parser.add_argument("--seed", type=int, default=20261020)
    parser.add_argument("--outer-folds", type=int, default=5)
    parser.add_argument("--inner-folds", type=int, default=3)
    parser.add_argument("--ridge", type=float, default=1e-6)
    parser.add_argument(
        "--outcome", choices=["engagement", "sbp", "both"], default="engagement",
        help="Outcome to compare. Both writes separate engagement/ and sbp/ folders "
             "plus a combined primary table; default preserves engagement-only runs.",
    )
    parser.add_argument("--policy-reference-probability", type=float, default=0.8)
    parser.add_argument("--policy-smoothing-width", type=float, default=0.05)
    parser.add_argument("--invalid-prob-action", choices=["error", "drop"],
                        default="error")
    parser.add_argument(
        "--engagement-history", choices=["ordered", "completed", "previous"], default="ordered",
        help="Default ordered: use source visit order and ASSUME each previous "
             "30-minute outcome is finalized before the next visit; date_created "
             "is a calendar date. completed/previous require actual assignment "
             "timestamps for elapsed-window diagnostics.",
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
    return source_hashes((
        "analysis.py", "efficiency_comparison.py", "compare_efficiency.py",
        "engagement_audit.py",
    ))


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
        "schema_version": 5,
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
                "audit_only", "engagement_history", "outcome",
            )
        },
        "software": {"numpy": np.__version__, "pandas": pd.__version__,
                     "python": sys.version.split()[0]},
        "source_sha256": _source_hashes(),
        "source_hash_convention": "SHA-256 of source bytes with CRLF normalized to LF for Windows/macOS portability",
        "analysis": result["metadata"],
    }
    is_sbp = result["metadata"].get("outcome_code") == OUTCOME_CODES["sbp"]
    target_note = (
        "Target: average over eligible starting decisions within each phase of "
        "the derivative of terminal SBP improvement, in App + JITAI.\n"
        "Utility is (baseline_sbp - last_sbp)/10, in 10-mmHg improvement units; "
        "positive derivatives favor lower final SBP. It is a terminal response "
        "at every starting/future pair, with no engagement tail or future-count divisor.\n"
        "This fixed baseline change replaces the historical full-extract fitted "
        "baseline adjustment for this NEW comparison. A baseline-only control "
        "does not change the population policy derivative under the stated "
        "randomization assumptions; finite estimates can differ from historical "
        "direct-score tables. Baseline SBP is included in Q/F predictors; final "
        "SBP is never a predictor. The historical fitted utility is not reused.\n"
        "Only full_utility is reported; a legacy engagement-tail family is not "
        "defined for this terminal endpoint. Missing or inconsistent endpoint "
        "values stop this outcome; no participants or starts are silently dropped. "
        "Read SBP_DATA_AUDIT.txt and sbp_data_audit.json.\n"
        if is_sbp else
        "Target: average over eligible starting decisions within each phase of "
        "the future-average recorded app-opening derivative, in App + JITAI.\n"
        "full_utility: complete utility at every decision; valid augmentation "
        "without removing a prefix divided by a future observation count.\n"
        "legacy_tail: original remaining-reward construction; diagnostic only "
        "until its observation-process/predictability assumption is justified.\n"
        "Past-score and future-score controls cannot fix a target mismatch in legacy_tail.\n"
    )
    history_note = (
        "Visit-order assumption for this paper: source rows within participant "
        "are chronological, including multiple visits on one calendar day. "
        "date_created records the visit calendar date, not an intraday clock. "
        "Each previous visit's 30-minute engagement outcome and observed/missing "
        "status are ASSUMED finalized and available before the next randomized "
        "visit. This availability is not empirically verified from the extract. "
        "Past-score C includes every strictly earlier visit since the selected "
        "start, including same-day visits; F history includes earlier outcomes "
        "under this assumption. Current and future outcomes are excluded from "
        "current predictors. Lags and suffix utilities are recomputed after "
        "restoring source order, so estimates may differ from older comparisons.\n\n"
        if args.engagement_history == "ordered" else
        "Elapsed-clock diagnostic mode requires actual assignment timestamps. "
        "completed masks the previous engagement until its 30-minute window "
        "closes; previous rejects a still-pending previous outcome. Both use "
        "closed-window outcome histories and exclude same-timestamp assignments "
        "from past-score controls. These modes are not appropriate for calendar "
        "dates without assignment times.\n\n"
    )
    note = (
        "LowSalt4Life estimator comparison\n\n"
        + target_note +
        "unit_prefix is the historical code key for the past-score correction.\n"
        "past_score_post_f adds the post-start future-score correction; "
        "past_score_post_f_restricted restricts only the F regression.\n"
        "F responses use inner-held-out full-utility Q contrasts; validation "
        "participants are excluded from every fit used for their corrections.\n"
        "No pre-start controls are added; this phase ratio is not claimed efficient.\n\n"
        "Input checks reject undefined future-average engagement utilities. "
        "All retained analysis rows are kept.\n" + history_note +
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
    if is_sbp:
        output_names += ("sbp_data_audit.json", "SBP_DATA_AUDIT.txt")
    manifest["output_sha256"] = {
        name: hashlib.sha256((out / name).read_bytes()).hexdigest()
        for name in output_names
    }
    (out / "efficiency_manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def _write_sbp_audit(frame: pd.DataFrame, out: Path, *, sample: str,
                     raw_audit: dict | None = None) -> dict:
    audit = audit_sbp_endpoints(frame)
    audit["sample"] = sample
    if raw_audit is not None:
        audit["raw_before_probability_filter"] = raw_audit
    (out / "sbp_data_audit.json").write_text(
        json.dumps(audit, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    (out / "SBP_DATA_AUDIT.txt").write_text(
        "LowSalt4Life distal blood-pressure data audit\n\n"
        "Status: " + audit["status"] + "\n"
        "Each retained participant requires finite, consistent baseline and final SBP.\n"
        "This checks the supplied endpoint columns; it does not verify the clinical "
        "visit, endpoint date, units, or participants absent from the extract.\n"
        "No missing endpoints are filled and no participants or starts are dropped.\n\n"
        + json.dumps(audit, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return audit


def _relevant_blockers(audit: dict, outcome: str) -> list[str]:
    return [issue for issue in audit["blocking_issues"]
            if outcome != "sbp" or issue not in _ENGAGEMENT_ONLY_BLOCKERS]


def _run_outcome(prepared: pd.DataFrame, audit: dict, args: argparse.Namespace,
                 raw_sbp_audit: dict | None) -> dict:
    write_engagement_audit(audit, args.out)
    if _relevant_blockers(audit, args.outcome):
        raise ValueError("Source checks block this outcome; read ENGAGEMENT_DATA_AUDIT.txt.")
    if args.outcome == "sbp":
        sbp_audit = _write_sbp_audit(
            prepared, args.out, sample="retained_after_explicit_probability_filter",
            raw_audit=raw_sbp_audit,
        )
        if sbp_audit["status"] != "ok":
            raise ValueError("Blood-pressure endpoint checks failed; read SBP_DATA_AUDIT.txt.")
    result = run_comparison(
        prepared, seed=args.seed, outer_folds=args.outer_folds,
        inner_folds=args.inner_folds, ridge=args.ridge,
        allow_small_sample=args.synthetic_check,
        engagement_history=args.engagement_history,
        outcome=OUTCOME_CODES[args.outcome],
    )
    result["metadata"]["n_dropped_invalid_prob_rows"] = int(
        prepared.attrs.get("n_dropped_invalid_prob_rows", 0)
    )
    result["metadata"]["visit_order_preparation"] = prepared.attrs.get("visit_order_preparation", {
        "basis": "legacy study-day/date/rand_id sort for explicit elapsed-clock mode",
    })
    result["metadata"]["engagement_data_audit"] = {
        "status": audit["status"], "completeness_status": audit["completeness_status"],
        "warning_count": len(audit["warnings"]),
        "blocking_issues_relevant_to_selected_outcome": _relevant_blockers(audit, args.outcome),
        "engagement_utility_issues_inapplicable_to_sbp": (
            sorted(set(audit["blocking_issues"]) & _ENGAGEMENT_ONLY_BLOCKERS)
            if args.outcome == "sbp" else []
        ),
    }
    write_outputs(result, args.out, args)
    return result


def _run_both(prepared: pd.DataFrame, audit: dict, args: argparse.Namespace,
              raw_sbp_audit: dict | None) -> int:
    outcomes, signatures, candidates = {}, {}, []
    for name in OUTCOME_CODES:
        output = args.out / name
        output.mkdir()
        child_args = argparse.Namespace(**{**vars(args), "out": output, "outcome": name})
        try:
            result = _run_outcome(prepared, audit, child_args, raw_sbp_audit)
            signatures[name] = {
                fold: tuple(model["validation_pids"])
                for fold, model in result["fold_models"].items()
            }
            table = pd.read_csv(output / "efficiency_paper_candidates.csv", float_precision="round_trip")
            table.insert(0, "outcome", name)
            table.insert(1, "outcome_code", OUTCOME_CODES[name])
            candidates.append(table)
            outcomes[name] = {
                "status": "complete", "directory": name,
                "manifest": name + "/efficiency_manifest.json",
                "n_primary_participants": result["metadata"]["n_primary_participants"],
                "n_primary_starts": result["metadata"]["n_primary_starts"],
            }
        except Exception:
            (output / "comparison_error.log").write_text(traceback.format_exc(), encoding="utf-8")
            outcomes[name] = {
                "status": "failed", "directory": name,
                "review": "Read the aggregate data audits; inspect the error log locally only.",
            }
    completed = sum(item["status"] == "complete" for item in outcomes.values())
    common_folds = (signatures["engagement"] == signatures["sbp"]) if completed == 2 else None
    status = "complete" if completed == 2 and common_folds else ("partial" if completed else "failed")
    if candidates:
        pd.concat(candidates, ignore_index=True).to_csv(args.out / "outcome_comparison.csv", index=False)
    (args.out / "READ_ME.txt").write_text(
        "LowSalt4Life engagement and distal blood-pressure comparison\n\n"
        "Status: " + status + "\n"
        "Read outcome_comparison.csv for the three primary methods by outcome and phase.\n"
        "engagement/ and sbp/ hold separate estimates, paired differences, diagnostics "
        "and completion manifests. Both use the same retained rows, seed and participant "
        "fold assignment when complete. A failed outcome does not erase the other.\n"
        "SBP utility is fixed (baseline_sbp-last_sbp)/10; its population policy "
        "derivative matches the historical baseline-adjusted target under the model, "
        "but finite estimates may differ. Read sbp/READ_ME.txt for this convention.\n"
        "Historical paper results are preserved. In ordered mode, chronological "
        "source visit order and availability of the previous finalized 30-minute "
        "engagement outcome before the next visit are assumptions for this paper, "
        "not timing claims verified from calendar dates. Source completeness "
        "remains unverified by this extract.\n"
        "Review aggregate outputs before sharing. Keep any execution/error logs private.\n",
        encoding="utf-8",
    )
    exported = ["READ_ME.txt", "ENGAGEMENT_DATA_AUDIT.txt", "engagement_data_audit.json"]
    for name in ("SBP_DATA_AUDIT.txt", "sbp_data_audit.json", "outcome_comparison.csv"):
        if (args.out / name).is_file():
            exported.append(name)
    for name, item in outcomes.items():
        child_manifest = args.out / name / "efficiency_manifest.json"
        if item["status"] == "complete":
            metadata = json.loads(child_manifest.read_text(encoding="utf-8"))
            exported += [name + "/" + file for file in (*metadata["output_sha256"], "efficiency_manifest.json")]
        else:
            exported += [name + "/" + file for file in (
                "ENGAGEMENT_DATA_AUDIT.txt", "engagement_data_audit.json", "SBP_DATA_AUDIT.txt", "sbp_data_audit.json",
            ) if (args.out / name / file).is_file()]
    manifest = {
        "schema_version": 5, "status": status, "outcome": "both",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "input_kind": "synthetic_fixture" if args.synthetic_check else "private_local_file",
        "privacy": "Only aggregate results and settings are exported; no input paths, "
                   "fingerprints, participant IDs, fitted models, or participant contributions.",
        "outcomes": outcomes, "common_participant_folds": common_folds,
        "analysis_assumptions": audit.get("analysis_assumptions", {}),
        "visit_order_preparation": prepared.attrs.get("visit_order_preparation", {}),
        "settings": {key: getattr(args, key) for key in (
            "seed", "outer_folds", "inner_folds", "ridge", "engagement_history",
            "policy_reference_probability", "policy_smoothing_width", "invalid_prob_action", "synthetic_check",
        )},
        "source_sha256": _source_hashes(),
        "software": {"numpy": np.__version__, "pandas": pd.__version__, "python": sys.version.split()[0]},
        "output_sha256": {name: hashlib.sha256((args.out / name).read_bytes()).hexdigest()
                          for name in exported},
    }
    (args.out / "efficiency_manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print("Both-outcome comparison completed." if status == "complete" else
          "An outcome stopped; completed outputs were preserved. Read the root manifest and data audits; keep logs private.")
    return 0 if status == "complete" else 1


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
        audit["analysis_assumptions"] = {
            "engagement_history": args.engagement_history,
            "chronological_source_visit_order": "assumed_for_paper" if args.engagement_history == "ordered" else "elapsed_clock_mode",
            "previous_engagement_finalized_before_next_assignment": "assumed_for_paper" if args.engagement_history == "ordered" else "requires_assignment_clock",
            "intraday_timing_empirically_verified": False,
        }
        write_engagement_audit(audit, args.out)
        selected = tuple(OUTCOME_CODES) if args.outcome == "both" else (args.outcome,)
        raw_sbp_audit = None
        if "sbp" in selected:
            raw_sbp = pd.read_csv(
                args.input, usecols=lambda name: name in {"pid", "treatment", "baseline_sbp", "last_sbp"},
                low_memory=False,
            )
            raw_sbp_audit = _write_sbp_audit(raw_sbp, args.out, sample="raw_before_probability_filter")
        if all(_relevant_blockers(audit, outcome) for outcome in selected):
            print(
                "Engagement data checks found blocking issues. Inspect "
                "ENGAGEMENT_DATA_AUDIT.txt locally before fitting.",
                file=sys.stderr,
            )
            return 1
        if args.audit_only:
            print("Wrote the local data audits; no estimators were fitted.")
            blocked = any(_relevant_blockers(audit, outcome) for outcome in selected)
            return 1 if blocked or (raw_sbp_audit and raw_sbp_audit["status"] != "ok") else 0
        prepared = prepare_data(
            args.input, args.policy_reference_probability,
            args.policy_smoothing_width, args.invalid_prob_action,
            args.engagement_history,
        )
        if args.outcome == "both":
            _write_sbp_audit(
                prepared, args.out, sample="retained_after_explicit_probability_filter",
                raw_audit=raw_sbp_audit,
            )
            return _run_both(prepared, audit, args, raw_sbp_audit)
        _run_outcome(prepared, audit, args, raw_sbp_audit)
    except Exception:
        # Tracebacks can contain data or paths. Keep them in the analyst's
        # private staging directory, never in console output or the manifest.
        (args.out / "comparison_error.log").write_text(
            traceback.format_exc(), encoding="utf-8"
        )
        print("Comparison failed. Read the aggregate data audits first; inspect "
              "comparison_error.log locally for details and keep it private.",
              file=sys.stderr)
        return 1
    print("Wrote aggregate comparison tables and run notes to the selected output directory.")
    if args.synthetic_check:
        print("Synthetic execution check only; nested calibration/F training unavailable in this tiny fixture.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
