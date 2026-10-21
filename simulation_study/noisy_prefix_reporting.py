"""Paired Monte Carlo reporting for noisy-state prefix-control stress tests.

Bootstrap intervals are pointwise percentile intervals over independent
simulation replicates. Every method uses the same resampled replicate IDs.
They quantify Monte Carlo uncertainty, not participant-level uncertainty.
"""
from __future__ import annotations

import hashlib
from numbers import Integral
from pathlib import Path

import numpy as np

from .benchmark_prefix_control import METHODS


_LEARNERS = ("current_proxy", "omit_current")
_LEARNER_LABELS = {
    "current_proxy": "Current-proxy continuation",
    "omit_current": "Current proxy omitted",
}
_COMPARISONS = tuple(
    (method, "plain_tail") for method in METHODS if method != "plain_tail"
) + (("prefix_calibrated", "prefix_unit"),)


def _validated_groups(records: list[dict]) -> dict[str, dict]:
    """Reject ambiguous pairing instead of silently overwriting a replicate."""
    if not records:
        raise ValueError("At least one scenario of paired records is required")
    groups: dict[str, dict] = {}
    required = {
        "scenario", "learner", "b", "sigma_obs", "replicate", "estimator",
        "truth", "estimate", "se", "covered",
    }
    for row in records:
        if not required <= row.keys():
            raise ValueError(f"Missing record fields: {sorted(required - row.keys())}")
        scenario = row["scenario"]
        if not isinstance(scenario, str) or not scenario:
            raise ValueError("scenario must be a nonempty string")
        if row["learner"] not in _LEARNERS:
            raise ValueError(f"Unknown learner: {row['learner']}")
        if row["estimator"] not in METHODS:
            raise ValueError(f"Unknown estimator: {row['estimator']}")
        replicate = row["replicate"]
        if isinstance(replicate, bool) or not isinstance(replicate, Integral):
            raise ValueError("replicate IDs must be integers")
        numeric = {
            key: float(row[key])
            for key in ("b", "sigma_obs", "truth", "estimate", "se")
        }
        if not all(np.isfinite(value) for value in numeric.values()):
            raise ValueError("Record values must be finite")
        if numeric["sigma_obs"] < 0 or numeric["se"] < 0:
            raise ValueError("Noise and standard errors must be nonnegative")
        if row["covered"] not in (0, 1):
            raise ValueError("covered must be zero or one")
        metadata = (row["learner"], numeric["b"], numeric["sigma_obs"])
        if scenario not in groups:
            groups[scenario] = {
                "metadata": metadata,
                "truth": numeric["truth"],
                "methods": {method: {} for method in METHODS},
            }
        group = groups[scenario]
        if group["metadata"] != metadata:
            raise ValueError(f"Inconsistent scenario metadata: {scenario}")
        if group["truth"] != numeric["truth"]:
            raise ValueError(f"Inconsistent truth within scenario: {scenario}")
        values = group["methods"][row["estimator"]]
        if int(replicate) in values:
            raise ValueError(
                f"Duplicate replicate: {scenario}/{row['estimator']}/{replicate}"
            )
        values[int(replicate)] = numeric["estimate"]
    for scenario, group in groups.items():
        ids = sorted(group["methods"]["plain_tail"])
        if any(sorted(values) != ids for values in group["methods"].values()):
            raise ValueError(f"All estimators must have the same replicate IDs: {scenario}")
        if len(ids) < 3:
            raise ValueError("At least three paired replicates are required")
        group["ids"] = ids
    return groups


