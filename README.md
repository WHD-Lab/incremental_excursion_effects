# Incremental Excursion Effects

Working repository for the Biometrika paper on future-path incremental excursion effects in micro-randomized trials.

## What is where

- `main_biometrika.tex`
  Current manuscript draft in Biometrika style. This is the main file to edit.
- `main_note.tex`
  Longer working note with derivations and earlier development of the ideas.
- `main.bib`
  Shared bibliography for the manuscript.
- `main_biometrika.pdf`
  Current compiled manuscript output, when available.

## Key folders

- `DR_WCLS__BmkA_/`
  Reference Biometrika paper and style example. Use this for tone, structure, and journal formatting conventions.
- `relevant_literature/`
  PDFs and background papers directly relevant to the manuscript.
- `aim1_simulation_example/`
  Initial simulation code and figures. This is a starting point for the paper simulation section, not the final simulation suite.
- `project_status/`
  Lightweight handoff notes for current status, next steps, and repo conventions. This is the best place to leave context for work across computers or future Codex sessions.
  Start new Codex sessions by reading `project_status/HANDOFF.md` and verifying it is the most recent handoff for the current conversation.

## Suggested workflow

1. Edit `main_biometrika.tex` for the paper draft.
2. Use `main_note.tex` when you want the longer derivations or older math details.
3. Keep cross-session notes updated in `project_status/CURRENT_STATUS.md`.
4. Commit both manuscript changes and status-note changes together when they belong to the same work session.

## Python environment and tests

Use `uv` for the simulation and test environment:

```bash
uv sync
uv run pytest
```

The pytest suite exercises deterministic finite-state checks, cross-fitting
leakage checks, Section 7.4 policy-value recursion checks, product-weight
diagnostic seams, and a synthetic LowSalt4Life application dataset.

The manuscript can be rebuilt with:

```bash
latexmk -pdf main_biometrika.tex
```

## Reproducibility and data notes

Paper-facing simulation scripts live in `simulation_study/` and
`aim1_simulation_example/`. Generated outputs include CSV summaries, LaTeX
tables/captions, figures, and run manifests with seeds and run settings. The
Python dependencies are recorded in `pyproject.toml` and `uv.lock`.

The LowSalt4Life 2 participant-level data are private and are not stored in this
repository. The `application_lowsalt4life/` folder contains a documented script
that can be run with `--input /absolute/path/to/engage_distal.csv`; only
aggregate outputs should be committed. A tiny synthetic decision-point CSV is
checked in under `application_lowsalt4life/data/synthetic/` for tests and
interface documentation.

## LaTeX build artifacts

The repo ignores common LaTeX auxiliary files such as `.aux`, `.log`, and `.synctex.gz`. The manuscript PDF is not ignored.

## Recommended cross-computer handoff files

The `project_status/` folder is worth keeping. I recommend using it for:

- `HANDOFF.md`
  Primary handoff file. Read this first at the start of every new Codex session, verify it is the latest handoff for the current conversation, summarize the current state, then do the next step.
- `CURRENT_STATUS.md`
  Short summary of where the draft stands right now.
- `NEXT_STEPS.md`
  Concrete writing, theory, and simulation tasks.
- `REPO_NOTES.md`
  Practical repo conventions, build notes, and any workflow choices that should persist across sessions.

That gives both you and Codex a stable place to recover context quickly on another machine.
