from pathfinding import bfs, astar


class Robot:
    IDLE = "IDLE"
    TO_PICKUP = "TO_PICKUP"
    TO_DROPOFF = "TO_DROPOFF"

    def __init__(self, x, y, grid, robot_id, algorithm="astar"):
        if not grid.is_free(x, y):
            raise ValueError("Robot must start on a free cell")

        self.id = robot_id
        self.x = x
        self.y = y
        self.grid = grid

        self.algorithm = algorithm

        self.state = Robot.IDLE
        self.task = None

        self.path = []
        self.last_path = []
        self._path_index = 0

        self.steps_taken = 0
        self.idle_time = 0
        self.tasks_completed = 0

        self.history = [(self.x, self.y)]

    def assign_task(self, task):
        self.task = task
        self.state = Robot.TO_PICKUP
        self._plan_path(task.pickup)

    def _plan_path(self, target):
        if self.algorithm == "bfs":
            new_path = bfs(self.grid, self.position(), target)
        else:
            new_path = astar(self.grid, self.position(), target)

        self.path = new_path if new_path else []
        self.last_path = self.path.copy()
        self._path_index = 0

    def next_position(self):
        if self._path_index < len(self.path):
            return self.path[self._path_index]
        return self.position()

    def move(self):
        if self._path_index < len(self.path):
            self.x, self.y = self.path[self._path_index]
            self._path_index += 1

            self.steps_taken += 1
            self.history.append(self.position())

        if self._path_index >= len(self.path):
            self._handle_state_transition()

    def _handle_state_transition(self):
        if self.state == Robot.TO_PICKUP:
            self.state = Robot.TO_DROPOFF
            self._plan_path(self.task.dropoff)

        elif self.state == Robot.TO_DROPOFF:
            if self.task:
                self.task.completed = True
                self.task.status = "COMPLETED"  

            self.tasks_completed += 1

            self.task = None
            self.state = Robot.IDLE

            self.path = []
            self._path_index = 0

    def force_replan(self):
        if self.task is None:
            return

        if self.state == Robot.TO_PICKUP:
            target = self.task.pickup
        elif self.state == Robot.TO_DROPOFF:
            target = self.task.dropoff
        else:
            return

        self._plan_path(target)

    def tick_idle(self):
        if self.state == Robot.IDLE:
            self.idle_time += 1

    def position(self):
        return self.x, self.y