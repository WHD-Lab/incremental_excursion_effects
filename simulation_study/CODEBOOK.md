# Simulation codebook

Scientific codebook for **Incremental Excursion Effects**, updated October 27, 2026. Saved-study definitions were audited at commit `a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec`; the current working code now uses the shared estimation and inference package. The [manifest](manifest.json) is the concise current inventory. Application analyses are outside this refactor.

The main scientific distinctions remain: exact conditional-derivative illustrations are different from fitted-estimator experiments; local derivatives are different from finite-policy values; and historical `prefix` estimator keys mean the past-score correction C.

# Implementation update

All fitted incremental-effect simulation paths now delegate their ordinary and derivative regressions, score algebra, and participant inference to [incremental_effects](../incremental_effects/README.md). Study adapters retain their scientific targets, feature maps and generator/oracle logic. Exact illustrations and finite-policy product-weight algorithms remain explicitly distinguished in the manifest.

| Original finding | Current status |
| --- | --- |
| Section 7.3 standardization overwrites truth/provenance | Fixed: reads saved settings, verifies paired input records, preserves original truth/manifest and writes a separate derivation manifest |
| Section 7.1 missing ReportLab dependency | Declared and locked |
| Null-oracle policy update marked recommended | Fixed: a zero update is an abstention |
| Section 7.1 inaccurate recorded command | Fixed: actual output path and plot flags recorded as exact argument tokens and quoted command |
| Older product-study refactor changed seeded fold allocation | Restored the original shuffle of balanced labels; shared fitting/inference unchanged; archived-replicate regression test added |

Historical output directories remain unchanged, including the original Section 7.3 hash mismatch and null-oracle summary rows. All 13 full reruns are complete in the [October 27 result bundle](output/refactor_20261027/README.md), with source snapshots, preserved baselines and numerical comparisons. All 429 inline paper-table values and generated table numbers reproduce; the retained policy abstention correction is explicit. The initial refactor passed 660 tests and fixed-array compatibility checks; the completed rerun exposed and repaired the older product-fold issue below. The final repository suite passes 675 tests.

# Study inventory

All output paths below are relative to `simulation_study/output/` unless stated otherwise. Recorded settings come from saved manifests, rather than current CLI defaults.

| Study and status | Entry point | Saved settings | Authoritative output |
| --- | --- | --- | --- |
| Current Section 7.1, conceptual illustration | [simulate_future_path_motivation.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/aim1_simulation_example/simulate_future_path_motivation.py) | n=300, T=100, R=1000; seed 20260630 | `aim1_simulation_example/paper_run/future_path/` |
| Current Section 7.2, fitted estimator comparison | [section72_structured_comparison.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/section72_structured_comparison.py) | n=300, T=100, R=1000; seed 20260511; 5 folds | `section72_structured_20261023/` |
| Current Section 7.3, signed directions | [simulate_section73_long_horizon.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/simulate_section73_long_horizon.py) | n=300, T=100, R=1000; seed 20260511; 5 folds | `section73_final/` |
| Current supporting tail/C/F comparison | [benchmark_efficiency_ladder.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/benchmark_efficiency_ladder.py) | 3 regimes × n=100,300; R=1000/cell; seed 20261021; 5 outer/3 inner folds | `efficiency_ladder_core_20261021_recovered/` |
| Exact ladder design calculations | [efficiency_ladder_design.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/efficiency_ladder_design.py) | Analytic moments and oracle comparisons; no fitted Monte Carlo experiment | `efficiency_ladder_design_20261020/` |
| Supporting binary C benchmark | [benchmark_prefix_control.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/benchmark_prefix_control.py) | 2 regimes; n=300, T=100, R=1000; seed 20261020; 5/3 folds | `prefix_benchmark_20261020/` |
| Supporting persistent-state C benchmark | [benchmark_persistent_prefix.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/benchmark_persistent_prefix.py) | 3 strengths; n=300, T=40, R=1000; seed **20261021**; 5/3 folds | `persistent_prefix_20261020/` |
| Supporting noisy-state C benchmark | [benchmark_noisy_prefix.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/benchmark_noisy_prefix.py) | 12 analysis cells; n=300, T=40, R=1000; seed **20261022**; 5/3 folds | `noisy_prefix_20261020/` |
| Supporting product-weight diagnostic | [simulate_product_weight_variance.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/simulate_product_weight_variance.py) | Horizons 5,10,25,50,100; n=300, R=1000; seed 20260702; 5 folds | `product_weight_variance/` |
| Supporting exact utility and tilt checks | [simulate_appendix_utilities_tilts.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/simulate_appendix_utilities_tilts.py) | 6 utilities, 10 directions; exact recursion and finite differences | `appendix_tilts/` |
| Retained policy study, formerly Section 7.4 | [simulate_section74_pessimistic_policy_improvement.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/simulate_section74_pessimistic_policy_improvement.py) | null/nonnull × n=50,100,300; R=1000; seed 20260601; 5 budgets | `section74_final/` |
| Historical Section 7.2, generic ridge control | [simulate_section72_estimators.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/simulate_section72_estimators.py) | Predecessor to current structured C/C+F comparison | `section72_final/` |
| Historical one-step/Thompson prototype | [simulate_cee_vs_incremental.py](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/aim1_simulation_example/simulate_cee_vs_incremental.py) | Does not generate current Section 7.1 | Older `aim1_simulation_example/paper_run/` artifacts |

