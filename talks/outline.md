# Talk outline — 47:30 rehearsal plan

**34 main slides + 15 backup slides.** The seminar takes 47:30 (2,850 seconds) before Q&A. The methods section includes a worked comparison of product weights, the local derivative and its overlap-weighted representation, and an example that uses the representation to compare candidate policies.

The [full PDF](_output/jitai-policy-gradients.pdf) includes the 34 main slides and backups 1–15 on pages 35–49. The [main-only PDF](_output/jitai-policy-gradients-main-only.pdf) contains the 34 presentation slides.

The opening uses LowSalt4Life to distinguish the reward a policy learned from the downstream engagement and health outcomes of interest. Slides 9–15 trace a policy question from a KL-penalized objective through a prespecified direction to a local effect the trial can estimate. The remaining methods slides cover augmentation, efficiency and inference before the simulation, clinical results and AI-coaching extension.

## Timing map

| Section | Slides | Time |
|:---|:---|---:|
| Opening | 1–2 | 1:20 |
| pJITAI algorithms and LS4L | 3–6 | 6:10 |
| The scientific question | 7–9 | 3:40 |
| Methods | 10–19 | 18:25 |
| Simulations | 20 | 2:25 |
| Case study | 21–24 | 6:00 |
| Takeaways | 25 | 1:05 |
| LLMs and AI coaching | 26–34 | 8:25 |
| **Total** | **1–34** | **47:30** |

## Headlines and pace

| Slide | Headline | Time |
|---:|:---|---:|
| 1 | Did the RL Work? Testing Local Policy Improvement in mHealth | 0:30 |
| 2 | mHealth interventions for chronic illness | 0:50 |
| 3 | pJITAI: learning and decision algorithms | 1:10 |
| 4 | LowSalt4Life: clinical goal, intervention goal, and design | 1:45 |
| 5 | Learning algorithm: hierarchical logistic regression | 1:45 |
| 6 | Decision algorithm: Thompson sampling | 1:30 |
| 7 | Did the learned policy improve engagement and health? | 0:45 |
| 8 | A prompt can help now and hurt engagement later. | 1:40 |
| 9 | Translating broad clinical question into a minimal-assumption policy improvement question | 1:15 |
| 10 | What would a better policy do? | 2:10 |
| 11 | Replace unknown treatment effect Δ with known directions *g* | 1:30 |
| 12 | Expected utility under the tilted policy | 2:00 |
| 13 | We target the derivative at the trial policy | 2:00 |
| 14 | The derivative is an overlap-weighted contrast | 2:00 |
| 15 | Uniform increases versus reallocation by engagement | 1:50 |
| 16 | Augmenting the score with a fitted outcome mean | 1:40 |
| 17 | Fitting the remaining utility backward | 1:40 |
| 18 | Efficiency theory guides additional precision gains | 2:05 |
| 19 | Standard cross-fitting for inference | 1:30 |
| 20 | Control gains depend on the state dynamics. | 2:25 |
| 21 | The case study evaluates the fixed-policy arm. | 1:35 |
| 22 | Engagement estimates are positive, with substantial uncertainty. | 1:45 |
| 23 | Uniformly increasing prompts gives imprecise SBP estimates. | 1:25 |
| 24 | SBP estimates depend on the direction of reallocation. | 1:15 |
| 25 | Exploratory estimates suggest lower engagement and lower SBP | 1:05 |
| 26 | The future of mHealth: AI health coaches | 0:10 |
| 27 | AI Health Coach: behavior change through guided stochastic conversation | 0:35 |
| 28 | A coaching conversation leads to a later outcome. | 1:00 |
| 29 | Stochastic responses enable inference on incremental effects through replay | 1:00 |
| 30 | A replay supplies the reference at the same history. | 1:20 |
| 31 | The NeurIPS experiment studies AI-assisted reviewing. | 1:10 |
| 32 | Normalization compares equal amounts of policy change. | 1:20 |
| 33 | Area-chair review scores: local policy gradients | 1:05 |
| 34 | Continual learning requires continual evaluation. | 0:45 |

## Rehearsal plan

