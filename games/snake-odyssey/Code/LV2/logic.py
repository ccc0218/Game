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

r"""LV2 GRASSLAND — 綠意草原 (左右飄動草塊 \ | /)"""
from base_level import BaseLevelLogic


class LevelLogic(BaseLevelLogic):
    level_id = 2
    name = "GRASSLAND"

    def setup(self, app):
        app.refresh_grass_blocks()


# ==========================================
# LV2 專屬詳細實作 (由 main.py 自動綁定至主引擎)
# ==========================================
class LevelMixin:
    def refresh_grass_blocks(self):
        if not self.is_running or self.theme_idx != 1 or self.canvas is None:
            return
        self.grass_cells.clear()
        attempts = 0
        blocks_created = 0
        while blocks_created < 5 and attempts < 100:
            attempts += 1
            bw = random.choice([2, 3, 4])
            bh = random.choice([2, 3])
            gx = random.randint(1, GRID_COLS - bw - 1) * SPACE_SIZE
            gy = random.randint(1, GRID_ROWS - bh - 1) * SPACE_SIZE
            cells = [
                (gx + dx * SPACE_SIZE, gy + dy * SPACE_SIZE)
                for dx in range(bw) for dy in range(bh)
            ]
            if any(c in self.grass_cells for c in cells):
                continue
            for c in cells:
                self.grass_cells.add(c)
            blocks_created += 1
        self.draw_grass_blocks()
        self.schedule_job("grass", 3000, self.refresh_grass_blocks)
        self.schedule_job("grass_sway", 340, self.animate_grass_sway)

    def animate_grass_sway(self):
        if not self.is_running or self.theme_idx != 1 or self.canvas is None:
            return
        # 循環相位 0(\), 1(|), 2(/), 3(|) 呈現草葉左右輕輕飄動感
        self.grass_sway_phase = (self.grass_sway_phase + 1) % 4
        self.draw_grass_blocks()
        self.schedule_job("grass_sway", 340, self.animate_grass_sway)

    def draw_grass_blocks(self):
        if self.canvas is None:
            return
        self.canvas.delete("grass")
        if self.theme_idx != 1 or not self.grass_cells:
            return
        # 依 sway_phase 呈現 \, |, /, | 左右飄動效果
        sway_offsets = (-3, 0, 3, 0)
        sway = sway_offsets[self.grass_sway_phase % len(sway_offsets)]
        for gx, gy in self.grass_cells:
            self.canvas.create_rectangle(
                gx, gy, gx + SPACE_SIZE, gy + SPACE_SIZE,
                fill="#15803D", stipple="gray50", outline="#22C55E", width=1, tag="grass"
            )
            # 三束會左右飄動的草葉 (\ | /)
            self.canvas.create_line(
                gx + 4, gy + SPACE_SIZE - 2, gx + 4 + sway, gy + 5,
                fill="#4ADE80", width=2, tag="grass"
            )
            self.canvas.create_line(
                gx + 10, gy + SPACE_SIZE - 2, gx + 10 + sway, gy + 3,
                fill="#86EFAC", width=2, tag="grass"
            )
            self.canvas.create_line(
                gx + 16, gy + SPACE_SIZE - 2, gx + 16 + sway, gy + 6,
                fill="#4ADE80", width=2, tag="grass"
            )
        # Keep grass strictly on the background layer (above grid, below snake/food)
        self.canvas.tag_raise("grass", "grid")
        self.scale_tag("grass")
