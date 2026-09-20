"""Command-line entry point: run a single simulation with optional 2D/3D
visualization or headless metric output."""

import argparse

from .simulation import Simulation

MAPS = [
    "maps/warehouse_small.txt",
    "maps/warehouse_medium.txt",
    "maps/warehouse_dense.txt",
]


def build_parser():
    p = argparse.ArgumentParser(
        description="Multi-Agent Pathfinding Simulator (Research Mode)"
    )
    p.add_argument("--map", default="maps/warehouse_small.txt",
                   help="Path to map file")
    p.add_argument("--algo", default="bfs", choices=["bfs", "astar"],
                   help="Pathfinding algorithm (paper uses BFS)")
    p.add_argument("--robots", type=int, default=6, help="Number of robots")
    p.add_argument("--seed", type=int, default=42,
                   help="Random seed (reproducibility)")
    p.add_argument("--steps", type=int, default=1000,
                   help="Max simulation steps")
    p.add_argument("--no-render", action="store_true",
                   help="Disable visualization")
    p.add_argument("--three-d", dest="three_d", action="store_true",
                   help="Enable 3D visualization")
    p.add_argument("--output", default=None, help="Append metrics to CSV file")
    p.add_argument("--batch", action="store_true", help="Run all maps")
    return p


def run_single(map_file, args):
    print(f"\n[INFO] Running: {map_file}")
    print(f"[INFO] Algorithm: {args.algo}, Robots: {args.robots}, Seed: {args.seed}")

    sim = Simulation(
        map_file=map_file,
        algorithm=args.algo,
        num_robots=args.robots,
        seed=args.seed,
        max_steps=args.steps,
    )
    metrics = sim.run(render=not args.no_render, use_3d=args.three_d)
    if args.output:
        sim.save_metrics(args.output)
    return metrics


def main():
    args = build_parser().parse_args()
    if args.batch:
        results = [run_single(m, args) for m in MAPS]
        print(f"\n[INFO] Batch finished ({len(results)} runs).")
    else:
        run_single(args.map, args)


if __name__ == "__main__":
    main()
