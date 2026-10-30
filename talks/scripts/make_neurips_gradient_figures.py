#!/usr/bin/env python3
"""Plot saved NeurIPS gradients and pointwise Wald limits; run no analysis."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "talks/figures/research/llm"
SOURCE = OUT / "neurips-sources/real_K1_anchor_comparison.csv"
BASELINE_SOURCE = OUT / "neurips-sources/Flesch_original_intervals.csv"
BASELINE = ("flesch_english", "Flesch readability (baseline)")
ANCHORS = [
    ("anchor_actionability", "Actionability"),
    ("anchor_evidence_grounding", "Evidence grounding"),
    ("anchor_uncertainty_language", "Uncertainty language"),
    ("anchor_reasoning_explicitness", "Explicit reasoning"),
    ("anchor_technical_specificity", "Technical specificity"),
    ("anchor_critical_valence", "Criticism (vs praise)"),
    ("anchor_reviewer_agreement", "Agreement with user"),
    ("anchor_list_organization", "List organization"),
]
OUTCOMES = [
    ("Y_ac_quality", "neurips-gradients-ac-quality"),
    ("reviewer_ai_usefulness", "neurips-gradients-usefulness"),
]
NAVY = "#00274c"
SOFT = "#586b7a"
WASH = "#f1f5f8"
INTERVAL_COLUMNS = ("pointwise_95_low", "pointwise_95_high")
BASELINE_INTERVAL_COLUMNS = ("pointwise_95_lower", "pointwise_95_upper")


def signed(value: float) -> str:
    return f"{value:+.3f}".replace("-", "−")


def main() -> None:
    with SOURCE.open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["method"] == "Q" and r["K"] == "1"]
    assert len(rows) == 16
    with BASELINE_SOURCE.open(newline="") as stream:
        baseline_rows = list(csv.DictReader(stream))
    assert len(baseline_rows) == 2
    assert {r["feature"] for r in baseline_rows} == {BASELINE[0]}
    assert {r["outcome"] for r in baseline_rows} == {o for o, _ in OUTCOMES}
    plt.rcParams.update({
        "font.family": "Liberation Sans",
        "text.color": NAVY,
        "axes.labelcolor": NAVY,
        "xtick.color": SOFT,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })
    manifest = {
        "description": "Two descriptive plots of eight saved Q, K=1 embedding-anchor gradients plus the separately evaluated original Flesch readability baseline.",
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "sources": {
            "anchors": {
                "source": str(SOURCE.relative_to(ROOT)),
                "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                "selection": "method=Q, K=1; eight frozen embedding anchors per outcome",
                "estimate_column": "KL_gradient",
                "interval_columns": list(INTERVAL_COLUMNS),
                "interval_method": "Saved normal/Wald limits using refit-bootstrap standard deviations",
            },
            "flesch_baseline": {
                "source": str(BASELINE_SOURCE.relative_to(ROOT)),
                "sha256": hashlib.sha256(BASELINE_SOURCE.read_bytes()).hexdigest(),
                "selection": "feature=flesch_english; one row per outcome",
                "estimate_column": "KL_gradient",
                "interval_columns": list(BASELINE_INTERVAL_COLUMNS),
                "interval_method": "Saved original normal/Wald limits using full Q/metric plug-in AC-cluster influence standard errors",
                "status": "Separately evaluated baseline with the same fixed Q31, cohort and one recorded replay per turn; not a ninth embedding anchor or a new fit",
            },
        },
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "estimate_column": "KL_gradient",
        "interval_columns": list(INTERVAL_COLUMNS),
        "baseline_interval_columns": list(BASELINE_INTERVAL_COLUMNS),
        "interval_type": "Saved pointwise 95% normal/Wald limits; source-specific standard-error methods recorded above; not percentile intervals",
        "family": "Coordinate-wise intervals without simultaneous adjustment",
        "interpretation": "Exploratory pointwise intervals without multiplicity adjustment. Uncertainty language excludes zero for both outcomes; the original Flesch baseline excludes zero for AC quality only. The baseline is evaluated separately. No new estimates, standard errors, intervals or simulations computed.",
        "figures": {},
    }
    for outcome, stem in OUTCOMES:
        selected = {r["anchor"]: r for r in rows if r["outcome"] == outcome}
        assert set(selected) == {a for a, _ in ANCHORS}
        plotted_rows = [{
            "anchor": a, "label": label, "origin": "frozen_embedding_anchor",
            "source_key": "anchors", "interval_columns": list(INTERVAL_COLUMNS),
            "estimate": float(selected[a]["KL_gradient"]),
            "lower": float(selected[a][INTERVAL_COLUMNS[0]]),
            "upper": float(selected[a][INTERVAL_COLUMNS[1]]),
        } for a, label in ANCHORS]
        baseline = next(r for r in baseline_rows if r["outcome"] == outcome)
        plotted_rows.append({
            "feature": BASELINE[0], "label": BASELINE[1], "origin": "separate_original_readability_baseline",
            "source_key": "flesch_baseline", "interval_columns": list(BASELINE_INTERVAL_COLUMNS),
            "estimate": float(baseline["KL_gradient"]),
            "lower": float(baseline[BASELINE_INTERVAL_COLUMNS[0]]),
            "upper": float(baseline[BASELINE_INTERVAL_COLUMNS[1]]),
        })
        points = np.array([r["estimate"] for r in plotted_rows])
        lows = np.array([r["lower"] for r in plotted_rows])
        highs = np.array([r["upper"] for r in plotted_rows])
        assert np.all(np.isfinite(points)) and np.all(np.isfinite(lows)) and np.all(np.isfinite(highs))
        assert np.all(lows < points) and np.all(points < highs)
        excludes_zero = [r.get("anchor", r.get("feature")) for r in plotted_rows if r["lower"] > 0 or r["upper"] < 0]
        expected_exclusions = ["anchor_uncertainty_language"] + ([BASELINE[0]] if outcome == "Y_ac_quality" else [])
        assert excludes_zero == expected_exclusions

        fig = plt.figure(figsize=(14.0, 5.5), facecolor="white")
        axis = fig.add_axes((0.295, 0.15, 0.405, 0.77))
        axis.set_xlim(-0.32, 0.42)
        axis.set_ylim(-0.6, 8.6)
        axis.invert_yaxis()
        for i in range(9):
            if i % 2 == 0:
                axis.axhspan(i - 0.46, i + 0.46, color=WASH, zorder=0)
        axis.axvline(0, color="#8b9baa", linewidth=1.4, linestyle=(0, (4, 4)), zorder=1)
        axis.axhline(7.5, color="#dce3e9", linewidth=1.2, zorder=1)
        axis.errorbar(points, np.arange(9), xerr=[points-lows, highs-points],
                      fmt="o", markersize=7.2, color=NAVY, ecolor="#5f7c95",
                      elinewidth=2.2, capsize=4, capthick=1.8, zorder=3)
        axis.set_yticks([])
        axis.set_xticks([-0.3, 0, 0.3], ["−0.3", "0", "+0.3"], fontsize=17)
        axis.set_xlabel("KL-normalized local gradient", fontsize=17, labelpad=8)
        axis.tick_params(axis="x", length=0, pad=6)
        for spine in axis.spines.values():
            spine.set_visible(False)
        fig.text(0.015, 0.962, "TILT TOWARD MORE…", fontsize=14, weight="bold", color=SOFT)
        fig.text(0.715, 0.962, "ESTIMATE [POINTWISE 95% CI]", fontsize=13.8,
                 weight="bold", color=SOFT)
        for i, (row, point, low, high) in enumerate(zip(plotted_rows, points, lows, highs)):
            y_fig = fig.transFigure.inverted().transform(axis.transData.transform((0, i)))[1]
            fig.text(0.015, y_fig, row["label"], fontsize=18.5, va="center")
            fig.text(0.715, y_fig, f"{signed(point)}  [{signed(low)}, {signed(high)}]",
                     fontsize=16, va="center")
        files = {}
        for extension in ("png", "svg", "pdf"):
            target = OUT / f"{stem}.{extension}"
            fig.savefig(target, dpi=180, facecolor="white")
            if extension == "svg":
                target.write_text("\n".join(line.rstrip() for line in target.read_text().splitlines()) + "\n")
            files[target.name] = hashlib.sha256(target.read_bytes()).hexdigest()
        plt.close(fig)
        manifest["figures"][stem] = {
            "outcome": outcome,
            "rows": plotted_rows,
            "excludes_zero": excludes_zero,
            "files_sha256": files,
        }
    (OUT / "gradient-figures.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    print("Plotted 16 saved anchor gradients plus two saved original Flesch baseline rows with pointwise 95% Wald limits in PNG/SVG/PDF; no models or interval calculations run.")


if __name__ == "__main__":
    main()
