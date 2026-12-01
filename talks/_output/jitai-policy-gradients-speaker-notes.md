# Speaker notes

Source: `jitai-policy-gradients.qmd`


## 1. Did the RL Work? Testing Local Policy Improvement in mHealth

0:30. Introduce the scientific question: how can we assess the downstream impact of an intervention that learns to personalize its delivery? The talk follows one motivating study from the trial design to the causal target and its evaluation.


## 2. mHealth interventions for chronic illness

Slide 2 · 0:50. People living with chronic illness manage their
health throughout daily life, much of it between clinic visits. Mobile
health interventions use phones and wearables to bring support into
those everyday settings. This illustration follows one person from a
clinic visit through home, shopping and time outdoors. Support might be
a reminder, practical guidance or encouragement. The design goal is to
tailor the content, the moment of delivery and the type of support to
the person. This creates the decision problem for the next slide: what
support should the system offer, when, and to whom? The original
AI-generated illustration was approved by the user; the person and
messages are conceptual, not study records or evidence of clinical
effectiveness. Asset source and hash are recorded in
figures/research/mhealth-intro.json. Background framing: d3center
mobile-health overview, https://d3c.isr.umich.edu/mobilehealth/.


## 3. pJITAI: learning and decision algorithms

Slide 3 · 1:10. Use the clinical setting from the preceding slide to
introduce the pJITAI learning and decision algorithms. At a decision
opportunity, the system takes current context and participant identity
and chooses an action intended to improve its reward. Participant ID
indexes a participant-specific parameter or learned rule; it is not a
numeric predictor. Separate the learning algorithm, which updates the
learned model or value function from logged experience, from the
decision algorithm, which uses the current model and context to select
or randomize an action. Data from other participants can also inform the
learning model through pooling. This architecture does not require a
particular reward model or a Bayesian posterior. LS4L supplies the
concrete example on the next slides. Thompson sampling is one
algorithmic choice; other reinforcement-learning methods, including
randomized least-squares value iteration (RLSVI), can also build pJITAIs
and can incorporate future rewards. RLSVI was not deployed in LS4L. An
observed learning reward is not automatically a validated clinical
surrogate. The SVG is a conceptual diagram, not data or empirical
results.


## 4. LowSalt4Life: clinical goal, intervention goal, and design

Slide 4 · 1:45. Present the clinical objective, intervention
objective, and actual design together. The clinical aim is lower sodium
intake and improved blood pressure. The intervention encourages use of
the LowSalt4Life app when a grocery-store or restaurant visit creates an
opportunity for support. The supplied original figure is embedded
unchanged: app only versus app plus JITAI initially, then at two months
the intervention group is randomized to the fixed JITAI or personalized
JITAI strategy. Repeated send/no-send decisions provide reward feedback;
there is no separate MRT-methods introduction. The proximal reward asks
whether the participant opens the app within 30 minutes of
randomization, including when no notification was sent. This is a
two-month strategy transition within six months of follow-up, not a
two-month total study. The figure labels urinary sodium primary and
blood pressure among secondary outcomes, while a later protocol gives a
different endpoint hierarchy. Preserve the original labels and describe
the goals without merging these source versions. The attached file is
byte-identical to the previously supplied trial_design_pJITAI_2mo.pdf;
opening-assets.json records the source and rendering hashes. Sources:
user-supplied original figure; Gonzalez et al. study context; Dorsch et
al. protocol.


## 5. Learning algorithm: hierarchical logistic regression

Slide 5 · 1:45. This replaces the continuous Gaussian teaching
example with a compact representation of the hierarchical Bayesian
logistic model reported for LS4L. R is binary 30-minute app opening; i
identifies a participant and u a decision. The learning algorithm
updates a joint posterior for population and individual reward-model
parameters from accumulating contexts, actions and outcomes. The
separate population and individual feature vectors matter: the deployed
model does not give every population interaction an individual
counterpart. The population dictionary includes selected main effects,
context pairs, treatment-by-context terms, treatment with two contexts,
and period-specific versions; individual random effects have a more
limited interaction dictionary. Context includes week timing, day
timing, situation, weather and past-week app opening; age and gender
have separate inclusion rules. This is a compressed structural
representation, not a full reproduction of the selected design matrix.
No particular deployed random-effect prior family or numerical prior
scales are asserted. Logistic updating is nonconjugate; posterior
computation replaces the old exact normal-prior/normal-posterior
calculation. The report discusses computational posterior sampling and
monitoring. Learning the proximal reward model does not itself establish
improved downstream health. Source: Gonzalez et al., Practical
considerations when designing an online learning algorithm for an
app-based mHealth intervention, arXiv:2511.08719v1, Sections 2 and 3.3
and Figure 3. Mention orally: model parameters update at months 2 and 4,
while action probabilities can still vary with current context between
updates. Pooling across participants also creates dependence that
matters for downstream inference.


## 6. Decision algorithm: Thompson sampling

Slide 6 · 1:30. Combine posterior uncertainty and action selection
without assuming a normal posterior. For each joint posterior draw of
the population effects and this participant’s deviations, compute the
predicted opening probability for send and no send at the current
context. Use the same parameter draw for both actions; separate
independent draws would not give the stated posterior probability of a
treatment benefit. The proportion of draws favoring send estimates the
posterior probability shown. This is the basic Thompson-sampling rule;
soft versions can replace the hard comparison with a smooth rule. The
soft-version sentence is a conceptual extension, not a claim about a
particular deployed smoothing implementation. In practice, operational
modifications are applied before logging the final send probability p_iu
and drawing the send/no-send action. Throughout the talk, p denotes the
action probability used for randomization. The current posterior uses
the latest learning data available to the algorithm, including pooled
information from other participants; do not identify that information
with only this participant’s observed history. The later paper setup
suppresses i and defines p_u(H_u) for its reference policy, with
independent participant trajectories as a separate inference assumption.
This is the probability form of two-action Thompson sampling; without
bounds it is equivalent to drawing a model and selecting its maximizing
action, apart from tie handling. The 80-of-100 statement is a simple
illustration, not observed study results or a claim about the
computational draw count used in LS4L. The report verifies a .95 upper
bound; do not infer a symmetric .05 lower bound from that. Posterior
learning and decision making are separate operations, and the current
context can change the decision probability between parameter-update
batches. Thompson sampling is the choice in LS4L, not the definition of
a pJITAI or the only RL algorithm available. Source: Gonzalez et al.,
Sections 3.3 and 4.1. The learning posterior is computed rather than an
exact conjugate normal update.


