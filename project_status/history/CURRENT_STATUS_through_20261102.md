# Current Status

## Local and GitHub integration: 2026-11-02

The reviewed local paper, code, result cleanup and cover letter are integrated
with the five newer GitHub talk commits through `2249f4a`, without conflicts.
All 741 tests verify across the full run and a targeted retry using the external
temporary paths required by 13 CLI tests. All 154 saved artifacts and five
simulation inventory entries pass. An editorial caption change is explicitly
recorded in the manifest without altering original provenance. PDFs build at
35/33/1 pages (main/supplement/cover letter); cross-references resolve. This
integration supersedes earlier entries describing those changes as uncommitted.

## Preliminary bandit findings visible in main paper: 2026-11-02

The application now describes the exploratory lower-SBP/lower-opening signal
under logged-policy amplification and links to new Supplement S1.2. The appendix
qualifies the earlier SBP adjustment and pooled-learning inference, links the
archived aggregate table, and distinguishes the activation-policy analysis.
PDFs rebuilt and affected pages checked (main 35 pages; supplement 33); links
resolve. No new estimates or private-data access; changes remain local.

## Current result folders cleaned: 2026-11-02

`results/README.md` is the single result index. Only current-paper runs and
supporting design/recursive diagnostics remain, with reproduction evidence and
the immutable application reference. Removed 399 superseded tracked files and
283.4 MB; retained 154 byte-verified artifacts across eight result sets. Old
tracked runs remain in Git at `7a67f507`. All active paths are updated, 741 tests
pass, and main/supplement rebuild at 34/32 pages. Work remains uncommitted.

## Shared-code review complete: 2026-11-02

Fitting/scoring/inference consolidation now includes the application, with its
scientific protocols preserved. Shared solvers, participant uncertainty and
source identities are documented; Windows inventory/export path checks are
fixed. Full locked-environment suite: 708 passed. All 13 manifest families pass;
1,490 synthetic before/after fields match exactly or within roundoff. See
`CODE_REVIEW_20261102.md` for findings, evidence and limits. Private data and
frozen results were untouched; manuscript edits are preserved. Work is local.

## Supplement minimized around main-paper claims: 2026-11-01

Current PDFs: main 34 pages, supplement 32 (down from 55 this pass).
Unused same-sample, calibration, and finite-value curvature extensions are
removed; repeated ratio/overlap and efficiency statements/proofs are
consolidated. All 12 main-paper formal results retain support. Reporting
scales, moderation inference, distal construction, cross-fitting, C/F
identities and policy-update proof remain. All numerical inputs, table
blocks, application text and simulation sections are unchanged.

Assignment efficiency is S6; The Intrinsic Efficiency Gap is S7. Both are
edited directly in `supplement.tex`. Cross-references resolve, auxiliary
labels are stable, and there are no overfull boxes. Revised pages were
visually checked. Changes remain local and uncommitted.

## Review package for GitHub main: 2026-11-01

Main paper and supplement sources and PDFs are synchronized together for review
on another computer (34/60 pages). All October 30 manuscript edits are included;
newer GitHub talk changes through `4e4a9cc` are preserved. Pull `main` to review
the current `supplement.pdf` without rebuilding it.

## LowSalt4Life 2 credit finalized: 2026-10-30

The paper now acknowledges Michael P. Dorsch and the LowSalt4Life 2 study team
and cites the verified trial-design paper. Main and supplement list Dempsey and
Kennedy without the collaborators placeholder. Both PDFs rebuild at 34/60 pages
with resolved references and citations. Earlier supplement revisions remain.

## Supplement streamlined for author review: 2026-10-30

The former S8 utility/direction catalog and S9 product-weight diagnostic are
removed, with references cleaned up. Former S10--S12 are now S8--S10; repeated
estimator formulas and elementary proofs are shortened while assumptions and
asymptotic arguments remain. The S1.1 readability pass is retained. Current PDFs
are 34 pages (main) and 60 pages (supplement), with resolved references and no
overfull boxes. Removed content remains in Git history at `4742b73`. Changes
remain local; author review is next.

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

