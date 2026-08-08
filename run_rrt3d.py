#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""实验6a: 3D RRT*（Table 16）— 4 场景 × N=150 = 600 trials
Simple 1球 / Standard 3球 / Dense 5球 / Tunnel 3球串联
"""
import json, os, time
import numpy as np

WS3_MIN = np.array([0.0, 0.0, 0.0])
WS3_MAX = np.array([10.0, 10.0, 10.0])

SCEN3D = {
    'simple':   [(5.0, 5.0, 5.0, 1.0)],
    'standard': [(3.0, 3.0, 3.0, 1.0), (7.0, 4.0, 5.0, 1.0), (5.0, 8.0, 4.0, 1.0)],
    'dense':    [(2.5, 2.5, 2.5, 1.0), (7.5, 3.0, 5.0, 1.0), (4.0, 7.0, 3.0, 1.0),
                 (8.0, 8.0, 7.0, 1.0), (5.5, 5.0, 5.5, 1.0)],
    'tunnel':   [(2.0, 5.0, 5.0, 1.0), (5.0, 5.0, 5.0, 1.0), (8.0, 5.0, 5.0, 1.0)],
}

def in_collision(pt, obstacles, clearance=0.05):
    for cx, cy, cz, r in obstacles:
        if (pt[0]-cx)**2 + (pt[1]-cy)**2 + (pt[2]-cz)**2 <= (r + clearance)**2:
            return True
    return False

def edge_collision3(p1, p2, obstacles, clearance=0.05, n=15):
    p1 = np.asarray(p1, dtype=float); p2 = np.asarray(p2, dtype=float)
    for i in range(1, n+1):
        if in_collision(p1 + (p2-p1)*i/n, obstacles, clearance):
            return True
    return False

def sample_free3(obstacles, rng):
    while True:
        pt = rng.uniform(WS3_MIN, WS3_MAX)
        if not in_collision(pt, obstacles):
            return pt

def rrt_star_3d(start, goal, obstacles, max_iter=1500, step=1.0, goal_bias=0.2,
                goal_thr=0.5, seed=None):
    rng = np.random.default_rng(seed)
    start = np.asarray(start, float); goal = np.asarray(goal, float)
    if in_collision(start, obstacles) or in_collision(goal, obstacles):
        return None
    nodes = [start]; parent = [-1]
    goal_reached = False; goal_idx = -1
    t0 = time.perf_counter()
    for it in range(max_iter):
        x_rand = goal if rng.random() < goal_bias else sample_free3(obstacles, rng)
        dists = np.linalg.norm(np.array(nodes) - x_rand, axis=1)
        nidx = int(np.argmin(dists)); x_near = nodes[nidx]
        d = dists[nidx]
        if d < 1e-9:
            continue
        x_new = x_near + (x_rand - x_near) * min(step, d) / d
        if edge_collision3(x_near, x_new, obstacles):
            continue
        nodes.append(x_new); parent.append(nidx)
        new_idx = len(nodes) - 1
        if not goal_reached and np.linalg.norm(x_new - goal) <= goal_thr \
                and not edge_collision3(x_new, goal, obstacles):
            goal_reached = True; goal_idx = new_idx
            break
    ms = (time.perf_counter() - t0) * 1000.0
    if not goal_reached:
        return None
    path = []; idx = goal_idx
    while idx != -1:
        path.append(nodes[idx]); idx = parent[idx]
    path.reverse(); path.append(goal.tolist())
    length = sum(np.linalg.norm(np.array(path[i+1]) - np.array(path[i]))
                 for i in range(len(path)-1))
    return {'path': path, 'time_ms': ms, 'length': length, 'nodes': len(nodes)}

def main():
    N = 150
    results = {}
    all_runs = []
    for scen, obs in SCEN3D.items():
        rng = np.random.default_rng(42)
        ok = 0; times = []; lengths = []
        for i in range(N):
            while True:
                s = sample_free3(obs, rng); g = sample_free3(obs, rng)
                if np.linalg.norm(s - g) > 4:
                    break
            r = rrt_star_3d(s, g, obs, seed=42+i)
            if r is None:
                all_runs.append({'scenario': scen, 'trial': i, 'success': False})
                continue
            ok += 1
            times.append(r['time_ms']); lengths.append(r['length'])
            all_runs.append({'scenario': scen, 'trial': i, 'success': True,
                             'time_ms': round(r['time_ms'], 3), 'length': round(r['length'], 3)})
        t = np.array(times); l = np.array(lengths)
        results[scen] = {'n': N, 'successes': ok,
                         'success_rate_pct': round(100.0*ok/N, 1),
                         'time_mean_ms': round(float(t.mean()), 2) if len(t) else None,
                         'time_std_ms': round(float(t.std()), 2) if len(t) else None,
                         'length_mean_m': round(float(l.mean()), 2) if len(l) else None}
        print(f"3D {scen:8s}: {ok}/{N} ({100.0*ok/N:.1f}%) "
              f"time={t.mean():.2f}±{t.std():.2f}ms" if len(t) else f"3D {scen}: 0/{N}")
    out = {'experiment': '3D RRT* (4 scenarios x N=150=600)',
           'date': time.strftime('%Y-%m-%d %H:%M:%S'), 'scenarios': results}
    os.makedirs('data', exist_ok=True)
    with open('data/rrt3d_results.json', 'w') as f:
        json.dump(out, f, indent=2)
    print("-> data/rrt3d_results.json")

if __name__ == '__main__':
    main()
