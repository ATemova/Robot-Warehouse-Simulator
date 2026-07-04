import os
import csv
import random

from grid import Grid
from robot import Robot
from task import Task
from scheduler import Scheduler
from pathfinding import bfs, astar


class Simulation:
    """Discrete-time, synchronous multi-robot warehouse simulation."""

    def __init__(
        self,
        map_file=None,
        seed=42,
        num_robots=6,
        num_tasks=6,
        algorithm="bfs",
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
        self.algorithm = algorithm
        self.max_steps = max_steps

        print(f"[INFO] Loaded map: {map_file}")
        self.grid = Grid.from_file(map_file)

        self.time_step = 0
        self.no_move_counter = 0
        self.deadlock_events = 0
        self.DEADLOCK_THRESHOLD = 20

        self.free_cells = [
            (x, y)
            for y in range(self.grid.height)
            for x in range(self.grid.width)
            if self.grid.is_free(x, y)
        ]
        if len(self.free_cells) < num_robots:
            raise RuntimeError("Not enough free cells to place all robots")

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

    # ---- core loop ---------------------------------------------------

    def step(self):
        self.time_step += 1
        self.scheduler.assign_tasks(self.robots)

        current = {r.id: r.position() for r in self.robots}
        desired = {}
        for r in self.robots:
            if r.state == Robot.IDLE:
                desired[r.id] = current[r.id]
                r.tick_idle()
            else:
                desired[r.id] = r.next_position()

        confirmed = self._resolve_moves(current, desired)

        for r in self.robots:
            if r.id in confirmed:
                r.move()
            elif r.state != Robot.IDLE:
                # Had a task but could not advance this step -> waiting.
                r.tick_wait()

        moved_any = bool(confirmed)
        active = any(r.state != Robot.IDLE for r in self.robots)

        if not active:
            self.no_move_counter = 0
        elif moved_any:
            self.no_move_counter = 0
        else:
            self.no_move_counter += 1
            if self.no_move_counter >= self.DEADLOCK_THRESHOLD:
                self.resolve_deadlock()
                self.no_move_counter = 0

    def _resolve_moves(self, current, desired):
        """Return the set of robot IDs allowed to move this timestep.

        Deterministic, ID-priority resolution that prevents:
          * vertex conflicts   (two robots entering the same cell),
          * stationary conflicts (entering a cell whose occupant stays put),
          * swap/head-on conflicts (A -> B's cell while B -> A's cell).

        A move is only confirmed once its target cell is guaranteed vacant,
        which is resolved to a fixpoint so that chains of followers ("trains")
        move safely in a single step.
        """
        ids = sorted(current.keys())
        occupant_at = {current[rid]: rid for rid in ids}

        # 1. Vertex contention: lowest ID wins each contested target cell.
        winner = {}  # target cell -> winning robot id
        for rid in ids:  # ascending order => lowest id wins ties
            tgt = desired[rid]
            if tgt == current[rid]:
                continue  # robot is not attempting to move
            winner.setdefault(tgt, rid)

        # 2. Cancel head-on swaps.
        for rid in ids:
            tgt = desired[rid]
            if tgt == current[rid]:
                continue
            occ = occupant_at.get(tgt)
            if occ is not None and occ != rid and desired[occ] == current[rid]:
                winner.pop(tgt, None)
                winner.pop(current[rid], None)

        # 3. Confirm a move only if its target is (or becomes) vacant.
        confirmed = set()
        changed = True
        while changed:
            changed = False
            for tgt, rid in winner.items():
                if rid in confirmed:
                    continue
                occ = occupant_at.get(tgt)
                if occ is None or occ == rid or occ in confirmed:
                    confirmed.add(rid)
                    changed = True

        return confirmed

    # NOTE: This is the *naive* recovery deliberately kept as a placeholder.
    # The paper's Algorithm 3 (sort all blocked robots by descending ID and
    # replan each with its contested cell temporarily blocked) is the missing
    # piece to implement next; the current version only nudges one robot and
    # does not guarantee escape from the deadlock.
    def resolve_deadlock(self):
        self.deadlock_events += 1
        print(f"[WARN] Deadlock at step {self.time_step} "
              f"(event #{self.deadlock_events})")
        for r in self.robots:
            if r.state != Robot.IDLE:
                r.force_replan()
                break

    # ---- task generation --------------------------------------------

    def _generate_tasks(self, num_tasks):
        tasks = []
        attempts = 0
        planner = bfs if self.algorithm == "bfs" else astar

        while len(tasks) < num_tasks and attempts < 4000:
            attempts += 1
            pickup = random.choice(self.free_cells)
            dropoff = random.choice(self.free_cells)

            if pickup == dropoff:
                continue
            if abs(pickup[0] - dropoff[0]) < 3:
                continue

            reachable = any(
                planner(self.grid, r.position(), pickup) for r in self.robots
            )
            if reachable:
                tasks.append(Task(pickup, dropoff, task_id=len(tasks) + 1))

        return tasks

    # ---- run / render ------------------------------------------------

    def run(self, render=True, use_3d=False):
        if use_3d:
            from renderer3d import Renderer3D
            renderer3d = Renderer3D(self.grid)
            renderer3d.attach_simulation(self)
            renderer3d.run()
            return self.collect_metrics()

        if render:
            import pygame
            from renderer import Renderer
            self.renderer = Renderer(self.grid)
            clock = pygame.time.Clock()

        simulation_done = False
        while self.running:
            if not simulation_done:
                self.step()
                if self.all_done() or self.time_step >= self.max_steps:
                    simulation_done = True
                    print("[INFO] Simulation finished.")

            if render:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                self.renderer.draw(self.robots, self.tasks, self.time_step)
                clock.tick(15)
            elif simulation_done:
                self.running = False

        if render:
            pygame.quit()

        return self.collect_metrics()

    def all_done(self):
        return not self.scheduler.task_queue and all(
            r.state == Robot.IDLE for r in self.robots
        )

    # ---- metrics -----------------------------------------------------

    def collect_metrics(self):
        n = len(self.robots)
        total_wait = sum(r.wait_time for r in self.robots)
        return {
            "map": self.map_name,
            "algorithm": self.algorithm,
            "robots": n,
            "steps": sum(r.steps_taken for r in self.robots),
            "idle_time": sum(r.idle_time for r in self.robots),
            "wait_time": total_wait,
            "mean_wait": total_wait / n if n else 0.0,
            "tasks_completed": sum(r.tasks_completed for r in self.robots),
            "deadlocks": self.deadlock_events,
            "time_steps": self.time_step,
        }

    def save_metrics(self, filename):
        directory = os.path.dirname(filename)
        if directory:
            os.makedirs(directory, exist_ok=True)

        file_exists = os.path.exists(filename)
        m = self.collect_metrics()
        with open(filename, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(m.keys()))
            if not file_exists:
                writer.writeheader()
            writer.writerow(m)