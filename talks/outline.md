# Talk outline — 31:00 rehearsal plan

**32 main slides + 14 backup slides.** The timing plan totals 31:00 (1,860 seconds), excluding Q&A. One visual mHealth introduction places chronic-illness support between clinic visits before the pJITAI learning and decision algorithms. There is no separate MRT introduction. Clinical goals and the app-opening learning reward remain distinct. Update timing is an oral point in slide 5 learning notes. The main methods sequence combines augmentation with a brief explanation of its fitted mean; the full Bellman recursion and substitution are available in backup, alongside prior choices. The separate coverage slide is omitted.

For review or download, use `_output/jitai-policy-gradients.pdf`: the complete 46-page PDF always includes pages 33–46, backups 1–14. `_output/jitai-policy-gradients-with-backup.pdf` is its compatibility alias. The separate `_output/jitai-policy-gradients-main-only.pdf` contains the 32 main pages; no appendix slides are removed from the standard export.

The broad evaluation question (7) leads to an immediate-versus-later engagement tradeoff (8), then the local paper question (9). The combined slide 10 specifies the outcome, starting time and policy change. Slide 11 gives the KL motivation for the odds tilt. Slides 12–13 derive the score identity, and slide 14 compares uniform increases with engagement-based reallocation in a separate hypothetical example. Slide 15 connects Bellman fits to the augmentation mean. Methods take 9:50. The control-gain simulation and fixed-policy application follow. The AI extension introduces response tilts, replay, and the NeurIPS design before explaining normalization on slide 30, directly before the AC review-score gradient plot on slide 31.

## Timing map

| Section | Slides | Time |
|:---|:---|---:|
| Opening | 1–2 | 1:15 |
| pJITAI algorithms and LS4L | 3–6 | 5:50 |
| The scientific question | 7–9 | 3:10 |
| Methods | 10–17 | 9:50 |
| Simulations | 18 | 1:25 |
| Case study | 19–22 | 4:20 |
| Takeaways | 23 | 0:35 |
| LLMs and AI coaching | 24–32 | 4:35 |
| **Total** | **1–32** | **31:00** |

## Headlines and pace

| Slide | Headline | Time |
|---:|:---|---:|
| 1 | Did the RL Work? Testing Local Policy Improvement in mHealth | 0:30 |
| 2 | mHealth interventions for chronic illness | 0:45 |
| 3 | pJITAI: learning and decision algorithms | 1:05 |
| 4 | LowSalt4Life: clinical goal, intervention goal, and design | 1:45 |
| 5 | Learning algorithm: hierarchical logistic regression | 1:35 |
| 6 | Decision algorithm: Thompson sampling | 1:25 |
| 7 | Did the learned policy improve engagement and health? | 0:55 |
| 8 | A prompt can help now and hurt engagement later. | 1:05 |
| 9 | Translating broad clinical question into a minimal-assumption AI question | 1:10 |
| 10 | Specify the outcome, starting time, and policy change. | 1:45 |
| 11 | Alternative motivation | 1:00 |
| 12 | The target is the slope of value at the trial policy. | 1:10 |
| 13 | Differentiating the product leaves a sum of centered actions. | 1:35 |
| 14 | Uniform increases versus reallocation by engagement | 1:05 |
| 15 | Bellman fits supply the augmentation mean | 1:45 |
| 16 | Efficiency theory guides additional precision gains | 0:35 |
| 17 | Standard cross-fitting for inference | 0:55 |
| 18 | Control gains depend on the state dynamics. | 1:25 |
| 19 | The case study evaluates the fixed-policy arm. | 1:10 |
| 20 | Engagement estimates are positive, with substantial uncertainty. | 1:15 |
| 21 | Uniformly increasing prompts gives imprecise SBP estimates. | 1:05 |
| 22 | SBP estimates depend on the direction of reallocation. | 0:50 |
| 23 | Exploratory estimates suggest lower engagement and lower SBP | 0:35 |
| 24 | The future of mHealth: AI health coaches | 0:05 |
| 25 | AI Health Coach: behavior change through guided stochastic conversation | 0:20 |
| 26 | A coaching conversation leads to a later outcome. | 0:40 |
| 27 | Stochastic responses enable inference on incremental effects through replay | 0:35 |
| 28 | A replay supplies the reference at the same history. | 0:45 |
| 29 | The NeurIPS experiment studies AI-assisted reviewing. | 0:35 |
| 30 | Normalization compares equal amounts of policy change. | 0:45 |
| 31 | Area-chair review scores: local policy gradients | 0:25 |
| 32 | Continual learning requires continual evaluation. | 0:25 |

