# Current Status

## Paper draft

- PR1 clarified the future-path estimand foundations.
- PR2 corrected the longitudinal efficiency theory.
- PR3 repaired cross-fitted inference and the estimator simulations.
- PR4 now makes the simulation section reproducible from generated artifacts.
- PR5 added the utilities-and-tilts appendix.
- PR6 added formal conditional/projection moderation targets and aligned the
  signed-direction simulation terminology.
- PR7 replaced the pessimistic policy simulation's random directional search
  with a deterministic optimizer, used the exact chi-square cutoff, and aligned
  Section 6.4 reporting with the full trust-region radius grid.
- PR8 used the project writing style card to draft the Introduction and
  Discussion, remove placeholders/future-tense promises, and tighten the
  simulation narrative for clarity and concision.
- The earlier open stacked PR was closed so the manuscript can proceed through
  a new referee-response sequence.
- Referee-response PR1, covering related-work and novelty framing, has been
  merged.
- Referee-response PR2, covering eligibility, eligible-set positivity, and the
  identification regularity/proof cleanup, has been merged.
- Referee-response PR3 is drafted on policy-improvement rigor: finite value map,
  joint-event guarantee, bounded-utility curvature lemma, and trust-region
  reporting consolidation.

## Simulation artifacts

- Section 6.1: long-run average utility, treatment carryover, generated figure,
  table, captions, and manifest.
- Sections 6.2--6.3: 1000-replicate cross-fitted estimator studies with
  generated tables, captions, and manifests.
- Section 6.4: 200 replicates at each of `n=300,100,50`, five trust-region
  radii, feasible five-fold and oracle-tail gradients, exact chi-square cutoff,
  deterministic pessimistic optimizer, full-radius generated table/caption, and
  one combined manifest.
- Appendix utilities/tilts: deterministic finite-state summaries for long-run,
  discounted, terminal, and burden-penalized utilities; representative
  max-normalized directions; finite value curves; generated tables; and a
  manifest with derivative finite-difference checks.

## Remaining ordered work

- Referee-response PRs 1--10 are tracked in
  `project_status/REFEREE_RESPONSE_PLAN.md`; PR4 is next after PR3.
