# Speaker notes

Source: `jitai-policy-gradients.qmd`


## 1. Did the RL Work? Testing Local Policy Improvement in mHealth

0:30. Introduce the scientific question: how can we assess the downstream impact of an intervention that learns to personalize its delivery? The talk follows one motivating study from the trial design to the causal target and its evaluation.


## 2. Personalized JITAIs support daily
chronic illness care.

Slide 2 · 1:05. Begin with the intended intervention and the
chronic-illness population. Someone managing hypertension or diabetes
makes health-related choices throughout daily life, between clinic
visits. A JITAI uses current information to tailor whether, when and how
much support is offered. Receptivity is the person’s current ability and
willingness to receive and use that support. The study is built around a
clinical goal, a proximal goal or response, decision points,
intervention options including no support, tailoring variables and
candidate decision rules. These are the six elements in Nahum-Shani’s
framework. A candidate component could be brief lower-sodium guidance
near a shopping or meal opportunity; specifying that component does not
establish its best delivery times. A JITAI can use a fixed deterministic
rule, and does not inherently require randomization or an online
learner. Foundational JITAIs already tailor to the individual; the term
pJITAI later names the additional learning of participant-specific rules
in this study. The chronic-illness examples describe intended support,
not demonstrated clinical benefits. Transition: This is the intervention
we want to build. We need a study to learn when its support is useful.
Source: Nahum-Shani et al. (2018), Just-in-Time Adaptive Interventions
(JITAIs) in Mobile Health: Key Components and Design Principles for
Ongoing Health Behavior Support, Annals of Behavioral Medicine
52(6):446–462, DOI 10.1007/s12160-016-9830-8, especially Table 1 and the
design principles; current manuscript Introduction and LS4L context.


## 3. An MRT randomizes delivery to learn
when support helps.

Slide 3 · 0:50. Now distinguish the intervention-development question
from the experiment used to answer it. We want to offer a useful support
component, but do not know which candidate times and contexts make it
helpful. The micro-randomized trial repeatedly randomizes feasible
intervention options within people, here support versus no support, to
estimate whether, when and for whom that component helps. Eligibility or
availability is assessed before randomization; candidate opportunities
need not occur on a fixed schedule. Au is the randomized action and
pu(Hu) is its known study probability conditional on pre-decision
history. A proximal outcome gives feedback soon after the decision, but
the scientific goal can still be longer-term health. Randomization is a
research design choice for learning the delivery rule; it is not the
defining feature of the intended JITAI. An overall-package trial and an
MRT answer different development questions. Conventional proximal
excursion effects focus on treatment at one decision or a short window;
distal excursion effects also exist. Our later distinction concerns
changing the remaining treatment path, rather than treating all distal
questions as absent from earlier MRT work. Source: Klasnja et
al. (2015), Microrandomized trials: An experimental design for
developing just-in-time adaptive interventions, Health Psychology
34(Suppl):1220–1228, DOI 10.1037/hea0000305; Nahum-Shani et al. (2018);
main.tex Introduction and Identification.


## 4. Here, a pJITAI learns a person-specific delivery rule.

Slide 4 · 0:50. The previous slides separated the intervention we
want from the experiment used to learn when to offer it. Now introduce
the additional learning mechanism used in LS4L. A fixed JITAI rule can
already adapt to a person’s changing context. Here pJITAI denotes an
intervention whose participant-specific delivery rule is updated from
accumulating evidence, potentially sharing information across
participants. This is one study’s implementation, not a claim that every
JITAI or all personalization requires an online learner. A pJITAI does
not prescribe a particular learning algorithm. Thompson sampling is the
learning and assignment algorithm within the LS4L personalized arm;
alternatives include broader reinforcement-learning approaches such as
randomized least-squares value iteration (RLSVI), which learns
randomized action-value functions incorporating future rewards. RLSVI is
an example of another algorithmic choice, not a method deployed or
evaluated in LS4L. Thompson sampling can also be used within sequential
RL; the distinction here concerns the particular near-term reward and
model in this deployment, not a universal limitation of Thompson
sampling. An MRT need not use Thompson sampling, and a JITAI need not be
randomized. Source for the study-specific implementation: Nahum-Shani et
al. (2018); Gonzalez et al., Practical considerations; current
manuscript application.


## 5. LowSalt4Life brings the question into everyday decisions.

Slide 5 · 0:55. Introduce LowSalt4Life 2, abbreviated LS4L. The
intended benefit is clinical; engagement is an intermediate outcome. The
attached schematic labels urinary sodium as primary, while the later
published protocol lists two-month SBP as primary. Avoid silently
merging endpoint hierarchies across source versions. The talk names the
outcomes without assigning a hierarchy. Source: supplied schematic;
Dorsch et al. protocol; main.tex application.


## 6. LS4L randomizes strategies and individual prompts.

Slide 6 · 1:20. Walk through the design left to right. Initially App
Only versus App plus JITAI. At two months, intervention participants
re-randomize to fixed-probability JITAI or pJITAI. Within the JITAI
arms, eligible notification opportunities are micro-randomized. The
supplied filename refers to the two-month transition, not total
follow-up. Later analyses use fixed-arm labels supplied in the extract,
including first-phase summaries. Source: supplied
trial_design_pJITAI_2mo.pdf; main.tex application.


## 7. The learning reward is app opening within 30 minutes.

