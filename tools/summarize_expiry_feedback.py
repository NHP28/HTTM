"""Combine completed DeepSeek feedback pairs sharing the same evaluation windows."""
import argparse
import json
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from datacenter import engine

ARMS = ('standard', 'expiry')
COHORTS = ('alibaba_replay', 'alibaba_holdout', 'google_transfer')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def observations(study):
    plan = read(study / 'plan.json')
    result = read(study / 'result.json')
    holdout = read(study / 'alibaba_holdout.json')
    settings = {key: value for key, value in plan['alibaba'].items() if key != 'seed'}
    signature = {'alibaba': settings, 'provider': plan['provider'], 'google': plan['google'],
                 'alibaba_hashes': plan['alibaba_hashes'], 'google_hashes': plan['google_test_hashes'],
                 'holdout_hashes': holdout['window_hashes']}
    rows = {}
    for arm in ARMS:
        run = result['arms'][arm]
        fresh = holdout['arms'][arm]
        if (run['run_id'], run['expression']) != (fresh['run_id'], fresh['expression']):
            raise ValueError(f'Holdout expression does not match the frozen policy in {study}')
        if run['api_responses'] != settings['rounds']:
            raise ValueError(f'Incomplete proposal budget in {study}')
        metrics = {'alibaba_replay': run['alibaba_replay'], 'alibaba_holdout': fresh,
                   'google_transfer': run['google_transfer']}
        rows[arm] = {'run_id': run['run_id'], 'tokens': run['usage']['total_tokens'],
                     'selected_id': run['selected_id'], 'valid_proposals': run['valid_proposals']}
        for cohort, row in metrics.items():
            if not all(audit['valid'] for audits in row['audits'].values() for audit in audits):
                raise ValueError(f'Invalid schedule in {study}')
            rows[arm][cohort] = {'task_delta': row['accepted_tasks'] - row['paper_accepted_tasks'],
                                 'accepted_delta_pp': row['accepted_delta_pp'],
                                 'wait_delta_seconds': row['wait_delta_seconds']}
    return signature, {'seed': plan['alibaba']['seed'], 'study': study.name, 'arms': rows}


def run(studies, output):
    reports = [observations(study) for study in studies]
    signature = reports[0][0]
    if any(config != signature for config, _ in reports):
        raise ValueError('All pairs must use the same configurations and workload hashes')
    pairs = sorted((row for _, row in reports), key=lambda row: row['seed'])
    if len({row['seed'] for row in pairs}) != len(pairs):
        raise ValueError('Use one completed pair per seed')
    aggregates = {}
    for cohort in COHORTS:
        aggregate = {}
        for arm in ARMS:
            records = [row['arms'][arm][cohort] for row in pairs]
            aggregate[arm] = {key: mean(record[key] for record in records) for key in records[0]}
        differences = [row['arms']['expiry'][cohort]['task_delta'] - row['arms']['standard'][cohort]['task_delta']
                       for row in pairs]
        aggregate['expiry_minus_standard_task_delta_by_seed'] = differences
        aggregates[cohort] = aggregate
    engine.write_json(output, {
        'configuration': signature, 'pairs': pairs, 'mean_delta_vs_paper': aggregates,
        'tokens': {arm: sum(row['arms'][arm]['tokens'] for row in pairs) for arm in ARMS},
        'interpretation': 'The same windows are replayed for every seed. Means describe variation across searches.',
    })
    print(f'Summary: {output}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('studies', type=Path, nargs='+')
    parser.add_argument('--output', type=Path, default=engine.RESULTS / 'expiry_feedback' / 'summary.json')
    args = parser.parse_args()
    run(args.studies, args.output)
