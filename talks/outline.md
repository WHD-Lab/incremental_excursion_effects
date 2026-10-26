# Talk outline — 39 minutes 30 seconds

**35 main slides + 8 backup slides.** Slide timings total 39:30, excluding Q&A. Audience: mixed statistics, biostatistics, and digital health. The user's navy/maize template and original narrative order are retained.

The expanded Thompson sampling block now has six slides: a Bayesian linear reward model; its normal prior/posterior; a numeric posterior-to-action example; prior specification; calibration of delivered versus intended randomization; and the deployed LS4L hierarchical logistic implementation. The Gaussian model is explicitly a teaching example.

The central transition remains: **“The algorithm learns from proximal engagement. What does changing future delivery do to downstream outcomes?”** The paper answers a local policy-change question, with the fixed-policy LS4L arm as its case study.

## Timing map

| Section | Slides | Time |
|:---|:---|---:|
| Opening | 1 | 0:30 |
| MRTs, pJITAIs, LS4L | 2–7 | 6:50 |
| Bayesian Thompson sampling | 8–13 | 6:50 |
| The scientific question | 14–15 | 2:15 |
| Methods | 16–24 | 11:00 |
| Simulations | 25–28 | 4:30 |
| Case study | 29–33 | 5:35 |
| Takeaways | 34–35 | 2:00 |
| **Total** | **1–35** | **39:30** |

## Headlines and pace

| Slide | Headline | Time |
|---:|:---|---:|
| 1 | Assessing the downstream impact of personalized JITAIs | 0:30 |
| 2 | A mobile intervention makes the same decision many times. | 1:15 |
| 3 | An MRT links a randomized prompt to a proximal response. | 1:00 |
| 4 | A pJITAI learns how delivery should vary across people. | 1:00 |
| 5 | LowSalt4Life brings the question into everyday decisions. | 1:05 |
| 6 | LS4L randomizes strategies and individual prompts. | 1:30 |
| 7 | The learning reward is app opening within 30 minutes. | 1:00 |
| 8 | A Bayesian linear model makes the reward calculation explicit. | 1:10 |
| 9 | A normal prior gives a normal posterior for the coefficients. | 1:00 |
| 10 | Thompson sampling sends when a sampled benefit is positive. | 1:20 |
| 11 | Complexity 1: the prior shapes how personalization starts. | 1:10 |
| 12 | Complexity 2: monitor the randomization. | 1:20 |
| 13 | LS4L shares information and updates the policy in batches. | 0:50 |
| 14 | What is the impact of the pJITAI on distal outcomes? | 1:00 |
| 15 | The paper assesses a local change in future delivery. | 1:15 |
| 16 | Specify the outcome, starting time, and direction. | 1:00 |
| 17 | Tilt the odds at every remaining eligible decision. | 1:25 |
| 18 | The target is the slope of value at the trial policy. | 1:15 |
| 19 | Differentiating the product leaves a sum of centered actions. | 1:40 |
| 20 | Each decision can affect the rest of the trajectory. | 0:55 |
| 21 | Known randomization lets us subtract predictable noise. | 1:30 |
| 22 | The Bellman recursion predicts the remaining utility. | 1:30 |
| 23 | Predicting utility can leave precision unused. | 0:40 |
| 24 | Fit on other participants, then quantify uncertainty. | 1:05 |
| 25 | An action can have no immediate effect and still help later. | 1:10 |
| 26 | Continuation regression can recover most available precision. | 1:10 |
| 27 | The value of extra controls depends on the mechanism. | 1:30 |
| 28 | Better precision still requires a coverage check. | 0:40 |
| 29 | The case study evaluates the fixed-policy arm. | 1:10 |
| 30 | Engagement estimates are positive, with substantial uncertainty. | 1:25 |
| 31 | Uniformly increasing prompts gives imprecise SBP estimates. | 1:15 |
| 32 | SBP estimates depend on the direction of reallocation. | 0:55 |
| 33 | Extra corrections do not consistently improve case-study precision. | 0:50 |
| 34 | Downstream evaluation starts by naming a change we can assess. | 1:00 |
| 35 | Preliminary signals point to the potential of pJITAIs. | 1:00 |

## A 30-minute version

