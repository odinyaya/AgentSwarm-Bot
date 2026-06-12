# AgentSwarm-Bot

A dual-mode multi-agent cooperative framework for BIM-driven construction robot systems.

## Paper

**"AgentSwarm-Bot: A Dual-Mode Multi-Agent Cooperative Framework for BIM-Driven Construction Robot Systems"**  
Submitted to *Automation in Construction*.

## Repository Structure

```
├── code/
│   ├── rrt_star_2d.py             # 2D RRT* path planning experiments
│   ├── ur5e_kinematics.py         # UR5e forward/inverse kinematics
│   ├── ur5e_jointspace_fk.py      # UR5e joint-space RRTConnect with FK obstacle
│   ├── end_to_end_pipeline.py     # Full end-to-end pipeline validation
│   ├── ablation_study.py          # Agent coordination ablation
│   └── generate_figures.py        # Figure generation scripts
├── data/
│   ├── rrt_results.csv            # N=300 RRT* planning data
│   ├── end_to_end_results.csv     # N=300 pipeline results
│   ├── ur5e_kinematics.json       # UR5e kinematic configurations
│   ├── ur5e_jointspace_results.json  # N=300 joint-space planning data
│   └── masonry_scene_results.json # UR5e masonry planning data
├── submission/
│   ├── autcon_submission.tex      # Elsevier LaTeX manuscript
│   └── figures/                   # All figures
└── README.md
```

## Requirements

- Python 3.10+
- NumPy
- OpenCV (for YOLOv8 QC)
- FastAPI (for digital twin)
- ROS2 Jazzy + MoveIt2 (for UR5e simulation; optional for planning code)

## Quick Start

```bash
pip install numpy
python code/rrt_star_2d.py          # Run RRT* experiments
python code/ur5e_jointspace_fk.py   # Run joint-space planning
python code/generate_figures.py     # Generate figures from data
```

## Reproducibility

All experiments use fixed random seed (42). Raw results are in `data/`.  
Total experimental trials: **N = 1,500** across 7 experimental dimensions.

## Citation

```
@article{yuan2026agentswarm,
  title={AgentSwarm-Bot: A Dual-Mode Multi-Agent Cooperative Framework 
         for BIM-Driven Construction Robot Systems},
  author={Yuan, Ao},
  journal={Automation in Construction},
  year={2026}
}
```

## License

MIT
