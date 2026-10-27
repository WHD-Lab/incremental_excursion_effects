# Talk outline — 40 minutes

**41 main slides + 8 backup slides.** Timings total 40:00, excluding Q&A. The six-slide final section connects AI coaching to response tilts, replay, and gradients across eight NeurIPS response directions. The opening separates chronic-illness support from the study design used to learn its delivery rule. Slide timings remain unchanged; the closing section stays at four minutes.

The narrative is chronic-illness support → JITAIs → MRTs → LS4L → Bayesian Thompson sampling → downstream question → methods → simulations → case study → LLM extension. The two new forest plots compare all eight directions for area-chair review quality and recorded reviewer usefulness, with a common scale and the original simultaneous uncertainty bands.

## Timing map

| Section | Slides | Time |
|:---|:---|---:|
| Opening | 1 | 0:30 |
| JITAIs, MRTs, LS4L | 2–7 | 5:55 |
| Bayesian Thompson sampling | 8–13 | 6:20 |
| The scientific question | 14–15 | 2:05 |
| Methods | 16–24 | 10:20 |
| Simulations | 25–28 | 4:05 |
| Case study | 29–33 | 5:10 |
| Takeaways | 34–35 | 1:35 |
| LLMs and AI coaching | 36–41 | 4:00 |
| **Total** | **1–41** | **40:00** |

## Headlines and pace

| Slide | Headline | Time |
|---:|:---|---:|
| 1 | Assessing the downstream impact of personalized JITAIs | 0:30 |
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
| 20 | Each decision can affect the rest of the trajectory. | 0:50 |
| 21 | Known randomization lets us subtract predictable noise. | 1:25 |
| 22 | The Bellman recursion predicts the remaining utility. | 1:25 |
| 23 | Predicting utility can leave precision unused. | 0:40 |
| 24 | Fit on other participants, then quantify uncertainty. | 1:00 |
| 25 | An action can have no immediate effect and still help later. | 1:05 |
| 26 | Continuation regression can recover most available precision. | 1:00 |
| 27 | The value of extra controls depends on the mechanism. | 1:25 |
| 28 | Better precision still requires a coverage check. | 0:35 |
| 29 | The case study evaluates the fixed-policy arm. | 1:05 |
| 30 | Engagement estimates are positive, with substantial uncertainty. | 1:20 |
| 31 | Uniformly increasing prompts gives imprecise SBP estimates. | 1:10 |
| 32 | SBP estimates depend on the direction of reallocation. | 0:50 |
| 33 | Extra corrections do not consistently improve case-study precision. | 0:45 |
| 34 | Downstream evaluation starts by naming a change we can assess. | 0:45 |
| 35 | Preliminary signals point to the potential of pJITAIs. | 0:50 |
| 36 | AI coaching makes the downstream question richer. | 0:35 |
| 37 | Tilt whole responses toward a named behavior. | 0:40 |
| 38 | A replay supplies the reference at the same history. | 1:00 |
| 39 | Review-quality estimates vary across response directions. | 0:40 |
| 40 | Usefulness estimates show a different directional pattern. | 0:40 |
| 41 | The NeurIPS experiment gives an exploratory look inside. | 0:25 |

## A 30-minute version

Omit slides 3, 5, 9, 13, 20, 26, 28, and 33, folding their essential points into adjacent slides. Set slides 6, 21, 22, 27, 30, and 31 to 60 seconds; slides 8 and 11 to 50 seconds; slides 10 and 12 to 55 seconds; and slide 40 to 30 seconds. These changes save exactly ten minutes from the timing sheet and preserve both directional-gradient plots.

## A 40-minute version

Use all 41 main slides at the timings above. The earlier 35-slide core remains at 36:00, followed by six LLM slides in 4:00. Explain the two plots at 40 seconds each; the uncertainty-language summary then becomes a brief 25-second conclusion. These are planning timings for rehearsal.

## Backup slides

42: Gaussian posterior; 43: complete-utility augmentation; 44: efficient controls and C/F; 45: cautious policy update; 46: prior-engagement strata; 47: endpoint source versions; 48: references; 49: exact delayed-benefit derivation.

## Evidence and interpretation

The Gaussian example uses a continuous reward and known residual variance. The specified current-context posterior N(0.20,0.24²) gives a positive-benefit probability 0.7977. It is an analytic teaching example, not an LS4L estimate or a new simulation. The deployed LS4L learner uses hierarchical logistic regression and updates at months 2 and 4.

