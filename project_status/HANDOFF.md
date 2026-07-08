# Handoff

## Goal

Bring the Biometrika manuscript through the referee-response PR sequence and
then to a submission-ready state.

## Current Branch

`codex/pr9-final-submission-cleanup`

This branch was created from the active manuscript base
`codex/pr5-proof-regularity-cleanup` at commit `4a99867`, which merges the
LowSalt prior-engagement curve and analytic-interval cleanup. The local
`main` branch is a separate older line for this repository, so continue from
the current branch or the active base rather than assuming `main` contains the
latest manuscript edits.

## Current PR Scope

PR9 is the final submission-facing cleanup pass:

- remove visible placeholder author and production metadata from the compiled
  manuscript;
- tighten code/data availability and reproducibility wording;
- check captions and interval wording for consistency;
- update repository status notes so future sessions do not follow stale PR
  references;
- recompile the PDF and run the test suite before opening the PR.

The full author list remains a user-facing item. Do not invent coauthors,
emails, journal dates, DOI, access-date text, or received/revised dates.

## Recent Completed Work

- Related-work and novelty framing were tightened.
- Eligibility, regularity, identification, and proof language were cleaned up.
- Policy-improvement theory and simulations were strengthened.
- Product-weight instability, direction standardization, and additional
  utility checks were added.
- Time-specific EIF and efficiency framing were narrowed and connected to
  control-variate refinements.
- The LowSalt4Life 2 application now focuses on the fixed App + JITAI arm,
  reports four adapted directions, includes a prior-engagement curve, and uses
  participant-level Wald/delta-method intervals from the asymptotic influence
  expansion. The optimized arm remains descriptive.

## Files of Interest

- `main_biometrika.tex` and `main_biometrika.pdf`: manuscript source and
  compiled PDF.
- `README.md`: repository-level reproducibility and private-data notes.
- `application_lowsalt4life/README.md`: private-data analysis contract and
  future analyst notes.
- `application_lowsalt4life/analyze_engage_distal.py`: private-data-ready
  analysis script.
- `application_lowsalt4life/output/`: aggregate LowSalt4Life tables and plot
  data; raw data should never be committed.
- `project_status/`: cross-session notes.

## Validation Notes

- Run `uv run pytest`.
- Run `latexmk -pdf main_biometrika.tex`.
- If checking layout, render the LowSalt application page and the title page.
- Do not remove or stage local review notes unless the user explicitly asks.

## Next Step

Finish PR9, open the pull request, and then let the user review the compiled
PDF before merging.
