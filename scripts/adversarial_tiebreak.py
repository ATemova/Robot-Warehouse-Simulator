"""Experiment: does deterministic tie-breaking ever hurt PIBT?

For each scenario (map, seed, fleet) we compare, on the SAME spawns/tasks:
  * det-PIBT   -- one fixed canonical tie-break,
  * rand-PIBT  -- R independent random tie-break draws.

We classify each scenario by completion (all tasks done within horizon):

  det_only   : det completes, every random draw fails      (det HELPS)
  rand_helps : det fails, at least one random draw completes(det HURTS)  <-- target
  rand_better: det fails, MAJORITY of random draws complete (det clearly worse)
  agree_ok   : det completes and random usually completes
  agree_bad  : det fails and random usually fails (hard scenario for both)

If `rand_helps`/`rand_better` are non-empty, deterministic tie-breaking has a
real cost -- a tradeoff finding. If they are essentially empty across a wide
search, determinism is "robustly free" -- the stronger version of Finding 2.

Usage:
    python scripts/adversarial_tiebreak.py --seeds 60 --repeats 15
"""
import argparse
import os
import random
import sys
from collections import Counter

from warehouse import PIBTSimulation, PIBTDetSimulation

MAPS = ["small", "medium", "dense"]


def completes(cls, map_file, seed, robots, steps, tie_rng):
    kwargs = {"tie_rng": tie_rng} if tie_rng is not None else {}
    sim = cls(map_file=map_file, seed=seed, num_robots=robots,
              algorithm="bfs", max_steps=steps, **kwargs)
    while not sim.all_done() and sim.time_step < steps:
        sim.step()
    return sim.all_done()


def classify(map_file, seed, robots, steps, repeats):
    det = completes(PIBTDetSimulation, map_file, seed, robots, steps, None)
    rand = [completes(PIBTSimulation, map_file, seed, robots, steps,
                      random.Random(1009 * r + 17)) for r in range(repeats)]
    rc = sum(rand)
    if det and rc == 0:
        return "det_only", det, rc
    if not det and rc > repeats // 2:
        return "rand_better", det, rc
    if not det and rc > 0:
        return "rand_helps", det, rc
    if det:
        return "agree_ok", det, rc
    return "agree_bad", det, rc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seeds", type=int, default=60)
    p.add_argument("--repeats", type=int, default=15)
    p.add_argument("--fleets", type=int, nargs="+", default=[4, 6, 8, 10])
    p.add_argument("--steps", type=int, default=300)
    args = p.parse_args()

    devnull, real = open(os.devnull, "w"), sys.stdout
    tally = Counter()
    hits = []  # scenarios where determinism hurt

    for m in MAPS:
        mp = f"maps/warehouse_{m}.txt"
        for fl in args.fleets:
            for seed in range(args.seeds):
                sys.stdout = devnull
                try:
                    kind, det, rc = classify(mp, seed, fl, args.steps,
                                             args.repeats)
                except Exception as e:  # e.g. too many robots for the map
                    sys.stdout = real
                    continue
                sys.stdout = real
                tally[kind] += 1
                if kind in ("rand_helps", "rand_better"):
                    hits.append((m, fl, seed, rc, args.repeats))

    print("=== scenario classification ===")
    total = sum(tally.values())
    for k in ["agree_ok", "agree_bad", "det_only", "rand_helps", "rand_better"]:
        print(f"  {k:>12}: {tally[k]:>4}  ({100*tally[k]/total:.1f}%)")
    print(f"  {'total':>12}: {total}")

    print("\n=== scenarios where DETERMINISM HURT "
          "(det failed, random completed) ===")
    if not hits:
        print("  NONE FOUND — determinism appears robustly free in this search.")
    else:
        print(f"  {len(hits)} found:")
        for m, fl, seed, rc, R in hits[:40]:
            print(f"    {m:>7} fleet={fl} seed={seed}: "
                  f"random completed {rc}/{R} draws, det failed")

    devnull.close()


if __name__ == "__main__":
    main()