"""Scale-sweep harness for the tie-break study.

For each (map, fleet size, seed) it runs PIBT-det once and PIBT with R
independent random tie-break streams, all in the LIFELONG regime (task pool
scaled to the fleet, replenished every step). It records, per scenario:
det throughput, each random throughput (and their mean/std), and a
reproducibility flag (whether repeated det runs are identical). Output is a
tidy CSV that aggregate_tiebreak.py turns into tables + significance tests.

This is the heavy experiment -- run it on real hardware; large fleets on the
large map take minutes per configuration. Progress prints to stderr so the
CSV on stdout/‐-out stays clean.

Usage (start small, then scale up):
    python scripts/scale_sweep.py --maps warehouse-small --fleets 20 40 \
        --seeds 5 --repeats 5 --out experiments/scale_pilot.csv
    python scripts/scale_sweep.py --out experiments/scale_full.csv   # full defaults
"""
import argparse
import csv
import os
import random
import statistics as st
import sys
import time

from warehouse import (PIBTSimulation, PIBTDetSimulation,
                       LaCAMSimulation, LaCAMDetSimulation)

DEFAULT_MAPS = ["warehouse-small", "warehouse-medium",
                "warehouse-large", "warehouse-tight"]
DEFAULT_FLEETS = [20, 40, 60, 80, 100]


def throughput(cls, map_file, seed, n, steps, tie_rng, scenario=None):
    kwargs = {"tie_rng": tie_rng} if tie_rng is not None else {}
    if scenario:
        kwargs["scenario"] = scenario
    sim = cls(map_file=map_file, seed=seed, num_robots=n, algorithm="bfs",
              max_steps=steps, lifelong=True, tasks_per_robot=1, **kwargs)
    while sim.time_step < steps:
        sim.step()
    return sim.collect_metrics()["tasks_completed"]


def det_reproducible(map_file, seed, n, steps, scenario=None):
    # Two det runs with different tie-RNG state must match (det ignores it).
    a = _trace(PIBTDetSimulation, map_file, seed, n, steps, random.Random(1), scenario)
    b = _trace(PIBTDetSimulation, map_file, seed, n, steps, random.Random(2), scenario)
    return a == b


def rand_reproducible(map_file, seed, n, steps, scenario=None):
    a = _trace(PIBTSimulation, map_file, seed, n, steps, random.Random(1), scenario)
    b = _trace(PIBTSimulation, map_file, seed, n, steps, random.Random(2), scenario)
    return a == b


def _trace(cls, map_file, seed, n, steps, tie_rng, scenario=None):
    kw = {"scenario": scenario} if scenario else {}
    sim = cls(map_file=map_file, seed=seed, num_robots=n, algorithm="bfs",
              max_steps=steps, lifelong=True, tasks_per_robot=1,
              tie_rng=tie_rng, **kw)
    path = []
    while sim.time_step < steps:
        sim.step()
        path.append(tuple(r.position() for r in sim.robots))
    return tuple(path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--maps", nargs="+", default=DEFAULT_MAPS)
    p.add_argument("--fleets", type=int, nargs="+", default=DEFAULT_FLEETS)
    p.add_argument("--seeds", type=int, default=15)
    p.add_argument("--repeats", type=int, default=12,
                   help="random tie-break draws per scenario")
    p.add_argument("--steps", type=int, default=256)
    p.add_argument("--repro-check", action="store_true",
                   help="also record reproducibility flags (slower)")
    p.add_argument("--scenario", action="store_true",
                   help="use official maps/bench/<map>.scen for spawns/goals")
    p.add_argument("--pair", choices=["pibt", "lacam"], default="pibt",
                   help="planner family: pibt (default) or lacam")
    p.add_argument("--out", default="experiments/scale.csv")
    args = p.parse_args()

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    DET = {"pibt": PIBTDetSimulation, "lacam": LaCAMDetSimulation}[args.pair]
    RND = {"pibt": PIBTSimulation, "lacam": LaCAMSimulation}[args.pair]
    devnull, real = open(os.devnull, "w"), sys.stdout

    rows = []
    total = len(args.maps) * len(args.fleets) * args.seeds
    done, t0 = 0, time.time()

    for m in args.maps:
        mapf = f"maps/bench/{m}.map"
        scen = f"maps/bench/{m}.scen" if args.scenario else None
        for n in args.fleets:
            for seed in range(args.seeds):
                sys.stdout = devnull
                q_det = throughput(DET, mapf, seed, n,
                                   args.steps, None, scenario=scen)
                q_rand = [throughput(RND, mapf, seed, n, args.steps,
                                     random.Random(1000 * r + seed),
                                     scenario=scen)
                          for r in range(args.repeats)]
                row = {
                    "map": m, "robots": n, "seed": seed,
                    "q_det": q_det,
                    "q_rand_mean": round(st.mean(q_rand), 3),
                    "q_rand_std": round(st.pstdev(q_rand), 3),
                    "q_rand_min": min(q_rand), "q_rand_max": max(q_rand),
                    "adv_pct": round(100 * (q_det - st.mean(q_rand)) /
                                     st.mean(q_rand), 3) if st.mean(q_rand) else 0,
                }
                if args.repro_check:
                    row["det_reproducible"] = int(
                        det_reproducible(mapf, seed, n, args.steps, scen))
                    row["rand_reproducible"] = int(
                        rand_reproducible(mapf, seed, n, args.steps, scen))
                sys.stdout = real
                rows.append(row)
                done += 1
                el = time.time() - t0
                eta = el / done * (total - done)
                print(f"\r[{done}/{total}] {m} n={n} seed={seed} "
                      f"adv={row['adv_pct']:+.1f}%  elapsed {el:.0f}s "
                      f"eta {eta:.0f}s", end="", file=sys.stderr, flush=True)

    print(file=sys.stderr)
    fields = list(rows[0].keys())
    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()