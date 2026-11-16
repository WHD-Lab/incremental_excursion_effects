# Paper-to-code guide

Use this guide to find the implementation and saved evidence for a result in the
[paper](main.pdf) or [supplement](supplement.pdf). For installation and runnable
examples, start with [REPRODUCING.md](REPRODUCING.md).

Follow each result along this route: **paper claim → scientific target → study
adapter → shared estimator → tests → saved output**. Start with the current
main manuscript and supplement, then use the map below. Background drafts are
indexed separately in [background/](background/README.md).

## Paper to code map

Use section titles and LaTeX labels when navigating: section numbers can change
as the manuscript is edited. Saved paths below are under [results/](results/README.md).

| Paper component and label | Entry point and implementation | Saved evidence | Tests to read |
| --- | --- | --- | --- |
| Main efficiency study, `sec:sim-estimators`, and supplement benchmarks, `app:efficiency-benchmarks` | [benchmark_efficiency_ladder.py](simulation_study/benchmark_efficiency_ladder.py) → [efficiency_ladder_estimation.py](simulation_study/efficiency_ladder_estimation.py); exact reference in [efficiency_ladder_design.py](simulation_study/efficiency_ladder_design.py) | [efficiency_ladder/](results/simulations/efficiency_ladder/), [efficiency_design/](results/simulations/efficiency_design/) | [design](tests/test_efficiency_ladder_design.py), [estimation](tests/test_efficiency_ladder_estimation.py), [benchmark](tests/test_efficiency_ladder_benchmark.py) |
| Main LowSalt4Life estimates, the prior-engagement figure, and supplemental C/F comparisons, `sec:lowsalt-application` | [compare_pooled.py](application_lowsalt4life/compare_pooled.py) → [efficiency_comparison.py](application_lowsalt4life/efficiency_comparison.py) → [render_pooled.py](application_lowsalt4life/render_pooled.py) | [pooled/](results/application/pooled/) | [efficiency comparison](tests/test_lowsalt4life_efficiency_comparison.py), [same-fit curves](tests/test_lowsalt4life_pooled_curves.py), [rendering](tests/test_lowsalt4life_pooled_rendering.py), [CLI](tests/test_lowsalt4life_pooled_cli.py) |
| Activation-policy results, `app:lowsalt-activation` | [analyze_activation_policy.py](application_lowsalt4life/analyze_activation_policy.py) → [policy_activation.py](application_lowsalt4life/policy_activation.py), [policy_optimization.py](application_lowsalt4life/policy_optimization.py) | [activation_policy/](results/application/activation_policy/) | [activation](tests/test_lowsalt4life_policy_activation.py), [CLI](tests/test_lowsalt4life_activation_cli.py), [optimization](tests/test_lowsalt4life_policy.py) |
| Supplement motivating personalized-policy example, `app:sim-motivation` | [simulate_future_path_motivation.py](aim1_simulation_example/simulate_future_path_motivation.py) | [future_path/](results/simulations/future_path/) | [test_motivation_provenance.py](tests/test_motivation_provenance.py) |
| Supplement binary-outcome estimator comparison, `app:sim-estimators` | [section72_structured_comparison.py](simulation_study/section72_structured_comparison.py), with DGP and ordinary estimators in [section72_73_common.py](simulation_study/section72_73_common.py) | [estimator_comparison/](results/simulations/estimator_comparison/) | [test_section72_structured_comparison.py](tests/test_section72_structured_comparison.py), [test_crossfit_pipeline.py](tests/test_crossfit_pipeline.py) |
| Supplement richer histories and signed directions, `app:sim-longer` | [simulate_section73_long_horizon.py](simulation_study/simulate_section73_long_horizon.py); display from [render_section73_augmented.py](simulation_study/render_section73_augmented.py) | [signed_directions/](results/simulations/signed_directions/) | [test_crossfit_pipeline.py](tests/test_crossfit_pipeline.py), [test_section73_provenance.py](tests/test_section73_provenance.py) |
| Supplement backward-fit sensitivity diagnostics | [compare_recursive.py](application_lowsalt4life/compare_recursive.py) → [recursive_comparison.py](application_lowsalt4life/recursive_comparison.py) | [recursive_sensitivity/](results/application/recursive_sensitivity/) contains an approved diagnostic subset | [comparison](tests/test_lowsalt4life_recursive_comparison.py), [rendering](tests/test_lowsalt4life_recursive_rendering.py), [CLI](tests/test_lowsalt4life_recursive_cli.py) |
| Earlier exploratory personalized-arm findings, `app:lowsalt-adaptive-exploratory` | Historical [analysis.py](application_lowsalt4life/analysis.py) and frozen [reproduce_paper.py](application_lowsalt4life/reproduce_paper.py) replay | Historical aggregates linked at their pinned Git commit in the supplement | [replication verification](tests/test_lowsalt4life_replication_verification.py), [replication pipeline](tests/test_lowsalt4life_replication_pipeline.py) |

The [simulation inventory](simulation_study/manifest.json) identifies the five
current families and their settings. The [codebook](simulation_study/CODEBOOK.md)
defines their scientific targets and estimator keys; the
[reproduction guide](simulation_study/DESIGNS_AND_RESULTS.md) supplies commands.
For the current application, use
[RUN_ANALYSES.md](application_lowsalt4life/RUN_ANALYSES.md).

## Review the scientific target first

For each row in the map, check these items against its manuscript description:

- Utility, direction, excursion start, horizon, and eligible population are
  explicit. Check remaining versus full-horizon averages, discounted weights,
  and terminal outcomes separately.
