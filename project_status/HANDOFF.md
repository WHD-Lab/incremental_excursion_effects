# Handoff

## Goal

Bring the Biometrika manuscript through the referee-response PR sequence and
then to a submission-ready state.

## Branch

`codex/referee-pr9-lowsalt-application`

Referee-response PRs 1--8 have been merged into `main`. PR9 is the current
branch.

## Referee-response sequence status

1. PR1: related-work and novelty reframing. Done and merged.
2. PR2: eligibility, regularity, and identification cleanup. Done and merged.
3. PR3: policy-improvement theory edits. Done and merged.
4. PR4: product-weight and finite-tilt baseline simulation. Done and merged.
5. PR5: time-specific EIF scope and efficiency framing. Done and merged.
6. PR6: policy-improvement simulation upgrade. Done and merged.
7. PR7: structure and exposition cleanup. Done and merged as PR #16.
8. PR8: appendix-level distal endpoint and burden-adjusted distal utility evidence. Done and merged as PR #18.
9. PR9: LowSalt4Life 2 application section with placeholder tables and private-data-ready code. Current.
10. PR10: final copyedit, metadata, captions, and code-release details.

The ordered sequence is tracked in `project_status/REFEREE_RESPONSE_PLAN.md`.

## Current PR9 scope

- Add a main-text LowSalt4Life 2 application template section.
- Use the private merged schema `engage_distal.csv`, with one row per eligible
  restaurant/grocery decision point.
- Keep the real data out of git. The expected private path is
  `application_lowsalt4life/data/private/engage_distal.csv`.
- Primary utility: long-run average of `app_open_value` from the starting
  decision time through the participant's final observed decision point.
- Distal utilities: `last_sbp`, `last_sodium`, and `last_natokratio`, with
  `baseline_sbp`, `baseline_sodium`, and `baseline_natokratio` used as precision
  controls. Do not use change scores as the primary analysis unless the user
  explicitly changes scope.
- Main directions: dosage tilt (`g=1`) and the simple learned-policy direction
  derived from final-month average `prob_sent` relative to 0.8.
- Report estimates by treatment arm (`App + JITAI`, `App + Optimized JITAI`)
  and starting-time phase (first 2 months, months 3--4, months 5--6).
- Include message-type moderation and message-type reallocation as appendix
  placeholder tables.

## PR9 files of interest

- `application_lowsalt4life/README.md`: reference document for future
  Codex/Claude sessions and analysts.
- `application_lowsalt4life/analyze_engage_distal.py`: private-data-ready
  analysis script. It should be syntax-checked but not run on real data in this
  repo session.
- `application_lowsalt4life/output/*.tex`: placeholder tables currently
  included by the manuscript; these are overwritten by the private-data run.
- `.gitignore`: ignores the private raw data path.

## Validation notes

- It is appropriate to run `python -m py_compile` on the analysis script.
- It is appropriate to compile `main_biometrika.tex` because the manuscript
  includes placeholder tables.
- Do not run the analysis script on real data unless the user explicitly places
  data in the ignored private path and asks for the run.

## Next step after PR9

Proceed to PR10: final copyedit, submission metadata, captions, and
code-release details.
