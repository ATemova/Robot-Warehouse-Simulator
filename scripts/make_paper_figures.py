"""Generate every figure and statistics table used in the paper.

Writes vector PDF (and a PNG preview) for each figure, plus CSV statistics,
into one output folder:

    python scripts/make_paper_figures.py --out paper/figures

Inputs: the maps, experiments/metrics.csv (Q1), the scale/official sweep CSVs
(Q2b), the dispersing sweep CSVs (Sec. VIII), and the two simulator frames
rendered by scripts/render_frames.py (simulator figure). Figures whose inputs
are missing are skipped with a message.
"""
import argparse
import csv
import math
import os
import statistics as st
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from scipy import stats

from warehouse.grid import Grid
from warehouse.simulation import Simulation

# ---- style -------------------------------------------------------------
COL_W, TEXT_W = 3.5, 7.16  # IEEE column / text width, inches
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8.5,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#444444", "axes.labelcolor": "#191919",
    "xtick.color": "#444444", "ytick.color": "#444444",
    "grid.color": "#e6e6e6", "grid.linewidth": 0.5,
    "savefig.dpi": 300, "pdf.fonttype": 42,
})
TEXT, TEXT2 = "#191919", "#666666"

# Planner identity colours are fixed across every figure.
C_RAND, C_DET, C_DISP = "#257de0", "#f47230", "#00b894"
C_OURS4, C_OURS6 = "#b3b3b3", "#4d4d4d"
HIGHLIGHT = "#f2a600"  # single-file cells

SHELF, SHELF_TOP, SHELF_EDGE = "#334155", "#475569", "#1e293b"
FLOOR, GRID_LINE = "#f8f9fb", "#e3e6eb"
ROBOT_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac",
                "#008a17", "#6a4ce2", "#ec4647"]
MAPS = ["small", "medium", "dense"]
NAMES = {"small": "Small", "medium": "Medium", "dense": "Dense"}

OUT = "figures"


def save(fig, stem):
    fig.savefig(os.path.join(OUT, f"{stem}.pdf"), bbox_inches="tight", pad_inches=0.02)
    fig.savefig(os.path.join(OUT, f"{stem}.png"), bbox_inches="tight", pad_inches=0.02, dpi=200)
    plt.close(fig)
    print("  wrote", stem)


