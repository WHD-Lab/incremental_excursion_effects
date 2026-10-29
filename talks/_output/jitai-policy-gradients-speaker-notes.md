# Speaker notes

Source: `jitai-policy-gradients.qmd`


## 1. Did the RL Work? Testing Local Policy Improvement in mHealth

0:30. Introduce the scientific question: how can we assess the downstream impact of an intervention that learns to personalize its delivery? The talk follows one motivating study from the trial design to the causal target and its evaluation.


## 2. pJITAI: learning and decision
algorithms

Slide 2 · 1:05. Start directly with a personalized JITAI, without a
general JITAI or MRT introduction. At a decision opportunity, the system
takes current context and participant identity and chooses an action
intended to improve its reward. Participant ID indexes a
participant-specific parameter or learned rule; it is not a numeric
predictor. Separate the learning algorithm, which updates the learned
model or value function from logged experience, from the decision
algorithm, which uses the current model and context to select or
randomize an action. Data from other participants can also inform the
learning model through pooling. This architecture does not require a
particular reward model or a Bayesian posterior. LS4L supplies the
concrete example on the next slides. Thompson sampling is one
algorithmic choice; other reinforcement-learning methods, including
randomized least-squares value iteration (RLSVI), can also build pJITAIs
and can incorporate future rewards. RLSVI was not deployed in LS4L. An
observed learning reward is not automatically a validated clinical
surrogate. The SVG is a conceptual diagram, not data or empirical
results.


## 3. LowSalt4Life: clinical goal,
intervention goal, and design

Slide 3 · 1:45. Present the clinical objective, intervention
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


## 4. Learning algorithm:
hierarchical logistic regression

Slide 4 · 1:35. This replaces the continuous Gaussian teaching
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


## 5. Decision algorithm: Thompson
sampling

Slide 5 · 1:25. Combine posterior uncertainty and action selection
without assuming a normal posterior. For each joint posterior draw of
the population effects and this participant’s deviations, compute the
predicted opening probability for send and no send at the current
context. Use the same parameter draw for both actions; separate
independent draws would not give the stated posterior probability of a
treatment benefit. The proportion of draws favoring send estimates the
unbounded posterior probability. Apply operational probability bounds to
obtain p_iu, then draw the actual send/no-send action with this logged
probability. Throughout the talk, p denotes the action probability used
for randomization. The current posterior uses the latest learning data
available to the algorithm, including pooled information from other
participants; do not identify that information with only this
participant’s observed history. The later paper setup suppresses i and
defines p_u(H_u) for its reference policy, with independent participant
trajectories as a separate inference assumption. This is the probability
form of two-action Thompson sampling; without bounds it is equivalent to
drawing a model and selecting its maximizing action, apart from tie
handling. The 80-of-100 statement is a simple illustration, not observed
study results or a claim about the computational draw count used in
LS4L. The report verifies a .95 upper bound; do not infer a symmetric
.05 lower bound from that. The bound operator avoids inventing
unverified implementation details. Posterior learning and decision
making are separate operations, and the current context can change the
decision probability between parameter-update batches. Thompson sampling
is the choice in LS4L, not the definition of a pJITAI or the only RL
algorithm available. Source: Gonzalez et al., Sections 3.3 and 4.1. The
learning posterior is computed rather than an exact conjugate normal
update.


## 6. Prior choices: pooling and
regularization

Slide 6 · 1:15. Make two prior-design choices explicit. Pooling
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


## 7. Did the learned policy improve engagement and
health?

Slide 7 · 0:55. Orient evaluation around both goals before turning to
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


## 8. A prompt can help now and hurt engagement
later.

Slide 8 · 1:05. Motivate downstream evaluation with an immediate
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
immediate component +.050 and a later component -.075; this number stays
in backup until the formal derivative is defined. All probabilities are
hypothetical. There are no new clinical-data analyses or Monte Carlo
simulations. Backup 43 and immediate-delayed-tradeoff.json give the
exact specification and rational-enumeration check.


## 9. Translating broad clinical question into a minimal-assumption AI
question

Slide 9 · 1:10. Strategy randomizations motivate an arm-level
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


## 10. Specify the outcome,
starting time, and policy change.