Slide 7 · 0:55. Opening supplies feedback, but is not itself a
clinical endpoint. Repeated delivery may change attention, burden, and
future engagement. We therefore care about more than the next response.
The application later aggregates observed openings over the remaining
recorded opportunities. Source: supplied schematic; main.tex
application; Gonzalez algorithm report.


## 8. A Bayesian linear model makes the reward calculation
explicit.

Slide 8 · 1:05. Start from a familiar regression. S is zero for a
restaurant opportunity and one for a grocery-store opportunity; A is
zero or one. Alpha describes expected reward without a notification.
Beta zero is the notification benefit at a restaurant, and beta one is
how that benefit changes at a grocery store. The reward here is
continuous, in arbitrary standardized units, and sigma squared is
treated as known to keep conjugate learning simple. This is a teaching
model, not the LS4L likelihood or a claim about observed effect sizes.
In sequential use the noise assumptions are conditional on the available
history and action. LS4L has Bernoulli engagement and hierarchical
logistic regression. Source: standard normal linear model; Gonzalez et
al. for the deployed-model distinction.


## 9. A normal prior gives a normal posterior for the coefficients.

Slide 9 · 0:55. Accumulated data contain contexts, actions, and
rewards. In the Gaussian model, posterior precision is prior precision
plus the data information; the posterior mean weights the prior and the
observed regression information accordingly. Exact matrix formulas are
in backup. Since Delta is a linear combination of coefficients, its
posterior is also normal, with context-specific mean and variance. The
action rule needs this distribution, rather than only a point estimate.
Conditioning sequentially on observed history, known adaptive assignment
rules contribute no additional reward-model parameter factor to this
likelihood update. That fact does not establish frequentist coverage for
arbitrary downstream estimators.


## 10. Thompson sampling sends when a sampled benefit is
positive.

Slide 10 · 1:15. In this teaching example, the current-context
benefit has posterior N(.20,.24 squared). Its probability of being
positive is Phi(.20/.24), approximately .798, so unconstrained
two-action Thompson sampling sends about80 percent of the time. The
unshaded region represents genuine uncertainty that sending is worse.
Clipping modifies ordinary TS to meet operational bounds; record the
resulting actual probability. The symbols pmin and pmax are generic
design choices, not verified LS4L numerical values. The figure is a
specified analytic normal distribution, not simulated or clinical
evidence. This contextual-bandit rule optimizes the immediate modeled
reward, leaving the downstream evaluation question open.


## 11. Complexity 1: the prior shapes how personalization
starts.

Slide 11 · 1:05. Prior specification is a scientific and operational
choice. What size of notification effect is plausible? How much do we
believe effects vary by context or participant? With many context
interactions and only a few opportunities per week, data alone cannot
quickly answer these questions. Gonzalez et al. use stronger shrinkage
for higher-order terms and hierarchical partial pooling. The displayed
priors are an illustrative family, not reported LS4L deployment scales;
tauinteraction can be smaller than taumain. Check sensitivity of actual
action probabilities, rather than coefficient summaries alone. A
zero-centered symmetric prior gives a one-half initial positive-benefit
probability regardless of its variance; prior scale changes learning
after data, not that initial symmetry. A tighter prior can pull the
posterior mean toward zero as well as reduce posterior variance.


## 12. Complexity 2: monitor the
randomization.

Slide 12 · 1:15. The learned randomization rule must actually govern
the software’s action draws. Explain the x axis as intended
notification-probability bins, the y axis as observed fraction sent, and
the diagonal as the bin-midpoint reference. The uploaded original PNG is
embedded unchanged on a white background; its transparency makes black
marks invisible in a black image viewer. Gonzalez et al. use bins of
width.05 and asymptotic normal95% intervals. Three red intervals exclude
their bin-midpoint reference; the study team judged the overall
calibration acceptable. A midpoint need not equal the average actual
probability inside a bin, so these are monitoring flags rather than
proof of software failure. This is fidelity monitoring alongside checks
that learned mappings update on schedule and cloud model outputs agree
with local checks. Correct implementation and logged randomization
probabilities support later causal evaluation; the plot does not itself
assess treatment-effect interval coverage or clinical benefit. Source:
user-supplied original figure; Gonzalez et al., arXiv:2511.08719v1,
Section3.3.1 and Figure2.


## 13. LS4L shares information and updates the policy in batches.

Slide 13 · 0:45. Return from the teaching model to the study. LS4L
uses a binary30-minute engagement reward and a hierarchical logistic
model, with scheduled updates rather than refitting after every
notification. Context still changes the probability between batches
while the learned mapping is held fixed. Hierarchical pooling helps
sparse individual trajectories and creates dependence across the
adaptive-arm participants. The current paper’s application later uses
the fixed-probability arm. Gonzalez et al. report a .95 upper
probability bound, but exact deployed prior scales and a symmetric lower
bound are not established in the inspected report. Source: Gonzalez et
al.; current manuscript application.


## 14. What is the impact of the pJITAI on distal
outcomes?

Slide 14 · 0:55. This is the turn into the paper. Pause after asking
the question. Proximal feedback lets the algorithm learn; the clinical
aim concerns downstream benefit under a sequence of decisions. The paper
answers a particular local version of this broader question. State that
scope explicitly on the next slide.


## 15. The paper assesses a local change in future delivery.