Use the two-decision example on slide 8 to work out the gain in immediate opening and the loss at the later visit. On slide 12, ask which of two equally likely trial paths gets more weight after increasing the send probability from 0.5 to 0.6. On slides 13–14, take the difference quotient at zero, then condition one centered action on its history to recover the downstream contrast. On slide 15, let the audience predict the signs under a uniform tilt and under reallocation before working out the two slopes.

In the second half, compare the two additive simulation panels before introducing state-dependent treatment response. In the application, read one point and interval aloud for engagement and one for blood pressure. In the AI extension, trace the actual and replayed responses at a shared history, then interpret one gradient on the KL-normalized scale. These calculations and transitions are included in the slide timings. On slide 17, work back through the last two decisions and distinguish predicted remaining utility from utility already observed. The population Bellman recursion and its substitution into the augmented score are available for discussion on pages 37–38.

## Backup slides

- 35: Prior choices: pooling and regularization
- 36: Hierarchical logistic learning updates a joint posterior.
- 37: The Bellman recursion predicts the remaining utility.
- 38: Plug the Bellman fits into the augmented score.
- 39: Complete-utility augmentation keeps the whole response.
- 40: Efficient controls separate local, past, and future terms.
- 41: A gradient supports a cautious first-order policy update.
- 42: Prior-engagement strata remain too uncertain for a difference claim.
- 43: Study source versions describe different endpoint priorities.
- 44: Immediate gains can be outweighed by later losses.
- 45: Eight semantic directions use fixed text contrasts.
- 46: NeurIPS directions 1–4: content and reasoning.
- 47: NeurIPS directions 5–8: detail, stance, and presentation.
- 48: Flesch reading
- 49: The regularized continuation contrast

## Opening and source boundaries

Slide 2, “mHealth interventions for chronic illness,” gives one visual introduction before the pJITAI architecture. The approved AI-generated image depicts support outside clinic visits at home, while shopping, and outdoors. Phones and wearables can deliver reminders, guidance, or encouragement; matching the person, moment and type of support is the design goal. The image is illustrative, not patient data or evidence of clinical benefit. It is stored as `figures/research/mhealth-intro.png`, with provenance in `mhealth-intro.json`. No MRT introduction is added.

Slide 3 shows context and participant ID entering a decision algorithm, with logged actions and rewards feeding a separate learning algorithm. ID indexes personal model parameters; pooling can bring in evidence from other participants. Thompson sampling is one pJITAI algorithmic choice; RLSVI is an alternative example, not an LS4L deployment claim.

Slide 4 combines clinical and intervention goals with the complete original user-supplied study diagram. The figure is rendered unchanged from `figures/research/sources/trial_design_pJITAI_2mo.pdf`; `opening-assets.json` records its source/rendering hashes and the editable architecture SVG. The original labels urinary sodium primary and blood pressure secondary, while the later Dorsch protocol identifies two-month SBP as primary. Keep that source-version discrepancy explicit. The two-month strategy transition is within six months of follow-up.

Slide 5 gives the actual hierarchical logistic learning model, with separate population and individual feature dictionaries. Selected population interactions have no automatic individual counterpart. The logistic posterior is nonconjugate; no deployed prior family or numerical scales are asserted. Slide 6 compares both actions under the same joint posterior draw and displays the basic Thompson-sampling rule, with `p_iu` equal to the posterior probability that sending is better. The 80-of-100 example is illustrative, not observed data or an implementation draw count. A note explains that soft versions can replace the hard comparison; no specific soft implementation is claimed as deployed.

Backup 35 distinguishes participant pooling from interaction-order regularization. Higher-order terms receive stronger shrinkage, but population and individual dictionaries differ. Appendix A's Normal distributions/scales describe simulation-generating coefficients, not verified deployed priors. The months-2/4 update schedule and context-dependent probabilities between updates are mentioned orally in slide 5 learning notes, with no separate visible implementation slide. The active deck contains neither the old Gaussian model/posterior nor the calibration plot; historical assets remain documented in the README.

## Scientific question, utility, and methods

