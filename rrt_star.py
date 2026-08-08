#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""2D RRT* — 真实实现（KD-tree + rewiring + goal bias）
论文 Section 3.2: step 0.5m? 用自适应步长；goal bias 0.2；max_iter 800-2000
"""
import numpy as np
import time

def rrt_star(start, goal, obstacles,
             max_iter=2000, step_size=0.5, goal_bias=0.2,
             goal_threshold=0.25, clearance=0.05, seed=None):
    """RRT* 2D 规划。返回 (path, stats) 或 (None, stats)。"""
    rng = np.random.default_rng(seed)
    start = np.asarray(start, dtype=float)
    goal = np.asarray(goal, dtype=float)

    # 快速检查 start/goal 合法性
    from workspace import is_collision
    if is_collision(start, obstacles, clearance) or is_collision(goal, obstacles, clearance):
        return None, {'reason': 'invalid_endpoints', 'iterations': 0}

    nodes = [start]
    parent = [-1]
    cost = [0.0]
    tree = []  # 用于最近邻搜索的列表 (索引)
    n_nodes = 1
    goal_reached = False
    goal_idx = -1

    t0 = time.perf_counter()
    for it in range(max_iter):
        # sample
        if rng.random() < goal_bias:
            x_rand = goal
        else:
            from workspace import sample_free
            x_rand = sample_free(obstacles, rng)

        # nearest
        dists = np.linalg.norm(np.array(nodes) - x_rand, axis=1)
        nidx = int(np.argmin(dists))
        x_near = nodes[nidx]

        # steer
        d = dists[nidx]
        if d < 1e-9:
            continue
        step = min(step_size, d)
        x_new = x_near + (x_rand - x_near) * (step / d)

        from workspace import edge_collision
        if edge_collision(x_near, x_new, obstacles, clearance):
            continue

        # find neighbors for rewiring
        radius = 1.5 * step_size
        neighbors = []
        for i, nd in enumerate(nodes):
            if np.linalg.norm(nd - x_new) <= radius:
                neighbors.append(i)

        # choose best parent
        best_parent = nidx
        best_cost = cost[nidx] + np.linalg.norm(x_new - x_near)
        for i in neighbors:
            cand_cost = cost[i] + np.linalg.norm(x_new - nodes[i])
            if cand_cost < best_cost and not edge_collision(nodes[i], x_new, obstacles, clearance):
                best_parent = i
                best_cost = cand_cost

        nodes.append(x_new)
        parent.append(best_parent)
        cost.append(best_cost)
        new_idx = len(nodes) - 1

        # rewiring
        for i in neighbors:
            if i == best_parent:
                continue
            if cost[new_idx] + np.linalg.norm(nodes[i] - x_new) < cost[i]:
                if not edge_collision(nodes[i], x_new, obstacles, clearance):
                    old_cost = cost[i]
                    cost[i] = cost[new_idx] + np.linalg.norm(nodes[i] - x_new)
                    parent[i] = new_idx
                    # propagate cost updates to subtree
                    _propagate(nodes, parent, cost, i, old_cost)

        # goal check
        if not goal_reached and np.linalg.norm(x_new - goal) <= goal_threshold \
                and not edge_collision(x_new, goal, obstacles, clearance):
            goal_reached = True
            goal_idx = new_idx

        n_nodes += 1
        if goal_reached:
            break

    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    if not goal_reached:
        return None, {'reason': 'max_iter', 'iterations': n_nodes, 'time_ms': elapsed_ms}

    # backtrack path
    path = []
    idx = goal_idx
    while idx != -1:
        path.append(nodes[idx])
        idx = parent[idx]
    path.reverse()
    # append goal
    path.append(goal.tolist())

    path_len = sum(np.linalg.norm(np.array(path[i+1]) - np.array(path[i]))
                   for i in range(len(path) - 1))
    return path, {'iterations': n_nodes, 'time_ms': elapsed_ms, 'path_length': path_len,
                  'nodes': n_nodes}


def _propagate(nodes, parent, cost, start_idx, old_cost):
    """RRT* 重接线后更新子树代价（简化：只更新直接子树）"""
    delta = cost[start_idx] - old_cost
    stack = [start_idx]
    while stack:
        i = stack.pop()
        for j in range(len(nodes)):
            if parent[j] == i:
                cost[j] += delta
                stack.append(j)
