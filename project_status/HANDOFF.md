# Handoff

## Local and GitHub versions integrated: 2026-11-02

The synchronization commit combines the full reviewed local manuscript, code,
result cleanup and cover letter with all five newer GitHub talk commits through
`2249f4a`. The merge was conflict-free; the talk retains its new DGP presentation
and the local `results/` paths. Earlier local/uncommitted status entries are
superseded by this integration. Historical sources remain available in Git.

Preserved the author's shortened signed-direction caption and recorded its
editorial revision/current checksum while retaining the original provenance.
All 154 saved artifacts and five simulation inventory entries verify. All 741
tests are verified: 728 passed in the full run, and the 13 CLI tests requiring
external temporary paths passed on targeted rerun with that setup. No private
data or scientific reruns. Main/supplement/cover-letter PDFs build at 35/33/1
pages, with unchanged reviewed text, resolved references and no overfull boxes;
the new Supplement S1.2 link is verified. Talk source lint passes; its optional
Pandoc structural-render check was unavailable locally.

## Preliminary personalized-arm findings clarified: 2026-11-02

At the user's request, added a main-application paragraph describing the earlier
logged-policy amplification signal toward lower SBP alongside lower app opening.
It links to new Supplement S1.2, which records the direct-score/phase-averaging
specification, pooled-learning dependence and historical SBP-adjustment limits,
and links the frozen aggregate table at `7a67f507`. It distinguishes these
findings from the first-activation uncertainty-aware rule. No reanalysis or
private-data access. Rebuilt PDFs: main 35 pages, supplement 33; the cross-PDF
link and archived-table target are verified, and affected pages visually checked.
No undefined references or overfull boxes; the existing supplement rerun-label
warning remains. Changes are local, uncommitted and unpushed.

## Cover letter drafted from supplied template: 2026-11-02

Added `cover_letter.tex` and `cover_letter.pdf` for JRSSB using the user's
`Downloads/main (1).tex`: retained the three body paragraphs and font/layout,
with side-by-side Dempsey/Kennedy author blocks to fit one page. Included the
GPT-6 Astra disclosure and the user's confirmed no-competing-interests statement.
Current editors and Kennedy's contact details were checked against official
sources recorded in `JRSSB_SUBMISSION_NOTES.md`. Compiled without warnings or
overfull boxes and visually checked. Draft only; no submission or push performed.

## JRSSB disclosure and appendix links: 2026-11-02

Updated the main reproducibility statement and appendix links to the current
`results/` index, manifest, application/simulation bundles, and reproduction
guides. Added GPT-6 Astra (OpenAI) acknowledgment immediately after Dorsch's,
covering editing, repository organization, code review/refinement and technical
review with author oversight/responsibility. AI disclosure remains visible with
the optional blind flag. Added Data Availability before Acknowledgments.

Checked current official JRSSB/OUP policies; cover-letter wording and outstanding
code DOI/private-data requirements are in `JRSSB_SUBMISSION_NOTES.md`. Do not
represent the tiny synthetic fixture as satisfying the journal's full-analysis
simulated-data requirement. No private data or new empirical analyses used.

PDFs rebuilt at 35/32 pages, changed pages visually checked, all 11 distinct
GitHub file/directory targets verified locally, and 154 saved artifacts verified.
No undefined references or overfull boxes; existing supplement label-rerun
warning persists. See `paper_build_20261102_disclosure.json` for current hashes.
Changes remain local and must be committed/pushed before new GitHub paths work.

## Current results consolidated: 2026-11-02

All saved current-paper results now live in `results/`; start with its README.
Retained four simulation runs plus exact efficiency design, the pooled and
activation application bundles, and the recursive diagnostics cited inline.
All 154 retained files were copied byte-for-byte, including the complete pooled
verification reference. Source snapshots, settings, receipts and selected
comparisons remain. Old runs and duplicate figures were removed: 553 former
tracked files became 154 retained artifacts, reducing payload by 283.4 MB.

The active manuscript, supplement, talk generator, application reference gate
and simulation inventory use the new locations. Historical replay retrieves
its original files from pinned Git history. New runs belong in ignored scratch.
`python results/verify.py` passes; all five simulation inventory entries pass;
741 tests pass. PDFs rebuilt at 34/32 pages with no missing/undefined references
or overfull boxes; representative result pages were checked. No reanalysis or
private-data access. Changes remain local/uncommitted. See
`RESULTS_CLEANUP_20261102.md` and `paper_build_20261102.json`.

## Codebase fitting/inference review: 2026-11-02