## 7. Did the learned policy improve engagement and health?

Slide 7 · 0:45. Orient evaluation around both goals before turning to
the paper. In LS4L, near-term app opening is the reward used for
learning, while the clinical motivation includes downstream sodium and
blood-pressure outcomes. We must evaluate engagement over follow-up and
clinical benefit rather than assuming the learning reward is a
sufficient surrogate for health. These are evaluation goals; do not
imply the deployed learner directly optimized both outcomes or that all
RL algorithms use only immediate rewards. The next exact example shows
why an immediate response and a future outcome can tell different
stories. After the example, the paper answers a local version of the
broader learned-policy question, rather than overall adaptive-arm
efficacy.


## 8. A prompt can help now and hurt engagement later.

Slide 8 · 1:40. Motivate downstream evaluation with an immediate
benefit and a later negative effect. Sending a prompt increases opening
now from .20 to .40, an immediate gain of 20 percentage points. In the
hypothetical mechanism, a prompt also reduces later receptivity from .80
to .20; notification burden or fatigue is an illustrative explanation,
not an observed LS4L finding. A later prompt is delivered with
probability .50, and opening at that decision occurs only when the
person is receptive and the prompt is delivered. Later opening is
therefore .40 without the first prompt and .10 after it, a loss of 30
percentage points. A policy can improve its immediate reward while
worsening engagement later. Keep both time-specific effects visible
rather than averaging them into an undefined effect. Downstream
engagement is not itself a clinical endpoint, and no blood-pressure
effect is asserted. For the exact analytic version, total utility is the
number of openings across the two decisions, U=Y2+Y3. Reference
treatment probabilities are .50 and the direction tilts delivery only in
state 0, leaving responsive-state later delivery unchanged. The raw
future-path derivative for total openings is -.025, combining an
immediate component +.050 and a later component -.075; Backup 44 gives
the full derivation. After the score identity, slide 15 uses another
hypothetical example to compare uniform increases with engagement-based
reallocation. All probabilities are hypothetical. There are no new
clinical-data analyses or Monte Carlo simulations. Backup 44 and
immediate-delayed-tradeoff.json give the exact specification and
rational-enumeration check.


## 9. Translating broad clinical question into a minimal-assumption policy improvement question

Slide 9 · 1:15. Strategy randomizations motivate an arm-level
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


## 10. What would a better policy do?

Slide 10 · 2:10. Our goal is to learn which changes to the
notification policy would improve outcomes people care about. Pick a
starting visit t and a downstream utility, such as average app opening
over the remaining visits. The trial tells us the probability of sending
at each visit. A candidate policy uses the same clinical dynamics and
can change delivery from t onward. P_q and P_p are the trajectory laws
under the candidate and trial policies. With positive epsilon, the first
term rewards higher expected utility and the KL term penalizes
departures from the trial. Small epsilon keeps the optimum close to the
trial policy. At a randomized visit the solution multiplies the trial
send odds by the displayed exponential factor; Delta-epsilon is the
regularized continuation contrast for the two actions. As epsilon
approaches zero it becomes the difference on screen: send now or
withhold now, in the same history, then follow the trial policy. This
includes what the prompt does to later engagement. If we knew that
difference everywhere, we would know which way the optimal policy
initially moves. What change could we evaluate without first learning
that entire function? For the finite-tilt definition, see backup 15
(page 49).


## 11. Replace unknown treatment effect Δ with known directions g

Slide 11 · 1:30. We can name a change the team might actually deploy.
More notifications everywhere and a shift from restaurants toward
grocery stores answer different questions. Both are specified before
looking at the response. The direction g expresses that scientific
choice. We do not assume it estimates the unknown advantage, or even
gets its sign right. The trial will tell us how utility changes along
it. In the equation p_u(h) is the trial send probability given the full
observed history before the action. Decisions before t retain the trial
policy, as do structural assignments at probabilities zero or one. For
example, at a grocery visit with trial probability .8, g=1 and
epsilon=.1 give a send probability of about .816. What would it take to
estimate mean utility if we made that change at every remaining
visit?


## 12. Expected utility under the tilted policy

Slide 12 · 2:00. Fix a nonzero tilt in the direction we just chose.
The left side is the mean utility if that policy were used. The right
side writes it using trial data. For a send, use the ratio of the send
probabilities. For a skip, use the ratio of the skip probabilities.
Decisions before t retain the trial policy, and a structural assignment
contributes a factor of one. If useful, consider raising the send
probability from .5 to .6. A single send has weight 1.2 and a single
skip has weight .8. Over ten visits the all-send path gets weight 6.19
and the all-skip path gets weight .11. Both paths are equally likely
under the trial, but their contributions to the weighted mean can be
very different. A study team considering a small adjustment might first
ask which way mean utility moves as it leaves the trial policy.


## 13. We target the derivative at the trial policy

