import pygame
import math

# --------------------------------------------------
# VISUAL CONFIG
# --------------------------------------------------

MAX_CELL_SIZE = 70     # upper bound (for small maps)
MIN_CELL_SIZE = 20     # lower bound (for very large maps)
PADDING = 40           # margin to screen edges

ROBOT_COLORS = [
    (230, 80, 80),
    (80, 160, 230),
    (80, 200, 120),
    (200, 160, 60),
    (180, 100, 200),
]

OBSTACLE_COLOR = (90, 90, 90)
BACKGROUND_COLOR = (255, 255, 255)

# --------------------------------------------------
# RENDERER
# --------------------------------------------------

class Renderer:
    def __init__(self, grid):
        pygame.init()
        pygame.font.init()

        self.grid = grid
        self.font = pygame.font.SysFont("consolas", 14)

        # --------------------------------------------------
        # AUTO-SCALE CELL SIZE TO SCREEN
        # --------------------------------------------------

        display_info = pygame.display.Info()
        screen_w = display_info.current_w
        screen_h = display_info.current_h

        cell_w = (screen_w - PADDING) // grid.width
        cell_h = (screen_h - PADDING) // grid.height

        self.cell_size = max(
            MIN_CELL_SIZE,
            min(MAX_CELL_SIZE, cell_w, cell_h),
        )

        # Final world dimensions
        self.width = grid.width * self.cell_size
        self.height = grid.height * self.cell_size

        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Multi-Robot Trajectory Visualization")

        self.clock = pygame.time.Clock()

        print(
            f"[INFO] Renderer initialized — "
            f"cell_size={self.cell_size}px, "
            f"window={self.width}x{self.height}"
        )

    # --------------------------------------------------
    # MAIN DRAW
    # --------------------------------------------------

    def draw(self, robots, tasks, time_step):
        self.screen.fill(BACKGROUND_COLOR)

        self._draw_obstacles()
        self._draw_trajectories(robots)
        self._draw_planned_paths(robots)
        self._draw_robots(robots)

        pygame.display.flip()
        self.clock.tick(12)

    # --------------------------------------------------
    # ENVIRONMENT
    # --------------------------------------------------

    def _draw_obstacles(self):
        cs = self.cell_size
        for y, row in enumerate(self.grid.grid):
            for x, cell in enumerate(row):
                if cell == "#":
                    pygame.draw.rect(
                        self.screen,
                        OBSTACLE_COLOR,
                        pygame.Rect(x * cs, y * cs, cs, cs),
                    )

    # --------------------------------------------------
    # TRAJECTORIES
    # --------------------------------------------------

    def _draw_trajectories(self, robots):
        cs = self.cell_size
        for robot in robots:
            color = ROBOT_COLORS[(robot.id - 1) % len(ROBOT_COLORS)]

            points = [
                (x * cs + cs // 2, y * cs + cs // 2)
                for x, y in robot.history
            ]

            if len(points) > 1:
                self._draw_dashed(points, color, width=2)

            # sparse labels
            for i, (x, y) in enumerate(robot.history):
                if i % 4 == 0:
                    self._draw_labeled_point(x, y, color, str(robot.id))

    def _draw_planned_paths(self, robots):
        cs = self.cell_size
        for robot in robots:
            if not robot.path:
                continue

            color = ROBOT_COLORS[(robot.id - 1) % len(ROBOT_COLORS)]

            points = [
                (x * cs + cs // 2, y * cs + cs // 2)
                for x, y in robot.path
            ]

            if len(points) > 1:
                self._draw_dashed(points, color, width=1, alpha=160)
                self._draw_arrow(points[-2], points[-1], color)

    # --------------------------------------------------
    # ROBOTS
    # --------------------------------------------------

    def _draw_robots(self, robots):
        cs = self.cell_size
        radius = max(3, cs // 6)

        for robot in robots:
            x, y = robot.position()
            color = ROBOT_COLORS[(robot.id - 1) % len(ROBOT_COLORS)]

            pygame.draw.circle(
                self.screen,
                color,
                (x * cs + cs // 2, y * cs + cs // 2),
                radius,
            )

    # --------------------------------------------------
    # HELPERS
    # --------------------------------------------------

    def _draw_dashed(self, points, color, width=2, alpha=255):
        surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        dash_len = 14

        for i in range(len(points) - 1):
            start = points[i]
            end = points[i + 1]
            dist = math.dist(start, end)
            steps = max(int(dist / dash_len), 1)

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
        cs = self.cell_size
        px = x * cs + cs // 2
        py = y * cs + cs // 2

        pygame.draw.circle(self.screen, color, (px, py), max(3, cs // 8))
        text = self.font.render(label, True, (0, 0, 0))
        self.screen.blit(text, (px + 6, py - 6))

    def _draw_arrow(self, start, end, color):
        pygame.draw.line(self.screen, color, start, end, 2)

        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = max((dx * dx + dy * dy) ** 0.5, 1)

        ux, uy = dx / length, dy / length
        perp = (-uy, ux)

        size = 10
        p1 = (
            end[0] - ux * size + perp[0] * size,
            end[1] - uy * size + perp[1] * size,
        )
        p2 = (
            end[0] - ux * size - perp[0] * size,
            end[1] - uy * size - perp[1] * size,
        )

        pygame.draw.polygon(self.screen, color, [end, p1, p2])