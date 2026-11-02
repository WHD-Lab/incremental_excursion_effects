"""Regression checks for the shared numerical core and source fingerprints."""
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from application_lowsalt4life import analysis, compare_efficiency, compare_pooled, compare_recursive
from application_lowsalt4life import efficiency_comparison as comparison
from application_lowsalt4life import provenance, recursive_comparison


@pytest.mark.parametrize("adapter", [compare_efficiency, compare_pooled, compare_recursive])
def test_run_fingerprints_cover_shared_numerical_dependencies(adapter):
    hashes = adapter._source_hashes()
    assert provenance.SHARED_SOURCE_FILES <= set(hashes)
    assert {"provenance.py", "engagement_audit.py"} <= set(hashes)
    for name in provenance.SHARED_SOURCE_FILES | {"provenance.py"}:
        raw = provenance.source_path(name).read_bytes().replace(b"\r\n", b"\n")
        assert hashes[name] == hashlib.sha256(raw).hexdigest()


def test_singular_application_fit_retains_normal_equation_fallback():
    x = np.array([[1., 2., 2.], [1., 3., 3.], [1., 5., 5.]])
    y = np.array([1., -2., 7.])
    expected = np.linalg.lstsq(x.T @ x, x.T @ y, rcond=None)[0]
    np.testing.assert_array_equal(analysis._fit_ridge(x, y, 0.), expected)
    fitted, status = recursive_comparison._ridge_fit(x, np.column_stack((y, np.full(3, 4.))), 0.)
    np.testing.assert_allclose(fitted[:, 0], expected, atol=1e-14)
    np.testing.assert_array_equal(fitted[:, 1], [4., 0., 0.])
    assert status == "ok"


def test_empty_pair_adapters_preserve_no_start_shape():
    empty = np.array([])
    assert comparison.augmented_pair_contributions(empty, empty, empty, empty, empty, empty).shape == (0,)
    assert comparison.future_score_contributions(empty, empty, np.empty((0, 4))).shape == (0, 4)


def test_historical_direct_script_still_imports_shared_core():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, str(root / "application_lowsalt4life/analyze_engage_distal.py"), "--help"],
        cwd=root, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "--input" in result.stdout
