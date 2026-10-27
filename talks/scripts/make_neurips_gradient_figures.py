#!/usr/bin/env python3
"""Plot saved NeurIPS gradients; fit no models and generate no observations."""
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


def signed(value: float) -> str:
    return f"{value:+.3f}".replace("-", "−")


def main() -> None:
    with SOURCE.open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["method"] == "Q" and r["K"] == "1"]
    assert len(rows) == 16
    plt.rcParams.update({
        "font.family": "Liberation Sans",
        "text.color": NAVY,
        "axes.labelcolor": NAVY,
        "xtick.color": SOFT,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })
    manifest = {
        "description": "Two descriptive plots of saved Q, K=1 gradients across all eight frozen directions.",
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "estimate_column": "KL_gradient",
        "interval_columns": ["simultaneous_48_low", "simultaneous_48_high"],
        "family": "8 anchors × 2 outcomes × 3 methods; original refit-bootstrap max-t bands",
        "interpretation": "Exploratory; all bands include zero. No new estimates, intervals or simulations computed.",
        "figures": {},
    }
    for outcome, stem in OUTCOMES:
        selected = {r["anchor"]: r for r in rows if r["outcome"] == outcome}
        assert set(selected) == {a for a, _ in ANCHORS}
        points = np.array([float(selected[a]["KL_gradient"]) for a, _ in ANCHORS])
        lows = np.array([float(selected[a]["simultaneous_48_low"]) for a, _ in ANCHORS])
        highs = np.array([float(selected[a]["simultaneous_48_high"]) for a, _ in ANCHORS])
        assert np.all(lows < points) and np.all(points < highs)
        assert np.all(lows < 0) and np.all(highs > 0)

        fig = plt.figure(figsize=(14.0, 5.1), facecolor="white")
        axis = fig.add_axes((0.295, 0.15, 0.405, 0.77))
        axis.set_xlim(-0.32, 0.42)
        axis.set_ylim(-0.6, 7.6)
        axis.invert_yaxis()
        for i in range(8):
            if i % 2 == 0:
                axis.axhspan(i - 0.46, i + 0.46, color=WASH, zorder=0)
        axis.axvline(0, color="#8b9baa", linewidth=1.4, linestyle=(0, (4, 4)), zorder=1)
        axis.errorbar(points, np.arange(8), xerr=[points-lows, highs-points],
                      fmt="o", markersize=7.2, color=NAVY, ecolor="#5f7c95",
                      elinewidth=2.2, capsize=4, capthick=1.8, zorder=3)
        axis.set_yticks([])
        axis.set_xticks([-0.3, 0, 0.3], ["−0.3", "0", "+0.3"], fontsize=17)
        axis.set_xlabel("KL-normalized local gradient", fontsize=17, labelpad=8)
        axis.tick_params(axis="x", length=0, pad=6)
        for spine in axis.spines.values():
            spine.set_visible(False)
        fig.text(0.015, 0.962, "TILT TOWARD MORE…", fontsize=14, weight="bold", color=SOFT)
        fig.text(0.715, 0.962, "ESTIMATE [SIMULTANEOUS 95% BAND]", fontsize=13.8,
                 weight="bold", color=SOFT)
        for i, ((anchor, label), point, low, high) in enumerate(zip(ANCHORS, points, lows, highs)):
            y_fig = fig.transFigure.inverted().transform(axis.transData.transform((0, i)))[1]
            fig.text(0.015, y_fig, label, fontsize=18.5, va="center")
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
            "rows": [{"anchor": a, "label": label,
                      "estimate": float(selected[a]["KL_gradient"]),
                      "lower": float(selected[a]["simultaneous_48_low"]),
                      "upper": float(selected[a]["simultaneous_48_high"])} for a, label in ANCHORS],
            "files_sha256": files,
        }
    (OUT / "gradient-figures.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    print("Plotted all 16 saved gradients in PNG/SVG/PDF; no models or experiments run.")


if __name__ == "__main__":
    main()
