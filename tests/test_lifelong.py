"""Lifelong-mode tests.

Guards the congestion regime used for the tie-break study: in lifelong mode
the task pool is replenished every step, so robots stay busy and throughput
scales well beyond the initial pool. This must hold for BOTH the base
simulation and the PIBT planners (the replenish call is easy to omit from a
step() override -- that bug is what these tests catch).
"""
from warehouse import PIBTDetSimulation, PIBTSimulation, Simulation


def _throughput(cls, map_file, robots=6, steps=200):
    sim = cls(map_file=map_file, seed=0, num_robots=robots, algorithm="bfs",
              max_steps=steps, lifelong=True, tasks_per_robot=1)
    while sim.time_step < steps:
        sim.step()
    return sim.collect_metrics()["tasks_completed"]


def test_lifelong_sustains_throughput_base(mp):
    # Far more than one task per robot must complete over the horizon.
    assert _throughput(Simulation, mp("small"), robots=6) > 6


def test_lifelong_sustains_throughput_pibt(mp):
    # Regression guard: PIBT.step() must also replenish the pool.
    assert _throughput(PIBTSimulation, mp("dense"), robots=6) > 6
    assert _throughput(PIBTDetSimulation, mp("dense"), robots=6) > 6


def test_lifelong_never_reports_done(mp):
    sim = Simulation(map_file=mp("small"), seed=0, num_robots=4,
                     algorithm="bfs", max_steps=50, lifelong=True)
    sim.step()
    assert sim.all_done() is False
