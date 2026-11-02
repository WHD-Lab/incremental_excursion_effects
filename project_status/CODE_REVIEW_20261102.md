# Fitting, inference and documentation review — 2026-11-02

The active simulation and LowSalt4Life workflows now share the numerical fitting,
score and participant-inference primitives in `incremental_effects`. Application
working models, irregular-trajectory handling and scientific aggregation remain
explicit adapters. No unresolved correctness defect was found in the reviewed
paths after the fixes below; the validation scope does not establish the
scientific assumptions or replace private-data replication.

## Scope and findings

Reviewed the shared core, all 13 registered simulation families, motivating
examples, application estimation/policy/CLI paths, provenance and renderers.
Talk and R figure scripts were checked for competing estimation paths: current
result figures consume saved aggregates, while illustrative/exact calculations
and labeled historical variability bands have separate purposes. Frozen source
snapshots under output directories are historical evidence and were preserved.

| Finding | Resolution |
| --- | --- |
| Application ridge/OLS fits and uncertainty calculations duplicated the shared core. | Routed dense and cached-moment fits, participant SE/covariance, and pointwise intervals through the core. Pair augmentation/F adapters also delegate shared arithmetic. |
| Product-control fitting and recovery coverage retained duplicate numerical code. | Reused the ridge solver with its original pseudoinverse fallback and the shared coverage helper. |
| Several run manifests omitted the actual shared implementation or study dependencies. | Future manifests now hash shared sources and the relevant adapters, including policy/evaluation dependencies. Historical manifests remain unchanged. |
| Windows inventory validation rejected its own generated backslash paths. | Manifest keys now use portable forward slashes and reject rooted paths independently of the host platform. All 13 families validate. |
| Application archive validation and rendering tests assumed POSIX path semantics. | Rooted/drive/backslash archive paths are rejected consistently, and portable relative-path comparisons are tested. Existing output-containment checks remain. |
| Core regression shapes, prediction ordering and control signs needed clearer contracts. | Added explicit validation and docstrings, including singular-system behavior, in-sample versus held-out predictions, and derivative leakage obligations. |

## Ownership and intentional distinctions

The [shared guide](../incremental_effects/README.md) gives the API contracts and
an ordinary fitting-to-inference example. The [application code map](../application_lowsalt4life/README.md#estimation-code-map)
identifies the current paper command and each supporting workflow.

- `continuation.py` owns OLS/ridge solvers and fixed-horizon backward fitting.
  Application cached moments preserve their original accumulation order;
  stop-aware application recursion retains its variable-length response routing.
- `scores.py` owns reusable direct/augmented/C/F arithmetic. Ragged application
  pairs are aggregated within participant; overlapping starts are never treated
  as independent sampling units for inference.
- `inference.py` owns participant SD/sqrt(n), both covariance scales and Wald
  intervals. Application ratios supply their participant influence values;
  policy optimizers receive the full joint covariance at the required scale.
- Oracle/exact laws, finite-policy product weights, nested ratio calibration,
  Monte Carlo/bootstrap comparisons and simultaneous policy optimization retain
  their distinct definitions. Combining them would change the estimand or
  inference protocol. Frozen `reproduce_paper` replay intentionally executes its
  recorded historical source.

## Validation

The locked environment was installed with `uv sync --locked`. Final full suite:
**708 passed**, zero failures/skips, in 41.65 seconds. Runtime: Python 3.12.14,
NumPy 2.5.0, pandas 3.0.3, pytest 9.1.1, Matplotlib 3.11.2. The full suite includes
synthetic application CLI/export checks, exact score identities, fold leakage
checks, fitting/SE/covariance parity, singular fallbacks, and historical numerical
compatibility. All 66 active top-level Python modules parsed successfully.
`python -m simulation_study.manifest --check` and `git diff --check` also passed.

An independent application comparison against baseline commit
`7a67f50774a045d541799b078f800b0c53c7bc61` checked 1,490 numeric arrays/scalars
covering historical tables, pooled engagement/SBP and same-fit curves, recursive
engagement/SBP, fixed/adaptive activation gradients, and operational policy.
1,454 matched exactly; 36 differed only by floating-point association, with
maximum absolute difference about `1.78e-15`. All passed `rtol=atol=1e-12`.
See the [receipt](code_review_20261102_application_parity.json), including source
hashes, and the [reusable check](../tests/support/application_core_parity.py).

Reproduce the checks from the repository root:

```bash
uv sync --locked
uv run --locked pytest
uv run --locked python -m simulation_study.manifest --check
uv run --locked python tests/support/application_core_parity.py
```

## Boundaries of this review

Private participant data were not accessed. Synthetic fixture results establish
implementation compatibility only. No full Monte Carlo study or private
application reanalysis was run; frozen outputs, references and saved numerical
results were not changed. Existing manuscript/PDF edits were preserved.

The existing qualifications remain: the historical future-count tail is
assumption-dependent; pooled adaptation does not establish independent-participant
inference; post-start C/F controls alone do not establish full efficiency for a
random-start ratio; policy lower bounds concern the first-order change. The
current pooled paper runner retains its analyst-side aggregate-reference gate.

Changes are local and uncommitted. The current entry points and the shared core
are ready for continued use; future numerical changes should start in the shared
implementation and retain the compatibility checks.
