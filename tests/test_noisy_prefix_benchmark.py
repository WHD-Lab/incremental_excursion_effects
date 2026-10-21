from dataclasses import replace

import numpy as np

from simulation_study import benchmark_noisy_prefix as benchmark
from simulation_study.noisy_prefix_design import (
    as_sim_config, exact_diagnostics, simulate, terminal_weights, working_data,
)
from simulation_study.section72_73_common import (
    estimator_aug_tail_crossfit, make_fold_ids,
)


def test_benchmark_pairs_models_noise_streams_and_original_plain_estimator():
    configs = {key: replace(cfg, horizon=3)
               for key, cfg in benchmark.selected_configs().items()}
    settings = {
        "configs": configs, "oracle": {key: exact_diagnostics(cfg)
                                     for key, cfg in configs.items()},
        "n": 54, "folds": 3, "inner_folds": 2, "seed": 91273,
    }
    benchmark.initialize_worker(settings)
    base_rows, base_folds = benchmark.run_replicate(("b025_obs000", 7))
    rows, folds = benchmark.run_replicate(("b025_obs060", 7))
    assert len(rows) == 12 and len(folds) == 6
    assert len(base_folds) == 6
    for key in ("data_seed", "observation_seed", "fold_seed", "calibration_seed"):
        assert len({r[key] for r in base_rows + rows}) == 1
    for method in ("oracle_tail", "oracle_prefix_unit"):
        values = [r["estimate"] for r in rows if r["estimator"] == method]
        assert values[0] == values[1]
    cfg = configs["b025_obs060"]
    row = rows[0]
    observed = simulate(
        settings["n"], cfg, np.random.default_rng(row["data_seed"]),
        np.random.default_rng(row["observation_seed"]),
    )
    fold_ids = make_fold_ids(settings["n"], settings["folds"],
                            np.random.default_rng(row["fold_seed"]))
    for learner in benchmark.LEARNERS:
        direct, _ = estimator_aug_tail_crossfit(
            working_data(observed, learner), terminal_weights(cfg),
            as_sim_config(cfg), fold_ids,
        )
        stored = next(r for r in rows if r["learner"] == learner
                      and r["estimator"] == "plain_tail")
        np.testing.assert_allclose(stored["estimate"], direct, atol=1e-14, rtol=0)
    # Scheduling order must not change any generated trajectory or coefficient.
    assert benchmark.run_replicate(("b025_obs060", 7)) == (rows, folds)