The current manuscript has **three** simulation subsections. The retained policy study is not included in current `main.tex` or `supplement.tex`, despite the README's older Section 7.4 description. The original `efficiency_ladder_core_20261021/` directory is an interrupted checkpoint of the same recovered study, not another independent experiment. Folder dates do not always equal seeds or run dates.

# Shared notation and data conventions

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
| Persistent benchmark | current continuous state, accumulated centered treatment score, baseline state |
| Noisy benchmark | current observed proxy, accumulated centered treatment score, baseline proxy |
| Efficiency ladder | one predecision continuous state at each time; terminal latent state is excluded from predictors |

# Current Section 7.1

[Source and run documentation](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/aim1_simulation_example/README.md) · [Saved manifest](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/aim1_simulation_example/paper_run/future_path/run_manifest.json)

Baseline type X is equally likely −1 or 1; initial state Z is Bernoulli(.5). Behavior treatment probability is .65 in state 0 and .35 in state 1. The immediate reward probability is .30+.05A in state 0 and .50+.18AX in state 1. The next-state probability is expit(−1.20+1.60Z+.55A+.20AX).

At each start t the utility is the **remaining average**, `U_t = sum(Y_(v+1), v=t..T)/(T−t+1)`. Directions are `common: g=1` and `personalized: g=X`, applied at every remaining decision. Exact finite-state recursions calculate conditional derivatives; each replicate averages those derivatives over its simulated behavior-policy histories. These are oracle plug-in summaries, not evaluations of a fitted augmented estimator.

Separate .5-randomized trajectories provide proximal excursion contrasts. Separate behavior/reference trajectories provide the long-run behavior-policy value contrast. Thus the five summary quantities do not all share an estimand.

`sim_summary.csv` contains `key, quantity, mean, mc_sd`; time-series outputs contain each direction's mean, MC SD, band endpoints and exact truth. Bands are mean ±1.96 **MC SD**, not uncertainty intervals for the Monte Carlo mean. The script checks derivative recursion against a central finite difference with step 1e−5.

# Current Section 7.2

[Shared simulation and estimation core](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/section72_73_common.py) · [Structured comparison driver](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/section72_structured_comparison.py)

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

The current six-method table is drawn from `section72_structured_20261023/`. Its older generic-ridge comparator is not an implementation of structured C or C+F.

# Current Section 7.3

[Signed-direction implementation](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/simulate_section73_long_horizon.py) · [Saved design and scaling quantities](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/output/section73_final/section73_truth.csv)

The state is `(S1,S2,S3,Ylag,B)`, with three binary states and burden in {0,1,2,3}. Initial binary states are independent Bernoulli(.5). Assignment is `expit(−.5+S1)`. “Omitted” S2 and S3 are omitted from the assignment rule; both are included in fitted Q, with treatment interactions.

The reward logit is `−1.15+.55S1+.40S2+.55Ylag−.22B+.15time + A(.12+.05S1+.65S2+.08Ylag−.10B+.10time)`. S1 and S2 evolve with action/outcome-dependent transitions; S3 is an independent Bernoulli(.5) null state.

