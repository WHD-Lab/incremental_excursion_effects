# Simulation codebook

This codebook describes the **five families retained for the current paper**.
Their existing October 27, 2026 results are under
[`results/simulations/`](../results/simulations/); the [manifest](manifest.json)
provides exact entry points, saved settings and provenance references. Cleanup
relocated these results without recomputation. Older study outputs and the
previous full codebook remain in Git history at `7a67f507`.

Fitted regressions, incremental scores and participant inference use
[`incremental_effects/`](../incremental_effects/README.md). Generators, exact
truths and feature choices stay in study adapters. Oracle illustrations are
separate from fitted-estimator experiments; historical `prefix` keys mean the
past-score correction C.

| Family | Saved design | Current directory |
| --- | --- | --- |
| Future-path illustration | n=300, T=100, R=1000, seed 20260630 | `results/simulations/future_path/` |
| Estimator comparison | n=300, T=100, R=1000, seed 20260511, 5 folds | `results/simulations/estimator_comparison/` |
| Signed directions | n=300, T=100, R=1000, seed 20260511, 5 folds | `results/simulations/signed_directions/` |
| Efficiency ladder | 3 regimes at n=100,300; R=1000/cell, seed 20261021; 5 outer/3 inner folds | `results/simulations/efficiency_ladder/` |
| Exact efficiency design | Analytic moments, no Monte Carlo draws | `results/simulations/efficiency_design/` |

## Shared notation and data conventions

| Symbol or field | Meaning |
| --- | --- |
| n | Number of independent participant trajectories, not decision rows |
| T | Number of decision times |
| R | Number of Monte Carlo replicates per analysis cell |
| H_k | Information observed before action k |
| A_k, p_k | Binary action and its known design probability |
| e_k | Centered action, A_k − p_k |
| g_k | Prespecified log-odds tilt direction |
| U | Study-specific utility; its definition must be read separately for each family |
| Q_k(a) | Ordinary continuation mean under action a |
| Delta Q_k | Q_k(1) − Q_k(0) |
| G_(k−1) | Accumulated tilted treatment score strictly before k, beginning at the excursion start |
| C | Past-score correction, formed from G_(k−1), Delta Q_k and e_k |
| F | Action contrast from the separate derivative-continuation regression |
| `prefix` in estimator keys | Historical name for C; not the removed past-utility component |

Paper time begins at 1; Python array columns begin at 0. Cross-fitting is by participant, with an entire trajectory assigned to one fold. Each participant's training fits exclude that participant's outcomes. The ordinary and derivative backward recursions must retain that separation at every stage.

The same array name `states` is reused for different scientific variables:

| Family | Columns supplied to estimators |
| --- | --- |
| Binary baseline | current binary state, lagged outcome, bounded burden |
| Signed-direction study | S1, S2, S3, lagged outcome, bounded burden |
| Efficiency ladder | one predecision continuous state at each time; terminal latent state is excluded from predictors |

## Supplement: Motivating Example

[Source and run documentation](../aim1_simulation_example/README.md) · [Saved manifest](../results/simulations/future_path/run_manifest.json)

Baseline type X is equally likely −1 or 1; initial state Z is Bernoulli(.5). Behavior treatment probability is .65 in state 0 and .35 in state 1. The immediate reward probability is .30+.05A in state 0 and .50+.18AX in state 1. The next-state probability is expit(−1.20+1.60Z+.55A+.20AX).

At each start t the utility is the **remaining average**, `U_t = sum(Y_(v+1), v=t..T)/(T−t+1)`. Directions are `common: g=1` and `personalized: g=X`, applied at every remaining decision. Exact finite-state recursions calculate conditional derivatives; each replicate averages those derivatives over its simulated behavior-policy histories. These are oracle plug-in summaries, not evaluations of a fitted augmented estimator.

Separate .5-randomized trajectories provide proximal excursion contrasts. Separate behavior/reference trajectories provide the long-run behavior-policy value contrast. Thus the five summary quantities do not all share an estimand.

