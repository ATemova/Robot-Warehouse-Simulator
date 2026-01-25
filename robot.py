from pathfinding import bfs


class Robot:
    IDLE = "IDLE"
    TO_PICKUP = "TO_PICKUP"
    TO_DROPOFF = "TO_DROPOFF"

    def __init__(self, x, y, grid, robot_id):
        if not grid.is_free(x, y):
            raise ValueError("Robot must start on a free cell")

        self.id = robot_id
        self.x = x
        self.y = y
        self.grid = grid

        # FSM state
        self.state = Robot.IDLE
        self.task = None
        self.path = []

        # Metrics
        self.steps_taken = 0
        self.idle_time = 0
        self.tasks_completed = 0

        # Trajectory history (for visualization only)
        self.history = [(self.x, self.y)]

    # ---------- Task handling ----------

    def assign_task(self, task):
        self.task = task
        self.state = Robot.TO_PICKUP
        self.path = bfs(self.grid, self.position(), task.pickup)

    # ---------- Movement & planning ----------

    def next_position(self):
        if self.path:
            return self.path[0]
        return self.position()

    def move(self):
        if self.path:
            self.x, self.y = self.path.pop(0)
            self.steps_taken += 1
            self.history.append(self.position())

        if not self.path:
            if self.state == Robot.TO_PICKUP:
                self.state = Robot.TO_DROPOFF
                self.path = bfs(self.grid, self.position(), self.task.dropoff)

            elif self.state == Robot.TO_DROPOFF:
                self.task.completed = True
                self.tasks_completed += 1
                self.task = None
                self.state = Robot.IDLE

    # ---------- Deadlock support ----------

    def force_replan(self):
        if self.task is None:
            return

        if self.state == Robot.TO_PICKUP:
            target = self.task.pickup
        elif self.state == Robot.TO_DROPOFF:
            target = self.task.dropoff
        else:
            return

        self.path = bfs(self.grid, self.position(), target)

    # ---------- Metrics ----------

    def tick_idle(self):
        if self.state == Robot.IDLE:
            self.idle_time += 1

    # ---------- Utilities ----------

    def position(self):
        return self.x, self.y