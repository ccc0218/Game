import importlib.util
import json
import math
import os
import random
import re
import sys
import time
import tkinter as tk
from collections import deque
from datetime import datetime
from fractions import Fraction

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# ==============================================================================
# ★ 快速調整設定區 (QUICK SETTINGS) — 常用數值都在這裡，可直接修改 ★
# ==============================================================================
POINTS_PER_LEVEL = 1          # LV1~LV8 每關吃幾個食物進入下一關
LV9_POINTS_REQUIRED = 2       # LV9 需連吃幾個食物才開啟魔王傳送門
LV9_TRAIL_LENGTH = 3          # LV9 星光食物軌跡長度 (3 顆)
LV9_MIN_STRAIGHT_STEPS = 2    # LV9 食物至少連續同方向移動幾步才能轉向
BASE_SPEED = 120              # 基礎移動速度 (毫秒/格，數字越小越快)
MIN_SPEED = 40                # 最快速度上限 (毫秒/格)
GAME_WIDTH = 600              # 畫布寬度 (像素)
GAME_HEIGHT = 600             # 畫布高度 (像素)
SPACE_SIZE = 20               # 每格網格大小 (像素，600/20 = 30格)
BODY_PARTS = 3                # 開局初始蛇身長度
MONEY_PER_POINT = 5           # 每吃 1 個食物獲得的金錢

FINAL_BOSS_HEARTS = 10        # 魔王愛心數 (滿血 10 顆像素愛心)
BOSS_DAMAGE = 20              # 每次聖光攻擊扣血量
BOSS_BONUS_MONEY = 500        # 擊敗魔王額外獎金
BOSS_INITIAL_SIZE_CELLS = 6   # 魔王初始大小 (格數，6=120x120px，進化後變 7~8 格)
BOSS_SPEED_RATIO = 0.3        # 魔王追蹤玩家蛇頭移動速度倍率 (0.3 = 玩家當前速度的 30%)
CURRENT_SPEED_RATIO = 0.35    # LV3 海洋加速帶緩慢移動速度倍率 (獨立恆定 0.35 倍，不隨玩家加速)
WILD_SNAKE_SPEED_RATIO = 0.6  # LV6 叢林野蛇移動速度倍率 (0.6 = 玩家速度的 60%)
FLAME_SPEED_RATIO = 0.5       # LV5/LV10 火焰生物統一移動速度倍率 (0.5 = 玩家速度的 50%)
LASER_SPEED_RATIO = 0.5       # LV7 賽博龐克雷射光束移動速度倍率 (0.5 = 玩家速度的 50%)
LASER_LENGTH_CELLS = 4        # LV7 雷射光束長度 (4 格)
LASER_SPAWN_INTERVAL_MS = 2000 # LV7 雷射光束生成間隔 (2000ms = 數量再減半，約每 2 秒 1 道)
FIREBALL_SIZE_CELLS = 2       # LV10 小火球 (creatureA) 大小 (2 = 2x2 格)
FIREBALL_MOVE_INTERVAL_MS = 1740  # LV10 小火球移動間隔 (毫秒，速度再降 50%)

SHIELD_COST = 100             # 商店：護盾價格
HALF_GROWTH_COST = 100        # 商店：減半成長價格
BIG_FOOD_COST = 100           # 商店：2x2 大食物價格

SAFE_SPAWN_RADIUS_CELLS = 6   # 障礙物/生物生成時，距離蛇頭最少安全格數
SPEED_TIERS = {               # 動態物件三段速度 (每 N 個 tick 動 1 格，越小越快)
    "SLOW": 5,
    "MEDIUM": 3,
    "FAST": 2,
}

# 魔王圖檔路徑前綴設定 (支援兩階段：normal=1~5命 bossA，evolved=6~10命發狂 bossB)
BOSS_CONFIGS = {
    10: {
        "normal": "Image/LV10/bossA/bossA",
        "evolved": "Image/LV10/bossB/bossB",
    },
}
# ==============================================================================

# 衍生常數 (不需手動修改)
GRID_COLS = GAME_WIDTH // SPACE_SIZE
GRID_ROWS = GAME_HEIGHT // SPACE_SIZE
BOSS_MAX_HP = FINAL_BOSS_HEARTS * BOSS_DAMAGE
FONT_FAMILY = "Segoe UI"

# ==========================================
# Data-Driven Config & Level Loader
# (非邏輯設計資料由 game_config.json 與 levels/level_X.json 載入)
# ==========================================
BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = getattr(sys, "_MEIPASS", BASE_DIR)
BG_DIR = os.path.join(ASSET_DIR, "Image", "Background")
RENDERED_BG_DIR = os.path.join(BG_DIR, "_rendered")
BOSS_IMG_DIR = os.path.join(ASSET_DIR, "Image", "Boss")
CODE_DIR = os.path.join(BASE_DIR, "code")
LEVELS_DIR = CODE_DIR
GAME_CONFIG_FILE = os.path.join(BASE_DIR, "game_config.json")
SAVE_FILE = os.path.join(BASE_DIR, "save_data.json")
LEGACY_HIGH_SCORE_FILE = os.path.join(BASE_DIR, "snake_high_score.txt")


