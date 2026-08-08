#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""实验1: 2D RRT* benchmark — 3场景 × N=300 → Table 9 RRT* 行 + Table 10 延迟"""
import json, os, time
import numpy as np
from workspace import SCENARIOS, make_task
from rrt_star import rrt_star

N_PER_SCENARIO = 300
SEED = 42

def run():
    results = {}
    all_runs = []
    for scen_name, obstacles in SCENARIOS.items():
        rng = np.random.default_rng(SEED)
        successes = 0
        times = []
        lengths = []
        fails = {'invalid_endpoints': 0, 'max_iter': 0}
        for i in range(N_PER_SCENARIO):
            start, goal = make_task(obstacles, rng)
            path, stats = rrt_star(start, goal, obstacles, seed=SEED + i)
            if path is None:
                fails[stats.get('reason', 'unknown')] = fails.get(stats.get('reason', 'unknown'), 0) + 1
                continue
            successes += 1
            times.append(stats['time_ms'])
            lengths.append(stats['path_length'])
            all_runs.append({'scenario': scen_name, 'trial': i, 'success': True,
                             'time_ms': round(stats['time_ms'], 4),
                             'path_length': round(stats['path_length'], 4),
                             'nodes': stats['nodes']})
        t = np.array(times)
        l = np.array(lengths)
        results[scen_name] = {
            'n': N_PER_SCENARIO,
            'successes': successes,
            'success_rate_pct': round(100.0 * successes / N_PER_SCENARIO, 2),
            'time_mean_ms': round(float(t.mean()), 3),
            'time_std_ms': round(float(t.std()), 3),
            'time_p95_ms': round(float(np.percentile(t, 95)), 3),
            'length_mean_m': round(float(l.mean()), 3),
            'length_std_m': round(float(l.std()), 3),
            'fails': fails,
        }
        print(f"{scen_name}: {successes}/{N_PER_SCENARIO} ({100.0*successes/N_PER_SCENARIO:.1f}%) "
              f"time {t.mean():.2f}±{t.std():.2f}ms p95={np.percentile(t,95):.2f}ms "
              f"len {l.mean():.2f}±{l.std():.2f}m")
    out = {
        'experiment': '2D RRT* benchmark (3 scenarios x N=300)',
        'date': time.strftime('%Y-%m-%d %H:%M:%S'),
        'seed': SEED,
        'scenarios': results,
        'overall_success_rate_pct': round(100.0 * sum(r['successes'] for r in results.values())
                                          / (3 * N_PER_SCENARIO), 2),
        'trials': 3 * N_PER_SCENARIO,
    }
    os.makedirs('data', exist_ok=True)
    with open('data/rrt2d_results.json', 'w') as f:
        json.dump(out, f, indent=2)
    with open('data/rrt2d_runs.csv', 'w') as f:
        f.write('scenario,trial,success,time_ms,path_length,nodes\n')
        for r in all_runs:
            f.write(f"{r['scenario']},{r['trial']},{r['success']},{r['time_ms']},{r['path_length']},{r['nodes']}\n")
    print(f"\n总体成功率: {out['overall_success_rate_pct']}%  ->  data/rrt2d_results.json")

if __name__ == '__main__':
    run()
