# Next Steps

## Writing

- Review Sections 2 through 7 for mathematical correctness, pacing, and Biometrika voice.
- Decide what should stay in the main text versus move to appendix if the current theory exposition is too dense.
- Draft the Introduction after the core theory-and-simulation narrative is stable.
- Draft the Discussion after the Section 7.4 simulation story is stable.

## Theory

- First priority: strengthen the appendix treatment of the general tail-recursion proof beyond the additive-utility case.
- Make explicit how the purely distal-outcome recursion fits inside the broader continuation-regression logic rather than reading as a disconnected special case.
- Recheck whether any theorem statements should be moved to appendix-facing propositions.
- Decide whether the normalized parameter should stay as a secondary summary or receive more emphasis in the main text.
- Revisit the centered least-squares subsection to confirm the level of detail is right for the main paper.
- Add any missing proof details once the main text stabilizes.

## Simulation / presentation

- First priority: implement the richer Section 7.3-style stress test for pessimistic natural-gradient policy improvement.
- Use the richer stress test to show settings where plug-in natural-gradient updates fail because estimated policy directions are optimistic or incompletely moderated.
- Revisit Table 4 after the richer stress test; the current baseline table shows the sample-size failure mode at `c=0.02`.
- Check whether Section 7 needs one more framing pass so the four simulation subsections feel like a single coherent story rather than separate add-ons.
- Confirm that each simulation table and figure is earning its space in the main paper.

## Repo / workflow

- At the start of any reopened chat, first read `project_status/HANDOFF.md` and verify it reflects the latest handoff and updates for the current conversation.
- Keep `HANDOFF.md`, `CURRENT_STATUS.md`, and this file aligned whenever priorities change.
- Commit and push manuscript changes together with handoff/status updates when they belong to the same unit of work.
