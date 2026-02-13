from ursina import *


class Renderer3D:

    def __init__(self, grid):
        self.grid = grid
        self.simulation = None
        self.robot_entities = {}

        self.app = Ursina()
        window.title = "3D Multi-Robot Warehouse Simulation"

        # ---------------- CAMERA ----------------
        EditorCamera()
        camera.position = (
            self.grid.width / 2,
            max(self.grid.width, self.grid.height) * 1.2,
            -self.grid.height * 1.2
        )
        camera.rotation_x = 45
        camera.fov = 60

        # ---------------- LIGHTING ----------------
        DirectionalLight(rotation=(45, -45, 45))
        AmbientLight(color=color.rgba(200, 200, 200, 0.4))

        # ---------------- FLOOR ----------------
        Entity(
            model='plane',
            scale=(self.grid.width, self.grid.height),
            texture='white_cube',
            texture_scale=(self.grid.width, self.grid.height),
            color=color.rgb(180, 180, 180),
            position=(self.grid.width/2 - 0.5, 0, self.grid.height/2 - 0.5)
        )

        self._build_obstacles()

        # IMPORTANT: register global update function
        def update():
            self._update()

        self.update = update

    # --------------------------
    # CONNECT SIMULATION
    # --------------------------

    def attach_simulation(self, simulation):
        self.simulation = simulation

        for robot in simulation.robots:
            self.robot_entities[robot.id] = Entity(
                model='cube',
                scale=(0.6, 0.6, 0.6),
                color=color.random_color(),
                position=(robot.x, 0.3, robot.y)
            )

    # --------------------------
    # BUILD OBSTACLES
    # --------------------------

    def _build_obstacles(self):
        for y in range(self.grid.height):
            for x in range(self.grid.width):
                if not self.grid.is_free(x, y):
                    Entity(
                        model='cube',
                        scale=(1, 3, 1),
                        color=color.rgb(100, 100, 100),
                        position=(x, 1.5, y)
                    )

    # --------------------------
    # REAL UPDATE LOOP
    # --------------------------

    def _update(self):
        if self.simulation is None:
            return

        # Advance simulation
        self.simulation.step()

        # Update robot visuals
        for robot in self.simulation.robots:
            entity = self.robot_entities[robot.id]
            entity.position = (robot.x, 0.5, robot.y)

    # --------------------------
    # RUN ENGINE
    # --------------------------

    def run(self):
        self.app.run()