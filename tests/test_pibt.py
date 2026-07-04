"""Tests for the PIBT baseline."""
from warehouse.pibt import PIBTSimulation

MAPS = ["small", "medium", "dense"]


def test_pibt_collision_free_and_completes(mp):
    for name in MAPS:
        sim = PIBTSimulation(map_file=mp(name), seed=0, num_robots=6,
                             algorithm="bfs", max_steps=250)
        while not sim.all_done() and sim.time_step < 250:
            sim.step()
            pos = [r.position() for r in sim.robots]
            assert len(pos) == len(set(pos)), f"PIBT collision on {name}"
        assert sim.all_done(), f"PIBT did not complete on {name}"


def test_pibt_deterministic_per_seed(mp):
    # Same seed reseeds the RNG at construction, so runs must match.
    def run():
        s = PIBTSimulation(map_file=mp("medium"), seed=5, num_robots=6,
                           algorithm="bfs", max_steps=250)
        while not s.all_done() and s.time_step < 250:
            s.step()
        return s.collect_metrics()
    assert run() == run()


def test_pibt_reports_tie_fraction(mp):
    sim = PIBTSimulation(map_file=mp("dense"), seed=1, num_robots=6,
                         algorithm="bfs", max_steps=250)
    while not sim.all_done() and sim.time_step < 250:
        sim.step()
    m = sim.collect_metrics()
    assert "tie_fraction" in m
    assert 0.0 <= m["tie_fraction"] <= 1.0
