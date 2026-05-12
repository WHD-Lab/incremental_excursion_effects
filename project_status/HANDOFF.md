# Handoff

## Goal
Bring the Biometrika manuscript to a submission-ready state, with immediate focus on the appendix proof structure for the general tail-recursion case before returning to broader revision of Sections 2 through 7.

## Branch
main

## Files changed
- main_biometrika.tex
- main_biometrika.pdf
- README.md
- project_status/README.md
- project_status/HANDOFF.md
- project_status/CURRENT_STATUS.md
- project_status/NEXT_STEPS.md
- project_status/REPO_NOTES.md

## Decisions made
- `main_biometrika.tex` remains the primary manuscript file.
- `project_status/HANDOFF.md` is now the first file a new Codex session should read.
- A reopened chat should verify that it is using the latest handoff and current-conversation updates before continuing work.
- The first known priority for the next session is appendix work on proofs for the general tail-recursion case beyond additive utility, using the purely distal case as a guide rather than an endpoint.
- After that appendix pass, the next paper priority is to review and sharpen Sections 2 through 7 before drafting the unfinished front matter.

## Current status
The manuscript now has substantial draft material for Sections 2 through 7, including theory, estimation, and a three-part simulation section. The appendix contains proof scaffolding and several concrete proofs, but the next missing theoretical item is a cleaner general-case proof treatment for the tail recursion beyond the additive-utility setup, with the distal-outcome appendix material serving as a special-case reference point. The introduction and discussion are still incomplete, and the abstract is still empty. The status documents have now been refreshed to match the current manuscript state and to establish a clear handoff workflow for reopened sessions.

## Next step
Start by checking the appendix and work on proofs for the general tail-recursion formulation beyond additive utility; in particular, connect the current distal-outcome treatment to the broader continuation-regression argument needed for the general case.

## Notes for Codex
- Start every reopened session by reading this file first, then check `CURRENT_STATUS.md` and `NEXT_STEPS.md` for any newer updates.
- Before making manuscript changes, confirm that this handoff still reflects the latest conversation state.
- Main manuscript target: `main_biometrika.tex`.
- First priority on another computer: inspect the appendix material around tail recursion and distal outcomes before doing any broader prose revision.
- Reference style file: `DR_WCLS__BmkA_/main.tex`.
