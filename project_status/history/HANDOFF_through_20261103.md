# Handoff

Updated November 3, 2026. Read this first at the start of each new or reopened
Codex session. Verify that it is the latest handoff for the current conversation,
then check [current status](CURRENT_STATUS.md) and [next steps](NEXT_STEPS.md),
summarize the current state, and continue the active task.

## Active task

The author is conducting a final codebase review: documentation, correctness,
paper-to-code traceability, and a repository layout that makes background and
future-project material easy to skip. The organization and documentation pass
is complete. Start the author's review with [REVIEW_GUIDE.md](../REVIEW_GUIDE.md).

The checkout is on `work`. Before these changes, it matched fetched
`origin/main` at `609c85e`; the latest talk edits and reviewed manuscript were
already present. The author requested publication of this organization pass.
Check `git status`, the latest commit, and `origin/main` before continuing.

## Current paper and code

- Edit [main.tex](../main.tex), [supplement.tex](../supplement.tex),
  [efficiency_benchmarks.tex](../efficiency_benchmarks.tex), and
  [main.bib](../main.bib). The submission target is JRSSB; the existing article
  layout is retained. The cover letter is a draft, not a submission.
- [results/README.md](../results/README.md) indexes the five current
  simulation/design families and three application result sets. Preserve the
  reviewed numerical outputs, source snapshots, references and provenance.
- [incremental_effects/README.md](../incremental_effects/README.md) identifies
  the shared fitting, score and inference implementations. Study adapters own
  their scientific targets, features, fold protocols and aggregation.
- For the current application, use `compare_pooled`, described in
  [RUN_ANALYSES.md](../application_lowsalt4life/RUN_ANALYSES.md).
  Historical `reproduce_paper` replay deliberately uses its pinned Git source.
- Background theory, literature and the companion project are under
  [background/](../background/). They are separate from current paper inputs.
  [talks/README.md](../talks/README.md) remains the presentation build guide.

## Completed changes and verification

Current guides now provide an ordered paper-to-code review route. Background
material is grouped under `background/`; seven superseded pooled-theory draft
files were removed from the checkout with exact recovery paths documented.
Earlier status chronologies are preserved unchanged in `project_status/history/`.

The three initial checkout test failures are resolved: seven missing provenance
logs were restored exactly, with a narrow ignore exception, and two test guards
no longer assume removed legacy directories exist. Final November 3 checks:

- Locked full suite: **741 passed, zero failed or skipped**, in 21.05 seconds.
- Retained results: **154 artifacts across eight saved runs** verify.
- Simulation inventory: **five current families** validate.
- All **225 local Markdown destinations** in 17 current/changed guides resolve,
  including anchors; **20 active LaTeX input/figure/data references** across
  21 sources exist. `git diff --check` passes.

Scientific code, current manuscript sources/PDFs and saved numerical results
were not changed. No new Monte Carlo studies, private-data analyses or PDF
rebuilds were performed. These checks cover implementation tests, artifact
integrity and navigation; they do not certify every scientific argument or
manuscript number. The author's scientific/numerical review and submission
tasks remain in [NEXT_STEPS.md](NEXT_STEPS.md).

## Scientific and data boundaries

Keep the complete-utility versus historical tail distinction, pooled-ratio
aggregation, participant-level uncertainty, and exploratory pooled-adaptive-arm
qualification. Post-start C/F controls do not establish full efficiency for a
random-start ratio. Policy lower bounds concern the first-order change.

The author requires private participant records and participant-level derived
quantities to stay outside the repository and AI workspace. Develop with the
synthetic fixture; only the analyst runs private-data commands locally and
returns disclosure-reviewed aggregates. The fixture does not satisfy JRSSB's
full-analysis simulated-data requirement. See
[submission notes](JRSSB_SUBMISSION_NOTES.md) for DOI and restricted-data items.

## Previous work

The complete prior [handoff](history/HANDOFF_through_20261102.md),
[status](history/CURRENT_STATUS_through_20261102.md), and
[next-step chronology](history/NEXT_STEPS_through_20261102.md) are preserved
unchanged. Their old branch names, paths, page counts and completed tasks are
historical records. Use the current files above to decide what to do next.