def write_csv(name, rows):
    os.makedirs(os.path.join(OUT, "stats"), exist_ok=True)
    with open(os.path.join(OUT, "stats", name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("  wrote stats/" + name)


def ci95(xs):
    """Mean and half-width of the 95% t-interval."""
    n = len(xs)
    m = st.mean(xs)
    if n < 2:
        return m, 0.0
    return m, stats.t.ppf(0.975, n - 1) * st.stdev(xs) / math.sqrt(n)


# ---- layout geometry ---------------------------------------------------
def load_grid(name):
    return Grid.from_file(f"maps/warehouse_{name}.txt")


def degree(g, x, y):
    return sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
               if 0 <= x + dx < g.width and 0 <= y + dy < g.height
               and g.is_free(x + dx, y + dy))


def layout_stats(g):
    free = [(x, y) for y in range(g.height) for x in range(g.width) if g.is_free(x, y)]
    deg = {c: degree(g, *c) for c in free}
    total = g.width * g.height
    return {
        "size": f"{g.width}x{g.height}",
        "obstacle_pct": round(100 * (total - len(free)) / total, 1),
        "free_cells": len(free),
        "mean_degree": round(st.mean(deg.values()), 2),
        "junctions_deg_ge_3": sum(1 for d in deg.values() if d >= 3),
        "single_file_pct": round(100 * sum(1 for d in deg.values() if d <= 2) / len(free), 1),
    }, {c for c, d in deg.items() if d <= 2}


def draw_racks(ax, g, single_file=()):
    W, H = g.width, g.height

    def shelf(x, y):
        return 0 <= x < W and 0 <= y < H and not g.is_free(x, y)

    ax.add_patch(Rectangle((0, 0), W, H, facecolor=FLOOR, edgecolor="none", zorder=0))
    for x, y in single_file:
        ax.add_patch(Rectangle((x, y), 1, 1, facecolor=HIGHLIGHT, alpha=0.38,
                               edgecolor="none", zorder=1))
    for x in range(W + 1):
        ax.plot([x, x], [0, H], color=GRID_LINE, lw=0.35, zorder=1.5)
    for y in range(H + 1):
        ax.plot([0, W], [y, y], color=GRID_LINE, lw=0.35, zorder=1.5)
    for y in range(H):
        for x in range(W):
            if g.is_free(x, y):
                continue
            ax.add_patch(Rectangle((x, y), 1, 1, facecolor=SHELF, edgecolor=SHELF, lw=0.3, zorder=2))
            if not shelf(x, y - 1):
                ax.add_patch(Rectangle((x, y), 1, 0.2, facecolor=SHELF_TOP,
                                       edgecolor="none", zorder=3))
            for nx, ny, xa, ya, xb, yb in ((-1, 0, x, y, x, y + 1), (1, 0, x + 1, y, x + 1, y + 1),
                                           (0, -1, x, y, x + 1, y), (0, 1, x, y + 1, x + 1, y + 1)):
                if not shelf(x + nx, y + ny):
                    ax.plot([xa, xb], [ya, yb], color=SHELF_EDGE, lw=0.5, zorder=4)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.invert_yaxis()
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def draw_racks_3d(ax, g, single_file=()):
    W, H = g.width, g.height
    xx, yy = np.meshgrid([0, W], [0, H])
    ax.plot_surface(xx, yy, np.zeros_like(xx), color="#eef1f5", shade=False, zorder=0)
    if single_file:
        sx, sy = zip(*single_file)
        k = len(single_file)
        ax.bar3d(sx, sy, [0] * k, [1] * k, [1] * k, [0.02] * k, color=HIGHLIGHT,
                 alpha=0.6, shade=False, zsort="min")
    boxes = [(x, y) for y in range(H) for x in range(W) if not g.is_free(x, y)]
    bx, by = zip(*boxes)
    n = len(boxes)
    hgt = [0.7 if (x in (0, W - 1) or y in (0, H - 1)) else 1.9 for x, y in boxes]
    ax.bar3d(bx, by, [0] * n, [1] * n, [1] * n, hgt, color="#55657c", shade=True,
             edgecolor="#6b7a90", linewidth=0.06, zsort="max")
    ax.set_box_aspect((W, H, max(W, H) * 0.32))
    ax.view_init(elev=48, azim=-62)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.set_zlim(0, 1.9)
    ax.set_axis_off()


def fig_layouts():
    fig = plt.figure(figsize=(TEXT_W, 3.85))
    rows = []
    for i, m in enumerate(MAPS):
        g = load_grid(m)
        s, sf = layout_stats(g)
        rows.append({"layout": m, **s})
        ax = fig.add_axes([0.005 + i * 0.335, 0.53, 0.32, 0.4])
        draw_racks(ax, g, sf)
        ax.set_title(f"({'abc'[i]}) {NAMES[m]}: {s['obstacle_pct']}% obstacles, "
                     f"{s['single_file_pct']}% single-file", fontsize=7.5, color=TEXT, pad=3)
        ax3 = fig.add_axes([-0.02 + i * 0.335, 0.0, 0.37, 0.5], projection="3d")
        draw_racks_3d(ax3, g, sf)
    fig.legend(handles=[Rectangle((0, 0), 1, 1, facecolor=SHELF),
                        Rectangle((0, 0), 1, 1, facecolor=HIGHLIGHT, alpha=0.6)],
               labels=["rack", "single-file cell (degree $\\leq 2$)"],
               loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.02))
    save(fig, "layouts")
    write_csv("layouts.csv", rows)


# ---- simulator frames --------------------------------------------------
def fig_simulator(frames):
    from PIL import Image

    f2d, f3d = (os.path.join(frames, n) for n in ("frame_2d.png", "frame_3d.png"))
    if not (os.path.exists(f2d) and os.path.exists(f3d)):
        print("  skip simulator (render frames with scripts/render_frames.py)")
        return
    a = Image.open(f2d).convert("RGB")
    b = Image.open(f3d).convert("RGB")
    b = b.crop((0, 40, b.width, int(b.height * 0.955)))
    fig, axes = plt.subplots(1, 2, figsize=(TEXT_W, 2.3),
                             gridspec_kw={"width_ratios": [a.width / a.height, b.width / b.height]})
    for ax, im, t in ((axes[0], a, "(a) 2D renderer (pygame)"),
                      (axes[1], b, "(b) 3D renderer (Ursina)")):
        ax.imshow(im)
        ax.set_axis_off()
        ax.set_title(t, fontsize=7.5, color=TEXT, pad=3)
    fig.subplots_adjust(wspace=0.03, left=0, right=1, top=0.92, bottom=0)
    save(fig, "simulator")