Utility weights are proportional to .98^(k−1), normalized once over all 100 decisions. The directions `g_s2=2*S2−1` and `g_s3=2*S3−1` share Q fits. Their truths are 0.01117867696207874 and zero up to floating point.

The three methods are `direct`, `aug_tail_crossfit`, and `aug_tail_oracle`. The main manuscript displays only the fitted augmented method; full comparisons remain in the supplement.

Standardization uses **exact design constants**: `d_net=E sum[p(1−p)g]`, positive and negative movements `d_pos,d_neg`, `d_move=d_pos+d_neg`, and `kl_norm=sqrt(E sum[p(1−p)g²])`. The standardized target divides by the selected constant. This is not a test of inference with estimated denominators. Net scaling is suppressed near zero or when cancellation makes net movement less than 10% of total movement.

# Tail C and F efficiency ladder

[Design](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/efficiency_ladder_design.py) · [Estimator algebra](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/efficiency_ladder_estimation.py) · [Completed results](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/output/efficiency_ladder_core_20261021_recovered/summary.csv)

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

The recovered run reuses 4,938 checkpointed jobs and adds the missing 1,062. Its 48,000 method rows are eight methods on the same 6,000 datasets. The original progress manifest lagged one flushed checkpoint job. Treat the original folder as interrupted historical provenance.

# Other supporting and historical families

## Binary persistent and noisy C benchmarks

These three families share `prefix_control.py` and six keys: `plain_tail`, `current_cv`, `prefix_calibrated`, `prefix_unit`, `oracle_tail`, `oracle_prefix_unit`. `current_cv` is the generic fitted control comparator; `prefix_unit` subtracts C with coefficient one; calibration uses nested folds and clips the coefficient to [0,1].

The binary benchmark adds a strong-carryover design to the baseline: p=.75+.10S, reward mean .10+.70S+.05Ylag+.02A, and highly persistent state transitions.

The persistent mechanism is `X_(k+1)=.95X_k+b(A_k−.5)+eta_k`, with terminal utility `U=X_(T+1)+epsilon`, process SD .10 and terminal SD .50. It evaluates b=.10,.25,.50. Its F term is zero. The selected strengths follow an exploratory analytic design grid.

The noisy benchmark observes `W_k=X_k+noise`; b=.25,.50 and observation SD=0,.30,.60 are crossed with two learners. `omit_current` removes current W but retains baseline W1 and the treatment-score history. Its oracle uses the full observed history through filtering, not latent X. Noise/learner variants share underlying trajectories and folds; 12 analysis cells do not mean 12 independently generated data collections. This is not a study of learning nonzero F.

## Product weights

Product estimators target the finite-policy value under q=.95 in state 1 and .05 in state 0, against behavior p=.5. The tail derivative estimator targets the local signed direction g=2Z−1. **These are different estimands.** Bias is calculated against each estimator's own truth; cross-target comparisons concern variance, not same-target efficiency.

Distinguish theoretical `n/E(W²)` from realized Kish effective sample size. The script's “latent_state” is available to its estimators; this differs from the unobserved state in the noisy benchmark. Exact raw-estimator variances are already divided by n, unlike participant-contribution bounds elsewhere.

Its archived seed protocol shuffles a vector of balanced fold labels. It does
not assign those labels through the inverse permutation used by the common
fold helper. Both schemes are valid cross-fitting, but they produce different
fixed-seed estimates. This study adapter preserves the archived allocation;
the shared estimation and inference code consumes the supplied folds unchanged.

## Exact utilities and finite tilts

The appendix uses the motivating type/state model, six utility choices and ten directions. It compares analytic derivatives with step-1e−5 finite differences and evaluates finite tilts at ±.25, with value curves also at ±.50 and zero. Horizon/start pairs are (30,1), (30,15), (60,1), (60,30), (100,1), (100,50). These are exact calculations, not fitted-estimator Monte Carlo results.

## Retained policy study

Five features define the vector tilt: intercept, state, lagged outcome, scaled burden, scaled decision time. The budget c bounds **squared** metric norm `eta'Meta<=c`. The pessimistic objective subtracts a chi-square-based uncertainty penalty from estimated linear improvement; it can abstain. Exact recursions separately evaluate finite-policy value gain.

