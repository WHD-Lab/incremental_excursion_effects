# Talk outline — 32:40 full version

**35 main slides + 8 backup slides.** The timing plan totals 32:40 (1,960 seconds), excluding Q&A. The opening starts directly with pJITAI learning and decision algorithms; there is no separate general JITAI/MRT introduction or Gaussian teaching-model block. Clinical goals and the app-opening learning reward remain distinct. Update timing is an oral point in slide 4 learning notes, with no standalone batch-implementation slide.

The broad evaluation question (7) leads to an immediate-versus-later engagement tradeoff (8), then the local paper question (9). The combined slide 10 specifies the outcome, starting time and policy change, including the known trial probabilities and log-odds tilt. Methods take 10:50, including normalization after the raw score identity. Simulations and the fixed-policy application follow, and the generic conversation → tilt → replay → NeurIPS sequence ends in a continual-evaluation conclusion.

## Timing map

| Section | Slides | Time |
|:---|:---|---:|
| Opening | 1 | 0:30 |
| pJITAI algorithms and LS4L | 2–6 | 7:05 |
| The scientific question | 7–9 | 3:10 |
| Methods | 10–19 | 10:50 |
| Simulations | 20–21 | 1:55 |
| Case study | 22–25 | 4:20 |
| Takeaways | 26 | 0:35 |
| LLMs and AI coaching | 27–35 | 4:15 |
| **Total** | **1–35** | **32:40** |

## Headlines and pace

| Slide | Headline | Time |
|---:|:---|---:|
| 1 | Did the RL Work? Testing Local Policy Improvement in mHealth | 0:30 |
| 2 | pJITAI: learning and decision algorithms | 1:05 |
| 3 | LowSalt4Life: clinical goal, intervention goal, and design | 1:45 |
| 4 | Learning algorithm: hierarchical logistic regression | 1:35 |
| 5 | Decision algorithm: Thompson sampling | 1:25 |
| 6 | Prior choices: pooling and regularization | 1:15 |
| 7 | Did the learned policy improve engagement and health? | 0:55 |
| 8 | A prompt can help now and hurt engagement later. | 1:05 |
| 9 | Translating broad clinical question into a minimal-assumption AI question | 1:10 |
| 10 | Specify the outcome, starting time, and policy change. | 1:45 |
| 11 | The target is the slope of value at the trial policy. | 1:10 |
| 12 | Differentiating the product leaves a sum of centered actions. | 1:35 |
| 13 | Normalization compares equal amounts of policy change. | 0:45 |
| 14 | Each decision can affect the rest of the trajectory. | 0:40 |
| 15 | A mean model augments the randomized score. | 1:10 |
| 16 | The Bellman recursion predicts the remaining utility. | 1:15 |
| 17 | Plug the Bellman fits into the augmented score. | 1:00 |
| 18 | Predicting utility can leave precision unused. | 0:35 |
| 19 | Fit on other participants, then quantify uncertainty. | 0:55 |
| 20 | The value of extra controls depends on the mechanism. | 1:25 |
| 21 | Better precision still requires a coverage check. | 0:30 |
| 22 | The case study evaluates the fixed-policy arm. | 1:10 |
| 23 | Engagement estimates are positive, with substantial uncertainty. | 1:15 |
| 24 | Uniformly increasing prompts gives imprecise SBP estimates. | 1:05 |
| 25 | SBP estimates depend on the direction of reallocation. | 0:50 |
| 26 | Preliminary signals point to the potential of pJITAIs. | 0:35 |
| 27 | Extension to AI coaching | 0:05 |
| 28 | AI coaching makes the downstream question richer. | 0:20 |
| 29 | A coaching conversation leads to a later outcome. | 0:40 |
| 30 | Tilt whole responses toward a named behavior. | 0:35 |
| 31 | A replay supplies the reference at the same history. | 0:45 |
| 32 | The NeurIPS experiment studies AI-assisted reviewing. | 0:35 |
| 33 | Review-quality estimates vary across response directions. | 0:25 |
| 34 | Usefulness estimates show a different directional pattern. | 0:25 |
| 35 | Continual learning requires continual evaluation. | 0:25 |

## Exactly 30 minutes

Present all 35 main slides. Keep opening slides 2–6 and combined slide 10 at their full timings, including the oral update-timing point in slide 4. Shorten the later detail slides as follows; all other timings stay unchanged.

