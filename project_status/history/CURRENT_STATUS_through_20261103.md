# Current status

Updated November 3, 2026. The author is reviewing code correctness,
documentation and its connection to the current paper. The repository
organization and documentation pass is complete; follow [HANDOFF.md](HANDOFF.md)
and the [review guide](../REVIEW_GUIDE.md) for the remaining author review.

## Manuscript and presentation

The current manuscript is [main.tex](../main.tex), with proofs and additional
results in [supplement.tex](../supplement.tex) and numerical efficiency
benchmarks in [efficiency_benchmarks.tex](../efficiency_benchmarks.tex).
[main.bib](../main.bib) is shared. The intended submission is JRSSB; the existing
article layout remains. [cover_letter.tex](../cover_letter.tex) is a draft.

The November 2 build was reported at 35 main, 33 supplement and one cover-letter
page, with resolved references. That is a previous build result; no PDF rebuild
has been performed in this organization pass. The latest talk edits through
`609c85e` were fetched and already matched the checkout before this pass.
Use [talks/README.md](../talks/README.md) for current presentation details.

## Code and saved evidence

- Shared numerical code: [incremental_effects/](../incremental_effects/README.md).
- Current simulation targets, estimator keys and protocols:
  [simulation guide](../simulation_study/README.md),
  [codebook](../simulation_study/CODEBOOK.md), and
  [inventory](../simulation_study/manifest.json).
- Current LowSalt4Life entry point: `compare_pooled`, with same-fit Figure 2 and
  an aggregate-reference gate; see [run guide](../application_lowsalt4life/RUN_ANALYSES.md).
  Activation-policy and recursive sensitivity analyses remain distinct adapters.
- Reviewed results: [results/README.md](../results/README.md), covering five
  simulation/design families and pooled, activation-policy and recursive
  application evidence. The retained inventory declares 154 artifacts.
- Background and future-project material: [background/](../background/).
  Earlier status chronologies are in [history/](history/README.md).

The initial checkout failures are resolved: seven exact provenance logs were
restored with a narrow ignore exception, and two test guards were corrected to
handle removed legacy directories. Scientific code, current manuscript
sources/PDFs and saved numerical results are unchanged. Background files were
relocated and seven superseded pooled-theory drafts removed from the checkout;
their original paths and immutable recovery commit are documented in
[background/README.md](../background/README.md).

Final November 3 validation: **741 tests passed, zero failed/skipped**, in
21.05 seconds; **154 retained artifacts across eight saved runs** and **five
current simulation families** verify. All **225 local Markdown destinations**
in 17 current/changed guides resolve, including anchors; **20 active LaTeX
input/figure/data references** across 21 sources exist. `git diff --check` passes.
The author requested that this validated organization pass be committed and
pushed. Check Git history and `origin/main` for its publication state.

These checks establish test behavior, retained-artifact integrity and navigation,
not full study reproduction or verification of every scientific claim and
manuscript number. The November 2 [code-review record](CODE_REVIEW_20261102.md)
and [result-cleanup record](RESULTS_CLEANUP_20261102.md) retain their earlier
scopes and source identities.

## Qualifications to retain

Application inference aggregates within independent participants, including
zero-start cohort members in the declared ratio population. Its recorded-count
utility requires complete-utility augmentation; historical tail results carry
separate assumptions. The fixed-start marginal efficiency benchmark does not
establish full efficiency for pooled random-count ratios or conditional
moderator targets. Personalized-arm findings remain exploratory because of
pooled learning and the historical SBP-adjustment qualifications. Policy bounds
refer to first-order change, not guaranteed finite-policy benefit.

Private data and participant-derived outputs stay outside this repository and
AI workspace. No new scientific runs or private-data analyses were performed in
this pass. Submission items remain in
[NEXT_STEPS.md](NEXT_STEPS.md) and [JRSSB_SUBMISSION_NOTES.md](JRSSB_SUBMISSION_NOTES.md).

The full prior status is preserved unchanged in
[history/CURRENT_STATUS_through_20261102.md](history/CURRENT_STATUS_through_20261102.md).
