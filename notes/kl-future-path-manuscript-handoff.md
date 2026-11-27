# Local handoff prompt

I’m working on *Future-Path Incremental Excursion Effects in Sequentially Randomized Trials* in the local `incremental_excursion_effects` checkout. Read `kl-regularized-future-path-tilts.md` alongside the current `main.tex`, the supplement, and their bibliography. Focus on the future-path incremental intervention definition, the general-treatment-spaces remark, and “Pessimistic KL-Calibrated Policy Updates.”

Help me decide where to introduce the KL interpretation. Compare a short variational motivation immediately after the odds-tilt definition with introducing the optimization interpretation in the policy-update section. Also consider a brief setup paragraph plus a cross-reference to the sequential result if that gives each section a clear purpose. For each viable placement, draft a compact, paste-ready LaTeX paragraph in the manuscript’s existing notation and identify which lemma statements and proofs belong in the supplement. Recommend a placement based on the current draft’s flow and explain what a reader would learn at that point.

Use the note to check four distinctions.

1. A prespecified scientific score gives the exact conditional Gibbs update for a linear action-score objective. The optimizer for actual downstream utility uses the **regularized continuation score**. Its tangent uses the ordinary trial continuation.
2. The exact trajectory KL averages conditional divergences under the candidate’s history law. The paper’s baseline-weighted local quadratic metric is its second-order expansion. Connect this to the existing `\theta_t^g`, `\Gamma_t`, and `M_t` without redoing the policy-update section.
3. State the result for general action kernels and specialize to binary log odds. The proof uses the full longitudinal history and imposes no Markov restriction on a reduced state. Cite Geist et al. for regularized Bellman optimization and Ziebart et al. for the full-history causal-entropy precedent. Explain what the connection to trial-relative excursion derivatives and the policy-update metric adds to this manuscript.
4. Keep the additional bounded-utility condition attached to the exact optimization and tangent statements. Use the draft’s existing fixed-horizon assumptions for the local derivative where they suffice. Treat `\varepsilon` as the inverse KL penalty strength in this derivation.

Check existing citation keys, notation, and labels, and flag any duplication or changes needed to the supplementary KL expansion. Discuss the proposed placement and wording with me before editing manuscript files.
