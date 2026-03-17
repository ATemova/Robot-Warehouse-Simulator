from ursina import (
    Ursina, Entity, EditorCamera, DirectionalLight, AmbientLight,
    Text, camera, window, color, destroy, time as ursina_time, Vec3,
)

# Colors
_COL_FLOOR    = color.rgb(0.70, 0.70, 0.70)
_COL_OBSTACLE = color.rgb(0.38, 0.38, 0.38)
_COL_PATH     = color.rgb(1.00, 0.25, 0.25)
_COL_AMBIENT  = color.rgb(0.75, 0.75, 0.75)

_ROBOT_PALETTE = [
    color.rgb(0.90, 0.30, 0.30),
    color.rgb(0.30, 0.55, 0.90),
    color.rgb(0.30, 0.78, 0.45),
    color.rgb(0.85, 0.65, 0.20),
    color.rgb(0.70, 0.35, 0.80),
    color.rgb(0.20, 0.75, 0.75),
    color.rgb(0.90, 0.50, 0.20),
    color.rgb(0.90, 0.30, 0.70),
]

DEFAULT_SIM_STEP = 0.5


class _SimController(Entity):
    # Handles simulation stepping using fixed timestep
    def __init__(self, renderer, sim_step: float):
        super().__init__(eternal=True, visible=False)
        self._renderer = renderer
        self._sim_step = sim_step
        self._accumulator = 0.0

    def update(self):
        sim = self._renderer.simulation
        if sim is None:
            return

        self._accumulator += ursina_time.dt
        advanced = False

        while self._accumulator >= self._sim_step:
            if not sim.all_done():
                sim.step()
            self._accumulator -= self._sim_step
            advanced = True

        if advanced:
            self._renderer._update_robots()
            self._renderer._update_paths()
            self._renderer._update_hud()


class Renderer3D:
    def __init__(self, grid, sim_step: float = DEFAULT_SIM_STEP):
        self.app = Ursina()
        self.grid = grid
        self.simulation = None

        window.title = "3D Multi-Robot Warehouse Simulation"
        window.borderless = False
        window.fullscreen = False
        window.exit_button.visible = False

        self.robot_entities = {}
        self.robot_labels = {}
        self.path_entities = {}
        self._last_path_hash = {}

        self._hud = Text(
            text="Waiting for simulation…",
            position=(-0.85, 0.47),
            scale=1.1,
            color=color.white,
            background=True,
        )

        self._build_lighting()
        self._build_floor()
        self._build_obstacles()
        self._setup_camera()

        self._controller = _SimController(self, sim_step)

    def _build_lighting(self):
        DirectionalLight(rotation=(45, -45, 45))
        amb = AmbientLight()
        amb.color = _COL_AMBIENT

    def _build_floor(self):
        cx = self.grid.width / 2.0 - 0.5
        cz = self.grid.height / 2.0 - 0.5
        Entity(
            model="plane",
            scale=(self.grid.width, 1, self.grid.height),
            texture="white_cube",
            texture_scale=(self.grid.width, self.grid.height),
            color=_COL_FLOOR,
            position=(cx, 0.0, cz),
        )

    def _build_obstacles(self):
        for row in range(self.grid.height):
            for col in range(self.grid.width):
                if not self.grid.is_free(col, row):
                    Entity(
                        model="cube",
                        scale=(1.0, 3.0, 1.0),
                        color=_COL_OBSTACLE,
                        position=(col, 1.5, row),
                    )

    def _setup_camera(self):
        self.camera_controller = EditorCamera()
        span = max(self.grid.width, self.grid.height)
        camera.position = Vec3(self.grid.width / 2.0, span * 1.4, -span * 0.9)
        camera.rotation_x = 42
        camera.fov = 55

    def attach_simulation(self, simulation):
        self.simulation = simulation

        for robot in simulation.robots:
            c = _ROBOT_PALETTE[(robot.id - 1) % len(_ROBOT_PALETTE)]

            ent = Entity(
                model="cube",
                scale=(0.65, 0.55, 0.65),
                color=c,
                position=(robot.x, 0.45, robot.y),
            )
            self.robot_entities[robot.id] = ent

            lbl = Text(
                text=str(robot.id),
                parent=ent,
                position=(0, 1.5, 0),
                scale=8,
                color=color.white,
                billboard=True,
            )
            self.robot_labels[robot.id] = lbl

            self._last_path_hash[robot.id] = None
            self.path_entities[robot.id] = []

        self._update_hud()

    def _update_robots(self):
        for robot in self.simulation.robots:
            self.robot_entities[robot.id].position = Vec3(robot.x, 0.45, robot.y)

    def _update_paths(self):
        for robot in self.simulation.robots:
            h = hash(tuple(robot.path))
            if h == self._last_path_hash[robot.id]:
                continue

            for e in self.path_entities[robot.id]:
                destroy(e)
            self.path_entities[robot.id] = []

            for cell in robot.path:
                m = Entity(
                    model="cube",
                    scale=(0.22, 0.04, 0.22),
                    color=_COL_PATH,
                    position=(cell[0], 0.02, cell[1]),
                )
                self.path_entities[robot.id].append(m)

            self._last_path_hash[robot.id] = h

    def _update_hud(self):
        if self.simulation is None:
            return

        done = sum(r.tasks_completed for r in self.simulation.robots)
        total = len(self.simulation.tasks)
        idle = sum(1 for r in self.simulation.robots if r.state == "IDLE")
        n = len(self.simulation.robots)
        status = "DONE" if self.simulation.all_done() else "RUNNING"

        self._hud.text = (
            f"[{status}]  Step: {self.simulation.time_step}"
            f"   Tasks: {done}/{total}"
            f"   Idle: {idle}/{n}"
        )

    def run(self):
        self.app.run()