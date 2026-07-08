# Current Status

## Paper Draft

The manuscript has gone through the two Claude reviewer-style passes and the
remaining reviewer issues have been addressed. The current active branch is
`codex/pr10-round2-tail-application`.

The manuscript source has now been renamed from `main_biometrika.tex` to
`main.tex` and converted from the Biometrika class to a JASA-style article
template. The compiled output target is `main.pdf`.

Recent completed work includes:

- related-work and novelty reframing;
- eligibility, regularity, and identification cleanup;
- policy-improvement theory and pessimistic-rule simulations;
- product-weight instability diagnostics and finite-tilt checks;
- time-specific EIF and efficiency-scope clarification;
- direction standardization and ratio/delta-method inference;
- LowSalt4Life 2 tail-augmented primary application, direct-score sensitivity
  appendix, and SBP appendix-only secondary analysis;
- phase-pooled application estimand and informative-follow-up limitation.

## Current Task

Prepare for Overleaf integration. After Overleaf is working, the user plans a
full main-author read-through and will return with final author-side comments.

## Validation

Run:

```bash
uv run pytest
latexmk -pdf main.tex
```

Do not remove or stage local review notes unless the user explicitly asks.
