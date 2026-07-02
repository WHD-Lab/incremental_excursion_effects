# Handoff

## Goal

Bring the Biometrika manuscript through the referee-response PR sequence and
then to a submission-ready state.

## Branch

`codex/referee-pr7-structure-exposition`

Referee-response PRs 1--6 have been merged into `main`. This branch starts from
that merged state and contains the PR7 structure/exposition cleanup. PR7 is
open as PR #16 and was reported mergeable by GitHub after push.

## Referee-response sequence status

1. PR1: related-work and novelty reframing. Done and merged.
2. PR2: eligibility, regularity, and identification cleanup. Done and merged.
3. PR3: policy-improvement theory edits. Done and merged.
4. PR4: product-weight and finite-tilt baseline simulation. Done and merged.
5. PR5: time-specific EIF scope and efficiency framing. Done and merged.
6. PR6: policy-improvement simulation upgrade. Done and merged.
7. PR7: structure and exposition cleanup. Open as PR #16 and ready for review/merge.
8. PR8: appendix-level simulation robustness and terminal/burden utility evidence.
9. PR9: application section with concrete example and explicit TODOs.
10. PR10: final copyedit, metadata, captions, and code-release details.

The ordered sequence is tracked in `project_status/REFEREE_RESPONSE_PLAN.md`.

## Current PR7 scope and status

- Move projection-moderation estimation and inference out of the moderation
  target-definition section and into Estimation, after the direct, augmented,
  recursive, and cross-fitted pseudo-outcomes are defined.
- Promote pessimistic natural-gradient policy improvement from a subsection of
  Estimation to its own main section.
- Remove the leftover commented-out internal remark from the policy-improvement
  section.
- Keep the technical claims already merged in PR1--PR6 unchanged; this is a
  structure/exposition PR, not a new theory or simulation PR.
- Branch `codex/referee-pr7-structure-exposition` has been pushed and PR #16 is
  open against `main`.

## Validation for PR7

- `latexmk -pdf -interaction=nonstopmode -halt-on-error main_biometrika.tex`
  completes successfully and updates `main_biometrika.pdf`.
- Final LaTeX log has no unresolved-reference warnings. The remaining warnings
  are the existing Biometrika class-name warning plus style/line-number vbox
  warnings that occur throughout the document.
- Rendered and visually checked pages 12 and 14--18, covering the end of the
  moderation section, the moved projection-inference subsection, the efficiency
  subsection, and the promoted policy-improvement section.

## Next step after PR7

Proceed to PR8: appendix-level simulation robustness and terminal/burden utility
evidence. Keep these additions appendix-level unless a result is needed for the
main narrative.
