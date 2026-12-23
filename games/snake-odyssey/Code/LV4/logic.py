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

"""LV4 SKY & CLOUDS — 晴空雲海 (開局畫布內隨機生成雲層，後續左右飄入)"""
from base_level import BaseLevelLogic


class LevelLogic(BaseLevelLogic):
    level_id = 4
    name = "SKY & CLOUDS"

    def setup(self, app):
        app.clouds = []
        app.schedule_cloud_spawns()
        app.animate_clouds()


# ==========================================
# LV4 專屬詳細實作 (由 main.py 自動綁定至主引擎)
# ==========================================
class LevelMixin:
    def schedule_cloud_spawns(self):
        # 一開始直接隨機生成在畫布內（不需 6 格防呆）
        self.spawn_single_cloud(in_canvas=True)
        self.spawn_single_cloud(in_canvas=True)
        base_delays = [1700, 3500]
        for i, base in enumerate(base_delays):
            delay = base + random.randint(0, 700)
            self.schedule_job(f"cloud_{i}", delay, self.spawn_single_cloud)

    def spawn_single_cloud(self, in_canvas=False):
        if not self.is_running or self.theme_idx != 3 or self.canvas is None:
            return
        w = random.randint(130, 175)
        h = random.randint(48, 62)
        direction = random.choice([1, -1])
        spd = random.choice([1.3, 2.5, 4.0]) * direction
        if in_canvas:
            x = float(random.randint(20, max(20, GAME_WIDTH - w - 20)))
        else:
            x = float(-w - 20) if direction > 0 else float(GAME_WIDTH + 20)
        y = random.randint(40, GAME_HEIGHT - 100)
        self.clouds.append({"x": x, "y": y, "w": w, "h": h, "speed": spd, "wait_until": 0.0})

    def animate_clouds(self):
        if not self.is_running or self.theme_idx != 3 or self.canvas is None:
            if self.canvas is not None:
                self.canvas.delete("cloud")
            return
        now = time.monotonic()
        for c in self.clouds:
            if now < c.get("wait_until", 0.0):
                continue
            c["x"] += c["speed"]
            if (c["speed"] > 0 and c["x"] > GAME_WIDTH + 30) or (c["speed"] < 0 and c["x"] < -c["w"] - 30):
                direction = random.choice([1, -1])
                c["speed"] = random.choice([1.3, 2.5, 4.0]) * direction
                c["x"] = float(-c["w"] - 20) if direction > 0 else float(GAME_WIDTH + 20)
                c["y"] = random.randint(50, GAME_HEIGHT - 110)
                c["wait_until"] = now + random.uniform(0.6, 2.4)
        self.draw_clouds()
        self.schedule_job("clouds", 60, self.animate_clouds)

    def draw_clouds(self):
        if self.canvas is None:
            return
        self.canvas.delete("cloud")
        for c in self.clouds:
            x, y, w, h = c["x"], c["y"], c["w"], c["h"]
            self.canvas.create_oval(
                x, y + 10, x + w * 0.55, y + h,
                fill="#FFFFFF", stipple="gray50", outline="", tag="cloud"
            )
            self.canvas.create_oval(
                x + w * 0.25, y, x + w * 0.8, y + h - 4,
                fill="#FFFFFF", stipple="gray50", outline="", tag="cloud"
            )
            self.canvas.create_oval(
                x + w * 0.48, y + 12, x + w, y + h,
                fill="#FFFFFF", stipple="gray50", outline="", tag="cloud"
            )
        self.scale_tag("cloud")
        self.canvas.tag_raise("cloud")
