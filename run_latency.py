#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Table 10: 模块级延迟基准（真实测量）
BIM parsing / path conversion / RRT* planning / QC check / safety assessment
"""
import json, os, time
import numpy as np
from workspace import SCENARIOS, make_task
from rrt_star import rrt_star
from pipeline import run_qc, path_clearance, safety_level

def bench(fn, n=50):
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000.0)
    ts = np.array(ts)
    return round(float(ts.mean()), 3), round(float(ts.std()), 3)

def main():
    rng = np.random.default_rng(42)
    out = {}
    for scen, obs in SCENARIOS.items():
        # 任务
        tasks = [make_task(obs, rng) for _ in range(20)]
        start, goal = tasks[0]

        # BIM parsing（用 IFC 结果的平均值，另测 element-to-operation 映射）
        # 这里测 path conversion：任务点→RRT 输入
        def path_conv():
            return (float(start[0]), float(start[1])), (float(goal[0]), float(goal[1]))
        pc_mean, pc_std = bench(path_conv, 50)

        # RRT* planning
        def plan():
            rrt_star(start, goal, obs, seed=7)
        rp_mean, rp_std = bench(plan, 20)

        # QC check
        def qc():
            run_qc(3.0, rng)
        qc_mean, qc_std = bench(qc, 100)

        # Safety assessment
        path, _ = rrt_star(start, goal, obs, seed=7)
        def safety():
            mc = path_clearance(path, obs)
            safety_level(mc)
        sa_mean, sa_std = bench(safety, 100)

        out[scen] = {
            'path_conversion_ms': [pc_mean, pc_std],
            'rrt_star_planning_ms': [rp_mean, rp_std],
            'qc_check_ms': [qc_mean, qc_std],
            'safety_assessment_ms': [sa_mean, sa_std],
        }
        print(f"{scen:10s} conv={pc_mean}ms  rrt*={rp_mean}±{rp_std}ms  "
              f"qc={qc_mean}ms  safety={sa_mean}ms")

    # 汇总（跨场景均值）
    agg = {}
    for k in ['path_conversion_ms', 'rrt_star_planning_ms', 'qc_check_ms', 'safety_assessment_ms']:
        vals = [out[s][k][0] for s in out]
        agg[k] = round(float(np.mean(vals)), 3)
    out['aggregate_mean'] = agg
    with open('data/latency_benchmark.json', 'w') as f:
        json.dump(out, f, indent=2)
    print("\n-> data/latency_benchmark.json")

if __name__ == '__main__':
    main()
