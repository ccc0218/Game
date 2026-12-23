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

"""LV9 DREAMLAND — 夢幻可愛 (星光移動殘影食物 + 引導箭頭傳送門)"""
import random
from base_level import BaseLevelLogic


class LevelLogic(BaseLevelLogic):
    level_id = 9
    name = "DREAMLAND"

    def setup(self, app):
        app.food_spawn_tick = app.game_tick
        app.food_trail.clear()
        app.trail_touched.clear()
        app.food_move_dir = random.choice(["up", "down", "left", "right"])
        app.food_dir_steps = 0

    def on_tick(self, app):
        if app.food_coord is not None and app.game_tick % 4 == 0:
            app.move_dream_food()


# ==========================================
# LV9 專屬詳細實作 (由 main.py 自動綁定至主引擎)
# ==========================================
class LevelMixin:
    def move_dream_food(self):
        if self.food_coord is None:
            return
        fx, fy = self.food_coord
        opposites = {"left": "right", "right": "left", "up": "down", "down": "up"}
        perp = {
            "left": ["up", "down"],
            "right": ["up", "down"],
            "up": ["left", "right"],
            "down": ["left", "right"],
        }
        # Does NOT avoid player snake; only avoids obstacles and its own trail
        blocked = self.obstacles | set(self.food_trail)
        max_x = GAME_WIDTH - (SPACE_SIZE * 2 if self.active_big_food else SPACE_SIZE)
        max_y = GAME_HEIGHT - (SPACE_SIZE * 2 if self.active_big_food else SPACE_SIZE)

        def is_valid(cand):
            nx, ny = self.step_in_dir(fx, fy, cand)
            return SPACE_SIZE <= nx < max_x and SPACE_SIZE <= ny < max_y and (nx, ny) not in blocked

        # 至少連續同方向移動 2 步才允許轉向（避免頻繁複雜扭動）
        turns = list(perp.get(self.food_move_dir, ["up", "down"]))
        random.shuffle(turns)
        if self.food_dir_steps < 2:
            candidates = [self.food_move_dir] + turns
        else:
            if random.random() < 0.55:
                candidates = [self.food_move_dir] + turns
            else:
                candidates = turns + [self.food_move_dir]

        for cand in candidates:
            if cand == opposites.get(self.food_move_dir):
                continue
            if not is_valid(cand):
                continue
            nx, ny = self.step_in_dir(fx, fy, cand)
            self.food_trail.append(self.food_coord)
            self.trail_touched &= set(self.food_trail)
            self.food_coord = (nx, ny)
            if cand == self.food_move_dir:
                self.food_dir_steps += 1
            else:
                self.food_move_dir = cand
                self.food_dir_steps = 1
            return

        # Fallback if boxed in: allow any valid adjacent cell (not avoiding player)
        for cand in ("up", "down", "left", "right"):
            nx, ny = self.step_in_dir(fx, fy, cand)
            if 0 <= nx < max_x and 0 <= ny < max_y and (nx, ny) not in self.obstacles:
                self.food_trail.append(self.food_coord)
                self.trail_touched &= set(self.food_trail)
                self.food_coord = (nx, ny)
                if cand == self.food_move_dir:
                    self.food_dir_steps += 1
                else:
                    self.food_move_dir = cand
                    self.food_dir_steps = 1
                return

    def open_stage_gate(self):
        self.obstacles.clear()
        self.food_coord = None
        self.food_trail.clear()
        self.trail_touched.clear()
        self.gate_open = True
        # 出口保留倒數第 2 格位置（距離右、下邊界各保留 1 格空間）
        self.gate_cell = ((GRID_COLS - 2) * SPACE_SIZE, (GRID_ROWS - 2) * SPACE_SIZE)
        self.show_floating_banner("ENTER THE GATE!", "#FACC15")
