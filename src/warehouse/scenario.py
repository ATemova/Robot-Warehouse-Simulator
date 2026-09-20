"""Loader for MovingAI/Stern MAPF scenario (.scen) files.

A .scen file has a version line followed by one row per agent:

    bucket  map_name  width  height  start_x  start_y  goal_x  goal_y  opt_len

We parse it into a list of ((sx, sy), (gx, gy)) pairs in file order, so a
run can be seeded from the official scenario rather than random spawns and
tasks -- the condition MAPF reviewers expect for benchmark results.
"""


def load_scen(path):
    """Return a list of ((start_x, start_y), (goal_x, goal_y)) in file order."""
    pairs = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.lower().startswith("version"):
                continue
            cols = line.split()
            if len(cols) < 8:
                continue
            # cols: bucket map w h sx sy gx gy [optlen]
            sx, sy, gx, gy = (int(cols[4]), int(cols[5]),
                              int(cols[6]), int(cols[7]))
            pairs.append(((sx, sy), (gx, gy)))
    if not pairs:
        raise ValueError(f"No agent rows parsed from scenario '{path}'")
    return pairs
