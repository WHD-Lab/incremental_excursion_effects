# The downstream-impact talk

The current talk is **Did the RL Work? Testing Local Policy Improvement in mHealth**, subtitled **Policy improvement via future-path incremental excursion effects**: 43 main slides timed for 38:20, with eight backup slides, editable equations, speaker notes, and a fully offline presentation. It follows chronic-illness support → JITAIs → MRTs → LS4L → Bayesian Thompson sampling → evaluation of engagement and health → a delayed-benefit example → the paper's local question and methods → simulations → case study → LLMs and AI coaching. The navy/maize style follows the user's supplied workshop opening PDF. The original warm-paper specimen and design files are retained separately.

The streamlined arc moves the delayed-benefit teaching example ahead of the formal estimand, removes the separate continuation-precision and synthesis slides, and folds the case-study C/F finding into the cohort slide. The simulation section now focuses on mechanism-dependent control gains and coverage; the final conclusion brings the two evaluation settings together.

## Review or present

- `_output/jitai-policy-gradients.html`: offline slides; use arrows or space, N/S for notes, O for overview, Home/End, and F for fullscreen.
- `_output/jitai-policy-gradients.pdf`: 43-slide main talk, 16:9.
- `_output/jitai-policy-gradients-with-backup.pdf`: all 51 slides.
- `_output/jitai-policy-gradients-speaker-notes.md`: extracted notes for rehearsal.
- `outline.md`: section and slide timings, plus 30-minute and approximately 38-minute options.
- `jitai-policy-gradients.qmd`: the editable source of truth.

The source uses standard fenced-div Markdown and TeX equations. The offline builder converts equations to native MathML; it never rasterizes the math. HTML includes images and CSS. The PDF excludes speaker notes. The original Quarto theme is retained for the specimen; use the builder below to reproduce the current Michigan-style deck.

## Rebuild

From the repository root:

```bash
python talks/scripts/check_deck.py talks/jitai-policy-gradients.qmd
python talks/scripts/build_research_talk.py --screenshots
```

The builder needs Python with `PyYAML`, `lxml`, `playwright`, and `Pillow`, plus Pandoc and Chromium. `--html-only` skips browser/PDF rendering. The output build report records slide counts, math conversion, browser errors, and potential overflow; the contact sheet and per-slide PNGs support visual review. In restricted environments Chromium may require the execution environment's approved process permissions.

The builder finds `chromium` or `chromium-browser` on PATH, then falls back to
Playwright's installed Chromium (`python -m playwright install chromium`).

The offline HTML, main PDF, combined PDF, and speaker-note Markdown in
`_output/` are intentional repository deliverables. Generated screenshots,
contact sheets, build reports, and browser caches remain local and ignored.

To regenerate the verified result figures:

```bash
python talks/scripts/make_research_talk_figures.py
```

This reads saved aggregate CSVs only, fits no models, draws no new simulated observations, and uses no participant-level records. Figures are written as SVG/PDF/PNG to `figures/research/`; `provenance.json` records source hashes and interpretation. `ls4l-design.svg` is a separate editable study schematic.

## Scientific sources

Current manuscript: `../main.tex`, with Section 5 inlined in that file. The talk uses the October 23 application and structured comparison, rather than the older placeholders or superseded handoff descriptions.

| Material | Source |
|:---|:---|
| JITAI framework | Nahum-Shani et al. (2018), *Annals of Behavioral Medicine* 52(6):446–462, DOI 10.1007/s12160-016-9830-8 |
| MRT design | Klasnja et al. (2015), *Health Psychology* 34(Suppl):1220–1228, DOI 10.1037/hea0000305 |
| Trial design | Supplied `trial_design_pJITAI_2mo.pdf`; Dorsch et al., American Heart Journal 292 (2026), 107294, DOI 10.1016/j.ahj.2025.107294 |
| Learning algorithm | Gonzalez et al., Practical considerations when designing an online learning algorithm for an app-based mHealth intervention, arXiv:2511.08719 |
| Motivating simulation | `../aim1_simulation_example/paper_run/future_path/tables/` |
| Structured estimator comparison | `../simulation_study/output/section72_structured_20261023/` |
| Control-gain regimes | `../simulation_study/output/efficiency_ladder_core_20261021_recovered/` |
| Case study | `../application_lowsalt4life/output/pooled_paper_20261023/paper/` |

