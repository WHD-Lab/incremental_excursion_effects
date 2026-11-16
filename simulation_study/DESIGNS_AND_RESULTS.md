# Simulation designs and reproduction

The retained results are an unchanged subset of the verified October 27, 2026
run. For installation and a small public example, see
[REPRODUCING.md](../REPRODUCING.md). The [inventory](manifest.json)
and [results index](../results/manifest.json) identify the five current families;
the [codebook](CODEBOOK.md) defines each target and estimator.

## Recorded designs

| Family | Design and execution settings |
| --- | --- |
| Future-path illustration | n=300, T=100, 1,000 replicates; seed 20260630; common and personalized directions |
| Estimator comparison | n=300, T=100, 1,000 replicates; seed 20260511; five participant folds; six methods |
| Signed directions | n=300, T=100, 1,000 replicates; seed 20260511; five participant folds; two directions and three methods |
| Efficiency ladder | Three regimes at n=100 and 300, T=40, start=21; 1,000 replicates/cell; seed 20261021; five outer and three inner folds; eight methods |
| Exact efficiency design | Analytic population moments for the ladder; no sampled datasets |

The supplement's motivating example averages exact conditional derivatives over
simulated histories. Its displayed bands are mean plus/minus 1.96 Monte Carlo SD.
The baseline estimator and signed-direction experiments evaluate fitted estimators
with participant-level cross-fitting. The baseline tail/C/C+F methods share one
ordinary Q fit per training split. Signed directions share Q fits and use exact
design standardization constants. The efficiency ladder is the main paper's
Simulation Study; exact-design details also appear in the supplement.

## Efficiency findings and limits

The ladder has three regimes: little variance remains beyond tail; C captures
the useful gain with F=0; and F matters because treatment changes later treatment
usefulness. Its six cells completed with 6,000 datasets, zero failed jobs and
48,000 method rows.

| Setting | n | C reduction relative to tail | F reduction relative to C |
| --- | ---: | ---: | ---: |
| Little left beyond tail | 100 | -2.4% | -0.02% |
| Little left beyond tail | 300 | 1.0% | 0.00% |
| C captures the useful gain | 100 | 18.1% | -0.05% |
| C captures the useful gain | 300 | 15.7% | 0.07% |
| Future-score term matters | 100 | 40.1% | 8.7% |
| Future-score term matters | 300 | 47.6% | 13.1% |

These are sampling-variance reductions with different denominators; they must
not be added. Full paired uncertainty intervals and secondary comparisons are
in [paired_comparisons.csv](../results/simulations/efficiency_ladder/paired_comparisons.csv).
In the F regime, tail/C/full-F 95% coverage is 92.9/93.4/93.6% at n=100 and
92.4/94.8/95.3% at n=300. Keep this finite-sample inference caveat alongside the
variance findings. Pre-start F gains apply to this fixed-start marginal target,
not automatically to a conditional moderator or a pooled random-count ratio.

## Reproduce without replacing retained evidence

For generation-time reproduction, use the preserved
[source snapshot and environment](../results/provenance/simulation_20261027/).
Current source has subsequent reviewed fixes and documentation changes. Native
manifests retain exact settings and source hashes from generation; original
output paths within those records are historical.

The following commands show the current entry points and recorded protocols.
Run from the repository root with the locked environment. Supply a new scratch
directory, never a retained `results/` directory. Set `OPENBLAS_NUM_THREADS`,
`OMP_NUM_THREADS` and `MKL_NUM_THREADS` to 1 when matching the recorded runtime.

```bash
uv run --locked python -m aim1_simulation_example.simulate_future_path_motivation --n 300 --t 100 --r 1000 --seed 20260630 --out scratch/future_path
uv run --locked python -m simulation_study.section72_structured_comparison --n 300 --r 1000 --seed 20260511 --folds 5 --workers 1 --out scratch/estimator_comparison
uv run --locked python -m simulation_study.simulate_section73_long_horizon --n 300 --r 1000 --seed 20260511 --folds 5 --out scratch/signed_directions
uv run --locked python -m simulation_study.benchmark_efficiency_ladder --run --r 1000 --seed 20261021 --out scratch/efficiency_ladder
uv run --locked python -m simulation_study.export_efficiency_design --out scratch/efficiency_design
```

Without `--run`, the ladder command prints a read-only plan. The exact-design
exporter takes a new directory and computes the six design rows at ρ = 0.98
and all 18 rows of the persistence comparison. It writes `oracle_design.csv`,
`rho_design_comparison.csv`, and a fresh `design_record.json` with the source
and table hashes. The numerical reference is the [retained exact design](../results/simulations/efficiency_design/).
The [original exporter and baseline layout](https://github.com/WHD-Lab/incremental_excursion_effects/tree/7a67f50774a045d541799b078f800b0c53c7bc61/simulation_study/output)
are available for historical replay.

The signed-direction simulation requires at least two replicates for its
Monte Carlo variance estimates. Start a fresh run in a new output directory.
To assemble its supplement display from saved aggregates, run:

```bash
uv run --locked python -m simulation_study.render_section73_augmented --out scratch/signed_directions_render
```

## Retained provenance and removed history

Each current family retains its native manifest, numerical outputs and
supporting diagnostics. The original source archive/index, runtime record and
selected final execution/comparison reports are in
[`results/provenance/simulation_20261027/`](../results/provenance/simulation_20261027/).
The ladder retains its lossless compressed checkpoint. The separate
[cleanup verification](../results/provenance/cleanup_verification.json) records
relocation integrity; comparison reports describe historical baseline checks.

Superseded and interrupted runs, pilot/check directories, generic-ridge,
product-weight, retained-policy, other C benchmarks and Thompson results are
removed from this checkout. Their full execution history and outputs remain
recoverable at Git commit `7a67f507`. Their Python modules are retained for
reference and testing, and are not current paper result sources.
