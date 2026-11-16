# LowSalt4Life application

Code for the current paper's LowSalt4Life 2 estimates, the prior-engagement figure, activation-policy
analysis, and supporting backward-fit sensitivity. Participant data are private;
this repository contains reviewed aggregates and a small artificial test fixture.

[Back to the repository](../README.md) · [Public synthetic example](../REPRODUCING.md#try-the-application-with-synthetic-data)

Start with the [run guide](RUN_ANALYSES.md) for installation and analyst commands. The
[analysis reference](REFERENCE.md) preserves detailed estimator specifications,
historical commands, and future-method proposals. The
[shared estimation guide](../incremental_effects/README.md) explains the numerical
routines used by both this application and the simulations.

## Current paper workflows

| Paper component | Command module | Reviewed aggregates |
| --- | --- | --- |
| Main engagement/SBP estimates, the prior-engagement figure, signed directions, and supplemental C/F comparisons | [compare_pooled.py](compare_pooled.py) | [pooled](../results/application/pooled/) |
| Policy updates for alternative day-0/60/120 activations; main result and supplement | [analyze_activation_policy.py](analyze_activation_policy.py) | [activation_policy](../results/application/activation_policy/) |
| Supplemental stage-specific backward-fit diagnostics | [compare_recursive.py](compare_recursive.py) | [recursive_sensitivity](../results/application/recursive_sensitivity/) |

Saved results are reviewed evidence, not destinations for a new run. Each runner
writes to a new private output directory and leaves the manuscript unchanged.
`compare_pooled` verifies approved marginal estimates and paired comparisons
against the immutable five-file aggregate reference under
`results/application/pooled/reference/` before releasing a completed review bundle.
The prior-engagement figure groups those same held-out predictions without refitting by stratum.

## Estimation code map

| Module | Responsibility |
| --- | --- |
| [compare_efficiency.py](compare_efficiency.py) and [analysis.py](analysis.py) preparation helpers | Probability filtering, ordered visit histories, directions, utilities, and pooled Q feature construction |
| [efficiency_comparison.py](efficiency_comparison.py) | Current pooled complete-utility Q fits, nested C/F controls, participant phase-ratio inference, and same-fit curves |
| [render_pooled.py](render_pooled.py) | Aggregate paper tables and the prior-engagement figure inputs |
| [policy_activation.py](policy_activation.py) and [policy_optimization.py](policy_optimization.py) | Pooled gradients and joint covariance for one activation per participant, followed by the uncertainty-aware update |
| [analyze_activation_policy.py](analyze_activation_policy.py) and [render_activation_policy.py](render_activation_policy.py) | Policy execution/export and aggregate summary rendering |
| [recursive_comparison.py](recursive_comparison.py) and [render_recursive.py](render_recursive.py) | Separate stop-aware backward-fit sensitivity and its aggregate outputs |
| [`incremental_effects`](../incremental_effects/README.md) | Shared OLS/ridge solvers, augmented/F arithmetic, participant SE/covariance, and Wald intervals |

Reusable fitting and inference primitives are in the shared numerical implementation.
Application adapters own the working features, participant folds, variable-length
start/future pairs, response routing, and aggregation. The
[detailed map](REFERENCE.md#estimation-code-map) records API contracts.

The phase tables average every eligible start in a phase. Their influence values
use `(X_i - theta*M_i)/mean(M)` over the full participant cohort, including
zero-start participants. Activation policies instead use one first eligible
visit on or after each threshold and average over all represented participants;
participants without activation contribute zero. Joint policy covariance is
already divided by cohort size. These two objectives are not interchangeable.

## Scientific utilities and assumptions

Current engagement utility is the average of **observed** app opening within
30 minutes from each start through recorded follow-up. It describes recorded
eligible opportunities, not daily engagement or all app use. Missing outcomes
remain missing. An undefined future average stops the analysis.

Current SBP utility is the fixed `(baseline_sbp - last_sbp)/10`, positive for
improvement. It is repeated at every start/future pair. Baseline SBP enters Q/F
predictors; final SBP is a response only. The earlier fitted endpoint residualizer
belongs to historical replay.

The current paper uses supplied within-participant row order, including same-day
visits, and assumes each preceding visit's engagement result and observed/missing
status are finalized before the next assignment. Calendar dates do not verify
that timing assumption. Logged probabilities must be the actual conditional
assignment probabilities, and source completeness needs analyst verification.

C/F comparisons share Q fits and participant folds; F training uses inner-held-out
Q contrasts. These post-start controls do not supply the full efficiency bound
for a random-start phase ratio. Personalized-arm policy calculations remain
exploratory because pooled adaptation induces dependence between participants.
See [REFERENCE.md](REFERENCE.md) for the target, timing, and inference qualifications.

## Data contract

One row represents a recorded eligible decision opportunity. The current
preparation preserves source visit order before constructing lags and future
sums/counts. `rand_id` is a numeric compatibility field, not a unique event key
or a visit-order rule.

| Role | Required fields |
| --- | --- |
| Participant and arm | `pid`, `treatment` |
| Baseline predictors | `age`, `gender` |
| Study day and calendar date | `days_in_study`, `date_created` |
| Compatibility field | `rand_id` |
| Action and known probability | `sent_value`, `prob_sent` |
| Engagement and context | `app_open_value`, `message_type` |
| SBP endpoints for the SBP analysis | `baseline_sbp`, `last_sbp` |

The paper's primary arm is `App + JITAI`; `App + Optimized JITAI` is exploratory.
Recognized contexts are `userArrivedAtGroceryStore` and
`userArrivedAtRestaurant`. Actions are 0/1 and eligible probabilities must lie
strictly between 0 and 1. Invalid probabilities stop a run by default; use
`--invalid-prob-action drop` only for an analyst-justified exclusion, as in the
approved run. The audit never silently deduplicates rows or verifies unrecorded
opportunities. SBP requires finite, participant-consistent endpoint copies.

## Private-data workflow

The author requires that raw participant data not be uploaded to OpenAI
(2026-10-20). Develop and test with the existing synthetic fixture. Do not attach,
preview, print, or send private records or participant-level derived quantities
through an AI session. A file path does not authorize reading its contents.

The analyst runs private analyses in a **separate local terminal**, with input,
unreviewed outputs, and logs outside the repository and AI workspace. Review
aggregates locally, including small cells and error logs, before sharing only
the approved aggregate bundle. Keep source data, individual contributions,
fitted models, and private execution/error logs private.

Git ignore rules prevent ordinary Git addition; they do not block agent access,
cloud synchronization, or transmission. These instructions are a workflow
constraint, not an operating-system access boundary. Disabling model training
does not prevent transmission.

## Public execution check

From the repository root:

```bash
uv sync --locked
uv run --locked python -m application_lowsalt4life.compare_pooled --input application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv --out scratch/application/pooled_synthetic_check --synthetic-check --invalid-prob-action drop
```

Use a new output folder if that path already exists. The fixture has only two
fixed-arm participants, so it cannot learn the nested F/calibration controls
or support scientific inference. Deterministic tests with copies of the
artificial trajectories exercise those paths and holdout isolation. Neither
kind of execution check reproduces the study estimates.

## Supporting and historical workflows

`compare_efficiency` retains the broader pooled estimator comparison without the
current paper-bundle/reference gate. `analyze_policy` retains the earlier
single-activation implementation. `analysis`, `analyze_engage_distal`, and
`reproduce_paper` preserve earlier tail tables and fitted SBP adjustment; their
scientific qualifications are detailed in the [reference](REFERENCE.md).

`reproduce_paper` executes frozen sources and checks 37 historical artifacts at
commit `b4f35a5b5f170d9f853000487d21fc7585923f6f`. It requires a local Git checkout
containing that commit and its files, and makes no network request. A ZIP source
download or a shallow clone lacking that history cannot run this replay.
Historical replay is distinct from reproducing the current pooled analysis.
Its optional `--then-compare` invokes the older `compare_efficiency`, not the
current `compare_pooled` paper bundle. See the [run guide](RUN_ANALYSES.md).
