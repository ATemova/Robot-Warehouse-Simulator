from pathfinding import bfs

class Robot:
    IDLE = "IDLE"
    TO_PICKUP = "TO_PICKUP"
    TO_DROPOFF = "TO_DROPOFF"

    def __init__(self, x, y, grid):
        if not grid.is_free(x, y):
            raise ValueError("Robot must start on a free cell")

        self.x = x
        self.y = y
        self.grid = grid

        self.state = Robot.IDLE
        self.task = None
        self.path = []

    def assign_task(self, task):
        self.task = task
        self.state = Robot.TO_PICKUP
        self.path = bfs(self.grid, self.position(), task.pickup)

    def next_position(self):
        if self.path:
            return self.path[0]
        return self.position()

    def move(self):
        if self.path:
            self.x, self.y = self.path.pop(0)

        if not self.path:
            if self.state == Robot.TO_PICKUP:
                self.state = Robot.TO_DROPOFF
                self.path = bfs(self.grid, self.position(), self.task.dropoff)

            elif self.state == Robot.TO_DROPOFF:
                self.task.completed = True
                self.task = None
                self.state = Robot.IDLE

    def position(self):
        return self.x, self.y