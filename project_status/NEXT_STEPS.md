# Next steps

Updated November 18, 2026. The author has completed the paper. Repository
navigation and public execution instructions are prepared; the remaining steps
concern publication and access.

The deeper fitting/simulation review is complete. The
[section checklist](SECTION_CODE_REVIEW_20261118.md) records code checkmarks,
independent numerical checks and selected current-code replicate reproduction.
Motivation-runner edge cases are fixed; 785 tests pass and retained results still
verify. Runner/test/documentation changes are local and uncommitted. No unresolved
scientific fitting/inference defect was found within the reviewed scope.

Before the next manuscript build, address the stale cross-reference at
supplement.tex:1231: the binary study is no longer summarized in main Section 7.
The checklist gives the minimal proposed correction. Manuscript/PDF files were
preserved during this code review.

1. Review the reader entry points: [README.md](../README.md),
   [REPRODUCING.md](../REPRODUCING.md), and the
   [paper-to-code map](../REVIEW_GUIDE.md#paper-to-code-map).
2. Continue on `main`, which includes the completed cleanup. Use
   [HANDOFF.md](HANDOFF.md#git-context) to synchronize another computer and check
   the GitHub validation workflow for the current commit. The baseline tag and
   Git history preserve the pre-cleanup finished paper; no separate working
   branch is required.
3. Arrange repository access for the intended reviewers/readers. GitHub currently
   reports the repository as private; public visibility has not been changed.
   Use [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) for prepared metadata and
   release materials.
4. Submit to JRSSB before arXiv, as requested by the author. Leave the manuscript
   URL and arXiv identifier unset until supplied, then update README and citation
   metadata together. Add an archived-code DOI only after one actually exists.

The [journal submission notes](JRSSB_SUBMISSION_NOTES.md) retain the earlier
policy and restricted-data questions for the author; those external policies were
not rechecked in this cleanup. No manuscript submission, public release, or
visibility change has been performed.

The [previous task list](history/NEXT_STEPS_through_20261103.md) records the earlier
review phase and is not an instruction to reopen the completed paper.
