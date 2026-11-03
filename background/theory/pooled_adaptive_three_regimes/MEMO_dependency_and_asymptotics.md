# Memo: Dependency And n-Versus-T Architecture

Date: 2026-07-30

## Executive Position

The current standalone note already has the right backbone: a global filtration
for pooled adaptive randomization, a binary log-odds tilt, a realized-design
target, and a chronological martingale CLT. The next version should mostly
clarify the target hierarchy and make the dependence/asymptotics story easier
for readers to audit.

I agree that population generalization is necessary for claims about
generalizability, but not necessary for first-stage inference about the
algorithm-relative realized-design target. The realized-design target answers:
given the adaptive design and histories this trial actually generated, what is
the local derivative of the outcome regime under the recorded algorithm? A
population target answers a second, stronger question about repeated draws from
a target population and repeated adaptive trials.

## Dependence Framework To State Explicitly

The revised note should distinguish four layers.

1. Within-user biological dependence is allowed.

   Each user has an arbitrary full potential-response system. Outcomes, states,
   proximal rewards, distal endpoints, and future covariates may be temporally
   dependent, nonstationary, history-dependent, and non-Markov. No within-user
   independence should be assumed.

2. Cross-user biological interference is ruled out.

   User `i`'s biological response system depends on user `i`'s treatment path,
   not directly on another user's actions or responses. This is the no-spillover
   causal condition.

3. Cross-user observed trajectories are dependent through the pooled learner.

   The assignment rule can use all earlier users' histories. Thus one user's
   response can change later probabilities for many users. The observed data
   are not iid trajectories once the pooled algorithm is running.

4. Fresh randomization remains conditionally independent within a batch.

   Conditional on the pre-batch global history, the note currently assumes
   independent Bernoulli actions across users. This is appropriate for the
   binary Bernoulli log-odds tilt. If a future design uses coupled within-batch
   assignment, the score must be replaced by the joint assignment score.

Concrete v2 edit: rename Assumption 2.3 from "Independent response systems" to
"Cross-user independent response systems" or "No spillovers with cross-user
response independence", and add one sentence saying this imposes no
independence across time within a user.

## Target Hierarchy

The revised reader-facing order should be:

1. Finite-array identification.

   For fixed `n` and `T`, the binary tilt and likelihood-ratio score identify a
   finite-trial derivative. This requires predictability, recorded
   probabilities, modular feedback, and causal consistency/no spillovers for
   causal interpretation. It does not require policy convergence.

2. Realized-design inference.

   The main inferential target is random because it is evaluated at the adaptive
   histories actually reached by the trial. Inference is conditional on the
   relevant initial/common information and uses complete chronological
   Bellman/Doob innovations, including first-order feedback of revealed
   responses on future pooled probabilities.

3. Population generalization.

   A deterministic population target is a corollary. It needs representative
   sampling or transportability, `n -> infinity`, a standardized algorithm
   across hypothetical repeated trials, and either negligible target instability
   or an explicit policy-learning expansion.

Concrete v2 edit: add a short "What is random?" paragraph after the target
bridge. The point is that `Theta^R` is random by design, while `theta^P` is
deterministic only after averaging over repeated trials from `P_0`.

## n Versus T Map

The note should avoid saying "the sample size is `nT`" except in primitive
subclasses where the complete chronological variance proves that many reveals
are informative and no single reveal dominates.

### Regime I: Single Distal Endpoint

Claim to keep firm: in the nonparametric distal endpoint model, `n -> infinity`
is required. Growing `T` changes the target and the trajectory score but does
not create new distal residuals. There is still only one terminal endpoint per
user.

Useful reader-facing remark:

- If `T` grows, the weights `h_{t,T}` must define the scientific trajectory
  derivative carefully. A time-average derivative usually requires normalized
  weights; a total derivative may grow with `T` and therefore needs stronger
  moment and score-control assumptions.
- `T -> infinity` can help only through additional structure, such as a model
  that turns the distal endpoint into repeated conditionally informative pieces.
  That is outside the nonparametric distal endpoint result.

### Regime II: Fixed-Delta Window Average

Here fixed `Delta` is a scientific truncation. It removes the need to assert
causal decay after the window, but it does not remove dependence from
overlapping windows or pooled-policy memory.

For the enrolled trial target, growing `T` can provide time replication if
complete chronological influence is bounded, or if the high-level no-dominance
conditions hold directly. In a bounded-memory primitive subclass, the effective
condition for normalized contrasts is of the form:

```text
n T c_{n,T} / (Delta + b) -> infinity
```

