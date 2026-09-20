import pygame

MAX_CELL_SIZE = 60
MIN_CELL_SIZE = 20

SIDE_PANEL_WIDTH = 220

ROBOT_COLORS = [
    (255, 99, 132),
    (54, 162, 235),
    (75, 192, 192),
    (255, 206, 86),
    (153, 102, 255),
]

BACKGROUND_COLOR = (245, 247, 250)
GRID_COLOR = (220, 224, 230)
OBSTACLE_COLOR = (60, 63, 65)

PICKUP_COLOR = (52, 152, 219)
DROPOFF_COLOR = (46, 204, 113)

PANEL_COLOR = (30, 30, 35)
TEXT_COLOR = (240, 240, 240)


class Renderer:
    def __init__(self, grid):
        pygame.init()
        pygame.font.init()

        self.grid = grid

        self.font = pygame.font.SysFont("Segoe UI", 16)
        self.big_font = pygame.font.SysFont("Segoe UI", 22, bold=True)

        display = pygame.display.Info()

        cell_w = (display.current_w - SIDE_PANEL_WIDTH) // grid.width
        cell_h = display.current_h // grid.height

        self.cell_size = max(MIN_CELL_SIZE, min(MAX_CELL_SIZE, cell_w, cell_h))

        self.map_width = grid.width * self.cell_size
        self.map_height = grid.height * self.cell_size

        self.width = self.map_width + SIDE_PANEL_WIDTH
        self.height = self.map_height

        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Multi-Agent Pathfinding")

        self.clock = pygame.time.Clock()

    def draw(self, robots, tasks, time_step):
        self.screen.fill(BACKGROUND_COLOR)

        self._draw_grid()
        self._draw_obstacles()
        self._draw_tasks(tasks)
        self._draw_paths(robots)
        self._draw_robots(robots)
        self._draw_side_panel(robots, time_step)

        pygame.display.flip()
        self.clock.tick(30)

    def _draw_grid(self):
        cs = self.cell_size
        for x in range(self.grid.width):
            pygame.draw.line(self.screen, GRID_COLOR, (x * cs, 0), (x * cs, self.map_height))
        for y in range(self.grid.height):
            pygame.draw.line(self.screen, GRID_COLOR, (0, y * cs), (self.map_width, y * cs))

    def _draw_obstacles(self):
        cs = self.cell_size
        for y, row in enumerate(self.grid.grid):
            for x, cell in enumerate(row):
                if cell == "#":
                    pygame.draw.rect(
                        self.screen,
                        OBSTACLE_COLOR,
                        (x * cs, y * cs, cs, cs),
                        border_radius=4
                    )

    def _draw_tasks(self, tasks):
        cs = self.cell_size

        for i, t in enumerate(tasks):
            px, py = t.pickup
            dx, dy = t.dropoff

            status = getattr(t, "status", None)
            completed = getattr(t, "completed", False)

            pickup_color = (170, 170, 170) if completed else PICKUP_COLOR
            dropoff_color = (170, 170, 170) if completed else DROPOFF_COLOR

            if status == "ASSIGNED":
                pygame.draw.line(
                    self.screen,
                    (180, 180, 180),
                    (px * cs + cs // 2, py * cs + cs // 2),
                    (dx * cs + cs // 2, dy * cs + cs // 2),
                    2,
                )

            pickup_rect = pygame.Rect(px * cs + cs // 4, py * cs + cs // 4, cs // 2, cs // 2)
            dropoff_rect = pygame.Rect(dx * cs + cs // 4, dy * cs + cs // 4, cs // 2, cs // 2)

            pygame.draw.rect(self.screen, pickup_color, pickup_rect, border_radius=4)
            pygame.draw.rect(self.screen, dropoff_color, dropoff_rect, border_radius=4)

            label_p = self.font.render(f"P{i+1}", True, (255, 255, 255))
            label_d = self.font.render(f"D{i+1}", True, (255, 255, 255))

            self.screen.blit(label_p, label_p.get_rect(center=pickup_rect.center))
            self.screen.blit(label_d, label_d.get_rect(center=dropoff_rect.center))

    def _draw_paths(self, robots):
        cs = self.cell_size

        for r in robots:
            color = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]

            path = r.path if r.path else getattr(r, "last_path", [])

            for x, y in path:
                pygame.draw.circle(
                    self.screen,
                    color,
                    (x * cs + cs // 2, y * cs + cs // 2),
                    3,
                )

    def _draw_robots(self, robots):
        cs = self.cell_size

        for r in robots:
            x, y = r.position()
            color = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]

            center = (x * cs + cs // 2, y * cs + cs // 2)

            pygame.draw.circle(self.screen, (255, 255, 255), center, cs // 3)
            pygame.draw.circle(self.screen, color, center, cs // 3 - 3)

            text = self.font.render(str(r.id), True, (255, 255, 255))
            rect = text.get_rect(center=center)
            self.screen.blit(text, rect)

    def _draw_side_panel(self, robots, time_step):
        panel_x = self.map_width

        pygame.draw.rect(
            self.screen,
            PANEL_COLOR,
            (panel_x, 0, SIDE_PANEL_WIDTH, self.height)
        )

        y = 20

        title = self.big_font.render(f"Step: {time_step}", True, TEXT_COLOR)
        self.screen.blit(title, (panel_x + 20, y))
        y += 40

        tasks_done = sum(r.tasks_completed for r in robots)
        idle = sum(1 for r in robots if r.state == "IDLE")

        t1 = self.font.render(f"Tasks: {tasks_done}", True, TEXT_COLOR)
        t2 = self.font.render(f"Idle: {idle}/{len(robots)}", True, TEXT_COLOR)

        self.screen.blit(t1, (panel_x + 20, y))
        y += 25
        self.screen.blit(t2, (panel_x + 20, y))
        y += 40

        self.screen.blit(self.font.render("Robots:", True, TEXT_COLOR), (panel_x + 20, y))
        y += 30

        for r in robots:
            color = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]

            pygame.draw.circle(self.screen, color, (panel_x + 30, y + 8), 8)

            txt = self.font.render(f"Robot {r.id}", True, TEXT_COLOR)
            self.screen.blit(txt, (panel_x + 50, y))

            y += 30
