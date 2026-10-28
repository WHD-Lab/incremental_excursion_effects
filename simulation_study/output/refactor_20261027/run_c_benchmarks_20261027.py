"""Execute the three authorized full C-benchmark reruns, sequentially."""
from pathlib import Path
from datetime import datetime, timezone
import collections
import csv
import hashlib
import json
import math
import os
import shlex
import shutil
import subprocess
import time

ROOT = Path('/workspace/incremental_excursion_effects')
BUNDLE = ROOT / 'simulation_study/output/refactor_20261027'
SETTINGS = [
    ('binary_past_score', 'benchmark_prefix_control', 'prefix_benchmark_20261020',
     20261020, 2, ['--horizon', '100']),
    ('persistent_past_score', 'benchmark_persistent_prefix', 'persistent_prefix_20261020',
     20261021, 3, []),
    ('noisy_past_score', 'benchmark_noisy_prefix', 'noisy_prefix_20261020',
     20261022, 12, []),
]
METHODS = {'plain_tail', 'current_cv', 'prefix_calibrated', 'prefix_unit',
           'oracle_tail', 'oracle_prefix_unit'}


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def compare_csv(old, new):
    with old.open(newline='') as stream:
        reader = csv.DictReader(stream)
        old_fields, before = reader.fieldnames, list(reader)
    with new.open(newline='') as stream:
        reader = csv.DictReader(stream)
        new_fields, after = reader.fieldnames, list(reader)
    result = {'old_rows': len(before), 'new_rows': len(after),
              'same_columns': old_fields == new_fields,
              'numeric_comparisons': 0, 'numeric_differences': 0,
              'numeric_outside_tolerance': 0, 'text_differences': 0,
              'max_absolute_difference': 0., 'examples': []}
    for index, (left, right) in enumerate(zip(before, after)):
        for key in old_fields:
            if key not in right:
                continue
            first, second = left[key], right[key]
            try:
                x, y = float(first), float(second)
            except (TypeError, ValueError):
                if first != second:
                    result['text_differences'] += 1
                    if len(result['examples']) < 10:
                        result['examples'].append({'row': index + 1, 'field': key,
                                                   'old': first, 'new': second})
                continue
            result['numeric_comparisons'] += 1
            if math.isnan(x) and math.isnan(y):
                continue
            if x == y:
                continue
            result['numeric_differences'] += 1
            difference = abs(x - y)
            if math.isfinite(difference):
                result['max_absolute_difference'] = max(result['max_absolute_difference'], difference)
            if not math.isclose(x, y, rel_tol=1e-8, abs_tol=1e-10):
                result['numeric_outside_tolerance'] += 1
                if len(result['examples']) < 10:
                    result['examples'].append({'row': index + 1, 'field': key,
                                               'old': first, 'new': second})
    result['equivalent_within_tolerance'] = (
        result['old_rows'] == result['new_rows'] and result['same_columns']
        and result['numeric_outside_tolerance'] == 0 and result['text_differences'] == 0)
    return result