The review and fixes are complete. Application OLS/ridge, augmented/F arithmetic,
participant SE/covariance and Wald intervals now use `incremental_effects`, as do
the fitted simulations. Distinct pooled, stop-aware recursive, ratio and policy
protocols remain explicit adapters. Future source manifests include shared-core
and adapter dependencies; Windows path checks are repaired. Architecture/API
documentation is in the shared README and application code map.

Validation: 708 tests pass in the locked environment; all 13 simulation manifest
families validate. Synthetic before/after comparison checks 1,490 numeric fields:
1,454 exact and 36 within roundoff (maximum about 1.78e-15). See
`CODE_REVIEW_20261102.md` and `code_review_20261102_application_parity.json`.
No private data, full study reruns or saved-output changes. The pre-existing
manuscript/PDF edits below are preserved. All changes remain local/uncommitted.

## Supplement minimized around main-paper claims: 2026-11-01

The supplement is 32 pages (previously 55 in this editing pass; 60 at the
start of the session), with the main paper still 34 pages. All 12 active
main-paper formal results retain their proofs or supporting results.
Removed unused same-sample fitting, scalar-calibration theory and its toy
example, finite-value curvature correction, and duplicate efficiency and
ratio/overlap statements. Identification, moderation, distal, efficiency,
TD, and policy proofs are consolidated around the claims actually used.

Covariance/reporting scales are S3, moderation S4, estimation proofs S5,
assignment efficiency S6 (page 12), intrinsic gap S7 (page 15), and policy
updates S8. The cross-fitted control result is S6.2 (page 14). Efficiency
prose is inline in `supplement.tex`; the obsolete `efficiency_appendix.tex`
is removed. Its author edits were preserved. Numerical benchmark input
`efficiency_benchmarks.tex`, all table/input blocks, application text and
simulation sections are unchanged. Removed original theory is recoverable
from `7a67f50` and earlier history.

Both PDFs were rebuilt and revised pages visually checked. Active-source
checks find no duplicate/missing references; logs have no overfull boxes.
The existing rerun-label warning remains with stable auxiliary labels.
Changes are local and uncommitted.

## Cross-computer manuscript review handoff: 2026-11-01

The current review package contains `main.tex`/`main.pdf` (34 pages) and
`supplement.tex`/`supplement.pdf` (60 pages), with all October 30 manuscript
edits and the Dorsch/study-team acknowledgment. The November 1 synchronization
preserves the newer GitHub talk commits through `4e4a9cc` and includes all seven
pending manuscript/PDF/status files. On the review computer, pull GitHub `main`
and open `supplement.pdf`; no local LaTeX rebuild is needed for review.

## LowSalt4Life 2 acknowledgment and authorship: 2026-10-30

Added an acknowledgment thanking Michael P. Dorsch and the LowSalt4Life 2
study team for allowing use of the trial as a case study, citing the existing
`dorsch2026lowsalt4life2` entry. That entry was verified against the published
PDF. The introduction now also cites the trial paper. Removed the collaborators
placeholder from main/supplement author lists and the blinded author template.
The acknowledgment is omitted when the main paper's blind flag is enabled.
Both PDFs rebuilt (34/60 pages), with resolved citations/references and no
overfull boxes; title pages and acknowledgment were visually checked.

## Supplement S8 to S12 pruning: 2026-10-30

Removed the former S8 utility/direction catalog and S9 product-weight diagnostic,
their main-paper references, and the obsolete supplement description. Both
sections are recoverable verbatim from `4742b73:supplement.tex`; analysis code
and saved outputs are unchanged. The former S10--S12 are now S8--S10 and about
27% shorter, chiefly by reusing full-utility augmentation and shortening repeated
backward-fitting and unbiasedness arguments. All retained labels, tables,
assumptions, and substantive asymptotic proofs remain. The earlier S1.1 pass is
preserved. Both PDFs rebuilt: main 34 pages, supplement 60 (previously 67).
References/citations resolve, with no overfull boxes; changed pages were checked.
The existing supplement rerun-label warning remains. Changes are local and ready
for the author's editing pass.

## Section S1.1 readability pass: 2026-10-30

Rewrote the activation-policy subsection in `supplement.tex` for a general
audience. Prose is about a quarter shorter; the policy question and results
precede technical details. Removed repeated formulas and diagnostics, clarified
captions, and kept tables from interrupting paragraphs. All four table inputs,
estimates, and scientific qualifications are preserved. The 67-page supplement
was rebuilt and changed pages visually checked; references resolve and there
are no overfull boxes. The existing rerun-label warning remains. Main-paper
text is unchanged. The user's own editing pass is next; changes remain local.

## Immediate benefit and later harm illustration: 2026-10-29

