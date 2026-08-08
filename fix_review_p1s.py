#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P1 审稿发现修复：6 P1 + 关键 P2/P3"""
import docx
from docx.oxml.ns import qn

OUT = r'C:\Users\Administrator\p1_review_out\P1_ITcon_full_revised_20260808.docx'
d = docx.Document(OUT)
report = []

def replace_in_paragraph(par, old, new, tag=''):
    ts = list(par._p.iter(qn('w:t')))
    texts = [t.text or '' for t in ts]
    full = ''.join(texts)
    if old not in full:
        report.append(f"  [MISS] {tag}: {old[:50]!r}")
        return False
    start = full.index(old); end = start + len(old)
    pos = 0
    for i, t in enumerate(ts):
        cur = texts[i]; rlen = len(cur)
        if rlen == 0: continue
        rstart, rend = pos, pos + rlen; pos = rend
        if rend <= start or rstart >= end: continue
        before = cur[:max(0, start-rstart)]; after = cur[max(0, end-rstart):]
        if rstart <= start and end <= rend:
            t.text = before + new + after
        elif rstart <= start < rend:
            t.text = before + new
        elif rstart < end <= rend:
            t.text = after
        else:
            t.text = ''
    report.append(f"  [OK] {tag}")
    return True

def set_para_text(par, text):
    """整段替换为纯文本（清空所有 w:t，第一个写新文本）"""
    ts = list(par._p.iter(qn('w:t')))
    for i, t in enumerate(ts):
        t.text = text if i == 0 else ''

def find_para(substr):
    for p in d.paragraphs:
        if substr in p.text:
            return p
    return None

def find_all_paras(substr):
    return [p for p in d.paragraphs if substr in p.text]

# ============ P1-1: §4.8 重写 ============
print("== P1-1 §4.8 ==")
# [120] 整段替换
p = find_para('All 71 failures (100%) share a single root-cause chain')
if p:
    set_para_text(p, 'All 71 failures (100%) share a single root-cause chain: safety-triggered recovery exhaustion. The safety module’s circular obstacle primitive (radius 0.3 m per obstacle) conservatively flags collision-free paths whose minimum clearance falls inside the warning envelope; the Strategy agent then attempts up to three reroutes with increasing clearance margins (0.15/0.30/0.45 m). When the workspace is too congested for any reroute to clear the Danger threshold, the trial fails.')
    report.append("  [OK] P1-1 para120 rewritten")
# [121] 场景分布
p = find_para('Failures concentrate in the complex scenario (49/71')
if p:
    set_para_text(p, 'Failures concentrate in the complex scenario (49/71, 69.0%), where the five-obstacle layout leaves the fewest corridors that satisfy both collision avoidance and the 0.3 m safety margin; standard and simple scenarios account for 17/71 (23.9%) and 5/71 (7.0%), respectively. In the complex layout the probability of at least one safety-primitive overlap along a nominal path reaches 20.2%, explaining the bias toward dense configurations.')
    report.append("  [OK] P1-1 para121 rewritten")
# [122] 对比段
p = find_para('By contrast, the real-IFC benchmark')
if p:
    set_para_text(p, 'By contrast, the real-IFC benchmark (Section 4.2) and the RRT* benchmarks (Sections 4.3, 5.3) show zero IFC-parsing or planning failures across 23 certification files and 1500 planning trials (900 2D + 600 3D), indicating that these earlier failure classes do not occur in the current reproducible pipeline.')
    report.append("  [OK] P1-1 para122 rewritten")
# [123][124] 删除（重复段）
for dup in find_all_paras('reproducible pipeline.mplex scenario where a 0.4'):
    dup._p.getparent().remove(dup._p); report.append("  [OK] P1-1 deleted dup 123")
for dup in find_all_paras('reproducible pipeline.duced desynchronization'):
    dup._p.getparent().remove(dup._p); report.append("  [OK] P1-1 deleted dup 124")

# ============ P1-2: UR5e 统一 ============
print("== P1-2 UR5e ==")
p = find_para('A 6-DOF joint-space RRT using the UR5e URDF')
if p:
    replace_in_paragraph(p, 'A 6-DOF joint-space RRT using the UR5e URDF achieves 93% success over 150 trials with mean planning times of 702–805 ms.',
        'A 6-DOF joint-space RRT using the UR5e URDF achieves 100% success over 150 trials with mean planning times of 2.4–7.5 ms (Table 17).', 'P1-2 §3.2 UR5e')
    replace_in_paragraph(p, 'completing in 4.54–10.64 ms mean across 300 runs per scenario (Table 9)',
        'completing in 4.54–10.64 ms mean across 300 runs per scenario (Tables 9–10)', 'P2 §3.2 Table 10 ref')
p = find_para('The UR5e joint-space RRT planner achieved 100% success across all three scenarios')
if p:
    replace_in_paragraph(p, 'The UR5e joint-space RRT planner achieved 100% success across all three scenarios (N=300, 100 per scenario).',
        'The UR5e joint-space RRT planner achieved 100% success across all three scenarios (N=150, 50 per scenario; Table 17).', 'P1-2 §4.3 N=150')

# ============ P1-3: IFC 16->23 ============
print("== P1-3 IFC 23 ==")
p = find_para('16 real buildingSMART certification files')
if p:
    replace_in_paragraph(p, '16 real buildingSMART certification files', '23 real buildingSMART certification files', 'P1-3 IFC 23')

