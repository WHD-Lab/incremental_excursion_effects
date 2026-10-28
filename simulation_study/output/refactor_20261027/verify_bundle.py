"""Verify rerun completeness, preserved baselines, and frozen-source integrity."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import tarfile

BUNDLE = Path(__file__).resolve().parent
ROOT = BUNDLE.parents[2]


def read(path):
    return json.loads(path.read_text())


def digest(path):
    hasher = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            hasher.update(block)
    return hasher.hexdigest()


def comparison_passed(name, report):
    if name in {'section71_future_path', 'appendix_utilities_tilts',
                'efficiency_ladder_exact', 'historical_thompson'}:
        return (report.get('status') == 'validated'
                and all(report['completeness_checks'].values())
                and report['cells_different_at_tolerance'] == 0)
    if name in {'section72_structured', 'section73_signed', 'historical_section72'}:
        return (report['complete_unique_replicates'] and report['finite_estimates_and_se']
                and all(report['manifest_output_hashes_match'].values())
                and all(column['beyond_tolerance'] == 0
                        for table in ('summary', 'replicates')
                        for column in report[table]['columns'].values()))
    if name in {'binary_past_score', 'persistent_past_score', 'noisy_past_score'}:
        return report['validation_passed'] and report['archived_csvs_equivalent_within_tolerance']
    if name == 'efficiency_ladder':
        return (report['status'] == 'verified' and report['successful_jobs'] == 6000
                and report['failed_jobs'] == 0
                and report['independent_numeric_discrepancy_count'] == 0
                and report['checkpoint_archive']['sha256']
                == digest(BUNDLE / name / 'checkpoint.jsonl.gz'))
    if name in {'retained_policy', 'product_weight_variance'}:
        raw_differences = sum(table.get('unexpected_differences', 0) for table in report['tables'])
        numerical_check = raw_differences == 0
        if name == 'product_weight_variance' and raw_differences:
            evidence = report['numeric_residual_evidence']
            path = BUNDLE / evidence['path']
            proof = read(path)
            resolutions = report['difference_resolutions']
            numerical_check = (
                raw_differences == report['raw_numeric_differences_at_tolerance']
                == report['explained_numeric_differences'] == len(resolutions)
                and report['unexplained_numeric_differences'] == 0
                and digest(path) == evidence['sha256']
                and all(proof['product_control_function_asts_identical'].values())
                and len(proof['diagnostics']) == evidence['replicates_checked']
                and all(all(row[key] for key in ('generated_arrays_equal', 'fold_ids_equal',
                        'original_source_current_source_contributions_bit_identical',
                        'full_rerun_matches_diagnostic')) for row in proof['diagnostics'])
                and all(row['classification'] == 'explained_numerical_runtime_difference'
                        and row['key']['horizon'] == 50 and row['key']['estimator'] == 'product_cv'
                        and row['evidence'] == evidence['path'] for row in resolutions)
                and report['paper_facing_table_byte_identical'] is True)
        return (report['completeness']['each_group_has_1000']
                and report['completeness']['replicate_ids_complete']
                and all(report['run_manifest_outputs_match'].values())
                and numerical_check
                and all(table.get('row_count_ok', True)
                        and table.get('identity_set_equal', True)
                        and table.get('duplicate_keys', 0) == 0 for table in report['tables']))
    raise ValueError(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-complete', action='store_true')
    args = parser.parse_args()
    plan = read(BUNDLE / 'plan.json')
    source_checks = {}
    for variant, details in plan['source_snapshots'].items():
        index = read(BUNDLE / details['sources'])
        archive = BUNDLE / details['archive']
        assert digest(archive) == details['sha256'], archive
        with tarfile.open(archive, 'r:gz') as tar:
            archived = {member.name: hashlib.sha256(tar.extractfile(member).read()).hexdigest()
                        for member in tar.getmembers() if member.isfile()}
        assert archived == index, variant
        source_checks[variant] = {'files': len(index), 'archive_and_contents_match': True}
    latest = read(BUNDLE / 'sources_product_fold_fix.json')
    changed = [path for path, expected in latest.items() if digest(ROOT / path) != expected]
    # Inventory promotion happens after computation and does not alter estimators.
    metadata = {'simulation_study/manifest.json', 'simulation_study/manifest.py',
                'tests/test_simulation_manifest.py'}
    assert set(changed) <= metadata, changed
    originals = read(BUNDLE / 'original_outputs.json')
    altered_originals = [path for path, expected in originals.items()
                         if digest(ROOT / path) != expected]
    assert not altered_originals, altered_originals
    families = []
    for family in plan['families']:
        name = family['id']
        candidates = [BUNDLE / 'receipts' / f'{name}.json',
                      BUNDLE / 'comparisons' / f'{name}.execution.json',
                      BUNDLE / 'logs' / f'{name}.execution.json']
        paths = [path for path in candidates if path.exists()]
        path = max(paths, key=lambda item: item.stat().st_mtime) if paths else None
        receipt = read(path) if path else {}
        finished = receipt.get('status') in {'complete', 'completed'} and receipt.get('exit_code') == 0
        comparison_path = BUNDLE / 'comparisons' / f'{name}.json'
        output_checks = {}
        if finished:
            directory = BUNDLE / name
            native = directory / ('design_record.json' if name == 'efficiency_ladder_exact'
                                  else 'run_manifest.json')
            recorded = read(native)
            hashes = recorded.get('outputs', recorded.get('output_hashes', {}))
            if isinstance(hashes, list):
                hashes = {item['path']: item['sha256'] for item in hashes}
            assert hashes, name
            output_checks = {relative: digest(directory / relative) == expected
                             for relative, expected in hashes.items()}
        verified = (finished and comparison_path.exists()
                    and all(output_checks.values())
                    and comparison_passed(name, read(comparison_path)))
        families.append({'id': name, 'execution_complete': finished,
                         'comparison_passed': bool(verified),
                         'native_output_hashes': output_checks,
                         'receipt': str(path.relative_to(BUNDLE)) if path else None,
                         'comparison': str(comparison_path.relative_to(BUNDLE))})
    paper = read(BUNDLE / 'comparisons/paper_display.json')
    all_displays = paper.get('all_fresh_displays_match')
    complete = all(row['comparison_passed'] for row in families) and all_displays is True
    report = {'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'status': 'verified' if complete else 'pending', 'source_snapshots': source_checks,
              'current_source_differences_after_inventory_promotion': changed,
              'original_output_files': len(originals), 'original_outputs_unchanged': True,
              'families': families, 'paper_displays_match': all_displays}
    (BUNDLE / 'integrity.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'validated_families': sum(row['comparison_passed'] for row in families),
                      'families': len(families), 'original_outputs_unchanged': True,
                      'paper_displays_match': all_displays}))
    if args.require_complete and not complete:
        raise SystemExit('Bundle is not yet fully verified.')


if __name__ == '__main__':
    main()
