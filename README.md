<p align="center">
  <a href="https://github.com/ATemova/Robot-Warehouse-Simulator/actions/workflows/ci.yml">
    <img src="https://github.com/ATemova/Robot-Warehouse-Simulator/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <img src="https://img.shields.io/badge/tests-32%20passing-brightgreen?style=flat-square" />
  <img src="https://img.shields.io/badge/Python-3.9--3.13-blue?style=flat-square&logo=python" />
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" />
  <img src="https://img.shields.io/badge/planners-PIBT%20%7C%20PIBT--det%20%7C%20LaCAM%20%7C%20reservation-33415c?style=flat-square" />
  <img src="https://img.shields.io/badge/benchmarks-MovingAI%20supported-blue?style=flat-square" />
  <img src="https://img.shields.io/badge/runs-fully%20reproducible-brightgreen?style=flat-square" />
</p>

# 🤖 Multi-Robot Warehouse Coordination — a Reproducible Study

A deterministic, grid-based multi-robot warehouse simulator used to study
**what drives coordination overhead** in spatially constrained environments,
and **the reproducibility/throughput trade-off of tie-breaking** in
priority-based Multi-Agent Path Finding (MAPF).

It compares planners in one simulator, on identical maps, spawns, tasks, and
seeds:

| Planner | What it is | Reproducible? |
|---|---|---|
| **PIBT** | Priority Inheritance with Backtracking, *random* tie-break | ❌ no (unseeded) |
| **PIBT-det** | same PIBT with a *deterministic* (canonical) tie-break | ✅ yes |
| **reservation (ours)** | static ID-priority + deadlock recovery; slow, used as a fully reproducible reference | ✅ yes |
| **LaCAM / LaCAM-det** | validated LaCAM solver + lifelong wrapper (see caveat below) | ✅ / ❌ |

Every run is reproducible from `(map, robots, seed)`, and every reported
number regenerates from released seeds.

## Findings

This is a study; its contributions are the findings, not a claim that any one
planner is best.

1. **Corridor constraint, not obstacle count, drives contention.** As layouts
   narrow (open → rack-grid → single-file aisles), mean wait per robot rises
   14 → 24 → 34 (6-robot) and completion falls 30/30 → 29/30 → 22/30. What
   predicts overhead is the fraction of single-file (degree ≤ 2) cells and the
   loss of detours — not raw obstacle density.

2. **Reproducibility is cheap — a bespoke reservation stack is not needed for
   it.** Under *unseeded* tie entropy (modelling real deployment), standard
   PIBT diverges on every scenario (0/340 reproducible), while a one-line
   deterministic tie-break makes PIBT fully reproducible (340/340) at ~300×
   lower wait and higher completion than the reservation framework.

3. **Deterministic tie-breaking is not free under congestion.** In a lifelong
   regime (task pool scaled to the fleet) on warehouse-benchmark layouts at
   **20–160 robots**, the deterministic tie-break costs a consistent,
   statistically significant throughput penalty vs. random tie-breaking that
   **grows with fleet size and corridor constraint** (up to ≈ −7% on
   procedurally generated maps). It **holds and strengthens on the official
   MovingAI `warehouse-10-20-10-2-1` benchmark** (−3.5% to −9.8%, worse on
   15/15 seeds, p as low as 10⁻²⁶⁸; reproducibility 60/60 for PIBT-det vs 0/60
   for PIBT). Mechanism: canonical ordering imposes a fixed spatial bias that
   produces recurring micro-jams; random breaking disperses the load.

## Planners and the LaCAM caveat

The PIBT / PIBT-det comparison is the core result. The repository also
includes a **complete, validated LaCAM solver** (`src/warehouse/lacam.py`;
Okumura, AAAI 2023) — two-level search with lazy constraint addition, verified
on tight cyclic instances (ring rotations) that separate a correct
implementation from a degenerate PIBT loop.

> **Honest caveat.** In the lifelong *warehouse-throughput* regime studied
> here, LaCAM's high-level search rarely changes the per-step decision, so its
> behaviour coincides with PIBT's. The `lacam` / `lacam-det` planners run and
> are tested, but they do **not** provide an *independent* baseline in this
> regime, and this repository does **not** claim the tie-break effect
> "generalises to LaCAM." A genuinely distinct LaCAM comparison (bounded-horizon
> one-shot, or deeper search) remains future work.

## Architecture

