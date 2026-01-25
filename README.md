<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue" />
  <img src="https://img.shields.io/badge/simulation-deterministic-purple" />
  <img src="https://img.shields.io/badge/model-agent--based-informational" />
  <img src="https://img.shields.io/badge/visualization-pygame-success" />
  <img src="https://img.shields.io/badge/status-complete-brightgreen" />
  <img src="https://img.shields.io/badge/license-MIT-orange" />
</p>

# 🤖 Robot Warehouse Simulator

A **multi-agent warehouse simulation** in which autonomous robots navigate a grid-based environment to **pick up and deliver packages**, while avoiding obstacles, collisions, and deadlocks.

The project focuses on **coordination, path planning, and system robustness**, with an emphasis on **clean architecture**, **deterministic behavior**, and **research-style visualization**.


## ✨ Key Features

- 🧠 **Autonomous robots** with finite state machines (FSM)
- 🗺️ **Grid-based warehouse environment** loaded from external maps
- 🔍 **Pathfinding** using Breadth-First Search (BFS)
- 📦 **Task scheduling** with centralized assignment
- 🚦 **Collision avoidance** via cell reservation
- 🔁 **Deadlock detection and recovery** with dynamic replanning
- 📊 **Performance metrics** (steps, idle time, completed tasks)
- 🎨 **Advanced Pygame visualization**
  - robot trajectories
  - planned paths
  - labeled waypoints
  - HUD with live simulation state


## 🎯 Project Goals

- Demonstrate **multi-agent coordination** in a shared environment
- Implement **deterministic planning and execution**
- Separate **simulation logic** from **visualization**
- Provide **quantitative metrics** for analysis
- Produce a **clear, research-style visual output**

## 🎮 Visualization

The simulator uses **Pygame** to render a large-scale, research-style view:

- Each robot has a **unique color**
- **Dashed trajectories** show executed paths
- **Dashed planned paths** indicate future intent
- **Labeled waypoints** improve interpretability
- A side **HUD** displays time step, task count, and robot states

This visualization style is inspired by **multi-robot path planning literature**.


## 📊 Metrics & Analysis

During execution, the simulator collects:

- total steps per robot
- idle time
- tasks completed
- global simulation time

Metrics can be exported to CSV for further analysis and plotting.

## ▶️ Running the Project

```bash
# create and activate virtual environment
python3 -m venv venv
source venv/bin/activate
```
# install dependencies
```bash
pip install pygame
```

# run simulation
```bash
python main.py
```