`sim_summary.csv` contains `key, quantity, mean, mc_sd`; time-series outputs contain each direction's mean, MC SD, band endpoints and exact truth. Bands are mean ±1.96 **MC SD**, not uncertainty intervals for the Monte Carlo mean. The script checks derivative recursion against a central finite difference with step 1e−5.

## Supplement: Baseline Estimator Simulation

[Study adapter and generator](../simulation_study/section72_73_common.py) · [Structured comparison driver](../simulation_study/section72_structured_comparison.py)

Each participant has predecision state `(S,Ylag,B)`: S is binary, Ylag is the previous outcome, and B is a bounded running burden in {0,1,2}. Initially S is Bernoulli(.5), Ylag=B=0. At each decision the code records state, draws A~Bernoulli(.5), generates the next outcome, then updates burden and state.

The reward probability is `.25+.14S+.08Ylag+A(.10−.06S+.06Ylag−.04 I[B=2])`. Burden increases one under treatment and decreases one otherwise, bounded at 0 and 2. The next-state probability is `.20+.45S+.18Ynew−.08A+.06 I[Bnew=0]`. Burden is therefore not an unbounded cumulative treatment count.

The target is the common upward derivative for the uniform full-horizon average. Tail utilities retain the original 1/T weights; they are not renormalized at each later decision. Exact truth is 0.007411989383756274. The known-design efficient **participant-contribution variance** is 0.04025978628321113; the estimator variance bound divides it by n.

| Saved estimator | Meaning |
| --- | --- |
| `direct` | U times the sum of centered actions |
| `aug_full_crossfit` | Separate regressions of complete utility at each decision, then augmented score |
| `aug_tail_crossfit` | Backward continuation regression and augmented tail score |
| `tail_prefix_crossfit` | Tail score minus C |
| `tail_prefix_f_crossfit` | Tail score minus C and fitted F |
| `aug_tail_oracle` | Tail score using exact continuation means; not the full efficient score |

The ordinary regression basis is `(1,S,Ylag,B,A,S*A,Ylag*A,B*A,time)`. The recursion fits current weighted reward plus the fitted next continuation. Tail/C/C+F share these Q fits. F uses a separate backward pass, with terminal continuation zero, regressing the next derivative continuation and adding the current design-weighted Q contrast.

Time is constant within a time-specific regression and redundant with the intercept. The resulting structural rank deficiency must be distinguished from unexpected numerical failure in `rank_deficient_times`.

The current six-method table is drawn from `results/simulations/estimator_comparison/`. The historical generic-ridge comparator is a different method and is not included in the retained results.

## Supplement: Signed-Direction Simulation

[Signed-direction implementation](../simulation_study/simulate_section73_long_horizon.py) · [Saved design and scaling quantities](../results/simulations/signed_directions/section73_truth.csv)

The state is `(S1,S2,S3,Ylag,B)`, with three binary states and burden in {0,1,2,3}. Initial binary states are independent Bernoulli(.5). Assignment is `expit(−.5+S1)`. “Omitted” S2 and S3 are omitted from the assignment rule; both are included in fitted Q, with treatment interactions.

The reward logit is `−1.15+.55S1+.40S2+.55Ylag−.22B+.15time + A(.12+.05S1+.65S2+.08Ylag−.10B+.10time)`. S1 and S2 evolve with action/outcome-dependent transitions; S3 is an independent Bernoulli(.5) null state.

Utility weights are proportional to .98^(k−1), normalized once over all 100 decisions. The directions `g_s2=2*S2−1` and `g_s3=2*S3−1` share Q fits. Their truths are 0.01117867696207874 and zero up to floating point.

The three methods are `direct`, `aug_tail_crossfit`, and `aug_tail_oracle`. The supplement displays the fitted augmented method alongside full estimator comparisons and direction-standardization tables.

Standardization uses **exact design constants**: `d_net=E sum[p(1−p)g]`, positive and negative movements `d_pos,d_neg`, `d_move=d_pos+d_neg`, and `kl_norm=sqrt(E sum[p(1−p)g²])`. The standardized target divides by the selected constant. This is not a test of inference with estimated denominators. Net scaling is suppressed near zero or when cancellation makes net movement less than 10% of total movement.

