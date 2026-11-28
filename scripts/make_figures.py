"""Generate the constraint-gradient (Q1) figures, headless, from the current
maps and the reservation-baseline rows of experiments/metrics.csv.
Each figure is written to images/ as both vector PDF and PNG.

Figures:
  warehouse_{small,medium,dense}  -- top-down layout renders
  layout3d_{small,medium,dense}   -- 3D layout views (racks as boxes)
  2d_{small,medium,dense}         -- 2D robot trajectories per layout
  3d_dense                        -- 3D spatiotemporal (x, y, time)
  wait_time                       -- mean W per layout (4 vs 6 robots)
  deadlocks                       -- total deadlocks per layout
"""
import csv
import os
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

from warehouse.grid import Grid
from warehouse.simulation import Simulation

os.makedirs("images", exist_ok=True)

MAPS = ["small", "medium", "dense"]

SHELF = "#334155"
SHELF_TOP = "#475569"
SHELF_EDGE = "#1e293b"
GRID_LINE = "#e9ecf0"
PAGE = "#f8f9fb"
FLOOR_3D = "#eef1f5"
RACK_HEIGHT_3D = 2.4

ROBOT_COLORS = ["#f43f5e", "#3b82f6", "#14b8a6", "#f59e0b",
                "#a855f7", "#ec4899", "#0ea5e9", "#84cc16"]
FLEET_COLORS = {4: "#4c78c9", 6: "#c9852f"}


def load_grid(name):
    return Grid.from_file(f"maps/warehouse_{name}.txt")


def save(fig, stem):
    fig.savefig(f"images/{stem}.pdf", bbox_inches="tight")
    fig.savefig(f"images/{stem}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def _draw_racks(ax, g):
    """Top-down warehouse: light floor grid, racks as merged slate blocks."""
    W, H = g.width, g.height

    def shelf(x, y):
        return 0 <= x < W and 0 <= y < H and not g.is_free(x, y)

    ax.add_patch(Rectangle((0, 0), W, H, facecolor=PAGE, edgecolor="none", zorder=0))
    for x in range(W + 1):
        ax.plot([x, x], [0, H], color=GRID_LINE, lw=0.5, zorder=1)
    for y in range(H + 1):
        ax.plot([0, W], [y, y], color=GRID_LINE, lw=0.5, zorder=1)
    for y in range(H):
        for x in range(W):
            if g.is_free(x, y):
                continue
            ax.add_patch(Rectangle((x, y), 1, 1, facecolor=SHELF, edgecolor="none", zorder=2))
            if not shelf(x, y - 1):
                ax.add_patch(Rectangle((x, y), 1, 0.18, facecolor=SHELF_TOP, edgecolor="none", zorder=3))
            for nx, ny, xa, ya, xb, yb in ((-1, 0, x, y, x, y + 1), (1, 0, x + 1, y, x + 1, y + 1),
                                           (0, -1, x, y, x + 1, y), (0, 1, x, y + 1, x + 1, y + 1)):
                if not shelf(x + nx, y + ny):
                    ax.plot([xa, xb], [ya, yb], color=SHELF_EDGE, lw=0.8, zorder=4)
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.invert_yaxis(); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def render_layout(name):
    g = load_grid(name)
    fig, ax = plt.subplots(figsize=(6, 6 * g.height / g.width))
    _draw_racks(ax, g)
    fig.tight_layout(pad=0.1)
    save(fig, f"warehouse_{name}")


def render_layout_3d(name):
    g = load_grid(name)
    W, H = g.width, g.height
    fig = plt.figure(figsize=(6.2, 4.6))
    ax = fig.add_subplot(111, projection="3d")
    xx, yy = np.meshgrid([0, W], [0, H])
    ax.plot_surface(xx, yy, np.zeros_like(xx), color=FLOOR_3D, shade=False, zorder=0)
    boxes = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1) if not g.is_free(x, y)]
    if boxes:
        bx, by = zip(*boxes)
        n = len(boxes)
        ax.bar3d(bx, by, [0] * n, [1] * n, [1] * n, [RACK_HEIGHT_3D] * n, color=SHELF,
                 shade=True, edgecolor=SHELF_TOP, linewidth=0.15, zsort="max")
    ax.set_box_aspect((W, H, max(W, H) * 0.45))
    ax.view_init(elev=46, azim=-58)
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_zlim(0, RACK_HEIGHT_3D)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    ax.grid(False)
    for a in (ax.xaxis, ax.yaxis, ax.zaxis):
        a.pane.fill = False
        a.pane.set_edgecolor((1, 1, 1, 0))
        a.line.set_color((1, 1, 1, 0))
    fig.tight_layout(pad=0.1)
    save(fig, f"layout3d_{name}")


