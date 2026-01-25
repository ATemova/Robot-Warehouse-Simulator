import pygame

CELL_SIZE = 50
COLORS = {
    "wall": (40, 40, 40),
    "free": (240, 240, 240),
    "robot": (0, 120, 255),
    "pickup": (0, 200, 0),
    "dropoff": (200, 80, 80),
    "grid": (200, 200, 200),
}

class Renderer:
    def __init__(self, grid):
        pygame.init()

        self.grid = grid
        self.width = grid.width * CELL_SIZE
        self.height = grid.height * CELL_SIZE

        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Robot Warehouse Simulator")

        self.clock = pygame.time.Clock()

    def draw(self, robots, tasks):
        self.screen.fill(COLORS["free"])

        # Draw grid cells
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                rect = pygame.Rect(
                    x * CELL_SIZE,
                    y * CELL_SIZE,
                    CELL_SIZE,
                    CELL_SIZE,
                )

                if self.grid.grid[y][x] == "#":
                    pygame.draw.rect(self.screen, COLORS["wall"], rect)
                else:
                    pygame.draw.rect(self.screen, COLORS["free"], rect)

                pygame.draw.rect(self.screen, COLORS["grid"], rect, 1)

        # Draw tasks
        for task in tasks:
            if not task.completed:
                px, py = task.pickup
                dx, dy = task.dropoff

                pygame.draw.rect(
                    self.screen,
                    COLORS["pickup"],
                    pygame.Rect(px * CELL_SIZE, py * CELL_SIZE, CELL_SIZE, CELL_SIZE),
                )

                pygame.draw.rect(
                    self.screen,
                    COLORS["dropoff"],
                    pygame.Rect(dx * CELL_SIZE, dy * CELL_SIZE, CELL_SIZE, CELL_SIZE),
                )

        # Draw robots
        for robot in robots:
            rx, ry = robot.position()
            pygame.draw.circle(
                self.screen,
                COLORS["robot"],
                (
                    rx * CELL_SIZE + CELL_SIZE // 2,
                    ry * CELL_SIZE + CELL_SIZE // 2,
                ),
                CELL_SIZE // 3,
            )

        pygame.display.flip()
        self.clock.tick(10)