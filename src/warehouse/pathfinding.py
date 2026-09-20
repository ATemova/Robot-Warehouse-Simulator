"""Grid path planners: BFS (canonical neighbour order, unique shortest path)
and A*, plus distance-field helpers."""

import heapq
import itertools
from collections import deque


def reconstruct_path(came_from, start, goal):
    """Rebuild the path start->goal (excluding start) from a parent map."""
    path = []
    cur = goal
    while cur != start:
        path.append(cur)
        cur = came_from[cur]
    path.reverse()
    return path


def bfs(grid, start, goal):
    """Breadth-first shortest path on an unweighted grid.

    Neighbours are expanded in the grid's canonical order, so the returned
    path is unique and reproducible for any (start, goal) pair.
    """
    if start == goal:
        return []

    queue = deque([start])
    came_from = {start: None}

    while queue:
        current = queue.popleft()
        if current == goal:
            return reconstruct_path(came_from, start, goal)

        for neighbor in grid.neighbors(*current):
            if neighbor not in came_from:
                came_from[neighbor] = current
                queue.append(neighbor)

    return []


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar(grid, start, goal):
    """A* with the Manhattan heuristic.

    A monotonically increasing counter is pushed into the priority-queue key
    so ties are broken by insertion order rather than by comparing (x, y)
    tuples. This keeps A* fully deterministic and avoids relying on
    coordinate ordering as an implicit tie-break.
    """
    if start == goal:
        return []

    counter = itertools.count()
    open_set = [(0, next(counter), start)]
    came_from = {start: None}
    g_score = {start: 0}

    while open_set:
        _, _, current = heapq.heappop(open_set)
        if current == goal:
            return reconstruct_path(came_from, start, goal)

        for neighbor in grid.neighbors(*current):
            tentative_g = g_score[current] + 1
            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                g_score[neighbor] = tentative_g
                f_score = tentative_g + manhattan(neighbor, goal)
                came_from[neighbor] = current
                heapq.heappush(open_set, (f_score, next(counter), neighbor))

    return []