Slide 8 (the example called slide 9 before the last deletion) now contrasts
positive immediate engagement with lower later engagement: hypothetical
opening probabilities are 40% versus 20% now and 10% versus 40% later.
The main slide labels both time-specific effects; backup 44 derives the
raw slope of total openings, -0.025, from +0.050 early and -0.075 later.
The mechanism is hypothetical lower receptivity, not an LS4L result.
New editable SVG, generator and exact-enumeration provenance replace the
active zero-immediate/delayed-benefit example; old assets remain historical.
Counts and timing stay 36 main slides, eight backups, and 33:10.

## Batch-update slide removed: 2026-10-29

The standalone batching slide (formerly 7) is removed. Months-2/4 model
updates and context-specific decisions between updates are retained as an
oral cue in the learning-algorithm notes on slide 4. The evaluation question
now starts on slide 7. Counts are 36 main slides plus eight backups; full
pacing is 33:10, and the same later detail cuts give a 30:00 option.

## Opening focused on pJITAIs after practice: 2026-10-29

Slides 2–6 now show the context/ID learning-and-decision loop, combined
LS4L clinical/intervention goals and original trial diagram, hierarchical
logistic learning, posterior-based Thompson action selection, and the
distinct choices of participant pooling and interaction regularization.
The general JITAI/MRT background, Gaussian teaching example, and calibration
aside are removed from the active deck. The obsolete Gaussian backup is
replaced by the hierarchical logistic posterior. The batching slide and
subsequent scientific content are retained and renumbered.

The deck has 37 main slides plus eight backups, paced at 33:55; an exact
30-minute option preserves the new opening. Original PDF and render hashes
are saved in opening-assets.json. Deployed prior families/scales and a
symmetric lower assignment bound are not asserted. No clinical estimates,
model fits, simulations, or manuscript files changed.

## Latest GitHub manuscript retained: 2026-10-27

Integrated the concurrent `159fda9` supplement-shortening revision before
publishing the simulation work. Current PDFs are 34 pages (main) and 67 pages
(supplement), both rebuilt from merged sources. All 15 generated inputs use
the verified rerun; the 3 retained inline tables contain 77 checked numerical
cells. The five tables removed by the manuscript revision stay removed; their
underlying simulation results remain available in the frozen full rerun bundle.
No references or citations are unresolved. The build record reflects this
latest source, superseding earlier 39/82-page and 429-current-cell notes.

## GitHub integration and paper rebuild: 2026-10-27

The simulation refactor, all 13 rerun families, and updated paper inputs are
integrated with GitHub main through `7af9549`. The newer coauthor manuscript,
bibliography, and talk changes are preserved. Rebuilt `main.pdf` has 34 pages;
`supplement.pdf` has 82 pages. All 15 fresh simulation inputs were consumed and
all 429 inline table values match the rerun. References and citations resolve.
`paper_build_20261027.json` records the merged build and source hashes.
The frozen result bundle is unchanged; logs and the lossless compressed
checkpoint are included for transfer. Root README explains checkpoint recovery.
This handoff supersedes earlier local-only and 39-page build notes.

## Paper rebuilt from verified rerun: 2026-10-27

`main.pdf` (39 pages) and `supplement.pdf` (82 pages) now use the verified
`refactor_20261027` simulation results. All 15 generated inputs were repointed;
the compiler dependency records confirm they were consumed. The eight inline
tables retain their values after a fresh 429-cell comparison. Saved-results
paths in the supplement and efficiency section also identify the new bundle.
Both PDFs compile with resolved references and citations. Build provenance and
checks are recorded in `project_status/paper_build_20261027.json`.
The frozen rerun bundle and private application outputs remain unchanged.
This update supersedes earlier statements that manuscript inputs were untouched.

## Verified full simulation rerun: 2026-10-27

Use `simulation_study/manifest.json` and the concise result summary at
`simulation_study/output/refactor_20261027/README.md`. All 13 families are complete
and verified; current pointers identify fresh outputs and baseline pointers
preserve the original evidence. The bundle includes commands, source snapshots,
hashes, raw replicates, figures and paper-table comparisons.

The shared estimation/inference code is identical across snapshots. A prior
product-study fold-order drift was restored and regression-tested; its first
attempt is preserved, and remaining numerical-runtime residuals are explained.
The historical null-oracle recommendation defect is corrected. Current paper
table numbers reproduce. Changes remain local; no manuscript or private-data
analysis was performed. Final validation: 675 tests passed; results are in `receipts/tests_final.json`.

## Shared simulation estimation and inference: 2026-10-27

