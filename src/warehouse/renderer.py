import pygame

MAX_CELL_SIZE = 60
MIN_CELL_SIZE = 20

SIDE_PANEL_WIDTH = 230

# --- palette -------------------------------------------------------------
BACKGROUND_COLOR = (248, 249, 251)
GRID_COLOR = (233, 236, 240)

SHELF_TOP = (71, 85, 105)        # slate rack face
SHELF_BODY = (51, 65, 85)        # slate rack body
SHELF_EDGE = (30, 41, 59)

PICKUP_COLOR = (37, 99, 235)     # blue
DROPOFF_COLOR = (16, 185, 129)   # green
DONE_COLOR = (148, 163, 184)

PANEL_COLOR = (24, 27, 34)
PANEL_DIVIDER = (44, 48, 58)
TEXT_COLOR = (236, 238, 242)
TEXT_MUTED = (148, 155, 168)

ROBOT_COLORS = [
    (244, 63, 94),
    (59, 130, 246),
    (20, 184, 166),
    (245, 158, 11),
    (168, 85, 247),
]


def _blend(c, bg, a):
    return tuple(int(c[i] * a + bg[i] * (1 - a)) for i in range(3))


class Renderer:
    def __init__(self, grid, cell_size=None, show_task_links=True):
        pygame.init()
        pygame.font.init()

        self.grid = grid
        self.show_task_links = show_task_links

        self.font = pygame.font.SysFont("Helvetica Neue,Arial", 15)
        self.small_font = pygame.font.SysFont("Helvetica Neue,Arial", 12, bold=True)
        self.big_font = pygame.font.SysFont("Helvetica Neue,Arial", 24, bold=True)
        self.label_font = pygame.font.SysFont("Helvetica Neue,Arial", 13, bold=True)

        if cell_size is None:  # fit the window to the current display
            display = pygame.display.Info()
            cell_w = (display.current_w - SIDE_PANEL_WIDTH) // max(grid.width, 1)
            cell_h = display.current_h // max(grid.height, 1)
            cell_size = max(MIN_CELL_SIZE, min(MAX_CELL_SIZE, cell_w, cell_h))
        self.cell_size = cell_size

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
        for x in range(self.grid.width + 1):
            pygame.draw.line(self.screen, GRID_COLOR, (x * cs, 0), (x * cs, self.map_height), 1)
        for y in range(self.grid.height + 1):
            pygame.draw.line(self.screen, GRID_COLOR, (0, y * cs), (self.map_width, y * cs), 1)

    def _draw_obstacles(self):
        cs = self.cell_size
        g = self.grid.grid
        H = self.grid.height

        def shelf(x, y):
            return 0 <= y < H and 0 <= x < len(g[y]) and g[y][x] == "#"

        lip = max(2, cs // 6)
        ew = max(1, cs // 30)
        for y in range(H):
            for x in range(len(g[y])):
                if g[y][x] != "#":
                    continue
                rx, ry = x * cs, y * cs
                # full-cell fill so adjacent shelves merge into solid rack blocks
                pygame.draw.rect(self.screen, SHELF_BODY, (rx, ry, cs, cs))
                # top lip on the exposed top edge only -> subtle 3D rack feel
                if not shelf(x, y - 1):
                    pygame.draw.rect(self.screen, SHELF_TOP, (rx, ry, cs, lip))
                # crisp edge only on sides facing open floor -> outlines each block
                if not shelf(x, y - 1):
                    pygame.draw.line(self.screen, SHELF_EDGE, (rx, ry), (rx + cs, ry), ew)
                if not shelf(x, y + 1):
                    pygame.draw.line(self.screen, SHELF_EDGE, (rx, ry + cs - ew), (rx + cs, ry + cs - ew), ew)
                if not shelf(x - 1, y):
                    pygame.draw.line(self.screen, SHELF_EDGE, (rx, ry), (rx, ry + cs), ew)
                if not shelf(x + 1, y):
                    pygame.draw.line(self.screen, SHELF_EDGE, (rx + cs - ew, ry), (rx + cs - ew, ry + cs), ew)

    def _draw_tasks(self, tasks):
        cs = self.cell_size
        for i, t in enumerate(tasks):
            px, py = t.pickup
            dx, dy = t.dropoff
            completed = getattr(t, "completed", False)
            status = getattr(t, "status", None)

            pc = DONE_COLOR if completed else PICKUP_COLOR
            dc = DONE_COLOR if completed else DROPOFF_COLOR

            if self.show_task_links and status == "ASSIGNED" and not completed:
                # dashed = logical pickup->dropoff link, not a route (it may cross racks)
                self._dashed(_blend((150, 160, 175), BACKGROUND_COLOR, 0.6),
                             (px * cs + cs / 2, py * cs + cs / 2),
                             (dx * cs + cs / 2, dy * cs + cs / 2), 2)

            s = cs * 0.52
            off = (cs - s) / 2
            pr = pygame.Rect(px * cs + off, py * cs + off, s, s)
            dr = pygame.Rect(dx * cs + off, dy * cs + off, s, s)
            pygame.draw.rect(self.screen, pc, pr, border_radius=max(3, cs // 12))
            pygame.draw.rect(self.screen, dc, dr, border_radius=max(3, cs // 12))

            lp = self.small_font.render(f"P{i+1}", True, (255, 255, 255))
            ld = self.small_font.render(f"D{i+1}", True, (255, 255, 255))
            self.screen.blit(lp, lp.get_rect(center=pr.center))
            self.screen.blit(ld, ld.get_rect(center=dr.center))

    def _draw_paths(self, robots):
        cs = self.cell_size
        for r in robots:
            path = r.path if r.path else getattr(r, "last_path", [])
            if not path or len(path) < 2:
                continue
            color = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]
            faded = _blend(color, BACKGROUND_COLOR, 0.45)
            pts = [(x * cs + cs / 2, y * cs + cs / 2) for x, y in path]
            self._aalines(faded, pts, 2)

    def _draw_robots(self, robots):
        cs = self.cell_size
        rad = cs // 3
        for r in robots:
            x, y = r.position()
            color = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]
            cx, cy = x * cs + cs // 2, y * cs + cs // 2

            shadow = pygame.Surface((cs, cs), pygame.SRCALPHA)
            pygame.draw.circle(shadow, (15, 23, 42, 55), (cs // 2, cs // 2 + 2), rad + 2)
            self.screen.blit(shadow, (x * cs, y * cs))

            pygame.draw.circle(self.screen, (255, 255, 255), (cx, cy), rad + 2)
            idle = getattr(r, "state", None) == "IDLE"
            if idle:
                color = _blend(color, BACKGROUND_COLOR, 0.5)
            pygame.draw.circle(self.screen, color, (cx, cy), rad)

            # dark label on the faded idle fill keeps the ID readable
            label_color = (30, 41, 59) if idle else (255, 255, 255)
            t = self.label_font.render(str(r.id), True, label_color)
            self.screen.blit(t, t.get_rect(center=(cx, cy)))

    def _draw_side_panel(self, robots, time_step):
        px = self.map_width
        pygame.draw.rect(self.screen, PANEL_COLOR, (px, 0, SIDE_PANEL_WIDTH, self.height))
        pygame.draw.line(self.screen, PANEL_DIVIDER, (px, 0), (px, self.height), 1)

        x0 = px + 24
        y = 26
        self.screen.blit(self.big_font.render(f"Step {time_step}", True, TEXT_COLOR), (x0, y))
        y += 48

        done = sum(getattr(r, "tasks_completed", 0) for r in robots)
        idle = sum(1 for r in robots if getattr(r, "state", None) == "IDLE")
        self.screen.blit(self.small_font.render("TASKS DONE", True, TEXT_MUTED), (x0, y))
        self.screen.blit(self.font.render(str(done), True, TEXT_COLOR), (x0 + 120, y - 2))
        y += 26
        self.screen.blit(self.small_font.render("IDLE", True, TEXT_MUTED), (x0, y))
        self.screen.blit(self.font.render(f"{idle}/{len(robots)}", True, TEXT_COLOR), (x0 + 120, y - 2))
        y += 42

        pygame.draw.line(self.screen, PANEL_DIVIDER, (x0, y), (px + SIDE_PANEL_WIDTH - 24, y), 1)
        y += 20
        self.screen.blit(self.small_font.render("ROBOTS", True, TEXT_MUTED), (x0, y))
        y += 28
        for r in robots:
            color = ROBOT_COLORS[(r.id - 1) % len(ROBOT_COLORS)]
            pygame.draw.circle(self.screen, color, (x0 + 8, y + 7), 7)
            label = f"Robot {r.id}"
            st = getattr(r, "state", None)
            self.screen.blit(self.font.render(label, True, TEXT_COLOR), (x0 + 26, y - 2))
            if st:
                sc = TEXT_MUTED if st == "IDLE" else _blend(color, PANEL_COLOR, 0.9)
                stxt = self.small_font.render(st, True, sc)
                self.screen.blit(stxt, (px + SIDE_PANEL_WIDTH - 24 - stxt.get_width(), y))
            y += 28

    # --- line helpers ----------------------------------------------------
    def _dashed(self, color, a, b, width):
        (ax, ay), (bx, by) = a, b
        length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        if length == 0:
            return
        dash, gap = max(4, self.cell_size // 4), max(3, self.cell_size // 6)
        ux, uy = (bx - ax) / length, (by - ay) / length
        d = 0.0
        while d < length:
            e = min(d + dash, length)
            pygame.draw.line(self.screen, color, (ax + ux * d, ay + uy * d),
                             (ax + ux * e, ay + uy * e), width)
            d = e + gap

    def _aalines(self, color, pts, width):
        if len(pts) >= 2:
            pygame.draw.lines(self.screen, color, False, pts, width)