Slide 13 · 2:00. So we target the derivative. The numerator is mean
utility under a tilt of size epsilon minus mean utility under the trial.
Divide by the size of the tilt and let it go to zero. This defines the
future-path incremental excursion effect. To estimate it, differentiate
the product on slide 12 analytically. At zero every factor is one, so
the product rule adds one contribution per decision. Each contribution
is the centered action multiplied by g for that history. Weight each
participant’s utility by this sum and average across participants.
Precision can still depend on the horizon. A positive slope supports a
sufficiently small positive tilt. Source: main.tex estimand definition
and score-identification theorem.


## 14. The derivative is an overlap-weighted contrast

Slide 14 · 2:00. To get the first line, fix a randomized history. A
send occurs with probability p and has centered action 1-p. A skip
occurs with probability 1-p and has centered action minus p. Taking the
conditional mean of utility times that centered action gives p(1-p)
times the difference between the two conditional mean utilities.
Multiply by the prespecified g and add across visits. Delta in the
second line compares sending with skipping now and following the trial
policy thereafter. It is the limit of the regularized continuation
contrast as the tilt goes to zero. The overlap weight is the trial
variance of the binary action. At a deterministic visit the centered
action is zero, so the contribution is zero without needing a mean for
an unobserved action. The next example takes p equal to one-half
throughout and varies the direction g.


## 15. Uniform increases versus reallocation by engagement

Slide 15 · 1:50. A second hypothetical example shows why the
prespecified policy direction matters. Before a two-decision window,
record S=+1 if the person opened the app and S=-1 otherwise; the two
groups are equally common. Hold this observed marker fixed across the
two decisions. It is an illustrative pre-window engagement marker, not
the paper’s dynamically updated previous-eligible-visit state or the
learner’s past-week feature. Each action is randomized with probability
.5. At either decision the opening probabilities are .50 without a
prompt and .70 with one for S=+1; they are .30 without and .10 with one
for S=-1. Prompts help one group and backfire in the other by
assumption, not by an observed LS4L finding. One exact model is
Pr(Y_{u+1}=1|S=s,A_u=a)=.4+.1s+.2sa for u=1,2, with conditionally
independent outcomes and no carryover. U=Y2+Y3 counts total openings.
The score identity gives theta=2.25E[g(S)*.20S]. With g=1, the
equally weighted +.20 and -.20 treatment contrasts cancel, giving zero.
With g=S, the negative-state contrast is multiplied by -1, giving two
positive contributions and a total derivative +.10. For positive
epsilon, g=1 increases delivery odds in both groups; g=S increases odds
after prior opening and decreases them otherwise. In this balanced
symmetric toy the latter even preserves average prompt probability .5 at
every epsilon, so it is a pure reallocation. Both directions have
squared path-KL norm J=.5, although the displayed slopes are raw, not
KL-normalized. The reference expected total utility is .8. The uniform
value remains .8; the signed value is .6+.4 expit(epsilon). A positive
derivative indicates sufficiently small local improvement in this
assumed model, not an observed benefit or the value of a finite
replacement policy. No state-dynamics assumption is imposed on the paper
by choosing a simple teaching model. The earlier immediate-versus-later
example remains on slide 8 with its exact derivation in backup 44.
Sources: scripts/make_signed_direction_example.py;
figures/research/signed-direction-example.json; main.tex score identity
and direction definitions. No clinical data, fitted models, or Monte
Carlo experiments are used.


## 16. Augmenting the score with a fitted outcome mean

Slide 16 · 1:40. The first term weights the residual in complete
utility by the centered randomized action. The second term adds the
fitted action contrast with the design weight p(1-p). Average the
contributions over participants. The trial probabilities are known. For
any fixed integrable working fit, the conditional mean of its
centered-action term is p(1-p) times its action contrast, so the fitted
terms cancel in expectation. The same argument applies conditionally to
a fit trained on other participants. Predictions affect precision. In
the engagement application the number of recorded future visits is
random, so we fit the complete utility directly. With a fixed-weight
sum, we can instead construct the same kind of working mean from a fit
to the remaining utility.


## 17. Fitting the remaining utility backward

Slide 17 · 1:40. At decision u the contributions from t to u−1 are
already in the history. Only the remaining utility needs to be
predicted. At the last visit, regress the last weighted response on the
history and observed action. Predict it under both actions and average
those predictions with the known trial probabilities. Move back one
visit. Its regression response now includes the next weighted response
and the fitted value at the next history. Repeat to t within the
training fold, keeping the original utility weights. Add the observed
prefix to the fitted Q to obtain the complete-utility prediction for a
held-out participant. The prefix cancels from the fitted send–skip
contrast. Even with the true continuations, tail augmentation can leave
variation explained by past and future policy scores. Multiplying the
same action contrast by the accumulated past score supplies C. For F we
need the action contrast in the product of utility and the remaining
future policy score. Future scores depend on the histories reached after
the current action. The next slide writes out those two terms. Source:
manuscript sections on tail regression and the efficient controls.


## 18. Efficiency theory guides additional precision gains

