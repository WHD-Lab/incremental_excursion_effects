# The downstream-impact talk

The current talk is **Did the RL Work? Testing Local Policy Improvement in mHealth**, subtitled **Policy improvement via future-path incremental excursion effects**. The 33-slide seminar is paced for 45–50 minutes and includes 15 backup slides, editable equations, and speaker notes. A visual introduction to mobile health support for chronic illness leads into personalized just-in-time adaptive interventions (pJITAIs): learning and decision algorithms → LowSalt4Life (LS4L) goals and design → hierarchical logistic learning → Thompson sampling, with update timing mentioned orally. Pooling and regularization details are available in backup. The remaining arc covers evaluation of engagement and health, the immediate-versus-later engagement tradeoff, the paper's local question and methods, simulations, the case study, and “The future of mHealth: AI health coaches.” The navy/maize style follows the user's supplied workshop opening PDF.

## 20-minute statistics meeting

The [short talk (PDF)](_output/jitai-policy-gradients-20min.pdf) has 19 slides. The title and three background slides take 3:00. Slide 5 connects proximal and distal causal excursion effects to a sustained future-path policy change. The methods and LowSalt4Life section finishes at 16:25, retaining the C/F equations and simulation. Slides 16–17 replace the AI-paper screenshots and earlier replay slide with a sequential health-coaching example and the exponential-tilt/replay identity. NeurIPS results and the closing follow. The rehearsal plan finishes at 19:30, with thirty seconds for pauses or transitions.

Present from the [offline slides](_output/jitai-policy-gradients-20min.html) or rehearse with the [timed notes](_output/jitai-policy-gradients-20min-speaker-notes.md). The [editable source](jitai-policy-gradients-20min.qmd) uses the same figure files and builder as the seminar. To rebuild this edition from the repository root, run `python talks/scripts/build_research_talk.py talks/jitai-policy-gradients-20min.qmd`.

## Review or present the seminar

- [Offline presentation](_output/jitai-policy-gradients.html). Use arrows or space to advance, N/S for notes, O for overview, Home/End to jump, and F for fullscreen.
- [Complete seminar PDF](_output/jitai-policy-gradients.pdf), with 48 pages in 16:9, including the appendix.
- [PDF with backup slides](_output/jitai-policy-gradients-with-backup.pdf), a compatibility alias for the same complete PDF.
- [Main-talk PDF](_output/jitai-policy-gradients-main-only.pdf), with 33 pages.
- [Speaker notes](_output/jitai-policy-gradients-speaker-notes.md) for rehearsal.
- [Seminar outline](outline.md) with section and slide timings for a rehearsal plan of 45–50 minutes.
- [Per-slide timings](timing.csv).
- [Editable seminar source](jitai-policy-gradients.qmd).

The presentation ends on page 33. Pages 34–48 contain backups 1–15. The final backup, “The regularized continuation contrast,” defines $\Delta_{t,u}^{\varepsilon}$ from slide 10.

The offline builder converts TeX equations to native MathML. HTML includes images and CSS; PDFs exclude notes. The original Quarto theme is retained for the earlier specimen, while the commands below build the current Michigan-style deck.

## Rebuild

From the repository root:

```bash
python talks/scripts/check_deck.py talks/jitai-policy-gradients.qmd
python talks/scripts/build_research_talk.py --screenshots
```

The builder needs Python with `PyYAML`, `lxml`, `playwright`, and `Pillow`, plus Pandoc and Chromium. It finds `chromium` or `chromium-browser` on PATH, then falls back to Playwright's installed Chromium (`python -m playwright install chromium`). `--html-only` skips browser/PDF rendering. The build report records slide counts, math conversion, browser errors, and potential overflow; contact sheets and per-slide PNGs support visual review. In restricted environments Chromium may require approved process permissions.

The offline HTML, complete PDF, compatibility PDF alias, separate main-only PDF, and speaker-note Markdown in `_output/` are intentional repository deliverables. Generated screenshots, contact sheets, build reports, and browser caches remain local and ignored.

