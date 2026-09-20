"""Experiment sweep: seed x map x fleet x planner -> metrics CSV.

Deterministic and headless. This module holds the reusable logic; the
command-line entry point is scripts/run_experiments.py.
"""
import csv
import os
import sys
import time

from .lacam_sim import LaCAMDetSimulation, LaCAMSimulation
from .pibt import PIBTDetSimulation, PIBTDispSimulation, PIBTSimulation
from .simulation import Simulation

MAPS = [
    "maps/warehouse_small.txt",
    "maps/warehouse_medium.txt",
    "maps/warehouse_dense.txt",
]
FLEETS = [4, 6]
PLANNERS = {
    "ours": Simulation,
    "pibt": PIBTSimulation,
    "pibt-det": PIBTDetSimulation,
    "pibt-disp": PIBTDispSimulation,
    "lacam": LaCAMSimulation,
    "lacam-det": LaCAMDetSimulation,
}


def run_sweep(maps, fleets, seeds, algorithm, max_steps, out_path,
              planners=("ours",), quiet=True):
    """Run the full sweep and write a metrics CSV. Returns the row dicts."""
    if quiet:
        devnull = open(os.devnull, "w")
        real_stdout = sys.stdout

    rows = []
    total = len(planners) * len(maps) * len(fleets) * seeds
    done = 0
    t0 = time.time()

    for planner in planners:
        sim_cls = PLANNERS[planner]
        for map_file in maps:
            for fleet in fleets:
                for seed in range(seeds):
                    if quiet:
                        sys.stdout = devnull
                    sim = sim_cls(
                        map_file=map_file,
                        seed=seed,
                        num_robots=fleet,
                        algorithm=algorithm,
                        max_steps=max_steps,
                    )
                    while not sim.all_done() and sim.time_step < max_steps:
                        sim.step()
                    metrics = sim.collect_metrics()
                    if quiet:
                        sys.stdout = real_stdout

                    metrics["planner"] = planner
                    metrics["seed"] = seed
                    metrics["completed"] = int(sim.all_done())
                    rows.append(metrics)

                    done += 1
                    print(f"\r[{done:>3}/{total}] {planner:<4} "
                          f"{os.path.basename(map_file):<22} "
                          f"fleet={fleet} seed={seed:<2} "
                          f"tasks={metrics['tasks_completed']} "
                          f"W={metrics['mean_wait']:.1f}",
                          end="", flush=True)

    print(f"\nFinished {total} runs in {time.time() - t0:.1f}s")
    write_csv(rows, out_path)
    if quiet:
        devnull.close()
    return rows


def write_csv(rows, out_path):
    directory = os.path.dirname(out_path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    # Stable column order; rows may mix planners with different keys
    # (PIBT adds tie_*), so union all keys.
    preferred = ["planner", "map", "algorithm", "robots", "seed", "completed",
                 "tasks_completed", "time_steps", "steps",
                 "wait_time", "mean_wait", "max_robot_wait", "max_wait_share",
                 "idle_time", "deadlocks", "tie_timesteps", "tie_fraction"]
    all_keys = []
    for row in rows:
        for k in row:
            if k not in all_keys:
                all_keys.append(k)
    fields = [c for c in preferred if c in all_keys]
    fields += [c for c in all_keys if c not in fields]

    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, restval="")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out_path}")
