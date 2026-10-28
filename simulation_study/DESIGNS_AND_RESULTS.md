# Detailed simulation designs and saved results

This preserves the detailed design/result narrative and dated execution history.
Use [README.md](README.md) and [manifest.json](manifest.json) for the current
code organization. Historical source hashes describe the original runs, not
the subsequently refactored estimation package.

Start with the [simulation codebook and initial review](CODEBOOK.md) for the
current-versus-historical study map, variable and estimator dictionaries,
output definitions, and the October 27, 2026 reproducibility findings.

This folder holds the paper-facing simulation code for Sections 7.2, 7.3,
and 7.4, and the completed efficiency comparison below.

## Baseline estimator comparison and signed-direction display

The current Section 7.2 table uses
`output/section72_structured_20261023/`. It retains the binary design,
sample size, seed, and participant-fold sequence of `section72_final`, and
replaces the generic ridge control-variate row with structured C and C+F
comparators. Recursive augmentation and its two refinements reuse exactly
the same ordinary backward continuation fits. A separate backward
derivative-continuation pass supplies F. Direct score, full-regression
augmentation, and oracle tail remain reference methods. The original
`section72_final` artifacts are preserved.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --locked python \
  -m simulation_study.section72_structured_comparison \
  --r 1000 --n 300 --seed 20260511 --folds 5 --workers 4 \
  --out simulation_study/output/section72_structured_NEW
