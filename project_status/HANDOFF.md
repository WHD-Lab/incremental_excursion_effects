# Handoff

## Goal
Bring the Biometrika manuscript to a submission-ready state, with immediate focus on the appendix proof structure for the general tail-recursion case before returning to broader revision of Sections 2 through 7.

## Branch
main

## Files changed
- main_biometrika.tex
- project_status/HANDOFF.md

## Decisions made
- `main_biometrika.tex` remains the primary manuscript file.
- `project_status/HANDOFF.md` is now the first file a new Codex session should read.
- A reopened chat should verify that it is using the latest handoff and current-conversation updates before continuing work.
- The manuscript now contains a main-text remark on purely distal outcomes plus an appendix section `app:distal` that rederives the estimand and estimators for a distal endpoint using continuation regressions.
- The broken main-text placeholder `Appendix XX` has been replaced by a live reference to Appendix~`\ref{app:distal}`.
- The first known priority for the next session is to decide whether the appendix should remain a distal special case or be rewritten as a unified general continuation-regression appendix with the distal case as a corollary.
- After that appendix pass, the next paper priority is to review and sharpen Sections 2 through 7 before drafting the unfinished front matter.

## Current status
The manuscript now has substantial draft material for Sections 2 through 7, including theory, estimation, and a three-part simulation section. The distal-outcome clarification is now present in two places: a main-text remark after the tail-regression corollary and an appendix section labeled `app:distal`. That appendix currently works as a self-contained special case for purely distal endpoints, and the main recursive subsection now links to it correctly. The remaining theoretical question is whether to stop there or replace the special-case appendix with a broader continuation-regression theorem that unifies additive utilities and distal endpoints. The introduction and discussion are still incomplete, and the abstract is still empty.

## Next step
Start by reviewing the new distal-outcome appendix material in `main_biometrika.tex` and decide whether to:
1. keep it as a distal special-case appendix, or
2. rewrite it into a unified general continuation-regression appendix with the distal case as a corollary.
If choosing (2), the first concrete manuscript task is to replace the current special-case framing with a general continuation-value theorem and corresponding estimator corollary.

## Notes for Codex
- Start every reopened session by reading this file first, then check `CURRENT_STATUS.md` and `NEXT_STEPS.md` for any newer updates.
- Before making manuscript changes, confirm that this handoff still reflects the latest conversation state.
- Main manuscript target: `main_biometrika.tex`.
- First priority on another computer: inspect the appendix material around tail recursion and distal outcomes before doing any broader prose revision.
- Reference style file: `DR_WCLS__BmkA_/main.tex`.
