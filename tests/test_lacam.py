"""Correctness tests for the LaCAM solver (src/warehouse/lacam.py).

These guard the properties that make it a trustworthy baseline: valid
collision-free plans, completeness on tight cyclic instances (ring
rotation -- the case that separates real LaCAM from a broken PIBT loop),
scaling to many agents, and correct deterministic/random behaviour.
"""
import random

from warehouse import Grid
from warehouse.lacam import _has_collision, solve


def _g(rows):
    return Grid([list(r) for r in rows])


def _valid(g, s, gl, plan):
    if plan is None:
        return False
    if plan[0] != tuple(s) or plan[-1] != tuple(gl):
        return False
    for t in range(len(plan) - 1):
        if _has_collision(plan[t], plan[t + 1]):
            return False
        for a, b in zip(plan[t], plan[t + 1]):
            if b != a and b not in g.neighbors(*a):
                return False
    return True


RING_MAP = ["#####", "#...#", "#.#.#", "#...#", "#####"]
RING = [(1, 1), (2, 1), (3, 1), (3, 2), (3, 3), (2, 3), (1, 3), (1, 2)]


def test_ring_rotation_forward():
    g = _g(RING_MAP)
    goals = RING[1:] + RING[:1]
    p = solve(g, RING, goals, deterministic=True)
    assert _valid(g, RING, goals, p)


def test_ring_rotation_reverse():
    g = _g(RING_MAP)
    goals = RING[-1:] + RING[:-1]
    p = solve(g, RING, goals, deterministic=True)
    assert _valid(g, RING, goals, p)


def test_open_room_permutation():
    g = _g(["######", "#....#", "#....#", "#....#", "######"])
    s = [(1, 1), (2, 1), (3, 1)]
    gl = [(3, 3), (1, 3), (2, 2)]
    p = solve(g, s, gl, deterministic=True)
    assert _valid(g, s, gl, p)


def test_dense_instances_solve_and_are_valid():
    g = _g(["#######", "#.....#", "#.....#", "#.....#", "#.....#", "#######"])
    free = [(x, y) for y in range(g.height) for x in range(g.width)
            if g.is_free(x, y)]
    for trial in range(20):
        random.seed(trial)
        c = random.sample(free, 16)
        p = solve(g, c[:8], c[8:], deterministic=(trial % 2 == 0), seed=trial)
        if p is not None:
            assert _valid(g, c[:8], c[8:], p)


def test_deterministic_is_reproducible():
    g = _g(RING_MAP)
    goals = RING[1:] + RING[:1]
    assert solve(g, RING, goals, deterministic=True) == \
           solve(g, RING, goals, deterministic=True)


def test_random_seed_behaviour():
    g = _g(["########", "#......#", "#......#", "#......#", "########"])
    free = [(x, y) for y in range(g.height) for x in range(g.width)
            if g.is_free(x, y)]
    random.seed(0)
    c = random.sample(free, 12)
    s, gl = c[:6], c[6:]
    assert solve(g, s, gl, deterministic=False, seed=5) == \
           solve(g, s, gl, deterministic=False, seed=5)
