# Next Steps

## After local and GitHub integration: 2026-11-02

Use the integrated `main` branch for the current manuscript, supplement, cover
letter, code/results cleanup, and latest talk. The five incoming talk commits
were preserved alongside local edits. Validation is complete; no manuscript or
analysis changes remain pending for this synchronization. Submission-specific
items remain documented in `JRSSB_SUBMISSION_NOTES.md`.

## After preliminary personalized-arm clarification: 2026-11-02

The requested main-paper paragraph and Supplement S1.2 are complete, with rebuilt
PDFs and verified links. Preserve the exploratory qualification; the historical
SBP-adjustment audit and inference for pooled adaptive learning remain separate
work before stronger numerical or clinical claims. No reanalysis is pending for
this wording change.

## After current-results cleanup: 2026-11-02

Start from `results/README.md`; run `python results/verify.py` to verify the saved
payload. Use fresh ignored `scratch/` directories for future public experiments
and the established external private workflow for application runs. Only promote
reviewed replacements into `results/`. The requested cleanup and validation are
complete; review/commit the local code, result relocations and rebuilt PDFs when
ready. Historical outputs are recoverable from Git `7a67f507`.

## After the full code review: 2026-11-02

The code review is complete; see `CODE_REVIEW_20261102.md`. Use
`incremental_effects/` for future numerical fitting/inference changes and retain
the documented adapter protocols. Current application entry point remains
`compare_pooled` in `application_lowsalt4life/RUN_ANALYSES.md`, including the
private local-run and aggregate-reference verification workflow. No additional
study execution is pending for this code-review task. Review/commit these local
code changes alongside the separately preserved manuscript edits when ready.

## Continue supplement review: 2026-11-01

Review the local rebuilt `supplement.pdf` (32 pages). Assignment Mechanisms
and Efficiency is S6 on page 12; cross-fitted control estimation is S6.2
on page 14. The Intrinsic Efficiency Gap is S7 on page 15, and the policy
update details are S8 on page 23. The remaining theory supports active
main-paper claims or reported analyses. Main PDF remains 34 pages.
Changes are local and uncommitted.

## Review on another computer: 2026-11-01

Pull GitHub `main` and open the committed `supplement.pdf` (60 pages).
The main-paper PDF is 34 pages. The author's supplement editing pass is next.

## After supplement pruning: 2026-10-30

The author's editing pass is next. The former S10--S12 are now S8--S10 after
removing the utility/direction catalog and product-weight diagnostic. Recover
those removed sections from `4742b73:supplement.tex` if needed for rebuttal.
Current PDFs are 34/60 pages; the earlier S1.1 pass is preserved.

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

## After the updated paper build: 2026-10-27

The requested paper update is complete. Use `main.pdf` and `supplement.pdf` for
review; both consume the verified rerun inputs. Rebuild both documents twice
with the commands in the root README when changing cross-document references.
Keep the simulation bundle frozen; the separate paper build record documents
this later manuscript update. Changes remain local and uncommitted.

## After the verified full rerun: 2026-10-27

All 13 requested families are complete. Use the fresh pointers in the simulation
manifest for subsequent work; keep baseline outputs and snapshot provenance.
The result bundle records paper-table equivalence, the product-fold correction,
qualified numerical residuals, and corrected historical abstention flags.
Manuscript files retain their original input paths; their numerical table values
reproduce. No simulation execution or private application analysis remains
pending in this task.

## After the shared simulation refactor: 2026-10-27

Use `simulation_study/manifest.json` to navigate the studies and
`incremental_effects/` for future estimator/inference changes. Keep generators,
oracle truth and feature choices in study adapters. Preserve historical run
identities; any corrected reports must identify their original inputs and new
derivation rather than rewriting original provenance. Full tests pass. No new
Monte Carlo studies or application-method migration are pending in this scope.

## After the coaching/conversation revision: 2026-10-27

Preserve the generic-to-application order in the final section: future
divider, AI-coaching sources and conversation, unknown response probabilities,
tilt, replay, then the NeurIPS review-assistance design and results. Keep the
matched diagram layouts, illustrative-dialogue labels, and distinction between
condition assignment and response sampling. The protocol is the design source;
the supplied bundle is the analysis source. Current counts are 45 main slides
and eight backups. No additional analyses or manuscript changes are pending.