## Main Simulation Study: tail C and F efficiency ladder

[Design](../simulation_study/efficiency_ladder_design.py) · [Estimator algebra](../simulation_study/efficiency_ladder_estimation.py) · [Completed results](../results/simulations/efficiency_ladder/summary.csv)

This is a continuous distal-outcome mechanism with T=40 and excursion start t=21:

```math
L_1\sim N(0,1),\qquad A_k\sim\operatorname{Bernoulli}(0.8),\qquad e_k=A_k-0.8,
\qquad L_{k+1}=0.98L_k+(b+\kappa L_k)e_k+\eta_k,
\qquad U=L_{41}+\epsilon.
```

Process noise has SD .10; terminal measurement noise has SD 1. Innovations are independent. Only predecision states L1 through L40 are observed by the estimator. The target is marginal at a fixed start, with g=1 from decision 21 onward.

| Scenario key | b | kappa | Scientific role |
| --- | ---: | ---: | --- |
| `small_gap` | .10 | 0 | Little variance left beyond tail |
| `prefix_sufficient` | .50 | 0 | C captures the useful gain, F=0 |
| `future_correction` | .50 | −.30 | Treatment changes later treatment usefulness; F matters |

Truth equals `p(1−p)b sum(rho^(T−k), k=t..T)`: 0.2659136225959243 for the first regime and 1.3295681129796217 for the other two. Each regime uses n=100 and 300, giving six cells and 6,000 datasets.

Let R be U times the post-start score sum; V the sum of fitted design-mean Q times centered action; B the sum of `(1−2p)*DeltaQ*e`; and C the sum of `G_previous*DeltaQ*e`. The pre-start G is zero.

| Saved key | Participant contribution |
| --- | --- |
| `direct` | R |
| `value_baseline` | R − V |
| `tail` | R − V − B |
| `prefix` | tail − C |
| `full` | prefix − sum(F*e) over all decisions |
| `full_post` | prefix − sum(F*e) from t onward |
| `full_restricted_f` | full with a restricted F regression, retaining identical Q fits |
| `prefix_calibrated` | tail − lambda*C, with lambda estimated inside training folds and clipped to [0,1] |

Both ordinary Q and full F use `(1,L,A,L*A)`; restricted F alone uses `(1,L,A)`. The derivative recursion continues before the excursion start. Comparing `full` with `full_post` isolates pre-start information for this marginal target; it does not establish efficiency for a conditional moderator or a pooled random-count ratio.

Five outer participant folds are shared. Three inner folds learn calibration without using outer validation outcomes. Controls are applied raw, without centering on validation data. Seeds use separate deterministic streams for datasets, outer folds and inner folds.

The retained October 27 full run contains 48,000 method rows: eight methods on the same 6,000 datasets, with zero failures. The older interrupted and recovered runs are available only in Git history.

# Output and inference conventions

- Replicate CSVs retain one row per estimator/target/replicate; method rows from
  the same replicate are paired, not independent samples.
- Summary CSVs contain Monte Carlo bias, empirical SD, RMSE and coverage.
  Participant SEs use whole participant contributions with sample variance
  divided by n. The original 1.96 or exact-normal cutoff is retained per study.
- Paired efficiency intervals are pointwise first-order log-delta Monte Carlo
  intervals. They are not confidence intervals for a trial treatment effect.
- `oracle_design.json` and exact-design CSVs hold population truths and
  contribution variances. Divide a contribution variance by n to obtain the
  corresponding estimator variance bound.
- Native `run_manifest.json` files describe the original generation. Original
  paths inside them are historical metadata; use the current inventory for
  filesystem locations. Snapshot hashes refer to generation-time source, not
  later maintenance edits.

The efficiency ladder's finite-sample coverage caveat remains: improved
variance does not establish nominal coverage in every cell. The fixed-start
simulation also does not establish efficiency for the application's pooled
ratio with a random number of eligible starts.
