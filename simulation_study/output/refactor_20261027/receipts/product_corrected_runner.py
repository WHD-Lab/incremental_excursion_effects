import argparse, csv, hashlib, json, os, pathlib, shlex, subprocess, time
from datetime import datetime, timezone

root = pathlib.Path('/workspace/incremental_excursion_effects')
bundle = root / 'simulation_study/output/refactor_20261027'
python = root / '.venv/bin/python'
parser = argparse.ArgumentParser()
parser.add_argument('--source-snapshot-sha256', required=True)
parser.add_argument('--source-snapshot-file', required=True)
args = parser.parse_args()
snapshot = args.source_snapshot_sha256
snapshot_file = bundle / args.source_snapshot_file
assert hashlib.sha256(snapshot_file.read_bytes()).hexdigest() == snapshot, 'Source archive hash mismatch'
env = os.environ.copy()
env.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', PYTHONUNBUFFERED='1')

def now(): return datetime.now(timezone.utc).isoformat()
def save(path, obj):
    pending = path.with_suffix(path.suffix + '.tmp')
    pending.write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n')
    pending.replace(path)

jobs = [
    ('retained_policy', [str(python), '-u', '-m', 'simulation_study.simulate_section74_pessimistic_policy_improvement',
        '--n-grid', '300,100,50', '--r', '1000', '--seed', '20260601', '--folds', '5', '--alpha', '.05',
        '--scenarios', 'nonnull,null', '--c-grid', '.002,.005,.01,.02,.05', '--main-c', '.01',
        '--optimizer-tol', '1e-10', '--out', str(bundle / 'retained_policy')]),
    ('product_weight_variance', [str(python), '-u', '-m', 'simulation_study.simulate_product_weight_variance',
        '--horizons', '5,10,25,50,100', '--n', '300', '--r', '1000', '--folds', '5', '--seed', '20260702',
        '--q-high', '.95', '--q-low', '.05', '--ridge', '1e-8', '--out', str(bundle / 'product_weight_variance')]),
]
for name, argv in jobs[1:]:
    out = bundle / name
    if out.exists() and any(out.iterdir()):
        entries = list(out.iterdir())
        reserved = len(entries) == 1 and entries[0].name == 'runner_claim.json' and json.loads(entries[0].read_text()).get('purpose') == 'reserved_for_corrected_product_full_rerun'
        if not reserved:
            raise RuntimeError(f'Refuse to overwrite nonempty output: {out}')
    receipt_path = bundle / 'receipts' / f'{name}.json'
    log_path = bundle / 'logs' / f'{name}.log'
    receipt = dict(id=name, argv=argv, command=shlex.join(argv), cwd=str(root),
        environment={key:env[key] for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','PYTHONUNBUFFERED')},
        source_snapshot_sha256=snapshot, source_snapshot_file=args.source_snapshot_file, prior_attempt='attempts/product_weight_variance_prior_fold_order', start_utc=now(), status='launching', wrapper_pid=os.getpid(),
        log=str(log_path), output=str(out))
    save(receipt_path, receipt)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'runner_claim.json').write_text(json.dumps({'owner_receipt': str(receipt_path), 'start_utc': receipt['start_utc']}, indent=2) + '\n')
    start = time.monotonic()
    with log_path.open('w') as log:
        child = subprocess.Popen(argv, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
        receipt.update(status='running', pid=child.pid)
        save(receipt_path, receipt)
        print(json.dumps({'id':name,'pid':child.pid,'start_utc':receipt['start_utc'],'log':str(log_path)}), flush=True)
        code = child.wait()
    receipt.update(status='completed' if code==0 else 'failed', exit_code=code, end_utc=now(), elapsed_seconds=time.monotonic()-start)
    if (out/'run_manifest.json').is_file():
        receipt['run_manifest_sha256'] = hashlib.sha256((out/'run_manifest.json').read_bytes()).hexdigest()
    save(receipt_path, receipt)
    print(json.dumps(receipt), flush=True)
    if code:
        raise SystemExit(code)
