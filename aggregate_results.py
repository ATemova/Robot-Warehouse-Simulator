"""Aggregate raw run metrics into per-configuration statistics.

Reads the CSV from run_experiments.py and reports, for each
(map, robots) configuration, the mean, std, median, IQR, and CV of the
key metrics. Median/IQR are included deliberately: wait time W is strongly
bimodal (CV ~ 1-1.6), so mean +/- std alone is a misleading summary -- the
same reason the paper's statistical-validity section flags.

Usage:
    python aggregate_results.py experiments/metrics.csv
    python aggregate_results.py experiments/metrics.csv --csv experiments/summary.csv
"""
import argparse
import csv
import statistics as st
from collections import defaultdict

MAP_ORDER = ["warehouse_small", "warehouse_medium", "warehouse_dense"]
# Metrics to summarise across the seeds of each configuration.
METRICS = ["mean_wait", "tasks_completed", "deadlocks", "steps",
           "max_wait_share", "time_steps"]


def load(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def quartiles(values):
    """Return (q1, median, q3) using linear interpolation, n>=1."""
    s = sorted(values)
    n = len(s)
    if n == 1:
        return s[0], s[0], s[0]
    med = st.median(s)
    lower = s[: n // 2]
    upper = s[(n + 1) // 2:]
    q1 = st.median(lower) if lower else med
    q3 = st.median(upper) if upper else med
    return q1, med, q3


def summarise(values):
    mean = st.mean(values)
    sd = st.pstdev(values) if len(values) > 1 else 0.0
    q1, med, q3 = quartiles(values)
    cv = (sd / mean) if mean else 0.0
    return {"mean": mean, "std": sd, "median": med,
            "iqr": q3 - q1, "q1": q1, "q3": q3, "cv": cv}


def group(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["map"], int(r["robots"]))].append(r)
    # Deterministic ordering: map order, then fleet size.
    def key(k):
        m, fleet = k
        mi = MAP_ORDER.index(m) if m in MAP_ORDER else len(MAP_ORDER)
        return (mi, fleet)
    return sorted(groups.items(), key=lambda kv: key(kv[0]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("csv", nargs="?", default="experiments/metrics.csv")
    p.add_argument("--csv", dest="out_csv", default=None,
                   help="Optional path to write the summary table as CSV")
    args = p.parse_args()

    rows = load(args.csv)
    grouped = group(rows)

    summary_rows = []
    for (map_name, fleet), items in grouped:
        n = len(items)
        completed = sum(int(r["completed"]) for r in items)
        short = map_name.replace("warehouse_", "")

        print(f"\n=== {short}  |  {fleet} robots  |  "
              f"{n} runs  |  completed {completed}/{n} ===")
        print(f"  {'metric':<16}{'mean':>8}{'std':>8}"
              f"{'median':>8}{'IQR':>8}{'CV':>7}")

        row = {"map": short, "robots": fleet, "runs": n, "completed": completed}
        for metric in METRICS:
            vals = [float(r[metric]) for r in items]
            s = summarise(vals)
            print(f"  {metric:<16}{s['mean']:>8.2f}{s['std']:>8.2f}"
                  f"{s['median']:>8.2f}{s['iqr']:>8.2f}{s['cv']:>7.2f}")
            for stat in ("mean", "std", "median", "iqr", "cv"):
                row[f"{metric}_{stat}"] = round(s[stat], 3)
        summary_rows.append(row)

    if args.out_csv:
        with open(args.out_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
            w.writeheader()
            w.writerows(summary_rows)
        print(f"\nWrote summary to {args.out_csv}")


if __name__ == "__main__":
    main()