# ============ P1-4: +6.2 p.p. 幽灵数字 ============
print("== P1-4 幽灵数字 ==")
t = d.tables[0]
for r in t.rows:
    cells = [c.text for c in r.cells]
    if '+6.2 p.p.' in cells[-1]:
        r.cells[-1].text = '+11.7–41.4 p.p. (p<0.001)'
        report.append("  [OK] P1-4 Table1 coordination benefit")
    if 'UR5e validated' in cells[-1]:
        r.cells[-1].text = 'UR5e kinematics validated (simulation)'
        report.append("  [OK] P1-6 Table1 physical validation")
t = d.tables[14]
for r in t.rows:
    cells = [c.text for c in r.cells]
    if '+6.2 p.p.' in cells[-1]:
        r.cells[-1].text = '+11.7–41.4 p.p.'
        report.append("  [OK] P1-4 Table15 coordination analysis")

# ============ P1-5: 口径 ============
print("== P1-5 口径 ==")
p = find_para('Across the 1500 full-system simulation trials')
if p:
    replace_in_paragraph(p,
        'Across the 1500 full-system simulation trials (end-to-end and agent-coordinated conditions), 71 failures were observed (4.7% overall).',
        'Across the 1500 agent-mediated system trials (300 end-to-end + 900 role-based ablation + 300 role-based unseen-failure), 71 failures were observed (4.7% overall). The no-coordination (A) and rule-based (B) baseline trials are excluded from the failure classification because they lack the coordination recovery mechanism under analysis.',
        'P1-5 §4.8 scope')
p = find_para('Failure taxonomy — classification of all observed failures across 1500 trials')
if p:
    replace_in_paragraph(p, 'Failure taxonomy — classification of all observed failures across 1500 trials',
        'Failure taxonomy — classification of observed failures across the 1500 agent-mediated system trials', 'P1-5 Table14 title')
p = find_para('Unseen failure type generalization — success rate by coordination strategy')
if p:
    replace_in_paragraph(p, 'Unseen failure type generalization — success rate by coordination strategy',
        'Unseen failure type generalization — success rate by coordination strategy (N=100 per condition per scenario, 900 trials total)', 'P1-5 Table13 N')

# ============ P2 关键项 ============
print("== P2 ==")
p = find_para('QC sensor precision (Fig. 5a)')
if p: replace_in_paragraph(p, 'QC sensor precision (Fig. 5a)', 'QC sensor precision (Fig. 6a)', 'P2 Fig6a')
p = find_para('Execution dynamics (Fig. 5b)')
if p: replace_in_paragraph(p, 'Execution dynamics (Fig. 5b)', 'Execution dynamics (Fig. 6b)', 'P2 Fig6b')
p = find_para('zero additional latency during the 2–3 ms per polling cycle')
if p: replace_in_paragraph(p, 'zero additional latency during the 2–3 ms per polling cycle',
    'zero additional latency beyond the fixed 100 ms polling cycle', 'P2 polling cycle')
p = find_para('reachable range of 0.05 m to 1.11 m')
if p: replace_in_paragraph(p, 'confirmed a reachable range of 0.05 m to 1.11 m, consistent with the UR5e nominal reach of 0.85 m',
    'confirmed a TCP reachable range of 0.05 m to 1.11 m from the base origin, consistent with the UR5e nominal reach (0.85 m maximum radial extent; 1.11 m bound corresponds to vertical configurations above the base)',
    'P2 reach')
p = find_para('Masonry task planning results — MoveIt2 OMPL planner')
if p: replace_in_paragraph(p, 'Masonry task planning results — MoveIt2 OMPL planner',
    'Masonry task planning results — UR5e joint-space planner', 'P2 Table11 planner')
p = find_para('ten common IFC building-element types')
if p: replace_in_paragraph(p, 'recognizes ten common IFC building-element types',
    'recognizes nine common IFC building-element types', 'P2 nine types')
# mAP50 -> mAP50-95
for p in d.paragraphs:
    if 'mAP50=37.3' in p.text:
        replace_in_paragraph(p, 'mAP50=37.3', 'mAP50-95=37.3 (mAP50≈53.0)', 'P2 mAP metric')
# 结论 p 值 + a->an
p = find_para('provides a 11.7–41.4 p.p. improvement')
if p:
    replace_in_paragraph(p, 'provides a 11.7–41.4 p.p. improvement over uncoordinated execution (, N=300 per condition per scenario, 2700 trials total)',
        'provides an 11.7–41.4 p.p. improvement over uncoordinated execution (p<0.001, N=300 per condition per scenario, 2700 trials total)', 'P3 an 11.7 + p')
# 结论自夸软化
p = find_para('provides stronger statistical grounding than is typical')
if p:
    replace_in_paragraph(p, 'The N=300 validation with controlled ablation provides stronger statistical grounding than is typical in comparable construction robotics studies.',
        'The N=300 validation with controlled ablation and Bonferroni-corrected comparisons provides statistical grounding comparable to the stronger end of the construction-robotics literature.', 'P3 soften self-praise')

# ============ Table 8 分类率修正 ============
print("== Table 8 分类率 ==")
t = d.tables[7]
for r in t.rows[1:]:
    cells = r.cells
    try:
        ns = int(cells[3].text)
        if ns > 0 and cells[4].text == 'N/A':
            cells[4].text = '100%'
            report.append(f"  [OK] Table8 {cells[0].text[:30]} rate -> 100%")
    except ValueError:
        pass

d.save(OUT)
print('\n'.join(report))
print('saved', OUT)