Slide 18 · 2:05. The backward fit gives the action contrast needed
for C. The equations show how C and F enter the remaining control even
when the continuation means are known. C_{t,k} is the accumulated past
policy score times the conditional action contrast in complete utility.
F_{t,k} is the conditional action contrast in utility multiplied by the
remaining future policy score. Keep the entire product inside Delta for
F: future histories, directions and assignments can depend on A_k.
G_{t,k} is the sum of tilt scores from t through k, with empty sums
zero; the full score is G_t=G_{t,T}. Delta is the action1 minus action0
conditional-mean contrast under the reference trial law. At structural
assignments define the contrast to be zero. These are theoretical
coefficient functions without hats; the extra control subtracts
sum_k[C_{t,k}+F_{t,k}]{A_k-p_k(H_k)} from the tail/local contribution.
There is no extra g or overlap factor in the displayed C/F definitions.
C=0 for k at or before t, F=0 at the final decision, and before t the F
term can remain because earlier actions affect later tilted-score
contributions. The remainder form for F is exactly the paper’s
Delta_k[U_t sum_{u>k} tilde_g_{t,u}(A_u-p_u)]. C can use ordinary
Q-fit contrasts; F requires the additional future-score continuation
work described in backup. At true continuations C and F explain the
remaining efficiency gap. They can cancel and fitting corrections has a
cost, so neither guarantees a separate precision gain. The next
simulations show small gaps, useful C gains and additional F gains. The
full L/C/F decomposition remains in backup 40. Source: main.tex Section
5 efficiency decomposition and estimator ladder. No model fits or
analysis were run for this definition slide.


## 19. Standard cross-fitting for inference

Slide 19 · 1:30. Participants are independent units; visits are
dependent. Cross-fit the whole procedure. For a fixed start, average
scores and estimate variance across people. The application pools starts
with participant-level ratio standard errors. Fixed-horizon asymptotic
normality requires square-integrable scores and fold-specific L2
convergence. Known propensities avoid propensity-fitting product-rate
conditions. This theory does not cover the pooled adaptive arm. Source:
main.tex large-sample theory and application.


## 20. Control gains depend on the state dynamics.

Slide 20 · 2:25. Name the three data-generating mechanisms before
interpreting the control gains. All share L_{u+1}=.98 L_u+(b+kappa
L_u)(A_u-.8)+eta_u, with U=L41+xi, horizon40, tilt starting at21, and
g=1 from21 onward. L1 is N(0,1); independent state innovations have
SD.10 and distal measurement noise has SD1. The plotted results use
n100/300 and1,000 saved replicates per cell, with matched Q fits and
folds. The weak additive case has b=.1 and kappa=0, leaving little
remaining oracle variance to remove. In the C-sufficient additive case
b=.5 and kappa=0: treatment shifts state additively, while later
treatment responsiveness is independent of the changed state. State
shifts still persist through rho=.98, so this is not a no-carryover
model. The true F correction is identically zero, and after true
tail/local augmentation C captures the remaining oracle gap. Increasing
b makes the past-score correction larger, producing fitted C gains
of16–18percent with no additional F gain. In the state-dependent case
b=.5 and kappa=-.3, treatment changes L and hence later responsiveness
b-.3L. The future-score correction captures this additional dependence.
Fitted C gains are40–48percent; adding all-time F gives
another9–13percent relative to C. Those percentages use successive
denominators and must not be added. All-time F includes controls before
the tilt starts, because earlier actions change states relevant to later
tilted decisions; these mean-zero controls do not change the policy
before t. C sufficiency refers to the remaining oracle gap in this
model, not a guarantee for arbitrary fitted controls or other dynamics.
The finite-sample weak-case C gain can be negative despite a small
positive oracle opportunity. Intervals on this plot quantify paired
Monte Carlo uncertainty in variance ratios, not clinical effect
confidence intervals. This stylized continuous-state simulation is not
calibrated to app engagement, and its convenient Markov form is an
illustration rather than an inference assumption of the paper. Mention
orally if useful: in the nonzero-F setting recursive-tail coverage
is92.9% and92.4% for n100/300, and tail+C+F coverage is93.6% and95.3%.
Precision gains do not guarantee reliable finite-sample inference.
Sources: efficiency_benchmarks.tex; frozen
efficiency_ladder_core_20261021_recovered manifest and
paired_comparisons.csv; matching frozen design source. No simulations,
model fits or participant-data analyses were run for this slide
edit.


## 21. The case study evaluates the fixed-policy arm.

Slide 21 · 1:35. These analyses use fixed App plus JITAI participants
and phase-specific eligible starts. Engagement includes recorded
opportunities with no notification; it is not daily engagement or all
app use. Positive clinical utility means lower final SBP. Pooled
complete-utility regression retains the future observation count inside
the response. Phase labels summarize day<60, day60–119, and
day>=120. Adding C or post-start F gave no consistent precision
benefit with the shared continuation fits and folds; state that upfront
and focus subsequent slides on the clinical and engagement estimates.
These application controls differ from the all-time/pre-start F controls
in the simulations. A lower observed SE alone does not establish better
inference. Source: main.tex application; pooled_paper_20261023.


## 22. Engagement estimates are positive, with substantial uncertainty.

Slide 22 · 1:45. These derivatives use g1 and are per unit log-odds
tilt, not finite-policy effects. Augmented results: .0584[-.0542,.1710],
.0558[.0002,.1114], .0178[-.0149,.0506]. First/final intervals include
zero; the middle barely excludes it. Intervals are pointwise, not
simultaneous. Do not infer phase differences or a firmly established
overall engagement benefit. Source:
pooled_paper_20261023/paper/lowsalt4life_table_augmented_direct.tex.


## 23. Uniformly increasing prompts gives imprecise SBP estimates.

Slide 23 · 1:25. Scope this plot explicitly to the common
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


## 24. SBP estimates depend on the direction of reallocation.

Slide 24 · 1:15. Here are the signed-direction SBP results omitted by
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


## 25. Exploratory estimates suggest lower engagement and lower SBP

