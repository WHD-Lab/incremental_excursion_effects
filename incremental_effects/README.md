# Shared estimation and inference

This package consumes observed arrays and known randomization probabilities.
It contains no simulation mechanism, oracle truth, or application data loader.
Independent participants occupy rows; decisions occupy the second dimension.

## Where to start

Read [continuation.py](continuation.py) for nuisance fitting,
[scores.py](scores.py) for direct and augmented contributions and C/F controls,
and [inference.py](inference.py) for participant uncertainty. End-to-end callers
are mapped in the [simulation guide](../simulation_study/README.md) and
[application guide](../application_lowsalt4life/README.md#estimation-code-map).
Install the repository with the [reproduction instructions](../REPRODUCING.md).

## Code ownership

Change numerical fitting, score, or uncertainty calculations here, then check
the simulation and application adapters that use them. A study adapter owns its
scientific target, feature map, training rows, fold assignment and aggregation.
Sharing these primitives does not require different estimators to use the same
working model.

| Operation | Implementation | Callers and intentional differences |
| --- | --- | --- |
| OLS and ridge | `continuation.least_squares`, `ridge_regression`, `ridge_from_moments` | Simulations use dense arrays; pooled application fits sum cached training-participant moments. All use the same solvers. |
| Fixed-horizon backward fitting | `continuation.fit_continuation`, `predict_continuation`, `crossfit_continuation` | Simulation adapters provide features and rewards. Application `recursive_comparison` retains its variable-length, stop-aware response routing and calls the shared ridge solver. |
| Direct/augmented contributions and C/F controls | `scores` | Application pair adapters use one-stage arrays, then aggregate overlapping pairs and starts within participant before inference. Ragged history and ratio-control construction remain application-specific. |
| SE, covariance and pointwise intervals | `inference` | Application ratios first construct participant influence values; policy gradients retain their full joint covariance. |
| Scientific reporting and simultaneous policy optimization | Study/application adapters | Ratio denominators, small-sample suppression, confidence-set cutoffs, and optimizer constraints belong to the declared analysis protocol. |

`ridge_from_moments` accepts `X.T @ X` and `X.T @ y` formed from the same
training rows. It leaves the first coefficient unpenalized by default; the
caller must ensure it represents an intercept. The dense wrapper verifies the
intercept. The singular-system fallback is explicit: application fits use
least squares on the penalized normal equations, the product-weight diagnostic
uses a pseudoinverse, and historical dense simulation fits raise. Summation
order, penalties and these fallbacks are part of numerical reproducibility.

## Array and fitting contracts

| Input | Shape and contract |
| --- | --- |
| `states` | `(n,T,...)`: observed predecision history/features |
| `actions` | `(n,T)`: binary assignments |
| `probabilities` | Known probabilities strictly between 0 and 1, broadcastable to `(n,T)` |
| `rewards` | `(n,T)` or `(n,T,d)`: already weighted stage rewards |
| `terminal` | `(n,)` or `(n,d)`: optional terminal utility |
| `directions` | `(n,T)` or `(n,T,d)`: predictable scalar/vector tilt |
| `fold_ids` | `(n,)`: participant folds fixed independently of outcomes |
| `feature_fn` | `(states_at_time, actions_at_time, zero_based_time) -> design matrix` |

Use `continuation.crossfit_continuation` for out-of-fold ordinary predictions.
Use `fit_continuation` and `predict_continuation` for explicit training/evaluation
splits, including nested calibration. A derivative pass uses zero stage rewards
and post-fit additions `g*p*(1-p)*(Q1-Q0)` from the same ordinary training fit.
The caller must keep both passes inside the outer training fold. Optional fit
callbacks allow different regression implementations without changing scores.

Prediction tuples always have order `(observed_action, action_0, action_1)`.
`ContinuationFit.training_predictions` are in-sample. Only predictions on an
excluded participant fold are held out. Feature preprocessing must also be
fitted using the training participants. Never pass derivative additions learned
from the whole sample into `crossfit_continuation`; construct them separately
inside each outer training fold. Nested calibration and the pooled application's
F responses additionally use inner-held-out Q contrasts.

For fixed reward weights and a predictable discarded reward prefix, the
ordinary path is:

```python
from incremental_effects.continuation import crossfit_continuation
from incremental_effects.scores import augmented_contributions, tail_utilities
from incremental_effects.inference import participant_summary, wald_interval

# All arrays, the feature callback, weights and participant folds are supplied
# by the study adapter. rewards are weighted exactly once.
q_obs, q0, q1 = crossfit_continuation(
    states, actions, probabilities, fold_ids, feature_fn,
    rewards=outcomes * weights[None, :],
)
phi = augmented_contributions(
    actions, probabilities, tail_utilities(outcomes, weights),
    q_obs, q0, q1, directions,
)
summary = participant_summary(phi)
ci_low, ci_high = wald_interval(summary["mean"], summary["se"])
```

This example assumes a predictable removed prefix. A utility divided by a
realized future observation count does not generally satisfy that condition.
Use the application's pooled complete-utility adapter for that target.

## Scores and inference

`scores.augmented_contributions` accepts complete utility or realized tail
utility and matching Q predictions. It returns one scalar/vector contribution
per participant. `past_score_control` uses the strictly preceding score sum;
`future_score_control` uses supplied predictable derivative contrasts. Utility
prefix removal requires predictability and retains original utility weights.
Both control functions return a control with a positive sign: callers subtract
it once. C uses the earlier direction-weighted score, without an additional
current-direction factor.

`inference.participant_summary` returns the mean, SE, contribution covariance,
and covariance of the mean. The latter divides by n; do not confuse these two
scales. `wald_interval` and `interval_covers` accept an explicit critical value,
so legacy 1.96 and exact-normal conventions stay reproducible. Policy ellipsoids
require their own simultaneous cutoff and the covariance scale expected by
their optimizer; application policy optimization expects covariance of the mean.

Array validation cannot establish predictability, independent participants or
correct fold assignment. Those are caller obligations, tested separately from
the numerical score identities. Exact/oracle truth belongs outside this package.

## Validation and provenance

Run `uv run --locked pytest` from the repository root. Core tests cover scalar
and vector scores, regression parity and singular systems, exact identities,
covariance scales and fold isolation. Application tests also check that curves
reuse marginal Q/F fits, zero-start participants remain in ratio populations,
and paired differences use participant contributions before computing SEs.

New run manifests include source hashes for this package and the relevant
adapters. Frozen output directories and the historical application replay keep
the code identities used when they were produced; they are evidence, not
alternative current implementations. Source hashes alone do not establish
numerical replication; use the saved comparison and reference checks.

The [simulation manifest](../simulation_study/manifest.json) lists each adapter
and the [codebook](../simulation_study/CODEBOOK.md) defines each scientific target.
The [application guide](../application_lowsalt4life/README.md#estimation-code-map)
identifies its current and historical entry points.