The user requested a concise repo and shared, data-independent simulation
estimation/inference. `incremental_effects/` now owns backward fitting, score
algebra, C/F controls, calibration and participant inference; study adapters
retain targets, features and DGP/oracle logic. Start with the short simulation
README and `python -m simulation_study.manifest` (`--details` / `--check`). The
previous long README is preserved in `DESIGNS_AND_RESULTS.md`.

All four codebook findings are fixed in code. Historical outputs/manifests are
unchanged; Section 7.3 reporting preserves the original record and creates a
separate derivation manifest. Its historical truth hash discrepancy and old
null-oracle summary rows are not silently rewritten. No studies were rerun.
Full suite: 660 passed. An additional 19 provenance/manifest tests passed after
the final CLI update; 44 fixed-array comparisons with pre-refactor code matched
exactly. Changes are local/uncommitted. Local HEAD remains `ab4a1b8`; manuscript
context was read at remote `a7bbef6`, whose simulation sources matched locally
before this refactor. No manuscript or private-data changes were made.

## Section 13 shortened for author review: 2026-10-27

The supplement now keeps the efficiency decomposition, concise working-fit
discussion, C/F implementation, and the matched three-regime benchmarks.
S13.1 is unchanged. The cancellation example follows implementation; the
standalone persistent-state and noisy-observation developments and historical
benchmark tables were removed. The current continuous-state benchmarks still
illustrate potential gains; the MRT case study remains the application check.
Both primary benchmark tables and all their numerical results are unchanged.
Main-text references and discussion were aligned with the revised supplement,
preserving the newer author revisions from GitHub.

Both PDFs were rebuilt and the changed pages visually checked. The supplement
is 67 pages (previously 82); S13 starts on page 29, the retained benchmarks are
S13.6 on page 39, and S14 starts on page 42. There are no undefined references,
citations, or overfull boxes. The supplement's existing rerun-label warning
persists with stable auxiliary files. No simulations or analysis code changed.
The revision is ready for the author's next pass.

The GitHub integration preserves all nine incoming commits, including the
author's shorter main-paper text, bibliography and authorship updates, and
talk revisions. Both PDFs were regenerated from the resolved sources; the
main paper is 34 pages and the supplement remains 67 pages.

## Downstream motivation and results streamlined: 2026-10-27

The opening now explicitly evaluates both engagement and downstream health.
The delayed-benefit illustration is slide 15, before the paper scope on 16.
The separate continuation-precision table and paper synthesis were dropped.
The C/F case-study finding is one upfront bullet on cohort slide 30.
The simulation story now uses the mechanism comparison (28) and coverage
check (29). There are 43 main slides and eight backups, with 38:20 and
30:00 rehearsal plans. All saved estimates and figures remain unchanged.

## Normalization moved before results: 2026-10-27

The single normalization slide is now 20, immediately after the raw score
identity. It uses the binary randomized-design metric and explicitly says
clinical results retain raw derivatives while later AI plots use KL scaling.
SBP divided by 10 is outcome-unit scaling, not direction normalization.
The clinical captions now say raw; no values or intervals changed. Replay
slide 42 supplies the paired general-response metric, and gradients remain
44–45. Counts remain 46 main slides plus eight backups, with a 40:00 plan.

## KL normalization explained in the talk: 2026-10-27

New slide 43 explains the local policy-movement scale before the NeurIPS
gradients (44–45); the conclusion is 46 and backups are 47–54. The scale
is half the mean conversation sum of squared paired feature differences.
The normalized slope is theta_v/sqrt(J_v), with local KL approximately
epsilon^2 J_v/2. It is not a z-score or finite-policy benefit. The deck has
46 main slides and eight backups, with 40:00 and 30:00 rehearsal options.
No estimates, figures, manuscript files or statistical analyses changed.

## Continual-learning conclusion drafted: 2026-10-27

New slide 45 closes with “Continual learning requires continual evaluation.”
Controlled experimentation and learning from systems in use feed a shared
policy-change/evaluation cycle. The prior redundant result summary remains
removed. The talk has 45 main slides and eight backups, with a 40:00 plan.
This is a draft for the user to review; no empirical results, manuscript
files or analysis code changed.

## Redundant closing result removed: 2026-10-27

The main talk now ends on slide 44, the reviewer-usefulness gradients. The
selected uncertainty-language table was redundant with slides 43–44 and has
been removed. The coaching takeaway and questions transition are in slide
44 notes, with the exploratory/transfer qualifications retained. There are
44 main slides and eight backups (45–52); the 40:00 plan is unchanged by
allowing 15 seconds for the verbal close. No estimates, figures, manuscript
files or analysis code changed. Older entries describe earlier deck versions.

