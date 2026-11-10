"""Local pooled, complete-utility policy updates at three activation thresholds.

Each alternative begins at the first eligible visit on or after day 0, 60 or
120 and continues through recorded follow-up. The alternatives are not joined
into one changing policy. Only explicit aggregate reports enter the review ZIP.
The personalized arm is exploratory around the realized logged reference:
pooled adaptation invalidates an independent-participant policy certificate.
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
import zipfile

import numpy as np
import pandas as pd

from . import analysis
from .compare_efficiency import prepare_data
from .engagement_audit import load_engagement_audit, write_engagement_audit
from .policy_optimization import optimize_policy


REPOSITORY = Path(__file__).resolve().parents[1]
SYNTHETIC_FIXTURE = REPOSITORY / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv"
ARM_NAMES = {"fixed": analysis.PRIMARY_TREATMENT, "adaptive": analysis.EXPLORATORY_TREATMENT}
OUTCOME_CODES = {"engagement": "longrun_app_open", "sbp": "sbp_improvement_10mmhg"}
PHASE_LABELS = {0.0: "0--2", 60.0: "2--4", 120.0: "4--6"}
METHOD = "plain"
SOURCE_NAMES = (
    "analysis.py", "compare_efficiency.py", "efficiency_comparison.py",
    "engagement_audit.py", "policy_activation.py", "policy_optimization.py",
    "analyze_activation_policy.py",
)


def estimate_activation_inputs(*args, **kwargs):
    """Import the file-access-free estimation seam only when fitting is needed."""
    from .policy_activation import estimate_activation_inputs as estimate
    return estimate(*args, **kwargs)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="New or empty private output directory.")
    parser.add_argument("--arm", choices=["fixed", "adaptive", "both"], default="both")
    parser.add_argument("--outcome", choices=["engagement", "sbp", "both"], default="both")
    parser.add_argument("--activation-days", nargs="+", type=float, default=[0.0, 60.0, 120.0])
    parser.add_argument("--kl-budgets", nargs="+", type=float, default=[0.005, 0.01, 0.02])
    parser.add_argument("--primary-kl-budget", type=float, default=0.01)
    parser.add_argument("--alpha", type=float, default=0.05, help="Family error level across activation/outcome comparisons.")
    parser.add_argument("--probability-min", type=float, default=1e-9)
    parser.add_argument("--probability-max", type=float, default=1.0 - 1e-9)
    parser.add_argument("--policy-reference-probability", type=float, default=0.8)
    parser.add_argument("--policy-smoothing-width", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=20260702)
    parser.add_argument("--outer-folds", type=int, default=5)
    parser.add_argument("--ridge", type=float, default=1e-6)
    parser.add_argument("--engagement-history", choices=["ordered"], default="ordered")
    parser.add_argument("--invalid-prob-action", choices=["error", "drop"], default="error")
    parser.add_argument("--expect-primary-participants", type=int)
    parser.add_argument("--expect-primary-starts", type=int)
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--synthetic-check", action="store_true", help="Public artificial fixture only; suppress all recommendations.")
    return parser.parse_args(argv)


def selected_names(value: str, names: dict) -> tuple[str, ...]:
    return tuple(names) if value == "both" else (value,)


def comparison_alpha(args: argparse.Namespace) -> float:
    """Bonferroni across activation/outcome choices; feature/budget selection is simultaneous."""
    return args.alpha / (len(args.activation_days) * len(selected_names(args.outcome, OUTCOME_CODES)))


def validate_paths_and_settings(args: argparse.Namespace) -> None:
    source, output = args.input.resolve(), args.out.resolve()
    if args.synthetic_check:
        if source != SYNTHETIC_FIXTURE.resolve():
            raise ValueError("--synthetic-check requires the repository's artificial fixture.")
    elif source.is_relative_to(REPOSITORY) or output.is_relative_to(REPOSITORY):
        raise ValueError("Keep private input and output outside the repository.")
    if not source.is_file():
        raise ValueError("The selected input file does not exist.")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("Choose a new or empty output directory; existing results are preserved.")
    days, budgets = np.asarray(args.activation_days), np.asarray(args.kl_budgets)
    if (not np.isfinite(days).all() or np.any(days < 0) or len(set(days)) != len(days)
            or not np.all(np.diff(days) > 0)):
        raise ValueError("Activation days must be distinct, increasing, finite and nonnegative.")
    if (not np.isfinite(budgets).all() or np.any(budgets < 0)
            or len(set(budgets)) != len(budgets)):
        raise ValueError("KL budgets must be distinct, finite and nonnegative.")
    if not np.isfinite(args.primary_kl_budget) or args.primary_kl_budget not in args.kl_budgets:
        raise ValueError("The primary KL budget must be one of the prespecified budgets.")
    if not np.isfinite(args.alpha) or not 0 < args.alpha < 1:
        raise ValueError("Use a finite family alpha strictly between zero and one.")
    if (not np.isfinite([args.probability_min, args.probability_max]).all()
            or not 0 < args.probability_min < args.probability_max < 1):
        raise ValueError("Probability bounds must satisfy 0 < minimum < maximum < 1.")
    if (not np.isfinite(args.policy_reference_probability)
            or not args.probability_min <= args.policy_reference_probability <= args.probability_max
            or not np.isfinite(args.policy_smoothing_width) or args.policy_smoothing_width <= 0):
        raise ValueError("Use a reference probability within the bounds and a positive finite smoothing width.")
    if args.arm in ("fixed", "both") and args.policy_reference_probability != 0.8:
        raise ValueError("The fixed App + JITAI reference probability is 0.8.")
    if args.outer_folds < 2 or not np.isfinite(args.ridge) or args.ridge < 0:
        raise ValueError("Use at least two outer folds and a finite nonnegative ridge penalty.")
    for value in (args.expect_primary_participants, args.expect_primary_starts):
        if value is not None and value <= 0:
            raise ValueError("Expected cohort counts must be positive.")


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _phase(day: float) -> str:
    return PHASE_LABELS.get(float(day), f"Day {day:g}")


def _candidate(result: dict, key: str, d: int) -> dict:
    candidate = result.get(key, {})
    if candidate.get("status") != "available":
        return {"status": "not_available", "reason": candidate.get("reason", "not_available"),
                "eta": [0.0] * d,
                "linearized_improvement": None, "linearized_se": None,
                "lcb_linear": None, "local_kl": None,
                "probability_min": None, "probability_max": None}
    return candidate


def observed_shift_summary(rows: pd.DataFrame, eta: np.ndarray,
                           directions: tuple[str, ...], n: int) -> dict:
    """Aggregate diagnostics at logged histories, using KL(q||p) as in the paper."""
    if rows.empty:
        return {"n_post_activation_decisions": 0, "empirical_reference_path_kl": 0.0,
                "mean_probability_change": None, "rms_probability_change": None,
                "max_absolute_probability_change": None}
    p = rows["prob_sent"].to_numpy(float)
    design = rows[[f"g_{direction}" for direction in directions]].to_numpy(float)
    log_odds = np.log(p / (1 - p)) + design @ eta
    q = np.exp(-np.logaddexp(0.0, -log_odds))
    delta = q - p
    kl = q * np.log(q / p) + (1 - q) * np.log((1 - q) / (1 - p))
    return {
        "n_post_activation_decisions": len(rows),
        "empirical_reference_path_kl": float(np.maximum(kl, 0).sum() / n),
        "mean_probability_change": float(delta.mean()),
        "rms_probability_change": float(np.sqrt(np.mean(delta**2))),
        "max_absolute_probability_change": float(np.max(np.abs(delta))),
    }


def state_probabilities(eta: np.ndarray, directions: tuple[str, ...], *,
                        probability_range: tuple[float, float], reference: float,
                        width: float, adaptive: bool) -> pd.DataFrame:
    """Six policy patterns at fixed or aggregate baseline-probability profiles."""
    low, high = probability_range
    profiles = {low, high}
    if adaptive:
        profiles.update(p for p in (reference - width, reference, reference + width) if low <= p <= high)
    else:
        profiles = {reference}
    records = []
    for p in sorted(profiles):
        for context, c in (("grocery", 1.0), ("restaurant", -1.0)):
            for engagement, e in (("not_opened", -1.0), ("unavailable", 0.0), ("opened", 1.0)):
                values = {"dosage": 1.0, "context_reallocation": c, "prior_engagement": e,
                          "current_policy": float(np.clip((p - reference) / width, -1, 1))}
                shift = float(np.asarray([values[name] for name in directions]) @ eta)
                q = float(np.exp(-np.logaddexp(0.0, -(np.log(p / (1 - p)) + shift))))
                records.append({"context": context, "prior_engagement": engagement,
                                "baseline_probability": p, "amplification_feature": values["current_policy"],
                                "updated_probability": q, "probability_change": q - p})
    return pd.DataFrame(records)


def _metadata_projection(metadata: dict) -> dict:
    """Never serialize an estimation result or its private audit seams."""
    allowed = (
        "n_participants", "n_active", "n_no_start", "n_post_activation_decisions",
        "activation_day", "treatment", "outcome", "direction_order", "inference_available",
        "independent_participant_inference_valid", "n_decisions", "n_eligible_decisions", "outer_folds_used",
    )
    return {key: metadata[key].item() if isinstance(metadata[key], np.generic) else metadata[key]
            for key in allowed if key in metadata}


def run_activation_analysis(prepared: pd.DataFrame, args: argparse.Namespace) -> dict:
    """Fit locally, reduce private seams immediately, return only allowlisted aggregates."""
    rows_by_name = {key: [] for key in (
        "gradients", "covariances", "metric", "updates", "coefficients", "probabilities", "shifts",
    )}
    analyses = []
    identity_by_arm = {}
    alpha = comparison_alpha(args)
    for arm in selected_names(args.arm, ARM_NAMES):
        for outcome in selected_names(args.outcome, OUTCOME_CODES):
            fitted = estimate_activation_inputs(
                prepared, arm=ARM_NAMES[arm], outcome=OUTCOME_CODES[outcome],
                activation_days=tuple(args.activation_days), seed=args.seed,
                outer_folds=args.outer_folds, ridge=args.ridge,
                allow_small_sample=args.synthetic_check,
                policy_reference_probability=args.policy_reference_probability,
                policy_smoothing_width=args.policy_smoothing_width,
            )
            directions = tuple(fitted["direction_order"])
            identity = (tuple(fitted["participant_ids"]), tuple(fitted["fold_ids"]))
            if arm in identity_by_arm and identity_by_arm[arm] != identity:
                raise ValueError("Outcome participant populations or folds differ; no matched archive was released.")
            identity_by_arm[arm] = identity
            analyses.append({"arm": arm, "outcome": outcome,
                             "metadata": _metadata_projection(fitted["metadata"])})
            for day in args.activation_days:
                result = fitted["by_activation"][float(day)]
                meta = result["metadata"]
                n, n_active = int(meta["n_participants"]), int(meta["n_active"])
                tag = {"arm": arm, "outcome": outcome, "activation_day": float(day), "phase": _phase(day)}
                metric = np.asarray(result["metric"], dtype=float)
                for j, direction in enumerate(directions):
                    for k, other in enumerate(directions):
                        rows_by_name["metric"].append({**tag, "direction_row": direction,
                                                      "direction_column": other, "value": float(metric[j, k])})
                for method in ("plain", "direct"):
                    gamma = np.asarray(result["gradients"][method], dtype=float)
                    covariance = np.asarray(result["covariances"][method], dtype=float)
                    for j, direction in enumerate(directions):
                        rows_by_name["gradients"].append({
                            **tag, "estimator": method, "direction": direction,
                            "estimate": float(gamma[j]), "se": float(np.sqrt(max(0.0, covariance[j, j]))),
                            "n_participants": n, "n_active": n_active, "n_no_start": n - n_active,
                            "inference_scope": "exploratory_nominal" if arm == "adaptive" else
                            ("synthetic_only" if args.synthetic_check else "independent_participant_asymptotic"),
                        })
                        for k, other in enumerate(directions):
                            rows_by_name["covariances"].append({
                                **tag, "estimator": method, "direction_row": direction,
                                "direction_column": other, "covariance": float(covariance[j, k]),
                            })
                operational = result["operational_rows"]
                probability_range = ((float(operational["prob_sent"].min()), float(operational["prob_sent"].max()))
                                     if not operational.empty else
                                     (args.policy_reference_probability, args.policy_reference_probability))
                if probability_range[0] < args.probability_min or probability_range[1] > args.probability_max:
                    raise ValueError("Logged baseline probabilities lie outside the chosen operational bounds; no rows were removed.")
                for budget in args.kl_budgets:
                    options = dict(
                        kl_budget=float(budget), alpha=alpha,
                        probability_bounds=(args.probability_min, args.probability_max),
                        baseline_probability=args.policy_reference_probability,
                        allow_recommendation=(arm == "fixed" and bool(meta["inference_available"])
                                              and not args.synthetic_check),
                        feature_order=directions,
                    )
                    if arm == "adaptive":
                        options.update(amplification_probability_range=probability_range,
                                       reference_probability=args.policy_reference_probability,
                                       smoothing_width=args.policy_smoothing_width)
                    optimized = optimize_policy(result["gradients"][METHOD],
                                                result["covariances"][METHOD], metric, **options)
                    certified = bool(optimized["recommended"]) and arm == "fixed" and not args.synthetic_check
                    valid_retain = optimized["status"] in {
                        "no_positive_lower_bound", "zero_kl_budget", "probability_bounds_preclude_update",
                    }
                    decision = ("exploratory_only" if arm == "adaptive" else
                                "synthetic_only" if args.synthetic_check else
                                "update" if certified else "retain" if valid_retain else "unavailable")
                    for key, candidate_name in (("plug_in_candidate", "plug_in"),
                                                ("pessimistic_candidate", "pessimistic")):
                        candidate = _candidate(optimized, key, len(directions))
                        eta = np.asarray(candidate["eta"], dtype=float)
                        record = {**tag, "kl_budget": float(budget), "primary_budget": budget == args.primary_kl_budget,
                                  "candidate": candidate_name, "candidate_status": candidate["status"],
                                  "candidate_reason": candidate.get("reason", "available"),
                                  "analysis_decision": decision,
                                  "decision": decision if candidate_name == "pessimistic" else "candidate_only",
                                  "recommended": certified and candidate_name == "pessimistic",
                                  "optimizer_status": str(optimized["status"]),
                                  "optimizer_evaluation_status": str(optimized.get("candidate_evaluation_status", optimized["status"])),
                                  "candidate_available": candidate["status"] == "available",
                                  "n_participants": n, "n_active": n_active, "n_no_start": n - n_active,
                                  "comparison_alpha": alpha, "baseline_probability_min": probability_range[0],
                                  "baseline_probability_max": probability_range[1],
                                  "inference_scope": "exploratory_nominal" if arm == "adaptive" else
                                  ("synthetic_only" if args.synthetic_check else "independent_participant_asymptotic")}
                        for name in ("linearized_improvement", "linearized_se", "lcb_linear", "local_kl",
                                     "probability_min", "probability_max"):
                            record[name] = candidate.get(name)
                        rows_by_name["updates"].append(record)
                        for direction, value in zip(directions, eta):
                            rows_by_name["coefficients"].append({**tag, "kl_budget": float(budget),
                                                                 "candidate": candidate_name,
                                                                 "direction": direction, "coefficient": float(value)})
                        for row in state_probabilities(eta, directions, probability_range=probability_range,
                                                       reference=args.policy_reference_probability,
                                                       width=args.policy_smoothing_width, adaptive=arm == "adaptive").to_dict("records"):
                            rows_by_name["probabilities"].append({**tag, "kl_budget": float(budget), "candidate": candidate_name, **row})
                        rows_by_name["shifts"].append({**tag, "kl_budget": float(budget), "candidate": candidate_name,
                                                      **observed_shift_summary(operational, eta, directions, n)})
            del fitted
    retained = {
        arm: {"n_participants": int(prepared.loc[prepared["treatment"].eq(name), "pid"].nunique()),
              "n_eligible_decisions": int(prepared["treatment"].eq(name).sum())}
        for arm, name in ARM_NAMES.items() if "treatment" in prepared and arm in selected_names(args.arm, ARM_NAMES)
    }
    return {**{key: pd.DataFrame(rows) for key, rows in rows_by_name.items()}, "analyses": analyses,
            "preparation": {"n_dropped_invalid_prob_rows": int(prepared.attrs.get("n_dropped_invalid_prob_rows", 0)),
                            "retained_cohort_counts": retained}}


def compact_phase_table(updates: pd.DataFrame, *, arm: str, outcome: str) -> pd.DataFrame:
    selected = updates.loc[updates["arm"].eq(arm) & updates["outcome"].eq(outcome)
                           & updates["primary_budget"] & updates["candidate"].eq("pessimistic")]
    columns = ["phase", "n_active", "decision", "linearized_improvement", "lcb_linear"]
    return selected.loc[:, columns].sort_index().reset_index(drop=True)


def _number(value) -> str:
    return "---" if pd.isna(value) else f"{float(value):.3g}"


def render_compact_tex(table: pd.DataFrame, *, adaptive: bool) -> str:
    gain = "Nominal gain" if adaptive else "Local gain"
    bound = "Nominal LCB" if adaptive else "LCB"
    lines = [r"\begin{tabular}{lrlrr}", r"\toprule",
             f"Activation months & Active & Decision & {gain} & {bound} " + r"\\", r"\midrule"]
    labels = {"update": "Update", "retain": "Retain", "synthetic_only": "Synthetic only",
              "exploratory_only": "Exploratory", "unavailable": "Unavailable"}
    for row in table.itertuples():
        lines.append(f"{row.phase} & {row.n_active:d} & {labels[row.decision]} & "
                     f"{_number(row.linearized_improvement)} & {_number(row.lcb_linear)} " + r"\\")
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    return "\n".join(lines) + "\n"


def write_outputs(result: dict, out: Path, args: argparse.Namespace, *, audit_files: list[str]) -> None:
    files = list(audit_files)
    for name in ("gradients", "covariances", "metric", "updates", "coefficients", "probabilities", "shifts"):
        filename = f"policy_{name}.csv"
        result[name].to_csv(out / filename, index=False)
        files.append(filename)
    (out / "paper").mkdir()
    for arm in selected_names(args.arm, ARM_NAMES):
        for outcome in selected_names(args.outcome, OUTCOME_CODES):
            table = compact_phase_table(result["updates"], arm=arm, outcome=outcome)
            stem = f"paper/policy_{arm}_{outcome}"
            table.to_csv(out / f"{stem}.csv", index=False)
            (out / f"{stem}.tex").write_text(render_compact_tex(table, adaptive=arm == "adaptive"), encoding="utf-8")
            files.extend([f"{stem}.csv", f"{stem}.tex"])
    note = (
        "LowSalt4Life local activation-policy analysis\n\n"
        "Separate alternatives activate at the first eligible visit on/after days 0, 60 or 120, "
        "then continue through observed follow-up. Labels 0--2, 2--4 and 4--6 identify activation "
        "thresholds; they do not impose an upper activation window. These alternatives are not "
        "stitched into one changing policy. All represented arm participants enter each mean, "
        "with zero score/metric contributions when no activation occurs. This is distinct from "
        "the paper's phase-average over every eligible start.\n\n"
        "Primary gradient: participant-cross-fitted pooled complete-utility augmentation, no C/F. "
        "Q fits share parameters across all start/future pairs and are evaluated at operational "
        "activation starts. Engagement uses observed future-average opening, not daily/all app use. "
        "SBP utility is fixed (baseline_sbp-last_sbp)/10. No endpoint residualizer or removed prefix. "
        "Chronological source row order and finalized preceding engagement/observed status before "
        "the next visit are assumptions accepted for this paper, not verified by calendar dates.\n\n"
        "Fixed arm uses dosage, context and prior engagement jointly. Adaptive arm adds clipped "
        "logged-policy amplification. Adaptive results are EXPLORATORY around the realized logged "
        "reference: shared learning couples participants and can affect both the policy target "
        "and covariance. No adaptive policy-improvement certificate or formal update/retain "
        "recommendation is issued. Nominal gains/LCBs in adaptive outputs are descriptive only.\n\n"
        "The covariance is that of the estimated joint gradient, already divided by n once. "
        "Within each policy, one ellipsoid covers all feature combinations and budget choices. "
        "Family alpha is Bonferroni-adjusted over the prespecified activation and outcome choices; "
        "adaptive analyses do not add certified claims. Both outcomes are analyzed separately. "
        "Primary budget is fixed before examining results; the remaining budgets are sensitivity checks.\n\n"
        "A positive lower bound concerns first-order local gain, not finite policy value. "
        "Optimization is on an estimated path-KL ball followed by conservative uniform probability "
        "shrink, so it need not solve the joint probability-constrained optimum. Bounds hold for "
        "all six context/prior patterns and, for adaptive candidates, the reported logged-p range. "
        "No probabilities are clipped. Exact reference KL uses KL(q||p) on observed histories; "
        "it is not a forecast or a certificate of interventional population path KL.\n\n"
        "The review ZIP contains only explicit aggregate files, including policy-rule coefficients. Keep input data, nuisance models, individual "
        "contributions, identities and any policy_error.log private. Review small aggregate cells "
        "locally before sharing. No policy is deployed.\n"
    )
    if args.synthetic_check:
        note += "\nSYNTHETIC EXECUTION CHECK ONLY: no scientific recommendations or study findings.\n"
    (out / "READ_ME.txt").write_text(note, encoding="utf-8")
    files.append("READ_ME.txt")
    settings = {name: getattr(args, name) for name in (
        "arm", "outcome", "activation_days", "kl_budgets", "primary_kl_budget", "alpha",
        "probability_min", "probability_max", "policy_reference_probability", "policy_smoothing_width",
        "seed", "outer_folds", "ridge", "engagement_history", "invalid_prob_action", "synthetic_check",
    )}
    manifest = {
        "schema_version": 1, "status": "complete", "created_utc": datetime.now(timezone.utc).isoformat(),
        "input_kind": "synthetic_fixture" if args.synthetic_check else "private_local_file",
        "analysis_engine": "pooled_complete_utility_operational_activation",
        "settings": settings, "comparison_alpha": comparison_alpha(args), "analyses": result["analyses"],
        "preparation": result["preparation"],
        "adaptive_formal_recommendations_available": False,
        "source_hash_mode": "lf_text",
        "source_sha256": source_hashes(SOURCE_NAMES),
        "output_hash_mode": "raw_bytes",
        "output_sha256": {name: _digest(out / name) for name in files},
        "share_bundle": "activation_policy_review_bundle.zip",
        "privacy": "Aggregate allowlist including policy-rule coefficients only; no input paths/fingerprints, identifiers, records, fitted nuisance models, individual contributions or logs.",
    }
    encoded = json.dumps(manifest, indent=2, allow_nan=False) + "\n"
    with zipfile.ZipFile(out / manifest["share_bundle"], "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(set(files)):
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts or not (out / relative).resolve().is_relative_to(out.resolve()):
                raise ValueError("An aggregate export attempted to leave its output directory.")
            archive.write(out / relative, arcname=name)
        archive.writestr("activation_manifest.json", encoded)
    (out / "activation_manifest.json").write_text(encoded, encoding="utf-8")
    (out / "activation_policy_review_bundle.sha256").write_text(
        _digest(out / manifest["share_bundle"]) + "  " + manifest["share_bundle"] + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        validate_paths_and_settings(args)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    except OSError:
        print("Could not access the selected local input or output location.", file=sys.stderr)
        return 2
    try:
        args.out.mkdir(parents=True, exist_ok=True)
        input_digest = _digest(args.input)  # Local consistency only; never exported.
        treatments = tuple(ARM_NAMES[arm] for arm in selected_names(args.arm, ARM_NAMES))
        audit = load_engagement_audit(args.input, treatments=treatments,
                                      require_future_average=args.outcome != "sbp")
        write_engagement_audit(audit, args.out)
        if audit["analysis_scope"]["blocking_issues"]:
            _write_json(args.out / "activation_manifest.json", {"schema_version": 1, "status": "blocked", "stage": "input_audit"})
            print("Data checks stopped this run. Inspect ENGAGEMENT_DATA_AUDIT.txt locally.", file=sys.stderr)
            return 1
        if args.audit_only:
            print("Wrote the local aggregate input audit; no models were fitted.")
            return 0
        prepared = prepare_data(args.input, args.policy_reference_probability,
                                args.policy_smoothing_width, args.invalid_prob_action, "ordered",
                                treatments=treatments)
        # Explicit fixed-arm count expectations still refer to the input
        # extract when the requested analysis fits only the personalized arm.
        fixed = next((row for row in audit["arms"] if row["treatment"] == analysis.PRIMARY_TREATMENT), {})
        checks = ((args.expect_primary_participants, fixed.get("n_valid_probability_participants", 0)),
                  (args.expect_primary_starts, fixed.get("n_valid_probability_rows", 0)))
        if any(expected is not None and expected != actual for expected, actual in checks):
            _write_json(args.out / "activation_manifest.json", {"schema_version": 1, "status": "blocked", "stage": "cohort_expectation"})
            print("Retained fixed-arm counts differ from expectations; no estimators were fitted.", file=sys.stderr)
            return 1
        result = run_activation_analysis(prepared, args)
        if _digest(args.input) != input_digest:
            raise ValueError("Input changed during analysis; no review archive was released.")
        write_outputs(result, args.out, args=args,
                      audit_files=["engagement_data_audit.json", "ENGAGEMENT_DATA_AUDIT.txt"])
    except Exception:
        if args.out.is_dir():
            (args.out / "policy_error.log").write_text(traceback.format_exc(), encoding="utf-8")
        print("Activation analysis stopped. Inspect policy_error.log locally; it is excluded from the review archive.", file=sys.stderr)
        return 1
    print("Wrote aggregate activation-policy reports and activation_policy_review_bundle.zip.")
    if args.synthetic_check:
        print("Synthetic execution check only; no scientific policy recommendations.")
    elif args.arm in ("adaptive", "both"):
        print("Personalized-arm outputs are exploratory; no formal improvement recommendation is issued for that arm.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
