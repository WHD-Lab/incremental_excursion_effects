# Handoff

## Goal

Bring the Biometrika manuscript to a submission-ready state through the ordered
pull-request plan.

## Branch

`codex/pr4-simulation-pipeline`

## Completed in PR4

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

## Next step

After PR4 is reviewed and merged, proceed to PR6: develop the moderated target,
identification, estimator, and inference, and align the signed-direction
terminology in the current Section 6.3 simulation.
