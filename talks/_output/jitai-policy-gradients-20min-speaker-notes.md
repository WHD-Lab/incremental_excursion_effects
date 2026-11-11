# Speaker notes

Source: `jitai-policy-gradients-20min.qmd`


## 1. Did the RL Work? Testing Local Policy Improvement in mHealth

0:30. Introduce the scientific question: how can we assess the downstream impact of an intervention that learns to personalize its delivery? The talk follows one motivating study from the trial design to the causal target and its evaluation.


## 2. When should LowSalt4Life send a prompt?

0:30–1:25 · 0:55. Start at the bottom of the figure. A person walks
into a grocery store. The app can offer help at that moment, and it
records whether the person opens it within 30 minutes. At two months the
study re-randomizes the prompting group to fixed or personalized
delivery. We will ask what happens when prompting follows the
personalized rule more closely. The fixed arm gives us a separate
setting for inference across independent participants.


## 3. The bandit learns from 30-minute app opening

1:25–2:10 · 0:45. The model pools information across people and
allows individual deviations. Read the comparison in words. For the same
participant and context, compare the predicted opening probabilities
under both actions in the same posterior draw. The basic Thompson rule
randomizes according to how often sending wins. What the learner can see
quickly is a 30-minute reward. A change in that reward leaves a
scientific question about everything that happens later.


## 4. A prompt can help now and hurt engagement later

2:10–3:00 · 0:50. Follow the top row first. In this hypothetical
example a prompt makes the person more likely to open now and less
receptive at the next opportunity. The immediate gain is 20 percentage
points. The later loss is 30. Both enter the outcome if we care about
total openings. These are contrasts for the first action. We now ask a
different question about changing a whole sequence of future delivery
probabilities. The numbers here are illustrative.


## 5. A small policy change starts at a chosen decision

3:00–4:05 · 1:05. We can ask this around a fixed policy or one that
uses individual history. Start with the trial policy and choose a
bounded direction before looking at the estimates. With g equal to one,
multiply future send odds everywhere by exp(epsilon). With p equal to .8
and epsilon equal to .1, that is a move to about .816. A signed
direction can instead move odds up at some histories and down at others.
Future histories evolve under the tilted policy. Earlier decisions and
structural zero or one assignments follow the reference policy.


## 6. The target is the slope of downstream value

4:05–5:20 · 1:15. Read the top line first. Its units are expected
downstream utility per unit change in the tilt parameter, evaluated at
zero. For a sufficiently small tilt, multiplying the slope by epsilon
gives the first-order change. To identify the value, follow the realized
path: for each action, take its probability under the tilt divided by
its probability under the trial design. Consistency, no interference,
and sequential randomization let us retain the observed outcome and
reweight that path. The tilt respects the trial’s support. We can use
the full observed history. Pause on the product before advancing.


## 7. Differentiating the product gives a sum

5:20–6:30 · 1:10. Differentiate one likelihood-ratio factor at a
time. All the other factors are one at zero. For a binary log-odds tilt
the derivative is g times the observed action minus its randomization
probability. Summing those terms gives G. Each centered action has mean
zero given its history. Its association with later utility tells us
which way value moves. The full-path derivative uses the sum directly,
even though the finite-tilt value involved a product. A long follow-up
can still make the direct estimator noisy.


## 8. A uniform increase can hide a benefit from reallocation

6:30–7:50 · 1:20. Take a separate example with no carryover. Read
down the last column. A uniform increase pushes equally in groups with
opposite action contrasts, so its slope is zero. In the signed
direction, multiply the second group’s negative contrast by minus one.
Both groups now contribute positively. At each decision p times one
minus p is one quarter. Two decisions times one quarter times .20 gives
.10 expected total openings per unit tilt. The first-order change in the
overall number of prompts is zero here. In the clinical example the
prior-opening marker can update from one visit to the next.


## 9. Outcome regression can improve precision

7:50–9:35 · 1:45. Start from the direct estimator. Subtract the
predictable part of the complete utility and add back the fitted
treatment contrast. Conditional on history, the expected value of (A
minus p) times m(A) is p times one minus p times the difference between
the two predictions. That identity is exact for every fixed working
regression. With held-out participants it holds conditional on training.
Regression quality affects variance. For a fixed-weight sum, a Bellman
fit can predict what remains under the trial policy, and we add the
observed prefix. For the clinical engagement average, the denominator
counts future recorded visits. We fit the complete utility directly with
the denominator inside the response.


## 10. Where can additional precision come from?