## Updated paper compiled: 2026-10-27

The current `main.pdf` and `supplement.pdf` contain 39 and 82 pages and use
the verified rerun results. All 15 generated simulation inputs are current;
all 429 inline table values were checked against the fresh outputs and match.
The paper's numerical conclusions are unchanged. Provenance paths were updated,
both documents' cross-references resolve, and result pages were visually checked.
See `paper_build_20261027.json` for build commands, hashes, and diagnostics.

## Full simulation rerun completed: 2026-10-27

All 13 simulation/calculation families completed their full recorded designs in
`simulation_study/output/refactor_20261027/`. The manifest now points to fresh
results and preserves baseline pointers. All 429 inline paper-table values and
generated table numbers reproduce; all 132 archived output files are unchanged.
An older product-fold ordering change was found and repaired. Its remaining
ill-conditioned numerical residuals are fully documented; the paper diagnostic
table is identical. Historical null-oracle abstention flags are corrected.
Source snapshots, full comparisons and final test evidence are saved in the
bundle. Final validation: 675 tests passed; inventory and full integrity checks pass. Manuscript inputs and private application analyses remain untouched.

## Simulation core unified: 2026-10-27

Shared fitting/scores/inference now live in `incremental_effects/`; current and
supporting fitted simulations delegate to them. The 13-family manifest and
short simulation README are the entry points; detailed history is separate.
Four review defects are repaired in code, with historical results preserved.
660 tests passed and 44 deterministic before/after comparisons matched exactly.
No simulation studies or private-data analyses were run; changes remain local.

## Section 13 ready for author review: 2026-10-27

Section 13 has been shortened around the efficiency gap, C/F implementation,
and the existing matched continuous-state benchmarks. S13.1 and both primary
benchmark tables are unchanged. The cancellation example now follows the
implementation discussion. The separate persistent-state/noisy-observation
developments and older benchmark families have been removed; main-text
references and discussion were updated accordingly.

The rebuilt supplement is 67 pages, down from 82. S13 begins on page 29,
benchmarks are now S13.6 on page 39, and S14 begins on page 42. Both documents
compile without undefined references, citations, or overfull boxes; the
supplement retains its pre-existing rerun-label warning with stable auxiliary
files. Numerical tables were checked against the original, and revised PDF
pages were inspected. No simulations or analysis code changed. The revision is ready
for the author's review.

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

## AI-coaching narrative reorganized: 2026-10-27

The nine-slide ending now runs divider → motivation → coaching conversation
→ response tilt → replay → NeurIPS design → gradients → exploratory summary.
The coaching and review-assistance SVGs use matching geometry, with later
outcomes and stochastic response badges. Generic slides have no NeurIPS
label or study-specific methods. The new study slide cites the official
conference protocol and distinguishes it from the supplied local analysis.
There are 45 main slides plus eight backups, with a 40:00 delivery plan.
Existing estimates, manuscript files and the mean-model/Bellman sequence
are unchanged.

## Mean-model/Bellman sequence clarified: 2026-10-27

Methods now proceed through complete-utility mean-model augmentation (21),
Bellman continuation fitting (22), and an explicit matched substitution
into the tail score (new 23), followed by C/F intuition (24) and cross-fitting
(25). The generic b-hat display is gone from slide 21. All later slides are
renumbered, giving 42 main slides and eight backups with a 40:00 plan.
Predictable-prefix, known-randomization, and application-scope qualifications
remain explicit in the notes. Scientific results and manuscript files are unchanged.

## Opening clarified: 2026-10-27

The title has no time label. Slides 2–3 now introduce the chronic-illness
support goal before explaining MRT randomization as the study design for
learning when that support helps. Slide 4 distinguishes ordinary JITAI
tailoring from LS4L's learned participant-specific delivery rules. The
framing follows Nahum-Shani's components and design principles and Klasnja's
MRT framework. All estimates and the 41-main/8-backup, 40:00 plan are unchanged.