## AI-coaching setup before the NeurIPS example: 2026-10-27

The extension now begins with a navy future-direction divider (37), the
Nature/Bloom sources (38), and a generic coaching conversation (39). The
matching prompt/AI/prompt/AI/outcome boxes show stochastic replies and
introduce a later Y; full-response probabilities are unknown to the analyst.
Whole-response tilt (40) and replay (41) stay generic in both slides and
notes. NeurIPS is first introduced on new slide 42, immediately after replay,
using the matching review-assistance diagram. Results follow on 43–45.

The official protocol source is
https://neurips.cc/Conferences/2026/ai-reviewing-experiment.
Protocol design, stochastic reply sampling, and the local exploratory
replay/gradient analysis are kept distinct. The uploaded bundle remains
the source of cohort, measurements, replay information and results. Both
dialogues are invented teaching examples, not participant transcripts.
SVGs, the generator and hashes are versioned beside the talk. The deck has
45 main slides plus eight backups, with a 40:00 plan. The title remains
duration-free. No manuscript, scientific results or analysis code changed.

## Mean-model augmentation and Bellman plug-in: 2026-10-27

Slide 21 now defines the complete-utility outcome mean and displays the
augmented residual-plus-modeled-action-contrast score, replacing generic
fitted b controls. Bellman remains slide 22. New slide 23 constructs matched
means as predictable past utility plus the fitted Bellman continuation and
shows the resulting tail score. The past cancels in both the residual and
the action contrast. C/F intuition and participant cross-fitting follow on
slides 24 and 25. All later slide numbers move forward by one.

The exact full/tail equality requires matched fits and a predictable prefix;
tail weights retain the original excursion start. Known design probabilities
protect against working-mean misspecification; generic double robustness
to incorrect assignment probabilities is not claimed. The application with
a random future-average denominator retains complete-utility regression.
The deck is 42 main slides plus eight backups, still planned for 40:00.
No manuscript, analysis code, saved estimates, or experiment was changed.

## Opening distinguishes intervention from study design: 2026-10-27

The title slide now says RESEARCH TALK without a duration. Slide 2 first
introduces personalized JITAIs for daily chronic-illness self-management:
clinical goal, support strategy, and study-planning ingredients. Slide 3
then introduces the MRT as an experiment to learn uncertain delivery times
and contexts for the selected support component. Slide 4 scopes the added
person-specific learning to LS4L. A JITAI can use fixed deterministic rules;
randomization and online learning are separate design choices.

Primary framing sources are Nahum-Shani et al. (2018), DOI
10.1007/s12160-016-9830-8, and Klasnja et al. (2015), DOI
10.1037/hea0000305. They are cited on the opening slides and in backup 48.
Counts and timings remain 41 main slides, eight backups, and 40:00.
No scientific estimates, analysis code, or manuscript files changed.

## NeurIPS directional gradients: 2026-10-27

Two new main slides (39–40) show all eight frozen response directions in
forest plots, separately for area-chair review quality and recorded reviewer
usefulness. They use identical axes and the existing Q, K=1 normalized
gradients with the original simultaneous 48-estimate bands. Every band
includes zero. The uncertainty-language closing example is now slide 41;
backups run from 42 to 49. Bloom was confirmed by the user.

The deck has 41 main slides plus eight backups. The first 35 slide timings
are unchanged; the six-slide LLM ending is paced at four minutes, keeping
the full plan at 40:00. The aggregate-only figure script and exact plotted
values/hashes are versioned beside the talk. No new estimates, intervals,
simulations, participant-data analyses, or manuscript edits were made.

## LLM closing section: 2026-10-27

The talk now adds four closing slides (36–39) on AI coaching, whole-response
tilts, same-history replay, and an exploratory NeurIPS review-assistance
result. The full presentation has 39 main slides and eight backups, paced
at 40:00. Earlier slide content is retained, with tighter delivery timings;
the LS4L preliminary-results slide now leads into the extension.

The Nature paper including Maxwell A. Xu and Bloom including Emma Brunskill
are shown using authentic source-page screenshots with citations. The
NeurIPS result uses the uploaded bundle's latest Q-method aggregate table,
with simultaneous 48-coordinate intervals (all include zero). The data
are paper-review conversations, not a coaching trial. Assumptions, source
hashes, and selected unchanged aggregates are in `talks/figures/research/llm/`.
No supplied analysis code, new experiments, or manuscript edits were made.

The next requested stage is a broader talk polish pass. Preserve the
preliminary-evidence qualifications and distinguish coaching motivation
from the empirical review-assistance example.

## Talk and GitHub handoff: 2026-10-26

