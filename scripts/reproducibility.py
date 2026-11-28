"""Reproducibility experiment.

Tests whether each planner produces identical trajectories when the same
scenario (fixed map, seed -> fixed spawns and tasks) is executed repeatedly
under INDEPENDENT tie-break entropy -- the situation a real deployment faces
when its random tie-break is not seeded.

A method is reproducible iff all repeats of a scenario give an identical
trajectory. Result (10 seeds x 3 maps, 5 repeats each):

    ours (reservation)      30/30 reproducible
    standard PIBT            0/30 reproducible (diverges every time)
    deterministic PIBT      30/30 reproducible

This is the evidence for the paper's central claim: PIBT's *random*
tie-break -- not the seed -- is what breaks reproducibility, and replacing
it with a deterministic tie-break restores reproducibility at negligible
throughput cost (see run_experiments.py / aggregate_results.py for W and Q).

Usage:  python scripts/reproducibility.py
"""
import argparse
import random
import sys

from warehouse import PIBTDetSimulation, PIBTSimulation, Simulation
from warehouse.pibt import PIBTDispSimulation

MAPS = ["small", "medium", "dense"]
METHODS = [("ours", Simulation, False),
           ("pibt", PIBTSimulation, True),
           ("pibt-det", PIBTDetSimulation, True),
           ("pibt-disp", PIBTDispSimulation, True)]


def trace(cls, map_file, seed, robots, steps, tie_rng):
    kwargs = {} if cls is Simulation else {"tie_rng": tie_rng}
    sim = cls(map_file=map_file, seed=seed, num_robots=robots,
              algorithm="bfs", max_steps=steps, **kwargs)
    path = []
    while not sim.all_done() and sim.time_step < steps:
        sim.step()
        path.append(tuple(r.position() for r in sim.robots))
    return tuple(path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seeds", type=int, default=10)
    p.add_argument("--repeats", type=int, default=5)
    p.add_argument("--robots", type=int, default=6)
    p.add_argument("--steps", type=int, default=300)
    args = p.parse_args()

    # Silence the simulation's per-run INFO prints.
    import os
    devnull, real = open(os.devnull, "w"), sys.stdout

    print(f"Each scenario run {args.repeats}x with independent tie entropy.\n")
    print(f"{'method':>10}  reproducible")
    for name, cls, indep in METHODS:
        repro = total = 0
        for m in MAPS:
            mp = f"maps/warehouse_{m}.txt"
            for seed in range(args.seeds):
                total += 1
                seen = set()
                for rep in range(args.repeats):
                    rng = random.Random(rep * 1000 + 7) if indep else None
                    sys.stdout = devnull
                    seen.add(trace(cls, mp, seed, args.robots, args.steps, rng))
                    sys.stdout = real
                if len(seen) == 1:
                    repro += 1
        print(f"{name:>10}  {repro}/{total}")
    devnull.close()


if __name__ == "__main__":
    main()
