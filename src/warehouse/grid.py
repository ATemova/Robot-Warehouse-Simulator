class Grid:
    """Static 2D occupancy grid loaded from a text map.

    Cells marked '#' are obstacles; every other character is free space.
    Coordinates are (x, y) with x = column, y = row.
    """

    # Canonical neighbour order: up, right, down, left.
    # A fixed order is what makes BFS return a unique shortest path,
    # which is the basis of the determinism guarantee.
    _DIRECTIONS = ((0, -1), (1, 0), (0, 1), (-1, 0))

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = max(len(row) for row in grid) if grid else 0
        # Cells temporarily treated as obstacles during deadlock recovery.
        self._blocked = set()

    @classmethod
    def from_file(cls, filename):
        with open(filename, "r") as f:
            lines = [line.rstrip("\n") for line in f if line.strip()]

        if not lines:
            raise ValueError(f"Map file '{filename}' is empty")

        max_width = max(len(line) for line in lines)

        # Pad every row to the same width with obstacles so the grid is
        # rectangular regardless of trailing-whitespace differences.
        grid = [list(line.ljust(max_width, "#")) for line in lines]
        return cls(grid)

    def in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def is_free(self, x, y):
        if (x, y) in self._blocked:
            return False
        return self.in_bounds(x, y) and self.grid[y][x] != "#"

    def block(self, cell):
        """Temporarily mark a cell as an obstacle (deadlock recovery)."""
        self._blocked.add(cell)

    def unblock(self, cell):
        self._blocked.discard(cell)

    def neighbors(self, x, y):
        """Return free 4-connected neighbours in canonical order."""
        result = []
        for dx, dy in self._DIRECTIONS:
            nx, ny = x + dx, y + dy
            if self.is_free(nx, ny):
                result.append((nx, ny))
        return result
