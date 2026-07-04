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
        planner = r.get("planner", "ours")
        groups[(planner, r["map"], int(r["robots"]))].append(r)

    def key(k):
        planner, m, fleet = k
        mi = MAP_ORDER.index(m) if m in MAP_ORDER else len(MAP_ORDER)
        return (planner, mi, fleet)
    return sorted(groups.items(), key=lambda kv: key(kv[0]))


def comparison(rows):
    """Ours-vs-PIBT head to head on mean W and tasks, per (map, fleet)."""
    by = defaultdict(dict)
    for r in rows:
        planner = r.get("planner", "ours")
        by[(r["map"], int(r["robots"]))][planner] = \
            by[(r["map"], int(r["robots"]))].get(planner, [])
    agg = defaultdict(lambda: defaultdict(list))
    for r in rows:
        planner = r.get("planner", "ours")
        k = (r["map"], int(r["robots"]))
        agg[k][planner].append(r)

    planners = sorted({r.get("planner", "ours") for r in rows})
    if len(planners) < 2:
        return

    print("\n================  Ours vs PIBT  ================")
    print(f"{'config':>16}{'W_ours':>9}{'W_pibt':>9}{'W_diff%':>9}"
          f"{'Q_ours':>8}{'Q_pibt':>8}{'tie%_pibt':>10}")
    for k in sorted(agg, key=lambda kv: (MAP_ORDER.index(kv[0])
                    if kv[0] in MAP_ORDER else 9, kv[1])):
        m, fleet = k
        if "ours" not in agg[k] or "pibt" not in agg[k]:
            continue
        wo = st.mean(float(r["mean_wait"]) for r in agg[k]["ours"])
        wp = st.mean(float(r["mean_wait"]) for r in agg[k]["pibt"])
        qo = st.mean(float(r["tasks_completed"]) for r in agg[k]["ours"])
        qp = st.mean(float(r["tasks_completed"]) for r in agg[k]["pibt"])
        tie = st.mean(float(r.get("tie_fraction", 0) or 0)
                      for r in agg[k]["pibt"])
        diff = ((wo - wp) / wp * 100) if wp else float("nan")
        label = f"{m.replace('warehouse_', '')}-{fleet}"
        print(f"{label:>16}{wo:>9.1f}{wp:>9.1f}{diff:>8.0f}%"
              f"{qo:>8.2f}{qp:>8.2f}{tie * 100:>9.0f}%")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("csv", nargs="?", default="experiments/metrics.csv")
    p.add_argument("--csv", dest="out_csv", default=None,
                   help="Optional path to write the summary table as CSV")
    args = p.parse_args()

    rows = load(args.csv)
    grouped = group(rows)

    summary_rows = []
    for (planner, map_name, fleet), items in grouped:
        n = len(items)
        completed = sum(int(r["completed"]) for r in items)
        short = map_name.replace("warehouse_", "")

        print(f"\n=== [{planner}] {short}  |  {fleet} robots  |  "
              f"{n} runs  |  completed {completed}/{n} ===")
        print(f"  {'metric':<16}{'mean':>8}{'std':>8}"
              f"{'median':>8}{'IQR':>8}{'CV':>7}")

        row = {"planner": planner, "map": short, "robots": fleet,
               "runs": n, "completed": completed}
        for metric in METRICS:
            vals = [float(r[metric]) for r in items]
            s = summarise(vals)
            print(f"  {metric:<16}{s['mean']:>8.2f}{s['std']:>8.2f}"
                  f"{s['median']:>8.2f}{s['iqr']:>8.2f}{s['cv']:>7.2f}")
            for stat in ("mean", "std", "median", "iqr", "cv"):
                row[f"{metric}_{stat}"] = round(s[stat], 3)
        summary_rows.append(row)

    comparison(rows)

    if args.out_csv:
        with open(args.out_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
            w.writeheader()
            w.writerows(summary_rows)
        print(f"\nWrote summary to {args.out_csv}")


if __name__ == "__main__":
    main()
