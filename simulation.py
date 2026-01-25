from grid import Grid
from robot import Robot
from task import Task
import time

class Simulation:
    def __init__(self):
        self.grid = Grid.from_file("maps/warehouse.txt")
        self.robot = Robot(1, 1, self.grid)

        self.task = Task(pickup=(2, 1), dropoff=(8, 3))
        self.robot.assign_task(self.task)

    def run(self):
        while not self.task.completed:
            self.draw()
            self.robot.step()
            time.sleep(0.4)

        self.draw()
        print("Task completed!")

    def draw(self):
        for y in range(self.grid.height):
            row = ""
            for x in range(self.grid.width):
                pos = (x, y)
                if pos == self.robot.position():
                    row += "R"
                elif pos == self.task.pickup:
                    row += "P"
                elif pos == self.task.dropoff:
                    row += "D"
                else:
                    row += self.grid.grid[y][x]
            print(row)
        print(f"Robot state: {self.robot.state}")
        print()