Slide 10 · 1:45. Combine the scientific choices and the policy
perturbation before the derivative. U might be terminal SBP improvement
or future engagement; t is the first decision affected. Drop participant
index i from slide 5’s logged probability p_iu: p_u(H_u) is the known
reference-policy send probability given this participant’s full observed
pre-action history H_u=(X_1,A_1,…,X_u). This is an action probability,
not a posterior probability that an unknown effect is positive. The
paper now assumes independent participant trajectories under its
reference policy. The pooled adaptive learner on slide 5 uses
cross-participant learning data; knowing its logged probabilities alone
does not bring that dependence within this paper’s inference. The
bounded direction g is prespecified and may depend on evolving
pre-action history. g equal to one increases delivery everywhere; a
signed g can increase grocery-store delivery while decreasing restaurant
delivery. This differs from moderation by characteristics measured at
the start. From time t onward, odds multiply by exp(epsilon g); before
t, leave the policy unchanged. The displayed logit expression applies
when p is strictly between zero and one; the paper’s fraction definition
preserves structural zero/one probabilities and eligibility. If useful
orally, p=.8, g=1 and epsilon=.1 gives about .816, not a
ten-percentage-point increase. That arithmetic is illustrative, not an
empirical estimate. Source: main.tex Sections 2 and 4 and
incremental-intervention definition.


## 11. The target is the slope of value at the trial
policy.

Slide 11 · 1:10. First read the upper line as the slope of downstream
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


## 12. Differentiating the product leaves a sum of
centered actions.

Slide 12 · 1:35. Refer directly to the product displayed on slide12.
At the reference policy each likelihood ratio is one, and the derivative
of each log ratio is g times A minus p, so differentiating the product
gives this sum. No product of future importance weights remains in the
local derivative. No Markov compression of the observed history is
needed. Identification still requires consistency, no interference,
sequential randomization, and differentiation regularity. A score sum
does not make precision independent of horizon. Source: main.tex
score-identification theorem.


## 13. Normalization
compares equal amounts of policy change.

Slide 13 · 0:45. Introduce reporting scales immediately after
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


## 14. Each decision can affect the rest of the trajectory.

Slide 14 · 0:40. Local means close to the trial policy, rather than
confined to one decision time. A one-time distal excursion also includes
downstream effects, but changes one treatment. Our direction changes
odds across the remaining sequence. Support preservation avoids strict
positivity requirements for this incremental target; it does not remove
regularity or precision limitations. Source: main.tex Identification and
Discussion.


## 15. A mean model augments
the randomized score.

Slide 15 · 1:10. Introduce the outcome mean directly, instead of a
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


## 16. The Bellman recursion predicts the
remaining utility.

Slide 16 · 1:15. This is the practical continuation-regression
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


## 17. Plug the Bellman fits
into the augmented score.

Slide 17 · 1:00. Make the connection to slide 15 explicit. The
Bellman recursion fits remaining, or tail, utility, whereas the complete
mean m predicts all U_t. For the fixed-weight additive utility, split
U_t into the past prefix Upre_{t,u-1}, known at H_u, plus the remaining
tail Utail_{t,u}. Deliberately construct the matched working mean
mhat=Upre+Qhat. Then U_t-mhat(H_u,A_u)=Utail_{t,u}-Qhat(H_u,A_u), and
mhat(H_u,1)-mhat(H_u,0)=Qhat(H_u,1)-Qhat(H_u,0). Both substitutions are
exact, even for working Q fits: the same predictable prefix cancels.
Therefore the displayed tail contribution equals the complete-utility
contribution on slide 15, and averaging gives the same estimate. This is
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


## 18. Predicting utility can leave precision unused.

Slide 18 · 0:35. Give C and F as intuition only for precision left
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


## 19. Fit on other participants, then quantify uncertainty.

Slide 19 · 0:55. Participants are independent units; visits are
dependent. Cross-fit the whole procedure. For a fixed start, average
scores and estimate variance across people. The application pools starts
with participant-level ratio standard errors. Fixed-horizon asymptotic
normality requires square-integrable scores and fold-specific L2
convergence. Known propensities avoid propensity-fitting product-rate
conditions. This theory does not cover the pooled adaptive arm. Source:
main.tex large-sample theory and application.


## 20. The value of extra controls depends on the mechanism.

Slide 20 · 1:25. This separate design uses T40, start21, p.8, a noisy
persistent state and distal endpoint, n100/300, and1,000 replicates per
cell. Q fits and folds are shared. Small gap: little clear gain.
State-independent larger effects: C gains16–18 percent and no F gain.
When treatment changes later treatment usefulness: C gains40–48 percent,
then all-time F another9–13 percent relative to C. All-time F includes
pre-start decisions. Illustrative, not engagement-calibrated. Source:
main.tex7.2; efficiency_ladder_core_20261021_recovered.


## 21. Better precision still requires a coverage check.

Slide 21 · 0:30. Some settings retain undercoverage. Additional
fitting can cost precision; a narrow estimated standard error alone is
not a sound selection rule. Use these experiments to understand
mechanisms. No simulations were run to prepare the talk. Source: current
main.tex7.2; completed recovered-run coverage summaries.


## 22. The case study evaluates the fixed-policy arm.