| Slide | Full | 30-minute pace | Saving |
|---:|---:|---:|---:|
| 11 | 1:10 | 1:00 | 0:10 |
| 12 | 1:35 | 1:10 | 0:25 |
| 15 | 1:10 | 1:00 | 0:10 |
| 16 | 1:15 | 1:00 | 0:15 |
| 17 | 1:00 | 0:50 | 0:10 |
| 19 | 0:55 | 0:45 | 0:10 |
| 20 | 1:25 | 1:05 | 0:20 |
| 22 | 1:10 | 1:00 | 0:10 |
| 23 | 1:15 | 1:00 | 0:15 |
| 24 | 1:05 | 0:55 | 0:10 |
| 25 | 0:50 | 0:40 | 0:10 |
| 31 | 0:45 | 0:40 | 0:05 |
| 32 | 0:35 | 0:30 | 0:05 |
| 34 | 0:25 | 0:20 | 0:05 |

These detail cuts save 2:40 (160 seconds), giving **30:00** without omitting a main slide. Preserve the immediate-versus-later tradeoff, known-randomization assumptions, raw-versus-normalized scale distinction, outcome uncertainty, and replay assumptions while shortening derivations and numerical commentary.

## Full rehearsal plan

Use all 35 main slides at the CSV timings for **32:40**. The pJITAI/LS4L opening (2–6) takes 7:05; methods (10–19) take 10:50; the nine-slide AI-coaching ending (27–35) takes 4:15. The combined specification/tilt slide 10 takes 1:45, saving 30 seconds against the former two-slide sequence. Mention the months-2/4 parameter updates and the context-dependent probabilities between updates orally with slide 4. These are rehearsal targets, excluding Q&A and unscripted audience pauses.

## Backup slides

- 36: Hierarchical logistic learning updates a joint posterior.
- 37: Complete-utility augmentation keeps the whole response.
- 38: Efficient controls separate local, past, and future terms.
- 39: A gradient supports a cautious first-order policy update.
- 40: Prior-engagement strata remain too uncertain for a difference claim.
- 41: Study source versions describe different endpoint priorities.
- 42: The claims trace to the paper and shared aggregate results.
- 43: Immediate gains can be outweighed by later losses.

## Opening and source boundaries

Slide 2 shows context and participant ID entering a decision algorithm, with logged actions and rewards feeding a separate learning algorithm. ID indexes personal model parameters; pooling can bring in evidence from other participants. Thompson sampling is one pJITAI algorithmic choice; RLSVI is an alternative example, not an LS4L deployment claim.

Slide 3 combines clinical and intervention goals with the complete original user-supplied study diagram. The figure is rendered unchanged from `figures/research/sources/trial_design_pJITAI_2mo.pdf`; `opening-assets.json` records its source/rendering hashes and the editable architecture SVG. The original labels urinary sodium primary and blood pressure secondary, while the later Dorsch protocol identifies two-month SBP as primary. Keep that source-version discrepancy explicit. The two-month strategy transition is within six months of follow-up.

Slide 4 gives the actual hierarchical logistic learning model, with separate population and individual feature dictionaries. Selected population interactions have no automatic individual counterpart. The logistic posterior is nonconjugate; no deployed prior family or numerical scales are asserted. Slide 5 compares both actions under the same joint posterior draw and directly defines `p_iu` as the bounded posterior probability that send is better. The 80-of-100 example is illustrative, not observed data or an implementation draw count. The report confirms an upper bound of .95; a lower bound is not inferred.

Slide 6 distinguishes participant pooling from interaction-order regularization. Higher-order terms receive stronger shrinkage, but population and individual dictionaries differ. Appendix A's Normal distributions/scales describe simulation-generating coefficients, not verified deployed priors. The months-2/4 update schedule and context-dependent probabilities between updates are mentioned orally in slide 4 learning notes, with no separate visible implementation slide. The active deck contains neither the old Gaussian model/posterior nor the calibration plot; historical assets remain documented in the README.

## Scientific question, utility, and methods

Slide 7 asks whether the learned policy improved engagement and health. Learning used a 30-minute app-opening reward; downstream clinical benefit requires its own evaluation. Slide 8's hypothetical two-decision example has a positive immediate opening contrast (40% versus 20%, +20 percentage points) and a negative later opening contrast (10% versus 40%, −30 points). Lower later receptivity is a hypothetical burden mechanism, not an LS4L finding; downstream engagement is not itself a clinical endpoint. Backup 43 derives the raw total-opening slope for `U=Y2+Y3`: the value curve is `.6-.1 expit(epsilon)`, with derivative `-.025 = +.050-.075`. The direction increases delivery odds only in state 0 and leaves responsive-state delivery at .5. First-action percentage-point contrasts and policy slopes are distinct. `scripts/make_immediate_delayed_tradeoff.py` and `figures/research/immediate-delayed-tradeoff.svg/.json` document the active example and exact enumeration of 16 positive-probability paths, among 32 binary configurations including deterministic zero-probability combinations. The older zero-immediate-effect assets remain historical and are no longer active.

