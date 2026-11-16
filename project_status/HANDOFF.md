# Handoff

Updated November 16, 2026. Read this alongside [CURRENT_STATUS.md](CURRENT_STATUS.md)
and [NEXT_STEPS.md](NEXT_STEPS.md) before continuing maintenance.

## Task and decisions

The author declared the paper complete and authorized repository cleanup so a
reader arriving from the paper can find the estimators, simulations, and analysis
code. The primary audience is now the paper reader. Start at the
[root README](../README.md), [reproduction guide](../REPRODUCING.md), and
[paper-to-code map](../REVIEW_GUIDE.md#paper-to-code-map).

Submission to JRSSB comes before arXiv. The author explicitly requested leaving
the paper URL and arXiv identifier unset. Citation metadata uses the manuscript
title and authors without inventing a publication identifier.

## Git context

Work is on `main`, the authoritative submission-ready version. The author's existing manuscript,
PDF, presentation, and build-receipt changes were preserved in baseline commit
`52bdd6b`, tagged as `paper-baseline-2026-11-16`, before cleanup.
Check Git status and history for subsequent cleanup commits.

The author requested a single working branch. On November 16, `main` was
fast-forwarded to include all completed cleanup commits. Earlier states remain
in Git history, and the pre-cleanup finished paper is marked by
`paper-baseline-2026-11-16`. The temporary cleanup branch is no longer needed.
From an existing clone on another computer:

```bash
git fetch origin --prune --tags
git switch main
git pull --ff-only
```

GitHub remains private. Visibility, reviewer access, and a public release are
separate publication steps; see [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md).
Existing untracked candidate-slide files and the journal-template checkout were
left in place. Editor settings are now ignored.

## Preservation and validation

Scientific Python, manuscript sources/PDFs, and retained numerical payloads were
preserved. The simulation inventory changed only its display titles to match the
finished paper. Historical modules remain at their existing paths because some
are imported by current adapters or tests. Frozen provenance remains unchanged.
See [CURRENT_STATUS.md](CURRENT_STATUS.md) for checks and their scope.

Use fresh ignored `scratch/` paths for public examples. Private trial records and
participant-level derived quantities stay outside the repository and AI workspace;
an authorized analyst uses the [local run guide](../application_lowsalt4life/RUN_ANALYSES.md).
The tiny synthetic fixture tests interfaces rather than reproducing trial estimates.

The [previous handoff](history/HANDOFF_through_20261103.md) is historical.
