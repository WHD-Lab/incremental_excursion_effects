# Pessimistic Policy-Improvement Simulations

This subfolder records the intended structure for the Section 7.4 simulations
on pessimistic natural-gradient policy improvement. The goal is to keep the LCB
method as a reusable layer while reporting two operating-characteristic
scenarios: a non-null baseline policy-gradient scenario and an exact
null-gradient stress test.

## Manuscript Link

The math lives in `main_biometrika.tex`:

- Section 4.3 defines the linear log-odds policy class, the gradient `Gamma_t`, the local metric `M_t`, and the trust region `eta' M_t eta <= c`.
- Section 5.4 defines `Gamma_hat`, `M_hat`, `Sigma_hat`, the plug-in natural-gradient update, the pessimistic LCB, the deterministic optimizer, and the recommendation rule.
- Section 7.4 describes the simulation operating characteristics.
- The proof of Theorem 5.5 gives the vector asymptotics, LCB derivation, and high-confidence local improvement argument.

## Shared LCB Layer

The LCB layer should be independent of the data-generating mechanism. Each simulation only needs to provide the observed data, exact recursion hooks, and policy features.

Implemented helper functions:

```python
policy_features(states, time_idx, cfg) -> np.ndarray
estimate_gradient(data, folds, cfg) -> Gamma_hat, Sigma_hat
estimate_metric(data, cfg) -> M_hat
exact_gradient_metric(exact, cfg) -> Gamma_true, M_true
trust_region_update(Gamma, M, c) -> eta
lcb_linear(eta, Gamma_hat, Sigma_hat, n, chi_sq) -> float
pessimistic_update(Gamma_hat, M_hat, Sigma_hat, n, chi_sq, c, optimizer_tol) -> eta, lcb
value_under_eta(eta, exact, cfg) -> float
probability_shift_stats(eta, data, cfg) -> dict
summarize_policy_replicates(records) -> rows
```

The reusable policy-geometry layer is in `simulation_study/section74_policy.py`.
Exact value evaluation, gradient pseudo-outcomes, and probability-shift
summaries live in `simulation_study/section74_evaluation.py`. The Monte Carlo
experiment and artifact adapter remain in
`simulation_study/simulate_section74_pessimistic_policy_improvement.py`. The
primary gradient estimate uses the complete continuation-regression recursion
with individual-level cross-fitting; the oracle-tail estimate is retained only
as a benchmark.

## Metric Formulas

For each replicate and trust-region radius `c`, save:

- `Gamma_hat`: estimated vector gradient.
- `Sigma_hat`: covariance of the vector gradient pseudo-outcomes.
- `M_hat`: empirical randomized-design metric.
- `Gamma_true`: exact gradient from recursion.
- `M_true`: exact metric from recursion.
- `eta_method`: proposed update for each method.
- `V0`: exact value of the behavior policy.
- `V_eta`: exact value under the proposed tilted policy.

Then compute:

```text
recommend = LCB(eta_hat) > 0

positive_linear_improvement = eta_hat' Gamma_true > 0

bad_recommendation = recommend and eta_hat' Gamma_true <= 0

finite_value_gain = V(eta_hat) - V0

oracle_regret = oracle_linear_gain - eta_hat' Gamma_true

ellipsoid_coverage =
  n (Gamma_true - Gamma_hat)' Sigma_hat^{-1} (Gamma_true - Gamma_hat)
    <= chi2_{d, 1-alpha}

probability_shift =
  abs(expit(logit(p) + f' eta_hat) - p)
```

Probability-shift reporting should include mean, median, 90th percentile, maximum, and any clipping fraction if clipping is used.
The confidence cutoff is the exact chi-square quantile, computed by numerical
inversion of the chi-square CDF. The pessimistic update is solved
deterministically by whitening the trust-region metric and projecting the
whitened gradient onto the covariance-induced ellipsoid; the scalar KKT equation
is solved to the prespecified optimizer tolerance.

## Simulation Stages

### Stage 1: Non-null baseline DGP

Use `section72_73_common.py` and `baseline_config()` to isolate the policy-improvement machinery in a controlled setting. This stage compares:

- `no_update`
- `oracle`
- `plugin_ng`
- `pessimistic_lcb`

The plug-in and pessimistic rules are each evaluated with both feasible
cross-fitted and oracle-tail gradient pseudo-outcomes.

Primary questions:

- Does the confidence ellipsoid cover the true gradient?
- How often does each method recommend an update with nonpositive true linearized improvement?
- How much finite value gain is achieved relative to the behavior policy?
- How conservative is the LCB rule compared with the plug-in natural-gradient update?
- How large are the induced treatment-probability shifts?

### Stage 2: Exact null-gradient DGP

Use `null_gradient_config()` to keep the same randomized policy and long-run
utility as the baseline setting while removing action effects from both the
reward and state-transition mechanisms. The exact recursion should return
`Gamma_true = 0`. This stage is a direct false-recommendation stress test:
the plug-in natural-gradient rule always moves on noise, while the pessimistic
LCB rule should recommend only when the estimated gradient is large enough to
escape the confidence ellipsoid around zero.

Primary questions:

- Is the exact policy-gradient vector numerically zero?
- Is the pessimistic bad-recommendation rate far below the plug-in rate?
- Is the pessimistic rate consistent with the confidence-ellipsoid coverage, up to finite-sample nuisance-estimation error?

### Deferred: Section 7.3 richer DGP

Reuse the same LCB layer, but use the Section 7.3 state process and treatment assignment. This tests the method when the policy-feature class may omit scientifically meaningful moderators.

Primary questions:

- Does the LCB rule remain conservative in a richer history setting?
- Does the plug-in update move in unstable directions when omitted moderators matter?
- Does the pessimistic method abstain more often when the policy-feature class is under-specified?
- How do value gain and probability shifts compare with Stage 1?

## Output Convention

The authoritative run uses:

```text
simulation_study/output/section74_final/section74_truth.csv
simulation_study/output/section74_final/section74_replicates.csv
simulation_study/output/section74_final/section74_summary.csv
simulation_study/output/section74_final/section74_summary.tex
simulation_study/output/section74_final/section74_full_grid_summary.tex
simulation_study/output/section74_final/section74_caption.tex
simulation_study/output/section74_final/run_manifest.json
```

If Stage 2 becomes a separate run, use either a `scenario` column or a separate folder such as:

```text
simulation_study/output/section74_richer/
```

## Implementation Notes

- Keep policy features history-only. Do not include current action in `f`.
- Keep the LCB machinery vectorized and DGP-agnostic.
- Prefer exact discrete-state recursion for `Gamma_true`, `M_true`, and `V(eta)` whenever the state space is small enough.
- Use the augmented tail pseudo-outcome for the main estimator, with direct-score estimates as an optional benchmark.
- Treat `c` as a policy-change budget, not a tuned hyperparameter. Report results over a small prespecified grid.
- Do not use random directional search for the pessimistic rule; use the deterministic optimizer and record its tolerance.
