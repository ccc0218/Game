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

"""LV3 DEEP SEA — 幽暗深海 (4x2 獨立恆定 0.8x 移速加速帶，觸碰僅玩家 2x 加速 1 秒)"""
from base_level import BaseLevelLogic


class LevelLogic(BaseLevelLogic):
    level_id = 3
    name = "DEEP SEA"

    def setup(self, app):
        app.refresh_current_blocks()



# ==========================================
# LV3 專屬詳細實作 (由 main.py 自動綁定至主引擎)
# ==========================================
class LevelMixin:
    def refresh_current_blocks(self):
        if not self.is_running or self.theme_idx != 2 or self.canvas is None:
            return
        self.current_streams = []
        self.current_move_accum = 0.0
        head_x, head_y = self.snake_coords[0]
        attempts = 0
        while len(self.current_streams) < 3 and attempts < 120:
            attempts += 1
            bw = 4
            bh = 2
            gx = random.randint(1, GRID_COLS - bw - 1) * SPACE_SIZE
            gy = random.randint(1, GRID_ROWS - bh - 1) * SPACE_SIZE
            dist = (abs(gx - head_x) + abs(gy - head_y)) // SPACE_SIZE
            if dist < SAFE_SPAWN_RADIUS_CELLS:
                continue
            dx, dy = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
            self.current_streams.append({
                "x": gx, "y": gy, "w": bw, "h": bh,
                "dx": dx, "dy": dy, "steps_left": random.randint(5, 11),
            })
        self._sync_current_cells()
        self.draw_environment_mechanics()
        # 獨立計時器驅動海流移動，確保玩家觸碰加速帶時「只有玩家加速，加速帶維持原速」
        step_ms = max(40, int(round(self.base_level_speed / CURRENT_SPEED_RATIO)))
        self.schedule_job("current_move", step_ms, self._current_move_tick)
        if self.current_sprite.has_frames:
            self.schedule_job("current_anim", self.current_sprite.frame_interval_ms, self._animate_currents)

    def _current_move_tick(self):
        if not self.is_running or self.theme_idx != 2 or self.canvas is None:
            return
        self.move_ocean_currents()
        self.draw_environment_mechanics()
        step_ms = max(40, int(round(self.base_level_speed / CURRENT_SPEED_RATIO)))
        self.schedule_job("current_move", step_ms, self._current_move_tick)

    def _animate_currents(self):
        if not self.is_running or self.theme_idx != 2 or self.canvas is None:
            return
        if self.current_sprite.has_frames:
            self.current_sprite.advance_frame()
            self.draw_environment_mechanics()
        self.schedule_job("current_anim", self.current_sprite.frame_interval_ms, self._animate_currents)

    def _get_current_tk(self, w_cells, h_cells):
        if not self.current_sprite.has_frames:
            return None
        f_idx = self.current_sprite.current_frame_index()
        max_w = max(1, int(round(w_cells * SPACE_SIZE * self.ui_scale)))
        max_h = max(1, int(round(h_cells * SPACE_SIZE * self.ui_scale)))
        key = (f_idx, max_w, max_h)
        if key in self.current_disp_cache:
            return self.current_disp_cache[key]
        entry = self.current_sprite.raw_entries[f_idx]
        photo = None
        if HAS_PIL and entry["pil_img"] is not None:
            ow, oh = entry["pil_img"].size
            sc = min(max_w / max(1, ow), max_h / max(1, oh))
            dw, dh = max(1, int(round(ow * sc))), max(1, int(round(oh * sc)))
            photo = ImageTk.PhotoImage(entry["pil_img"].resize((dw, dh), Image.Resampling.NEAREST))
        else:
            try:
                raw_tk = tk.PhotoImage(file=entry["path"])
                ow, oh = raw_tk.width(), raw_tk.height()
                sc = min(max_w / max(1, ow), max_h / max(1, oh))
                dw, dh = max(1, int(round(ow * sc))), max(1, int(round(oh * sc)))
                photo = self._scale_tk_photo(raw_tk, dw, dh)
            except tk.TclError:
                photo = None
        self.current_disp_cache[key] = photo
        return photo

    def _sync_current_cells(self):
        self.current_cells = set()
        for st in self.current_streams:
            for ix in range(st["w"]):
                for iy in range(st["h"]):
                    self.current_cells.add((st["x"] + ix * SPACE_SIZE, st["y"] + iy * SPACE_SIZE))

    def move_ocean_currents(self):
        if not self.current_streams:
            return
        for st in self.current_streams:
            if st["steps_left"] <= 0:
                st["dx"], st["dy"] = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
                st["steps_left"] = random.randint(5, 11)
            nx = st["x"] + st["dx"] * SPACE_SIZE
            ny = st["y"] + st["dy"] * SPACE_SIZE
            max_x = GAME_WIDTH - st["w"] * SPACE_SIZE
            max_y = GAME_HEIGHT - st["h"] * SPACE_SIZE
            if nx < 0 or nx > max_x:
                st["dx"] = -st["dx"]
                nx = st["x"] + st["dx"] * SPACE_SIZE
            if ny < 0 or ny > max_y:
                st["dy"] = -st["dy"]
                ny = st["y"] + st["dy"] * SPACE_SIZE
            st["x"] = max(0, min(max_x, nx))
            st["y"] = max(0, min(max_y, ny))
            st["steps_left"] -= 1
        self._sync_current_cells()
