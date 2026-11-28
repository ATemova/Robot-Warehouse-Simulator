"""Render the README hero figure: live simulator frames on the three
constraint-gradient layouts, side by side at equal height.

Each panel is a real run of the reservation baseline in the lifelong regime
(every robot always has a task), captured with the 2D renderer. Pickup->dropoff
links are hidden so the robots and their routes read clearly.

Run from the repository root (needs the `viz` extra):
    python scripts/make_readme_figure.py
Writes images/readme_simulation.png.
"""
import io
import os
from contextlib import redirect_stdout

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")  # headless
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from PIL import Image, ImageDraw, ImageFont

from warehouse.renderer import Renderer
from warehouse.simulation import Simulation

PANELS = [  # (map, fleet size, title, subtitle)
    ("small", 8, "Small", "8 robots · 1% single-file cells"),
    ("medium", 10, "Medium", "10 robots · 5% single-file cells"),
    ("dense", 12, "Dense", "12 robots · 41% single-file cells"),
]
SEED = 0
CELL = 60          # pixels per grid cell in the raw frames
WARMUP = 15        # steps before a frame may be chosen, so routes have formed
SEARCH = 80        # last step considered
PANEL_H = 620      # panel height in the composite
GAP, PAD, LABEL_H = 48, 48, 170


def best_frame(name, robots):
    """Frame with the most robots en route (first such frame after WARMUP)."""
    with redirect_stdout(io.StringIO()):
        sim = Simulation(map_file=f"maps/warehouse_{name}.txt", seed=SEED,
                         num_robots=robots, algorithm="bfs", max_steps=SEARCH,
                         lifelong=True, tasks_per_robot=1)
        r = Renderer(sim.grid, cell_size=CELL, show_task_links=False)
        best, best_active = None, -1
        for step in range(1, SEARCH):
            sim.step()
            active = sum(1 for rb in sim.robots if rb.state != "IDLE" and rb.path)
            if step >= WARMUP and active > best_active:
                r.draw(sim.robots, sim.tasks, sim.time_step)
                frame = r.screen.subsurface(pygame.Rect(0, 0, r.map_width, r.map_height))
                best = Image.frombytes("RGB", frame.get_size(),
                                       pygame.image.tobytes(frame, "RGB"))
                best_active = active
    return best


def font(bold, size):
    for path in (f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold
                 else "/System/Library/Fonts/Supplemental/Arial.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def main():
    frames = [best_frame(name, n) for name, n, _, _ in PANELS]
    frames = [f.resize((round(f.width * PANEL_H / f.height), PANEL_H), Image.LANCZOS)
              for f in frames]
    width = sum(f.width for f in frames) + GAP * (len(frames) - 1) + 2 * PAD
    canvas = Image.new("RGB", (width, PANEL_H + LABEL_H + 2 * PAD - 10), "white")
    draw = ImageDraw.Draw(canvas)
    title_font, sub_font = font(True, 60), font(False, 46)
    x = PAD
    for frame, (_, _, title, sub) in zip(frames, PANELS):
        canvas.paste(frame, (x, PAD))
        cx, y = x + frame.width / 2, PAD + PANEL_H + 22
        draw.text((cx, y), title, fill="#111827", font=title_font, anchor="ma")
        draw.text((cx, y + 78), sub, fill="#4b5563", font=sub_font, anchor="ma")
        x += frame.width + GAP
    os.makedirs("images", exist_ok=True)
    canvas.save("images/readme_simulation.png", optimize=True)
    pygame.quit()
    print("wrote images/readme_simulation.png", canvas.size)


if __name__ == "__main__":
    main()
