r"""Run the matched recursive LowSalt4Life comparison in a private local terminal.

Example, from the repository root (input/output remain outside the repository)::

    uv run --locked python -m application_lowsalt4life.compare_recursive \
      --input "$HOME/Downloads/engage_distal.csv" \
      --out "$HOME/Downloads/analysis_private/recursive_$(date +%Y%m%d_%H%M%S)" \
      --outcome both --seed 20260702 --outer-folds 5 --ridge 1e-6 \
      --engagement-history ordered --invalid-prob-action drop \
      --expect-primary-participants 101 --expect-primary-starts 4831

Only aggregate results and allowlisted paper inputs enter the review archive.
No historical files, input data, participant contributions or fitted models
are overwritten or exported. Run locally; no network or model calls are made.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PureWindowsPath
import sys
import traceback
import zipfile

import numpy as np
import pandas as pd

from . import analysis
from .provenance import source_hashes
from .compare_efficiency import prepare_data
from .efficiency_comparison import audit_sbp_endpoints
from .engagement_audit import load_engagement_audit, write_engagement_audit
from .render_recursive import METHOD_LABELS


REPOSITORY = Path(__file__).resolve().parents[1]
SYNTHETIC_FIXTURE = REPOSITORY / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv"
OUTCOME_CODES = {"engagement": "longrun_app_open", "sbp": "sbp_improvement_10mmhg"}
ESTIMATE_COLUMNS = [
    "family", "phase", "direction", "estimator", "estimate", "se", "ci_low", "ci_high",
    "n_participants", "n_participants_with_starts", "n_starts", "status",
    "se_ratio_vs_plain", "variance_ratio_vs_plain",
]
DIFFERENCE_COLUMNS = [
    "family", "phase", "direction", "estimator", "reference", "estimate_difference",
    "se_difference", "ci_low", "ci_high", "status",
]
FIT_COLUMNS = [
    "outer_fold", "stage_index", "n_training_participants", "n_training_pairs",
    "n_stopping_response_pairs", "n_continuation_response_pairs", "n_features",
    "design_rank", "q_fit_status", "f_fit_status", "n_validation_pairs",
    "n_validation_fallback_pairs", "terminal_training_f_zero",
]
SOURCE_FILES = (
    "analysis.py", "compare_efficiency.py", "efficiency_comparison.py",
    "engagement_audit.py", "recursive_comparison.py", "compare_recursive.py", "render_recursive.py",
)
ANALYSIS_KEYS = (
    "fitting_method", "estimation_engine", "outcome_code", "primary_family", "families", "methods",
    "seed", "outer_folds_requested", "outer_folds_used", "ridge", "n_primary_participants", "n_primary_starts",
    "phase_start_counts", "prior_engagement_start_counts", "synthetic_smoke_only", "scientific_inference_available",
    "ordinary_continuation", "derivative_continuation", "shared_q", "working_features", "feature_change_from_pooled",
    "forbidden_predictors", "stopping_policy", "unsupported_stage_policy", "validation_fallback_count",
    "n_validation_fallback_pairs", "n_validation_fallback_starts", "n_validation_fallback_participants",
    "fallback_count_scope", "future_score_scope", "phase_aggregation", "curve_aggregation", "utility_definition",
    "future_count_note", "inference_assumptions", "engagement_history", "engagement_history_diagnostics",
    "engagement_timing_checked", "engagement_availability_verified", "engagement_availability_assumption",
    "stage_index_zero_based", "sbp_data_audit",
)
_ENGAGEMENT_ONLY_BLOCKERS = {
    "undefined_future_average_raw", "undefined_future_average_valid_probability",
}
_PAPER_SUFFIXES = {".csv", ".tex", ".dat", ".json", ".txt"}


def _positive_int(value: str) -> int:
    result = int(value)
    if result <= 0:
        raise argparse.ArgumentTypeError("Use a positive integer.")
    return result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="New or empty private output directory.")
    parser.add_argument("--outcome", choices=["engagement", "sbp", "both"], default="both")
    parser.add_argument("--seed", type=int, default=20260702)
    parser.add_argument("--outer-folds", type=int, default=5)
    parser.add_argument("--ridge", type=float, default=1e-6)
    parser.add_argument("--engagement-history", choices=["ordered"], default="ordered")
    parser.add_argument("--policy-reference-probability", type=float, default=0.8)
    parser.add_argument("--policy-smoothing-width", type=float, default=0.05)
    parser.add_argument("--invalid-prob-action", choices=["error", "drop"], default="error")
    parser.add_argument("--expect-primary-participants", type=_positive_int,
                        help="Stop before fitting if the retained fixed-arm participant count differs.")
    parser.add_argument("--expect-primary-starts", type=_positive_int,
                        help="Stop before fitting if the retained fixed-arm decision count differs.")
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--synthetic-check", action="store_true",
                        help="Only the existing public artificial fixture; suppress scientific inference.")
    return parser.parse_args(argv)


def validate_paths(args: argparse.Namespace) -> None:
    source, output = args.input.resolve(), args.out.resolve()
    if args.synthetic_check:
        if source != SYNTHETIC_FIXTURE.resolve():
            raise ValueError("--synthetic-check requires the repository's artificial fixture.")
    elif source.is_relative_to(REPOSITORY) or output.is_relative_to(REPOSITORY):
        raise ValueError("Keep private input and output locations outside the repository.")
    if not source.is_file():
        raise ValueError("The selected input file does not exist.")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("Choose a new or empty output directory; existing results are preserved.")
    if args.outer_folds < 2 or not np.isfinite(args.ridge) or args.ridge < 0:
        raise ValueError("Use at least two outer folds and a finite nonnegative ridge parameter.")


def _file_digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _source_hashes() -> dict[str, str]:
    return source_hashes(SOURCE_FILES)


def _assumptions() -> dict:
    return {
        "engagement_history": "ordered",
        "date_created_resolution": "calendar_day",
        "chronological_source_visit_order": "assumed_for_paper",
        "previous_engagement_finalized_before_next_assignment": "assumed_for_paper",
        "intraday_timing_empirically_verified": False,
        "utility": "Recorded-opportunity future-average engagement or fixed (baseline_sbp-last_sbp)/10 terminal SBP.",
        "control_scope": "Post-start C/F for participant phase ratios; no all-time efficiency claim.",
    }


def _run_recursive(prepared: pd.DataFrame, *, args: argparse.Namespace, outcome: str) -> dict:
    from .recursive_comparison import run_comparison
    return run_comparison(
        prepared, seed=args.seed, outer_folds=args.outer_folds, ridge=args.ridge,
        outcome=OUTCOME_CODES[outcome], engagement_history="ordered",
        allow_small_sample=args.synthetic_check,
    )


def _cohort_summary(estimates: pd.DataFrame) -> dict:
    rows = estimates.loc[estimates["direction"].eq("dosage") & estimates["estimator"].eq("plain")]
    if set(rows["phase"]) != set(analysis.PHASE_LABELS) or len(rows) != len(analysis.PHASE_LABELS):
        raise ValueError("The recursive result must retain every prespecified phase.")
    participants = rows["n_participants"].unique()
    if len(participants) != 1:
        raise ValueError("The participant population must be common to all phases.")
    return {
        "n_primary_participants": int(participants[0]),
        "n_primary_starts": int(rows["n_starts"].sum()),
        "phase_start_counts": {str(row.phase): int(row.n_starts) for row in rows.itertuples()},
    }


def _validate_retained_cohort(result: dict, primary: pd.DataFrame) -> None:
    estimates = result["estimates"]
    keys = ["family", "phase", "direction", "estimator"]
    expected_rows = len(analysis.PHASE_LABELS) * len(analysis.DIRECTION_ORDER) * len(METHOD_LABELS)
    if len(estimates) != expected_rows or estimates.duplicated(keys).any():
        raise ValueError("Every prespecified method/direction/phase must have exactly one summary.")
    counts = primary.groupby("phase", sort=False).size()
    participants = primary.groupby("phase", sort=False)["pid"].nunique()
    if (not estimates["n_participants"].eq(primary["pid"].nunique()).all()
            or not estimates["n_starts"].eq(estimates["phase"].map(counts).fillna(0)).all()
            or not estimates["n_participants_with_starts"].eq(estimates["phase"].map(participants).fillna(0)).all()):
        raise ValueError("A recursive method changed the retained participant or starting-point population.")
    if {pid for pid, _ in result["cohort_fold_identity"]} != set(primary["pid"].unique()):
        raise ValueError("The fitted cohort differs from the retained primary input population.")


def _write_outcome(result: dict, out: Path, *, outcome: str, args: argparse.Namespace) -> list[str]:
    """Project the in-memory result onto explicit aggregate schemas only."""
    out.mkdir()
    estimates = result["estimates"].loc[:, ESTIMATE_COLUMNS].copy()
    if set(estimates["estimator"]) != set(METHOD_LABELS) or not estimates["family"].eq("full_utility").all():
        raise ValueError("The recursive comparison must report the four prespecified full-utility methods.")
    estimates["estimator_label"] = estimates["estimator"].map(METHOD_LABELS)
    estimates.to_csv(out / "recursive_estimates.csv", index=False)
    result["paired_differences"].loc[:, DIFFERENCE_COLUMNS].to_csv(
        out / "recursive_paired_differences.csv", index=False)
    estimates.loc[estimates["direction"].eq("dosage")].to_csv(out / "recursive_primary_dosage.csv", index=False)
    result["curve_estimates"].loc[:, [*ESTIMATE_COLUMNS, "prior_engagement"]].to_csv(
        out / "recursive_curve_estimates.csv", index=False)
    fit = result["fit_diagnostics"].loc[:, FIT_COLUMNS].copy()
    fit.to_csv(out / "recursive_fit_diagnostics.csv", index=False)
    # The backward pass fits Q and F jointly at each stage; the diagnostic
    # schema contains no fitted coefficients, training responses or IDs.
    fallback_count = int(pd.to_numeric(fit["n_validation_fallback_pairs"]).sum())
    note = (
        "LowSalt4Life recursive comparison\n\n"
        "This is a NEW matched backward-recursive full-utility comparison, not the frozen historical replay or the pooled-regression comparison.\n"
        "Methods are direct score, recursive augmentation, augmentation plus C, and augmentation plus C and post-start F. All share Q fits, participants, starts and outer folds.\n"
        "The complete future-average engagement utility is retained in the recursion; no prefix divided by a future count is discarded. SBP uses (baseline_sbp-last_sbp)/10.\n"
        "Source within-participant rows define ordered visits, including same-day visits. Previous engagement results and their observation status are ASSUMED finalized before the next randomized visit, not verified from calendar dates.\n"
        "Read recursive_fit_diagnostics.csv for stage support, rank, stopping responses, fit status and validation fallback counts. Sparse late stages can require predictable fallback controls; these are not proof that the continuation models were learned accurately.\n"
        f"Validation start/future pairs using fallback controls: {fallback_count}.\n"
        "Participant ratio Wald SEs require independent trajectories, sequential randomization and stable fitted limits. Estimated SE ratios do not establish true efficiency gains or interval coverage. No pre-start/all-time phase-ratio efficiency is claimed.\n"
        "The prior-engagement curves use post-start controls and preserve their starting-stratum target under the stated history assumption.\n"
        "Only aggregate CSVs are exported. Private participant totals, fold assignments, fitted models and input fingerprints are excluded. Review small cells locally before sharing the review archive.\n"
    )
    if args.synthetic_check:
        note += "\nSYNTHETIC EXECUTION CHECK ONLY: scientific inference is suppressed; fixture estimates are not study findings.\n"
    (out / "READ_ME.txt").write_text(note, encoding="utf-8")
    files = [
        "recursive_estimates.csv", "recursive_paired_differences.csv", "recursive_primary_dosage.csv",
        "recursive_curve_estimates.csv", "recursive_fit_diagnostics.csv", "READ_ME.txt",
    ]
    metadata = result["metadata"]
    child = {
        "schema_version": 1, "status": "complete", "outcome": outcome,
        "outcome_code": OUTCOME_CODES[outcome], "cohort": _cohort_summary(estimates),
        "analysis": {key: metadata[key] for key in ANALYSIS_KEYS if key in metadata},
        "analysis_assumptions": _assumptions(), "shared_q_fits_across_methods": True,
        "scientific_inference_available": bool(metadata.get("scientific_inference_available", not args.synthetic_check)),
        "validation_fallback_pair_count": fallback_count,
        "q_fit_status_counts": {str(key): int(value) for key, value in fit["q_fit_status"].value_counts().items()},
        "f_fit_status_counts": {str(key): int(value) for key, value in fit["f_fit_status"].value_counts().items()},
        "output_sha256": {name: _file_digest(out / name) for name in files},
    }
    _write_json(out / "recursive_manifest.json", child)
    return [*files, "recursive_manifest.json"]


def _write_review_bundle(out: Path, relative_files: list[str], manifest: dict) -> None:
    """Package only explicit aggregate paths; never glob private output folders."""
    names = sorted(set(relative_files))
    for name in names:
        path = Path(name)
        windows = PureWindowsPath(name)
        if (windows.drive or windows.root or "\\" in name or ".." in path.parts
                or path.suffix not in _PAPER_SUFFIXES):
            raise ValueError("A report attempted to export a file outside the aggregate allowlist.")
        if not (out / path).resolve().is_relative_to(out.resolve()) or not (out / path).is_file():
            raise ValueError("A report file is missing or lies outside the output directory.")
    manifest["output_sha256"] = {name: _file_digest(out / name) for name in names}
    manifest["share_bundle"] = "recursive_review_bundle.zip"
    manifest["share_bundle_hash_file"] = "recursive_review_bundle.sha256"
    manifest_text = json.dumps(manifest, indent=2, allow_nan=False) + "\n"
    with zipfile.ZipFile(out / "recursive_review_bundle.zip", "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            archive.write(out / name, arcname=name)
        archive.writestr("recursive_manifest.json", manifest_text)
    digest = _file_digest(out / "recursive_review_bundle.zip")
    (out / "recursive_review_bundle.sha256").write_text(
        digest + "  recursive_review_bundle.zip\n", encoding="utf-8")
    # A complete root manifest is published only after all reports and the
    # share archive exist. The archive does not hash itself recursively.
    (out / "recursive_manifest.json").write_text(manifest_text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        validate_paths(args)
    except (ValueError, OSError) as error:
        print(str(error) if isinstance(error, ValueError) else "Could not access the selected locations.", file=sys.stderr)
        return 2
    try:
        args.out.mkdir(parents=True, exist_ok=True)
    except OSError:
        print("Could not create the selected output directory.", file=sys.stderr)
        return 2
    selected = tuple(OUTCOME_CODES) if args.outcome == "both" else (args.outcome,)
    try:
        input_digest = _file_digest(args.input)  # Local consistency guard; never exported.
        audit = load_engagement_audit(args.input)
        audit["analysis_assumptions"] = _assumptions()
        write_engagement_audit(audit, args.out)
        blockers = set(audit["blocking_issues"])
        if "engagement" not in selected:
            blockers -= _ENGAGEMENT_ONLY_BLOCKERS
        if blockers:
            _write_json(args.out / "recursive_manifest.json", {"schema_version": 1, "status": "blocked", "stage": "input_audit"})
            print("Data checks stopped this run. Inspect ENGAGEMENT_DATA_AUDIT.txt locally.", file=sys.stderr)
            return 1
        if args.audit_only:
            if "sbp" in selected:
                raw = pd.read_csv(args.input, usecols=lambda name: name in {
                    "pid", "treatment", "baseline_sbp", "last_sbp",
                }, low_memory=False)
                sbp_audit = audit_sbp_endpoints(raw)
                sbp_audit["sample"] = "raw_before_probability_filter"
                _write_json(args.out / "sbp_data_audit.json", sbp_audit)
                if sbp_audit["status"] != "ok":
                    print("Raw SBP endpoint checks found issues; inspect sbp_data_audit.json locally.", file=sys.stderr)
                    return 1
            print("Wrote the local audit; no estimators were fitted.")
            return 0
        prepared = prepare_data(args.input, args.policy_reference_probability, args.policy_smoothing_width,
                                args.invalid_prob_action, "ordered")
        primary = prepared.loc[prepared["treatment"].eq(analysis.PRIMARY_TREATMENT)]
        retained_counts = {"participants": int(primary["pid"].nunique()), "starts": int(len(primary))}
        expected = {"participants": args.expect_primary_participants, "starts": args.expect_primary_starts}
        if any(value is not None and retained_counts[key] != value for key, value in expected.items()):
            _write_json(args.out / "recursive_manifest.json", {
                "schema_version": 1, "status": "blocked", "stage": "cohort_expectation",
                "expected_primary_counts": expected, "retained_primary_counts": retained_counts,
                "interpretation": "Counts are a sanity check, not proof of participant identity against an earlier extract.",
            })
            print("Retained fixed-arm counts differ from the expected counts; no estimators were fitted. Read recursive_manifest.json locally.", file=sys.stderr)
            return 1
        exported = ["engagement_data_audit.json", "ENGAGEMENT_DATA_AUDIT.txt"]
        if "sbp" in selected:
            sbp_audit = audit_sbp_endpoints(prepared)
            _write_json(args.out / "sbp_data_audit.json", sbp_audit)
            exported.append("sbp_data_audit.json")
            if sbp_audit["status"] != "ok":
                _write_json(args.out / "recursive_manifest.json", {"schema_version": 1, "status": "blocked", "stage": "sbp_audit"})
                print("SBP endpoint checks stopped this run. Inspect sbp_data_audit.json locally.", file=sys.stderr)
                return 1
        results = {}
        for name in selected:
            print("Fitting the recursive " + name + " comparison on the retained fixed-arm sample.", flush=True)
            results[name] = _run_recursive(prepared, args=args, outcome=name)
            _validate_retained_cohort(results[name], primary)
            print("Completed the recursive " + name + " fits and aggregate calculations.", flush=True)
        identities = [results[name]["cohort_fold_identity"] for name in selected]
        if any(identity != identities[0] for identity in identities[1:]):
            raise ValueError("Outcome cohorts or participant folds differ; no matched bundle was released.")
        cohorts = {name: _cohort_summary(result["estimates"]) for name, result in results.items()}
        if any(cohort != cohorts[selected[0]] for cohort in cohorts.values()):
            raise ValueError("Outcome participant or phase-start populations differ.")
        if _file_digest(args.input) != input_digest:
            raise ValueError("The local input changed during this run; no matched bundle was released.")
        for name, result in results.items():
            exported.extend(name + "/" + file for file in _write_outcome(result, args.out / name, outcome=name, args=args))
        from .render_recursive import write_recursive_outputs
        exported.extend(write_recursive_outputs(results, args.out))
        combined = []
        for name, result in results.items():
            rows = result["estimates"].loc[result["estimates"]["direction"].eq("dosage"), ESTIMATE_COLUMNS].copy()
            rows.insert(0, "outcome", name)
            combined.append(rows)
        pd.concat(combined, ignore_index=True).to_csv(args.out / "recursive_outcome_comparison.csv", index=False)
        exported.append("recursive_outcome_comparison.csv")
        note = (
            "LowSalt4Life matched recursive comparison\n\n"
            "Read recursive_manifest.json, each outcome's aggregate tables/fit diagnostics, and paper/TABLE_NOTES.txt.\n"
            "Historical and pooled results are unchanged. This archive contains only explicit aggregate reports and paper inputs.\n"
            "Review the aggregate tables locally for disclosure before sharing recursive_review_bundle.zip. Error logs, source input, participant-level data and fitted models are never included.\n"
        )
        (args.out / "READ_ME.txt").write_text(note, encoding="utf-8")
        exported.append("READ_ME.txt")
        manifest = {
            "schema_version": 1, "status": "complete", "outcome": args.outcome,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "input_kind": "synthetic_fixture" if args.synthetic_check else "private_local_file",
            "analysis_engine": "participant_cross_fitted_backward_full_utility_recursion",
            "common_participant_cohort_and_folds": True, "common_phase_start_counts": True,
            "shared_q_fits_across_methods": True, "outcomes": cohorts,
            "analysis_assumptions": _assumptions(),
            "visit_order_preparation": prepared.attrs.get("visit_order_preparation", {}),
            "n_dropped_invalid_prob_rows": int(prepared.attrs.get("n_dropped_invalid_prob_rows", 0)),
            "settings": {key: getattr(args, key) for key in (
                "seed", "outer_folds", "ridge", "outcome", "engagement_history", "invalid_prob_action",
                "policy_reference_probability", "policy_smoothing_width", "synthetic_check",
                "expect_primary_participants", "expect_primary_starts",
            )},
            "software": {"numpy": np.__version__, "pandas": pd.__version__, "python": sys.version.split()[0]},
            "source_sha256": _source_hashes(),
            "source_hash_convention": "SHA-256 with CRLF normalized to LF.",
            "privacy": "No input filename, path, fingerprint, participant IDs, fold identities, individual contributions, or fitted models are exported.",
        }
        _write_review_bundle(args.out, exported, manifest)
    except Exception:
        (args.out / "recursive_review_bundle.zip").unlink(missing_ok=True)
        (args.out / "recursive_review_bundle.sha256").unlink(missing_ok=True)
        (args.out / "recursive_error.log").write_text(traceback.format_exc(), encoding="utf-8")
        _write_json(args.out / "recursive_manifest.json", {"schema_version": 1, "status": "failed", "stage": "recursive_comparison"})
        print("Recursive comparison stopped. Read the data audits and inspect recursive_error.log locally; keep the log private.", file=sys.stderr)
        return 1
    print("Wrote the matched recursive results, paper inputs and aggregate review archive.")
    if args.synthetic_check:
        print("Synthetic execution check only; estimates are not scientific results.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