- Reward weights are applied exactly once. Fixed-horizon tails keep the
  original utility weights rather than renormalizing at every decision.
- Outcome signs and reporting units agree. Current pooled SBP uses
  `(baseline_sbp - last_sbp)/10`; positive values favor lower final SBP.
  Historical fitted SBP residualization belongs to historical replay.
- Predictors and directions use preassignment information. Calendar dates alone
  cannot verify the application's source-order and previous-outcome-availability
  assumptions.
- A realized future observation count changes what is predictable. The current
  pooled engagement estimator uses complete utility; generic predictable-prefix
  tail removal is not justified merely because a similar fixed-horizon identity
  holds in a simulation.

## Review the shared numerical implementation

The [shared guide](incremental_effects/README.md) describes API contracts and
intentional adapter differences. Read the three implementation files in order:

1. [continuation.py](incremental_effects/continuation.py): backward Q fitting,
   derivative-response routing, prediction order, penalties, and singular-system
   fallbacks. Q and F must remain inside the outer training fold; pooled F
   responses and calibration also need their declared inner-held-out fits.
2. [scores.py](incremental_effects/scores.py): direct and augmented contributions,
   utility weights, the strictly preceding direction-weighted score used by C,
   and the F contrast. Control helpers return positive controls that callers
   subtract once. C has no extra current-direction multiplier.
3. [inference.py](incremental_effects/inference.py): participant SEs, sample
   covariance of contributions, covariance of the mean, and interval cutoffs.
   Covariance of the mean divides contribution covariance by n once.

Read the corresponding challenging tests rather than relying only on a smoke
run: [exact finite-state identities](tests/test_efficiency_finite_state.py),
[held-out perturbation checks](tests/test_section72_structured_comparison.py),
[nested calibration isolation](tests/test_prefix_control.py),
[core array/regression contracts](tests/test_incremental_effects_core.py), and
[covariance scales and contrasts](tests/test_shared_inference.py).

Then check the adapters. Participant folds cover complete trajectories, including
preprocessing. Matched tail/C/C+F comparisons reuse the same Q fits. Overlapping
application starts and future pairs aggregate within participant before inference.
For a phase ratio, inspect both numerator and start count; zero-start participants
remain in the declared cohort, with influence values
`(X_i - theta*M_i)/mean(M)`. Policy optimization requires the full joint
covariance of the mean.

## Trace reported numbers to saved evidence

- Follow each active LaTeX input in `main.tex` and `supplement.tex` to the
  corresponding saved output. Table and figure cells for the pooled application
  are indexed under `results/application/pooled/paper/`.
- Check manually entered table cells and numerical prose separately, especially
  [efficiency_benchmarks.tex](efficiency_benchmarks.tex). Artifact hashes verify
  saved files, not every number copied into a manuscript.
- Distinguish participant uncertainty, Monte Carlo spread, and Monte Carlo
  uncertainty for paired comparisons. The motivation example's displayed bands
  use Monte Carlo SD, not the SE of its Monte Carlo mean.
- Review coverage alongside variance reductions. Fixed-start marginal efficiency
  does not automatically transfer to a conditional target or the application's
  random-count phase ratio. Post-start C/F alone do not establish its full
  efficiency bound.
- Current pooled private-data runs check four marginal/paired reference CSVs
  against the immutable approved reference before releasing their completed
  review bundle. Synthetic checks validate implementation, not private estimates.
- Historical exploratory results retain their tail-target, SBP-adjustment, and
  pooled-adaptation qualifications. A local policy lower bound concerns the
  first-order change; it is not a general finite-policy improvement guarantee.

## Run the public validation checks

From the repository root, using Python 3.11 or newer:

```bash
uv sync --locked
uv run --locked python -m pytest
uv run --locked python results/verify.py
uv run --locked python -m simulation_study.manifest --check
git diff --check
```

The verifier should report 154 matching artifacts across eight saved result sets;
the simulation check should report five families. These commands do not rerun
the full Monte Carlo studies or access private data. New public experiment and
render outputs belong in a fresh ignored `scratch/` directory.

Current code and the locked environment support development. Generation-time
reproduction uses the saved source snapshot, settings, and runtime under
`results/provenance/simulation_20261027/`. Historical application replay requires
a Git checkout containing its pinned source commit; a source ZIP alone cannot
supply that history. Frozen provenance paths describe their original execution
locations and should not be rewritten to look like current commands.

An authorized analyst performs private application replication in a separate
local terminal, with input/output outside the repository and AI workspace. Do
not upload, preview, or process participant records or participant-level derived
quantities in an AI session. Only locally reviewed aggregate outputs are shared.

If manuscript sources change, rebuild both documents twice as described in the
[reproduction guide](REPRODUCING.md#build-the-manuscript), check references/citations and
table/figure placement, and record that build's sources and outputs.

## What is outside this review route

The [background index](background/README.md) holds separate future projects,
earlier derivations, and literature. The [talk](talks/README.md) is an active
presentation with its own illustrative calculations and build process.

Some older simulation and application modules remain in their existing paths
because current adapters and compatibility tests import shared helpers from
them. In particular, the historical generic-ridge comparator in
`section72_73_common.py` is different from the current structured six-method
comparison. Module age or an old section number is not a safe deletion rule.

For previous audit evidence, see
[CODE_REVIEW_20261102.md](project_status/CODE_REVIEW_20261102.md). Current check
results and outstanding work belong in
[CURRENT_STATUS.md](project_status/CURRENT_STATUS.md); older session chronology
is retained under `project_status/history/`.
