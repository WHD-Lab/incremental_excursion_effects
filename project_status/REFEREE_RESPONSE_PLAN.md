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
9. Application section with a concrete example and explicit remaining TODOs.
10. Final copyedit, submission metadata, captions, and code-release details.

## Current PR

PR9 is drafted on `codex/referee-pr9-lowsalt-application`. It adds a
LowSalt4Life 2 application template using the merged private schema
`engage_distal.csv`, placeholder manuscript/appendix tables, and code for the
user to run later on the private data. The real data are not committed.

## Most recent completed PR

PR8 addressed appendix-level robustness for utilities. It added a genuinely
distal terminal endpoint \(D_{T+1}\), a burden-adjusted distal utility, and
generated finite-state checks distinguishing final proximal outcomes from
separate distal endpoints.

## Scoping notes

- Use "eligibility" rather than "availability" for MRT decision times where
  treatment cannot be delivered. PR2 should make clear that incremental tilts
  work naturally with eligibility restrictions: the intervention tilts only
  eligible decision times, so positivity is required only on the eligible set.
- PR9 should not commit private LowSalt4Life data. The raw file
  `engage_distal.csv` belongs under the ignored
  `application_lowsalt4life/data/private/` directory. Aggregate tables may be
  committed only after review.
- PR9's main application target is the future average of `app_open_value`.
  Distal utilities are `last_sbp`, `last_sodium`, and `last_natokratio`, using
  corresponding baseline variables as precision controls rather than primary
  change-score outcomes.
- PR9 reports dosage tilts, a simple learned-policy-direction tilt, treatment
  arm splits, phase splits, and message-type moderation/reallocation
  placeholders.
- PR5 should avoid promising a fully efficient all-times estimator. The target
  is a time-specific EIF statement, with an explicit caveat that combining times
  creates cross-time issues and stronger assumptions would be needed for a full
  joint efficient estimator.
