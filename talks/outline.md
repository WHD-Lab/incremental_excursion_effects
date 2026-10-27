# Talk outline — 40 minutes

**39 main slides + 8 backup slides.** Timings total 40:00, excluding Q&A. The final four minutes connect the method to AI coaching and the supplied NeurIPS conversation experiment. The earlier slides keep their content, with a tighter delivery pace. The broader polish pass remains next.

The narrative is MRTs → pJITAIs → LS4L → Bayesian Thompson sampling → downstream question → methods → simulations → case study → LLM extension. The new section uses authentic source-page screenshots of the Nature health-agent and Bloom papers, then moves from whole-response tilts to same-history replay and an exploratory review-assistance result.

## Timing map

| Section | Slides | Time |
|:---|:---|---:|
| Opening | 1 | 0:30 |
| MRTs, pJITAIs, LS4L | 2–7 | 5:55 |
| Bayesian Thompson sampling | 8–13 | 6:20 |
| The scientific question | 14–15 | 2:05 |
| Methods | 16–24 | 10:20 |
| Simulations | 25–28 | 4:05 |
| Case study | 29–33 | 5:10 |
| Takeaways | 34–35 | 1:35 |
| LLMs and AI coaching | 36–39 | 4:00 |
| **Total** | **1–39** | **40:00** |

## Headlines and pace

| Slide | Headline | Time |
|---:|:---|---:|
| 1 | Assessing the downstream impact of personalized JITAIs | 0:30 |
| 2 | A mobile intervention makes the same decision many times. | 1:05 |
| 3 | An MRT links a randomized prompt to a proximal response. | 0:50 |
| 4 | A pJITAI learns how delivery should vary across people. | 0:50 |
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
| 36 | AI coaching makes the downstream question richer. | 0:45 |
| 37 | Tilt whole responses toward a named behavior. | 0:50 |
| 38 | A replay supplies the reference at the same history. | 1:15 |
| 39 | The NeurIPS experiment gives an exploratory look inside. | 1:10 |

## A 30-minute version

Omit slides 3, 5, 9, 13, 20, 26, 28, and 33, folding their essential points into adjacent slides. Set slides 6, 21, 22, 27, 30, and 31 to 60 seconds; slides 8 and 11 to 50 seconds; slides 10 and 12 to 55 seconds; and slide 37 to 40 seconds. These changes save exactly ten minutes from the timing sheet and preserve the four-slide LLM ending.

## A 40-minute version

Use all 39 main slides at the timings above. The earlier 35-slide core is now paced at 36:00, followed by a 4:00 LLM section. Keep the Bayes model, randomization calibration, Bellman recursion, and preliminary-evidence qualifications. These are planning timings for rehearsal.

## Backup slides

40: Gaussian posterior; 41: complete-utility augmentation; 42: efficient controls and C/F; 43: cautious policy update; 44: prior-engagement strata; 45: endpoint source versions; 46: references; 47: exact delayed-benefit derivation.

## Evidence and interpretation

The Gaussian example uses a continuous reward and known residual variance. The specified current-context posterior N(0.20,0.24²) gives a positive-benefit probability 0.7977. It is an analytic teaching example, not an LS4L estimate or a new simulation. The deployed LS4L learner uses hierarchical logistic regression and updates at months 2 and 4.

Prior choice concerns plausible effect scales, interaction shrinkage, and participant pooling. A symmetric zero-centered prior gives an initial positive-benefit probability of one-half regardless of its scale; scale affects how evidence subsequently shifts the posterior. Exact deployed prior scales are not inferred.

The user confirmed that the Gonzalez validity plot means intended versus observed randomization probabilities. Public Figure 2 (§3.3.1) bins probabilities at width 0.05 and compares empirical sending rates and 95% normal intervals with bin midpoints. It checks implementation fidelity. The original plot supplied by the user is embedded unchanged on slide 12, over a white background. Red intervals flag exclusions of the bin-midpoint reference; they are monitoring flags, rather than proof of implementation failure.

The current paper's application uses 101 fixed-policy participants and 4,831 eligible starts. Engagement estimates remain uncertain. Signed SBP directions include positive early prior-engagement estimates (+1.08 and +1.21) and a positive late context estimate (+0.18), while all current SBP intervals include zero. Pooled adaptive-arm inference lies outside the paper's independent-trajectory theory. Extra C/F controls have no uniform precision benefit.

## Zero-immediate-effect example

Slide 25 is an exact two-decision teaching illustration. Everyone starts in state 0; prompting has zero immediate effect there, but changes the probability of reaching responsive state 1 from 0.2 to 0.8. Future prompt odds increase only in state 0, while state 1 delivery remains 0.5. For terminal utility Y3=S2*A2, the future-path derivative is exactly +0.075. This isolates delayed benefit; it does not rely on averaging opposite immediate effects or increasing delivery in state 1. The original paper simulation is unchanged. Backup 47 gives the derivation, and the figure script verifies it by exact rational enumeration.

## Bellman recursion and efficiency intuition

Slide 22 shows the Q/V backward recursion and zero terminal boundary for a fixed-weight additive utility. It averages actions under the trial policy and conditions on the full history. The application's random recorded-opportunity denominator is handled separately through complete-utility regressions. Slide 23 introduces C and F only as intuitive explanations for precision ordinary continuation regression can miss. The main talk gives no C/F algebra or additional fitting procedure; technical formulas remain in backup for questions. More corrections are not guaranteed to reduce variance.

## SBP direction matters

Slide 31 is explicitly the g=1 common-intensification analysis. Slide 32 now shows both supplement signed SBP directions and their pointwise intervals. Prior-engagement reallocation has positive early point estimates; context reallocation has a positive late estimate. The earlier general clinical summary omitted these directional patterns. All intervals still include zero, and the prior-engagement reallocation is a delivery direction rather than a subgroup contrast.

## Preliminary pJITAI closing slide

The LS4L section’s closing slide 35 now shows the earlier exploratory adaptive-arm logged-policy-amplification SBP derivatives: +17.189 [4.560,29.818] in months 3–4 and +11.356 [1.956,20.755] in months 5–6. It visibly labels these earlier results preliminary and descriptive, identifies the earlier SBP adjustment, and states that the reported intervals omit dependence from pooled learning. They motivate evaluating the clinical potential of personalization; they are not a validated arm-versus-control efficacy finding or observed mmHg changes. The main fixed-policy case-study estimates remain separate on slides 29–33.