def paired_comparisons(
    records: list[dict], *, seed: int, bootstrap_reps: int
) -> list[dict]:
    """Compare all refinements with plain tail and calibrated with unit prefix.

    Scenario-specific deterministic streams and sorted replicate IDs make
    results invariant to input ordering. Zero-denominator bootstrap draws are
    excluded for the relevant ratio, with their usable counts reported.
    Variance-difference MCSE uses a plug-in influence-function approximation.
    """
    if isinstance(seed, bool) or not isinstance(seed, Integral) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    if (
        isinstance(bootstrap_reps, bool)
        or not isinstance(bootstrap_reps, Integral)
        or bootstrap_reps < 2
    ):
        raise ValueError("bootstrap_reps must be an integer of at least two")
    groups = _validated_groups(records)
    output = []
    for scenario in sorted(groups):
        group = groups[scenario]
        learner, b, sigma_obs = group["metadata"]
        ids, truth = group["ids"], group["truth"]
        count = len(ids)
        values = np.array([
            [group["methods"][method][replicate] for method in METHODS]
            for replicate in ids
        ])
        errors = values - truth
        variances = np.var(values, axis=0, ddof=1)
        mses = np.mean(errors**2, axis=0)
        # A stable digest avoids Python's process-randomized hash().
        scenario_seed = int.from_bytes(
            hashlib.sha256(scenario.encode("utf-8")).digest()[:8], "little"
        )
        rng = np.random.default_rng(np.random.SeedSequence([int(seed), scenario_seed]))
        indices = rng.integers(count, size=(bootstrap_reps, count))
        boot_variances = np.empty((bootstrap_reps, len(METHODS)))
        boot_mses = np.empty_like(boot_variances)
        for column in range(len(METHODS)):
            resampled = values[:, column][indices]
            boot_variances[:, column] = np.var(resampled, axis=1, ddof=1)
            # Constant floating-point arrays can have tiny positive np.var()
            # because their computed mean rounds to a neighboring float.
            boot_variances[np.ptp(resampled, axis=1) == 0, column] = 0.0
            boot_mses[:, column] = np.mean((resampled - truth)**2, axis=1)

        for method, reference in _COMPARISONS:
            column, base_column = METHODS.index(method), METHODS.index(reference)
            if (
                np.ptp(values[:, base_column]) == 0
                or variances[base_column] <= 0
                or mses[base_column] <= 0
            ):
                raise ValueError(
                    f"Reference needs nondegenerate replicates: {scenario}/{reference}"
                )
            usable_var = boot_variances[:, base_column] > 0
            usable_mse = boot_mses[:, base_column] > 0
            if not np.any(usable_var) or not np.any(usable_mse):
                raise ValueError("No nondegenerate bootstrap resamples")
            var_ci = np.quantile(
                boot_variances[usable_var, column]
                / boot_variances[usable_var, base_column],
                [0.025, 0.975],
            )
            mse_ci = np.quantile(
                boot_mses[usable_mse, column] / boot_mses[usable_mse, base_column],
                [0.025, 0.975],
            )
            method_values, base_values = values[:, column], values[:, base_column]
            mse_difference = errors[:, column]**2 - errors[:, base_column]**2
            estimate_difference = method_values - base_values
            variance_difference = count / (count - 1) * (
                (method_values - method_values.mean())**2
                - (base_values - base_values.mean())**2
            )
            ratio = float(variances[column] / variances[base_column])
            output.append({
                "scenario": scenario, "learner": learner,
                "b": b, "sigma_obs": sigma_obs, "truth": truth,
                "estimator": method, "reference": reference,
                "paired_replicates": count,
                "estimator_variance": float(variances[column]),
                "reference_variance": float(variances[base_column]),
                "variance_ratio": ratio,
                "variance_ratio_ci_lower": float(var_ci[0]),
                "variance_ratio_ci_upper": float(var_ci[1]),
                "variance_reduction_percent": 100 * (1 - ratio),
                "estimator_mse": float(mses[column]),
                "reference_mse": float(mses[base_column]),
                "mse_ratio": float(mses[column] / mses[base_column]),
                "mse_ratio_ci_lower": float(mse_ci[0]),
                "mse_ratio_ci_upper": float(mse_ci[1]),
                "paired_variance_difference": float(
                    variances[column] - variances[base_column]
                ),
                "paired_variance_difference_mcse": float(
                    np.std(variance_difference, ddof=1) / np.sqrt(count)
                ),
                "paired_mse_difference": float(np.mean(mse_difference)),
                "paired_mse_difference_mcse": float(
                    np.std(mse_difference, ddof=1) / np.sqrt(count)
                ),
                "paired_estimate_difference": float(np.mean(estimate_difference)),
                "paired_estimate_difference_mcse": float(
                    np.std(estimate_difference, ddof=1) / np.sqrt(count)
                ),
                "bootstrap_replicates": int(bootstrap_reps),
                "usable_bootstrap_replicates": int(usable_var.sum()),
                "usable_variance_bootstrap_replicates": int(usable_var.sum()),
                "usable_mse_bootstrap_replicates": int(usable_mse.sum()),
                "confidence_level": 0.95,
                "interval_type": "pointwise paired percentile bootstrap",
            })
    return output


