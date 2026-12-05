"""Plot both control estimators against the same tail-only variance baseline."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "results/simulations/efficiency_ladder/paired_comparisons.csv"
OUTPUT = ROOT / "talks/figures/research/efficiency_regimes_joint.png"
REGIMES = [
    ("small_gap", "Weak additive effect", r"$b=0.1,\ \kappa=0$"),
    ("prefix_sufficient", "Past score suffices", r"$b=0.5,\ \kappa=0$"),
    ("future_correction", "State-dependent effect", r"$b=0.5,\ \kappa=-0.3$"),
]
ESTIMATORS = [
    ("prefix", "Tail + C", -0.12, "#00274C", "o"),
    ("full", "Tail + C + F", 0.12, "#FFCB05", "D"),
]


def main():
    with SOURCE.open(newline="") as csv_file:
        comparisons = {
            (row["scenario"], row["n"], row["estimator"]): row
            for row in csv.DictReader(csv_file)
            if row["reference"] == "tail"
        }

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.65), sharey=True, facecolor="white")
    fig.subplots_adjust(left=0.092, right=0.985, top=0.77, bottom=0.25, wspace=0.20)
    for ax, (scenario, title, parameters) in zip(axes, REGIMES):
        for estimator, label, offset, color, marker in ESTIMATORS:
            rows = [comparisons[scenario, n, estimator] for n in ("100", "300")]
            gains = [100 * (1 - float(row["variance_ratio"])) for row in rows]
            # Subtracting the ratio from one reverses its interval endpoints.
            lows = [100 * (1 - float(row["variance_ratio_ci_upper"])) for row in rows]
            highs = [100 * (1 - float(row["variance_ratio_ci_lower"])) for row in rows]
            errors = [[g - lo for g, lo in zip(gains, lows)],
                      [hi - g for hi, g in zip(highs, gains)]]
            ax.errorbar([offset, 1 + offset], gains, yerr=errors, fmt=marker, label=label,
                        color=color, markeredgecolor="#00274C", markersize=10,
                        capsize=5, elinewidth=2.4, capthick=2)
        ax.set_xlim(-0.48, 1.48)
        ax.set_ylim(-8, 64)
        ax.set_xticks([0, 1], ["n = 100", "n = 300"])
        ax.set_yticks([0, 20, 40, 60])
        ax.set_title(f"{title}\n{parameters}", fontsize=19, pad=12, color="#00274C")
        ax.tick_params(labelsize=17, colors="#172534", length=0, pad=6)
        ax.axhline(0, color="#8493A2", lw=1.1)
        ax.spines[:].set_visible(False)
        ax.grid(axis="y", color="#DCE3E9", linewidth=0.9)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Variance reduction\nrelative to Tail (%)", fontsize=17, color="#172534")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False,
               fontsize=18, columnspacing=2.5, bbox_to_anchor=(0.53, 0.005))
    fig.savefig(OUTPUT, dpi=170, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
