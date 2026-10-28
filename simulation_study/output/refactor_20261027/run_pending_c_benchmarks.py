"""Run held C-benchmark families after explicit per-family CPU allocation.

This orchestration change does not change any scientific source or RNG setting.
The initial binary benchmark must finish and its original wrapper must exit
before this scheduler is started. Allocations are read between families.
"""
from pathlib import Path
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import time

BUNDLE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('original_c_benchmark_orchestration',
                                             BUNDLE / 'run_c_benchmarks_20261027.original.py')
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
ROOT = original.ROOT


def allocation(identifier):
    """None means root has not yet allocated CPU slots; no process may start."""
    value = json.loads((BUNDLE / 'c_benchmark_workers.json').read_text()).get(identifier)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 4:
        raise ValueError('worker allocation must be an integer from one to four or null')
    return value


def main():
    binary_receipt = json.loads((BUNDLE / 'comparisons/binary_past_score.execution.json').read_text())
    if binary_receipt.get('status') != 'complete' or not binary_receipt.get('validation_passed'):
        raise RuntimeError('The binary run must complete and validate before pending families start')
    environment = os.environ.copy()
    environment.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
                       UV_CACHE_DIR='/tmp/codex-simulation-uv-cache', PYTHONUNBUFFERED='1')
    for identifier, module, archived, seed, cells, extra in original.SETTINGS[1:]:
        receipt_path = BUNDLE / 'comparisons' / f'{identifier}.execution.json'
        if receipt_path.exists():
            receipt = json.loads(receipt_path.read_text())
            if receipt.get('status') == 'complete' and receipt.get('validation_passed'):
                print(json.dumps({'event':'already_complete','id':identifier}), flush=True)
                continue
            raise RuntimeError(f'Reconcile the existing execution receipt before restarting {identifier}')
        workers = allocation(identifier)
        if workers is None:
            print(json.dumps({'event':'awaiting_worker_allocation','id':identifier,
                              'config':'c_benchmark_workers.json'}), flush=True)
            return
        output = BUNDLE / identifier
        if output.exists() and any(output.iterdir()):
            raise RuntimeError(f'Refusing to overwrite nonempty output {output}')
        command = [shutil.which('uv'), 'run', '--locked', 'python', '-u', '-m',
                   'simulation_study.' + module, '--n', '300', '--r', '1000',
                   '--folds', '5', '--inner-folds', '3', '--workers', str(workers),
                   '--seed', str(seed), '--bootstrap-reps', '2000', '--plot',
                   *extra, '--out', str(output.relative_to(ROOT))]
        record = {'id':identifier,'command':shlex.join(command),'argv':command,
                  'cwd':str(ROOT),'started_at_utc':original.now(),'status':'running',
                  'workers':workers,'scheduler':'run_pending_c_benchmarks.py',
                  'allocation_source':'c_benchmark_workers.json',
                  'source_snapshot':{'archive': 'source_snapshot_product_fold_fix.tar.gz', 'archive_sha256': '6ad7b38515ba08af6176e60ba5a6379e02aa2658c452273bff462837b42ee69d', 'source_index': 'sources_product_fold_fix.json', 'source_index_sha256': '3c06d1e2fcb137448099e9e28aa172e85431af878c652802e097ce4594d28997', 'context': 'Corrected snapshot changes only unrelated product driver and its regression test; noisy benchmark and shared scientific core unchanged.'},
                  'environment_overrides':{key:environment[key] for key in
                      ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS',
                       'UV_CACHE_DIR','PYTHONUNBUFFERED')}}
        started = time.perf_counter()
        log = BUNDLE / 'logs' / f'{identifier}.log'
        record['log'] = str(log.relative_to(ROOT))
        with log.open('x') as stream:
            stream.write(json.dumps(record)+'\n'); stream.flush()
            process = subprocess.Popen(command,cwd=ROOT,env=environment,stdout=stream,
                                       stderr=subprocess.STDOUT)
            record['pid']=process.pid
            original.save(receipt_path,record)
            print(json.dumps({'event':'started','id':identifier,'pid':process.pid,
                              'workers':workers,'at':record['started_at_utc']}),flush=True)
            code=process.wait()
        record.update(exit_code=code,ended_at_utc=original.now(),
                      runtime_seconds=time.perf_counter()-started,
                      status='complete' if code==0 else 'failed')
        if code==0:
            try:
                result=original.validate(identifier,archived,cells)
                record['validation_passed']=result['validation_passed']
                record['archived_csvs_equivalent_within_tolerance']=result['archived_csvs_equivalent_within_tolerance']
            except Exception as error:
                record.update(validation_passed=False,validation_error=repr(error))
        original.save(receipt_path,record)
        print(json.dumps({'event':'finished',**record}),flush=True)
        if code!=0 or not record.get('validation_passed'):
            raise RuntimeError(f'Run or validation failed for {identifier}; reconcile before continuing')


if __name__=='__main__':
    main()
