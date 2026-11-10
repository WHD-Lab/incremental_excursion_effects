"""Local aggregate checks for the recorded-opportunity engagement utility.

A single extract cannot establish whether upstream events or participants were
omitted. This audit reports internal problems and coverage without claiming
that observed follow-up constitutes complete six-month engagement.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


REQUIRED = {
    "pid", "date_created", "days_in_study", "rand_id", "sent_value",
    "prob_sent", "app_open_value", "treatment",
}
PHASES = ("month_0_2", "month_3_4", "month_5_6", "unknown")
LIMITATION = (
    "Completeness is UNVERIFIED from a single extract. The analysis averages "
    "observed app-opening outcomes at recorded eligible decision opportunities, "
    "not daily engagement or every app-opening event. Missing outcomes are not "
    "zeros. Irregular gaps do not establish missing opportunities. Confirm "
    "coverage against an authoritative opportunity log and enrollment/follow-up "
    "roster; this audit does not reconcile either source."
)
ISSUES = {
    "missing_required_columns": "Required engagement audit columns are absent.",
    "empty_input": "The input contains no decision rows.",
    "missing_participant_ids": "Some rows have no participant identifier.",
    "missing_randomization_ids": "Some rows have no rand_id value.",
    "invalid_randomization_ids": "rand_id values must be finite numeric values under the input contract; this field does not establish event identity or visit order.",
    "invalid_assignments": "Treatment-sent values must be observed numeric 0 or 1.",
    "invalid_engagement_values": "Observed engagement values must be numeric 0 or 1.",
    "invalid_study_days": "Study days must be observed, finite, and nonnegative.",
    "invalid_assignment_timestamps": "Some recorded date_created values cannot be parsed as dates.",
    "missing_treatment_labels": "Some rows have no treatment-arm label.",
    "missing_selected_arm": "A requested treatment arm has no records.",
    "conflicting_treatment_labels": "A participant in a requested arm has more than one treatment-arm label.",
    "identical_input_records": "Some input rows are identical across all supplied columns; confirm whether these are repeated records before fitting. The audit does not remove them.",
    "undefined_future_average_raw": "Some recorded starts have no observed subsequent engagement outcome.",
    "undefined_future_average_valid_probability": "Some starts have no observed subsequent engagement after invalid-probability rows are removed.",
    "missing_engagement": "Some engagement outcomes are missing and omitted from the recorded-average denominator.",
    "invalid_probabilities": "Some probabilities are missing, nonnumeric, or outside (0,1); audit the explicit exclusion rule.",
    "duplicate_assignment_timestamps": "Some participants have repeated recorded date_created values. These values may be calendar dates; repetition does not establish duplicate events, simultaneous assignments, or overlapping engagement windows.",
    "reused_randomization_ids": "Some participants reuse rand_id. Uniqueness is not required, and repeated values alone do not establish duplicated records or visit order. The audit preserves source row order within participant.",
    "other_treatment_labels": "Some treatment labels are outside the two analysis arms; verify them locally.",
    "no_untreated_rows": "An observed arm has no untreated rows; verify that the extract includes opportunities without sent notifications.",
    "no_treated_rows": "An observed arm has no treated rows; verify assignment coverage locally.",
    "engagement_only_observed_when_sent": "An arm has untreated rows but engagement is observed only on sent rows; verify how unsent outcomes are recorded.",
}


def _missing(series: pd.Series) -> pd.Series:
    return series.isna() | series.astype(str).str.strip().eq("")


def _quantiles(values: pd.Series) -> dict:
    values = pd.to_numeric(values, errors="coerce")
    values = values.loc[np.isfinite(values)]
    if values.empty:
        return {"n": 0, "min": None, "p25": None, "median": None,
                "p75": None, "max": None}
    q = values.quantile([0, .25, .5, .75, 1]).tolist()
    return dict(zip(("n", "min", "p25", "median", "p75", "max"),
                    (int(len(values)), *(float(v) for v in q))))


def _future_summary(frame: pd.DataFrame) -> dict:
    if frame.empty:
        return {"n_starts": 0, "n_undefined_future_averages": 0,
                "observed_future_count": _quantiles(pd.Series(dtype=float))}
    # The supplied within-participant sequence defines randomized-visit order.
    # Calendar dates and rand_id cannot resolve visits within a day. Filtering
    # may remove rows, but must not change the order of those that remain.
    ordered = frame.sort_values("input_order", kind="mergesort")
    observed = ordered["engagement"].isin([0, 1]).astype(int)
    remaining = observed.groupby(ordered["pid"], sort=False).transform(
        lambda x: x.iloc[::-1].cumsum().iloc[::-1]
    )
    return {"n_starts": int(len(ordered)),
            "n_undefined_future_averages": int(remaining.eq(0).sum()),
            "observed_future_count": _quantiles(remaining)}


def _coverage_summary(frame: pd.DataFrame) -> dict:
    observed = frame["engagement"].isin([0, 1])
    missing = frame["engagement_missing"]
    return {
        "n_rows": int(len(frame)),
        "n_participants": int(frame.loc[~_missing(frame["pid"]), "pid"].nunique()),
        "n_engagement_observed": int(observed.sum()),
        "n_engagement_missing": int(missing.sum()),
        "n_engagement_invalid": int((~observed & ~missing).sum()),
    }


def audit_engagement_frame(raw: pd.DataFrame) -> dict:
    """Return JSON-safe aggregate checks; never return IDs, dates, or records."""
    missing_columns = sorted(REQUIRED.difference(raw.columns))
    result = {
        "schema_version": 2, "status": "ok", "completeness_status": "unverified",
        "limitation": LIMITATION, "blocking_issues": [], "warnings": [],
        "missing_required_columns": missing_columns, "counts": {"n_rows": int(len(raw))},
        "phases": [], "arms": [], "followup": {}, "future_averages": {},
        "probability_filter": {},
        "decision_identity": {
            "unique_event_key_verified": False,
            "rand_id": "Numeric input field; uniqueness is not required and neither event identity nor visit order is inferred from it.",
            "within_participant_row_order": "Source input order defines randomized-visit order for this audit; date_created, days_in_study, and rand_id are not used to reorder suffix outcomes.",
            "date_created": "Calendar date when applicable; recorded date values are not verified within-day assignment times.",
            "within_day_assignment_times_verified": False,
            "repeated_recorded_date_values": "Legacy duplicate_assignment_timestamps and n_duplicate_assignment_timestamp_rows fields count repeated parsed date_created values within participant, not proven simultaneous or duplicated events.",
            "identical_input_records": "Counts all rows belonging to identical full-input-row groups, not a verified number of duplicated events.",
            "record_handling": "The audit never removes or deduplicates input rows.",
        },
        "required_source_checks": [
            "Reconcile eligible opportunities, including unsent notifications, against the authoritative decision log.",
            "Reconcile participants and follow-up endpoints against the enrollment and follow-up roster.",
            "Confirm what missing engagement means. Availability of the previous visit's finalized 30-minute engagement before the next randomized visit is an explicit analysis assumption when using visit order; calendar dates alone do not verify it.",
            "Confirm whether the intended utility is engagement at decision opportunities or a different app-use/daily outcome.",
        ],
    }
    blockers, warnings = result["blocking_issues"], result["warnings"]
    if missing_columns:
        blockers.append("missing_required_columns")
        result["status"] = "blocked"
        return result
    if raw.empty:
        blockers.append("empty_input")
        result["status"] = "blocked"
        return result

    frame = pd.DataFrame(index=raw.index)
    frame["pid"] = raw["pid"]
    frame["rand_id"] = pd.to_numeric(raw["rand_id"], errors="coerce")
    frame["timestamp"] = pd.to_datetime(
        raw["date_created"], errors="coerce", utc=True, format="mixed"
    )
    for target, source in (("days", "days_in_study"), ("action", "sent_value"),
                           ("probability", "prob_sent"), ("engagement", "app_open_value")):
        frame[target] = pd.to_numeric(raw[source], errors="coerce")
    frame["engagement_missing"] = _missing(raw["app_open_value"])
    frame["input_order"] = np.arange(len(raw))
    known_arms = ["App + JITAI", "App + Optimized JITAI"]
    frame["arm"] = raw["treatment"].where(raw["treatment"].isin(known_arms), "other_or_missing")
    valid_day = np.isfinite(frame["days"]) & frame["days"].ge(0)
    valid_probability = frame["probability"].between(0, 1, inclusive="neither")
    missing_pid, missing_rand = _missing(raw["pid"]), _missing(raw["rand_id"])
    invalid_rand = ~missing_rand & ~np.isfinite(frame["rand_id"])
    invalid_engagement = ~_missing(raw["app_open_value"]) & ~frame["engagement"].isin([0, 1])
    duplicate_key = (~missing_pid & ~missing_rand & ~invalid_rand
                     & frame.duplicated(["pid", "rand_id"], keep=False))
    identical_rows = raw.duplicated(keep=False)
    duplicate_time = (~missing_pid & frame["timestamp"].notna()
                      & frame.duplicated(["pid", "timestamp"], keep=False))
    counts = result["counts"]
    checks = [
        ("missing_participant_ids", missing_pid),
        ("missing_randomization_ids", missing_rand),
        ("invalid_randomization_ids", invalid_rand),
        ("invalid_assignments", ~frame["action"].isin([0, 1])),
        ("invalid_engagement_values", invalid_engagement),
        ("invalid_study_days", ~valid_day),
        ("invalid_assignment_timestamps", frame["timestamp"].isna()),
        ("missing_treatment_labels", _missing(raw["treatment"])),
        ("identical_input_records", identical_rows),
    ]
    for name, mask in checks:
        counts["n_" + name] = int(mask.sum())
        if mask.any():
            blockers.append(name)
    counts.update(n_participants=int(raw.loc[~missing_pid, "pid"].nunique()),
                  n_missing_engagement=int(_missing(raw["app_open_value"]).sum()),
                  n_invalid_probabilities=int((~valid_probability).sum()),
                  n_reused_randomization_id_rows=int(duplicate_key.sum()),
                  n_duplicate_assignment_timestamp_rows=int(duplicate_time.sum()))
    retained = frame.loc[valid_probability]
    result["probability_filter"] = {
        "raw": _coverage_summary(frame),
        "retained": _coverage_summary(retained),
        "removed": _coverage_summary(frame.loc[~valid_probability]),
        "n_participants_lost_entirely": int(
            len(set(frame.loc[~missing_pid, "pid"]) - set(retained.loc[~_missing(retained["pid"]), "pid"]))
        ),
        "interpretation": "Removed participant counts include participants who also have retained rows; lost-entirely counts identify those with no retained rows.",
    }
    for code, condition in (
        ("missing_engagement", counts["n_missing_engagement"] > 0),
        ("invalid_probabilities", (~valid_probability).any()),
        ("duplicate_assignment_timestamps", duplicate_time.any()),
        ("reused_randomization_ids", duplicate_key.any()),
        ("other_treatment_labels", frame["arm"].eq("other_or_missing").any()),
    ):
        if condition:
            warnings.append(code)
    frame["phase"] = np.select(
        [valid_day & frame["days"].lt(60), valid_day & frame["days"].between(60, 120, inclusive="left"),
         valid_day & frame["days"].ge(120)], PHASES[:3], default="unknown"
    )
    for arm, group in frame.groupby("arm", sort=True):
        eligible = group.loc[valid_probability.loc[group.index]]
        row = {"treatment": str(arm), "n_rows": int(len(group)),
               "n_participants": int(group.loc[~missing_pid.loc[group.index], "pid"].nunique()),
               "n_valid_probability_rows": len(eligible),
               "n_valid_probability_participants": int(eligible["pid"].nunique())}
        for action in (0, 1):
            selected = group["action"].eq(action)
            row[f"n_action_{action}"] = int(selected.sum())
            row[f"n_action_{action}_engagement_observed"] = int((selected & group["engagement"].isin([0, 1])).sum())
            row[f"n_action_{action}_engagement_missing"] = int((selected & _missing(raw.loc[group.index, "app_open_value"])).sum())
        result["arms"].append(row)
        for code, condition in (
            ("no_untreated_rows", row["n_action_0"] == 0),
            ("no_treated_rows", row["n_action_1"] == 0),
            ("engagement_only_observed_when_sent", row["n_action_0"] > 0 and row["n_action_0_engagement_observed"] == 0 and row["n_action_1_engagement_observed"] > 0),
        ):
            if condition and code not in warnings:
                warnings.append(code)
        for phase in PHASES:
            subset = group.loc[group["phase"].eq(phase)]
            if subset.empty and phase == "unknown":
                continue
            phase_row = {
                "treatment": str(arm), "phase": phase, "n_rows": int(len(subset)),
                "n_participants": int(subset["pid"].nunique()),
                "n_engagement_observed": int(subset["engagement"].isin([0, 1]).sum()),
                "n_engagement_missing": int(_missing(raw.loc[subset.index, "app_open_value"]).sum()),
                "n_action_0": int(subset["action"].eq(0).sum()),
                "n_action_1": int(subset["action"].eq(1).sum()),
            }
            for action in (0, 1):
                selected = subset["action"].eq(action)
                phase_row[f"n_action_{action}_engagement_observed"] = int((selected & subset["engagement"].isin([0, 1])).sum())
                phase_row[f"n_action_{action}_engagement_missing"] = int((selected & subset["engagement_missing"]).sum())
            result["phases"].append(phase_row)
    auditable = frame.loc[~missing_pid & valid_day & frame["timestamp"].notna()
                          & np.isfinite(frame["rand_id"])]
    maxima = auditable.groupby("pid", sort=False)["days"].max()
    result["followup"] = {"max_observed_day_per_participant": _quantiles(maxima),
                          "n_participants_with_recorded_day_ge_120": int(maxima.ge(120).sum()),
                          "interpretation": "Observed duration is descriptive, not proof of complete intended follow-up."}
    for label, subset in (("raw", auditable), ("valid_probability", auditable.loc[valid_probability.loc[auditable.index]])):
        result["future_averages"][label] = _future_summary(subset)
        if result["future_averages"][label]["n_undefined_future_averages"]:
            blockers.append("undefined_future_average_" + label)
    result["status"] = "blocked" if blockers else "ok"
    return result


def load_engagement_audit(path: Path, *, treatments: tuple[str, ...] | None = None,
                          require_future_average: bool = True) -> dict:
    """Keep whole-extract diagnostics and, when requested, a separate analysis gate."""
    raw = pd.read_csv(path, low_memory=False)
    report = audit_engagement_frame(raw)
    if treatments is None:
        return report

    if report["missing_required_columns"]:
        blockers = {"missing_required_columns"}
    else:
        selected = raw.loc[raw["treatment"].isin(treatments)]
        scoped = report if len(selected) == len(raw) else audit_engagement_frame(selected)
        blockers = set(scoped["blocking_issues"])
        if set(treatments).difference(selected["treatment"]):
            blockers.add("missing_selected_arm")
        # Arm selection must not disguise a missing allocation or split a
        # selected participant's trajectory across different arm labels.
        if "missing_treatment_labels" in report["blocking_issues"]:
            blockers.add("missing_treatment_labels")
        represented = raw.loc[raw["pid"].isin(selected["pid"])]
        if represented.groupby("pid")["treatment"].nunique(dropna=False).gt(1).any():
            blockers.add("conflicting_treatment_labels")
        if not require_future_average:
            blockers.difference_update({"undefined_future_average_raw",
                                        "undefined_future_average_valid_probability"})
    report["analysis_scope"] = {
        "treatments": list(treatments), "requires_future_average": require_future_average,
        "blocking_issues": sorted(blockers), "status": "blocked" if blockers else "ok",
    }
    return report


def write_engagement_audit(report: dict, out: Path) -> None:
    """Write aggregate checks only; no raw path, ID, timestamp, or input hash."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "engagement_data_audit.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    lines = ["LowSalt4Life engagement data audit", "", report["limitation"], "",
             "Internal checks: " + report["status"],
             "External completeness: " + report["completeness_status"], ""]
    if "analysis_scope" in report:
        scope = report["analysis_scope"]
        lines.extend(["Selected analysis (" + ", ".join(scope["treatments"]) + "): " + scope["status"]])
        lines.extend("- " + ISSUES.get(code, code) for code in scope["blocking_issues"])
        lines.extend(["", "Whole-extract diagnostics follow.", ""])
    for category in ("blocking_issues", "warnings"):
        lines.append(category.replace("_", " ").capitalize() + ":")
        lines.extend("- " + ISSUES.get(code, code) for code in report[category])
        if not report[category]:
            lines.append("- None detected.")
        lines.append("")
    lines.extend(["Aggregate results and source checks:", json.dumps(report, indent=2, allow_nan=False)])
    (out / "ENGAGEMENT_DATA_AUDIT.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
