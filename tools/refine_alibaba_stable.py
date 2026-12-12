"""Re-select saved DeepSeek expressions by consistency across validation windows."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import mean

from refine_alibaba import CFG, RESULTS as PREVIOUS, STUDY, engine, public_data, read_json


OUTPUT = PREVIOUS.with_name('alibaba_stable_selection')
LIMIT_PP = 1.0
EPSILON = 1e-9


def measure(candidate, reference):
    deltas = [100 * (a['accepted'] - b['accepted']) / b['jobs']
              for a, b in zip(candidate['per_trace'], reference['per_trace'], strict=True)]
    wins = sum(d > EPSILON for d in deltas)
    losses = sum(d < -EPSILON for d in deltas)
    return {'delta_pp': mean(deltas), 'capped_delta_pp': mean(min(d, LIMIT_PP) for d in deltas),
            'worst_delta_pp': min(deltas), 'wins': wins, 'ties': len(deltas) - wins - losses,
            'losses': losses, 'delta_tasks': sum(a['accepted'] - b['accepted']
                                                for a, b in zip(candidate['per_trace'], reference['per_trace'], strict=True)),
            'wait_delta_seconds': candidate['mean_wait'] - reference['mean_wait'],
            'per_window_delta_pp': deltas}


def validate_candidate(task):
    row, windows, paper = task
    evaluation = engine.evaluate(row['expression'], windows, CFG)
    metrics = measure(evaluation, paper)
    eligible = (metrics['delta_pp'] > EPSILON and metrics['wins'] >= metrics['losses']
                and metrics['worst_delta_pp'] >= -LIMIT_PP - EPSILON)
    return {'expression': row['expression'], 'origin': row['origin'], 'train_score': row['score'],
            'eligible': eligible, **metrics}


def run():
    windows = public_data.workloads(CFG['count'], CFG['dataset'], CFG['arrival_speedup'])
    validation = windows['validation']
    prior_plan = read_json(PREVIOUS / 'plan.json')
    prior_tests = {row['sha256'] for row in prior_plan['workloads']['test']}
    benchmark = read_json(engine.RESULTS / 'studies' / STUDY / 'benchmark.json')
    benchmark_tests = set(benchmark['plan']['dataset_hashes']['test'])
    test_sets = {}
    for key, hashes in [('benchmark_replay', benchmark_tests), ('refinement_replay', prior_tests)]:
        traces = [trace for trace in windows['test'] if trace['sha256'] in hashes]
        if not hashes or {trace['sha256'] for trace in traces} != hashes:
            raise ValueError(f'Missing archived test workloads for {key}')
        test_sets[key] = traces
    train_file = PREVIOUS / 'train_scores.json'
    candidates = [row for row in read_json(train_file) if row['origin'].get('provider') == 'deepseek-flash']
    paper_expression = engine.BASELINES['paper']
    plan = {'configuration': CFG, 'study': STUDY, 'source_sha256': engine.code_hash(),
            'script_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
            'train_scores_sha256': sha256(train_file.read_bytes()).hexdigest(),
            'test_scope': 'retrospective',
            'candidate_count': len(candidates), 'window_loss_limit_pp': LIMIT_PP,
            'selection': 'Positive mean admission gain, wins >= losses, no window down >1 pp. Rank by mean gain capped at +1 pp per window, then raw gain and train score.',
            'validation_hashes': [row['sha256'] for row in validation],
            'test_hashes': {key: [row['sha256'] for row in traces] for key, traces in test_sets.items()}}
    engine.write_json(OUTPUT / 'plan.json', plan)
    print(f'Validating {len(candidates)} saved expressions on {len(validation)} windows', flush=True)
    paper_validation = engine.evaluate(paper_expression, validation, CFG)
    with ProcessPoolExecutor(max_workers=4) as workers:
        scored = list(workers.map(validate_candidate, ((row, validation, paper_validation) for row in candidates)))
    scored.sort(key=lambda r: (r['eligible'], r['capped_delta_pp'], r['delta_pp'], r['train_score']), reverse=True)
    chosen = scored[0] if scored and scored[0]['eligible'] else None
    engine.write_json(OUTPUT / 'selection.json', {'selected': chosen, 'validation_scores': scored})
    prior = read_json(PREVIOUS / 'selection.json')['selected']['expression']
    report = {}
    for key, traces in test_sets.items():
        baseline = engine.evaluate_with_audit(paper_expression, traces, CFG)
        selected = engine.evaluate_with_audit(chosen['expression'], traces, CFG) if chosen else baseline
        previous = engine.evaluate_with_audit(prior, traces, CFG) if prior != paper_expression else baseline
        report[key] = {'windows': [r['window'] for r in traces], 'tasks': sum(r['count'] for r in traces),
                       'selected_vs_paper': measure(selected, baseline),
                       'previous_vs_paper': measure(previous, baseline),
                       'audit_count': len(traces) * (2 + (chosen is not None))}
    engine.write_json(OUTPUT / 'result.json', {'test_scope': plan['test_scope'],
                                              'eligible_candidates': sum(r['eligible'] for r in scored),
                                              'selected': chosen, 'comparisons': report})
    print(f"Results saved to {OUTPUT}", flush=True)


if __name__ == '__main__':
    run()
