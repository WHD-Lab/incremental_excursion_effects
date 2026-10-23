# Run the current LowSalt4Life analyses

Run these commands in your own local terminal from the repository root. Keep
the real input, output, and logs outside the repository and AI workspace.
The analysis commands use local Python and make no model or network calls.
Dependency installation uses the network.

Historical replication has passed for the original extract. The next paper run
is the **matched recursive comparison in Section 0**, for both engagement and
distal blood pressure. The older `compare_efficiency` commands below reproduce
the pooled-regression comparison; they do not fit the backward algorithm in
Section 4.2 of the paper. Historical reproduction, pooled comparison, and
recursive comparison are separate entry points and output folders.

To repeat historical verification, use Section 3 without `--then-compare`.
That optional flag still starts the older pooled comparison after verification;
it does not invoke the new recursive runner. Computational replication does not
resolve the historical estimator's scientific qualifications.

## 0. Matched recursive rerun for the paper

From the repository root on macOS, pull the updated code and use the existing
local Python environment. The input stays in Downloads, and each new run gets
its own directory under `~/Downloads/analysis_private/`:

```bash
cd "$HOME/Documents/github/incremental_excursion_effects"
git pull --ff-only

analysis_run="recursive_both_$(date +%Y%m%d_%H%M%S)"
analysis_output="$HOME/Downloads/analysis_private/$analysis_run"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python \
  -m application_lowsalt4life.compare_recursive \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$analysis_output" \
  --outcome both --seed 20260702 --outer-folds 5 \
  --ridge 0.000001 --invalid-prob-action drop \
  --expect-primary-participants 101 --expect-primary-starts 4831
```

If `.venv` does not exist, first run `uv sync --locked`, or create it with
`python3 -m venv .venv` and install `numpy>=2.0` and `pandas>=2.0` into it.
The explicit probability exclusion rule matches the previously approved run;
it excludes invalid probabilities before rebuilding histories and utilities.
No other participants or starts are removed to make a fit succeed.
The expected-count checks stop before fitting if the retained primary cohort
does not have the 101 participants and 4,831 starts in the approved ordered run.
Matching counts alone do not establish that two extracts contain identical
records; use the same original extract.

The runner audits the data, fits backward ordinary continuation regressions,
and then fits backward derivative continuations for F. The recursive augmented
estimate, +C, and +C+F share the ordinary continuation predictions, participants,
and folds. Direct score is also reported. Engagement uses the complete observed
future average as its terminal response, without removing a prefix divided by
the future observation count. BP uses `(baseline_sbp - last_sbp)/10` throughout;
this differs from the historical globally fitted baseline residualization.

Predictions use information available before the current assignment. The
working models include earlier outcome totals and counts, including since-start
summaries, to represent the complete utility. These added history features mean
differences from the older pooled run cannot be attributed to recursion alone.
If an outer training fold has no observations at a late decision index, its
ordinary and F predictions at that index are explicitly zero: the base score
then reduces to direct score there. This fallback is recorded in aggregate fit
diagnostics; the affected decisions are retained.

The visit-order assumption remains the one agreed for the paper: source rows
are chronological within participant, and the preceding visit's 30-minute
engagement outcome and observed/missing status are finalized before the next
assignment. Calendar dates alone do not verify this assumption. The utility
describes engagement at recorded eligible opportunities, not all app use.

For every starting decision, the runner constructs the same four method
pseudo-outcomes and then averages them over the starting-time phase. Participant
ratio standard errors retain participants with zero starts in a phase. The
prior-engagement curves use those same fitted predictions, restricted by the
engagement status recorded before each start. C and F controls act at and after
each start. Pre-start corrections require additional treatment of random start
eligibility and phase counts; this comparison does not claim the full efficiency
bound for the phase-ratio estimand.

Read `recursive_manifest.json` and the local `READ_ME.txt`; completion must be
reported for both outcomes. Review the generated tables, curve inputs, and fit
diagnostics, then share only `recursive_review_bundle.zip`. That archive contains
allowlisted aggregate outputs and provenance, excluding the input, fitted
models, participant contributions, and private execution/error logs. The
runner does not insert new results into the manuscript before review.

## 1. Install the recorded environment

Use Python 3.11 or newer and uv. In the repository root:

```bash
uv sync --locked
```

The historical replay is frozen at `b4f35a5`. The current comparison uses the
visit-order preparation and history assumption described below; those updates
do not change the frozen historical code or its saved results.

## 2. Audit engagement data before fitting

The input is now `~/Downloads/engage_distal.csv`. No private-folder variable is
needed. All results below go to a new folder under `~/Downloads/lowsalt4life_outputs/`.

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

## 3. Verify paper replication then run the new comparison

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

These settings match `output/lowsalt4life_run_manifest.json`: 9,617 retained
rows, 201 participants across both arms, and four invalid-probability exclusions.
They are checks against the original extract, not counts imposed by the code.
The default Q fits use five participant folds and ridge `1e-6`.
`--n-bootstrap 1000` is a compatibility setting; intervals use participant Wald
SEs, not a bootstrap. Review the resulting manifest and aggregate CSVs locally
against the committed outputs. The old manifest lacks source/software/input
fingerprints, so matching the original extract is needed to confirm numerical
reproduction. The historical runner does not protect a nonempty output folder;
always use a fresh folder.

## 4. Run engagement and distal blood-pressure comparisons together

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
