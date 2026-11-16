# Next steps

Updated November 3, 2026. These are current review and submission tasks. The
previous accumulating list is preserved in
[history/NEXT_STEPS_through_20261102.md](history/NEXT_STEPS_through_20261102.md).

## Complete the codebase review

The organization pass is complete: the locked suite has 741 passing tests, all
154 retained artifacts and five simulation families verify, and the local
documentation/active LaTeX paths and diff checks pass. The initial checkout
failures are fixed. Continue with the author's scientific and numerical review:

1. Use the [review guide](../REVIEW_GUIDE.md) to follow each current paper result
   through its adapter, shared numerical code, saved output and tests. Current,
   supporting, historical and future-project material are explicitly indexed.
2. Review the scientific seams: utility definition and weights, predecision
   predictors, participant folds, strictly future F responses, raw control
   signs, within-participant aggregation, ratio influence values and covariance
   scales. Keep study-specific targets and protocols explicit.
3. Compare manuscript numbers with their saved sources, including manually
   entered numerical claims/tables in `efficiency_benchmarks.tex`. Artifact
   hashes alone do not verify numbers copied into manuscript prose.
4. Review the local, uncommitted organization/documentation diff before commit.
   Keep result bundles and provenance as reviewed evidence; use fresh ignored
   `scratch/` directories for new public experiments. Existing test and integrity
   checks do not replace scientific reruns or analyst-side private replication.

## Finish the author review

Read the current main paper and supplement together. Preserve the exploratory
qualification on personalized-arm findings, the historical SBP-adjustment and
pooled-learning limitations, the complete-utility versus legacy tail distinction,
and the first-order scope of policy lower bounds. A smaller standard error does
not establish correct coverage or a general estimator ranking.

If further application verification is needed, the analyst runs the current
`compare_pooled` command locally with private data outside this repository and
AI workspace, following [RUN_ANALYSES.md](../application_lowsalt4life/RUN_ANALYSES.md).
Only disclosure-reviewed aggregates return. Historical replay is a separate
pinned-code workflow, not verification of every current estimator extension.

## Complete JRSSB submission requirements

Follow the policy sources and recorded checks in
[JRSSB_SUBMISSION_NOTES.md](JRSSB_SUBMISSION_NOTES.md):

- Confirm reviewer code access and that linked repository paths are published
  before submission. Archive the final public code release, obtain a real DOI,
  and add it to the manuscript and bibliography before acceptance.
- Confirm the trial's permitted data-access route and the justification for
  restrictions with the study team. Address the journal's requirement for a
  simulated dataset supporting all reported analyses; the two-participant
  interface fixture does not fulfill that requirement.
- Complete author accuracy review of manuscript, code, analyses and conclusions.
  Check that the AI disclosure covers all tools and uses, and review the draft
  cover letter and competing-interests statement before submission.

The code DOI, data permissions, simulated-data requirement and manuscript
submission remain open; no release or submission is recorded here.
