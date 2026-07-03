# Referee-Response PR Plan

This sequence addresses the top-tier statistics-journal critiques summarized in
`referee_report_main_biometrika.md`. The report itself is a local review
artifact and is not part of the manuscript source unless deliberately added.

## Ordered PR sequence

1. Related-work and novelty reframing.
2. Eligibility, regularity, and identification cleanup.
3. Policy-improvement theory edits.
4. Product-weight and finite-tilt baseline simulation.
5. Time-specific EIF scope and efficiency framing.
6. Policy-improvement simulation upgrade.
7. Structure and exposition cleanup.
8. Appendix-level simulation robustness and terminal/burden utility evidence.
9. Application section with a concrete example and private-data-ready code.
10. Final copyedit, submission metadata, captions, and code-release details.

## Current PR

PR10 is current on `codex/referee-pr10-final-cleanup`, stacked on PR9 until PR9
is merged. It covers final submission-facing copyedit, metadata cleanup,
caption polish, and code/data availability details.

## Open prerequisite PR

PR9 is open as GitHub PR #19 on `codex/referee-pr9-lowsalt-application`. It
adds a focused LowSalt4Life 2 application using the merged private schema
`engage_distal.csv`, private-data-ready code, and reviewed aggregate
manuscript/appendix tables from the user's private run. The real data and
participant-level derivative contributions are not committed.

## Scoping notes

- Use "eligibility" rather than "availability" for MRT decision times where
  treatment cannot be delivered. PR2 should make clear that incremental tilts
  work naturally with eligibility restrictions: the intervention tilts only
  eligible decision times, so positivity is required only on the eligible set.
- PR9 should not commit private LowSalt4Life data. The preferred workflow is to
  pass the private file path via `--input`; the run manifest records only the
  filename and intentionally omits the private absolute path. Aggregate tables
  may be committed only after review.
- PR9's main application target is the future average of `app_open_value`.
  The paper-facing distal utility is final systolic blood pressure,
  residualized on baseline SBP and scaled so positive values correspond to
  lower final SBP in 10-mmHg units. Sodium and sodium/potassium-ratio analyses
  are out of scope for this paper PR.
- PR9 reports the App + Optimized JITAI arm only, with dosage and
  learned-policy-direction tilts by phase. Message-type moderation for grocery
  and restaurant decision points is reported in the appendix. Reallocation
  directions are out of scope for this paper PR.
- PR10 should not invent the full author list or journal production dates.
  Those remain user/journal-facing metadata items. PR10 should remove visible
  placeholders from the compiled PDF and document code/data availability.
- PR5 should avoid promising a fully efficient all-times estimator. The target
  is a time-specific EIF statement, with an explicit caveat that combining times
  creates cross-time issues and stronger assumptions would be needed for a full
  joint efficient estimator.