def pick_seed(name, robots=6):
    """First seed whose run completes and shows some movement."""
    for s in range(30):
        sim = Simulation(map_file=f"maps/warehouse_{name}.txt", seed=s,
                         num_robots=robots, algorithm="bfs", max_steps=300)
        while not sim.all_done() and sim.time_step < 300:
            sim.step()
        if sim.all_done():
            return sim
    return sim


def render_2d_traj(name):
    g = load_grid(name)
    sim = pick_seed(name)
    fig, ax = plt.subplots(figsize=(6, 6 * g.height / g.width))
    _draw_racks(ax, g)
    for r in sim.robots:
        hist = r.history
        if len(hist) < 2:
            continue
        xs = [p[0] + 0.5 for p in hist]  # cell centres
        ys = [p[1] + 0.5 for p in hist]
        c = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]
        ax.plot(xs, ys, color=c, lw=1.8, alpha=0.85, zorder=5, solid_capstyle="round")
        ax.scatter([xs[0]], [ys[0]], color=c, s=34, zorder=6,
                   edgecolor="white", linewidth=0.8)
    fig.tight_layout(pad=0.1)
    save(fig, f"2d_{name}")
    return sim


def render_3d_traj(name, sim):
    g = load_grid(name)
    fig = plt.figure(figsize=(6, 5))
    ax = fig.add_subplot(111, projection="3d")
    for r in sim.robots:
        hist = r.history
        if len(hist) < 2:
            continue
        xs = [p[0] for p in hist]
        ys = [p[1] for p in hist]
        ts = list(range(len(hist)))
        c = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]
        ax.plot(xs, ys, ts, color=c, linewidth=1.3, alpha=0.9)
    ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("time")
    ax.set_box_aspect((g.width, g.height, max(g.width, g.height)))
    ax.view_init(elev=22, azim=-58)
    ax.grid(False)
    fig.tight_layout()
    save(fig, f"3d_{name}")


def load_metrics():
    by = defaultdict(list)  # (map, robots) -> rows (ours only)
    with open("experiments/metrics.csv") as f:
        for row in csv.DictReader(f):
            if row.get("planner", "ours") != "ours":
                continue
            by[(row["map"].replace("warehouse_", ""),
                int(row["robots"]))].append(row)
    return by


def grouped_bar(by, value_fn, title, ylabel, stem):
    fig, ax = plt.subplots(figsize=(5.0, 3.6))
    x = np.arange(len(MAPS))
    w = 0.38
    tallest = 0.0
    for offset, fleet in ((-w / 2, 4), (w / 2, 6)):
        vals = [value_fn(by[(m, fleet)]) for m in MAPS]
        tallest = max(tallest, *vals)
        bars = ax.bar(x + offset, vals, w, label=f"{fleet} robots", color=FLEET_COLORS[fleet])
        for b in bars:
            ax.annotate(f"{b.get_height():.0f}", (b.get_x() + b.get_width() / 2, b.get_height()),
                        ha="center", va="bottom", fontsize=9,
                        xytext=(0, 2), textcoords="offset points")
    ax.set_xticks(x)
    ax.set_xticklabels([m.capitalize() for m in MAPS], fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)
    ax.set_title(title, fontsize=13)
    ax.set_ylim(0, tallest * 1.18)
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    save(fig, stem)


def main():
    for m in MAPS:
        render_layout(m)
        render_layout_3d(m)
    sims = {m: render_2d_traj(m) for m in MAPS}
    render_3d_traj("dense", sims["dense"])

    by = load_metrics()
    mean_w = lambda rows: sum(float(r["mean_wait"]) for r in rows) / len(rows)
    tot_d = lambda rows: sum(float(r["deadlocks"]) for r in rows)
    grouped_bar(by, mean_w, "Wait rises with corridor constraint",
                "mean wait per robot", "wait_time")
    grouped_bar(by, tot_d, "Deadlocks rise with corridor constraint",
                "total deadlock events (30 runs)", "deadlocks")

    print("Generated:", ", ".join(sorted(os.listdir("images"))))


if __name__ == "__main__":
    main()
