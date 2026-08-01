# Talk outline — headlines only

**45 min seminar + Q&A · mixed audience · 45 slides ≈ 1.0 slides/min**

This mirrors the built deck, `jitai-policy-gradients.qmd`. Read the headline
column top to bottom, ignoring everything else. It should read as one
continuous paragraph.

---

## The ABT

> **AND** — We have spent three papers making the causal excursion effect
> trustworthy: efficient, robust, and honest about moderator selection.
>
> **BUT** — Every one of those papers assumes the policy is already chosen.
> A *personalized* JITAI doesn't ask what to tailor on; it asks what happens
> when you change the policy — and that change propagates through every
> remaining decision point, moving distal *and* proximal outcomes at once.
>
> **THEREFORE** — Don't compare regimes; take a derivative. Tilt the odds of
> every future randomization and read the local gradient. The product over
> the horizon collapses into a sum, the Markov assumption is never needed,
> and the same gradient that identifies the effect also points the policy
> update in the right direction.

**The one sentence they should leave with:** Classic methods tell you what to
tailor on; personalization asks what happens when you change the policy, and
that is a gradient question.

---

## Act 0 · What I've been up to — 2 slides, ~3 min

| # | Headline | Pattern |
|---:|:---|:---|
| 1 | *What Happens When You Change the Policy?* | title |
| 2 | Three papers making one number trustworthy. | steps ×3 + turn as lede |

Efficient (`arXiv:2306.17260`) · Robust (`arXiv:2306.16297`) · Honest
(`arXiv:2411.15908`), then: *every one of them takes the policy as already
chosen.*

## Act 1 · Setting the terms — 7 slides, ~7 min

| # | Headline | Pattern |
|---:|:---|:---|
| 3 | *What we are optimizing* | divider 01 |
| 4 | A micro-randomized trial randomizes each person hundreds of times. | sketch `mrt-design` |
| 5 | A JITAI is the rule that decides, at each of those moments, whether to intervene. | note |
| 6 | A global JITAI picks one rule for the population and tailors it on context. | statement |
| 7 | A personalized JITAI lets the rule itself differ across people — and drift over time. | statement |
| 8 | The two questions need different evidence. | cols.two.ruled |
| 9 | For the global question, causal excursion effects are the right tool — and we have spent years making them a good one. | statement |

## Act 2 · The break — 8 slides, ~8 min

| # | Headline | Pattern |
|---:|:---|:---|
| 10 | **But a personalized JITAI is a policy question, and an excursion effect is not a policy effect.** | statement — **the BUT** |
| 11 | Change one person's policy and you change every decision point that follows. | sketch `policy-propagation` |
| 12 | It moves the distal outcome — and it moves the proximal one too, through habituation and burden. | statement |
| 13 | So the object we need is the effect of a change in policy, over the whole remaining horizon. | statement |
| 14 | The obvious move is to compare regimes. | sketch `tilt-vs-regime` |
| 15 | It fails, and it fails worst exactly where we need it most. | plate `horizon-curse` |
| 16 | Value-function methods escape the horizon by assuming the world is Markov. | note |
| 17 | We want the policy effect without buying that assumption. | statement |

## Act 3 · The estimand — 7 slides, ~9 min

| # | Headline | Pattern |
|---:|:---|:---|
| 18 | *Identification* | divider 02 |
| 19 | So don't set the future path. Tilt it. | sketch `mrt-timeline` + mathframe |
| 20 | The estimand is a derivative, not a contrast. | mathframe |
| 21 | Written as a likelihood ratio, it carries a product over every remaining randomization. | mathframe |
| 22 | Differentiate at zero, and the product collapses into a sum of centered scores. | mathframe + mathkey |
| 23 | That collapse is the whole technical move. | theorem |
| 24 | And because the tilt stays local, positivity comes free. | note |

## Act 4 · Estimation — 7 slides, ~9 min

| # | Headline | Pattern |
|---:|:---|:---|
| 25 | *Estimation* | divider 03 |
| 26 | The score representation is directly estimable, and unbiased on its own. | mathframe |
| 27 | It is also noisier than it has any need to be. | statement |
| 28 | So we regress the tail, backwards, and subtract what we could have predicted. | steps 01–04 |
| 29 | Cross-fitting is what keeps the nuisance error out of the influence function. | mathframe |
| 30 | The estimator is asymptotically normal under rates you can actually achieve. | theorem |
| 31 | In simulation, recursive augmentation more than halves the mean squared error. | table |

## Act 5 · Updating the policy — 5 slides, ~5 min

| # | Headline | Pattern |
|---:|:---|:---|
| 32 | *Updating the policy* | divider 04 |
| 33 | The gradient is not only an estimand. It is a direction to move the policy in. | statement |
| 34 | One vector, estimated componentwise by machinery you already have. | mathframe |
| 35 | Step along it — but calibrate the step in KL, so you never leave the neighbourhood you have evidence for. | mathframe + mathkey |
| 36 | And take the step only when the lower confidence bound is positive. | note |

## Act 6 · LowSalt4Life 2 — 6 slides, ~6 min

| # | Headline | Pattern |
|---:|:---|:---|
| 37 | *LowSalt4Life 2* | divider 05 |
| 38 | Six months, adults with hypertension, a prompt at every grocery store and restaurant. | sketch `lowsalt-design` |
| 39 | Tilting toward more prompts raises long-run engagement. | plate ⚠ **PLACEHOLDER** |
| 40 | But the secondary clinical endpoint does not follow it. | plate ⚠ **PLACEHOLDER** |
| 41 | Which is exactly the divergence a proximal-only estimand is built to miss. | statement |
| 42 | So the honest read is: the engagement effect is real, and we have not yet earned the clinical claim. | statement |

## Close — 3 slides, ~3 min

| # | Headline | Pattern |
|---:|:---|:---|
| 43 | **Classic methods tell you what to tailor on. Personalization asks what happens when you change the policy — and that is a gradient question.** | statement — **the takeaway** |
| 44 | Where this goes next. | cols.three |
| 45 | *Thank you* | statement |

---

## Open items

**Slides 39–40 are synthetic.** The figures are watermarked PLACEHOLDER on
their face and each slide carries a visible ⚠ note. Regenerate from the real
fit and delete both notes before presenting. The narrative on 41–42 assumes
"engagement moves, clinical endpoint doesn't" — if the real result differs,
those two slides change too.

**Slide 31's table is transcribed, not regenerated.** Check the relative-MSE
figures against `simulation_study/output`.

**Moderation projections are out of the main line**, per scoping. Slide 44
gestures at them; they belong in backup slides for Q&A, along with the
non-recursive full-regression estimator and the efficiency-bound material.

**Timing risk.** Acts 3 and 4 are budgeted at 9 minutes each for 7 slides —
slower than the deck average, because they carry the math. If you run long in
Act 1, cut slide 6 or 7 by merging the two JITAI definitions onto one slide.

**Slide 10 is load-bearing.** Everything before it is setup and everything
after is response. If it doesn't make the room slightly uncomfortable, the
talk has no engine.
