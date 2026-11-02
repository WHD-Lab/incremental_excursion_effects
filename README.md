# Incremental Excursion Effects

Working repository for the paper on future-path incremental excursion effects in micro-randomized trials.

**Current results:** [results/README.md](results/README.md) links every retained
simulation, application table and figure input. Superseded runs are in Git
history. Run `python results/verify.py` to check the retained files.

## What is where

- `main.tex`
  Current manuscript draft in JASA-style article format. This is the main file to edit.
- `main_note.tex`
  Longer working note with derivations and earlier development of the ideas.
- `main.bib`
  Shared bibliography for the manuscript.
- `main.pdf`
  Current compiled manuscript output, when available.
- `supplement.tex` / `supplement.pdf`
  Supplementary material and its compiled output.

## Key folders

- `relevant_literature/`
  PDFs and background papers directly relevant to the manuscript.
- `aim1_simulation_example/`
  Motivating future-path simulation code.
- `simulation_study/`
  Simulation scripts, scientific codebook and current-run inventory.
- `incremental_effects/`
  Shared, data-independent continuation fitting, score construction, and
  participant inference. Start with `simulation_study/manifest.json` to see
  which studies use each engine.
- `application_lowsalt4life/`
  LowSalt4Life 2 analysis code, synthetic test fixture and private-run instructions.
- `results/`
  All current paper results, aggregate application outputs and reproduction evidence.
- `talks/`
  Editable seminar slides, figure sources, and the offline presentation. See
  `talks/README.md` for rehearsal/build instructions; the main and combined PDFs,
  offline HTML, and speaker notes are in `talks/_output/`.
- `tests/`
  Pytest checks for the simulation, efficiency, policy, and application code.
- `project_status/`
  Lightweight handoff notes for current status, next steps, and repo conventions. This is the best place to leave context for work across computers or future Codex sessions.
  Start new Codex sessions by reading `project_status/HANDOFF.md` and verifying it is the most recent handoff for the current conversation.

## Suggested workflow

1. Edit `main.tex` for the paper draft.
2. Use `main_note.tex` when you want the longer derivations or older math details.
3. Keep cross-session notes updated in `project_status/CURRENT_STATUS.md`.
4. Commit both manuscript changes and status-note changes together when they belong to the same work session.

## Python environment and tests

The [shared estimation guide](incremental_effects/README.md) maps fitting,
score construction and participant inference to their single implementations.
Simulation and LowSalt4Life adapters retain their own targets, features and
fold protocols while using those numerical routines. For the current application
command, start with [RUN_ANALYSES.md](application_lowsalt4life/RUN_ANALYSES.md).
The [November 2 code review](project_status/CODE_REVIEW_20261102.md) records
the consolidation, compatibility checks and remaining scientific qualifications.

Use `uv` for the simulation and test environment:

```bash
uv sync --locked
uv run --locked pytest
```

The pytest suite exercises deterministic finite-state checks, cross-fitting
leakage checks, Section 7.4 policy-value recursion checks, product-weight
diagnostic seams, and a synthetic LowSalt4Life application dataset.

Build both documents twice to resolve their cross-document references
(requires LaTeX with the `newtx` and `bbm` font packages):

```bash
latexmk -pdf main.tex supplement.tex
latexmk -pdf main.tex supplement.tex
```

The paper's simulation inputs use the verified October 27 rerun. The
[build record](project_status/paper_build_20261027.json) captures that day's
source/output hashes and table checks. Later manuscript edits are described in
[CURRENT_STATUS.md](project_status/CURRENT_STATUS.md); the October record does
not certify the hashes of a later PDF build.

## Reproducibility and data notes

The [current results index](results/README.md) identifies the retained October
27 simulations and October 23 application bundles. The [artifact manifest](results/manifest.json)
records original paths and hashes; `python results/verify.py` checks it without
changing files. Old output trees and redundant runs were removed. Their tracked
versions remain recoverable from Git history.

The efficiency checkpoint is retained as lossless gzip. Source snapshots,
runtime settings and selected execution/comparison evidence remain with the
current results. Generate new experiments in `scratch/`, not over saved results.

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
