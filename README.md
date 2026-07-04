<p align="center">
  <img src="https://github.com/ATemova/Robot-Warehouse-Simulator/actions/workflows/ci.yml/badge.svg" />
  <img src="https://img.shields.io/badge/version-1.0.0-blue?style=flat-square" />
  <img src="https://img.shields.io/badge/tests-13%20passing-brightgreen?style=flat-square" />
  <img src="https://img.shields.io/badge/Python-3.9--3.13-blue?style=flat-square&logo=python" />
  <img src="https://img.shields.io/badge/Simulation-Deterministic-purple?style=flat-square" />
  <img src="https://img.shields.io/badge/Coordination-Reservation%20Based-darkblue?style=flat-square" />
  <img src="https://img.shields.io/badge/Baseline-PIBT-teal?style=flat-square" />
  <img src="https://img.shields.io/badge/Reproducibility-Bitwise-brightgreen?style=flat-square" />
</p>

# 🤖 Deterministic Multi-Robot Warehouse Coordination

A deterministic, grid-based multi-robot warehouse simulator for studying
**coordination, collision avoidance, congestion dynamics, and deadlock
recovery** in spatially constrained environments.

This repository is the reference implementation for the paper:

> **Deterministic Multi-Robot Warehouse Coordination Using
> Reservation-Based Collision Avoidance and Deadlock Recovery**

Every coordination decision is a stateless function of agent ID and
observable state, so runs are **bitwise-reproducible** from their seed —
the same trajectories and metrics every time.

## What the system does

- **Environment** — 2D grid loaded from a `.txt` map; free cells and
  static obstacles.
- **Path planning** — Breadth-First Search with a fixed canonical
  neighbour order (up, right, down, left), giving a unique shortest path
  per (start, goal). A* is available for comparison.
- **Task allocation** — centralized nearest-task dispatch over a finite
  pickup–delivery pool.
- **Collision avoidance** — reservation layer with static ID-based
  priority. A deterministic fixpoint resolver prevents vertex conflicts,
  moves into cells held by stationary robots, and head-on swaps, while
  letting chains of followers advance in a single step.
- **Deadlock detection** — O(1)-per-timestep progress timeout.
- **Deadlock recovery** — two stages: (1) idle robots parked on a cell a
  blocked robot needs yield to a free neighbour; (2) remaining blocked
  robots replan with their contested cell temporarily marked as an
  obstacle (descending ID order; symmetric swaps broken by diverting the
  lower-ID robot).
- **PIBT baseline** — Priority Inheritance with Backtracking re-implemented
  in the same simulator, on identical spawns/tasks/seeds, for comparison.

## Layouts

Three maps span a gradient of corridor constraint (measured):

| Layout | Size | Obstacle | Mean degree | Single-file cells |
|---|---|---|---|---|
| `small`  | 26×20 | 23.1% | 3.67 | 1%  |
| `medium` | 30×19 | 37.5% | 3.28 | 6%  |
| `dense`  | 30×19 | 48.1% | 2.89 | 42% |

Long shelf racks separated by aisles, in the style of real warehouse
floor plans; layouts differ in rack density and aisle width.

## Quick start

```bash
pip install -e ".[viz]"          # install the package + visualization deps

# Single run with 2D visualization (pygame)
python -m warehouse --map maps/warehouse_medium.txt --robots 6

# Headless run, save per-run metrics
python -m warehouse --map maps/warehouse_dense.txt --no-render --output results/run.csv

# Full experiment sweep: 3 maps × {4,6} robots × 30 seeds, both planners
python scripts/run_experiments.py --planners ours pibt   # -> experiments/metrics.csv

# Aggregate: per-config mean/std/median/IQR/CV + Ours-vs-PIBT comparison
python scripts/aggregate_results.py experiments/metrics.csv

# Regenerate all paper figures from the maps and CSV
python scripts/make_figures.py                           # -> images/
```

## Layout

```
src/warehouse/   core package (grid, planning, reservation, PIBT, recovery)
scripts/         experiment sweep, aggregation, figures
tests/           headless test suite (13 tests, no GUI deps)
maps/            warehouse layouts
paper/           LaTeX source (references ../images)
experiments/     generated metrics CSVs
```

## Tests

The headless test suite (no GUI, no third-party deps) covers the resolver
safety cases, no-collision and determinism guarantees, the PIBT baseline,
and the experiment harness. CI runs it on Python 3.9–3.13.

```bash
pip install -e ".[dev]"
pytest
```

Controls in the 3D view (`--three-d`, ursina): `SPACE` to pause/resume.

## Metrics

Per run: total moves `T`, mean wait per robot `W`, tasks completed `Q`,
deadlock events `D`, single-robot wait share, and (PIBT only) the
tie-break fraction. All exported to CSV for aggregation.

## Findings (180 runs per planner)

- **Corridor constraint, not obstacle count, drives contention.** Mean
  wait (6-robot) rises from ~14 (open) to ~24 (medium) to ~34 (dense),
  tracking the fraction of single-file aisle cells.
- **Overhead is bimodal** (CV ≈ 0.8–1.5): most runs finish quickly, a
  minority stall — driven by spawn position relative to constrained cells.
- **Recovery resolves most deadlocks** (358 events; 165/180 runs
  complete). The residual failure mode is an idle robot parked on a cell
  another robot needs, with no free neighbour to yield to.
- **Determinism has a real throughput cost.** PIBT's adaptive pushing
  waits ≈ 0 and completes every run; this framework trades that
  throughput for bitwise reproducibility and auditability. PIBT's random
  tie-breaking fires in 44–54% of timesteps on the constrained layouts,
  so its trajectories are not reproducible.

## Reproducibility

Fully deterministic given `(map, robots, seed)`. The released seeds
regenerate every table and figure in the paper.

## How to cite

```
Anastasija Temova, "Deterministic Multi-Robot Warehouse Coordination
Using Reservation-Based Collision Avoidance and Deadlock Recovery," 2026.
```

## License

See `LICENSE`.