## All NeurIPS directions displayed: 2026-10-27

Slides 39–40 now show eight response-feature gradients for each of the two
NeurIPS outcomes. The plots preserve the existing Q estimator, common
scale, and simultaneous uncertainty family. All bands include zero.
The closing example follows on slide 41. There are 41 main slides and eight
backups, with a 40:00 delivery plan and unchanged timings for slides 1–35.
Only saved aggregate results were plotted; no statistical or manuscript
changes were made. The broader polish pass remains next.

## AI coaching extension added: 2026-10-27

The talk's four-slide LLM ending connects AI coaching to whole-response
tilts and independent same-history replay, then shows an exploratory
NeurIPS paper-review result. The full deck is 39 main slides plus eight
backups with a 40:00 delivery plan. Screenshots identify the Nature health
agent paper including Maxwell A. Xu and the Bloom paper including Emma
Brunskill. Aggregate results and provenance are retained beside the figures.
All displayed simultaneous uncertainty bands include zero. No new analyses
or manuscript edits were performed. The broader polish pass is next.

## Talk ready for presentation: 2026-10-26

The current presentation is in `talks/`: 35 main slides plus eight backups,
timed for 39:30, with editable equations, speaker notes, offline HTML, and
main/combined PDFs. `talks/README.md` documents the source and rebuild route.
Its closing slide explicitly marks the earlier adaptive-arm SBP signals as
preliminary/descriptive and notes the pooled-learning dependence limitation.

The talk transfer preserves the latest GitHub manuscript/supplement versions
from `5bf7b18`; Section 5 is now inlined in `main.tex`. No manuscript edits,
new simulations, or private-data analyses were performed in this transfer.
Older status entries describe earlier stages of the project.

## Application F comparison implemented and fixture-validated: 2026-10-21

The user's latest request authorized implementing the local LowSalt4Life
full-utility / past-score / post-start F comparison and pushing all accumulated
work for a laptop handoff. No private data, new simulations, or paper edits
were authorized or performed in this step. Prior manuscript edits are included
in the requested GitHub transfer, unchanged during this implementation.

`compare_efficiency` now adds `past_score_post_f` and
`past_score_post_f_restricted` in the full-utility family. Inner participant
holdouts supply Q contrasts for the future-score response; final Q fits are
shared. Predictable features, raw centered controls, post-start scope, and
participant ratio inference are preserved. Legacy tail stays diagnostic.

Validation: 58 application comparison/policy tests passed, using deterministic
arrays and fixed synthetic fixture copies only. The CLI fixture check completed
under `output/efficiency_f_synthetic_check_20261021/` (ignored, not scientific
results). Its two fixed-arm participants require explicit zero calibration/F
fallbacks; learned F is exercised by the deterministic tests. Independent code
review found no material blocker. No private records were read or exported.

The application README gives exact Windows/macOS setup/run commands. The new
`efficiency_paper_candidates.csv` contains the three primary methods by phase;
supporting CSVs include F diagnostics, restricted F, calibration, and paired
differences. A complete manifest is written last with source/output hashes.
Private output stays outside the repository until the analyst approves the
eight aggregate files and copies them to the ignored
`application_lowsalt4life/output/efficiency_reviewed/<run-id>/` handoff folder.

Next: analyst's local run and aggregate review, then the paper's application
update. Pre-start pooled-ratio refinement, SBP baseline-adjustment audit, and
policy-curvature issues remain separate. Older entries below are historical.

## Core results incorporated into the manuscript: 2026-10-21

The latest request authorized integration of the completed six-cell results.
The main paper now presents the tail / past-score / future-score story in
Section 7.2, with corresponding abstract, Section 5, and discussion updates.
`efficiency_benchmarks.tex` leads with the matched six-cell experiment,
oracle-versus-fitted distinctions, paired uncertainty, coverage, and secondary
pre-start F, F-only restriction, and clipped-calibration comparisons. Earlier
experiments remain supporting evidence; they do not establish noisy-state F
robustness. These results are illustrative, not an engagement-calibrated model.

