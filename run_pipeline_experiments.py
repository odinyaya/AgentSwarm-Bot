#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""实验3+4+5: 全链路 e2e (Table 9) + 消融 A/B/C (Table 12) + unseen (Table 13)
所有条件共享同一任务序列（T4 基线公平性）。
"""
import json, os, time
import numpy as np
from workspace import SCENARIOS, make_task
from pipeline import simulate_trial

def gen_tasks(scenario, n, seed=42):
    rng = np.random.default_rng(seed)
    obstacles = SCENARIOS[scenario]
    return [make_task(obstacles, rng) for _ in range(n)]

def run_e2e(n=100, seed=42):
    """Table 9: 全链路 N=100/场景，coord_mode='C'"""
    out = {}
    all_runs = []
    for scen in SCENARIOS:
        tasks = gen_tasks(scen, n, seed)
        ok = 0
        fails = {}
        for i, task in enumerate(tasks):
            s, ft, m = simulate_trial(scen, 'C', task)
            ok += s
            if not s:
                fails[ft] = fails.get(ft, 0) + 1
            all_runs.append({'scenario': scen, 'trial': i, 'success': s, 'fail_type': ft})
        out[scen] = {'n': n, 'successes': ok,
                     'success_rate_pct': round(100.0 * ok / n, 1), 'fails': fails}
        print(f"e2e {scen}: {ok}/{n} ({100.0*ok/n:.1f}%) fails={fails}")
    return out, all_runs

def run_ablation(n=300, seed=42):
    """Table 12: 消融 3场景 × 3条件 × N → 同任务序列"""
    out = {}
    all_runs = []
    for scen in SCENARIOS:
        tasks = gen_tasks(scen, n, seed)
        scen_res = {}
        for mode in ['A', 'B', 'C']:
            ok = 0; fails = {}
            for i, task in enumerate(tasks):
                s, ft, m = simulate_trial(scen, mode, task)
                ok += s
                if not s:
                    fails[ft] = fails.get(ft, 0) + 1
                all_runs.append({'scenario': scen, 'mode': mode, 'trial': i,
                                 'success': s, 'fail_type': ft})
            scen_res[mode] = {'n': n, 'successes': ok,
                              'success_rate_pct': round(100.0 * ok / n, 1),
                              'fails': fails}
            print(f"abl {scen} {mode}: {ok}/{n} ({100.0*ok/n:.1f}%) fails={fails}")
        out[scen] = scen_res
    return out, all_runs

def run_unseen(n=100, seed=42):
    """Table 13: unseen failure（跨模块数据冲突偏移）"""
    out = {}
    all_runs = []
    for scen in SCENARIOS:
        tasks = gen_tasks(scen, n, seed)
        scen_res = {}
        for mode in ['A', 'B', 'C']:
            ok = 0; fails = {}
            for i, task in enumerate(tasks):
                s, ft, m = simulate_trial(scen, mode, task, inject_offset=True)
                ok += s
                if not s:
                    fails[ft] = fails.get(ft, 0) + 1
                all_runs.append({'scenario': scen, 'mode': mode, 'trial': i,
                                 'success': s, 'fail_type': ft})
            scen_res[mode] = {'n': n, 'successes': ok,
                              'success_rate_pct': round(100.0 * ok / n, 1),
                              'fails': fails}
            print(f"unseen {scen} {mode}: {ok}/{n} ({100.0*ok/n:.1f}%) fails={fails}")
        out[scen] = scen_res
    return out, all_runs

if __name__ == '__main__':
    os.makedirs('data', exist_ok=True)
    print("=== 实验: end-to-end (Table 9) ===")
    e2e, e2e_runs = run_e2e(100)
    print("\n=== 实验: 消融 (Table 12) ===")
    abl, abl_runs = run_ablation(300)
    print("\n=== 实验: unseen failure (Table 13) ===")
    unseen, unseen_runs = run_unseen(100)

    with open('data/e2e_results.json', 'w') as f:
        json.dump({'date': time.strftime('%Y-%m-%d %H:%M:%S'), 'scenarios': e2e,
                   'overall': round(sum(v['successes'] for v in e2e.values())
                                    / sum(v['n'] for v in e2e.values()) * 100, 1)}, f, indent=2)
    with open('data/ablation_results.json', 'w') as f:
        json.dump({'date': time.strftime('%Y-%m-%d %H:%M:%S'), 'n_per_condition': 300,
                   'scenarios': abl}, f, indent=2)
    with open('data/unseen_results.json', 'w') as f:
        json.dump({'date': time.strftime('%Y-%m-%d %H:%M:%S'), 'n_per_condition': 100,
                   'scenarios': unseen}, f, indent=2)
    # CSV 汇总
    with open('data/all_trials.csv', 'w') as f:
        f.write('experiment,scenario,mode,trial,success,fail_type\n')
        for r in e2e_runs:
            f.write(f"e2e,{r['scenario']},C,{r['trial']},{r['success']},{r['fail_type']}\n")
        for r in abl_runs:
            f.write(f"ablation,{r['scenario']},{r['mode']},{r['trial']},{r['success']},{r['fail_type']}\n")
        for r in unseen_runs:
            f.write(f"unseen,{r['scenario']},{r['mode']},{r['trial']},{r['success']},{r['fail_type']}\n")
    print("\n数据已保存: data/{e2e,ablation,unseen}_results.json + data/all_trials.csv")
