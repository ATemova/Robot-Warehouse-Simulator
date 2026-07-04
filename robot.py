from pathfinding import bfs, astar


class Robot:
    """A single agent driven by a small finite state machine.

    States: IDLE -> TO_PICKUP -> TO_DROPOFF -> IDLE.

    Two distinct kinds of inactivity are tracked separately:
      * idle_time  -- steps with no task assigned.
      * wait_time  -- steps where the robot HAS a task but could not advance
                      (blocked by a conflict). This is the quantity the paper
                      reports as W; instrumenting it here is what lets the
                      metric be measured rather than approximated by idle_time.
    """

    IDLE = "IDLE"
    TO_PICKUP = "TO_PICKUP"
    TO_DROPOFF = "TO_DROPOFF"

    def __init__(self, x, y, grid, robot_id, algorithm="bfs"):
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
        self.wait_time = 0
        self.tasks_completed = 0

        self.history = [(self.x, self.y)]

    # ---- planning ----------------------------------------------------

    def assign_task(self, task):
        self.task = task
        self.state = Robot.TO_PICKUP
        self._plan_path(task.pickup)

    def _plan_path(self, target):
        planner = bfs if self.algorithm == "bfs" else astar
        new_path = planner(self.grid, self.position(), target)
        self.path = new_path if new_path else []
        self.last_path = self.path.copy()
        self._path_index = 0

    def force_replan(self):
        """Re-plan toward the current target (used by deadlock recovery)."""
        if self.task is None:
            return
        if self.state == Robot.TO_PICKUP:
            self._plan_path(self.task.pickup)
        elif self.state == Robot.TO_DROPOFF:
            self._plan_path(self.task.dropoff)

    # ---- motion ------------------------------------------------------

    def next_position(self):
        """The cell this robot intends to enter next, or its current cell."""
        if self._path_index < len(self.path):
            return self.path[self._path_index]
        return self.position()

    def move(self):
        """Advance one cell along the current path."""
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

    # ---- accounting --------------------------------------------------

    def tick_idle(self):
        if self.state == Robot.IDLE:
            self.idle_time += 1

    def tick_wait(self):
        """Record a step spent blocked while carrying a task."""
        if self.state != Robot.IDLE:
            self.wait_time += 1

    def position(self):
        return self.x, self.y