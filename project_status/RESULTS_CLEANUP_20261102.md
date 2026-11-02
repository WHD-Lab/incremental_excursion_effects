# Current-results cleanup — 2026-11-02

The repository now has one saved-results home: [results/README.md](../results/README.md).
The user requested that current runs be obvious and all other saved runs removed.
Retention follows the current main paper and supplement, including evidence for
inline numerical statements.

Retained five simulation/calculation families (future-path, estimator comparison,
signed directions, efficiency ladder and its exact design), two complete reviewed
application bundles (pooled and activation policy), and the approved recursive
diagnostic subset. The immutable five-file pooled verification reference is
nested inside the pooled bundle. No scientific result was recomputed.

All **154 retained files** were copied byte-for-byte and verified before removal
of the old trees. Their original paths and hashes are in
[results/manifest.json](../results/manifest.json). Native generation manifests,
source snapshot, runtime, final execution receipts and selected comparison
reports remain unchanged; paths inside them are historical. The new stdlib
verifier checks hashes, safe paths, declared runs and complete payload coverage
without rewriting any evidence.

The previous **553 tracked output files (356.1 MB)** became **154 retained
artifacts (72.8 MB)**: **399 superseded files and 283.4 MB removed**. This excludes
small new maintenance docs/manifests and does not rewrite Git history. Public
smoke/pilot folders and old duplicate figures were also removed. Removed tracked
outputs remain recoverable at `7a67f50774a045d541799b078f800b0c53c7bc61`.

Updated manuscript inputs and path prose, the simulation inventory and guides,
application reference lookup/tests, talk figure generator and documentation.
Historical replication still retrieves original paths at its pinned Git commit;
tests no longer require obsolete worktree copies. New output destinations are
ignored scratch locations. Frozen figure provenance retains its original paths,
with the source aggregates available in Git history.

Validation:

- **741 tests passed**, zero failures/skips, in the locked environment.
- **154 artifact checks passed**, across eight retained result sets.
- All **five simulation inventory entries** validate.
- Both PDFs rebuilt successfully, retaining **34 main / 32 supplement pages**.
  No undefined references, missing files or overfull boxes. The supplement's
  pre-existing stable-label rerun warning remains. Representative table, figure
  and result pages were rendered and inspected.
- [Build record](paper_build_20261102.json) records current source/output hashes
  and all saved-result inputs consumed by LaTeX.

Automatic deletion review initially required preservation of the full application
reference and identification of Windows reparse files. The complete reference
was retained, and all 34 reparse files were identified as Microsoft Cloud Files
entries, with no symlinks or junctions, before approved deletion. No private
participant records or ignored private handoffs were inspected or removed.
The [relocation receipt](../results/provenance/cleanup_verification.json) records
the completed checks. Changes remain local and uncommitted.
