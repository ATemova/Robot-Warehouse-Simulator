"""Aggregate the scale-sweep CSV into per-configuration statistics with
paired significance tests.

For each (map, robots) it reports mean throughput advantage of determinism,
a paired t-test of (q_det - q_rand_mean) across seeds, and the fraction of
seeds where determinism was worse. No third-party deps (pure stdlib), so it
runs anywhere the sweep runs.

Usage:  python scripts/aggregate_tiebreak.py experiments/scale.csv
        python scripts/aggregate_tiebreak.py experiments/scale.csv --csv summary.csv
"""
import argparse
import csv
import math
import statistics as st
from collections import defaultdict


def paired_t(diffs):
    """Return (t, approx two-sided p) for H0: mean diff = 0."""
    n = len(diffs)
    if n < 2:
        return float("nan"), float("nan")
    mean = st.mean(diffs)
    sd = st.stdev(diffs)
    if sd == 0:
        return float("inf"), 0.0
    t = mean / (sd / math.sqrt(n))
    # Normal approximation to the two-sided p-value (df large enough here).
    z = abs(t)
    p = math.erfc(z / math.sqrt(2))
    return t, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--csv", dest="out_csv", default=None)
    args = ap.parse_args()

    rows = list(csv.DictReader(open(args.csv)))
    groups = defaultdict(list)
    for r in rows:
        groups[(r["map"], int(r["robots"]))].append(r)

    def key(k):
        return (k[0], k[1])

    out = []
    print(f"{'map':>18}{'n':>5}{'det_Q':>8}{'rand_Q':>8}"
          f"{'adv%':>8}{'t':>8}{'p':>10}{'worse':>8}")
    for (m, n), items in sorted(groups.items(), key=lambda kv: key(kv[0])):
        det = [float(r["q_det"]) for r in items]
        rnd = [float(r["q_rand_mean"]) for r in items]
        diffs = [d - r for d, r in zip(det, rnd)]
        t, p = paired_t(diffs)
        adv = 100 * st.mean(diffs) / st.mean(rnd) if st.mean(rnd) else 0
        worse = sum(1 for d in diffs if d < -1e-9)
        print(f"{m:>18}{n:>5}{st.mean(det):>8.1f}{st.mean(rnd):>8.1f}"
              f"{adv:>7.1f}%{t:>8.2f}{p:>10.1e}{worse:>5}/{len(items)}")
        out.append({"map": m, "robots": n, "seeds": len(items),
                    "det_Q": round(st.mean(det), 2),
                    "rand_Q": round(st.mean(rnd), 2),
                    "adv_pct": round(adv, 3),
                    "t": round(t, 3), "p": p,
                    "worse": worse})

    if "det_reproducible" in rows[0]:
        dr = sum(int(r["det_reproducible"]) for r in rows)
        rr = sum(int(r["rand_reproducible"]) for r in rows)
        print(f"\nReproducibility across all {len(rows)} scenarios: "
              f"det-PIBT {dr}/{len(rows)}, standard PIBT {rr}/{len(rows)}")

    if args.out_csv:
        with open(args.out_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
            w.writeheader(); w.writerows(out)
        print(f"\nwrote summary to {args.out_csv}")


if __name__ == "__main__":
    main()
