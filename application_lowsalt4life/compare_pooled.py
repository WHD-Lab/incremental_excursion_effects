r"""Reproduce the reviewed pooled LowSalt4Life analysis and same-fit curves locally.

Example, from the repository root (input/output remain outside the repository)::

    uv run --locked python -m application_lowsalt4life.compare_pooled \
      --input "$HOME/Downloads/engage_distal.csv" \
      --out "$HOME/Downloads/analysis_private/pooled_paper_$(date +%Y%m%d_%H%M%S)" \
      --outcome both --seed 20260702 --outer-folds 5 --inner-folds 3 --ridge 1e-6 \
      --engagement-history ordered --invalid-prob-action drop \
      --expect-primary-participants 101 --expect-primary-starts 4831

The original reviewed pooled estimates and paired comparisons must match the
frozen aggregate reference before a complete review archive is released.
Only aggregate results and allowlisted paper inputs enter the review archive.
No historical files, input data, participant contributions or fitted models
are overwritten or exported. Run locally; no network or model calls are made.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import traceback
import zipfile

import numpy as np
import pandas as pd

from . import analysis
from .compare_efficiency import prepare_data
from .efficiency_comparison import audit_sbp_endpoints
from .engagement_audit import load_engagement_audit, write_engagement_audit
from .render_pooled import METHOD_LABELS


REPOSITORY = Path(__file__).resolve().parents[1]
SYNTHETIC_FIXTURE = REPOSITORY / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv"
REFERENCE_DIRECTORY = Path(__file__).resolve().parent / "reference/pooled_ordered_20261022"
REFERENCE_RTOL = 1e-9
REFERENCE_ATOL = 1e-10
_REFERENCE_CONTRACT = {
    "reference_id": "pooled_ordered_both_outcomes_20261022_163004",
    "source_commit": "f0a4cfb34c4954ea4b1df6666ab72fc3a1752b2a",
    "analysis_engine": "pooled_complete_utility",
    "primary_family": "full_utility",
    "engagement_utility": "observed future-average app opening; complete utility at every start/future pair",
    "sbp_utility": "(baseline_sbp - last_sbp) / 10; fixed terminal utility; no fitted endpoint residualization",
}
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
CALIBRATION_COLUMNS = [
    "family", "phase", "direction", "fold", "outer_fold", "n_train", "n_valid",
    "n_inner_folds", "n_training_participants", "n_training_with_starts",
    "lambda", "raw_lambda", "status", "control_variance",
    "calibration_covariance", "calibration_variance", "zero_variance",
]
FUTURE_COLUMNS = [
    "outer_fold", "model", "direction", "status", "n_training_participants",
    "n_training_pairs", "design_rank", "n_coefficients", "rank_deficient",
    "target_rms", "training_residual_rms", "response_source",
]
SOURCE_FILES = (
    "analysis.py", "compare_efficiency.py", "efficiency_comparison.py",
    "engagement_audit.py", "compare_pooled.py", "render_pooled.py", "render_recursive.py",
)
ANALYSIS_KEYS = (
    "fitting_method", "estimation_engine", "outcome_code", "primary_family", "families", "methods",
    "seed", "outer_folds_requested", "outer_folds_used", "inner_folds_requested", "ridge",
    "n_primary_participants", "n_primary_starts",
    "phase_start_counts", "prior_engagement_start_counts", "synthetic_smoke_only", "scientific_inference_available",
    "utility", "utility_definition", "outcome_scale", "baseline_adjustment_policy",
    "diagnostic_family", "coefficient_bounds", "small_sample_warning", "calibration_status_counts",
    "calibration_fallback_count", "future_score_status_counts", "future_score_fallback_count",
    "future_score_models", "future_score_features", "future_score_response", "future_score_control",
    "future_score_scope", "future_score_small_sample_fallback", "degenerate_direction_count",
    "zero_future_count_policy", "engagement_window_minutes", "engagement_history_definition",
    "engagement_availability_assumptions", "prior_engagement_direction_note", "past_score_history_definition",
    "phase_aggregation", "calibration", "inference_assumptions", "legacy_tail_caveat", "uncertainty_note",
    "curve_estimates_included", "curve_fitting", "curve_aggregation", "engagement_history", "engagement_history_diagnostics",
    "engagement_timing_checked", "engagement_availability_verified", "engagement_availability_assumption",
    "date_created_resolution", "visit_sequence_assumption", "sbp_data_audit", "sbp_repeated_values", "terminal_target_note",
)
REFERENCE_SETTINGS = (
    "seed", "outer_folds", "inner_folds", "ridge", "engagement_history",
    "policy_reference_probability", "policy_smoothing_width", "invalid_prob_action",
)
_TOLERANT_COLUMNS = {
    "estimate", "se", "ci_low", "ci_high", "se_ratio_vs_plain", "variance_ratio_vs_plain",
    "estimate_difference", "se_difference",
}
_COUNT_COLUMNS = {"n_participants", "n_participants_with_starts", "n_starts"}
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
    parser.add_argument("--inner-folds", type=int, default=3)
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
    if min(args.outer_folds, args.inner_folds) < 2 or not np.isfinite(args.ridge) or args.ridge < 0:
        raise ValueError("Use at least two outer and inner folds and a finite nonnegative ridge parameter.")


def _file_digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _reference_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _source_hashes() -> dict[str, str]:
    return {
        name: hashlib.sha256((Path(__file__).parent / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for name in SOURCE_FILES
    }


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


class ReferenceMismatch(ValueError):
    """A safe aggregate-only failure report; never include input records."""

    def __init__(self, issue: str, **details):
        super().__init__("The reviewed pooled reference did not match; no review archive was released.")
        self.report = {"status": "mismatch", "issue": issue, **details}


def _load_reference() -> dict:
    """Read only the fixed, reviewed aggregate reference shipped with this code."""
    manifest_path = REFERENCE_DIRECTORY / "reference_manifest.json"
    reference = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_files = {
        f"{outcome}/{filename}"
        for outcome in OUTCOME_CODES
        for filename in ("efficiency_estimates.csv", "efficiency_paired_differences.csv")
    }
    if (reference.get("schema_version") != 1
            or any(reference.get(key) != value for key, value in _REFERENCE_CONTRACT.items())
            or set(reference.get("files", {})) != expected_files):
        raise ReferenceMismatch("invalid_reference_manifest")
    tolerances = reference.get("numeric_tolerances", {})
    for key, maximum in (("rtol", REFERENCE_RTOL), ("atol", REFERENCE_ATOL)):
        value = tolerances.get(key)
        if not isinstance(value, (int, float)) or not np.isfinite(value) or value != maximum:
            raise ReferenceMismatch("invalid_reference_tolerance")
    for name, digest in reference["files"].items():
        if _reference_digest(REFERENCE_DIRECTORY / name) != digest:
            raise ReferenceMismatch("reference_file_hash_mismatch", table=name)
    reference["manifest_sha256"] = _reference_digest(manifest_path)
    return reference


def _reference_preflight(args: argparse.Namespace, primary: pd.DataFrame) -> dict | None:
    if args.synthetic_check:
        return None
    reference = _load_reference()
    if any(getattr(args, key) != reference["settings"].get(key) for key in REFERENCE_SETTINGS):
        raise ReferenceMismatch("settings_differ_from_reviewed_run")
    retained = {
        "n_primary_participants": int(primary["pid"].nunique()),
        "n_primary_starts": int(len(primary)),
    }
    phase_counts = {str(phase): int(primary["phase"].eq(phase).sum()) for phase in analysis.PHASE_LABELS}
    if retained != reference["cohort"] or phase_counts != reference["phase_start_counts"]:
        raise ReferenceMismatch("cohort_counts_differ_from_reviewed_run", retained_cohort=retained,
                                retained_phase_start_counts=phase_counts)
    return reference


def _compare_reference_frame(actual: pd.DataFrame, expected: pd.DataFrame, *, table: str) -> dict:
    if list(actual.columns) != list(expected.columns):
        raise ReferenceMismatch("columns_differ", table=table)
    if actual.shape != expected.shape:
        raise ReferenceMismatch("shape_differs", table=table)
    for name in expected.columns:
        left, right = actual[name].reset_index(drop=True), expected[name].reset_index(drop=True)
        if not np.array_equal(left.isna().to_numpy(), right.isna().to_numpy()):
            raise ReferenceMismatch("missingness_differs", table=table, column=name)
        observed = ~right.isna()
        if name in _TOLERANT_COLUMNS or name in _COUNT_COLUMNS:
            left_values = pd.to_numeric(left[observed], errors="raise").to_numpy(dtype=float)
            right_values = pd.to_numeric(right[observed], errors="raise").to_numpy(dtype=float)
            if not (np.isfinite(left_values).all() and np.isfinite(right_values).all()):
                raise ReferenceMismatch("nonfinite_numeric_value", table=table, column=name)
            matches = (np.isclose(left_values, right_values, rtol=REFERENCE_RTOL, atol=REFERENCE_ATOL)
                       if name in _TOLERANT_COLUMNS else left_values == right_values)
        else:
            matches = left[observed].astype(str).to_numpy() == right[observed].astype(str).to_numpy()
        if not np.all(matches):
            raise ReferenceMismatch("values_differ", table=table, column=name,
                                    n_mismatched_cells=int((~matches).sum()))
    return {"status": "matched", "n_rows": len(actual), "n_columns": len(actual.columns)}


def _verify_reference(results: dict, reference: dict | None) -> dict:
    if reference is None:
        return {
            "status": "not_applicable_synthetic_fixture",
            "interpretation": "Public artificial execution check only; no agreement with study results is claimed.",
        }
    if (_reference_digest(REFERENCE_DIRECTORY / "reference_manifest.json") != reference["manifest_sha256"]
            or any(_reference_digest(REFERENCE_DIRECTORY / name) != digest
                   for name, digest in reference["files"].items())):
        raise ReferenceMismatch("reference_changed_during_run")
    checked = {}
    for outcome, result in results.items():
        for key, filename, columns in (
            ("estimates", "efficiency_estimates.csv", ESTIMATE_COLUMNS),
            ("paired_differences", "efficiency_paired_differences.csv", DIFFERENCE_COLUMNS),
        ):
            name = f"{outcome}/{filename}"
            expected = pd.read_csv(REFERENCE_DIRECTORY / name, float_precision="round_trip")
            checked[name] = _compare_reference_frame(result[key].loc[:, columns], expected, table=name)
    return {
        "status": "matched", "reference_id": reference["reference_id"],
        "reference_manifest_sha256": reference["manifest_sha256"],
        "reference_files_sha256": reference["files"], "tables": checked,
        "reference_hash_convention": "SHA-256 with CRLF normalized to LF.",
        "settings_and_cohort_counts_match": True,
        "numeric_tolerances": {"rtol": REFERENCE_RTOL, "atol": REFERENCE_ATOL},
        "comparison_policy": "Exact columns, row order, categories, status, counts and missingness; tolerance only for finite estimate/SE/CI/ratio values.",
        "identity_scope": "Counts and numerical agreement check the reviewed output; identities/folds are matched exactly between new outcomes in memory, without exporting them.",
    }


def _run_pooled(prepared: pd.DataFrame, *, args: argparse.Namespace, outcome: str) -> dict:
    from .efficiency_comparison import run_comparison
    return run_comparison(
        prepared, seed=args.seed, outer_folds=args.outer_folds, inner_folds=args.inner_folds, ridge=args.ridge,
        outcome=OUTCOME_CODES[outcome], engagement_history="ordered",
        allow_small_sample=args.synthetic_check, include_curves=True,
    )


def _cohort_summary(estimates: pd.DataFrame) -> dict:
    rows = estimates.loc[estimates["family"].eq("full_utility")
                         & estimates["direction"].eq("dosage") & estimates["estimator"].eq("plain")]
    if set(rows["phase"]) != set(analysis.PHASE_LABELS) or len(rows) != len(analysis.PHASE_LABELS):
        raise ValueError("The pooled result must retain every prespecified phase.")
    participants = rows["n_participants"].unique()
    if len(participants) != 1:
        raise ValueError("The participant population must be common to all phases.")
    return {
        "n_primary_participants": int(participants[0]),
        "n_primary_starts": int(rows["n_starts"].sum()),
        "phase_start_counts": {str(row.phase): int(row.n_starts) for row in rows.itertuples()},
    }


def _validate_retained_cohort(result: dict, primary: pd.DataFrame) -> None:
    if (result["metadata"].get("fitting_method") != "pooled_complete_utility"
            or result["metadata"].get("curve_estimates_included") is not True):
        raise ValueError("The results must use the reviewed pooled fit and request same-fit curves.")
    estimates = result["estimates"]
    keys = ["family", "phase", "direction", "estimator"]
    expected_rows = len(analysis.PHASE_LABELS) * len(analysis.DIRECTION_ORDER) * len(METHOD_LABELS)
    selected = estimates.loc[estimates["family"].eq("full_utility") & estimates["estimator"].isin(METHOD_LABELS)]
    if len(selected) != expected_rows or estimates.duplicated(keys).any():
        raise ValueError("Every prespecified method/direction/phase must have exactly one summary.")
    counts = primary.groupby("phase", sort=False).size()
    participants = primary.groupby("phase", sort=False)["pid"].nunique()
    if (not estimates["n_participants"].eq(primary["pid"].nunique()).all()
            or not estimates["n_starts"].eq(estimates["phase"].map(counts).fillna(0)).all()
            or not estimates["n_participants_with_starts"].eq(estimates["phase"].map(participants).fillna(0)).all()):
        raise ValueError("A pooled method changed the retained participant or starting-point population.")
    if {pid for pid, _ in result["cohort_fold_identity"]} != set(primary["pid"].unique()):
        raise ValueError("The fitted cohort differs from the retained primary input population.")


def _write_outcome(result: dict, out: Path, *, outcome: str, args: argparse.Namespace) -> list[str]:
    """Project the in-memory result onto explicit aggregate schemas only."""
    out.mkdir()
    estimates = result["estimates"].loc[:, ESTIMATE_COLUMNS].copy()
    estimates.to_csv(out / "efficiency_estimates.csv", index=False)
    result["paired_differences"].loc[:, DIFFERENCE_COLUMNS].to_csv(
        out / "efficiency_paired_differences.csv", index=False)
    estimates.loc[estimates["direction"].eq("dosage")].to_csv(out / "efficiency_primary_dosage.csv", index=False)
    result["curve_estimates"].loc[:, [*ESTIMATE_COLUMNS, "prior_engagement"]].to_csv(
        out / "pooled_curve_estimates.csv", index=False)
    calibration = result["calibration_diagnostics"]
    calibration.loc[:, [name for name in CALIBRATION_COLUMNS if name in calibration]].to_csv(
        out / "efficiency_calibration.csv", index=False)
    result["future_score_diagnostics"].loc[:, FUTURE_COLUMNS].to_csv(
        out / "efficiency_future_score.csv", index=False)
    primary = estimates.loc[estimates["family"].eq("full_utility")
                            & estimates["direction"].eq("dosage") & estimates["estimator"].isin(METHOD_LABELS)].copy()
    primary["estimator_label"] = primary["estimator"].map(METHOD_LABELS)
    primary.to_csv(out / "pooled_primary_comparison.csv", index=False)
    note = (
        "LowSalt4Life pooled comparison\n\n"
        "This reproduces the reviewed pooled complete-utility comparison with its established fitting specification and adds prior-engagement curves using those same held-out fits.\n"
        "Primary methods are direct score, pooled augmentation, augmentation plus C, and augmentation plus C and post-start F. All share Q fits, participants, starts and outer folds.\n"
        "Q regresses complete start-specific utility on pooled start/future-visit features; F learning uses inner-held-out Q contrasts. No backward recursion or stratum-specific fitting is used.\n"
        "Engagement is the future average of observed outcomes at recorded opportunities, not all app events or a calendar-time average. No prefix divided by a future count is discarded. SBP uses fixed (baseline_sbp-last_sbp)/10; no global fitted endpoint residualization.\n"
        "Source within-participant rows define ordered visits, including same-day visits. Previous engagement results and their observation status are ASSUMED finalized before the next randomized visit, not verified from calendar dates.\n"
        "Read efficiency_calibration.csv and efficiency_future_score.csv for training-fold diagnostics. Calibration, restricted-F, and legacy-tail rows remain in the original analysis CSVs; legacy-tail is diagnostic only and is never used for primary tables or curves.\n"
        "Participant ratio Wald SEs require independent trajectories, sequential randomization and stable fitted limits. Estimated SE ratios do not establish true efficiency gains or interval coverage. No pre-start/all-time phase-ratio efficiency is claimed.\n"
        "Each prior-engagement curve uses the same held-out per-start contributions as its corresponding marginal estimator, with a separate start-stratum denominator and all retained participants in its ratio SE.\n"
        "Only aggregate CSVs are exported. Private participant totals, fold assignments, fitted models and input fingerprints are excluded. Review small cells locally before sharing the review archive.\n"
    )
    if args.synthetic_check:
        note += "\nSYNTHETIC EXECUTION CHECK ONLY: scientific inference is suppressed; fixture estimates are not study findings.\n"
    (out / "READ_ME.txt").write_text(note, encoding="utf-8")
    files = [
        "efficiency_estimates.csv", "efficiency_paired_differences.csv", "efficiency_primary_dosage.csv",
        "pooled_curve_estimates.csv", "efficiency_calibration.csv", "efficiency_future_score.csv",
        "pooled_primary_comparison.csv", "READ_ME.txt",
    ]
    metadata = result["metadata"]
    child = {
        "schema_version": 1, "status": "complete", "outcome": outcome,
        "outcome_code": OUTCOME_CODES[outcome], "cohort": _cohort_summary(estimates),
        "analysis": {key: metadata[key] for key in ANALYSIS_KEYS if key in metadata},
        "analysis_assumptions": _assumptions(), "shared_q_fits_across_methods": True,
        "scientific_inference_available": bool(metadata.get("scientific_inference_available", not args.synthetic_check)),
        "same_q_f_fits_for_marginals_and_curves": True,
        "stratum_specific_fitting": False,
        "output_sha256": {name: _file_digest(out / name) for name in files},
    }
    _write_json(out / "pooled_manifest.json", child)
    return [*files, "pooled_manifest.json"]


def _write_review_bundle(out: Path, relative_files: list[str], manifest: dict) -> None:
    """Package only explicit aggregate paths; never glob private output folders."""
    names = sorted(set(relative_files))
    for name in names:
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or path.suffix not in _PAPER_SUFFIXES:
            raise ValueError("A report attempted to export a file outside the aggregate allowlist.")
        if not (out / path).resolve().is_relative_to(out.resolve()) or not (out / path).is_file():
            raise ValueError("A report file is missing or lies outside the output directory.")
    manifest["output_sha256"] = {name: _file_digest(out / name) for name in names}
    manifest["share_bundle"] = "pooled_review_bundle.zip"
    manifest["share_bundle_hash_file"] = "pooled_review_bundle.sha256"
    manifest_text = json.dumps(manifest, indent=2, allow_nan=False) + "\n"
    with zipfile.ZipFile(out / "pooled_review_bundle.zip", "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            archive.write(out / name, arcname=name)
        archive.writestr("pooled_manifest.json", manifest_text)
    digest = _file_digest(out / "pooled_review_bundle.zip")
    (out / "pooled_review_bundle.sha256").write_text(
        digest + "  pooled_review_bundle.zip\n", encoding="utf-8")
    # A complete root manifest is published only after all reports and the
    # share archive exist. The archive does not hash itself recursively.
    (out / "pooled_manifest.json").write_text(manifest_text, encoding="utf-8")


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
            _write_json(args.out / "pooled_manifest.json", {"schema_version": 1, "status": "blocked", "stage": "input_audit"})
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
            _write_json(args.out / "pooled_manifest.json", {
                "schema_version": 1, "status": "blocked", "stage": "cohort_expectation",
                "expected_primary_counts": expected, "retained_primary_counts": retained_counts,
                "interpretation": "Counts are a sanity check, not proof of participant identity against an earlier extract.",
            })
            print("Retained fixed-arm counts differ from the expected counts; no estimators were fitted. Read pooled_manifest.json locally.", file=sys.stderr)
            return 1
        reference = _reference_preflight(args, primary)
        exported = ["engagement_data_audit.json", "ENGAGEMENT_DATA_AUDIT.txt"]
        if "sbp" in selected:
            sbp_audit = audit_sbp_endpoints(prepared)
            _write_json(args.out / "sbp_data_audit.json", sbp_audit)
            exported.append("sbp_data_audit.json")
            if sbp_audit["status"] != "ok":
                _write_json(args.out / "pooled_manifest.json", {"schema_version": 1, "status": "blocked", "stage": "sbp_audit"})
                print("SBP endpoint checks stopped this run. Inspect sbp_data_audit.json locally.", file=sys.stderr)
                return 1
        results = {}
        for name in selected:
            print("Fitting the pooled " + name + " comparison on the retained fixed-arm sample.", flush=True)
            results[name] = _run_pooled(prepared, args=args, outcome=name)
            _validate_retained_cohort(results[name], primary)
            print("Completed the pooled " + name + " fits and aggregate calculations.", flush=True)
        identities = [results[name]["cohort_fold_identity"] for name in selected]
        if any(identity != identities[0] for identity in identities[1:]):
            raise ValueError("Outcome cohorts or participant folds differ; no matched bundle was released.")
        cohorts = {name: _cohort_summary(result["estimates"]) for name, result in results.items()}
        if any(cohort != cohorts[selected[0]] for cohort in cohorts.values()):
            raise ValueError("Outcome participant or phase-start populations differ.")
        if _file_digest(args.input) != input_digest:
            raise ValueError("The local input changed during this run; no matched bundle was released.")
        verification = _verify_reference(results, reference)
        _write_json(args.out / "pooled_reference_check.json", verification)
        exported.append("pooled_reference_check.json")
        if verification["status"] == "matched":
            print("Verified all selected original marginal and paired results against the reviewed pooled reference.", flush=True)
        for name, result in results.items():
            exported.extend(name + "/" + file for file in _write_outcome(result, args.out / name, outcome=name, args=args))
        from .render_pooled import write_pooled_outputs
        exported.extend(write_pooled_outputs(results, args.out))
        combined = []
        for name, result in results.items():
            estimates = result["estimates"]
            rows = estimates.loc[estimates["family"].eq("full_utility")
                                 & estimates["direction"].eq("dosage")
                                 & estimates["estimator"].isin(METHOD_LABELS), ESTIMATE_COLUMNS].copy()
            rows.insert(0, "outcome", name)
            combined.append(rows)
        pd.concat(combined, ignore_index=True).to_csv(args.out / "pooled_outcome_comparison.csv", index=False)
        exported.append("pooled_outcome_comparison.csv")
        note = (
            "LowSalt4Life matched pooled complete-utility comparison\n\n"
            "Read pooled_reference_check.json, pooled_manifest.json, each outcome's original aggregate tables/diagnostics, and paper/TABLE_NOTES.txt.\n"
            "Private study runs release an archive only after all original marginal estimates and paired comparisons match the reviewed aggregate reference, along with settings, retained participant counts and phase-start counts. This numerical check is not a source-completeness certification.\n"
            "Prior-engagement curves regroup the same held-out per-start contributions without refitting, changing the utility or modifying the established Q/F feature specification. The original historical and backward-recursive pipelines are unchanged.\n"
            "Review the aggregate tables locally for disclosure before sharing pooled_review_bundle.zip. Error logs, source input, participant-level data and fitted models are never included.\n"
        )
        (args.out / "READ_ME.txt").write_text(note, encoding="utf-8")
        exported.append("READ_ME.txt")
        manifest = {
            "schema_version": 1, "status": "complete", "outcome": args.outcome,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "input_kind": "synthetic_fixture" if args.synthetic_check else "private_local_file",
            "analysis_engine": "pooled_complete_utility",
            "common_participant_cohort_and_folds": True, "common_phase_start_counts": True,
            "shared_q_fits_across_methods": True, "outcomes": cohorts,
            "same_q_f_fits_for_marginals_and_curves": True, "stratum_specific_fitting": False,
            "pooled_reference_verification": verification,
            "analysis_assumptions": _assumptions(),
            "visit_order_preparation": prepared.attrs.get("visit_order_preparation", {}),
            "n_dropped_invalid_prob_rows": int(prepared.attrs.get("n_dropped_invalid_prob_rows", 0)),
            "settings": {key: getattr(args, key) for key in (
                "seed", "outer_folds", "inner_folds", "ridge", "outcome", "engagement_history", "invalid_prob_action",
                "policy_reference_probability", "policy_smoothing_width", "synthetic_check",
                "expect_primary_participants", "expect_primary_starts",
            )},
            "software": {"numpy": np.__version__, "pandas": pd.__version__, "python": sys.version.split()[0]},
            "source_sha256": _source_hashes(),
            "source_hash_convention": "SHA-256 with CRLF normalized to LF.",
            "privacy": "No input filename, path, fingerprint, participant IDs, fold identities, individual contributions, or fitted models are exported.",
        }
        _write_review_bundle(args.out, exported, manifest)
    except ReferenceMismatch as error:
        (args.out / "pooled_review_bundle.zip").unlink(missing_ok=True)
        (args.out / "pooled_review_bundle.sha256").unlink(missing_ok=True)
        _write_json(args.out / "pooled_reference_check.json", error.report)
        _write_json(args.out / "pooled_manifest.json", {
            "schema_version": 1, "status": "blocked", "stage": "pooled_reference",
            "pooled_reference_verification": error.report,
        })
        print("The reviewed pooled reference did not match. Read pooled_reference_check.json locally; no review archive was released.", file=sys.stderr)
        return 1
    except Exception:
        (args.out / "pooled_review_bundle.zip").unlink(missing_ok=True)
        (args.out / "pooled_review_bundle.sha256").unlink(missing_ok=True)
        (args.out / "pooled_error.log").write_text(traceback.format_exc(), encoding="utf-8")
        _write_json(args.out / "pooled_manifest.json", {"schema_version": 1, "status": "failed", "stage": "pooled_comparison"})
        print("Pooled comparison stopped. Read the data audits and inspect pooled_error.log locally; keep the log private.", file=sys.stderr)
        return 1
    print("Wrote the matched pooled results, paper inputs and aggregate review archive.")
    if args.synthetic_check:
        print("Synthetic execution check only; estimates are not scientific results.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