```

Use a new or empty output directory. A complete manifest is written only
after all replicates and six methods succeed. The saved replicate results,
paired Monte Carlo comparisons, fold diagnostics, and source/output hashes
support the table. The four common estimators reproduce the historical
results up to numerical differences across platforms.

All 1,000 matched replicates completed. C/base sampling variance was 1.0329
(paired pointwise 95% Monte Carlo interval 1.0140–1.0522), and C+F/C was
0.9997 (0.9987–1.0008). Coverage was 0.946 for recursive augmentation and
0.947 for both refinements. Thus this baseline remains a small-gap example:
the estimated corrections do not improve its precision.

The main Section 7.3 display now contains only recursive augmentation for
the two signed directions. The complete direct/augmented/oracle table is
retained in the supplement. Its compact display is rendered from the saved
aggregates without new fitting:

```bash
uv run --locked python -m simulation_study.render_section73_augmented
```

Section 7.1 is a conceptual example: it averages exact conditional
derivatives from the known model over simulated histories. It does not
evaluate a fitted augmented estimator.

## Tail, past-score, and F: six core comparisons

Updated 2026-10-21. The authorized six-cell run is complete: 1,000 paired
replicates in each cell, 6,000 total, with no estimator failures. The frozen
plan below supersedes the earlier 13-cell proposal and original 54-cell
factorial. Further simulations require separate authorization. The runner
still defaults to a read-only plan preview.

Current terminology: C is the **past-score correction**, F is the
**future-score term**, and L remains the local term. Historical code keys such
as `prefix`, filenames, and saved result labels are retained for reproducibility;
`prefix` in these outputs means C, not the realized utility prefix.

### Completed results: the three-part story

Final results are in
[`output/efficiency_ladder_core_20261021_recovered/`](output/efficiency_ladder_core_20261021_recovered/).
The run used the planned settings, seed 20261021, five outer participant folds,
and three inner folds for calibration. Every method used the same participants,
outer folds, and ordinary continuation fits within a replicate. The authorized
manuscript integration now summarizes this three-part story in Section 7.2,
connects it to Section 5, and reports the detailed comparisons and coverage
caveat in `efficiency_benchmarks.tex`. No additional simulations were run during
integration; the saved numerical outputs remain unchanged.

The table reports **percentage reduction in sampling variance**, with paired
approximate pointwise 95% Monte Carlo intervals. Positive values favor the added
correction; negative values mean increased variance. The F column compares the
all-time two-pass refinement with unit C correction, not with tail.

| Setting | n | C beyond tail | F beyond C |
| --- | ---: | ---: | ---: |
| Little left beyond tail | 100 | -2.4% [-5.0, 0.1] | -0.02% [-0.12, 0.07] |
| Little left beyond tail | 300 | 1.0% [-0.8, 2.8] | 0.00% [-0.05, 0.04] |
| C captures the useful gain | 100 | 18.1% [12.8, 23.1] | -0.05% [-0.31, 0.20] |
| C captures the useful gain | 300 | 15.7% [10.5, 20.6] | 0.07% [-0.08, 0.23] |
| Future-score term matters | 100 | 40.1% [33.6, 45.9] | 8.7% [4.7, 12.6] |
| Future-score term matters | 300 | 47.6% [41.7, 52.8] | 13.1% [9.3, 16.7] |

The reader's story is therefore selective refinement. Tail is enough when the
remaining opportunity is small. C is useful when later treatment draws add
substantial variation, and it reuses the ordinary fitted contrasts. Learning F
adds value when a treatment also changes the usefulness of later treatment
opportunities. It is unnecessary in the two F=0 examples. These are findings
in the selected mechanisms, not a rule for choosing an estimator from its SE
in one real dataset. MSE comparisons give the same substantive conclusions:
in the F setting the additional all-time F reductions are 8.8% and 12.9%.

### What the secondary comparisons add

- **Pre-start information matters for this marginal target.** Post-start F alone
  reduced variance beyond C by 1.8% [-0.8, 4.3] at n=100 and 5.3% [2.9, 7.6] at
  n=300. Extending it to all decisions supplied another 7.1% [3.8, 10.3] and
  8.2% [4.8, 11.5], respectively. These percentages have different denominators
  and should not be added. This does not license pre-start controls for a
  conditional moderator effect or establish efficiency of the pooled application
  ratio.
- **Misspecifying only F loses some precision.** Keeping Q unchanged but omitting
  the state-by-treatment interaction from the F regression increased variance
  relative to full F by 2.2% [-0.4, 4.9] at n=100 and 4.8% [2.1, 7.5] at n=300.
  The point estimates still retain improvement over C alone. This is one targeted
  restriction, not evidence of robustness to every F misspecification.
- **Calibrating C was not a free improvement.** In the F setting, nested
  calibration clipped to [0,1] increased variance over unit C by 15.5%
  [8.8, 22.6] and 7.0% [3.8, 10.3]. Mean fitted coefficients were 0.690 and
  0.884. Full F outperformed this calibrated comparator by 21.0% [14.8, 26.7]
  and 18.8% [14.3, 23.0]. The saved unrestricted oracle coefficient is 1.073;
  the feasible comparison does not test unrestricted calibration. In the
  moderate F=0 setting, calibration also cost 4.1% [1.1, 7.3] at n=100 and
  showed no clear difference at n=300.

### Accuracy, instability, and cost

All eight methods in all six cells had absolute estimated bias below 1.76
Monte Carlo standard errors. That is not proof of zero bias. In the F setting,
95% interval coverage for tail/C/full F was 92.9/93.4/93.6% at n=100 and
92.4/94.8/95.3% at n=300. Coverage MCSEs were approximately 0.7--0.8 percentage
points. Elsewhere the three primary methods ranged from 93.1% to 96.0%.
Thus the results support the variance story while retaining a finite-sample
inference caveat, especially for tail and at n=100.

In the F setting the full estimator's empirical variance/bound ratio was 1.235
at n=100 and 1.002 at n=300. Proximity to the oracle bound is an empirical result,
not an exact efficiency claim. Large contributions remain relevant: the top 1%
of participants accounted for an average 30--37% of the within-replicate tail
variation, compared with about 19--20% after C or C+F. No participants or
replicates were trimmed. One outer Q/F design was rank deficient (F setting,
n=100, replicate 716), as were some smaller inner calibration designs; all
were retained and recorded. No outer rank deficiencies occurred at n=300.

Across cells, the five shared Q fits took about 5.7--7.1 ms per replicate, the
full F pass 6.1--7.4 ms, and evaluating C 0.07--0.10 ms. Nested calibration took
43--50 ms in this implementation, including 18--21 ms of unused inner F work.
These are local implementation timings, not minimal costs or hardware-independent
benchmarks. Calibration's unused work is separated in the output diagnostics.

### Saved evidence and recovery provenance

The original directory `output/efficiency_ladder_core_20261021/` is preserved
unchanged. A Windows progress-file replacement failed after 4,938 successful
checkpointed jobs; the progress manifest lagged by one flushed job. The separate
`recover_efficiency_ladder.py` validated every job, original code hash, seed,
and configuration, copied that checkpoint byte-for-byte, and ran only the
remaining 1,062 jobs into the recovered directory. All 6,000 final jobs are
successful, unique, and in planned order. The final manifest records original
file hashes, copied-prefix length/hash, source hashes, recovery provenance,
and final output hashes. The original stale `running` status is an interrupted
historical record, not an active process.

For GitHub/laptop portability, each core directory also contains a lossless
`checkpoint.jsonl.gz`. The uncompressed execution checkpoints exceed GitHub's
file-size limit and are ignored, as are transient run claims, pending manifests,
and duplicate report staging. All statistical result CSVs remain directly
readable. The two archives decompress to the exact original checkpoint hashes
recorded in recovery provenance; no simulations were rerun for packaging.
Ordinary analysis of the saved CSVs does not require decompression. To restore
either checkpoint for an audit, run Python from the repository root:

```python
from pathlib import Path
import gzip
import shutil

for name in ("efficiency_ladder_core_20261021", "efficiency_ladder_core_20261021_recovered"):
    folder = Path("simulation_study/output") / name
    with gzip.open(folder / "checkpoint.jsonl.gz", "rb") as source:
        with (folder / "checkpoint.jsonl").open("xb") as destination:
            shutil.copyfileobj(source, destination)
