# Simulation Study

This folder holds the paper-facing simulation code for Sections 7.2, 7.3, and 7.4.

## Files

- `section72_73_common.py`
  Shared simulation engine, exact recursion for the target parameter, and estimator code.
- `simulate_section72_estimators.py`
  Finite-sample comparison for the direct and augmented estimators in the baseline Section 7.2 setting.
- `simulate_section73_long_horizon.py`
  Signed-direction simulation for Section 7.3 with three binary state variables and two state-dependent directional targets.
- `simulate_section74_pessimistic_policy_improvement.py`
  Pessimistic natural-gradient policy-improvement simulation for Section 7.4.
- `section74_policy.py`
  Policy features, finite log-odds tilts, chi-square cutoffs, trust-region
  updates, and deterministic pessimistic update math used by Section 7.4.
- `section74_evaluation.py`
  Exact value/gradient recursion, gradient pseudo-outcomes, empirical policy
  metric, and treatment-probability shift summaries used by Section 7.4.
- `simulate_appendix_utilities_tilts.py`
  Exact finite-state appendix calculations for long-run utilities, representative
  max-normalized directions, finite tilts, and derivative finite-difference
  checks.
- `simulate_product_weight_variance.py`
  Standalone PR4 diagnostic comparing own-target bias and variance for raw and
  martingale-control product-weight estimators of a stochastic boundary-policy
  value against the variance of the signed local-derivative estimator with tail
  regressions as the long-term average horizon increases.

## Design goals

- Section 7.2:
  Compare the direct score estimator with augmented estimators under a data-generating mechanism aligned with the paper's target parameter.
- Section 7.3:
  Study signed state-dependent reallocations beyond the variables used by the policy. The policy depends only on `S1`; `g_s2=2*S2-1` indexes a genuine omitted heterogeneity state and `g_s3=2*S3-1` indexes a null state.
- Section 7.4:
  Compare no update, oracle trust-region, plug-in natural-gradient, and pessimistic lower-confidence-bound policy updates in both a non-null policy-gradient scenario and an exact null-gradient scenario. The null scenario keeps the same randomized policy and utility but removes action effects from the reward and transition mechanisms. The pessimistic update uses the exact chi-square cutoff and a deterministic ellipsoid-projection optimizer.

## Run

From the project root:

```bash
uv run python simulation_study/simulate_section72_estimators.py --r 1000 --n 300 --folds 5 --seed 20260511 --out simulation_study/output/section72_final
uv run python simulation_study/simulate_section73_long_horizon.py --r 1000 --n 300 --folds 5 --seed 20260511 --out simulation_study/output/section73_final
uv run python simulation_study/simulate_section74_pessimistic_policy_improvement.py --r 1000 --n-grid 300,100,50 --folds 5 --scenarios nonnull,null --seed 20260601 --c-grid 0.002,0.005,0.01,0.02,0.05 --main-c 0.01 --out simulation_study/output/section74_final --optimizer-tol 1e-10
uv run python simulation_study/simulate_appendix_utilities_tilts.py --out simulation_study/output/appendix_tilts
uv run python simulation_study/simulate_product_weight_variance.py --horizons 5,10,25,50,100 --r 1000 --n 300 --folds 5 --seed 20260702 --out simulation_study/output/product_weight_variance
```

All scripts write CSV outputs into subfolders under `simulation_study/output/`.

The outputs include:

- `*_truth.csv`
  The exact target value computed from the discrete-state recursion.
- `*_replicates.csv`
  Replicate-level estimates, standard errors, and coverage indicators.
- `*_summary.csv`
  Monte Carlo summaries by estimator.
- `*_summary.tex`
  Generated manuscript table.
- `*_full_grid_summary.tex`
  Generated appendix table when the manuscript reports a compact representative grid point.
- `*_caption.tex`
  Generated manuscript caption tied to the run settings.
- `run_manifest.json`
  Seed, command, run settings, scientific target, runtime versions, script hash,
  and hashes of every paper-facing output.

The appendix utility/tilt script is deterministic rather than Monte Carlo. It
writes utility summaries, direction summaries, horizon/start checks, finite
value curves, generated manuscript tables, and a run manifest. It raises an
error if the maximum absolute discrepancy between the analytic derivative and
the symmetric finite difference exceeds `5e-8`.

The product-weight variance diagnostic is intentionally separate from the main
paper simulations. It uses a support-respecting stochastic boundary policy based
on the latent state and reports own-target bias, Monte Carlo variance, exact raw
product-weight variance, product-weight effective sample size, and variance
ratios relative to the derivative estimator with tail regressions. See
`simulation_study/product_weight_variance/README.md` for the exact estimands,
martingale control-variate construction, and diagnostics.

The feasible augmented estimators use individual-level cross-fitting. For each
fold, every continuation regression and every pseudo-response in the backward
recursion is fitted using the training individuals only; the resulting
pseudo-outcomes are evaluated on the held-out individuals. The oracle rows are
benchmarks and do not use estimated nuisance regressions.

Section 7.4 applies the same five-fold continuation-regression recursion to each
coordinate of the policy gradient. Its oracle-tail rows are nuisance-estimation
benchmarks in the CSV output; the generated manuscript table reports the full
trust-region radius grid for the primary feasible-tail analysis, including the
mean lower confidence bound, confidence-ellipsoid coverage, and treatment-
probability shifts.
