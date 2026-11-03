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

Earlier drafts, v1 through v4, were removed from the checkout. Their exact
original paths and recovery commands are recorded in the
[background history index](../../README.md#earlier-drafts-in-git-history), at
commit `609c85ec8cb7b33a84a049ee818a9ea3e73d4f85`.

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

This note is a separate technical module. Integration into the root `main.tex`
or `supplement.tex`, or the historical `background/main_note.tex`, requires
review of the target hierarchy and asymptotic conditions.
