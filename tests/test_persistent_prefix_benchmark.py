from dataclasses import replace

import numpy as np

from simulation_study import benchmark_persistent_prefix as benchmark
from simulation_study.persistent_state_design import (
    as_sim_config, exact_diagnostics, simulate, terminal_weights,
)
from simulation_study.section72_73_common import (
    estimator_aug_tail_crossfit, make_fold_ids,
)


def test_replicate_order_invariance_and_unchanged_plain_estimator():
    configs = {name: replace(cfg, horizon=3)
               for name, cfg in benchmark.selected_configs().items()}
    settings = {
        "configs": configs, "oracle": {name: exact_diagnostics(cfg)
                                     for name, cfg in configs.items()},
        "seed": 4501, "n": 48, "folds": 3, "inner_folds": 2,
    }
    benchmark.initialize_worker(settings)
    first = benchmark.run_replicate(("moderate", 2))
    benchmark.run_replicate(("strong", 8))
    repeated = benchmark.run_replicate(("moderate", 2))
    assert first == repeated
    rows, folds = first
    assert len(rows) == 6
    assert len(folds) == 3
    row = next(row for row in rows if row["estimator"] == "plain_tail")
    cfg = configs["moderate"]
    data = simulate(settings["n"], cfg, np.random.default_rng(row["data_seed"]))
    fold_ids = make_fold_ids(settings["n"], settings["folds"],
                            np.random.default_rng(row["fold_seed"]))
    original_estimate, _ = estimator_aug_tail_crossfit(
        data, terminal_weights(cfg), as_sim_config(cfg), fold_ids
    )
    np.testing.assert_allclose(row["estimate"], original_estimate, atol=1e-14, rtol=0)
    for diagnostic in folds:
        assert 0 <= diagnostic["lambda"] <= 1
