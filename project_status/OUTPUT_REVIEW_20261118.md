# Output-checking review — November 18, 2026

This records the earlier output-only pass. The subsequent
[fitting and section review](SECTION_CODE_REVIEW_20261118.md) adds independent
fitting checks, selected current-code replicate reproduction and runner fixes;
consult it for the latest code/test status.

No actionable defects were found in the reviewed output verification, reporting,
and rendering paths. After `git fetch origin`, local `main` and `origin/main`
both resolved to `66e564ac809e23f48935145250a416875820c42f`, the November 16
submission-ready cleanup. The starting working tree was clean.

## Checks and evidence

- `results/verify.py` verified all 154 retained artifacts across eight runs.
  Review covered digest normalization, complete payload coverage, path checks,
  malformed manifests, and the corresponding regression tests.
- `simulation_study.manifest --check` verified all five simulation families.
  This checks references and inventory structure, not numerical reproduction.
- Current reporting code reproduced all 48 efficiency-ladder summary rows and
  66 paired-comparison rows from retained replicates; the binary comparison's
  six summaries and four paired rows; and the signed-direction experiment's
  six raw and 15 standardized summaries, within floating-point tolerance.
- Exact-design recalculation matched six oracle/design rows and 18 persistence
  comparison rows. The motivation example's five displayed means/SDs matched
  retained replicates; all 100 curve bands use mean plus/minus 1.96 Monte Carlo SD.
- The main efficiency table and both supplementary benchmark tables agree with
  the saved results. The stated maximum absolute bias/MCSE below 1.76 is supported
  by the observed maximum of 1.754801. Pairing, failed-replicate handling,
  checkpoint recovery, and signed-direction provenance checks were reviewed.
- Application validation accepted all 96 pooled marginal and 288 conditional
  rows. All nine pooled LaTeX tables reproduced exactly, and all four
  prior-engagement plot series matched the saved aggregate calculations.
- All five activation summaries reproduced: exact LaTeX and CSV agreement within
  `rtol=1e-12`, `atol=1e-14`. Activation provenance matched seven historical source
  files and all 18 recorded aggregate outputs. Reviewed application SE-reduction
  claims agree with the aggregates.
- The complete suite passed: **769 passed in 40.13 seconds**, with no skips.
  Both documented public quickstarts also completed, writing only to ignored
  `scratch/output_review_20261118/`.

## Local environment

The ignored `.venv/pyvenv.cfg` pointed to an uninstalled Codex runtime. Its home
path was updated to the installed runtime, retaining Python 3.12.14 and the
existing packages. All 20 applicable installed dependency versions match
`uv.lock`. Commands used `.venv/Scripts/python.exe`; `uv` was unavailable on PATH.

The initial full run passed 768 tests but exceeded the Windows path limit while
writing a historical output into the sandbox's long default temporary directory.
That test passed with a shorter path. A full rerun with temporary files under the
repository then hit the application tests' intentional external-location guards.
The final full run used a fresh, shorter temporary directory outside the
repository, under this chat's writable visualization workspace, and passed all
769 tests. These were environment issues; application guards were preserved.

For future runs in this environment, use `python -m pytest --basetemp PATH` with
a fresh, short, writable directory outside the repository. Pytest owns and may
clear that directory; do not point it at existing work.

## Scope and remaining work

This review used public synthetic inputs and retained, approved aggregates.
It did not access private participant data, refit trial estimates, rerun the
full Monte Carlo experiments, or establish the paper's scientific assumptions.
Generation-time source/provenance remains distinct from maintained current code.
Scientific source, manuscript/PDF files, and retained evidence were unchanged.
Only the review and current project-status notes were added or updated; these
changes are local and uncommitted. Publication/access steps remain with the author.
