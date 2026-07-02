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

PR7 has been merged as PR #16. The next planned item is PR8: appendix-level
simulation robustness and terminal/burden utility evidence.

## Most recent completed PR

PR7 addressed the structure and exposition critique. It separated target
definitions from estimation results by moving projection-moderation inference
into the Estimation section, promoted pessimistic natural-gradient policy
improvement to its own main section, and removed leftover internal-comment
material from the manuscript source.

## Scoping notes

- Use "eligibility" rather than "availability" for MRT decision times where
  treatment cannot be delivered. PR2 should make clear that incremental tilts
  work naturally with eligibility restrictions: the intervention tilts only
  eligible decision times, so positivity is required only on the eligible set.
- PR7 should be a structural cleanup, not a new theory or simulation PR.
  Preserve the technical claims already merged in PR1--PR6.
- PR5 should avoid promising a fully efficient all-times estimator. The target
  is a time-specific EIF statement, with an explicit caveat that combining times
  creates cross-time issues and stronger assumptions would be needed for a full
  joint efficient estimator.
- PR8 should keep robustness and terminal/burden utility additions at appendix
  level unless a result is needed for the main narrative.
- PR9 will add an application section around a concrete example, with major
  TODOs left explicit if the example is not yet fully executable.
