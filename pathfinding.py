from collections import deque
import heapq

# path reconstruction
def reconstruct_path(came_from, start, goal):
    path = []
    cur = goal

    while cur != start:
        path.append(cur)
        cur = came_from[cur]

    path.reverse()
    return path

# BFS (baseline)
def bfs(grid, start, goal):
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
                queue.append(neighbor)
                came_from[neighbor] = current

    return []

# A* algorithm
def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar(grid, start, goal):
    if start == goal:
        return []

    open_set = []
    heapq.heappush(open_set, (0, start))

    came_from = {start: None}
    g_score = {start: 0}

    while open_set:
        _, current = heapq.heappop(open_set)

        if current == goal:
            return reconstruct_path(came_from, start, goal)

        for neighbor in grid.neighbors(*current):
            tentative_g = g_score[current] + 1

            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                g_score[neighbor] = tentative_g
                f_score = tentative_g + manhattan(neighbor, goal)

                heapq.heappush(open_set, (f_score, neighbor))
                came_from[neighbor] = current

    return []