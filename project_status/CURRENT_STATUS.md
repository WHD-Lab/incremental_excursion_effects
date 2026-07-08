# Current Status

## Paper Draft

The manuscript has gone through the main referee-response sequence. The current
active branch is `codex/pr9-final-submission-cleanup`, created from the active
manuscript base after the LowSalt prior-engagement curve and analytic
LowSalt-interval corrections were merged.

Recent completed work includes:

- related-work and novelty reframing;
- eligibility, regularity, and identification cleanup;
- policy-improvement theory and pessimistic-rule simulations;
- product-weight instability diagnostics and finite-tilt checks;
- time-specific EIF and efficiency-scope clarification;
- direction standardization and ratio/delta-method inference;
- structure/exposition cleanup for moderation and efficiency sections;
- LowSalt4Life 2 application tables, prior-engagement curve, and
  participant-level Wald/delta-method intervals.

## Current PR9

PR9 is the final submission-facing cleanup pass. It removes visible manuscript
placeholders, avoids invented journal production metadata, tightens
code/data-availability wording, checks caption/interval consistency, and
refreshes repository handoff notes.

The full author list, author emails, journal production dates, DOI, and
received/revised dates remain user- or journal-facing items and should not be
invented by Codex.

## Simulation And Application Artifacts

- Section 7.1: motivating long-run utility example with generated figure,
  table, captions, and manifest.
- Sections 7.2--7.3: estimator and signed-direction simulations with generated
  tables and manifests.
- Section 7.4: pessimistic policy-improvement simulation with the full radius
  grid retained in output files.
- Appendix utilities/tilts: long-run, discounted, final-proximal,
  burden-penalized, distal-terminal, and burden-adjusted distal utility checks.
- LowSalt4Life 2: private-data-ready analysis code plus aggregate tables and
  plot data only; no raw participant-level data are committed.

## Remaining Work

Finish PR9, open it for review, and then perform a final manuscript read once
the user has reviewed the compiled PDF.