## After the mean-model/Bellman revision: 2026-10-27

Preserve the methods sequence during polish: mean-model augmentation,
Bellman fitting, explicit plug-in, C/F intuition, then participant cross-fitting.
Keep the exact equality scoped to matched means with a predictable prefix,
and retain complete-utility regression for the application's random denominator.
The current deck is 42 main slides plus eight backups; the title still has
no duration label. No new analyses or manuscript changes are pending.

## After the opening revision: 2026-10-27

Preserve the opening distinction in subsequent polish: define the support
strategy and clinical goal first, then explain that an MRT randomizes
delivery to learn uncertain timing and context effects. Keep LS4L's online
learning as an additional implementation choice. The title should carry no
duration. The current deck remains 41 main slides plus eight backups.

## After the directional-gradient slides: 2026-10-27

Polish the complete talk with both NeurIPS forest plots (39–40) and the
closing synthesis (41). Keep the common axes, all eight fixed directions,
original simultaneous bands, and exploratory interpretation. The outline
contains exact 40- and 30-minute delivery plans. Preserve the main paper's
scope and the distinction between review-assistance evidence and future
coaching evaluation. No new analyses or manuscript changes are pending.

## After the LLM extension: 2026-10-27

Next, polish the complete talk's transitions, repetition, visual consistency,
and rehearsal pacing. The 40-minute plan includes the four-slide LLM ending;
the outline also gives exact cuts for a 30-minute delivery. Preserve the
Bayesian TS explanation, Bellman recursion, preliminary pJITAI qualification,
and distinction between AI-coaching motivation and NeurIPS review outcomes.
No new simulations, private-data access, or manuscript changes are pending.

## After talk transfer: 2026-10-26

Use `talks/_output/jitai-policy-gradients.pdf` for the main talk, the
`-with-backup.pdf` version for questions, or the offline HTML for presenting
with speaker notes. Edit `talks/jitai-policy-gradients.qmd` and follow
`talks/README.md` to rebuild. The final preliminary slide must retain its
descriptive-inference qualification. Further scientific or manuscript changes
require a new request; no new simulations or private-data access are pending.
The October 23 manuscript/activation-policy commits supersede the older
implementation-pending items below.

## Laptop/private-run handoff: 2026-10-21

Application post-start F is implemented and validated on deterministic fixtures;
the previous implementation-pending entries below are historical.

1. On the laptop, pull GitHub main and follow the application README's Windows
   or macOS commands. The analyst runs private data in a separate local terminal;
   the assistant must not access those records or unreviewed output.
2. Review `efficiency_paper_candidates.csv` plus paired changes, restricted F,
   calibration and F diagnostics. The complete manifest identifies source and
   output hashes. Copy only approved aggregate files to the documented
   `output/efficiency_reviewed/<run-id>/` handoff directory.
3. Update application prose/tables only after reviewing those results under a
   new paper-editing request. Preserve the future-count legacy-tail caveat;
   full-utility augmentation is the primary comparison base.
4. No new simulations. Pre-start controls for the pooled ratio and policy/SBP
   extensions remain separate. The current analysis does not establish coverage
   or select an estimator solely by the smallest observed SE.

## After manuscript integration: 2026-10-21

The completed six-cell results are now incorporated into the main paper and
supplement. No further simulations are authorized. Historical preparation and
integration-pending entries below no longer describe the current state.

1. Keep the case-study scientific target fixed while resolving the future-count
   tail issue. Use full-utility augmentation as the valid comparison base for
   the recorded-average utility; legacy tail remains diagnostic until justified.
2. The existing local comparison covers plain/unit/calibrated controls. Next
   implement post-start F using only the synthetic fixture, with unchanged Q
   fits and separate richer/restricted F models. This is proposed next work,
   not a completed implementation or a new private-data authorization.
