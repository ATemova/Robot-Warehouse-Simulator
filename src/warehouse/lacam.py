"""LaCAM (Lazy Constraints Addition search for MAPF), Okumura AAAI 2023.

STAGE 1: a standalone one-shot solver. Given a graph, start configuration,
and goal configuration, it searches configuration space for a collision-free
plan. Successors are generated lazily via a low-level PIBT-style step
constrained to place chosen agents on chosen vertices.

This module is deliberately self-contained and instrumented for validation
(see tests/test_lacam.py). It is NOT wired into the simulator until its
correctness tests pass -- a wrong baseline is worse than no baseline.

Reference: K. Okumura, "LaCAM: Search-Based Algorithm for Quick Multi-Agent
Pathfinding," AAAI 2023.
"""
import random
from collections import deque, defaultdict


# ---- distance oracle (BFS from each goal) ---------------------------------

class DistTable:
    def __init__(self, grid):
        self.grid = grid
        self._cache = {}

    def field(self, goal):
        f = self._cache.get(goal)
        if f is None:
            f = {goal: 0}
            q = deque([goal])
            while q:
                u = q.popleft()
                for v in self.grid.neighbors(*u):
                    if v not in f:
                        f[v] = f[u] + 1
                        q.append(v)
            self._cache[goal] = f
        return f

    def d(self, cell, goal):
        return self.field(goal).get(cell, 10 ** 9)


# ---- low-level PIBT configuration generator -------------------------------

def _pibt_config(grid, dist, config, goals, priorities, constraints, rng):
    """Produce a next configuration from `config` toward `goals`.

    `constraints` is a dict agent_index -> forced next vertex (from the
    high-level search). Returns a dict agent_index -> next vertex, or None
    if no valid configuration consistent with the constraints exists.
    Prevents vertex and swap collisions. Standard PIBT recursion.
    """
    n = len(config)
    occupied_now = {config[i]: i for i in range(n)}
    reserved = {}          # next vertex -> agent index
    decided = {}           # agent index -> next vertex

    order = sorted(range(n), key=lambda i: priorities[i], reverse=True)

    def candidates(i):
        cur = config[i]
        cands = list(grid.neighbors(*cur)) + [cur]
        # sort by distance to this agent's goal
        cands.sort(key=lambda v: dist.d(v, goals[i]))
        # deterministic-vs-random tie handling among equal-distance cells
        out = []
        k = 0
        while k < len(cands):
            j = k
            dv = dist.d(cands[k], goals[i])
            while j < len(cands) and dist.d(cands[j], goals[i]) == dv:
                j += 1
            grp = cands[k:j]
            if len(grp) > 1 and rng is not None:
                rng.shuffle(grp)
            elif len(grp) > 1:
                grp.sort()
            out.extend(grp)
            k = j
        return out

    def pibt(i, pusher):
        # honor a high-level constraint if present
        forced = constraints.get(i)
        cand_list = [forced] if forced is not None else candidates(i)
        for v in cand_list:
            if v not in grid_free_set:      # blocked cell
                continue
            if v in reserved:
                continue
            if pusher is not None and v == config[pusher]:
                continue                    # swap avoidance
            reserved[v] = i
            occ = occupied_now.get(v)
            if occ is not None and occ != i and occ not in decided:
                if pibt(occ, i):
                    decided[i] = v
                    return True
                # occupant could not move out of the way. If the occupant is
                # the pusher's cell we have a rotation cycle: allow i to take v
                # anyway (the cycle rotates as a unit -- vacated simultaneously).
                if _in_rotation(occ, i):
                    decided[i] = v
                    return True
                del reserved[v]
                continue
            decided[i] = v
            return True
        # no move: stay
        cur = config[i]
        if cur in reserved and reserved[cur] != i:
            return False
        reserved[cur] = i
        decided[i] = cur
        return True

    def _in_rotation(occ, i):
        # occ wants i's current cell (directly or transitively via reserved),
        # i.e. following reserved-targets from occ leads back to config[i].
        target_cell = config[i]
        seen_local = set()
        cur = occ
        while cur is not None and cur not in seen_local:
            seen_local.add(cur)
            want = decided.get(cur)
            if want is None:
                # cur's tentative reservation
                want = next((vv for vv, rr in reserved.items() if rr == cur),
                            None)
            if want == target_cell:
                return True
            cur = occupied_now.get(want) if want is not None else None
        return False

    grid_free_set = getattr(grid, "_free_set", None)
    if grid_free_set is None:
        grid_free_set = {(x, y) for y in range(grid.height)
                         for x in range(grid.width) if grid.is_free(x, y)}
        grid._free_set = grid_free_set

    for i in order:
        if i not in decided:
            if not pibt(i, None):
                return None
    return dict(decided)


