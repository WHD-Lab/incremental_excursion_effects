# Future-Path Incremental Excursion Effects

Code and reproducibility materials for **Future-Path Incremental Excursion
Effects in Sequentially Randomized Trials**, by Walter Dempsey and Edward Kennedy.

[Read the paper](main.pdf) · [Read the supplement](supplement.pdf) ·
[Paper-to-code guide](REVIEW_GUIDE.md) · [Reproduction instructions](REPRODUCING.md)

This repository contains the estimators, simulation designs, LowSalt4Life 2
analysis code, and saved results used in the paper. The Python code estimates
local changes in downstream outcomes when future treatment probabilities are
tilted away from the trial policy.

## Start here

| I want to… | Start with | Main source files |
| --- | --- | --- |
| Understand or reuse the estimators | [Shared estimation guide](incremental_effects/README.md) | [Continuation fitting](incremental_effects/continuation.py), [scores and controls](incremental_effects/scores.py), [inference](incremental_effects/inference.py) |
| Run the paper's simulations | [Simulation guide](simulation_study/README.md) and [full run commands](simulation_study/DESIGNS_AND_RESULTS.md) | [Main efficiency experiment](simulation_study/benchmark_efficiency_ladder.py), [estimator implementation](simulation_study/efficiency_ladder_estimation.py) |
| Find the LowSalt4Life analysis code | [Application guide](application_lowsalt4life/README.md) and [run instructions](application_lowsalt4life/RUN_ANALYSES.md) | [Main analysis](application_lowsalt4life/compare_pooled.py), [estimation](application_lowsalt4life/efficiency_comparison.py), [policy updates](application_lowsalt4life/analyze_activation_policy.py) |
| Find the data behind a table or figure | [Saved-results index](results/README.md) | [Simulation outputs](results/simulations/), [reviewed application aggregates](results/application/) |
| Match a paper result to its implementation | [Paper-to-code guide](REVIEW_GUIDE.md#paper-to-code-map) | Entry points, saved evidence, and tests for each paper component |

The main **Simulation Study** is the continuous-outcome efficiency experiment.
The motivating example, binary-outcome estimator comparison, and signed-direction
experiment are in the supplement. Historical filenames containing `section72`
or `section73` retain their original names; they are not current section numbers.

## Install and check the repository

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run:

```bash
git clone https://github.com/WHD-Lab/incremental_excursion_effects.git
cd incremental_excursion_effects
uv sync --locked
uv run --locked python results/verify.py
uv run --locked python -m simulation_study.manifest --check
uv run --locked python -m pytest
```

The repository selects Python 3.12 and pins dependencies in [uv.lock](uv.lock).
Use a full clone: historical replication tests read pinned Git commits.
The checks verify the saved artifacts, the five simulation/design families, and
the implementation using public and synthetic inputs. They do not rerun the full
Monte Carlo experiments or reproduce estimates from private trial records.

For a small simulation, a synthetic application example, full-run instructions,
and manuscript builds, follow [REPRODUCING.md](REPRODUCING.md). New public outputs
go in ignored `scratch/` directories; the reviewed results stay in `results/`.

## Data and reproducibility

All simulation code and saved simulation results are included. Generation-time
source snapshots, settings, and runtime records accompany the results; the
current code also contains later maintenance fixes. The
[reproduction guide](REPRODUCING.md#reproduce-the-paper-results) explains this distinction.

LowSalt4Life participant data are restricted and are not included. You can read
all analysis code, inspect the reviewed aggregate results, and run the public
synthetic example. Reproducing trial estimates requires authorized access to the
original data and the [analyst workflow](application_lowsalt4life/RUN_ANALYSES.md).
The small synthetic fixture checks the interface and is not a replacement for
the trial data. See the paper's Data Availability statement for the study's
data-access information.

## Repository layout

| Location | Contents |
| --- | --- |
| [incremental_effects/](incremental_effects/README.md) | Shared numerical fitting, score arithmetic, and participant-level inference |
| [simulation_study/](simulation_study/README.md) | Simulation generators, estimators, design code, and experiment commands |
| [aim1_simulation_example/](aim1_simulation_example/README.md) | Supplementary motivating future-path example |
| [application_lowsalt4life/](application_lowsalt4life/README.md) | Trial analysis, policy updates, sensitivity analyses, and synthetic fixture |
| [results/](results/README.md) | Saved paper results, manifests, and provenance |
| [tests/](tests/) | Estimator identities, cross-fitting, analysis workflows, and reproducibility checks |
| [main.tex](main.tex), [supplement.tex](supplement.tex) | Manuscript sources; [efficiency_benchmarks.tex](efficiency_benchmarks.tex) supplies supplement benchmarks |

[Presentations](talks/README.md), [background and earlier drafts](background/README.md),
and [maintainer records](project_status/README.md) have separate indexes. They are
optional reading and are not prerequisites for running the paper code.

## Citation and license

Please cite the paper when using these methods or results:

> Walter Dempsey and Edward Kennedy. *Future-Path Incremental Excursion Effects
> in Sequentially Randomized Trials.*

[CITATION.cff](CITATION.cff) provides machine-readable citation metadata.
Code is provided under the [MIT license](LICENSE).
