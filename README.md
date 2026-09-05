<p align="center">
  <a href="https://github.com/ATemova/Robot-Warehouse-Simulator/actions/workflows/ci.yml">
    <img src="https://github.com/ATemova/Robot-Warehouse-Simulator/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <img src="https://img.shields.io/badge/tests-19%20passing-brightgreen?style=flat-square" />
  <img src="https://img.shields.io/badge/Python-3.9--3.13-blue?style=flat-square&logo=python" />
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" />
  <img src="https://img.shields.io/badge/planners-ours%20%7C%20PIBT%20%7C%20PIBT--det-33415c?style=flat-square" />
  <img src="https://img.shields.io/badge/runs-fully%20reproducible-brightgreen?style=flat-square" />
</p>

# 🤖 Multi-Robot Warehouse Coordination — a Reproducible Study

A deterministic, grid-based multi-robot warehouse simulator used to study
**what drives coordination overhead** in spatially constrained environments,
and **the reproducibility/throughput trade-off of tie-breaking** in
priority-based Multi-Agent Path Finding (MAPF).

The repository compares three planners in one simulator, on identical maps,
spawns, tasks, and seeds:

| Planner | What it is | Reproducible? |
|---|---|---|
| **ours** | reservation-based, static ID-priority, deadlock recovery | ✅ yes |
| **PIBT** | Priority Inheritance with Backtracking, *random* tie-break | ❌ no (unseeded) |
| **PIBT-det** | same PIBT with a *deterministic* (canonical) tie-break | ✅ yes |

Every run is reproducible from `(map, robots, seed)`, and every reported
number regenerates from the released seeds.

## Findings

This is a study, and its contributions are the findings — not a claim that any
one planner is best. Three hold up across the full sweep (see `experiments/`):

1. **Corridor constraint, not obstacle count, drives contention.** As layouts
   narrow (open → rack-grid → single-file aisles), mean wait rises 14 → 24 → 34
   (6-robot) and completion falls 30/30 → 29/30 → 22/30. What predicts overhead
   is the fraction of single-file (degree ≤ 2) cells and the loss of detours —
   not raw obstacle density (the dense map has fewer obstacles than a
   corridor-grid yet the highest overhead).

2. **Reproducibility is cheap — a bespoke reservation stack is not needed for
   it.** Under *unseeded* tie entropy (modelling real deployment), standard
   PIBT diverges on every scenario (0/30 reproducible), while a one-line
   deterministic tie-break makes PIBT fully reproducible (30/30) — at ~300×
   lower wait and higher completion than the reservation framework. The
   framework here is the *motivating baseline* that makes this point concrete.

3. **Deterministic tie-breaking is not free under congestion.** In a lifelong
   task regime (pool scaled to fleet), the deterministic tie-break costs PIBT a
   small but consistent, statistically significant throughput penalty vs. the
   random tie-break (~0.6–2.6%), growing with density and fleet size
   (dense-15: −2.44 tasks, t = −4.24, p < 0.001). Canonical ordering imposes a
   fixed spatial bias that produces recurring micro-jams; random breaking
   spreads the load. So reproducibility is free on completion/wait in light
   regimes, but carries a quantified throughput cost when heavily congested.

## Architecture

All three planners share one simulator: a graph model, BFS planner, and a
synchronous timestep loop. The reservation framework adds an ID-priority
resolver and deadlock recovery; the PIBT planners swap in priority-inheritance
with either a random or a canonical tie-break.

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "curve": "linear"}} }%%
flowchart TD
    T["Task Allocator<br/>nearest-task, lifelong or finite pool"]
    P["BFS Path Planner<br/>per-robot, canonical order"]
    C["Coordination layer<br/>reservation (ours) OR PIBT / PIBT-det"]
    D["Deadlock Detector and Recovery<br/>timeout, temp-block, idle-yield (ours)"]
    ENV["Simulator / Environment<br/>graph G=(V,E), synchronous timesteps"]
    M["Metrics and Trace<br/>W, Q, D, tie stats to CSV"]

    T -->|tasks| P
    P -->|paths| C
    C -->|approved moves| D
    D -->|execute| ENV
    ENV -->|goal reached| T
    ENV --> M

    classDef layer fill:#4c78c9,stroke:#dfe8fb,stroke-width:1px,color:#ffffff;
    classDef env fill:#3f9e6b,stroke:#dff0e6,stroke-width:1px,color:#ffffff;
    classDef out fill:#c9852f,stroke:#f7ecd8,stroke-width:1px,color:#ffffff;
    class T,P,C,D layer;
    class ENV env;
    class M out;
