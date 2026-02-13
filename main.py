import argparse
from simulation import Simulation


def main():
    parser = argparse.ArgumentParser(
        description="Deterministic Multi-Robot Warehouse Simulation"
    )

    parser.add_argument(
        "--map",
        type=str,
        default=None,
        help="Run a specific map (e.g., maps/warehouse_small.txt)"
    )

    parser.add_argument(
        "--batch",
        action="store_true",
        help="Run experiments on all maps sequentially"
    )

    parser.add_argument(
        "--no-render",
        action="store_true",
        help="Disable visualization (faster experiments)"
    )

    parser.add_argument(
        "--3d",
        action="store_true",
        help="Enable 3D visualization (Ursina engine)"
    )

    args = parser.parse_args()

    maps = [
        "maps/warehouse_small.txt",
        "maps/warehouse_medium.txt",
        "maps/warehouse_dense.txt",
    ]

    # ---------------- BATCH MODE ----------------
    if args.batch:
        for m in maps:
            print(f"\n[INFO] Running batch on: {m}")
            sim = Simulation(map_file=m)
            sim.run(render=not args.no_render, use_3d=args.__dict__["3d"])

    # ---------------- SINGLE MAP ----------------
    else:
        selected_map = args.map if args.map else None
        sim = Simulation(map_file=selected_map)
        sim.run(render=not args.no_render, use_3d=args.__dict__["3d"])


if __name__ == "__main__":
    main()