# ---- trajectories ------------------------------------------------------
def pick_seed(name, robots=6):
    devnull, real = open(os.devnull, "w"), sys.stdout
    for s in range(30):
        sys.stdout = devnull
        sim = Simulation(map_file=f"maps/warehouse_{name}.txt", seed=s,
                         num_robots=robots, algorithm="bfs", max_steps=300)
        sim.trace = [[r.position() for r in sim.robots]]
        while not sim.all_done() and sim.time_step < 300:
            sim.step()
            sim.trace.append([r.position() for r in sim.robots])
        sys.stdout = real
        if sim.all_done():
            return sim, s
    return sim, s


def fig_trajectories():
    fig, axes = plt.subplots(1, 3, figsize=(TEXT_W, 1.95))
    sims = {}
    for i, m in enumerate(MAPS):
        g = load_grid(m)
        sim, seed = pick_seed(m)
        sims[m] = sim
        ax = axes[i]
        draw_racks(ax, g)
        for r in sim.robots:
            h = r.history
            if len(h) < 2:
                continue
            c = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]
            xs = [p[0] + 0.5 for p in h]
            ys = [p[1] + 0.5 for p in h]
            ax.plot(xs, ys, color=c, lw=1.1, alpha=0.9, zorder=5, solid_capstyle="round",
                    solid_joinstyle="round")
            ax.scatter([xs[0]], [ys[0]], s=16, color=c, edgecolor="white", linewidth=0.6, zorder=6)
            ax.scatter([xs[-1]], [ys[-1]], s=16, marker="s", color=c, edgecolor="white",
                       linewidth=0.6, zorder=6)
        ax.set_title(f"({'abc'[i]}) {NAMES[m]} (seed {seed}, {sim.time_step} steps)",
                     fontsize=7.5, color=TEXT, pad=3)
    fig.subplots_adjust(wspace=0.04, left=0, right=1, top=0.9, bottom=0)
    save(fig, "trajectories")
    return sims


def fig_spacetime(sim):
    g = load_grid("dense")
    fig = plt.figure(figsize=(COL_W, 2.7))
    ax = fig.add_subplot(111, projection="3d")
    T = len(sim.trace) - 1
    for i, r in enumerate(sim.robots):
        c = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]
        ax.plot([pos[i][0] + 0.5 for pos in sim.trace], [pos[i][1] + 0.5 for pos in sim.trace],
                range(len(sim.trace)), color=c, lw=0.9)
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    quads = [[(x, y, 0), (x + 1, y, 0), (x + 1, y + 1, 0), (x, y + 1, 0)]
             for y in range(g.height) for x in range(g.width) if not g.is_free(x, y)]
    ax.add_collection3d(Poly3DCollection(quads, facecolor=SHELF, alpha=0.22, edgecolor="none"))
    ax.set_xlim(0, g.width)
    ax.set_ylim(g.height, 0)
    ax.set_zlim(0, T)
    ax.set_xlabel("x (cell)", labelpad=-6)
    ax.set_ylabel("y (cell)", labelpad=-6)
    ax.set_zlabel("time step", labelpad=-4)
    ax.tick_params(pad=-3, labelsize=6)
    ax.set_xticks([0, 10, 20, 30])
    ax.set_yticks([0, 5, 10, 15])
    ax.set_box_aspect((g.width, g.height, max(g.width, g.height) * 0.9))
    ax.view_init(elev=20, azim=-60)
    for a in (ax.xaxis, ax.yaxis, ax.zaxis):
        a.pane.fill = False
        a.pane.set_edgecolor("#dddddd")
    ax.grid(False)
    fig.subplots_adjust(left=0, right=0.95, top=1, bottom=0.04)
    save(fig, "spacetime_dense")