Slide 15 · 1:10. Strategy randomizations motivate an arm-level
efficacy question. The paper defines a derivative local to the
randomized policy. A central requirement is to avoid strong assumptions
about health dynamics: engagement, burden, context, and treatment
effects can depend on the full observed past and evolve over time. A
low-dimensional state summary that is Markov, or a time-homogeneous
transition model, can be difficult to justify in mHealth and broader
health applications. We therefore condition on the full observed history
without requiring those restrictions. This is not assumption-free
inference: known sequential randomization and the stated consistency,
observation, moment, and independent-trajectory assumptions still
matter. Working continuation regressions need not correctly specify a
transition model for the target to remain valid under the stated
inference conditions. The fixed-arm LS4L application illustrates
assessing candidate changes relevant to personalization; it does not
estimate the overall clinical effect of the pooled adaptive learner. A
derivative is the initial slope of value, not the value of replacing the
whole policy. Source: main.tex Setup, future-path score representation,
Application, Discussion.


## 16. Specify the outcome, starting time, and direction.

Slide 16 · 0:55. Define the scientific question before showing a
theorem. U might be terminal SBP improvement or future engagement. g
equal to one increases delivery everywhere; a signed g can increase
grocery-store delivery while decreasing restaurant delivery. The bounded
direction is prespecified and may depend on evolving pre-action history.
Direction differs from moderation by characteristics measured at the
start. Source: main.tex Sections 2 and 4.


## 17. Tilt the odds at every remaining eligible decision.

Slide 17 · 1:20. Odds multiply by exp(epsilon g). A .1 tilt is not
ten percentage points. Before t the policy remains unchanged. The
displayed logit expression applies when p is strictly between zero and
one; the fraction definition in the paper preserves structural zero/one
probabilities and eligibility. The numerical example is arithmetic, not
an empirical estimate. Source: main.tex incremental-intervention
definition.


## 18. The target is the slope of value at the trial
policy.

Slide 18 · 1:10. First read the upper line as the slope of downstream
value at the trial policy. Then show the equal weighted representation
under the observed trial law. Each q/p factor is the probability mass of
the realized action under the tilted policy divided by its probability
mass under the trial policy, evaluated at that decision’s observed
history. Multiplying from t through T reweights the full remaining
treatment path. Policies before t are unchanged, so earlier factors
cancel; at structural or ineligible assignments the realized-action
ratio is one. At epsilon0 every ratio equals one. Pause on the product,
which is the object differentiated on the next slide. Theta has utility
units per unit log-odds tilt; a positive derivative supports
sufficiently small movement under differentiability, rather than the
value of a finite replacement policy. Source: main.tex estimand
definition and likelihood-ratio identification theorem.


## 19. Differentiating the product leaves a sum of
centered actions.

Slide 19 · 1:35. Refer directly to the product displayed on slide18.
At the reference policy each likelihood ratio is one, and the derivative
of each log ratio is g times A minus p, so differentiating the product
gives this sum. No product of future importance weights remains in the
local derivative. No Markov compression of the observed history is
needed. Identification still requires consistency, no interference,
sequential randomization, and differentiation regularity. A score sum
does not make precision independent of horizon. Source: main.tex
score-identification theorem.


## 20. Normalization
compares equal amounts of policy change.

Slide 20 · 0:45. Introduce reporting scales immediately after
defining the raw future-path derivative. Multiplying a prespecified
direction g by a positive constant c multiplies theta by c, so the raw
magnitude depends on direction units. J_t(g) is the expected sum of
conditional randomized-action variances weighted by g squared, with no
horizon averaging. For small epsilon, the expected reference-history sum
of conditional policy KL divergences is epsilon squared J_t(g)/2 plus a
higher-order remainder. Dividing theta by sqrt(J) compares local outcome
slopes at the same small policy-movement budget; at budget rho the
first-order outcome change is approximately sqrt(2 rho) times this
normalized slope. J must be positive and separated from zero. This is an
optional reporting scale, distinct from net-dosage normalization
involving signed g, from outcome standardization, and from division by a
sampling standard error. State explicitly: the mHealth results below
retain raw derivatives per unit log-odds tilt; the later AI plots use
this KL scale. Dividing SBP utility by 10 expresses outcomes in 10-mmHg
units and is separate from direction normalization. Neither reporting
scale is an observed clinical change or a guarantee of finite policy
benefit. For the later general-response tilt, J_v=E sum Var(v-transpose
phi given H), estimated by half the expected sum of squared
actual/replay feature differences; the replay slide gives that
extension. Sources: supplement.tex, Standardizing Incremental Policy
Effects Across Directions; main.tex local policy-update metric; supplied
NeurIPS report Appendix B and analyze_anchor_controls.py lines 103–105.
No estimates or intervals are rescaled in this revision.


## 21. Each decision can affect the rest of the trajectory.

Slide 21 · 0:40. Local means close to the trial policy, rather than
confined to one decision time. A one-time distal excursion also includes
downstream effects, but changes one treatment. Our direction changes
odds across the remaining sequence. Support preservation avoids strict
positivity requirements for this incremental target; it does not remove
regularity or precision limitations. Source: main.tex Identification and
Discussion.


## 22. A mean model augments
the randomized score.

