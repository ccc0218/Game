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
LASER_SPAWN_INTERVAL_MS = 2000

"""LV7 CYBERPUNK — 賽博龐克 (3 組傳送門 + 上下左右直線雷射光束)"""
from base_level import BaseLevelLogic


class LevelLogic(BaseLevelLogic):
    level_id = 7
    name = "CYBERPUNK"

    def setup(self, app):
        app.setup_cyberpunk_portals_and_lasers()

    def on_tick(self, app):
        if app.cyber_lasers:
            app.laser_move_accum += app.laser_speed_ratio
            while app.laser_move_accum >= 1.0:
                app.laser_move_accum -= 1.0
                app.move_cyber_lasers()


# ==========================================
# LV7 專屬詳細實作 (由 main.py 自動綁定至主引擎)
# ==========================================
class LevelMixin:
    def setup_cyberpunk_portals_and_lasers(self):
        self.portals = []
        used_portal_cells = set()
        for _ in range(3):
            p1 = self.find_safe_cell(avoid_edges=True, min_head_dist=4, extra_forbidden=used_portal_cells)
            used_portal_cells.add(p1)
            p2 = self.find_safe_cell(avoid_edges=True, min_head_dist=4, extra_forbidden=used_portal_cells)
            used_portal_cells.add(p2)
            for px, py in (p1, p2):
                for dx in range(-1, 2):
                    for dy in range(-1, 2):
                        self.obstacles.discard((px + dx * SPACE_SIZE, py + dy * SPACE_SIZE))
            self.portals.append((p1, p2))
        self.cyber_lasers = []
        self.laser_move_accum = 0.0
        self.spawn_cyber_laser()
        self.schedule_job("laser_spawn", LASER_SPAWN_INTERVAL_MS, self._laser_spawn_tick)

    def _laser_spawn_tick(self):
        if not self.is_running or self.theme_idx != 6 or self.canvas is None:
            return
        self.spawn_cyber_laser()
        self.schedule_job("laser_spawn", LASER_SPAWN_INTERVAL_MS, self._laser_spawn_tick)

    def spawn_cyber_laser(self):
        if not self.snake_coords:
            return
        hx, hy = self.snake_coords[0]
        side = random.choice(["left", "right", "top", "bottom"])
        palette = random.choice([
            ("#00FFFF", "#E0FFFF"),  # Neon Cyan
            ("#FF00FF", "#FCE7F3"),  # Electric Magenta
            ("#A855F7", "#F3E8FF"),  # Cyber Purple
            ("#F43F5E", "#FFE4E6"),  # Hot Neon Pink
        ])
        for _ in range(30):
            if side == "left":
                row = random.randint(1, GRID_ROWS - 2) * SPACE_SIZE
                x, y, dx, dy = -SPACE_SIZE, row, 1, 0
            elif side == "right":
                row = random.randint(1, GRID_ROWS - 2) * SPACE_SIZE
                x, y, dx, dy = GAME_WIDTH, row, -1, 0
            elif side == "top":
                col = random.randint(1, GRID_COLS - 2) * SPACE_SIZE
                x, y, dx, dy = col, -SPACE_SIZE, 0, 1
            else:
                col = random.randint(1, GRID_COLS - 2) * SPACE_SIZE
                x, y, dx, dy = col, GAME_HEIGHT, 0, -1
            if (abs(x - hx) + abs(y - hy)) // SPACE_SIZE >= SAFE_SPAWN_RADIUS_CELLS:
                self.cyber_lasers.append({
                    "x": x, "y": y, "dx": dx, "dy": dy, "colors": palette
                })
                return

    def move_cyber_lasers(self):
        alive = []
        margin = LASER_LENGTH_CELLS * SPACE_SIZE
        for lz in self.cyber_lasers:
            lz["x"] += lz["dx"] * SPACE_SIZE
            lz["y"] += lz["dy"] * SPACE_SIZE
            if -margin <= lz["x"] <= GAME_WIDTH + margin and -margin <= lz["y"] <= GAME_HEIGHT + margin:
                alive.append(lz)
        self.cyber_lasers = alive

    @staticmethod
    def _single_laser_cells(lz):
        return {
            (lz["x"] - k * lz["dx"] * SPACE_SIZE, lz["y"] - k * lz["dy"] * SPACE_SIZE)
            for k in range(LASER_LENGTH_CELLS)
        }

    def get_laser_cells(self):
        cells = set()
        for lz in self.cyber_lasers:
            cells.update(self._single_laser_cells(lz))
        return cells