Prior choice concerns plausible effect scales, interaction shrinkage, and participant pooling. A symmetric zero-centered prior gives an initial positive-benefit probability of one-half regardless of its scale; scale affects how evidence subsequently shifts the posterior. Exact deployed prior scales are not inferred.

The user confirmed that the Gonzalez validity plot means intended versus observed randomization probabilities. Public Figure 2 (§3.3.1) bins probabilities at width 0.05 and compares empirical sending rates and 95% normal intervals with bin midpoints. It checks implementation fidelity. The original plot supplied by the user is embedded unchanged on slide 12, over a white background. Red intervals flag exclusions of the bin-midpoint reference; they are monitoring flags, rather than proof of implementation failure.

The current paper's application uses 101 fixed-policy participants and 4,831 eligible starts. Engagement estimates remain uncertain. Signed SBP directions include positive early prior-engagement estimates (+1.08 and +1.21) and a positive late context estimate (+0.18), while all current SBP intervals include zero. Pooled adaptive-arm inference lies outside the paper's independent-trajectory theory. Extra C/F controls have no uniform precision benefit.

## Zero-immediate-effect example

Slide 25 is an exact two-decision teaching illustration. Everyone starts in state 0; prompting has zero immediate effect there, but changes the probability of reaching responsive state 1 from 0.2 to 0.8. Future prompt odds increase only in state 0, while state 1 delivery remains 0.5. For terminal utility Y3=S2*A2, the future-path derivative is exactly +0.075. This isolates delayed benefit; it does not rely on averaging opposite immediate effects or increasing delivery in state 1. The original paper simulation is unchanged. Backup 49 gives the derivation, and the figure script verifies it by exact rational enumeration.

## Bellman recursion and efficiency intuition

Slide 22 shows the Q/V backward recursion and zero terminal boundary for a fixed-weight additive utility. It averages actions under the trial policy and conditions on the full history. The application's random recorded-opportunity denominator is handled separately through complete-utility regressions. Slide 23 introduces C and F only as intuitive explanations for precision ordinary continuation regression can miss. The main talk gives no C/F algebra or additional fitting procedure; technical formulas remain in backup for questions. More corrections are not guaranteed to reduce variance.

## SBP direction matters

Slide 31 is explicitly the g=1 common-intensification analysis. Slide 32 now shows both supplement signed SBP directions and their pointwise intervals. Prior-engagement reallocation has positive early point estimates; context reallocation has a positive late estimate. The earlier general clinical summary omitted these directional patterns. All intervals still include zero, and the prior-engagement reallocation is a delivery direction rather than a subgroup contrast.

## Preliminary pJITAI closing slide

The LS4L section’s closing slide 35 now shows the earlier exploratory adaptive-arm logged-policy-amplification SBP derivatives: +17.189 [4.560,29.818] in months 3–4 and +11.356 [1.956,20.755] in months 5–6. It visibly labels these earlier results preliminary and descriptive, identifies the earlier SBP adjustment, and states that the reported intervals omit dependence from pooled learning. They motivate evaluating the clinical potential of personalization; they are not a validated arm-versus-control efficacy finding or observed mmHg changes. The main fixed-policy case-study estimates remain separate on slides 29–33.


## NeurIPS gradients across directions

Slides 39–40 show all eight Q-method directions, separately for area-chair review quality and recorded reviewer usefulness, with identical axes. The plots include exact rounded points and original simultaneous 48-estimate bands from the supplied aggregate CSV. The family includes eight anchors, two outcomes, and three methods; it has not been recomputed for the displayed subset. All bands include zero. Criticism is the positive pole of critical valence, and agreement refers to the user’s assessment. The estimates do not support prescriptions to remove reasoning or technical detail, disagree with users, or infer isolated edits. Slide 41 retains the uncertainty-language summary as the closing example.


## Intervention goal before experimental design

The opening slide carries no duration label. Slide 2 introduces personalized JITAIs as support for daily chronic-illness self-management and identifies the clinical goal, support strategy, and study-planning ingredients. Slide 3 introduces randomization as the MRT research design for learning uncertain delivery times and contexts. A JITAI need not randomize or learn online; slide 4 scopes the added participant-specific learning to LS4L. Sources are Nahum-Shani et al. (2018), DOI 10.1007/s12160-016-9830-8, and Klasnja et al. (2015), DOI 10.1037/hea0000305.
