from grid import Grid
from robot import Robot
from task import Task
from scheduler import Scheduler
from renderer import Renderer
import pygame


class Simulation:
    def __init__(self):
        # Load warehouse grid
        self.grid = Grid.from_file("maps/warehouse.txt")

        # Deadlock detection
        self.no_move_counter = 0
        self.DEADLOCK_THRESHOLD = 15

        # Time tracking (for HUD)
        self.time_step = 0

        # Robots
        self.robots = [
            Robot(1, 1, self.grid, robot_id=1),
            Robot(1, 3, self.grid, robot_id=2),
        ]

        # Tasks & scheduler
        self.scheduler = Scheduler()
        self.tasks = [
            Task((2, 1), (8, 1)),
            Task((2, 3), (8, 3)),
            Task((3, 1), (7, 3)),
        ]

        for task in self.tasks:
            self.scheduler.add_task(task)

        # Renderer
        self.renderer = Renderer(self.grid)
        self.running = True

    def run(self):
        while self.running:
            self.time_step += 1

            # Handle window events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

            # Assign tasks to idle robots
            self.scheduler.assign_tasks(self.robots)

            # ---------- Reservation phase ----------
            reservations = {}
            moved_any = False

            for robot in self.robots:
                if robot.state != Robot.IDLE:
                    next_pos = robot.next_position()
                    reservations.setdefault(next_pos, []).append(robot)
                else:
                    robot.tick_idle()

            # ---------- Movement phase ----------
            for robots in reservations.values():
                if len(robots) == 1:
                    robots[0].move()
                    moved_any = True

            # ---------- Deadlock detection ----------
            if moved_any:
                self.no_move_counter = 0
            else:
                self.no_move_counter += 1

            if self.no_move_counter >= self.DEADLOCK_THRESHOLD:
                print("⚠️ Deadlock detected! Replanning...")
                self.resolve_deadlock()
                self.no_move_counter = 0

            # ---------- Render ----------
            self.renderer.draw(self.robots, self.tasks, self.time_step)

            # Stop if finished
            if self.all_done():
                pygame.time.wait(1000)
                self.running = False

        pygame.quit()

    def all_done(self):
        if self.scheduler.task_queue:
            return False
        return all(robot.state == Robot.IDLE for robot in self.robots)

    def resolve_deadlock(self):
        for robot in self.robots:
            if robot.state != Robot.IDLE:
                robot.force_replan()
                print(f"Replanned robot {robot.id}")
                break