Slide 7 asks whether the learned policy improved engagement and health. Learning used a 30-minute app-opening reward; downstream clinical benefit requires its own evaluation. Slide 8's hypothetical two-decision example has a positive immediate opening contrast (40% versus 20%, +20 percentage points) and a negative later opening contrast (10% versus 40%, −30 points). Lower later receptivity is a hypothetical burden mechanism, not an LS4L finding; downstream engagement is not itself a clinical endpoint. Backup 44 derives the raw total-opening slope for `U=Y2+Y3`: the value curve is `.6-.1 expit(epsilon)`, with derivative `-.025 = +.050-.075`. The direction increases delivery odds only in state 0 and leaves responsive-state delivery at .5. First-action percentage-point contrasts and policy slopes are distinct. `scripts/make_immediate_delayed_tradeoff.py` and `figures/research/immediate-delayed-tradeoff.svg/.json` document the active example and exact enumeration of 16 positive-probability paths, among 32 binary configurations including deterministic zero-probability combinations. The older zero-immediate-effect assets remain historical and are no longer active.

Slide 9 narrows the evaluation to a specified local change around the trial policy. Full-history conditioning allows past actions and responses to affect future outcomes. On slide 10, maximize expected downstream utility with a KL penalty for departing from the trial. The optimal send odds acquire the factor $\exp\{\varepsilon\Delta_{t,u}^{\varepsilon}(h)\}$. As the tilt shrinks to zero, its continuation contrast approaches the difference in mean utility between sending and withholding at this history, followed by the trial policy. This difference is unknown. Slide 11 substitutes a known direction $g$ for the unknown treatment effect. The speaker notes give dosage and reallocation examples.

Slide 12 reweights each realized action to express tilted-policy value under the trial. The speaker notes give an optional ten-visit example to illustrate how the ratios accumulate. Slide 13 expresses the derivative as the limit of the difference in expected utility divided by the tilt. Differentiating the product at zero gives the centered score sum. Slide 14 conditions each contribution to the utility-weighted score on its history. Its conditional mean equals $g_u(h)p_u(h)\{1-p_u(h)\}\Delta_{t,u}(h)$, bringing back the trial-policy continuation contrast from slide 10. The overlap weight vanishes at deterministic decisions and peaks at an equal chance of either action.

Slide 15, “Uniform increases versus reallocation by engagement,” is a separate hypothetical two-decision example, with reference probability `p=.5` and total openings `U=Y2+Y3`. A balanced pre-window prior-engagement marker `S` remains fixed: +1 means previously opened, −1 means did not. At each decision, no-send/send opening probabilities are .50/.70 for +1 and .30/.10 for −1. Thus `theta = 2*.25 E[g(S)*.20 S]`: uniform increases (`g=1`) have raw derivative 0, whereas engagement-based reallocation (`g=S`) has raw derivative +.10. Both metrics are `J=.5`; signed net-dose movement is zero in the balanced toy. The mechanism has no carryover, and the fixed marker differs from the evolving prior-engagement direction in the application. All probabilities are hypothetical, not LS4L results. See `scripts/make_signed_direction_example.py` and `figures/research/signed-direction-example.json`. The original immediate-gain/later-loss story stays on slide 8, with its full value curve and −.025 slope calculation in backup 44.

Slide 16, “Augmenting the score with a fitted outcome mean,” shows how the complete-utility regression supplies both the residual correction and the modeled action contrast. Known trial probabilities preserve the target under a misspecified working mean. The case study fits its engagement mean directly because the denominator counts future observed opportunities.

Slide 17, “Fitting the remaining utility backward,” constructs the fitted mean for fixed-weight additive utility. Start the continuation value at zero, regress the next weighted response plus fitted remaining utility on history and action, and average the action predictions with the trial probabilities. Add known past utility to the fitted remaining utility to recover the complete-utility mean. This fit supplies the action contrast used by the past-score control. The future-score control also requires predicting utility multiplied by the remaining policy score. Pages 37–38 give the population recursion and the matched-fit substitution.

Slide 18 keeps the C/F intuition and adds the unestimated population terms `C_{t,k}=G_{t,k-1}^g Delta_k U_t` and `F_{t,k}=Delta_k[U_t(G_t^g-G_{t,k}^g)]`. Here `G_{t,k}^g=sum_{u=t}^k g_u(H_u)(A_u-p_u(H_u))`, and `Delta_k Z = E_p(Z|H_k,A_k=1)-E_p(Z|H_k,A_k=0)` is a trial-law conditional mean contrast. Their control corrections multiply the terms by `A_k-p_k(H_k)`; no fitted hats or additional fitting algorithm are introduced in the display. The full formal decomposition remains on page 40 for technical questions.

