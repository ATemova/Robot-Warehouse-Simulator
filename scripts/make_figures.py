"""Generate all paper figures (matplotlib, headless) from the current maps
and the 360-run metrics CSV. Outputs PNGs into images/.

Figures:
  warehouse_{small,medium,dense}.png  -- clean layout renders
  2d_dense.png                        -- 2D trajectories on the dense map
  3d_dense.png                        -- 3D spatiotemporal (x, y, time)
  wait_time.png                       -- mean W per layout (4 vs 6 robots)
  deadlocks.png                       -- total deadlocks per layout
"""
import csv
import os
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

from warehouse.grid import Grid
from warehouse.simulation import Simulation

os.makedirs("images", exist_ok=True)

MAPS = ["small", "medium", "dense"]
OBST = "#2b2f33"
FREE = "#eef1f4"
ROBOT_COLORS = ["#e5486a", "#2f83c7", "#3fb98f", "#e0a020",
                "#8a5bd0", "#d0603a"]


def obstacle_grid(name):
    g = Grid.from_file(f"maps/warehouse_{name}.txt")
    arr = [[0 if g.is_free(x, y) else 1 for x in range(g.width)]
           for y in range(g.height)]
    return g, arr


def render_layout(name):
    g, arr = obstacle_grid(name)
    fig, ax = plt.subplots(figsize=(6, 6 * g.height / g.width))
    ax.imshow(arr, cmap=matplotlib.colors.ListedColormap([FREE, OBST]),
              origin="upper", interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_edgecolor("#9aa3ab")
    fig.tight_layout(pad=0.2)
    fig.savefig(f"images/warehouse_{name}.png", dpi=150,
                bbox_inches="tight")
    plt.close(fig)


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
    g, arr = obstacle_grid(name)
    sim = pick_seed(name)
    fig, ax = plt.subplots(figsize=(6, 6 * g.height / g.width))
    ax.imshow(arr, cmap=matplotlib.colors.ListedColormap([FREE, OBST]),
              origin="upper", interpolation="nearest")
    for r in sim.robots:
        hist = r.history
        if len(hist) < 2:
            continue
        xs = [p[0] for p in hist]
        ys = [p[1] for p in hist]
        c = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]
        ax.plot(xs, ys, color=c, linewidth=1.6, alpha=0.85)
        ax.scatter([xs[0]], [ys[0]], color=c, s=28, zorder=3,
                   edgecolor="white", linewidth=0.6)
    ax.set_xticks([]); ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_edgecolor("#9aa3ab")
    fig.tight_layout(pad=0.2)
    fig.savefig(f"images/2d_{name}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return sim


def render_3d_traj(name, sim):
    g, _ = obstacle_grid(name)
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
    fig.savefig(f"images/3d_{name}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def load_metrics():
    by = defaultdict(list)  # (map, robots) -> rows (ours only)
    with open("experiments/metrics.csv") as f:
        for row in csv.DictReader(f):
            if row.get("planner", "ours") != "ours":
                continue
            by[(row["map"].replace("warehouse_", ""),
                int(row["robots"]))].append(row)
    return by


def grouped_bar(by, value_fn, title, ylabel, out):
    fig, ax = plt.subplots(figsize=(6, 4))
    x = range(len(MAPS))
    w = 0.38
    v4 = [value_fn(by[(m, 4)]) for m in MAPS]
    v6 = [value_fn(by[(m, 6)]) for m in MAPS]
    ax.bar([i - w / 2 for i in x], v4, w, label="4 robots",
           color="#2f83c7")
    ax.bar([i + w / 2 for i in x], v6, w, label="6 robots",
           color="#e0a020")
    ax.set_xticks(list(x))
    ax.set_xticklabels([m.capitalize() for m in MAPS])
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    for m in MAPS:
        render_layout(m)
    dense_sim = render_2d_traj("dense")
    render_3d_traj("dense", dense_sim)

    by = load_metrics()
    mean_w = lambda rows: sum(float(r["mean_wait"]) for r in rows) / len(rows)
    tot_d = lambda rows: sum(float(r["deadlocks"]) for r in rows)
    grouped_bar(by, mean_w, "Mean Wait Time per Robot",
                "Wait (timesteps)", "images/wait_time.png")
    grouped_bar(by, tot_d, "Total Deadlock Events (30 runs)",
                "Deadlock events", "images/deadlocks.png")

    print("Generated:", ", ".join(sorted(os.listdir("images"))))


if __name__ == "__main__":
    main()
