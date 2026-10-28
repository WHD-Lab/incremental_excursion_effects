import copy
import hashlib
import importlib
import json
import pathlib
import sys
from dataclasses import replace

import numpy as np
import pandas as pd

root = pathlib.Path('/workspace/incremental_excursion_effects')
bundle = root / 'simulation_study/output/refactor_20261027'
sys.path.insert(0, str(root))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / 'product_causality_sources'))
before = importlib.import_module('before.simulate_product_weight_variance')
historical_common = importlib.import_module('historical.section72_73_common')
sys.modules['section72_73_common'] = historical_common
historical = importlib.import_module('historical.simulate_product_weight_variance')
current = importlib.import_module('refactored.simulate_product_weight_variance')
archive = pd.read_csv(root/'simulation_study/output/product_weight_variance/product_weight_variance_replicates.csv')
current_saved = pd.read_csv(bundle/'attempts/product_weight_variance_prior_fold_order/outputs/product_weight_variance_replicates.csv')
master = np.random.default_rng(20260702)
rows = []

def contributions(module, data, cfg, folds):
    _, product, _ = module.product_estimators(data, cfg, .95, .05, folds, 1e-8)
    product['derivative_tail'] = module.signed_tail_regression_estimator(data, cfg, folds)
    return product

for horizon in [5, 10, 25, 50, 100]:
    seeds = master.integers(1, 2**63 - 1, size=1000)
    seed = int(seeds[0])
    cfg = replace(current.baseline_config(), horizon=horizon)
    before_rng = np.random.default_rng(seed)
    current_rng = np.random.default_rng(seed)
    historical_rng = np.random.default_rng(seed)
    data_before = before.simulate_dataset(300, cfg, before_rng)
    data_current = current.simulate_dataset(300, cfg, current_rng)
    data_historical = historical.simulate_dataset(300, cfg, historical_rng)
    folds_before = before.make_fold_ids(300, 5, before_rng)
    folds_current = current.make_fold_ids(300, 5, current_rng)
    folds_historical = historical.make_fold_ids(300, 5, historical_rng)
    old = contributions(before, data_before, cfg, folds_before)
    new = contributions(current, data_current, cfg, folds_current)
    original_folds = contributions(current, data_current, cfg, folds_historical)
    original_source = contributions(historical, data_historical, cfg, folds_historical)
    comparisons = {}
    for estimator in new:
        archived = float(archive.loc[(archive.horizon==horizon)&(archive.replicate==1)&(archive.estimator==estimator), 'estimate'].iloc[0])
        saved = float(current_saved.loc[(current_saved.horizon==horizon)&(current_saved.replicate==1)&(current_saved.estimator==estimator), 'estimate'].iloc[0])
        comparisons[estimator] = {
            'current_estimate': float(new[estimator].mean()),
            'pre_refactor_estimate': float(old[estimator].mean()),
            'current_with_original_folds_estimate': float(original_folds[estimator].mean()),
            'original_source_original_folds_estimate': float(original_source[estimator].mean()),
            'historical_saved_estimate': archived,
            'current_saved_estimate': saved,
            'max_contribution_difference_pre_refactor_vs_current': float(np.max(np.abs(old[estimator]-new[estimator]))),
            'max_contribution_difference_original_source_vs_current_same_original_folds': float(np.max(np.abs(original_source[estimator]-original_folds[estimator]))),
            'original_fold_estimate_difference_vs_archive': float(original_folds[estimator].mean()-archived),
            'current_estimate_difference_vs_saved': float(new[estimator].mean()-saved),
        }
    rows.append({'horizon':horizon, 'replicate':1, 'seed':seed,
        'arrays_identical_all_three_sources': all(np.array_equal(data_before[k],data_current[k]) and np.array_equal(data_historical[k],data_current[k]) for k in data_current),
        'pre_refactor_current_fold_ids_equal': bool(np.array_equal(folds_before,folds_current)),
        'original_vs_current_fold_ids_different_participants':int(np.count_nonzero(folds_historical != folds_current)),
        'comparisons': comparisons})

historical_driver = pathlib.Path(__file__).resolve().parent / 'product_causality_sources/historical/simulate_product_weight_variance.py'
historical_manifest = json.loads((root/'simulation_study/output/product_weight_variance/run_manifest.json').read_text())
result = {
    'purpose':'Matched first-replicate diagnostic at each full-run horizon; this is not a substitute for the full archived-configuration rerun.',
    'runtime_numpy': np.__version__,
    'initial_refactor_source_snapshot_sha256':'1362b94a9551b21c1e1993ae8b3c9a0e5a4985790cb1101fa29d56f49bdb6b66',
    'note':'This diagnostic compares the preserved initial refactor snapshot before the product fold-order fix, not the corrected canonical rerun.',
    'pre_refactor_commit':'ab4a1b8d149853a6e7b3f3fcb86ea0b61ab62ff3',
    'original_driver_commit':'a73cb6c',
    'original_driver_sha256':hashlib.sha256(historical_driver.read_bytes()).hexdigest(),
    'original_driver_matches_archived_manifest':hashlib.sha256(historical_driver.read_bytes()).hexdigest()==historical_manifest['script_sha256'],
    'pre_existing_fold_change_commit':'927beb0',
    'original_fold_rule':'(arange(n) % folds)[rng.permutation(n)]',
    'current_and_pre_refactor_fold_rule':'fold_ids[rng.permutation(n)] = arange(n) % folds',
    'diagnostics':rows,
}
out=bundle/'comparisons/product_weight_variance_causality.json'
out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps(result,indent=2))
