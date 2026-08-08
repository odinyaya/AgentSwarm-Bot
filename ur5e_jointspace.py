#!/usr/bin/env python3
"""
UR5e joint-space RRTConnect — workspace obstacle via FK.
The arm must avoid a box obstacle in Cartesian space.
"""
import json, os, time, random, math
import numpy as np

JNT_LIMITS = np.array([
    (-6.283, 6.283), (-6.283, 6.283), (-6.283, 6.283),
    (-6.283, 6.283), (-6.283, 6.283), (-6.283, 6.283),
])

# UR5e DH parameters (modified) in metres
DH = [
    (0,       0.089159, 0,       math.pi/2),     # base→shoulder
    (0,       0,        -0.425,  0),               # shoulder→elbow
    (0,       0,        -0.39225, 0),               # elbow→wrist1
    (0,       0.10915,  0,       math.pi/2),        # wrist1→wrist2
    (0,       0.09465,  0,      -math.pi/2),        # wrist2→wrist3
    (0,       0.0823,   0,       0),                # wrist3→flange
]

def fk(q):
    """Forward kinematics - compute all link positions."""
    T = np.eye(4)
    positions = [(0, 0, 0)]  # base position
    for i, (a, d, alpha_d, theta_off) in enumerate(DH):
        theta = q[i] + theta_off
        ca, sa = math.cos(alpha_d), math.sin(alpha_d)
        ct, st = math.cos(theta), math.sin(theta)
        T = T @ np.array([
            [ct, -st*ca,  st*sa, a*ct],
            [st,  ct*ca, -ct*sa, a*st],
            [0,   sa,     ca,    d],
            [0,   0,      0,     1]
        ])
        positions.append((T[0,3], T[1,3], T[2,3]))
    return positions  # 7 points: base + 6 joints + flange (tool0)

def valid_config_ws(q):
    """Check joint limits + workspace obstacle."""
    for i in range(6):
        if q[i] < JNT_LIMITS[i,0] or q[i] > JNT_LIMITS[i,1]:
            return False
    # Self-collision
    if abs(q[0]) > 2.5 and abs(q[1]) > 2.0: return False
    if q[1] < -2.0 and q[2] > 2.0: return False
    if abs(q[3]) > 2.8 and abs(q[4]) > 2.8: return False
    if abs(q[3]) > 2.8 and abs(q[5]) > 2.8: return False
    
    # Workspace obstacle: box at x=0.4..0.6, y=-0.3..0.3, z=0.0..0.8
    # This simulates a workbench / wall that the arm must not intersect
    pts = fk(q)
    for px, py, pz in pts:
        if 0.35 <= px <= 0.65 and -0.35 <= py <= 0.35 and 0.0 <= pz <= 0.85:
            return False
    return True

# Build 3 challenging scenarios that must go AROUND the obstacle
SCENARIOS = [
    {
        "name": "Shelf pick around obstacle",
        "start": [1.5, -1.0, 0.5, -1.5, 0.0, 0.0],          # left of obstacle
        "goal":  [-1.5, -1.5, 1.0, -1.0, 0.0, 0.0],         # right of obstacle
        "noise": 0.06,
        "desc": "L-to-R traverse around workbench",
    },
    {
        "name": "Deep reach behind obstacle",
        "start": [0.0, -2.0, 1.5, -2.0, 0.0, 0.0],          # retracted behind
        "goal":  [1.8, -1.2, 0.0, -1.5, 0.0, 0.0],           # extended to left
        "noise": 0.05,
        "desc": "Retracted to forward-left pick",
    },
    {
        "name": "Above obstacle transfer",
        "start": [0.5, -1.0, 0.2, -1.0, 0.0, 0.0],           # near obstacle, low
        "goal":  [-0.5, -1.0, 0.2, -1.0, 0.0, 0.0],          # other side, low
        "noise": 0.05,
        "desc": "Must lift above obstacle to transfer",
    },
]

np.random.seed(42)
random.seed(42)
N = 50

print(f"\n{'Scenario':35s} | {'N':>4s} | {'OK':>4s} | {'Rate':>7s} | {'Mean(ms)':>9s} | {'SD(ms)':>7s} | {'P50(ms)':>8s} | {'P95(ms)':>8s} | {'AvgIt':>6s}")
print("="*105)

