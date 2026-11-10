# LowSalt4Life analysis reference

Detailed estimator specifications, supporting comparisons, historical workflows,
and future-method proposals are preserved here. For the current paper, start
with [README.md](README.md) and the [run guide](RUN_ANALYSES.md). A workflow
retained below is not automatically part of the current analysis.

This directory contains the reproducible analysis scaffold for the
LowSalt4Life 2 application section in `main.tex`. It is designed to
be run by an analyst with access to the private merged decision-point dataset
`engage_distal.csv`. The repository intentionally does not contain real
LowSalt4Life data.

The checked-in results have one home, [results/application](../results/application/):

| Result | Location |
| --- | --- |
| Current engagement/SBP estimates and Figure 2 | [pooled](../results/application/pooled/) |
| Activation-policy estimates and manuscript summary tables | [activation_policy](../results/application/activation_policy/) |
| Recursive-fit diagnostics cited in the supplement | [recursive_sensitivity](../results/application/recursive_sensitivity/) |

These folders retain complete approved aggregate bundles and their original
run manifests. The pooled folder also holds an immutable `reference/` directory:
its four reference CSVs and original `reference_manifest.json` verify future runs.
Older result sets are recoverable from Git history. `reproduce_paper` reads
the original 37 artifacts and sources from the local Git object database at
pinned commit `b4f35a5b5f170d9f853000487d21fc7585923f6f`; it makes no network
request. Use a Git checkout containing that commit and its files: a ZIP source
download or shallow clone without it cannot replay the historical analysis.
The files are no longer duplicated under this code directory. New private analyses still write
to a new directory outside the repository before disclosure review.

