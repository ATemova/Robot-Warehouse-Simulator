from grid import Grid
from robot import Robot
import time

class Simulation:
    def __init__(self):
        self.grid = Grid.from_file("maps/warehouse.txt")
        self.robot = Robot(1, 1, self.grid)
        self.target = (8, 3)
        self.robot.set_target(self.target)

    def run(self):
        while self.robot.position() != self.target:
            self.draw()
            self.robot.step()
            time.sleep(0.4)

        self.draw()
        print("Target reached!")

    def draw(self):
        for y in range(self.grid.height):
            row = ""
            for x in range(self.grid.width):
                if (x, y) == self.robot.position():
                    row += "R"
                elif (x, y) == self.target:
                    row += "T"
                else:
                    row += self.grid.grid[y][x]
            print(row)
        print()