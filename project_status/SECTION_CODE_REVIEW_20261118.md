# Section-by-section code review — November 18, 2026

Reviewed the shared fitting code, all five current simulation/design families,
and the application/policy implementations against the main paper and supplement.
No unresolved scientific fitting, estimand, fold-isolation, or inference defect
was found in the reviewed paths. Motivation-runner edge cases were fixed below.

**Meaning of a checkmark:** the code review for that section is complete within
the stated scope. For theory/prose sections, the row identifies the computational
correspondence or absence of separate code; it does not certify a theorem proof.
This is a code review with independent numerical checks and selected fresh
replicate reproduction, not a full Monte Carlo or private-data reproduction.
The manuscript and PDFs have not been annotated or changed; these checkmarks are
kept in this separate review checklist.

## Main paper

| Check | Section | Reviewed scope and evidence |
| --- | --- | --- |
| ✓ | 1. Introduction | Mapped the described methods and study roles to the current implementations; no standalone computation in this section. |
| ✓ | 2. Setup and Estimand | Predecision states, assignment probabilities, future utility, and predictable signed directions traced through the shared API and each DGP. Independent policy-value derivatives agree with score targets. |
| ✓ | 3. Identification | Direct scores, conditional action contrasts, and predictable-prefix/tail identities checked by exhaustive finite-law enumeration, including starts after the first decision. |
| ✓ | 4. Estimation | Direct and augmented scores, full versus tail utility, backward Q/derivative fits, OLS/ridge behavior, participant cross-fitting, and covariance scales reviewed. Finite-cell moderation is checked in the application; the general projection theorem has no separate generic API here. |
| ✓ | 5. Efficiency and the Value of Known Randomization | Exclusive C prefix, strictly future F, pre-start F, correction signs, and oracle variance calculations checked independently. Full Q/C/F scores match controls reconstructed directly from conditional raw-score means. |
| ✓ | 6. Pessimistic KL-Calibrated Policy Updates | Joint covariance of the estimated gradient, simultaneous cutoff, improvement sign, KL constraint, probability feasibility, and abstention reviewed; 16 random 3D/4D optimizer cases independently checked. |
| ✓ | 7. Simulation Study | All three continuous-outcome regimes, both sample sizes, DGP timing, Q/F fitting, nested calibration, seeds, paired comparisons, and failure handling checked. A fresh six-cell run and original-seed first-replicate replay passed. |
| ✓ | 8. Application: LowSalt4Life 2 | Complete-utility engagement, SBP sign/scale, participant aggregation, zero-start inclusion, nested nuisance fits, ratios and same-fit curves checked using artificial participants and approved aggregates. No private-data refit. |
| ✓ | 9. Discussion | Computational interpretations remain consistent with the reviewed estimators and reported scope. No separate computation; efficiency and first-order policy qualifications remain. |
| ✓ | Data Availability | Public/synthetic versus restricted inputs mapped; no private participant records accessed. |
| ✓ | Acknowledgments | No executable code to audit. |
| ✓ | Supplementary Material and Reproducibility | Current entry points, retained artifact checks and generation-time/current-code distinction reviewed. |

## Supplement

| Check | Section | Reviewed scope and evidence |
| --- | --- | --- |
| ✓ | S1. Additional LowSalt4Life Application Results | Pooled Q/C/F fits, paired participant comparisons, phase ratios and backward-fit diagnostics reviewed. Independently recomputed 180 ratio SEs and checked held-out fit isolation. |
| ✓ | S1.1. Policy updates starting on days 0, 60, or 120 | One activation per participant, inactive-participant inclusion, shared Q fits, full-cohort covariance and adaptive-arm recommendation suppression checked; 12 covariance reconstructions passed. |
| ✓ | S1.2. Exploratory findings for the personalized policy | Historical replay and reporting routes reviewed with legacy-tail, historical SBP residualization and adaptive-dependence qualifications preserved. These are not treated as current confirmatory estimates. |
| ✓ | S2. Identification Proofs | Computational score/intervention correspondence tested by finite-policy differentiation and exhaustive paths. Formal proof review is outside this code audit. |
| ✓ | S3. Covariance Interpretation and Reporting Scales | Known-probability covariance factors, signed net/movement/KL scales, ratio influence values and participant uncertainty checked. |
| ✓ | S4. Moderation: Identification and Inference | Conditional score identities checked within every starting-history cell of an independent finite law; current finite-cell application aggregation reviewed. General WLS asymptotic proof not separately certified. |
| ✓ | S5. Proofs for the Estimation Results | Corresponding full/tail, distal-outcome and cross-fitted implementations checked, including singular regressions and held-out-outcome perturbations. Proofs themselves not independently certified. |
| ✓ | S6. Assignment Mechanisms and Efficiency | Current known-design score controls and covariance implementation checked against enumerated conditional means and existing exact-law tests. |
| ✓ | S7. The Intrinsic Efficiency Gap | Working/true continuation scores, past-score corrections, derivative continuation routing and efficiency reconstruction reviewed. Temporal-difference and policy-gradient identities have no additional competing implementation. |
| ✓ | S7.6. Efficiency benchmarks | Exact design, oracle variances, pre/post-start corrections and sensitivity settings checked by independent assignment enumeration and Gaussian integration across six boundary/parameter configurations. |
| ✓ | S8. Pessimistic KL-Calibrated Local Policy Updates | Same policy implementation as main Section 6; covariance scale, KL geometry, optimizer comparisons and feasibility checks passed. |
| ✓ | S9. Motivating Example: Design and Results | All 1,024 short paths match both derivative directions at every start; 20 randomized derivative checks pass. First three published-seed replicates reproduce all five metrics exactly. Runner fixes below verified. |
| ✓ | S10. Baseline Estimator Simulation: Design and Results | Binary DGP, weighted utility, truth, shared Q, nested F, C/F signs, folds, SEs and seeds checked. First three original n=300, T=100 replicates reproduced all 18 method rows. Editorial cross-reference issue remains below. |
| ✓ | S11. Signed-Direction Simulation: Design and Results | DGP, omitted working-model moderator, S2/null-S3 directions, discounted utility, exact standardization, Q/folds and inference checked. First three original n=300, T=100 replicates reproduced all 18 method rows. |

