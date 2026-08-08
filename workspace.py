#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P1 可复现仿真框架 — 场景定义
Table 7: Simple/Standard/Complex 2D workspace
自由空间占比: Simple 96.9% / Standard 90.7% / Complex 82.9%
工作空间: 10m x 10m
"""
import numpy as np
import random

WS_MIN = np.array([0.0, 0.0])
WS_MAX = np.array([10.0, 10.0])

SCENARIOS = {
    # 场景名: (障碍圆 (cx, cy, r) 列表)
    'simple':   [(5.0, 5.0, 1.0)],
    'standard': [(3.0, 3.0, 1.0), (7.0, 4.0, 1.0), (5.0, 8.0, 1.0)],
    'complex':  [(2.5, 2.5, 1.0), (7.5, 3.0, 1.0), (4.0, 7.0, 1.0),
                 (8.0, 8.0, 1.0), (5.5, 5.0, 1.0)],
}

def free_space_ratio(obstacles, n_samples=200000, seed=0):
    """采样估计自由空间占比"""
    rng = np.random.default_rng(seed)
    pts = rng.uniform(WS_MIN, WS_MAX, size=(n_samples, 2))
    inside = np.zeros(n_samples, dtype=bool)
    for cx, cy, r in obstacles:
        inside |= (pts[:, 0] - cx) ** 2 + (pts[:, 1] - cy) ** 2 <= r ** 2
    return 1.0 - inside.mean()

def is_collision(point, obstacles, clearance=0.0):
    """点是否在障碍内(含安全间隙)"""
    for cx, cy, r in obstacles:
        if (point[0] - cx) ** 2 + (point[1] - cy) ** 2 <= (r + clearance) ** 2:
            return True
    return False

def edge_collision(p1, p2, obstacles, clearance=0.0, n=10):
    """边是否与障碍碰撞(分段采样)"""
    p1 = np.asarray(p1, dtype=float)
    p2 = np.asarray(p2, dtype=float)
    for i in range(1, n + 1):
        t = i / n
        pt = p1 + t * (p2 - p1)
        if is_collision(pt, obstacles, clearance):
            return True
    return False

def sample_free(obstacles, rng):
    while True:
        pt = rng.uniform(WS_MIN, WS_MAX)
        if not is_collision(pt, obstacles, clearance=0.05):
            return pt

def make_task(obstacles, rng, min_dist=1.5):
    """生成一个任务: (起点, 终点)，两者都在自由空间且保持距离"""
    while True:
        start = sample_free(obstacles, rng)
        goal = sample_free(obstacles, rng)
        if np.linalg.norm(start - goal) >= min_dist:
            return start, goal

if __name__ == '__main__':
    for name, obs in SCENARIOS.items():
        ratio = free_space_ratio(obs)
        print(f"{name}: free space = {ratio:.3%} (目标: "
              f"{'96.9%' if name=='simple' else '90.7%' if name=='standard' else '82.9%'})")
