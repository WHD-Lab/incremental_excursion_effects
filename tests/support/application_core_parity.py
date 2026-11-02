"""Compare frozen/current application numerics using only the public fixture.

Run from the repository root with the locked environment::

    uv run --locked python tests/support/application_core_parity.py

Use --output to save an aggregate receipt. Numeric participant arrays exist
only in temporary test files, which are removed after comparison. This never
opens a private input, overwrites a scientific result, or starts a simulation.
"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile


def worker(root, output):
    sys.path.insert(0, str(root))
    import numpy as np
    import pandas as pd
    from application_lowsalt4life import analysis, efficiency_comparison, recursive_comparison
    from application_lowsalt4life import policy_activation, policy_estimation

    raw = pd.read_csv(root / "application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv", parse_dates=["date_created"])
    raw = raw.loc[raw.prob_sent.between(0, 1, inclusive="neither")].copy()
    blocks = []
    for copy, length in enumerate((6, 4, 2)):
        block = raw.groupby("pid", sort=False).head(length).copy()
        block["pid"] += f"_artificial_{copy}"
        block["age"] += copy
        block["baseline_sbp"] += 2 * copy
        block["last_sbp"] += copy
        block["rand_id"] += 10000 * copy
        blocks.append(block)
    prepared = analysis.prepare_analysis_frame(pd.concat(blocks, ignore_index=True), .8, .05, "error")
    results = {"historical_estimates": analysis.make_all_estimates(prepared, 100, 803)}
    for outcome in efficiency_comparison.OUTCOME_CODES:
        results[f"pooled/{outcome}"] = efficiency_comparison.run_comparison(
            prepared, seed=803, outer_folds=3, inner_folds=2,
            outcome=outcome, engagement_history="ordered", include_curves=True)
        results[f"recursive/{outcome}"] = recursive_comparison.run_comparison(
            prepared, seed=803, outer_folds=3, outcome=outcome, engagement_history="ordered")
        for arm in (analysis.PRIMARY_TREATMENT, analysis.EXPLORATORY_TREATMENT):
            results[f"activation/{arm}/{outcome}"] = policy_activation.estimate_activation_inputs(
                prepared, arm=arm, outcome=outcome, seed=803, outer_folds=3)
    results["operational_policy"] = policy_estimation.estimate_policy_inputs(
        prepared, seed=803, outer_folds=3, inner_folds=2)
    arrays = {}

    def collect(value, key):
        if isinstance(value, pd.DataFrame):
            for column in value.columns:
                if pd.api.types.is_numeric_dtype(value[column]):
                    arrays[f"{key}/{column}"] = value[column].to_numpy()
        elif isinstance(value, dict):
            for name, item in value.items():
                collect(item, f"{key}/{name}")
        elif isinstance(value, (list, tuple)):
            for index, item in enumerate(value):
                collect(item, f"{key}/{index}")
        elif isinstance(value, (np.ndarray, float, int, np.number, bool)):
            array = np.asarray(value)
            if array.dtype.kind in "bifu":
                arrays[key] = array

    collect(results, "results")
    np.savez(output, **arrays)


if len(sys.argv) > 1 and sys.argv[1] == "--worker":
    worker(Path(sys.argv[2]), Path(sys.argv[3]))
else:
    import numpy as np
    import pandas as pd
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-ref", default="7a67f50774a045d541799b078f800b0c53c7bc61")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    reference = subprocess.check_output(["git", "rev-parse", "--verify", args.reference_ref + "^{commit}"], cwd=root, text=True).strip()
    cache = root / ".pytest_cache"
    cache.mkdir(exist_ok=True)
    workspace = tempfile.TemporaryDirectory(prefix="application-parity-", dir=cache)
    temporary = Path(workspace.name)
    baseline = temporary / "baseline"
    names = [name for name in subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", reference, "--",
         "application_lowsalt4life", "incremental_effects"],
        cwd=root, text=True).splitlines() if name.endswith(".py")]
    names.append("application_lowsalt4life/data/synthetic/engage_distal_synthetic.csv")
    for name in names:
        target = baseline / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(["git", "show", f"{reference}:{name}"], cwd=root))
    for label, source in (("before", baseline), ("after", root)):
        subprocess.run([sys.executable, __file__, "--worker", str(source), str(temporary / f"{label}.npz")], check=True, cwd=temporary)
    before, after = np.load(temporary / "before.npz"), np.load(temporary / "after.npz")
    assert set(before.files) == set(after.files)
    changed, failed, exact = [], [], 0
    for key in before.files:
        a, b = before[key], after[key]
        assert a.shape == b.shape, key
        if np.array_equal(a, b, equal_nan=True):
            exact += 1
            continue
        finite = np.isfinite(a) & np.isfinite(b)
        error = float(np.max(np.abs(a[finite] - b[finite]))) if finite.any() else None
        record = {"field": key, "max_absolute_difference": error}
        changed.append(record)
        if not np.allclose(a, b, rtol=1e-12, atol=1e-12, equal_nan=True):
            failed.append(record)
    receipt = {
        "scope": "Public synthetic fixture copies only; no private data or study simulations.",
        "baseline_commit": reference,
        "python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__,
        "protocols": ["historical tables", "pooled engagement/SBP with same-fit curves and Q/F", "recursive engagement/SBP", "activation fixed/adaptive engagement/SBP", "operational policy"],
        "numeric_arrays_or_scalars_compared": len(before.files), "exact_matches": exact,
        "rtol": 1e-12, "atol": 1e-12, "roundoff_differences": changed, "failures": failed,
        "status": "passed" if not failed else "failed",
        "script": "tests/support/application_core_parity.py",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "current_numerical_source_sha256": {
            name: hashlib.sha256((root / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for name in (
                "application_lowsalt4life/analysis.py", "application_lowsalt4life/efficiency_comparison.py",
                "application_lowsalt4life/recursive_comparison.py", "application_lowsalt4life/policy_activation.py",
                "application_lowsalt4life/policy_estimation.py", "incremental_effects/continuation.py",
                "incremental_effects/inference.py", "incremental_effects/scores.py",
            )
        },
    }
    if args.output:
        args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in receipt.items() if k != "roundoff_differences"}))
    print(f"roundoff_fields={len(changed)}")
    before.close()
    after.close()
    workspace.cleanup()
    if failed:
        raise SystemExit(1)