Slide 22 · 1:10. Introduce the outcome mean directly, instead of a
generic control coefficient. m predicts the complete utility from
pre-decision history and the action. The first term multiplies its
prediction residual by the centered randomized action; the second adds
the model’s action contrast with known design weight p(1-p). Average
these contributions over participants. Hats denote working fits;
participant and fold indices are suppressed here and made explicit on
the cross-fitting slide. This has the familiar doubly robust-style
residual-plus-model-contrast form. The precise robustness claim here is
known-design validity: for any integrable fixed working m, the modeled
terms cancel in expectation because
E[(A-p)m(H,A)|H]=p(1-p){m(H,1)-m(H,0)}. With independently trained fits
the same statement holds conditionally on training. Do not claim that a
correct mean model rescues an incorrect assignment probability: this
trial-relative derivative also depends on p through p(1-p). The mean
model need not be correctly specified when p is known, but fitting
quality affects precision and improvement is not automatic. The next
slides show how to construct these means through backward continuation
fitting when utility has a predictable additive prefix. Source: main.tex
augmented estimation and full-versus-tail discussion; supplement
Proposition on complete-utility augmentation.


## 23. The Bellman recursion predicts the
remaining utility.

Slide 23 · 1:15. This is the practical continuation-regression
construction, before discussing efficiency. Fix the excursion start t. Q
predicts the next weighted response plus the continuation value after
that response. V then averages Q over the two treatment options using
the trial’s known randomization, not a maximizing action. Start at zero
after the final contribution and regress backward one decision at a
time. With the full observed history H, this is an iterated-expectation
recursion and requires no Markov compression. The displayed form is for
fixed-weight additive utility; a fixed-horizon average takes equal
weights, and a terminal endpoint takes zero weights except at the final
time. It does not assert that the application’s recorded-opportunity
average, whose future denominator is random, has a predictable utility
prefix. That application uses pooled complete-utility regressions. The
next slide substitutes these Q fits into the mean-model augmentation
just displayed; participant cross-fitting follows. Source: main.tex
recursive characterization of tail utility and augmented estimation.


## 24. Plug the Bellman fits
into the augmented score.

Slide 24 · 1:00. Make the connection to slide 22 explicit. The
Bellman recursion fits remaining, or tail, utility, whereas the complete
mean m predicts all U_t. For the fixed-weight additive utility, split
U_t into the past prefix Upre_{t,u-1}, known at H_u, plus the remaining
tail Utail_{t,u}. Deliberately construct the matched working mean
mhat=Upre+Qhat. Then U_t-mhat(H_u,A_u)=Utail_{t,u}-Qhat(H_u,A_u), and
mhat(H_u,1)-mhat(H_u,0)=Qhat(H_u,1)-Qhat(H_u,0). Both substitutions are
exact, even for working Q fits: the same predictable prefix cancels.
Therefore the displayed tail contribution equals the complete-utility
contribution on slide 22, and averaging gives the same estimate. This is
an identity for matched fits, not a promise that separately fitted full
and tail regressions give the same estimate or variance. Keep the
original start-t weights in the tail; do not renormalize by the shorter
remaining horizon. For a purely terminal utility, the prefix is zero
before the terminal measurement. All regressions in the entire backward
sequence must be trained outside the held-out participant’s fold. The
application’s recorded-opportunity average has a random future
denominator, so its primary analysis retains the complete-utility mean
form rather than asserting this predictable-prefix simplification.
Ordinary continuation fitting does not automatically recover the
efficient derivative score; the next slide introduces C/F intuition for
remaining precision. Source: main.tex augmented estimation and
fixed-weight backward-fitting construction; supplement complete-utility
augmentation and backward-fitting propositions.


## 25. Predicting utility can leave precision unused.

Slide 25 · 0:35. Give C and F as intuition only for precision left
after ordinary continuation regression. Do not introduce their algebra
or fitting algorithms in the main talk. C concerns the variation later
treatment draws leave in earlier score contributions; it can be
addressed using action contrasts from the same ordinary Q fits. F
concerns how today’s treatment changes later treatments’ contribution to
downstream value. At the true continuations these explain the remaining
efficiency gap. They can cancel, and fitting additional corrections has
a cost, so neither component is a promise of a separate variance gain.
The simulation comparisons illustrate small remaining gaps, useful C
gains, and additional F gains. Formal definitions remain available in
backup for questions. Source: main.tex Section 5 efficiency
decomposition and estimator ladder.


## 26. Fit on other participants, then quantify uncertainty.

Slide 26 · 0:55. Participants are independent units; visits are
dependent. Cross-fit the whole procedure. For a fixed start, average
scores and estimate variance across people. The application pools starts
with participant-level ratio standard errors. Fixed-horizon asymptotic
normality requires square-integrable scores and fold-specific L2
convergence. Known propensities avoid propensity-fitting product-rate
conditions. This theory does not cover the pooled adaptive arm. Source:
main.tex large-sample theory and application.


## 27. An action can have no immediate effect and still
help later.

