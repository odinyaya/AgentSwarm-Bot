#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""重画 Figure 3 + Figure 4（真实实验数据）"""
import matplotlib
matplotlib.use('pdf')
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 9,
    'axes.titlesize': 10.5,
    'axes.labelsize': 10,
    'xtick.labelsize': 8.5,
    'ytick.labelsize': 8.5,
    'legend.fontsize': 8.5,
})
OUT = r'C:\Users\Administrator\p1_sim\data\figures'
os.makedirs if False else __import__('os').makedirs(OUT, exist_ok=True)

def fmt(v):
    return f"{v:.1f}" if v % 1 else str(int(v))

def wilson_ci(ok, n, z=1.96):
    p = ok / n
    denom = 1 + z*z/n
    center = (p + z*z/(2*n)) / denom
    half = z * np.sqrt(p*(1-p)/n + z*z/(4*n*n)) / denom
    return p, max(0, center-half), min(1, center+half)

# ============ Figure 3: e2e (Table 9) ============
e2e = {'Simple': (99, 100), 'Standard': (98, 100), 'Complex': (91, 100)}
fig, axes = plt.subplots(1, 2, figsize=(11.7, 4.6))

ax = axes[0]
names = list(e2e.keys())
rates = []
cis = []
for n_, (ok, tot) in e2e.items():
    p, lo, hi = wilson_ci(ok, tot)
    rates.append(p*100); cis.append((lo*100, hi*100))
x = np.arange(len(names))
bars = ax.bar(x, rates, 0.5, color=['#4c72b0', '#dd8452', '#55a868'],
              edgecolor='black', linewidth=0.4, zorder=3)
for i, (v, (lo, hi)) in enumerate(zip(rates, cis)):
    ax.errorbar(x[i], v, yerr=[[v-lo], [hi-v]], fmt='none', ecolor='black',
                capsize=4, linewidth=1.0, zorder=4)
    ax.text(x[i], v + 1.2, f"{v:.1f}%", ha='center', va='bottom', fontsize=9)
ax.set_xticks(x); ax.set_xticklabels(names)
ax.set_ylim(80, 105)
ax.set_ylabel('Success Rate (%)')
ax.set_title('(a) End-to-End Success Rates', fontsize=10.5)
ax.grid(axis='y', linestyle='--', alpha=0.35, zorder=0)

# (b) latency breakdown from real data
stages = ['BIM\nParsing', 'Path\nConversion', 'RRT*\nPlanning', 'QC\nCheck', 'Safety\nCheck', 'Visual\nQC (YOLO)']
lat_mean = [0.035, 0.001, 7.52, 0.001, 0.028, 20.76]  # ms（RRT* 用 rrt2d 平均 7.52）
lat_std = [0.03, 0.0005, 9.07, 0.0005, 0.014, 6.17]
ax = axes[1]
xb = np.arange(len(stages))
bars = ax.bar(xb, lat_mean, 0.6, color='#4c72b0', edgecolor='black', linewidth=0.4, zorder=3)
for i, (m, s) in enumerate(zip(lat_mean, lat_std)):
    ax.text(i, m + 0.8, f"{m:.2f}" if m < 1 else f"{m:.1f}", ha='center', fontsize=7.5)
ax.set_xticks(xb); ax.set_xticklabels(stages, fontsize=8)
ax.set_ylabel('Latency (ms)')
ax.set_title('(b) Module-Level Latency', fontsize=10.5)
ax.grid(axis='y', linestyle='--', alpha=0.35, zorder=0)
fig.tight_layout()
fig.savefig(f'{OUT}/fig3_e2e_corrected.pdf')
fig.savefig(f'{OUT}/fig3_e2e_corrected.png', dpi=150)
plt.close(fig)
print("saved fig3")

# ============ Figure 4: ablation + unseen ============
scenarios = ['Simple', 'Standard', 'Complex']
abl = {
    'A: No Coordination': [86.3, 66.0, 48.3],
    'B: Rule-Based': [99.0, 95.7, 89.7],
    'C: Agent (ours)': [99.0, 95.7, 89.7],
}
unseen = {
    'No Coordination': [81.0, 56.0, 34.0],
    'Rule-Based': [79.0, 62.0, 39.0],
    'Agent-Mediated': [99.0, 98.0, 91.0],
}
colors_a = ['#d62728', '#ff7f0e', '#2ca02c']
colors_b = ['#7f7f7f', '#ff7f0e', '#2ca02c']

