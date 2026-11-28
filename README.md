<p align="center">
  <a href="https://github.com/ATemova/Robot-Warehouse-Simulator/actions/workflows/ci.yml">
    <img src="https://github.com/ATemova/Robot-Warehouse-Simulator/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <img src="https://img.shields.io/badge/version-2.0.0-8957e5?style=flat-square" alt="Version 2.0.0" />
  <img src="https://img.shields.io/badge/tests-35%20passing-0d9488?style=flat-square" alt="35 tests passing" />
  <img src="https://img.shields.io/badge/Python-3.10--3.13-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10-3.13" />
  <a href="https://github.com/astral-sh/ruff">
    <img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json&style=flat-square" alt="Ruff" />
  </a>
  <img src="https://img.shields.io/badge/license-MIT-64748b?style=flat-square" alt="MIT license" />
  <img src="https://img.shields.io/badge/benchmarks-MovingAI-c2410c?style=flat-square" alt="MovingAI benchmarks" />
</p>

# Corridor Constraint and the Reproducibility–Throughput Trade-off of Tie-Breaking in Multi-Robot Path Finding

A deterministic, grid-based warehouse simulator for studying two questions in
priority-based Multi-Agent Path Finding (MAPF): **what drives coordination
overhead** as layouts become constrained, and **what run-to-run
reproducibility costs in throughput**. Every planner runs in the same simulator
on identical maps, spawns, tasks and seeds. The simulator, maps, seeds and
analysis scripts are public; the commands under [Quick start](#quick-start)
regenerate Findings 1–3. Full methodology is in the paper (`paper/`).

<p align="center">
  <img src="images/readme_simulation.png" width="100%"
       alt="Live simulator frames on the small, medium and dense layouts, with every robot carrying a task" />
</p>
<p align="center"><sub>
  Live simulator frames on the three constraint-gradient layouts (reservation
  baseline, lifelong regime). Circles are robots with their current routes;
  <b>P</b>/<b>D</b> mark pickup and dropoff points. Regenerate with
  <code>python scripts/make_readme_figure.py</code>.
</sub></p>

## Key results

| # | Finding | Result |
|---|---|---|
| 1 | **Corridor constraint, not obstacle count, drives contention.** | Mean wait per robot is 12.5 → 12.0 → 48.0 steps as single-file cells rise 1% → 5% → 41%, although the obstacle share already grows from 22.7% to 36.1% between the first two layouts. |
| 2 | **Reproducibility is cheap.** | Under unseeded tie-break entropy, standard PIBT reproduces 0/340 scenarios; a deterministic tie-break (PIBT-det) reproduces 340/340, at two orders of magnitude lower wait than the reservation baseline. |
| 3 | **Canonical determinism costs throughput.** | −1.7% to −7.2% versus random tie-breaking on generated warehouse benchmarks (20–160 robots), and −3.5% to −9.8% on the official MovingAI `warehouse-10-20-10-2-1` map, worse on every seed. |
| 4 | **A load-dispersing tie-break recovers it.** | PIBT-disp gains +2.6% to +7.1% over PIBT-det and matches random PIBT (−0.7% to +1.3%) while remaining bitwise reproducible. |

Finding 1 uses the reservation baseline with 6 robots over 30 seeds per layout
(finite regime). Findings 3–4 use the lifelong regime, where every robot always
has a task.

## Planners

| Planner | CLI name | Tie-break | Reproducible |
|---|---|---|---|
| Reservation baseline | `ours` | Robot ID order | Yes |
| PIBT | `pibt` | Random | No |
| PIBT-det | `pibt-det` | Canonical cell order | Yes |
| PIBT-disp | `pibt-disp` | Hash of (agent, goal, cell) | Yes |
| LaCAM | `lacam` | Random | No |
| LaCAM-det | `lacam-det` | Canonical cell order | Yes |

PIBT is Priority Inheritance with Backtracking; LaCAM is a lazy-constraint
search over PIBT configurations. The reservation baseline plans BFS paths,
resolves conflicts by lowest robot ID, and recovers from deadlocks after a
timeout. The canonical cell order is up, right, down, left. *Reproducible* means repeated runs of a scenario produce identical trajectories
even when the tie-break random stream is not fixed, which is the test used in
the paper.

**Note on LaCAM.** The implementation is complete and validated on
ring-rotation instances that require all agents to move together. In the
lifelong warehouse regime, however, its high-level search rarely triggers, so it
behaves like PIBT; it is therefore not reported as an independent baseline.

## Layouts

| Layout | Size | Obstacles | Mean degree | Single-file cells | Structure |
|---|---|---|---|---|---|
| Small | 26&nbsp;×&nbsp;20 | 22.7% | 3.67 | 1% | Scattered racks, wide aisles |
| Medium | 30&nbsp;×&nbsp;19 | 36.1% | 3.29 | 5% | Staggered rack rows, width-2 aisles |
| Dense | 30&nbsp;×&nbsp;19 | 50.9% | 2.78 | 41% | Vertical stacks, width-1 aisles, central cross-corridor |

A cell is *single-file* when it has at most two free neighbours. These three
hand-designed maps (`maps/*.txt`) form the constraint gradient for Finding 1.
The scale studies use warehouse maps in the standard MovingAI/Stern format
(`maps/bench/`): generated `small` 48 × 32, `medium` 80 × 48, `large` 120 × 72
and single-file `tight` 80 × 48, plus the official MovingAI
`warehouse-10-20-10-2-1` (161 × 63) with its `.scen` scenarios.

## Architecture

Every planner runs on the same simulator core. Task allocation, path planning
and the timestep update are shared code; only the coordination layer (dashed)
is swapped between experiments. Any difference in the results therefore comes
from coordination alone.

```mermaid
flowchart TB
    IN[/"Map and scenario<br/>.txt · .map · .scen"/]

    subgraph CORE["Shared simulator core"]
        direction LR
        ALLOC["Task<br/>allocator"] -->|tasks| PLAN["BFS path<br/>planner"]
        PLAN -->|paths| COORD["Coordination<br/>layer"]
        COORD -->|moves| STEP["Timestep<br/>update"]
        STEP -->|goal reached| ALLOC
    end

    IN --> CORE
    CORE --> OUT[/"Metrics CSV<br/>wait · throughput · deadlocks"/]
    CORE -.-> VIZ[/"2D / 3D renderer"/]

    classDef swap stroke-width:2px,stroke-dasharray:5 3;
    class COORD swap;
```

| Component | Module | Responsibility |
|---|---|---|
| Grid and scenario loader | `grid.py`, `scenario.py` | Parses the hand-designed `.txt` layouts and MovingAI `.map` / `.scen` files into an occupancy graph |
| Task allocator | `scheduler.py` | Gives each idle robot its nearest open task by BFS distance; ties go to the lower robot ID, then the earlier task. Supports a finite or a lifelong task pool |
| Path planner | `pathfinding.py` | Single-agent BFS shortest paths, expanding neighbours in canonical order |
| Coordination layer | `simulation.py`, `pibt.py`, `lacam_sim.py` | Turns proposed moves into a collision-free joint step: the reservation baseline (with deadlock recovery), PIBT, PIBT-det, PIBT-disp, or LaCAM |
| Timestep update | `simulation.py` | Moves all robots synchronously, records pickups and deliveries, and passes new tasks back to the allocator |
| Experiment runner | `experiments.py`, `scripts/` | Runs each seed × map × fleet × planner combination and writes per-run metrics to `experiments/*.csv` |
| Renderers | `renderer.py`, `renderer3d.py` | Optional pygame 2D and Ursina 3D views; tests and experiments run without them |


## Repository layout

```
src/warehouse/   simulator, grid (+ MovingAI .map), BFS planning, reservation
                 baseline, PIBT / PIBT-det / PIBT-disp, LaCAM, scenario (.scen)
                 loader, lifelong task model, 2D renderer
scripts/         experiment sweeps, aggregation and significance tests,
                 figures, reproducibility and tie-break studies
tests/           headless test suite (35 tests)
maps/            constraint-gradient layouts; maps/bench/ MovingAI-format maps
images/          generated figures
experiments/     generated metrics
paper/           LaTeX source
```

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,viz]"     # viz = pygame + matplotlib (window and figures)