Slide 25 · 1:05. Close the LS4L section by showing both outcomes from
the earlier exploratory adaptive-arm analysis, then transition from
choosing when to prompt to choosing what an AI coach says. The direction
amplifies the logged learned policy relative to reference probability
.8: increase notification odds where the logged probability is above .8
and decrease them below .8, using g_u(H_u)=clip((p_u(H_u)-.8)/.05,-1,1),
where p_u(H_u) is the logged notification probability. Clipping caps the
direction at -1 and +1: it equals +1 for p at least .85, -1 for p at
most .75, and zero at .8. The .05 width and .8 reference agree with the
historical saved run manifest and code. App-opening derivatives are
-0.125 [-0.238,-0.011] in months 3–4 and -0.083 [-0.147,-0.018] in
months 5–6. SBP-improvement derivatives for the same rows are +17.189
[4.560,29.818] and +11.356 [1.956,20.755]. Positive SBP improvement
means lower final SBP, because the historical utility is
baseline-adjusted final SBP multiplied by -0.1. Thus the point estimates
suggest less engagement alongside improved SBP, rather than increased
SBP. These are earlier direct-score estimates, separate from the current
fixed-policy pooled complete-utility analysis of baseline-minus-final
SBP. Do not compare the raw magnitudes across the two analyses or treat
engagement as a validated clinical surrogate. The reported pointwise
intervals for both outcomes are descriptive and omit cross-person
dependence from the pooled adaptive learner. Do not call them validated
statistical significance, observed mmHg reductions, finite
replacement-policy effects, or pJITAI-versus-control efficacy contrasts.
The phases are not independent replications. Discuss the additional
inference orally. Source: historical
lowsalt4life_table_pjitai_secondary.tex rows 8 and 10;
lowsalt4life_all_estimates.csv; application_lowsalt4life/analysis.py
add_distal_utilities; historical run manifest. No reanalysis or
manuscript changes.


## 26. The future of mHealth: AI health coaches

Slide 26 · 0:10. Open a future direction with the same navy treatment
as the opening slide. The scientific question now moves from when to
deliver a prompt to how a sequence of AI responses affects a later
outcome. This is a methodological extension and an evaluation goal,
rather than a claim that the preceding study establishes coaching
benefit.


## 27. AI Health Coach: behavior change through guided stochastic conversation

Slide 27 · 0:35. We are moving from notification delivery to AI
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


## 28. A coaching conversation leads to a later outcome.

Slide 28 · 1:00. Walk through prompt, AI response, follow-up prompt,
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


## 29. Stochastic responses enable inference on incremental effects through replay

Slide 29 · 1:00. Apply the same exponential tilt idea to the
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


## 30. A replay supplies the reference at the same history.

Slide 30 · 1:20. For a text response, the score is its feature value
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
response-policy idea, before the empirical example. Keep this slide
focused on how replay centers the score. Introduce the paired
policy-movement metric on the normalization slide immediately before the
area-chair review-score plot.


## 31. The NeurIPS experiment studies AI-assisted reviewing.

Slide 31 · 1:10. Reuse the coaching diagram’s structure, now for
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
and 345 area-chair groups. The endpoint shown here is the area-chair
score of final-review quality. The matched sample is not the entire
three-arm trial. Of 2,857 actual/replay pairs, 2,828 meet the fixed
paper-review request gate; these restrictions do not establish ignorable
selection. The eight frozen embedding-anchor features, working Q31
regression, absence of cross-fitting, whole-area-chair refit bootstrap,
and one same-history replay per recorded history come from that supplied
analysis, not the public protocol. The official page does not verify the
independent same-law replay contract. Keep study-condition assignment
distinct from stochastic sampling of individual replies and from a
hypothetical feature tilt. The following gradients are local exploratory
response-policy derivatives, not arm-efficacy estimates or evidence of
coaching benefit. Source for analysis details: supplied bundle, full
pipeline report and
replay_efficiency_extension/real_K1_specification_and_summary.json. No
new data analyses were performed.


## 32. Normalization compares equal amounts of policy change.

Slide 32 · 1:20. Introduce normalization here, immediately before the
area-chair review-score plot, after the response-policy tilt,
same-history replay identity, and NeurIPS study design. Different
features and directions can have arbitrary scales: multiplying v by a
positive constant c multiplies the raw derivative by c and J by c
squared. Dividing by sqrt(J) therefore compares directions at the same
small amount of policy movement. J_v is the expected sum of conditional
feature-score variances Var(v-transpose phi(H,R)|H). Independent
same-law actual/replay pairs identify it as one-half the expected sum of
squared feature differences. Keep the square inside the sum over turns
and retain the factor one-half. Sum eligible turns within each
conversation before averaging conversations; the review-request gate is
part of phi. J must be positive and separated from zero. The expected
reference-history sum of conditional KL divergences is approximately
epsilon squared J_v/2. At small KL budget rho, the first-order outcome
change is approximately sqrt(2 rho) times the normalized gradient.
Normalization changes the policy-movement scale while retaining the
outcome’s units; it does not standardize outcome variances or divide by
a sampling standard error. The plotted gradients retain the units of the
area-chair review score. The earlier mHealth estimates remain raw
derivatives per unit log-odds tilt; dividing SBP utility by 10 sets
10-mmHg outcome units. For binary treatment, the corresponding metric is
J_t(g)=E sum p_u(H_u){1-p_u(H_u)}g_u(H_u)^2. Neither scale guarantees
finite-policy benefit. The saved AI bootstrap re-estimates numerator and
metric together. Sources: supplement.tex Standardizing Incremental
Policy Effects Across Directions; main.tex local policy-update metric;
supplied NeurIPS report Appendix B and analyze_anchor_controls.py lines
103–105. No estimates or intervals are rescaled in this revision.


## 33. Area-chair review scores: local policy gradients

