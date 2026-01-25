from pathfinding import bfs

class Robot:
    def __init__(self, x, y, grid):
        if not grid.is_free(x, y):
            raise ValueError("Robot must start on a free cell")

        self.x = x
        self.y = y
        self.grid = grid
        self.path = []

    def set_target(self, target):
        self.path = bfs(self.grid, self.position(), target)

    def step(self):
        if self.path:
            self.x, self.y = self.path.pop(0)

    def position(self):
        return self.x, self.y