## Simulations and fixed-policy application

Slide 20, “Control gains depend on the state dynamics,” has three DGP panels, with n=100 and 300 within each. The figure retains the same 12 saved gain estimates and their Monte Carlo bounds. All panels use `L_{u+1}=.98 L_u+(b+kappa L_u)(A_u-.8)+eta_u` and terminal utility `U=L41+xi`, with T=40 and excursion start 21. Weak additive effects use `(b,kappa)=(.1,0)`. The C-sufficient regime increases b to .5 while kappa stays zero: treatment-induced state changes still carry forward, but later treatment contrasts do not depend on state, so true F is exactly zero. C sufficiency refers to the remaining oracle gap after tail/local augmentation in this model, not guaranteed gains from fitted corrections. The F-adds-value regime keeps b=.5 and sets kappa=−.3, so today's action changes the state governing later treatment responsiveness. The full F correction includes pre-start decisions for a fixed-start marginal target. Initial-state SD 1, state-noise SD .10, terminal measurement-noise SD 1, and 1,000 replicates per cell remain unchanged; estimators still share Q fits and participant folds within each replicate, and the source manifest and speaker notes retain these settings. This is a stylized continuous-outcome design, not an engagement-calibrated model. No new simulations were run, and finite-sample inference limitations remain in the notes.

The cohort slide 21 introduces 101 fixed-policy participants, 4,831 eligible starts, future recorded app opening, and terminal SBP improvement. It states the lack of a consistent application C/F precision benefit upfront; the application uses post-start corrections rather than the simulation's complete all-time correction. Pooled adaptive-arm inference remains outside the paper's independent-trajectory theory.

Clinical slides 22–25 retain raw derivatives per unit log-odds tilt. Dividing SBP utility by 10 expresses 10-mmHg improvement units; it does not normalize the direction. Slide 23 uses common intensification, g=1, while slide 24 shows signed reallocation. Prior-engagement point estimates are positive early (+1.08 and +1.21), and context reallocation is positive late (+.18), but every current SBP interval includes zero. Reallocation is a policy direction, not a subgroup contrast.

Slide 25, “Exploratory estimates suggest lower engagement and lower SBP,” pairs earlier adaptive-arm logged-policy-amplification app-opening derivatives of −0.125 [−0.238, −0.011] and −0.083 [−0.147, −0.018] with SBP-improvement derivatives of +17.189 [4.560, 29.818] and +11.356 [1.956, 20.755], for months 3–4 and 5–6 respectively. Positive SBP improvement means lower final SBP, so the engagement and clinical estimates point in different directions. The slide defines the clipped amplification direction around reference probability .8, increasing odds above .8 and decreasing them below .8. The earlier SBP adjustment remains explicit; the descriptive-interval caveat about omitted pooled-learning dependence is retained in speaker notes for oral discussion. These historical exploratory results are separate from the current fixed-policy analysis and do not establish observed BP reductions or arm-versus-control efficacy.

## AI-coaching extension and conclusion

Slides 26–34 cover the navy future-extension divider, Nature/Bloom motivation, illustrative coaching conversation, whole-response tilt, independent same-history replay, NeurIPS reviewing design, normalization using the paired KL metric, one AC review-score gradient plot, and continual learning and evaluation. The generic introduction contains no NeurIPS-specific results. The official conference page supports the study-design description; the supplied bundle supports the matched cohort, replay information, measurements and response-policy analysis. Study-arm assignment and response sampling are distinct.

Slide 27 is titled “AI Health Coach: behavior change through guided stochastic conversation” and retains the Nature/Bloom source screenshots. Use 0:35 to introduce the question of how a change to a response could affect later choices.

