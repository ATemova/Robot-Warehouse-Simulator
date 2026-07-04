"""Experiment harness: full seed x map x fleet sweep -> metrics CSV.

Reproduces the paper's experimental design deterministically:
  3 maps  x  {4, 6} robots  x  30 seeds (0..29)  =  180 runs.

Every run is headless and seeded, so the resulting CSV is fully
reproducible. Aggregate statistics are computed by aggregate_results.py.

Output goes to experiments/ so it never touches a hand-made results/
folder.

Usage:
    python run_experiments.py                          # -> experiments/metrics.csv
    python run_experiments.py --seeds 10 --out experiments/pilot.csv
"""
import argparse
import os
import sys
import time

from simulation import Simulation
from pibt import PIBTSimulation

MAPS = [
    "maps/warehouse_small.txt",
    "maps/warehouse_medium.txt",
    "maps/warehouse_dense.txt",
]
FLEETS = [4, 6]
PLANNERS = {"ours": Simulation, "pibt": PIBTSimulation}


def run_sweep(maps, fleets, seeds, algorithm, max_steps, out_path,
              planners=("ours",), quiet=True):
    # Silence the per-step INFO/WARN prints from the simulation core.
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
    _write_csv(rows, out_path)
    if quiet:
        devnull.close()
    return rows


def _write_csv(rows, out_path):
    import csv
    directory = os.path.dirname(out_path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    # Stable column order: identifiers first, then metrics. rows may mix
    # planners with different keys (PIBT adds tie_* ), so union all keys.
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


def main():
    p = argparse.ArgumentParser(description="Deterministic experiment sweep")
    p.add_argument("--seeds", type=int, default=30,
                   help="Number of seeds per configuration (0..seeds-1)")
    p.add_argument("--algo", default="bfs", choices=["bfs", "astar"])
    p.add_argument("--steps", type=int, default=300,
                   help="Per-run horizon (paper uses 300)")
    p.add_argument("--fleets", type=int, nargs="+", default=FLEETS)
    p.add_argument("--planners", nargs="+", default=["ours", "pibt"],
                   choices=list(PLANNERS.keys()),
                   help="Which planners to run (default: both)")
    p.add_argument("--out", default="experiments/metrics.csv")
    args = p.parse_args()

    run_sweep(MAPS, args.fleets, args.seeds, args.algo, args.steps, args.out,
              planners=args.planners)


if __name__ == "__main__":
    main()