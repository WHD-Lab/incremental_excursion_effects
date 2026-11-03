# Fixed-Time CEE Ancillarity Note

This directory contains a standalone Hahn-style note on whether known MRT
randomization probabilities lower the efficiency bound for a causal excursion
effect.

The main distinction is between:

- ancillarity of the randomization probability at the treatment decision that
  the excursion sets; and
- ancillarity of the full longitudinal assignment schedule when the target
  averages over the natural history distribution or the implemented future
  policy.

Build from this directory with:

```sh
latexmk -pdf causal_excursion_effect_ancillarity.tex
```

The source uses the shared root `main.bib` and `agsm.bst`, reached through
`../../../main` and `../../../agsm`. The note is independent of the current
manuscript and its saved numerical results.