# ---- Q1 contention -----------------------------------------------------
def fig_q1():
    by = defaultdict(list)
    with open("experiments/metrics.csv") as f:
        for r in csv.DictReader(f):
            by[(r["planner"], r["map"].replace("warehouse_", ""), int(r["robots"]))].append(r)

    rows = []
    for (p, m, n), rs in sorted(by.items()):
        w = [float(r["mean_wait"]) for r in rs]
        d = [float(r["deadlocks"]) for r in rs]
        wm, wh = ci95(w)
        dm, dh = ci95(d)
        rows.append({
            "planner": p, "layout": m, "robots": n, "runs": len(rs),
            "completed": sum(int(r.get("completed", 0)) for r in rs),
            "wait_mean": round(wm, 3), "wait_ci95": round(wh, 3),
            "wait_median": round(st.median(w), 3), "wait_std": round(st.stdev(w), 3),
            "wait_cv": round(st.stdev(w) / wm, 2) if wm else "",
            "deadlocks_total": int(sum(d)), "deadlocks_mean": round(dm, 3),
            "deadlocks_ci95": round(dh, 3),
            "tasks_mean": round(st.mean(float(r["tasks_completed"]) for r in rs), 2),
        })
    write_csv("q1_constraint_gradient.csv", rows)

    fig, axes = plt.subplots(1, 2, figsize=(COL_W, 1.75))
    x = np.arange(len(MAPS))
    bw = 0.36
    for ax, key, ylab, ttl in ((axes[0], "wait", "mean wait per robot (steps)", "(a) Wait"),
                               (axes[1], "deadlocks", "deadlock events per run", "(b) Deadlocks")):
        for off, n, col in ((-bw / 2, 4, C_OURS4), (bw / 2, 6, C_OURS6)):
            vals, errs = [], []
            for m in MAPS:
                rs = by[("ours", m, n)]
                v = [float(r["mean_wait" if key == "wait" else "deadlocks"]) for r in rs]
                mu, h = ci95(v)
                vals.append(mu)
                errs.append(h)
            ax.bar(x + off, vals, bw * 0.92, color=col, label=f"{n} robots", zorder=2)
            ax.errorbar(x + off, vals, yerr=errs, fmt="none", ecolor=TEXT, elinewidth=0.6,
                        capsize=1.6, capthick=0.6, zorder=3)
        ax.set_xticks(x)
        ax.set_xticklabels([NAMES[m] for m in MAPS])
        ax.set_ylabel(ylab)
        ax.set_title(ttl, loc="left", fontsize=8, color=TEXT)
        ax.yaxis.grid(True, zorder=0)
        ax.set_axisbelow(True)
    axes[0].legend(frameon=False, loc="upper left", handlelength=1, borderaxespad=0.1)
    fig.tight_layout(pad=0.2, w_pad=0.8)
    save(fig, "q1_contention")


# ---- Q2b / Sec. VIII: tie-break at scale --------------------------------
SCALE_SETS = [
    ("warehouse-small", "Small $48{\\times}32$", "experiments/scale_main.csv", "experiments/disp_main.csv"),
    ("warehouse-medium", "Medium $80{\\times}48$", "experiments/scale_main.csv", "experiments/disp_main.csv"),
    ("warehouse-large", "Large $120{\\times}72$", "experiments/scale_large.csv", "experiments/disp_large.csv"),
    ("warehouse-tight", "Tight $80{\\times}48$", "experiments/scale_main.csv", "experiments/disp_main.csv"),
    ("warehouse-10-20-10-2-1", "MovingAI $161{\\times}63$", "experiments/official_v2.csv",
     "experiments/disp_official.csv"),
]


def read_rows(path):
    if not os.path.exists(path):
        return []
    return list(csv.DictReader(open(path)))