# ---- high-level LaCAM search ----------------------------------------------

class _LowNode:
    """A low-level search node: a partial constraint (who is pinned where),
    expanded lazily over one agent's candidate vertices at a time."""
    __slots__ = ("who", "where", "depth")

    def __init__(self, who, where, depth):
        self.who = who        # list of agent indices constrained
        self.where = where    # list of vertices they are pinned to
        self.depth = depth    # index into the high-level node's agent order


class _HighNode:
    __slots__ = ("config", "parent", "order", "low", "low_seen")

    def __init__(self, config, parent, dist, goals):
        self.config = config
        self.parent = parent
        idx = list(range(len(config)))
        idx.sort(key=lambda i: dist.d(config[i], goals[i]), reverse=True)
        self.order = idx
        # low-level open list starts with the empty constraint
        self.low = deque([_LowNode([], [], 0)])
        self.low_seen = set()


def solve(grid, starts, goals, max_iter=1000000, deterministic=True, seed=0):
    """Return a plan (list of configuration tuples) or None if unsolved.

    Faithful two-level LaCAM: the high level searches configurations; each
    high node owns a low-level constraint tree that is expanded lazily, one
    agent at a time, so every relevant successor configuration can be
    generated before the node is discarded. This is what makes the search
    complete on tight instances (e.g. ring rotations).

    deterministic=True uses canonical tie-breaking (reproducible);
    False uses random tie-breaking with `seed`.
    """
    dist = DistTable(grid)
    rng = None if deterministic else random.Random(seed)
    n = len(starts)
    start = tuple(starts)
    goal = tuple(goals)

    priorities = [dist.d(start[i], goals[i]) for i in range(n)]
    root = _HighNode(start, None, dist, goals)
    open_stack = [root]
    explored = {start: root}

    it = 0
    while open_stack and it < max_iter:
        it += 1
        node = open_stack[-1]

        if node.config == goal:
            plan = []
            cur = node
            while cur is not None:
                plan.append(cur.config)
                cur = cur.parent
            plan.reverse()
            return plan

        if not node.low:
            open_stack.pop()             # constraint tree exhausted
            continue

        low = node.low.popleft()

        # Expand this low node: enqueue children that pin the next agent in
        # order to each of its candidate vertices (lazy constraint addition).
        if low.depth < n:
            i = node.order[low.depth]
            cur = node.config[i]
            cands = list(grid.neighbors(*cur)) + [cur]
            cands.sort(key=lambda v: dist.d(v, goals[i]))
            for v in cands:
                child = _LowNode(low.who + [i], low.where + [v], low.depth + 1)
                node.low.append(child)

        # Generate a configuration consistent with this low node's constraints.
        constraints = {low.who[k]: low.where[k] for k in range(len(low.who))}
        nxt = _pibt_config(grid, dist, list(node.config), list(goal),
                           priorities, constraints, rng)
        if nxt is None:
            continue
        cfg = tuple(nxt[i] for i in range(n))
        if _has_collision(node.config, cfg):
            continue
        if cfg in explored:
            continue
        child = _HighNode(cfg, node, dist, goals)
        explored[cfg] = child
        open_stack.append(child)
        for i in range(n):
            priorities[i] = (priorities[i] + 1) if cfg[i] != goal[i] else 0

    return None


def _has_collision(prev, nxt):
    n = len(prev)
    if len(set(nxt)) != n:              # vertex collision
        return True
    for i in range(n):                  # swap collision
        for j in range(i + 1, n):
            if nxt[i] == prev[j] and nxt[j] == prev[i]:
                return True
    return False