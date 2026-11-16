# Simulations

[Back to the repository](../README.md) · [Installation and quickstart](../REPRODUCING.md) ·
[Full run commands](DESIGNS_AND_RESULTS.md) · [Design and estimator codebook](CODEBOOK.md)

The paper uses five simulation/design families. Start with the **efficiency
experiment** for the main Simulation Study; the other sampled experiments appear
in the supplement. All saved results are under [results/simulations/](../results/simulations/).

## Find an experiment

| Paper component | Run this source | Design and estimation | Saved results |
| --- | --- | --- | --- |
| Main Simulation Study; supplement efficiency benchmarks | [benchmark_efficiency_ladder.py](benchmark_efficiency_ladder.py) | [Design](efficiency_ladder_design.py), [estimation](efficiency_ladder_estimation.py), [reporting](efficiency_ladder_reporting.py) | [Summary](../results/simulations/efficiency_ladder/summary.csv), [paired comparisons](../results/simulations/efficiency_ladder/paired_comparisons.csv) |
| Supplement: exact efficiency calculations | [export_efficiency_design.py](export_efficiency_design.py) | [Exact moments](efficiency_ladder_design.py) | [Design tables](../results/simulations/efficiency_design/) |
| Supplement: Motivating Example | [simulate_future_path_motivation.py](../aim1_simulation_example/simulate_future_path_motivation.py) | [Design and example](../aim1_simulation_example/README.md) | [Table](../results/simulations/future_path/tables/sim_summary.csv), [figure](../results/simulations/future_path/figures/sim_future_path_effects.pdf) |
| Supplement: Baseline Estimator Simulation | [section72_structured_comparison.py](section72_structured_comparison.py) | [Generator and ordinary estimators](section72_73_common.py), [C controls](prefix_control.py) | [Summary](../results/simulations/estimator_comparison/section72_summary.csv) |
| Supplement: Signed-Direction Simulation | [simulate_section73_long_horizon.py](simulate_section73_long_horizon.py) | Generator and estimators are in the driver; [display renderer](render_section73_augmented.py) | [Raw estimates](../results/simulations/signed_directions/section73_summary.csv), [standardized estimates](../results/simulations/signed_directions/section73_standardized_summary.csv) |

Names such as `section72` and `section73` come from an earlier manuscript layout.
Use the paper titles above and the [stable LaTeX labels](../REVIEW_GUIDE.md#paper-to-code-map)
for navigation; file names and frozen provenance retain their original identities.

## Run the simulations

Install once with `uv sync --locked` from the repository root. To inspect the main
experiment without running it:

```bash
uv run --locked python -m simulation_study.benchmark_efficiency_ladder --dry-run
```

For a small executable example, use the [quickstart](../REPRODUCING.md#try-a-small-simulation).
The [full protocols](DESIGNS_AND_RESULTS.md#reproduce-without-replacing-retained-evidence)
provide commands for all five families, including sample sizes, seeds, folds,
replicate counts, output locations, and thread settings. Full runs use 1,000
replicates per cell. New results belong in a fresh ignored `scratch/` directory.

## How the code fits together

Study adapters define the data-generating mechanism, scientific target, working
features, participant folds, and aggregation. Reusable fitting, score arithmetic,
and participant inference live in [incremental_effects/](../incremental_effects/README.md).

```text
Study generator and target
  -> participant folds and continuation fits
  -> direct / augmented / C / F contributions
  -> participant uncertainty and Monte Carlo summaries
```

Matched tail/C/C+F comparisons reuse the same ordinary Q fits within each replicate.
Oracle illustrations and exact design calculations are distinct from fitted
estimator experiments. The [codebook](CODEBOOK.md) explains targets, estimator
keys, and uncertainty measures; the [machine-readable inventory](manifest.json)
records sources, settings, and provenance.

## Verify saved results

```bash
uv run --locked python results/verify.py
uv run --locked python -m simulation_study.manifest --check
uv run --locked python -m pytest
```

The retained runs were generated on October 27, 2026. Their
[source snapshot and environment](../results/provenance/simulation_20261027/)
identify the generation code; current source includes later maintenance. These
checks verify files and implementation without rerunning the full studies.

## Supporting and historical code

Older prefix benchmarks, product-weight and policy studies, and the Thompson
prototype remain for reference or because tests and other modules use them.
They are not additional experiments reported in the finished paper. Use the
five entry points above for paper reproduction. Superseded outputs remain
recoverable at Git commit `7a67f507`; the [results index](../results/README.md#older-runs)
explains the retained evidence and historical recovery.
