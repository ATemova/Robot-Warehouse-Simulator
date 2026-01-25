class Scheduler:
    def __init__(self):
        self.task_queue = []

    def add_task(self, task):
        self.task_queue.append(task)

    def assign_tasks(self, robots):
        for robot in robots:
            if robot.state == robot.IDLE and self.task_queue:
                task = self.task_queue.pop(0)
                robot.assign_task(task)