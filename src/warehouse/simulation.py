"""Discrete-time simulation core: synchronous timestep loop, ID-priority
conflict resolution, deadlock detection/recovery, and the finite and lifelong
task regimes."""

import csv
import os
import random

from .grid import Grid
from .pathfinding import astar, bfs
from .robot import Robot
from .scheduler import Scheduler
from .task import Task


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
        lifelong=False,
        tasks_per_robot=None,
        scenario=None,
    ):
        random.seed(seed)

        # Lifelong mode: keep every robot continuously busy. The active task
        # pool is sized to the fleet (default one task per robot) and is
        # replenished whenever a task completes, so contention scales with
        # fleet size instead of staying fixed at a handful of jobs. This is
        # the regime in which tie-breaking can actually decide outcomes.
        self.lifelong = lifelong
        if lifelong:
            per = tasks_per_robot if tasks_per_robot is not None else 1
            num_tasks = max(num_tasks, per * num_robots)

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

        # Scenario mode: spawns and the goal pool come from an official
        # MovingAI .scen file, so runs match the published benchmark rather
        # than using random spawns/tasks. The seed selects a block of agents:
        # the agent list is rotated by seed * num_robots (wrapping), so seed 0
        # uses the first num_robots agents and each further seed a different
        # block. The rotated starts are the spawns; the rotated goals form the
        # lifelong task pool.
        self._scen_goals = None
        self._scen_ptr = 0
        if scenario is not None:
            from .scenario import load_scen
            pairs = load_scen(scenario)
            if len(pairs) < num_robots:
                raise RuntimeError(
                    f"Scenario has {len(pairs)} agents < num_robots={num_robots}")
            offset = (seed * num_robots) % len(pairs)
            pairs = pairs[offset:] + pairs[:offset]
            starts = [s for s, _ in pairs[:num_robots]]
            # keep only starts that are actually free on this map
            starts = [c for c in starts if self.grid.is_free(*c)]
            if len(starts) < num_robots:
                raise RuntimeError("Scenario starts do not fit the map")
            spawn_cells = starts
            self._scen_goals = [g for _, g in pairs
                                if self.grid.is_free(*g)]
        else:
            spawn_cells = random.sample(self.free_cells, num_robots)

        self.robots = [
            Robot(x, y, self.grid, i + 1, algorithm=self.algorithm)
            for i, (x, y) in enumerate(spawn_cells)
        ]
        print(f"[INFO] Spawned {len(self.robots)} robots")

        self.scheduler = Scheduler(strategy="nearest")
        self.tasks = self._generate_tasks(num_tasks)
        self._target_pool = num_tasks   # lifelong: keep this many jobs live
        for task in self.tasks:
            self.scheduler.add_task(task)
        print(f"[INFO] Generated {len(self.tasks)} tasks")

        self.renderer = None
        self.running = True
        self._blocked_robots = []

    # ---- core loop ---------------------------------------------------

    def step(self):
        self.time_step += 1
        if self.lifelong:
            self._replenish_tasks()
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

        blocked = []
        for r in self.robots:
            if r.id in confirmed:
                r.move()
            elif r.state != Robot.IDLE:
                # Had a task but could not advance this step -> waiting.
                r.tick_wait()
                blocked.append(r)
        self._blocked_robots = blocked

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

    def resolve_deadlock(self):
        """Algorithm 3: recovery via temporary cell blocking.

        Every currently-blocked non-idle robot, taken in descending ID order,
        replans toward its target with its own contested next cell temporarily
        marked as an obstacle. This forces BFS onto a genuinely different route
        instead of re-deriving the same shortest path back into the deadlock.
        If no alternative exists, the robot falls back to an unconstrained
        replan so it is not left with a stale path.
        """
        self.deadlock_events += 1
        print(f"[WARN] Deadlock at step {self.time_step} "
              f"(event #{self.deadlock_events})")

        # Prefer the set the resolver just marked as blocked; fall back to all
        # non-idle robots if recovery is invoked outside the normal step flow.
        stuck = self._blocked_robots or [
            r for r in self.robots if r.state != Robot.IDLE
        ]

        occupied = {r.position(): r for r in self.robots}

        # Cells the stuck robots need: their immediate next cell and their
        # ultimate target. An idle robot parked on one of these cannot be
        # routed around (it never moves on its own), so it must yield.
        needed = set()
        for r in stuck:
            needed.add(r.next_position())
            tgt = r.current_target()
            if tgt is not None:
                needed.add(tgt)

        # STEP 1 -- idle-yield. Idle robots blocking a needed cell step aside
        # to the first canonical free neighbour that is neither occupied nor
        # itself needed. Deterministic: robots in ID order, neighbours in
        # canonical order.
        for idle in sorted(
            (r for r in self.robots if r.state == Robot.IDLE),
            key=lambda r: r.id,
        ):
            if idle.position() not in needed:
                continue
            dest = None
            for cell in self.grid.neighbors(*idle.position()):
                if cell not in occupied and cell not in needed:
                    dest = cell
                    break
            if dest is None:  # last resort: any free unoccupied neighbour
                for cell in self.grid.neighbors(*idle.position()):
                    if cell not in occupied:
                        dest = cell
                        break
            if dest is not None:
                del occupied[idle.position()]
                idle.relocate(dest)
                occupied[dest] = idle

        # STEP 2 -- temporary cell blocking for tasked robots still blocked by
        # another robot after the yield step.
        pos_to_robot = {r.position(): r for r in self.robots}
        # Robots that are the low-ID side of a mutual swap: their contested
        # cell holds a partner that also wants to step onto them. Blocking
        # that cell is futile (the partner stays), so the low-ID robot must
        # detour around a wider neighbourhood; the high-ID partner then simply
        # follows once the low-ID robot has moved aside.
        yielders = set()
        for r in self.robots:
            if r.state == Robot.IDLE:
                continue
            occ = pos_to_robot.get(r.next_position())
            if (occ is not None and occ is not r
                    and occ.next_position() == r.position()
                    and r.id < occ.id):
                yielders.add(r.id)

        for r in sorted(stuck, key=lambda r: r.id, reverse=True):
            contested = r.next_position()

            # If the contested cell was freed by the idle-yield step, the
            # robot's existing path is fine -- do not force a needless detour.
            if contested != r.position() and contested not in pos_to_robot:
                continue

            if r.id in yielders:
                # Break the symmetry: forbid stepping onto the partner AND
                # staying put, forcing a genuinely different route.
                partner = pos_to_robot.get(contested)
                block = {contested}
                if partner is not None:
                    block |= {partner.next_position()}
                if not r.plan_around(block):
                    r.plan_around({contested}) or r.force_replan()
            elif contested != r.position():
                if not r.plan_around({contested}):
                    r.force_replan()
            else:
                r.force_replan()

    # ---- task generation --------------------------------------------

    def _generate_tasks(self, num_tasks):
        # Scenario mode: build pickup->delivery jobs from the official .scen
        # goal list, cycling through it deterministically. Consecutive goals
        # form (pickup, dropoff) pairs so the workload matches the benchmark.
        if self._scen_goals:
            tasks = []
            goals = self._scen_goals
            gid = len(getattr(self, "tasks", []))  # continue numbering
            while len(tasks) < num_tasks:
                pu = goals[self._scen_ptr % len(goals)]
                do = goals[(self._scen_ptr + 1) % len(goals)]
                self._scen_ptr += 1
                if pu == do:
                    continue
                gid += 1
                tasks.append(Task(pu, do, task_id=gid))
                if len(goals) == 1:
                    break
            return tasks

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
            from .renderer3d import Renderer3D
            renderer3d = Renderer3D(self.grid)
            renderer3d.attach_simulation(self)
            renderer3d.run()
            return self.collect_metrics()

        if render:
            import pygame

            from .renderer import Renderer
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
        # A lifelong run has no natural completion; it terminates at the
        # horizon. In finite mode, done when the pool is empty and all idle.
        if self.lifelong:
            return False
        return not self.scheduler.task_queue and all(
            r.state == Robot.IDLE for r in self.robots
        )

    def _replenish_tasks(self):
        """Top the live task pool back up to its target (lifelong mode)."""
        live = len(self.scheduler.task_queue) + sum(
            1 for r in self.robots if r.state != Robot.IDLE
        )
        while live < self._target_pool:
            new = self._generate_tasks(1)
            if not new:
                break
            self.scheduler.add_task(new[0])
            self.tasks.append(new[0])
            live += 1

    # ---- metrics -----------------------------------------------------

    def collect_metrics(self):
        n = len(self.robots)
        waits = [r.wait_time for r in self.robots]
        total_wait = sum(waits)
        max_wait = max(waits) if waits else 0
        return {
            "map": self.map_name,
            "algorithm": self.algorithm,
            "robots": n,
            "steps": sum(r.steps_taken for r in self.robots),
            "idle_time": sum(r.idle_time for r in self.robots),
            "wait_time": total_wait,
            "mean_wait": total_wait / n if n else 0.0,
            # Starvation indicators: the paper reports that a single high-ID
            # robot can account for a large share of total fleet wait.
            "max_robot_wait": max_wait,
            "max_wait_share": (max_wait / total_wait) if total_wait else 0.0,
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
