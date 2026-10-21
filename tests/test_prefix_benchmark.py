import numpy as np

from simulation_study.benchmark_prefix_control import METHODS, paired_comparisons


def test_paired_comparison_preserves_identical_estimator_pairing():
    records = []
    for i, value in enumerate(np.linspace(-0.8, 1.2, 30)):
        for method in METHODS:
            records.append({
                "scenario": "baseline", "replicate": i, "estimator": method,
                "estimate": value, "truth": 0.2,
            })
    comparisons = paired_comparisons(records, seed=801, bootstrap_reps=100)
    for row in comparisons:
        assert row["variance_ratio"] == 1.0
        assert row["variance_ratio_ci_lower"] == 1.0
        assert row["variance_ratio_ci_upper"] == 1.0
        assert row["paired_mse_difference"] == 0.0
        assert row["paired_mse_difference_mcse"] == 0.0
