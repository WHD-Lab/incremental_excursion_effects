import argparse, hashlib, itertools, json, pathlib
import numpy as np
import pandas as pd

root = pathlib.Path('/workspace/incremental_excursion_effects')
bundle = root/'simulation_study/output/refactor_20261027'
parser=argparse.ArgumentParser(); parser.add_argument('study',choices=['retained_policy','product_weight_variance']);args=parser.parse_args()
name=args.study
new=bundle/name
old=root/'simulation_study/output'/('section74_final' if name=='retained_policy' else name)
atol,rtol=1e-10,1e-7

def read_csv(path):
    # Preserve the literal scientific scenario label 'null'; only explicit
    # numeric missing values are parsed as NaN.
    return pd.read_csv(path, keep_default_na=False, na_values=['nan', ''], low_memory=False)

def scalar(x):
    if isinstance(x,np.generic):x=x.item()
    if isinstance(x,float) and not np.isfinite(x):return None
    return x

def compare(filename,keys,expected_rows=None):
    actual, previous=read_csv(new/filename),read_csv(old/filename)
    report={'file':filename,'keys':keys,'new_rows':len(actual),'historical_rows':len(previous),
        'columns_equal':list(actual.columns)==list(previous.columns),'duplicate_keys':int(actual.duplicated(keys).sum())}
    if expected_rows is not None:report['expected_rows']=expected_rows;report['row_count_ok']=len(actual)==expected_rows
    a=actual.set_index(keys).sort_index(); b=previous.set_index(keys).sort_index()
    report['identity_set_equal']=a.index.equals(b.index)
    if not report['identity_set_equal'] or not report['columns_equal'] or report['duplicate_keys']:return report
    differences={}
    for column in a:
        av,bv=a[column],b[column]
        if pd.api.types.is_numeric_dtype(av) and pd.api.types.is_numeric_dtype(bv):
            x,y=av.to_numpy(float),bv.to_numpy(float)
            equal=np.isclose(x,y,atol=atol,rtol=rtol,equal_nan=True)
            finite=np.isfinite(x)&np.isfinite(y)
            unexpected=~equal
            expected=np.zeros(len(a),bool)
            if name=='retained_policy':
                idx=a.reset_index()[keys]
                null_oracle=(idx['scenario'].eq('null')&idx['gradient_estimator'].eq('truth')&idx['method'].eq('oracle')).to_numpy() if 'method' in keys else np.zeros(len(a),bool)
                if column in ('recommend','recommend_rate','bad_recommend_rate'):
                    expected=null_oracle & (x==0)&(y==1)
                elif column=='positive_linear_if_recommended':
                    expected=null_oracle & np.isnan(x)&(y==0)
                unexpected &= ~expected
            if np.any(~equal) or np.any(finite & (x!=y)):
                bad_indices=np.flatnonzero(unexpected)
                diff=np.abs(x[finite]-y[finite])
                scale=np.maximum(np.maximum(np.abs(x[finite]),np.abs(y[finite])),1e-300)
                details={'different_at_tolerance':int((~equal).sum()),'expected_corrected_flag_differences':int(expected.sum()),
                         'unexpected_at_tolerance':int(unexpected.sum()),'max_abs_difference':float(diff.max()) if len(diff) else 0.,
                         'max_relative_difference':float((diff/scale).max()) if len(diff) else 0.}
                details['examples']=[{'key':[scalar(v) for v in (a.index[j] if isinstance(a.index[j],tuple) else (a.index[j],))],
                    'historical':scalar(y[j]),'current':scalar(x[j])} for j in bad_indices[:8]]
                differences[column]=details
        else:
            equal=(av.eq(bv)|(av.isna()&bv.isna())).to_numpy()
            if not equal.all():differences[column]={'unexpected_at_tolerance':int((~equal).sum())}
    report['column_differences']=differences
    report['unexpected_differences']=sum(v['unexpected_at_tolerance'] for v in differences.values())
    return report

if name=='retained_policy':
    tables=[compare('section74_truth.csv',['scenario','n','c'],30),
            compare('section74_replicates.csv',['scenario','n','replicate','gradient_estimator','method','c'],180000),
            compare('section74_summary.csv',['scenario','n','gradient_estimator','method','c'],180)]
    records=read_csv(new/'section74_replicates.csv')
    group_counts=records.groupby(['scenario','n','gradient_estimator','method','c']).size()
    completeness={'groups':len(group_counts),'expected_groups':180,'minimum_replicates_per_group':int(group_counts.min()),
        'maximum_replicates_per_group':int(group_counts.max()),'each_group_has_1000':bool((group_counts==1000).all()),
        'scenarios':sorted(records.scenario.unique().tolist()),'sample_sizes':sorted(records.n.unique().tolist()),
        'replicate_ids_complete':bool(records.groupby(['scenario','n','gradient_estimator','method','c']).replicate.apply(lambda x:set(x)==set(range(1,1001))).all()),
        'corrected_null_oracle_zero_recommendations':bool((records.loc[(records.scenario=='null')&(records.method=='oracle'),'recommend']==0).all())}
else:
    tables=[compare('product_weight_variance_replicates.csv',['horizon','replicate','estimator'],15000),
        compare('product_weight_variance_summary.csv',['horizon','estimator'],15),
        compare('product_weight_variance_truths.csv',['horizon','target'],10),
        compare('product_weight_diagnostics_replicates.csv',['horizon','replicate'],5000),
        compare('product_weight_diagnostics_summary.csv',['horizon'],5)]
    records=read_csv(new/'product_weight_variance_replicates.csv');group_counts=records.groupby(['horizon','estimator']).size()
    completeness={'groups':len(group_counts),'expected_groups':15,'minimum_replicates_per_group':int(group_counts.min()),
        'maximum_replicates_per_group':int(group_counts.max()),'each_group_has_1000':bool((group_counts==1000).all()),
        'horizons':sorted(records.horizon.unique().tolist()),
        'replicate_ids_complete':bool(records.groupby(['horizon','estimator']).replicate.apply(lambda x:set(x)==set(range(1,1001))).all())}
manifest=json.loads((new/'run_manifest.json').read_text())
hashes={path:hashlib.sha256((new/path).read_bytes()).hexdigest()==expected for path,expected in manifest['outputs'].items()}
result={'study':name,'new_directory':str(new.relative_to(root)),'historical_directory':str(old.relative_to(root)),
    'comparison_tolerance':{'absolute':atol,'relative':rtol,'nan_equal':True},'completeness':completeness,
    'run_manifest_outputs_match':hashes,'tables':tables,'notes':['No historical output files were modified.',
    'Expected policy change: zero-gradient oracle now abstains; historical null-oracle recommendations and bad-recommendations were incorrectly one.'] if name=='retained_policy' else ['Bias comparisons use each estimator own target; policy-value and derivative estimands differ.','No historical output files were modified.']}
path=bundle/'comparisons'/f'{name}.json';path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps({'study':name,'completeness':completeness,'manifest_hashes_match':all(hashes.values()),
    'unexpected_numeric_differences':sum(t.get('unexpected_differences',0) for t in tables),'comparison':str(path)},indent=2))
