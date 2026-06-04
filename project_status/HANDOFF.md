# Handoff

## Goal
Bring the Biometrika manuscript to a submission-ready state, with immediate focus on strengthening the Section 7.4 pessimistic natural-gradient policy-improvement simulation so it clearly shows when plug-in updates become unreliable.

## Branch
main

## Files changed
- main_biometrika.tex
- main_biometrika.pdf
- simulation_study/simulate_section74_pessimistic_policy_improvement.py
- simulation_study/output/section74/
- simulation_study/output/section74_n100/
- simulation_study/output/section74_n50/
- figures/policy_simulation/
- project_status/

## Decisions made
- `main_biometrika.tex` remains the primary manuscript file.
- `project_status/HANDOFF.md` is now the first file a new Codex session should read.
- A reopened chat should verify that it is using the latest handoff and current-conversation updates before continuing work.
- Section 5.5 now defines the pessimistic natural-gradient policy-improvement rule and its high-confidence local improvement guarantee.
- Appendix material now includes proof details for the pessimistic policy result.
- Section 7.4 now has a baseline simulation and Table 4 showing that plug-in natural-gradient updates work reasonably at `n=300` but become increasingly optimistic at `n=100` and `n=50`.
- The current Table 4 is intentionally framed around the plug-in failure mode under sampling uncertainty, using representative radius `c=0.02`.
- The next simulation priority is a richer Section 7.3-style stress test that can show plug-in failure under omitted or incomplete moderation, not just small sample size.

## Current status
The manuscript now has substantial draft material for Sections 2 through 7, including theory, estimation, a four-part simulation section, an abstract, and appendix proofs for the main results developed so far. The pessimistic-policy extension is implemented in the manuscript and in `simulation_study/simulate_section74_pessimistic_policy_improvement.py`. Baseline Section 7.4 outputs exist for `n=300`, `n=100`, and `n=50`; Table 4 uses these to show that plug-in updates can become unreliable as uncertainty increases. The introduction and discussion still need drafting/revision, and the richer omitted-moderator stress test remains to be implemented.

## Next step
Start by extending the Section 7.4 pessimistic-policy simulation to a richer Section 7.3-style setting. The goal is to show a setting where the plug-in natural-gradient rule can fail because the estimated direction is optimistic or incompletely moderated, while the pessimistic rule reduces unsupported updates. After that run, revisit Table 4 and the surrounding prose.

## Notes for Codex
- Start every reopened session by reading this file first, then check `CURRENT_STATUS.md` and `NEXT_STEPS.md` for any newer updates.
- Before making manuscript changes, confirm that this handoff still reflects the latest conversation state.
- Main manuscript target: `main_biometrika.tex`.
- First priority on another computer: build the richer Section 7.3-style stress test for Section 7.4 before doing broader prose revision.
- Reference style file: `DR_WCLS__BmkA_/main.tex`.
