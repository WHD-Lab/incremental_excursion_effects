# Current Status

## Paper draft

- `main_biometrika.tex` is now the primary manuscript file.
- Sections 2 through 7 are now substantially drafted.
- The current draft includes:
  - setup and estimand,
  - identification,
  - recursive characterization,
  - relation to causal excursion effects and weighted effect parameters,
  - estimation,
  - simulation study with three subsections,
  - appendix proofs for the main results developed so far.

## Current writing state

- The draft has been cleaned to read closer to the style of `DR_WCLS__BmkA_/main.tex`.
- Notation has been mostly unified around `\theta_t^g` as the main target parameter.
- The simulation section is now drafted, including a motivating example and two estimator-focused studies.
- The introduction and discussion remain incomplete, and the abstract is still empty.
- The next substantive pass should focus on sharpening Sections 2 through 7 for mathematical flow, journal voice, and main-text versus appendix boundaries before drafting the front matter.

## Repo structure

- The Git repo root is the top-level project folder.
- The earlier accidentally nested GitHub scaffold folder has been removed.
- `project_status/` is the canonical session-to-session handoff folder.
- New Codex sessions should start by reading `project_status/HANDOFF.md`, checking that it is the latest handoff for the current conversation, and only then continuing the work.

## Last substantial Codex work

- Added the simulation-study material now appearing in Section 7.
- Clarified the continuation-regression treatment of purely distal outcomes and the distal tail-regression discussion.
- Added a dedicated `project_status/HANDOFF.md` template and a `project_status/README.md` start-here note for future sessions.