# Interactive 2D simulation
python -m warehouse --map maps/warehouse_dense.txt --robots 12

# Finding 1: constraint-gradient experiments and figures (experiments/, images/)
python scripts/run_experiments.py --planners ours pibt pibt-det
python scripts/aggregate_results.py experiments/metrics.csv --csv experiments/summary.csv
python scripts/make_figures.py
python scripts/make_readme_figure.py

# Finding 2: reproducibility under unseeded tie-break entropy
python scripts/reproducibility.py

# Finding 3: canonical vs. random tie-breaking at scale
python scripts/scale_sweep.py \
    --maps warehouse-small warehouse-medium warehouse-tight \
    --fleets 20 40 60 80 100 --seeds 20 --repeats 12 \
    --repro-check --out experiments/scale.csv
python scripts/aggregate_tiebreak.py experiments/scale.csv

# Finding 3 on the official MovingAI benchmark
python scripts/scale_sweep.py --maps warehouse-10-20-10-2-1 \
    --fleets 40 80 120 160 --seeds 15 --repeats 10 \
    --scenario --repro-check --out experiments/official.csv
python scripts/aggregate_tiebreak.py experiments/official.csv
```

The benchmark maps in `maps/bench/` are included; `python
scripts/make_benchmark_maps.py` regenerates the generated ones. On macOS, use
`python3 -m pip` if `pip` is not on your `PATH`.

## Tests

```bash
pytest        # 35 tests, headless; CI runs them on Python 3.10–3.13
```

## How to cite

```bibtex
@misc{temova2026warehouse,
  author = {Anastasija Temova},
  title  = {Corridor Constraint and the Reproducibility--Throughput Trade-off
            of Tie-Breaking in Multi-Robot Path Finding},
  year   = {2026},
  url    = {https://github.com/ATemova/Robot-Warehouse-Simulator}
}
```

## License

MIT. See [`LICENSE`](LICENSE).
