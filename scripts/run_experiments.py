"""Command-line entry point for the experiment sweep.

Run from the repository root:
    python scripts/run_experiments.py                     # -> experiments/metrics.csv
    python scripts/run_experiments.py --planners ours pibt --seeds 30
"""
import argparse

from warehouse.experiments import run_sweep, MAPS, FLEETS, PLANNERS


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
