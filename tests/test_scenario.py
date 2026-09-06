"""Tests for MovingAI .scen scenario support."""
import os
import tempfile

from warehouse import Grid, Simulation
from warehouse.scenario import load_scen

MAP = """type octile
height 6
width 8
map
........
.@@..@@.
.@@..@@.
........
........
........
"""

SCEN = """version 1
0\tm.map\t8\t6\t1\t0\t6\t5\t5.0
0\tm.map\t8\t6\t2\t0\t5\t5\t5.0
0\tm.map\t8\t6\t3\t0\t4\t5\t5.0
0\tm.map\t8\t6\t1\t4\t6\t0\t5.0
"""


def _write(tmp):
    mp = os.path.join(tmp, "m.map"); open(mp, "w").write(MAP)
    sc = os.path.join(tmp, "m.scen"); open(sc, "w").write(SCEN)
    return mp, sc


def test_scen_loader_parses_pairs():
    tmp = tempfile.mkdtemp()
    _, sc = _write(tmp)
    pairs = load_scen(sc)
    assert len(pairs) == 4
    assert pairs[0] == ((1, 0), (6, 5))


def test_scenario_drives_spawns():
    tmp = tempfile.mkdtemp()
    mp, sc = _write(tmp)
    sim = Simulation(map_file=mp, scenario=sc, seed=0, num_robots=3,
                     algorithm="bfs", max_steps=30, lifelong=True,
                     tasks_per_robot=1)
    spawns = [r.position() for r in sim.robots]
    assert spawns == [(1, 0), (2, 0), (3, 0)]  # first 3 scenario starts
    # runs collision-free
    for _ in range(30):
        sim.step()
        pos = [r.position() for r in sim.robots]
        assert len(pos) == len(set(pos))