3. On analyst-run private data, compare paired effect estimates, confidence
   intervals, SE ratios, contribution stability, and prespecified fold/model
   sensitivities. Narrower intervals alone do not establish better coverage.
4. Treat all-time/pre-start correction for the random-count phase ratio and
   conditional moderation separately. Preserve the SBP and policy-curvature
   flags; revisit the operational policy target after the estimator comparison.

## After the completed six-cell run: 2026-10-21

The core study has run successfully; the terminology update is complete.
The preparation-only entries below are historical. No additional simulations
or private-data access are authorized. New numerical results remain outside
the paper pending a separate substantive editing request.

1. Review the concise result story and paired intervals in the simulation
   README. Use the recovered final output directory, not the interrupted
   original run. Preserve all historical evidence and recovery provenance.
2. On a future paper-editing request, integrate the three-part story and a
   compact display. Keep pre-start F, F-only restriction, clipped calibration,
   coverage, and fitting diagnostics in supporting material. Do not claim
   uniformly nominal inference or a universal estimator ranking.
3. Continue to use C = past-score term/correction and F = future-score term.
   Reserve prefix for the realized utility prefix and its predictability
   condition. Historical labels/paths and internal `prefix` code keys are
   stable identifiers, not current reader-facing names.
4. The LowSalt4Life protocol remains the next empirical check. Its existing
   plain/unit/calibrated comparison can be run locally by the analyst; F still
   needs implementation and synthetic-fixture validation. Preserve the
   future-count target, SBP, pooled-ratio/pre-start, and policy-curvature flags.

## Current scope: 2026-10-21

The six-cell plan and runner are prepared. **No simulations or manuscript
edits are authorized in this step.** The plan-only CLI is safe to inspect.
Historical scope and checklist entries below are retained for context.

1. Review the six-cell plan in `simulation_study/README.md`: three regimes at
   n=100 and n=300. The same data/folds/Q fits support post-start versus all-time
   F, restriction of only the F regression, and calibrated prefix. This replaces
   the 13-cell proposal below. No extra noise or generic-ridge comparison is
   silently included.
2. Only after later execution authorization, run the prepared driver with
   explicit `--run` into a new output location. Review all cells, bias, coverage,
   paired uncertainty, failures, contribution tails, ranks, and fitting cost
   before drawing conclusions. Existing oracle gaps do not establish fitted
   gains. Keep all historical outputs and their provenance intact.
3. Follow `application_lowsalt4life/README.md` for the real-world assessment.
   The analyst can run the existing plain/unit/calibrated comparison privately.
   The post-start F implementation still needs development and validation on
   the existing synthetic fixture. All-time ratio/pre-start controls require
   separate justification and implementation. Do not read private records.
4. Revisit manuscript displays only after renewed editing authorization and
   appropriate new or approved aggregate results. Preserve the case-study
   future-count and secondary SBP issues, and the policy-curvature audit.

## Presentation update: 2026-10-21

The second Section 5 revision has been integrated and reviewed. The next
substantive work remains the prepared fitted study and application extension
below. The new Section 5.4 is mechanism-based guidance, not evidence that F
learning works in small samples. Keep any future gap diagnostic separate from
an estimator-selection guarantee. If the main text needs shortening, preserve
the past/present/future interpretation and move further Bellman implementation
detail to the supplement. No new experiments ran in this editing pass.

## Current priorities: 2026-10-20

The user has reopened manuscript editing and simulation development, asking
to prepare and redesign the tail/prefix/F experiments first. The new Section 5
is integrated. The latest priorities are:

1. Review the compact 13-cell design in `simulation_study/README.md`, then
   prepare the experiment driver around the validated exact-design and
   two-pass-estimation modules. Keep the three primary questions central.
   Calibrated prefix and a correctly featured generic control learner are
   secondary comparisons. Do not expand the factorial or present pilot figures
   as reproduced findings.
2. Run the newly designed fitted study in a subsequent execution step, retaining
   paired replicates, MC uncertainty, coverage, fitting diagnostics, and separate
   Q/F timing. No Monte Carlo run occurred during this preparation. Preserve
   historical results and design provenance. For proxy inputs, distinguish a
   current-proxy working model from the full observed-history oracle model.