fig, axes = plt.subplots(1, 2, figsize=(11.7, 5.0))
ax = axes[0]
x = np.arange(3); w = 0.26
for i, (g, vals) in enumerate(abl.items()):
    for j, v in enumerate(vals):
        xx = x[i] + (j-1)*w
        ax.bar(xx, v, w, color=colors_a[j], edgecolor='black', linewidth=0.4, zorder=3)
        ax.text(xx, v + 1.2, fmt(v), ha='center', va='bottom', fontsize=8)
ax.set_xticks(x); ax.set_xticklabels(list(abl.keys()), fontsize=8.5)
ax.set_ylim(30, 108)
ax.set_yticks(np.arange(40, 111, 10))
ax.set_ylabel('Success Rate (%)')
ax.set_title('(a) Three-Way Coordination Comparison (N=300/condition)', fontsize=10)
ax.grid(axis='y', linestyle='--', alpha=0.35, zorder=0)
ax.legend([plt.Rectangle((0,0),1,1,color=c) for c in colors_a], scenarios,
          loc='lower right', frameon=True, fontsize=8.5)

ax = axes[1]
x = np.arange(3); w = 0.26
for i, (g, vals) in enumerate(unseen.items()):
    for j, v in enumerate(vals):
        xx = x[i] + (j-1)*w
        ax.bar(xx, v, w, color=colors_b[j], edgecolor='black', linewidth=0.4, zorder=3)
        ax.text(xx, v + 2.5, fmt(v), ha='center', va='bottom', fontsize=8)
ax.set_xticks(x); ax.set_xticklabels(scenarios, fontsize=8.5)
ax.set_ylim(0, 115)
ax.set_ylabel('Success Rate (%)')
ax.set_title('(b) Unseen Failure Generalization (N=100/condition)', fontsize=10)
ax.grid(axis='y', linestyle='--', alpha=0.35, zorder=0)
ax.legend([plt.Rectangle((0,0),1,1,color=c) for c in colors_b], list(unseen.keys()),
          loc='upper right', frameon=True, fontsize=8.5)
fig.tight_layout()
fig.savefig(f'{OUT}/fig4_ablation_corrected.pdf')
fig.savefig(f'{OUT}/fig4_ablation_corrected.png', dpi=150)
plt.close(fig)
print("saved fig4")

# ============ Figure 5 (sensitivity): 敏感性分析图 ============
sens_qc = [100.0, 98.0, 83.3, 75.4, 68.0, 57.4]
sens_qc_x = [0.5, 1.0, 2.0, 3.0, 5.0, 8.0]
sens_ex = [100.0, 99.5, 98.5, 93.5, 73.5]
sens_ex_x = [0.0, 0.02, 0.05, 0.10, 0.20]
fig, axes = plt.subplots(1, 2, figsize=(11.7, 4.4))
ax = axes[0]
ax.plot(sens_qc_x, sens_qc, 'o-', color='#d62728', linewidth=1.8, markersize=6)
ax.set_xlabel('QC Sensor Noise σ (mm)'); ax.set_ylabel('QC Pass Rate (%)')
ax.set_title('(a) QC Precision Sensitivity', fontsize=10.5)
ax.set_ylim(40, 105); ax.grid(alpha=0.3)
ax = axes[1]
ax.plot(sens_ex_x, sens_ex, 's-', color='#2ca02c', linewidth=1.8, markersize=6)
ax.set_xlabel('Execution Error σ (m)'); ax.set_ylabel('End-to-End Success Rate (%)')
ax.set_title('(b) Execution Dynamics Sensitivity', fontsize=10.5)
ax.set_ylim(60, 105); ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(f'{OUT}/fig5_sensitivity.pdf')
fig.savefig(f'{OUT}/fig5_sensitivity.png', dpi=150)
plt.close(fig)
print("saved fig5 (sensitivity)")
