class Grid:
    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = max(len(row) for row in grid)

    @classmethod
    def from_file(cls, filename):
        with open(filename, "r") as f:
            lines = [line.rstrip("\n") for line in f if line.strip()]

        max_width = max(len(line) for line in lines)

        # Normalizacija vrstic (da so vse enake dolžine)
        grid = [list(line.ljust(max_width, "#")) for line in lines]

        return cls(grid)

    # Preveri ali je koordinata znotraj mreže
    def in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    # Preveri ali je celica prosta
    def is_free(self, x, y):
        return self.in_bounds(x, y) and self.grid[y][x] != "#"

    # Vrne sosednje celice (4-smerno gibanje)
    def neighbors(self, x, y):
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

        result = []
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            if self.is_free(nx, ny):
                result.append((nx, ny))

        return result