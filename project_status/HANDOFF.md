# Handoff

## Goal

Bring the Biometrika manuscript to a submission-ready state through the ordered
pull-request plan.

## Branch

`codex/pr6-moderated-targets`

## Completed through PR6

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

## Current PR6 scope

- Define cell-specific conditional future-path derivatives for discrete
  moderators and finite-dimensional projection targets for richer summaries.
- Show conditional identification by direct and augmented pseudo-outcomes.
- Provide root-`n` projection inference with a sandwich covariance estimator.
- Tighten Section 6.3 language around signed directions
  `g_s2=2*S2-1` and `g_s3=2*S3-1`.

## Next step

After PR6 is reviewed and merged, proceed to PR7: deterministic pessimistic
optimization, exact chi-square cutoff, and final policy-theory/reporting
alignment.