No simulations ran and no private data were accessed in this editing step.
The saved results and application estimates remain unchanged. The case-study
future-count issue is explicitly retained: C and F cannot repair an invalid
tail decomposition. The next practical comparison should use full-utility
augmentation, unit C, and then post-start F on common fits/folds. Application F
still needs implementation and synthetic-fixture validation; pre-start controls
for the pooled phase ratio require a separate derivation. No coverage guarantee
can be established from the one observed trial.

Older scope entries below are historical and are superseded by this entry.

Validation: independent checks matched the new tables and prose to the saved
CSV/oracle outputs; all nine completed-run output hashes still match the
manifest. Native MiKTeX builds main/supplement to 38/78 pages. New result pages
and tables were rendered and visually checked; no overfull boxes or undefined
references/citations remain. The supplement retains its pre-existing float-page
and rerun warnings. The built-in compiler still fails on the existing external
caption macro handling, so the installed toolchain supplied the verified PDFs.

## Six core comparisons completed; terminology updated: 2026-10-21

The user authorized the six-cell run, followed by a terminology-only paper
update. All 6,000 planned replicates are complete (1,000 per cell), with zero
estimator failures. No private data were accessed. No new numerical results
were inserted into the paper. Further simulations or substantive manuscript
integration are not part of this completed step.

Final results: `simulation_study/output/efficiency_ladder_core_20261021_recovered/`.
The original run stopped on a Windows manifest-replacement error after 4,938
checkpointed successes. The new recovery module validated source hashes,
settings, seeds, job order, and all methods; preserved the original folder;
copied the completed checkpoint byte-for-byte; and ran only the remaining
1,062 jobs. Its 18 deterministic recovery tests passed. Final hashes, all
48,000 method rows, and summary calculations passed independent checks.

The narrative and full paired intervals are at the top of
`simulation_study/README.md`. Main findings (n=100 / n=300):

- Small gap: C changes variance by -2.4% / +1.0% reduction, neither clear.
- Moderate F=0: C reduces variance 18.1% / 15.7%; F adds essentially zero.
- Nonzero F: C reduces variance 40.1% / 47.6%; all-time F adds 8.7% / 13.1%.
  Pre-start F supplies much of that extra gain. Restricting only F loses some
  precision; clipped calibration worsens variance relative to unit C here.
- MSE agrees, but inference is not uniformly nominal. In the F setting,
  tail coverage is 92.9% / 92.4%; full F coverage is 93.6% / 95.3%.
  Large contributions and the n=100 fitting cost remain visible in diagnostics.

Terminology is now C = past-score term/correction, F = future-score term,
and L = local term across the five manuscript sources. Actual utility-prefix
language, Upre, assumptions, labels, references, and historical paths remain.
C-corrected phi superscripts were renamed from pre to C. Main and supplement
compile with installed MiKTeX to 38/73 pages; affected tables/proposition pages
were visually checked. No overfull boxes or undefined references remain in
the final native logs; prior supplement float/rerun warnings remain. The built-in
compiler has font/cross-document limitations on this project, so native MiKTeX
was used without altering fonts or preambles. The current editor stays open.

## Six-comparison runner prepared: 2026-10-21

Current scope is **plan and code preparation only: no simulation execution or
manuscript edits**. This instruction supersedes the broader editing/execution
scope in historical entries below. The open `efficiency_benchmarks.tex` remains
untouched. No private data were accessed.

- `simulation_study/README.md` now specifies six cells: three mechanism regimes
  at n=100 and n=300. The former 13-cell proposal is superseded; historical
  completed studies and exact design calculations remain supporting evidence.
- `benchmark_efficiency_ladder.py` previews the plan by default. Its future
  execution requires `--run` and a new or empty output directory. All methods
  share participants, outer folds, and ordinary Q fits. Secondary comparisons
  isolate post-start versus all-time F, restrict only the F regression, and use
  nested calibrated prefix. Generic ridge and noisy-state F cells are deferred.