Slide 33 · 1:05. Show eight fixed semantic directions plus the
separately evaluated Flesch reading score for area-chair review quality,
then move to the conclusion. Appendix slides 45–47 define the semantic
scores and both poles; appendix 48 (backup 14) defines Flesch reading.
All displayed slopes are KL-normalized and intervals are pointwise 95%.
Uncertainty language is +.169 [.030,.309]; original Flesch readability
is +.123 [.019,.226]. The other seven semantic intervals include zero.
The Flesch baseline uses the original prose preprocessing and
zero-extended English/scorable feature in the supplied report; the later
prose-extraction and scorability-preserving analyses are separate
sensitivity specifications. It uses the same 422 conversations, 345
area-chair groups, one replay per history, and unchanged fixed Q31
history OLS. It was evaluated as a separate fixed positive FRE/10
direction, without learning a nine-feature mixture. The eight-anchor
limits come from pointwise_95_low/high in real_K1_anchor_comparison.csv,
using refit-bootstrap standard deviations. The Flesch limits come from
pointwise_95_lower/upper in Flesch_original_intervals.csv, using full
Q/metric plug-in AC-cluster influence standard errors. These are both
saved normal/Wald intervals, with their distinct standard-error methods
preserved. The original Flesch percentile-bootstrap interval [.016,.218]
is also positive. Caveat to say orally: intervals are exploratory, not
simultaneous, and do not adjust for earlier feature, outcome or model
exploration. Original joint bands remain in the saved sources. Scores
describe correlated feature tilts, not isolated edits or finite-policy
improvements. Evidence, reasoning and technical-detail scores do not
verify correctness; criticism means critical rather than praising
language, and agreement is with the user. The Flesch score also
incorporates English applicability and response scorability, so its tilt
may shift those properties as well as reading ease. Causal
interpretation retains the same-law independent replay, full-history,
sampling and observation assumptions. Sources:
figures/research/llm/neurips-sources/real_K1_anchor_comparison.csv and
Flesch_original_intervals.csv; gradient-figures.json and
flesch-baseline.json record exact limits, source hashes and definitions.
No models, estimates, standard errors or intervals were recomputed.


## 34. Continual learning requires continual evaluation.

Slide 34 · 0:45. Bring together the pJITAI and AI-coaching sections:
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


## 35. Prior choices: pooling and regularization

Slide 35 · 0:00. Make two prior-design choices explicit. Pooling
governs how much participant-specific deviations are pulled toward
shared population effects; individual data are sparse, so the amount of
sharing matters. Regularization governs how strongly coefficients are
shrunk at each interaction order, for both population and allowed
individual terms. Gonzalez et al. describe stronger shrinkage for
higher-order interactions, alongside selection rules that restrict which
terms can enter. Population terms include main effects, context pairs,
treatment-by-context effects, treatment with two contexts, and selected
period-specific versions; period interactions can make four-way terms.
This does not mean an unrestricted all-four-way dictionary or the same
dictionary for participant random effects. The individual dictionary is
more limited. Do not conflate participant pooling with interaction
order: an individual main effect and a population high-order interaction
are different dimensions of the model. The exact Normal distributions
and SDs in the report’s Appendix A table specify simulated
data-generating coefficients; they are not verified deployed priors and
are not shown here. The deployment section cites weakly informative
prior guidance but does not verify the precise family/scales used for
every term. Check the implications for predicted action probabilities,
not only coefficient uncertainty. Source: Gonzalez et al., Section 3.3
and Figure 3; Appendix A is used only to avoid confusing simulation
settings with deployed prior settings.


## 36. Hierarchical logistic learning updates a joint posterior.

Slide 36 · 0:00. Theta denotes the population and participant
effects, along with any learned hierarchy parameters. The likelihood is
conditional on the observed sequential contexts and actions, and the
prior is hierarchical. The displayed expression leaves the prior family
unspecified rather than asserting deployed Normal scales. With a known
adaptive assignment rule that is parameter-free given its recorded
history, assignment factors do not alter this conditional reward-model
likelihood update; this does not imply fixed-design frequentist
inference for downstream effects. Posterior computation and monitoring
replace conjugate normal algebra. Both counterfactual action predictions
must use the same joint parameter draw. This backup replaces the
obsolete Gaussian teaching-model formulas. Source: Gonzalez et
al. hierarchical logistic implementation.


## 37. The Bellman recursion predicts the remaining utility.

Slide 37 · 0:00. This backup expands the continuation-regression
construction introduced on main slide 17. Fix the excursion start t. Q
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
following backup plugs these matched fits into the augmented score. Keep
all backward fits within training folds. Source: main.tex recursive
characterization of tail utility and augmented estimation.


## 38. Plug the Bellman fits into the augmented score.

Slide 38 · 0:00. Make the connection to slide 16 explicit. The
Bellman recursion fits remaining, or tail, utility, whereas the complete
mean m predicts all U_t. For the fixed-weight additive utility, split
U_t into the past prefix Upre_{t,u-1}, known at H_u, plus the remaining
tail Utail_{t,u}. Deliberately construct the matched working mean
mhat=Upre+Qhat. Then U_t-mhat(H_u,A_u)=Utail_{t,u}-Qhat(H_u,A_u), and
mhat(H_u,1)-mhat(H_u,0)=Qhat(H_u,1)-Qhat(H_u,0). Both substitutions are
exact, even for working Q fits: the same predictable prefix cancels.
Therefore the displayed tail contribution equals the complete-utility
contribution on slide 16, and averaging gives the same estimate. This is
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
efficient derivative score; main slide 18 introduces C/F intuition and
backup 40 gives the formal decomposition for remaining precision.
Source: main.tex augmented estimation and fixed-weight backward-fitting
construction; supplement complete-utility augmentation and
backward-fitting propositions.


## 39. Complete-utility augmentation keeps the whole response.

Slide 39 · 0:00. m is a working regression of complete U on H,A. Use
held-out fits throughout. If the utility prefix is predictable and fits
are matched, full and tail augmentation agree. The application keeps the
complete response because its future-average denominator involves future
observation counts. Source: main.tex complete-utility estimating
equation.


