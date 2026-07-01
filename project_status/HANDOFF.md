# Handoff

## Goal

Bring the Biometrika manuscript to a submission-ready state through the ordered
pull-request plan.

## Branch

`codex/pr8-article-completion`

This PR8 branch is stacked on `codex/pr7-pessimistic-policy` because GitHub PR
#8 was still open when PR8 work began.

## Completed through PR8

- Rebuilt the paper-facing simulation outputs around one authoritative pipeline.
- Added generated captions and run manifests with output hashes for Sections
  6.1--6.4.
- Kept the Section 6.1 proposed target as a long-run average utility with
  treatment-induced carryover.
- Added five-fold feasible continuation-regression gradients to the Section 6.4
  policy simulation; oracle-tail rows are benchmarks only.
- Combined the Section 6.4 sample sizes and radius grid in
  `simulation_study/output/section74_final/`.
- Removed the three stale Section 6.4 output folders.
- Added numerical checks for cross-fitting and the vectorized finite-value
  recursion.
- Added conditional and projection moderation targets, identification,
  projection estimation and inference, support/smoothing guidance, and proofs.
- Replaced the Section 6.4 pessimistic policy simulation's random directional
  search with a deterministic ellipsoid-projection optimizer.
- Switched Section 6.4 to the exact chi-square cutoff and recorded the cutoff
  and optimizer tolerance in the manifest.
- Updated the generated Section 6.4 table/caption to report the full
  trust-region radius grid, lower confidence bounds, confidence-ellipsoid
  coverage, and treatment-probability shifts for the feasible analysis.
- Added `project_status/WRITING_STYLE_CARD.md`, based on four prior Dempsey
  writing examples, and used it explicitly to guide PR8.
- Drafted the Introduction and Discussion in the style-card voice: practical
  scientific setting, concrete methodological gap, plain-language core idea,
  compact contributions, and limitations framed as tradeoffs.
- Tightened the simulation-study narrative by moving the role of the four
  simulations to the start of the section and removing the redundant closing
  recap.
- Removed manuscript placeholders and changed code availability language from a
  future-tense promise to present-tense repository language.

## Validation

- Authoritative runs: 1000 replicates for Sections 6.1--6.3 and 200 replicates
  for each Section 6.4 sample size.
- All run-manifest hashes verified.
- Python simulation checks passed.
- The manuscript compiled with no undefined references or citations.
- Simulation pages were rendered and visually checked; all tables and captions
  are readable and unclipped.
- PR5 appendix script compiles and the deterministic finite-difference guard
  passes with maximum absolute error below `5e-8`.
- PR5 generated-output hashes are verified against
  `simulation_study/output/appendix_tilts/run_manifest.json`.
- The manuscript compiles with the utilities-and-tilts appendix, and the new
  appendix pages are rendered for visual table/layout checks.
- PR6 adds conditional and projection moderation targets, identification,
  projection estimation and inference, support/smoothing guidance, and proofs.
- PR6 regenerates the Section 6.3 signed-direction caption/manifest so the
  simulation is described as a signed state-dependent reallocation diagnostic
  rather than an unrestricted conditional-effect analysis.
- PR6 manuscript build: 34 pages, no undefined references/citations, LaTeX
  errors, fatal errors, overfull hboxes, or float-spec warnings in the final log.
- PR7 regenerates the Section 6.4 policy-improvement outputs with exact
  $\chi^2_{5,0.95}$ cutoff and deterministic optimizer tolerance `1e-10`.
- PR7 aligns Section 6.4 prose with the regenerated full-radius table and keeps
  oracle-tail policy rows as CSV benchmarks.
- PR8 style card is tracked in `project_status/WRITING_STYLE_CARD.md` and should
  be used for any further narrative edits.

## Current PR8 scope

- Introduction and Discussion.
- Placeholder and future-tense cleanup.
- Style-consistent tightening for clarity and concision.
- No new simulation design or theory changes.

## Next step

After PR7 and PR8 are reviewed and merged, do a final submission-readiness pass
for author metadata, acknowledgements, journal formatting, and final PDF visual
checks.
