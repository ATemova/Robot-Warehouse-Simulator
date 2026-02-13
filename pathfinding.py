from collections import deque


def bfs(grid, start, goal):
    """
    Breadth-First Search on grid.

    Returns:
        list of cells from start (excluded) to goal (included)
        or [] if unreachable.
    """

    if start == goal:
        return []

    queue = deque([start])
    came_from = {start: None}

    while queue:
        current = queue.popleft()

        if current == goal:
            break

        x, y = current

        # 4-connected grid
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = x + dx, y + dy

            # -------- BOUNDARY CHECK --------
            if nx < 0 or ny < 0:
                continue
            if nx >= grid.width or ny >= grid.height:
                continue

            # -------- OBSTACLE CHECK --------
            if not grid.is_free(nx, ny):
                continue

            next_cell = (nx, ny)

            if next_cell not in came_from:
                queue.append(next_cell)
                came_from[next_cell] = current

    # -------- GOAL NOT REACHED --------
    if goal not in came_from:
        return []

    # -------- RECONSTRUCT PATH --------
    path = []
    cur = goal
    while cur != start:
        path.append(cur)
        cur = came_from[cur]

    path.reverse()
    return path