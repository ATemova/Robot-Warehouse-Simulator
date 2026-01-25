from grid import Grid
from robot import Robot
from task import Task
from scheduler import Scheduler
import time
import csv

class Simulation:
    def __init__(self):
        self.grid = Grid.from_file("maps/warehouse.txt")

        self.robots = [
            Robot(1, 1, self.grid, robot_id=1),
            Robot(1, 3, self.grid, robot_id=2),
        ]

        self.scheduler = Scheduler()
        self.scheduler.add_task(Task((2, 1), (8, 1)))
        self.scheduler.add_task(Task((2, 3), (8, 3)))
        self.scheduler.add_task(Task((3, 1), (7, 3)))

        self.time_step = 0

    def run(self):
        while True:
            self.time_step += 1
            self.scheduler.assign_tasks(self.robots)

            reservations = {}
            for robot in self.robots:
                if robot.state != Robot.IDLE:
                    next_pos = robot.next_position()
                    reservations.setdefault(next_pos, []).append(robot)
                else:
                    robot.tick_idle()

            for robots in reservations.values():
                if len(robots) == 1:
                    robots[0].move()

            self.draw()
            time.sleep(0.3)

            if self.all_done():
                break

        self.export_metrics()
        print("Simulation finished with metrics exported.")

    def all_done(self):
        if self.scheduler.task_queue:
            return False
        return all(robot.state == Robot.IDLE for robot in self.robots)

    def export_metrics(self):
        with open("metrics.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "robot_id",
                "steps_taken",
                "idle_time",
                "tasks_completed"
            ])

            for robot in self.robots:
                writer.writerow([
                    robot.id,
                    robot.steps_taken,
                    robot.idle_time,
                    robot.tasks_completed
                ])

    def draw(self):
        for y in range(self.grid.height):
            row = ""
            for x in range(self.grid.width):
                pos = (x, y)

                robot_here = False
                for r in self.robots:
                    if pos == r.position():
                        row += "R"
                        robot_here = True
                        break

                if not robot_here:
                    row += self.grid.grid[y][x]

            print(row)

        print(f"Time step: {self.time_step}")
        print()