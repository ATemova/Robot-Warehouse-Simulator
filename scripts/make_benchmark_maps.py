"""Generate a set of benchmark-format (MovingAI/Stern) warehouse maps.

Produces warehouse layouts at several sizes into maps/bench/, each in the
standard .map format (type/height/width/map header; '.' free, '@' blocked).
These stand in for the MovingAI warehouse benchmarks so the tie-break study
can be run at scale on realistic aisle grids. Replace or augment with the
official MovingAI maps by dropping their .map files into maps/bench/.

Usage:  python scripts/make_benchmark_maps.py
"""
import os

# (name, width, height, rack_w, rack_h, aisle_w, band_gap)
LAYOUTS = [
    ("warehouse-small",  48, 32,  6, 2, 2, 4),
    ("warehouse-medium", 80, 48,  8, 2, 2, 4),
    ("warehouse-large", 120, 72, 10, 2, 2, 4),
    # a tighter (single-file) variant to probe the constraint axis at scale
    ("warehouse-tight",  80, 48,  8, 3, 1, 4),
]


def build(W, H, rack_w, rack_h, aisle_w, band_gap):
    rows = []
    for y in range(H):
        row = []
        for x in range(W):
            border = x == 0 or y == 0 or x == W - 1 or y == H - 1
            in_band = (y % band_gap) < rack_h and not border
            in_rack_x = 2 <= (x % (rack_w + aisle_w)) < 2 + rack_w
            shelf = in_band and in_rack_x and 2 <= y < H - 2 and 2 <= x < W - 2
            row.append("@" if (border or shelf) else ".")
        rows.append("".join(row))
    return rows


def main():
    os.makedirs("maps/bench", exist_ok=True)
    for name, W, H, rw, rh, aw, bg in LAYOUTS:
        rows = build(W, H, rw, rh, aw, bg)
        free = sum(r.count(".") for r in rows)
        path = f"maps/bench/{name}.map"
        with open(path, "w") as f:
            f.write(f"type octile\nheight {H}\nwidth {W}\nmap\n")
            f.write("\n".join(rows) + "\n")
        print(f"wrote {path}  ({W}x{H}, {free} free cells)")


if __name__ == "__main__":
    main()
