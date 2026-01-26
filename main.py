import argparse
from simulation import Simulation


def main():
    parser = argparse.ArgumentParser(
        description="Deterministic Multi-Robot Warehouse Simulation"
    )

    parser.add_argument("--map", type=str, default=None,
                        help="Run a single map")
    parser.add_argument("--batch", action="store_true",
                        help="Run batch experiments on all maps")
    parser.add_argument("--no-render", action="store_true",
                        help="Disable visualization (faster experiments)")

    args = parser.parse_args()

    maps = [
        "maps/warehouse_small.txt",
        "maps/warehouse_medium.txt",
        "maps/warehouse_dense.txt",
    ]

    if args.batch:
        for m in maps:
            sim = Simulation(map_file=m)
            sim.run(render=not args.no_render)
    else:
        sim = Simulation(map_file=args.map)
        sim.run(render=not args.no_render)


if __name__ == "__main__":
    main()