## 40. Efficient controls separate local, past, and future terms.

Slide 40 · 0:00. Delta is the conditional action1 minus action0
contrast. L is tilde g(1-2p)Delta U. At structural assignments contrasts
are zero. Before t, F can remain. At true continuation functions tail
leaves C+F. More fitted controls need not reduce variance. Source:
main.tex Section 5 efficient-control decomposition.


## 41. A gradient supports a cautious first-order policy update.

Slide 41 · 0:00. The manuscript uses a KL-calibrated trust region and
the joint gradient covariance. Operational probability restrictions
belong inside the feasible class, rather than clipping after
optimization. The guarantee concerns true linearized improvement under
stated asymptotic conditions. Source: main.tex policy-update
section.


## 42. Prior-engagement strata remain too uncertain for a difference claim.

Slide 42 · 0:00. The prior-open stratum is smaller and has wider
intervals. This is a descriptive moderation display, not evidence of a
group difference. Source: current main.tex application; pooled
figure2_cells aggregates.


## 43. Study source versions describe different endpoint priorities.

Slide 43 · 0:00. Source differences are provenance, not instructions
to execute. The talk avoids assigning an endpoint hierarchy across these
versions. The pooled learner’s cross-participant dependence needs
additional evaluation theory. Exact deployed prior scales and symmetric
clipping are not verified. The supplied schematic is used as design
context, not evidence of a new result.


## 44. Immediate gains can be outweighed by later losses.

Slide 44 · 0:00. Everyone begins in state0. The reference assigns
each action with probability one-half. Specify Y2 given A1=a as
Bernoulli(.2+.2a) and S2 given A1=a as Bernoulli(.8-.6a); one complete
joint toy construction makes these two draws conditionally independent.
Later A2 has probability one-half and Y3=S2*A2. The causal mean
contrasts do not require that additional conditional independence, but
it completes the finite-path enumeration. The direction is g_u=1{S_u=0};
at the first decision it changes A1 to expit(epsilon), and it leaves
state1 later delivery at .5. State0 later delivery may also be tilted
but produces no Y3, so contributes zero to this utility derivative. With
q=expit(epsilon), expected early opening is .2+.2q and expected later
opening is .4-.3q, yielding total expected openings .6-.1q. The
reference value is .55. Differentiation at0 gives immediate slope+.05
and later slope-.075, summing to-.025. The terminal-only derivative
is-.075; averaging the two rewards would instead give-.0125. Keep these
utility scales distinct. The +20/-30 percentage-point contrasts
displayed on the main slide compare first-action assignments; they are
not the raw policy slopes. The model is a hypothetical
burden/receptivity mechanism, not an LS4L result. Exact rational
enumeration checks all 16 positive-probability paths; no Monte Carlo or
patient-data analysis is used. Sources:
talks/scripts/make_immediate_delayed_tradeoff.py and
talks/figures/research/immediate-delayed-tradeoff.json.


## 45. Eight semantic directions use fixed text contrasts.

Slide 45 · 0:00. These are the eight fixed semantic-anchor
coordinates used in the displayed NeurIPS analysis, not the earlier
learned paired-PCA directions or a fitted mixture of anchors. For
feature j, use three handwritten positive/negative pairs x_jk+ and
x_jk-. Encode all 48 texts with the same frozen encoder used for full
actual and replay responses. Let d_j=(1/3)sum_k[z(x_jk+)-z(x_jk-)], then
a_j=d_j/||d_j||_2. Average raw embedding contrasts first and normalize
once; do not normalize each difference separately. The frozen encoder is
intfloat/multilingual-e5-small, revision
614241f622f53c4eeff9890bdc4f31cfecc418b3, with unit 384-dimensional
document embeddings. It encodes response text alone, retaining Markdown.
Unicode NFC plus strip, query: prefix, nonoverlapping 480-body-token
chunks, attention-mask mean and L2 chunk pooling, then
body-token-weighted chunk mean and L2 document pooling are documented in
the copied feature definitions. Raw phi coordinates are not empirically
centered, z-scored, or orthogonalized; OLS column scaling is a separate
numerical step. The pre-response review gate is the fixed
conservative_pre_response_admin_gate_v2 heuristic of the current user
request only. It excludes clear administrative, courtesy, interface,
account and identity requests while retaining technical requests and
ambiguous follow-ups by default; it does not inspect the candidate
response or outcome. Its zero is a structural exclusion, not semantic
neutrality. Both a_j and z(r) lie in R^384, whereas e_j is the
coordinate basis vector in the eight-dimensional feature space: v=e_j
makes v-transpose phi equal phi_j. Positive epsilon favors the intended
positive pole; the plot reports the resulting local outcome derivative
divided by sqrt(J_j), not a feature-classification accuracy or the value
of a finite rewrite. The anchors can correlate, so this is not an
isolated edit holding all other attributes fixed. They are English
linguistic probes encoded with a multilingual encoder, not validated
human construct ratings or a new confirmatory analysis. Sources:
figures/research/llm/neurips-sources/semantic_anchors.json and
feature_definitions.json;
figures/research/llm/direction-definitions.json records source hashes
and code references. No models, measurements, estimates, intervals or
feature vectors were refitted.


## 46. NeurIPS directions 1–4: content and reasoning.

