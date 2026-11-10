"""Render compact manuscript tables from the reviewed aggregate policy run.

This adapter reads only the explicit aggregate review allowlist. It does not
read participant data, fit regressions, optimize a new policy, or edit LaTeX
manuscripts. Original run artifacts and their manifests remain unchanged.

Run from the repository root, for example::

    python -m application_lowsalt4life.render_activation_policy \
      --input results/application/activation_policy \
      --out /path/to/new/activation_paper_summary

Pass --analysis-source-root to verify a historical run against its original
checkout. The renderer reads the recorded source files there solely for hash
verification. The default uses the running checkout.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .policy_optimization import chi_square_quantile
from .provenance import SHARED_SOURCE_FILES, source_digest, source_path


DAYS = (0.0, 60.0, 120.0)
PHASES = {0.0: "0--2", 60.0: "2--4", 120.0: "4--6"}
BUDGETS = (0.005, 0.01, 0.02)
PRIMARY_BUDGET = 0.01
SOURCE_FILES = {
    "analysis.py", "compare_efficiency.py", "efficiency_comparison.py",
    "engagement_audit.py", "policy_activation.py", "policy_optimization.py",
    "analyze_activation_policy.py",
}
DIRECTIONS = {
    "fixed": ("dosage", "context_reallocation", "prior_engagement"),
    "adaptive": ("dosage", "context_reallocation", "prior_engagement", "current_policy"),
}
BASE_KEY = ("arm", "outcome", "activation_day")
UPDATE_KEY = (*BASE_KEY, "kl_budget", "candidate")
SCHEMAS = {
    "gradients": ("arm outcome activation_day phase estimator direction estimate se n_participants n_active n_no_start inference_scope", (*BASE_KEY, "estimator", "direction")),
    "covariances": ("arm outcome activation_day phase estimator direction_row direction_column covariance", (*BASE_KEY, "estimator", "direction_row", "direction_column")),
    "metric": ("arm outcome activation_day phase direction_row direction_column value", (*BASE_KEY, "direction_row", "direction_column")),
    "updates": ("arm outcome activation_day phase kl_budget primary_budget candidate candidate_status candidate_reason analysis_decision decision recommended optimizer_status optimizer_evaluation_status candidate_available n_participants n_active n_no_start comparison_alpha baseline_probability_min baseline_probability_max inference_scope linearized_improvement linearized_se lcb_linear local_kl probability_min probability_max", UPDATE_KEY),
    "coefficients": ("arm outcome activation_day phase kl_budget candidate direction coefficient", (*UPDATE_KEY, "direction")),
    "probabilities": ("arm outcome activation_day phase kl_budget candidate context prior_engagement baseline_probability amplification_feature updated_probability probability_change", (*UPDATE_KEY, "context", "prior_engagement", "baseline_probability")),
    "shifts": ("arm outcome activation_day phase kl_budget candidate n_post_activation_decisions empirical_reference_path_kl mean_probability_change rms_probability_change max_absolute_probability_change", UPDATE_KEY),
}
ALLOWLIST = {"READ_ME.txt", "ENGAGEMENT_DATA_AUDIT.txt", "engagement_data_audit.json"}
ALLOWLIST.update(f"policy_{name}.csv" for name in SCHEMAS)
ALLOWLIST.update(f"paper/policy_{arm}_{outcome}.{suffix}"
                 for arm, outcome, suffix in itertools.product(DIRECTIONS, ("engagement", "sbp"), ("csv", "tex")))


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _one(frame: pd.DataFrame, **values) -> pd.Series:
    selected = frame
    for name, value in values.items():
        selected = selected.loc[selected[name].eq(value)]
    if len(selected) != 1:
        raise ValueError("An aggregate paper cell is absent or duplicated.")
    return selected.iloc[0]


def _matrix(frame: pd.DataFrame, names: tuple[str, ...], value: str) -> np.ndarray:
    if len(frame) != len(names) ** 2:
        raise ValueError("A joint aggregate matrix has the wrong dimension.")
    result = frame.pivot(index="direction_row", columns="direction_column", values=value).loc[list(names), list(names)].to_numpy(float)
    if (not np.isfinite(result).all()
            or not np.allclose(result, result.T, rtol=1e-10, atol=1e-14)
            or np.linalg.eigvalsh(result).min() < -1e-10 * max(np.abs(result).max(), 1e-14)):
        raise ValueError("A joint aggregate matrix is not finite, symmetric and positive semidefinite.")
    return result


def _matches_digest(path: Path, expected: str, mode: str) -> bool:
    raw = path.read_bytes()
    if mode == "lf_text":
        return source_digest(raw) == expected
    if hashlib.sha256(raw).hexdigest() == expected:
        return True
    if mode != "legacy_raw":
        return False
    # A legacy manifest fingerprints the original bytes. Its allowlisted text
    # files can have undergone a uniform LF/CRLF conversion during checkout.
    # Reconstruct the other byte representation, preserving every other byte.
    if b"\r\n" not in raw:
        alternate = raw.replace(b"\n", b"\r\n")
    elif b"\n" not in raw.replace(b"\r\n", b""):
        alternate = raw.replace(b"\r\n", b"\n")
    else:
        return False
    return hashlib.sha256(alternate).hexdigest() == expected


def load_review(directory: Path, *, analysis_source_root: Path | None = None) -> tuple[dict, dict[str, pd.DataFrame]]:
    """Validate the aggregate run contract, hashes, dimensions and join keys."""
    manifest = json.loads((directory / "activation_manifest.json").read_text(encoding="utf-8"))
    settings = manifest.get("settings", {})
    expected_settings = {
        "arm": "both", "outcome": "both", "activation_days": list(DAYS),
        "kl_budgets": list(BUDGETS), "primary_kl_budget": PRIMARY_BUDGET,
        "alpha": 0.05, "synthetic_check": False, "engagement_history": "ordered",
        "policy_reference_probability": 0.8, "policy_smoothing_width": 0.05,
    }
    if (manifest.get("schema_version") != 1 or manifest.get("status") != "complete"
            or manifest.get("analysis_engine") != "pooled_complete_utility_operational_activation"
            or manifest.get("adaptive_formal_recommendations_available") is not False
            or any(settings.get(name) != value for name, value in expected_settings.items())
            or not np.isclose(manifest.get("comparison_alpha", np.nan), 0.05 / 6, rtol=0, atol=1e-16)):
        raise ValueError("The reviewed activation analysis contract does not match this renderer.")
    if set(manifest.get("output_sha256", {})) != ALLOWLIST:
        raise ValueError("The review manifest differs from the explicit aggregate allowlist.")
    source_names = set(manifest.get("source_sha256", {}))
    # Frozen pre-core bundles retain their original source contract. New runs
    # must record the entire shared numerical implementation as well.
    current_sources = SOURCE_FILES | SHARED_SOURCE_FILES | {"provenance.py"}
    source_mode = manifest.get("source_hash_mode", "legacy_raw")
    output_mode = manifest.get("output_hash_mode", "legacy_raw")
    if source_mode not in ("lf_text", "legacy_raw"):
        raise ValueError("Unrecognized source hash mode for the activation analysis.")
    if output_mode not in ("raw_bytes", "legacy_raw"):
        raise ValueError("Unrecognized aggregate hash mode for the activation analysis.")
    if source_names != current_sources and not (source_mode == "legacy_raw" and source_names == SOURCE_FILES):
        raise ValueError("The review manifest has unexpected analysis-source provenance.")
    for name, digest in manifest["source_sha256"].items():
        path = source_path(name, repository_root=analysis_source_root)
        if not _matches_digest(path, digest, source_mode):
            raise ValueError(f"Use the reviewed analysis-source version before rendering: {name}")
    for name, digest in manifest["output_sha256"].items():
        if not _matches_digest(directory / name, digest, output_mode):
            raise ValueError(f"Reviewed aggregate hash mismatch: {name}")
    frames = {}
    for name, (columns, key) in SCHEMAS.items():
        frame = pd.read_csv(directory / f"policy_{name}.csv", float_precision="round_trip")
        if list(frame.columns) != columns.split() or frame.duplicated(list(key)).any():
            raise ValueError(f"Unexpected aggregate columns or duplicate keys: {name}")
        if (set(frame["arm"]) != set(DIRECTIONS) or set(frame["outcome"]) != {"engagement", "sbp"}
                or set(frame["activation_day"]) != set(DAYS)
                or not frame["phase"].equals(frame["activation_day"].map(PHASES))):
            raise ValueError(f"Unexpected activation population keys: {name}")
        if "estimator" in frame and set(frame["estimator"]) != {"plain", "direct"}:
            raise ValueError("Unexpected policy-gradient estimator.")
        if "candidate" in frame and set(frame["candidate"]) != {"plug_in", "pessimistic"}:
            raise ValueError("Unexpected candidate label.")
        if "kl_budget" in frame and set(frame["kl_budget"]) != set(BUDGETS):
            raise ValueError("Unexpected policy budget.")
        for arm, directions in DIRECTIONS.items():
            selected = frame.loc[frame["arm"].eq(arm)]
            for column in ("direction", "direction_row", "direction_column"):
                if column in selected and set(selected[column]) != set(directions):
                    raise ValueError("Policy feature definitions or dimensions differ.")
        frames[name] = frame
    expected_rows = {"gradients": 84, "covariances": 300, "metric": 150,
                     "updates": 72, "coefficients": 252, "shifts": 72}
    if any(len(frames[name]) != count for name, count in expected_rows.items()):
        raise ValueError("The joint aggregate grids are incomplete.")
    updates = frames["updates"]
    if (not updates["primary_budget"].equals(updates["kl_budget"].eq(PRIMARY_BUDGET))
            or not np.allclose(updates["comparison_alpha"], manifest["comparison_alpha"], rtol=0, atol=1e-16)
            or updates.loc[updates["arm"].eq("adaptive"), "recommended"].any()
            or updates.loc[updates["candidate"].eq("plug_in"), "recommended"].any()
            or not updates["n_participants"].eq(updates["n_active"] + updates["n_no_start"]).all()):
        raise ValueError("Recommendation, multiplicity or population fields are inconsistent.")
    for arm, outcome, day in itertools.product(DIRECTIONS, ("engagement", "sbp"), DAYS):
        names = DIRECTIONS[arm]
        selected = {name: frame.loc[frame["arm"].eq(arm) & frame["outcome"].eq(outcome)
                                    & frame["activation_day"].eq(day)] for name, frame in frames.items()}
        _matrix(selected["metric"], names, "value")
        for method in ("plain", "direct"):
            _matrix(selected["covariances"].loc[selected["covariances"]["estimator"].eq(method)], names, "covariance")
            gamma = selected["gradients"].loc[selected["gradients"]["estimator"].eq(method)]
            if len(gamma) != len(names) or not np.isfinite(gamma[["estimate", "se"]].to_numpy(float)).all():
                raise ValueError("A policy gradient has the wrong dimension or nonfinite values.")
        for budget, candidate in itertools.product(BUDGETS, ("plug_in", "pessimistic")):
            row = _one(selected["updates"], kl_budget=budget, candidate=candidate)
            coefficients = selected["coefficients"].loc[selected["coefficients"]["kl_budget"].eq(budget)
                                                         & selected["coefficients"]["candidate"].eq(candidate)]
            if len(coefficients) != len(names) or not np.isfinite(coefficients["coefficient"]).all():
                raise ValueError("Candidate coefficients are incomplete or nonfinite.")
            profiles = selected["probabilities"].loc[selected["probabilities"]["kl_budget"].eq(budget)
                                                       & selected["probabilities"]["candidate"].eq(candidate)]
            probability_profiles = {row.baseline_probability_min, row.baseline_probability_max}
            if arm == "adaptive":
                reference, width = settings["policy_reference_probability"], settings["policy_smoothing_width"]
                probability_profiles.update(p for p in (reference - width, reference, reference + width)
                                            if row.baseline_probability_min <= p <= row.baseline_probability_max)
            else:
                probability_profiles = {0.8}
            expected = set(itertools.product(("grocery", "restaurant"), ("opened", "not_opened", "unavailable"), probability_profiles))
            if set(profiles[["context", "prior_engagement", "baseline_probability"]].itertuples(index=False, name=None)) != expected:
                raise ValueError("The aggregate probability profiles are incomplete.")
    return manifest, frames


def _tex(columns: str, header: str, rows: list[str]) -> str:
    return "\n".join([rf"\begin{{tabular}}{{{columns}}}", r"\toprule", header + r" \\",
                      r"\midrule", *(row + r" \\" for row in rows), r"\bottomrule", r"\end{tabular}", ""])


def render_tables(manifest: dict, frames: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    updates = frames["updates"]
    primary = updates.loc[updates["primary_budget"] & updates["candidate"].eq("pessimistic")]
    tables, tex = {}, {}
    decisions = []
    action_labels = {"retain": "Retain", "update": "Update", "unavailable": "Unavailable"}
    for day in DAYS:
        engagement = _one(primary, arm="fixed", outcome="engagement", activation_day=day)
        sbp = _one(primary, arm="fixed", outcome="sbp", activation_day=day)
        if (engagement.n_active != sbp.n_active or engagement.n_participants != sbp.n_participants):
            raise ValueError("Fixed-arm outcome populations differ.")
        decisions.append({"activation_day": day, "phase": PHASES[day], "n_active": int(sbp.n_active),
                          "n_participants": int(sbp.n_participants),
                          "engagement_decision": engagement.decision, "sbp_decision": sbp.decision})
    tables["activation_decisions"] = pd.DataFrame(decisions)
    tex["activation_decisions"] = _tex("lll", "Activation months & Engagement & SBP",
        [f"{row['phase']} & {action_labels[row['engagement_decision']]} & {action_labels[row['sbp_decision']]}" for row in decisions])

    def late(frame):
        return frame.loc[frame["arm"].eq("fixed") & frame["outcome"].eq("sbp") & frame["activation_day"].eq(120.0)]

    probabilities = late(frames["probabilities"])
    probabilities = probabilities.loc[probabilities["kl_budget"].eq(PRIMARY_BUDGET) & probabilities["candidate"].eq("pessimistic")]
    probability_rows = []
    prior_labels = {"opened": "Opened", "not_opened": "Not opened", "unavailable": "Unavailable"}
    for context, prior in itertools.product(("grocery", "restaurant"), ("opened", "not_opened", "unavailable")):
        row = _one(probabilities, context=context, prior_engagement=prior)
        probability_rows.append({"context": context, "prior_engagement": prior,
                                 "baseline_probability": row.baseline_probability,
                                 "updated_probability": row.updated_probability,
                                 "updated_probability_percent": 100 * row.updated_probability})
    tables["late_sbp_probabilities"] = pd.DataFrame(probability_rows)
    tex["late_sbp_probabilities"] = _tex("llr", r"Context & Prior engagement & Updated probability (\%)",
        [f"{row['context'].capitalize()} & {prior_labels[row['prior_engagement']]} & ${row['updated_probability_percent']:.1f}$" for row in probability_rows])

    budget_rows = []
    for budget in BUDGETS:
        row = _one(late(updates), kl_budget=budget, candidate="pessimistic")
        budget_rows.append({"kl_budget": budget, "gain_mmhg": 10 * row.linearized_improvement,
                            "lower_bound_mmhg": 10 * row.lcb_linear, "decision": row.decision})
    tables["late_sbp_budgets"] = pd.DataFrame(budget_rows)
    tex["late_sbp_budgets"] = _tex("rrr", r"Local KL budget & Gain (mmHg) & LCB (mmHg)",
        [f"${row['kl_budget']:.3f}$ & ${row['gain_mmhg']:.3f}$ & ${row['lower_bound_mmhg']:.4f}$" for row in budget_rows])

    names = DIRECTIONS["fixed"]
    coefficients = late(frames["coefficients"])
    eta = coefficients.loc[coefficients["kl_budget"].eq(PRIMARY_BUDGET) & coefficients["candidate"].eq("pessimistic")].set_index("direction").loc[list(names), "coefficient"].to_numpy(float)
    cutoff = chi_square_quantile(1 - manifest["comparison_alpha"], len(names))
    sensitivity_rows = []
    for method, label in (("plain", "Pooled augmentation"), ("direct", "Direct score")):
        gradient = late(frames["gradients"])
        gamma = gradient.loc[gradient["estimator"].eq(method)].set_index("direction").loc[list(names), "estimate"].to_numpy(float)
        covariance = late(frames["covariances"])
        variance = _matrix(covariance.loc[covariance["estimator"].eq(method)], names, "covariance")
        gain, se = float(eta @ gamma), float(np.sqrt(eta @ variance @ eta))
        sensitivity_rows.append({"estimator": method, "estimator_label": label,
                                 "gain_mmhg": 10 * gain, "se_mmhg": 10 * se,
                                 "lower_bound_mmhg": 10 * (gain - np.sqrt(cutoff) * se),
                                 "policy_source": "same pooled-selected day-120 policy at KL budget 0.01"})
    pooled = sensitivity_rows[0]
    if not np.allclose([pooled["gain_mmhg"], pooled["lower_bound_mmhg"]],
                       [budget_rows[1]["gain_mmhg"], budget_rows[1]["lower_bound_mmhg"]], rtol=1e-10, atol=1e-12):
        raise ValueError("Joint-matrix reconstruction disagrees with the reported policy candidate.")
    tables["late_sbp_sensitivity"] = pd.DataFrame(sensitivity_rows)
    tex["late_sbp_sensitivity"] = _tex("lrr", "Estimator & Gain (mmHg) & LCB (mmHg)",
        [f"{row['estimator_label']} & ${row['gain_mmhg']:.3f}$ & ${row['lower_bound_mmhg']:.4f}$" for row in sensitivity_rows])

    adaptive_rows, adaptive_tex = [], []
    for outcome, scale, unit, panel in (("engagement", 100, "percentage points", "Observed future-average app opening (percentage points)"),
                                       ("sbp", 10, "mmHg", "SBP improvement (mmHg)")):
        adaptive_tex.append(rf"\multicolumn{{3}}{{l}}{{\textit{{{panel}}}}}")
        for day in DAYS:
            row = _one(updates, arm="adaptive", outcome=outcome, activation_day=day,
                       kl_budget=PRIMARY_BUDGET, candidate="plug_in")
            pessimistic = _one(primary, arm="adaptive", outcome=outcome, activation_day=day)
            if pessimistic.recommended or pessimistic.linearized_improvement != 0 or pessimistic.lcb_linear != 0:
                raise ValueError("The reviewed adaptive zero-change summary no longer holds.")
            adaptive_rows.append({"outcome": outcome, "activation_day": day, "phase": PHASES[day],
                                  "gain": scale * row.linearized_improvement,
                                  "nominal_lower_bound": scale * row.lcb_linear,
                                  "unit": unit, "formal_recommendation_available": False})
            adaptive_tex.append(f"{PHASES[day]} & ${scale * row.linearized_improvement:.3f}$ & ${scale * row.lcb_linear:.3f}$")
    tables["adaptive_plugin_candidates"] = pd.DataFrame(adaptive_rows)
    tex["adaptive_plugin_candidates"] = _tex("lrr", "Activation months & Plug-in gain & Nominal LCB", adaptive_tex)
    return tables, tex


def write_paper_tables(directory: Path, output: Path, *, analysis_source_root: Path | None = None) -> dict:
    manifest, frames = load_review(directory, analysis_source_root=analysis_source_root)
    tables, tex = render_tables(manifest, frames)
    output.mkdir(parents=True, exist_ok=True)
    expected = {f"{name}.{suffix}" for name in tables for suffix in ("csv", "tex")} | {"paper_manifest.json"}
    if any(path.name not in expected or not path.is_file() for path in output.iterdir()):
        raise ValueError("The paper output directory contains unrelated files.")
    for name, frame in tables.items():
        frame.to_csv(output / f"{name}.csv", index=False, lineterminator="\n")
        (output / f"{name}.tex").write_text(tex[name], encoding="utf-8")
    result = {
        "schema_version": 1, "status": "complete_aggregate_paper_render",
        "source_run_manifest_sha256": _digest(directory / "activation_manifest.json"),
        "source_output_sha256": manifest["output_sha256"],
        "source_output_hash_mode": manifest.get("output_hash_mode", "legacy_raw"),
        "source_analysis_sha256": manifest["source_sha256"],
        "source_analysis_hash_mode": manifest.get("source_hash_mode", "legacy_raw"),
        "renderer_hash_mode": "lf_text", "renderer_sha256": source_digest(Path(__file__).read_bytes()),
        "output_sha256": {name: _digest(output / name) for name in sorted(expected - {"paper_manifest.json"})},
        "units": {"late_sbp_tables": "mmHg of first-order improvement", "probabilities": "percent",
                  "adaptive_engagement": "percentage points of first-order improvement", "adaptive_sbp": "mmHg of first-order improvement"},
        "same_policy_sensitivity": "Both estimators evaluate the identical pooled-selected day-120 coefficient vector; the direct policy is not re-optimized.",
        "scope": "First-order local gains and simultaneous lower bounds; adaptive gains and bounds are descriptive nominal calculations only. Local quadratic KL budget is not an exact finite path-KL certificate.",
        "privacy": "Aggregate results and policy-rule coefficients only; no participant records, identities, individual contributions, nuisance models or logs.",
    }
    (output / "paper_manifest.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--analysis-source-root", type=Path,
                        help="Repository root containing the recorded source version, for hash verification only.")
    args = parser.parse_args(argv)
    result = write_paper_tables(args.input, args.out, analysis_source_root=args.analysis_source_root)
    print(f"Rendered {len(result['output_sha256'])} aggregate paper tables/data files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