The downstream-impact presentation now lives in `talks/` (formerly `talk/`).
It has 35 main slides, eight backups, and a planned runtime of 39:30. The
editable source, figures, build scripts, offline HTML, main/combined PDFs,
and speaker notes are versioned; screenshots and browser caches stay local.
See `talks/README.md` for presentation and rebuild instructions.

Before this transfer, local history was fast-forwarded to GitHub main
`5bf7b18`, preserving the newer manuscript and supplement edits, including
the inlined Section 5 and activation-policy analysis. No manuscript text,
scientific estimates, or analysis code was edited in the talk-transfer step.
The closing talk slide labels earlier exploratory pJITAI results preliminary
and descriptive, with the pooled-learning inference limitation visible.
No new simulations or private-data analyses were run. Older entries below
are historical; the October 23 manuscript commits supersede their draft state.

## Application F and GitHub laptop handoff: 2026-10-21

Latest request: implement full-utility, past-score, and post-start F comparison;
fixture validation only; no private data/new simulations/paper edits; push all
accumulated authorized work. The F implementation is complete. This supersedes
the implementation-pending statements below.

Entry point remains `python -m application_lowsalt4life.compare_efficiency`.
New primary key `past_score_post_f` and supporting
`past_score_post_f_restricted` reuse identical Q fits. Inner-held-out Q contrasts
generate F training responses; validation controls use predictable history.
New aggregate outputs: `efficiency_paper_candidates.csv` (three primary methods
by phase) and `efficiency_future_score.csv` (training diagnostics). Manifest
schema2 is written last and includes output hashes. No participant outputs or
models are exported. The input/output paths for private runs must remain
outside the repository. Reviewed aggregates later go to the ignored
`application_lowsalt4life/output/efficiency_reviewed/<run-id>/` directory.

58 comparison/policy tests passed, entirely deterministic arrays and copies
of the existing artificial fixture. Two-person CLI smoke execution succeeded
with explicit zero-F/calibration fallbacks and no inference. Do not interpret
fixture estimates scientifically. Windows/macOS commands and reviewed-copy
instructions are in the application README and handoff-folder README.

Large public simulation checkpoints have verified lossless gzip copies for
GitHub portability; raw checkpoints and transient staging/claims are ignored.
All statistical result CSVs remain directly readable; no simulations were run.
Paper sources/PDFs from the previous integration remain unchanged in this step.

## Manuscript integration handoff: 2026-10-21

The user authorized incorporating the existing results, with no simulations.
Main Section 7.2 now gives the three-regime narrative and explicit coverage
caveat; the abstract, Section 5, and discussion agree. The efficiency benchmark
appendix gives the shared design/fits, oracle gap, six paired comparisons,
coverage, and secondary pre-start F / F-only restriction / clipped calibration
results, followed by older supporting experiments. Numerical sources are the
unchanged `efficiency_ladder_core_20261021_recovered` outputs. This entry
supersedes the older integration-pending and preparation-only instructions.

Application results remain unchanged and private data were not accessed.
The future-count tail issue stays explicit; adding C or F does not resolve it.
For the next case-study discussion, recommend full-utility augmentation as the
base, unit C, then post-start F with the same Q fits/folds and F-only sensitivity.
Application F is not implemented. Pre-start correction for the phase ratio is
not supplied by the fixed-start simulation formula; it must account for the
random number of starts. Policy work follows the estimator/target checks.

Validation: new numbers independently checked against saved results; all nine
final-run output hashes match. Native MiKTeX compilation succeeds (main 38,
supplement 78 pages), with visual inspection of the changed results pages and
tables. No overfull boxes or undefined references/citations. Existing supplement
float/rerun warnings and built-in external-caption compilation limitation remain.

## Completed core study and terminology handoff: 2026-10-21

The six authorized cells are COMPLETE: 6,000 successful paired replicates,
zero failed jobs, 48,000 method rows. Use
`simulation_study/output/efficiency_ladder_core_20261021_recovered/` for final
results and the updated simulation README for interpretation and intervals.
The original `efficiency_ladder_core_20261021/` is an untouched interrupted
checkpoint (4,938 successes); its stale running flag is not a live process.
Recovery ran only 1,062 missing jobs after validating and copying the old
checkpoint. All estimator sources stayed identical to their original hashes.
The recovery module has 18 passing deterministic tests; final outputs and
independently recomputed summaries are verified.

Keep the three-part story: no clear C gain in small-gap cells; 16--18% C gains
in moderate F=0 cells with no F gain; 40--48% C gains and another 9--13% from F
in nonzero-F cells. These are variance reductions with different denominators,
not additive percentages. Pre-start F matters; F-only restriction loses some
precision; clipped calibration does not replace F. Retain the tail-undercoverage
and small-sample fitting caveats. No noisy-state F run was added.

