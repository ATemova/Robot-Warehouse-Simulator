"""Integration tests for the reservation framework.

Guards the two headline properties: (1) no two robots ever occupy the same
cell, and (2) a run is bitwise-reproducible from its seed.
"""
from warehouse.simulation import Simulation

MAPS = ["small", "medium", "dense"]


def run_trace(map_file, seed, robots=6, steps=150):
    sim = Simulation(map_file=map_file, seed=seed, num_robots=robots,
                     algorithm="bfs", max_steps=steps)
    trace = []
    while not sim.all_done() and sim.time_step < steps:
        sim.step()
        trace.append(tuple(r.position() for r in sim.robots))
    return trace, sim.collect_metrics()


def test_no_collisions(mp):
    for name in MAPS:
        for fleet in (4, 6):
            for seed in range(3):
                sim = Simulation(map_file=mp(name), seed=seed,
                                 num_robots=fleet, algorithm="bfs",
                                 max_steps=150)
                while not sim.all_done() and sim.time_step < 150:
                    sim.step()
                    pos = [r.position() for r in sim.robots]
                    assert len(pos) == len(set(pos)), \
                        f"collision on {name} fleet={fleet} seed={seed}"


def test_determinism_trajectories_and_metrics(mp):
    for name in MAPS:
        t1, m1 = run_trace(mp(name), seed=3)
        t2, m2 = run_trace(mp(name), seed=3)
        assert t1 == t2, f"trajectories differ on {name}"
        assert m1 == m2, f"metrics differ on {name}"


def test_open_layout_completes(mp):
    # The open layout should complete all tasks well within the horizon.
    _, m = run_trace(mp("small"), seed=0, steps=300)
    assert m["tasks_completed"] == 6