`bad_recommend_rate` means recommendation with nonpositive **true linearized improvement**, not finite-value harm. `candidate_*` and `applied_*` distinguish pre-abstention candidates from applied updates. The old study is retained for review but is not currently included in the manuscript.

# Output dictionary

| Quantity | Interpretation |
| --- | --- |
| `estimate` | Mean of participant contributions in one replicate |
| `se` | Participant contribution sample SD divided by sqrt(n) |
| MC SD / `empirical_sd` | SD of estimates across replicates |
| `mean_se` | Mean of within-replicate SEs; distinct from MC SD |
| Bias | Mean estimate minus the study's exact truth |
| Bias MCSE | MC SD divided by sqrt(R) |
| Coverage | Fraction of replicate confidence intervals containing truth |
| Coverage MCSE | sqrt(coverage*(1−coverage)/R) |
| Variance/bound ratio | Generally n times empirical estimator variance divided by the participant-contribution bound |
| Relative efficiency versus direct | In Section 7.2, Var(direct)/Var(method); larger favors the method |
| Paired variance ratio | In the ladder, Var(estimator)/Var(reference); smaller favors the estimator |
| Percentage variance reduction | 100*(1−ratio), with interval endpoints reversed after transformation |
| Top 1% contribution share | Fraction of centered squared contribution variation in the largest ceil(.01*n) contributions; no trimming implied |

Do not add C and F percentage reductions: they use different reference denominators. Older prefix-family comparisons use paired bootstrap resampling of **replicate IDs** (2,000 draws), whereas the six-cell ladder uses paired first-order log-delta pointwise Monte Carlo intervals. Neither is a confidence interval for a participant-level treatment effect.

Truth files specify targets and oracle quantities; replicate files retain repeated estimates; summary and paired files aggregate them; fold files record fitting/calibration diagnostics; manifests record run settings and hashes. Reporting/recovery modules are part of the reproducibility chain, not merely cosmetic utilities.

# Original review findings and repair rationale

## P2 Section 7.3 provenance breaks during standardization

