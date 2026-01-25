import pygame
import math

CELL_SIZE = 38
HUD_WIDTH = 280

ROBOT_COLORS = [
    (230, 80, 80),
    (80, 160, 230),
    (80, 200, 120),
    (200, 160, 60),
    (180, 100, 200),
]

COLORS = {
    "wall": (50, 50, 50),
    "free": (245, 245, 245),
    "pickup": (0, 200, 0),
    "dropoff": (200, 80, 80),
    "grid": (210, 210, 210),
    "hud_bg": (30, 30, 30),
    "hud_text": (230, 230, 230),
}


class Renderer:
    def __init__(self, grid):
        pygame.init()
        pygame.font.init()

        self.grid = grid
        self.font = pygame.font.SysFont("consolas", 17)

        self.world_w = grid.width * CELL_SIZE
        self.world_h = grid.height * CELL_SIZE

        self.screen = pygame.display.set_mode(
            (self.world_w + HUD_WIDTH, self.world_h)
        )
        pygame.display.set_caption("Robot Warehouse — Trajectory View")

        self.clock = pygame.time.Clock()

    def draw(self, robots, tasks, time_step):
        self.screen.fill(COLORS["free"])

        self._draw_grid()
        self._draw_tasks(tasks)
        self._draw_trajectories(robots)
        self._draw_planned_paths(robots)
        self._draw_robots(robots)
        self._draw_hud(robots, tasks, time_step)

        pygame.display.flip()
        self.clock.tick(12)

    # ---------- WORLD ----------

    def _draw_grid(self):
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)

                if self.grid.grid[y][x] == "#":
                    pygame.draw.rect(self.screen, COLORS["wall"], rect)
                else:
                    pygame.draw.rect(self.screen, COLORS["free"], rect)

                pygame.draw.rect(self.screen, COLORS["grid"], rect, 1)

    def _draw_tasks(self, tasks):
        for t in tasks:
            if t.completed:
                continue

            px, py = t.pickup
            dx, dy = t.dropoff

            pygame.draw.rect(
                self.screen, COLORS["pickup"],
                pygame.Rect(px * CELL_SIZE, py * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            )
            pygame.draw.rect(
                self.screen, COLORS["dropoff"],
                pygame.Rect(dx * CELL_SIZE, dy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            )

    # ---------- TRAJECTORIES ----------

    def _draw_trajectories(self, robots):
        for robot in robots:
            color = ROBOT_COLORS[(robot.id - 1) % len(ROBOT_COLORS)]

            # Convert grid → screen coords
            points = [
                (
                    x * CELL_SIZE + CELL_SIZE // 2,
                    y * CELL_SIZE + CELL_SIZE // 2
                )
                for x, y in robot.history
            ]

            # Dashed path
            if len(points) > 1:
                self._draw_dashed(points, color, width=2)

            # Draw numbered nodes
            for i, (x, y) in enumerate(robot.history):
                if i % 3 == 0:
                    self._draw_labeled_point(
                        x, y, color, str(robot.id)
                    )

    def _draw_planned_paths(self, robots):
        for robot in robots:
            if not robot.path:
                continue

            color = ROBOT_COLORS[(robot.id - 1) % len(ROBOT_COLORS)]

            points = [
                (
                    x * CELL_SIZE + CELL_SIZE // 2,
                    y * CELL_SIZE + CELL_SIZE // 2
                )
                for x, y in robot.path
            ]

            if len(points) > 1:
                self._draw_dashed(points, color, width=1, alpha=120)

            # Label future nodes with letters
            for i, (x, y) in enumerate(robot.path[:5]):
                label = chr(ord("A") + i)
                self._draw_labeled_point(x, y, color, label)

    def _draw_robots(self, robots):
        for robot in robots:
            rx, ry = robot.position()
            color = ROBOT_COLORS[(robot.id - 1) % len(ROBOT_COLORS)]

            pygame.draw.circle(
                self.screen,
                color,
                (
                    rx * CELL_SIZE + CELL_SIZE // 2,
                    ry * CELL_SIZE + CELL_SIZE // 2,
                ),
                CELL_SIZE // 3,
            )

    # ---------- HUD ----------

    def _draw_hud(self, robots, tasks, time_step):
        x = self.world_w
        pygame.draw.rect(
            self.screen, COLORS["hud_bg"],
            pygame.Rect(x, 0, HUD_WIDTH, self.world_h)
        )

        y = 20
        self._text("SIMULATION", x + 10, y)
        y += 30
        self._text(f"Time: {time_step}", x + 10, y)
        y += 30
        self._text(
            f"Pending tasks: {sum(not t.completed for t in tasks)}",
            x + 10, y
        )
        y += 30

        self._text("ROBOTS", x + 10, y)
        y += 25

        for r in robots:
            self._text(f"R{r.id}: {r.state}", x + 10, y)
            y += 22

    # ---------- HELPERS ----------

    def _text(self, text, x, y):
        self.screen.blit(
            self.font.render(text, True, COLORS["hud_text"]),
            (x, y)
        )

    def _draw_dashed(self, points, color, width=2, alpha=255):
        surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        dash_len = 5

        for i in range(len(points) - 1):
            start = points[i]
            end = points[i + 1]
            dist = math.dist(start, end)
            steps = int(dist / dash_len)

            for s in range(steps):
                if s % 2 == 0:
                    t1 = s / steps
                    t2 = (s + 1) / steps
                    x1 = start[0] + (end[0] - start[0]) * t1
                    y1 = start[1] + (end[1] - start[1]) * t1
                    x2 = start[0] + (end[0] - start[0]) * t2
                    y2 = start[1] + (end[1] - start[1]) * t2

                    pygame.draw.line(
                        surface,
                        (*color, alpha),
                        (x1, y1),
                        (x2, y2),
                        width,
                    )

        self.screen.blit(surface, (0, 0))

    def _draw_labeled_point(self, x, y, color, label):
        px = x * CELL_SIZE + CELL_SIZE // 2
        py = y * CELL_SIZE + CELL_SIZE // 2

        pygame.draw.circle(self.screen, color, (px, py), 6)

        text = self.font.render(label, True, (0, 0, 0))
        self.screen.blit(text, (px + 8, py - 8))