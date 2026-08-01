# Pooled Adaptive Three-Regime Theory Note

This folder contains a standalone theory module for binary incremental
excursion effects under pooled adaptive randomization. It is intentionally not
integrated into the current manuscript.

## Files

- `binary_pooled_incremental_three_regimes_v5_paper_integration.tex`:
  revised paper-integration blueprint placing the intermediate-outcome
  assumptions, theorem, and population corollary in the proposed main text, with
  proofs and other regimes in the supplement.
- `binary_pooled_incremental_three_regimes_v5_paper_integration.pdf`: compiled
  standalone PDF for discussion.
- `MEMO_dependency_and_asymptotics.md`: first-pass review memo on allowing
  dependence and clarifying when `n`, `T`, or both supply asymptotic
  replication.

Earlier local drafts were iteration artifacts and are intentionally not part of
the repository version of this note folder.

## Build

From this folder, build the standalone note with:

```bash
latexmk -pdf -interaction=nonstopmode -halt-on-error binary_pooled_incremental_three_regimes_v5_paper_integration.tex
```

If `latexmk` is not available, run `pdflatex` until references settle:

```bash
pdflatex -interaction=nonstopmode -halt-on-error binary_pooled_incremental_three_regimes_v5_paper_integration.tex
pdflatex -interaction=nonstopmode -halt-on-error binary_pooled_incremental_three_regimes_v5_paper_integration.tex
pdflatex -interaction=nonstopmode -halt-on-error binary_pooled_incremental_three_regimes_v5_paper_integration.tex
```

The expected output is:

```text
binary_pooled_incremental_three_regimes_v5_paper_integration.pdf
```

Most common LaTeX auxiliary files are already ignored by the repository. If a
local `.toc` file appears after building, leave it untracked or remove it. The
PDF can live in this folder once the mathematical revision is agreed on and
built.

## Scope Warning

This note is a separate technical module. Do not merge it into `main.tex`,
`main_note.tex`, or `supplement.tex` until the target hierarchy and asymptotic
conditions have been reviewed.
