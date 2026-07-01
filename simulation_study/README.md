# Simulation Study

This folder holds the paper-facing simulation code for Sections 7.2, 7.3, and 7.4.

## Files

- `section72_73_common.py`
  Shared simulation engine, exact recursion for the target parameter, and estimator code.
- `simulate_section72_estimators.py`
  Finite-sample comparison for the direct and augmented estimators in the baseline Section 7.2 setting.
- `simulate_section73_long_horizon.py`
  Omitted-moderator simulation for Section 7.3 with three binary state variables and two directional targets.
- `simulate_section74_pessimistic_policy_improvement.py`
  Pessimistic natural-gradient policy-improvement simulation for Section 7.4.

## Design goals

- Section 7.2:
  Compare the direct score estimator with augmented estimators under a data-generating mechanism aligned with the paper's target parameter.
- Section 7.3:
  Study omitted incremental moderators beyond the variables used by the policy. The policy depends only on `S1`, while the directional targets depend on `S2` and `S3`.
- Section 7.4:
  Compare no update, oracle trust-region, plug-in natural-gradient, and pessimistic lower-confidence-bound policy updates.

## Run

From the project root:

```bash
python3 simulation_study/simulate_section72_estimators.py --r 1000 --n 300 --folds 5 --seed 20260511 --out simulation_study/output/section72_final
python3 simulation_study/simulate_section73_long_horizon.py --r 1000 --n 300 --folds 5 --seed 20260511 --out simulation_study/output/section73_final
python3 simulation_study/simulate_section74_pessimistic_policy_improvement.py --r 200 --n-grid 300,100,50 --folds 5 --seed 20260601 --c-grid 0.002,0.005,0.01,0.02,0.05 --out simulation_study/output/section74_final
```

All three scripts write CSV outputs into subfolders under `simulation_study/output/`.

The outputs include:

- `*_truth.csv`
  The exact target value computed from the discrete-state recursion.
- `*_replicates.csv`
  Replicate-level estimates, standard errors, and coverage indicators.
- `*_summary.csv`
  Monte Carlo summaries by estimator.
- `*_summary.tex`
  Generated manuscript table.
- `*_caption.tex`
  Generated manuscript caption tied to the run settings.
- `run_manifest.json`
  Seed, command, run settings, scientific target, runtime versions, script hash,
  and hashes of every paper-facing output.

The feasible augmented estimators use individual-level cross-fitting. For each
fold, every continuation regression and every pseudo-response in the backward
recursion is fitted using the training individuals only; the resulting
pseudo-outcomes are evaluated on the held-out individuals. The oracle rows are
benchmarks and do not use estimated nuisance regressions.

Section 7.4 applies the same five-fold continuation-regression recursion to each
coordinate of the policy gradient. Its oracle-tail rows are nuisance-estimation
benchmarks; the feasible-tail rows are the primary implementable analysis.
