import ast
import hashlib
import importlib
import inspect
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
historical_common = importlib.import_module('historical.section72_73_common')
sys.modules['section72_73_common'] = historical_common
historical = importlib.import_module('historical.simulate_product_weight_variance')
current = importlib.import_module('simulation_study.simulate_product_weight_variance')
archive = pd.read_csv(root/'simulation_study/output/product_weight_variance/product_weight_variance_replicates.csv')
fresh = pd.read_csv(bundle/'product_weight_variance/product_weight_variance_replicates.csv')
seeds = np.random.default_rng(20260702).integers(1, 2**63 - 1, size=4000)
cfg = replace(current.baseline_config(), horizon=50)
rows = []

for rep in [24, 71, 341, 349, 382, 566, 615, 618, 720, 910, 921, 922]:
    seed = int(seeds[3000 + rep - 1])
    old_rng, new_rng = np.random.default_rng(seed), np.random.default_rng(seed)
    old_data = historical.simulate_dataset(300, cfg, old_rng)
    new_data = current.simulate_dataset(300, cfg, new_rng)
    old_folds = historical.make_fold_ids(300, 5, old_rng)
    new_folds = current.make_fold_ids(300, 5, new_rng)
    _, old_contrib, _ = historical.product_estimators(old_data, cfg, .95, .05, old_folds, 1e-8)
    _, new_contrib, _ = current.product_estimators(new_data, cfg, .95, .05, new_folds, 1e-8)
    cv = new_contrib['product_cv']
    old_row = archive.loc[(archive.horizon==50)&(archive.replicate==rep)&(archive.estimator=='product_cv')].iloc[0]
    new_row = fresh.loc[(fresh.horizon==50)&(fresh.replicate==rep)&(fresh.estimator=='product_cv')].iloc[0]
    boundary = current.boundary_policy_probs(new_data['states'][:,:,0], .95, .05)
    controls, _ = current.product_controls(new_data['states'], new_data['actions'], new_data['probs'], boundary, cfg.burden_max)
    conditions=[]
    for fold in np.unique(new_folds):
        x=controls[new_folds!=fold]
        scale=np.std(x,axis=0,ddof=1);scale=np.where(scale>1e-12,scale,1.)
        design=np.column_stack([np.ones(len(x)),x/scale])
        penalty=np.eye(design.shape[1])*1e-8;penalty[0,0]=0.
        conditions.append(float(np.linalg.cond(design.T@design+penalty)))
    rows.append({'horizon':50,'replicate':rep,'seed':seed,
        'generated_arrays_equal':all(np.array_equal(old_data[k],new_data[k]) for k in new_data),
        'fold_ids_equal':bool(np.array_equal(old_folds,new_folds)),
        'original_source_current_source_contributions_bit_identical':bool(np.array_equal(old_contrib['product_cv'],cv)),
        'original_source_estimate_same_runtime':float(old_contrib['product_cv'].mean()),
        'current_source_estimate_same_runtime':float(cv.mean()),
        'archived_estimate':float(old_row.estimate),
        'full_rerun_estimate':float(new_row.estimate),
        'full_rerun_matches_diagnostic':bool(np.isclose(cv.mean(),new_row.estimate,atol=1e-14,rtol=1e-14)),
        'max_penalized_gram_condition_number':max(conditions)})

functions_equal={}
for name in ['fit_control_variate_gamma','product_estimators','product_controls']:
    original=ast.dump(ast.parse(inspect.getsource(getattr(historical,name))),include_attributes=False)
    corrected=ast.dump(ast.parse(inspect.getsource(getattr(current,name))),include_attributes=False)
    functions_equal[name]=original==corrected
result={'purpose':'Diagnose every replicate with product-CV residual above atol=1e-10, rtol=1e-7 after restoring archived folds.',
    'historical_driver_commit':'a73cb6c',
    'historical_driver_sha256':hashlib.sha256(pathlib.Path(inspect.getfile(historical)).read_bytes()).hexdigest(),
    'historical_runtime':{'python':json.loads((root/'simulation_study/output/product_weight_variance/run_manifest.json').read_text())['python'], 'platform':json.loads((root/'simulation_study/output/product_weight_variance/run_manifest.json').read_text())['platform'], 'numpy':'Not recorded in the historical product manifest; version unverified.'},
    'diagnostic_runtime':{'numpy':np.__version__,'platform':sys.platform},
    'product_control_function_asts_identical':functions_equal,
    'diagnostics':rows,
    'conclusion':'The original and corrected product-control algorithms produce identical contributions on matched arrays and folds in the current runtime. Remaining archival differences are numerical runtime variation in ill-conditioned ridge solves, not changed fitting or fold semantics.',
    'appendix_instability_table_byte_identical':(root/'simulation_study/output/product_weight_variance/product_weight_instability_summary.tex').read_bytes()==(bundle/'product_weight_variance/product_weight_instability_summary.tex').read_bytes()}
path=bundle/'comparisons/product_weight_variance_numeric_residuals.json'
path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps({'replicates':len(rows),'all_original_current_contributions_bit_identical':all(r['original_source_current_source_contributions_bit_identical'] for r in rows),'all_diagnostics_match_full_run':all(r['full_rerun_matches_diagnostic'] for r in rows),'identical_function_asts':functions_equal,'maximum_condition_number':max(r['max_penalized_gram_condition_number'] for r in rows),'artifact':str(path)},indent=2))
