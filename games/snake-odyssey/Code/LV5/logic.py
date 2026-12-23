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

"""LV5 VOLCANO — 火山熔岩 (Minecraft 隨機像素岩漿裂縫 + 2 隻 2x2 火焰生物)"""
from base_level import BaseLevelLogic


class LevelLogic(BaseLevelLogic):
    level_id = 5
    name = "VOLCANO"

    def setup(self, app):
        app.start_lava_cycle()
        app.spawn_flame_creatures()

    def on_tick(self, app):
        if app.flame_creatures:
            app.flame_move_accum += app.flame_speed_mult
            while app.flame_move_accum >= 1.0:
                app.flame_move_accum -= 1.0
                app.move_flame_creatures()


# ==========================================
# LV5 專屬詳細實作 (由 main.py 自動綁定至主引擎)
# ==========================================
class LevelMixin:
    def start_lava_cycle(self):
        if not self.is_running or self.theme_idx not in (4, 9):
            return
        self._prev_lava_cells = set(self.lava_cells)
        self.lava_cells.clear()
        self.lava_pixel_patterns.clear()
        self.lava_phase = "WARN"
        self.lava_warn_visible = True
        self.lava_warn_step = 0

        occupied = self.get_occupied_cells()
        head_x, head_y = self.snake_coords[0]
        fissures_created = 0
        attempts = 0
        lava_palette = ["#991B1B", "#B91C1C", "#DC2626", "#EA580C", "#F97316", "#FACC15", "#FEF08A"]
        lava_weights = [12, 18, 22, 20, 14, 10, 4]

        while fissures_created < 4 and attempts < 260:
            attempts += 1
            length = random.randint(4, 6)
            cx = random.randint(2, GRID_COLS - 3) * SPACE_SIZE
            cy = random.randint(2, GRID_ROWS - 3) * SPACE_SIZE
            cells = [(cx, cy)]
            dx, dy = random.choice([(SPACE_SIZE, 0), (-SPACE_SIZE, 0), (0, SPACE_SIZE), (0, -SPACE_SIZE)])
            for _ in range(length - 1):
                # 隨機轉折產生不規則裂縫形狀（每次都不一樣）
                if random.random() < 0.4:
                    dx, dy = random.choice([(SPACE_SIZE, 0), (-SPACE_SIZE, 0), (0, SPACE_SIZE), (0, -SPACE_SIZE)])
                nx, ny = cx + dx, cy + dy
                if 2 * SPACE_SIZE <= nx < GAME_WIDTH - 2 * SPACE_SIZE and 2 * SPACE_SIZE <= ny < GAME_HEIGHT - 2 * SPACE_SIZE:
                    if (nx, ny) not in cells:
                        cells.append((nx, ny))
                        cx, cy = nx, ny

            if len(cells) < 3:
                continue
            valid = True
            for lx, ly in cells:
                dist = (abs(lx - head_x) + abs(ly - head_y)) // SPACE_SIZE
                if (lx, ly) in occupied or (lx, ly) in self.lava_cells or dist < 4:
                    valid = False
                    break
            # 盡量避免與上一輪岩漿完全重疊
            if valid and self._prev_lava_cells and set(cells).issubset(self._prev_lava_cells):
                continue
            if valid:
                for c in cells:
                    self.lava_cells.add(c)
                    self.lava_pixel_patterns[c] = random.choices(lava_palette, weights=lava_weights, k=16)
                fissures_created += 1

        self.draw_environment_mechanics()
        self.blink_lava_warning()

    def blink_lava_warning(self):
        if not self.is_running or self.theme_idx not in (4, 9) or self.lava_phase != "WARN":
            return
        # Accelerating flash intervals (bright red flicker speeds up right before eruption)
        intervals = [340, 280, 220, 175, 135, 105, 80, 65, 55, 45]
        if self.lava_warn_step >= len(intervals):
            self.activate_lava()
            return
        self.lava_warn_visible = not self.lava_warn_visible
        self.draw_environment_mechanics()
        delay = intervals[self.lava_warn_step]
        self.lava_warn_step += 1
        self.schedule_job("lava", delay, self.blink_lava_warning)

    def _spawn_one_flame_creature(self):
        hx, hy = self.snake_coords[0]
        occupied = self.get_occupied_cells()
        for _ in range(100):
            fx = random.randint(2, GRID_COLS - 4) * SPACE_SIZE
            fy = random.randint(2, GRID_ROWS - 4) * SPACE_SIZE
            dist = (abs(fx - hx) + abs(fy - hy)) // SPACE_SIZE
            if dist >= SAFE_SPAWN_RADIUS_CELLS and (fx, fy) not in occupied:
                vx, vy = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)])
                self.flame_creatures.append({
                    "x": fx, "y": fy, "size": 2,
                    "vx": vx, "vy": vy, "steps_left": random.randint(6, 12),
                })
                occupied.add((fx, fy))
                break
        if self.flame_sprite.has_frames and self.flame_creatures and "flame_anim" not in self.jobs:
            self.schedule_job("flame_anim", self.flame_sprite.frame_interval_ms, self._animate_flames)

    def spawn_flame_creatures(self):
        self.flame_creatures = []
        self.flame_move_accum = 0.0
        for _ in range(2):
            self._spawn_one_flame_creature()

    def _animate_flames(self):
        if not self.is_running or self.theme_idx not in (4, 9) or self.canvas is None:
            return
        if self.flame_sprite.has_frames:
            self.flame_sprite.advance_frame()
            if self.flame_creatures:
                self.draw_environment_mechanics()
        self.schedule_job("flame_anim", self.flame_sprite.frame_interval_ms, self._animate_flames)

    def move_flame_creatures(self):
        for fc in self.flame_creatures:
            sz = fc.get("size", 2)
            max_x = GAME_WIDTH - sz * SPACE_SIZE
            max_y = GAME_HEIGHT - sz * SPACE_SIZE
            if fc["steps_left"] <= 0:
                fc["vx"], fc["vy"] = random.choice(
                    [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
                )
                fc["steps_left"] = random.randint(6, 12)
            nx = fc["x"] + fc["vx"] * SPACE_SIZE
            ny = fc["y"] + fc["vy"] * SPACE_SIZE
            if nx < 0 or nx > max_x:
                fc["vx"] = -fc["vx"]
                nx = max(0, min(max_x, fc["x"] + fc["vx"] * SPACE_SIZE))
            if ny < 0 or ny > max_y:
                fc["vy"] = -fc["vy"]
                ny = max(0, min(max_y, fc["y"] + fc["vy"] * SPACE_SIZE))
            fc["x"], fc["y"] = nx, ny
            fc["steps_left"] -= 1

    def activate_lava(self):
        if not self.is_running or self.theme_idx not in (4, 9):
            return
        self.lava_phase = "ACTIVE"
        self.lava_warn_visible = True
        self.draw_environment_mechanics()
        self.schedule_job("lava", 3000, self.cooldown_lava)

    def cooldown_lava(self):
        if not self.is_running or self.theme_idx not in (4, 9):
            return
        self.lava_cells.clear()
        self.lava_pixel_patterns.clear()
        self.lava_phase = "IDLE"
        self.lava_warn_visible = False
        self.draw_environment_mechanics()
        self.schedule_job("lava", 1500, self.start_lava_cycle)
