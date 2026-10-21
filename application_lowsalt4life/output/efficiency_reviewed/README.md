# Reviewed aggregate handoff

The comparison writes to the analyst's private output folder outside the
repository. After reviewing the ten aggregate files for disclosure, copy
only the approved files here under a unique run ID. No analysis has been run
on private data by the assistant. This folder is a handoff location, not a
destination for raw data or a command that edits the paper.

The commands below use the variables from the application README's run commands.
Run them only after local review. Do not copy `comparison_error.log` or the
input file. Git ignores these result subfolders until an explicitly approved
release is staged. Copying them here makes them available to the workspace
and to a later assistant request to update the paper.

## Windows PowerShell, from the repository root

```powershell
$approvedFiles = @(
  'efficiency_paper_candidates.csv',
  'efficiency_primary_dosage.csv',
  'efficiency_estimates.csv',
  'efficiency_paired_differences.csv',
  'efficiency_calibration.csv',
  'efficiency_future_score.csv',
  'efficiency_manifest.json',
  'READ_ME.txt',
  'engagement_data_audit.json',
  'ENGAGEMENT_DATA_AUDIT.txt'
)
if ((Get-Content -LiteralPath (Join-Path $analysisOutput 'efficiency_manifest.json') -Raw | ConvertFrom-Json).status -ne 'complete') {
  throw 'The run is not complete.'
}
$reviewedOutput = Join-Path 'application_lowsalt4life\output\efficiency_reviewed' $analysisRun
if (Test-Path -LiteralPath $reviewedOutput) { throw 'Choose a new run ID.' }
New-Item -ItemType Directory -Path $reviewedOutput | Out-Null
foreach ($name in $approvedFiles) {
  Copy-Item -LiteralPath (Join-Path $analysisOutput $name) -Destination (Join-Path $reviewedOutput $name)
}
```

## macOS Terminal, from the repository root

```bash
reviewed_output="application_lowsalt4life/output/efficiency_reviewed/$analysis_run"
if .venv/bin/python -c 'import json,sys; from pathlib import Path; assert json.loads((Path(sys.argv[1])/"efficiency_manifest.json").read_text())["status"] == "complete"' "$analysis_output" && mkdir "$reviewed_output"; then
  for name in efficiency_paper_candidates.csv efficiency_primary_dosage.csv \
    efficiency_estimates.csv efficiency_paired_differences.csv \
    efficiency_calibration.csv efficiency_future_score.csv \
    efficiency_manifest.json READ_ME.txt \
    engagement_data_audit.json ENGAGEMENT_DATA_AUDIT.txt; do
    cp -n "$analysis_output/$name" "$reviewed_output/$name" || break
  done
fi
```

Then give the assistant this run folder and confirm the aggregates are approved
for review. The paper update should use `full_utility` rows only for the primary
comparison, with `plain`, `unit_prefix` (past-score), and `past_score_post_f`.
Check the source/output hashes and retain the paired differences, F diagnostics,
and calibration sensitivities. A smaller estimated SE is not evidence that
coverage is correct. The legacy-tail observation-process issue remains open.
