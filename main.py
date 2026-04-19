import argparse
from simulation import Simulation


def main():
    parser = argparse.ArgumentParser(
        description="Multi-Agent Pathfinding Simulator (Research Mode)"
    )

    parser.add_argument(
        "--map",
        type=str,
        default="maps/warehouse_small.txt",
        help="Path to map file"
    )

    parser.add_argument(
        "--algo",
        type=str,
        default="astar",
        choices=["bfs", "astar"],
        help="Pathfinding algorithm"
    )

    parser.add_argument(
        "--robots",
        type=int,
        default=4,
        help="Number of robots"
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed (reproducibility)"
    )

    parser.add_argument(
        "--steps",
        type=int,
        default=1000,
        help="Max simulation steps"
    )

    # rendering
    parser.add_argument(
        "--no-render",
        action="store_true",
        help="Disable visualization"
    )

    parser.add_argument(
        "--3d",
        action="store_true",
        help="Enable 3D visualization"
    )

    # output
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Save metrics to CSV file"
    )

    parser.add_argument(
        "--batch",
        action="store_true",
        help="Run all maps"
    )

    args = parser.parse_args()

    maps = [
        "maps/warehouse_small.txt",
        "maps/warehouse_medium.txt",
        "maps/warehouse_dense.txt",
    ]

    def run_single(map_file):
        print(f"\n[INFO] Running: {map_file}")
        print(f"[INFO] Algorithm: {args.algo}, Robots: {args.robots}")

        sim = Simulation(
            map_file=map_file,
            algorithm=args.algo,
            num_robots=args.robots,
            seed=args.seed,
            max_steps=args.steps,
        )

        metrics = sim.run(
            render=not args.no_render,
            use_3d=args.__dict__["3d"]
        )

        # Save results
        if args.output:
            sim.save_metrics(args.output)

        return metrics

    # batch mode
    if args.batch:
        all_results = []

        for m in maps:
            result = run_single(m)
            all_results.append(result)

        print("\n[INFO] Batch finished.")

    else:
        run_single(args.map)


if __name__ == "__main__":
    main()