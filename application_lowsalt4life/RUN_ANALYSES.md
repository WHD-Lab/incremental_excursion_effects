# Run the current LowSalt4Life analyses

Run these commands in your own local terminal from the repository root. Keep
the real input, output, and logs outside the repository and AI workspace.
The analysis commands use local Python and make no model or network calls.
Dependency installation uses the network.

The existing code already implements the requested three-way comparison. The
historical table generator and the newer comparison are separate entry points.
The historical results retain their observation-process qualification; replaying
them is different from validating that estimator for the scientific target.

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

## 3. Reproduce the historical paper tables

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

## 4. Run the updated efficiency comparison

Use the same original extract and seed to align the outer folds with the
historical analysis when retained participants are identical:

```bash
analysis_run="efficiency_$(date +%Y%m%d_%H%M%S)"
uv run --locked python -m application_lowsalt4life.compare_efficiency \
  --input "$HOME/Downloads/engage_distal.csv" \
  --out "$HOME/Downloads/lowsalt4life_outputs/$analysis_run" \
  --seed 20260702 --outer-folds 5 --inner-folds 3 --ridge 1e-6 \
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
