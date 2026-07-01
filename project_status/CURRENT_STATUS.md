# Current Status

## Paper draft

- PR1 clarified the future-path estimand foundations.
- PR2 corrected the longitudinal efficiency theory.
- PR3 repaired cross-fitted inference and the estimator simulations.
- PR4 now makes the simulation section reproducible from generated artifacts.
- PR5 added the utilities-and-tilts appendix.
- PR6 added formal conditional/projection moderation targets and aligned the
  signed-direction simulation terminology.

## Simulation artifacts

- Section 6.1: long-run average utility, treatment carryover, generated figure,
  table, captions, and manifest.
- Sections 6.2--6.3: 1000-replicate cross-fitted estimator studies with
  generated tables, captions, and manifests.
- Section 6.4: 200 replicates at each of `n=300,100,50`, five trust-region
  radii, feasible five-fold and oracle-tail gradients, generated table/caption,
  and one combined manifest.
- Appendix utilities/tilts: deterministic finite-state summaries for long-run,
  discounted, terminal, and burden-penalized utilities; representative
  max-normalized directions; finite value curves; generated tables; and a
  manifest with derivative finite-difference checks.

## Remaining ordered work

- PR7: deterministic pessimistic optimization, exact chi-square cutoff, and
  final policy-theory/reporting alignment.
- PR8: introduction, discussion, and submission-oriented tightening.
