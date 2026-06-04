# Current Status

## Paper draft

- `main_biometrika.tex` is now the primary manuscript file.
- Sections 2 through 7 are now substantially drafted, including the new pessimistic natural-gradient policy-improvement material.
- The current draft includes:
  - setup and estimand,
  - identification,
  - recursive characterization,
  - relation to causal excursion effects and weighted effect parameters,
  - estimation,
  - simulation study with four subsections,
  - appendix proofs for the main results developed so far, including the pessimistic policy result.

## Current writing state

- The abstract has been drafted into the manuscript.
- Section 5.5 now introduces pessimistic natural-gradient policy improvement with a lower-confidence-bound recommendation rule.
- Section 7.4 now reports a baseline stress test showing when plug-in natural-gradient updates become unreliable as sample size decreases.
- The introduction and discussion remain incomplete.
- The next substantive pass should focus on the richer Section 7.3-style stress test for the pessimistic policy method, then sharpen Sections 2 through 7 for mathematical flow and journal voice.

## Repo structure

- The Git repo root is the top-level project folder.
- The earlier accidentally nested GitHub scaffold folder has been removed.
- `project_status/` is the canonical session-to-session handoff folder.
- New Codex sessions should start by reading `project_status/HANDOFF.md`, checking that it is the latest handoff for the current conversation, and only then continuing the work.

## Last substantial Codex work

- Added the pessimistic natural-gradient policy-improvement method to the manuscript, with appendix proof material.
- Implemented and ran Section 7.4 baseline simulations for `n=300`, `n=100`, and `n=50`.
- Revised Table 4 to emphasize the plug-in failure mode under increased sampling uncertainty.
- Collected regenerated policy figures under `figures/policy_simulation/`.