Only the requested terminology was changed in the manuscript: C past-score,
F future-score, L local. Utility-prefix terminology and Upre were preserved;
the C-corrected phi notation now uses superscript C. No new simulation values
or substantive results prose was inserted. Native MiKTeX builds main/supplement
(38/73 pages); revised tables/proposition rendering is checked. Built-in
compilation failed on font/cross-document handling, so do not mistake that for
a source error or change fonts to work around it. Existing supplement float
and rerun warnings persist. Private data were not accessed; application F is
still a specification. Await renewed scope for numerical manuscript integration
or additional simulations.

## Current preparation handoff: 2026-10-21

Latest instruction: update the six-comparison plan and prepare its runner,
including pre-/post-start F and an F-only model restriction. **Do not run new
simulations or edit the paper.** No private LowSalt4Life data may enter tools
or the AI session. Older broader authorizations below do not override this.

The plan is at the top of `simulation_study/README.md`. The new
`benchmark_efficiency_ladder.py` defaults to plan-only; a future authorized run
requires explicit `--run --r 1000 --seed 20261021 --out NEW_OR_EMPTY_DIRECTORY`.
There are six cells, three regimes at two sample sizes, and eight fitted
comparators. All methods share Q fits; the restricted F pass reuses the exact
same Q coefficients. Calibration uses inner participant folds. No noisy-state
or generic-ridge cells were added. Historical result folders remain evidence,
not replacement fitted cells, and must not be overwritten.

The application README now gives the practical analyst protocol. Existing
comparison/policy commands are unchanged. Application F is not implemented;
post-start F alone would not make the random-count phase ratio fully efficient.
Keep full-utility augmentation primary and the future-count tail issue flagged.
The next application development should use only the existing synthetic fixture.

Validation in this step: 57 deterministic/exact/mocked tests passed; the
plan-only CLI succeeded. All 45 protected manuscript and historical-output
hashes match their start-of-step values. For tests on this Windows host, the
bundled Python uses the existing pytest dependencies at
`C:\Users\demps\AppData\Local\Temp\codex-prefix-benchmark-deps` via PYTHONPATH.
Use a fresh writable `--basetemp` directory because pytest's default sandbox
temporary directory is unavailable. None of these tests draws a study sample.

## Latest handoff: 2026-10-21

The author's second Section 5 presentation is integrated into
`section5_revision.tex`, already included by `main.tex`. New material retained:
past/present/future interpretation, policy-gradient mapping table, Bellman/TD
representation, and a scoped mobile-health implications subsection. The main
theorem now explicitly defines `b*`. Prior validity and oracle qualifications
were preserved. `efficiency_appendix.tex` adds the exact working derivative
telescoping identity and conditions for the persistent-state approximation.

Review corrections: no general less-noisy guarantee for the second pass;
no general small-gap guarantee from small binary proximal effects; no unbiased
gap-estimation guarantee from independent-fold products. The baseline binary
oracle ratio is exactly about 1.0024 (0.24% removable tail variance), not the
empirical Monte Carlo ratio near 1.02. Section 7.2 prose now distinguishes these.

Main/supplement PDFs are 38/69 pages, with Section 5 on pages 16--23. They
compile without undefined references/citations or overfull boxes; the existing
supplement float-only/rerun warnings persist. The modified pages were checked
visually and the mathematical additions independently reviewed. No simulations,
code changes, or private-data access. Continue with the prepared study and
application plan below; do not treat the F study as already run.

## Current handoff: 2026-10-20

Latest phase: the user supplied a Section 5 revision, PDF preview, simulation
plan, and pilot scripts, authorized reviewing/editing the paper, then explicitly
reopened simulations with the instruction to **prepare and redesign first**.
This supersedes the older no-edit/no-simulation instruction below. No new Monte
Carlo study ran. Do not interpret the supplied pilot as reproduced evidence.

The revised Section 5 is integrated through `\input{section5_revision}` in
`main.tex`. It restores the general efficiency theory and Hahn connection and
uses one control decomposition to explain tail, prefix, and F. The supplement
has the corresponding proofs. Main/supplement PDFs compile (36/68 pages), with
no undefined references or overfull boxes; Section 5 and new proof pages were
visually checked. Existing numerical results were retained.