```

The `xb` mode preserves any existing checkpoint by refusing to overwrite it.
Transient run-claim files are not part of the portable statistical results.

Use `summary.csv` for estimator performance, `paired_comparisons.csv` for
comparisons and Monte Carlo uncertainty, `fold_diagnostics.csv` for calibration
and rank details, and `computation_summary.csv` for timings. Existing binary,
persistent-state, noisy-state, and exact-design outputs remain separate
supporting evidence. No private data were accessed. Noisy-state F learning and
the application F implementation remain untested by this run.

### The reader's three questions

1. When does tail regression already leave little room for improvement?
2. When can past-score correction recover useful precision from the same fitted
   treatment contrasts?
3. When does treatment change the usefulness of later treatment opportunities,
   leaving a worthwhile gain from learning F?

The study must also show what fitting F costs when it is unnecessary. Fit the
same candidate methods in all three regimes; do not tell the feasible estimator
that the true F is zero. Report what happens at both n=100 and n=300, with five
participant folds and 1,000 planned replicates per cell. The smaller sample is
illustrative; actual independent participant counts for LowSalt4Life must be
verified by its local analyst.

### One common mechanism, six cells

```text
L_1 ~ N(0,1),  A_k ~ Bernoulli(p),  e_k = A_k - p
L_(k+1) = rho L_k + (b + kappa L_k)e_k + eta_k
eta_k ~ N(0, sigma_w^2),  U = L_(T+1) + epsilon
epsilon ~ N(0, sigma_m^2)
```

Keep T=40, t=21, g=1 from t onward, p=.8, rho=.98, sigma_w=.10,
and sigma_m=1. Only the predecision states L_1,...,L_T are observed; the
terminal latent state is not additionally revealed alongside U. Each row below
is evaluated at n=100 and n=300.

| Regime | b | kappa | Oracle tail / bound | Oracle past-score / bound | Oracle past-score + F / bound |
| --- | ---: | ---: | ---: | ---: | ---: |
| Little left beyond tail | .10 | 0 | 1.0112 | 1.0000 | 1.0000 |
| Past-score correction captures the remaining gain | .50 | 0 | 1.2800 | 1.0000 | 1.0000 |
| F adds useful information | .50 | -.30 | 2.1087 | 1.1463 | 1.0000 |

These are the **saved exact calculations**, not results from fitted estimators.
The F example leaves about 12.8% potential variance reduction after oracle unit
past-score correction. Even unrestricted oracle scalar calibration leaves a
variance/bound ratio of 1.1418, or about 12.4% potential reduction. Thus the
question goes beyond choosing a better scalar past-score coefficient.

This is an illustrative continuous-outcome mechanism. Negative kappa describes
benefit decreasing with the current state over part of its range; Gaussian
states permit negative treatment effects. It is not an empirically calibrated
or globally saturating model of app opening. Both state and terminal noise are
nonzero. The saved persistence comparison and model-selection history remain
in `output/efficiency_ladder_design_20261020/`; design choices were informed by
oracle calculations and the supplied pilot, not retrospectively prespecified.
Some stationary fourth-moment conditions fail, although the finite-horizon
moments exist. Check large contributions and coverage rather than assuming
that fitting cost is negligible.

### Methods on identical participants and folds

The main comparison is tail, unit past-score, and tail plus past-score plus fitted F.
Direct score and the value baseline are reference methods. Call the fitted
last method the **two-pass refinement**; efficiency describes its oracle or a
consistently learned limit, not an automatic finite-sample property.

The ordinary continuation uses `(1,L_k,A_k,L_k*A_k)`. Its treatment contrasts
supply the past-score control without another regression. The derivative pass uses
the same full basis and continues before the excursion starts. All methods
share the ordinary continuation fits. Two secondary comparisons reuse those
same participants, outer folds, and predictions:

- **Post-start versus all-time F:** compare correction at decisions k>=t with
  correction at all decisions, holding the target fixed. The existing exact
  calculation puts about 63% of the residual F gap before t. The post-start
  score is the all-time score plus the stored pre-start F control. This isolates
  that contribution without changing the start time or generating another
  scenario. It is a marginal fixed-start comparison, not a moderation result.
- **Misspecify only F:** keep the full ordinary continuation fit, but use
  `(1,L_k,A_k)` in the derivative pass. This learns a nonzero but restricted
  F contrast and can miss how it varies with state. Omitting the interaction
  from both passes would force fitted F to zero in this mechanism; that older
  restriction is no longer the planned stress comparison. Both versions must
  reuse the identical fitted ordinary continuation coefficients.

Calibrated past-score is a secondary comparator, especially in the F regime. Use
three inner participant folds inside each outer training set, learn the scalar
coefficient from paired inner held-out tail/control contributions, and clip it
to [0,1]. Refit/evaluate with the shared final outer continuation fit. Validation
uses the raw control; the training centering is only for fitting the coefficient.
The interval restriction and absence of a finite-sample improvement guarantee
must remain visible. Fitted coefficients above one are outside this comparator;
the saved unrestricted oracle calibration is a separate diagnostic.

The historical generic ridge comparison is retained in the old results. It is
not a new runner method in this pass. A fair future generic learner would need
score-by-state and treatment-by-score-by-state terms to represent C, as well as
the ordinary state and treatment terms; the old learner is not a drop-in
comparison. No additional noise levels, treatment probabilities, signs, starts,
or sample sizes are part of this run.

### Reuse completed evidence

Preserve these directories and their manifests without rerunning or overwriting
them:

| Saved study | Role in the story |
| --- | --- |
| `output/prefix_benchmark_20261020/` | Two binary examples: oracle prefix gains 0.24--0.50%; no detectable fitted prefix improvement. |
| `output/persistent_prefix_20261020/` | Stochastic persistent-outcome examples with F=0: learned unit past-score gains about 25% and 59% in moderate/strong settings. |
| `output/noisy_prefix_20261020/` | Twelve F=0 measurement/history restrictions: prefix gains survive, without a calibration advantage over unit subtraction. |
| `output/efficiency_ladder_design_20261020/` | Exact oracle design, pre-start F share, unrestricted scalar calibration, and balanced/sign/start sensitivity calculations. |

The completed fitted studies use n=300 and different starts, probabilities,
noise levels, and predictors. They remain separate supporting evidence rather
than substitute cells in the new matched comparison. The author's supplied
pilot remains exploratory and has not been reproduced as a fitted result here.

Noisy-state F learning is still untested. A later authorized study could add
one focused noisy version of the F regime; it is not silently included here.
The old additive-model filtering bound does not apply automatically to this
state-dependent-effect model. Compare feasible methods directly unless a bound
for their actual observed information has been validated. Balanced, opposite-
sign, and start-at-one checks remain exact appendix diagnostics, not additional
Monte Carlo cells. The opposite-sign example is not a prefix-harm example.

### Runner, validation, and output contract

`efficiency_ladder_design.py` provides the exact design quantities.
`efficiency_ladder_estimation.py` fits the ordinary and derivative passes with
separate model choices, using only supplied observed states.
`benchmark_efficiency_ladder.py` assembles the six comparisons and reporting.
Its plan-only path does not create an output directory, draw data, fit models,
or start a worker pool. Fixed-array and mocked-runner tests verify the algebra,
held-out training, method pairing, planning guard, and reporting calculations;
those checks are not simulation evidence.

The future execution must:

- Freeze settings, seeds, source hashes, method labels, and reuse references
  before generating data, and write only to a fresh output location.
- Pair methods within replicate and preserve replicate identifiers. Report
  bias and Monte Carlo error, sampling SD, mean SE/SD, MSE, coverage and its
  Monte Carlo error, and paired variance/MSE ratios with uncertainty. Ratio
  intervals use a paired, first-order log-delta calculation: they are approximate
  pointwise Monte Carlo intervals, not simultaneous or bootstrap intervals.
- Label oracle values separately from fitted results. Ratios to the known-
  design bound describe the observed-state model used by these six cells.
- Record ordinary-continuation and F fitting times, prefix evaluation cost,
  calibration cost, rank deficiencies, failures, and contribution tails.
  Never trim large contributions or silently omit failed replicates.
- Keep partial/failed runs visibly incomplete. Preserve underlying diagnostics
  so an apparent gain can be checked for a few influential participants or
  unstable regressions. Report all prespecified methods and cells.
- Produce analysis outputs only. Do not regenerate manuscript tables or PDFs.

Timing describes this implementation. The current calibration helper computes
complete inner two-pass fits even though calibration uses only tail and prefix;
its total therefore includes unused inner F work. That work is timed separately
and should not be presented as a necessary cost of scalar calibration.

A future paper display can use one three-panel comparison of the three regimes,
with n=100 and n=300 distinguished, and a compact inference summary. The
pre-start/F-model comparisons and old robustness studies belong in the
supplement. The completed results above support this story within the selected
mechanisms; numerical manuscript integration remains a separate step.

### Commands

From the repository root, use a local Python with NumPy and pandas. On this
computer:

```powershell
$studyPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $studyPython -m simulation_study.benchmark_efficiency_ladder --dry-run
```

Omitting `--dry-run` also previews the plan; it does not start a study.
The plan preview is safe to check during preparation. Only after execution
is authorized, supply `--run` and a new output location:

```powershell
& $studyPython -m simulation_study.benchmark_efficiency_ladder --run `
  --r 1000 --seed 20261021 `
  --out '.\simulation_study\output\efficiency_ladder_core_run1'