```

## What the system does

- **Environment** — 2D grid loaded from a `.txt` map; free cells and static
  obstacles.
- **Path planning** — Breadth-First Search with a fixed canonical neighbour
  order (up, right, down, left), giving a unique shortest path per (start, goal).
- **Task allocation** — centralized nearest-task dispatch. A finite pool
  (default) or a **lifelong** pool scaled to the fleet and replenished each step
  (`lifelong=True`), which sustains congestion for the tie-break study.
- **Planners** —
  - *ours:* reservation layer with static ID-priority; a deterministic fixpoint
    resolver prevents vertex, stationary-cell, and head-on-swap collisions;
    two-stage deadlock recovery (idle-yield + temporary cell blocking).
  - *PIBT / PIBT-det:* priority inheritance with backtracking; random vs.
    canonical tie-break among equal-distance candidate cells.

## Layouts

Three maps span a measured gradient of corridor constraint:

| Layout | Size | Obstacle | Mean degree | Single-file cells |
|---|---|---|---|---|
| `small`  | 26×20 | 23.1% | 3.67 | 1%  |
| `medium` | 30×19 | 37.5% | 3.28 | 6%  |
| `dense`  | 30×19 | 48.1% | 2.89 | 42% |

Long shelf racks separated by aisles, in the style of real warehouse floor
plans; layouts differ in rack density and aisle width.

## Repository layout

```
src/warehouse/   core package (grid, planning, reservation, PIBT, PIBT-det, recovery)
scripts/         experiment sweep, aggregation, figures, tie-break study
tests/           headless test suite (19 tests, no GUI deps)
maps/            warehouse layouts
paper/           LaTeX source
experiments/     generated metrics + findings
```

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"          # core has no third-party deps; dev adds pytest

# Single run with 2D visualization (pygame; needs the viz extra)
python -m warehouse --map maps/warehouse_medium.txt --robots 6

# Full sweep: 3 maps x {4,6} robots x 30 seeds, all three planners
python scripts/run_experiments.py --planners ours pibt pibt-det   # -> experiments/metrics.csv
python scripts/aggregate_results.py experiments/metrics.csv

# Reproducibility experiment (Finding 2): unseeded tie entropy
python scripts/reproducibility.py

# Tie-break trade-off search (Finding 3): does determinism ever hurt?
python scripts/adversarial_tiebreak.py --seeds 60 --repeats 15
```

On macOS use `python3 -m pip ...` if `pip` is not on your PATH.

## Tests

Headless, no GUI, no third-party dependencies; CI runs them on Python
3.9–3.13.

```bash
pip install -e ".[dev]"
pytest        # 19 tests: resolver safety, no-collision, determinism,
              # PIBT/PIBT-det, lifelong replenishment, reproducibility
```

## Reproducibility

Fully deterministic given `(map, robots, seed)`; the reservation framework and
PIBT-det additionally reproduce identical trajectories even under unseeded tie
entropy. The released seeds regenerate every table and figure. The repository
is public and runnable end to end.

## How to cite

```bibtex
@misc{temova2026warehouse,
  author = {Anastasija Temova},
  title  = {Multi-Robot Warehouse Coordination: Corridor Constraint and the
            Reproducibility/Throughput Trade-off of Tie-Breaking in MAPF},
  year   = {2026},
  url    = {https://github.com/ATemova/Robot-Warehouse-Simulator}
}
```

## License

MIT — see [`LICENSE`](LICENSE).