Read the new top sections of `simulation_study/README.md` and
`application_lowsalt4life/README.md` for the prepared designs. The simulation
plan has 13 fitted cells and a three-regime primary story. Exact oracle
calculations and provenance are under
`simulation_study/output/efficiency_ladder_design_20261020/`; they were obtained
analytically, not by Monte Carlo. `efficiency_ladder_design.py` and
`efficiency_ladder_estimation.py` are prepared and pass 33 deterministic tests.
The latter accepts only supplied observed states/proxies and fold IDs, performs
both backward passes including pre-start F, and returns all five scores. A
production experiment driver and secondary comparators remain pending.

The application F extension is specified, not implemented. Keep full-utility
augmentation for the recorded-average target. Post-start F controls alone do
not establish full efficiency of the phase-pooled ratio: random eligible-start
counts and pre-start decisions also enter its projection. Existing private-run
comparison and policy commands are unchanged. All privacy restrictions below
remain active. Do not read private data, including for this extension.

### Earlier comparison/policy implementation handoff

This update supersedes the historical handoff below. Work is in the `main`
checkout at `2261c39`, with uncommitted manuscript and simulation artifacts.

The efficiency appendix and main-paper revision were drafted earlier. The
current request is to prepare the policy analysis on the existing synthetic
fixture while the user runs the comparison privately. **No more simulations
or manuscript edits** are authorized at this stage.

The user added a privacy constraint on 2026-10-20: raw LowSalt4Life participant
data must not be uploaded to OpenAI. No private dataset has been provided or
read in this task. Do not search for, preview, attach, or print private records,
participant-level derivatives, or data-bearing error logs. A later file path
does not waive this constraint. Develop and test code against the existing
synthetic fixture; recommend that the analyst run the real-data analysis in a
separate local terminal with inputs and unreviewed outputs outside this
repository and agent workspace. Read only aggregates the user explicitly
approves for sharing. The existing ignored private-data path protects against
ordinary Git addition, not agent access or transmission. Account training
settings have not been verified. See the application README for this workflow.

The synthetic-fixture comparison is now implemented in
`application_lowsalt4life/efficiency_comparison.py`, with the local CLI
`application_lowsalt4life/compare_efficiency.py`. All 31 application tests
passed, and the standalone fixture run succeeded. No new simulations ran.
The main comparison uses full-utility augmentation to preserve the
future-average target; legacy-tail plain/unit/calibrated results are separate
assumption-dependent diagnostics. Calibration is nested by participant and
minimizes the empirical phase-ratio variance. Undefined future utilities and
premature use of prior 30-minute engagement outcomes stop the run.

Do not use the tiny fixture results as efficiency evidence: it has two
fixed-arm participants, lambda=0 is an explicit unavailable-calibration
fallback, and inferential quantities are suppressed. Deterministic tests
exercise learned calibration on copies of the existing artificial trajectories.
Use the README's separate-terminal commands for the private run. Never export
the core's in-memory `participant_totals` or `fold_models` audit seams.
The policy runner is also prepared:
`python -m application_lowsalt4life.analyze_policy`. It uses one first eligible
decision on/after day 60, retains the reference policy beforehand, and averages
over all fixed-arm participants represented in the input (zero for no start).
It computes full-utility plain/unit/calibrated/direct gradients, their joint
covariance, and the empirical KL metric; unit-prefix is the default primary
method. The optimizer uses a simultaneous first-order lower bound and global
probability bounds over six context/prior-engagement patterns. It abstains
when support is inadequate. It does not certify finite policy value or repair
the supplement's estimated-curvature guarantee.

All 57 targeted application tests passed (26 policy + 31 comparison/existing).
The standalone policy fixture run completed with a zero update and explicit
abstention, as required for its two participants. No new simulations ran.
Only aggregate schemas are exported. Never export the policy core's in-memory
`participant_contributions`, `participant_ids`, `operational_rows`, or
`fold_audit`. The README documents private local commands and interpretation.
Next: review only user-approved aggregate comparison and policy outputs.

Read `CURRENT_STATUS.md` for the completed draft and outstanding accuracy work.
New supplement inputs are `efficiency_appendix.tex` and
`efficiency_benchmarks.tex`. Existing benchmark results are under
`simulation_study/output/{prefix_benchmark,persistent_prefix,noisy_prefix}_20261020/`.
The detailed source/output manifests must be preserved.

The new empirical tables were checked against saved results; no Monte Carlo
replicates were regenerated. Application results were not reanalyzed. The
future-observation denominator, SBP audit, and finite-value guarantee still need
attention before final submission. Do not infer completion from the older
review-status claims below.

Rebuild the mutually cross-referenced documents with LaTeX/BibTeX, alternating
main and supplement until both resolve references. The repository uses the
article class with A4 geometry; older notes about the template are historical.

## Historical handoff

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
