# Talk outline — 40 minutes

**46 main slides + 8 backup slides.** Timings total 40:00, excluding Q&A. The AI-coaching extension now starts with a navy divider and a generic conversation-to-outcome example. Stochastic replies with unknown full-response probabilities motivate the tilt and replay. The NeurIPS experiment is introduced only after replay, reusing the diagram for review assistance.

Normalization now follows the raw score identity on slide 20. The methods sequence continues with complete-utility mean-model augmentation (22), Bellman (23), explicit plug-in (24), C/F intuition (25), and cross-fitting (26). Methods take 11:20; the nine-slide AI-coaching ending takes 4:15. Clinical derivatives remain raw, while AI response-gradient plots use KL normalization.

## Timing map

| Section | Slides | Time |
|:---|:---|---:|
| Opening | 1 | 0:30 |
| JITAIs, MRTs, LS4L | 2–7 | 5:55 |
| Bayesian Thompson sampling | 8–13 | 6:20 |
| The scientific question | 14–15 | 2:05 |
| Methods | 16–26 | 11:20 |
| Simulations | 27–30 | 3:50 |
| Case study | 31–35 | 4:45 |
| Takeaways | 36–37 | 1:00 |
| LLMs and AI coaching | 38–46 | 4:15 |
| **Total** | **1–46** | **40:00** |

## Headlines and pace

| Slide | Headline | Time |
|---:|:---|---:|
| 1 | Did the RL Work? Testing Local Policy Improvement in mHealth | 0:30 |
| 2 | Personalized JITAIs support daily chronic illness care. | 1:05 |
| 3 | An MRT randomizes delivery to learn when support helps. | 0:50 |
| 4 | Here, a pJITAI learns a person-specific delivery rule. | 0:50 |
| 5 | LowSalt4Life brings the question into everyday decisions. | 0:55 |
| 6 | LS4L randomizes strategies and individual prompts. | 1:20 |
| 7 | The learning reward is app opening within 30 minutes. | 0:55 |
| 8 | A Bayesian linear model makes the reward calculation explicit. | 1:05 |
| 9 | A normal prior gives a normal posterior for the coefficients. | 0:55 |
| 10 | Thompson sampling sends when a sampled benefit is positive. | 1:15 |
| 11 | Complexity 1: the prior shapes how personalization starts. | 1:05 |
| 12 | Complexity 2: monitor the randomization. | 1:15 |
| 13 | LS4L shares information and updates the policy in batches. | 0:45 |
| 14 | What is the impact of the pJITAI on distal outcomes? | 0:55 |
| 15 | The paper assesses a local change in future delivery. | 1:10 |
| 16 | Specify the outcome, starting time, and direction. | 0:55 |
| 17 | Tilt the odds at every remaining eligible decision. | 1:20 |
| 18 | The target is the slope of value at the trial policy. | 1:10 |
| 19 | Differentiating the product leaves a sum of centered actions. | 1:35 |
| 20 | Normalization compares equal amounts of policy change. | 0:45 |
| 21 | Each decision can affect the rest of the trajectory. | 0:40 |
| 22 | A mean model augments the randomized score. | 1:10 |
| 23 | The Bellman recursion predicts the remaining utility. | 1:15 |
| 24 | Plug the Bellman fits into the augmented score. | 1:00 |
| 25 | Predicting utility can leave precision unused. | 0:35 |
| 26 | Fit on other participants, then quantify uncertainty. | 0:55 |
| 27 | An action can have no immediate effect and still help later. | 1:05 |
| 28 | Continuation regression can recover most available precision. | 0:50 |
| 29 | The value of extra controls depends on the mechanism. | 1:25 |
| 30 | Better precision still requires a coverage check. | 0:30 |
| 31 | The case study evaluates the fixed-policy arm. | 1:00 |
| 32 | Engagement estimates are positive, with substantial uncertainty. | 1:15 |
| 33 | Uniformly increasing prompts gives imprecise SBP estimates. | 1:05 |
| 34 | SBP estimates depend on the direction of reallocation. | 0:50 |
| 35 | Extra corrections do not consistently improve case-study precision. | 0:35 |
| 36 | Downstream evaluation starts by naming a change we can assess. | 0:25 |
| 37 | Preliminary signals point to the potential of pJITAIs. | 0:35 |
| 38 | Extension to AI coaching | 0:05 |
| 39 | AI coaching makes the downstream question richer. | 0:20 |
| 40 | A coaching conversation leads to a later outcome. | 0:40 |
| 41 | Tilt whole responses toward a named behavior. | 0:35 |
| 42 | A replay supplies the reference at the same history. | 0:45 |
| 43 | The NeurIPS experiment studies AI-assisted reviewing. | 0:35 |
| 44 | Review-quality estimates vary across response directions. | 0:25 |
| 45 | Usefulness estimates show a different directional pattern. | 0:25 |
| 46 | Continual learning requires continual evaluation. | 0:25 |