## Rehearsal plan

Present all 32 main slides at the CSV timings for **31:00**. The opening (1–2) takes 1:15, including 45 seconds for the mHealth illustration; the pJITAI/LS4L block (3–6) takes 5:50; methods (10–17) take 9:50; and the nine-slide AI-coaching ending (24–32) takes 4:35. The uniform-versus-signed engagement example uses 1:05 on slide 14, the combined Bellman/augmentation slide uses 1:45 on slide 15, and normalization uses 0:45 on slide 30 immediately before the AC review-score plot. Keep the listed times for the retained slides rather than speeding up derivations or results. Prior choices, the full Bellman recursion, and the detailed substitution remain available for questions on pages 33, 35, and 36 (backups 1, 3, and 4). The separate coverage slide is omitted; relevant inference limitations remain in the speaker notes.

Mention the months-2/4 parameter updates and the context-dependent probabilities between updates orally with slide 5. Keep the fixed-policy scope, the fixed-weight qualification on the Bellman construction, raw-versus-normalized scales, exploratory status of the historical adaptive-arm results, and replay assumptions clear. The schedule excludes Q&A and unscripted pauses; rehearse transitions within the listed slide times.

## Backup slides

- 33: Prior choices: pooling and regularization
- 34: Hierarchical logistic learning updates a joint posterior.
- 35: The Bellman recursion predicts the remaining utility.
- 36: Plug the Bellman fits into the augmented score.
- 37: Complete-utility augmentation keeps the whole response.
- 38: Efficient controls separate local, past, and future terms.
- 39: A gradient supports a cautious first-order policy update.
- 40: Prior-engagement strata remain too uncertain for a difference claim.
- 41: Study source versions describe different endpoint priorities.
- 42: Immediate gains can be outweighed by later losses.
- 43: Eight semantic directions use fixed text contrasts.
- 44: NeurIPS directions 1–4: content and reasoning.
- 45: NeurIPS directions 5–8: detail, stance, and presentation.
- 46: Flesch reading

## Opening and source boundaries

Slide 2, “mHealth interventions for chronic illness,” gives one visual introduction before the pJITAI architecture. The approved AI-generated image depicts support outside clinic visits at home, while shopping, and outdoors. Phones and wearables can deliver reminders, guidance, or encouragement; matching the person, moment and type of support is the design goal. The image is illustrative, not patient data or evidence of clinical benefit. It is stored as `figures/research/mhealth-intro.png`, with provenance in `mhealth-intro.json`. No MRT introduction is added.

Slide 3 shows context and participant ID entering a decision algorithm, with logged actions and rewards feeding a separate learning algorithm. ID indexes personal model parameters; pooling can bring in evidence from other participants. Thompson sampling is one pJITAI algorithmic choice; RLSVI is an alternative example, not an LS4L deployment claim.

Slide 4 combines clinical and intervention goals with the complete original user-supplied study diagram. The figure is rendered unchanged from `figures/research/sources/trial_design_pJITAI_2mo.pdf`; `opening-assets.json` records its source/rendering hashes and the editable architecture SVG. The original labels urinary sodium primary and blood pressure secondary, while the later Dorsch protocol identifies two-month SBP as primary. Keep that source-version discrepancy explicit. The two-month strategy transition is within six months of follow-up.

Slide 5 gives the actual hierarchical logistic learning model, with separate population and individual feature dictionaries. Selected population interactions have no automatic individual counterpart. The logistic posterior is nonconjugate; no deployed prior family or numerical scales are asserted. Slide 6 compares both actions under the same joint posterior draw and displays the basic Thompson-sampling rule, with `p_iu` equal to the posterior probability that sending is better. The 80-of-100 example is illustrative, not observed data or an implementation draw count. A note explains that soft versions can replace the hard comparison; no specific soft implementation is claimed as deployed.

