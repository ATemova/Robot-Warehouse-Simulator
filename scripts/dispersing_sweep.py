"""Load-dispersing tie-break sweep (Finding 4).

For each (map, fleet size, seed) it runs PIBT-det and PIBT-disp once each in
the lifelong regime, on exactly the scenarios used by scale_sweep.py, and
records their throughput and whether PIBT-disp is reproducible. Random PIBT
is not re-run here: join this CSV with the scale_sweep.py CSV on
(map, robots, seed) to compare against the random tie-break mean. q_det must
match the scale_sweep.py value for the same row, which checks that both
sweeps ran the same scenarios.

Usage:
    python scripts/dispersing_sweep.py \
        --maps warehouse-small warehouse-medium warehouse-tight \
        --fleets 20 40 60 80 100 --seeds 20 --repro-check \
        --out experiments/disp_main.csv
    python scripts/dispersing_sweep.py --maps warehouse-10-20-10-2-1 \
        --fleets 40 80 120 160 --seeds 15 --scenario --repro-check \
        --out experiments/disp_official.csv
"""
import argparse
import csv
import os
import sys
import time

from scale_sweep import _trace, throughput

from warehouse import PIBTDetSimulation
from warehouse.pibt import PIBTDispSimulation


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--maps", nargs="+", required=True)
    p.add_argument("--fleets", type=int, nargs="+", required=True)
    p.add_argument("--seeds", type=int, default=20)
    p.add_argument("--steps", type=int, default=256)
    p.add_argument("--repro-check", action="store_true",
                   help="also check PIBT-disp under two different tie streams")
    p.add_argument("--scenario", action="store_true",
                   help="use official maps/bench/<map>.scen for spawns/goals")
    p.add_argument("--out", default="experiments/disp.csv")
    args = p.parse_args()

    import random
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    devnull, real = open(os.devnull, "w"), sys.stdout
    rows, done, t0 = [], 0, time.time()
    total = len(args.maps) * len(args.fleets) * args.seeds

    for m in args.maps:
        mapf = f"maps/bench/{m}.map"
        scen = f"maps/bench/{m}.scen" if args.scenario else None
        for n in args.fleets:
            for seed in range(args.seeds):
                sys.stdout = devnull
                row = {
                    "map": m, "robots": n, "seed": seed,
                    "q_det": throughput(PIBTDetSimulation, mapf, seed, n,
                                        args.steps, None, scenario=scen),
                    "q_disp": throughput(PIBTDispSimulation, mapf, seed, n,
                                         args.steps, None, scenario=scen),
                }
                if args.repro_check:
                    a = _trace(PIBTDispSimulation, mapf, seed, n, args.steps,
                               random.Random(1), scen)
                    b = _trace(PIBTDispSimulation, mapf, seed, n, args.steps,
                               random.Random(2), scen)
                    row["disp_reproducible"] = int(a == b)
                sys.stdout = real
                rows.append(row)
                done += 1
                el = time.time() - t0
                print(f"\r[{done}/{total}] {m} n={n} seed={seed} "
                      f"elapsed {el:.0f}s eta {el / done * (total - done):.0f}s",
                      end="", file=sys.stderr, flush=True)

    print(file=sys.stderr)
    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
