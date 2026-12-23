import math
import random
import time
import tkinter as tk
try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

GAME_WIDTH = 600
GAME_HEIGHT = 600
SPACE_SIZE = 20
GRID_COLS = GAME_WIDTH // SPACE_SIZE
GRID_ROWS = GAME_HEIGHT // SPACE_SIZE
BASE_SPEED = 120
BODY_PARTS = 3
FONT_FAMILY = "Segoe UI"
SAFE_SPAWN_RADIUS_CELLS = 6
BOSS_INITIAL_SIZE_CELLS = 6
BOSS_MAX_HP = 11 * 20
CURRENT_SPEED_RATIO = 0.35
FIREBALL_SIZE_CELLS = 2
LASER_LENGTH_CELLS = 4
LASER_SPAWN_INTERVAL_MS = 1000

"""LV6 JUNGLE — 原始叢林 (兩隻 0.6x 移速叢林野蛇)"""
from base_level import BaseLevelLogic


class LevelLogic(BaseLevelLogic):
    level_id = 6
    name = "JUNGLE"

    def setup(self, app):
        app.spawn_wild_snake()

    def on_tick(self, app):
        if app.wild_snakes:
            app.wild_snake_move_accum += app.wild_snake_speed_ratio
            while app.wild_snake_move_accum >= 1.0:
                app.wild_snake_move_accum -= 1.0
                app.move_wild_snake()


# ==========================================
# LV6 專屬詳細實作 (由 main.py 自動綁定至主引擎)
# ==========================================
class LevelMixin:
    def _spawn_one_wild_snake(self, occupied, palette):
        head_x, head_y = self.snake_coords[0]
        for _ in range(200):
            wx = random.randint(4, GRID_COLS - 5) * SPACE_SIZE
            wy = random.randint(4, GRID_ROWS - 5) * SPACE_SIZE
            d = random.choice(["up", "down", "left", "right"])
            dx, dy = 0, 0
            if d == "left":
                dx = SPACE_SIZE
            elif d == "right":
                dx = -SPACE_SIZE
            elif d == "up":
                dy = SPACE_SIZE
            else:
                dy = -SPACE_SIZE

            body = [(wx + i * dx, wy + i * dy) for i in range(5)]
            valid = True
            for bx, by in body:
                dist = (abs(bx - head_x) + abs(by - head_y)) // SPACE_SIZE
                if (
                    bx < SPACE_SIZE or bx >= GAME_WIDTH - SPACE_SIZE
                    or by < SPACE_SIZE or by >= GAME_HEIGHT - SPACE_SIZE
                    or (bx, by) in occupied
                    or dist < SAFE_SPAWN_RADIUS_CELLS
                ):
                    valid = False
                    break
            if valid:
                occupied.update(body)
                return {"body": body, "dir": d, "palette": palette}

        fx = SPACE_SIZE * 24 if head_x < GAME_WIDTH // 2 else SPACE_SIZE * 5
        fy = SPACE_SIZE * 24 if head_y < GAME_HEIGHT // 2 else SPACE_SIZE * 5
        body = [(fx - i * SPACE_SIZE, fy) for i in range(5)]
        occupied.update(body)
        return {"body": body, "dir": "right", "palette": palette}

    def spawn_wild_snake(self):
        self.wild_snakes = []
        occupied = self.get_occupied_cells()
        palettes = [
            ("#FF3366", "#F97316", "#9A3412", "#FEF08A", "#FB923C"),  # 紅橘毒蛇
            ("#A855F7", "#C084FC", "#581C87", "#FDE047", "#E879F9"),  # 紫影叢林蛇
        ]
        for pal in palettes:
            self.wild_snakes.append(self._spawn_one_wild_snake(occupied, pal))
        self.wild_snake = [c for ws in self.wild_snakes for c in ws["body"]]

    def move_wild_snake(self):
        if not self.wild_snakes:
            return
        opposites = {"left": "right", "right": "left", "up": "down", "down": "up"}
        for idx, ws in enumerate(self.wild_snakes):
            body = ws["body"]
            if not body:
                continue
            hx, hy = body[0]
            other_cells = {c for j, o in enumerate(self.wild_snakes) if j != idx for c in o["body"]}
            body_no_tail = set(body[:-1]) | other_cells

            dirs = ["up", "down", "left", "right"]
            random.shuffle(dirs)
            if random.random() < 0.65 and ws["dir"] in dirs:
                dirs.remove(ws["dir"])
                dirs.insert(0, ws["dir"])

            moved = False
            for cand in dirs:
                if cand == opposites[ws["dir"]]:
                    continue
                nx, ny = self.step_in_dir(hx, hy, cand)
                if not (0 <= nx < GAME_WIDTH and 0 <= ny < GAME_HEIGHT):
                    continue
                if (nx, ny) in self.obstacles or (nx, ny) in body_no_tail:
                    continue
                ws["dir"] = cand
                body.insert(0, (nx, ny))
                body.pop()
                moved = True
                break

            if not moved:
                body.reverse()
                nhx, nhy = body[0]
                for cand in ("up", "down", "left", "right"):
                    nx, ny = self.step_in_dir(nhx, nhy, cand)
                    if 0 <= nx < GAME_WIDTH and 0 <= ny < GAME_HEIGHT and (nx, ny) not in self.obstacles:
                        ws["dir"] = cand
                        break
        self.wild_snake = [c for ws in self.wild_snakes for c in ws["body"]]

    def draw_wild_snake(self):
        self.canvas.delete("wild_snake")
        if self.theme_idx != 5 or not self.wild_snakes:
            return
        for ws in self.wild_snakes:
            head_c, body_a, body_b, head_out, body_out = ws["palette"]
            for idx, (wx, wy) in enumerate(ws["body"]):
                fill_c = head_c if idx == 0 else (body_a if idx % 2 == 1 else body_b)
                outline_c = head_out if idx == 0 else body_out
                pad = 1 if idx == 0 else 2
                self.canvas.create_oval(
                    wx + pad, wy + pad, wx + SPACE_SIZE - pad, wy + SPACE_SIZE - pad,
                    fill=fill_c, outline=outline_c, width=2, tag="wild_snake"
                )
                if idx == 0:
                    self.canvas.create_oval(
                        wx + 5, wy + 5, wx + 8, wy + 8, fill="#FFFFFF", outline="", tag="wild_snake"
                    )
                    self.canvas.create_oval(
                        wx + SPACE_SIZE - 8, wy + 5, wx + SPACE_SIZE - 5, wy + 8, fill="#FFFFFF", outline="", tag="wild_snake"
                    )
        self.scale_tag("wild_snake")