The question about overall pJITAI clinical impact motivates the talk. The paper's estimand is a local future-path derivative around the trial policy, and its application analyzes the fixed-probability arm. These are explicitly distinguished. The clinical results retain raw derivatives per unit log-odds tilt; dividing SBP utility by 10 expresses outcomes in 10-mmHg improvement units and is separate from policy-direction normalization. The later AI plots use KL-normalized derivatives. Engagement point estimates are positive but uncertain. SBP has positive point estimates for some signed directions, including prior-engagement reallocation in the first two phases, with all current intervals including zero. No new simulations or private-data analyses were performed to prepare this deck.

The supplied study schematic labels urinary sodium as primary, while the later protocol labels two-month SBP as primary. Backup slide 49 records that source-version difference. The main clinical setting slide avoids merging endpoint hierarchies.

Old `figures/PLACEHOLDER-*.png` files and their historical generator remain for provenance. They are not referenced by the revised deck or the new figure script. Do not regenerate or interpret them as research results.

## Original design system

`specimen.qmd`, `preview.html`, `theme/print-tech.scss`, and `skill/print-tech-talk/` preserve the earlier warm-paper style reference. The current offline talk uses `theme/michigan-talk.css`. `_quarto.yml` retains the specimen workflow; it is not the current PDF build route.

## Expanded Thompson sampling section

Slide 4 frames Thompson sampling as the algorithm chosen for LS4L, with RLSVI as another possible RL approach for building pJITAIs. The intervention, study design, and algorithm remain distinct; the talk does not imply RLSVI was deployed in LS4L or that Thompson sampling is limited to contextual bandits.

Slides 8–13 include a simple Gaussian linear reward model, normal prior/posterior, an analytic 80% action-probability example, and two practical complexities: prior specification and fidelity of delivered randomization. Backup 44 provides exact posterior mean/precision formulas. `scripts/make_linear_ts_figure.py` reproduces the analytic teaching plot in `figures/research/linear-ts.*`; it fits no model and creates no simulation sample.

