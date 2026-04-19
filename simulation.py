from grid import Grid
from robot import Robot
from task import Task
from scheduler import Scheduler
from renderer import Renderer
from pathfinding import bfs, astar

import pygame
import random
import csv
import os


class Simulation:
    def __init__(
        self,
        map_file=None,
        seed=42,
        num_robots=6,
        num_tasks=6,
        algorithm="astar",
        max_steps=1000,
    ):
        random.seed(seed)

        if map_file is None:
            map_file = random.choice([
                "maps/warehouse_small.txt",
                "maps/warehouse_medium.txt",
                "maps/warehouse_dense.txt",
            ])

        self.map_name = os.path.basename(map_file).replace(".txt", "")
        print(f"[INFO] Loaded map: {map_file}")

        self.grid = Grid.from_file(map_file)

        self.algorithm = algorithm
        self.max_steps = max_steps

        self.time_step = 0
        self.no_move_counter = 0
        self.DEADLOCK_THRESHOLD = 20

        self.free_cells = [
            (x, y)
            for y in range(self.grid.height)
            for x in range(self.grid.width)
            if self.grid.is_free(x, y)
        ]

        if len(self.free_cells) < num_robots:
            raise RuntimeError("Not enough free cells")

        spawn_cells = random.sample(self.free_cells, num_robots)

        self.robots = [
            Robot(x, y, self.grid, i + 1, algorithm=self.algorithm)
            for i, (x, y) in enumerate(spawn_cells)
        ]

        print(f"[INFO] Spawned {len(self.robots)} robots")

        self.scheduler = Scheduler(strategy="nearest")
        self.tasks = self._generate_tasks(num_tasks)

        for task in self.tasks:
            self.scheduler.add_task(task)

        print(f"[INFO] Generated {len(self.tasks)} tasks")

        self.renderer = None
        self.running = True

    def step(self):
        self.time_step += 1

        self.scheduler.assign_tasks(self.robots)

        reservations = {}
        current_positions = {r.id: r.position() for r in self.robots}

        for robot in self.robots:
            if robot.state != Robot.IDLE:
                next_pos = robot.next_position()
                reservations.setdefault(next_pos, []).append(robot)
            else:
                robot.tick_idle()

        moved_any = False
        occupied_next = set()

        for pos, contenders in reservations.items():
            contenders.sort(key=lambda r: r.id)

            for robot in contenders:
                if pos in occupied_next:
                    continue

                current_pos = current_positions[robot.id]

                if any(
                    current_positions.get(other.id) == pos and
                    other.next_position() == current_pos
                    for other in contenders if other != robot
                ):
                    continue

                robot.move()
                occupied_next.add(pos)
                moved_any = True
                break

        self.no_move_counter = 0 if moved_any else self.no_move_counter + 1

        if self.no_move_counter >= self.DEADLOCK_THRESHOLD:
            self.resolve_deadlock()
            self.no_move_counter = 0

    def run(self, render=True, use_3d=False):
        if use_3d:
            from renderer3d import Renderer3D

            renderer3d = Renderer3D(self.grid)
            renderer3d.attach_simulation(self)
            renderer3d.run()
            return self.collect_metrics()

        if render:
            self.renderer = Renderer(self.grid)
            clock = pygame.time.Clock()

        simulation_done = False

        while self.running:
            if not simulation_done:
                self.step()

                if self.all_done() or self.time_step >= self.max_steps:
                    simulation_done = True
                    print("[INFO] Simulation finished. Close window manually.")

            if render:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False

                self.renderer.draw(self.robots, self.tasks, self.time_step)
                clock.tick(15)
            else:
                if simulation_done:
                    self.running = False

        if render:
            pygame.quit()

        return self.collect_metrics()

    def _generate_tasks(self, num_tasks):
        tasks = []
        attempts = 0

        while len(tasks) < num_tasks and attempts < 4000:
            pickup = random.choice(self.free_cells)
            dropoff = random.choice(self.free_cells)

            if pickup == dropoff:
                attempts += 1
                continue

            if abs(pickup[0] - dropoff[0]) < 3:
                attempts += 1
                continue

            reachable = any(
                (astar(self.grid, r.position(), pickup) if self.algorithm == "astar"
                 else bfs(self.grid, r.position(), pickup))
                for r in self.robots
            )

            if reachable:
                tasks.append(Task(pickup, dropoff))

            attempts += 1

        return tasks

    def collect_metrics(self):
        total_steps = sum(r.steps_taken for r in self.robots)
        total_idle = sum(r.idle_time for r in self.robots)
        total_tasks = sum(r.tasks_completed for r in self.robots)

        return {
            "map": self.map_name,
            "algorithm": self.algorithm,
            "steps": total_steps,
            "idle_time": total_idle,
            "tasks_completed": total_tasks,
            "time_steps": self.time_step,
        }

    def save_metrics(self, filename):
        os.makedirs(os.path.dirname(filename), exist_ok=True)

        file_exists = os.path.exists(filename)

        with open(filename, "a", newline="") as f:
            writer = csv.writer(f)

            if not file_exists:
                writer.writerow([
                    "map", "algorithm", "steps",
                    "idle_time", "tasks_completed", "time_steps"
                ])

            m = self.collect_metrics()
            writer.writerow([
                m["map"], m["algorithm"], m["steps"],
                m["idle_time"], m["tasks_completed"], m["time_steps"]
            ])

    def all_done(self):
        return not self.scheduler.task_queue and all(
            r.state == Robot.IDLE for r in self.robots
        )

    def resolve_deadlock(self):
        print(f"[WARN] Deadlock at step {self.time_step}")

        for r in self.robots:
            if r.state != Robot.IDLE:
                r.force_replan()
                break