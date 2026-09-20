"""Locks in the paper's central reproducibility finding.

Under independent tie-break entropy (unseeded deployment):
  * standard PIBT diverges across repeats (not reproducible),
  * deterministic PIBT and the reservation framework do not.
"""
import random

from warehouse import PIBTDetSimulation, PIBTSimulation, Simulation


def _trace(cls, map_file, seed, tie_rng, steps=200):
    kwargs = {} if cls is Simulation else {"tie_rng": tie_rng}
    sim = cls(map_file=map_file, seed=seed, num_robots=6,
              algorithm="bfs", max_steps=steps, **kwargs)
    path = []
    while not sim.all_done() and sim.time_step < steps:
        sim.step()
        path.append(tuple(r.position() for r in sim.robots))
    return tuple(path)


def _repeats(cls, map_file, seed, indep, n=4):
    seen = set()
    for rep in range(n):
        rng = random.Random(rep * 97 + 3) if indep else None
        seen.add(_trace(cls, map_file, seed, rng))
    return len(seen)


def test_standard_pibt_diverges_unseeded(mp):
    # At least one constrained scenario must diverge across repeats.
    diverged = any(
        _repeats(PIBTSimulation, mp(m), 0, indep=True) > 1
        for m in ("medium", "dense")
    )
    assert diverged, "standard PIBT should diverge under unseeded tie-breaks"


def test_det_pibt_reproducible_unseeded(mp):
    for m in ("small", "medium", "dense"):
        assert _repeats(PIBTDetSimulation, mp(m), 0, indep=True) == 1


def test_ours_reproducible(mp):
    for m in ("small", "medium", "dense"):
        assert _repeats(Simulation, mp(m), 0, indep=False) == 1
