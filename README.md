# Incremental Excursion Effects

Code, manuscript sources, and reviewed results for the paper on future-path
incremental excursion effects in sequentially randomized trials. The current
submission workflow targets JRSSB.

**Start with the [review guide](REVIEW_GUIDE.md)** for an ordered paper-to-code
route, the scientific checks to make, and the validation commands. The
[results index](results/README.md) identifies the saved tables, figures, and
supporting evidence used by the current manuscript and supplement.

## Current paper and implementation

| Material | Where to start |
| --- | --- |
| Main manuscript and compiled review copy | [main.tex](main.tex), [main.pdf](main.pdf) |
| Supplement and active efficiency-benchmark input | [supplement.tex](supplement.tex), [supplement.pdf](supplement.pdf), [efficiency_benchmarks.tex](efficiency_benchmarks.tex) |
| Shared fitting, scores, and participant inference | [incremental_effects/](incremental_effects/README.md) |
| Five current simulation/design families | [simulation_study/](simulation_study/README.md), [codebook](simulation_study/CODEBOOK.md), [inventory](simulation_study/manifest.json) |
| Motivating future-path example | [aim1_simulation_example/](aim1_simulation_example/README.md) |
| Current LowSalt4Life analyses and data contract | [application_lowsalt4life/](application_lowsalt4life/README.md), [analyst commands](application_lowsalt4life/RUN_ANALYSES.md) |
| Frozen paper results and provenance | [results/](results/README.md) |
| Implementation and reproducibility checks | [tests/](tests/) |
| Bibliography and submission materials | [main.bib](main.bib), [cover letter](cover_letter.tex), [submission notes](project_status/JRSSB_SUBMISSION_NOTES.md) |

Study adapters define their targets, features, participant folds, and aggregation.
The shared package owns reusable numerical fitting, score arithmetic, covariance,
and intervals. Some older simulation/application entry points remain for
compatibility and testing; the review guide and inventories identify current
paper entry points.

## Presentations and background

- [talks/](talks/README.md) contains the active seminar slides, figure generators,
  offline presentation, and build instructions.
- [background/](background/README.md) contains literature PDFs, the earlier
  derivation note, separate theory modules, and the incomplete companion-paper
  draft. These are outside the current paper's build and review route.
- [project_status/](project_status/README.md) contains concise current handoffs
  and priorities. Earlier session records are preserved in its `history/`
  directory; dated audit/build receipts remain available alongside the index.

Superseded drafts and old result trees remain recoverable from Git history.
The background and results indexes give the relevant recovery commits.

## Install and validate

Use Python 3.11 or newer and the locked environment, from the repository root:

```bash
uv sync --locked
uv run --locked pytest
uv run --locked python results/verify.py
uv run --locked python -m simulation_study.manifest --check
```

The result verifier checks all 154 retained artifacts. The simulation inventory
checks five current families without running experiments. Tests include exact
score identities, participant-fold isolation, covariance scaling, synthetic
application CLIs, and supporting historical methods. Passing these checks does
not replace a full simulation rerun or analyst-side private-data replication.

Build the main paper and supplement with LaTeX, including `newtx` and `bbm`:

```bash
latexmk -pdf main.tex supplement.tex
latexmk -pdf main.tex supplement.tex
```

The second invocation resolves cross-document references. Saved build receipts
describe their recorded source/PDF versions; they do not certify later builds.

## Results and private data

Keep reviewed evidence in `results/`. Use fresh ignored `scratch/` directories
for new public experiments and rendering. The generation-time source snapshot,
environment, settings, execution logs, and comparison receipts accompany the
retained results; current source includes later maintenance changes.

LowSalt4Life participant data are private. Do not upload, preview, or process
private participant records or participant-level derived quantities in an AI
session. An authorized analyst runs the documented commands in a separate local
terminal with input and output outside the repository and AI workspace. Only
locally reviewed aggregates should be shared. The checked-in synthetic fixture
tests interfaces and implementation; it does not reproduce the trial estimates
or substitute for a representative simulated dataset.

For a new or resumed Codex session, read
[project_status/HANDOFF.md](project_status/HANDOFF.md), verify it is the latest
handoff for the conversation, and check current status and next steps before
continuing.
