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

"""LV8 COSMIC SPACE — 宇宙星空 (旋轉隕石，無 1 秒緩衝遵守 6 格安全區)"""
from base_level import BaseLevelLogic


class LevelLogic(BaseLevelLogic):
    level_id = 8
    name = "COSMIC SPACE"

    def setup(self, app):
        app.meteors = []
        app.schedule_meteor_waves()


# ==========================================
# LV8 專屬詳細實作 (由 main.py 自動綁定至主引擎)
# ==========================================
class LevelMixin:
    def schedule_meteor_waves(self):
        self.meteors = []
        # 允許一開始馬上出現第一顆隕石（遵守距離主角 6 格安全區），其餘分批隨機入場
        self.spawn_single_meteor()
        base_delays = [1400, 2900, 4500]
        for idx, base in enumerate(base_delays):
            delay = base + random.randint(0, 800)
            self.schedule_job(f"meteor_{idx}", delay, self.spawn_single_meteor)
        self._start_meteor_anim()

    def _start_meteor_anim(self):
        if self.meteor_sprite.has_frames:
            self.schedule_job("meteor_anim", self.meteor_sprite.frame_interval_ms, self._animate_meteors)

    def _animate_meteors(self):
        if not self.is_running or self.canvas is None or self.theme_idx not in (7, 9):
            return
        if self.meteor_sprite.has_frames:
            self.meteor_sprite.advance_frame()
            if self.meteors:
                self.draw_environment_mechanics()
        self.schedule_job("meteor_anim", self.meteor_sprite.frame_interval_ms, self._animate_meteors)

    def spawn_single_meteor(self):
        if not self.is_running or self.theme_idx not in (7, 9) or self.canvas is None:
            return
        if self.theme_idx == 9 and self.selected_mode == "NORMAL":
            return
        used_rows = {m["y"] // SPACE_SIZE for m in self.meteors}
        head_x, head_y = self.snake_coords[0]
        head_row = head_y // SPACE_SIZE
        # 遵守與主角蛇頭 6 格安全區（若蛇頭靠近左邊入口，避開蛇頭上下 6 格內的列）
        safe_rows = []
        for r in range(1, GRID_ROWS - 2):
            if r in used_rows:
                continue
            dist_from_entry = (abs(0 - head_x) + abs(r * SPACE_SIZE - head_y)) // SPACE_SIZE
            if dist_from_entry >= SAFE_SPAWN_RADIUS_CELLS and abs(r - head_row) >= 2:
                safe_rows.append(r)
        if not safe_rows:
            safe_rows = [r for r in range(1, GRID_ROWS - 2) if r not in used_rows] or [1]
        row = random.choice(safe_rows)
        # 每一關相同生物保持一致速度 (Lv.8/Lv.10 隕石統一 move_every=3)
        self.meteors.append({
            "x": -SPACE_SIZE * 2,
            "y": row * SPACE_SIZE,
            "move_every": 3,
            "offset": 0,
            "respawn_at": 0.0,
        })
        self.draw_environment_mechanics()

    def get_meteor_cells(self):
        cells = set()
        for m in self.meteors:
            mx, my = m["x"], m["y"]
            for dx in range(2):
                for dy in range(2):
                    cx = mx + dx * SPACE_SIZE
                    cy = my + dy * SPACE_SIZE
                    if 0 <= cx < GAME_WIDTH and 0 <= cy < GAME_HEIGHT:
                        cells.add((cx, cy))
        return cells