Slide 32 introduces normalization immediately before the AC review-score plot. The general-response slope `theta_v / sqrt(J_v)` compares directions at the same small amount of policy movement. The denominator `sqrt(J_v)` is the policy-change scale, displayed with a larger, more widely spaced square root; the numerator is the downstream outcome slope. This clarification changes no estimates or intervals. For independent same-law actual/replay pairs, `J_v = (1/2) E sum [v'(phi(H,R)-phi(H,R'))]^2`, summing turns within conversations before averaging conversations. Local policy KL is approximately `epsilon^2 J_v/2`, with positive `J_v` required. This policy-movement scale is separate from outcome standardization, net-dose movement, and division by a sampling standard error. The clinical results retain raw derivatives; the AC review-score plot uses the KL-normalized scale.

The request gate is inside phi; 2,828 of 2,857 pairs are eligible. Same-law, independent replay and the stated causal/selection assumptions are required. Only actual trajectories need downstream outcomes. Slide 30 introduces replay without the normalization metric; the scale is introduced on the later normalization slide.

Slide 33, “Area-chair review scores: local policy gradients,” shows nine rows: eight unchanged Q-method, K=1, KL-normalized semantic directions and a separately evaluated original Flesch score labeled “Flesch reading.” Anchor intervals use saved `pointwise_95_low/high` columns; uncertainty language remains +.169 [.030, .309], with its interval excluding zero, while the other seven anchor intervals include zero. Flesch is +.123 [+.019, +.226], from the separate `Flesch_original_intervals.csv` pointwise normal limits (`pointwise_95_lower/upper`). No ninth semantic anchor, learned mixture, or model refit is introduced. These pointwise intervals have no multiplicity adjustment or simultaneous coverage. The original anchor bootstrap jointly refitted numerator and metric; the Flesch row retains its separately saved original plug-in limits. The unused usefulness asset includes Flesch −.017 [−.100, +.066] without returning to the main talk. Working measurements and exploratory findings do not establish isolated response-edit effects or coaching benefit.

Pages 45–47 (backups 11–13) explain the eight frozen semantic directions. On page 45, each anchor is the normalized mean of three handwritten positive-minus-negative response-embedding differences; normalize the mean once, rather than normalizing each pair difference. The response feature is the gated projection `phi_j(H,R) = I_review(H) a_j' e(R)`, and the coordinate direction is `v=e_j`. On page 46, the higher/lower poles are concrete next steps/concern alone, explicit paper-evidence references/no explicit locations, qualified/categorical conclusions, and explained/less explicit reasoning connections. On page 47, they are precise/general technical descriptions, criticism/praise, agreement/disagreement with the user's assessment, and lists or headings/continuous prose. Positive tilt means higher feature values, not automatically better review quality. The anchors are correlated working probes; correctness, useful advice, and isolated feature edits are not established by these measurements. Source copies are `figures/research/llm/neurips-sources/semantic_anchors.json` and `feature_definitions.json`; `figures/research/llm/direction-definitions.json` records provenance. All three backups have zero planned main-talk time; all numerical results remain unchanged.

Page 48 (backup 14), “Flesch reading,” defines the separate direction: `FRE = 206.835 - 1.015*(words/sentences) - 84.6*(syllables/words)`. Higher FRE means greater reading ease. Its policy feature is `phi_F = review_gate(H) * English_history_gate(H) * English_scorable_response(R) * FRE(R)/10`, with zero policy score outside applicability. Raw FRE remains missing there, rather than being assigned a measured zero. The tilt may change response-language/scorability mass and is not an isolated readability edit. The bundle identifies original preprocessing as the baseline; sensitivity variants define different measurements or targets and are not substituted. Source copies are `Flesch_original_intervals.csv` and `Flesch_original_specification.json` under `figures/research/llm/neurips-sources/`; `figures/research/llm/flesch-baseline.json` records provenance. This is a separately evaluated fixed positive direction, not a ninth anchor or a new Q-regression feature. Page 48 adds zero planned main-talk time; the main talk runs 47:30.

Slide 34 connects controlled experimentation and learning from systems in use: specify a change, assess downstream consequences, update, and evaluate again. Those settings overlap. Unknown whole-response probabilities differ from unknown study-arm assignment, and a local gradient can nominate a change without establishing finite-policy benefit. Close: “The goal is to keep learning what to change next—and whether those changes help.”
