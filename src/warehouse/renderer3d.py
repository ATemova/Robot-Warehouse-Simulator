from ursina import (
    AmbientLight,
    DirectionalLight,
    EditorCamera,
    Entity,
    Text,
    Ursina,
    Vec2,
    Vec3,
    camera,
    color,
    destroy,
    window,
)
from ursina import (
    time as ursina_time,
)

_COL_FLOOR = color.rgba(0.75, 0.75, 0.75, 1)
_COL_OBSTACLE = color.rgba(0.35, 0.35, 0.35, 1)
_COL_AMBIENT = color.rgba(0.85, 0.85, 0.85, 1)

_ROBOT_PALETTE = [
    color.rgba(0.90, 0.30, 0.30, 1),
    color.rgba(0.30, 0.55, 0.90, 1),
    color.rgba(0.30, 0.78, 0.45, 1),
    color.rgba(0.85, 0.65, 0.20, 1),
    color.rgba(0.70, 0.35, 0.80, 1),
]

DEFAULT_SIM_STEP = 0.5


class _SimController(Entity):
    def __init__(self, renderer, sim_step):
        super().__init__(eternal=True)
        self._renderer = renderer
        self._sim_step = sim_step
        self._accumulator = 0.0
        self.paused = False

    def update(self):
        sim = self._renderer.simulation
        if sim is None or self.paused:
            return

        self._accumulator += ursina_time.dt

        if self._accumulator >= self._sim_step:
            if not sim.all_done():
                sim.step()

            self._accumulator = 0
            self._renderer._update_robots()
            self._renderer._update_paths()
            self._renderer._update_hud()

    def input(self, key):
        if key == "space":
            self.paused = not self.paused


class Renderer3D:
    def __init__(self, grid, sim_step=DEFAULT_SIM_STEP):
        self.app = Ursina(
            title="3D Multi-Agent Pathfinding",
            borderless=False,
            development_mode=False,
        )
        self.grid = grid
        self.simulation = None

        self.robot_entities = {}
        self.path_entities = {}
        self._last_path_hash = {}

        # Minimal HUD anchored to the top-left corner at any aspect ratio
        self._hud = Text(
            text="",
            position=window.top_left + Vec2(0.03, -0.03),
            scale=1.1,
            color=color.rgba(1, 1, 1, 0.85),
        )

        self._build_lighting()
        self._build_floor()
        self._build_obstacles()
        self._setup_camera()

        self._controller = _SimController(self, sim_step)

    def _build_lighting(self):
        DirectionalLight(rotation=(60, -45, 0))
        AmbientLight(color=_COL_AMBIENT)

    def _build_floor(self):
        cx = self.grid.width / 2
        cz = self.grid.height / 2

        Entity(
            model="plane",
            scale=(self.grid.width, 1, self.grid.height),
            texture="white_cube",
            texture_scale=(self.grid.width, self.grid.height),
            color=_COL_FLOOR,
            position=(cx, 0, cz),
        )

    def _build_obstacles(self):
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                if not self.grid.is_free(x, y):
                    Entity(
                        model="cube",
                        scale=(1, 2.5, 1),
                        color=_COL_OBSTACLE,
                        position=(x, 1.25, y),
                    )

    def _setup_camera(self):
        EditorCamera(enabled=False)

        cx = self.grid.width / 2
        cz = self.grid.height / 2
        span = max(self.grid.width, self.grid.height)

        camera.position = Vec3(cx, span * 1.8, cz)
        camera.rotation_x = 90
        camera.fov = 60

    def attach_simulation(self, simulation):
        self.simulation = simulation

        for robot in simulation.robots:
            c = _ROBOT_PALETTE[(robot.id - 1) % len(_ROBOT_PALETTE)]

            ent = Entity(
                model="cube",
                scale=(0.6, 0.9, 0.6),
                color=c,
                position=(robot.x, 0.45, robot.y),
            )

            self.robot_entities[robot.id] = ent
            self.path_entities[robot.id] = []
            self._last_path_hash[robot.id] = None

        self._update_hud()

    def _update_robots(self):
        for r in self.simulation.robots:
            self.robot_entities[r.id].position = Vec3(r.x, 0.45, r.y)

            # dim idle robots
            if r.state == "IDLE":
                base = _ROBOT_PALETTE[(r.id - 1) % len(_ROBOT_PALETTE)]
                self.robot_entities[r.id].color = color.rgba(base[0], base[1], base[2], 0.45)
            else:
                self.robot_entities[r.id].color = _ROBOT_PALETTE[(r.id - 1) % len(_ROBOT_PALETTE)]

    def _update_paths(self):
        for r in self.simulation.robots:
            path = r.path if r.path else getattr(r, "last_path", [])

            h = hash(tuple(path))
            if h == self._last_path_hash[r.id]:
                continue

            for e in self.path_entities[r.id]:
                destroy(e)
            self.path_entities[r.id] = []

            color_idx = (r.id - 1) % len(_ROBOT_PALETTE)
            path_color = _ROBOT_PALETTE[color_idx]

            for cell in path[:30]:
                self.path_entities[r.id].append(
                    Entity(
                        model="cube",
                        scale=(0.15, 0.02, 0.15),
                        color=path_color,
                        position=(cell[0], 0.01, cell[1]),
                    )
                )

            self._last_path_hash[r.id] = h

    def _update_hud(self):
        sim = self.simulation

        done = sum(r.tasks_completed for r in sim.robots)
        total = len(sim.tasks)
        idle = sum(1 for r in sim.robots if r.state == "IDLE")

        status = "DONE" if sim.all_done() else "RUNNING"

        self._hud.text = (
            f"{status}\n"
            f"Step {sim.time_step}\n"
            f"{done}/{total} tasks\n"
            f"Idle {idle}/{len(sim.robots)}"
        )

    def run(self):
        self.app.run()

