from grid import Grid
from robot import Robot
from task import Task
from scheduler import Scheduler
from renderer import Renderer
import pygame

class Simulation:
    def __init__(self):
        self.grid = Grid.from_file("maps/warehouse.txt")

        self.robots = [
            Robot(1, 1, self.grid, robot_id=1),
            Robot(1, 3, self.grid, robot_id=2),
        ]

        self.scheduler = Scheduler()
        self.tasks = [
            Task((2, 1), (8, 1)),
            Task((2, 3), (8, 3)),
            Task((3, 1), (7, 3)),
        ]

        for t in self.tasks:
            self.scheduler.add_task(t)

        self.renderer = Renderer(self.grid)
        self.running = True

    def run(self):
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

            self.scheduler.assign_tasks(self.robots)

            reservations = {}
            for robot in self.robots:
                if robot.state != Robot.IDLE:
                    next_pos = robot.next_position()
                    reservations.setdefault(next_pos, []).append(robot)
                else:
                    robot.tick_idle()

            for robots in reservations.values():
                if len(robots) == 1:
                    robots[0].move()

            self.renderer.draw(self.robots, self.tasks)

            if self.all_done():
                pygame.time.wait(1000)
                self.running = False

        pygame.quit()

    def all_done(self):
        if self.scheduler.task_queue:
            return False
        return all(robot.state == Robot.IDLE for robot in self.robots)