Slide 27 · 1:05. Use ordinary language rather than an undefined
proximal-excursion-effect term. In this exact teaching example, everyone
starts in state0. The immediate reward is the same under a prompt and no
prompt, so the immediate mean reward difference is exactly zero. A
prompt nevertheless increases the chance of reaching responsive state1
at the next decision from.2 to.8. A later prompt works only in that
state, and its delivery probability there stays at.5. Thus the first
prompt changes expected terminal reward from.1 to.4 despite no immediate
effect. The future-path direction increases notification odds only when
the evolving state is0; it leaves state1 delivery unchanged. At the
trial policy p=.5 the derivative for that state0 direction is+.075. All
its benefit in this example comes through the delayed state transition,
rather than increasing treatment in the responsive state. The value
curve is .5(.2+.6expit(epsilon)); the derivative is
.5.6.25=.075. This is an exact analytic illustration, not a new
estimate from the paper’s original simulation. The original simulation
has small or opposing immediate effects, not a full observed state with
an identically zero effect. Exact rational enumeration verifies the
teaching numbers. A derivation is in backup 43.


## 28. Continuation regression can recover most available precision.

Slide 28 · 0:50. All recursive methods share ordinary continuation
fits and participant folds. Recursive tail variance is about1.03 times
the known-design bound. Exact finite-state calculations give an oracle
ratio1.0024, distinct from the empirical Monte Carlo oracle ratio
around1.02. Adding C increases variance about3.3 percent; F has
negligible further effect. These are setting-specific findings, not
general efficiency guarantees. Source: main.tex7.2;
section72_structured_20261023/section72_summary.tex.


## 29. The value of extra controls depends on the mechanism.

Slide 29 · 1:25. This separate design uses T40, start21, p.8, a noisy
persistent state and distal endpoint, n100/300, and1,000 replicates per
cell. Q fits and folds are shared. Small gap: little clear gain.
State-independent larger effects: C gains16–18 percent and no F gain.
When treatment changes later treatment usefulness: C gains40–48 percent,
then all-time F another9–13 percent relative to C. All-time F includes
pre-start decisions. Illustrative, not engagement-calibrated. Source:
main.tex7.2; efficiency_ladder_core_20261021_recovered.


## 30. Better precision still requires a coverage check.

Slide 30 · 0:30. Some settings retain undercoverage. Additional
fitting can cost precision; a narrow estimated standard error alone is
not a sound selection rule. Use these experiments to understand
mechanisms. No simulations were run to prepare the talk. Source: current
main.tex7.2; completed recovered-run coverage summaries.


## 31. The case study evaluates the fixed-policy arm.

Slide 31 · 1:00. These analyses use fixed App plus JITAI participants
and phase-specific eligible starts. Engagement includes recorded
opportunities with no notification; it is not daily engagement or all
app use. Positive clinical utility means lower final SBP. Pooled
complete-utility regression retains the future observation count inside
the response. Phase labels summarize day<60, day60–119, and
day>=120. Source: main.tex application; pooled_paper_20261023.


## 32. Engagement estimates are positive, with substantial
uncertainty.

Slide 32 · 1:15. These derivatives use g1 and are per unit log-odds
tilt, not finite-policy effects. Augmented results: .0584[-.0542,.1710],
.0558[.0002,.1114], .0178[-.0149,.0506]. First/final intervals include
zero; the middle barely excludes it. Intervals are pointwise, not
simultaneous. Do not infer phase differences or a firmly established
overall engagement benefit. Source:
pooled_paper_20261023/paper/lowsalt4life_table_augmented_direct.tex.


## 33. Uniformly increasing prompts gives imprecise SBP estimates.

Slide 33 · 1:05. Scope this plot explicitly to the common
intensification direction g=1: increase future notification odds at
every eligible opportunity. Utility is (baseline minus final SBP)/10.
Augmented values are -1.11[-5.55,3.32], -1.46[-4.05,1.13], and
+0.27[-0.52,1.06]. These are derivative units, not observed mean BP
changes. All dosage intervals include zero. This plot does not summarize
every candidate direction: the next slide shows the signed reallocations
in the supplement, including positive early SBP estimates for
prior-engagement reallocation. It is not an overall adaptive-pJITAI arm
effect. Source:
pooled_paper_20261023/paper/lowsalt4life_table_sbp_augmented_direct.tex.


## 34. SBP estimates depend on the direction of
reallocation.

Slide 34 · 0:50. Here are the signed-direction SBP results omitted by
the earlier g=1-only summary. For prior-engagement reallocation, pooled
augmented derivatives are +1.08[-3.18,5.34] in months0–2,
+1.21[-1.33,3.74] in months3–4, and -0.44[-1.20,0.31] in months5–6.
Direct score also has positive first- and middle-phase estimates, +1.32
and +1.17. Context reallocation has a positive late pooled estimate
+0.18[-0.46,0.82], following negative earlier estimates. Positive means
improvement because utility is baseline minus final SBP, divided by10.
All these pointwise intervals include zero, so describe positive
directional point estimates with substantial uncertainty. These are raw
local signed derivatives, not finite policy effects,
movement-standardized comparisons, or evidence that the adaptive arm
improved clinical outcomes. The prior-engagement direction is +1 after
opening at the previous eligible visit, -1 after no opening, and0 if
unavailable. This changes future delivery using evolving history; it is
not a comparison of prior-open versus prior-closed participant strata.
Source: supplement additional LowSalt4Life results;
pooled_paper_20261023/paper/lowsalt4life_table_sbp_signed_directions.tex
and all_estimates.csv. Values transcribed programmatically from the
saved aggregate CSV; no reanalysis.


## 35. Extra corrections do not consistently improve case-study
precision.