To regenerate the opening assets, with PyMuPDF installed:

```bash
python talks/scripts/make_opening_figures.py
```

This creates the editable conceptual `figures/research/pjitai-architecture.svg` and renders the complete original study-design PDF as `ls4l-trial-design-original.png`, without cropping or changing its content. The source PDF is retained at `figures/research/sources/trial_design_pJITAI_2mo.pdf`; its bytes match the original study diagram supplied earlier. `figures/research/opening-assets.json` records source, rendering, and SVG hashes.

The separately generated, user-approved illustration on slide 2 is `figures/research/mhealth-intro.png`; `figures/research/mhealth-intro.json` records provenance. It depicts an illustrative person between clinic visits and is not patient data or a study result.

To regenerate result figures:

```bash
python talks/scripts/make_research_talk_figures.py
```

This reads saved aggregate CSVs only, fits no models, draws no new simulated observations, and uses no participant-level records. `figures/research/provenance.json` records sources and interpretation. The historical editable `ls4l-design.svg` is retained; the active opening uses the original supplied figure.

## Opening: mHealth and pJITAI algorithms

Slide 2, “mHealth interventions for chronic illness,” introduces support through phones and wearables between clinic visits, at home, while shopping, and outdoors. Reminders, guidance, and encouragement illustrate possible support types. Matching the person, moment, and type of support is a design goal, not an assertion of reliable reach or clinical efficacy. There is no standalone MRT introduction.

Slide 3 distinguishes a learning algorithm, which updates a model from logged experience, from a decision algorithm, which uses context and participant identity to choose an action intended to improve a reward. ID indexes participant-specific parameters rather than serving as a numeric predictor. Thompson sampling is one option; RLSVI is another possible RL approach, not a method deployed in LS4L.

Slide 4 combines the clinical goal, intervention goal, and original study design. Lower sodium intake and improved blood pressure are clinical aims; encouraging app use at grocery-store and restaurant opportunities is the intervention goal. The 30-minute app-opening reward supplies learning feedback. That reward is not assumed to be a validated surrogate for clinical benefit. The two-month strategy re-randomization occurs within six months of follow-up.

Slides 5–6 use the reported hierarchical Bayesian logistic reward model rather than the former Gaussian teaching model. Separate population and participant feature dictionaries allow shared effects and personal deviations; the interaction dictionaries differ and are not unrestricted copies of one another. The posterior is nonconjugate. Slide 6 compares send/no-send predictions under the same joint posterior draw and displays the basic Thompson-sampling rule: notification probability `p_iu` is the posterior probability that sending is better, followed by randomized delivery. The 80-of-100 posterior-draw example is illustrative, not an observed study estimate or a reported computational draw count. A note explains that soft versions can replace the hard comparison; no specific soft implementation is claimed as deployed.

Appendix page 34 separates pooling across people from shrinkage by interaction order. Higher-order interactions receive stronger regularization, while participant pooling controls how much personal coefficients can depart from shared effects. The deployed prior family and numerical scales remain unspecified: Gonzalez's Appendix A coefficient distributions describe simulation-generating parameters, not verified deployed priors. Appendix page 35 gives the hierarchical logistic likelihood/posterior expression.

Implementation timing is mentioned orally in slide 5 learning notes: parameter updates occur at months 2 and 4, while context can change notification probabilities between updates. Pooling also creates cross-participant dependence, relevant to the later evaluation scope. There is no separate implementation slide. Slides 7–9 then ask about engagement and health, illustrate an immediate gain followed by a later engagement loss, and narrow the broad question to this paper's local estimand.

The original study figure labels urinary sodium as primary and blood pressure among secondary outcomes; the later Dorsch protocol identifies two-month SBP as primary. The original labels are preserved, and the narrative does not merge endpoint hierarchies. Appendix page 42 records this source-version difference.

## Scientific sources and scope

The manuscript source is `../main.tex`, with Section 5 inlined. Scientific results use the retained October 23 application and verified October 27 simulation runs; the deck uses saved estimates without refitting models or changing manuscript files.

