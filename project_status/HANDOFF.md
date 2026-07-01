# Handoff

## Goal

Bring the Biometrika manuscript to a submission-ready state through the ordered
pull-request plan.

## Branch

`codex/pr5-utilities-tilts-appendix`

## Completed through PR4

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

## Validation

- Authoritative runs: 1000 replicates for Sections 6.1--6.3 and 200 replicates
  for each Section 6.4 sample size.
- All run-manifest hashes verified.
- Python simulation checks passed.
- The 29-page manuscript compiled with no undefined references or citations.
- Simulation pages 17--20 were rendered and visually checked; all tables and
  captions are readable and unclipped.
- PR5 appendix script compiles and the deterministic finite-difference guard
  passes with maximum absolute error below `5e-8`.
- PR5 generated-output hashes are verified against
  `simulation_study/output/appendix_tilts/run_manifest.json`.
- The manuscript compiles with the utilities-and-tilts appendix, and the new
  appendix pages are rendered for visual table/layout checks.

## Current PR5 scope

- Add an appendix clarifying that the primary utility is long-run or otherwise
  distal, not merely the immediate proximal outcome.
- Catalog max-normalized upward, downward, early-window, delayed,
  time-decaying, signed, state-aware, burden-aware, deployable, and oracle
  directions.
- Add deterministic finite-state appendix outputs for utility summaries,
  direction summaries, horizon/start checks, finite value curves, and
  derivative finite-difference checks.

## Next step

After PR5 is reviewed and merged, proceed to PR6: develop the moderated target,
identification, estimator, and inference, and align the signed-direction
terminology in the current Section 6.3 simulation.
