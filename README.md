<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue" />
  <img src="https://img.shields.io/badge/simulation-deterministic-purple" />
  <img src="https://img.shields.io/badge/model-multi--agent-informational" />
  <img src="https://img.shields.io/badge/visualization-trajectory--based-success" />
  <img src="https://img.shields.io/badge/status-research--complete-brightgreen" />
  <img src="https://img.shields.io/badge/license-MIT-orange" />
</p>

# 🤖 Deterministic Multi-Robot Warehouse Simulation

This repository contains a **deterministic, grid-based multi-robot warehouse simulation framework** developed to study **coordination, collision avoidance, and deadlock handling** in constrained environments.

The project accompanies the paper:

> **“A Deterministic Multi-Robot Warehouse Simulation with Collision and Deadlock Handling”**

and serves as a **reproducible reference implementation** for the system described therein.

## Motivation

Modern warehouse automation increasingly relies on fleets of autonomous mobile robots operating in shared and spatially constrained environments.  
While many approaches emphasize optimality or learning-based coordination, **deterministic and explainable systems** remain essential in industrial and safety-critical settings.

This project focuses on:
- predictable agent behavior
- transparent coordination mechanisms
- reproducible experimentation
- visual interpretability of multi-robot interactions

Rather than maximizing performance, the framework prioritizes **clarity, robustness, and analytical value**.

## System Overview

The simulation models a warehouse as a **two-dimensional grid** populated with static obstacles.  
Robots operate as autonomous agents that execute **pickup–delivery tasks** while sharing narrow corridors and intersections.

Core characteristics:

- **Deterministic execution** with synchronized time steps
- **Centralized task allocation**
- **Decentralized robot motion**
- Explicit modeling of congestion and deadlocks

Robots are governed by finite state machines and move one grid cell per simulation step, ensuring predictable and analyzable behavior.

## Core Components

### Robot Model
- Finite State Machine (IDLE → TO\_PICKUP → TO\_DROPOFF)
- Discrete grid navigation
- Local path execution with global coordination constraints

### Environment
- Grid-based warehouse loaded from text maps
- Static obstacles and narrow corridors
- Deterministic spatial representation

### Path Planning
- Breadth-First Search (BFS)
- Guarantees shortest paths in uniform-cost grids
- Chosen for simplicity, determinism, and interpretability

### Task Scheduling
- Centralized scheduler
- Assigns pending tasks to idle robots
- Enables controlled study of coordination and congestion

### Collision Avoidance
- Reservation-based mechanism
- Robots declare intended next cells
- Conflicting moves are resolved deterministically

### Deadlock Detection & Recovery
- Global progress monitoring
- Deadlock detected when no robot advances for a fixed horizon
- Recovery via selective path replanning

## Trajectory-Based Visualization

The framework includes a **research-oriented visualization** implemented in Pygame.

Visualization design principles:
- Emphasize **trajectories over environment semantics**
- Reduce UI clutter
- Support qualitative analysis of coordination patterns

Features:
- Unique color per robot
- Dashed execution trajectories
- Dashed planned paths
- Sparse labeled waypoints
- Minimalist obstacle rendering

This style is inspired by **multi-agent path planning and robotics simulation literature**, and is suitable for inclusion in academic figures.

## Metrics & Data Collection

During execution, the simulation collects quantitative metrics per robot, including:

- total distance traveled
- idle time
- number of completed tasks
- global simulation duration

Metrics can be exported to CSV for:
- post-hoc analysis
- plotting with Matplotlib
- comparison across scenarios

## Running the Simulation

### 1. Create and activate a virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
```

# 2. Install dependencies
```bash
pip install pygame
```

# 3. Run simulation
```bash
python main.py
```

## How to Cite

If you use this software in academic work, please cite:

Anastasija Temova,  
*A Deterministic Multi-Robot Warehouse Simulation with Collision and Deadlock Handling*, 2026.