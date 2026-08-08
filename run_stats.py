#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""T5: 统计检验 — 消融(Table 12) + unseen(Table 13)
- Fisher exact test / chi2（二项成功/失败）
- 多重比较 Bonferroni 校正（k=6 对比较：A-B, A-C, B-C × complex/standard/simple）
- 输出 p 值、校正、odds ratio
"""
import json, os
import numpy as np
from scipy import stats

def fisher_2x2(ok1, n1, ok2, n2):
    """ok1/n1 vs ok2/n2 成功率比较，返回 (p, odds_ratio)"""
    a = ok1; b = n1 - ok1
    c = ok2; d = n2 - ok2
    table = [[a, b], [c, d]]
    odds, p = stats.fisher_exact(table, alternative='two-sided')
    return p, odds

def chi2_2x2(ok1, n1, ok2, n2):
    table = np.array([[ok1, n1-ok1], [ok2, n2-ok2]])
    chi2, p, dof, _ = stats.chi2_contingency(table, correction=True)
    return p

def load(path):
    with open(path) as f:
        return json.load(f)

def report_comparisons(data, label, n_per_condition):
    """data[scenario][mode] = {'successes': int, 'n': int}"""
    scenarios = ['simple', 'standard', 'complex']
    pairs = [('A', 'B'), ('A', 'C'), ('B', 'C')]
    k = len(scenarios) * len(pairs)
    rows = []
    print(f"\n=== {label} (n={n_per_condition}/condition) ===")
    print(f"{'scenario':10s} {'pair':6s} {'rate1':>7s} {'rate2':>7s} {'p_raw':>10s} {'p_bonf':>10s} {'OR':>6s} {'sig':>5s}")
    for sc in scenarios:
        for p1, p2 in pairs:
            r1 = data[sc][p1]; r2 = data[sc][p2]
            ok1, ok2 = r1['successes'], r2['successes']
            n = r1['n']
            p, or_ = fisher_2x2(ok1, n, ok2, n)
            p_bonf = min(1.0, p * k)
            sig = '***' if p_bonf < 0.001 else ('**' if p_bonf < 0.01 else ('*' if p_bonf < 0.05 else 'ns'))
            rows.append({'scenario': sc, 'pair': f'{p1}-{p2}', 'p_raw': p,
                         'p_bonf': p_bonf, 'or': or_, 'sig': sig})
            print(f"{sc:10s} {f'{p1}-{p2}':6s} {100.0*ok1/n:6.1f}% {100.0*ok2/n:6.1f}% "
                  f"{p:10.4g} {p_bonf:10.4g} {or_:6.2f} {sig:>5s}")
    return rows

def main():
    os.makedirs('data', exist_ok=True)
    abl = load('data/ablation_results.json')
    unseen = load('data/unseen_results.json')
    n_abl = abl.get('n_per_condition', 300)
    n_unseen = unseen.get('n_per_condition', 100)

    rows_abl = report_comparisons(abl['scenarios'], 'Ablation (Table 12)', n_abl)
    rows_unseen = report_comparisons(unseen['scenarios'], 'Unseen failure (Table 13)', n_unseen)

    out = {
        'method': 'Fisher exact test (two-sided), Bonferroni correction k=9 comparisons',
        'ablation': rows_abl,
        'unseen': rows_unseen,
    }
    with open('data/statistical_tests.json', 'w') as f:
        json.dump(out, f, indent=2)
    print("\n-> data/statistical_tests.json")

if __name__ == '__main__':
    main()
