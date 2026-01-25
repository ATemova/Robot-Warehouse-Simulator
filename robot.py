class Robot:
    def __init__(self, x, y, grid):
        if not grid.is_free(x, y):
            raise ValueError("Robot must start on a free cell")

        self.x = x
        self.y = y
        self.grid = grid

    def move(self, dx, dy):
        new_x = self.x + dx
        new_y = self.y + dy

        if self.grid.is_free(new_x, new_y):
            self.x = new_x
            self.y = new_y
            return True

        return False

    def position(self):
        return self.x, self.y