All planners share one simulator: a graph model, BFS distance computation, a
task allocator (finite or lifelong pool), and a synchronous timestep loop.
They differ only in the coordination layer.

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "curve": "linear"}} }%%
flowchart TD
    T["Task Allocator<br/>nearest-task, finite or lifelong pool"]
    P["BFS Path Planner<br/>per-robot, canonical order"]
    C["Coordination layer<br/>PIBT / PIBT-det / LaCAM / reservation"]
    ENV["Simulator / Environment<br/>graph G=(V,E), synchronous timesteps"]
    M["Metrics and Trace<br/>W, Q, reproducibility, tie stats to CSV"]

    T -->|tasks| P
    P -->|paths| C
    C -->|approved moves| ENV
    ENV -->|goal reached| T
    ENV --> M

    classDef layer fill:#4c78c9,stroke:#dfe8fb,stroke-width:1px,color:#ffffff;
    classDef env fill:#3f9e6b,stroke:#dff0e6,stroke-width:1px,color:#ffffff;
    classDef out fill:#c9852f,stroke:#f7ecd8,stroke-width:1px,color:#ffffff;
    class T,P,C layer;
    class ENV env;
    class M out;
```

## Benchmarks

Two families of maps are supported:

- **Constraint-gradient layouts** (`maps/*.txt`) — small hand-designed maps
  isolating the structural driver of contention (Finding 1).
- **Warehouse-scale layouts** (`maps/bench/*.map`) in the standard
  **MovingAI/Stern** `.map` format, plus **`.scen` scenario support** for the
  official spawn/goal sets. Drop the official MovingAI `warehouse-*.map` and
  matching `.scen` (renamed to the map's base name) into `maps/bench/` and the
  pipeline runs on them directly.

## Repository layout

```
src/warehouse/   core package: grid (+ MovingAI .map), planning, reservation,
                 PIBT / PIBT-det, LaCAM solver (lacam.py) + lifelong wrapper,
                 scenario (.scen) loader, lifelong task model
scripts/         experiment sweeps, aggregation + significance, figures,
                 reproducibility + tie-break studies, benchmark-map generator
tests/           headless test suite (32 tests, no GUI deps)
maps/            hand-designed layouts; maps/bench/ for MovingAI-format maps
paper/           LaTeX source
experiments/     generated metrics + findings
```

## Quick start

```bash
python3 -m venv .venv311 && source .venv311/bin/activate
pip install -e ".[dev]"          # core has no third-party deps; dev adds pytest

# Single run with 2D visualization (needs the viz extra)
python -m warehouse --map maps/warehouse_medium.txt --robots 6

# Reproducibility experiment (Finding 2): unseeded tie entropy
python scripts/reproducibility.py

# Tie-break trade-off at scale (Finding 3), generated benchmark maps
python scripts/make_benchmark_maps.py
python scripts/scale_sweep.py \
    --maps warehouse-small warehouse-medium warehouse-tight \
    --fleets 20 40 60 80 100 --seeds 20 --repeats 12 \
    --repro-check --out experiments/scale_main.csv
python scripts/aggregate_tiebreak.py experiments/scale_main.csv

# Same study on an OFFICIAL MovingAI benchmark
#   put warehouse-10-20-10-2-1.map and .scen in maps/bench/ (matching names)
python scripts/scale_sweep.py --maps warehouse-10-20-10-2-1 \
    --fleets 40 80 120 160 --seeds 15 --repeats 10 \
    --scenario --repro-check --out experiments/official.csv
python scripts/aggregate_tiebreak.py experiments/official.csv

# Run the LaCAM family instead of PIBT (see caveat above)
python scripts/scale_sweep.py --maps warehouse-small --fleets 20 40 \
    --pair lacam --out experiments/lacam.csv
```

On macOS use `python3 -m pip ...` if `pip` is not on your PATH.

## Tests

Headless, no GUI, no third-party dependencies; CI runs them on Python
3.9–3.13.

```bash
pip install -e ".[dev]"
pytest        # 32 tests: resolver safety, no-collision, determinism,
              # PIBT / PIBT-det, lifelong replenishment, reproducibility,
              # benchmark .map + .scen loading, and the LaCAM solver
              # (incl. ring-rotation completeness) + lifelong wrapper
```

## Reproducibility

Fully deterministic given `(map, robots, seed)`; PIBT-det, the reservation
reference, and LaCAM-det additionally reproduce identical trajectories even
under unseeded tie entropy, whereas standard PIBT does not. Released seeds
regenerate every table and figure. The repository is public and runnable end
to end.

## How to cite

```bibtex
@misc{temova2026warehouse,
  author = {Anastasija Temova},
  title  = {Corridor Constraint and the Reproducibility/Throughput Trade-off
            of Tie-Breaking in Multi-Robot Path Finding},
  year   = {2026},
  url    = {https://github.com/ATemova/Robot-Warehouse-Simulator}
}
```

## License

MIT — see [`LICENSE`](LICENSE).