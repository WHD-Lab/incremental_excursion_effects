# Writing Style Card for PR8

PR8 uses this style card to guide the Introduction, Discussion, and submission-oriented tightening. It is based on four examples of Walter Dempsey's prior writing:

- Gonzalez, Abbott, Hummel, Nallamothu, Dorsch, and Dempsey, "Practical considerations when designing an online learning algorithm for an app-based mHealth intervention."
- Shi, Wu, and Dempsey, "Incorporating Auxiliary Variables to Improve the Efficiency of Time-Varying Treatment Effect Estimation."
- Shi and Dempsey, "A meta-learning method for estimation of causal excursion effects to assess time-varying moderation."
- Dempsey, "Recurrent Event Analysis in the Presence of Real-Time High Frequency Data via Random Subsampling."

## Voice

Write as a pragmatic statistical methodologist speaking to domain scientists and statisticians at the same time. The style should be direct, careful, and motivated by real scientific design constraints. The reader should understand what problem appears in practice, why existing methods do not fully solve it, what the paper contributes, and what tradeoffs remain.

Avoid hype. Prefer concrete claims such as "improves precision," "avoids unstable products," "supports valid inference," or "provides a cautious local update."

## Introduction pattern

1. Start from the scientific setting, not notation.
2. Introduce micro-randomized trials as the design supporting causal questions about time-varying intervention effects.
3. State the limitation of the current target in concrete terms.
4. Present the paper's gap as a scientific question the existing methods cannot answer cleanly.
5. Give the core idea in plain language before technical language.
6. List contributions compactly.

For this manuscript, the gap is that distal or cumulative utility depends on the entire future treatment path, while standard proximal excursion effects perturb one decision time.

## Discussion pattern

1. Begin with a concise recap of the practical gap and the paper's solution.
2. Interpret what the method buys scientifically, not just mathematically.
3. State limitations as tradeoffs, not apologies.
4. Point to future work in a short final paragraph.
5. Avoid re-proving results or restating every theorem.

## Tightening rule

When tightening main text, choose one of four actions:

- Keep material needed for the main scientific story, interpretation of the estimand, or reader orientation.
- Shorten repeated explanations, theorem-level caveats in narrative sections, or mechanism before motivation.
- Move to appendix if technically important but disruptive to the main narrative.
- Remove placeholders, unsupported claims, and redundant sentences that do not add interpretation, assumptions, or reproducibility.

## PR8 guardrails

- Do not make the paper sound like a general reinforcement-learning paper. The central contribution is a causal future-path derivative and its estimation/inference; policy improvement is a conservative downstream use.
- Do not imply the utility is only proximal. The default story should be long-run, cumulative, discounted, terminal, or burden-adjusted utility.
- Do not oversell moderation as unrestricted time-varying effect estimation. Keep the conditional/projection distinction.
- Keep efficiency language precise: fixed-time, fixed-horizon semiparametric efficiency for the target developed in the paper; avoid fully general history-conditional dynamic efficiency claims unless explicitly proven.
- Keep simulation text concise. Tables and captions carry most numerical detail; prose should explain why each simulation exists and what it demonstrates.
