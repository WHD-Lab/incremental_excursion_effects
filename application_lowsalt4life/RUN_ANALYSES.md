# Run the current LowSalt4Life analyses

For installation and a public example that needs no trial data, use
[REPRODUCING.md](../REPRODUCING.md#try-the-application-with-synthetic-data).
The commands below are for analysts authorized to use the original trial data.
Run them in your own local terminal from the repository root. Keep
the real input, output, and logs outside the repository and AI workspace.
The analysis commands use local Python and make no model or network calls.
Dependency installation uses the network.

Start with the [application code map](README.md#estimation-code-map) for ownership
and the [analysis reference](REFERENCE.md) for detailed estimator specifications.
The current paper has three distinct workflows:

| Workflow | Start here |
| --- | --- |
| Main estimates, Figure 2, and supplemental C/F comparisons | [Section 0](#0-pooled-complete-utility-results-and-figure-2), `compare_pooled` |
| Main and supplemental activation-policy calculations | [Section 0a](#0a-activation-policy-results), `analyze_activation_policy` |
| Supporting backward-fit sensitivity | [Section 0b](#0b-backward-fit-sensitivity), `compare_recursive` |

The historical replay and broader comparison below these current workflows are
supporting tools. They do not generate the current pooled paper bundle.

The current approved paper results are in [results/application](../results/application/):
`pooled/` contains the engagement/SBP tables and Figure 2, `activation_policy/`
contains policy results, and `recursive_sensitivity/` contains the supporting
fit diagnostics. Their original manifests identify the runs. Old result sets
are retained in Git history, and the historical replication command reads
its pinned reference from the local Git object database. Run new private analyses outside the
repository; these checked-in folders are the reviewed results, not scratch space.

The primary paper workflow is the **pooled complete-utility comparison and
same-fit Figure 2 in Section 0**, for both engagement and distal blood pressure.
It preserves the reviewed pooled working models and verifies their existing results before releasing new figure
inputs. The stage-specific backward run was highly variable and remains a
separate sensitivity analysis.

To repeat historical verification, use Section 3 without `--then-compare`.
That optional flag still starts the older pooled comparison after verification;
it does not generate the new pooled paper bundle and Figure 2 inputs.
Computational replication does not
resolve the historical estimator's scientific qualifications.

## 0. Pooled complete-utility results and Figure 2

Install the locked environment with `uv sync --locked`. The following macOS/Linux
example assumes the authorized input is in Downloads; adjust that path to your
own data location. Each run receives a fresh private output directory. The same
CLI options work in PowerShell when written on one line, using Windows paths.

```bash
analysis_run="pooled_paper_$(date +%Y%m%d_%H%M%S)"
analysis_output="$HOME/Downloads/analysis_private/$analysis_run"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run --locked python \
  -m application_lowsalt4life.compare_pooled \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$analysis_output" \
  --outcome both --seed 20260702 --outer-folds 5 --inner-folds 3 \
  --ridge 0.000001 --invalid-prob-action drop \
  --expect-primary-participants 101 --expect-primary-starts 4831
```

The explicit probability exclusion rule matches the previously approved run;
it excludes invalid probabilities before rebuilding histories and utilities.
No other participants or starts are removed to make a fit succeed.
The expected-count checks stop before fitting if the retained primary cohort
does not have the 101 participants and 4,831 starts in the approved ordered run.
Matching counts alone do not establish that two extracts contain identical
records; use the same original extract.

The pooled and recursive comparisons audit the fixed arm. Activation audits
the arms selected by `--arm`. In `engagement_data_audit.json`, read
`analysis_scope.status` and `analysis_scope.blocking_issues` for the requested
run. The top-level diagnostics summarize the whole extract. The preparation
manifest counts probability exclusions among the selected arms. For example, a
missing final engagement outcome in the personalized arm can make its future
average undefined while the fixed-arm engagement analysis still runs.
Missing arm labels and conflicting assignments for a selected participant
require review before fitting. SBP-only runs still validate the selected
participants' SBP endpoints.

The runner reuses the reviewed pooled Q fits, features, ridge penalty, inner
fitting, F models, participants and folds. It reports augmentation, +C, +C+post-start F,
and direct score, while preserving the original broader comparison CSVs.
Engagement uses the complete observed future average at every start/future
pair, without removing a prefix divided by the future observation count.
BP uses `(baseline_sbp - last_sbp)/10` throughout, with final BP used only as
a response. The historical fitted baseline residualizer is not reused.

All four original estimate and paired-comparison CSVs must match the frozen
approved reference recorded in `results/application/pooled/reference/reference_manifest.json`.
The complete immutable five-file reference is preserved under the current pooled
bundle's `reference/` directory. Settings,
keys, row order, categories, counts and missingness must match exactly; finite
numerical estimates, SEs, intervals and ratios use `rtol=1e-9`, `atol=1e-10`.
Changing a reference or loosening tolerances is not a way to proceed after a
mismatch. The runner withholds its completed review bundle if this check fails.
This verifies the 2026-10-22 ordered pooled analysis, separately from the
37-artifact historical-paper verification in Section 3.

The visit-order assumption remains the one agreed for the paper: source rows
are chronological within participant, and the preceding visit's 30-minute
engagement outcome and observed/missing status are finalized before the next
assignment. Calendar dates alone do not verify this assumption. The utility
describes engagement at recorded eligible opportunities, not all app use.

The new Figure 2 groups those same held-out predictions by starting phase and
prior engagement. No models are fitted separately by phase or prior-engagement
stratum. Each participant contributes that stratum's numerator and start count;
all 101 participants, including zero-count participants, enter its ratio SE.
Starts with missing prior engagement remain in marginal estimates and a
separate aggregate CSV group, and enter neither displayed stratum. The old
historical tail figure and the unstable backward figure are not substituted
for these complete-utility pooled curves.

Read `pooled_manifest.json`, `pooled_reference_check.json` and
`READ_ME.txt`. After both outcomes complete and reference verification passes,
review the tables and Figure 2 inputs in `paper/`, then share only
`pooled_review_bundle.zip`. The archive contains allowlisted aggregates and
provenance, excluding input records, participant contributions, models and
private execution/error logs. C/F are post-start controls; this comparison does
not claim the full efficiency bound for the random-start phase ratio.

Pooling is a working-model parameter-sharing choice within the augmented
estimating equation. It does not require the true conditional means to share
those parameters. Its observed stability here is not a general variance
guarantee. The runner prepares paper inputs without editing the manuscript.
`compare_recursive` remains available to reproduce the separate backward-fit
sensitivity analysis.

## 0a. Activation-policy results

Run this separately from the phase tables in Section 0. The three alternatives
activate once per participant, at the first eligible visit on or after day 0,
60, or 120; they do not form one policy with three scheduled changes. All
represented participants remain in the objective, with zero contribution when
no activation occurs. This differs from the phase ratio over all eligible starts.

From the repository root in the analyst's local terminal:

```bash
uv sync --locked
analysis_run="activation_policy_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.analyze_activation_policy \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/analysis_private/$analysis_run" \
  --arm both --outcome both --activation-days 0 60 120 \
  --kl-budgets 0.005 0.01 0.02 --primary-kl-budget 0.01 --alpha 0.05 \
  --seed 20260702 --outer-folds 5 --ridge 1e-6 \
  --engagement-history ordered --invalid-prob-action drop \
  --expect-primary-participants 101 --expect-primary-starts 4831
```

These settings match the saved activation manifest. The current utilities and
visit-order assumptions are the same as Section 0. One held-out pooled Q fit
per participant fold supplies all activation scenarios; this workflow does not
apply C/F corrections. The 0.05 family error level covers the six fixed-arm
outcome-by-activation comparisons. The primary quadratic path-KL budget is
0.01 nats per participant, with the two prespecified sensitivity budgets.
Personalized-arm calculations remain exploratory because the learning policy
couples participants; their nominal bounds do not certify a policy improvement.

Read `activation_manifest.json` and the compact tables under `paper/`; then
review the gradient, covariance/metric, probability, and budget diagnostics
locally. Share only `activation_policy_review_bundle.zip` after disclosure
review. The runner excludes participant records, individual contributions,
fitted models, input fingerprints, and private error logs from that archive.

The paper currently reads the five reviewed summaries under
`results/application/activation_policy/paper_summary/`. Rendering those saved
summaries verifies the recorded sources and aggregate files. Use the current
renderer with `--analysis-source-root` pointing to the source version that
generated the bundle. The [activation reference](REFERENCE.md#phase-activation-policies-current-pooled-analysis)
gives the commands for the archived run and the line-ending conventions.

## 0b. Backward-fit sensitivity

This is the separate stage-specific backward-fit comparison described in the
supplement. It does not replace the current pooled estimates or Figure 2.
Run in the analyst's local terminal with a fresh private output directory:

```bash
analysis_run="recursive_sensitivity_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.compare_recursive \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/analysis_private/$analysis_run" \
  --outcome both --seed 20260702 --outer-folds 5 --ridge 1e-6 \
  --engagement-history ordered --invalid-prob-action drop \
  --expect-primary-participants 101 --expect-primary-starts 4831
```

Read `recursive_manifest.json`, the outcome diagnostics, and `paper/TABLE_NOTES.txt`
before interpreting this sensitivity. The reviewed study run was highly variable
with sparse later-stage support. Keep the complete local folder private and
share only the reviewed `recursive_review_bundle.zip`. The retained diagnostic
subset lives in `results/application/recursive_sensitivity/`.

## 1. Install the recorded environment

Use Python 3.11 or newer and uv. In the repository root:

```bash
uv sync --locked
```

The historical replay is frozen at `b4f35a5`. The current comparison uses the
visit-order preparation and history assumption described below; those updates
do not change the frozen historical code or its saved results.

## 2. Audit engagement data before fitting

The examples below use `~/Downloads/engage_distal.csv`; replace it with the
location of the authorized extract. Outputs go to a new private folder under
`~/Downloads/lowsalt4life_outputs/`.

```bash
analysis_run="engagement_audit_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.compare_efficiency \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/lowsalt4life_outputs/$analysis_run" \
  --audit-only
```

Read `ENGAGEMENT_DATA_AUDIT.txt` locally first. The JSON companion contains
aggregate counts. Both full analysis commands also run this audit automatically
before exclusions or fits and stop on blocking data errors. The audit-only
command inventories invalid probabilities; it does not apply the later
`error`/`drop` analysis choice.

The audit checks observed/missing engagement for sent and unsent decisions by
arm and phase, identical input rows, assignments and recorded dates, follow-up
extent, and starts with no remaining observed outcomes. It compares raw data
with the rows retained by the probability filter: dropping a row also removes
its engagement outcome and changes later utility/history calculations.

`rand_id` is not an established unique decision key and does not override the
supplied within-participant row order. Reused IDs and repeated calendar dates
do not establish duplicate or simultaneous decisions. Rows identical across all
supplied columns require local review before fitting. The audit never deduplicates records.
Audit schema 2 corrects the overly strong ID-uniqueness blocker in the first
audit release.

The current utility averages nonmissing app-opening-within-30-minutes outcomes
at recorded future eligible opportunities. It is not a daily engagement rate
or a count of all app use. Missing engagement is not a measured zero. The CSV
alone cannot establish that all opportunities or all participants are present.
External completeness remains unverified. For the current visit-order analysis,
outcome availability before the next visit is assumed as described below.
Irregular gaps or a last opportunity before six months do not by themselves
prove that records are missing.

## 3. Historical table replay and optional broader comparison

This checks the earlier saved tables, not the current pooled paper bundle.
It needs a Git checkout containing commit
`b4f35a5b5f170d9f853000487d21fc7585923f6f` and its files. A ZIP source download
or shallow clone without that history cannot run the replay. The command uses
local `git show`; it does not download the reference. Check availability before
starting a private analysis:

```bash
git cat-file -e 'b4f35a5b5f170d9f853000487d21fc7585923f6f^{commit}'
```

Omit `--then-compare` below to stop after historical verification. If included,
it invokes `compare_efficiency`; use Section 0 for the current reference-checked
pooled estimates and same-fit Figure 2.

```bash
analysis_run="replication_then_efficiency_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.reproduce_paper \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/lowsalt4life_outputs/$analysis_run" \
  --outcome both \
  --engagement-history ordered \
  --then-compare
```

The command freezes the original `analysis.py`, historical table writer,
all 37 saved outputs, and dependency specifications from paper reference
commit `b4f35a5`. It executes that original code locally with seed `20260702`,
reference probability `.8`, width `.05`, and the original probability-exclusion
rule. New audit gates do not alter this historical replay. The current Python,
NumPy, and pandas versions are recorded; the old manifest did not record its
installed software versions.

Every one of the **17 CSVs, 15 LaTeX files, four plot-data files, and original
manifest settings** must match. CSV categories, ordering, missingness, and
counts match exactly; estimates/SEs use fixed `rtol=1e-9`, `atol=1e-10`.
LaTeX and plot-data text match after line-ending/trailing-space normalization.
These checks cover the paper's primary engagement table, signed directions,
prior-engagement figure, SBP, and descriptive pJITAI results, together with the
broader saved summaries. A numerical or rendering mismatch stops the workflow;
do not change tolerances or select a seed merely to obtain a pass.

The frozen writer and ten saved broad CSVs differ in one presentation detail:
the writer appends `Estimate (95% CI)`, while those saved CSVs contain its two
source columns separately. The verifier checks every original column and
accepts only this known appended column, after checking that each cell exactly
joins `Estimate`, a space, and `95% CI`. The report explicitly records this as
`validated_added_columns`; it does not rewrite results or relax tolerances.
Other added, missing, or reordered columns still fail verification. This fixes
the earlier report in which all raw estimates and LaTeX tables matched but
these ten CSVs failed solely on their column layout.

Read `REPLICATION_READ_ME.txt` and `replication_report.json` in the run folder.
`status: matched` confirms computational reproduction of the saved findings.
`historical/` holds the replay, `reference/` holds frozen code/outputs, and
`efficiency/` is created only after successful verification. Omit
`--then-compare` to stop after replication. The source input is checked for
changes between stages without exporting its fingerprint or contents.

The new comparison uses the same input, seed, and original four-row exclusion
rule. Its default `--engagement-history ordered` treats `date_created` as a
calendar date and the source row sequence within each participant as
chronological randomized visits, including multiple visits on one day. Current
preparation restores that source order before building lagged engagement and
future sums/counts; neither `rand_id` nor a repeated date reorders visits.

The analysis **assumes** the previous visit's 30-minute engagement result and
observed/missing status are finalized before the next randomized visit. This is
the paper's working assumption, not an empirical verification from the date
field. Under it, C includes all strictly earlier visits, including same-day
actions; F uses the finalized engagement history from earlier visits. Every
retained analysis row is preserved. Missing engagement remains missing, and
the previous-result indicators are zero when its value is missing.

Ordered preparation can change the current estimates, including the future
utility if the old sorting changed within-day order. Rerun **both outcomes**;
do not reuse outputs from the earlier clock-based comparison. The frozen
historical replay remains unchanged. `completed` and `previous` are optional
clock-based diagnostics only when genuine assignment timestamps are supplied;
they are not the default for this calendar-date extract.

The new comparison keeps the other data checks. If it stops,
the successful historical replication report is preserved; do not remove
short-gap rows or otherwise change the sample to force the new run through.
Execution/error logs stay in the private run folder. Review only aggregate
replication reports and comparison tables for sharing. Computational replication
does not remove the existing tail-target, SBP, or adaptive-arm qualifications.

### Manual historical replay without verification

macOS or Linux, after adjusting the private folder:

```bash
analysis_run="historical_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.analyze_engage_distal \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/lowsalt4life_outputs/$analysis_run" \
  --seed 20260702 --n-bootstrap 1000 \
  --policy-reference-probability 0.8 --policy-smoothing-width 0.05 \
  --invalid-prob-action drop
```

These settings match the [frozen historical run manifest](https://github.com/WHD-Lab/incremental_excursion_effects/blob/b4f35a5b5f170d9f853000487d21fc7585923f6f/application_lowsalt4life/output/lowsalt4life_run_manifest.json): 9,617 retained
rows, 201 participants across both arms, and four invalid-probability exclusions.
They are checks against the original extract, not counts imposed by the code.
The default Q fits use five participant folds and ridge `1e-6`.
`--n-bootstrap 1000` is a compatibility setting; intervals use participant Wald
SEs, not a bootstrap. Review the resulting manifest and aggregate CSVs locally
against the frozen historical outputs retrieved by `reproduce_paper`. The old manifest lacks source/software/input
fingerprints, so matching the original extract is needed to confirm numerical
reproduction. The historical runner does not protect a nonempty output folder;
always use a fresh folder.

## 4. Supporting broader comparison for both outcomes

After the verified historical replay, run this command in the local repository.
It uses the already audited historical exclusion rule, seed and model settings:

```bash
analysis_run="both_outcomes_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.compare_efficiency \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/lowsalt4life_outputs/$analysis_run" \
  --outcome both --seed 20260702 \
  --outer-folds 5 --inner-folds 3 --ridge 1e-6 \
  --engagement-history ordered \
  --policy-reference-probability 0.8 --policy-smoothing-width 0.05 \
  --invalid-prob-action drop
```

Read `efficiency_manifest.json` at the root first. It must say `complete`, with
`common_participant_folds: true`, before interpreting a matched comparison.
`outcome_comparison.csv` combines the nine primary rows per outcome: augmented
base, base + C, and base + C + F in each phase. `engagement/` and `sbp/` each
contain their own estimates, paired differences, calibration/F diagnostics,
data audits and completion manifest. `--outcome engagement` (the default) or
`--outcome sbp` runs one outcome directly in the selected output folder.

Every method for an outcome shares its Q fits, starting decisions and outer
participant folds. The two outcomes use the same retained input and participant
fold assignment; their Q and F responses are outcome-specific. A stopped outcome
does not erase the successful one. In that case the root manifest says `partial`;
inspect the corresponding data audit before proceeding and keep error logs
private. Nothing silently drops participants for missing blood pressure.

### Distal blood-pressure definition and baseline adjustment

The new SBP utility is `(baseline_sbp - last_sbp) / 10`: a positive derivative
favors lower final SBP, on a 10-mmHg improvement scale. The same participant's
terminal response is used for every starting/future pair. It is not divided by
future engagement counts, and it has no removed engagement prefix. Only the
`full_utility` family is reported for SBP.

This uses a fixed baseline change rather than reusing the historical
full-extract fitted baseline residualizer. Under the stated sequential
randomization and predictable-start assumptions, adding a baseline-only
function does not change the population policy derivative. Finite estimates
and variances can nevertheless differ from the historical SBP table. Baseline
SBP enters the common Q and F features; final SBP is a response only. Training
fits therefore do not use held-out endpoint values through a global baseline
adjustment. The new comparison never fits that historical residualizer.

`SBP_DATA_AUDIT.txt` and `sbp_data_audit.json` check the supplied endpoint
columns. Each retained fixed-arm row must have finite baseline and final SBP,
consistent within participant to `1e-10` mmHg; otherwise SBP stops. Consistent
copies are represented by their first value within this roundoff tolerance.
The audit does not fill endpoints, select complete cases, or verify the
clinical visit/date/units. Confirm those definitions locally. An undefined
future engagement average can block engagement without blocking an otherwise
defined terminal SBP analysis; missing engagement still remains unavailable
history rather than a zero.

After a complete run, review the root combined table and both outcome
subfolders locally. Return the aggregate bundle for review before changing the
paper. Both outcomes use the stated visit-order and outcome-availability
assumptions; repeated dates alone require no separate timing reconstruction.
The logged conditional randomization probabilities and external-completeness
qualifications remain relevant.

### Engagement-only command and output interpretation

Use the same original extract and seed to align the outer folds with the
historical analysis when retained participants are identical:

```bash
analysis_run="efficiency_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.compare_efficiency \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/lowsalt4life_outputs/$analysis_run" \
  --seed 20260702 --outer-folds 5 --inner-folds 3 --ridge 1e-6 \
  --engagement-history ordered \
  --policy-reference-probability 0.8 --policy-smoothing-width 0.05 \
  --invalid-prob-action error
```

The original extract's four invalid rows will stop this command. Audit their
cause locally; if the historical exclusion rule is justified, change only
`error` to `drop` and use a new output folder. Do not silently change the sample.
The README's earlier comparison command uses seed `20261020`; both are valid
prespecified choices, but only `20260702` aligns with the saved paper analysis.
Do not choose seeds after inspecting which gives the smallest SE.

Read `efficiency_paper_candidates.csv` first. It contains three methods for
the fixed App + JITAI arm, dosage direction, and each of the three phases:

| Scientific method | `family` | `estimator` |
| --- | --- | --- |
| Full-utility augmentation | `full_utility` | `plain` |
| Same Q fits plus past-score correction C | `full_utility` | `unit_prefix` |
| Same Q fits plus C and post-start F | `full_utility` | `past_score_post_f` |

Here `unit_prefix` is an internal name for a subtracted past-score control.
It does not add back the removed utility prefix. Full-utility augmentation is
the primary base because the realized future observation count makes the
historical removed prefix potentially nonpredictable. The `legacy_tail`
family is a labeled diagnostic; adding C/F cannot repair its target issue.

Confirm `status: complete` in `efficiency_manifest.json`. Then review paired
estimate changes in `efficiency_paired_differences.csv`, F ranks and fallback
statuses in `efficiency_future_score.csv`, and restricted F/calibration/direct
comparisons in `efficiency_primary_dosage.csv`. Compare estimates, participant
SEs, intervals, and SE ratios together. Estimated precision gains do not
establish coverage or a population efficiency gain. Post-start F does not
implement the all-time efficient projection for the random-start phase ratio.
Only locally reviewed aggregate files should be shared.

## Windows PowerShell equivalents

Use the same setup in the repository root:

```powershell
uv sync --locked
$analysisPrivate = Join-Path $env:USERPROFILE 'Downloads'
$analysisRun = 'replication_then_efficiency_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
uv run --locked python -m application_lowsalt4life.reproduce_paper `
  --input (Join-Path $analysisPrivate 'engage_distal.csv') `
  --out (Join-Path $analysisPrivate "lowsalt4life_outputs\$analysisRun") `
  --outcome both `
  --engagement-history ordered `
  --then-compare
if ($LASTEXITCODE -ne 0) { throw 'Inspect the replication report and private logs locally.' }

# The following are the separate audit/manual analysis entry points.
$analysisRun = 'engagement_audit_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
uv run --locked python -m application_lowsalt4life.compare_efficiency `
  --input (Join-Path $analysisPrivate 'engage_distal.csv') `
  --out (Join-Path $analysisPrivate "lowsalt4life_outputs\$analysisRun") `
  --audit-only
if ($LASTEXITCODE -ne 0) { throw 'Engagement audit found issues; inspect locally.' }

$analysisRun = 'historical_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
uv run --locked python -m application_lowsalt4life.analyze_engage_distal `
  --input (Join-Path $analysisPrivate 'engage_distal.csv') `
  --out (Join-Path $analysisPrivate "lowsalt4life_outputs\$analysisRun") `
  --seed 20260702 --n-bootstrap 1000 `
  --policy-reference-probability 0.8 --policy-smoothing-width 0.05 `
  --invalid-prob-action drop
if ($LASTEXITCODE -ne 0) { throw 'Historical analysis failed; inspect locally.' }

$analysisRun = 'efficiency_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
uv run --locked python -m application_lowsalt4life.compare_efficiency `
  --input (Join-Path $analysisPrivate 'engage_distal.csv') `
  --out (Join-Path $analysisPrivate "lowsalt4life_outputs\$analysisRun") `
  --seed 20260702 --outer-folds 5 --inner-folds 3 --ridge 1e-6 `
  --engagement-history ordered `
  --policy-reference-probability 0.8 --policy-smoothing-width 0.05 `
  --invalid-prob-action error
if ($LASTEXITCODE -ne 0) { throw 'Comparison failed; inspect locally.' }
```

The same invalid-row audit and justified `error` to `drop` change apply.
The ordered comparison rejects undefined future-average utilities and invalid
data, while recording outcome availability as an assumption rather than
claiming to verify it from calendar dates.