```

The command deliberately has no automatic overwrite or resume behavior.
The original preparation performed no simulation; the separately authorized
completed run and its recovery are documented above.

### How to check the story in LowSalt4Life

Use the practical protocol in
[`application_lowsalt4life/README.md`](../application_lowsalt4life/README.md).
It separates the implemented plain/unit/calibrated full-utility comparison
from the F extension that still needs application-specific implementation.
Preserve the recorded-average target, common participant folds, and the
participant-level ratio calculation. The future-count tail issue remains open.
A smaller estimated standard error in one dataset is a useful diagnostic,
not proof of unbiasedness or achieved efficiency. The protocol specifies
paired changes, stability across prespecified fits, influential participants,
and the separate justification needed for pre-start and pooled-ratio controls.

Private records and participant-level outputs stay outside the repository and
AI session. The local analyst runs the real data and releases only explicitly
approved aggregate summaries. This preparation accesses no private records.

## Files

- `benchmark_efficiency_ladder.py`
  Plan-first runner for the six matched tail/prefix/F comparisons. Execution
  requires `--run`; it does not update manuscript artifacts.
- `efficiency_ladder_design.py`, `efficiency_ladder_estimation.py`, and
  `efficiency_ladder_reporting.py`
  Exact oracle calculations, shared-fit estimators, and paired reporting for
  the prepared study.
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

## Calibrated past-score-control benchmark

This separate benchmark compares the plain cross-fitted tail estimator, the
existing time-specific ridge control-variate refinement, and a calibrated
past-score control. It writes new research outputs and does not regenerate any
manuscript table, caption, or figure input.

```bash
uv run python -m simulation_study.benchmark_prefix_control --r 1000 --n 300 --horizon 100 --folds 5 --inner-folds 3 --workers 4 --seed 20261020 --bootstrap-reps 2000 --out simulation_study/output/prefix_benchmark_20261020
```

Use a fresh output directory for each run. Add `--plot` with matplotlib
installed to generate standalone PNG/SVG variance-comparison figures. The
simulation and CSV summaries require only the project's existing dependencies.

The target is the common upward log-odds derivative (`t=1`, `g=1`) of the
uniform average outcome on a fixed decision grid. Every estimator receives
identical simulated participants and outer folds. Unit-coefficient prefix and
oracle estimators are also recorded as diagnostics.

`prefix_control.py` computes, per participant,
`Z = sum_k G_previous[k] * (Q1[k] - Q0[k]) * (A[k] - p[k])`.
The plain, unit past-score, and calibrated past-score contributions share one set of
outer-fold continuation fits. Within each outer training sample, three inner
folds produce held-out pseudo-outcomes and controls for fitting the scalar
`Cov(phi, Z) / Var(Z)`, constrained in advance to `[0, 1]`. Outer validation
uses the raw control, without subtracting its fitted training mean. This
preserves design centering; calibration does not guarantee a finite-sample
variance reduction. The current ridge refinement remains unchanged.

`prefix_benchmark_design.py` supplies the unchanged Section 7.2 baseline and
a prespecified strong-carryover setting. In the latter, treatment probability
is `0.75 + 0.10*S`; the binary outcome probability is
`0.10 + 0.70*S + 0.05*lagY + 0.02*A`. The favorable-state transition
probability is `0.005 + 0.03*A` when `S=0`, and `0.985 + 0.01*A` when `S=1`.
Treatment therefore helps establish and maintain a persistent beneficial state.
These constants were fixed before estimator comparisons.

The vectorized simulator uses the original finite-state laws and is checked
against the original simulator. Exact forward/backward calculations provide
the full-history known-design efficiency bound and the oracle decomposition
`tail variance = efficient variance + E[sigma^2*C^2] +
2*E[sigma^2*C*F] + E[sigma^2*F^2]`. Full trajectory enumeration independently
checks the decomposition on short horizons. At horizon 100, the oracle
unit past-score variance reduction is only 0.239% in the baseline and 0.503% in
the strong-carryover setting; persistent carryover alone does not imply large
available gains.

Outputs include:

- `replicates.csv`: paired estimates, standard errors, coverage, and seeds.
- `calibration_folds.csv`: selected coefficients and inner calibration diagnostics.
- `summary.csv`: bias and its Monte Carlo standard error, sampling variance,
  RMSE, mean estimated standard error, coverage and its Monte Carlo standard
  error, and variance relative to the exact efficiency bound.
- `paired_comparisons.csv`: sampling-variance ratios relative to plain tail,
  paired bootstrap intervals, and paired differences in squared error.
- `oracle_diagnostics.csv` and `oracle_gap_by_time.csv`: exact oracle quantities.
- `run_manifest.json`: settings, design, runtime, and hashes of source/output files.

Bootstrap intervals resample whole Monte Carlo replicates jointly across
methods. They quantify simulation uncertainty in the estimator comparison;
they are distinct from the participant-level Wald intervals used for coverage.

### October 20, 2026 benchmark results

The saved run uses 1,000 replicates per setting, 300 participants, 100 decisions,
five outer folds, three inner folds, and 2,000 paired bootstrap resamples.
Variance ratios below use the feasible plain-tail estimator as the reference.

| Estimator | Baseline variance ratio (95% MC interval) | Strong-carryover variance ratio (95% MC interval) | Baseline / strong coverage |
| --- | --- | --- | --- |
| Plain tail | 1.000 | 1.000 | 94.8% / 94.6% |
| Current ridge CV | 1.368 (1.276, 1.463) | 1.336 (1.251, 1.417) | 95.5% / 94.9% |
| Calibrated past-score | 0.998 (0.990, 1.005) | 1.002 (0.992, 1.013) | 94.4% / 95.1% |

The calibrated past-score estimator has about 25–27% lower sampling variance than
the current generic refinement in these settings, but no detectable improvement
over plain tail. All three methods' biases are within 1.3 Monte Carlo standard
errors of zero. The estimated coefficient averages 0.247 in the baseline and
0.256 under strong carryover; it is zero in 42.5% and 45.2% of outer folds.
Unit subtraction has variance ratios 1.011 and 1.019, respectively, with both
intervals including one.

The plain-tail estimator remains a reasonable default for these two settings.
The calibrated past-score control is an optional structured refinement with a
working safeguard against noisy correction. These results do not establish a
universal ranking: the prespecified exact oracle gaps are small, and the
benchmark uses a common direction, a fixed horizon, and average binary utility.
The 56-test suite passed; independent short-horizon enumeration and
single-process/parallel reproduction checks also passed.

### Persistent response and a distal endpoint

`persistent_state_design.py` and `benchmark_persistent_prefix.py` add a
separate exploratory mechanism study following the small oracle gaps above.
No manuscript inputs or earlier benchmark outputs are replaced.

The scientific setting is repeated practice or treatment that changes a
continuous performance state, followed by a final assessment:

```
A_k ~ Bernoulli(p), independently
X_(k+1) = rho * X_k + b * (A_k - p) + eta_k
U = X_(T+1) + epsilon
eta_k ~ N(0, sigma_w^2); epsilon ~ N(0, sigma_m^2)
X_1 ~ N(0, 1)
```

All predecision states are observed; the state after the final treatment is
latent and only the final outcome is observed. Initial state, assignments,
innovations and endpoint noise are mutually independent. Centering treatment
by `p` changes the reference trajectory, not the treatment contrast. The
utility is the terminal outcome and the direction is the common upward
log-odds tilt at every opportunity.

The mechanism is motivated by linear dynamical models of repeated learning
with retention, process noise and performance noise
([Cheng and Sabes, 2006](https://www.ini.rub.de/upload/file/1704361485_9a2e18da0ee9dafe4753/2006-cheng-sabes.pdf))
and the scientific interest in distal and mediated treatment effects
([Qian, 2025](https://academic.oup.com/biometrics/article/81/4/ujaf134/8285892)).
The parameters are illustrative design choices, not empirical estimates.
In particular, actual learning states are often latent: exact observation
of our predecision state is an idealization. The scalar model also omits
saturation, adherence failure, availability constraints and heterogeneous
treatment effects. Gaussian utility has finite moments but is not bounded.

Writing `v=p*(1-p)` and `d_k=rho^(T-k)`, the exact full-history known-design
quantities are

```
theta = v * b * sum_k d_k
V_efficient = v * (sigma_w^2 * sum_k k*d_k^2 + T*sigma_m^2)
gap_tail = v^2 * b^2 * sum_k (k-1)*d_k^2
V_oracle_tail = V_efficient + gap_tail
V_oracle_prefix = V_efficient
```

These are bounds in the unrestricted-history environment, evaluated at this
data-generating distribution, not bounds in a smaller known linear-Gaussian
model. The future-composition term is zero; the prefix term accounts for the
entire oracle gap. The baseline state contribution cancels. Thus the
mechanism isolates accumulated randomization noise multiplied by a persistent
continuation effect.

The complete population sensitivity grid has 36 cells:
`b in {0.10,0.25,0.50}`, `rho in {0.80,0.95,0.99}`,
`sigma_w in {0.10,0.25}` and `sigma_m in {0.50,1.00}`, with `T=40,p=0.5`.
All three treatment strengths at `rho=0.95,sigma_w=0.10,sigma_m=0.50`
are selected for Monte Carlo before fitted-estimator results are examined.
Their exact available variance reductions are 5.50%, 26.69% and 59.28%.
Selection uses analytic diagnostics and is explicitly exploratory.

Every method uses the same current state, predecision accumulated score and
baseline state, with the existing action interactions. The generic ridge CV
therefore also has features that can represent the missing prefix term.
The continuation learner, generic CV penalty and nested scalar calibration
remain unchanged. The comparison concerns finite-sample estimation of the
controls; it does not rely on restricting the generic CV's feature space.

```powershell
python -m simulation_study.benchmark_persistent_prefix --n 300 --r 1000 --workers 4 --plot
```

Use a fresh output directory. `design_freeze.json`, including source hashes,
and `complete_oracle_grid.csv` are written before Monte Carlo fitting.
Outputs include paired replicate estimates, fold calibration diagnostics,
bias/coverage summaries, paired bootstrap variance-ratio intervals, exact
oracle quantities and a source/output hash manifest. The driver rejects a
source change during the run. Oracle rows are diagnostics, not feasible
estimators.

#### Persistent-state benchmark results

Saved outputs are in `output/persistent_prefix_20261020/`. The run used
1,000 independent replicates for each of the three frozen settings, 300
participants, five outer folds, three inner folds, seed 20261021 and 2,000
paired bootstrap resamples. The full 36-cell oracle grid ranges from 0.55%
to 70.06% available variance reduction; the selected examples are not the
maximum-gap cells.

| Session effect | Oracle variance reduction | Calibrated past-score reduction (95% MC interval) | Current ridge CV reduction | Unit prefix reduction |
| --- | --- | --- | --- | --- |
| Modest, b=0.10 | 5.50% | 1.34% (-0.88%, 3.62%) | -35.89% | 0.31% |
| Moderate, b=0.25 | 26.69% | 24.00% (19.81%, 28.27%) | -14.81% | 24.90% |
| Strong, b=0.50 | 59.28% | 57.98% (53.74%, 61.60%) | 19.72% | 58.67% |

Positive reduction means lower sampling variance than feasible plain tail;
negative reduction means higher variance. Oracle percentages instead compare
true-nuisance tail and prefix scores, so oracle and feasible percentages
have different denominators. All methods are paired within a replicate.

Calibrated-prefix coverage is 95.0%, 94.0% and 93.8%, versus 95.0%, 94.0%
and 94.5% for plain tail. Coverage Monte Carlo standard errors are roughly
0.7-0.8 percentage points. Across all six estimators and three settings,
absolute bias is less than 1.5 Monte Carlo standard errors; the simulation
does not establish exact finite-sample unbiasedness or exact 95% coverage.
Mean calibration coefficients are 0.529, 0.860 and 0.947.

The past-score correction recovers a substantial practical gain in the moderate
and strong cases. Here the population-optimal coefficient is exactly one,
and unit subtraction has slightly better point estimates of variance than
calibrated subtraction. Thus these results support the structural prefix
control, while showing a small calibration cost in an ideal case for unit
subtraction. In the modest case, nuisance and coefficient estimation largely
consume the small available gain. Calibration's potential safeguard in more
difficult cases should not be confused with a demonstrated advantage over
unit subtraction in this particular model.

With retention 0.95, an isolated session effect has a half-life of about
13.5 opportunities. In the moderate setting, a 0.1 common log-odds tilt
(randomization probability approximately 0.50 to 0.525) has a first-order
endpoint effect of 0.109 units, about 0.15 endpoint standard deviations.
The high efficiency loss therefore coexists with a modest local policy
change; it does not require estimating an all-treated versus untreated
contrast.

The contribution illustrated by this example is the connection between a
scientifically meaningful future-path perturbation, an interpretable loss
from accumulated randomization noise, and an implementable correction.
It is an informative mechanism demonstration, not evidence that large gains
are typical of ordinary app notifications or every carryover process.

Validation: 70 tests passed, including exact moment enumeration and
pointwise tail/prefix/efficient-score identities. The first replicate in all
three settings reproduced bit-for-bit in one process versus four workers.
All source/output hashes and 18,000 unique estimator records were verified.
No manuscript TeX, bibliography or PDF files were changed.

### Noisy interim measurements and restricted continuation models

`noisy_prefix_design.py`, `benchmark_noisy_prefix.py` and
`noisy_prefix_reporting.py` extend the persistent-response benchmark while
leaving the original estimators and previous outputs unchanged.

The complete 12-cell factorial retains `b in {0.25,0.50}` and varies:

- Observation noise SD `sigma_obs in {0,0.30,0.60}`. The observed state is
  `W_k=X_k+nu_k`, with independent Gaussian errors at every time, including
  baseline. Latent states are never passed to an estimator.
- A **current-proxy working model** using current `W_k`, accumulated
  predecision score and baseline `W_1`, or the same model with current
  `W_k` omitted. Existing action interactions are retained.

The first model is already an approximation to full-history continuation
means when measurements are noisy: current `W_k` and these two summaries
generally do not retain all predictive information from the past. Omitting
current `W_k` adds a deliberate predictor restriction. This is a test of
measurement error and history approximation, not every form of nonlinear
misspecification. Latent dynamics, terminal utility, sample size and
calibration bounds remain as in the previous demonstration.

The target is unchanged by measurement noise. Oracle diagnostics use
known-parameter Kalman filtering of the full **observed** history, with no
latent-state access. If `P_k=Var(X_k | observed history at k)`, initialize
`P_1=sigma_obs^2/(1+sigma_obs^2)` and, for `k<T`, set

```
R_k = rho^2 * P_k + sigma_w^2
P_(k+1) = R_k * sigma_obs^2 / (R_k + sigma_obs^2)
v_update_k = R_k - P_(k+1)
V_observed = p*(1-p) * [
    sum_(k<T) k*rho^(2*(T-k))*v_update_k
    + T*(rho^2*P_T + sigma_w^2 + sigma_m^2)
]
```

The oracle prefix gap is unchanged because its action contrast is still
`b*rho^(T-k)`, and its ideal coefficient remains one. The observed-data
bound replaces the exact-state bound from the preceding benchmark.
Thus these experiments test whether fitted controls and calibration retain
the available benefit; they do not assume that observation noise itself
makes a coefficient below one optimal. In particular, calibration restricted
to `[0,1]` cannot enlarge an attenuated control.

```powershell
python -m simulation_study.benchmark_noisy_prefix --n 300 --r 1000 --workers 8 --plot
```

The complete factorial and source hashes are frozen before benchmark
fitting. Methods and working models share data and folds; noise levels
share latent trajectories and standardized observation errors within each
treatment strength and replicate. Each setting reports all six estimators,
including two observed-history oracle diagnostics. `paired_comparisons.csv`
includes both comparisons against plain tail and a direct
**calibrated / unit** comparison, with paired variance and MSE ratios and
pointwise bootstrap intervals. These intervals describe Monte Carlo
uncertainty and are not simultaneous inference over the factorial.

#### Noisy-state robustness results

Saved outputs are in `output/noisy_prefix_20261020/`. The fresh run used
1,000 paired replicates per cell, 300 participants, 40 opportunities,
five outer folds, three inner folds, seed 20261022 and 2,000 paired
bootstrap resamples. All 12 cells were retained. Each replicate supplies
both working models, and noise variants use common random numbers.

The table reports sampling-variance reductions relative to the feasible
plain-tail estimator in the **same cell**, followed by a direct calibrated
versus unit variance ratio. Positive reductions indicate improvement;
a calibrated/unit ratio above one favors unit subtraction. Intervals are
pointwise 95% Monte Carlo intervals, not multiplicity-adjusted statements.

| b | Noise SD | Working model | Unit reduction | Calibrated reduction | Calibrated / unit variance (95% MC interval) |
| --- | --- | --- | --- | --- | --- |
| 0.25 | 0.0 | Current proxy | 24.63% | 22.77% | 1.0247 (1.0084, 1.0412) |
| 0.25 | 0.3 | Current proxy | 14.56% | 12.73% | 1.0213 (1.0041, 1.0386) |
| 0.25 | 0.6 | Current proxy | 12.35% | 10.54% | 1.0207 (1.0029, 1.0406) |
| 0.25 | 0.0 | Current omitted | 11.54% | 9.83% | 1.0193 (1.0021, 1.0394) |
| 0.25 | 0.3 | Current omitted | 11.54% | 9.97% | 1.0177 (1.0011, 1.0358) |
| 0.25 | 0.6 | Current omitted | 11.37% | 9.90% | 1.0165 (0.9995, 1.0340) |
| 0.50 | 0.0 | Current proxy | 54.92% | 54.87% | 1.0012 (0.9879, 1.0148) |
| 0.50 | 0.3 | Current proxy | 40.04% | 39.68% | 1.0060 (0.9942, 1.0179) |
| 0.50 | 0.6 | Current proxy | 33.88% | 33.51% | 1.0056 (0.9920, 1.0210) |
| 0.50 | 0.0 | Current omitted | 30.54% | 30.44% | 1.0014 (0.9866, 1.0163) |
| 0.50 | 0.3 | Current omitted | 30.57% | 30.46% | 1.0015 (0.9866, 1.0167) |
| 0.50 | 0.6 | Current omitted | 30.49% | 30.39% | 1.0015 (0.9876, 1.0164) |

Calibrated past-score improves on plain tail in every cell: all pointwise
variance and MSE ratio intervals exclude one. At the highest noise level,
the calibrated reductions are 10.54% (7.16%, 13.95%) and
33.51% (28.59%, 38.22%) with current proxies, and
9.90% (6.28%, 13.35%) and 30.39% (25.55%, 35.01%) with current
measurements omitted.

There is no evidence of an added benefit from calibration over unit
subtraction in this factorial. All 12 variance and MSE point estimates
favor unit subtraction. Calibration adds 1.65-2.47% variance in the
moderate-effect cells; five of their six pointwise intervals exclude one.
The 0.12-0.60% costs in strong-effect cells are not distinguishable from
Monte Carlo noise. This supports retaining the simpler unit correction
for these particular settings, not a universal ranking of calibrations.

Mean calibration coefficients range from 0.769 to 0.855 for moderate
effects and 0.899 to 0.945 for strong effects. Shrinkage occurs, but it
does not improve the final estimator comparison. The exact oracle optimum
is still one, and fitted inner-fold controls differ from the final
outer-training controls; finite-sample calibration therefore need not
deliver the population projection improvement. A constrained coefficient
also cannot enlarge a control whose action contrast is attenuated.

Calibrated-prefix coverage ranges from 94.0% to 95.1%, with roughly
0.7-0.8 percentage-point Monte Carlo standard errors. Calibrated biases
are within 1.03 Monte Carlo standard errors; across all six methods the
largest absolute bias is 1.86 Monte Carlo standard errors. The direct
MSE comparisons agree with the variance comparisons, so these conclusions
are not driven by an apparent bias/variance tradeoff. The current ridge
comparator has variance ratios 1.164-1.210 for moderate effects and
0.875-0.968 for strong effects relative to plain tail.

Surviving gains do not mean measurement error is harmless. With the
current-proxy learner, calibrated sampling variance increases by 22.1%
and 37.9% between noise SD zero and 0.6 in the moderate and strong cases.
The full-observed-history efficiency bound increases by only 3.04%.
Thus much of the feasible loss reflects the compressed continuation
learner's use of observed history, rather than an irrecoverable
measurement-information loss. At noise SD 0.6, calibrated variance is
about 1.16 and 1.49 times the observed-history bound with current proxies,
and 1.17 and 1.56 times the bound with current measurement omitted.
These are Monte Carlo estimates relative to an asymptotic bound; values
slightly below one in other cells do not establish super-efficiency.

The practical conclusion is that the structural past-score correction remains
useful under these measurement and predictor restrictions, while scalar
shrinkage does not repair the lost continuation information. Better use
of the observed history is the more promising next refinement in this
mechanism. These results do not cover every nonlinear continuation error,
differential measurement error, adaptive randomization or weak-signal case.

Validation: all 107 tests passed. Independent exact-moment enumeration
checked noisy-history filtering against full Gaussian conditioning and
the influence function against direct score projection. All 72 first-replicate
estimates reproduced bit-for-bit with one process versus eight workers.
All source/output hashes and 72,000 unique estimator records were checked,
and an independent audit recomputed all 72 summary rows exactly.
Both figures were visually inspected. No manuscript TeX, bibliography or
PDF files were changed.
