# Current Status

## Paper draft

The earlier manuscript-development PR sequence is complete. It clarified the
future-path estimand, corrected the initial longitudinal theory, rebuilt the
simulation pipeline, added the utilities-and-tilts appendix, added moderation
targets, upgraded the pessimistic policy simulation, and used the writing style
card to tighten the Introduction, Discussion, and simulation narrative.

The current work is the referee-response sequence. The earlier open stacked PR
was closed so the manuscript can proceed through this ordered sequence.
- Referee-response PR1, covering related-work and novelty framing, has been
  merged.
- Referee-response PR2, covering eligibility, eligible-set positivity, and the
  identification regularity/proof cleanup, has been merged.
- Referee-response PR3, covering policy-improvement rigor, has been merged.
- Referee-response PR4, covering product-weight and finite-tilt baseline
  simulation, has been merged.
- Referee-response PR5, covering time-specific EIF scope and efficiency
  framing, has been merged.
- Referee-response PR6, covering the policy-improvement simulation upgrade, has
  been merged.
- Referee-response PR7, covering structure and exposition cleanup, has been
  merged as PR #16. Projection inference now follows the cross-fitted
  pseudo-outcome construction, and pessimistic natural-gradient policy
  improvement is a standalone section.
- Referee-response PR8, covering appendix-level distal endpoint and
  burden-adjusted distal utility evidence, has been merged as PR #18. It adds a genuinely distal
  terminal endpoint $D_{T+1}$ and a burden-adjusted distal utility to the
  appendix finite-state checks, without changing the main estimator simulation
  design.
- Referee-response PR9 is open as PR #19 on
  `codex/referee-pr9-lowsalt-application`. It adds a focused LowSalt4Life 2
  application section, private-data-ready code for `engage_distal.csv`, and
  aggregate manuscript/appendix tables from the user's private run. The raw
  LowSalt4Life data and participant-level derivative contributions are not
  committed.
- Referee-response PR10 is current on
  `codex/referee-pr10-final-cleanup`, stacked on PR9 until PR9 is merged. It
  covers final submission-facing copyedit, metadata cleanup, captions, and
  code/data availability details.

## Simulation artifacts

- Section 7.1: long-run average utility, treatment carryover, generated figure,
  table, captions, and manifest.
- Sections 7.2--7.3: 1000-replicate cross-fitted estimator studies with
  generated tables, captions, and manifests.
- Section 7.4: 1000 replicates at each of `n=300,100,50`, five trust-region
  radii, feasible five-fold and oracle-tail gradients, exact chi-square cutoff,
  deterministic pessimistic optimizer, full-radius generated table/caption, and
  one combined manifest.
- Appendix utilities/tilts: deterministic finite-state summaries for long-run,
  discounted, final-proximal, burden-penalized, distal-terminal, and
  burden-adjusted distal utilities; representative max-normalized directions;
  finite value curves; generated tables; and a manifest with derivative
  finite-difference checks.

## Remaining ordered work

- Referee-response PRs 1--10 are tracked in
  `project_status/REFEREE_RESPONSE_PLAN.md`. PR10 is current. After PR10, the
  user plans a full manuscript review and edits before adding any further PRs.
