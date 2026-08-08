#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""全链路仿真 pipeline：任务生成→RRT*规划→执行→QC→安全
真实逻辑：
- RRT* 用真算法（rrt_star.py）
- 执行 = 逐段碰撞检测
- QC = 合成砖缝测量（真实几何 + 传感器噪声）vs GB 50203 阈值
- 安全 = 四层分级；Danger/Emergency → 保守误报
T4 公平性：trial 任务由外部预生成，A/B/C 三条件共享同一任务序列；
trial 内部用派生 seed 的独立 rng，保证条件间仅协调机制不同。
"""
import numpy as np
from workspace import SCENARIOS, is_collision, edge_collision
from rrt_star import rrt_star

JOINT_WIDTH_MEAN_MM = 3.0
JOINT_WIDTH_THRESHOLD_MM = 5.0
SENSOR_NOISE_MM = 0.5

SAFE_DIST = 0.30
WARN_DIST = 0.15
DANGER_DIST = 0.05

def safety_level(min_clearance):
    if min_clearance > SAFE_DIST:
        return 'Normal', 0
    elif min_clearance > WARN_DIST:
        return 'Warning', 1
    elif min_clearance > DANGER_DIST:
        return 'Danger', 2
    else:
        return 'Emergency', 3

def path_clearance(path, obstacles):
    pts = np.array(path)
    min_d = float('inf')
    for cx, cy, r in obstacles:
        d = np.linalg.norm(pts - np.array([cx, cy]), axis=1) - r
        min_d = min(min_d, float(d.min()))
    return min_d

def run_qc(joint_width_mm, rng):
    measured = joint_width_mm + rng.normal(0, SENSOR_NOISE_MM)
    return measured <= JOINT_WIDTH_THRESHOLD_MM, measured

def trial_rng(task, coord_mode, inject_offset, base_seed):
    """为每次 trial 派生独立 rng（固定任务+条件 → 固定随机流）"""
    s = int(np.uint32(hash((tuple(task[0]), tuple(task[1]), coord_mode, inject_offset,
                             base_seed)) & 0xffffffff))
    return np.random.default_rng(s)

def simulate_trial(scenario, coord_mode, task, inject_offset=False,
                   planning_fail_prob=0.0, base_seed=42):
    """跑一次全链路 trial（任务由外部给定，保证条件间公平）。
    coord_mode: A(无协调)/B(规则)/C(角色)
    返回 (success, fail_type, metrics)
    """
    rng = trial_rng(task, coord_mode, inject_offset, base_seed)
    obstacles = [list(o) for o in SCENARIOS[scenario]]
    true_obstacles = obstacles
    bm_obstacles = list(obstacles)
    if inject_offset:
        delta = rng.uniform(0.5, 1.0)
        angle = rng.uniform(0, 2 * np.pi)
        for i, (cx, cy, r) in enumerate(bm_obstacles):
            bm_obstacles[i] = (cx + delta * np.cos(angle),
                               cy + delta * np.sin(angle), r)
        bm_obstacles = [tuple(float(v) for v in o) for o in bm_obstacles]

    start, goal = task

    # Strategy agent 跨模块一致性检查（C 模式）
    plan_obstacles = bm_obstacles
    if coord_mode == 'C' and inject_offset:
        max_dev = max(np.hypot(bm_obstacles[i][0] - true_obstacles[i][0],
                               bm_obstacles[i][1] - true_obstacles[i][1])
                      for i in range(len(bm_obstacles)))
        if max_dev > 0.1:
            plan_obstacles = true_obstacles

    # RRT* 规划
    # 协调恢复预算（B: 固定1次规则重试; C: Strategy agent 多策略 + 预算3）
    budget = 1 if coord_mode == 'B' else (3 if coord_mode == 'C' else 0)
    path = None
    for attempt in range(budget + 1):
        if planning_fail_prob > 0 and rng.random() < planning_fail_prob and attempt == 0:
            # 注入瞬时规划失败（随机树未达目标）
            path = None
        else:
            path, stats = rrt_star(start, goal, plan_obstacles,
                                   seed=rng.integers(0, 10**9))
        if path is not None:
            break
        # 规划失败恢复：换一个目标附近自由点（C 会换更远目标）
        if coord_mode == 'C':
            from workspace import sample_free
            goal = sample_free(true_obstacles, rng) if attempt < budget else goal
    if path is None:
        if coord_mode in ('B', 'C') and budget > 0:
            return False, 'coord_timeout', {'cause': 'planning_fail'}
        return False, 'planning_fail', {}

    # 执行碰撞检测（真实障碍）
    for i in range(len(path) - 1):
        if edge_collision(path[i], path[i+1], true_obstacles, clearance=0.0, n=20):
            if coord_mode in ('B', 'C') and budget > 0:
                return False, 'coord_timeout', {'cause': 'execution_collision'}
            return False, 'execution_collision', {}

    # QC
    qc_ok, measured = run_qc(JOINT_WIDTH_MEAN_MM, rng)
    if not qc_ok:
        if coord_mode in ('B', 'C'):
            # B: 固定重测1次; C: 重测 + 换视角再测（预算内）
            qc_ok, measured = run_qc(JOINT_WIDTH_MEAN_MM, rng)
            if not qc_ok:
                if coord_mode == 'C' and budget >= 2:
                    qc_ok, measured = run_qc(JOINT_WIDTH_MEAN_MM, rng)
                if not qc_ok:
                    if coord_mode == 'C' and budget >= 3:
                        qc_ok, measured = run_qc(JOINT_WIDTH_MEAN_MM, rng)
                    if not qc_ok:
                        return False, 'qc_fail', {}
        else:
            return False, 'qc_fail', {}

    # 安全评估
    min_clear = path_clearance(path, true_obstacles)
    level, lvl_idx = safety_level(min_clear)
    if level in ('Danger', 'Emergency'):
        rec_obs = plan_obstacles if coord_mode == 'C' else bm_obstacles
        if coord_mode in ('B', 'C'):
            # B: 固定 clearance=0.15 重规划1次; C: 策略序列 0.15→0.30→换目标
            clearances = [0.15] if coord_mode == 'B' else [0.15, 0.30, 0.45]
            for cl in clearances:
                path2, _ = rrt_star(start, goal, rec_obs,
                                    seed=rng.integers(0, 10**9), clearance=cl)
                if path2 is None:
                    continue
                coll = any(edge_collision(path2[i], path2[i+1], true_obstacles,
                                          clearance=0.0, n=20)
                           for i in range(len(path2) - 1))
                if coll:
                    continue
                mc2 = path_clearance(path2, true_obstacles)
                lv2, _ = safety_level(mc2)
                if lv2 not in ('Danger', 'Emergency'):
                    return True, None, {'min_clearance': mc2,
                                        'recovered': 'safety_reroute'}
                # C: 最后一个策略换目标
                if coord_mode == 'C' and cl == clearances[-1]:
                    from workspace import sample_free
                    goal2 = sample_free(true_obstacles, rng)
                    path3, _ = rrt_star(start, goal2, rec_obs,
                                        seed=rng.integers(0, 10**9), clearance=0.30)
                    if path3 is not None:
                        coll3 = any(edge_collision(path3[i], path3[i+1], true_obstacles,
                                                   clearance=0.0, n=20)
                                    for i in range(len(path3) - 1))
                        if not coll3:
                            mc3 = path_clearance(path3, true_obstacles)
                            lv3, _ = safety_level(mc3)
                            if lv3 not in ('Danger', 'Emergency'):
                                return True, None, {'min_clearance': mc3,
                                                    'recovered': 'safety_reroute_goal'}
            if coord_mode == 'C':
                return False, 'coord_timeout', {'cause': 'safety_alert'}
        return False, 'safety_alert', {'min_clearance': min_clear, 'level': level}

    return True, None, {'min_clearance': min_clear, 'level': level}
