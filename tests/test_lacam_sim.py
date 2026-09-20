"""Tests for the lifelong LaCAM planner (collision-free, throughput,
reproducibility) so it is a trustworthy fourth planner in the study."""
from warehouse import LaCAMDetSimulation, LaCAMSimulation


def _run(cls, mp, n=20, steps=80, tie_rng=None):
    kw = {"tie_rng": tie_rng} if tie_rng is not None else {}
    sim = cls(map_file=mp, seed=0, num_robots=n, algorithm="bfs",
              max_steps=steps, lifelong=True, tasks_per_robot=1, **kw)
    max_overlap = 0
    while sim.time_step < steps:
        sim.step()
        pos = [r.position() for r in sim.robots]
        max_overlap = max(max_overlap, len(pos) - len(set(pos)))
    return sim.collect_metrics()["tasks_completed"], max_overlap


def _trace(cls, mp, tie_rng, n=20, steps=60):
    sim = cls(map_file=mp, seed=0, num_robots=n, algorithm="bfs",
              max_steps=steps, lifelong=True, tasks_per_robot=1, tie_rng=tie_rng)
    path = []
    while sim.time_step < steps:
        sim.step()
        path.append(tuple(r.position() for r in sim.robots))
    return tuple(path)


def test_lacam_collision_free_and_moves(mp):
    q, overlap = _run(LaCAMDetSimulation, mp("small"), n=20)
    assert overlap == 0
    assert q > 20            # sustains throughput beyond one task/robot


def test_lacam_det_reproducible(mp):
    import random
    a = _trace(LaCAMDetSimulation, mp("dense"), random.Random(1))
    b = _trace(LaCAMDetSimulation, mp("dense"), random.Random(2))
    assert a == b            # deterministic ignores tie entropy


def test_lacam_random_diverges(mp):
    import random
    a = _trace(LaCAMSimulation, mp("dense"), random.Random(1))
    b = _trace(LaCAMSimulation, mp("dense"), random.Random(2))
    assert a != b            # random tie-break -> not reproducible unseeded
