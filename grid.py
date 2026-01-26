class Grid:
    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = max(len(row) for row in grid)

    @classmethod
    def from_file(cls, filename):
        with open(filename, "r") as f:
            lines = [line.rstrip("\n") for line in f if line.strip()]

        # Normalize rows (pad with walls if needed)
        max_width = max(len(line) for line in lines)
        grid = [list(line.ljust(max_width, "#")) for line in lines]

        return cls(grid)

    def is_free(self, x, y):
        if y < 0 or y >= self.height:
            return False
        if x < 0 or x >= self.width:
            return False
        return self.grid[y][x] != "#"