Backup 33 distinguishes participant pooling from interaction-order regularization. Higher-order terms receive stronger shrinkage, but population and individual dictionaries differ. Appendix A's Normal distributions/scales describe simulation-generating coefficients, not verified deployed priors. The months-2/4 update schedule and context-dependent probabilities between updates are mentioned orally in slide 5 learning notes, with no separate visible implementation slide. The active deck contains neither the old Gaussian model/posterior nor the calibration plot; historical assets remain documented in the README.

## Scientific question, utility, and methods

Slide 7 asks whether the learned policy improved engagement and health. Learning used a 30-minute app-opening reward; downstream clinical benefit requires its own evaluation. Slide 8's hypothetical two-decision example has a positive immediate opening contrast (40% versus 20%, +20 percentage points) and a negative later opening contrast (10% versus 40%, −30 points). Lower later receptivity is a hypothetical burden mechanism, not an LS4L finding; downstream engagement is not itself a clinical endpoint. Backup 42 derives the raw total-opening slope for `U=Y2+Y3`: the value curve is `.6-.1 expit(epsilon)`, with derivative `-.025 = +.050-.075`. The direction increases delivery odds only in state 0 and leaves responsive-state delivery at .5. First-action percentage-point contrasts and policy slopes are distinct. `scripts/make_immediate_delayed_tradeoff.py` and `figures/research/immediate-delayed-tradeoff.svg/.json` document the active example and exact enumeration of 16 positive-probability paths, among 32 binary configurations including deterministic zero-probability combinations. The older zero-immediate-effect assets remain historical and are no longer active.

Slide 9 narrows the broad clinical question to a specified local change around the trial policy. Full-history conditioning avoids a low-dimensional Markov or time-homogeneous dynamics requirement, while the stated causal, observation, randomization, moment and sampling assumptions remain necessary. The combined slide 10 specifies the utility, start and direction, defines known trial probability `p_u(H_u)` with participant index i suppressed, and shows the log-odds tilt. It leaves earlier delivery unchanged and perturbs each remaining eligible decision. Slide 11, “Alternative motivation,” relates the odds tilt to a KL penalty for departing from the trial policy. Slides 12–13 show the product-weight identity and its centered-score derivative.

Slide 14, “Uniform increases versus reallocation by engagement,” is a separate hypothetical two-decision example, with reference probability `p=.5` and total openings `U=Y2+Y3`. A balanced pre-window prior-engagement marker `S` remains fixed: +1 means previously opened, −1 means did not. At each decision, no-send/send opening probabilities are .50/.70 for +1 and .30/.10 for −1. Thus `theta = 2*.25 E[g(S)*.20 S]`: uniform increases (`g=1`) have raw derivative 0, whereas engagement-based reallocation (`g=S`) has raw derivative +.10. Both metrics are `J=.5`; signed net-dose movement is zero in the balanced toy. The mechanism has no carryover, and the fixed marker differs from the evolving prior-engagement direction in the application. All probabilities are hypothetical, not LS4L results. See `scripts/make_signed_direction_example.py` and `figures/research/signed-direction-example.json`. The original immediate-gain/later-loss story stays on slide 8, with its full value curve and −.025 slope calculation in backup 42.

Slide 15, “Bellman fits supply the augmentation mean,” combines the augmented score with the brief construction `mhat = known predictable prefix + Qhat` for fixed-weight additive utility. Bellman fitting supplies the remaining-utility mean, and the known prefix completes the fitted mean of the full utility. Backup 35 contains the full trial-policy Q/V recursion, while backup 36 shows the matched-mean substitution into the score. The predictable prefix cancels exactly for matched fits, but separately fitted full/tail regressions need not agree. Known assignment probabilities preserve the target under working-mean misspecification; no protection against incorrect probabilities is claimed. The case study's engagement utility has a random future denominator, so it fits complete-utility means directly and retains that denominator inside the response. C/F intuition with population definitions (slide 16) and participant cross-fitting (slide 17) follow; the full efficient-control decomposition stays in backup 38.