## A 30-minute version

Omit slides 3, 5, 9, 13, 21, 28, 30, and 35, folding their essential points into adjacent slides. Set slides 6, 22, 23, 29, 32, and 33 to 60 seconds; slides 8 and 11 to 50 seconds; slides 10 and 12 to 55 seconds; slides 24 and 26 to 45 seconds; slide 25 to 25 seconds; slide 38 to 5 seconds; slides 40, 41, and 43 to 30 seconds; slide 42 to 40 seconds; slide 20 to 30 seconds; and slide 46 to 20 seconds. These changes save exactly ten minutes and preserve the early normalization and generic conversation → tilt → replay → NeurIPS sequence.

## A 40-minute version

Use all 46 main slides at the timings above. Normalization takes 45 seconds within the 11:20 methods section; the nine-slide AI extension takes 4:15. Brief case-study commentary, synthesis, and results transitions retain a 40:00 plan. These are planning timings for rehearsal.

## Backup slides

47: Gaussian posterior; 48: complete-utility augmentation; 49: efficient controls and C/F; 50: cautious policy update; 51: prior-engagement strata; 52: endpoint source versions; 53: references; 54: exact delayed-benefit derivation.

## Evidence and interpretation

The Gaussian example uses a continuous reward and known residual variance. The specified current-context posterior N(0.20,0.24²) gives a positive-benefit probability 0.7977. It is an analytic teaching example, not an LS4L estimate or a new simulation. The deployed LS4L learner uses hierarchical logistic regression and updates at months 2 and 4.

Prior choice concerns plausible effect scales, interaction shrinkage, and participant pooling. A symmetric zero-centered prior gives an initial positive-benefit probability of one-half regardless of its scale; scale affects how evidence subsequently shifts the posterior. Exact deployed prior scales are not inferred.

The user confirmed that the Gonzalez validity plot means intended versus observed randomization probabilities. Public Figure 2 (§3.3.1) bins probabilities at width 0.05 and compares empirical sending rates and 95% normal intervals with bin midpoints. It checks implementation fidelity. The original plot supplied by the user is embedded unchanged on slide 12, over a white background. Red intervals flag exclusions of the bin-midpoint reference; they are monitoring flags, rather than proof of implementation failure.

The current paper's application uses 101 fixed-policy participants and 4,831 eligible starts. Clinical plots retain raw derivatives per unit log-odds tilt; SBP utility divided by 10 expresses outcomes in 10-mmHg improvement units, separately from direction normalization. Engagement estimates remain uncertain. Signed SBP directions include positive early prior-engagement estimates (+1.08 and +1.21) and a positive late context estimate (+0.18), while all current SBP intervals include zero. Pooled adaptive-arm inference lies outside the paper's independent-trajectory theory. Extra C/F controls have no uniform precision benefit.

## Zero-immediate-effect example

Slide 27 is an exact two-decision teaching illustration. Everyone starts in state 0; prompting has zero immediate effect there, but changes the probability of reaching responsive state 1 from 0.2 to 0.8. Future prompt odds increase only in state 0, while state 1 delivery remains 0.5. For terminal utility Y3=S2*A2, the future-path derivative is exactly +0.075. This isolates delayed benefit; it does not rely on averaging opposite immediate effects or increasing delivery in state 1. The original paper simulation is unchanged. Backup 54 gives the derivation, and the figure script verifies it by exact rational enumeration.

## Bellman recursion and efficiency intuition

Slide 22 gives the complete-utility mean-model augmented score. Slide 23 shows the Q/V backward recursion and zero terminal boundary for a fixed-weight additive utility. Slide 24 substitutes matched means into that score, leaving the tail residual and Q contrast. It averages actions under the trial policy and conditions on the full history. The application's random recorded-opportunity denominator is handled separately through complete-utility regressions. Slide 25 introduces C and F only as intuitive explanations for precision ordinary continuation regression can miss. The main talk gives no C/F algebra or additional fitting procedure; technical formulas remain in backup for questions. More corrections are not guaranteed to reduce variance.

## SBP direction matters

Slide 33 is explicitly the g=1 common-intensification analysis. Slide 34 shows both supplement signed SBP directions and their pointwise intervals. Prior-engagement reallocation has positive early point estimates; context reallocation has a positive late estimate. The earlier general clinical summary omitted these directional patterns. All intervals still include zero, and the prior-engagement reallocation is a delivery direction rather than a subgroup contrast. Both slides show raw derivatives, as does the precision comparison on slide 35.

