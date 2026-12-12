"""Pair two DeepSeek prompts on Alibaba and replay the frozen winners on Google."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from datacenter import engine, providers, public_data


def compare(policy, paper):
    paired = list(zip(policy['per_trace'], paper['per_trace'], strict=True))
    if policy['trace_hashes'] != paper['trace_hashes']:
        raise ValueError('Comparison must use the same workloads')
    return {
        'accepted_delta_pp': 100 * (policy['accepted_rate'] - paper['accepted_rate']),
        'wait_delta_seconds': policy['mean_wait'] - paper['mean_wait'],
        'accepted_tasks': sum(a['accepted'] for a, _ in paired),
        'paper_accepted_tasks': sum(b['accepted'] for _, b in paired),
        'per_window': [{'jobs': b['jobs'], 'accepted': a['accepted'], 'paper_accepted': b['accepted'],
                        'mean_wait': a['mean_wait'], 'paper_mean_wait': b['mean_wait']}
                       for a, b in paired],
        'audits': {'selected': policy['audits'], 'paper': paper['audits']},
    }


def run(rounds, seed):
    provider = providers.public_settings()
    if not provider['configured'] or urlparse(provider['base']).hostname != 'api.deepseek.com':
        raise ValueError('Configure a DeepSeek endpoint and API key before running')
    alibaba = engine.config_from({'dataset': 'alibaba2018', 'provider': 'api', 'initial_policy': 'paper',
                                  'count': 2000, 'machines': 4, 'max_wait': 30, 'arrival_speedup': 1000,
                                  'rounds': rounds, 'seed': seed})
    google = engine.config_from({'dataset': 'google2011_extended', 'count': 1200,
                                 'machines': 12, 'max_wait': 300})
    google_test = public_data.search_splits(google['count'], google['dataset'], google)['test']
    alibaba_splits = public_data.search_splits(alibaba['count'], alibaba['dataset'], alibaba)
    output = engine.RESULTS / 'expiry_feedback' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    engine.write_json(output / 'plan.json', {
        'provider': provider, 'source_sha256': engine.code_hash(),
        'runner_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'alibaba': alibaba, 'google': google, 'proposal_budget': 2 * rounds,
        'alibaba_hashes': {split: [t['sha256'] for t in traces] for split, traces in alibaba_splits.items()},
        'google_test_hashes': [trace['sha256'] for trace in google_test],
        'test_scope': 'Archived test windows on both datasets. Google excluded from search and selection.',
        'selection': 'Each arm freezes its winner by Alibaba validation utility using the same engine.',
    })
    print(f'Study: {output}', flush=True)
    rows = {}
    for feedback in ('standard', 'expiry'):
        def show(event):
            print(f"[{feedback}] {event['stage']} {event['round']}/{event['total']}", flush=True)

        result = engine.train({**alibaba, 'feedback': feedback}, progress=show, publish_latest=False)
        policies = {row['id']: row for row in result['comparisons']}
        rows[feedback] = {
            'run_id': result['run_id'], 'model': provider['model'], 'usage': result['usage'],
            'api_responses': result['api_responses'], 'http_attempts': result['http_attempts'],
            'valid_proposals': result['valid_candidates'] - 1,
            'unique_proposals': result['unique_candidates'] - 1,
            'selected_id': result['selected']['id'], 'expression': result['selected']['expression'],
            'validation': result['selected']['validation'],
            'alibaba_replay': compare(policies['selected'], policies['paper']),
        }
        engine.write_json(output / f'{feedback}.json', rows[feedback])

    paper = engine.evaluate_with_audit(engine.PAPER_EXPRESSION, google_test, google)
    google_cache = {engine.PAPER_EXPRESSION: paper}
    for row in rows.values():
        expression = row['expression']
        if expression not in google_cache:
            google_cache[expression] = engine.evaluate_with_audit(expression, google_test, google)
        row['google_transfer'] = compare(google_cache[expression], paper)
    engine.write_json(output / 'result.json', {'test_scope': 'retrospective', 'arms': rows})
    print(f'Results: {output / "result.json"}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rounds', type=int, default=6)
    parser.add_argument('--seed', type=int, default=7)
    args = parser.parse_args()
    run(args.rounds, args.seed)
