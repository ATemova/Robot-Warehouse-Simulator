from grid import Grid
from robot import Robot
from task import Task
from scheduler import Scheduler
import time

class Simulation:
    def __init__(self):
        self.grid = Grid.from_file("maps/warehouse.txt")

        self.robots = [
            Robot(1, 1, self.grid),
            Robot(1, 3, self.grid),
        ]

        self.scheduler = Scheduler()

        self.scheduler.add_task(Task((2, 1), (8, 1)))
        self.scheduler.add_task(Task((2, 3), (8, 3)))
        self.scheduler.add_task(Task((3, 1), (7, 3)))

    def run(self):
        while True:
            self.scheduler.assign_tasks(self.robots)

            all_done = True
            for robot in self.robots:
                robot.step()
                if robot.state != robot.IDLE:
                    all_done = False

            self.draw()
            time.sleep(0.4)

            if all_done and not self.scheduler.task_queue:
                break

        print("All tasks completed!")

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

                if robot_here:
                    continue

                row += self.grid.grid[y][x]

            print(row)

        print("Robot states:", [r.state for r in self.robots])
        print("Pending tasks:", len(self.scheduler.task_queue))
        print()