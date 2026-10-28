# Shared estimation and inference

This package consumes observed arrays and known randomization probabilities.
It contains no simulation mechanism, oracle truth, or application data loader.
Independent participants occupy rows; decisions occupy the second dimension.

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

`scores.augmented_contributions` accepts complete utility or realized tail
utility and matching Q predictions. It returns one scalar/vector contribution
per participant. `past_score_control` uses the strictly preceding score sum;
`future_score_control` uses supplied predictable derivative contrasts. Utility
prefix removal requires predictability and retains original utility weights.

`inference.participant_summary` returns the mean, SE, contribution covariance,
and covariance of the mean. The latter divides by n; do not confuse these two
scales. `wald_interval` and `interval_covers` accept an explicit critical value,
so legacy 1.96 and exact-normal conventions stay reproducible. Policy ellipsoids
require their own simultaneous cutoff, using the shared contribution covariance.

Array validation cannot establish predictability, independent participants or
correct fold assignment. Those are caller obligations, tested separately from
the numerical score identities. Exact/oracle truth belongs outside this package.

The [simulation manifest](../simulation_study/manifest.json) lists each adapter
and the [codebook](../simulation_study/CODEBOOK.md) defines each scientific target.
