class Scheduler:
    FIFO = "fifo"
    NEAREST = "nearest"

    def __init__(self, strategy="nearest"):
        self.task_queue = []
        self.strategy = strategy

    def add_task(self, task):
        self.task_queue.append(task)

    def assign_tasks(self, robots):
        idle_robots = [r for r in robots if r.state == r.IDLE]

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
        remaining_tasks = self.task_queue[:]
        self.task_queue = []

        for robot in robots:
            if not remaining_tasks:
                break

            best_task = min(
                remaining_tasks,
                key=lambda t: abs(robot.x - t.pickup[0]) + abs(robot.y - t.pickup[1])
            )

            best_task.status = "ASSIGNED"  
            robot.assign_task(best_task)

            remaining_tasks.remove(best_task)

        self.task_queue.extend(remaining_tasks)