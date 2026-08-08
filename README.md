# AgentSwarm-Bot

Reproducible simulation framework for **AgentSwarm-Bot: A Dual-Mode Multi-Agent Framework for Development Coordination and Runtime Execution of Construction Robots** (submitted to ITcon).

## What this is

A Python/numpy simulation implementing the full pipeline described in the paper:

- **BIM data pipeline** — IFC parsing via IfcOpenShell over 23 buildingSMART Sample-Test-Files (IFC 4.0.2.1 + IFC 4.3.2.0), element-to-operation mapping, task generation.
- **Motion planning** — 2D RRT* (3 scenarios × N=300), 3D RRT* (4 scenarios × 600 trials), and UR5e joint-space RRTConnect (FK-based collision, 150 trials).
- **Coordination layer** — three conditions: A (no coordination), B (rule-based), C (role-based Strategy agent with event-condition-action rules, recovery budget, and cross-module consistency checking against the digital-twin layer).
- **Visual QC** — synthetic joint-width measurement with sensor noise; independent YOLOv8n latency benchmark (RTX 2080 Ti).
- **Safety monitoring** — four-tier graded alerts with a conservative 0.3 m circular primitive.

## Reproduce

```bash
pip install -r requirements.txt
python run_rrt2d.py          # Table 9 (RRT* rows) + latency
python run_ifc.py            # Table 8 (IFC benchmark)
python run_pipeline_experiments.py  # Tables 9, 12, 13 (e2e, ablation, unseen)
python run_rrt3d.py          # Table 16 (3D RRT*)
python ur5e_jointspace.py    # Table 17 (UR5e joint-space RRT)
python run_latency.py        # Table 10 (module latency)
python run_stats.py          # Section 4.6 (Fisher exact + Bonferroni)
python run_sensitivity.py    # Section 4.9 (sim-to-real sensitivity)
python run_taxonomy.py       # Table 14 (failure taxonomy)
python make_figures.py       # Figures 3/4/5
```

All experiments use a shared task-generation seed (42); the three coordination conditions evaluate **identical task sequences** to guarantee baseline fairness. Per-trial raw records are in `data/all_trials.csv`.

## Key results (real, reproducible)

| Experiment | Result |
|---|---|
| 2D RRT* (3×300) | 100% success, 4.5–10.6 ms |
| IFC benchmark (23 files) | 100% structural classification |
| End-to-end (3×100) | 96.0% overall (99.0/98.0/91.0%) |
| Ablation C vs A | +11.7 to +41.4 p.p. (p<0.001, Bonferroni) |
| Unseen failure: agent vs rule | 91–99% vs 39–79% (p<0.001) |
| 3D RRT* (600) | 100% success |
| UR5e joint-space (150) | 100% success |
| Visual QC (YOLOv8n) | 20.8 ms/frame (RTX 2080 Ti) |

## Data

- `data/` — all result JSONs and raw CSV per-trial records.
- `ifc_files/` — 23 buildingSMART Sample-Test-Files (IFC 4.0.2.1, IFC 4.3.2.0), © buildingSMART, reproduced under their license terms.

## License

MIT (code). IFC sample files retain buildingSMART licensing.