def tiebreak_stats():
    out = []
    for m, label, scale_csv, disp_csv in SCALE_SETS:
        srows = [r for r in read_rows(scale_csv) if r["map"] == m]
        drows = {(int(r["robots"]), int(r["seed"])): r for r in read_rows(disp_csv) if r["map"] == m}
        fleets = sorted({int(r["robots"]) for r in srows})
        for n in fleets:
            rs = [r for r in srows if int(r["robots"]) == n]
            det = np.array([float(r["q_det"]) for r in rs])
            rnd = np.array([float(r["q_rand_mean"]) for r in rs])
            seeds = [int(r["seed"]) for r in rs]
            row = {
                "map": m, "robots": n, "seeds": len(rs),
                "q_det": round(det.mean(), 2), "q_rand": round(rnd.mean(), 2),
                "det_vs_rand_pct": round(100 * (det - rnd).mean() / rnd.mean(), 2),
                "det_vs_rand_ci95": round(100 * ci95(list(det - rnd))[1] / rnd.mean(), 2),
                "det_worse_seeds": int((det < rnd).sum()),
                "p_det_vs_rand": float(stats.ttest_rel(det, rnd).pvalue),
                "det_reproducible": sum(int(r.get("det_reproducible", 0)) for r in rs),
                "rand_reproducible": sum(int(r.get("rand_reproducible", 0)) for r in rs),
            }
            if all((n, s) in drows for s in seeds):
                disp = np.array([float(drows[(n, s)]["q_disp"]) for s in seeds])
                chk = np.array([float(drows[(n, s)]["q_det"]) for s in seeds])
                row.update({
                    "q_disp": round(disp.mean(), 2),
                    "disp_vs_det_pct": round(100 * (disp - det).mean() / det.mean(), 2),
                    "p_disp_vs_det": float(stats.ttest_rel(disp, det).pvalue),
                    "disp_vs_rand_pct": round(100 * (disp - rnd).mean() / rnd.mean(), 2),
                    "disp_vs_rand_ci95": round(100 * ci95(list(disp - rnd))[1] / rnd.mean(), 2),
                    "p_disp_vs_rand": float(stats.ttest_rel(disp, rnd).pvalue),
                    "disp_reproducible": sum(int(drows[(n, s)].get("disp_reproducible", 0))
                                             for s in seeds),
                    "det_check_ok": int(bool(np.all(chk == det))),
                })
            out.append(row)
    return out


def fig_tiebreak(rows):
    if not rows:
        print("  skip tiebreak (no sweep CSVs)")
        return
    sets = [s for s in SCALE_SETS if any(r["map"] == s[0] for r in rows)]
    fig, axes = plt.subplots(1, len(sets), figsize=(TEXT_W, 1.85), sharey=True)
    for ax, (m, label, *_rest) in zip(np.atleast_1d(axes), sets):
        rs = [r for r in rows if r["map"] == m]
        n = [r["robots"] for r in rs]
        ax.axhline(0, color=C_RAND, lw=1.0, ls=(0, (4, 2)), zorder=1)
        d = np.array([r["det_vs_rand_pct"] for r in rs])
        dh = np.array([r["det_vs_rand_ci95"] for r in rs])
        ax.fill_between(n, d - dh, d + dh, color=C_DET, alpha=0.18, lw=0, zorder=2)
        ax.plot(n, d, color=C_DET, lw=1.4, marker="o", ms=3.2, mec="white", mew=0.5,
                zorder=4, label="PIBT-det (canonical)")
        if all("disp_vs_rand_pct" in r for r in rs):
            p = np.array([r["disp_vs_rand_pct"] for r in rs])
            ph = np.array([r["disp_vs_rand_ci95"] for r in rs])
            ax.fill_between(n, p - ph, p + ph, color=C_DISP, alpha=0.18, lw=0, zorder=2)
            ax.plot(n, p, color=C_DISP, lw=1.4, marker="s", ms=3.0, mec="white", mew=0.5,
                    zorder=4, label="PIBT-disp (dispersing)")
        ax.set_title(label, fontsize=7.5, color=TEXT, pad=3)
        ax.set_xticks(n)
        ax.tick_params(axis="x", labelsize=6.2)
        ax.set_xlabel("robots")
        ax.yaxis.grid(True, zorder=0)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("throughput vs. random PIBT (%)")
    h, lab = axes[0].get_legend_handles_labels()
    h.append(plt.Line2D([], [], color=C_RAND, lw=1.0, ls=(0, (4, 2))))
    lab.append("random PIBT (reference)")
    fig.tight_layout(pad=0.2, w_pad=0.4)
    fig.subplots_adjust(top=0.8)
    fig.legend(h, lab, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0))
    save(fig, "tiebreak_scale")


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="paper/figures")
    ap.add_argument("--frames", default=None,
                    help="folder with frame_2d.png and frame_3d.png (default: --out)")
    args = ap.parse_args()
    OUT = args.out
    os.makedirs(OUT, exist_ok=True)

    fig_layouts()
    fig_simulator(args.frames or OUT)
    sims = fig_trajectories()
    fig_spacetime(sims["dense"])
    fig_q1()
    rows = tiebreak_stats()
    if rows:
        write_csv("tiebreak_scale.csv", rows)
    fig_tiebreak(rows)


if __name__ == "__main__":
    main()