Slide 9 narrows the broad clinical question to a specified local change around the trial policy. Full-history conditioning avoids a low-dimensional Markov or time-homogeneous dynamics requirement, while the stated causal, observation, randomization, moment and sampling assumptions remain necessary. The combined slide 10 specifies the utility, start and direction, defines known trial probability `p_u(H_u)` with participant index i suppressed, and shows the log-odds tilt. It leaves earlier delivery unchanged and perturbs each remaining eligible decision. Slides 11–12 show the product-weight identity and its centered-score derivative.

Slide 13 introduces `theta_t^g / sqrt(J_t(g))`, where `J_t(g) = E sum p_u(H_u)(1-p_u(H_u)) g_u(H_u)^2` is positive. Local policy KL is approximately `epsilon^2 J_t(g)/2`. This is a reporting scale for equal local policy movement, separate from signed net-dose movement, outcome standardization and z-scores.

Slide 15 gives the complete-utility mean-model augmented score. Slide 16 shows Bellman Q/V evaluation under the trial policy for fixed-weight additive utility; slide 17 plugs matched means into the same score. The predictable prefix cancels exactly for matched fits, but separately fitted full/tail regressions need not agree. Known assignment probabilities preserve the target under working-mean misspecification; no protection against incorrect probabilities is claimed. The application's random future-average denominator remains inside complete-utility regression. C/F intuition (18) and participant cross-fitting (19) follow; technical controls stay in backup 38.

## Simulations and fixed-policy application

Slide 20 shows that extra controls depend on the mechanism: little remaining gain, useful past-score correction, or an additional future-score gain. The latter simulation includes pre-start F controls for a fixed-start marginal target. Slide 21 retains the finite-sample coverage check. More fitted controls are not guaranteed to improve precision or inference.

The cohort slide 22 introduces 101 fixed-policy participants, 4,831 eligible starts, future recorded app opening, and terminal SBP improvement. It states the lack of a consistent application C/F precision benefit upfront; the application uses post-start corrections rather than the simulation's complete all-time correction. Pooled adaptive-arm inference remains outside the paper's independent-trajectory theory.

Clinical slides 23–26 retain raw derivatives per unit log-odds tilt. Dividing SBP utility by 10 expresses 10-mmHg improvement units; it does not normalize the direction. Slide 24 uses common intensification, g=1, while 25 shows signed reallocation. Prior-engagement point estimates are positive early (+1.08 and +1.21), and context reallocation is positive late (+.18), but every current SBP interval includes zero. Reallocation is a policy direction, not a subgroup contrast.

Slide 26 reports earlier exploratory adaptive-arm logged-policy-amplification derivatives: +17.189 [4.560, 29.818] in months 3–4 and +11.356 [1.956, 20.755] in months 5–6. The earlier SBP adjustment and descriptive intervals omitting pooled-learning dependence remain explicit. These are separate from the current fixed-policy analysis and do not establish observed BP reductions or arm-versus-control efficacy.

## AI-coaching extension and conclusion

27: navy future-extension divider; 28: Nature/Bloom motivation; 29: illustrative coaching conversation; 30: whole-response tilt; 31: independent same-history replay and paired KL metric; 32: NeurIPS reviewing design; 33–34: directional gradients; 35: continual learning and evaluation. The generic introduction contains no NeurIPS-specific results. The official conference page supports the study-design description; the supplied bundle supports the matched cohort, replay information, measurements and response-policy analysis. Study-arm assignment and response sampling are distinct.

The paired scale is `J_v = (1/2) E sum [v'(phi(H,R)-phi(H,R'))]^2`, with turns summed within conversations before averaging conversations. The request gate is inside phi; 2,828 of 2,857 pairs are eligible. Same-law, independent replay and the stated causal/selection assumptions are required. Only actual trajectories need downstream outcomes.

Slides 33–34 show all eight Q-method, K=1, KL-normalized directions for area-chair quality and recorded reviewer usefulness. Axes and the original simultaneous 48-estimate bands are unchanged; every band includes zero. The saved bootstrap jointly refits numerator and metric. Anchor labels are working measurements, and the findings do not prescribe isolated response edits or establish coaching benefit.

Slide 35 connects controlled experimentation and learning from systems in use: specify a change, assess downstream consequences, update, and evaluate again. Those settings overlap. Unknown whole-response probabilities differ from unknown study-arm assignment, and a local gradient can nominate a change without establishing finite-policy benefit. Close: “The goal is to keep learning what to change next—and whether those changes help.”
