<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python" />
  <img src="https://img.shields.io/badge/Simulation-Deterministic-purple?style=flat-square" />
  <img src="https://img.shields.io/badge/Model-Multi--Agent-informational?style=flat-square" />
  <img src="https://img.shields.io/badge/Visualization-Trajectory--Based-darkgreen?style=flat-square" />
  <img src="https://img.shields.io/badge/Status-Research--Complete-brightgreen?style=flat-square" />
</p>

# 🤖 Deterministic Multi-Robot Warehouse Simulation

A deterministic, grid-based multi-robot warehouse simulation framework developed to study **coordination, collision avoidance, and deadlock handling** in spatially constrained environments.

This repository accompanies the research paper:

> **“A Deterministic Multi-Robot Warehouse Simulation with Collision and Deadlock Handling”**

and serves as a reproducible reference implementation of the described system.

## Motivation

Modern warehouse automation relies on fleets of autonomous mobile robots operating in shared environments with narrow corridors and high interaction density.

While many approaches prioritize optimization or learning-based coordination, **deterministic and explainable systems** remain essential in industrial and safety-critical settings.

This project emphasizes:

- Predictable agent behavior  
- Transparent coordination mechanisms  
- Reproducible experimentation  
- Visual interpretability of multi-robot interactions  

Rather than maximizing throughput, the framework prioritizes **clarity, robustness, and analytical value**.

## System Overview

The warehouse is modeled as a **two-dimensional grid** populated with static obstacles.

Robots act as autonomous agents executing **pickup–delivery tasks** under the following principles:

- Deterministic execution with synchronized time steps  
- Centralized task allocation  
- Decentralized motion execution  
- Explicit modeling of congestion and deadlocks  

Each robot is governed by a finite state machine and moves one grid cell per simulation step.

## Core Components

### Robot Model
- Finite State Machine (IDLE → TO_PICKUP → TO_DROPOFF)
- Discrete grid navigation
- Deterministic local path execution

### Environment
- Grid-based warehouse loaded from text maps
- Static obstacles and narrow corridors
- Fully deterministic spatial representation

### Path Planning
- Breadth-First Search (BFS)
- Guarantees shortest paths in uniform-cost grids
- Selected for interpretability and reproducibility

### Task Scheduling
- Centralized scheduler
- Assigns pending tasks to idle robots
- Enables controlled study of congestion patterns

### Collision Avoidance
- Reservation-based mechanism
- Robots declare intended next cells
- Conflicts resolved deterministically

### Deadlock Detection & Recovery
- Global progress monitoring
- Deadlock detected when no robot advances within a fixed horizon
- Recovery via selective path replanning

## Trajectory-Based Visualization

A research-oriented visualization layer is implemented using **Pygame**.

Design principles:

- Emphasis on trajectories over environment semantics  
- Reduced UI clutter  
- Support for qualitative coordination analysis  

Features:

- Unique color per robot  
- Dashed execution trajectories  
- Dashed planned paths  
- Sparse labeled waypoints  
- Minimalist obstacle rendering  

The visualization style aligns with multi-agent path planning and robotics simulation literature.

## Metrics & Data Collection

During execution, the simulation collects quantitative metrics per robot, including:

- Total distance traveled  
- Idle time  
- Number of completed tasks  
- Global simulation duration  

Metrics can be exported to CSV for:

- Post-hoc analysis  
- Visualization with Matplotlib  
- Scenario comparison and benchmarking  

## How to Cite

If you use this software in academic work, please cite:

Anastasija Temova,
A Deterministic Multi-Robot Warehouse Simulation with Collision and Deadlock Handling, 2026.
