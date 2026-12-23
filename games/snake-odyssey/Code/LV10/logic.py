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
BOSS_MAX_HP = 10 * 20
CURRENT_SPEED_RATIO = 0.35
FIREBALL_SIZE_CELLS = 2
LASER_LENGTH_CELLS = 4
LASER_SPAWN_INTERVAL_MS = 1000

"""LV10 DEMON HELL — 魔王地獄 (追蹤魔王 0.3x + 第 1~10 擊階段變化)"""
from base_level import BaseLevelLogic


class LevelLogic(BaseLevelLogic):
    level_id = 10
    name = "DEMON HELL"

    def setup(self, app):
        app.flame_speed_mult = 0.25  # LV10 小火焰初始移動速度減半 (0.5 -> 0.25)
        app.spawn_boss()

    def on_tick(self, app):
        if app.flame_creatures:
            app.flame_move_accum += app.flame_speed_mult
            while app.flame_move_accum >= 1.0:
                app.flame_move_accum -= 1.0
                app.move_flame_creatures()
        if app.boss_active:
            app.boss_move_accum += app.boss_speed_ratio * app.boss_speed_mult
            while app.boss_move_accum >= 1.0:
                app.boss_move_accum -= 1.0
                app.move_boss()

    def on_boss_damaged(self, app, hit):
        if hit == 1:
            for _ in range(2):
                app._spawn_one_flame_creature()
        elif hit == 2:
            app._spawn_one_flame_creature()
        elif hit == 3:
            app._spawn_one_fireball()
        elif hit == 4:
            app._spawn_one_fireball()
            app._spawn_one_flame_creature()
        elif hit == 5:
            app._spawn_one_flame_creature()
        elif hit == 6:
            app.evolve_boss_phase_6()
        elif hit == 7:
            app._spawn_one_boss_meteor()
            app._spawn_one_fireball()
            app._spawn_one_flame_creature()
        elif hit == 8:
            app.start_lava_cycle()
        elif hit == 9:
            # 第 9 擊（最後 1 顆心）：隕石+1、火焰+1、火球+1 並觸發最終狂暴 +50% 速度
            app._spawn_one_boss_meteor()
            app._spawn_one_flame_creature()
            app._spawn_one_fireball()
            app.enrage_boss_phase_10()