## Preliminary pJITAI closing slide

The LS4L section’s closing slide 37 shows the earlier exploratory adaptive-arm logged-policy-amplification SBP derivatives: +17.189 [4.560,29.818] in months 3–4 and +11.356 [1.956,20.755] in months 5–6. These remain raw derivatives. It visibly labels the earlier results preliminary and descriptive, identifies the earlier SBP adjustment, and states that the reported intervals omit dependence from pooled learning. They motivate evaluating the clinical potential of personalization; they are not a validated arm-versus-control efficacy finding or observed mmHg changes. The main fixed-policy case-study estimates remain separate on slides 31–35.


## NeurIPS gradients across directions

Slides 44–45 show all eight Q-method directions, separately for area-chair review quality and recorded reviewer usefulness, with identical axes. The plots include exact rounded points and original simultaneous 48-estimate bands from the supplied aggregate CSV. The family includes eight anchors, two outcomes, and three methods; it has not been recomputed for the displayed subset. All bands include zero. Criticism is the positive pole of critical valence, and agreement refers to the user’s assessment. The estimates do not support prescriptions to remove reasoning or technical detail, disagree with users, or infer isolated edits. Slide 46 closes with continual learning and evaluation, without repeating selected estimates.


## Intervention goal before experimental design

The opening slide carries no duration label. Slide 2 introduces personalized JITAIs as support for daily chronic-illness self-management and identifies the clinical goal, support strategy, and study-planning ingredients. Slide 3 introduces randomization as the MRT research design for learning uncertain delivery times and contexts. A JITAI need not randomize or learn online; slide 4 scopes the added participant-specific learning to LS4L. Sources are Nahum-Shani et al. (2018), DOI 10.1007/s12160-016-9830-8, and Klasnja et al. (2015), DOI 10.1037/hea0000305.


## Mean-model augmentation and Bellman substitution

Slide 22 replaces generic fitted controls with an outcome mean model and the residual-plus-modeled-action-contrast equation. Slide 24 constructs matched means as known past utility plus the fitted Bellman continuation, then displays the resulting tail score. The predictable prefix cancels from the residual and contrast. This is exact for matched fits and the stated additive utility; separately fitted complete and tail regressions need not agree. Known assignment probabilities protect the target from working-mean misspecification. This is the familiar doubly robust-style architecture, without claiming protection against incorrect assignment probabilities. The application's random future-average denominator still requires complete-utility regression.


## AI-coaching narrative before the application

38: navy future-extension divider; 39: Nature/Bloom motivation; 40: generic coaching conversation; 41: whole-response tilt; 42: same-history replay and paired KL metric; 43: NeurIPS reviewing design with a matching conversation diagram; 44–45: KL-normalized directional gradients; 46: continual learning and evaluation. The generic introduction contains no NeurIPS-specific details. Coaching endpoints and dialogue are illustrative. The official conference page supports the study-design description; the supplied bundle supports the matched analysis cohort, replay information, measurements and results. Condition assignment and response sampling are distinct mechanisms.


## Conclusion: continual learning

Slide 46 connects controlled experimentation with learning from systems in use. Both feed a cycle of specifying a policy change, assessing downstream consequences, updating, and evaluating again. Notes distinguish unknown whole-response probabilities from unknown assignment probabilities, retain replay assumptions, and describe finite-policy evaluation as future work.


## One early normalization slide; two reporting scales

Slide 20 follows the raw score identity and introduces `theta_t^g / sqrt(J_t(g))`, where `J_t(g) = E sum p_u(H_u)(1-p_u(H_u)) g_u(H_u)^2`. The local policy KL is approximately `epsilon^2 J_t(g)/2`, so normalization compares directions at the same small policy-change budget. The metric must be positive. There is no second standalone normalization slide.

Clinical results on slides 31–35 and 37 retain raw derivatives per unit log-odds tilt. In particular, slide 35's precision comparison is raw. Dividing SBP utility by 10 expresses 10-mmHg outcome units and does not normalize the policy direction.

Slide 42 extends the metric to general responses: `J_v = (1/2) E sum [v'(phi(H,R)-phi(H,R'))]^2` for independent same-law replays. Turns are summed within a conversation before averaging conversations. AI plots 44–45 use `theta_v / sqrt(J_v)`, with the saved bootstrap jointly refitting numerator and metric. Normalization retains outcome units; it is separate from outcome standardization or z-scores and does not establish finite-policy benefit. No estimates, bands, or analyses were changed by this reorder.
