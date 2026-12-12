"""Prepare a chronological Alibaba holdout and score frozen feedback-study policies."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from datacenter import engine, public_data
from tools.benchmark_expiry_feedback import compare
from tools.fetch_alibaba_trace import sha256
from tools.prepare_alibaba_trace import independent_jobs
from tools.refine_alibaba import read_json

DATASET = 'alibaba2018'
DATA = ROOT / 'datasets/processed/alibaba2018/feedback_holdout.json'
MANIFEST = ROOT / 'datasets/manifests/alibaba2018_feedback_holdout.json'


def prepare(archive):
    source, splits = public_data.source_records(DATASET)
    download = read_json(ROOT / 'datasets/manifests/alibaba2018_download.json')
    expected = next(row['sha256'] for row in download['files'] if row['object'] == 'batch_task.tar.gz')
    if sha256(archive) != expected:
        raise ValueError('Alibaba batch task archive checksum mismatch')
    cutoff = max(row['last_submit_us'] for row in source['files'].values()) + 3600 * 1000000
    seen = {row['job_id'] for rows in splits.values() for row in rows}
    groups, audit = independent_jobs(archive, source['hardware']['reference_cpu_cores'],
                                     progress=lambda message: print(message, flush=True), min_submit_us=cutoff)
    groups = [group for group in groups if group[0]['job_id'] not in seen]
    groups.sort(key=lambda group: (min(row['submit_us'] for row in group), group[0]['job_id']))
    records = []
    for group in groups:
        records.extend(group)
        if len(records) >= 18000:
            break
    if len(records) < 18000:
        raise ValueError('Not enough independent jobs after the holdout cutoff')
    records.sort(key=lambda row: (row['submit_us'], row['job_id'], row['task_index']))
    DATA.parent.mkdir(parents=True, exist_ok=True)
    # Compact trace format follows the existing processed datasets.
    temporary = DATA.with_suffix('.json.tmp')
    temporary.write_text(json.dumps({'source': DATASET, 'synthetic': False, 'split': 'test', 'records': records},
                                    separators=(',', ':')), encoding='utf-8')
    temporary.replace(DATA)
    engine.write_json(MANIFEST, {
        'source': DATASET, 'raw_sha256': expected, 'processed_sha256': sha256(DATA),
        'records': len(records), 'jobs': len({row['job_id'] for row in records}),
        'min_submit_us': cutoff, 'first_submit_us': records[0]['submit_us'],
        'last_submit_us': records[-1]['submit_us'], 'raw_audit': audit,
        'reference_split_hashes': {name: row['sha256'] for name, row in source['files'].items()},
        'rule': ('Take chronological whole independent jobs after a one-hour gap from the original dataset. '
                 'Exclude all original job IDs. Retain at least 18000 tasks and evaluate the first eight windows.'),
    })
    print(f'Prepared {len(records)} holdout tasks', flush=True)


def evaluate(study):
    manifest = read_json(MANIFEST)
    if sha256(DATA) != manifest['processed_sha256']:
        raise ValueError('Holdout dataset checksum mismatch')
    source, old_splits = public_data.source_records(DATASET)
    records = read_json(DATA)['records']
    old_jobs = {row['job_id'] for rows in old_splits.values() for row in rows}
    if any(row['job_id'] in old_jobs or row['submit_us'] < manifest['min_submit_us'] for row in records):
        raise ValueError('Holdout contains jobs or timestamps from the original dataset')
    plan = read_json(study / 'plan.json')
    cfg = plan['alibaba']
    if manifest['reference_split_hashes'] != {name: row['sha256'] for name, row in source['files'].items()}:
        raise ValueError('Original Alibaba splits changed since holdout preparation')
    holdout_source = {**source, 'files': {'test': {'sha256': manifest['processed_sha256']}}}
    windows = public_data.build_workloads(holdout_source, {'test': records}, cfg['count'], DATASET,
                                          cfg['arrival_speedup'])['test'][:8]
    if len(windows) != 8:
        raise ValueError('Holdout must have eight windows')
    selection = {arm: read_json(study / f'{arm}.json') for arm in ('standard', 'expiry')}
    paper = engine.evaluate_with_audit(engine.PAPER_EXPRESSION, windows, cfg)
    cache = {engine.PAPER_EXPRESSION: paper}
    arms = {}
    for arm, selected in selection.items():
        expression = selected['expression']
        if expression not in cache:
            cache[expression] = engine.evaluate_with_audit(expression, windows, cfg)
        arms[arm] = {'run_id': selected['run_id'], 'expression': expression,
                     'selected_id': selected['selected_id'], **compare(cache[expression], paper)}
    output = study / 'alibaba_holdout.json'
    engine.write_json(output, {'source_sha256': engine.code_hash(), 'manifest': manifest,
                               'window_hashes': [trace['sha256'] for trace in windows], 'arms': arms})
    print(f'Results: {output}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--archive', type=Path, help='Prepare from the original Alibaba batch task archive')
    inputs.add_argument('--study', type=Path, help='Evaluate both frozen policies from a completed study')
    args = parser.parse_args()
    if args.archive:
        prepare(args.archive)
    else:
        evaluate(args.study)