The user confirmed that the intended Gonzalez plot is the observed-versus-intended randomization diagnostic, public Figure 2 in §3.3.1. Its exact source is [the original image](https://arxiv.org/html/2511.08719v1/Figures/calibration_plot.png). The user supplied the original calibration image, now embedded unchanged on slide 12 as `figures/research/gonzalez-calibration.png`. Its transparency is preserved and it renders over white. `gonzalez-calibration.json` records source, dimensions, interpretation, and SHA-256. No points were reconstructed. The dashed reference follows bin midpoints, and red intervals are monitoring flags rather than proof of implementation failure.

## Zero immediate effect, positive future-path derivative

Slide 15 presents an exact two-decision teaching example immediately after the broad evaluation question and before the paper's local estimand. A prompt has no immediate effect in state0 but raises the chance of reaching responsive state1 from0.2 to0.8. Tilting future treatment odds only in state0 gives a terminal-utility derivative of+0.075; state1 delivery remains fixed at0.5. The example motivates downstream evaluation before the formal mathematics and is explicitly separate from the existing paper simulation. Backup 51 contains the derivation.

`python talks/scripts/make_delayed_benefit_example.py` regenerates the editable SVG and its provenance JSON. All8 paths are enumerated with exact rational arithmetic. No simulation data, fitted study results, or manuscript files are changed.

Slides 19–20 center the mathematical displays. Slide 19 equates the value derivative under the tilted policy with its trial-law weighted representation, showing the product of future action likelihood ratios; slide 20 then displays the resulting centered-score sum.

Slide 21 introduces the optional KL reporting scale immediately after the raw score identity. Slide 23 shows mean-model augmentation; slide 24 displays the Bellman continuation recursion and its fixed-weight additive-utility scope; slide 25 substitutes matched Bellman fits into the augmentation. Slide 26 follows with C/F intuition only: later randomization noise in earlier score contributions, and changes in the usefulness of future treatments. Cross-fitting follows on slide 27. The formal efficiency decomposition stays in backup. The 43-slide main talk is paced for 38:20, with eight backups.

The case study starts on slide 30 with its cohort, both outcome definitions, and the finding that additional C/F corrections gave no consistent precision benefit. The separate case-study precision slide has been folded into this upfront bullet. Common intensification (slide 32, g=1) is then separated from signed reallocation (slide 33). The signed-direction slide displays current pooled-augmented estimates and pointwise intervals from `lowsalt4life_table_sbp_signed_directions.tex` / `all_estimates.csv`: positive early prior-engagement estimates (+1.08, +1.21), a positive late context estimate (+0.18), and the negative estimates in other cells. All intervals include zero. The saved paper aggregates and manuscript remain unchanged.

The LS4L section's closing slide (34) displays the earlier exploratory pJITAI logged-policy-amplification SBP results, sourced from `application_lowsalt4life/output/lowsalt4life_table_pjitai_secondary.tex` and the corresponding historical aggregate CSV. Its title emphasizes preliminary potential, and the visible note labels the intervals descriptive and unadjusted for pooled-learning dependence. It identifies the earlier SBP-adjustment analysis and raw derivative units. This is separate from the current pooled fixed-arm results. No historical estimates, manuscript files, or analysis code were changed. The planned main-talk time including the LLM extension is 38:20.


## LLMs and AI coaching

The AI-coaching extension spans slides 35–43. After the navy future-direction divider, slide 36 shows authentic source-page screenshots for Heydari et al., *The anatomy of a personal health agent* (Nature, 2026; includes Maxwell A. Xu), and Jörke et al., *Bloom: Designing for LLM-Augmented Behavior Change Interactions* (arXiv:2510.05449; includes Emma Brunskill). The screenshots come from the coauthor publication listing and official project page; they are not reconstructed paper headers. Exact source URLs, capture types, and hashes are in `figures/research/llm/provenance.json`.

The next slides generalize the action to a complete response, apply an exponential feature tilt, and show how an independent same-law replay centers the response feature without evaluating response probabilities. The observed replay experiment has one replay per actual history; matching effective histories and generation laws is an assumption. Only actual trajectories have recorded downstream outcomes.

The proof of concept concerns AI-assisted paper review: 422 matched conversations in 345 area-chair groups. Slides 41–42 use the latest bundle's Q-method gradients and simultaneous 48-coordinate bands, rather than the earlier pipeline report's analytic intervals. Every simultaneous band includes zero. The semantic anchors are working measurements, and the displayed result motivates confirmation and future evaluation in coaching. It does not establish a coaching or clinical benefit.

The uploaded `neurips_conversation_analysis_talk_bundle_2026-10-27.zip` is retained outside the repository. The selected aggregate CSV, specification, and mathematical note are copied under `figures/research/llm/neurips-sources/`; no supplied code, new simulations, or private-data analyses were run. No manuscript files changed. Methods, including normalization and the explicit Bellman plug-in slide, take 11:20. The nine-slide AI ending takes 4:15, within a 38:20 delivery plan.


### Gradients across all response directions

Slides 41 and 42 show all eight frozen directions for area-chair review quality and recorded reviewer usefulness. Both forest plots use identical axes, Q-method K=1 point estimates, and the original 48-estimate simultaneous bands; every band includes zero. A conclusion follows the usefulness gradients and connects controlled experimentation with continual learning from systems in use. `scripts/make_neurips_gradient_figures.py` reproduces the PNG/SVG/PDF plots from the saved aggregate CSV without fitting models or drawing new observations. `figures/research/llm/gradient-figures.json` records the exact values and source/output hashes.


## Opening: intervention and study design

The title slide shows “RESEARCH TALK” without a duration label. Slide 2 starts with the chronic-illness self-management goal and the intended tailored support, then names the ingredients to specify when planning a study. Slide 3 explains why an MRT randomizes delivery: the most helpful times and contexts for the selected support component are still uncertain. Slide 4 distinguishes a context-responsive JITAI rule from the additional participant-specific learning used in LS4L. This framing follows Nahum-Shani et al.'s JITAI components and design principles and Klasnja et al.'s MRT development framework. Slide 7 distinguishes the near-term app-opening reward from sustained engagement and distal health goals. Slide 14 asks whether the learned policy improved engagement and health; the delayed-benefit example on slide 15 then motivates the paper's local question on slide 16.


## From an outcome mean model to Bellman augmentation

Slide 23 shows the complete-utility augmented score using fitted means, without generic fitted b controls. Slide 24 explains Bellman fitting. Slide 25 sets the matched mean to the predictable past utility plus the fitted tail continuation, then displays the same score with a tail residual and Q action contrast. Known trial probabilities preserve the target under working-mean misspecification; the talk does not claim robustness to incorrect assignment probabilities. The complete/tail equality requires matched fits and a predictable prefix. Participant cross-fitting follows on slide 27. Counts are 43 main slides plus eight backups, with a 38:20 plan.


## Generic coaching sequence before the NeurIPS application

The navy divider (35) labels this as a future extension. The Nature/Bloom sources (36) lead to a simple coaching conversation (37): prompt, stochastic AI response, follow-up, another response, and a later illustrative outcome. The full-response probabilities are unavailable to the analyst. Whole-response tilting (38) and replay (39) are introduced generically, with no NeurIPS label or study-specific methods in their notes. Slide 39 also extends the earlier KL scale to paired response features.

The next slide (40) reuses the same diagram structure for the NeurIPS AI-assisted reviewing experiment, with area-chair review quality and recorded reviewer usefulness as the observed analysis endpoints. The [official protocol](https://neurips.cc/Conferences/2026/ai-reviewing-experiment) supplies the design context; the supplied talk bundle supplies the exploratory cohort and response-gradient analysis. The diagram generator is `scripts/make_conversation_diagrams.py`; SVG hashes and illustrative text are recorded in `figures/research/llm/conversation-diagrams.json`. Official design provenance is in `neurips-design-source.json`. No dialogue is taken from participants, no probabilities or results are invented, and no new statistical analysis was run.


## Conclusion: continual learning requires continual evaluation

Slide 43 connects controlled experimentation and learning from systems in use through a shared cycle: specify a change, assess downstream consequences, update the policy, and evaluate again. The closing sentence is “The goal is to keep learning what to change next—and whether those changes help.” Notes distinguish unknown whole-response probabilities from study-arm randomization and retain the replay and finite-policy limitations. The main deck has 43 slides plus eight backups, with a 38:20 plan.


## Raw clinical derivatives and KL-normalized AI slopes

The deck has one normalization slide, slide 21, immediately after the raw score identity. For binary delivery, it defines `J_t(g) = E sum p_u(H_u)(1-p_u(H_u)) g_u(H_u)^2` and the optional reporting scale `theta_t^g / sqrt(J_t(g))`. Small policy KL movement is approximately `epsilon^2 J_t(g)/2`, so this compares outcome slopes for the same small policy-change budget. The metric must be positive. It does not standardize the outcome or divide by a sampling standard error.

Clinical slides 30–33 and the earlier adaptive-arm results on slide 34 retain raw derivatives per unit log-odds tilt. The case-study precision finding is summarized upfront on slide 30 rather than in a separate precision slide. Scaling SBP utility by 1/10 gives 10-mmHg improvement units, separately from any direction normalization. No clinical estimates or intervals have been rescaled.

For the later response-policy setting, slide 39 gives the paired metric `J_v = (1/2) E sum [v'(phi(H,R)-phi(H,R'))]^2`. The sum is within a conversation before averaging conversations, and replays must be independent same-law draws at the actual history. AI plots 41–42 report `theta_v / sqrt(J_v)`, with numerator and metric refitted jointly in the saved bootstrap. This retains outcome units and is neither a z-score nor a finite-policy benefit estimate. The response metric is checked against the supplied report Appendix B and saved source snapshot; no models, estimates, bands, or data are changed.