where `b` measures algorithmic memory and `c_{n,T}` captures the smallest useful
randomization information. For raw log-odds derivatives, the target and its
variance may shrink with exploration, so raw derivatives and
information-normalized contrasts should be discussed separately.

With fixed `n` and `T -> infinity`, the estimand is a time-average target for
the enrolled users/response systems. It is not automatically a population
generalization to new users.

### Regime III: Full Long-Term Average Reward

The `1/T` normalization is essential. It turns the target into an average
reward derivative rather than a growing cumulative derivative.

Growing `T` supplies valid replication only if early reveals do not carry
order-`T` future influence. The note should keep both sufficient routes:

- Geometric forgetting: transparent and easier to explain, but strong.
- Uniform Poisson-equation control: weaker and closer to average-reward theory,
  but more abstract and harder to verify for a concrete adaptive algorithm.

Reader-facing preference: state the high-level condition as "bounded
long-range influence of the augmented response-and-learning process", then give
geometric forgetting and Poisson control as two sufficient appendix routes.
This avoids making geometric forgetting look like the only acceptable final
paper assumption.

Clipping/exploration is not enough. It preserves action support after a state is
reached, but it does not make the past irrelevant.

## Relationship To Zhang, Janson, And Murphy

For fixed `T` and `n -> infinity`, our realized-design theorem is weaker in one
sense and not directly comparable in another:

- Weaker for realized-design inference: it does not require a deterministic
  policy limit or smooth finite-dimensional learner because the target is the
  realized adaptive design.
- Not uniformly weaker for deterministic population inference: once we target
  `theta^P`, we need either negligible target instability or an explicit
  policy-learning expansion. In the fixed-`T`, smooth finite-dimensional case,
  the Zhang-Janson-Murphy route supplies a primitive version of that expansion
  and its covariance contribution.

Concrete v2 edit: keep the current relationship remark, but sharpen it to say
that fixed-`T` population inference is where their assumptions become directly
useful. The realized-design result should not be advertised as uniformly
stronger, because it answers a different question.

Additional clarification from discussion: the smooth finite-dimensional route
does not automatically cover standard Thompson sampling or epsilon-greedy.
Those rules can fail trial-to-trial replicability because the policy map uses,
or approaches, a discontinuous optimal-action/thresholding rule near ties. The
primitive G4-L examples should therefore be smooth stochastic policies such as
fixed-temperature Boltzmann/logistic exploration, or smoothed
Thompson-sampling variants with a separate replicability proof.

## Proposed v2 LaTeX Structure

After discussion, create a new file rather than overwriting the copied baseline:

```text
binary_pooled_incremental_three_regimes_v2.tex
```

Proposed edits for that file:

1. Add a reader-facing dependence box in Section 2.
2. Rename and strengthen the response-system assumption to allow arbitrary
   within-user temporal dependence while preserving no cross-user biological
   interference.
3. Add a "What target are we inferring about?" paragraph after the target
   bridge.
4. Add a compact n-versus-T table before the three regimes.
5. Keep Theorem 4.2 as the common high-level chronological CLT, but explicitly
   say it is an engine whose regime-specific assumptions determine whether
   `n`, `T`, or both supply replication.
6. Add regime-specific reader remarks before each theorem, with theorem-level
   assumptions and proofs retained in the technical part of the note.
7. In Regime III, make the high-level bounded-influence statement primary and
   present geometric forgetting and Poisson-equation control as sufficient
   routes.
8. In the population section, state plainly that population inference is
   optional for realized-design validity but required for generalizability.
9. Move proof-obligation language into a note appendix so the main path reads
   as a theory module rather than a to-do list.

## Decisions To Confirm Before Editing v2

Resolved on 2026-07-30:

1. For fixed `n`, `T -> infinity` window/average-reward inference, describe the
   target as conditional on the enrolled response systems. In the limiting case
   `n = 1`, the average-reward target should read as a person-specific
   conditional effect for that enrolled person.
2. For distal endpoints with growing `T`, avoid the "tighter treatment grid"
   interpretation. Growing `T` is scientifically meaningful only when the
   distal/intermediate outcome itself is measured repeatedly but infrequently
   relative to decision times, such as many daily decisions with bimonthly
   outcomes. A single six-month endpoint remains a fixed-terminal-outcome
   problem.
3. For the final paper, put the simple case without pooling first, then present
   one pooled-adaptive case in the main text, and point to the appendix for
   other regimes/settings. State the high-level long-range influence condition
   in the main path, with geometric-forgetting and Poisson-equation routes as
   appendix examples.
4. Prefer the fine chronological meat if it is not computationally demanding.
   Use a coarser approximation only after proving an explicit coarsening
   argument.