## Findings and fixes

All code fixes are confined to
[the motivation runner](../aim1_simulation_example/simulate_future_path_motivation.py).
They do not change the paper's DGP, fitting formulas, random-number sequence, or
published numerical protocol.

| Finding | Resolution |
| --- | --- |
| Repeated direction names duplicated one curve's replicate array and understated its MC SD (factor 0.894427191 for three replicates). | Reject duplicate or empty direction lists before computation. |
| `--r 1 --skip-plots` succeeded with undefined MC SDs/bands. | Require at least two replicates and positive sample size/horizon; reject nonfinite replicate summaries before publishing outputs. |
| Rerunning into a populated output directory overwrote previous results. | Reject populated directories or file destinations before beginning the calculation. |
| `--t 1` divided the plotting x coordinate by zero, failing before manifest creation. Flat finite curves similarly had a zero y range. | Center a single time point, display its mean/band/truth markers, and pad flat y ranges. Added regression coverage and visually inspected the single-time PDF. |

One **editorial issue remains** in [supplement.tex](../supplement.tex), line 1231:
the binary comparison is described as summarized in main Section 7, which now
contains the continuous efficiency experiment. Suggested correction: remove
“summarized in main-text Section~\ref{sec:sim-estimators}” from that sentence.
The scientific simulation specification is unaffected. The manuscript/PDFs were
left unchanged in this code-review task.

## Validation and reproduction scope

- **785 tests passed**, zero failures/skips, in 43.29 seconds on Python 3.12.14.
  The 16 additional cases comprise six independent finite-law core checks and
  ten additional motivation-runner cases.
- All **154 retained artifacts across eight runs** and **five simulation
  families** still verify. `git diff --check` passes.
- The unchanged shared core is checked by the new
  [enumerated-law tests](../tests/test_incremental_effects_enumerated_law.py),
  existing [core regression tests](../tests/test_incremental_effects_core.py),
  [inference tests](../tests/test_shared_inference.py), and adapter tests.
  The independent law includes history-dependent randomization, outcome feedback,
  signed vector directions, signed stage weights, terminal utility and three starts.
- Main experiment: independent Q/F/score reconstruction agrees within `5.7e-14`;
  all eight methods retain validation-fold isolation. A fresh two-replicate run
  per cell completed 12/12 jobs. Original-seed first-replicate replay matches all
  48 estimate/SE/coverage rows within `8.9e-16`.
- Binary/signed experiments: independent transition-matrix calculations at
  horizons 1, 3 and 100 agree with oracle Q within `3.9e-16`, and derivative
  checks within `6.7e-11`. Selected fresh replicate estimates agree with saved
  results within `2.02e-16`; coverage is identical.
- Motivation: first-three-replicate published-seed replay is exact. The ordinary
  n=40, T=12, R=3 example's seven table/figure files are byte-identical before and
  after the runner fixes. Its new manifest appropriately records the new source.
- The [machine-readable receipt](fitting_review_20261118.json) preserves the
  independent numerical checks, source identities and local audit-script paths.
  Scratch scripts/runs are local validation artifacts, not retained paper evidence.

This supports **selected end-to-end reproduction with current code**, in addition
to code review. It does not establish full reproduction of all 1,000 replicates
per study/cell or current-code private trial estimates. The five active families
are defined by [manifest.json](../simulation_study/manifest.json); historical
prototypes outside the paper were covered only to the extent of shared
dependencies and the full existing regression suite.

Shared numerical APIs intentionally require interior probabilities `0 < p < 1`;
the current simulations satisfy that contract. This review does not expand those
helpers to the paper's broader structural-assignment theory. Tests cannot
establish causal assumptions, the application's real source-order timing, or
independence for its historically pooled adaptive policy.

Work is based on `66e564a` plus local uncommitted runner, test and documentation
changes. Saved results, their frozen source/provenance, and all manuscript/PDF
files remain unchanged.