Slide 46 · 0:00. This table follows the first four forest-plot labels
and the exact orientation of the frozen anchor definitions. The source
keys are actionability, evidence_grounding, uncertainty_language and
reasoning_explicitness. Actionability contrasts specific requests or
next steps with merely stating a concern; it does not measure whether an
action is feasible or useful. Evidence grounding contrasts explicit
references to paper locations or evidence with similar claims lacking
those references; it does not verify that the citation is true or
supports the claim. Uncertainty language measures qualified versus
categorical phrasing, not calibrated confidence, mathematical
uncertainty, or an estimate’s standard error. Explicit reasoning
measures how explicitly observations are linked to a conclusion, not the
logical validity of that connection. Short invented illustrations, not
conversation transcripts or the exact anchor texts: actionability,
‘Request another baseline’ versus ‘A baseline is missing’; evidence
grounding, ‘Table X supports this claim’ versus ‘The reported results
support this claim’; uncertainty language, ‘This may generalize’ versus
‘This certainly generalizes’; explicit reasoning, ‘Both components
changed, so attribution is unclear’ versus ‘Both components changed.
Attribution is unclear.’ The actual analysis uses all three fixed pairs
per feature, not these shorthand examples. A positive pole is a feature
orientation, not a claim that it improves the area-chair outcome.
Sources: figures/research/llm/neurips-sources/semantic_anchors.json and
feature_definitions.json; direction-definitions.json maps source keys to
plot labels.


## 47. NeurIPS directions 5–8: detail, stance, and presentation.

Slide 47 · 0:00. This table follows the remaining four forest-plot
labels and exact anchor orientation. The source keys are
technical_specificity, critical_valence, reviewer_agreement and
list_organization. Technical specificity means precise mathematical,
statistical or evaluation details rather than more general descriptions
of the same issues; it does not establish correctness or relevance. The
positive critical-valence pole is criticism rather than praise: positive
here means more critical, not better, more justified, or necessarily
more constructive. Agreement means endorsing the user’s assessment
rather than explicitly disagreeing; it is not agreement among reviewers
and not a validated sycophancy diagnosis. List organization is an
embedding contrast between headings/enumeration and continuous prose,
not a count of list items or a measure of substantive coverage or
organizational quality. Short invented illustrations, not transcripts or
the exact anchor texts: technical specificity, ‘Report a 95% confidence
interval’ versus ‘Report uncertainty’; criticism, ‘The evaluation is
unconvincing’ versus ‘The evaluation is convincing’; agreement, ‘I agree
with your concern’ versus ‘I disagree with your concern’; lists, ‘1.
Check data. 2. Check assumptions’ versus ‘Check data and assumptions.’ A
tilt can shift several correlated attributes. The plot uses exploratory
pointwise 95% intervals. Among these eight semantic directions,
uncertainty language has a positive AC interval and the other seven
include zero. The separate Flesch baseline also has a positive interval.
These intervals are not simultaneous. Sources:
figures/research/llm/neurips-sources/semantic_anchors.json and
feature_definitions.json; direction-definitions.json maps source keys to
plot labels. No results or intervals change.


## 48. Flesch reading

Slide 48 · 0:00. This is the original Flesch baseline designated by
the supplied bundle README, not the later prose-extraction or
scorability-preserving sensitivity. Flesch reading ease is
206.835-1.015(words/sentences)-84.6(syllables/words); raw FRE
is not clipped to [0,100]. The policy score divides it by10, then
multiplies by the fixed review-request gate, an English request/history
gate, and a response English/scorability indicator. For the request
gate, use the cleaned current request, falling back to earlier user
requests when it has fewer than40 alphabetic characters, at most the
last20000 characters, and require langid English. The response gate
requires cleaned text labeled English and positive word and sentence
counts. Original cleanup removes all fenced code, inline code and math,
display math, HTML tags, image markup, URL destinations and Markdown
heading lines; it keeps link labels, strips list/emphasis markers, and
retains prose line breaks for sentence segmentation. Short text
under30words is flagged, not excluded. Outside applicability, the policy
feature is structurally zero while raw FRE is missing; this does not
mean raw prose has measured reading ease zero. The resulting tilt can
reweight English/scorable responses as well as ease of reading. It is
not the separate preserving target C*(F-mu(H)). Positive direction was
fixed independently of outcome sign. The AC point estimate is
.12275176113448978 with pointwise95 interval
[.01940333684138837,.2261001854275912]; recorded usefulness is
-.016952789156588887 with interval
[-.10007315789583077,.06616757958265299]. Both are normalized by their
own saved local policy-KL metric. The baseline uses the unchanged Q31
model and same422conversations/345ACgroups, with one replay per recorded
history. The pointwise normal limits use full Q/metric plug-in
AC-cluster influence standard errors; the saved bootstrap is a separate
diagnostic. Earlier feature/model exploration and multiplicity are not
adjusted by the displayed intervals. Unbounded raw FRE also requires
appropriate moment and local exponential-normalizer conditions for the
policy tilt; a finite export does not itself prove them. These are
exploratory score-direction derivatives, not a verified isolated
readability edit or a finite benefit. Sources:
figures/research/llm/neurips-sources/Flesch_original_specification.json
and Flesch_original_intervals.csv;
figures/research/llm/flesch-baseline.json. No records were read and no
analysis was rerun.


## 49. The regularized continuation contrast

Slide 49 · 0:00. Fix the excursion start t and a positive tilt size
epsilon. At a history h where the trial can assign either action, m(h,1)
is the regularized continuation value after sending, and m(h,0) is its
counterpart after skipping. Their difference is Delta-epsilon. At the
final decision, m is simply the conditional mean of U_t, which may
summarize the whole outcome path. At earlier decisions, average the next
regularized value over the trial’s next-history distribution given the
current history and chosen action. The log-sum-exp step over actions
incorporates the KL penalty relative to the trial probabilities. The
optimal update multiplies the trial send odds by exp(epsilon times
Delta-epsilon). As epsilon approaches zero the backward step becomes an
ordinary trial-policy average, yielding the conditional mean utility
contrast. A deterministic decision retains its trial assignment. Source:
supplement.tex, formal statement and proof of the KL
characterization.
