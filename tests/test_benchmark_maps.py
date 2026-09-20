"""Test the MovingAI/Stern benchmark .map loader."""
import os
import tempfile

from warehouse import Grid, PIBTDetSimulation

BENCH = """type octile
height 4
width 5
map
.....
.@@..
.@@..
.....
"""


def _write(tmp):
    p = os.path.join(tmp, "b.map")
    with open(p, "w") as f:
        f.write(BENCH)
    return p


def test_benchmark_map_parses_dimensions_and_obstacles():
    tmp = tempfile.mkdtemp()
    g = Grid.from_file(_write(tmp))
    assert (g.width, g.height) == (5, 4)
    assert g.is_free(0, 0) and g.is_free(4, 3)
    assert not g.is_free(1, 1) and not g.is_free(2, 2)  # the @@ block


def test_planner_runs_on_benchmark_map():
    tmp = tempfile.mkdtemp()
    p = _write(tmp)
    sim = PIBTDetSimulation(map_file=p, seed=0, num_robots=4,
                            algorithm="bfs", max_steps=40, lifelong=True,
                            tasks_per_robot=1)
    while sim.time_step < 40:
        sim.step()
        pos = [r.position() for r in sim.robots]
        assert len(pos) == len(set(pos))  # collision-free
