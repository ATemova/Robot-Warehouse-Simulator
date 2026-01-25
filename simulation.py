from grid import Grid

class Simulation:
    def __init__(self):
        self.grid = Grid.from_file("maps/warehouse.txt")
        print("Simulation initialized")

    def run(self):
        print("Warehouse grid:")
        self.grid.draw()