Slide 16 keeps the C/F intuition and adds the unestimated population terms `C_{t,k}=G_{t,k-1}^g Delta_k U_t` and `F_{t,k}=Delta_k[U_t(G_t^g-G_{t,k}^g)]`. Here `G_{t,k}^g=sum_{u=t}^k g_u(H_u)(A_u-p_u(H_u))`, and `Delta_k Z = E_p(Z|H_k,A_k=1)-E_p(Z|H_k,A_k=0)` is a trial-law conditional mean contrast. Their control corrections multiply the terms by `A_k-p_k(H_k)`; no fitted hats or additional fitting algorithm are introduced in the display. The explanation of variation continuation regression can miss moves from the bottom lede to oral notes. The full formal decomposition remains on page 38, and the slide keeps its 0:35 timing.

## Simulations and fixed-policy application

Slide 18, “Control gains depend on the state dynamics,” has three DGP panels, with n=100 and 300 within each. The figure retains the same 12 saved gain estimates and their Monte Carlo bounds. All panels use `L_{u+1}=.98 L_u+(b+kappa L_u)(A_u-.8)+eta_u` and terminal utility `U=L41+xi`, with T=40 and excursion start 21. Weak additive effects use `(b,kappa)=(.1,0)`. The C-sufficient regime increases b to .5 while kappa stays zero: treatment-induced state changes still carry forward, but later treatment contrasts do not depend on state, so true F is exactly zero. C sufficiency refers to the remaining oracle gap after tail/local augmentation in this model, not guaranteed gains from fitted corrections. The F-adds-value regime keeps b=.5 and sets kappa=−.3, so today's action changes the state governing later treatment responsiveness. The full F correction includes pre-start decisions for a fixed-start marginal target. Initial-state SD 1, state-noise SD .10, terminal measurement-noise SD 1, and 1,000 replicates per cell remain unchanged; estimators still share Q fits and participant folds within each replicate, and the source manifest and speaker notes retain these settings. This is a stylized continuous-outcome design, not an engagement-calibrated model. No new simulations were run, and finite-sample inference limitations remain in the notes.

The cohort slide 19 introduces 101 fixed-policy participants, 4,831 eligible starts, future recorded app opening, and terminal SBP improvement. It states the lack of a consistent application C/F precision benefit upfront; the application uses post-start corrections rather than the simulation's complete all-time correction. Pooled adaptive-arm inference remains outside the paper's independent-trajectory theory.

Clinical slides 20–23 retain raw derivatives per unit log-odds tilt. Dividing SBP utility by 10 expresses 10-mmHg improvement units; it does not normalize the direction. Slide 21 uses common intensification, g=1, while slide 22 shows signed reallocation. Prior-engagement point estimates are positive early (+1.08 and +1.21), and context reallocation is positive late (+.18), but every current SBP interval includes zero. Reallocation is a policy direction, not a subgroup contrast.

Slide 23, “Exploratory estimates suggest lower engagement and lower SBP,” pairs earlier adaptive-arm logged-policy-amplification app-opening derivatives of −0.125 [−0.238, −0.011] and −0.083 [−0.147, −0.018] with SBP-improvement derivatives of +17.189 [4.560, 29.818] and +11.356 [1.956, 20.755], for months 3–4 and 5–6 respectively. Positive SBP improvement means lower final SBP, so the engagement and clinical estimates point in different directions. The slide defines the clipped amplification direction around reference probability .8, increasing odds above .8 and decreasing them below .8. The earlier SBP adjustment remains explicit; the descriptive-interval caveat about omitted pooled-learning dependence is retained in speaker notes for oral discussion. These historical exploratory results are separate from the current fixed-policy analysis and do not establish observed BP reductions or arm-versus-control efficacy.

## AI-coaching extension and conclusion

Slides 24–32 cover the navy future-extension divider, Nature/Bloom motivation, illustrative coaching conversation, whole-response tilt, independent same-history replay, NeurIPS reviewing design, normalization using the paired KL metric, one AC review-score gradient plot, and continual learning and evaluation. The generic introduction contains no NeurIPS-specific results. The official conference page supports the study-design description; the supplied bundle supports the matched cohort, replay information, measurements and response-policy analysis. Study-arm assignment and response sampling are distinct.

Slide 25 is titled “AI Health Coach: behavior change through guided stochastic conversation” and retains the Nature/Bloom source screenshots. Its timing remains 0:20.

