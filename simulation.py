from grid import Grid
from robot import Robot
from task import Task
from scheduler import Scheduler
from renderer import Renderer
import pygame


class Simulation:
    def __init__(self):
        # load map
        self.grid = Grid.from_file("maps/warehouse.txt")

        # time & deadlock
        self.time_step = 0
        self.no_move_counter = 0
        self.DEADLOCK_THRESHOLD = 15

        # robots
        self.robots = [
            Robot(1, 1, self.grid, robot_id=1),
            Robot(2, 1, self.grid, robot_id=2),
            Robot(3, 1, self.grid, robot_id=3),

            Robot(1, 9, self.grid, robot_id=4),
            Robot(2, 9, self.grid, robot_id=5),
            Robot(3, 9, self.grid, robot_id=6),
        ]

        # tasks
        self.scheduler = Scheduler()
        self.tasks = [
            Task((5, 1), (14, 1)),
            Task((14, 1), (5, 1)),
            Task((5, 9), (14, 9)),
            Task((14, 9), (5, 9)),
            Task((6, 4), (13, 10)),
            Task((13, 4), (6, 10)),
        ]

        for task in self.tasks:
            self.scheduler.add_task(task)

        # renderer
        self.renderer = Renderer(self.grid)
        self.running = True

    # main loop

    def run(self):
        while self.running:
            self.time_step += 1

            # Handle window events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

            # Assign tasks
            self.scheduler.assign_tasks(self.robots)

            # Reservation phase
            reservations = {}
            moved_any = False

            for robot in self.robots:
                if robot.state != Robot.IDLE:
                    next_pos = robot.next_position()
                    reservations.setdefault(next_pos, []).append(robot)
                else:
                    robot.tick_idle()

            # Movement phase
            for robots in reservations.values():
                if len(robots) == 1:
                    robots[0].move()
                    moved_any = True

            # Deadlock detection
            if moved_any:
                self.no_move_counter = 0
            else:
                self.no_move_counter += 1

            if self.no_move_counter >= self.DEADLOCK_THRESHOLD:
                print("⚠️ Deadlock detected — replanning path")
                self.resolve_deadlock()
                self.no_move_counter = 0

            # Render 
            # Renderer ignores HUD/time if not used
            self.renderer.draw(self.robots, self.tasks, self.time_step)

            # Termination 
            if self.all_done():
                pygame.time.wait(1000)
                self.running = False

        pygame.quit()

    # helpers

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