3. Prepare the case-study extension on the existing synthetic fixture, following
   the new application README specification. Separate post-start F refinement
   from the phase-ratio/pre-start projection. Keep existing user-run commands
   stable. Do not access private records; the user runs private analyses locally
   and approves aggregate summaries for sharing.
4. Replace supplement experiment displays only after the new study is run, and
   replace application tables only after approved local results. Keep a concise
   main-text three-regime figure and compact inference summary; details belong
   in the supplement. Existing results have not been replaced.
5. Continue the unresolved case-study/SBP and policy-curvature accuracy work
   below. Any Overleaf bundle must now include `section5_revision.tex` as well
   as the two efficiency appendix inputs.

### Earlier application and submission checklist

1. The synthetic-fixture comparison is prepared and validated (31 application
   tests plus a standalone execution check). The analyst should now run
   `python -m application_lowsalt4life.compare_efficiency` privately using the
   application README's commands. On 2026-10-20 the user required that
   raw participant data not be uploaded to OpenAI. Do not read private records
   into agent tools, previews, logs, or chat context. The user will identify a
   private location later; a path is not permission to expose its contents.
   Recommend storage outside the repository and agent workspace, with the
   analyst running the prepared code in a separate local terminal and sharing
   only explicitly approved aggregate outputs. Git ignore rules and training
   opt-out settings do not establish a no-transmission boundary.
   The earlier simulation program is complete; the reopened design above is a
   separate planned study.
   - The primary comparison uses full-utility augmentation for the original
     future-average target. Legacy-tail results are assumption-dependent
     diagnostics until predictable utility weights are justified.
   - Resolve any local validation failures involving zero future counts or
     use of prior engagement before its 30-minute observation window closes.
     Do not silently drop those starts or reinterpret timestamps.
   - Audit the secondary SBP scale, sign, uncertainty, and interpretation.
   - Verify the upstream provenance of first-phase arm labels. The two-stage
     allocation description is verified against Gonzalez et al.; the code uses
     supplied labels and does not reconstruct allocation. Analysis phases use
     days <60, 60--119, and >=120, rather than exact algorithm-update dates.
2. Review only user-approved aggregate comparison outputs and decide how to
   update the application. The runner compares plain/unit/calibrated methods
   using identical starts and folds, ratio-aware calibration, participant-level
   SEs, and paired changes. Do not assume application gains from simulations
   or call the prefix estimator fully efficient when the future term remains.
   Existing manuscript application tables have not been replaced.
3. The operational-start policy runner is prepared and validated using the
   existing fixture; all 57 targeted application tests pass. The analyst can
   run `python -m application_lowsalt4life.analyze_policy` privately using the
   README commands. Prespecify activation day, estimator, features, KL budget,
   and confidence level before reviewing results. Defaults are day 60,
   unit-prefix subtraction, three directions, and a 0.01-nat empirical local
   budget. The runner recomputes joint covariance for its single-start target;
   phase-pooled gradients are not substituted. Review only approved aggregate
   outputs and interpret an update as first-order support, not verified finite
   policy-value improvement. Repair or narrow the supplement's
   estimated-curvature guarantee in a later manuscript-authorized step.
4. Finish author review of wording and contribution scope. The fitted-regression
   unbiasedness and unsupported pooled-adaptive inference promises have already
   been qualified in the current draft.
5. Prepare Overleaf only after these substantive checks. Include
   `efficiency_appendix.tex` and `efficiency_benchmarks.tex` with the existing
   source dependencies.

## Historical Overleaf plan (superseded order)

## Template And Overleaf

1. Prepare an Overleaf-ready file set now that the manuscript has been renamed
   to `main.tex` and compiles locally under the JASA-style article template.
2. Confirm whether Overleaf should be connected by Git remote, GitHub sync, or
   a one-time project upload.
3. After Overleaf compiles, pause for the user's full main-author read-through.

## Author Review

After Overleaf integration, pause for the user's full main-author read-through.
Future edits should be treated as authorial polish and final judgment calls,
not as another external reviewer-response pass unless the user says otherwise.