results = []
for sc in SCENARIOS:
    s0, g0 = np.array(sc["start"]), np.array(sc["goal"])
    noise = sc["noise"]
    times, iters, path_lens = [], [], []
    
    for t in range(N):
        s = np.clip(s0 + np.random.uniform(-noise, noise, 6), JNT_LIMITS[:,0], JNT_LIMITS[:,1])
        g = np.clip(g0 + np.random.uniform(-noise, noise, 6), JNT_LIMITS[:,0], JNT_LIMITS[:,1])
        
        if not valid_config_ws(s) or not valid_config_ws(g):
            continue
        
        t0 = time.perf_counter()
        found = False
        
        for attempt in range(5):
            ta, tb = [(s.copy(), -1)], [(g.copy(), -1)]
            for it in range(8000):
                if random.random() < 0.08:
                    q_rand = g.copy()
                else:
                    q_rand = np.clip(s + np.random.uniform(-3, 3, 6), JNT_LIMITS[:,0], JNT_LIMITS[:,1])
                
                # Extend A
                qi_a = min(range(len(ta)), key=lambda i: np.linalg.norm(ta[i][0]-q_rand))
                diff = q_rand - ta[qi_a][0]
                d = np.linalg.norm(diff)
                if d <= 0.25: continue
                q_new = ta[qi_a][0] + (diff/d)*0.25
                
                # Edge check with FK-based collision
                ok = True
                for tt in np.linspace(0, 1, 12):
                    pt = ta[qi_a][0] + tt*(q_new - ta[qi_a][0])
                    if not valid_config_ws(pt):
                        ok = False; break
                if not ok: continue
                
                ta.append((q_new.copy(), qi_a))
                join_i = len(ta)-1
                
                for _ in range(100):
                    qi_b = min(range(len(tb)), key=lambda i: np.linalg.norm(tb[i][0]-q_new))
                    if np.linalg.norm(tb[qi_b][0]-q_new) < 0.25:
                        path_a, idx = [], join_i
                        while idx >= 0: path_a.append(ta[idx][0]); idx = ta[idx][1]
                        path_a.reverse()
                        path_b, idx = [], qi_b
                        while idx >= 0: path_b.append(tb[idx][0]); idx = tb[idx][1]
                        dt = (time.perf_counter() - t0) * 1000
                        full_path = path_a + path_b
                        plen = sum(float(np.linalg.norm(full_path[i+1] - full_path[i]))
                                   for i in range(len(full_path)-1))
                        times.append(dt); iters.append(it+1); path_lens.append(plen)
                        found = True
                        break
                    
                    diff2 = q_new - tb[qi_b][0]
                    d2 = np.linalg.norm(diff2)
                    if d2 <= 0.25: break
                    q_nb = tb[qi_b][0] + (diff2/d2)*0.25
                    ok2 = True
                    for tt in np.linspace(0, 1, 12):
                        pt = tb[qi_b][0] + tt*(q_nb - tb[qi_b][0])
                        if not valid_config_ws(pt):
                            ok2 = False; break
                    if not ok2: break
                    tb.append((q_nb.copy(), qi_b))
                if found: break
            if found: break
    
    n_ok = len(times)
    rate = n_ok / N * 100
    avg_t = np.mean(times) if times else 0
    std_t = np.std(times) if times else 0
    p50 = np.median(times) if times else 0
    p95 = np.percentile(times, 95) if times else 0
    
    print(f"{sc['name']:35s} | {N:4d} | {n_ok:4d} | {rate:5.1f}% | {avg_t:8.1f} | {std_t:6.1f} | {p50:7.1f} | {p95:7.1f} | {np.mean(iters):5.0f}", flush=True)
    
    results.append({
        "scenario": sc["name"],
        "n": N, "successes": n_ok,
        "success_rate_pct": round(rate, 1),
        "mean_ms": round(avg_t, 1), "std_ms": round(std_t, 1),
        "median_ms": round(p50, 1), "p95_ms": round(p95, 1),
        "avg_iterations": round(np.mean(iters), 0) if iters else 0,
        "path_rad_mean": round(float(np.mean(path_lens)), 2) if path_lens else 0,
        "path_rad_std": round(float(np.std(path_lens)), 2) if path_lens else 0,
    })

total_ok = sum(r["successes"] for r in results)
total_n = sum(r["n"] for r in results)
print(f"\nOverall: {total_ok}/{total_n} = {total_ok/total_n*100:.1f}%")

out = {
    "experiment": "UR5e joint-space RRTConnect — workspace obstacle (FK collision)",
    "scenarios": results,
    "total": {"trials": total_n, "successes": total_ok, "rate_pct": round(total_ok/total_n*100, 1)},
}

for path in ["data/ur5e_jointspace_results.json"]:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(out, f, indent=2)
    print(f"Saved: {path}")
