"""Render one live simulator frame with the 2D (pygame) or 3D (Ursina)
renderer, for the paper's simulator figure.

Both renderers show the same scenario at the same timestep: the dense
layout, PIBT-det in the lifelong regime. Run headless:

    SDL_VIDEODRIVER=dummy python scripts/render_frames.py 2d out_2d.png
    xvfb-run -a -s "-screen 0 1600x1000x24" python scripts/render_frames.py 3d out_3d.png
"""
import os
import sys

MAP = "maps/warehouse_dense.txt"
ROBOTS = 12
SEED = 3
STEP = 40


def run_sim():
    from warehouse import PIBTDetSimulation

    devnull, real = open(os.devnull, "w"), sys.stdout
    sys.stdout = devnull
    sim = PIBTDetSimulation(map_file=MAP, seed=SEED, num_robots=ROBOTS,
                            algorithm="bfs", max_steps=1000, lifelong=True,
                            tasks_per_robot=1)
    for _ in range(STEP):
        sim.step()
    sys.stdout = real
    return sim


def render_2d(out):
    import pygame

    from warehouse.renderer import Renderer

    sim = run_sim()
    r = Renderer(sim.grid, cell_size=48, show_task_links=False)
    r.draw(sim.robots, sim.tasks, sim.time_step)
    crop = r.screen.subsurface((0, 0, r.map_width, r.map_height))
    pygame.image.save(crop, out)
    pygame.quit()


def render_3d(out):
    from panda3d.core import loadPrcFileData

    loadPrcFileData("", "win-size 1600 1000")
    from ursina import Entity, Vec3, application, camera, color, invoke, window
    from ursina.shaders import basic_lighting_shader

    import warehouse.renderer3d as r3d
    from warehouse.renderer3d import Renderer3D

    # Paper styling: shaded racks on a light floor.
    Entity.default_shader = basic_lighting_shader
    r3d._COL_FLOOR = color.rgba(0.93, 0.94, 0.96, 1)
    r3d._COL_OBSTACLE = color.rgba(0.28, 0.33, 0.41, 1)

    sim = run_sim()
    r = Renderer3D(sim.grid, sim_step=1e9)
    r.attach_simulation(sim)
    r._controller.paused = True
    r._update_robots()
    r._update_paths()
    r._hud.text = ""

    w, h = sim.grid.width, sim.grid.height
    # Oblique view from the high-row side, so grid row 0 is at the far (top)
    # edge as in the 2D view. Looking back along -z puts +x on the left, so
    # the saved image is mirrored left-right (exact for a camera with no roll).
    import math
    cz, height, back = h / 2 - 0.5, max(w, h) * 1.05, h * 1.05
    camera.fov = 47
    camera.rotation = Vec3(math.degrees(math.atan2(height, back)), 180, 0)
    camera.position = Vec3(w / 2 - 0.5, height, cz + back)

    window.color = color.rgba(1, 1, 1, 1)

    def snap():
        r.app.graphicsEngine.renderFrame()
        r.app.win.saveScreenshot(out)
        from PIL import Image, ImageOps
        ImageOps.mirror(Image.open(out)).save(out)
        application.quit()

    invoke(snap, delay=1.5)
    r.run()


if __name__ == "__main__":
    mode, out = sys.argv[1], sys.argv[2]
    render_2d(out) if mode == "2d" else render_3d(out)