Preserve the Bellman recursion on slide 22. Fold slide 3 into 2 (40 seconds), shorten the clinical setting/reward explanation (40), and fold posterior slide 9 into the model (45). Fold slide 20 into the score explanation (55), shorten slide 21's control explanation by 40, and give C/F intuition on slide 23 in one sentence (20 seconds saved). Omit the baseline estimator table on slide 26 (70), and fold coverage slide 28 into 27 (40). Preserve the signed-direction SBP results on slide 32. Omit the control-precision extension on slide 33 (50 seconds), shorten the study-design explanation on slide 6 by 30 seconds, and shorten the batch-update description on slide 13 by 25 seconds. Shorten the numeric TS example by 15 seconds, engagement and BP interpretation by 20 seconds each, the closing synthesis by 30, and the preliminary final slide from 60 to 30 seconds. These cuts save 9:30.

## A 40-minute version

The complete timed deck is 39:30. Keep the worked Bellman example for Q&A when the talk has a strict 40-minute limit. Rehearse the final slide's preliminary/descriptive qualification alongside its two positive estimates.

## Backup slides

36: conjugate Gaussian posterior formulas; 37: complete-utility augmentation; 38: efficient controls and C/F; 39: cautious first-order policy update; 40: prior-engagement strata; 41: study-source endpoint versions; 42: sources; 43: exact zero-immediate-effect illustration.

## Evidence and interpretation

The Gaussian example uses a continuous reward and known residual variance. The specified current-context posterior N(0.20,0.24²) gives a positive-benefit probability 0.7977. It is an analytic teaching example, not an LS4L estimate or a new simulation. The deployed LS4L learner uses hierarchical logistic regression and updates at months 2 and 4.

Prior choice concerns plausible effect scales, interaction shrinkage, and participant pooling. A symmetric zero-centered prior gives an initial positive-benefit probability of one-half regardless of its scale; scale affects how evidence subsequently shifts the posterior. Exact deployed prior scales are not inferred.

The user confirmed that the Gonzalez validity plot means intended versus observed randomization probabilities. Public Figure 2 (§3.3.1) bins probabilities at width 0.05 and compares empirical sending rates and 95% normal intervals with bin midpoints. It checks implementation fidelity. The original plot supplied by the user is embedded unchanged on slide 12, over a white background. Red intervals flag exclusions of the bin-midpoint reference; they are monitoring flags, rather than proof of implementation failure.

The current paper's application uses 101 fixed-policy participants and 4,831 eligible starts. Engagement estimates remain uncertain. Signed SBP directions include positive early prior-engagement estimates (+1.08 and +1.21) and a positive late context estimate (+0.18), while all current SBP intervals include zero. Pooled adaptive-arm inference lies outside the paper's independent-trajectory theory. Extra C/F controls have no uniform precision benefit.

## Zero-immediate-effect example

Slide 25 is an exact two-decision teaching illustration. Everyone starts in state 0; prompting has zero immediate effect there, but changes the probability of reaching responsive state 1 from 0.2 to 0.8. Future prompt odds increase only in state 0, while state 1 delivery remains 0.5. For terminal utility Y3=S2*A2, the future-path derivative is exactly +0.075. This isolates delayed benefit; it does not rely on averaging opposite immediate effects or increasing delivery in state 1. The original paper simulation is unchanged. Backup 43 gives the derivation, and the figure script verifies it by exact rational enumeration.

## Bellman recursion and efficiency intuition

Slide 22 shows the Q/V backward recursion and zero terminal boundary for a fixed-weight additive utility. It averages actions under the trial policy and conditions on the full history. The application's random recorded-opportunity denominator is handled separately through complete-utility regressions. Slide 23 introduces C and F only as intuitive explanations for precision ordinary continuation regression can miss. The main talk gives no C/F algebra or additional fitting procedure; technical formulas remain in backup for questions. More corrections are not guaranteed to reduce variance.

## SBP direction matters

Slide 31 is explicitly the g=1 common-intensification analysis. Slide 32 now shows both supplement signed SBP directions and their pointwise intervals. Prior-engagement reallocation has positive early point estimates; context reallocation has a positive late estimate. The earlier general clinical summary omitted these directional patterns. All intervals still include zero, and the prior-engagement reallocation is a delivery direction rather than a subgroup contrast.

## Preliminary pJITAI closing slide

Final slide 35 now shows the earlier exploratory adaptive-arm logged-policy-amplification SBP derivatives: +17.189 [4.560,29.818] in months 3–4 and +11.356 [1.956,20.755] in months 5–6. It visibly labels these earlier results preliminary and descriptive, identifies the earlier SBP adjustment, and states that the reported intervals omit dependence from pooled learning. They motivate evaluating the clinical potential of personalization; they are not a validated arm-versus-control efficacy finding or observed mmHg changes. The main fixed-policy case-study estimates remain separate on slides 29–33.