Slide 22 · 1:10. These analyses use fixed App plus JITAI participants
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


## 23. Engagement estimates are positive, with substantial
uncertainty.

Slide 23 · 1:15. These derivatives use g1 and are per unit log-odds
tilt, not finite-policy effects. Augmented results: .0584[-.0542,.1710],
.0558[.0002,.1114], .0178[-.0149,.0506]. First/final intervals include
zero; the middle barely excludes it. Intervals are pointwise, not
simultaneous. Do not infer phase differences or a firmly established
overall engagement benefit. Source:
pooled_paper_20261023/paper/lowsalt4life_table_augmented_direct.tex.


## 24. Uniformly increasing prompts gives imprecise SBP estimates.

Slide 24 · 1:05. Scope this plot explicitly to the common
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


## 25. SBP estimates depend on the direction of
reallocation.

Slide 25 · 0:50. Here are the signed-direction SBP results omitted by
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


## 26. Preliminary signals point to the potential of
pJITAIs.

Slide 26 · 0:35. Close the LS4L section on the potential of pJITAIs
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


## 27. Extension to AI coaching

Slide 27 · 0:05. Open a future direction with the same navy treatment
as the opening slide. The scientific question now moves from when to
deliver a prompt to how a sequence of AI responses affects a later
outcome. This is a methodological extension and an evaluation goal,
rather than a claim that the preceding study establishes coaching
benefit.


## 28. AI coaching makes the downstream
question richer.

Slide 28 · 0:20. We are moving from notification delivery to AI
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


## 29. A coaching conversation leads to
a later outcome.

Slide 29 · 0:40. Walk through prompt, AI response, follow-up prompt,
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


## 30. Tilt whole responses toward a named
behavior.

Slide 30 · 0:35. Apply the same exponential tilt idea to the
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


## 31. A replay supplies the reference at the
same history.

Slide 31 · 0:45. For a text response, the score is its feature value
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


## 32. The NeurIPS
experiment studies AI-assisted reviewing.

Slide 32 · 0:35. Reuse the coaching diagram’s structure, now for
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


## 33. Review-quality estimates vary across response
directions.

Slide 33 · 0:25. Show the full range of eight fixed response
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


## 34. Usefulness estimates show a different
directional pattern.

Slide 34 · 0:25. Compare recorded reviewer usefulness with area-chair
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


## 35. Continual learning requires
continual evaluation.

Slide 35 · 0:25. Bring together the pJITAI and AI-coaching sections:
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


## 36. Hierarchical logistic learning
updates a joint posterior.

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


## 37. Complete-utility augmentation keeps the whole
response.

Slide 37 · 0:00. m is a working regression of complete U on H,A. Use
held-out fits throughout. If the utility prefix is predictable and fits
are matched, full and tail augmentation agree. The application keeps the
complete response because its future-average denominator involves future
observation counts. Source: main.tex complete-utility estimating
equation.


## 38. Efficient controls separate local, past, and future
terms.

Slide 38 · 0:00. Delta is the conditional action1 minus action0
contrast. L is tilde g(1-2p)Delta U. At structural assignments contrasts
are zero. Before t, F can remain. At true continuation functions tail
leaves C+F. More fitted controls need not reduce variance. Source:
main.tex Section 5 efficient-control decomposition.


## 39. A gradient supports a cautious first-order policy
update.

Slide 39 · 0:00. The manuscript uses a KL-calibrated trust region and
the joint gradient covariance. Operational probability restrictions
belong inside the feasible class, rather than clipping after
optimization. The guarantee concerns true linearized improvement under
stated asymptotic conditions. Source: main.tex policy-update
section.


## 40. Prior-engagement strata remain too uncertain for a
difference claim.

Slide 40 · 0:00. The prior-open stratum is smaller and has wider
intervals. This is a descriptive moderation display, not evidence of a
group difference. Source: current main.tex application; pooled
figure2_cells aggregates.


## 41. Study source versions describe different endpoint
priorities.

Slide 41 · 0:00. Source differences are provenance, not instructions
to execute. The talk avoids assigning an endpoint hierarchy across these
versions. The pooled learner’s cross-participant dependence needs
additional evaluation theory. Exact deployed prior scales and symmetric
clipping are not verified. The supplied schematic is used as design
context, not evidence of a new result.


## 42. The claims trace to the paper and shared
aggregate results.

Slide 42 · 0:00. Visual reference: supplied opening(1).pdf.
Study-design reference: supplied trial_design_pJITAI_2mo.pdf. No private
participant records or new simulations were used. Old synthetic
PLACEHOLDER figures are not part of this deck. README gives exact build
commands and source files.


## 43. Immediate gains can be outweighed
by later losses.

Slide 43 · 0:00. Everyone begins in state0. The reference assigns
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