Slide 30 introduces normalization immediately before the AC review-score plot. The general-response slope `theta_v / sqrt(J_v)` compares directions at the same small amount of policy movement. The denominator `sqrt(J_v)` is the policy-change scale, displayed with a larger, more widely spaced square root; the numerator is the downstream outcome slope. This clarification changes no estimates or intervals. For independent same-law actual/replay pairs, `J_v = (1/2) E sum [v'(phi(H,R)-phi(H,R'))]^2`, summing turns within conversations before averaging conversations. Local policy KL is approximately `epsilon^2 J_v/2`, with positive `J_v` required. This policy-movement scale is separate from outcome standardization, net-dose movement, and division by a sampling standard error. The clinical results retain raw derivatives; the AC review-score plot uses the KL-normalized scale.

The request gate is inside phi; 2,828 of 2,857 pairs are eligible. Same-law, independent replay and the stated causal/selection assumptions are required. Only actual trajectories need downstream outcomes. Slide 28 introduces replay without the normalization metric; the scale is introduced on the later normalization slide.

Slide 31, “Area-chair review scores: local policy gradients,” shows nine rows: eight unchanged Q-method, K=1, KL-normalized semantic directions and a separately evaluated original Flesch score labeled “Flesch reading.” Anchor intervals use saved `pointwise_95_low/high` columns; uncertainty language remains +.169 [.030, .309], with its interval excluding zero, while the other seven anchor intervals include zero. Flesch is +.123 [+.019, +.226], from the separate `Flesch_original_intervals.csv` pointwise normal limits (`pointwise_95_lower/upper`). No ninth semantic anchor, learned mixture, or model refit is introduced. These pointwise intervals have no multiplicity adjustment or simultaneous coverage. The original anchor bootstrap jointly refitted numerator and metric; the Flesch row retains its separately saved original plug-in limits. The unused usefulness asset includes Flesch −.017 [−.100, +.066] without returning to the main talk. Working measurements and exploratory findings do not establish isolated response-edit effects or coaching benefit.

Pages 43–45 (backups 11–13) explain the eight frozen semantic directions. On page 43, each anchor is the normalized mean of three handwritten positive-minus-negative response-embedding differences; normalize the mean once, rather than normalizing each pair difference. The response feature is the gated projection `phi_j(H,R) = I_review(H) a_j' e(R)`, and the coordinate direction is `v=e_j`. On page 44, the higher/lower poles are concrete next steps/concern alone, explicit paper-evidence references/no explicit locations, qualified/categorical conclusions, and explained/less explicit reasoning connections. On page 45, they are precise/general technical descriptions, criticism/praise, agreement/disagreement with the user's assessment, and lists or headings/continuous prose. Positive tilt means higher feature values, not automatically better review quality. The anchors are correlated working probes; correctness, useful advice, and isolated feature edits are not established by these measurements. Source copies are `figures/research/llm/neurips-sources/semantic_anchors.json` and `feature_definitions.json`; `figures/research/llm/direction-definitions.json` records provenance. All three backups have zero planned main-talk time; all numerical results remain unchanged.

Page 46 (backup 14), “Flesch reading,” defines the separate direction: `FRE = 206.835 - 1.015*(words/sentences) - 84.6*(syllables/words)`. Higher FRE means greater reading ease. Its policy feature is `phi_F = review_gate(H) * English_history_gate(H) * English_scorable_response(R) * FRE(R)/10`, with zero policy score outside applicability. Raw FRE remains missing there, rather than being assigned a measured zero. The tilt may change response-language/scorability mass and is not an isolated readability edit. The bundle identifies original preprocessing as the baseline; sensitivity variants define different measurements or targets and are not substituted. Source copies are `Flesch_original_intervals.csv` and `Flesch_original_specification.json` under `figures/research/llm/neurips-sources/`; `figures/research/llm/flesch-baseline.json` records provenance. This is a separately evaluated fixed positive direction, not a ninth anchor or a new Q-regression feature. Page 46 adds zero planned main-talk time; the main talk runs 31:00.

Slide 32 connects controlled experimentation and learning from systems in use: specify a change, assess downstream consequences, update, and evaluate again. Those settings overlap. Unknown whole-response probabilities differ from unknown study-arm assignment, and a local gradient can nominate a change without establishing finite-policy benefit. Close: “The goal is to keep learning what to change next—and whether those changes help.”
