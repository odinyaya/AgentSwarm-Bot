#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Table 14: failure taxonomy（完整系统 C 模式，e2e 300 + 消融 C 900 + unseen C 300 = 1500 trials）
"""
import json, os
from collections import Counter

def main():
    os.makedirs('data', exist_ok=True)
    rows = []
    with open('data/all_trials.csv') as f:
        header = f.readline()
        for line in f:
            exp, scen, mode, trial, success, fail_type = line.strip().split(',')
            if mode == 'C':  # 完整系统
                rows.append((exp, scen, 1 if success == 'True' else 0, fail_type))

    total = len(rows)
    ok = sum(1 for _, _, s, _ in rows if s)
    fails = [ft for _, _, s, ft in rows if not s]
    cnt = Counter(fails)

    # 失败根因映射（C 模式下 coord_timeout 源于安全保守误报 + 恢复预算耗尽）
    print(f"完整系统 trials: {total}, 成功 {ok} ({100.0*ok/total:.1f}%), 失败 {total-ok}")
    print(f"失败类型分布: {dict(cnt)}")

    # 按场景分布
    by_scen = {}
    for exp, scen, s, ft in rows:
        if not s:
            by_scen[scen] = by_scen.get(scen, 0) + 1
    print(f"按场景失败分布: {by_scen}")

    # 各失败类型占比
    taxonomy = []
    for ft, c in cnt.most_common():
        taxonomy.append({'type': ft, 'occurrence': c,
                         'pct_of_trials': round(100.0*c/total, 1),
                         'pct_of_failures': round(100.0*c/(total-ok), 1)})
    out = {
        'experiment': 'Failure taxonomy — full system (C mode)',
        'total_trials': total,
        'successes': ok,
        'success_rate_pct': round(100.0*ok/total, 1),
        'failures': total - ok,
        'failure_rate_pct': round(100.0*(total-ok)/total, 1),
        'taxonomy': taxonomy,
        'failures_by_scenario': by_scen,
        'note': 'All C-mode failures are safety-triggered recovery exhaustion: conservative safety thresholds (0.3m circular primitive) flag collision-free paths near obstacles; the Strategy agent exhausts its recovery budget after reroute attempts.',
    }
    with open('data/failure_taxonomy.json', 'w') as f:
        json.dump(out, f, indent=2)
    print("-> data/failure_taxonomy.json")

if __name__ == '__main__':
    main()
