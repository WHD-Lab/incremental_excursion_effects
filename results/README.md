# Current paper results

This is the single home for the saved results used by the current manuscript
and supplement. Start with the summary links below, or use the
[paper-to-code map](../REVIEW_GUIDE.md#paper-to-code-map) to find the implementation
and [reproduction guide](../REPRODUCING.md) to run it. These are the existing
verified October runs, relocated on November 2, 2026; no estimates were refitted.

## Simulations

| Paper use | Saved run | Start here |
| --- | --- | --- |
| Supplement: Motivating Example (`app:sim-motivation`) | [future_path](simulations/future_path/) | [Summary](simulations/future_path/tables/sim_summary.csv), [figure](simulations/future_path/figures/sim_future_path_effects.pdf) |
| Supplement: Baseline Estimator Simulation (`app:sim-estimators`) | [estimator_comparison](simulations/estimator_comparison/) | [Summary](simulations/estimator_comparison/section72_summary.csv) |
| Supplement: Signed-Direction Simulation (`app:sim-longer`) | [signed_directions](simulations/signed_directions/) | [Summary](simulations/signed_directions/section73_summary.csv), [standardized results](simulations/signed_directions/section73_standardized_summary.csv) |
| Main Simulation Study (`sec:sim-estimators`) and supplement efficiency benchmarks | [efficiency_ladder](simulations/efficiency_ladder/) | [Summary](simulations/efficiency_ladder/summary.csv), [paired comparisons](simulations/efficiency_ladder/paired_comparisons.csv) |
| Supporting exact efficiency design | [efficiency_design](simulations/efficiency_design/) | [Oracle calculations](simulations/efficiency_design/oracle_design.csv) |

These runs were generated on October 27. Each retains its settings, replicate
records where applicable, summaries and diagnostics. The
[simulation guide](../simulation_study/DESIGNS_AND_RESULTS.md) gives designs and
reproduction commands. The original [source snapshot](provenance/simulation_20261027/source_snapshot.tar.gz),
[source hashes](provenance/simulation_20261027/sources.json),
[runtime](provenance/simulation_20261027/environment.json), execution receipts
and numerical comparison reports are retained under `provenance/`.

One editorial caption revision on November 2 removes an outdated sentence about
supplementary comparisons from `signed_directions/section73_augmented_caption.tex`.
The artifact manifest records its current checksum, the revision, and the
original checksum and byte count. No numerical content or generation manifest
changed; the relocation receipt documents the earlier byte-identical copy.

## LowSalt4Life application

| Paper use | Saved run | Start here |
| --- | --- | --- |
| Main application, prior-engagement figure and efficiency/signed-direction tables | [pooled](application/pooled/) | [Paper tables](application/pooled/paper/table_cells.csv), [Prior-engagement figure values](application/pooled/paper/figure2_cells.csv) |
| Main policy-update example and supplemental activation-policy analysis | [activation_policy](application/activation_policy/) | [Paper summaries](application/activation_policy/paper_summary/) |
| Supplement: backward-fitting sensitivity diagnostics | [recursive_sensitivity](application/recursive_sensitivity/) | [Diagnostic summary and provenance](application/recursive_sensitivity/subset_manifest.json) |

These reviewed aggregate bundles were saved on October 23. The complete,
immutable [pooled verification reference](application/pooled/reference/) remains
inside the pooled bundle for future analyst-side replication checks. The
recursive bundle intentionally contains only the approved diagnostic subset,
not a complete private analysis export. See the
[application run guide](../application_lowsalt4life/RUN_ANALYSES.md); raw data and
private local runs stay outside this repository and AI workspace.

## Verify and reproduce

From the repository root:

```bash
python results/verify.py
uv run --locked python -m simulation_study.manifest --check
uv run --locked pytest
```

The read-only verifier checks all **154 retained artifacts** against
[manifest.json](manifest.json), including complete payload coverage. Every
artifact records its original path and hash. Text checks normalize only CRLF
to LF; binary archives and figures are checked byte-for-byte. The
[cleanup receipt](provenance/cleanup_verification.json) also records the raw-copy
checks made before the old locations were deleted.

Generation manifests, receipts and earlier comparison reports are unchanged.
Paths inside them describe their original execution locations; use this index
for current locations. Source hashes in those records identify the generation
code, not subsequent code-review edits. The retained efficiency checkpoint is
losslessly compressed as `checkpoint.jsonl.gz`; decompress a copy into scratch
if an older tool requires the raw file. Do not run old bundle orchestration or
integrity scripts against this curated selection.

Keep this directory as reviewed evidence. Write new simulations/rendering to a
fresh `scratch/` directory, then review and explicitly promote any replacement.
The frozen source archive and recorded environment support generation-time
reproduction; current source and the locked environment support ongoing work.

## Older runs

Superseded runs, pilots, interrupted checkpoints, unused study families and
duplicate figure copies were removed from the checkout. Their tracked versions
remain recoverable from Git commit `7a67f50774a045d541799b078f800b0c53c7bc61`.
For example, `git show COMMIT:path/to/file` retrieves a historical file without
restoring entire output trees. Historical manuscript notes and frozen provenance
may still mention those old locations. Current paper inputs, talk generators,
tests and analyst commands use the locations above or explicit frozen Git refs.
