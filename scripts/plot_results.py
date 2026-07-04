"""Plot aggregated metrics from a results CSV.

Reads the CSV produced by Simulation.save_metrics (via `main.py --output`),
averages each metric per map, and writes bar charts to images/.

This replaces the previous version, which plotted hardcoded constants that
did not correspond to any actual run -- a liability for a project whose whole
premise is reproducibility.

Usage:
    python main.py --batch --no-render --output results/metrics.csv
    python plot_results.py results/metrics.csv
"""
import csv
import os
import sys
from collections import defaultdict

import matplotlib.pyplot as plt

MAP_ORDER = ["warehouse_small", "warehouse_medium", "warehouse_dense"]


def load(csv_path):
    rows = defaultdict(list)
    with open(csv_path, newline="") as f:
        for row in csv.DictReader(f):
            rows[row["map"]].append(row)
    return rows


def mean(rows, key):
    vals = [float(r[key]) for r in rows if r.get(key) not in (None, "")]
    return sum(vals) / len(vals) if vals else 0.0


def bar(maps, values, title, ylabel, out):
    plt.figure()
    plt.bar(maps, values)
    plt.title(title)
    plt.xlabel("Map")
    plt.ylabel(ylabel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.savefig(out, bbox_inches="tight")
    plt.close()


def main():
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "results/metrics.csv"
    if not os.path.exists(csv_path):
        sys.exit(f"No results file at '{csv_path}'. Run main.py --output first.")

    data = load(csv_path)
    maps = [m for m in MAP_ORDER if m in data] or list(data.keys())

    bar(maps, [mean(data[m], "steps") for m in maps],
        "Total Steps per Layout", "Steps", "images/steps_comparison.png")
    bar(maps, [mean(data[m], "mean_wait") for m in maps],
        "Mean Wait Time per Robot", "Wait (steps)", "images/wait_time.png")
    bar(maps, [mean(data[m], "deadlocks") for m in maps],
        "Deadlock Events per Layout", "Deadlocks", "images/deadlocks.png")
    bar(maps, [mean(data[m], "tasks_completed") for m in maps],
        "Tasks Completed", "Tasks", "images/tasks_completed.png")

    print(f"Wrote 4 charts to images/ from {csv_path}")


if __name__ == "__main__":
    main()
