from collections import deque

def bfs(grid, start, goal):
    queue = deque([start])
    came_from = {start: None}

    while queue:
        current = queue.popleft()

        if current == goal:
            break

        x, y = current
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = x + dx, y + dy
            next_cell = (nx, ny)

            if next_cell not in came_from and grid.is_free(nx, ny):
                queue.append(next_cell)
                came_from[next_cell] = current

    if goal not in came_from:
        return []

    # Reconstruct path
    path = []
    cur = goal
    while cur != start:
        path.append(cur)
        cur = came_from[cur]
    path.reverse()

    return path