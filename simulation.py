from grid import Grid
from robot import Robot
import time

class Simulation:
    def __init__(self):
        self.grid = Grid.from_file("maps/warehouse.txt")
        self.robot = Robot(1, 1, self.grid)
        print("Simulation initialized")

    def run(self):
        print("Starting simulation...")

        moves = [
            (1, 0),   # right
            (1, 0),   # right
            (0, 1),   # down
            (0, 1),   # down
            (-1, 0),  # left
            (0, -1),  # up
        ]

        for dx, dy in moves:
            self.robot.move(dx, dy)
            self.draw()
            time.sleep(0.5)

    def draw(self):
        for y in range(self.grid.height):
            row = ""
            for x in range(self.grid.width):
                if (x, y) == self.robot.position():
                    row += "R"
                else:
                    row += self.grid.grid[y][x]
            print(row)
        print()