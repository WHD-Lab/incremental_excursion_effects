# Simulations

Start with the [manifest](manifest.json): all 13 families, their scientific
targets, data generators, estimation/inference engines, and saved results.

```bash
uv sync --locked
uv run --locked python -m simulation_study.manifest
uv run --locked python -m simulation_study.manifest --details
uv run --locked python -m simulation_study.manifest --check
```

These commands inspect the inventory; they do not run experiments.

## One estimation and inference core

```text
Study: observed histories, actions, known probabilities, utility, features, folds
  -> incremental_effects.continuation: ordinary and derivative regressions
  -> incremental_effects.scores: direct / augmented / C / F contributions
  -> incremental_effects.inference: participant SEs, covariance and intervals
  -> Study: comparisons against independent truth, tables and run manifest
```

The [shared package](../incremental_effects/README.md) imports no study code.
It receives arrays and feature callbacks; it has no access to simulation truth,
latent variables or a data generator. Each study owns its feature map and target.
The same backward fitter handles binary, continuous, noisy-history and signed
direction examples. Policy gradients use vector contributions and the same
participant covariance calculation. Thin historical adapters preserve old APIs.

| Shared module | Responsibility |
| --- | --- |
| [continuation.py](../incremental_effects/continuation.py) | OLS/ridge, backward recursion and participant cross-fitting |
| [scores.py](../incremental_effects/scores.py) | Direct/augmented scores, C/F controls, tail utilities and calibration |
| [inference.py](../incremental_effects/inference.py) | Scalar/vector means, SEs, both covariance scales and Wald intervals |

Exact-model illustrations and oracle truth calculations remain study-specific.
Finite-policy product weights estimate a different target; their product/control
construction is distinct, while their derivative comparator and SE use the core.
Monte Carlo bootstrap and log-delta comparison intervals keep their original
protocols. The retained one-step/Thompson prototype is explicitly historical.

## Saved results

The [verified October 27 rerun](output/refactor_20261027/README.md) contains all
13 families at full replicate counts, with fresh tables, figures, commands,
source snapshots and baseline comparisons. The manifest points to these results
and retains the original directories as explicit baseline fields.

The shared core is identical across all runs. A product-specific fold-order
repair restores the original seeded protocol; its regression test and numerical
residual diagnostics are documented in the result bundle. Current paper table
numbers reproduce; the historical null-oracle recommendation flag is corrected.
Original outputs and generation manifests remain unchanged.

## Validation and details

```bash
uv run --locked pytest
```

Tests cover exact score identities, arbitrary feature dimensions, signed/vector
directions, fold isolation, historical compatibility, inference, provenance and
the study inventory. See the [codebook](CODEBOOK.md) for scientific definitions
and the [detailed designs and results](DESIGNS_AND_RESULTS.md) for saved settings
and historical execution commands.