- The estimation core now supports derivative-only refitting and separate
  pre-/post-start F controls. The reporting module preserves paired replicates,
  approximate pointwise Monte Carlo intervals, timing/rank/tail diagnostics,
  and explicit failed/incomplete-run status. No new fitted result exists.
- The LowSalt4Life README provides a local analyst protocol: target/timing
  checks, common participant folds, paired estimates and uncertainty, stability
  checks, and approved aggregate release. The existing plain/unit/calibrated
  comparison is implemented; application F and all-time ratio refinements are
  still specifications. The future-count tail issue remains open.

Validation: 57 fixed-array, exact-calculation, and mocked/planning/reporting
tests passed across the three efficiency-ladder test modules. The CLI
`--dry-run` displayed six cells without executing the study. Hashes for all
45 protected manuscript/PDF/bibliography and historical-result files are
unchanged. No Monte Carlo run or application/private-data run was performed.

## Second Section 5 presentation integrated: 2026-10-21

Latest manuscript-only pass: integrated the author's `section5_revision_2.tex`
and reviewed its PDF preview. `section5_revision.tex` now retains the new
past/present/future explanation, four-column estimator/literature table,
Bellman interpretation, and mobile-health implications. The theorem explicitly
defines `b*` as the conditional treatment contrast of the utility-weighted score.

Accuracy changes during integration:

- Kept the prior moment, predictable-prefix, independent-training, and
  oracle-versus-fitted qualifications. The general EIF correspondence to
  Kallus remains explicit near its first statement.
- Verified the working-regression TD identity and added the exact working
  derivative-telescoping identity in `efficiency_appendix.tex`. Design averages
  and contrasts must come from the same working functions; arbitrary TD
  bootstrapping is not covered. A second pass is not guaranteed to be less noisy.
- Added explicit conditions and limits for the persistent-state approximation;
  terminal measurement noise cannot be dropped without justification.
  Distinguished excess variance / bound from removable variance / tail variance.
- Scoped small binary gains to the studied mechanisms. Removed the proposed
  guarantee that independent-fold products eliminate gap-estimation bias.
- Section 7.2 now reports the saved exact baseline ratio 1.0024, corresponding
  to about 0.24% available reduction; the older empirical Monte Carlo ratio near
  1.02 is not the exact efficiency gap. Existing numerical tables are unchanged.

Main and supplement compile to 38 and 69 pages. Section 5 spans pages 16--23.
No undefined citations/references or overfull boxes remain; the supplement's
existing float-only and persistent rerun warnings remain. Updated pages were
visually checked and the final algebra independently reviewed. No simulations,
analysis-code changes, or private-data access occurred. The 13-cell fitted
study and application F extension remain pending as described below.

## Section 5 and redesigned experiments: 2026-10-20

This is the latest update. The user authorized manuscript edits based on the
author-supplied Section 5 revision and reopened simulation work, specifically
requesting preparation and redesign first. Earlier instructions closing
simulations and manuscript edits below are historical. No new Monte Carlo
study or private-data analysis ran in this step.

- `main.tex` now inputs `section5_revision.tex`: general known-design control
  identity, value of randomization with the Hahn connection, and the progression
  from tail through prefix to F. Abstract, contribution statement, existing
  simulation interpretation, and discussion were aligned. General gradient
  connections to prior policy-gradient work remain explicit; efficiency claims
  distinguish oracle/consistent limits from working-model validity.
- The supplement includes proofs of the new main-text statements. Existing
  benchmark prose now separates the small-gap and prefix-sufficient cases and
  explicitly notes that those F=0 results do not test learning nonzero F.
  Existing numerical results and case-study tables were not replaced.
- The revised simulation specification is at the top of
  `simulation_study/README.md`: three primary regimes, six primary fitted cells,
  four targeted robustness cells, and three diagnostic cells (13 total rather
  than the supplied 54-cell proposal). New Monte Carlo runs remain pending.