def validate(identifier, archived, cells):
    out = BUNDLE / identifier
    old = ROOT / 'simulation_study/output' / archived
    previous = json.loads((old / 'run_manifest.json').read_text())
    current = json.loads((out / 'run_manifest.json').read_text())
    with (out / 'replicates.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    counts = collections.Counter((r['scenario'], r['estimator']) for r in rows)
    keys = [(r['scenario'], int(r['replicate']), r['estimator']) for r in rows]
    scenarios = sorted({r['scenario'] for r in rows})
    complete = (len(rows) == cells * 1000 * 6 and len(scenarios) == cells
                and len(keys) == len(set(keys))
                and set(r['estimator'] for r in rows) == METHODS
                and set(counts.values()) == {1000}
                and all(set(int(r['replicate']) for r in rows if r['scenario'] == s)
                        == set(range(1, 1001)) for s in scenarios))
    finite = all(math.isfinite(float(r[key])) for r in rows for key in ('estimate', 'se', 'truth'))
    valid_se = all(float(r['se']) >= 0 for r in rows)
    coverage_ok = all(int(r['covered']) == int(abs(float(r['estimate']) - float(r['truth']))
                                              <= 1.96 * float(r['se'])) for r in rows)
    outputs = {name: {'exists': (out / name).is_file(),
                      'hash_matches': (out / name).is_file() and digest(out / name) == expected}
               for name, expected in current['outputs'].items()}
    comparisons = {name: compare_csv(old / name, out / name)
                   for name in previous['outputs'] if name.endswith('.csv')
                   and (old / name).is_file() and (out / name).is_file()}
    source_hashes = current.get('scientific_design', {}).get('source_hashes', {})
    source_checks = {name: (ROOT / name).is_file() and digest(ROOT / name) == expected
                     for name, expected in source_hashes.items()}
    result = {'id': identifier, 'archived_directory': str(old.relative_to(ROOT)),
              'rerun_directory': str(out.relative_to(ROOT)), 'validated_at_utc': now(),
              'expected_cells': cells, 'actual_cells': len(scenarios), 'replicate_rows': len(rows),
              'expected_replicate_rows': cells * 1000 * 6, 'complete_unique_counts': complete,
              'finite_estimates_ses_truths': finite, 'nonnegative_ses': valid_se,
              'coverage_indicators_recomputed': coverage_ok,
              'new_manifest_output_checks': outputs, 'new_manifest_source_checks': source_checks,
              'comparison_tolerance': {'absolute': 1e-10, 'relative': 1e-8},
              'comparison_scope': 'All CSVs listed in archived run_manifest.json, aligned in saved row order; historical outputs unchanged.',
              'archived_manifest_csv_comparisons': comparisons}
    result['validation_passed'] = complete and finite and valid_se and coverage_ok and all(
        v['hash_matches'] for v in outputs.values()) and all(source_checks.values())
    result['archived_csvs_equivalent_within_tolerance'] = all(
        r['equivalent_within_tolerance'] for r in comparisons.values())
    save(BUNDLE / 'comparisons' / f'{identifier}.json', result)
    return result


def main():
    environment = os.environ.copy()
    environment.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
                       UV_CACHE_DIR='/tmp/codex-simulation-uv-cache', PYTHONUNBUFFERED='1')
    (BUNDLE / 'logs').mkdir(parents=True, exist_ok=True)
    for identifier, module, archived, seed, cells, extra in SETTINGS:
        output = BUNDLE / identifier
        if output.exists() and any(output.iterdir()):
            raise RuntimeError(f'Refusing to overwrite nonempty output {output}')
        command = [shutil.which('uv'), 'run', '--locked', 'python', '-u', '-m',
                   'simulation_study.' + module, '--n', '300', '--r', '1000',
                   '--folds', '5', '--inner-folds', '3', '--workers', '1',
                   '--seed', str(seed), '--bootstrap-reps', '2000', '--plot',
                   *extra, '--out', str(output.relative_to(ROOT))]
        record = {'id': identifier, 'command': shlex.join(command), 'argv': command,
                  'cwd': str(ROOT), 'started_at_utc': now(), 'status': 'running',
                  'environment_overrides': {key: environment[key] for key in
                      ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'UV_CACHE_DIR', 'PYTHONUNBUFFERED')}}
        started = time.perf_counter()
        log = BUNDLE / 'logs' / f'{identifier}.log'
        record['log'] = str(log.relative_to(ROOT))
        with log.open('x') as stream:
            stream.write(json.dumps(record) + '\n')
            stream.flush()
            process = subprocess.Popen(command, cwd=ROOT, env=environment, stdout=stream,
                                       stderr=subprocess.STDOUT)
            record['pid'] = process.pid
            save(BUNDLE / 'comparisons' / f'{identifier}.execution.json', record)
            print(json.dumps({'event': 'started', 'id': identifier, 'pid': process.pid,
                              'at': record['started_at_utc']}), flush=True)
            code = process.wait()
        record.update(exit_code=code, ended_at_utc=now(), runtime_seconds=time.perf_counter() - started,
                      status='complete' if code == 0 else 'failed')
        if code == 0:
            try:
                result = validate(identifier, archived, cells)
                record['validation_passed'] = result['validation_passed']
                record['archived_csvs_equivalent_within_tolerance'] = result['archived_csvs_equivalent_within_tolerance']
            except Exception as error:
                record.update(validation_passed=False, validation_error=repr(error))
        save(BUNDLE / 'comparisons' / f'{identifier}.execution.json', record)
        print(json.dumps({'event': 'finished', **record}), flush=True)


if __name__ == '__main__':
    main()