def plot_comparisons(rows: list[dict], out: Path) -> list[Path]:
    """Render the frozen 2-by-2 facets with a common vertical scale per figure."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    if not rows:
        raise ValueError("Comparison rows are required for plotting")
    strengths = sorted({float(row["b"]) for row in rows})
    noise_levels = [0.0, 0.3, 0.6]
    if len(strengths) != 2 or {row["learner"] for row in rows} != set(_LEARNERS):
        raise ValueError("Plots require two effect strengths and both learners")
    indexed = {}
    for row in rows:
        key = (
            row["learner"], float(row["b"]), float(row["sigma_obs"]),
            row["estimator"], row["reference"],
        )
        if key in indexed:
            raise ValueError(f"Duplicate plotted comparison: {key}")
        indexed[key] = row
    styles = {
        "prefix_unit": ("Unit prefix", "#6a7080", "s"),
        "prefix_calibrated": ("Calibrated prefix", "#147d79", "o"),
        "current_cv": ("Current ridge CV", "#bf792b", "^"),
    }
    figures = (
        (
            "noisy_variance_comparison",
            ("prefix_unit", "prefix_calibrated", "current_cv"),
            "plain_tail",
            "Sampling variance / plain-tail variance",
            "Noisy interim state: refinements versus plain tail",
        ),
        (
            "calibrated_vs_unit",
            ("prefix_calibrated",),
            "prefix_unit",
            "Calibrated prefix variance / unit prefix variance",
            "Does calibration improve on the unit prefix correction?",
        ),
    )
    output = []
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for filename, methods, reference, ylabel, title in figures:
        selected = []
        for learner in _LEARNERS:
            for b in strengths:
                for noise in noise_levels:
                    for method in methods:
                        key = (learner, b, noise, method, reference)
                        if key not in indexed:
                            raise ValueError(f"Missing plotted comparison: {key}")
                        selected.append(indexed[key])
        limits = [
            float(row[key]) for row in selected
            for key in ("variance_ratio", "variance_ratio_ci_lower", "variance_ratio_ci_upper")
        ]
        if not all(np.isfinite(value) and value >= 0 for value in limits):
            raise ValueError("Plot ratios and intervals must be finite and nonnegative")
        low, high = min(1.0, min(limits)), max(1.0, max(limits))
        padding = max(0.06, 0.10 * (high - low))
        fig, axes = plt.subplots(
            2, 2, figsize=(11.4, 7.5), sharex=True, sharey=True,
            constrained_layout=True,
        )
        try:
            for r, learner in enumerate(_LEARNERS):
                for c, b in enumerate(strengths):
                    ax = axes[r, c]
                    for j, method in enumerate(methods):
                        subset = [
                            indexed[(learner, b, noise, method, reference)]
                            for noise in noise_levels
                        ]
                        # Small horizontal offsets separate paired intervals;
                        # tick labels give the actual noise SD for each group.
                        offset = (j - (len(methods) - 1) / 2) * 0.012
                        x = np.asarray(noise_levels) + offset
                        label, color, marker = styles[method]
                        y = [row["variance_ratio"] for row in subset]
                        ax.plot(x, y, color=color, marker=marker, linewidth=1.5)
                        # Percentile intervals need not contain the point estimate.
                        ax.vlines(
                            x,
                            [row["variance_ratio_ci_lower"] for row in subset],
                            [row["variance_ratio_ci_upper"] for row in subset],
                            color=color, linewidth=1.6,
                        )
                    ax.axhline(1, color="#898989", linestyle="--", linewidth=1)
                    ax.set_title(f"{_LEARNER_LABELS[learner]}; b = {b:.2f}")
                    ax.set_xticks(noise_levels, ["0", "0.3", "0.6"])
                    ax.set_xlim(-0.055, 0.655)
                    ax.set_ylim(max(0, low - padding), high + padding)
                    ax.grid(axis="y", alpha=0.18)
            fig.suptitle(
                title + "\nPointwise 95% paired bootstrap intervals; "
                "common vertical scale across panels",
                fontsize=13,
            )
            fig.supxlabel("Interim measurement-noise SD (state units)")
            fig.supylabel(ylabel)
            if len(methods) > 1:
                handles = [
                    Line2D(
                        [0], [0], color=styles[method][1], marker=styles[method][2],
                        linewidth=1.5, label=styles[method][0],
                    )
                    for method in methods
                ]
                axes[0, 0].legend(handles=handles, loc="best", fontsize=8.5)
            for suffix in ("png", "svg"):
                path = out / f"{filename}.{suffix}"
                fig.savefig(path, dpi=180)
                output.append(path)
        finally:
            plt.close(fig)
    return output