- `efficiency_ladder_design.py` computes exact finite-horizon oracle quantities.
  Its saved design audit is `output/efficiency_ladder_design_20261020/`.
  Primary oracle tail/prefix/full variance ratios are 1.0112/1/1,
  1.2800/1/1, and 2.1087/1.1463/1. Scalar oracle calibration still leaves a
  1.1418 ratio in the F regime. These are design calculations, not fitted results.
- `efficiency_ladder_estimation.py` prepares both backward fitting passes and
  the five shared-fold scores. The new design/core modules pass 33 deterministic
  tests and an independent mathematical review. No experiment driver was run.
- `application_lowsalt4life/README.md` now specifies the five-rung full-utility
  comparison, post-start F learning, and the separate ratio/pre-start refinement
  needed for full phase-pooled efficiency. This is a design, not an implemented
  F application runner. Existing comparison/policy code and private commands
  were not changed. The privacy constraint remains in force.

The main manuscript and supplement compile to 36 and 68 pages respectively;
Section 5 and the added proof pages were checked visually. No undefined
references/citations or overfull boxes remain. The supplement retains a
cross-reference rerun warning and its existing float-only page warning.

## Policy runner prepared: 2026-10-20

The separate local command is
`python -m application_lowsalt4life.analyze_policy`. Estimation and optimization
are in `policy_estimation.py` and `policy_optimization.py`; the application
README supplies the synthetic and private PowerShell commands.

- Defines one operational start: the first eligible decision on/after day 60.
  The policy remains unchanged before activation. The objective is future
  average recorded engagement from activation, with zero contributions for
  participants without activation. The denominator includes all fixed-arm
  participants represented in the input; a broader enrollment population needs
  a roster.
- Reports plain, unit-prefix, calibrated-prefix, and direct gradients with
  common participant folds and their joint covariance. Full-utility regression
  preserves the scientific target. Unit-prefix is the default primary method;
  the others are sensitivity diagnostics, not candidates for post hoc selection.
- Uses three directions (dosage, context, prior engagement), a simultaneous
  asymptotic first-order lower bound, and an empirical local KL budget.
  Global probability bounds cover all six feature patterns. Insufficient
  information, rank failure, or no positive bound yields abstention.
- This is not a finite policy-value certificate, population-KL guarantee,
  or deployed policy. The supplement's curvature issue remains open.
- The existing two-person synthetic fixture completed with zero update and
  explicit abstention; its public gradient SEs/covariances are suppressed.
  All 57 targeted application tests passed (26 policy, 25 comparison, 6
  existing application). Tests use fixed inputs and artificial trajectories;
  no new simulations ran.
- Only aggregate output schemas are written. Private runs require input and
  output outside the repository, executed by the analyst in a separate local
  terminal. No private records were accessed. Neither manuscript sources/PDFs
  nor the existing comparison implementation were changed in this step.

Both private analyses and review of user-approved aggregates remain pending.

## Application comparison prepared: 2026-10-20

The new local runner is
`python -m application_lowsalt4life.compare_efficiency`. Its estimation core is
`application_lowsalt4life/efficiency_comparison.py`; PowerShell commands and
interpretation notes are in the application README.

- Reports full-utility plain, unit-prefix, and calibrated-prefix estimates
  plus a direct benchmark for the existing future-average engagement target.
  Original-tail versions are retained as assumption-dependent diagnostics;
  mean-zero controls do not repair a nonpredictable removed prefix.
- Uses nested participant folds, common starts/fits, ratio-aware calibration
  bounded to [0,1], participant ratio SEs, and paired differences.
- Stops on undefined future-average utilities and on previous 30-minute
  engagement outcomes used before the next assignment could observe them.
  The analyst must verify that `date_created` denotes assignment time.
- Exports aggregates only; private input/output paths are required outside
  the repository. The analyst runs the private data separately and reviews
  selected summaries before sharing. No private records were accessed.
- The existing two-fixed-participant fixture executes with a clearly labeled
  unavailable-calibration fallback (lambda=0); its SEs/CIs are suppressed.
  It is an execution check, not evidence of calibration gains.
