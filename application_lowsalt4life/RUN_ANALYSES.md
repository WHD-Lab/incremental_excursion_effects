# Run the current LowSalt4Life analyses

Run these commands in your own local terminal from the repository root. Keep
the real input, output, and logs outside the repository and AI workspace.
The analysis commands use local Python and make no model or network calls.
Dependency installation uses the network.

The existing code already implements the requested three-way comparison. The
historical table generator and the newer comparison are separate entry points.
The historical results retain their observation-process qualification; replaying
them is different from validating that estimator for the scientific target.

To establish replication before any new results, use the guarded command in
Section 3. It runs frozen original code, verifies every saved paper artifact,
and starts the new comparison only after the verification passes.

Historical replication has been confirmed for the original extract. To run the
current three-method comparison for **both engagement and distal blood
pressure**, use Section 4 with `--outcome both`. It preserves the historical
artifacts and creates separate outcome folders plus a combined primary table.

## 1. Install the recorded environment

Use Python 3.11 or newer and uv. In the repository root:

```bash
uv sync --locked
```

Review snapshot: `b4f35a5`. The review adds the missing development dependency
`matplotlib` and updates the lockfile; the application estimators are unchanged.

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
arm and phase, identical input rows, assignments and timestamps, follow-up
extent, and starts with no remaining observed outcomes. It compares raw data
with the rows retained by the probability filter: dropping a row also removes
its engagement outcome and changes later utility/history calculations.

`rand_id` is an ordering field; `(pid, rand_id)` is not an established unique
decision key. Reused values and tied timestamps produce warnings, not an
assertion of duplicated decisions. Rows identical across all supplied columns
require local review before fitting. The audit never deduplicates records.
Audit schema 2 corrects the overly strong ID-uniqueness blocker in the first
audit release.

The current utility averages nonmissing app-opening-within-30-minutes outcomes
at recorded future eligible opportunities. It is not a daily engagement rate
or a count of all app use. Missing engagement is not a measured zero. The CSV
alone cannot establish that all opportunities or all participants are present,
or that each outcome's measurement window is complete. Completeness remains
unverified until reconciled with the upstream decision log and follow-up roster.
Irregular gaps or a last opportunity before six months do not by themselves
prove that records are missing.

## 3. Verify paper replication then run the new comparison

```bash
analysis_run="replication_then_efficiency_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.reproduce_paper \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/lowsalt4life_outputs/$analysis_run" \
  --outcome both \
  --engagement-history completed \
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

The optional new comparison uses the same input, seed, and original four-row
exclusion rule. The explicit `--engagement-history completed` setting applies
only to the new comparison, never to the frozen historical replay. It retains
all analysis rows, masks the previous opportunity's engagement until that
30-minute window closes, and builds cumulative outcome history from completed
windows. No older response is substituted for an unavailable previous one.
Past-score controls exclude same-timestamp assignments. The supporting
prior-engagement direction is zero when the previous result is unavailable;
the dosage, current-policy, and context directions and future utility are
unchanged. The manifest records the history convention and aggregate counts.
`--engagement-history previous` retains the original short-gap rejection.

Verify that `date_created` records assignment time, that the recorded decision
sequence is meaningful, and that final outcome values and their observed/missing
status are available when the 30-minute window closes, before any assignment
at exactly that endpoint. Longer reporting delays need an availability-time
definition. Tied times still require the usual conditional-randomization
assumption; the corrected controls do not establish within-time ordering or
independence from this extract.

The new comparison keeps the other audit and timing checks. If it stops,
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
  --engagement-history completed \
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
paper. Timestamp-pair identity, conditional randomization, outcome availability
and upstream completeness qualifications still apply to both outcomes.

### Engagement-only command and output interpretation

Use the same original extract and seed to align the outer folds with the
historical analysis when retained participants are identical:

```bash
analysis_run="efficiency_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.compare_efficiency \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/lowsalt4life_outputs/$analysis_run" \
  --seed 20260702 --outer-folds 5 --inner-folds 3 --ridge 1e-6 \
  --engagement-history completed \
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
  --policy-reference-probability 0.8 --policy-smoothing-width 0.05 `
  --invalid-prob-action error
if ($LASTEXITCODE -ne 0) { throw 'Comparison failed; inspect locally.' }
```

The same invalid-row audit and justified `error` to `drop` change apply.
The comparison also rejects undefined future-average utilities and previous
engagement used before its 30-minute window closes. Resolve those failures
locally; do not weaken checks simply to obtain a completed run.
