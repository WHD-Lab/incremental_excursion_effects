"""Promote verified rerun pointers only after the complete bundle proof exists.

Default invocation checks eligibility without modifying repository files.
Use --apply only after the root reviewer authorizes final promotion.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

PREPARATION = Path(__file__).resolve().parent
REPO = Path('/workspace/incremental_excursion_effects')
BUNDLE_REL = Path('simulation_study/output/refactor_20261027')
FILES = ('simulation_study/manifest.json', 'simulation_study/manifest.py',
         'tests/test_simulation_manifest.py')


def read(path):
    return json.loads(path.read_text())


def digest(path):
    hasher = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def within(root, relative):
    require(isinstance(relative, str) and relative and not Path(relative).is_absolute()
            and '..' not in Path(relative).parts, f'Unsafe relative path: {relative!r}')
    result = (root / relative).resolve()
    require(result.is_relative_to(root.resolve()), f'Path escapes root: {relative!r}')
    return result


def check_proof(proof, expected_ids):
    require(proof.get('status') == 'verified', 'Consolidated integrity proof is not verified.')
    require(proof.get('original_outputs_unchanged') is True, 'Historical outputs are not verified unchanged.')
    require(proof.get('paper_displays_match') is True, 'Fresh paper displays have not all matched.')
    snapshots = proof.get('source_snapshots', {})
    require(set(snapshots) == {'initial', 'product_fold_fix'}, 'Both frozen source snapshots must be verified.')
    require(all(x.get('archive_and_contents_match') is True for x in snapshots.values()),
            'A source archive or its contents failed verification.')
    families = proof.get('families', [])
    require(len(families) == 13 and {x.get('id') for x in families} == expected_ids,
            'Proof must cover each of the exact 13 inventory family IDs once.')
    for family in families:
        name = family['id']
        require(family.get('execution_complete') is True, f'{name}: execution incomplete.')
        require(family.get('comparison_passed') is True, f'{name}: comparison not passed.')
        hashes = family.get('native_output_hashes', {})
        require(isinstance(hashes, dict) and hashes and all(x is True for x in hashes.values()),
                f'{name}: native output hashes are not all verified.')
    return {family['id']: family for family in families}


def prepare_promotion(root=REPO):
    root = Path(root).resolve()
    bundle = root / BUNDLE_REL
    proof_path = bundle / 'integrity.json'
    candidate = read(PREPARATION / 'staged/simulation_study/manifest.json')
    expected_ids = {family['id'] for family in candidate['families']}
    proof = read(proof_path)
    proof_families = check_proof(proof, expected_ids)
    expected_before = read(PREPARATION / 'expected_before.json')
    for name in FILES:
        require(digest(root / name) == expected_before[name],
                f'{name} changed after preparation; refresh/review the patch before applying.')
    # Select the exact execution receipt used by the final proof, rather than
    # assuming every family uses an identical runner/receipt schema.
    for family in candidate['families']:
        row = proof_families[family['id']]
        for field, proof_key in (('verification_report', 'comparison'), ('execution_receipt', 'receipt')):
            evidence = within(bundle, row[proof_key])
            require(evidence.is_file(), f'Missing proof reference: {evidence}')
            family[field] = str(evidence.relative_to(root))
    spec = importlib.util.spec_from_file_location('prepared_inventory', PREPARATION / 'staged/simulation_study/manifest.py')
    inventory = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inventory)
    errors = inventory.check_manifest(candidate, root)
    require(not errors, 'Prepared inventory has invalid references: ' + '; '.join(errors))
    checked_outputs = 0
    # Recheck actual current files independently of status flags in a saved proof.
    for family in candidate['families']:
        directory = within(root, family['output_directory'])
        native = read(within(root, family['settings_source']))
        hashes = native.get('outputs', native.get('output_hashes', {}))
        if isinstance(hashes, list):
            hashes = {item['path']: item['sha256'] for item in hashes}
        require(isinstance(hashes, dict) and hashes, f'{family["id"]}: no native output hashes.')
        for relative, expected in hashes.items():
            path = within(directory, relative)
            require(path.is_file() and digest(path) == expected,
                    f'{family["id"]}: missing or changed native output {relative}.')
            checked_outputs += 1
    for variant, snapshot in candidate['latest_run']['source_snapshots'].items():
        require(digest(within(root, snapshot['archive'])) == snapshot['sha256'],
                f'{variant}: source archive hash changed.')
    sources = read(bundle / 'sources_product_fold_fix.json')
    changed = [name for name, expected in sources.items() if digest(root / name) != expected]
    require(not changed, f'Sources changed before promotion: {changed}')
    new_bytes = {name: (PREPARATION / 'staged' / name).read_bytes() for name in FILES}
    new_bytes['simulation_study/manifest.json'] = (json.dumps(candidate, indent=2) + '\n').encode()
    return new_bytes, {
        'checked_at_utc': datetime.now(timezone.utc).isoformat(),
        'integrity_proof': str(proof_path.relative_to(root)),
        'integrity_proof_sha256': digest(proof_path), 'families': len(expected_ids),
        'native_outputs_rehashed': checked_outputs, 'source_snapshot_files_unchanged': len(sources),
        'files': {name: {'before': expected_before[name],
                         'after': hashlib.sha256(data).hexdigest()} for name, data in new_bytes.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    try:
        new_bytes, report = prepare_promotion()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'Promotion blocked: {error}', file=sys.stderr)
        return 1
    if not args.apply:
        print(json.dumps({'status': 'eligible; no repository files changed', **report}, indent=2))
        return 0
    backup = REPO / BUNDLE_REL / 'inventory_promotion'
    require(not backup.exists(), 'Promotion backup already exists; inspect it before retrying.')
    backup.mkdir()
    originals = {name: (REPO / name).read_bytes() for name in FILES}
    for name, data in originals.items():
        path = backup / 'before' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    written = []
    try:
        for name, data in new_bytes.items():
            temporary = (REPO / name).with_name(Path(name).name + '.promotion-pending')
            temporary.write_bytes(data)
            temporary.replace(REPO / name)
            written.append(name)
        report['status'] = 'promoted'
        report['promoted_at_utc'] = datetime.now(timezone.utc).isoformat()
        (backup / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    except BaseException:
        for name in written:
            (REPO / name).write_bytes(originals[name])
        raise
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