# ==========================================
# LV10 專屬詳細實作 (由 main.py 自動綁定至主引擎)
# ==========================================
class LevelMixin:
    def get_boss_cells(self, top_left=None, size_cells=None):
        pos = top_left if top_left is not None else self.boss_pos
        if pos is None:
            return set()
        sc = size_cells if size_cells is not None else self.boss_size_cells
        bx, by = pos
        sprite_data = self.get_active_boss_sprite_data(sc)
        if sprite_data is not None:
            _, _, _, solid_offsets = sprite_data
            return {
                (bx + dx * SPACE_SIZE, by + dy * SPACE_SIZE)
                for (dx, dy) in solid_offsets
            }
        return {
            (bx + dx * SPACE_SIZE, by + dy * SPACE_SIZE)
            for dx in range(sc) for dy in range(sc)
        }

    def get_fireball_cells(self):
        cells = set()
        for fb in self.boss_fireballs:
            fx, fy, sz = fb["x"], fb["y"], fb.get("size", 1)
            for dx in range(sz):
                for dy in range(sz):
                    cells.add((fx + dx * SPACE_SIZE, fy + dy * SPACE_SIZE))
        return cells

    def spawn_boss(self):
        self.obstacles.clear()
        self.boss_active = True
        self.boss_hp = BOSS_MAX_HP
        self.boss_hits = 0
        self.boss_size_cells = BOSS_INITIAL_SIZE_CELLS
        self.boss_evolved = False
        self.boss_hit_flash = 0

        head_x, head_y = self.snake_coords[0]
        snake_set = set(self.snake_coords)

        # 魔王初始位置：靠近右上方（遠離左下主角），但保留 2 格邊界，不貼齊最右上角
        min_col = max(2, GRID_COLS - self.boss_size_cells - 5)
        max_col = max(min_col, GRID_COLS - self.boss_size_cells - 2)
        best_pos = (max_col * SPACE_SIZE, 3 * SPACE_SIZE)
        for _ in range(120):
            bx = random.randint(min_col, max_col) * SPACE_SIZE
            by = random.randint(2, 5) * SPACE_SIZE
            cells = self.get_boss_cells((bx, by))
            if cells & snake_set:
                continue
            min_dist = min(
                (abs(cx - head_x) + abs(cy - head_y)) // SPACE_SIZE
                for cx, cy in cells
            )
            if min_dist >= 6:
                best_pos = (bx, by)
                break

        self.boss_pos = best_pos
        self.boss_anim_frame = 0
        self.boss_move_accum = 0.0
        entry = self.boss_sprites.get(self.theme_idx + 1)
        if isinstance(entry, dict):
            entry["normal"].reset()
            entry["evolved"].reset()
            entry["normal"].get_render_data(BOSS_INITIAL_SIZE_CELLS, self.ui_scale, self._scale_tk_photo)
            for sz in (max(7, BOSS_INITIAL_SIZE_CELLS + 1), max(8, BOSS_INITIAL_SIZE_CELLS + 2)):
                entry["evolved"].get_render_data(sz, self.ui_scale, self._scale_tk_photo)
        ab = self.get_active_boss_anim()
        self.load_boss_final_bg()
        if self.food_coord in self.get_boss_cells():
            self.food_coord = self.find_safe_cell(avoid_edges=False, min_head_dist=2)
        interval = ab.frame_interval_ms if ab is not None else 250
        self.schedule_job("boss_anim", interval, self.animate_boss)

    def animate_boss(self):
        if not self.boss_active or self.canvas is None:
            return
        if not self.is_running and self.screen != "TRANSITION":
            return
        ab = self.get_active_boss_anim()
        if ab is not None:
            ab.advance_frame()
            self.boss_anim_frame = ab.current_frame_index()
            self.draw_boss()
        lv_creatures = self.creature_sprites.get(self.theme_idx + 1, {})
        if lv_creatures:
            for c_anim in lv_creatures.values():
                c_anim.advance_frame()
            self.draw_fireballs()
        interval = ab.frame_interval_ms if ab is not None else 250
        self.schedule_job("boss_anim", interval, self.animate_boss)

    def move_boss(self):
        """所有魔王皆主動朝向玩家蛇頭移動（速度 = 玩家速度的 0.7 倍，由 boss_move_accum 精準控制）。"""
        if not self.boss_active or self.boss_pos is None or not self.snake_coords:
            return
        bx, by = self.boss_pos
        size_px = self.boss_size_cells * SPACE_SIZE
        bcx = bx + size_px / 2.0
        bcy = by + size_px / 2.0
        hx, hy = self.snake_coords[0]
        hcx = hx + SPACE_SIZE / 2.0
        hcy = hy + SPACE_SIZE / 2.0

        dx = hcx - bcx
        dy = hcy - bcy
        step_x = SPACE_SIZE if dx > 0 else (-SPACE_SIZE if dx < 0 else 0)
        step_y = SPACE_SIZE if dy > 0 else (-SPACE_SIZE if dy < 0 else 0)

        # 優先往差距較大的軸靠近玩家蛇頭，若受限於邊界則改走次要軸
        candidates = []
        if abs(dx) >= abs(dy):
            if step_x != 0:
                candidates.append((bx + step_x, by))
            if step_y != 0:
                candidates.append((bx, by + step_y))
        else:
            if step_y != 0:
                candidates.append((bx, by + step_y))
            if step_x != 0:
                candidates.append((bx + step_x, by))

        max_x = GAME_WIDTH - size_px
        max_y = GAME_HEIGHT - size_px

        for nx, ny in candidates:
            if not (0 <= nx <= max_x and 0 <= ny <= max_y):
                continue
            self.boss_pos = (nx, ny)
            new_cells = self.get_boss_cells((nx, ny))
            if self.get_food_cells() & new_cells:
                self.food_coord = self.find_safe_food_cell(min_head_dist=2)
            break

    def _spawn_one_fireball(self, size=FIREBALL_SIZE_CELLS):
        # 上限控制避免第 9 擊過多火球造成畫面卡頓
        if len(self.boss_fireballs) >= 10:
            return
        size = max(FIREBALL_SIZE_CELLS, size)
        max_col = max(1, GRID_COLS - size)
        max_row = max(2, GRID_ROWS - size)
        hx, hy = self.snake_coords[0]
        fx, fy = SPACE_SIZE, SPACE_SIZE * 2
        for _ in range(60):
            cx = random.randint(1, max(1, max_col - 1)) * SPACE_SIZE
            cy = random.randint(2, max(2, max_row - 1)) * SPACE_SIZE
            if (abs(cx - hx) + abs(cy - hy)) // SPACE_SIZE >= SAFE_SPAWN_RADIUS_CELLS:
                fx, fy = cx, cy
                break
        # 8 方向平滑廣域移動向量 + 持續步數（避免在原地左右抖動）
        vx, vy = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)])
        was_empty = (len(self.boss_fireballs) == 0)
        self.boss_fireballs.append({
            "x": fx, "y": fy, "size": size,
            "vx": vx, "vy": vy,
            "steps_left": random.randint(6, 14),
        })
        if was_empty:
            self.schedule_job("fireballs", self.fireball_interval_ms, self.move_fireballs)

    def _spawn_one_boss_meteor(self, delay_sec=None):
        used_rows = {m["y"] // SPACE_SIZE for m in self.meteors}
        available = [r for r in range(2, GRID_ROWS - 3) if r not in used_rows]
        row = random.choice(available) if available else random.randint(2, GRID_ROWS - 3)
        wait = delay_sec if delay_sec is not None else random.uniform(0.2, 2.2)
        base_spd = 3
        if self.boss_active and self.boss_hits >= 6:
            base_spd = 2
        if self.boss_active and self.boss_hits >= 10:
            base_spd = 1
        self.meteors.append({
            "x": -SPACE_SIZE * 2,
            "y": row * SPACE_SIZE,
            "move_every": base_spd,
            "offset": 0,
            "respawn_at": time.monotonic() + wait,
        })
        if "meteor_anim" not in self.jobs:
            self._start_meteor_anim()

    def trigger_bw_strobe(self):
        if not self.is_running or not self.boss_active or self.boss_hits < 9 or self.canvas is None:
            return
        self.canvas.delete("bw_flash")
        flash_color = random.choice(["#FFFFFF", "#000000"])
        self.canvas.create_rectangle(
            0, 0, GAME_WIDTH, GAME_HEIGHT,
            fill=flash_color, stipple="gray50", outline="", tag="bw_flash"
        )
        self.scale_tag("bw_flash")
        self.schedule_job("bw_flash", 85, self._end_bw_strobe)

    def _end_bw_strobe(self):
        if self.canvas is not None:
            self.canvas.delete("bw_flash")
        if self.is_running and self.boss_active and self.boss_hits >= 9:
            self.schedule_job("bw_flash", random.randint(850, 2100), self.trigger_bw_strobe)

    def _clear_boss_hurt_flash(self):
        entry = self.boss_sprites.get(self.theme_idx + 1)
        if isinstance(entry, dict):
            entry["normal"].hurt_timer = 0
            entry["evolved"].hurt_timer = 0
        elif entry is not None:
            entry.hurt_timer = 0
        if self.is_running and self.boss_active and self.canvas is not None:
            self.draw_boss()

    def evolve_boss_phase_6(self):
        self.boss_evolved = True
        self.boss_size_cells = max(7, BOSS_INITIAL_SIZE_CELLS + 1)
        bx, by = self.boss_pos
        max_b = self.boss_size_cells * SPACE_SIZE
        self.boss_pos = (min(bx, GAME_WIDTH - max_b), min(by, GAME_HEIGHT - max_b))
        self.flame_speed_mult = round(self.flame_speed_mult * 1.35, 3)
        self.fireball_interval_ms = max(900, int(self.fireball_interval_ms / 1.35))
        for m in self.meteors:
            m["move_every"] = max(1, round(m["move_every"] / 1.5))
        self.draw_background(9)
        self.draw_grid(self.themes[9])
        self._spawn_one_boss_meteor(delay_sec=0.1)
        self._spawn_one_boss_meteor(delay_sec=1.1)
        self.show_floating_banner("DEMON AWAKENED!", "#FF0055")

    def enrage_boss_phase_10(self):
        self.boss_size_cells = max(8, BOSS_INITIAL_SIZE_CELLS + 2)
        bx, by = self.boss_pos
        max_b = self.boss_size_cells * SPACE_SIZE
        self.boss_pos = (min(bx, GAME_WIDTH - max_b), min(by, GAME_HEIGHT - max_b))
        self.boss_speed_mult = round(self.boss_speed_mult * 1.5, 3)
        self.flame_speed_mult = round(self.flame_speed_mult * 1.5, 3)
        self.fireball_interval_ms = max(600, int(self.fireball_interval_ms / 1.5))
        for m in self.meteors:
            m["move_every"] = max(1, round(m["move_every"] / 1.5))
        self.schedule_job("bw_flash", 600, self.trigger_bw_strobe)
        self.show_floating_banner("FINAL FORM! +50% SPD", "#FF0033")

    def on_boss_damaged(self):
        self.boss_hits += 1
        hit = self.boss_hits
        # 先委派給 code/LV{N}/logic.py 執行該關卡魔王受擊階段變化（第 6 擊會切換 boss_evolved）
        logic = self.level_logics.get(self.theme_idx + 1)
        if logic is not None:
            logic.on_boss_damaged(self, hit)
        ab = self.get_active_boss_anim()
        if ab is not None:
            ab.trigger_hurt(2)
            self.schedule_job("boss_hurt_clear", 200, self._clear_boss_hurt_flash)

    def move_fireballs(self):
        """流暢廣域隨機移動（維持方向滑行數格並順暢反彈，僅重繪火球層避免卡頓）。"""
        if not self.is_running or not self.boss_active or self.canvas is None:
            return
        for fb in self.boss_fireballs:
            sz = fb.get("size", FIREBALL_SIZE_CELLS)
            max_x = GAME_WIDTH - sz * SPACE_SIZE
            max_y = GAME_HEIGHT - sz * SPACE_SIZE
            if fb.get("steps_left", 0) <= 0:
                fb["vx"], fb["vy"] = random.choice(
                    [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
                )
                fb["steps_left"] = random.randint(6, 14)

            nx = fb["x"] + fb.get("vx", 1) * SPACE_SIZE
            ny = fb["y"] + fb.get("vy", 0) * SPACE_SIZE
            if nx < 0 or nx > max_x:
                fb["vx"] = -fb.get("vx", 1)
                nx = max(0, min(max_x, fb["x"] + fb["vx"] * SPACE_SIZE))
            if ny < SPACE_SIZE or ny > max_y:
                fb["vy"] = -fb.get("vy", 1)
                ny = max(SPACE_SIZE, min(max_y, fb["y"] + fb["vy"] * SPACE_SIZE))
            fb["x"] = nx
            fb["y"] = ny
            fb["steps_left"] = fb.get("steps_left", 6) - 1

        # 僅重繪火球層（不再呼叫 redraw_all() 整張重畫，徹底消除 Hit 6~10 卡頓）
        self.draw_fireballs()
        # 立即檢查火球是否撞到玩家的頭或身體
        if not self.is_invuln() and self.snake_coords:
            fb_set = self.get_fireball_cells()
            if any(seg in fb_set for seg in self.snake_coords):
                if self.active_shield:
                    self.trigger_shield(self.snake_coords[0])
                    self.redraw_all()
                else:
                    self.end_game(victory=False)
                    return
        self.schedule_job("fireballs", self.fireball_interval_ms, self.move_fireballs)

    def fire_holy_beam(self, start_coord):
        if not self.boss_pos or self.canvas is None:
            return
        sx, sy = start_coord[0] + SPACE_SIZE / 2, start_coord[1] + SPACE_SIZE / 2
        half = SPACE_SIZE * self.boss_size_cells / 2
        bx, by = self.boss_pos[0] + half, self.boss_pos[1] + half

        self.canvas.delete("beam")
        self.canvas.create_line(
            sx, sy, bx, by, fill="#FEF08A", width=8, capstyle="round", tag="beam"
        )
        self.canvas.create_line(
            sx, sy, bx, by, fill="#FFFFFF", width=3, capstyle="round", tag="beam"
        )
        self.canvas.create_oval(
            bx - 22, by - 22, bx + 22, by + 22,
            outline="#FEF08A", width=3, tag="beam"
        )
        self.boss_hit_flash = 3
        self.scale_tag("beam")
        self.schedule_job("beam", 220, lambda: self.canvas and self.canvas.delete("beam"))

    def start_boss_transition(self):
        self.cancel_all_jobs()
        self.is_running = False
        self.screen = "TRANSITION"

        extra_len = max(0, len(self.snake_coords) - BODY_PARTS)
        speed_factor = 0.85 if self.theme_idx == 9 else 1.0
        self.base_level_speed = max(35, int(BASE_SPEED * (0.9 ** self.theme_idx) * speed_factor))
        self.reset_level_mechanics()
        self.obstacles.clear()
        self.food_coord = None

        # Place snake at bottom-left with 1-cell margin from left & bottom edges
        start_y = (GRID_ROWS - 2) * SPACE_SIZE
        self.snake_coords = [
            (3 * SPACE_SIZE, start_y),
            (2 * SPACE_SIZE, start_y),
            (SPACE_SIZE, start_y),
        ] + [(SPACE_SIZE, start_y)] * extra_len
        self.direction = "right"
        self.direction_queue.clear()

        self.draw_background(self.theme_idx)
        self.draw_grid(self.themes[self.theme_idx])
        self.spawn_boss()
        self.transition_step = 0
        self.boss_bob_offset = 0
        self.update_game_hud()
        self.animate_boss_transition()

    def animate_boss_transition(self):
        if self.screen != "TRANSITION" or self.canvas is None:
            return

        # Brief boss hover animation while snake shrinks 1 segment at a time to 3
        self.boss_bob_offset = -5 if (self.transition_step % 2 == 0) else 5

        if len(self.snake_coords) > BODY_PARTS:
            self.snake_coords.pop()

        self.redraw_all()
        self.transition_step += 1

        if len(self.snake_coords) > BODY_PARTS or self.transition_step < 8:
            self.schedule_job("transition", 120, self.animate_boss_transition)
        else:
            self.boss_bob_offset = 0
            self.food_coord = self.find_safe_food_cell(min_head_dist=2)
            self.food_spawn_tick = self.game_tick
            self.screen = "GAME"
            self.is_running = True
            self.redraw_all()
            self.update_game_hud()
            self.update_bg_flicker()
            self.next_turn()

    def draw_fireballs(self):
        self.canvas.delete("fireball")
        if not self.boss_active or not self.boss_fireballs:
            return
        creature_a = self.creature_sprites.get(self.theme_idx + 1, {}).get("A")
        for fb in self.boss_fireballs:
            fx, fy, sz = fb["x"], fb["y"], fb.get("size", 1)
            px_size = sz * SPACE_SIZE
            drawn = False
            if creature_a is not None:
                data = creature_a.get_render_data(sz, self.ui_scale, self._scale_tk_photo)
                if data is not None and data[0] is not None:
                    self.canvas.create_image(fx, fy, anchor="nw", image=data[0], tag="fireball")
                    drawn = True
            if not drawn:
                self.canvas.create_oval(
                    fx + 1, fy + 1, fx + px_size - 1, fy + px_size - 1,
                    fill="#DC2626", outline="#FACC15", width=3 if sz == 2 else 2, tag="fireball"
                )
                pad_in = 10 if sz == 2 else 6
                self.canvas.create_oval(
                    fx + pad_in, fy + pad_in, fx + px_size - pad_in, fy + px_size - pad_in,
                    fill="#FEF08A", outline="", tag="fireball"
                )
        self.scale_tag("fireball")

    def draw_boss(self):
        self.canvas.delete("boss")
        if not self.boss_active or self.boss_pos is None:
            return
        bx, by = self.boss_pos[0], self.boss_pos[1] + self.boss_bob_offset
        size = SPACE_SIZE * self.boss_size_cells
        cx, cy = bx + size / 2, by + size / 2

        sprite_data = self.get_active_boss_sprite_data(self.boss_size_cells)
        if sprite_data is not None:
            photo_tk, flash_tk, _, _ = sprite_data
            ab = self.get_active_boss_anim()
            is_hurt = (ab is not None and ab.hurt_timer > 0) or (self.boss_hit_flash > 0)
            img_to_draw = flash_tk if (is_hurt and flash_tk is not None) else photo_tk
            if img_to_draw is not None:
                # 不再繪製魔王周圍的紅色圓形外框，直接呈現去背精細輪廓
                self.canvas.create_image(bx, by, anchor="nw", image=img_to_draw, tag="boss")
                self.scale_tag("boss")
                return

        body_fill = "#FF1E1E" if self.boss_hit_flash > 0 else ("#3B0764" if self.boss_evolved else "#7F0000")
        edge_color = "#FF6666" if self.boss_hit_flash > 0 else ("#00FFFF" if self.boss_evolved else "#FFCC00")

        if self.boss_evolved:
            # Evolved Abyssal Demon Lord (obsidian & dark crimson, ram horns, soul crystal, spiked shoulders, bat wings, fangs, lava crack)
            # Tattered fiery bat wings
            self.canvas.create_polygon(
                bx + 8, cy - 8, bx - 22, by - 10, bx - 14, cy + 2,
                bx - 20, cy + 16, bx - 6, cy + 12, bx + 8, cy + 16,
                fill="#450A0A", outline="#EA580C", width=2, tag="boss"
            )
            self.canvas.create_polygon(
                bx + size - 8, cy - 8, bx + size + 22, by - 10, bx + size + 14, cy + 2,
                bx + size + 20, cy + 16, bx + size + 6, cy + 12, bx + size - 8, cy + 16,
                fill="#450A0A", outline="#EA580C", width=2, tag="boss"
            )
            # Huge curved black ram horns
            self.canvas.create_polygon(
                bx + 14, by + 10, bx - 6, by - 14, bx + 4, by - 22, bx + 24, by + 2,
                fill="#111827", outline="#6B7280", width=2, tag="boss"
            )
            self.canvas.create_polygon(
                bx + size - 14, by + 10, bx + size + 6, by - 14, bx + size - 4, by - 22, bx + size - 24, by + 2,
                fill="#111827", outline="#6B7280", width=2, tag="boss"
            )
            # Spiked black iron shoulder armor
            self.canvas.create_polygon(
                bx - 4, by + 18, bx - 12, by + 6, bx + 10, by + 10, bx + 12, by + 26,
                fill="#1F2937", outline="#9CA3AF", width=2, tag="boss"
            )
            self.canvas.create_polygon(
                bx + size + 4, by + 18, bx + size + 12, by + 6, bx + size - 10, by + 10, bx + size - 12, by + 26,
                fill="#1F2937", outline="#9CA3AF", width=2, tag="boss"
            )
            # Muscular obsidian & dark crimson torso/head
            torso_pts = [
                bx + 14, by + 2, bx + size - 14, by + 2,
                bx + size - 2, by + 20, bx + size - 6, by + size - 10,
                cx + 12, by + size, cx - 12, by + size,
                bx + 6, by + size - 10, bx + 2, by + 20,
            ]
            obs_fill = "#FF1E1E" if self.boss_hit_flash > 0 else "#1C0408"
            self.canvas.create_polygon(torso_pts, fill=obs_fill, outline="#991B1B", width=3, tag="boss")
            # Glowing blood-red soul crystal embedded in forehead
            self.canvas.create_polygon(
                cx, by + 6, cx + 6, by + 14, cx, by + 22, cx - 6, by + 14,
                fill="#FF0033", outline="#FCA5A5", width=1, tag="boss"
            )
            # Fiercely glowing burning yellow eyes
            self.canvas.create_polygon(
                bx + 16, by + 24, bx + 32, by + 31, bx + 18, by + 35,
                fill="#FACC15", outline="#FEF08A", width=1, tag="boss"
            )
            self.canvas.create_polygon(
                bx + size - 16, by + 24, bx + size - 32, by + 31, bx + size - 18, by + 35,
                fill="#FACC15", outline="#FEF08A", width=1, tag="boss"
            )
            # Mouth & sharp white fangs
            self.canvas.create_rectangle(
                bx + 20, by + 42, bx + size - 20, by + 54,
                fill="#090204", outline="#7F1D1D", width=1, tag="boss"
            )
            for fx in (bx + 23, bx + 33, bx + size - 37, bx + size - 27):
                self.canvas.create_polygon(
                    fx, by + 42, fx + 4, by + 42, fx + 2, by + 50,
                    fill="#FFFFFF", outline="", tag="boss"
                )
            # Molten orange lava crack pulsing in the center of chest
            self.canvas.create_line(
                cx, by + 58, cx - 6, by + 66, cx + 5, by + 72, cx - 2, by + size - 4,
                fill="#F97316", width=4, tag="boss"
            )
            self.canvas.create_line(
                cx, by + 58, cx - 6, by + 66, cx + 5, by + 72, cx - 2, by + size - 4,
                fill="#FEF08A", width=2, tag="boss"
            )
        else:
            # Demon horns
            self.canvas.create_polygon(
                bx + 8, by + 10, bx - 4, by - 10, bx + 20, by + 4,
                fill="#FFCC00", outline="#7F1D1D", width=1, tag="boss"
            )
            self.canvas.create_polygon(
                bx + size - 8, by + 10, bx + size + 4, by - 10, bx + size - 20, by + 4,
                fill="#FFCC00", outline="#7F1D1D", width=1, tag="boss"
            )
            # Main Demon body
            self.canvas.create_rectangle(
                bx + 2, by + 2, bx + size - 2, by + size - 2,
                fill=body_fill, outline=edge_color, width=3, tag="boss"
            )
            # Glowing Demon Eyes
            self.canvas.create_polygon(
                bx + size * 0.2, by + size * 0.33, bx + size * 0.42, by + size * 0.43, bx + size * 0.23, by + size * 0.5,
                fill="#FFCC00", outline="", tag="boss"
            )
            self.canvas.create_polygon(
                bx + size * 0.8, by + size * 0.33, bx + size * 0.58, by + size * 0.43, bx + size * 0.77, by + size * 0.5,
                fill="#FFCC00", outline="", tag="boss"
            )
            # Jagged mouth
            self.canvas.create_polygon(
                bx + size * 0.23, by + size * 0.73,
                bx + size * 0.37, by + size * 0.63,
                cx, by + size * 0.77,
                bx + size * 0.63, by + size * 0.63,
                bx + size * 0.77, by + size * 0.73,
                fill="#1A0005", outline="#FF3333", width=1, tag="boss"
            )
        self.scale_tag("boss")

    def spawn_firework_burst(self):
        colors = ["#FACC15", "#FF007F", "#00FFFF", "#00FF66", "#A855F7", "#FFFFFF"]
        for _ in range(3):
            cx = random.randint(80, GAME_WIDTH - 80)
            cy = random.randint(60, GAME_HEIGHT - 180)
            color = random.choice(colors)
            for _ in range(18):
                angle = random.uniform(0, math.tau)
                spd = random.uniform(2.0, 6.5)
                self.firework_particles.append({
                    "x": float(cx),
                    "y": float(cy),
                    "vx": math.cos(angle) * spd,
                    "vy": math.sin(angle) * spd,
                    "life": random.randint(14, 28),
                    "color": color,
                })

    def animate_fireworks(self):
        if self.screen != "VICTORY" or self.canvas is None:
            return
        self.canvas.delete("fw")
        alive = []
        for p in self.firework_particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.15
            p["life"] -= 1
            if p["life"] > 0:
                alive.append(p)
                sz = 4 if p["life"] > 10 else 2
                self.canvas.create_rectangle(
                    p["x"], p["y"], p["x"] + sz, p["y"] + sz,
                    fill=p["color"], outline="", tag="fw"
                )
        self.firework_particles = alive
        self.scale_tag("fw")
        if len(self.firework_particles) < 12:
            self.spawn_firework_burst()
        self.canvas.tag_raise("vic_ui")
        self.schedule_job("fireworks", 45, self.animate_fireworks)
