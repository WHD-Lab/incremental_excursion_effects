# Handoff

## Goal

Bring the Biometrika manuscript through the referee-response PR sequence and
then to a submission-ready state.

## Branch

`codex/referee-pr8-distal-appendix-robustness`

Referee-response PRs 1--7 have been merged into `main`. PR8 is the current
branch.

## Referee-response sequence status

1. PR1: related-work and novelty reframing. Done and merged.
2. PR2: eligibility, regularity, and identification cleanup. Done and merged.
3. PR3: policy-improvement theory edits. Done and merged.
4. PR4: product-weight and finite-tilt baseline simulation. Done and merged.
5. PR5: time-specific EIF scope and efficiency framing. Done and merged.
6. PR6: policy-improvement simulation upgrade. Done and merged.
7. PR7: structure and exposition cleanup. Done and merged as PR #16.
8. PR8: appendix-level distal endpoint and burden-adjusted distal utility evidence. Current.
9. PR9: application section with concrete example and explicit TODOs.
10. PR10: final copyedit, metadata, captions, and code-release details.

The ordered sequence is tracked in `project_status/REFEREE_RESPONSE_PLAN.md`.

## Current PR8 scope

- Keep the main estimator simulations fixed.
- Add a genuinely distal terminal endpoint \(D_{T+1}\) to the appendix
  finite-state utility checks.
- Add a burden-adjusted distal utility
  \(D_{T+1}-0.10(T-t+1)^{-1}\sum_{u=t}^T A_u\).
- Clarify in the appendix that the existing terminal row is the final proximal
  outcome \(Y_{T+1}\), while \(D_{T+1}\) is a separate endpoint measured after
  follow-up.
- Add only a short main-text pointer to the appendix.

## PR8 validation so far

- Regenerated `simulation_study/output/appendix_tilts/` with
  `simulate_appendix_utilities_tilts.py`.
- The appendix finite-difference guard passed with maximum absolute error
  `2.624e-10`.
- `python -m py_compile simulation_study/simulate_appendix_utilities_tilts.py`
  passed.

## Next step after PR8

Proceed to PR9: application section with a concrete example and explicit TODOs.
