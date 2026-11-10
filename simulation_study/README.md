# Simulations

The current paper uses **five retained simulation/design families**, all from
October 27, 2026. Start with [the results index](../results/manifest.json) or the
[simulation inventory](manifest.json). The cleanup relocates existing results;
it does not run simulations or change numerical tables.

| Paper role | Retained results | Entry point |
| --- | --- | --- |
| Future-path illustration | [future_path](../results/simulations/future_path/) | `aim1_simulation_example/simulate_future_path_motivation.py` |
| Fitted estimator comparison | [estimator_comparison](../results/simulations/estimator_comparison/) | `section72_structured_comparison.py` |
| Signed directions | [signed_directions](../results/simulations/signed_directions/) | `simulate_section73_long_horizon.py` |
| Tail/C/F efficiency comparison | [efficiency_ladder](../results/simulations/efficiency_ladder/) | `benchmark_efficiency_ladder.py` |
| Exact efficiency design | [efficiency_design](../results/simulations/efficiency_design/) | [export_efficiency_design.py](export_efficiency_design.py) runs the exact moment calculations in [efficiency_ladder_design.py](efficiency_ladder_design.py) |

## One fitting and inference core

```text
Study: observed histories, actions, known probabilities, utilities, features, folds
  -> incremental_effects.continuation: ordinary and derivative regressions
  -> incremental_effects.scores: direct / augmented / C / F contributions
  -> incremental_effects.inference: participant SEs, covariance and intervals
  -> Study: independent truth comparisons, tables and generation manifest
```

The [shared package](../incremental_effects/README.md) receives arrays and feature
callbacks; it imports no study generators or oracle truth. Study adapters own
scientific targets, feature maps and fold protocols. Matched tail/C/C+F methods
reuse the same ordinary Q fit; the F pass adds a derivative continuation fitted
inside the same training split. Exact-model illustrations and design calculations
have no fitted nuisance functions. Monte Carlo comparison intervals describe
uncertainty across replicates, separately from participant-level inference.

## Inspect and validate

```bash
uv sync --locked
uv run --locked python -m simulation_study.manifest
uv run --locked python -m simulation_study.manifest --details
uv run --locked python -m simulation_study.manifest --check
uv run --locked pytest
```

The inventory commands inspect files without running experiments. The
[cleanup verification](../results/provenance/cleanup_verification.json) records
retained-file integrity. Native per-family manifests preserve original settings
and generation paths. The [source snapshot and environment](../results/provenance/simulation_20261027/)
identify the code/runtime that produced these results; current code also contains
subsequent reviewed maintenance fixes.

Keep `results/` as saved evidence. For new execution or rendering, supply a new
scratch output directory; the [designs and reproduction guide](DESIGNS_AND_RESULTS.md)
lists the current protocols. The [codebook](CODEBOOK.md) defines targets, arrays,
estimator keys and uncertainty scales.

Superseded runs, pilot outputs, the old generic-ridge comparison, product-weight
and policy studies, and the Thompson prototype are removed from the checkout.
Their source modules remain available for scientific reference, while original
outputs and detailed execution history are recoverable from Git commit
`7a67f507`. They are not current manuscript result sources.
