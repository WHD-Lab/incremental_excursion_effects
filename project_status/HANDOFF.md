# Handoff

## Goal

Finalize the manuscript after two Claude reviewer-style review passes, then
move into main-author final edits and Overleaf integration.

## Current Branch

`codex/pr10-round2-tail-application`

This branch contains the round-2 reviewer-response updates, including the
tail-augmented LowSalt4Life application. The manuscript wrapper has been
switched from the Biometrika class to the provided JASA-style article template.

## Files Of Interest

- `main.tex`: primary manuscript source.
- `main.pdf`: compiled manuscript output.
- `main.bib` and `agsm.bst`: bibliography inputs.
- `application_lowsalt4life/`: private-data-ready application code and
  aggregate outputs; raw data should never be committed.
- `project_status/`: cross-session notes.

## Validation

Run:

```bash
uv run pytest
latexmk -pdf main.tex
```

Do not remove or stage local review notes unless the user explicitly asks.

## Next Step

Prepare for Overleaf integration. After Overleaf is working, pause for the
user's full main-author read-through.
