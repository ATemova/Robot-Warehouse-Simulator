"""Centralized task allocator: assigns each idle robot its nearest available
task by BFS distance."""

class Scheduler:
    """Centralised task dispatcher.

    Assignment is deterministic: idle robots are considered in ID order, and
    the 'nearest' strategy breaks ties toward the earliest-created task.
    """

    FIFO = "fifo"
    NEAREST = "nearest"

    def __init__(self, strategy="nearest"):
        self.task_queue = []
        self.strategy = strategy

    def add_task(self, task):
        self.task_queue.append(task)

    def assign_tasks(self, robots):
        idle_robots = sorted(
            (r for r in robots if r.state == r.IDLE), key=lambda r: r.id
        )
        if not idle_robots or not self.task_queue:
            return

        if self.strategy == Scheduler.FIFO:
            self._assign_fifo(idle_robots)
        else:
            self._assign_nearest(idle_robots)

    def _assign_fifo(self, robots):
        for robot in robots:
            if not self.task_queue:
                return
            task = self.task_queue.pop(0)
            task.status = "ASSIGNED"
            robot.assign_task(task)

    def _assign_nearest(self, robots):
        remaining = self.task_queue[:]
        self.task_queue = []

        for robot in robots:
            if not remaining:
                break
            best = min(
                remaining,
                key=lambda t: (
                    abs(robot.x - t.pickup[0]) + abs(robot.y - t.pickup[1]),
                    t.id if t.id is not None else 0,
                ),
            )
            best.status = "ASSIGNED"
            robot.assign_task(best)
            remaining.remove(best)

        self.task_queue.extend(remaining)