- Validation: 25 new deterministic tests and 6 existing application tests
  passed (31 total). The standalone synthetic command also succeeded.
  Tests include a four-assignment future-count counterexample, actual prefix
  algebra, nested holdout invariance, unequal-count calibration, paired SEs,
  timestamp guards, and aggregate-only exports. No new simulations ran.

The private application comparison and policy analysis remain pending.
Manuscript sources, PDFs, and existing application output tables were not
changed during this implementation step.

## Update: 2026-10-20

This dated update supersedes the older status below. The active checkout is
`main` at `2261c39`, with uncommitted research and manuscript changes.

The user authorized drafting the efficiency appendix and revising the main
paper, with scientific motivation central and the simulation narrative concise.
The user explicitly closed the simulation program: **no further simulations**.

Current manuscript work:

- Abstract, introduction, contribution statement, and discussion now lead with
  the trial-anchored future-path scientific question.
- The main efficiency section states the oracle-tail gap and its interpretation.
  The longer known-versus-unknown assignment comparison moved to the supplement.
- `efficiency_appendix.tex` gives the gap proof, working-regression distinction,
  prefix/future decomposition, cancellation example, calibration construction,
  literature correspondence, and persistent/noisy-state analytic mechanisms.
- `efficiency_benchmarks.tex` integrates the completed binary, persistent, and
  noisy/restricted-model benchmarks; all 12 noisy cells are retained.
- Main simulation prose summarizes the two regimes and the absence of an added
  calibration benefit in the larger-gap experiments.
- Unbiasedness, adaptive-inference scope, normalization wording, proximal
  comparison, and post-optimization clipping statements were qualified.
- Application numerical results were not rerun or changed. The future-count
  denominator problem is now explicit and remains unresolved.

Against the six-part revision plan: contribution analysis (1), gap analysis (3),
the chosen experiments (4), and scope control (6) are complete for this pass;
manuscript integration (5) is drafted; consequential accuracy work (2) is only
partially addressed. In particular, the case-study utility/estimator requires
resolution, the SBP audit remains open, and the finite-value curvature extension
needs a separate technical repair. Do not describe the paper as submission-ready.

## Validation of this draft

- `main.pdf` (32 pages) and `supplement.pdf` (67 pages) rebuilt successfully,
  with cross-references synchronized and no undefined-reference or overfull-box
  warnings in the final logs.
- Rendered and visually reviewed 28 pages covering the principal main-text
  changes and the full new efficiency appendix, including its four tables.
- All 102 benchmark summary rows were checked against 102,000 saved replicate
  records; the four manuscript tables were checked against the saved CSVs.
- No new simulations or bootstrap calculations were run. Application estimates
  and implementation code were not changed in this drafting pass.
- `git diff --check` passes. Earlier simulation code/tests/results remain
  uncommitted alongside these manuscript edits; no commit or push was made.

## Historical status before this review

## Paper Draft

The manuscript has gone through the two Claude reviewer-style passes and the
remaining reviewer issues have been addressed. The current active branch is
`codex/pr10-round2-tail-application`.

The manuscript source has now been renamed from `main_biometrika.tex` to
`main.tex` and converted from the Biometrika class to a JASA-style article
template. The compiled output target is `main.pdf`.

Recent completed work includes:

- related-work and novelty reframing;
- eligibility, regularity, and identification cleanup;
- policy-improvement theory and pessimistic-rule simulations;
- product-weight instability diagnostics and finite-tilt checks;
- time-specific EIF and efficiency-scope clarification;
- direction standardization and ratio/delta-method inference;
- LowSalt4Life 2 tail-augmented primary application, direct-score sensitivity
  appendix, and SBP appendix-only secondary analysis;
- phase-pooled application estimand and informative-follow-up limitation.

## Current Task

Prepare for Overleaf integration. After Overleaf is working, the user plans a
full main-author read-through and will return with final author-side comments.

## Validation

Run:

```bash
uv run pytest
latexmk -pdf main.tex
```

Do not remove or stage local review notes unless the user explicitly asks.
