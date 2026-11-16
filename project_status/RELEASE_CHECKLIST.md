# Repository release preparation

Updated November 16, 2026. The author plans JRSSB submission before arXiv.
Leave the manuscript URL, arXiv identifier, and DOI unset until real identifiers
are supplied. The checked-in manuscript and supplement are the current reader links.

## Prepared materials

- Reader landing page: [README.md](../README.md).
- Public examples and reproduction instructions: [REPRODUCING.md](../REPRODUCING.md).
- Paper-to-code map: [REVIEW_GUIDE.md](../REVIEW_GUIDE.md).
- Citation metadata: [CITATION.cff](../CITATION.cff), with no invented publication identifier.
- Public validation workflow: [validate.yml](../.github/workflows/validate.yml).
- Finished-paper baseline: tag `paper-baseline-2026-11-16` at `52bdd6b`.

## GitHub publication

The author requested that `main` hold the submission-ready repository and be the
single working branch. On November 16, `main` was fast-forwarded to include the
completed cleanup. The baseline tag and full history preserve the earlier state;
the temporary cleanup branch is no longer needed.
[HANDOFF.md](HANDOFF.md#git-context) contains continuation commands for `main`.

GitHub reported this repository as **private** on November 16. A reader without
access cannot use the repository link. Repository visibility and access for
reviewers are publication decisions; the navigation cleanup does not change them.
Changing visibility would expose the tracked history as well as the current tree.
Keep the existing private-data and disclosure-review boundary when deciding what
to publish. No private records were read for this cleanup.

Suggested repository description:

> Estimators, simulations, and LowSalt4Life 2 analysis code for Future-Path
> Incremental Excursion Effects in Sequentially Randomized Trials.

Suggested topics: `causal-inference`, `micro-randomized-trials`, `biostatistics`,
`reproducible-research`, `python`.

After publication/access is arranged, verify that the README, PDFs, linked code,
and aggregate result files are accessible to the intended reader. Run the GitHub
validation workflow on the published commit before creating a versioned release.
Use the final code commit for the release; the baseline tag precedes this cleanup.
Include the main and supplement PDFs as release assets if desired, without
duplicating or recomputing the retained results.

When the manuscript identifier or an archived-code DOI is available, update the
README and citation metadata together. The journal-specific submission questions
remain in [JRSSB_SUBMISSION_NOTES.md](JRSSB_SUBMISSION_NOTES.md); their policy checks
are dated records and have not been refreshed by this documentation cleanup.
