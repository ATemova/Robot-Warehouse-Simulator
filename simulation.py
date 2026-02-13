from grid import Grid
from robot import Robot
from task import Task
from scheduler import Scheduler
from renderer import Renderer
from pathfinding import bfs
import pygame
import random
import csv
import os


class Simulation:
    def __init__(self, map_file=None, seed=42, num_robots=6, num_tasks=6):
        random.seed(seed)

        # ---------------- MAP SELECTION ----------------
        if map_file is None:
            map_file = random.choice([
                "maps/warehouse_small.txt",
                "maps/warehouse_medium.txt",
                "maps/warehouse_dense.txt",
            ])

        self.map_name = os.path.basename(map_file).replace(".txt", "")
        print(f"[INFO] Loaded map: {map_file}")

        self.grid = Grid.from_file(map_file)

        # ---------------- TIME & DEADLOCK ----------------
        self.time_step = 0
        self.no_move_counter = 0
        self.DEADLOCK_THRESHOLD = 20

        # ---------------- FREE CELLS ----------------
        self.free_cells = [
            (x, y)
            for y in range(self.grid.height)
            for x in range(self.grid.width)
            if self.grid.is_free(x, y)
        ]

        if len(self.free_cells) < num_robots:
            raise RuntimeError("Not enough free cells to spawn robots")

        # ---------------- ROBOTS ----------------
        spawn_cells = random.sample(self.free_cells, num_robots)
        self.robots = [
            Robot(x, y, self.grid, robot_id=i + 1)
            for i, (x, y) in enumerate(spawn_cells)
        ]

        print(f"[INFO] Spawned {len(self.robots)} robots")

        # ---------------- TASKS ----------------
        self.scheduler = Scheduler()
        self.tasks = self._generate_tasks(num_tasks)

        if not self.tasks:
            raise RuntimeError("Failed to generate valid tasks for this map.")

        for task in self.tasks:
            self.scheduler.add_task(task)

        print(f"[INFO] Generated {len(self.tasks)} tasks")

        # 2D renderer initialized only if needed
        self.renderer = None
        self.running = True

    def step(self):
        self.time_step += 1

        # Task assignment
        self.scheduler.assign_tasks(self.robots)

        reservations = {}
        moved_any = False

        for robot in self.robots:
            if robot.state != Robot.IDLE and robot.path:
                reservations.setdefault(robot.next_position(), []).append(robot)
            else:
                robot.tick_idle()

        for contenders in reservations.values():
            winner = min(contenders, key=lambda r: r.id)
            winner.move()
            moved_any = True

        # Deadlock detection
        self.no_move_counter = 0 if moved_any else self.no_move_counter + 1

        if self.no_move_counter >= self.DEADLOCK_THRESHOLD:
            self.resolve_deadlock()
            self.no_move_counter = 0

    # ==================================================
    # MAIN LOOP
    # ==================================================

    def run(self, render=True, use_3d=False):

        # ---------------- 3D MODE ----------------
        if use_3d:
            from renderer3d import Renderer3D
            renderer3d = Renderer3D(self.grid)

            # Ursina has its own loop
            renderer3d.attach_simulation(self)
            renderer3d.run()

            self.export_metrics()
            return

        # ---------------- 2D MODE ----------------
        if render:
            self.renderer = Renderer(self.grid)
            clock = pygame.time.Clock()

        while self.running:
            self.time_step += 1

            if render:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False

            # ---- Task assignment ----
            self.scheduler.assign_tasks(self.robots)

            # ---- Reservation phase ----
            reservations = {}
            moved_any = False

            for robot in self.robots:
                if robot.state != Robot.IDLE and robot.path:
                    reservations.setdefault(robot.next_position(), []).append(robot)
                else:
                    robot.tick_idle()

            # ---- Deterministic movement ----
            for contenders in reservations.values():
                winner = min(contenders, key=lambda r: r.id)
                winner.move()
                moved_any = True

            # ---- Deadlock detection ----
            self.no_move_counter = 0 if moved_any else self.no_move_counter + 1

            if self.no_move_counter >= self.DEADLOCK_THRESHOLD:
                print("[WARN] Deadlock detected — replanning")
                self.resolve_deadlock()
                self.no_move_counter = 0

            # ---- Render ----
            if render:
                self.renderer.draw(self.robots, self.tasks, self.time_step)
                clock.tick(10)

            # ---- Termination ----
            if self.all_done():
                self.running = False

        if render:
            pygame.quit()

        self.export_metrics()

    # ==================================================
    # TASK GENERATION
    # ==================================================

    def _generate_tasks(self, num_tasks):
        tasks = []
        attempts = 0

        while len(tasks) < num_tasks and attempts < 4000:
            pickup = random.choice(self.free_cells)
            dropoff = random.choice(self.free_cells)

            if pickup == dropoff:
                attempts += 1
                continue

            if abs(pickup[0] - dropoff[0]) + abs(pickup[1] - dropoff[1]) < 4:
                attempts += 1
                continue

            reachable = False
            for r in self.robots:
                if bfs(self.grid, r.position(), pickup):
                    reachable = True
                    break

            if reachable:
                tasks.append(Task(pickup, dropoff))

            attempts += 1

        return tasks

    # ==================================================
    # METRICS
    # ==================================================

    def export_metrics(self):
        os.makedirs("results", exist_ok=True)
        filename = f"results/metrics_{self.map_name}.csv"

        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "robot_id",
                "steps_taken",
                "idle_time",
                "tasks_completed",
            ])
            for r in self.robots:
                writer.writerow([
                    r.id,
                    r.steps_taken,
                    r.idle_time,
                    r.tasks_completed,
                ])

        print(f"[INFO] Metrics saved to {filename}")

    # ==================================================
    # HELPERS
    # ==================================================

    def all_done(self):
        return not self.scheduler.task_queue and all(
            r.state == Robot.IDLE for r in self.robots
        )

    def resolve_deadlock(self):
        for r in self.robots:
            if r.state != Robot.IDLE:
                r.force_replan()
                break