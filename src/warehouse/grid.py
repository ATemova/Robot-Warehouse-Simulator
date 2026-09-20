"""Warehouse grid: free/blocked cells, 4-neighbour adjacency, and loading
from native `.txt` maps or MovingAI/Stern `.map` files."""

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
            raw = [line.rstrip("\n") for line in f]

        # MovingAI/Stern benchmark format: a header of
        #   type octile / height H / width W / map
        # followed by H rows using '.' (free), '@','O','T' (blocked).
        if raw and raw[0].strip().lower().startswith("type"):
            hdr = {}
            body_start = 0
            for i, line in enumerate(raw):
                key = line.strip().split(" ")[0].lower()
                if key == "map":
                    body_start = i + 1
                    break
                if key in ("height", "width"):
                    hdr[key] = int(line.strip().split()[1])
            h = hdr.get("height", len(raw) - body_start)
            body = raw[body_start:body_start + h]
            grid = [[("#" if c in "@OTt" else ".") for c in row]
                    for row in body]
            max_width = max((len(r) for r in grid), default=0)
            grid = [r + ["#"] * (max_width - len(r)) for r in grid]
            return cls(grid)

        # Native format: '#' obstacles, everything else free.
        lines = [line for line in raw if line.strip()]
        if not lines:
            raise ValueError(f"Map file '{filename}' is empty")
        max_width = max(len(line) for line in lines)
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