9:35–11:05 · 1:30. G through k is the score accumulated so far, with
an empty sum equal to zero. Delta takes an action contrast given the
current history under the trial law. For C, the earlier score is already
known, so multiply it by the contrast in utility. For F, keep utility
and the remaining score together inside the contrast: today’s action can
change the state in which tomorrow’s decisions occur. The efficiency
calculation says to subtract these predictable coefficients times
today’s centered action from the local or tail-augmented score. At true
continuations they account for the remaining efficiency gap for a
fixed-start marginal target. Estimating them costs precision, so the
benefit depends on the dynamics.


## 11. Standard cross-fitting for inference

11:05–12:05 · 1:00. Participants are independent units; visits are
dependent. Cross-fit the whole procedure. For a fixed start, average
scores and estimate variance across people. The application pools starts
with participant-level ratio standard errors. Fixed-horizon asymptotic
normality requires square-integrable scores and fold-specific L2
convergence. Known propensities avoid propensity-fitting product-rate
conditions. This theory does not cover the pooled adaptive arm. Source:
main.tex large-sample theory and application.


## 12. The future-score control helps when responsiveness changes

12:05–13:35 · 1:30. This simulation holds the analysis and follow-up
length fixed and changes the treatment mechanism. The horizon is 40, the
tilt starts at 21 and the outcome is terminal. In the middle panel
treatment shifts the state and the shift persists, but the next
treatment still has an additive effect. The true F term is zero. On the
right, the current state modifies the next treatment effect. C buys
roughly 40 to 48 percent relative to tail augmentation. F buys another 9
to 13 percent relative to C. Each cell uses 1,000 replicates with common
folds and fits. The full F correction includes pre-start decisions that
change later states.


## 13. How does more prompting affect future app opening?

13:35–14:55 · 1:20. Start with the fixed-policy arm. The outcome is
the proportion of recorded opportunities with an app opening within 30
minutes, from the starting visit through follow-up. Read the dark points
for complete-utility augmentation. In the middle phase, the estimated
slope is positive and its pointwise interval just clears zero. The first
and last augmented intervals include zero. These are slopes per unit
log-odds tilt. A small tilt of .1 would multiply the slope by .1 for a
first-order approximation. A comparison of the phases would require a
separate contrast. Now turn to personalized delivery and ask what
happens when the app follows its learned preferences more closely.


## 14. Exploratory estimates suggest lower engagement and lower SBP

14:55–16:05 · 1:10. In the personalized arm, amplify the learned
rule: raise send odds when the logged probability exceeds .8 and lower
them when it falls below .8. Clipping limits the direction to plus or
minus one. In both phases the app-opening slope is negative and the
SBP-improvement slope is positive. Positive improvement means lower
final blood pressure under the historical baseline adjustment. These are
exploratory local slopes. The reported intervals omit dependence across
people from the pooled learner. LowSalt4Life asked whether to send a
prompt. Suppose the app can follow up with a conversation. What should
it say once someone answers?


## 15. AI Health Coach: behavior change through guided stochastic conversation

16:05–16:30 · 0:25. In LowSalt4Life the action was whether to send a
prompt. A health coach can also choose what to say when a person
answers. These two examples motivate a question about coaching: if the
coach asked a different kind of question more often, would that change
what the person does later?


## 16. From choosing when to prompt to choosing what to say

16:30–17:35 · 1:05. In LowSalt4Life we centered the send decision by
subtracting its known probability. For a text reply, we center a feature
by subtracting its average over the replies the assistant could have
given at this turn. One independent replay from the same conditional law
at the same history, including model and generation settings, supplies
an unbiased draw for that term. Only the actual conversation needs a
downstream outcome. In the reviewing study, that outcome is the area
chair’s score of the final review. Consider a small tilt toward replies
that qualify uncertain claims. The next figure shows that slope
alongside the other reply features.


## 17. NeurIPS: Case Study in Review Quality

17:35–18:35 · 1:00. The rows compare small changes of equal size in
the reply policy. Look at uncertainty language. Its estimated slope is
+.169, with a pointwise interval of .030 to .309. The seven other
semantic intervals include zero. In the simultaneous band, all eight
include zero. Flesch reading was evaluated separately. The exploratory
analysis used one replay per turn and grouped inference by area chair. A
tilt can move correlated text features together. Treat these directions
as candidates for a follow-up experiment.


## 18. Thank you

18:35–19:00 · 0:25. On the left, the slope tells us how downstream
value responds as we start to change future decisions. On the right,
notice where the reference comes from. For a prompt we know its send
probability. For a reply we can draw again at the same history. Both let
us ask which small change is worth testing next. Thank you.