| Material | Source |
|:---|:---|
| LS4L study design and clinical goals | Original supplied `trial_design_pJITAI_2mo.pdf`; Dorsch et al., *American Heart Journal* 292 (2026), 107294, DOI 10.1016/j.ahj.2025.107294 |
| Hierarchical logistic learning, Thompson sampling, and priors | Gonzalez et al., *Practical considerations when designing an online learning algorithm for an app-based mHealth intervention*, arXiv:2511.08719v1, Sections 2 and 3.3, Figure 3 |
| Motivating paper simulation | `../results/simulations/future_path/tables/` |
| Structured estimator comparison | `../results/simulations/estimator_comparison/` |
| Control-gain regimes | `../results/simulations/efficiency_ladder/` |
| Current fixed-policy case study | `../results/application/pooled/paper/` |
| Earlier exploratory pJITAI results | [Frozen historical table](https://github.com/WHD-Lab/incremental_excursion_effects/blob/7a67f50774a045d541799b078f800b0c53c7bc61/application_lowsalt4life/output/lowsalt4life_table_pjitai_secondary.tex) and aggregate CSV at that commit |

The question of overall pJITAI clinical impact motivates the talk. The paper estimates a local future-path derivative around the randomized trial policy, and its application analyzes 101 fixed-policy participants and 4,831 eligible starts. Pooled adaptive-arm inference is outside the paper's independent-trajectory theory. Engagement point estimates are positive but uncertain. Current SBP estimates depend on the delivery direction, and all current SBP intervals include zero. No private-data analyses or new simulations were performed to prepare this deck.

The current figure generator reads the retained `results/` paths. Existing figure provenance records its original rendering inputs; the old aggregate files are recoverable at `7a67f507`. Repointed simulation inputs match those original values within floating-point roundoff, without refitting.

## Methods, simulations, and clinical results

Slide 8, “A prompt can help now and hurt engagement later,” gives a hypothetical two-decision burden/receptivity example. Sending versus not sending the first prompt raises opening now from 20% to 40% (+20 percentage points), but lowers later opening from 40% to 10% (−30 points). These are first-action contrasts, not policy derivatives. Later engagement is not a clinical endpoint, and no LS4L finding or blood-pressure effect is asserted. Appendix page 43 uses total openings `U=Y2+Y3`: increasing delivery odds only in state 0, with receptive-state delivery fixed at .5, gives value `.6-.1 expit(epsilon)` and raw derivative `-.025 = +.050-.075`. `scripts/make_immediate_delayed_tradeoff.py` verifies the result by exact rational enumeration of 16 positive-probability paths (32 binary configurations including deterministic zero-probability combinations). The active assets are `figures/research/immediate-delayed-tradeoff.svg` and its provenance JSON.

Slide 10 starts with the KL-penalized downstream utility and shows the optimal exponential tilt. As the tilt tends to zero, its regularized continuation contrast tends to the trial-policy difference in expected utility between sending and withholding at the same history. Slide 11 introduces a prespecified direction for changing delivery when that contrast is unknown.

Slide 12 writes tilted-policy mean utility under the trial law using a product of future treatment probability ratios. The speaker notes include an optional ten-visit example of how the weights accumulate. Slide 13 defines the derivative as the limit of the difference in mean utilities divided by the tilt, then differentiates the product to obtain the centered score sum. Slide 14, “The derivative is an overlap-weighted contrast,” weights the same send-versus-withhold contrast from slide 10 by the proposed direction and the trial overlap factor $p_u(H_u)\{1-p_u(H_u)\}$. Deterministic assignments contribute zero.

Slide 15, “Uniform increases versus reallocation by engagement,” uses a separate hypothetical example with two future decisions, reference probability `p=.5`, and total openings `U=Y2+Y3`. A balanced pre-window marker `S` is held fixed: +1 means previously opened and −1 means did not open. At each decision, no-send/send opening probabilities are .50/.70 for +1 and .30/.10 for −1, so the action contrast is `.20 S`. Uniform increases (`g=1`) cancel across marker groups, giving raw derivative 0; raising odds for +1 and lowering them for −1 (`g=S`) gives raw derivative +.10. The calculation is `theta = 2*.25 E[g(S)*.20 S]`. Both directions have policy metric `J=.5`, while the signed direction has zero net-dose movement in this balanced toy. There is no carryover, and the marker does not update within the two-decision window. The application later uses evolving prior-engagement history; this toy is not an LS4L result. `scripts/make_signed_direction_example.py` and `figures/research/signed-direction-example.json` record the specification. Slide 8 and appendix page 43 retain the separate immediate-gain/later-loss example and its slope calculation.

Slide 16, “Bellman fits supply the augmentation mean,” combines the complete-utility augmented score with a brief construction of its fitted mean. For fixed-weight additive utility, `mhat = known predictable prefix + Qhat`: Bellman fitting predicts the remaining utility, and the observed prefix supplies its known past. Appendix page 36 gives the full trial-policy Q/V recursion, and appendix page 37 gives the matched-mean substitution. The complete/tail equality requires matched fits and a predictable prefix. The application's engagement utility has a random future denominator, so that case study fits complete-utility means directly with the denominator inside the response. Known trial probabilities preserve the target under working-mean misspecification, without a claim of robustness to incorrect assignment probabilities. C/F intuition and population definitions follow on slide 17, participant cross-fitting on slide 18, and mechanism-dependent control gains on slide 19. Finite-sample inference limitations remain in the speaker notes. More fitted controls need not improve precision.

Slide 17, “Efficiency theory guides additional precision gains,” keeps the two intuitive columns and adds `C_{t,k}=G_{t,k-1}^g Delta_k U_t` and `F_{t,k}=Delta_k[U_t(G_t^g-G_{t,k}^g)]`. The partial score is `G_{t,k}^g=sum_{u=t}^k g_u(H_u)(A_u-p_u(H_u))`; `Delta_k Z` is the action-1 minus action-0 conditional mean contrast given H_k under the trial law. These are population definitions without hats; their control corrections multiply the terms by the centered action `A_k-p_k(H_k)`. The former bottom explanation about variation ordinary continuation regression can miss is now an oral note. The full efficient-control decomposition remains on appendix page 39.

Slide 19, “Control gains depend on the state dynamics,” groups the unchanged 12 saved estimates and Monte Carlo bounds into three DGP panels, with n=100 and 300 shown within each. The shared mechanism is `L_{u+1}=.98 L_u+(b+kappa L_u)(A_u-.8)+eta_u`, with terminal utility `U=L41+xi`, T=40, and excursion start 21. The regimes are weak additive `(b,kappa)=(.1,0)`, C sufficient `(.5,0)`, and F adds value `(.5,−.3)`. In the additive regimes, state carryover remains present, but later treatment contrasts are state-independent and true F is exactly zero. Increasing b enlarges the useful past-score correction. With kappa=−.3, today's action changes later treatment responsiveness through the state, allowing F to add precision. C sufficiency concerns the remaining oracle gap after tail/local augmentation; fitted gains are not guaranteed. Full F includes pre-start controls. Initial-state SD 1, state-noise SD .10, terminal measurement-noise SD 1, and 1,000 replicates per cell are unchanged; estimators still share Q fits and participant folds within each replicate, as recorded in the speaker notes and `simulation_study/output/efficiency_ladder_core_20261021_recovered/run_manifest.json`. No new simulations were run.

The case study starts on slide 20, including the finding that C/F corrections gave no consistent precision benefit. Slides 21–23 report raw local derivatives, with common intensification separated from signed reallocation. Dividing SBP utility by 10 expresses outcomes in 10-mmHg improvement units and does not normalize the policy direction. Positive signed SBP point estimates include early prior-engagement reallocation (+1.08 and +1.21) and late context reallocation (+.18); every current SBP interval includes zero. A reallocation direction is not a subgroup comparison or an arm-efficacy estimate.

Slide 24 closes the LS4L section with “Exploratory estimates suggest lower engagement and lower SBP.” Earlier pJITAI logged-policy-amplification app-opening derivatives are −0.125 [−0.238, −0.011] and −0.083 [−0.147, −0.018] in months 3–4 and 5–6, respectively. Alongside them, SBP-improvement derivatives are +17.189 [4.560, 29.818] and +11.356 [1.956, 20.755]. Positive SBP improvement means lower final SBP, so the estimated engagement and clinical directions differ. The slide preserves the earlier SBP adjustment and raw units. It defines the clipped logged-policy amplification direction and explains increasing odds above the reference probability .8 and decreasing them below .8. The descriptive-interval caveat about omitted pooled-learning dependence remains in speaker notes for oral discussion. These historical exploratory results are separate from the current fixed-policy analysis and do not establish observed mmHg reductions or a validated adaptive-arm clinical benefit.

## LLMs and AI coaching

The nine-slide extension, slides 25–33, closes the main seminar. After the navy future-direction divider, slide 26, “AI Health Coach: behavior change through guided stochastic conversation,” shows authentic source-page screenshots for Heydari et al., *The anatomy of a personal health agent* (*Nature*, 2026; includes Maxwell A. Xu), and Jörke et al., *Bloom: Designing for LLM-Augmented Behavior Change Interactions* (arXiv:2510.05449; includes Emma Brunskill). Exact URLs, capture types, and hashes are in `figures/research/llm/provenance.json`.

Slides 27–29 introduce an illustrative coaching conversation, whole-response tilting, and independent same-history replay generically. Full-response probabilities may be unavailable to the analyst; the conditional response law still exists. Valid replay must match the effective history and generation law and satisfy the stated independence assumptions. Only actual trajectories have downstream outcomes.

Slide 30 then introduces AI-assisted reviewing: the [official NeurIPS protocol](https://neurips.cc/Conferences/2026/ai-reviewing-experiment) supplies the study-design context, while the supplied bundle supplies the exploratory cohort, replay information, measurements, and gradient analysis. There are 422 matched conversations in 345 area-chair groups; 2,828 of 2,857 actual/replay pairs meet the fixed review-request gate. Study-arm assignment is distinct from response sampling. Illustrative dialogue and diagram provenance are in `conversation-diagrams.json`; the official design source is recorded in `neurips-design-source.json`.

Slide 31 introduces normalization immediately before the AC review-score plot. The general-response slope `theta_v / sqrt(J_v)` compares directions at the same small amount of policy movement. The denominator `sqrt(J_v)` is the policy-change scale, displayed with a larger, more widely spaced square root; the numerator is the downstream outcome slope. This clarification changes no estimates or intervals. For independent same-law actual/replay pairs, `J_v = (1/2) E sum [v'(phi(H,R)-phi(H,R'))]^2`, summing turns within conversations before averaging conversations. Local policy KL is approximately `epsilon^2 J_v/2`, with positive `J_v` required. This policy-movement scale is separate from outcome standardization, net-dose movement, and division by a sampling standard error. The clinical results retain raw derivatives; the AC review-score plot uses the KL-normalized scale.

Slide 32, “Area-chair review scores: local policy gradients,” shows nine rows: the eight unchanged Q-method, K=1, KL-normalized semantic directions plus the separately evaluated original score labeled “Flesch reading”. The anchor intervals use saved pointwise 95% normal limits in `pointwise_95_low` and `pointwise_95_high`. Uncertainty language remains +.169 [.030, .309], with its pointwise interval excluding zero; the other seven anchor intervals include zero. The “Flesch reading” row is +.123 [+.019, +.226], taken from `Flesch_original_intervals.csv` using its separate `pointwise_95_lower/upper` columns. Those original plug-in normal limits are retained rather than refitted. All displayed intervals are pointwise, without multiplicity adjustment or simultaneous coverage; the oral caveat remains in the notes. The saved anchor bootstrap jointly refitted numerator and metric. No ninth anchor, learned mixture, or new outcome-model fit is introduced. `scripts/make_neurips_gradient_figures.py` reads saved aggregates; `gradient-figures.json` and `flesch-baseline.json` record sources and interpretation. The unused usefulness asset also includes the separate “Flesch reading” row, −.017 [−.100, +.066], and remains outside the main talk. Selected sources are in `figures/research/llm/neurips-sources/`; the uploaded archive remains outside the repository. These exploratory findings do not establish finite-policy improvement or transfer to coaching.

Appendix pages 44–46 explain the eight semantic response directions without changing the main slides or results. Appendix page 44 constructs each fixed anchor from three handwritten positive/negative response-text pairs: average the three embedding differences, then normalize that mean once. The gated response projection is `phi_j(H,R) = I_review(H) a_j' e(R)`, and a plotted coordinate uses `v=e_j`. Appendix page 45 defines actionability (concrete next steps versus concern alone), evidence grounding (explicit paper/evidence references versus no explicit locations), uncertainty language (qualified versus categorical conclusions), and explicit reasoning (explained connections versus less explicit connections). Appendix page 46 defines technical specificity (precise technical details versus general descriptions), criticism versus praise, agreement versus disagreement with the user's assessment, and list organization versus continuous prose. A positive tilt favors higher feature values; it does not automatically mean a better review. These are correlated working probes rather than validated quality scores or isolated edits. The copied `semantic_anchors.json` and `feature_definitions.json` are in `figures/research/llm/neurips-sources/`, with definition provenance in `figures/research/llm/direction-definitions.json`. No source analysis, estimates, or intervals are recomputed.

Page 47 (backup 14), “Flesch reading,” defines `FRE = 206.835 - 1.015*(words/sentences) - 84.6*(syllables/words)`, with higher values indicating greater reading ease. The policy feature is `phi_F = review_gate(H) * English_history_gate(H) * English_scorable_response(R) * FRE(R)/10`, using the original preprocessing baseline specified in the bundle. Outside applicability the policy feature is zero, while raw FRE is missing rather than recorded as a measured zero. This zero extension can change language/scorability weighting as well as readability; it is not an isolated text-edit effect. Sensitivity variants change the measurement or policy target and do not substitute for the original baseline. The copied `Flesch_original_intervals.csv` and `Flesch_original_specification.json` are in `figures/research/llm/neurips-sources/`; `figures/research/llm/flesch-baseline.json` records provenance. Flesch stays separate from the eight-anchor feature dictionary and is not added to the working outcome regression.

Slide 33 closes with “Continual learning requires continual evaluation”: specify a change, assess downstream consequences, update, and evaluate again. Notes preserve replay assumptions and distinguish unknown whole-response probabilities from study-arm randomization. The closing sentence is “The goal is to keep learning what to change next—and whether those changes help.”

## Historical assets and design references

The earlier zero-immediate-effect, positive-later-benefit example (`zero-immediate-future.*` and `scripts/make_delayed_benefit_example.py`) remains for provenance and is no longer active in the main or backup slides.

The former Gaussian linear reward model, conjugate-normal posterior formulas, analytic `linear-ts.*` plot and `scripts/make_linear_ts_figure.py` are retained as historical teaching assets. They are not referenced by the active main or backup slides. The unchanged user-supplied Gonzalez calibration image and `gonzalez-calibration.json` also remain for provenance, but the calibration slide is no longer in this deck. That diagnostic compares observed sending with intended-probability bins; it is not a treatment-effect coverage plot.

`specimen.qmd`, `preview.html`, `theme/print-tech.scss`, and `skill/print-tech-talk/` preserve the earlier warm-paper style reference. The active talk uses `theme/michigan-talk.css`; `_quarto.yml` retains the specimen workflow. General JITAI/MRT background sources and old `figures/PLACEHOLDER-*.png` assets remain in the repository for provenance, without reinstating those removed slides or treating placeholders as results.