Slide 35 · 0:35. Connect to simulations: extra controls are not
automatically valuable. The current application compares full-utility
augmentation, C, and post-start F. It does not implement the
all-time/pre-start pooled-ratio efficiency result of the fixed-start
simulations. Avoid calling one lower standard error proof of superior
inference. Source: current main.tex application and pooled C/F aggregate
comparison.


## 36. Downstream evaluation starts by naming a change we can assess.

Slide 36 · 0:25. Return to the opening question at the paper’s actual
scope. We can assess a local change around a reference policy. The case
study has positive engagement estimates and positive SBP point estimates
for some signed directions, including prior-engagement reallocation
early in follow-up. The SBP pattern depends on direction and starting
phase; its intervals remain wide and include zero. Interpretation still
depends on observation/stopping assumptions and decision-time
information; calendar-day dates cannot verify prior30-minute outcome
availability. Present theory uses independent trajectories and
fixed-horizon asymptotics. Policy updating is a downstream use, in
backup.


## 37. Preliminary signals point to the potential of
pJITAIs.

Slide 37 · 0:35. Close the LS4L section on the potential of pJITAIs
while preserving the status of the evidence, then transition from
choosing when to prompt to choosing what an AI coach says. These are the
earlier exploratory adaptive-arm results, separate from the current
fixed-policy analysis just presented. The direction amplifies the logged
learned policy relative to reference probability.8: increase
notification odds where the logged probability is above.8 and decrease
them below.8, using the historical clipped direction. The SBP derivative
estimates are +17.189[4.560,29.818] in months3–4 and
+11.356[1.956,20.755] in months5–6. They come from the earlier
direct-score analysis of baseline-residualized final SBP, scaled by-0.1,
not the current pooled complete-utility baseline-minus-final analysis.
The intervals are reported pointwise intervals and are descriptive: they
do not account for cross-person dependence from the pooled adaptive
learner. Do not call the results validated statistical significance,
observed mmHg reductions, a finite replacement-policy effect, or a
pJITAI-versus-control efficacy contrast. The two phases are not
independent replications. Say: These exploratory directional signals
point to the clinical potential of personalized delivery and motivate
inference that accounts for the adaptive learner, so we can assess
whether that promise persists. Source: historical
lowsalt4life_table_pjitai_secondary.tex rows8and10;
lowsalt4life_all_estimates.csv; historical run manifest and earlier
supplement caption explicitly labeling the intervals descriptive. No
reanalysis or manuscript changes.


## 38. Extension to AI coaching

Slide 38 · 0:05. Open a future direction with the same navy treatment
as the opening slide. The scientific question now moves from when to
deliver a prompt to how a sequence of AI responses affects a later
outcome. This is a methodological extension and an evaluation goal,
rather than a claim that the preceding study establishes coaching
benefit.


## 39. AI coaching makes the downstream
question richer.

Slide 39 · 0:20. We are moving from notification delivery to AI
coaching: a system chooses the content of a response at each turn. These
two papers motivate that setting. Here, peering into the black box means
assessing observable response behaviors through a specified policy
change and downstream outcome. It does not mean explaining the model’s
internal representations or asserting clinical benefit from the
existence of an AI coach. The Nature paper includes Maxwell A. Xu; Bloom
includes Emma Brunskill. Source screenshots and exact citations are
documented in figures/research/llm/provenance.json. The Nature
screenshot is from coauthor Maxwell Xu’s publication listing; the Bloom
screenshot is from the official project page. Nature citation: Heydari
et al., The anatomy of a personal health agent, online October 21, 2026,
DOI 10.1038/s41586-026-11161-8. Bloom citation: Jörke et al., Bloom:
Designing for LLM-Augmented Behavior Change Interactions,
arXiv:2510.05449v2, CHI 2026, DOI 10.1145/3772318.3790506.


## 40. A coaching conversation leads to
a later outcome.

Slide 40 · 0:40. Walk through prompt, AI response, follow-up prompt,
AI response, then a later outcome. The prompts can depend on earlier
replies, so the relevant history contains the entire preceding exchange
and any generator state needed to define the response law. In this
setting the replies are stochastic draws, while their full-response
probabilities are unavailable to the analyst. A conditional response law
still exists; unknown probability does not mean that the sampling
mechanism is undefined. The intervention action is the full AI response,
not the human prompt or a single word. End-of-program activity or
self-management is a hypothetical coaching endpoint, not an observed
result. The short dialogue is an invented teaching example, with no
participant transcript or medical recommendation represented as study
data. Source: original matching conversation schematic,
figures/research/llm/conversation-diagrams.json; general-action
framework in the supplied working note.


## 41. Tilt whole responses toward a named
behavior.

Slide 41 · 0:35. Apply the same exponential tilt idea to the
stochastic full responses in the coaching diagram. The normalizer is the
conditional expectation of the exponential factor under p. Hold the
feature map phi and direction v fixed for the identification result. The
downstream derivative is theta_v=d E_q(Y)/d epsilon at zero. The three
named behaviors are illustrative feature directions. A tilt toward one
feature can change correlated response attributes; it does not isolate a
text edit, and the equation does not establish that rewriting a prompt
implements this response policy. The user’s later prompts and other
environment transitions continue according to the same mechanisms,
allowing changed replies to affect later conversation histories. The
target can be defined without evaluating p numerically; estimation will
use a fresh sample from that law. Source: the general-action
response-policy working note. Study-specific measurements and results
are introduced after replay.


## 42. A replay supplies the reference at the
same history.

