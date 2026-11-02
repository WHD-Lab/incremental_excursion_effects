"""Render the main signed-direction display from saved simulation aggregates.

The complete original estimator table remains available in the supplement.
This command performs no fitting or simulation.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def render(source: Path, out: Path) -> None:
    with (source / "section73_summary.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    selected = {row["target"]: row for row in rows
                if row["estimator"] == "aug_tail_crossfit"}
    if set(selected) != {"g_s2", "g_s3"}:
        raise ValueError("Expected both signed targets for the fitted augmented estimator.")
    parameters = json.loads((source / "run_manifest.json").read_text())["parameters"]
    table = [r"\begin{tabular}{lrrrrr}", r"\hline",
             r"Direction & Truth & Bias & MC s.d. & RMSE & Coverage \\", r"\hline"]
    for key, label in (("g_s2", r"$g^{(2)}$"), ("g_s3", r"$g^{(3)}$")):
        row = selected[key]
        values = [f"{float(row[name]):.4f}" for name in ("truth", "bias", "mc_sd", "rmse")]
        values.append(f"{float(row['coverage']):.3f}")
        table.append(" & ".join([label, *values]) + r" \\")
    table += [r"\hline", r"\end{tabular}"]
    caption = (
        r"\newcommand{\SectionThreeAugmentedCaption}{"
        "Recursive augmented estimates for the signed-direction simulation, based on "
        f"{parameters['replicates']} Monte Carlo replicates with $n={parameters['n']}$ "
        f"individuals and $T={parameters['horizon']}$ decision times. "
        r"The direction $g^{(2)}=2S_2-1$ reallocates treatment along a genuine "
        r"heterogeneity state, while $g^{(3)}=2S_3-1$ uses a null state. "
        f"Continuation regressions use {parameters['folds']}-fold cross-fitting "
        "by individual. Direct-score and oracle comparisons appear in the Supplement.}"
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / "section73_augmented_summary.tex").write_text("\n".join(table) + "\n")
    (out / "section73_augmented_caption.tex").write_text(caption + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    default = root / "results" / "simulations" / "signed_directions"
    parser.add_argument("--source", type=Path, default=default)
    parser.add_argument("--out", type=Path, default=root / "scratch" / "signed_directions_render")
    args = parser.parse_args()
    render(args.source, args.out)


if __name__ == "__main__":
    main()