For the next paper run, use **pooled complete-utility estimation and same-fit
Figure 2** in [RUN_ANALYSES.md, Section 0](RUN_ANALYSES.md#0-pooled-complete-utility-results-and-figure-2).
Its entry point is `python -m application_lowsalt4life.compare_pooled`. It
preserves the reviewed pooled Q/F fits, compares both outcomes and C/F
refinements, and adds prior-engagement figure inputs from those same predictions.
A frozen aggregate reference verifies all existing marginal estimates and
paired comparisons before a completed review bundle is released. Results go to
a new private directory under `~/Downloads/analysis_private/`.

The historical and pooled-regression workflows remain available below.
`compare_efficiency` runs the original pooled comparison without the new figure
export and reference gate. `compare_recursive` retains the separate backward-fit
sensitivity, which was highly variable in the returned study run. For the
verified sequence to reproduce the
historical tables, start with [RUN_ANALYSES.md](RUN_ANALYSES.md).
For verified historical replication, use
`python -m application_lowsalt4life.reproduce_paper --input ... --out ...`.
It freezes the original paper code and 37 saved outputs and checks all
reproduced artifacts and original settings. Its private output folder contains
a replication report and historical replay. The optional `--then-compare`
starts the older pooled comparison after a pass; use `compare_pooled` for the
new reference-checked paper bundle and Figure 2 inputs.
The older pooled comparison supports `--outcome both` for engagement and distal blood
pressure, or `--outcome sbp` for blood pressure alone. A combined run writes
`outcome_comparison.csv`, separate `engagement/` and `sbp/` folders, and a root
completion manifest that verifies common participant folds. The default
`--outcome engagement` preserves existing engagement-only commands. See the
two-outcome command and SBP definition in [RUN_ANALYSES.md](RUN_ANALYSES.md).
The guide uses `~/Downloads/engage_distal.csv` and begins with a local engagement
data audit. All analysis runners write `ENGAGEMENT_DATA_AUDIT.txt` and
`engagement_data_audit.json` before fitting; `--audit-only` writes just these
checks where supported. In the pooled, recursive, and activation workflows,
`analysis_scope` records the selected arms and their blocking issues. The
top-level audit still describes all arms. Passing these checks does not establish that the extract contains all source
opportunities, all participants, or app use between opportunities.
The audit treats repeated `(pid, rand_id)` values as a warning: `rand_id` has no
established unique-decision-key contract and does not override source row order.
Repeated calendar dates do not establish duplicate or simultaneous visits.
Identical full input rows require review; the audit does not remove records.

The small CSV in `data/synthetic/engage_distal_synthetic.csv` is artificial and
exists only as a test fixture and executable documentation of the data contract.
It spans all reported study phases, both expected message contexts, two
participants in each paper-facing intervention arm, and one invalid-probability
row used to exercise the positivity handling path.

## Private-data workflow

The author requires that raw participant data not be uploaded to OpenAI
(2026-10-20). Develop and test analysis code using the existing synthetic
fixture. Do not attach, preview, print, or send private records or
participant-level derived quantities through an AI session.

Keep the real CSV and unreviewed outputs in a private location outside this
repository and agent workspace. The analyst should run the prepared analysis
in a separate local terminal, supplying explicit `--input` and `--out` paths.
Review the outputs locally before sharing selected aggregate tables; inspect
small cells and error logs before release. A supplied file path does not
authorize reading its contents into the AI session.

The ignored `data/private/` path prevents ordinary Git addition but does not
block agent access, cloud synchronization, or transmission. Disabling model
training also does not prevent transmission. These documentation instructions
are a workflow constraint, not an enforced operating-system access boundary.

## Data contract

### Estimation code map

The numerical primitives are shared with the simulations in
[`incremental_effects/`](../incremental_effects/README.md). Application modules
define the observed-history features, participant folds, variable-length
start/future pairs, utility responses and participant aggregation. They call
the shared OLS/ridge solvers, augmented/F scores, SEs, covariance and Wald
intervals; they do not maintain separate copies of those calculations.

| Entry point | Estimation owner | Purpose |
| --- | --- | --- |
| `compare_pooled` | `efficiency_comparison` | Current pooled complete-utility results and prior-engagement curves from the same held-out Q/F predictions; checks the approved aggregate reference. |
| `compare_efficiency` | `efficiency_comparison` | Same pooled estimator, broader comparison outputs without the paper bundle/reference gate. |
| `compare_recursive` | `recursive_comparison`, using pooled preparation and summaries | Separate stop-aware backward sensitivity. The response routing and feature model differ from pooled Q; all C/F comparisons within it share Q fits. |
| `analyze_activation_policy` | `policy_activation` | One pooled Q fit per fold supplies the alternative activation thresholds; shared covariance feeds the policy optimizer. |
| `analyze_policy` | `policy_estimation` | One operational start per participant, with plain/C/calibrated/direct gradients and a joint covariance. |
| `analyze_engage_distal` | `analysis` | Historical tail tables and standardized ratios, retained for compatibility and subject to the documented tail-utility caveat. |
| `reproduce_paper` | Frozen Git sources at the recorded reference commit | Exact historical replay; intentionally does not substitute today's implementation. |

For fitting changes, edit `incremental_effects.continuation` unless the change
concerns a working model, stage routing or fold protocol. Cached participant
moments are formed on training participants only and passed to
`ridge_from_moments`; dense stage fits call `ridge_regression`. Pair contributions
are summed within participant before applying the shared inference functions.
The phase ratio uses `(X_i - theta*M_i)/mean(M)` and includes zero-start
participants in the declared cohort. Joint policy covariance is already divided
by the cohort size when passed to the optimizer; do not divide it again.

Current run manifests hash both application sources and their shared-core
dependencies. Historical manifests retain their original hashes. The synthetic
fixture and deterministic copies validate implementation, not study estimates;
private-data reference verification remains an analyst-side check.

Historical table preparation lives in `application_lowsalt4life.analysis`.
Its interface is `prepare_analysis_frame(...)` or `prepare_data(...)` followed
by `make_all_estimates(...)`; tests use that seam directly.
`analyze_engage_distal.py` is its CLI and artifact-writing adapter. The current
pooled comparison reuses preparation helpers and the estimator shown above.

The analysis expects one row per eligible decision point, where a decision point
is a detected grocery-store or restaurant context. Distal outcomes are copied to
each row for ease of use. By default the script looks for
`application_lowsalt4life/data/private/engage_distal.csv`, but the preferred
workflow is to point `--input` at the private file wherever it lives. The
in-repo private path is ignored by git.

The core required columns are:

| Role | Column(s) |
| --- | --- |
| Participant identifier | `pid` |
| Baseline predictors | `age`, `gender` |
| Treatment arm | `treatment` |
| Study phase and recorded calendar date | `days_in_study`, `date_created` |
| Numeric compatibility field | `rand_id` |
| Treatment sent | `sent_value` |
| Known randomization probability | `prob_sent` |
| Proximal engagement outcome | `app_open_value` |
| Current message context/moderator | `message_type` |
| Distal endpoint level | `last_sbp` |
| Baseline control for distal endpoint | `baseline_sbp` |

Rows are assumed eligible; therefore `prob_sent` should be strictly between 0
and 1. The expected treatment-arm values are `App + JITAI` and
`App + Optimized JITAI`. The main paper-facing table uses `App + JITAI`; the
optimized arm is written as an exploratory diagnostic because its online
learning algorithm pooled information across users. The expected `message_type` values are
`userArrivedAtGroceryStore` and `userArrivedAtRestaurant`.

## Scientific utilities

The primary utility for a starting decision time \(t\) is the participant's
future average app opening:

```text
mean(app_open_value from t through that participant's final observed decision point)
```

The current paper's distal utility is one fixed participant-level terminal
change, repeated at every starting/future pair:

```text
(baseline_sbp - last_sbp) / 10
```

Positive derivatives favor lower final SBP, in 10-mmHg improvement units per
unit log-odds tilt. Baseline SBP is a Q/F predictor; final SBP is a response
only. No fitted endpoint residualizer is used in the current pooled or
activation-policy analysis.

The historical manuscript-table pipeline instead used
`-0.1 * baseline-adjusted last_sbp`, with its adjustment fitted on the full
repeated-row extract. A fixed baseline-only function preserves the population
policy derivative under the randomization/start assumptions; that observation
does not validate this fitted historical adjustment. Its magnitudes and
variance need not match the current change-score analysis. Historical replay
preserves that earlier specification rather than substituting today's utility.

## Directions and moderators

The generated code estimates four adapted directions:

1. A dosage tilt, \(g_u(H_u)=1\), which locally increases the future log-odds of
   sending a notification at all eligible future decision points.
2. A smoothed current-policy direction,
   `clip((prob_sent - reference) / width, -1, 1)`, which locally amplifies the
   logged randomization policy relative to a reference probability.
3. A message-context reallocation, \(g_u=1\) at grocery-store opportunities and
   \(g_u=-1\) at restaurant opportunities.
4. A prior-engagement reallocation, \(g_u=1\) if the previous eligible decision
   point had `app_open_value = 1`, \(g_u=-1\) if it had `app_open_value = 0`,
   and \(g_u=0\) when no prior engagement value is available.

All four directions use information available before treatment assignment at
the current decision point. Estimates are reported by starting-time phase:

- first 2 months: `days_in_study < 60`;
- months 3--4: `60 <= days_in_study < 120`;
- months 5--6: `days_in_study >= 120`.

The appendix table reports message-type moderation by conditioning on the
current starting decision-point value of `message_type`.

## Supporting efficiency comparison

`compare_efficiency.py` retains the broader estimator comparison separately
from the historical manuscript-table pipeline. For the current reference-checked
paper bundle and same-fit Figure 2, use `compare_pooled` in the
[run guide](RUN_ANALYSES.md#0-pooled-complete-utility-results-and-figure-2).
The broader comparison does not edit manuscript files or regenerate simulations. It uses the fixed `App + JITAI` arm, common starting decisions,
and common participant folds.

For distal blood pressure, the new comparison uses fixed baseline-to-final
improvement `(baseline_sbp - last_sbp)/10`, with the participant's terminal
response repeated at every starting/future pair. All methods share the same
Q fits; C and F are added using the same nested participant folds as engagement.
Baseline SBP is a predictable Q/F feature, and final SBP is never a predictor.
This avoids reusing the historical full-extract fitted baseline residualizer.
Under the randomization/start assumptions, this baseline-only adjustment leaves
the population policy derivative unchanged; finite estimates and variances
need not equal the historical direct-score table. Historical replay remains
unchanged. SBP has no removed engagement tail and uses only `full_utility`.

SBP-specific aggregate audits reject missing, nonfinite or inconsistent
participant endpoint copies, with roundoff tolerance `1e-10` mmHg; no complete
cases are silently selected and no endpoint values are filled. A failed SBP
stage preserves any completed engagement results, and vice versa. In both-mode,
review root `status: complete` and `common_participant_folds: true` before a
matched comparison. Each outcome retains its own paired-difference and fitting
diagnostics; rank/fallback warnings are not evidence of an efficiency gain.

The future-average utility divides by a realized future observation count.
Removing earlier rewards after dividing them by that count is not generally
a predictable-prefix operation. Consequently the comparison reports:

- `full_utility`: plain augmentation, unit past-score subtraction, and past-score
  plus post-start F. Calibrated past-score, an F-only restricted model, and
  direct score are supporting comparisons. Each Q regression uses the
  complete future-average utility as its response. This preserves the
  existing scientific target without discarding a nonpredictable prefix.
- `legacy_tail`: the original tail augmentation and its unit/calibrated prefix
  versions. These are assumption-dependent diagnostics. A mean-zero prefix
  control cannot repair the original tail construction's target mismatch.

The code key `unit_prefix` means **past-score correction**; it does not add
back the removed utility prefix. The primary new F method is
`past_score_post_f`; `past_score_post_f_restricted` changes only the F model.
Both reuse exactly the same Q fits and starting decisions. The F fit uses
inner-held-out Q contrasts from outer training participants. It includes
only decisions at or after each start and does not impose zero F simply
because a row happens to be the last observed one.

All prediction features are available before the relevant assignment; future
counts appear in the regression response, not in the features. The prefix
control uses the accumulated direction-weighted treatment score strictly
before the current decision. Its contrast is multiplied by the current
centered treatment, without an additional current-direction factor.
The comparison defaults to `--engagement-history ordered`. `date_created`
records a calendar date; the source row order within each participant supplies
the chronological randomized-visit sequence, including multiple visits on one
day. Current preparation restores that order before constructing lagged
engagement and future sums/counts. Neither dates nor `rand_id` are used to
reorder same-day visits.

The paper **assumes** that the previous visit's 30-minute engagement result
and observed/missing status are finalized before the next randomized visit.
This is an analysis assumption, not a timing fact verified from calendar dates.
Under it, C includes every strictly earlier action since the selected start,
including actions earlier on the same day. F's history includes finalized
engagement outcomes from earlier visits. All retained rows are preserved;
missing engagement remains missing, and the previous-result indicators and
prior-engagement direction are zero when the preceding value is missing.

This preparation can change current estimates if earlier sorting changed
within-day order, so rerun both engagement and SBP comparisons. The frozen
historical replay is unchanged. Optional `completed` and `previous` modes
provide the earlier clock-based diagnostics when genuine assignment timestamps
are supplied; they are not appropriate defaults for the calendar-date extract.
The manifest records the chosen history convention and labels availability
as assumed rather than empirically verified. Logged probabilities must still
be the actual conditional randomization probabilities at each ordered visit.

For each outer training set, inner participant folds supply held-out
contributions for calibration. For a phase and direction let `X_i`, `Z_i`,
and `M_i` be participant totals of the plain contribution, control, and number
of starting decisions. Define

```text
RX_i = X_i - (sum X / sum M) M_i
RZ_i = Z_i - (sum Z / sum M) M_i
lambda = clip(sum RX_i RZ_i / sum RZ_i^2, 0, 1)
```

This minimizes the empirical ratio influence-function variance in the inner
sample. The outer validation correction subtracts `lambda * Z_i` without
centering `Z_i`. Participants absent from a phase contribute zero totals.
Standard errors use participant-level ratio influence values; paired
differences retain within-participant covariance. These are asymptotic Wald
calculations, conditional on stable nuisance/calibration limits, not exact
small-sample guarantees. Estimated SE reductions are not proof of true
efficiency improvements.

The runner stops on starts with no observed future engagement rather than
silently conditioning on their future-dependent exclusion. Invalid
randomization probabilities also stop the run by default. An analyst must
resolve such cases before interpreting results; `--invalid-prob-action drop`
is available for a justified exclusion rule and is recorded in the manifest.

### Commands for Windows PowerShell

Run these in a separate local PowerShell terminal with Python 3.11 or newer.
Change the first path if the repository is elsewhere. Dependency installation
uses the network; the analysis itself makes no network or model-API calls.
If you already use the tracked lockfile, `uv sync --locked --no-dev` can replace
the venv/pip setup below.

```powershell
Set-Location "$env:USERPROFILE\Documents\GitHub\Incremental_Excursion_Effects"
git pull --ff-only
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install 'numpy>=2.0' 'pandas>=2.0'
$analysisPython = (Resolve-Path '.\.venv\Scripts\python.exe').Path
```

Optional execution check using the repository's existing artificial fixture:

```powershell
& $analysisPython -m application_lowsalt4life.compare_efficiency `
  --input '.\application_lowsalt4life\data\synthetic\engage_distal_synthetic.csv' `
  --out '.\scratch\application\efficiency_synthetic_check' `
  --synthetic-check --invalid-prob-action drop
```

The fixture has only two fixed-arm participants. Nested calibration and F
training are unavailable, so the CLI explicitly uses `lambda=0` and `F=0`
and suppresses inference. Deterministic tests using copies of the fixed
artificial trajectories exercise learned F, calibration, and holdout isolation.
Neither is a simulation study or evidence of an efficiency gain.

For the private analysis, place the input at the path below or change
`$analysisPrivate` to its actual private folder, outside the repository.
A timestamp creates a new result directory; existing results are preserved.

```powershell
$analysisPrivate = Join-Path $env:USERPROFILE 'Downloads'
$analysisRun = 'efficiency_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
$analysisOutput = Join-Path $analysisPrivate "lowsalt4life_outputs\$analysisRun"
& $analysisPython -m application_lowsalt4life.compare_efficiency `
  --input (Join-Path $analysisPrivate 'engage_distal.csv') `
  --out $analysisOutput --seed 20261020 --outer-folds 5 --inner-folds 3 `
  --engagement-history ordered
if ($LASTEXITCODE -ne 0) { throw 'Comparison failed; inspect its local log.' }
Write-Host "Review results locally in $analysisOutput"
```

### Commands for macOS Terminal

Use Python 3.11 or newer. Change the repository/private paths if needed.
Run in your own local terminal; the analysis does not transmit data.

```bash
cd "$HOME/Documents/GitHub/Incremental_Excursion_Effects"
git pull --ff-only
python3 -m venv .venv
.venv/bin/python -m pip install 'numpy>=2.0' 'pandas>=2.0'

analysis_run="efficiency_$(date +%Y%m%d_%H%M%S)"
analysis_output="$HOME/Downloads/lowsalt4life_outputs/$analysis_run"
.venv/bin/python -m application_lowsalt4life.compare_efficiency \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$analysis_output" --seed 20261020 --outer-folds 5 --inner-folds 3 \
  --engagement-history ordered
```

Check that the command reports success and that `efficiency_manifest.json`
has `status: complete` before reviewing its tables. Optional macOS fixture check:

```bash
.venv/bin/python -m application_lowsalt4life.compare_efficiency \
  --input application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv \
  --out "scratch/application/efficiency_synthetic_check_$(date +%Y%m%d_%H%M%S)" \
  --synthetic-check --invalid-prob-action drop
```

The computation uses local NumPy/pandas and makes no network or model-API
calls. It does not install dependencies during a run. Input paths, filenames,
participant IDs, fitted models, and participant-level contributions are not
exported in the result tables or manifest. Unexpected errors are recorded in
`comparison_error.log` inside the selected local output folder; keep that log
private and inspect it locally.

### Outputs and handoff for the paper

Review these outputs locally before sharing:

- `efficiency_paper_candidates.csv`: the primary three-method dosage comparison
  by phase, with readable labels, estimates, CIs, and SE ratios to plain and
  past-score augmentation; these are candidates for review, not automatic paper edits;
- `efficiency_primary_dosage.csv`: dosage estimates including supporting methods
  and the clearly labeled legacy-tail diagnostic;
- `efficiency_estimates.csv`: all prespecified directions, estimates, SEs,
  intervals, and SE/variance ratios relative to each family's plain method;
- `efficiency_paired_differences.csv`: paired changes and their uncertainty;
- `efficiency_calibration.csv`: aggregate training-fold coefficients and
  fallback diagnostics;
- `efficiency_future_score.csv`: aggregate F training diagnostics, including
  rank, residual size, response source, and fallback status;
- `engagement_data_audit.json` and `ENGAGEMENT_DATA_AUDIT.txt`: raw and retained
  engagement coverage, sent/unsent missingness, follow-up, and source-completeness
  limitations; these are also available before fitting with `--audit-only`;
- `efficiency_manifest.json` and `READ_ME.txt`: settings, source hashes,
  target/assumption notes, and limitations.

The runner refuses to overwrite a nonempty output directory. Small-cell
disclosure review remains the analyst's responsibility. Existing manuscript
tables remain unchanged until the private analysis has been reviewed.

After approving the aggregate files for sharing, share only the named aggregate
files or the current runner's allowlisted review ZIP. Keep staging copies
outside the repository. A reviewed replacement belongs under
`results/application/` with its complete provenance; do not create another
dated result tree beside the current results. Do not copy the input CSV,
error logs, fitted models, or participant contributions. The completed manifest
records source and output hashes so the later paper update can identify the
exact analysis. No manuscript file is written by this runner.

## Phase activation policies: current pooled analysis

Use `analyze_activation_policy.py` for the agreed policy-update analysis. It
uses pooled complete-utility augmentation without C/F corrections and examines
three **separate activation scenarios**: the first eligible visit on or after
study day 0, 60, or 120, labeled 0--2, 2--4, and 4--6 months. The trial policy
continues before activation; the proposed update then continues through the
remaining observed follow-up. These scenarios are not combined into a single
policy with three changes. The day is a lower activation threshold, without
an upper phase cutoff.

The pooled regressions share information across start/future-decision pairs,
using participant cross-fitting, seed 20260702, five outer folds, and ridge
penalty `1e-6`. The operational policy objective uses one starting visit per
participant. It differs from averaging all eligible starts in a phase in the
paper's effect tables. Every represented participant in the selected arm
remains in the denominator; those with no activation contribute zero. The
runner does not identify enrolled participants absent entirely from the CSV.

The two utilities match the current paper: observed future-average app opening
and fixed `(baseline_sbp - last_sbp)/10` improvement. The supplied within-person
row order defines visit order. As agreed for the paper, preceding engagement
and its observed/missing status are assumed finalized before the next visit;
calendar-day dates do not verify this assumption. Missing outcomes are not
zeros, and participants or future assignments are not silently removed to
obtain a result.

The fixed arm uses the three tested policy features jointly: dosage,
grocery-versus-restaurant context, and prior engagement. The personalized arm
also includes amplification of its logged probability, using the existing
reference 0.8 and smoothing width 0.05. The amplification feature is computed
from the **reference logged probability**, not from the updated probability.
Continuation-model predictors are not automatically added to the policy class.

The runner computes the full gradient covariance and future-path KL metric.
It reports the plug-in candidate and the uncertainty-aware candidate, allowing
the fixed-arm recommendation to retain the current policy. Default family
alpha is 0.05, divided across the three activations and both selected outcomes
(six fixed-arm decisions when both outcomes are requested). The feature
ellipsoid simultaneously covers coefficient choices and the preset budget
grid; no additional budget correction is needed. The primary KL budget is
0.01 nats per participant's remaining path, with 0.005 and 0.02 sensitivity
budgets. Equal path budgets do not imply equal per-decision changes across
activation times. Singular covariance or metric gives an explicit unavailable
result; features are not dropped to manufacture a recommendation.

Personalized-arm calculations are **exploratory around the realized logged
reference policy**. Its shared learning algorithm couples participants and
policy responses. The participant covariance and nominal lower bound do not
validate a cohort-wide causal policy derivative or a policy recommendation.
The compact personalized-arm tables explicitly withhold certification.

Probability restrictions are imposed by shrinking the coefficient vector,
not by clipping the resulting probabilities. The new runner defaults to
nearly unrestricted bounds `[1e-9, 1 - 1e-9]`; optional narrower bounds must
contain the logged reference probabilities. Fixed-arm checks cover all six
context/prior-engagement patterns. Personalized-arm checks cover those patterns
throughout the reported logged-probability interval, including between observed
values; they make no guarantee outside that interval. The exact reference
diagnostic uses `KL(q || p)` at logged histories. These are local, first-order
analyses, not finite policy-value certificates or deployments.

From your Mac repository, run:

```bash
git pull --ff-only
uv sync --locked
uv run --locked python -m application_lowsalt4life.analyze_activation_policy \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/analysis_private/activation_policy_$(date +%Y%m%d_%H%M%S)" \
  --arm both --outcome both --activation-days 0 60 120 \
  --kl-budgets 0.005 0.01 0.02 --primary-kl-budget 0.01 --alpha 0.05 \
  --seed 20260702 --outer-folds 5 --ridge 1e-6 \
  --engagement-history ordered --invalid-prob-action drop \
  --expect-primary-participants 101 --expect-primary-starts 4831
```

The count guards stop a changed fixed-arm sample before fitting. Private input
and output must remain outside the repository, and the output directory must
be new or empty. For a public execution check, use the existing artificial
fixture with `--synthetic-check` and omit the real-data count guards; no
scientific recommendation is available from that check.

Read the compact phase tables under `paper/` first. The primary-budget tables
report activation, active participant count, update/retain or exploratory
status, and estimated first-order gain and lower bound. Full gradients,
covariance/metric matrices, candidate coefficients, probability profiles, KL
diagnostics, and budget sensitivity are retained as aggregates with source
and output hashes in `activation_manifest.json`.

After local disclosure review, share only
`activation_policy_review_bundle.zip`. The archive uses an explicit allowlist;
it contains no input data, participant identities or contributions, fitted
nuisance models, individual probabilities, private input fingerprints, or error logs.
Keep the complete output folder and any error log private. New local runs do
not overwrite existing paper artifacts.

The reviewed run used in the manuscript is at
[results/application/activation_policy](../results/application/activation_policy/).
Its original aggregate files, run manifest, and `paper_summary/` tables are
preserved. The manuscript uses those saved tables directly. To regenerate the
five compact summary tables from the repository root, extract the recorded
analysis sources into scratch and run the current renderer:

```bash
mkdir -p scratch
git archive --format=zip --output=scratch/activation-source.zip 7a67f50774a045d541799b078f800b0c53c7bc61 ':(glob)application_lowsalt4life/*.py'
uv run --locked python -m zipfile -e scratch/activation-source.zip scratch/activation-source
uv run --locked python -m application_lowsalt4life.render_activation_policy \
  --input results/application/activation_policy \
  --analysis-source-root scratch/activation-source \
  --out scratch/activation_paper_summary
```

The current renderer reads historical source files only to verify their
hashes. For a bundle generated from the current checkout, omit
`--analysis-source-root`. New activation manifests hash source text with
CRLF normalized to LF and record exact-byte digests for the exported
aggregates. For older manifests, the verifier accepts a matching digest under
the original LF or CRLF convention. Changes to a source expression or a
reported value still fail verification. The tables retain the narrow late-BP finding, its
direct-score sensitivity, and the exploratory status of personalized-arm
calculations.

## Historical single-activation policy runner

The following documents the earlier `analyze_policy.py` implementation. Use
the current `analyze_activation_policy.py` command above for the agreed pooled,
both-outcome, three-activation analysis.

The separate `analyze_policy.py` runner prepares a first-order policy
recommendation using the same private local input. It does not use the
phase-pooled comparison estimates as if they defined a deployable policy:
it recomputes the gradients and their joint covariance for a single
operational start.

The ordered-history option above applies to the comparison pipeline. This
separate policy runner retains its existing timestamp checks.

The default activation is the **first eligible decision on or after study
day 60**. Before activation, retain the trial policy. From activation onward,
apply

```text
logit(q) = logit(0.8) + eta_dosage
          + eta_context * context + eta_prior * prior_engagement
```

Here context is +1 for grocery and -1 for restaurant opportunities. Prior
engagement is +1 or -1 for the previous eligible outcome, and zero when it is
unavailable or its 30-minute measurement window has not finished. Observed
short-gap records fail the current timing check rather than silently changing
the fitted history or direction. The runner requires the fixed arm's
randomization probability to be 0.8 and recognizes the two study contexts.
The identically zero logged-policy-amplification direction is excluded.

The utility is the future average of recorded app openings from activation
through observed follow-up. Participants without an eligible activation
contribute zero utility, gradients, and metric. All fixed-arm participants
represented in the input remain in the population denominator. A decision-level
CSV cannot identify enrolled participants absent entirely; a complete enrollment
roster would be needed to target that broader population.
The intervention cannot change whether
activation occurs, because it leaves the policy unchanged until activation.
A zero observed-outcome count at the selected start stops the run. A missing
outcome later in the path does not remove that decision's treatment score.

Unit-prefix subtraction is the prespecified primary estimator, with plain,
calibrated-prefix, and direct-score gradients reported as sensitivity checks.
All use full-utility regression and common participant folds. This target has
one contribution vector per participant, so calibration centers participant
contributions over the full population, including zero contributions from
inactive participants. The joint covariance is the sample covariance of those
vectors divided by the total participant count.

For the chosen estimator, the recommendation maximizes the simultaneous
first-order lower bound within an empirical local KL ball:

```text
LCB(eta) = eta' gradient - sqrt(chi_square_3(1-alpha) * eta' V eta)
0.5 * eta' M eta <= kl_budget
```

`V` is the covariance of the estimated gradient, already divided by participant
count. `M` averages the sum of `p(1-p) h h'` over post-activation decisions
across all participants. The default budget is 0.01 nats per participant and
the default confidence level is 95%. A nonpositive maximum or a rank-deficient
covariance/metric yields abstention. Unsupported directions are not silently
removed and covariance uncertainty is not replaced by a numerical ridge.

To respect the default probability bounds [0.1, 0.9], the whole candidate
coefficient vector is shrunk if needed, checking **all six possible context
and prior-engagement patterns**, including patterns absent from the dataset.
This preserves the sign of the first-order bound. It gives a conservative
feasible update, not necessarily the maximizer under both constraints.
There is no post-optimization probability clipping.

The bound is asymptotic and first-order; it does not certify a finite
improvement in policy value. The estimated metric does not certify a population
KL constraint. The additional reference-path KL diagnostic averages
`KL(Bernoulli(p) || Bernoulli(q))` over logged histories and all participants.
Neither that diagnostic nor the probability-shift summaries predict the
histories that the changed policy would generate.

Prespecify activation day, estimator, features, budget, and confidence level
before inspecting private results. Only the chosen estimator produces a policy
recommendation; selecting the most favorable estimator afterward is not covered
by its confidence statement. No policy is deployed by this runner.

### Policy commands

Use the same `Set-Location` and `$analysisPython` setup above in a separate
PowerShell terminal. For the existing synthetic fixture:

```powershell
& $analysisPython -m application_lowsalt4life.analyze_policy `
  --input '.\application_lowsalt4life\data\synthetic\engage_distal_synthetic.csv' `
  --out '.\scratch\application\policy_synthetic_check' `
  --synthetic-check --invalid-prob-action drop
```

The two-participant fixture cannot support a three-dimensional confidence
ellipsoid. Its run deliberately returns **no scientific recommendation and a
zero update**. Deterministic tests using fixed vectors/matrices and copies of
the existing artificial trajectories check the estimation and optimizer.
No new simulations are involved.

For private data, replace both example paths and use a new output directory:

```powershell
& $analysisPython -m application_lowsalt4life.analyze_policy `
  --input 'D:\PrivateResearch\LowSalt4Life\engage_distal.csv' `
  --out 'D:\PrivateResearch\LowSalt4Life\policy_analysis_20261020' `
  --start-day 60 --estimator unit_prefix --kl-budget 0.01 --alpha 0.05 `
  --probability-min 0.1 --probability-max 0.9 `
  --seed 20261020 --outer-folds 5 --inner-folds 3
```

Read `policy_recommendation.json` first for the update-or-abstain decision,
coefficients, first-order lower bound, and aggregate probability shifts.
`policy_gradients.csv`, `policy_covariance.csv`, `policy_metric.csv`, and
`policy_calibration.csv` provide aggregate diagnostics.
`policy_state_probabilities.csv` describes the six policy-feature patterns,
not participant-specific probabilities. `policy_manifest.json` and
`READ_ME.txt` record settings and limitations.

No participant records, individual gradients, fitted models, or row-level
probabilities are exported. Review all aggregates locally before sharing.
Keep `policy_error.log` private if a failed run creates it. Both input and
output must be outside the repository for a private run; a nonempty output
directory is never overwritten.

## Analyst protocol for the efficiency comparison

The post-start F comparison is implemented (updated 2026-10-21), using the
same `compare_efficiency` command above. It has been validated only on the
fixed synthetic fixture and deterministic checks. No private-data result is
available from this preparation. All-time ratio refinement remains proposed.

The practical question is whether each added correction gives a meaningfully
narrower interval without making the answer depend strongly on the fitted
model, the fold assignment, or a few participants. Compare both the change in
the effect estimate and the change in uncertainty. The trial can show whether
the refinement is useful in this application; it cannot establish its true
efficiency gap from one observed dataset.

| Stage | Available now | Additional work needed |
| --- | --- | --- |
| Phase comparison | `compare_efficiency`: full utility, past-score, post-start F, restricted F, calibrated past-score, and direct score | Local analyst run and review of approved aggregates |
| Operational policy | `analyze_activation_policy`: pooled complete utility, three activation scenarios, both outcomes and arms | Local analyst run; personalized-arm calculations remain exploratory |
| Post-start F control | Implemented in the same comparison, with full/restricted F models and common Q fits | Local analyst run and stability review |
| All-time ratio projection | Specification below only | Separate derivation, implementation, and checks; not supplied by adding post-start F |

### 1. Fix the analysis and audit the target locally

Start with the primary fixed `App + JITAI` arm, dosage direction, app-opening
utility, and the existing three phases. Confirm the arm labels and known
randomization probabilities against the trial documentation and logging;
do not treat the optimized arm as if it had the same participant-independent
randomization design. Record the eligibility rules, participant count,
decision count, starts per phase, and participants with no starts in each
phase. Check whether an enrollment roster is needed to identify participants
entirely absent from the decision CSV. Keep the population and handling of
invalid probabilities or undefined utilities fixed across estimators.

For each start s, the target utility U_s remains the average of recorded
future app-opening outcomes, with its realized future observation count.
The default ordered analysis uses the chronological source sequence and the
stated assumption that earlier visits' engagement results and observation
status are finalized before the next randomized visit. Repeated calendar
dates require no additional timing reconstruction for this working assumption.
Audit observed/missing outcomes and coverage descriptively; external
completeness remains unverified. Follow-up length, future counts, and eventual
last-record status may enter a response, but not a predictor used before they
are known.

Use `full_utility` as the comparison's primary base: its continuation
regressions target the complete U_s. This preserves the recorded-average
target without assuming that an observed outcome prefix divided by the
eventual count is predictable. The historical `legacy_tail` analysis makes
that extra assumption; a mean-zero prefix control does not repair a mismatch
in its base estimating equation. Keep it a labeled diagnostic. Recompute and
review the full-utility results before replacing historical manuscript tables
or removing their target caveat.

### 2. Run the implemented comparison with common participant folds

The first private run is the existing `compare_efficiency` command above.
Compare direct score, plain full-utility augmentation, unit past-score, post-start
F, restricted F, and calibrated past-score using the same participants, starts, directions, outer
folds, and fitted Q functions. Assign participant folds independently of
outcomes and trajectories; all records for one participant stay together.
Calibration uses only the outer training participants and the existing inner
participant folds. Validation participants must not supply outcomes to any
fit, feature selection, tuning, or calibration used to evaluate them.

Before examining results, specify a primary fold assignment and a small set
of repeat assignments and model sensitivities. Repeat the same comparison
under each assignment, sharing folds and fits across its estimator choices.
Report the primary analysis and all prespecified sensitivities; do not choose
the seed or model with the smallest reported SE. Repeated folds describe
sensitivity to nuisance fitting, not independent replications of the trial.

### 3. Assess the implemented post-start F correction

The primary three-method comparison is full-utility augmentation, its unit
past-score correction, and past-score plus **post-start F**. Direct score,
calibrated past-score, and restricted F are supporting comparisons. The same
fitted Q functions are reused, so adding F is the change being assessed.

For variable-length, irregular records, a pooled continuation regression
targets F directly. With full-utility treatment contrasts delta_(s,u), define

```text
J_(s,k) = sum_(u>k) p_u(1-p_u) g_u delta_(s,u)
F_(s,k) = Delta_k E[J_(s,k) | H_k,A_k].
```

Here Delta_k is the fitted difference between treatment 1 and 0 at the
current history. Within each outer training set, inner participant folds
generate held-out Q contrasts for the responses J. The runner fits J on
predictable start/current-history features and treatment, then applies the
fitted action contrast to outer validation participants. Features include
the existing Q base, earlier direction-weighted scores, and finalized outcome
sums/counts from strictly earlier visits, including earlier same-day visits,
before the current decision and since the start. The full F model
includes their treatment interactions; the restricted model keeps all the
same base features but only a treatment main effect. Both use the same J
responses and ridge parameter. Q is unchanged between the comparisons.
Neither the prefix control nor F receives an extra current g_k factor.
Do not force validation F to zero at an event merely because it is the last
recorded event: that status may not have been known when treatment was assigned.

The included F-only model sensitivity keeps Q fits and all other
analysis choices identical. This separates the usefulness of learning F
from changes in the underlying continuation model. Restricting F can miss
real treatment effects on future sensitivity; a fitted F need not improve
precision in a finite sample. Its oracle interpretation requires the relevant
continuation functions to be correct. With known logged probabilities and
properly held-out predictable coefficients, the added treatment residual
control is centered even when those working models are misspecified; that
fact alone establishes neither efficiency nor reliable finite-sample SEs.

### 4. Keep pooled-ratio and pre-start claims separate

The phase analysis pools starts using theta=E[N]/E[M], where N is a
participant's summed score contribution and M is the number of starts.
Post-start controls preserve this target, but adding F does not generally
attain its known-design efficiency bound. The fixed-start variance formula
cannot simply be applied to this random-count ratio. Full efficiency also
involves pre-start assignments and denominator variation: the optimal
all-time controls project **N-theta*M** onto treatment-score spaces.

A separately justified secondary extension is a **remaining-score
refinement**. Use inner-held-out continuation fits to build the participant's
unit-prefix phase total X, estimate theta using training participants only,
and regress `X-theta*M` on current history and treatment at every actual
decision. Apply fitted action contrasts on outer validation participants.
This can address pre-start variation, denominator variation, F, and remaining
Q error together; its gain does not isolate F. Learning the needed conditional
contrasts consistently is required before calling this refinement efficient.

Future start dates, phases, and eventual start membership may enter its
training response, but cannot be used as pre-start predictors. An all-time
correction can give a participant with M=0 a nonzero corrected numerator, so
the current summarizer's `M=0 implies X=0` check cannot be reused. Retain every
fixed-arm participant represented in the input and account explicitly for
any enrollment-roster limitation.

The existing operational policy target offers a separate staged analysis:
M=1, with activation at the first eligible decision on or after the specified
day. The proposed policy leaves the preactivation law unchanged, but this
does not imply that alternative preactivation assignments could not affect
whether or when activation occurs. A preactivation projection must model
the complete operational gradient, including its zero contribution when no
activation occurs, using only information available at each earlier decision.
Its corrected gradient can be nonzero for an inactive participant, while
that participant's utility and KL metric remain zero. It must not inherit
the current postactivation-only convention that every inactive contribution
is zero, or condition retrospectively on the eventually activated sample.

### 5. Assess the gain and its stability, not just the smallest SE

For each phase, report the participant and start counts, point estimate,
participant SE, confidence interval, and SE ratio to plain full-utility
augmentation. Use the common participant ratio influences
`(X-theta_hat*M)/mean(M)` for uncertainty. Report paired point-estimate
changes and their SEs using differences of those influences, preserving
within-participant covariance rather than treating estimators as independent.
Keep phase and direction choices prespecified; describe cross-phase patterns
without selecting only the largest apparent gain.

Inspect participant contributions locally for unusually influential
participants, large start counts, and unstable fitted controls. Summarize
whether the SE reduction and the point estimates persist across the
prespecified fold and model sensitivities. A large reduction driven by a few
participants or one fit calls for a leakage and stability audit; it does not
justify selecting that fit or dropping those participants. Report calibration
coefficients and any degeneracy or clipping along with the comparison.

As a diagnostic, summarize the raw subtracted control totals by participant,
including their mean and participant-level uncertainty. A near-zero mean is
consistent with the centering argument but does not prove correct logging,
absence of leakage, or model validity. Nor are finite-sample ratio differences
exactly mean zero simply because unnormalized controls are centered. Paired
differences are useful for showing how much the reported scientific conclusion
changes, not for verifying estimator bias. A single observed dataset cannot
verify bias or confidence-interval coverage. SE ratios describe estimated
precision; uncertainty for those ratios would require a separately specified
procedure that includes refitting the nuisance models.

For moderation, use controls at or after the conditioning start; all-time
marginal corrections cannot be inserted directly into a moderator curve.
For current SBP analyses, audit the fixed `(baseline_sbp-last_sbp)/10` utility;
no baseline residualization is fitted. If a separate analysis introduces a
learned baseline adjustment, fit it within participant training folds and
validate its target and inference. The historical adjustment used the full
repeated-row frame, and this protocol does not validate that earlier analysis.

### 6. Keep the analyst's private workflow separate from release

Run private analyses in the analyst's separate local terminal, with input,
unreviewed output, logs, and any participant diagnostic session outside the
repository and AI workspace. The current commands export aggregate tables;
the runner excludes participant-level records,
influences, fitted models, and individual predictions from its release
outputs. Review all aggregates for disclosure before sharing or copying them
into the repository. Only approved aggregate results should return to the
paper workflow. These instructions do not authorize assistant access to private
data; the analyst runs the commands locally.

## Running the historical manuscript-table analysis

Run the script from the repository root and point `--input` at the private CSV:

For the author's no-upload workflow, run this yourself outside the AI session
and replace `--out` below with a private staging directory outside the
repository. Copy only reviewed, approved aggregate artifacts into the
reviewed `results/application/` bundle after updating its provenance.

```bash
analysis_run="historical_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.analyze_engage_distal \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/lowsalt4life_outputs/$analysis_run" \
  --seed 20260702 \
  --n-bootstrap 1000 --invalid-prob-action drop \
  --policy-reference-probability 0.8 \
  --policy-smoothing-width 0.05
```

The script writes CSV and LaTeX tables into the selected private output folder.
Only locally reviewed aggregate files should be brought back into the paper.
By default, rows with `prob_sent` not strictly between 0 and 1 are dropped and
the number dropped is recorded in `lowsalt4life_run_manifest.json`, because a
log-odds tilt requires local positivity. To stop instead, add
`--invalid-prob-action error`.

For a private-data-free smoke run, use the synthetic fixture:

```bash
uv run python application_lowsalt4life/analyze_engage_distal.py \
  --input application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv \
  --out scratch/application/synthetic_check \
  --seed 20260706
```

## Output tables

The manuscript-facing tables are deliberately focused:

- `lowsalt4life_table_primary_compact.tex`: primary fixed-arm dosage estimates
  by phase, comparing the tail-augmented and direct-score estimators;
- `lowsalt4life_table_alternative_directions.tex`: selected fixed-arm signed
  directions on the raw, movement-standardized, and local-KL scales;
- `lowsalt4life_table_sbp_dosage.tex`: dosage-direction estimates for the
  secondary 10-mmHg SBP-improvement utility;
- `lowsalt4life_table_pjitai_secondary.tex`: a stable, compact table for the
  secondary pJITAI analysis, restricted to the dosage and logged-policy
  amplification directions. Its current intervals are descriptive and are
  intended to be replaced by uncertainty-aware estimates from the pooled
  adaptive-sampling method.

The script continues to generate the broader direction, standardization,
message-type, and optimized-arm tables as aggregate review artifacts. They are
retained for reproducibility but are not included in the manuscript.

The script also writes CSV versions of these tables and
`lowsalt4life_run_manifest.json`. The manifest records the input filename but
intentionally omits the private absolute input path.

## Implementation notes for future Codex/Claude sessions

- Do not commit `engage_distal.csv` or any participant-level derivative
  contributions.
- It is acceptable to commit aggregate tables and figures after review.
- The current fixed-arm analysis uses participant-cross-fitted pooled
  complete-utility augmentation for both engagement and SBP. Direct-score
  estimates are retained as compact sensitivity tables and figure overlays;
  C/F comparisons are supplementary. Historical tail and fitted-residual SBP
  artifacts remain reproducibility records rather than current estimates.
- The optimized-arm tables are exploratory. The optimized probabilities were
  generated by a pooled online learner, so formal inference for that arm would
  require adaptive-sampling theory beyond the independent-trajectory analysis
  used in the manuscript.