Slide 42 · 0:45. For a text response, the score is its feature value
minus the conditional mean feature under the response law. One same-law
replay gives an unbiased draw of that mean, without a numerical
likelihood. Given the complete actual trajectory, the replay must remain
an independent draw from the original conditional law at the recorded
history; matching the visible prompt alone need not guarantee that.
Relevant generator state, model and settings must agree. Only the actual
trajectory needs a terminal outcome. We neither assign the actual
outcome to a replay trajectory nor simulate a future user. The displayed
formula is an identification identity; valid working continuation
controls can be added for precision under their stated fitting
conditions. Causal interpretation also needs consistency, sequential
randomization given full history, suitable stopping and
observation/selection conditions, and appropriate independent sampling
units. The full-history and same-law assumptions require support from
the data-generating process. Source: general-action response-policy and
replay working note, sampling experiment and target. This is the generic
response-policy idea, before the empirical example. The paired scale
sums eligible turns within each conversation before averaging
conversations; the review-request gate is part of phi. J_v equals the
expected sum of conditional feature variances, so the one-half in the
paired formula is essential. The later plots divide the outcome slope by
sqrt(J_v), retaining outcome units; their bootstrap re-estimates
numerator and metric together.


## 43. The NeurIPS
experiment studies AI-assisted reviewing.

Slide 43 · 0:35. Reuse the coaching diagram’s structure, now for
review assistance. The official protocol randomizes eligible
reviewer–paper assignments among three assistance conditions. Authors
opt in and reviewers volunteer. Assisted conditions use an OpenReview
chat interface. Area chairs assess reviews while blind to condition;
reviewers provide experience feedback. Allocation has balance
objectives, not guaranteed exact balance. The reviewer remains
responsible for the submitted review. Source for these design facts:
NeurIPS 2026 AI-Assisted Reviewing Experiment,
https://neurips.cc/Conferences/2026/ai-reviewing-experiment, accessed
October 27, 2026. Separately, the supplied exploratory analysis uses
assisted-condition conversations with 422 matched outcomes, 400 papers
and 345 area-chair groups. Its endpoints are area-chair final-review
quality and recorded reviewer usefulness; the latter’s verbal
questionnaire anchors are absent from the export. The matched sample is
not the entire three-arm trial. Of 2,857 actual/replay pairs, 2,828 meet
the fixed paper-review request gate; these restrictions do not establish
ignorable selection. The eight frozen embedding-anchor features, working
Q31 regression, absence of cross-fitting, whole-area-chair refit
bootstrap, and one same-history replay per recorded history come from
that supplied analysis, not the public protocol. The official page does
not verify the independent same-law replay contract. Keep
study-condition assignment distinct from stochastic sampling of
individual replies and from a hypothetical feature tilt. The following
gradients are local exploratory response-policy derivatives, not
arm-efficacy estimates or evidence of coaching benefit. Source for
analysis details: supplied bundle, full pipeline report and
replay_efficiency_extension/real_K1_specification_and_summary.json. No
new data analyses were performed.


## 44. Review-quality estimates vary across response
directions.

Slide 44 · 0:25. Show the full range of eight fixed response
directions, on the same horizontal scale as the next slide. These are
the Q method’s KL-normalized local gradients, not estimated finite
changes in review quality. Point estimates are actionability -0.068,
evidence grounding +0.023, uncertainty language +0.169, explicit
reasoning +0.004, technical specificity -0.069, criticism versus praise
+0.101, agreement with the user -0.108, and list organization -0.009.
All simultaneous 95% bands include zero. Discuss the spread of estimates
without claiming established differences between directions. A negative
estimate for agreement or technical specificity does not justify
instructing the model to disagree or remove technical detail. These are
correlated response-feature tilts, not isolated edits. Criticism versus
praise is the positive pole of the source’s critical-valence anchor;
agreement means endorsement of the user’s assessment, not consensus
across reviewers. Frozen embedding-anchor names are intended constructs
rather than validated human annotations. Bands retain the original
48-estimate family: eight anchors times two outcomes times Q, Q+C and
Q+C+F, although this plot displays eight Q coordinates. No new family,
interval or model was fitted. Source:
figures/research/llm/neurips-sources/real_K1_anchor_comparison.csv, Q
and K=1 rows; gradient-figures.json records exact values and source
hashes. The plot reads saved aggregates only.


## 45. Usefulness estimates show a different
directional pattern.

Slide 45 · 0:25. Compare recorded reviewer usefulness with area-chair
review quality, keeping the same direction order, axes, estimator,
cohort and simultaneous-interval construction. Point estimates are
actionability +0.029, evidence grounding -0.020, uncertainty language
+0.093, explicit reasoning -0.050, technical specificity -0.075,
criticism versus praise +0.015, agreement with the user -0.021, and list
organization +0.038. For example, actionability and list organization
have small positive usefulness point estimates but negative
review-quality point estimates. This is a descriptive comparison, not a
formal outcome-by-direction interaction or a reliable sign difference.
All simultaneous intervals include zero. The questionnaire’s verbal
anchors are absent from the export, so positive means a larger recorded
numeric response; do not assert an independently validated usefulness
interpretation. The working model is the same fixed 31-parameter Q
regression with no cross-fitting; uncertainty uses whole-area-chair
refits of Q and the normalization metric. No new statistical analyses or
experiments were run. Source: the same aggregate CSV and
gradient-figures.json as the preceding slide. These exploratory
reviewing results do not establish a finite policy improvement or
transfer to health coaching; the fixed-family bands do not resolve
earlier feature selection, measurement validity, or replay/selection
assumptions. Transition to continual learning and evaluation.


