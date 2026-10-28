"""Run assigned full studies into fresh destinations and compare saved outputs."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import json
import math
import os
import shlex
import subprocess
import time

ROOT = Path('/workspace/incremental_excursion_effects')
BUNDLE = ROOT / 'simulation_study/output/refactor_20261027'
STUDIES = [
    ('section72_structured', 'simulation_study.section72_structured_comparison',
     'section72_structured_20261023', 'section72',
     ('direct', 'aug_full_crossfit', 'aug_tail_crossfit', 'tail_prefix_crossfit',
      'tail_prefix_f_crossfit', 'aug_tail_oracle')),
    ('section73_signed', 'simulation_study.simulate_section73_long_horizon',
     'section73_final', 'section73', ('direct', 'aug_tail_crossfit', 'aug_tail_oracle')),
    ('historical_section72', 'simulation_study.simulate_section72_estimators',
     'section72_final', 'section72',
     ('direct', 'aug_full_crossfit', 'aug_tail_crossfit', 'tail_cv_crossfit', 'aug_tail_oracle')),
]


def utc():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_command(study_id, command, *, suffix=''):
    log = BUNDLE / 'logs' / f'{study_id}{suffix}.log'
    metadata = log.with_suffix('.execution.json')
    env = os.environ.copy()
    env.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
               NUMEXPR_NUM_THREADS='1', PYTHONUNBUFFERED='1',
               UV_CACHE_DIR='/tmp/core-rerun-uv-cache')
    result = {'study_id': study_id, 'command': shlex.join(command), 'argv': command,
              'cwd': str(ROOT), 'started_at_utc': utc(), 'status': 'running',
              'environment_overrides': {key: env[key] for key in (
                  'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                  'NUMEXPR_NUM_THREADS', 'PYTHONUNBUFFERED', 'UV_CACHE_DIR')}, 'log': str(log)}
    write_json(metadata, result)
    write_json(BUNDLE / 'receipts' / f'{study_id}{suffix}.json', result)
    start = time.monotonic()
    print(f'START {study_id}{suffix} {result["started_at_utc"]} {result["command"]}', flush=True)
    with log.open('x') as handle:
        process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=handle,
                                   stderr=subprocess.STDOUT, text=True)
        result['pid'] = process.pid
        write_json(metadata, result)
        exit_code = process.wait()
    result.update(ended_at_utc=utc(), runtime_seconds=time.monotonic() - start,
                  exit_code=exit_code, status='complete' if exit_code == 0 else 'failed')
    write_json(metadata, result)
    print(f'END {study_id}{suffix} exit={exit_code} seconds={result["runtime_seconds"]:.3f}', flush=True)
    return result


def read_csv(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))


def scalar_diff(a, b):
    try:
        x, y = float(a), float(b)
    except (TypeError, ValueError):
        return {'equal': a == b, 'kind': 'text'}
    if math.isnan(x) and math.isnan(y):
        return {'equal': True, 'kind': 'numeric', 'abs_difference': 0.0}
    if not math.isfinite(x) or not math.isfinite(y):
        return {'equal': x == y, 'kind': 'text'}
    return {'equal': x == y, 'kind': 'numeric', 'abs_difference': abs(x-y),
            'within_tolerance': math.isclose(x, y, rel_tol=1e-10, abs_tol=1e-12)}


def compare_csv(old_path, new_path, keys):
    old, new = read_csv(old_path), read_csv(new_path)
    old_map = {tuple(row[key] for key in keys): row for row in old}
    new_map = {tuple(row[key] for key in keys): row for row in new}
    common = old_map.keys() & new_map.keys()
    columns = sorted(set(old[0]) & set(new[0])) if old and new else []
    report = {'old_path': str(old_path), 'new_path': str(new_path),
              'old_sha256': digest(old_path), 'new_sha256': digest(new_path),
              'byte_identical': digest(old_path) == digest(new_path),
              'old_rows': len(old), 'new_rows': len(new), 'keys': list(keys),
              'old_unique_keys': len(old_map), 'new_unique_keys': len(new_map),
              'missing_new_keys': [list(key) for key in sorted(old_map.keys() - new_map.keys())],
              'extra_new_keys': [list(key) for key in sorted(new_map.keys() - old_map.keys())],
              'columns': {}}
    for column in columns:
        checks = [scalar_diff(old_map[key][column], new_map[key][column]) for key in common]
        numeric = [check for check in checks if check['kind'] == 'numeric']
        report['columns'][column] = {
            'exact_mismatches': sum(not check['equal'] for check in checks),
            'max_absolute_difference': max((check['abs_difference'] for check in numeric), default=None),
            'beyond_tolerance': sum(not check.get('within_tolerance', check['equal']) for check in checks),
        }
    return report


def compare_study(study_id, previous, prefix, methods):
    current = BUNDLE / study_id
    old = ROOT / 'simulation_study/output' / previous
    records = read_csv(current / f'{prefix}_replicates.csv')
    targets = ('g_s2', 'g_s3') if prefix == 'section73' else ('',)
    observed = Counter((row.get('target', ''), row['estimator']) for row in records)
    expected = {(target, method): 1000 for target in targets for method in methods}
    assert dict(observed) == expected, (study_id, observed)
    for target, method in expected:
        selected = [row for row in records if row.get('target', '') == target and row['estimator'] == method]
        assert {int(row['replicate']) for row in selected} == set(range(1, 1001))
        assert all(math.isfinite(float(row['estimate'])) and math.isfinite(float(row['se']))
                   and float(row['se']) >= 0 for row in selected)
    manifest = json.loads((current / 'run_manifest.json').read_text())
    for name, expected_value in {'n': 300, 'replicates': 1000, 'folds': 5, 'seed': 20260511, 'horizon': 100}.items():
        assert manifest['parameters'][name] == expected_value
    hashes = {name: digest(current/name) == value for name, value in manifest['outputs'].items()}
    assert all(hashes.values()), hashes
    keys = ('target', 'estimator') if prefix == 'section73' else ('estimator',)
    report = {'study_id': study_id, 'validation_at_utc': utc(), 'expected_replicates_per_cell': 1000,
              'replicate_records': len(records), 'complete_unique_replicates': True,
              'finite_estimates_and_se': True, 'settings': manifest['parameters'],
              'manifest_output_hashes_match': hashes,
              'summary': compare_csv(old/f'{prefix}_summary.csv', current/f'{prefix}_summary.csv', keys),
              'replicates': compare_csv(old/f'{prefix}_replicates.csv', current/f'{prefix}_replicates.csv',
                                        ('replicate', *keys)),
              'tables': {}}
    for path in sorted(current.glob('*.tex')):
        historical = old/path.name
        if historical.exists():
            report['tables'][path.name] = {'byte_identical': path.read_bytes() == historical.read_bytes(),
                                          'text_identical': path.read_text() == historical.read_text(),
                                          'old_sha256': digest(historical), 'new_sha256': digest(path)}
    write_json(BUNDLE/'comparisons'/f'{study_id}.json', report)
    print(f'VALIDATED {study_id}: {len(records)} method rows; '
          f'summary byte identical={report["summary"]["byte_identical"]}; '
          f'replicates byte identical={report["replicates"]["byte_identical"]}', flush=True)


def main():
    BUNDLE.joinpath('logs').mkdir(parents=True, exist_ok=True)
    BUNDLE.joinpath('comparisons').mkdir(parents=True, exist_ok=True)
    for study_id, module, previous, prefix, methods in STUDIES:
        destination = BUNDLE/study_id
        if destination.exists() and any(destination.iterdir()):
            raise RuntimeError(f'Refusing nonempty output: {destination}')
        command = ['uv', 'run', '--locked', 'python', '-m', module, '--n', '300', '--r', '1000',
                   '--seed', '20260511', '--folds', '5']
        if study_id == 'section72_structured':
            command += ['--workers', '1']
        command += ['--out', str(destination.relative_to(ROOT))]
        result = run_command(study_id, command)
        if result['exit_code']:
            raise RuntimeError(f'{study_id} failed; see {result["log"]}')
        if study_id == 'section73_signed':
            relative = str(destination.relative_to(ROOT))
            render = run_command(study_id, ['uv', 'run', '--locked', 'python', '-m',
                'simulation_study.render_section73_augmented', '--source', relative, '--out', relative],
                suffix='.render')
            if render['exit_code']:
                raise RuntimeError(f'{study_id} rendering failed')
        compare_study(study_id, previous, prefix, methods)


if __name__ == '__main__':
    main()
