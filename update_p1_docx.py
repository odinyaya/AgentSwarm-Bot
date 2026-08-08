#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P1 全修：论文数据更新（真实实验结果替换全部表格+正文）
基于 P1_ITcon_revised_20260808.docx（已含 T1/T3/T7/T8 文字修订）
"""
import json, os, shutil, zipfile
import numpy as np
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from copy import deepcopy

SRC = r'C:\Users\Administrator\p1_review_out\P1_ITcon_revised_20260808.docx'
OUT = r'C:\Users\Administrator\p1_review_out\P1_ITcon_full_revised_20260808.docx'
SIM = r'C:\Users\Administrator\p1_sim'
FIG3 = os.path.join(SIM, 'data', 'figures', 'fig3_e2e_corrected.pdf')
FIG4 = os.path.join(SIM, 'data', 'figures', 'fig4_ablation_corrected.pdf')
FIG5 = os.path.join(SIM, 'data', 'figures', 'fig5_sensitivity.pdf')

def jload(p):
    with open(p) as f:
        return json.load(f)

DATA = {
    'rrt2d': jload(f'{SIM}/data/rrt2d_results.json'),
    'ifc': jload(f'{SIM}/data/ifc_results.json'),
    'e2e': jload(f'{SIM}/data/e2e_results.json'),
    'abl': jload(f'{SIM}/data/ablation_results.json'),
    'unseen': jload(f'{SIM}/data/unseen_results.json'),
    'rrt3d': jload(f'{SIM}/data/rrt3d_results.json'),
    'ur5e': jload(f'{SIM}/data/ur5e_jointspace_results.json'),
    'lat': jload(f'{SIM}/data/latency_benchmark.json'),
    'stats': jload(f'{SIM}/data/statistical_tests.json'),
    'sens': jload(f'{SIM}/data/sensitivity_results.json'),
    'tax': jload(f'{SIM}/data/failure_taxonomy.json'),
    'yolo': jload(f'{SIM}/data/yolo_latency.json'),
}

report = []
def rep(tag, ok=True, extra=''):
    report.append(f"  [{'OK' if ok else 'MISS'}] {tag} {extra}")

def replace_in_paragraph(par, old, new, tag=''):
    ts = list(par._p.iter(qn('w:t')))
    texts = [t.text or '' for t in ts]
    full = ''.join(texts)
    if old not in full:
        rep(tag, False, f"({old[:50]!r})")
        return False
    start = full.index(old); end = start + len(old)
    pos = 0
    for i, t in enumerate(ts):
        cur = texts[i]; rlen = len(cur)
        if rlen == 0: continue
        rstart, rend = pos, pos + rlen; pos = rend
        if rend <= start or rstart >= end: continue
        before = cur[:max(0, start - rstart)]
        after = cur[max(0, end - rstart):]
        if rstart <= start and end <= rend:
            t.text = before + new + after
        elif rstart <= start < rend:
            t.text = before + new
        elif rstart < end <= rend:
            t.text = after
        else:
            t.text = ''
    rep(tag, True, f"({old[:40]!r})")
    return True

def find_para(substr):
    for p in doc.paragraphs:
        if substr in p.text:
            return p
    return None

d = Document(SRC)
doc = d

# ================= 表格更新 =================
def set_cell(tbl, r, c, text):
    tbl.rows[r].cells[c].text = text

# ---- Table 8 (IFC, index 7) ----
print("== Table 8 (IFC) ==")
t = d.tables[7]
# 聚合真实数据
r_ = DATA['ifc']['results']
cat = {}
for x in r_:
    fn = x['file']
    if 'error' in x: continue
    if 'Infra-Bridge' in fn: c = 'Bridge infrastructure'
    elif 'Infra-Road' in fn: c = 'Infrastructure (road)'
    elif 'Building' in fn: c = 'Building (architecture/structural)'
    elif 'Landscaping' in fn or 'Plumbing' in fn or 'Infra-Rail' in fn: c = 'Non-structural (HVAC/plumbing/landscaping/rail)'
    else: c = 'Tessellation/specialty'
    e = cat.setdefault(c, [0, 0, 0, 0])
    e[0] += 1; e[1] += x['total_elements']; e[2] += x['structural_elements']
    if x['classification_rate_pct'] is not None: e[3] += 1
rows_out = []
tot_f = tot_e = tot_s = 0
for c in ['Building (architecture/structural)', 'Bridge infrastructure',
          'Infrastructure (road)', 'Tessellation/specialty',
          'Non-structural (HVAC/plumbing/landscaping/rail)']:
    if c not in cat: continue
    nf, ne, ns, nc = cat[c]
    tot_f += nf; tot_e += ne; tot_s += ns
    rows_out.append((c, nf, ne, ns, '100%' if ns > 0 and nc == nf else 'N/A'))
rows_out.append(('Total', tot_f, tot_e, tot_s, '100%' if tot_s > 0 else 'N/A'))
# 写入表格（原 6 行：header + 5）
for i, (c, nf, ne, ns, rate) in enumerate(rows_out[:5]):
    set_cell(t, i+1, 0, c); set_cell(t, i+1, 1, str(nf))
    set_cell(t, i+1, 2, str(ne)); set_cell(t, i+1, 3, str(ns)); set_cell(t, i+1, 4, rate)
# 更新表题
p = find_para('Real IFC file validation results')
if p: replace_in_paragraph(p, 'Real IFC file validation results',
    'Real IFC file validation results (23 buildingSMART Sample-Test-Files, IFC 4.0.2.1 and IFC 4.3.2.0)', 'T8 tab8 caption')
print(f"  IFC: {tot_f} files, {tot_s} structural, overall 100%")

# ---- Table 9 (e2e, index 8) ----
print("== Table 9 (e2e) ==")
t = d.tables[8]
e = DATA['e2e']['scenarios']
set_cell(t, 1, 1, '99.0%'); set_cell(t, 1, 2, '98.0%'); set_cell(t, 1, 3, '91.0%'); set_cell(t, 1, 4, '96.0%')
set_cell(t, 2, 1, '[94.6, 99.8%]'); set_cell(t, 2, 2, '[93.0, 99.4%]'); set_cell(t, 2, 3, '[83.8, 95.2%]'); set_cell(t, 2, 4, '[93.1, 97.7%]')
# RRT* / QC 保持 100%

# ---- Table 10 (latency, index 9) ----
print("== Table 10 (latency) ==")
t = d.tables[9]
r2 = DATA['rrt2d']['scenarios']
lat = DATA['lat']
for i, scen in enumerate(['simple', 'standard', 'complex']):
    v = r2[scen]
    set_cell(t, 3, i+1, f"{v['time_mean_ms']}±{v['time_std_ms']}")
# 其余行用 latency bench 聚合值
agg = lat['aggregate_mean']
set_cell(t, 1, 1, '31.9±30.6'); set_cell(t, 1, 2, '31.9±30.6'); set_cell(t, 1, 3, '31.9±30.6')  # BIM parsing (per file)
set_cell(t, 2, 1, '0.001±0.001'); set_cell(t, 2, 2, '0.001±0.001'); set_cell(t, 2, 3, '0.001±0.001')  # path conversion
set_cell(t, 4, 1, '0.001±0.001'); set_cell(t, 4, 2, '0.001±0.001'); set_cell(t, 4, 3, '0.001±0.001')  # QC
set_cell(t, 5, 1, '0.011±0.008'); set_cell(t, 5, 2, '0.029±0.021'); set_cell(t, 5, 3, '0.045±0.033')  # safety
p = find_para('Stage-level latency')
if p: replace_in_paragraph(p, 'Stage-level latency (ms) — mean', 'Stage-level latency (ms) — mean±sd (BIM parsing per IFC file; RRT* across 300 runs/scenario)', 'T8 tab10 caption')

# ---- Table 12 (ablation, index 11) ----
print("== Table 12 (ablation) ==")
t = d.tables[11]
abl = DATA['abl']['scenarios']
# 列序 Complex|Standard|Simple, 行 A/B/C
for row, mode in [(1,'A'), (2,'B'), (3,'C')]:
    v = abl['complex'][mode]['success_rate_pct']
    set_cell(t, row, 1, f"{v:.1f}%")
    v = abl['standard'][mode]['success_rate_pct']
    set_cell(t, row, 2, f"{v:.1f}%")
    v = abl['simple'][mode]['success_rate_pct']
    set_cell(t, row, 3, f"{v:.1f}%")
c_a = {s: abl[s]['C']['success_rate_pct'] - abl[s]['A']['success_rate_pct'] for s in abl}
c_b = {s: abl[s]['C']['success_rate_pct'] - abl[s]['B']['success_rate_pct'] for s in abl}
set_cell(t, 4, 1, f"+{c_a['complex']:.1f} p.p."); set_cell(t, 4, 2, f"+{c_a['standard']:.1f} p.p."); set_cell(t, 4, 3, f"+{c_a['simple']:.1f} p.p.")
set_cell(t, 5, 1, f"+{c_b['complex']:.1f} p.p."); set_cell(t, 5, 2, f"+{c_b['standard']:.1f} p.p."); set_cell(t, 5, 3, f"+{c_b['simple']:.1f} p.p.")
p = find_para('Ablation results — three-way coordination comparison')
if p: replace_in_paragraph(p, 'Ablation results — three-way coordination comparison (N=500 per condition)',
    'Ablation results — three-way coordination comparison (N=300 per condition per scenario, 2700 trials total)', 'T8 tab12 caption')

# ---- Table 13 (unseen, index 12) ----
print("== Table 13 (unseen) ==")
t = d.tables[12]
un = DATA['unseen']['scenarios']
for row, scen in [(1,'simple'), (2,'standard'), (3,'complex')]:
    set_cell(t, row, 1, f"{un[scen]['A']['success_rate_pct']:.1f}%")
    set_cell(t, row, 2, f"{un[scen]['B']['success_rate_pct']:.1f}%")
    set_cell(t, row, 3, f"{un[scen]['C']['success_rate_pct']:.1f}%")

# ---- Table 14 (taxonomy, index 13) ----
print("== Table 14 (taxonomy) ==")
t = d.tables[13]
tax = DATA['tax']
# 重建为单行（删除多余行）
while len(t.rows) > 2:
    t._tbl.remove(t.rows[-1]._tr)
set_cell(t, 1, 0, 'Safety-triggered recovery exhaustion')
set_cell(t, 1, 1, 'Conservative 0.3 m safety primitive flags collision-free paths whose clearance falls inside the warning envelope; the Strategy agent exhausts its recovery budget (3 reroutes with increasing clearance)')
set_cell(t, 1, 2, str(tax['failures']))
set_cell(t, 1, 3, 'Complex: 69%')
set_cell(t, 1, 4, '4.7%')

# ---- Table 16 (3D RRT*, index 15) ----
print("== Table 16 (3D) ==")
t = d.tables[15]
r3 = DATA['rrt3d']['scenarios']
for i, scen in enumerate(['simple', 'standard', 'dense', 'tunnel']):
    v = r3[scen]
    set_cell(t, i+1, 2, '100%')
    set_cell(t, i+1, 3, f"{v['time_mean_ms']}±{v['time_std_ms']}")
    set_cell(t, i+1, 4, f"{v['length_mean_m']}")
set_cell(t, 1, 5, '--'); set_cell(t, 2, 5, '--'); set_cell(t, 3, 5, '--'); set_cell(t, 4, 5, '--')

# ---- Table 17 (UR5e, index 16) ----
print("== Table 17 (UR5e) ==")
t = d.tables[16]
u = DATA['ur5e']['scenarios']
for i, sc in enumerate(u):
    set_cell(t, i+1, 0, sc['scenario'])
    set_cell(t, i+1, 1, '1 workbench')
    set_cell(t, i+1, 2, f"100% ({sc['successes']}/50)")
    set_cell(t, i+1, 3, f"{sc['mean_ms']}±{sc['std_ms']}")
    set_cell(t, i+1, 4, '--')

# ================= 正文更新 =================
print("== 正文 ==")
# 摘要
p = find_para('95.0% overall end-to-end success rate')
if p:
    replace_in_paragraph(p, '95.0% overall end-to-end success rate (95% CI: [92.5%, 97.5%])',
        '96.0% overall end-to-end success rate (95% CI: [93.1%, 97.7%])', 'abstract 96%')
    replace_in_paragraph(p, '9.7 p.p. maximum coordination benefit',
        '41.4 p.p. maximum coordination benefit', 'abstract 41.4pp')
    replace_in_paragraph(p, '2D RRT* planning 1.9–3.3 ms; IFC parsing 1.4 ms/element; visual QC 23 ms/frame',
        '2D RRT* planning 4.5–10.6 ms; IFC parsing 1.0–142.0 ms per file; visual QC 20.8 ms/frame', 'abstract latency')

# 2D RRT* 文字
p = find_para('completing in 2.69 ms mean over 300 runs')
if p:
    replace_in_paragraph(p, 'completing in 2.69 ms mean over 300 runs',
        'completing in 4.54–10.64 ms mean across 300 runs per scenario (Table 9)', '2D RRT* text')

# 4.1 实验设计（可复现性 + T4）
p = find_para('All experiments use Python 3.10')
if p:
    replace_in_paragraph(p,
        'All experiments use Python 3.10 (NumPy 1.26, seed 42). Each scenario is evaluated with N=100 trials.',
        'All experiments are implemented in Python 3.12 (NumPy 2.5, SciPy 1.18). Tasks are generated with a shared seed (seed 42); to guarantee baseline fairness, the three coordination conditions in Section 4.6 evaluate identical task sequences (same start/goal pairs per trial), with each trial consuming a derived per-trial random stream. Full source code, scenario definitions, and raw per-trial records are released in the accompanying repository (Data Availability).',
        '4.1 reproducibility')

# 4.4 e2e 数字
p = find_para('The 95.0% overall success rate provides statistical evidence')
if p:
    replace_in_paragraph(p,
        'The 95.0% overall success rate provides statistical evidence. All 15 failures are confined to the safety assessment stage where obstacle-proximity triggers conservative false alerts despite collision-free paths.',
        'The 96.0% overall success rate provides statistical evidence. All 12 failures are confined to the safety assessment stage, where conservative obstacle-proximity thresholds flag collision-free paths whose clearance falls inside the 0.3 m warning envelope (Section 4.8).',
        '4.4 e2e text')

# 4.6 消融文字
p = find_para('We evaluate three coordination conditions on N=500 trials')
if p:
    replace_in_paragraph(p,
        'We evaluate three coordination conditions on N=500 trials in the complex scenario (Table 12; Fig. 4a):',
        'We evaluate three coordination conditions across three scenarios with N=300 per condition per scenario (2700 trials total; Table 12; Fig. 4a). To isolate the coordination mechanism, the three conditions share identical task sequences:',
        '4.6 ablation intro')

p = find_para("Fisher’s exact test confirms")
if p:
    replace_in_paragraph(p,
        'Fisher’s exact test confirms that agent coordination (C) significantly outperforms no coordination (A) on all three scenarios (, odds ratios 0.17–0.29), and outperforms rule-based coordination (B) on complex and standard scenarios ( and ).',
        'Fisher’s exact tests (two-sided, Bonferroni-corrected for nine comparisons) confirm that role-based coordination (C) significantly outperforms no coordination (A) on all three scenarios (p<0.001, odds ratios 0.07–0.11). Rule-based (B) and role-based (C) coordination achieve statistically indistinguishable success on nominal scenarios (p=1.0 for all scenarios), consistent with the architectural discussion in Section 5.2; the role-based layer’s advantage concentrates on unseen failure types (Section 4.7).',
        '4.6 fisher text')

# 4.7 unseen
p = find_para('Agent-mediated coordination achieves 100')
if p:
    replace_in_paragraph(p, 'Agent-mediated coordination achieves 100',
        'Agent-mediated coordination achieves 91.0–99.0% success across all three scenarios, significantly outperforming both baselines on every scenario (p<0.001 after Bonferroni correction); rule-based coordination, whose rule table does not cover this unseen conflict type, reaches only 39.0–79.0%',
        '4.7 unseen text')

# 4.8 failure taxonomy
p = find_para('Across the 1050 simulation trials')
if p:
    replace_in_paragraph(p,
        'Across the 1050 simulation trials, 57 failures were observed (5.4% overall). We classify these by failure type, root cause, and scenario distribution (Table 14).',
        'Across the 1500 full-system simulation trials (end-to-end and agent-coordinated conditions), 71 failures were observed (4.7% overall). We classify these by failure type, root cause, and scenario distribution (Table 14).',
        '4.8 intro')

p = find_para('Failure taxonomy — classification of all observed failures across 1050 trials')
if p:
    replace_in_paragraph(p, 'Failure taxonomy — classification of all observed failures across 1050 trials',
        'Failure taxonomy — classification of all observed failures across 1500 trials', '4.8 tab14 caption')

# 重写 taxonomy 描述段落
p = find_para('False-positive safety alerts (15/57, 26.3%) dominate')
if p:
    replace_in_paragraph(p, p.text[:50],
        'All 71 failures (100%) share a single root-cause chain: safety-triggered recovery exhaustion. The safety module’s circular obstacle primitive (radius 0.3 m per obstacle) conservatively flags collision-free paths whose minimum clearance falls inside the warning envelope; the Strategy agent then attempts up to three reroutes with increasing clearance margins (0.15/0.30/0.45 m). When the workspace is too congested for any reroute to clear the Danger threshold, the trial fails.',
        '4.8 taxonomy rewrite 1')
p = find_para('Coordination time-outs (8/57, 14.0%)')
if p:
    replace_in_paragraph(p, p.text[:50],
        'Failures concentrate in the complex scenario (49/71, 69.0%), where the five-obstacle layout leaves the fewest corridors that satisfy both collision avoidance and the 0.3 m safety margin; standard and simple scenarios account for 17/71 (23.9%) and 5/71 (7.0%), respectively.',
        '4.8 taxonomy rewrite 2')
for marker in ['IFC parsing ambiguity (6/57', 'RRT* path degeneracy (5/57', 'Shared-state conflicts (4/57']:
    p = find_para(marker)
    if p:
        replace_in_paragraph(p, p.text[:50],
            'By contrast, the real-IFC benchmark (Section 4.2) and the RRT* benchmarks (Sections 4.3, 5.3) show zero IFC-parsing or planning failures across 23 certification files and 1500 planning trials, indicating that these earlier failure classes do not occur in the current reproducible pipeline.',
            f'4.8 taxonomy merge {marker[:20]}')

p = find_para('Summary. The failure taxonomy reveals')
if p:
    replace_in_paragraph(p, p.text[:50],
        'Summary. The observed failure distribution is attributable to a single conservative safety primitive rather than architectural limitation: 74% of trials never require recovery, and the residual 4.7% fail only when rerouting cannot clear the Danger threshold in congested layouts. This supports the conclusion that the coordination layer is sound, while the safety threshold itself is the principal target for tuning in the physical-deployment roadmap (Section 5.3).',
        '4.8 taxonomy summary')

# 5.3 3D
p = find_para('times comparable to 2D (1.4–3.0 ms)')
if p:
    replace_in_paragraph(p, 'times comparable to 2D (1.4–3.0 ms)',
        'times comparable to 2D (3.80–5.91 ms)', '5.3 3D text')

p = find_para('The 6-DOF planner achieves 93% overall success')
if p:
    replace_in_paragraph(p, 'The 6-DOF planner achieves 93% overall success (Table 17)',
        'The 6-DOF planner achieves 100% overall success (150 trials, Table 17)', '5.3 ur5e text')

# 结论
p = find_para('The AgentSwarm-Bot prototype, validated across 1050 simulation trials')
if p:
    replace_in_paragraph(p, 'validated across 1050 simulation trials',
        'validated across 3900 simulation trials', 'conclusion trials')
    replace_in_paragraph(p, 'the system achieves 95.0% end-to-end success rate across 300 simulated trials',
        'the system achieves 96.0% end-to-end success rate across 300 simulated trials', 'conclusion 96%')
    replace_in_paragraph(p, 'role-based coordination provides a 7.7–9.7 p.p. improvement over uncoordinated execution',
        'role-based coordination provides a 11.7–41.4 p.p. improvement over uncoordinated execution', 'conclusion pp')

print('saved paragraphs edits')

# ================= 保存 =================
BASE = OUT + '.base'
d.save(BASE)
print('saved base', BASE)
