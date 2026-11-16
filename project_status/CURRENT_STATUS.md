# Current status

Updated November 16, 2026. The paper is complete according to the author. The
repository cleanup makes the code and evidence accessible to a reader arriving
from the paper. JRSSB submission is planned before arXiv; no paper URL, arXiv
identifier, or DOI has been supplied or invented.

## Reader navigation

- [README.md](../README.md) links directly to estimators, simulations, application
  code, saved results, and the included manuscript PDFs.
- [REPRODUCING.md](../REPRODUCING.md) gives locked installation, a small simulation,
  a synthetic application example, full-run routes, and manuscript build commands.
- [REVIEW_GUIDE.md](../REVIEW_GUIDE.md) maps final paper components to source,
  results, and tests. The main efficiency experiment appears first.
- Simulation guides, codebook, results index, and inventory titles use the final
  paper/supplement roles instead of obsolete section numbers. Source filenames
  and historical family IDs remain stable.
- Application guides link the actual driver, estimation, and rendering modules;
  public synthetic execution and authorized trial reanalysis are distinguished.
- [CITATION.cff](../CITATION.cff) provides validated citation metadata.
- [GitHub validation](../.github/workflows/validate.yml) is configured for Linux
  and Windows, with full Git history for pinned historical-replay tests.

## Preservation

The finished-paper baseline is commit `52bdd6b` and tag
`paper-baseline-2026-11-16`. Hash checks against the pre-cleanup working files
confirm 316 protected scientific source, manuscript, and evidence files are
unchanged. Saved-result payloads, provenance, dependency locks, and scientific
implementations were preserved. Only descriptive titles changed in the current
simulation inventory.

The empty tracked R history was removed and R session/editor artifacts are now
ignored. Historical scientific modules and optional talks/background materials
remain indexed separately. November 3 handoff/status/task lists were archived
byte-for-byte under [history/](history/README.md).

## Validation scope

The locked Windows suite passed **768 tests**, with **one symlink-creation test
skipped** because this environment lacks that capability. All **154 retained
artifacts across eight runs** and **five simulation families** verified. Both
documented public quickstarts completed, and the main efficiency dry run reported
six cells / 6,000 planned datasets without executing that experiment.

Citation metadata passed CFF 1.2.0 schema validation. Workflow YAML parsed with
its expected triggers and full-history checkout. Documentation links and
preservation hashes were checked. A separate full local clone with the proposed
cleanup files was used for clean-checkout validation and manuscript compilation.
The direct LaTeX/BibTeX build produced **34 main / 40 supplement pages** with stable
auxiliary files and no unresolved references or citations after alternating passes.
The original PDFs were not replaced. Local `latexmk` lacks Perl; the reproduction
guide includes the verified direct-build fallback.

The [validation receipt](repository_cleanup_20261116.json) records the final checks.
The full suite also passed in the isolated checkout: 768 passed, one skipped.
No full scientific reruns or
private-data analyses were performed. The recorded validation is local; consult
GitHub Actions for the separate status of the pushed workflow.

## Publication state

At the author's request, `main` now contains the completed cleanup and is the
authoritative submission-ready branch. It was advanced by fast-forward on
November 16, preserving the complete history and `paper-baseline-2026-11-16`
tag. The temporary cleanup branch is no longer needed. The repository remains
private. See [HANDOFF.md](HANDOFF.md#git-context) for the commands to continue on
`main` from another computer. The validation receipt describes the cleanup
before these subsequent GitHub synchronization steps.
See [NEXT_STEPS.md](NEXT_STEPS.md) and [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)
for publication/access steps. The [previous status](history/CURRENT_STATUS_through_20261103.md)
retains earlier review results and manuscript qualifications.
