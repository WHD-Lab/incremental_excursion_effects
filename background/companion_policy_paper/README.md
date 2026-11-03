# Policy improvement companion draft

[`main.tex`](main.tex) is an incomplete future-project draft assembled from
policy-improvement material removed from the current manuscript. It is retained
for later development and is not required to build the current paper or run
its analyses.

The draft does not currently build as a standalone paper:

- References to results and definitions in the original main paper remain
  unresolved, as recorded in the source header.
- The three table inputs under
  `simulation_study/output/section74_final/` are historical paths whose outputs
  were removed from the current checkout. They are not part of the retained
  current-paper result set.

The bibliography and style paths use the shared root `../../main.bib` and
`../../agsm.bst`, assuming LaTeX is run from this directory. Restoring the table
inputs requires choosing a reviewed source and updating those input paths;
repairing cross-references is separate editorial work. Original removed runs
are recoverable at Git commit
`7a67f50774a045d541799b078f800b0c53c7bc61`, as described in the
[current results history](../../results/README.md#older-runs).

Use [`results/`](../../results/) and the current root manuscript for the
reviewed paper findings. The separate development note is in
[`../policy_notes/`](../policy_notes/).
