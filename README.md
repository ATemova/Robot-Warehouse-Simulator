<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python" />
  <img src="https://img.shields.io/badge/Simulation-Deterministic-purple?style=flat-square" />
  <img src="https://img.shields.io/badge/System-Multi--Agent-informational?style=flat-square" />
  <img src="https://img.shields.io/badge/Path%20Planning-BFS%20%7C%20A*-orange?style=flat-square" />
  <img src="https://img.shields.io/badge/Coordination-Reservation%20Based-darkblue?style=flat-square" />
  <img src="https://img.shields.io/badge/Deadlock-Detection%20%2B%20Recovery-red?style=flat-square" />
  <img src="https://img.shields.io/badge/Visualization-Pygame%20%7C%20Ursina-darkgreen?style=flat-square" />
  <img src="https://img.shields.io/badge/Data-CSV%20Export-lightgrey?style=flat-square" />
  <img src="https://img.shields.io/badge/Reproducibility-Full-brightgreen?style=flat-square" />
  <img src="https://img.shields.io/badge/Status-Research%20Artifact-success?style=flat-square" />
</p>

# 🤖 Deterministic Multi-Robot Warehouse Simulation

A deterministic, grid-based multi-robot warehouse simulation framework for studying **coordination, collision avoidance, congestion dynamics, and deadlock resolution** in spatially constrained environments.

This repository accompanies the research paper:

> **“A Deterministic Multi-Robot Warehouse Simulation with Collision and Deadlock Handling”**

and serves as a reproducible reference implementation of the described system.

## Motivation

Modern warehouse automation systems rely on fleets of autonomous mobile robots operating in **shared, high-density environments** with narrow corridors and frequent resource contention.

While many contemporary approaches prioritize optimization or learning-based coordination,  
**deterministic and explainable systems remain essential** in:

- Industrial automation  
- Safety-critical robotics  
- Real-time embedded control  
- Verifiable multi-agent coordination  

This project emphasizes:

- Predictable system behavior  
- Transparent coordination mechanisms  
- Reproducible experimental design  
- Visual interpretability of multi-agent interactions  

The primary objective is not maximum throughput, but **correctness, analytical clarity, and system robustness**.

## System Overview

The warehouse is modeled as a deterministic **2D grid environment** with static obstacles.

Robots operate as autonomous agents executing structured **pickup–delivery tasks** under:

- Discrete, time-stepped simulation  
- Centralized task allocation  
- Decentralized motion execution  
- Explicit congestion modeling  
- Deterministic conflict resolution  

Each robot moves exactly **one grid cell per timestep** and is governed by a finite state machine.

## Core Components
### Robot Model
- Finite State Machine: `IDLE → TO_PICKUP → TO_DROPOFF`
- Deterministic motion execution
- Path replanning capability
- Explicit idle state tracking

### Environment
- Grid-based maps loaded from `.txt` files  
- Static obstacles and constrained corridors  
- Deterministic spatial representation  
- Configurable warehouse layouts  

### Path Planning
- Breadth-First Search (BFS) for shortest-path guarantees  
- Optional A* implementation for heuristic comparison  
- Uniform-cost grid assumptions  
- Deterministic tie-breaking  

### Task Scheduling
- Centralized task dispatcher  
- FIFO or nearest-task allocation strategies  
- Controlled workload distribution  
- Deterministic task assignment logic  

### Collision Avoidance
- Reservation-based mechanism  
- Robots declare intended next cells  
- Priority-based deterministic conflict resolution  
- Prevention of head-on and swap conflicts  

### Deadlock Detection & Recovery
- Global progress monitoring  
- Deadlock detected when no agent advances within a defined horizon  
- Selective path replanning strategy  
- Recovery without stochastic intervention  

## Visualization
### 2D Visualization (Pygame)

Designed for debugging and analytical inspection:

- Color-coded robot identities  
- Planned vs executed trajectory visualization  
- Minimalist obstacle rendering  
- Low-overhead performance monitoring  

### 3D Visualization (Ursina)

Enhanced visualization layer for interpretability and presentation:

- Top-down camera configuration  
- Color-coded paths per robot  
- Dynamic path updates  
- Idle-state dimming  
- Lightweight HUD  

Control:
- `SPACE` → Pause / Resume simulation  

## Metrics & Evaluation

The simulation collects both per-agent and global metrics:

- Total steps taken (distance proxy)  
- Idle time accumulation  
- Number of completed tasks  
- Global simulation duration  

Results are exported as `.csv` files for:

- Post-processing  
- Visualization with Matplotlib / Pandas  
- Algorithmic comparison (BFS vs A*)  
- Scenario benchmarking  

## Research Focus

The framework enables controlled experimentation on:

- Congestion dynamics  
- Reservation-based coordination efficiency  
- Deterministic deadlock recovery  
- Path planning strategy comparison  
- Scalability under increasing agent density  

All experiments are fully reproducible under identical initial conditions.

## How to Cite

If you use this software in academic work, please cite:

Anastasija Temova,
A Deterministic Multi-Robot Warehouse Simulation with Collision and Deadlock Handling, 2026.
