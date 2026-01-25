import os

class Grid:
    WALL = "#"
    FREE = "."

    def __init__(self, grid):
        if not grid:
            raise ValueError("Grid is empty. Check the warehouse map file.")

        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0])

    @classmethod
    def from_file(cls, filepath):
        # Resolve path relative to THIS file (grid.py)
        base_dir = os.path.dirname(__file__)
        full_path = os.path.join(base_dir, filepath)

        grid = []

        with open(full_path, "r") as f:
            for line in f:
                line = line.rstrip("\n")
                if line.strip():
                    grid.append(list(line))

        if not grid:
            raise ValueError(f"Map file '{full_path}' is empty or invalid")

        return cls(grid)

    def is_within_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def is_free(self, x, y):
        return self.is_within_bounds(x, y) and self.grid[y][x] == self.FREE

    def draw(self):
        for row in self.grid:
            print("".join(row))