[Affected command branch](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/simulate_section73_long_horizon.py#L805)

`--standardization-only` overwrites `section73_truth.csv` and derived tables, then returns before manifest generation. It also takes n/R/seed/folds from CLI defaults rather than the saved run, which can mislabel a custom run.

The committed truth file hashes to `9b1f7d7985983dc90c7e874043d5daa4bd00a7f5b4f57e1152ef8c34da355c83`; its manifest expects `f9027b48627a522fde5b9e5d1c8bda61258d5a89244255d685920ae1a7af70da`. The summary CSV still matches its recorded hash. This establishes a provenance defect, not changed Monte Carlo estimates. A repair should preserve the original run record and attach a separate derived-artifact manifest, using original metadata.

## P2 Section 7.1 figure dependency is absent from the lock

[ReportLab imports](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/aim1_simulation_example/simulate_future_path_motivation.py#L112) · [Project dependencies](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/pyproject.toml)

The default figure path imports ReportLab, but neither `pyproject.toml` nor `uv.lock` includes it. A clean environment created solely from the lock lacks a required dependency and fails at figure generation after simulation computation. The subsection README mentions the manual requirement, but the repository's locked setup is not sufficient for this output. Declare and lock the rendering dependency.

## P2 Historical policy oracle labels abstention as a bad recommendation

[Hard-coded oracle recommendation](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/simulate_section74_pessimistic_policy_improvement.py#L437)

The exact-oracle row sets `recommend=1` even when the null gradient produces eta=0. All 15 saved null-oracle summary rows consequently report recommendation and bad-recommendation rates of 1 despite zero finite-value gain. This affects historical reference-row bookkeeping; it does not demonstrate an error in the feasible pessimistic estimator. Derive the recommendation flag from an actual positive update.

## P3 Section 7.1 records the wrong command for custom outputs

[Recorded command construction](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/aim1_simulation_example/simulate_future_path_motivation.py#L174)

The manifest command hard-codes the default output path and omits `--skip-plots`. Custom-directory or no-plot runs therefore record an inaccurate reproduction command. The committed default paper run is unaffected.

# Validation and review boundaries

The full rerun found an earlier reproducibility regression in commit `927beb0`:
the product driver imported the common fold helper in place of its original
balanced-label shuffle. The original driver at `a73cb6c` exactly matches the
archived source hash. Isolated checks across all five horizons showed that the
current shared-core refactor and its immediate predecessor gave identical
contributions, while restoring the original folds reproduced the archived
fitted estimates. The corrected source, first full attempt, and causal checks
are retained in the October 27 bundle. This correction changes fold allocation,
not the estimator, target or inference formula.

At the initial audit, the simulation sources, saved artifacts, test files and dependency definitions in the local checkout matched the pinned GitHub snapshot. Three manuscript sources differ locally (`main.tex`, `supplement.tex`, `efficiency_appendix.tex`); manuscript inclusion claims above use the pinned remote versions. Direct local SHA256 checks confirm the Section 7.3 mismatch and the matching summary CSV. Local inspection also confirms the 15 incorrect null-oracle policy summary rows.

Existing tests cover exact finite-state calculations, cross-fitting leakage, C/F score algebra, nested calibration, observed-history oracles, paired reporting, recovery and policy recursion. The initial audit ran no Monte Carlo study or Python suite; the subsequent refactor passed the full 660-test suite without rerunning the studies. Section 7.1 and appendix scripts contain runtime finite-difference checks rather than dedicated test files.

Read-only Python standard-library checks independently reconciled all **48,000 ladder replicate rows**, all **48 summaries** and all **66 paired comparisons**: 50,220 numeric checks, no discrepancies beyond rounding (maximum 7.11e−15). All eight persisted output hashes match, including the decompressed checkpoint; all nine recorded source hashes matched the pre-refactor files. The ninth manifest output is an intentionally untracked transient run-claim file. The recovered checkpoint's first 135,169,349 bytes match its recorded original-prefix hash. Six timing summaries also reconcile with 6,000 saved timing rows; costs were not remeasured.

This first pass does not certify every estimator or all reported coverage. In the F regime, tail/C/full coverage is .929/.934/.936 at n=100 and .924/.948/.953 at n=300; retain that finite-sample inference limitation.

The shared-core tests now exercise estimator algebra, arbitrary observed-history dimensions, signed/vector directions, varying known probabilities and fold isolation independently of the DGPs. Saved-replicate reconciliation and reporting-provenance checks remain separate evidence. Historical studies remain supporting evidence, with their original run identities preserved.

# Test and module map

| Area | Modules and existing tests |
| --- | --- |
| Baseline and shared cross-fitting | `section72_73_common.py`, `section72_structured_comparison.py`; `test_crossfit_pipeline.py`, `test_efficiency_finite_state.py`, `test_section72_structured_comparison.py` |
| Ladder and recovery | `efficiency_ladder_design.py`, `efficiency_ladder_estimation.py`, `efficiency_ladder_reporting.py`, `benchmark_efficiency_ladder.py`, `recover_efficiency_ladder.py`; `test_efficiency_ladder_*.py` |
| Binary C | `prefix_benchmark_design.py`, `prefix_control.py`, `benchmark_prefix_control.py`; `test_prefix_*.py` |
| Persistent C | `persistent_state_design.py`, `benchmark_persistent_prefix.py`; `test_persistent_*.py` |
| Noisy C | `noisy_prefix_design.py`, `noisy_prefix_reporting.py`, `benchmark_noisy_prefix.py`; `test_noisy_prefix_*.py` |
| Policy | `section74_policy.py`, `section74_evaluation.py`, policy driver; `test_policy_simulation.py` |
| Product weights | product-weight driver; `test_product_weight_variance.py` |
| Reporting | `render_section73_augmented.py`, generated TeX/captions and manifests; reporting/recovery checks above |

Primary orientation sources: [simulation README](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/simulation_study/README.md), [current manuscript](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/main.tex#L855), [supplement](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/supplement.tex#L2228), and [efficiency benchmarks](https://github.com/WHD-Lab/incremental_excursion_effects/blob/a7bbef6b40b23005afcdfc26fd2d11bb4e5f1eec/efficiency_benchmarks.tex).

