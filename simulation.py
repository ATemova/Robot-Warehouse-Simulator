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

        # Map selection
        if map_file is None:
            map_file = random.choice([
                "maps/warehouse_small.txt",
                "maps/warehouse_medium.txt",
                "maps/warehouse_dense.txt",
            ])

        self.map_name = os.path.basename(map_file).replace(".txt", "")
        print(f"[INFO] Loaded map: {map_file}")

        self.grid = Grid.from_file(map_file)

        # Simulation state
        self.time_step = 0
        self.no_move_counter = 0
        self.DEADLOCK_THRESHOLD = 20

        # Free cells
        self.free_cells = [
            (x, y)
            for y in range(self.grid.height)
            for x in range(self.grid.width)
            if self.grid.is_free(x, y)
        ]

        if len(self.free_cells) < num_robots:
            raise RuntimeError("Not enough free cells to spawn robots")

        # Robot spawn
        spawn_cells = random.sample(self.free_cells, num_robots)
        self.robots = [
            Robot(x, y, self.grid, robot_id=i + 1)
            for i, (x, y) in enumerate(spawn_cells)
        ]
        print(f"[INFO] Spawned {len(self.robots)} robots")

        # Task generation
        self.scheduler = Scheduler()
        self.tasks = self._generate_tasks(num_tasks)

        if not self.tasks:
            raise RuntimeError("Failed to generate valid tasks for this map.")

        for task in self.tasks:
            self.scheduler.add_task(task)

        print(f"[INFO] Generated {len(self.tasks)} tasks")

        self.renderer = None
        self.running = True

    def step(self):
        # Advance simulation by one step
        self.time_step += 1

        # Assign tasks
        self.scheduler.assign_tasks(self.robots)

        # Collect movement intentions
        reservations = {}
        for robot in self.robots:
            if robot.state != Robot.IDLE and robot.path:
                reservations.setdefault(robot.next_position(), []).append(robot)
            else:
                robot.tick_idle()

        # Resolve conflicts (priority by ID)
        moved_any = False
        for contenders in reservations.values():
            winner = min(contenders, key=lambda r: r.id)
            winner.move()
            moved_any = True

        # Deadlock detection
        self.no_move_counter = 0 if moved_any else self.no_move_counter + 1
        if self.no_move_counter >= self.DEADLOCK_THRESHOLD:
            self.resolve_deadlock()
            self.no_move_counter = 0

    def run(self, render=True, use_3d=False):
        if use_3d:
            from renderer3d import Renderer3D

            renderer3d = Renderer3D(self.grid)
            renderer3d.attach_simulation(self)

            # Renderer3D handles updates internally
            renderer3d.run()
            self.export_metrics()
            return

        if render:
            self.renderer = Renderer(self.grid)
            clock = pygame.time.Clock()

        while self.running:
            self.step()

            if render:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False

                self.renderer.draw(self.robots, self.tasks, self.time_step)
                clock.tick(10)

            if self.all_done():
                self.running = False

        if render:
            pygame.quit()

        self.export_metrics()

    def _generate_tasks(self, num_tasks):
        # Generate valid tasks with reachability check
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

            reachable = any(
                bfs(self.grid, r.position(), pickup)
                for r in self.robots
            )

            if reachable:
                tasks.append(Task(pickup, dropoff))

            attempts += 1

        return tasks

    def export_metrics(self):
        os.makedirs("results", exist_ok=True)
        filename = f"results/metrics_{self.map_name}.csv"

        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["robot_id", "steps_taken", "idle_time", "tasks_completed"])
            for r in self.robots:
                writer.writerow([r.id, r.steps_taken, r.idle_time, r.tasks_completed])

        print(f"[INFO] Metrics saved to {filename}")

    def all_done(self):
        return not self.scheduler.task_queue and all(
            r.state == Robot.IDLE for r in self.robots
        )

    def resolve_deadlock(self):
        for r in self.robots:
            if r.state != Robot.IDLE:
                print(f"[WARN] Deadlock at step {self.time_step} — replanning Robot {r.id}")
                r.force_replan()
                break