def load_game_config():
    """Load global non-logic UI, economy, and shop settings from game_config.json."""
    defaults = {
        "window": {
            "title": "SNAKE ODYSSEY",
            "game_width": 600,
            "game_height": 600,
            "space_size": 20,
            "top_bar_height": 44,
            "font_family": "Segoe UI",
            "bg_color": "#111318",
            "home_bg_color": "#0D0F14",
            "fullscreen_bg_color": "#000000",
        },
        "gameplay": {
            "base_speed_ms": 120,
            "min_speed_ms": 40,
            "body_parts": 3,
            "points_per_level": 2,
            "money_per_point": 5,
            "safe_spawn_radius_cells": 6,
            "speed_tiers": {"SLOW": 5, "MEDIUM": 3, "FAST": 2},
        },
        "boss_defaults": {"hearts": 10, "damage_per_hit": 20, "bonus_money": 500},
        "shop_items": [],
        "ui_texts": {
            "home_title": "SNAKE ODYSSEY",
            "home_subtitle": "10 REALMS  |  BOSS BATTLE",
        },
    }
    if os.path.exists(GAME_CONFIG_FILE):
        try:
            with open(GAME_CONFIG_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            for k, v in loaded.items():
                if isinstance(v, dict) and isinstance(defaults.get(k), dict):
                    defaults[k].update(v)
                else:
                    defaults[k] = v
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[Config] Failed to load game_config.json: {exc}")
    return defaults


class LevelLoader:
    """
    從 code/LV1 ~ code/LV10 載入每一關各自的 config.json 與 logic.py。
    日後新增關卡時只需新增 code/LV{N}/config.json + logic.py 與 Image/LV{N}/bg.png。
    """
    REQUIRED_SECTIONS = ("stage_info", "background", "static_entities", "dynamic_entities")

    @staticmethod
    def _extract_lv_num(dirname):
        m = re.match(r"^LV(\d+)$", dirname, re.IGNORECASE)
        return int(m.group(1)) if m else 9999

    @classmethod
    def _iter_lv_dirs(cls, code_dir=CODE_DIR):
        if not os.path.isdir(code_dir):
            return []
        entries = [
            d for d in os.listdir(code_dir)
            if os.path.isdir(os.path.join(code_dir, d)) and re.match(r"^LV\d+$", d, re.IGNORECASE)
        ]
        entries.sort(key=cls._extract_lv_num)
        return [(cls._extract_lv_num(d), os.path.join(code_dir, d)) for d in entries]

    @classmethod
    def load_all_levels(cls, code_dir=CODE_DIR):
        levels = []
        for _, lv_dir in cls._iter_lv_dirs(code_dir):
            cfg_path = os.path.join(lv_dir, "config.json")
            if not os.path.exists(cfg_path):
                continue
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if all(sec in data for sec in cls.REQUIRED_SECTIONS):
                    levels.append(data)
            except (OSError, json.JSONDecodeError) as exc:
                print(f"[LevelLoader] Failed to load {cfg_path}: {exc}")
        return levels

    @classmethod
    def load_all_level_logics(cls, code_dir=CODE_DIR):
        logics = {}
        mixins = []
        if code_dir not in sys.path:
            sys.path.insert(0, code_dir)
        for lv_num, lv_dir in cls._iter_lv_dirs(code_dir):
            logic_path = os.path.join(lv_dir, "logic.py")
            if not os.path.exists(logic_path):
                continue
            try:
                spec = importlib.util.spec_from_file_location(f"lv_{lv_num}_logic", logic_path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                if hasattr(mod, "LevelLogic"):
                    logics[lv_num] = mod.LevelLogic()
                if hasattr(mod, "LevelMixin"):
                    mixins.append(mod.LevelMixin)
            except Exception as exc:
                print(f"[LevelLoader] Failed to load {logic_path}: {exc}")
        return logics, mixins


def build_themes_from_levels(levels):
    """Convert levels/level_X.json configs into runtime theme dictionaries."""
    themes = []
    for lv in levels:
        info = lv["stage_info"]
        bg = lv["background"]
        items = lv.get("static_entities", {}).get("items", [])
        food_color = items[0].get("fallback_color", "#FF3333") if items else "#FF3333"
        snake_colors = info.get("snake_colors", {})
        bg_path = bg.get("image_path") or ""
        flash_path = bg.get("flash_image_path") or ""
        themes.append({
            "name": info.get("name", f"LEVEL {info.get('level_id', 1)}"),
            "bg_file": os.path.basename(bg_path) if bg_path else "",
            "bg_path": bg_path,
            "flash_file": os.path.basename(flash_path) if flash_path else "",
            "flash_path": flash_path,
            "bg": bg.get("fallback_color", "#0A0A0A"),
            "grid": bg.get("grid_color", "#1F3322"),
            "flash": bg.get("flash_color", "#142416"),
            "flicker_ms": int(bg.get("flicker_ms", 0)),
            "hide_grid_on_flash": bool(bg.get("hide_grid_on_flash", False)),
            "head": snake_colors.get("head", "#00FF66"),
            "body": snake_colors.get("body", "#00CC44"),
            "outline": snake_colors.get("outline", "#008822"),
            "shape": snake_colors.get("shape", "arcade"),
            "food": food_color,
            "mechanic": info.get("mechanic", "CLASSIC"),
            "speed_multiplier": float(info.get("speed_multiplier", 1.0)),
            "target_score": int(info.get("target_score", 2)),
            "raw_level": lv,
        })
    return themes


GAME_CONFIG = load_game_config()
FONT_FAMILY = GAME_CONFIG.get("window", {}).get("font_family", FONT_FAMILY)

# 商店項目說明由 game_config.json 載入，價格套用上方快速設定區
_COST_OVERRIDES = {
    "shield": SHIELD_COST,
    "half_growth": HALF_GROWTH_COST,
    "big_food": BIG_FOOD_COST,
}
SHOP_ITEMS = GAME_CONFIG.get("shop_items", [])
for _it in SHOP_ITEMS:
    if _it.get("key") in _COST_OVERRIDES:
        _it["cost"] = _COST_OVERRIDES[_it["key"]]

LEVEL_CONFIGS = LevelLoader.load_all_levels()
LEVEL_LOGICS, LEVEL_MIXINS = LevelLoader.load_all_level_logics()
THEMES = build_themes_from_levels(LEVEL_CONFIGS)


class AnimatedBoss:
    """
    模組化 4 幀乒乓循環動畫魔王類別 (1 -> 2 -> 3 -> 4 -> 3 -> 2 -> 1...)：
    - 預先掃描 4 幀各自的不規則像素碰撞箱 `frame_hitboxes[0..3]`
    - 預先生成 4 幀純紅受傷剪影 `hurt_frames[0..3]` (#FF0000)
    - 支援無圖檔或僅 1 張圖檔時的安全降級備援
    """
    PING_PONG_ORDER = [0, 1, 2, 3, 2, 1]
    CYCLE_DURATION_MS = 1500  # 固定 1.5 秒一個乒乓循環週期 (4張=250ms/幀, 3張=375ms/幀)
    FRAME_INTERVAL_MS = 250

    def __init__(self, prefix_path, fallback_prefix="Image/LV10/boss/boss", loop_mode="ping_pong"):
        self.prefix_path = prefix_path
        self.raw_entries = self._load_frame_entries(prefix_path)
        if not self.raw_entries and fallback_prefix:
            self.raw_entries = self._load_frame_entries(fallback_prefix)

        self.hitbox_masks = self._load_hitbox_masks(prefix_path)

        n = len(self.raw_entries)
        if loop_mode == "forward" and n >= 1:
            self.sequence = list(range(n))
        elif n >= 4:
            self.sequence = list(self.PING_PONG_ORDER)
        elif n >= 2:
            self.sequence = list(range(n)) + list(range(n - 2, 0, -1))
        else:
            self.sequence = [0]

        self.seq_step = 0
        self.hurt_timer = 0
        self.cache = {}

    @staticmethod
    def _load_hitbox_masks(prefix):
        """Load precomputed fine-edge row-span masks (*_hitboxes.json) for instant O(1) collision."""
        abs_prefix = prefix if os.path.isabs(prefix) else os.path.join(ASSET_DIR, prefix)
        mask_path = f"{abs_prefix}_hitboxes.json"
        if os.path.exists(mask_path):
            try:
                with open(mask_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return data.get("frames", [])
            except (OSError, json.JSONDecodeError):
                return []
        return []

    @staticmethod
    def _load_frame_entries(prefix):
        entries = []
        abs_prefix = prefix if os.path.isabs(prefix) else os.path.join(ASSET_DIR, prefix)
        for idx in range(1, 5):
            matched = None
            for ext in (".png", ".jpg", ".jpeg"):
                cand = f"{abs_prefix}_{idx}{ext}"
                if os.path.exists(cand):
                    matched = cand
                    break
            if matched:
                hurt_cand = f"{abs_prefix}_{idx}_hurt.png"
                hurt_path = hurt_cand if os.path.exists(hurt_cand) else None
                pil_img = None
                pil_hurt = None
                if HAS_PIL:
                    try:
                        pil_img = Image.open(matched).convert("RGBA")
                        if hurt_path:
                            pil_hurt = Image.open(hurt_path).convert("RGBA")
                    except Exception:
                        pil_img = None
                entries.append({
                    "path": matched,
                    "hurt_path": hurt_path,
                    "pil_img": pil_img,
                    "pil_hurt": pil_hurt,
                })
        return entries

    @property
    def has_frames(self):
        return len(self.raw_entries) > 0

    @property
    def frame_interval_ms(self):
        """固定 1.5 秒完成一次乒乓循環 (123432=250ms/幀, 1232=375ms/幀)。"""
        return max(50, round(self.CYCLE_DURATION_MS / max(1, len(self.sequence))))

    def reset(self):
        self.seq_step = 0
        self.hurt_timer = 0

    def current_frame_index(self):
        if not self.raw_entries:
            return 0
        return self.sequence[self.seq_step % len(self.sequence)] % len(self.raw_entries)

    def advance_frame(self):
        if len(self.raw_entries) > 1:
            self.seq_step = (self.seq_step + 1) % len(self.sequence)

    def trigger_hurt(self, ticks=2):
        self.hurt_timer = ticks

    def _build_cache_for_size(self, size_cells, ui_scale, scale_tk_fn):
        target_px = size_cells * SPACE_SIZE
        disp_px = max(1, int(round(target_px * ui_scale)))
        key = (size_cells, disp_px)
        if key in self.cache:
            return self.cache[key]

        normal_frames = []
        hurt_frames = []
        frame_hitboxes = []
        frame_cell_offsets = []

        for f_idx, entry in enumerate(self.raw_entries):
            solid_pixels = set()
            cell_offsets = set()
            photo_tk = None
            hurt_tk = None

            # Fast path: use precomputed fine-edge row spans if available (ZERO runtime pixel scan lag!)
            if f_idx < len(self.hitbox_masks):
                m_info = self.hitbox_masks[f_idx]
                mw, mh = max(1, m_info.get("width", target_px)), max(1, m_info.get("height", target_px))
                for ry, spans in enumerate(m_info.get("rows", [])):
                    if not spans:
                        continue
                    gy = min(size_cells - 1, int(ry * size_cells / mh))
                    for sx0, sx1 in spans:
                        gx0 = min(size_cells - 1, int(sx0 * size_cells / mw))
                        gx1 = min(size_cells - 1, int(max(sx0, sx1 - 1) * size_cells / mw))
                        for gx in range(gx0, gx1 + 1):
                            cell_offsets.add((gx, gy))

            if HAS_PIL and entry["pil_img"] is not None:
                if not cell_offsets:
                    logic_img = entry["pil_img"].resize((target_px, target_px), Image.Resampling.NEAREST)
                    l_px = logic_img.load()
                    for py in range(target_px):
                        for px_x in range(target_px):
                            if l_px[px_x, py][3] == 255:
                                solid_pixels.add((px_x, py))
                                cell_offsets.add((px_x // SPACE_SIZE, py // SPACE_SIZE))

                disp_img = entry["pil_img"].resize((disp_px, disp_px), Image.Resampling.LANCZOS)
                photo_tk = ImageTk.PhotoImage(disp_img)
                if entry.get("pil_hurt") is not None:
                    hurt_disp = entry["pil_hurt"].resize((disp_px, disp_px), Image.Resampling.LANCZOS)
                    hurt_tk = ImageTk.PhotoImage(hurt_disp)
                else:
                    d_px = disp_img.load()
                    hurt_img = Image.new("RGBA", (disp_px, disp_px), (0, 0, 0, 0))
                    h_px = hurt_img.load()
                    for py in range(disp_px):
                        for px_x in range(disp_px):
                            if d_px[px_x, py][3] == 255:
                                h_px[px_x, py] = (255, 0, 0, 255)
                    hurt_tk = ImageTk.PhotoImage(hurt_img)
            else:
                try:
                    raw_tk = tk.PhotoImage(file=entry["path"])
                    photo_tk = scale_tk_fn(raw_tk, disp_px, disp_px)
                    if entry.get("hurt_path"):
                        hurt_raw = tk.PhotoImage(file=entry["hurt_path"])
                        hurt_tk = scale_tk_fn(hurt_raw, disp_px, disp_px)
                    else:
                        hurt_tk = photo_tk
                except tk.TclError:
                    pass

            if not cell_offsets:
                cell_offsets = {(dx, dy) for dx in range(size_cells) for dy in range(size_cells)}
            normal_frames.append(photo_tk)
            hurt_frames.append(hurt_tk or photo_tk)
            frame_hitboxes.append(solid_pixels)
            frame_cell_offsets.append(cell_offsets)

        bundle = {
            "normal_frames": normal_frames,
            "hurt_frames": hurt_frames,
            "frame_hitboxes": frame_hitboxes,
            "frame_cell_offsets": frame_cell_offsets,
        }
        self.cache[key] = bundle
        return bundle

    def get_render_data(self, size_cells, ui_scale, scale_tk_fn):
        if not self.has_frames:
            return None
        bundle = self._build_cache_for_size(size_cells, ui_scale, scale_tk_fn)
        idx = self.current_frame_index()
        return (
            bundle["normal_frames"][idx],
            bundle["hurt_frames"][idx],
            bundle["frame_hitboxes"][idx],
            bundle["frame_cell_offsets"][idx],
        )

    def check_collisions(self, seg_x, seg_y, boss_x, boss_y, size_cells, ui_scale, scale_tk_fn):
        """
        兩階段細緻邊緣像素碰撞判定 (Broad-phase AABB -> Narrow-phase Alpha 輪廓遮罩)：
        使用預先產生的 row-span 精細輪廓遮罩，直接比對蛇節中心框 (seg_x+2..+18, seg_y+2..+18)
        與當前播放幀的實體像素邊緣，O(1) 速度零卡頓且 100% 貼合魔王外型。
        """
        if not self.has_frames:
            return None
        target_px = size_cells * SPACE_SIZE
        # Broad-phase AABB reject
        x1, y1, x2, y2 = seg_x + 2, seg_y + 2, seg_x + 18, seg_y + 18
        if x2 <= boss_x or x1 >= boss_x + target_px or y2 <= boss_y or y1 >= boss_y + target_px:
            return False

        f_idx = self.current_frame_index()
        if f_idx < len(self.hitbox_masks):
            m_info = self.hitbox_masks[f_idx]
            mw = max(1, m_info.get("width", target_px))
            mh = max(1, m_info.get("height", target_px))
            rows = m_info.get("rows", [])
            # Map segment intersection box into native mask coordinates
            my1 = max(0, int((y1 - boss_y) * mh / target_px))
            my2 = min(mh, int((y2 - boss_y) * mh / target_px) + 1)
            mx1 = max(0, int((x1 - boss_x) * mw / target_px))
            mx2 = min(mw, int((x2 - boss_x) * mw / target_px) + 1)
            for ry in range(my1, my2):
                for sx0, sx1 in rows[ry]:
                    if sx1 > mx1 and sx0 < mx2:
                        return True
            return False

        bundle = self._build_cache_for_size(size_cells, ui_scale, scale_tk_fn)
        solid_pixels = bundle["frame_hitboxes"][f_idx]
        if not solid_pixels:
            return None
        for py in range(max(y1, boss_y), min(y2, boss_y + target_px)):
            ly = py - boss_y
            for px in range(max(x1, boss_x), min(x2, boss_x + target_px)):
                if (px - boss_x, ly) in solid_pixels:
                    return True
        return False


# ==========================================
# Save Data Manager
# ==========================================
def default_save_data():
    best = 0
    if os.path.exists(LEGACY_HIGH_SCORE_FILE):
        try:
            with open(LEGACY_HIGH_SCORE_FILE, "r", encoding="utf-8") as f:
                best = max(0, int(f.read().strip()))
        except ValueError:
            best = 0
    return {
        "money": 0,
        "best_score": best,
        "history": [],
        "items": {
            "shield": False,
            "half_growth": False,
            "big_food": False,
        },
        "endless_unlocked": False,
    }


def load_save_data():
    data = default_save_data()
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                data["money"] = int(loaded.get("money", 0))
                data["best_score"] = int(loaded.get("best_score", data["best_score"]))
                data["history"] = list(loaded.get("history", []))[:10]
                items = loaded.get("items", {})
                data["items"]["shield"] = bool(items.get("shield", False))
                data["items"]["half_growth"] = bool(items.get("half_growth", False))
                data["items"]["big_food"] = bool(items.get("big_food", False))
                data["endless_unlocked"] = bool(loaded.get("endless_unlocked", False))
        except (ValueError, OSError):
            pass
    return data


def write_save_data(data):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass


# ==========================================
# Main Application
# ==========================================
class SnakeOdysseyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SNAKE ODYSSEY")
        self.root.resizable(True, True)
        self.root.minsize(GAME_WIDTH + 8, GAME_HEIGHT + 52)
        self.root.config(bg="#111318")
        self._last_win_size = (0, 0)
        self._resize_after_id = None

        self.save_data = load_save_data()
        self.bg_cache = {}
        self.selected_mode = "NORMAL"
        self.test_mode = False
        self.fullscreen_mode = False
        self.ui_scale = 1.0

        # Runtime state
        self.is_running = False
        self.screen = "HOME"
        self.jobs = {}
        self.bg_canvas_item = None
        self.bg_flash_state = False

        # Game state
        self.score = 0
        self.theme_idx = 0
        self.base_level_speed = BASE_SPEED
        self.direction = "right"
        self.direction_queue = deque(maxlen=2)
        self.snake_coords = []
        self.food_coord = None
        self.obstacles = set()

        # Shop item runtime flags
        self.active_shield = False
        self.active_half_growth = False
        self.active_big_food = False
        self.growth_counter = 0
        self.invuln_ticks = 0
        self.invuln_until = 0.0

        # Level-specific mechanics state
        self.grass_cells = set()        # Lv.2 visual-only grass turf blocks
        self.grass_sway_phase = 0       # Lv.2 swaying grass animation phase (\, |, /)
        self.current_cells = set()      # Lv.3 ocean current cells (derived from moving streams)
        self.current_streams = []       # Lv.3 moving ocean current streams (0.8x player speed)
        self.current_move_accum = 0.0
        self.speed_boost_until = 0.0    # Lv.3 1-second +50% speed boost timestamp
        self.clouds = []                # Lv.4 [{"x": float, "y": int, "w": int, "speed": float}]
        self.lava_cells = set()         # Lv.5 fissure warning/active cells
        self.lava_pixel_patterns = {}   # Lv.5 Minecraft-style 4x4 sub-pixel lava mosaic per cell
        self._prev_lava_cells = set()
        self.lava_phase = "IDLE"        # IDLE / WARN / ACTIVE
        self.lava_warn_visible = False
        self.lava_warn_step = 0
        self.flame_creatures = []       # Lv.5 2x2 wandering flame creatures (1.5s 3-frame ping-pong)
        self.flame_move_accum = 0.0
        self.wild_snakes = []           # Lv.6 two wild jungle snakes (length 5 each, 0.8x player speed)
        self.wild_snake_move_accum = 0.0
        self.wild_snake = []            # Legacy alias kept empty
        self.wild_snake_dir = "left"
        self.boss_move_accum = 0.0      # Lv.10 boss 0.7x player speed accumulator
        self.portals = []               # Lv.7 [((x1, y1), (x2, y2)), ...] 3 pairs A/B/C
        self.cyber_lasers = []          # Lv.7 straight-line neon laser beams (length 4, 0.5x speed)
        self.laser_move_accum = 0.0
        self.meteors = []               # Lv.8 [{"x": int, "y": int}] (2x2 each)
        self.food_spawn_tick = 0
        self.food_trail = deque(maxlen=LV9_TRAIL_LENGTH)  # Lv.9 3-cell afterimage trail
        self.food_move_dir = "right"
        self.food_dir_steps = 0
        self.trail_touched = set()
        self.level_foods_eaten = 0
        self.gate_open = False
        self.gate_cell = None
        self.game_tick = 0

        # Lv.10 Boss Fight state
        self.boss_active = False
        self.boss_pos = None            # top-left (x, y)
        self.boss_hp = BOSS_MAX_HP
        self.boss_hits = 0
        self.boss_size_cells = 3        # 3x3 initially, grows to 4x4 on hit 6+
        self.boss_evolved = False
        self.boss_move_every = 6
        self.meteor_move_every = 5
        self.boss_hit_flash = 0
        self.boss_bob_offset = 0
        self.boss_speed_mult = 1.0
        self.flame_speed_mult = FLAME_SPEED_RATIO
        self.transition_step = 0
        self.boss_anim_frame = 0
        self.boss_fireballs = []
        self.fireball_interval_ms = 1000
        self.firework_particles = []
        self.boss_anim_frame = 0
        self.boss_sprites = self.load_boss_sprites()
        self.creature_sprites = self.load_creature_sprites()
        self.meteor_sprite = AnimatedBoss("Image/item/meteor/itemA", fallback_prefix=None, loop_mode="forward")
        self.current_sprite = AnimatedBoss("Image/item/ocean_current/current", fallback_prefix=None)
        self.flame_sprite = AnimatedBoss("Image/creature/flame/flame", fallback_prefix=None)
        self.current_disp_cache = {}
        self.level_logics = LEVEL_LOGICS
        self.themes = THEMES
        self.current_speed_ratio = CURRENT_SPEED_RATIO
        self.wild_snake_speed_ratio = WILD_SNAKE_SPEED_RATIO
        self.laser_speed_ratio = LASER_SPEED_RATIO
        self.boss_speed_ratio = BOSS_SPEED_RATIO

        # Build main container
        self.container = tk.Frame(self.root, bg="#111318")
        self.container.pack(fill="both", expand=True)

        # Top HUD Bar (always visible, adapts to screen)
        self.top_bar = tk.Frame(self.container, bg="#161922", padx=14, pady=10, height=44)
        self.top_bar.pack(fill="x")
        self.top_bar.pack_propagate(False)

        self.left_hud = tk.Label(
            self.top_bar, text="", font=(FONT_FAMILY, 12, "bold"),
            fg="#FFD700", bg="#161922"
        )
        self.left_hud.pack(side="left")

        self.center_hud = tk.Label(
            self.top_bar, text="", font=(FONT_FAMILY, 12, "bold"),
            fg="#00FF66", bg="#161922"
        )
        self.center_hud.pack(side="left", expand=True)

        self.right_hud = tk.Label(
            self.top_bar, text="", font=(FONT_FAMILY, 12, "bold"),
            fg="#FF6666", bg="#161922"
        )
        self.right_hud.pack(side="right")

        # 魔王戰專用像素愛心畫布 (滿 10 顆像素心，扣血由最右邊變暗紅)
        self.boss_hearts_canvas = tk.Canvas(
            self.top_bar, bg="#161922", highlightthickness=0, height=28, width=360
        )

        # Content Frame (600x600 fixed area + 4px outer margin so edge strokes never clip)
        self.stage_frame = tk.Frame(
            self.container, width=GAME_WIDTH + 8, height=GAME_HEIGHT + 8, bg="#0D0F14", padx=4, pady=4
        )
        self.stage_frame.pack()
        self.stage_frame.pack_propagate(False)

        self.canvas = None

        # Global key bindings
        self.root.bind("<Left>", lambda e: self.queue_direction("left"))
        self.root.bind("<Right>", lambda e: self.queue_direction("right"))
        self.root.bind("<Up>", lambda e: self.queue_direction("up"))
        self.root.bind("<Down>", lambda e: self.queue_direction("down"))
        self.root.bind("<a>", lambda e: self.queue_direction("left"))
        self.root.bind("<d>", lambda e: self.queue_direction("right"))
        self.root.bind("<w>", lambda e: self.queue_direction("up"))
        self.root.bind("<s>", lambda e: self.queue_direction("down"))
        self.root.bind("<A>", lambda e: self.queue_direction("left"))
        self.root.bind("<D>", lambda e: self.queue_direction("right"))
        self.root.bind("<W>", lambda e: self.queue_direction("up"))
        self.root.bind("<S>", lambda e: self.queue_direction("down"))
        self.root.bind("<space>", self.handle_space_key)
        self.root.bind("<Escape>", self.handle_escape_key)
        self.root.bind("<F11>", lambda e: self.toggle_display_mode())
        self.root.bind("<Configure>", self._on_window_configure)

        self.show_home_screen()
        self.center_window()

    def fs(self, pt):
        return max(7, int(round(pt * self.ui_scale)))

    def disp_size(self):
        return int(round(GAME_WIDTH * self.ui_scale)), int(round(GAME_HEIGHT * self.ui_scale))

    def scale_tag(self, tag):
        if self.canvas is not None and self.ui_scale != 1.0:
            self.canvas.scale(tag, 0, 0, self.ui_scale, self.ui_scale)

    def _on_window_configure(self, event):
        if event.widget is not self.root:
            return
        w, h = event.width, event.height
        if w < 100 or h < 100 or (w, h) == self._last_win_size:
            return
        self._last_win_size = (w, h)
        if self._resize_after_id is not None:
            try:
                self.root.after_cancel(self._resize_after_id)
            except tk.TclError:
                pass
        self._resize_after_id = self.root.after(80, lambda: self._apply_window_scale(w, h))

    @staticmethod
    def _snap_ui_scale(avail_w, avail_h):
        """
        將縮放倍率對齊至可讓 30x30 網格與 600x600 背景圖 100% 像素精準一致的整數格寬
        (每格像素數對應 600 的精確分數倍率，確保全螢幕下畫布格數與背景圖尺寸完全相同)。
        """
        exact_cell_sizes = (20, 24, 25, 28, 30, 32, 35, 36, 40, 45, 48, 50, 60)
        best = 20
        for cell_px in exact_cell_sizes:
            scale = cell_px / float(SPACE_SIZE)
            need_w = GRID_COLS * cell_px
            need_h = GRID_ROWS * cell_px + int(round(44 * scale))
            if need_w <= avail_w and need_h <= avail_h:
                best = cell_px
        return best / float(SPACE_SIZE)

    def _apply_window_scale(self, w, h):
        self._resize_after_id = None
        new_scale = self._snap_ui_scale(w, h)
        if abs(new_scale - self.ui_scale) < 1e-4:
            return
        self.ui_scale = new_scale
        self._refresh_scaled_layout()

    def _refresh_scaled_layout(self):
        if self.ui_scale > 1.01 or self.fullscreen_mode:
            self.root.config(bg="#000000")
            self.container.config(bg="#000000")
            self.container.pack_forget()
            self.container.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.root.config(bg="#111318")
            self.container.config(bg="#111318")
            self.container.place_forget()
            self.container.pack(fill="both", expand=True)

        dw, dh = self.disp_size()
        top_h = int(round(44 * self.ui_scale))
        self.top_bar.config(height=top_h, padx=self.fs(14), pady=self.fs(8))
        hud_font = (FONT_FAMILY, self.fs(12), "bold")
        self.left_hud.config(font=hud_font)
        self.center_hud.config(font=hud_font)
        self.right_hud.config(font=hud_font)
        self.stage_frame.config(width=dw + 8, height=dh + 8)

        if self.screen == "HOME":
            self.show_home_screen()
        elif self.screen == "SHOP":
            self.show_shop_screen()
        elif self.screen == "HISTORY":
            self.show_history_screen()
        elif self.canvas is not None:
            self.canvas.config(width=dw, height=dh)
            self.draw_background(self.theme_idx)
            self.draw_grid(THEMES[self.theme_idx])
            self.redraw_all()
            if self.boss_active:
                self.update_game_hud()
            if self.screen == "PAUSED":
                self.draw_pause_overlay()

    def toggle_display_mode(self):
        self.fullscreen_mode = not self.fullscreen_mode
        self.root.attributes("-fullscreen", self.fullscreen_mode)

        if self.fullscreen_mode:
            self.root.update_idletasks()
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            self.ui_scale = self._snap_ui_scale(sw, sh)
        else:
            self.ui_scale = 1.0
            self.root.geometry(f"{GAME_WIDTH + 8}x{GAME_HEIGHT + 52}")

        self._refresh_scaled_layout()
        if not self.fullscreen_mode:
            self.center_window()

    def center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = int((sw - w) / 2)
        y = int((sh - h) / 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ==========================================
    # Timer & Stage Utilities
    # ==========================================
    def schedule_job(self, name, delay_ms, func):
        self.cancel_job(name)
        self.jobs[name] = self.root.after(delay_ms, func)

    def cancel_job(self, name):
        job_id = self.jobs.pop(name, None)
        if job_id is not None:
            try:
                self.root.after_cancel(job_id)
            except tk.TclError:
                pass

    def cancel_all_jobs(self):
        for name in list(self.jobs.keys()):
            self.cancel_job(name)

    def clear_stage(self):
        self.cancel_all_jobs()
        self.is_running = False
        for widget in self.stage_frame.winfo_children():
            widget.destroy()
        self.canvas = None
        self.bg_canvas_item = None

    def make_button(self, parent, text, command, bg="#2563EB", fg="#FFFFFF", width=16, state="normal"):
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=(FONT_FAMILY, self.fs(12), "bold"),
            bg=bg,
            fg=fg,
            activebackground=bg,
            activeforeground=fg,
            disabledforeground="#777E8C",
            relief="flat",
            bd=0,
            width=width,
            pady=self.fs(8),
            cursor="hand2" if state == "normal" else "arrow",
            state=state,
        )

    # ==========================================
    # Background Image Loader (PIL + Native Fallback)
    # ==========================================
    @staticmethod
    def _scale_tk_photo(photo, target_w, target_h):
        if photo is None:
            return None
        ow, oh = photo.width(), photo.height()
        if ow <= 0 or oh <= 0 or (ow == target_w and oh == target_h):
            return photo
        fx = Fraction(target_w, ow).limit_denominator(10)
        fy = Fraction(target_h, oh).limit_denominator(10)
        return photo.zoom(fx.numerator, fy.numerator).subsample(fx.denominator, fy.denominator)

    def load_bg_variants(self, theme_idx):
        dw, dh = self.disp_size()
        cache_key = (theme_idx, dw, dh)
        if cache_key in self.bg_cache:
            return self.bg_cache[cache_key]

        theme = THEMES[theme_idx]
        lv = theme_idx + 1
        lv_dir = os.path.join(ASSET_DIR, "Image", f"LV{lv}")
        candidates = []
        if theme.get("bg_path"):
            candidates.append(os.path.join(ASSET_DIR, theme["bg_path"]))
        candidates.extend([
            os.path.join(lv_dir, "bg.png"),
            os.path.join(BG_DIR, theme["bg_file"]),
            os.path.join(BASE_DIR, theme["bg_file"]),
        ])
        normal_path = next((p for p in candidates if p and os.path.exists(p)), None)

        flash_candidates = []
        if theme.get("flash_path"):
            flash_candidates.append(os.path.join(ASSET_DIR, theme["flash_path"]))
        flash_candidates.extend([
            os.path.join(lv_dir, "bg_flash.png"),
            os.path.join(RENDERED_BG_DIR, theme["flash_file"]),
        ])
        flash_path = next((p for p in flash_candidates if p and os.path.exists(p)), "")

        normal_tk = None
        flash_tk = None

        if normal_path is not None:
            if HAS_PIL:
                try:
                    base = Image.open(normal_path).convert("RGB").resize(
                        (dw, dh), Image.LANCZOS
                    )
                    normal_tk = ImageTk.PhotoImage(base)
                    if theme["flicker_ms"] > 0:
                        if os.path.exists(flash_path):
                            f_img = Image.open(flash_path).convert("RGB").resize(
                                (dw, dh), Image.LANCZOS
                            )
                            flash_tk = ImageTk.PhotoImage(f_img)
                        else:
                            tint = Image.new("RGB", (dw, dh), theme["flash"])
                            flash_tk = ImageTk.PhotoImage(Image.blend(base, tint, 0.35))
                except Exception:
                    normal_tk = None
                    flash_tk = None
            else:
                try:
                    normal_tk = self._scale_tk_photo(tk.PhotoImage(file=normal_path), dw, dh)
                    if theme["flicker_ms"] > 0 and os.path.exists(flash_path):
                        flash_tk = self._scale_tk_photo(tk.PhotoImage(file=flash_path), dw, dh)
                except tk.TclError:
                    normal_tk = None
                    flash_tk = None

        self.bg_cache[cache_key] = (normal_tk, flash_tk)
        return normal_tk, flash_tk

    def load_boss_final_bg(self):
        dw, dh = self.disp_size()
        cache_key = ("boss_final", dw, dh)
        if cache_key in self.bg_cache:
            return self.bg_cache[cache_key]
        lv10_dir = os.path.join(ASSET_DIR, "Image", "LV10")
        normal_path = next(
            (p for p in (
                os.path.join(lv10_dir, "bg_boss_final.png"),
                os.path.join(RENDERED_BG_DIR, "bg_boss_final.png"),
            ) if os.path.exists(p)),
            "",
        )
        flash_path = next(
            (p for p in (
                os.path.join(lv10_dir, "bg_boss_final_flash.png"),
                os.path.join(RENDERED_BG_DIR, "bg_boss_final_flash.png"),
            ) if os.path.exists(p)),
            "",
        )
        raw_jpg = os.path.join(BG_DIR, "boss.jpg")

        normal_tk = None
        flash_tk = None
        if os.path.exists(normal_path):
            if HAS_PIL:
                try:
                    n_img = Image.open(normal_path).convert("RGB").resize((dw, dh), Image.LANCZOS)
                    normal_tk = ImageTk.PhotoImage(n_img)
                    if os.path.exists(flash_path):
                        f_img = Image.open(flash_path).convert("RGB").resize((dw, dh), Image.LANCZOS)
                        flash_tk = ImageTk.PhotoImage(f_img)
                except Exception:
                    normal_tk = None
            else:
                try:
                    normal_tk = self._scale_tk_photo(tk.PhotoImage(file=normal_path), dw, dh)
                    if os.path.exists(flash_path):
                        flash_tk = self._scale_tk_photo(tk.PhotoImage(file=flash_path), dw, dh)
                except tk.TclError:
                    normal_tk = None
        elif HAS_PIL and os.path.exists(raw_jpg):
            try:
                base = Image.open(raw_jpg).convert("RGB").resize((dw, dh), Image.LANCZOS)
                normal_tk = ImageTk.PhotoImage(base)
                tint = Image.new("RGB", (dw, dh), (120, 10, 20))
                flash_tk = ImageTk.PhotoImage(Image.blend(base, tint, 0.4))
            except Exception:
                normal_tk = None

        self.bg_cache[cache_key] = (normal_tk, flash_tk)
        return normal_tk, flash_tk

    def load_boss_sprites(self):
        """Instantiate modular AnimatedBoss instances (supports normal bossA + evolved bossB)."""
        bosses = {}
        for lv, spec in BOSS_CONFIGS.items():
            if isinstance(spec, dict):
                ab_norm = AnimatedBoss(spec.get("normal", ""), fallback_prefix=None)
                ab_evol = AnimatedBoss(spec.get("evolved", ""), fallback_prefix=None)
                if ab_norm.has_frames or ab_evol.has_frames:
                    bosses[lv] = {
                        "normal": ab_norm if ab_norm.has_frames else ab_evol,
                        "evolved": ab_evol if ab_evol.has_frames else ab_norm,
                    }
            else:
                ab = AnimatedBoss(spec, fallback_prefix=None)
                if ab.has_frames:
                    bosses[lv] = {"normal": ab, "evolved": ab}
        for lv in range(1, len(THEMES) + 1):
            if lv not in bosses:
                ab_a = AnimatedBoss(f"Image/LV{lv}/bossA/bossA", fallback_prefix=None)
                ab_b = AnimatedBoss(f"Image/LV{lv}/bossB/bossB", fallback_prefix=None)
                ab_single = AnimatedBoss(f"Image/LV{lv}/boss/boss", fallback_prefix=None)
                if ab_a.has_frames or ab_b.has_frames:
                    bosses[lv] = {
                        "normal": ab_a if ab_a.has_frames else ab_b,
                        "evolved": ab_b if ab_b.has_frames else ab_a,
                    }
                elif ab_single.has_frames:
                    bosses[lv] = {"normal": ab_single, "evolved": ab_single}
        return bosses

    def get_active_boss_anim(self, lv=None):
        """依是否已進入第 6 擊發狂形態回傳 bossA (1~5命) 或 bossB (6~10命)。"""
        lv_num = lv if lv is not None else (self.theme_idx + 1)
        entry = self.boss_sprites.get(lv_num)
        if entry is None:
            return None
        if isinstance(entry, dict):
            return entry["evolved"] if self.boss_evolved else entry["normal"]
        return entry

    def load_creature_sprites(self):
        """Auto-discover 4-frame creature animations (Image/LV{N}/creature{A..C}/creature{A..C}_1..4.png)."""
        creatures = {}
        for lv in range(1, len(THEMES) + 1):
            lv_map = {}
            for letter in ("A", "B", "C"):
                ab = AnimatedBoss(
                    f"Image/LV{lv}/creature{letter}/creature{letter}",
                    fallback_prefix=None,
                )
                if ab.has_frames:
                    lv_map[letter] = ab
            if lv_map:
                creatures[lv] = lv_map
        return creatures

    def get_active_boss_sprite_data(self, size_cells=None):
        """Return (photo_tk, flash_tk, solid_pixels, solid_cell_offsets) for the active Boss frame."""
        ab = self.get_active_boss_anim()
        if ab is None:
            return None
        sc = size_cells if size_cells is not None else self.boss_size_cells
        return ab.get_render_data(sc, self.ui_scale, self._scale_tk_photo)

    # ==========================================
    # Screens: HOME, SHOP, HISTORY
    # ==========================================
    def update_menu_hud(self):
        self.boss_hearts_canvas.place_forget()
        self.left_hud.config(text=f"MONEY: ${self.save_data['money']}", fg="#FFD700")
        self.center_hud.config(text="SNAKE ODYSSEY", fg="#00FF66")
        self.right_hud.config(text=f"BEST: {self.save_data['best_score']}", fg="#FF6666")

    def show_home_screen(self):
        self.clear_stage()
        self.screen = "HOME"
        self.update_menu_hud()

        frame = tk.Frame(self.stage_frame, bg="#0D0F14")
        frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            frame, text="SNAKE ODYSSEY", font=(FONT_FAMILY, self.fs(30), "bold"),
            fg="#00FF66", bg="#0D0F14"
        ).pack(pady=(0, self.fs(6)))

        tk.Label(
            frame, text="10 REALMS  |  BOSS BATTLE", font=(FONT_FAMILY, self.fs(11), "bold"),
            fg="#94A3B8", bg="#0D0F14"
        ).pack(pady=(0, self.fs(18)))

        # Equipped items summary
        equipped = []
        if self.save_data["items"]["shield"]:
            equipped.append("SHIELD")
        if self.save_data["items"]["half_growth"]:
            equipped.append("HALF GROWTH")
        if self.save_data["items"]["big_food"]:
            equipped.append("BIG COIN 2X")
        eq_text = "EQUIPPED: " + (", ".join(equipped) if equipped else "NONE")
        tk.Label(
            frame, text=eq_text, font=(FONT_FAMILY, self.fs(11), "bold"),
            fg="#38BDF8" if equipped else "#64748B", bg="#0D0F14"
        ).pack(pady=(0, self.fs(16)))

        # Start button
        self.selected_mode = "NORMAL"
        self.make_button(
            frame, "START", self.start_game, bg="#16A34A", width=18
        ).pack(pady=self.fs(5))

        self.make_button(
            frame, "SHOP", self.show_shop_screen, bg="#2563EB", width=18
        ).pack(pady=self.fs(5))

        self.make_button(
            frame, "HISTORY", self.show_history_screen, bg="#475569", width=18
        ).pack(pady=self.fs(5))

        test_bg = "#0891B2" if self.test_mode else "#334155"
        test_label = "TEST MODE: ON" if self.test_mode else "TEST MODE: OFF"
        self.make_button(
            frame, test_label, self.toggle_test_mode, bg=test_bg, width=18
        ).pack(pady=self.fs(5))

    def toggle_test_mode(self):
        self.test_mode = not self.test_mode
        self.show_home_screen()

    def show_shop_screen(self):
        self.clear_stage()
        self.screen = "SHOP"
        self.update_menu_hud()
        self.center_hud.config(text="ITEM SHOP", fg="#38BDF8")

        wrapper = tk.Frame(self.stage_frame, bg="#0D0F14")
        wrapper.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            wrapper, text="ITEM SHOP", font=(FONT_FAMILY, 24, "bold"),
            fg="#38BDF8", bg="#0D0F14"
        ).pack(pady=(0, 4))

        tk.Label(
            wrapper, text="SINGLE-RUN ITEMS (AUTO-USED ON START)",
            font=(FONT_FAMILY, 10), fg="#94A3B8", bg="#0D0F14"
        ).pack(pady=(0, 14))

        for item in SHOP_ITEMS:
            self._render_shop_card(
                wrapper,
                title=item["title"],
                price=int(item["cost"]),
                desc=item["desc"],
                item_key=item["key"],
                accent=item.get("accent", "#38BDF8"),
            )

        self.make_button(
            wrapper, "BACK", self.show_home_screen, bg="#475569", width=16
        ).pack(pady=(16, 0))

    def _render_shop_card(self, parent, title, price, desc, item_key, accent):
        card = tk.Frame(parent, bg="#161B26", padx=18, pady=14, width=460)
        card.pack(pady=10, fill="x")

        info = tk.Frame(card, bg="#161B26")
        info.pack(side="left", fill="both", expand=True)

        tk.Label(
            info, text=f"{title}  (${price})", font=(FONT_FAMILY, 13, "bold"),
            fg=accent, bg="#161B26", anchor="w"
        ).pack(anchor="w")

        tk.Label(
            info, text=desc, font=(FONT_FAMILY, 10),
            fg="#CBD5E1", bg="#161B26", anchor="w"
        ).pack(anchor="w", pady=(4, 0))

        equipped = self.save_data["items"][item_key]
        can_buy = self.save_data["money"] >= price

        if equipped:
            btn_text = "EQUIPPED"
            btn_bg = "#15803D"
            btn_state = "disabled"
        elif can_buy:
            btn_text = f"BUY ${price}"
            btn_bg = "#2563EB"
            btn_state = "normal"
        else:
            btn_text = f"NEED ${price}"
            btn_bg = "#334155"
            btn_state = "disabled"

        self.make_button(
            card, btn_text, lambda k=item_key, p=price: self.buy_item(k, p),
            bg=btn_bg, width=11, state=btn_state
        ).pack(side="right", padx=(12, 0))

    def buy_item(self, item_key, price):
        if self.save_data["items"][item_key]:
            return
        if self.save_data["money"] < price:
            return
        self.save_data["money"] -= price
        self.save_data["items"][item_key] = True
        write_save_data(self.save_data)
        self.show_shop_screen()

    def show_history_screen(self):
        self.clear_stage()
        self.screen = "HISTORY"
        self.update_menu_hud()
        self.center_hud.config(text="RUN HISTORY", fg="#FACC15")

        wrapper = tk.Frame(self.stage_frame, bg="#0D0F14", padx=20, pady=20)
        wrapper.pack(fill="both", expand=True)

        tk.Label(
            wrapper, text="RECENT 10 RUNS", font=(FONT_FAMILY, 20, "bold"),
            fg="#FACC15", bg="#0D0F14"
        ).pack(pady=(0, 12))

        table = tk.Frame(wrapper, bg="#161B26", padx=12, pady=10)
        table.pack(fill="both", expand=True)

        header = f"{'#':<3} {'SCORE':<7} {'MONEY':<8} {'LEVEL':<17} {'TIME':<16}"
        tk.Label(
            table, text=header, font=("Consolas", 10, "bold"),
            fg="#94A3B8", bg="#161B26", anchor="w"
        ).pack(fill="x", pady=(0, 6))

        history = self.save_data["history"]
        if not history:
            tk.Label(
                table, text="NO RUNS RECORDED YET", font=(FONT_FAMILY, 12),
                fg="#64748B", bg="#161B26"
            ).pack(expand=True)
        else:
            for idx, entry in enumerate(history[:10], start=1):
                sc = entry.get("score", 0)
                mn = entry.get("money", 0)
                lv = entry.get("level", "LV.1")[:16]
                tm = entry.get("time", "")[:16]
                res = entry.get("result", "")
                color = "#FACC15" if res == "VICTORY" else "#E2E8F0"
                row_text = f"{idx:<3} {sc:<7} ${mn:<7} {lv:<17} {tm:<16}"
                tk.Label(
                    table, text=row_text, font=("Consolas", 10),
                    fg=color, bg="#161B26", anchor="w"
                ).pack(fill="x", pady=2)

        self.make_button(
            wrapper, "BACK", self.show_home_screen, bg="#475569", width=16
        ).pack(pady=(14, 0))

    # ==========================================
    # Game Lifecycle
    # ==========================================
    def start_game(self):
        self.clear_stage()
        self.screen = "GAME"
        self.is_running = True

        # Consume equipped items for this run (or grant infinite shield in Test Mode)
        self.active_shield = self.save_data["items"]["shield"] or self.test_mode
        self.active_half_growth = self.save_data["items"]["half_growth"]
        self.active_big_food = self.save_data["items"]["big_food"]
        if (
            self.save_data["items"]["shield"]
            or self.save_data["items"]["half_growth"]
            or self.save_data["items"]["big_food"]
        ):
            self.save_data["items"]["shield"] = False
            self.save_data["items"]["half_growth"] = False
            self.save_data["items"]["big_food"] = False
            write_save_data(self.save_data)

        # Reset run variables
        self.score = 0
        self.level_foods_eaten = 0
        self.growth_counter = 0
        self.invuln_ticks = 0
        self.invuln_until = 0.0
        self.game_tick = 0
        self.bg_flash_state = False
        self.obstacles.clear()
        self.direction = "right"
        self.direction_queue.clear()

        # Starting theme (Lv.1)
        self.theme_idx = 0
        self.base_level_speed = max(MIN_SPEED, int(BASE_SPEED * (0.9 ** self.theme_idx)))

        # Reset mechanics
        self.reset_level_mechanics()

        # Create game canvas
        dw, dh = self.disp_size()
        self.canvas = tk.Canvas(
            self.stage_frame, width=dw, height=dh,
            bg=THEMES[self.theme_idx]["bg"], highlightthickness=0
        )
        self.canvas.pack()

        # Initialize snake at bottom-left with 1-cell margin from left & bottom edges
        start_x = 3 * SPACE_SIZE
        start_y = (GRID_ROWS - 2) * SPACE_SIZE
        self.snake_coords = [
            (start_x - i * SPACE_SIZE, start_y) for i in range(BODY_PARTS)
        ]

        self.food_coord = self.find_safe_food_cell(min_head_dist=2)
        self.food_spawn_tick = 0

        self.apply_theme(self.theme_idx)
        self.update_game_hud()
        self.next_turn()

    def reset_level_mechanics(self):
        self.cancel_job("grass")
        self.cancel_job("grass_sway")
        self.cancel_job("currents")
        self.cancel_job("current_move")
        self.cancel_job("current_anim")
        self.cancel_job("lava")
        self.cancel_job("clouds")
        for i in range(4):
            self.cancel_job(f"cloud_{i}")
            self.cancel_job(f"meteor_{i}")
        self.cancel_job("meteors")
        self.cancel_job("meteor_anim")
        self.cancel_job("flame_anim")
        self.cancel_job("laser_spawn")
        self.cancel_job("fireballs")
        self.cancel_job("boss_anim")
        self.cancel_job("boss_hurt_clear")
        self.cancel_job("bw_flash")
        self.cancel_job("transition")
        self.cancel_job("beam")
        self.grass_cells.clear()
        self.grass_sway_phase = 0
        self.current_cells.clear()
        self.current_streams = []
        self.current_move_accum = 0.0
        self.speed_boost_until = 0.0
        self.clouds = []
        self.lava_cells.clear()
        self.lava_pixel_patterns.clear()
        self.lava_phase = "IDLE"
        self.lava_warn_visible = False
        self.lava_warn_step = 0
        self.flame_creatures = []
        self.flame_move_accum = 0.0
        self.wild_snakes = []
        self.wild_snake_move_accum = 0.0
        self.wild_snake = []
        self.wild_snake_dir = "left"
        self.portals = []
        self.cyber_lasers = []
        self.laser_move_accum = 0.0
        self.meteors = []
        self.food_trail.clear()
        self.trail_touched.clear()
        self.gate_open = False
        self.gate_cell = None
        self.boss_active = False
        self.boss_pos = None
        self.boss_hp = BOSS_MAX_HP
        self.boss_hits = 0
        self.boss_size_cells = BOSS_INITIAL_SIZE_CELLS
        self.boss_evolved = False
        self.boss_move_accum = 0.0
        self.boss_move_every = 6
        self.meteor_move_every = 5
        self.boss_hit_flash = 0
        self.boss_bob_offset = 0
        self.boss_speed_mult = 1.0
        self.flame_speed_mult = FLAME_SPEED_RATIO
        self.transition_step = 0
        self.boss_anim_frame = 0
        self.boss_fireballs = []
        self.fireball_interval_ms = FIREBALL_MOVE_INTERVAL_MS
        if self.canvas is not None:
            self.canvas.delete("grass")
            self.canvas.delete("cloud")
            self.canvas.delete("env")
            self.canvas.delete("wild_snake")
            self.canvas.delete("fireball")
            self.canvas.delete("bw_flash")
            self.canvas.delete("beam")
            self.canvas.delete("boss")
            self.canvas.delete("boss_hud")

    def _draw_pixel_boss_hearts(self, hearts_left, total_hearts=FINAL_BOSS_HEARTS):
        """在上方 HUD 畫布以 9x8 復古像素點陣繪製 10 顆魔王愛心，扣掉的心由最右邊變暗紅。"""
        c = self.boss_hearts_canvas
        px = max(2, int(round(3 * self.ui_scale)))
        heart_w = 9 * px
        heart_h = 8 * px
        gap = max(4, int(round(6 * self.ui_scale)))
        total_w = total_hearts * heart_w + (total_hearts - 1) * gap + 8
        total_h = heart_h + 6
        c.config(width=total_w, height=total_h)
        c.delete("all")

        bitmap = (
            ".OO...OO.",
            "O##O.O##O",
            "O#H#O###O",
            "O#######O",
            ".O#####O.",
            "..O###O..",
            "...O#O...",
            "....O....",
        )
        ox0 = 4
        oy0 = 3
        for idx in range(total_hearts):
            alive = idx < hearts_left
            c_out = "#3B0712" if alive else "#1C0408"
            c_fill = "#FF1E42" if alive else "#4A0D18"
            c_hi = "#FF99AC" if alive else "#641726"
            hx = ox0 + idx * (heart_w + gap)
            for ry, row in enumerate(bitmap):
                for rx, ch in enumerate(row):
                    if ch == ".":
                        continue
                    col = c_out if ch == "O" else (c_hi if ch == "H" else c_fill)
                    x0 = hx + rx * px
                    y0 = oy0 + ry * px
                    c.create_rectangle(x0, y0, x0 + px, y0 + px, fill=col, outline="")

    def update_game_hud(self):
        if self.boss_active:
            # 魔王戰時隱藏文字，整排置中顯示 10 顆像素愛心
            hearts = max(0, min(FINAL_BOSS_HEARTS, math.ceil(self.boss_hp / BOSS_DAMAGE)))
            self.left_hud.config(text="")
            self.center_hud.config(text="")
            self.right_hud.config(text="")
            self._draw_pixel_boss_hearts(hearts, FINAL_BOSS_HEARTS)
            self.boss_hearts_canvas.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.boss_hearts_canvas.place_forget()
            theme = THEMES[self.theme_idx]
            self.left_hud.config(text=f"SCORE: {self.score}", fg="#FFD700")
            self.center_hud.config(text=f"LV.{self.theme_idx + 1}", fg=theme["head"])
            best = max(self.save_data["best_score"], self.score)
            self.right_hud.config(text=f"BEST: {best}", fg="#FF6666")

    def queue_direction(self, new_dir):
        if not self.is_running or self.screen != "GAME":
            return
        last_dir = self.direction_queue[-1] if self.direction_queue else self.direction
        opposites = {"left": "right", "right": "left", "up": "down", "down": "up"}
        if new_dir != last_dir and new_dir != opposites[last_dir]:
            if len(self.direction_queue) < 2:
                self.direction_queue.append(new_dir)

    def handle_space_key(self, event=None):
        if self.screen in ("GAME_OVER", "VICTORY"):
            self.start_game()

    def handle_escape_key(self, event=None):
        if self.screen == "GAME":
            self.pause_game()
        elif self.screen == "PAUSED":
            self.resume_game()
        elif self.screen in ("SHOP", "HISTORY", "GAME_OVER", "VICTORY"):
            self.show_home_screen()

    def pause_game(self):
        if not self.is_running or self.screen != "GAME" or self.canvas is None:
            return
        self.is_running = False
        self.screen = "PAUSED"
        self.cancel_all_jobs()
        self.draw_pause_overlay()

    def draw_pause_overlay(self):
        if self.canvas is None:
            return
        self.canvas.delete("pause_ui")
        self.canvas.create_rectangle(
            130, 140, GAME_WIDTH - 130, GAME_HEIGHT - 140,
            fill="#0D1117", outline="#38BDF8", width=3, tag="pause_ui"
        )
        self.canvas.create_text(
            GAME_WIDTH / 2, 185, text="PAUSED",
            font=(FONT_FAMILY, self.fs(26), "bold"), fill="#FFFFFF", tag="pause_ui"
        )
        self.canvas.create_text(
            GAME_WIDTH / 2, 222, text=f"SCORE: {self.score}",
            font=(FONT_FAMILY, self.fs(12), "bold"), fill="#FFD700", tag="pause_ui"
        )

        btn_box = tk.Frame(self.canvas, bg="#0D1117")
        self.make_button(btn_box, "RESUME", self.resume_game, bg="#16A34A", width=16).pack(pady=self.fs(6))
        self.make_button(btn_box, "RESTART", self.start_game, bg="#2563EB", width=16).pack(pady=self.fs(6))
        self.make_button(btn_box, "HOME", self.show_home_screen, bg="#475569", width=16).pack(pady=self.fs(6))
        self.canvas.create_window(GAME_WIDTH / 2, 335, window=btn_box, tag="pause_ui")
        self.scale_tag("pause_ui")
        self.canvas.tag_raise("pause_ui")

    def resume_game(self):
        if self.screen != "PAUSED" or self.canvas is None:
            return
        self.canvas.delete("pause_ui")
        self.screen = "GAME"
        self.is_running = True

        # Resume active background/level timers
        self.update_bg_flicker()
        if self.theme_idx == 1:
            self.schedule_job("grass", 3000, self.refresh_grass_blocks)
        elif self.theme_idx == 2:
            self.schedule_job("currents", 3000, self.refresh_current_blocks)
        elif self.theme_idx == 3:
            if len(self.clouds) < 4:
                for i in range(len(self.clouds), 4):
                    self.schedule_job(f"cloud_{i}", random.randint(250, 2000), self.spawn_single_cloud)
            self.animate_clouds()
        elif self.theme_idx in (4, 9) and not self.boss_active:
            if self.lava_phase == "WARN":
                self.blink_lava_warning()
            elif self.lava_phase == "ACTIVE":
                self.schedule_job("lava", 1500, self.cooldown_lava)
            else:
                self.schedule_job("lava", 1000, self.start_lava_cycle)
        elif self.theme_idx == 7 and len(self.meteors) < 4:
            for idx in range(len(self.meteors), 4):
                self.schedule_job(f"meteor_{idx}", 500 + idx * 400, self.spawn_single_meteor)
        elif self.boss_active:
            if self.boss_fireballs:
                self.schedule_job("fireballs", self.fireball_interval_ms, self.move_fireballs)
            self.schedule_job("boss_anim", 500, self.animate_boss)

        self.next_turn()

    # ==========================================
    # Safe Cell & Boss Helpers
    # ==========================================


    def get_food_cells(self, coord=None):
        pos = coord if coord is not None else self.food_coord
        if pos is None:
            return set()
        fx, fy = pos
        if self.active_big_food:
            return {
                (fx + dx * SPACE_SIZE, fy + dy * SPACE_SIZE)
                for dx in range(2) for dy in range(2)
            }
        return {(fx, fy)}

    def find_safe_food_cell(self, min_head_dist=2):
        if not self.active_big_food:
            return self.find_safe_cell(avoid_edges=False, min_head_dist=min_head_dist)
        occupied = self.get_occupied_cells()
        head_x, head_y = self.snake_coords[0] if self.snake_coords else (0, 0)
        for _ in range(300):
            gx = random.randint(0, GRID_COLS - 2) * SPACE_SIZE
            gy = random.randint(0, GRID_ROWS - 2) * SPACE_SIZE
            cells = self.get_food_cells((gx, gy))
            if cells & occupied:
                continue
            min_d = min(
                (abs(cx - head_x) + abs(cy - head_y)) // SPACE_SIZE
                for cx, cy in cells
            )
            if min_d >= min_head_dist:
                return (gx, gy)
        return (SPACE_SIZE * 2, SPACE_SIZE * 2)


    def get_occupied_cells(self):
        occ = set(self.snake_coords) | self.obstacles | self.lava_cells | set(self.wild_snake)
        for p1, p2 in self.portals:
            occ.add(p1)
            occ.add(p2)
        occ |= self.get_meteor_cells()
        occ |= self.get_boss_cells()
        occ |= self.get_fireball_cells()
        if self.food_coord:
            occ |= self.get_food_cells()
        return occ

    def find_safe_cell(self, avoid_edges=False, min_head_dist=0, extra_forbidden=None):
        occupied = self.get_occupied_cells()
        if extra_forbidden:
            occupied |= extra_forbidden
        head_x, head_y = self.snake_coords[0] if self.snake_coords else (0, 0)
        margin = 2 if avoid_edges else 0

        for _ in range(300):
            gx = random.randint(margin, GRID_COLS - 1 - margin) * SPACE_SIZE
            gy = random.randint(margin, GRID_ROWS - 1 - margin) * SPACE_SIZE
            if (gx, gy) in occupied:
                continue
            if min_head_dist > 0:
                dist = (abs(gx - head_x) + abs(gy - head_y)) // SPACE_SIZE
                if dist < min_head_dist:
                    continue
            return (gx, gy)
        return (SPACE_SIZE * 2, SPACE_SIZE * 2)

    # ==========================================
    # Theme, Background & Level Mechanics Setup
    # ==========================================
    def apply_theme(self, theme_idx):
        theme = THEMES[theme_idx]
        self.base_level_speed = max(MIN_SPEED, int(BASE_SPEED * (0.9 ** theme_idx)))
        self.bg_flash_state = False
        self.level_foods_eaten = 0

        self.reset_level_mechanics()
        self.obstacles.clear()

        # Draw background & grid
        self.draw_background(theme_idx)
        self.draw_grid(theme)

        # Static obstacles for Lv.6 ~ Lv.9 (Lv.5 uses lava fissures only; Lv.10 is Boss Fight)
        if 5 <= theme_idx <= 8:
            self.generate_static_obstacles(theme_idx)

        # Activate level-specific mechanic
        self.setup_level_mechanic(theme_idx)

        # Ensure food is valid on new layout
        portal_cells = {p for pair in self.portals for p in pair}
        food_cells = self.get_food_cells()
        if self.food_coord is None or (
            food_cells & (self.obstacles | self.get_boss_cells() | portal_cells | set(self.wild_snake))
        ):
            self.food_coord = self.find_safe_food_cell(min_head_dist=2)
            self.food_spawn_tick = self.game_tick

        self.redraw_all()
        self.update_game_hud()
        self.update_bg_flicker()

    def draw_background(self, theme_idx):
        self.canvas.delete("bg_image")
        theme = THEMES[theme_idx]
        if theme_idx == 9 and self.boss_evolved:
            normal_tk, _ = self.load_boss_final_bg()
        else:
            normal_tk, _ = self.load_bg_variants(theme_idx)
        if normal_tk is not None:
            dw, dh = self.disp_size()
            self.bg_canvas_item = self.canvas.create_image(
                dw // 2, dh // 2, anchor="center", image=normal_tk, tag="bg_image"
            )
            self.canvas.tag_lower("bg_image")
        else:
            self.bg_canvas_item = None
            self.canvas.config(bg=theme["bg"])

    def draw_grid(self, theme):
        self.canvas.delete("grid")
        for x in range(0, GAME_WIDTH, SPACE_SIZE):
            self.canvas.create_line(x, 0, x, GAME_HEIGHT, fill=theme["grid"], tag="grid")
        for y in range(0, GAME_HEIGHT, SPACE_SIZE):
            self.canvas.create_line(0, y, GAME_WIDTH, y, fill=theme["grid"], tag="grid")
        # 外框保留 1px 內縮邊線，避免最外排格線或蛇身在邊界被裁切
        self.canvas.create_rectangle(
            1, 1, GAME_WIDTH - 1, GAME_HEIGHT - 1,
            outline=theme["grid"], width=1, tag="grid"
        )
        if self.bg_canvas_item is not None:
            self.canvas.tag_raise("grid", "bg_image")
        else:
            self.canvas.tag_lower("grid")
        self.scale_tag("grid")

    def update_bg_flicker(self):
        self.cancel_job("flicker")
        if not self.is_running or self.canvas is None:
            return

        theme = THEMES[self.theme_idx]
        interval = theme["flicker_ms"]

        if interval > 0:
            self.bg_flash_state = not self.bg_flash_state
            if self.theme_idx == 9 and self.boss_evolved:
                normal_tk, flash_tk = self.load_boss_final_bg()
            else:
                normal_tk, flash_tk = self.load_bg_variants(self.theme_idx)
            if self.bg_canvas_item is not None and normal_tk is not None:
                target = flash_tk if (self.bg_flash_state and flash_tk is not None) else normal_tk
                self.canvas.itemconfig(self.bg_canvas_item, image=target)
            else:
                self.canvas.config(bg=theme["flash"] if self.bg_flash_state else theme["bg"])

            if theme["hide_grid_on_flash"]:
                self.canvas.itemconfig("grid", state="hidden" if self.bg_flash_state else "normal")
            else:
                self.canvas.itemconfig("grid", state="normal")

            self.schedule_job("flicker", interval, self.update_bg_flicker)
        else:
            self.bg_flash_state = False
            self.canvas.itemconfig("grid", state="normal")

    def generate_static_obstacles(self, theme_idx):
        self.obstacles.clear()
        head_x, head_y = self.snake_coords[0]
        safe_zone = set(self.snake_coords)

        # 5x5 around head
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                safe_zone.add((head_x + dx * SPACE_SIZE, head_y + dy * SPACE_SIZE))

        # 6 cells straight ahead of head
        for step in range(1, 7):
            if self.direction == "up":
                safe_zone.add((head_x, head_y - step * SPACE_SIZE))
            elif self.direction == "down":
                safe_zone.add((head_x, head_y + step * SPACE_SIZE))
            elif self.direction == "left":
                safe_zone.add((head_x - step * SPACE_SIZE, head_y))
            elif self.direction == "right":
                safe_zone.add((head_x + step * SPACE_SIZE, head_y))

        # 3x3 around food
        if self.food_coord:
            fx, fy = self.food_coord
            for dx in range(-1, 2):
                for dy in range(-1, 2):
                    safe_zone.add((fx + dx * SPACE_SIZE, fy + dy * SPACE_SIZE))

        # Lv.7 CYBERPUNK spawns extra obstacles; other levels scale normally
        num_groups = 10 if theme_idx == 6 else min(6, 2 + (theme_idx - 4))
        attempts = 0
        created = 0
        while created < num_groups and attempts < 180:
            attempts += 1
            gx = random.randint(3, GRID_COLS - 4) * SPACE_SIZE
            gy = random.randint(3, GRID_ROWS - 4) * SPACE_SIZE
            pattern = random.choice(["single", "h_line", "v_line"])
            if pattern == "single":
                cells = [(gx, gy)]
            elif pattern == "h_line":
                cells = [(gx + i * SPACE_SIZE, gy) for i in range(2)]
            else:
                cells = [(gx, gy + i * SPACE_SIZE) for i in range(2)]

            valid = all(
                SPACE_SIZE * 2 <= cx < GAME_WIDTH - SPACE_SIZE * 2
                and SPACE_SIZE * 2 <= cy < GAME_HEIGHT - SPACE_SIZE * 2
                and (cx, cy) not in safe_zone
                and (cx, cy) not in self.obstacles
                for cx, cy in cells
            )
            if valid:
                for c in cells:
                    self.obstacles.add(c)
                    safe_zone.add(c)
                created += 1


    def setup_level_mechanic(self, theme_idx):
        """委派給 code/LV{N}/logic.py 執行該關卡的專屬初始化邏輯。"""
        logic = self.level_logics.get(theme_idx + 1)
        if logic is not None:
            logic.setup(self)





    # --- Lv.2 Visual Grass Turf Blocks (Background Layer, swaying \, |, / animation) ---


    # --- Lv.3 Moving Ocean Current Streams (4x2 half size, independent steady 0.8x speed) ---






    # --- Lv.4 Clouds (initial clouds spawn directly inside canvas; later clouds enter from left/right) ---



    # --- Lv.5 Minecraft-style Random Pixel Lava Fissures (unique layout & red/yellow mosaic each cycle) ---



    # --- Lv.5 Flame Creatures (2x2 wandering, 3-frame 1.5s ping-pong, 6-cell safe zone) ---





    # ==========================================
    # Main Game Loop
    # ==========================================
    def get_effective_speed(self):
        speed = self.base_level_speed
        # Lv.3 Ocean Currents (2x player speed for 1s when head or body touches current)
        if time.monotonic() < self.speed_boost_until:
            speed = int(speed / 2.0)
        return max(20, speed)

    def next_turn(self):
        if not self.is_running or self.canvas is None:
            return

        self.game_tick += 1
        if self.invuln_ticks > 0:
            self.invuln_ticks -= 1
        if self.boss_hit_flash > 0:
            self.boss_hit_flash -= 1

        # 委派給 code/LV{N}/logic.py 執行各關卡每 tick 的專屬動態邏輯
        lv_logic = self.level_logics.get(self.theme_idx + 1)
        if lv_logic is not None:
            lv_logic.on_tick(self)

        # Move Meteors independently (shared across Lv.8 & Lv.10)
        if self.meteors:
            now = time.monotonic()
            for m in self.meteors:
                if now < m.get("respawn_at", 0.0):
                    continue
                if (self.game_tick + m.get("offset", 0)) % m.get("move_every", 3) == 0:
                    m["x"] += SPACE_SIZE
                    if m["x"] >= GAME_WIDTH:
                        m["x"] = -SPACE_SIZE * 2
                        m["y"] = random.randint(1, GRID_ROWS - 3) * SPACE_SIZE
                        spd = 3
                        if self.boss_active and self.boss_hits >= 6:
                            spd = 2
                        if self.boss_active and self.boss_hits >= 10:
                            spd = 1
                        m["move_every"] = spd
                        m["respawn_at"] = now + random.uniform(0.8, 3.0)

        # Process queued direction
        if self.direction_queue:
            self.direction = self.direction_queue.popleft()

        hx, hy = self.snake_coords[0]
        if self.direction == "up":
            hy -= SPACE_SIZE
        elif self.direction == "down":
            hy += SPACE_SIZE
        elif self.direction == "left":
            hx -= SPACE_SIZE
        elif self.direction == "right":
            hx += SPACE_SIZE

        new_head = (hx, hy)

        # Lv.7 Quantum Portal warp (3 fixed pairs: A, B, C)
        if self.theme_idx == 6 and self.portals:
            for p1, p2 in self.portals:
                if new_head == p1:
                    new_head = self.step_in_dir(p2[0], p2[1], self.direction)
                    break
                elif new_head == p2:
                    new_head = self.step_in_dir(p1[0], p1[1], self.direction)
                    break

        # 1 秒穿牆無敵期間：可穿越所有障礙/生物/魔王/自身，僅撞到畫布邊界時自動導正
        if self.is_invuln():
            if (
                new_head[0] < 0 or new_head[0] >= GAME_WIDTH
                or new_head[1] < 0 or new_head[1] >= GAME_HEIGHT
            ):
                new_head = self._steer_inside_bounds(self.snake_coords[0])
        elif self.is_fatal_collision(new_head):
            if self.active_shield:
                new_head = self.trigger_shield(new_head)
            else:
                self.end_game(victory=False)
                return

        self.snake_coords.insert(0, new_head)

        # Lv.9 Gate entry check -> enters Lv.10 Boss Fight
        if self.gate_open and self.gate_cell is not None and new_head == self.gate_cell:
            self.theme_idx = 9
            self.start_boss_transition()
            return

        # Lv.3 Ocean Currents check (head OR body triggers +50% speed for 1s)
        if self.theme_idx == 2 and self.current_cells:
            if any(seg in self.current_cells for seg in self.snake_coords):
                self.speed_boost_until = time.monotonic() + 1.0

        # Lv.9 Afterimage trail tracking (supports 2x2 trail when BIG COIN 2X is active)
        if self.theme_idx == 8 and self.food_trail:
            for t_cell in self.food_trail:
                if new_head in self.get_food_cells(t_cell):
                    self.trail_touched.add(t_cell)

        # Check food consumption
        ate_food = False
        gained_points = 0

        if self.food_coord is not None and new_head in self.get_food_cells():
            can_eat = True
            if self.theme_idx == 8 and self.food_trail:
                can_eat = all(cell in self.trail_touched for cell in self.food_trail)

            if can_eat:
                ate_food = True
                gained_points += 1

                if self.boss_active:
                    self.fire_holy_beam(new_head)
                    self.boss_hp = max(0, self.boss_hp - BOSS_DAMAGE)
                    if self.boss_hp <= 0:
                        self.score += gained_points
                        self.update_game_hud()
                        self.redraw_all()
                        self.end_game(victory=True)
                        return
                    self.on_boss_damaged()

                self.food_trail.clear()
                self.trail_touched.clear()
                self.food_dir_steps = 0
                self.food_coord = self.find_safe_food_cell(min_head_dist=2)
                self.food_spawn_tick = self.game_tick
            else:
                self.show_floating_banner("FOLLOW TRAIL!", "#E879F9")
                self.move_dream_food()

        if ate_food:
            self.score += gained_points
            self.level_foods_eaten += 1
            self.growth_counter += 1
            if self.boss_active:
                should_grow = False
            else:
                should_grow = (not self.active_half_growth) or (self.growth_counter % 2 == 0)
            if not should_grow:
                self.snake_coords.pop()

            # Level progression: LV1~LV8 require POINTS_PER_LEVEL; LV9 requires LV9_POINTS_REQUIRED (2) to open gate
            if self.theme_idx == 8 and not self.gate_open:
                if self.level_foods_eaten >= LV9_POINTS_REQUIRED:
                    self.open_stage_gate()
                else:
                    self.show_floating_banner(
                        f"STARLIGHT {self.level_foods_eaten}/{LV9_POINTS_REQUIRED}!", "#E879F9"
                    )
            elif self.theme_idx < 8 and not self.gate_open and self.level_foods_eaten >= POINTS_PER_LEVEL:
                self.theme_idx += 1
                self.apply_theme(self.theme_idx)
        else:
            self.snake_coords.pop()

        self.redraw_all()
        self.update_game_hud()
        self.schedule_job("turn", self.get_effective_speed(), self.next_turn)





    def step_in_dir(self, x, y, d):
        if d == "up":
            return (x, y - SPACE_SIZE)
        if d == "down":
            return (x, y + SPACE_SIZE)
        if d == "left":
            return (x - SPACE_SIZE, y)
        return (x + SPACE_SIZE, y)

    def is_fatal_collision(self, head):
        hx, hy = head
        if hx < 0 or hx >= GAME_WIDTH or hy < 0 or hy >= GAME_HEIGHT:
            return True
        all_snake = [head] + list(self.snake_coords)
        if self.obstacles and any(seg in self.obstacles for seg in all_snake):
            return True
        if self.theme_idx in (4, 9) and self.flame_creatures:
            if self.flame_sprite.has_frames:
                for fc in self.flame_creatures:
                    for seg_x, seg_y in all_snake:
                        if self.flame_sprite.check_collisions(
                            seg_x, seg_y, fc["x"], fc["y"],
                            fc.get("size", 2), self.ui_scale, self._scale_tk_photo
                        ):
                            return True
            else:
                for fc in self.flame_creatures:
                    fc_cells = {
                        (fc["x"] + dx * SPACE_SIZE, fc["y"] + dy * SPACE_SIZE)
                        for dx in range(fc.get("size", 2)) for dy in range(fc.get("size", 2))
                    }
                    if any(seg in fc_cells for seg in all_snake):
                        return True
        if self.lava_phase == "ACTIVE" and self.lava_cells:
            if any(seg in self.lava_cells for seg in all_snake):
                return True
        if self.meteors:
            meteor_cells = self.get_meteor_cells()
            if any(seg in meteor_cells for seg in all_snake):
                return True
        if self.theme_idx == 6 and self.cyber_lasers:
            laser_cells = self.get_laser_cells()
            if any(seg in laser_cells for seg in all_snake):
                return True
        if self.boss_active:
            ab = self.get_active_boss_anim()
            if ab is not None and ab.has_frames and self.boss_pos is not None:
                # 細緻輪廓像素碰撞判定（蛇頭與蛇身皆對齊當前幀的 Alpha 實體邊緣）
                for seg_x, seg_y in all_snake:
                    if ab.check_collisions(
                        seg_x, seg_y, self.boss_pos[0], self.boss_pos[1],
                        self.boss_size_cells, self.ui_scale, self._scale_tk_photo
                    ):
                        return True
            else:
                boss_cells = self.get_boss_cells()
                if any(seg in boss_cells for seg in all_snake):
                    return True
            if self.boss_fireballs:
                fb_set = self.get_fireball_cells()
                if any(seg in fb_set for seg in all_snake):
                    return True
        if self.wild_snake:
            wild_set = set(self.wild_snake)
            if any(seg in wild_set for seg in all_snake):
                return True
        # Tail moves away unless eating, so check self-collision against body excluding very last segment
        if head in self.snake_coords[:-1]:
            return True
        return False

    def _is_inside_boss_bbox(self, x, y, pad_cells=0):
        if not self.boss_active or self.boss_pos is None:
            return False
        bx, by = self.boss_pos
        sz = self.boss_size_cells * SPACE_SIZE
        pad = pad_cells * SPACE_SIZE
        return (bx - pad <= x < bx + sz + pad) and (by - pad <= y < by + sz + pad)

    def is_invuln(self):
        return time.monotonic() < self.invuln_until

    def _steer_inside_bounds(self, cur_pos):
        """撞到畫布邊界時自動導正回畫布內（不會彈出畫布外）。"""
        cur_x, cur_y = cur_pos
        opposites = {"left": "right", "right": "left", "up": "down", "down": "up"}
        non_opp = [d for d in ("up", "down", "left", "right") if d != opposites.get(self.direction)]
        ordered = non_opp + [opposites.get(self.direction, "right")]
        best_dir = None
        best_nxt = None
        best_score = -10**9
        for cand in ordered:
            nxt = self.step_in_dir(cur_x, cur_y, cand)
            nx, ny = nxt
            if not (0 <= nx < GAME_WIDTH and 0 <= ny < GAME_HEIGHT):
                continue
            wall_m = min(nx, GAME_WIDTH - SPACE_SIZE - nx, ny, GAME_HEIGHT - SPACE_SIZE - ny)
            opp_pen = -50 if cand == opposites.get(self.direction) else 0
            sc = wall_m + opp_pen
            if sc > best_score:
                best_score = sc
                best_dir = cand
                best_nxt = nxt
        if best_dir is not None and best_nxt is not None:
            self.direction = best_dir
            return best_nxt
        return cur_pos

    def trigger_shield(self, attempted_head):
        """防護罩觸發：1 秒半透明閃爍穿牆模式，可穿越所有障礙/生物/魔王/自身，僅撞到邊界自動導正。"""
        if not self.test_mode:
            self.active_shield = False
        self.invuln_until = time.monotonic() + 1.0
        self.invuln_ticks = 0
        self.direction_queue.clear()
        self.show_floating_banner("SHIELD! 1s PHASE", "#00FFFF")

        nx, ny = attempted_head
        if nx < 0 or nx >= GAME_WIDTH or ny < 0 or ny >= GAME_HEIGHT:
            return self._steer_inside_bounds(self.snake_coords[0])
        return attempted_head

        self.show_floating_banner("SHIELD SAVED!", "#00FFFF")

    def show_floating_banner(self, text, color="#FFFFFF"):
        if self.canvas is None:
            return
        self.canvas.delete("banner")
        self.canvas.create_text(
            GAME_WIDTH / 2, 70, text=text, font=(FONT_FAMILY, self.fs(18), "bold"),
            fill=color, tag="banner"
        )
        self.scale_tag("banner")
        self.schedule_job("banner", 900, lambda: self.canvas and self.canvas.delete("banner"))

    # ==========================================
    # Rendering Methods
    # ==========================================
    def redraw_all(self):
        if self.canvas is None:
            return
        if self.theme_idx == 1:
            self.draw_grass_blocks()
        else:
            self.canvas.delete("grass")
        self.draw_environment_mechanics()
        self.draw_obstacles()
        self.draw_wild_snake()
        self.draw_fireballs()
        self.draw_boss()
        self.draw_food()
        self.draw_snake()
        if self.theme_idx == 3:
            self.draw_clouds()
        else:
            self.canvas.delete("cloud")


    def draw_environment_mechanics(self):
        self.canvas.delete("env")
        # Lv.3 Moving Ocean Current Streams (4x2 縮小一半 + 半透明藍底遮罩 + 邊緣框線 + 等比例加速帶圖)
        if self.theme_idx == 2 and self.current_streams:
            for st in self.current_streams:
                sx, sy = st["x"], st["y"]
                sw, sh = st["w"] * SPACE_SIZE, st["h"] * SPACE_SIZE
                # 半透明海流區塊遮罩 + 清晰邊緣框線
                self.canvas.create_rectangle(
                    sx + 1, sy + 1, sx + sw - 1, sy + sh - 1,
                    fill="#0284C7", stipple="gray25", outline="#38BDF8", width=2, tag="env"
                )
                cur_img = self._get_current_tk(st["w"], st["h"])
                if cur_img is not None:
                    self.canvas.create_image(
                        sx + sw / 2, sy + sh / 2, anchor="center", image=cur_img, tag="env"
                    )
                    continue
                # 外層海流光暈底
                self.canvas.create_rectangle(
                    sx + 1, sy + 1, sx + sw - 1, sy + sh - 1,
                    fill="#0369A1", stipple="gray25", outline="#38BDF8", width=2, tag="env"
                )
                # 內部波浪細線與閃電符號
                for iy in range(st["h"]):
                    wy = sy + iy * SPACE_SIZE
                    self.canvas.create_line(
                        sx + 4, wy + 5, sx + sw * 0.35, wy + 3,
                        sx + sw * 0.65, wy + 7, sx + sw - 4, wy + 5,
                        fill="#7DD3FC", width=1, smooth=True, tag="env"
                    )
                    for ix in range(st["w"]):
                        cx = sx + ix * SPACE_SIZE
                        self.canvas.create_text(
                            cx + SPACE_SIZE / 2, wy + SPACE_SIZE / 2,
                            text="\u26a1", fill="#FDE047", font=(FONT_FAMILY, 11, "bold"), tag="env"
                        )
                        self.canvas.create_oval(
                            cx + 3, wy + SPACE_SIZE - 5, cx + 5, wy + SPACE_SIZE - 3,
                            fill="#BAE6FD", outline="", tag="env"
                        )

        # Lv.5 / LV10 Minecraft-style Random Pixel Lava Fissures
        if self.lava_cells:
            sub = SPACE_SIZE // 4  # 4x4 sub-pixels per 20x20 cell (5x5 px each)
            for lx, ly in self.lava_cells:
                pattern = self.lava_pixel_patterns.get((lx, ly))
                if self.lava_phase == "WARN":
                    if self.lava_warn_visible:
                        self.canvas.create_rectangle(
                            lx, ly, lx + SPACE_SIZE, ly + SPACE_SIZE,
                            fill="#450A0A", outline="#FF3333", width=1, tag="env"
                        )
                        if pattern:
                            for idx, col in enumerate(pattern):
                                if idx % 3 == 0:
                                    px0 = lx + (idx % 4) * sub
                                    py0 = ly + (idx // 4) * sub
                                    w_col = "#DC2626" if col in ("#FACC15", "#FEF08A") else col
                                    self.canvas.create_rectangle(
                                        px0, py0, px0 + sub, py0 + sub,
                                        fill=w_col, outline="", tag="env"
                                    )
                    else:
                        self.canvas.create_rectangle(
                            lx + 1, ly + 1, lx + SPACE_SIZE - 1, ly + SPACE_SIZE - 1,
                            fill="", outline="#7F1D1D", width=1, tag="env"
                        )
                elif self.lava_phase == "ACTIVE":
                    if pattern:
                        for idx, col in enumerate(pattern):
                            px0 = lx + (idx % 4) * sub
                            py0 = ly + (idx // 4) * sub
                            self.canvas.create_rectangle(
                                px0, py0, px0 + sub, py0 + sub,
                                fill=col, outline="", tag="env"
                            )
                    else:
                        self.canvas.create_rectangle(
                            lx, ly, lx + SPACE_SIZE, ly + SPACE_SIZE,
                            fill="#DC2626", outline="#FACC15", width=1, tag="env"
                        )

        # Lv.5 / Lv.10 Flame Creatures (2x2 wandering, 3-frame 1.5s ping-pong)
        if self.theme_idx in (4, 9) and self.flame_creatures:
            f_data = (
                self.flame_sprite.get_render_data(2, self.ui_scale, self._scale_tk_photo)
                if self.flame_sprite.has_frames
                else None
            )
            f_img = f_data[0] if f_data is not None else None
            for fc in self.flame_creatures:
                fx, fy = fc["x"], fc["y"]
                if f_img is not None:
                    self.canvas.create_image(fx, fy, anchor="nw", image=f_img, tag="env")
                else:
                    sz_px = fc.get("size", 2) * SPACE_SIZE
                    self.canvas.create_oval(
                        fx + 2, fy + 2, fx + sz_px - 2, fy + sz_px - 2,
                        fill="#F97316", outline="#FACC15", width=2, tag="env"
                    )

        # Lv.7 Cyberpunk Straight-Line Laser Beams (length 4, neon cyan/magenta/purple)
        if self.theme_idx == 6 and self.cyber_lasers:
            for lz in self.cyber_lasers:
                lx, ly = lz["x"], lz["y"]
                dx, dy = lz["dx"], lz["dy"]
                outer_c, core_c = lz["colors"]
                if dx != 0:
                    x0 = lx if dx > 0 else lx - (LASER_LENGTH_CELLS - 1) * SPACE_SIZE
                    x1 = x0 + LASER_LENGTH_CELLS * SPACE_SIZE
                    self.canvas.create_rectangle(
                        x0 + 1, ly + 4, x1 - 1, ly + SPACE_SIZE - 4,
                        fill=outer_c, outline="#FFFFFF", width=1, tag="env"
                    )
                    self.canvas.create_line(
                        x0 + 3, ly + SPACE_SIZE / 2, x1 - 3, ly + SPACE_SIZE / 2,
                        fill=core_c, width=4, capstyle="round", tag="env"
                    )
                else:
                    y0 = ly if dy > 0 else ly - (LASER_LENGTH_CELLS - 1) * SPACE_SIZE
                    y1 = y0 + LASER_LENGTH_CELLS * SPACE_SIZE
                    self.canvas.create_rectangle(
                        lx + 4, y0 + 1, lx + SPACE_SIZE - 4, y1 - 1,
                        fill=outer_c, outline="#FFFFFF", width=1, tag="env"
                    )
                    self.canvas.create_line(
                        lx + SPACE_SIZE / 2, y0 + 3, lx + SPACE_SIZE / 2, y1 - 3,
                        fill=core_c, width=4, capstyle="round", tag="env"
                    )

        # Lv.7 Quantum Portals (3 fixed pairs: A, B, C)
        if self.theme_idx == 6 and self.portals:
            pair_styles = [
                ("#00FFFF", "#083344", "A"),
                ("#FF00FF", "#4A044E", "B"),
                ("#FFE600", "#422006", "C"),
            ]
            for (p1, p2), (ring_c, fill_c, label) in zip(self.portals, pair_styles):
                for px, py in (p1, p2):
                    self.canvas.create_oval(
                        px, py, px + SPACE_SIZE, py + SPACE_SIZE,
                        fill=fill_c, outline=ring_c, width=3, tag="env"
                    )
                    self.canvas.create_text(
                        px + SPACE_SIZE / 2, py + SPACE_SIZE / 2, text=label,
                        fill="#FFFFFF", font=(FONT_FAMILY, 9, "bold"), tag="env"
                    )

        # Lv.8 / Boss Blazing Comets (2x2 GIF/4-frame ping-pong meteoroid with 1.5s cycle)
        if self.meteors:
            size = SPACE_SIZE * 2
            now = time.monotonic()
            meteor_data = (
                self.meteor_sprite.get_render_data(2, self.ui_scale, self._scale_tk_photo)
                if self.meteor_sprite.has_frames
                else None
            )
            meteor_img = meteor_data[0] if meteor_data is not None else None
            for m in self.meteors:
                if now < m.get("respawn_at", 0.0):
                    continue
                mx, my = m["x"], m["y"]
                if meteor_img is not None:
                    self.canvas.create_image(mx, my, anchor="nw", image=meteor_img, tag="env")
                    continue
                cy = my + size / 2
                # Outer crimson-orange jagged flame tail
                tail_outer = [
                    mx + 8, my + 4,
                    mx - 28, my + 8,
                    mx - 18, cy - 4,
                    mx - 36, cy,
                    mx - 18, cy + 4,
                    mx - 28, my + size - 8,
                    mx + 8, my + size - 4,
                ]
                self.canvas.create_polygon(tail_outer, fill="#EA580C", outline="#DC2626", width=1, tag="env")
                # Inner bright yellow-white flame core
                tail_inner = [
                    mx + 10, my + 10,
                    mx - 18, cy - 4,
                    mx - 12, cy,
                    mx - 18, cy + 4,
                    mx + 10, my + size - 10,
                ]
                self.canvas.create_polygon(tail_inner, fill="#FACC15", outline="", tag="env")
                # Irregular rocky meteoroid body
                rock_pts = [
                    mx + 8, my + 2,
                    mx + size - 10, my + 1,
                    mx + size - 1, my + 12,
                    mx + size - 3, my + size - 8,
                    mx + size - 14, my + size - 1,
                    mx + 6, my + size - 3,
                    mx + 1, cy,
                ]
                self.canvas.create_polygon(rock_pts, fill="#451A03", outline="#F97316", width=2, tag="env")
                # Glowing magma cracks & core
                self.canvas.create_line(
                    mx + 10, my + 10, mx + size - 10, my + size - 10,
                    fill="#FACC15", width=2, tag="env"
                )
                self.canvas.create_oval(
                    mx + 14, my + 14, mx + size - 12, my + size - 12,
                    fill="#FEF08A", outline="#F97316", width=1, tag="env"
                )

        # Lv.9 Dreamland 5-cell Afterimage Trail (scales 2x2 when BIG COIN 2X is active)
        if self.theme_idx == 8 and self.food_trail:
            t_size = SPACE_SIZE * 2 if self.active_big_food else SPACE_SIZE
            for idx, (tx, ty) in enumerate(self.food_trail):
                touched = (tx, ty) in self.trail_touched
                ring_c = "#A3E635" if touched else "#E879F9"
                fill_c = "#4D7C0F" if touched else "#4A044E"
                pad = (4 if idx >= 3 else 7) if self.active_big_food else (2 if idx >= 3 else 4)
                self.canvas.create_oval(
                    tx + pad, ty + pad, tx + t_size - pad, ty + t_size - pad,
                    fill=fill_c, stipple="gray50", outline=ring_c, width=2, tag="env"
                )
                self.canvas.create_text(
                    tx + t_size / 2, ty + t_size / 2,
                    text="✓" if touched else "·",
                    fill="#FFFFFF" if touched else "#F5D0FE",
                    font=(FONT_FAMILY, 13 if self.active_big_food else 9, "bold"), tag="env"
                )

        # Stage 1x1 Square Gate + animated guiding arrow pointing to the gate
        if self.gate_open and self.gate_cell is not None:
            gx, gy = self.gate_cell
            self.canvas.create_rectangle(
                gx + 1, gy + 1, gx + SPACE_SIZE - 1, gy + SPACE_SIZE - 1,
                fill="#4C0519", outline="#FACC15", width=2, tag="env"
            )
            self.canvas.create_rectangle(
                gx + 5, gy + 5, gx + SPACE_SIZE - 5, gy + SPACE_SIZE - 5,
                fill="#09020D", outline="#00FFFF", width=2, tag="env"
            )
            # 閃爍引導箭頭（位於傳送門左側，水平向右指向傳送門）
            pulse = -3 if (self.game_tick % 4 < 2) else 0
            ax_tip = gx - 4 + pulse
            ay_mid = gy + SPACE_SIZE / 2
            self.canvas.create_line(
                gx - 28 + pulse, ay_mid, ax_tip - 5, ay_mid,
                fill="#FACC15", width=4, capstyle="round", tag="env"
            )
            self.canvas.create_polygon(
                ax_tip, ay_mid,
                ax_tip - 10, ay_mid - 7,
                ax_tip - 10, ay_mid + 7,
                fill="#00FFFF", outline="#FACC15", width=1, tag="env"
            )
            self.canvas.create_text(
                gx - 18, gy - 8,
                text="ENTER", fill="#FACC15", font=(FONT_FAMILY, 8, "bold"), tag="env"
            )

        self.canvas.tag_raise("env", "grid")
        self.scale_tag("env")


    def draw_obstacles(self):
        self.canvas.delete("obstacle")
        is_cyber = (self.theme_idx == 6)
        for ox, oy in self.obstacles:
            if is_cyber:
                # Cyberpunk neon barrier block
                self.canvas.create_rectangle(
                    ox + 1, oy + 1, ox + SPACE_SIZE - 1, oy + SPACE_SIZE - 1,
                    fill="#1E0B36", outline="#00FFFF", width=2, tag="obstacle"
                )
                self.canvas.create_line(
                    ox + 3, oy + SPACE_SIZE / 2, ox + SPACE_SIZE - 3, oy + SPACE_SIZE / 2,
                    fill="#FF00FF", width=2, tag="obstacle"
                )
                self.canvas.create_rectangle(
                    ox + 7, oy + 7, ox + SPACE_SIZE - 7, oy + SPACE_SIZE - 7,
                    fill="#00FFFF", outline="", tag="obstacle"
                )
            else:
                self.canvas.create_rectangle(
                    ox + 1, oy + 1, ox + SPACE_SIZE - 1, oy + SPACE_SIZE - 1,
                    fill="#7F1D1D", outline="#EF4444", width=2, tag="obstacle"
                )
                self.canvas.create_line(
                    ox + 4, oy + 4, ox + SPACE_SIZE - 4, oy + SPACE_SIZE - 4,
                    fill="#FCA5A5", width=2, tag="obstacle"
                )
                self.canvas.create_line(
                    ox + SPACE_SIZE - 4, oy + 4, ox + 4, oy + SPACE_SIZE - 4,
                    fill="#FCA5A5", width=2, tag="obstacle"
                )
        self.scale_tag("obstacle")




    def draw_food(self):
        self.canvas.delete("food")
        if self.food_coord is not None:
            fx, fy = self.food_coord
            f_size = SPACE_SIZE * 2 if self.active_big_food else SPACE_SIZE
            # Unified Lv.10 golden star coin style for all levels
            self.canvas.create_oval(
                fx - 2, fy - 2, fx + f_size + 2, fy + f_size + 2,
                outline="#FEF08A", width=2, tag="food"
            )
            self.canvas.create_oval(
                fx + 1, fy + 1, fx + f_size - 1, fy + f_size - 1,
                fill="#FACC15", outline="#FFFFFF", width=2, tag="food"
            )
            self.scale_tag("food")

    def draw_snake(self):
        self.canvas.delete("snake")
        theme = THEMES[self.theme_idx]
        for idx, (x, y) in enumerate(self.snake_coords):
            self.draw_segment(x, y, idx, theme)
        self.scale_tag("snake")

    def draw_segment(self, x, y, index, theme):
        shape = theme["shape"]
        fill_color = theme["head"] if index == 0 else theme["body"]
        outline_color = theme["outline"]
        pad = 1 if index == 0 else 2
        x1, y1 = x + pad, y + pad
        x2, y2 = x + SPACE_SIZE - pad, y + SPACE_SIZE - pad
        cx, cy = x + SPACE_SIZE / 2, y + SPACE_SIZE / 2

        # Shield aura / 1-second phase-through ghost blink
        phasing = self.is_invuln()
        if phasing:
            blink_ghost = (int(time.monotonic() * 14) % 2 == 0)
            self.canvas.create_oval(
                x - 2, y - 2, x + SPACE_SIZE + 2, y + SPACE_SIZE + 2,
                outline="#FFFFFF" if blink_ghost else "#00FFFF", width=2 if index == 0 else 1, tag="snake"
            )
            if blink_ghost:
                # 半透明閃爍幽靈影格
                self.canvas.create_oval(
                    x1, y1, x2, y2,
                    fill="#38BDF8", stipple="gray50", outline="#E0F2FE", width=1, tag="snake"
                )
                return
        elif self.active_shield:
            self.canvas.create_oval(
                x - 2, y - 2, x + SPACE_SIZE + 2, y + SPACE_SIZE + 2,
                outline="#00FFFF", width=2 if index == 0 else 1, tag="snake"
            )

        if shape == "arcade":
            self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill_color, outline=outline_color, width=1, tag="snake")
        elif shape == "meadow":
            self.canvas.create_oval(x1, y1, x2, y2, fill=fill_color, outline=outline_color, width=2, tag="snake")
            self.canvas.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill="#DCFCE7", outline="", tag="snake")
        elif shape == "abyss":
            self.canvas.create_oval(x1, y1, x2, y2, fill=fill_color, outline=outline_color, width=2, tag="snake")
            self.canvas.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill="#00FFFF" if index % 2 == 0 else "#BAE6FD", outline="", tag="snake")
        elif shape == "sky_cloud":
            pts = [cx, y1, x2, cy, cx, y2, x1, cy]
            self.canvas.create_polygon(pts, fill=fill_color, outline=outline_color, width=2, tag="snake")
            inner = [cx, y1 + 4, x2 - 4, cy, cx, y2 - 4, x1 + 4, cy]
            self.canvas.create_polygon(inner, fill="#FFFFFF", outline="", tag="snake")
        elif shape == "lava":
            pts = [cx, y1, x2 - 2, y1 + 2, x2, cy, x2 - 2, y2 - 2, cx, y2, x1 + 2, y2 - 2, x1, cy, x1 + 2, y1 + 2]
            self.canvas.create_polygon(pts, fill=fill_color, outline=outline_color, width=2, tag="snake")
            self.canvas.create_line(x1 + 3, y1 + 3, x2 - 3, y2 - 3, fill="#FFEE00", width=2, tag="snake")
            self.canvas.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill="#FFFFFF", outline="", tag="snake")
        elif shape == "jungle":
            dx = (x2 - x1) * 0.25
            pts = [x1 + dx, y1, x2 - dx, y1, x2, cy, x2 - dx, y2, x1 + dx, y2, x1, cy]
            seg_fill = theme["head"] if index == 0 else ("#16A34A" if index % 2 == 0 else theme["body"])
            self.canvas.create_polygon(pts, fill=seg_fill, outline=outline_color, width=2, tag="snake")
            self.canvas.create_polygon([cx, cy - 4, cx + 4, cy, cx, cy + 4, cx - 4, cy], fill="#FACC15", outline="", tag="snake")
        elif shape == "cyberpunk":
            self.canvas.create_rectangle(x1 - 1, y1 - 1, x2 + 1, y2 + 1, outline="#00FFFF", width=1, tag="snake")
            seg_fill = theme["head"] if index == 0 else ("#9333EA" if index % 2 == 0 else theme["body"])
            self.canvas.create_rectangle(x1 + 1, y1 + 1, x2 - 1, y2 - 1, fill=seg_fill, outline="#FF00FF", width=2, tag="snake")
            self.canvas.create_rectangle(cx - 3, cy - 3, cx + 3, cy + 3, fill="#00FFFF" if index % 2 == 0 else "#FFE600", outline="", tag="snake")
        elif shape == "cosmos":
            self.canvas.create_oval(x1 - 1, y1 - 1, x2 + 1, y2 + 1, outline=outline_color, width=1, tag="snake")
            r_in = 3
            pts = [cx, y1, cx + r_in, cy - r_in, x2, cy, cx + r_in, cy + r_in, cx, y2, cx - r_in, cy + r_in, x1, cy, cx - r_in, cy - r_in]
            self.canvas.create_polygon(pts, fill=fill_color, outline="#FFFFFF" if index == 0 else outline_color, width=2, tag="snake")
            self.canvas.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill="#FEF08A", outline="", tag="snake")
        elif shape == "dreamy":
            pastels = ["#F472B6", "#C084FC", "#60A5FA", "#34D399", "#FBBF24"]
            seg_fill = theme["head"] if index == 0 else pastels[index % len(pastels)]
            self.canvas.create_oval(x1 - 1, y1 - 1, x2 + 1, y2 + 1, outline="#FFFFFF", width=1, tag="snake")
            self.canvas.create_oval(x1 + 1, y1 + 1, x2 - 1, y2 - 1, fill=seg_fill, outline=outline_color, width=2, tag="snake")
            self.canvas.create_polygon([cx, cy - 4, cx + 4, cy, cx, cy + 4, cx - 4, cy], fill="#FFFFFF", outline="", tag="snake")
        elif shape == "demon_lord":
            aura_c = "#FFCC00" if index == 0 else ("#FF0033" if index % 2 == 0 else "#FF6600")
            self.canvas.create_oval(x - 2, y - 2, x + SPACE_SIZE + 2, y + SPACE_SIZE + 2, outline=aura_c, width=2, tag="snake")
            seg_fill = "#1A0005" if index == 0 else ("#990000" if index % 2 == 0 else "#450A0A")
            pts = [cx, y1, x2 - 2, y1 + 2, x2, cy, x2 - 2, y2 - 2, cx, y2, x1 + 2, y2 - 2, x1, cy, x1 + 2, y1 + 2]
            self.canvas.create_polygon(pts, fill=seg_fill, outline="#FFCC00", width=2, tag="snake")
            self.canvas.create_polygon([cx, cy - 4, cx + 4, cy, cx, cy + 4, cx - 4, cy], fill="#FF0033" if index == 0 else "#FFCC00", outline="", tag="snake")
            if index == 0:
                if self.direction in ("up", "down"):
                    hy = y + 2 if self.direction == "down" else y + SPACE_SIZE - 2
                    ty = y - 4 if self.direction == "down" else y + SPACE_SIZE + 4
                    self.canvas.create_line(x + 4, hy, x + 1, ty, fill="#FFCC00", width=2, tag="snake")
                    self.canvas.create_line(x + SPACE_SIZE - 4, hy, x + SPACE_SIZE - 1, ty, fill="#FFCC00", width=2, tag="snake")
                else:
                    hx = x + 2 if self.direction == "right" else x + SPACE_SIZE - 2
                    tx = x - 4 if self.direction == "right" else x + SPACE_SIZE + 4
                    self.canvas.create_line(hx, y + 4, tx, y + 1, fill="#FFCC00", width=2, tag="snake")
                    self.canvas.create_line(hx, y + SPACE_SIZE - 4, tx, y + SPACE_SIZE - 1, fill="#FFCC00", width=2, tag="snake")

        if index == 0:
            eye_r = 2
            if shape in ("demon_lord", "lava"):
                eye_color = "#FF0033"
            elif shape in ("cyberpunk", "abyss", "cosmos"):
                eye_color = "#00FFFF"
            elif shape in ("jungle", "dreamy"):
                eye_color = "#FF1493"
            else:
                eye_color = "#000000"

            if self.direction in ("up", "down"):
                eye_y = y + 6 if self.direction == "up" else y + SPACE_SIZE - 6
                self.canvas.create_oval(x + 5 - eye_r, eye_y - eye_r, x + 5 + eye_r, eye_y + eye_r, fill=eye_color, tag="snake")
                self.canvas.create_oval(x + SPACE_SIZE - 5 - eye_r, eye_y - eye_r, x + SPACE_SIZE - 5 + eye_r, eye_y + eye_r, fill=eye_color, tag="snake")
            else:
                eye_x = x + 6 if self.direction == "left" else x + SPACE_SIZE - 6
                self.canvas.create_oval(eye_x - eye_r, y + 5 - eye_r, eye_x + eye_r, y + 5 + eye_r, fill=eye_color, tag="snake")
                self.canvas.create_oval(eye_x - eye_r, y + SPACE_SIZE - 5 - eye_r, eye_x + eye_r, y + SPACE_SIZE - 5 + eye_r, fill=eye_color, tag="snake")

    # ==========================================
    # End Game, Victory Fireworks & Save Update
    # ==========================================
    def end_game(self, victory=False):
        self.is_running = False
        self.cancel_all_jobs()

        base_money = self.score * MONEY_PER_POINT
        bonus = BOSS_BONUS_MONEY if victory else 0
        earned = base_money + bonus

        self.save_data["money"] += earned
        if self.score > self.save_data["best_score"]:
            self.save_data["best_score"] = self.score

        newly_unlocked = False
        if victory and not self.save_data["endless_unlocked"]:
            self.save_data["endless_unlocked"] = True
            newly_unlocked = True

        theme_name = THEMES[self.theme_idx]["name"]
        level_str = f"LV.{self.theme_idx + 1} {theme_name}"
        self.save_data["history"].insert(0, {
            "score": self.score,
            "money": earned,
            "level": level_str,
            "mode": self.selected_mode,
            "result": "VICTORY" if victory else "DEFEAT",
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        self.save_data["history"] = self.save_data["history"][:10]
        write_save_data(self.save_data)
        self.update_menu_hud()

        if victory:
            self.screen = "VICTORY"
            self.show_victory_screen(base_money, bonus, earned, newly_unlocked)
        else:
            self.screen = "GAME_OVER"
            self.show_game_over_screen(earned, level_str)

    def show_game_over_screen(self, earned, level_str):
        self.canvas.delete(tk.ALL)
        self.canvas.config(bg="#0A0C12")

        self.canvas.create_text(
            GAME_WIDTH / 2, 165, text="GAME OVER",
            font=(FONT_FAMILY, self.fs(34), "bold"), fill="#EF4444", tag="go_ui"
        )
        self.canvas.create_text(
            GAME_WIDTH / 2, 230, text=f"SCORE: {self.score}    EARNED: +${earned}",
            font=(FONT_FAMILY, self.fs(16), "bold"), fill="#FFD700", tag="go_ui"
        )
        self.canvas.create_text(
            GAME_WIDTH / 2, 270, text=f"REACHED: {level_str}",
            font=(FONT_FAMILY, self.fs(13), "bold"), fill="#38BDF8", tag="go_ui"
        )
        self.canvas.create_text(
            GAME_WIDTH / 2, 305, text=f"TOTAL MONEY: ${self.save_data['money']}",
            font=(FONT_FAMILY, self.fs(12)), fill="#CBD5E1", tag="go_ui"
        )

        btn_frame = tk.Frame(self.canvas, bg="#0A0C12")
        self.make_button(btn_frame, "PLAY AGAIN", self.start_game, bg="#16A34A", width=13).pack(side="left", padx=self.fs(8))
        self.make_button(btn_frame, "HOME", self.show_home_screen, bg="#475569", width=13).pack(side="left", padx=self.fs(8))
        self.canvas.create_window(GAME_WIDTH / 2, 390, window=btn_frame, tag="go_ui")
        self.scale_tag("go_ui")

    def show_victory_screen(self, base_money, bonus, earned, newly_unlocked):
        self.canvas.delete(tk.ALL)
        self.canvas.config(bg="#090714")

        self.firework_particles = []
        self.spawn_firework_burst()
        self.animate_fireworks()

        self.canvas.create_text(
            GAME_WIDTH / 2, 140, text="HERO SLAYER",
            font=(FONT_FAMILY, self.fs(36), "bold"), fill="#FACC15", tag="vic_ui"
        )
        self.canvas.create_text(
            GAME_WIDTH / 2, 185, text="DEMON LORD DEFEATED!",
            font=(FONT_FAMILY, self.fs(14), "bold"), fill="#F43F5E", tag="vic_ui"
        )
        self.canvas.create_text(
            GAME_WIDTH / 2, 235, text=f"SCORE: {self.score}  (${base_money})  +  BOSS BOUNTY: ${bonus}",
            font=(FONT_FAMILY, self.fs(13), "bold"), fill="#FFFFFF", tag="vic_ui"
        )
        self.canvas.create_text(
            GAME_WIDTH / 2, 275, text=f"TOTAL EARNED: +${earned}",
            font=(FONT_FAMILY, self.fs(18), "bold"), fill="#FFD700", tag="vic_ui"
        )
        self.canvas.create_text(
            GAME_WIDTH / 2, 320, text="DEMON REALM CONQUERED!",
            font=(FONT_FAMILY, self.fs(12), "bold"), fill="#00FFFF", tag="vic_ui"
        )

        btn_frame = tk.Frame(self.canvas, bg="#090714")
        self.make_button(btn_frame, "PLAY AGAIN", self.start_game, bg="#16A34A", width=13).pack(side="left", padx=self.fs(8))
        self.make_button(btn_frame, "HOME", self.show_home_screen, bg="#2563EB", width=13).pack(side="left", padx=self.fs(8))
        self.canvas.create_window(GAME_WIDTH / 2, 400, window=btn_frame, tag="vic_ui")
        self.scale_tag("vic_ui")




# 動態綁定 code/LV1~LV10/logic.py 內的 LevelMixin 方法至主引擎
for _mixin_cls in LEVEL_MIXINS:
    for _attr_name, _attr_val in _mixin_cls.__dict__.items():
        if not _attr_name.startswith("__"):
            setattr(SnakeOdysseyApp, _attr_name, _attr_val)


if __name__ == "__main__":
    root = tk.Tk()
    app = SnakeOdysseyApp(root)
    root.mainloop()