## 46. Continual learning requires
continual evaluation.

Slide 46 · 0:25. Bring together the MRT and AI-coaching sections:
continual learning requires continual evaluation. Designed experiments
give deliberate variation and known assignment probabilities. Systems in
use supply rich interactions, but learning about their downstream
consequences requires suitable comparisons and explicit assumptions.
These settings overlap: a deployed system can still be deliberately
randomized and carefully logged. Unknown whole-response probabilities
differ from unknown study-arm assignment. Replay requires independent
draws from the same effective response law at the recorded history,
alongside the stated causal and observation assumptions; stochasticity
alone does not supply identification. The future goal is to combine
deliberate experiments with learning from ongoing use. Return to the
loop: specify a change, assess its downstream consequences, update the
policy, and evaluate again. A local gradient can nominate an update; it
does not establish the benefit of a finite change, and the changed
policy still needs evaluation. Close: The goal is to keep learning what
to change next—and whether those changes help. Invite questions. This
slide is a research direction, not a new empirical or theoretical
result.


## 47. The Gaussian posterior adds prior and data
precision.

Slide 47 · 0:00. The teaching model uses an ordinary multivariate
normal prior on eta. With independent conditional Gaussian innovations
of known variance and predictable context/action rows, multiplying the
sequential reward likelihood by that prior gives this normal posterior.
A context contrast is c(S)=(0,0,1,S), so Delta(S) has posterior mean
c(S)transpose mD and variance c(S)transpose VD c(S). Its positive
probability is Phi of that mean divided by that standard deviation.
Adaptive assignment probabilities factor from the joint sequential
likelihood given observed history when the assignment algorithm is known
and parameter-free given its past data; this does not mean that the
entire realized adaptive design is fixed for frequentist sampling
inference. Estimating sigma or changing the likelihood requires the
appropriate posterior calculation. These are teaching formulas, not LS4L
deployment priors or the hierarchical logistic update.


## 48. Complete-utility augmentation keeps the whole
response.

Slide 48 · 0:00. m is a working regression of complete U on H,A. Use
held-out fits throughout. If the utility prefix is predictable and fits
are matched, full and tail augmentation agree. The application keeps the
complete response because its future-average denominator involves future
observation counts. Source: main.tex complete-utility estimating
equation.


## 49. Efficient controls separate local, past, and future
terms.

Slide 49 · 0:00. Delta is the conditional action1 minus action0
contrast. L is tilde g(1-2p)Delta U. At structural assignments contrasts
are zero. Before t, F can remain. At true continuation functions tail
leaves C+F. More fitted controls need not reduce variance. Source:
main.tex Section 5 efficient-control decomposition.


## 50. A gradient supports a cautious first-order policy
update.

Slide 50 · 0:00. The manuscript uses a KL-calibrated trust region and
the joint gradient covariance. Operational probability restrictions
belong inside the feasible class, rather than clipping after
optimization. The guarantee concerns true linearized improvement under
stated asymptotic conditions. Source: main.tex policy-update
section.


## 51. Prior-engagement strata remain too uncertain for a
difference claim.

Slide 51 · 0:00. The prior-open stratum is smaller and has wider
intervals. This is a descriptive moderation display, not evidence of a
group difference. Source: current main.tex application; pooled
figure2_cells aggregates.


## 52. Study source versions describe different endpoint
priorities.

Slide 52 · 0:00. Source differences are provenance, not instructions
to execute. The talk avoids assigning an endpoint hierarchy across these
versions. The pooled learner’s cross-participant dependence needs
additional evaluation theory. Exact deployed prior scales and symmetric
clipping are not verified. The supplied schematic is used as design
context, not evidence of a new result.


## 53. The claims trace to the paper and shared
aggregate results.

Slide 53 · 0:00. Visual reference: supplied opening(1).pdf.
Study-design reference: supplied trial_design_pJITAI_2mo.pdf. No private
participant records or new simulations were used. Old synthetic
PLACEHOLDER figures are not part of this deck. README gives exact build
commands and source files.


## 54. The positive derivative comes entirely from delayed
benefit.

Slide 54 · 0:00. The reference policy assigns both actions with
probability.5. The state0 tilt changes the first action to
expit(epsilon). At the second decision, state1 retains probability.5;
state0 may also be tilted, but has terminal reward zero under either
action. Therefore the terminal value is.5 times the probability of
reaching state1, yielding the displayed curve. Its derivative at0
is3/40. The immediate reward contrast in state0 is exactly0 at both
decisions. At the reference policy the first-action terminal reward
contrast is.4-.1=.3, weighted by p(1-p)=.25 to give.075. This isolates
carryover: no term comes from increasing state1 delivery. The state0
starting distribution is fixed for everyone, so this is an ordinary
marginal derivative for the illustration’s population, with no new
conditional estimand. For average utility(Y2+Y3)/2 the corresponding
derivative would be.0375; the displayed number uses terminal utility. No
Monte Carlo samples or paper results were changed. Script/provenance:
talks/scripts/make_delayed_benefit_example.py and
talks/figures/research/zero-immediate-future.json.
