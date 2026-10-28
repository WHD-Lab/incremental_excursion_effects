# Verified simulation rerun — 2026-10-27

All **13 families** completed at their full recorded designs: 1,000 Monte Carlo
replicates per cell, plus the exact calculations. The [current inventory](../../manifest.json)
now points here and retains explicit historical baseline pointers.

Final repository validation: **675 tests passed**, with the inventory and full
bundle integrity checks passing.

All **429 inline numerical table entries** and **all generated table numbers**
reproduce; verification maps **15 generated manuscript inputs**. All **132 archived output files**
remain unchanged. See the [integrity check](integrity.json),
[paper comparisons](comparisons/paper_display.json), and [run manifest](run_manifest.json).

| Results | Full design / saved records | Comparison |
| --- | --- | --- |
| [Section 7.1](section71_future_path/tables/sim_summary.csv) | n=300, T=100, R=1,000 | Numerical results reproduce |
| [Structured Section 7.2](section72_structured/section72_summary.csv) | 1,000 replicates; 6,000 method rows | Coverage and table unchanged |
| [Signed Section 7.3](section73_signed/section73_summary.csv) | 1,000 replicates; 6,000 method/target rows | Numerical results reproduce |
| [Efficiency ladder](efficiency_ladder/summary.csv) | Six cells; 6,000 datasets; 48,000 method rows | Zero failures; coverage unchanged |
| [Exact ladder](efficiency_ladder_exact/oracle_design.csv) | 18 unique exact configurations | Floating-point differences only |
| [Binary C benchmark](binary_past_score/summary.csv) | Two cells; 12,000 estimate rows | Archived CSVs reproduce |
| [Persistent C benchmark](persistent_past_score/summary.csv) | Three cells; 18,000 estimate rows | Archived CSVs reproduce |
| [Noisy C benchmark](noisy_past_score/summary.csv) | 12 paired analysis cells; 72,000 estimate rows | Archived CSVs reproduce |
| [Product-weight diagnostic](product_weight_variance/product_weight_variance_summary.csv) | Five horizons; 15,000 estimate rows | Paper diagnostic table identical; see numerical qualification below |
| [Exact utilities/tilts](appendix_utilities_tilts/appendix_utility_summary.csv) | Six utilities, ten directions and horizon/start checks | Displayed numbers unchanged |
| [Retained policy study](retained_policy/section74_summary.csv) | Six cells; 180,000 replicate rows | Null-oracle abstention corrected |
| [Historical Section 7.2](historical_section72/section72_summary.csv) | 1,000 replicates; 5,000 method rows | Coverage and tables unchanged |
| [Historical Thompson prototype](historical_thompson/tables/sim_summary.csv) | 1,000 replicates; 500,000 curve rows | All archived CSV values reproduce exactly |

## Corrections and numerical qualifications

The rerun uncovered an older product-study change in commit `927beb0`: replacing
its balanced-label shuffle with the common inverse-permutation fold assignment
changed fixed-seed fitted results. The original fold protocol is restored and
protected by an archived-replicate regression test. The first full attempt is
preserved under `attempts/product_weight_variance_prior_fold_order/`; the table
above links to the corrected full rerun.

The corrected product run retains **31 strict numerical comparison flags**, from
12 horizon-50 product-CV replicates and seven derived summary cells. Every affected
replicate gives bit-identical contributions from the original and corrected code
on the current runtime. Ill-conditioned ridge systems reach a condition number of
2.31e26; the largest estimate difference from the archived machine is 0.0001144.
The detailed variance-ratio display changes from 187497.4 to 187497.5; the actual
paper instability table is byte-identical. The original NumPy version was not
recorded. [Causal evidence](comparisons/product_weight_variance_causality.json) and
[residual diagnostics](comparisons/product_weight_variance_numeric_residuals.json)
retain the strict flags and exact affected cells; tolerances were not relaxed.

The historical policy correction changes 15,000 null-oracle recommendation flags
and 45 summary cells: a zero update is now abstention. No other policy differences
are unexplained. This study is outside the current paper.

Section 7.3 has a signed-zero formatting change (`0.0000` versus `−0.0000`).
Section 7.1 regenerated captions/notation differ from the archive because the
source and archived captions already differed before this refactor. Numerical
table entries are unchanged. Manuscript files retain their existing input paths.
The prototype's original seed remains undocumented; the chosen historical default,
20260423, nevertheless reproduces every archived CSV value.

## Reproduction and verification

- `plan.json`: all families, original directories, actual worker allocation and snapshot selection.
- `environment.json`: Python, platform and installed package versions.
- `receipts/` and `logs/`: exact commands, exits, settings and execution evidence.
- `comparisons/`: full counts, paired numerical checks and paper-table verification.
- `sources.json` / `source_snapshot.tar.gz`: original refactored source used for the first runs.
- `sources_product_fold_fix.json` / `source_snapshot_product_fold_fix.tar.gz`: product fold repair and regression test; all shared estimation/inference sources are identical across snapshots.
- `inventory_promotion/`: before/after records for the post-computation manifest update.
- [Final test receipt](receipts/tests_final.json) and [test log](logs/tests_final.log): 675 tests passed after the inventory update.

The ladder checkpoint is also saved as deterministic `checkpoint.jsonl.gz`; its
decompressed hash matches the retained raw checkpoint. Native generation manifests
are preserved. No private application analysis was performed.

```bash
python -m simulation_study.manifest --check
python simulation_study/output/refactor_20261027/verify_bundle.py --require-complete
```
