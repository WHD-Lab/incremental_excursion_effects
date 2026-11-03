# Background and future projects

This folder holds literature, earlier derivations and separate project ideas.
The current manuscript, supplement, analysis code and tests do not depend on
these files. Start with the repository [README](../README.md) and
[review guide](../REVIEW_GUIDE.md) for the current paper.

## Contents

| Location | Purpose and status |
| --- | --- |
| [literature/](literature/) | Background reading PDFs; the current paper uses the shared root bibliography, `main.bib`. |
| [main_note.tex](main_note.tex) | April 2026 derivation note. Historical notation and arguments may differ from the current paper. |
| [companion_policy_paper/](companion_policy_paper/) | Incomplete policy-improvement companion draft, separated from the current paper. See its [status](companion_policy_paper/README.md) before building. |
| [policy_notes/](policy_notes/) | Standalone development note on pessimistic incremental policy improvement and choice of the update budget. |
| [theory/cee_hahn_ancillarity/](theory/cee_hahn_ancillarity/) | Separate note on known randomization and causal-excursion efficiency. |
| [theory/hahn_efficiency/](theory/hahn_efficiency/) | Standalone efficiency derivation in paper notation. |
| [theory/pooled_adaptive_three_regimes/](theory/pooled_adaptive_three_regimes/) | Latest proposed pooled-adaptation theory module and dependency memo; not integrated into the current paper. |

The compiled note PDFs are discussion copies. The current paper's reviewed
results and generation evidence remain in [`results/`](../results/).

## Build standalone notes

Run LaTeX from the note's own directory. For example, from the repository root:

```bash
cd background/theory/cee_hahn_ancillarity
latexmk -pdf causal_excursion_effect_ancillarity.tex
```

The CEE note uses `../../../main.bib` and `../../../agsm.bst`; keep those shared
root files available. The other theory notes and `main_note.tex` are standalone
sources. See the pooled-adaptation note's README for its build command. Building
these notes is separate from building `main.tex` and `supplement.tex` at the root.

## Earlier drafts in Git history

Only the latest pooled-adaptation draft, v5, its compiled PDF and the dependency
memo are retained here. Superseded drafts remain at the immutable commit
`609c85ec8cb7b33a84a049ee818a9ea3e73d4f85`, under their original paths:

| Earlier version | Original path at that commit |
| --- | --- |
| Initial source | `notes/pooled_adaptive_three_regimes/binary_pooled_incremental_three_regimes.tex` |
| v2 source | `notes/pooled_adaptive_three_regimes/binary_pooled_incremental_three_regimes_v2.tex` |
| v2 PDF | `notes/pooled_adaptive_three_regimes/binary_pooled_incremental_three_regimes_v2.pdf` |
| v3 source | `notes/pooled_adaptive_three_regimes/binary_pooled_incremental_three_regimes_v3_paper_integration.tex` |
| v3 PDF | `notes/pooled_adaptive_three_regimes/binary_pooled_incremental_three_regimes_v3_paper_integration.pdf` |
| v4 source | `notes/pooled_adaptive_three_regimes/binary_pooled_incremental_three_regimes_v4_paper_integration.tex` |
| v4 PDF | `notes/pooled_adaptive_three_regimes/binary_pooled_incremental_three_regimes_v4_paper_integration.pdf` |

Recover a specific source without restoring it to the active checkout:

```bash
mkdir -p scratch/history
git show 609c85ec8cb7b33a84a049ee818a9ea3e73d4f85:notes/pooled_adaptive_three_regimes/binary_pooled_incremental_three_regimes_v4_paper_integration.tex > scratch/history/pooled_v4.tex
```

To recover the entire former note folder, including the PDFs:

```bash
mkdir -p scratch/history/pooled_adaptation
git archive 609c85ec8cb7b33a84a049ee818a9ea3e73d4f85 notes/pooled_adaptive_three_regimes | tar -x -C scratch/history/pooled_adaptation
```

The same commit records every pre-reorganization path: `relevant_literature/`,
`companion_policy_paper/`, `notes/`, `main_note.tex`, and
`pessimistic_incremental_policy_improvement_with_c_choice.tex`. These files were
relocated here; the seven superseded pooled-draft files above were removed from
the checkout. Git history was not rewritten.
