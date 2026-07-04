"""Unit tests for the deterministic conflict resolver.

These pin down the safety guarantees of Simulation._resolve_moves: it must
prevent vertex, stationary, and head-on-swap collisions, resolve ties by
lowest ID, and allow chains of followers to advance together.
"""
from warehouse.simulation import Simulation

# _resolve_moves is a pure function of (current, desired), so we can call it
# on a bare instance without running the full constructor.
_R = Simulation.__new__(Simulation)


def resolve(current, desired):
    return _R._resolve_moves(current, desired)


def test_swap_is_blocked():
    # A -> B's cell while B -> A's cell: neither may move.
    assert resolve({1: (0, 0), 2: (1, 0)}, {1: (1, 0), 2: (0, 0)}) == set()


def test_move_into_stationary_robot_is_blocked():
    # A wants B's cell; B stays put. A must not enter it.
    assert resolve({1: (0, 0), 2: (1, 0)}, {1: (1, 0), 2: (1, 0)}) == set()


def test_vertex_tie_resolved_by_lowest_id():
    # Two robots want the same empty cell -> lowest ID wins.
    assert resolve({1: (0, 0), 2: (2, 0)}, {1: (1, 0), 2: (1, 0)}) == {1}


def test_follow_the_leader_both_move():
    # A -> B's cell, B -> empty cell ahead: both advance in one step.
    assert resolve({1: (0, 0), 2: (1, 0)}, {1: (1, 0), 2: (2, 0)}) == {1, 2}


def test_blocked_train_no_one_moves():
    # A -> B, B -> C's cell, C stays: the whole chain is blocked, no move.
    current = {1: (0, 0), 2: (1, 0), 3: (2, 0)}
    desired = {1: (1, 0), 2: (2, 0), 3: (2, 0)}
    assert resolve(current, desired) == set()
