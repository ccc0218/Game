"""
Build a single self-contained cross-platform HTML5 game (`snake_odyssey.html`)
that works offline on both macOS and Windows with a single double-click.
"""

import ast
import base64
import io
import json
import os
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_HTML = os.path.join(BASE_DIR, "snake_odyssey.html")
OUT_INDEX_HTML = os.path.join(BASE_DIR, "index.html")


def encode_bg_jpeg(path, quality=78):
    if not os.path.exists(path):
        return ""
    with Image.open(path) as im:
        buf = io.BytesIO()
        im.convert("RGB").resize((600, 600), Image.Resampling.LANCZOS).save(
            buf, format="JPEG", quality=quality, optimize=True
        )
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def encode_png(path):
    if not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def collect_assets():
    assets = {
        "bgs": [],
        "bgs_flash": [],
        "bg_boss_final": encode_bg_jpeg(os.path.join(BASE_DIR, "Image", "LV10", "bg_boss_final.png")),
        "bg_boss_final_flash": encode_bg_jpeg(os.path.join(BASE_DIR, "Image", "LV10", "bg_boss_final_flash.png")),
        "bossA": [encode_png(os.path.join(BASE_DIR, "Image", "LV10", "bossA", f"bossA_{i}.png")) for i in range(1, 5)],
        "bossA_hurt": [encode_png(os.path.join(BASE_DIR, "Image", "LV10", "bossA", f"bossA_{i}_hurt.png")) for i in range(1, 5)],
        "bossB": [encode_png(os.path.join(BASE_DIR, "Image", "LV10", "bossB", f"bossB_{i}.png")) for i in range(1, 5)],
        "bossB_hurt": [encode_png(os.path.join(BASE_DIR, "Image", "LV10", "bossB", f"bossB_{i}_hurt.png")) for i in range(1, 5)],
        "fireball": [encode_png(os.path.join(BASE_DIR, "Image", "LV10", "creatureA", f"creatureA_{i}.png")) for i in range(1, 5)],
        "flame": [encode_png(os.path.join(BASE_DIR, "Image", "creature", "flame", f"flame_{i}.png")) for i in range(1, 4)],
        "meteor": [encode_png(os.path.join(BASE_DIR, "Image", "item", "meteor", f"itemA_{i}.png")) for i in range(1, 5)],
        "current": [encode_png(os.path.join(BASE_DIR, "Image", "item", "ocean_current", f"current_{i}.png")) for i in range(1, 4)],
        "bossA_hitboxes": [],
        "bossB_hitboxes": [],
    }
    for lv in range(1, 11):
        assets["bgs"].append(encode_bg_jpeg(os.path.join(BASE_DIR, "Image", f"LV{lv}", "bg.png")))
        fl_p = os.path.join(BASE_DIR, "Image", f"LV{lv}", "bg_flash.png")
        assets["bgs_flash"].append(encode_bg_jpeg(fl_p) if os.path.exists(fl_p) else "")

    for key, folder, name in [("bossA_hitboxes", "bossA", "bossA_hitboxes.json"), ("bossB_hitboxes", "bossB", "bossB_hitboxes.json")]:
        hb_path = os.path.join(BASE_DIR, "Image", "LV10", folder, name)
        if os.path.exists(hb_path):
            with open(hb_path, "r", encoding="utf-8") as f:
                assets[key] = json.load(f).get("frames", [])
    return assets


def collect_game_config():
    p = os.path.join(BASE_DIR, "game_config.json")
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def collect_main_quick_settings():
    """直接解析 main.py 頂部的 QUICK SETTINGS 常數，確保 HTML 與主程式 100% 同步。"""
    keys = {
        "POINTS_PER_LEVEL", "LV9_POINTS_REQUIRED", "LV9_TRAIL_LENGTH",
        "LV9_MIN_STRAIGHT_STEPS", "BASE_SPEED", "MIN_SPEED", "GAME_WIDTH",
        "GAME_HEIGHT", "SPACE_SIZE", "BODY_PARTS", "MONEY_PER_POINT",
        "FINAL_BOSS_HEARTS", "BOSS_DAMAGE", "BOSS_BONUS_MONEY",
        "BOSS_INITIAL_SIZE_CELLS", "BOSS_SPEED_RATIO", "CURRENT_SPEED_RATIO",
        "WILD_SNAKE_SPEED_RATIO", "FLAME_SPEED_RATIO", "LASER_SPEED_RATIO",
        "LASER_LENGTH_CELLS", "LASER_SPAWN_INTERVAL_MS",
        "FIREBALL_MOVE_INTERVAL_MS", "SAFE_SPAWN_RADIUS_CELLS",
    }
    settings = {}
    main_path = os.path.join(BASE_DIR, "main.py")
    if os.path.exists(main_path):
        with open(main_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=main_path)
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
                if name in keys:
                    try:
                        settings[name] = ast.literal_eval(node.value)
                    except (ValueError, SyntaxError):
                        pass
    return settings


def collect_levels():
    """Embed full code/LV1..LV10/config.json objects directly so HTML uses exact JSON settings."""
    levels = []
    for lv in range(1, 11):
        p = os.path.join(BASE_DIR, "code", f"LV{lv}", "config.json")
        with open(p, "r", encoding="utf-8") as f:
            levels.append(json.load(f))
    return levels


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<title>SNAKE ODYSSEY — 10 Realms &amp; Boss Battle</title>
<style>
  * { box-sizing: border-box; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; }
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: #0B0E14; color: #F8FAFC;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, "PingFang TC", "Microsoft JhengHei", sans-serif;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    overflow: hidden;
    overscroll-behavior: none;
    touch-action: none;
  }
  #app {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    width: 100%; height: 100%; padding: 8px;
  }
  #hud {
    width: 100%; max-width: 608px; height: 42px;
    background: #161922; border-radius: 8px 8px 0 0;
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 14px; font-weight: 700; font-size: 14px;
    border: 1px solid #1E293B; border-bottom: none;
  }
  #hud-left { color: #FFD700; }
  #hud-center { color: #00FF66; }
  #hud-right { color: #FF6666; }
  #stage-wrap {
    position: relative;
    background: #0D0F14; padding: 4px;
    border: 1px solid #1E293B; border-radius: 0 0 8px 8px;
    box-shadow: 0 18px 48px rgba(0, 0, 0, 0.65);
  }
  canvas { display: block; background: #0A0A0A; image-rendering: pixelated; touch-action: none; }
  #hud-pause {
    background: #1E293B; color: #F8FAFC; border: 1px solid #334155;
    border-radius: 6px; padding: 4px 10px; font-size: 13px; font-weight: 700;
    cursor: pointer; margin-left: 8px;
  }
  #hud-pause:active { transform: scale(0.95); }
  .overlay {
    position: absolute; inset: 4px;
    background: rgba(11, 14, 20, 0.92);
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 20px; z-index: 10;
  }
  .hidden { display: none !important; }
  h1 { margin: 0 0 6px; font-size: 34px; color: #00FF66; letter-spacing: 2px; }
  .sub { color: #94A3B8; font-size: 13px; margin-bottom: 14px; font-weight: 600; }
  .eq { color: #38BDF8; font-size: 13px; margin-bottom: 16px; font-weight: 700; }
  .btn {
    width: 210px; padding: 10px 16px; margin: 5px 0;
    border: none; border-radius: 6px; cursor: pointer;
    color: #FFF; font-weight: 700; font-size: 14px; letter-spacing: 0.5px;
    transition: transform 0.08s ease, filter 0.12s ease;
  }
  .btn:hover { filter: brightness(1.15); transform: translateY(-1px); }
  .btn:active { transform: translateY(1px); }
  .btn-green { background: #16A34A; }
  .btn-blue { background: #2563EB; }
  .btn-slate { background: #475569; }
  .btn-cyan { background: #0891B2; }
  .btn-dark { background: #334155; }
  .shop-card {
    width: 92%; max-width: 440px; background: #161B26;
    border: 1px solid #263146; border-radius: 8px;
    padding: 12px 14px; margin: 6px 0;
    display: flex; align-items: center; justify-content: space-between; text-align: left;
  }
  .shop-card .title { font-weight: 700; font-size: 14px; }
  .shop-card .desc { color: #94A3B8; font-size: 12px; margin-top: 2px; }
  .shop-card .buy-btn {
    padding: 7px 14px; border: none; border-radius: 6px;
    font-weight: 700; cursor: pointer; color: #FFF; background: #2563EB;
  }
  .shop-card .buy-btn:disabled { background: #334155; color: #94A3B8; cursor: default; }
  .hint { margin-top: 12px; font-size: 12px; color: #64748B; }
</style>
</head>
<body>
<div id="app">
  <div id="hud">
    <div id="hud-left">MONEY: $0</div>
    <div id="hud-center">SNAKE ODYSSEY</div>
    <div id="hud-right">BEST: 0</div>
    <canvas id="boss-hearts-canvas" class="hidden" width="340" height="30" style="margin:0 auto;background:transparent;image-rendering:pixelated;max-width:85%;height:auto;"></canvas>
    <button id="hud-pause" class="hidden" onclick="togglePause()" aria-label="Pause">⏸</button>
  </div>
  <div id="stage-wrap">
    <canvas id="game" width="600" height="600"></canvas>

    <div id="screen-home" class="overlay">
      <h1>SNAKE ODYSSEY</h1>
      <div class="sub">10 REALMS &nbsp;|&nbsp; BOSS BATTLE</div>
      <div id="home-eq" class="eq">EQUIPPED: NONE</div>
      <button class="btn btn-green" onclick="startGame()">START</button>
      <button class="btn btn-blue" onclick="showShop()">SHOP</button>
      <button id="btn-test" class="btn btn-dark" onclick="toggleTestMode()">TEST MODE: OFF</button>
      <button class="btn btn-slate" onclick="toggleFullscreen()">FULLSCREEN (F11)</button>
      <div class="hint">方向鍵 / WASD / 手機滑動 控制方向 &nbsp;|&nbsp; 空白鍵 暫停 &nbsp;|&nbsp; Esc 回首頁</div>
    </div>

    <div id="screen-shop" class="overlay hidden">
      <h1 style="font-size:26px;color:#38BDF8;">ITEM SHOP</h1>
      <div class="sub">SINGLE-RUN ITEMS (AUTO-USED ON START)</div>
      <div id="shop-list" style="width:100%;display:flex;flex-direction:column;align-items:center;"></div>
      <button class="btn btn-slate" style="margin-top:12px;" onclick="showHome()">BACK</button>
    </div>

    <div id="screen-end" class="overlay hidden">
      <h1 id="end-title">GAME OVER</h1>
      <div id="end-sub" class="sub"></div>
      <div id="end-score" style="font-size:18px;font-weight:700;color:#FFD700;margin-bottom:14px;"></div>
      <button class="btn btn-green" onclick="startGame()">PLAY AGAIN</button>
      <button class="btn btn-slate" onclick="showHome()">HOME</button>
    </div>
  </div>
</div>

<script>
// Embedded FULL game_config.json, main.py QUICK SETTINGS & code/LV1..LV10/config.json (100% synced)
const GAME_CONFIG = __GAME_CONFIG_JSON__;
const MAIN_SETTINGS = __MAIN_SETTINGS_JSON__;
const RAW_LEVELS = __LEVELS_JSON__;
const ASSETS_RAW = __ASSETS_JSON__;

const LEVELS = RAW_LEVELS.map(d => {
  const info = d.stage_info || {};
  const bg = d.background || {};
  const sc = info.snake_colors || {};
  return {
    id: info.level_id,
    name: info.name,
    mechanic: info.mechanic || "CLASSIC",
    speed_multiplier: info.speed_multiplier || 1.0,
    target_score: info.target_score || 2,
    bg: bg.fallback_color || "#0A0A0A",
    grid: bg.grid_color || "#1F3322",
    flash: bg.flash_color || "#142416",
    flicker_ms: bg.flicker_ms || 0,
    hide_grid_on_flash: !!bg.hide_grid_on_flash,
    head: sc.head || "#00FF66",
    body: sc.body || "#00CC44",
    outline: sc.outline || "#008822",
    raw: d,
  };
});

const GAME_W = MAIN_SETTINGS.GAME_WIDTH ?? GAME_CONFIG.window.game_width ?? 600;
const GAME_H = MAIN_SETTINGS.GAME_HEIGHT ?? GAME_CONFIG.window.game_height ?? 600;
const CELL = MAIN_SETTINGS.SPACE_SIZE ?? GAME_CONFIG.window.space_size ?? 20;
const COLS = GAME_W / CELL, ROWS = GAME_H / CELL;
const BASE_SPEED = MAIN_SETTINGS.BASE_SPEED ?? GAME_CONFIG.gameplay.base_speed_ms ?? 120;
const MIN_SPEED = MAIN_SETTINGS.MIN_SPEED ?? GAME_CONFIG.gameplay.min_speed_ms ?? 40;
const POINTS_PER_LEVEL = MAIN_SETTINGS.POINTS_PER_LEVEL ?? GAME_CONFIG.gameplay.points_per_level ?? 1;
const LV9_POINTS_REQUIRED = MAIN_SETTINGS.LV9_POINTS_REQUIRED ?? 2;
const LV9_TRAIL_LENGTH = MAIN_SETTINGS.LV9_TRAIL_LENGTH ?? 3;
const LV9_MIN_STRAIGHT_STEPS = MAIN_SETTINGS.LV9_MIN_STRAIGHT_STEPS ?? 2;
const MONEY_PER_POINT = MAIN_SETTINGS.MONEY_PER_POINT ?? GAME_CONFIG.gameplay.money_per_point ?? 5;
const SAFE_DIST = MAIN_SETTINGS.SAFE_SPAWN_RADIUS_CELLS ?? GAME_CONFIG.gameplay.safe_spawn_radius_cells ?? 6;

const LV10_BOSS_CFG = (RAW_LEVELS[9] && RAW_LEVELS[9].dynamic_entities && RAW_LEVELS[9].dynamic_entities.boss) || {};
const FINAL_BOSS_HEARTS = MAIN_SETTINGS.FINAL_BOSS_HEARTS ?? LV10_BOSS_CFG.hearts ?? GAME_CONFIG.boss_defaults.hearts ?? 10;
const BOSS_DAMAGE = MAIN_SETTINGS.BOSS_DAMAGE ?? LV10_BOSS_CFG.damage_per_hit ?? GAME_CONFIG.boss_defaults.damage_per_hit ?? 20;
const BOSS_BONUS = MAIN_SETTINGS.BOSS_BONUS_MONEY ?? GAME_CONFIG.boss_defaults.bonus_money ?? 500;
const BOSS_INIT_CELLS = MAIN_SETTINGS.BOSS_INITIAL_SIZE_CELLS ?? LV10_BOSS_CFG.size_cells ?? 6;
const BOSS_SPEED_RATIO = MAIN_SETTINGS.BOSS_SPEED_RATIO ?? LV10_BOSS_CFG.speed_ratio ?? 0.3;
const CURRENT_SPEED_RATIO = MAIN_SETTINGS.CURRENT_SPEED_RATIO ?? 0.35;
const WILD_SNAKE_SPEED_RATIO = MAIN_SETTINGS.WILD_SNAKE_SPEED_RATIO ?? 0.6;
const FLAME_SPEED_RATIO = MAIN_SETTINGS.FLAME_SPEED_RATIO ?? 0.5;
const LASER_SPEED_RATIO = MAIN_SETTINGS.LASER_SPEED_RATIO ?? 0.5;
const LASER_LEN = MAIN_SETTINGS.LASER_LENGTH_CELLS ?? 4;
const LASER_SPAWN_MS = MAIN_SETTINGS.LASER_SPAWN_INTERVAL_MS ?? 2000;
const FIREBALL_INTERVAL_BASE = MAIN_SETTINGS.FIREBALL_MOVE_INTERVAL_MS ?? 1740;

const SHOP_ITEMS = GAME_CONFIG.shop_items || [];

// Load embedded base64 images
function loadImg(src) {
  if (!src) return null;
  const img = new Image();
  img.src = src;
  return img;
}
const IMG = {
  bgs: ASSETS_RAW.bgs.map(loadImg),
  bgsFlash: ASSETS_RAW.bgs_flash.map(loadImg),
  bgBossFinal: loadImg(ASSETS_RAW.bg_boss_final),
  bgBossFinalFlash: loadImg(ASSETS_RAW.bg_boss_final_flash),
  bossA: ASSETS_RAW.bossA.map(loadImg),
  bossAHurt: ASSETS_RAW.bossA_hurt.map(loadImg),
  bossB: ASSETS_RAW.bossB.map(loadImg),
  bossBHurt: ASSETS_RAW.bossB_hurt.map(loadImg),
  fireball: ASSETS_RAW.fireball.map(loadImg),
  flame: ASSETS_RAW.flame.map(loadImg),
  meteor: ASSETS_RAW.meteor.map(loadImg),
  current: ASSETS_RAW.current.map(loadImg),
  bossAHitboxes: ASSETS_RAW.bossA_hitboxes || [],
  bossBHitboxes: ASSETS_RAW.bossB_hitboxes || [],
};

// Persistent save data in localStorage
function loadSave() {
  try {
    const raw = localStorage.getItem("snake_odyssey_save_v1");
    if (raw) return JSON.parse(raw);
  } catch (e) {}
  return { money: 0, best: 0, items: { shield: false, half_growth: false, big_food: false } };
}
function writeSave() {
  try { localStorage.setItem("snake_odyssey_save_v1", JSON.stringify(saveData)); } catch (e) {}
}
let saveData = loadSave();

const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");
const hudLeft = document.getElementById("hud-left");
const hudCenter = document.getElementById("hud-center");
const hudRight = document.getElementById("hud-right");
const hudPause = document.getElementById("hud-pause");
const bossHeartsCanvas = document.getElementById("boss-hearts-canvas");
const bhCtx = bossHeartsCanvas.getContext("2d");

function drawPixelBossHearts(heartsLeft, totalHearts = FINAL_BOSS_HEARTS) {
  const px = 3, hw = 9 * px, hh = 8 * px, gap = 6;
  const tw = totalHearts * hw + (totalHearts - 1) * gap + 8;
  const th = hh + 6;
  if (bossHeartsCanvas.width !== tw || bossHeartsCanvas.height !== th) {
    bossHeartsCanvas.width = tw; bossHeartsCanvas.height = th;
  }
  bhCtx.clearRect(0, 0, tw, th);
  const bmp = [
    ".OO...OO.",
    "O##O.O##O",
    "O#H#O###O",
    "O#######O",
    ".O#####O.",
    "..O###O..",
    "...O#O...",
    "....O....",
  ];
  for (let i = 0; i < totalHearts; i++) {
    const alive = i < heartsLeft;
    const cOut = alive ? "#3B0712" : "#1C0408";
    const cFill = alive ? "#FF1E42" : "#4A0D18";
    const cHi = alive ? "#FF99AC" : "#641726";
    const hx = 4 + i * (hw + gap);
    for (let ry = 0; ry < bmp.length; ry++) {
      for (let rx = 0; rx < bmp[ry].length; rx++) {
        const ch = bmp[ry][rx];
        if (ch === ".") continue;
        bhCtx.fillStyle = ch === "O" ? cOut : (ch === "H" ? cHi : cFill);
        bhCtx.fillRect(hx + rx * px, 3 + ry * px, px, px);
      }
    }
  }
}

// Apply game_config.json CSS theme & UI texts dynamically
if (GAME_CONFIG.window) {
  document.title = GAME_CONFIG.window.title || document.title;
  document.body.style.background = GAME_CONFIG.window.bg_color || "#111318";
}
if (GAME_CONFIG.ui_texts) {
  const h1 = document.querySelector("#screen-home h1");
  const sub = document.querySelector("#screen-home .sub");
  if (h1 && GAME_CONFIG.ui_texts.home_title) h1.textContent = GAME_CONFIG.ui_texts.home_title;
  if (sub && GAME_CONFIG.ui_texts.home_subtitle) sub.textContent = GAME_CONFIG.ui_texts.home_subtitle;
}

// Responsive scaling for any window / phone / fullscreen size
function fitCanvas() {
  const aw = window.innerWidth - 16;
  const ah = window.innerHeight - 62;
  const exactCells = [20, 24, 25, 28, 30, 32, 35, 36, 40, 45, 48, 50];
  let best = 0;
  for (const c of exactCells) {
    if (COLS * c <= aw && ROWS * c <= ah) best = c;
  }
  const size = best > 0 ? (COLS * best) : Math.max(240, Math.floor(Math.min(aw, ah)));
  canvas.style.width = size + "px";
  canvas.style.height = size + "px";
  document.getElementById("hud").style.maxWidth = (size + 8) + "px";
}
window.addEventListener("resize", fitCanvas);
fitCanvas();

function toggleFullscreen() {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen?.().catch(() => {});
  } else {
    document.exitFullscreen?.().catch(() => {});
  }
}

// Game State
let testMode = false, running = false, paused = false;
let levelIdx = 0, score = 0, levelFoodsEaten = 0, tickCount = 0, growthCount = 0, invulnUntil = 0;
let direction = "right", dirQueue = [], snake = [], food = null;
let activeShield = false, activeHalf = false, activeBig = false;
let speedBoostUntil = 0, bannerText = "", bannerColor = "#FFF", bannerUntil = 0;

// Mechanics state
let obstacles = new Set(), grassCells = [], grassSway = 0;
let currentStreams = [], currentAccum = 0;
let clouds = [], lavaCells = new Set(), lavaPatterns = {}, lavaPhase = "IDLE", lavaWarnVis = false;
let wildSnakes = [], wildAccum = 0;
let portals = [], cyberLasers = [], laserAccum = 0;
let meteors = [], foodTrail = [], trailTouched = new Set(), foodDir = "right", foodDirSteps = 0;
let gateOpen = false, gateCell = null;
let flames = [], flameAccum = 0, flameSpeedMult = FLAME_SPEED_RATIO;
let bossActive = false, bossPos = [380, 60], bossHp = 0, bossHits = 0, bossCellsSize = BOSS_INIT_CELLS;
let bossEvolved = false, bossAccum = 0, bossSpeedMult = 1.0, bossHurtUntil = 0;
let fireballs = [], fireballInterval = FIREBALL_INTERVAL_BASE, beamFx = null;
let timers = [];

function clearTimers() { timers.forEach(id => clearTimeout(id)); timers = []; }
function addTimer(fn, ms) { const id = setTimeout(fn, ms); timers.push(id); return id; }
function keyOf(x, y) { return x + "," + y; }
function randInt(a, b) { return Math.floor(Math.random() * (b - a + 1)) + a; }
function choice(arr) { return arr[Math.floor(Math.random() * arr.length)]; }
function stepDir(x, y, d) {
  if (d === "up") return [x, y - CELL];
  if (d === "down") return [x, y + CELL];
  if (d === "left") return [x - CELL, y];
  return [x + CELL, y];
}
function showBanner(txt, col) { bannerText = txt; bannerColor = col; bannerUntil = performance.now() + 1400; }

// Screens
function showHome() {
  running = false; clearTimers();
  document.getElementById("screen-home").classList.remove("hidden");
  document.getElementById("screen-shop").classList.add("hidden");
  document.getElementById("screen-end").classList.add("hidden");
  const eq = [];
  if (saveData.items.shield) eq.push("SHIELD");
  if (saveData.items.half_growth) eq.push("HALF GROWTH");
  if (saveData.items.big_food) eq.push("BIG COIN 2X");
  document.getElementById("home-eq").textContent = "EQUIPPED: " + (eq.length ? eq.join(", ") : "NONE");
  const tb = document.getElementById("btn-test");
  tb.textContent = testMode ? "TEST MODE: ON" : "TEST MODE: OFF";
  tb.className = "btn " + (testMode ? "btn-cyan" : "btn-dark");
  bossHeartsCanvas.classList.add("hidden");
  hudPause.classList.add("hidden");
  hudLeft.classList.remove("hidden"); hudCenter.classList.remove("hidden"); hudRight.classList.remove("hidden");
  hudLeft.textContent = "MONEY: $" + saveData.money;
  hudCenter.textContent = "SNAKE ODYSSEY";
  hudRight.textContent = "BEST: " + saveData.best;
}
function toggleTestMode() { testMode = !testMode; showHome(); }
function showShop() {
  document.getElementById("screen-home").classList.add("hidden");
  document.getElementById("screen-shop").classList.remove("hidden");
  const list = document.getElementById("shop-list");
  list.innerHTML = "";
  for (const it of SHOP_ITEMS) {
    const owned = !!saveData.items[it.key];
    const card = document.createElement("div");
    card.className = "shop-card";
    card.innerHTML = `<div><div class="title" style="color:${it.accent}">${it.title} ($${it.cost})</div><div class="desc">${it.desc}</div></div>`;
    const b = document.createElement("button");
    b.className = "buy-btn";
    b.textContent = owned ? "EQUIPPED" : "BUY";
    b.disabled = owned || saveData.money < it.cost;
    b.onclick = () => {
      if (saveData.money >= it.cost && !saveData.items[it.key]) {
        saveData.money -= it.cost; saveData.items[it.key] = true; writeSave(); showShop();
      }
    };
    card.appendChild(b);
    list.appendChild(card);
  }
  bossHeartsCanvas.classList.add("hidden");
  hudPause.classList.add("hidden");
  hudLeft.classList.remove("hidden"); hudCenter.classList.remove("hidden"); hudRight.classList.remove("hidden");
  hudLeft.textContent = "MONEY: $" + saveData.money;
  hudCenter.textContent = "ITEM SHOP";
}

function getFoodCells(coord = food) {
  if (!coord) return [];
  if (!activeBig) return [coord];
  return [coord, [coord[0]+CELL, coord[1]], [coord[0], coord[1]+CELL], [coord[0]+CELL, coord[1]+CELL]];
}

function findSafeFood() {
  const maxC = activeBig ? COLS - 2 : COLS - 1;
  const maxR = activeBig ? ROWS - 2 : ROWS - 1;
  const occ = new Set(snake.map(s => keyOf(s[0], s[1])));
  obstacles.forEach(k => occ.add(k));
  for (let i = 0; i < 200; i++) {
    const fx = randInt(1, maxC - 1) * CELL, fy = randInt(1, maxR - 1) * CELL;
    const cells = getFoodCells([fx, fy]);
    if (cells.every(c => !occ.has(keyOf(c[0], c[1])))) return [fx, fy];
  }
  return [10 * CELL, 10 * CELL];
}

function resetMechanics() {
  clearTimers();
  obstacles.clear(); grassCells = []; currentStreams = []; currentAccum = 0;
  clouds = []; lavaCells.clear(); lavaPatterns = {}; lavaPhase = "IDLE";
  wildSnakes = []; wildAccum = 0; portals = []; cyberLasers = []; laserAccum = 0;
  meteors = []; foodTrail = []; trailTouched.clear(); gateOpen = false; gateCell = null;
  flames = []; flameAccum = 0; flameSpeedMult = FLAME_SPEED_RATIO;
  bossActive = false; bossEvolved = false; bossHits = 0; bossCellsSize = BOSS_INIT_CELLS;
  bossAccum = 0; bossSpeedMult = 1.0; bossHurtUntil = 0;
  fireballs = []; fireballInterval = FIREBALL_INTERVAL_BASE; beamFx = null;
}

function spawnObstacles(lv) {
  const [hx, hy] = snake[0];
  const num = lv === 6 ? 10 : Math.min(6, 2 + (lv - 4));
  let created = 0, tries = 0;
  while (created < num && tries < 180) {
    tries++;
    const gx = randInt(3, COLS - 4) * CELL, gy = randInt(3, ROWS - 4) * CELL;
    if ((Math.abs(gx - hx) + Math.abs(gy - hy)) / CELL < SAFE_DIST) continue;
    obstacles.add(keyOf(gx, gy));
    created++;
  }
}

function setupLevel(idx) {
  levelIdx = idx;
  levelFoodsEaten = 0;
  resetMechanics();
  if (idx === 8) {
    foodDir = choice(["up","down","left","right"]);
    foodDirSteps = 0;
  }
  if (idx >= 5 && idx <= 8) spawnObstacles(idx);
  if (idx === 1) {
    // LV2 Swaying grass
    const refreshGrass = () => {
      if (!running || levelIdx !== 1) return;
      grassCells = [];
      for (let i = 0; i < 5; i++) {
        const bw = choice([2,3,4]), bh = choice([2,3]);
        const gx = randInt(1, COLS - bw - 1) * CELL, gy = randInt(1, ROWS - bh - 1) * CELL;
        for (let dx = 0; dx < bw; dx++) for (let dy = 0; dy < bh; dy++) grassCells.push([gx + dx*CELL, gy + dy*CELL]);
      }
      addTimer(refreshGrass, 3000);
    };
    refreshGrass();
  } else if (idx === 2) {
    // LV3 Moving 4x2 ocean currents (independent steady timer -> player boost does NOT speed up currents!)
    const [hx, hy] = snake[0];
    for (let i = 0; i < 3; i++) {
      let gx = randInt(1, COLS - 5) * CELL, gy = randInt(1, ROWS - 3) * CELL;
      for (let t = 0; t < 40; t++) {
        const cx = randInt(1, COLS - 5) * CELL, cy = randInt(1, ROWS - 3) * CELL;
        if ((Math.abs(cx - hx) + Math.abs(cy - hy)) / CELL >= SAFE_DIST) { gx = cx; gy = cy; break; }
      }
      const [dx, dy] = choice([[1,0],[-1,0],[0,1],[0,-1]]);
      currentStreams.push({ x: gx, y: gy, w: 4, h: 2, dx, dy, steps: randInt(5, 11) });
    }
    const baseLvSpd = Math.max(MIN_SPEED, Math.floor(BASE_SPEED * Math.pow(0.9, 2)));
    const curStepMs = Math.max(40, Math.round(baseLvSpd / CURRENT_SPEED_RATIO));
    const curMoveLoop = () => {
      if (!running || levelIdx !== 2) return;
      if (!paused) {
        for (const st of currentStreams) {
          if (st.steps <= 0) { [st.dx, st.dy] = choice([[1,0],[-1,0],[0,1],[0,-1]]); st.steps = randInt(5, 11); }
          let nx = st.x + st.dx * CELL, ny = st.y + st.dy * CELL;
          const mx = GAME_W - st.w * CELL, my = GAME_H - st.h * CELL;
          if (nx < 0 || nx > mx) { st.dx = -st.dx; nx = Math.max(0, Math.min(mx, st.x + st.dx * CELL)); }
          if (ny < 0 || ny > my) { st.dy = -st.dy; ny = Math.max(0, Math.min(my, st.y + st.dy * CELL)); }
          st.x = nx; st.y = ny; st.steps--;
        }
      }
      addTimer(curMoveLoop, curStepMs);
    };
    addTimer(curMoveLoop, curStepMs);
  } else if (idx === 3) {
    // LV4 Clouds: 2 inside canvas immediately, 2 from edges
    const spawnCloud = (inCanvas) => {
      if (!running || levelIdx !== 3) return;
      const w = randInt(130, 175), h = randInt(48, 62), dir = choice([1, -1]);
      const x = inCanvas ? randInt(20, GAME_W - w - 20) : (dir > 0 ? -w - 20 : GAME_W + 20);
      clouds.push({ x, y: randInt(40, GAME_H - 100), w, h, spd: choice([1.3, 2.5, 4.0]) * dir });
    };
    spawnCloud(true); spawnCloud(true);
    addTimer(() => spawnCloud(false), 1800);
    addTimer(() => spawnCloud(false), 3600);
  } else if (idx === 4) {
    // LV5 Minecraft pixel lava + 2 flame creatures
    startLavaCycle();
    spawnOneFlame(); spawnOneFlame();
  } else if (idx === 5) {
    // LV6 Two wild jungle snakes
    const pals = [["#FF3366","#F97316","#9A3412"], ["#A855F7","#C084FC","#581C87"]];
    for (const pal of pals) {
      const [hx, hy] = snake[0];
      let wx = 12 * CELL, wy = 12 * CELL;
      for (let t = 0; t < 100; t++) {
        const cx = randInt(5, COLS - 6) * CELL, cy = randInt(5, ROWS - 6) * CELL;
        if ((Math.abs(cx - hx) + Math.abs(cy - hy)) / CELL >= SAFE_DIST) { wx = cx; wy = cy; break; }
      }
      wildSnakes.push({ body: [0,1,2,3,4].map(i => [wx - i*CELL, wy]), dir: "right", pal });
    }
  } else if (idx === 6) {
    // LV7 Portals + Cyberpunk straight-line lasers (~2/sec)
    for (let i = 0; i < 3; i++) {
      portals.push([
        [randInt(3, COLS - 4) * CELL, randInt(3, ROWS - 4) * CELL],
        [randInt(3, COLS - 4) * CELL, randInt(3, ROWS - 4) * CELL],
      ]);
    }
    const laserLoop = () => {
      if (!running || levelIdx !== 6) return;
      spawnCyberLaser();
      addTimer(laserLoop, LASER_SPAWN_MS);
    };
    laserLoop();
  } else if (idx === 7) {
    // LV8 Immediate rotating meteors
    spawnMeteor();
    addTimer(() => { if (running && levelIdx === 7) spawnMeteor(); }, 1500);
    addTimer(() => { if (running && levelIdx === 7) spawnMeteor(); }, 3000);
    addTimer(() => { if (running && levelIdx === 7) spawnMeteor(); }, 4600);
  } else if (idx === 9) {
    // LV10 Boss Fight (upper-right spawn; LV10 initial flame speed halved to 0.25x)
    flameSpeedMult = FLAME_SPEED_RATIO * 0.5;
    bossActive = true;
    bossHp = FINAL_BOSS_HEARTS * BOSS_DAMAGE;
    bossPos = [randInt(19, 22) * CELL, randInt(2, 5) * CELL];
  }
  food = findSafeFood();
}

function startLavaCycle() {
  if (!running || (levelIdx !== 4 && levelIdx !== 9)) return;
  lavaCells.clear(); lavaPatterns = {}; lavaPhase = "WARN"; lavaWarnVis = true;
  const pal = ["#991B1B","#B91C1C","#DC2626","#EA580C","#F97316","#FACC15","#FEF08A"];
  const [hx, hy] = snake[0];
  for (let f = 0; f < 4; f++) {
    let cx = randInt(2, COLS - 3) * CELL, cy = randInt(2, ROWS - 3) * CELL;
    let [dx, dy] = choice([[CELL,0],[-CELL,0],[0,CELL],[0,-CELL]]);
    const pts = [[cx, cy]];
    for (let k = 0; k < randInt(3, 5); k++) {
      if (Math.random() < 0.4) [dx, dy] = choice([[CELL,0],[-CELL,0],[0,CELL],[0,-CELL]]);
      const nx = cx + dx, ny = cy + dy;
      if (nx >= 2*CELL && nx < GAME_W - 2*CELL && ny >= 2*CELL && ny < GAME_H - 2*CELL) {
        pts.push([nx, ny]); cx = nx; cy = ny;
      }
    }
    if (pts.every(p => (Math.abs(p[0] - hx) + Math.abs(p[1] - hy)) / CELL >= 4)) {
      for (const p of pts) {
        const k = keyOf(p[0], p[1]);
        lavaCells.add(k);
        lavaPatterns[k] = Array.from({ length: 16 }, () => choice(pal));
      }
    }
  }
  let step = 0;
  const blink = () => {
    if (!running || (levelIdx !== 4 && levelIdx !== 9)) return;
    if (step >= 8) {
      lavaPhase = "ACTIVE";
      addTimer(() => {
        if (!running || (levelIdx !== 4 && levelIdx !== 9)) return;
        lavaCells.clear(); lavaPhase = "IDLE";
        addTimer(startLavaCycle, 1500);
      }, 2800);
      return;
    }
    lavaWarnVis = !lavaWarnVis; step++;
    addTimer(blink, Math.max(60, 260 - step * 25));
  };
  blink();
}

function spawnOneFlame() {
  const [hx, hy] = snake[0];
  for (let t = 0; t < 80; t++) {
    const fx = randInt(2, COLS - 4) * CELL, fy = randInt(2, ROWS - 4) * CELL;
    if ((Math.abs(fx - hx) + Math.abs(fy - hy)) / CELL >= SAFE_DIST) {
      const [vx, vy] = choice([[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]]);
      flames.push({ x: fx, y: fy, vx, vy, steps: randInt(6, 12) });
      return;
    }
  }
}

function spawnOneFireball() {
  if (fireballs.length >= 10) return;
  const [hx, hy] = snake[0];
  let fx = CELL, fy = 2 * CELL;
  for (let t = 0; t < 60; t++) {
    const cx = randInt(1, COLS - 3) * CELL, cy = randInt(2, ROWS - 3) * CELL;
    if ((Math.abs(cx - hx) + Math.abs(cy - hy)) / CELL >= SAFE_DIST) { fx = cx; fy = cy; break; }
  }
  const [vx, vy] = choice([[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]]);
  const wasEmpty = fireballs.length === 0;
  fireballs.push({ x: fx, y: fy, vx, vy, steps: randInt(6, 14) });
  if (wasEmpty) {
    const fbLoop = () => {
      if (!running || !bossActive) return;
      for (const fb of fireballs) {
        if (fb.steps <= 0) { [fb.vx, fb.vy] = choice([[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]]); fb.steps = randInt(6, 14); }
        let nx = fb.x + fb.vx * CELL, ny = fb.y + fb.vy * CELL;
        if (nx < 0 || nx > GAME_W - 2*CELL) { fb.vx = -fb.vx; nx = Math.max(0, Math.min(GAME_W - 2*CELL, fb.x + fb.vx * CELL)); }
        if (ny < CELL || ny > GAME_H - 2*CELL) { fb.vy = -fb.vy; ny = Math.max(CELL, Math.min(GAME_H - 2*CELL, fb.y + fb.vy * CELL)); }
        fb.x = nx; fb.y = ny; fb.steps--;
      }
      addTimer(fbLoop, fireballInterval);
    };
    addTimer(fbLoop, fireballInterval);
  }
}

function spawnMeteor(delayMs = 0) {
  const [hx, hy] = snake[0];
  let row = randInt(1, ROWS - 3);
  for (let t = 0; t < 30; t++) {
    const r = randInt(1, ROWS - 3);
    if ((hx + Math.abs(r * CELL - hy)) / CELL >= SAFE_DIST && Math.abs(r - hy / CELL) >= 2) { row = r; break; }
  }
  const spd = bossActive ? (bossHits >= 10 ? 1 : (bossHits >= 6 ? 2 : 3)) : 3;
  meteors.push({ x: -2 * CELL, y: row * CELL, moveEvery: spd, readyAt: performance.now() + delayMs });
}

function spawnCyberLaser() {
  const [hx, hy] = snake[0];
  const side = choice(["left", "right", "top", "bottom"]);
  const colors = choice([["#00FFFF","#E0FFFF"], ["#FF00FF","#FCE7F3"], ["#A855F7","#F3E8FF"], ["#F43F5E","#FFE4E6"]]);
  for (let t = 0; t < 25; t++) {
    let x, y, dx, dy;
    if (side === "left") { x = -CELL; y = randInt(1, ROWS - 2) * CELL; dx = 1; dy = 0; }
    else if (side === "right") { x = GAME_W; y = randInt(1, ROWS - 2) * CELL; dx = -1; dy = 0; }
    else if (side === "top") { x = randInt(1, COLS - 2) * CELL; y = -CELL; dx = 0; dy = 1; }
    else { x = randInt(1, COLS - 2) * CELL; y = GAME_H; dx = 0; dy = -1; }
    if ((Math.abs(x - hx) + Math.abs(y - hy)) / CELL >= SAFE_DIST) {
      cyberLasers.push({ x, y, dx, dy, colors });
      return;
    }
  }
}

function bossCollidesSeg(sx, sy) {
  const szPx = bossCellsSize * CELL;
  const x1 = sx + 2, y1 = sy + 2, x2 = sx + 18, y2 = sy + 18;
  const [bx, by] = bossPos;
  if (x2 <= bx || x1 >= bx + szPx || y2 <= by || y1 >= by + szPx) return false;
  const seq = [0, 1, 2, 3, 2, 1];
  const fIdx = seq[Math.floor(performance.now() / 250) % seq.length];
  const masks = bossEvolved ? IMG.bossBHitboxes : IMG.bossAHitboxes;
  const mask = masks[fIdx];
  if (!mask || !mask.rows) return true;
  const mw = mask.width || 160, mh = mask.height || 160;
  const my1 = Math.max(0, Math.floor((y1 - by) * mh / szPx));
  const my2 = Math.min(mh, Math.floor((y2 - by) * mh / szPx) + 1);
  const mx1 = Math.max(0, Math.floor((x1 - bx) * mw / szPx));
  const mx2 = Math.min(mw, Math.floor((x2 - bx) * mw / szPx) + 1);
  for (let ry = my1; ry < my2; ry++) {
    for (const [a, b] of mask.rows[ry]) {
      if (b > mx1 && a < mx2) return true;
    }
  }
  return false;
}

function isFatal(head) {
  const [hx, hy] = head;
  if (hx < 0 || hx >= GAME_W || hy < 0 || hy >= GAME_H) return true;
  const all = [head, ...snake];
  for (const s of all) {
    const k = keyOf(s[0], s[1]);
    if (obstacles.has(k)) return true;
    if (lavaPhase === "ACTIVE" && lavaCells.has(k)) return true;
  }
  for (const m of meteors) {
    if (performance.now() < m.readyAt) continue;
    for (const s of all) {
      if (s[0] >= m.x && s[0] < m.x + 2*CELL && s[1] >= m.y && s[1] < m.y + 2*CELL) return true;
    }
  }
  for (const fc of flames) {
    for (const s of all) {
      if (s[0] >= fc.x && s[0] < fc.x + 2*CELL && s[1] >= fc.y && s[1] < fc.y + 2*CELL) return true;
    }
  }
  for (const ws of wildSnakes) {
    const wset = new Set(ws.body.map(b => keyOf(b[0], b[1])));
    if (all.some(s => wset.has(keyOf(s[0], s[1])))) return true;
  }
  for (const lz of cyberLasers) {
    for (let k = 0; k < LASER_LEN; k++) {
      const lx = lz.x - k * lz.dx * CELL, ly = lz.y - k * lz.dy * CELL;
      if (all.some(s => s[0] === lx && s[1] === ly)) return true;
    }
  }
  if (bossActive) {
    if (all.some(s => bossCollidesSeg(s[0], s[1]))) return true;
    for (const fb of fireballs) {
      if (all.some(s => s[0] >= fb.x && s[0] < fb.x + 2*CELL && s[1] >= fb.y && s[1] < fb.y + 2*CELL)) return true;
    }
  }
  for (let i = 0; i < snake.length - 1; i++) {
    if (snake[i][0] === hx && snake[i][1] === hy) return true;
  }
  return false;
}

function isInvuln() {
  return performance.now() < invulnUntil;
}

function steerInsideBounds(curPos) {
  const [cx, cy] = curPos;
  const opp = { left:"right", right:"left", up:"down", down:"up" };
  const nonOpp = ["up","down","left","right"].filter(d => d !== opp[direction]);
  const ordered = nonOpp.concat([opp[direction] || "right"]);
  let bestDir = null, bestNxt = null, bestScore = -1e9;
  for (const d of ordered) {
    const nxt = stepDir(cx, cy, d);
    if (nxt[0] < 0 || nxt[0] >= GAME_W || nxt[1] < 0 || nxt[1] >= GAME_H) continue;
    const wm = Math.min(nxt[0], GAME_W - CELL - nxt[0], nxt[1], GAME_H - CELL - nxt[1]);
    const sc = wm + (d === opp[direction] ? -50 : 0);
    if (sc > bestScore) { bestScore = sc; bestDir = d; bestNxt = nxt; }
  }
  if (bestDir && bestNxt) {
    direction = bestDir;
    return bestNxt;
  }
  return curPos;
}

function triggerShield(attemptedHead) {
  if (!testMode) activeShield = false;
  invulnUntil = performance.now() + 1000;
  dirQueue = [];
  showBanner("SHIELD! 1s PHASE", "#00FFFF");
  if (attemptedHead[0] < 0 || attemptedHead[0] >= GAME_W || attemptedHead[1] < 0 || attemptedHead[1] >= GAME_H) {
    return steerInsideBounds(snake[0]);
  }
  return attemptedHead;
}

function moveDreamFood() {
  if (!food) return;
  const [fx, fy] = food;
  const maxX = activeBig ? GAME_W - 2 * CELL : GAME_W - CELL;
  const maxY = activeBig ? GAME_H - 2 * CELL : GAME_H - CELL;
  const opp = { left:"right", right:"left", up:"down", down:"up" };
  const perp = {
    left: ["up","down"], right: ["up","down"],
    up: ["left","right"], down: ["left","right"],
  };
  const trailSet = new Set(foodTrail.map(t => keyOf(t[0], t[1])));
  const isValid = (d) => {
    const [nx, ny] = stepDir(fx, fy, d);
    return nx >= CELL && nx < maxX && ny >= CELL && ny < maxY && !obstacles.has(keyOf(nx, ny)) && !trailSet.has(keyOf(nx, ny));
  };

  // At least LV9_MIN_STRAIGHT_STEPS (2) consecutive moves in same direction before turning
  const turns = (perp[foodDir] || ["up","down"]).slice().sort(() => Math.random() - 0.5);
  let candidates;
  if (foodDirSteps < LV9_MIN_STRAIGHT_STEPS) {
    candidates = [foodDir, ...turns];
  } else {
    candidates = Math.random() < 0.55 ? [foodDir, ...turns] : [...turns, foodDir];
  }

  for (const d of candidates) {
    if (d === opp[foodDir]) continue;
    if (!isValid(d)) continue;
    const [nx, ny] = stepDir(fx, fy, d);
    foodTrail.push([fx, fy]);
    while (foodTrail.length > LV9_TRAIL_LENGTH) {
      const removed = foodTrail.shift();
      trailTouched.delete(keyOf(removed[0], removed[1]));
    }
    food = [nx, ny];
    if (d === foodDir) { foodDirSteps++; } else { foodDir = d; foodDirSteps = 1; }
    return;
  }

  // Fallback if boxed in
  for (const d of ["up","down","left","right"]) {
    const [nx, ny] = stepDir(fx, fy, d);
    if (nx >= 0 && nx < maxX && ny >= 0 && ny < maxY && !obstacles.has(keyOf(nx, ny))) {
      foodTrail.push([fx, fy]);
      while (foodTrail.length > LV9_TRAIL_LENGTH) {
        const removed = foodTrail.shift();
        trailTouched.delete(keyOf(removed[0], removed[1]));
      }
      food = [nx, ny];
      if (d === foodDir) { foodDirSteps++; } else { foodDir = d; foodDirSteps = 1; }
      return;
    }
  }
}

function onBossDamaged() {
  bossHits++;
  bossHurtUntil = performance.now() + 200;
  const h = bossHits;
  if (h === 1) { spawnOneFlame(); spawnOneFlame(); }
  else if (h === 2) { spawnOneFlame(); }
  else if (h === 3) { spawnOneFireball(); }
  else if (h === 4) { spawnOneFireball(); spawnOneFlame(); }
  else if (h === 5) { spawnOneFlame(); }
  else if (h === 6) {
    bossEvolved = true; bossCellsSize = BOSS_INIT_CELLS + 1;
    flameSpeedMult *= 1.35; fireballInterval = Math.max(900, Math.round(fireballInterval / 1.35));
    spawnMeteor(100); spawnMeteor(1100);
    showBanner("DEMON AWAKENED!", "#FF0055");
  } else if (h === 7) { spawnMeteor(); spawnOneFireball(); spawnOneFlame(); }
  else if (h === 8) { startLavaCycle(); }
  else if (h === 9) {
    spawnMeteor(); spawnOneFlame(); spawnOneFireball();
    bossCellsSize = BOSS_INIT_CELLS + 2;
    bossSpeedMult *= 1.5; flameSpeedMult *= 1.5;
    fireballInterval = Math.max(600, Math.round(fireballInterval / 1.5));
    meteors.forEach(m => m.moveEvery = Math.max(1, Math.round(m.moveEvery / 1.5)));
    showBanner("FINAL FORM! +50% SPD", "#FF0033");
  }
}

function effectiveSpeed() {
  let sp = Math.max(MIN_SPEED, Math.floor(BASE_SPEED * Math.pow(0.9, levelIdx)));
  if (performance.now() < speedBoostUntil) sp = Math.floor(sp / 2);
  return Math.max(20, sp);
}

function endGame(victory) {
  running = false; clearTimers();
  const earned = score * MONEY_PER_POINT + (victory ? BOSS_BONUS : 0);
  saveData.money += earned;
  if (score > saveData.best) saveData.best = score;
  writeSave();
  document.getElementById("end-title").textContent = victory ? "HERO SLAYER!" : "GAME OVER";
  document.getElementById("end-title").style.color = victory ? "#FACC15" : "#F87171";
  document.getElementById("end-sub").textContent = victory ? "DEMON LORD DEFEATED!" : `REACHED LV.${levelIdx + 1} ${LEVELS[levelIdx].name}`;
  document.getElementById("end-score").textContent = `SCORE: ${score}  |  EARNED: +$${earned}`;
  document.getElementById("screen-end").classList.remove("hidden");
}

function gameTick() {
  if (!running || paused) return;
  tickCount++;

  // LV5/LV10 flames
  if ((levelIdx === 4 || levelIdx === 9) && flames.length) {
    flameAccum += flameSpeedMult;
    while (flameAccum >= 1) {
      flameAccum -= 1;
      for (const fc of flames) {
        if (fc.steps <= 0) { [fc.vx, fc.vy] = choice([[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]]); fc.steps = randInt(6, 12); }
        let nx = fc.x + fc.vx * CELL, ny = fc.y + fc.vy * CELL;
        if (nx < 0 || nx > GAME_W - 2*CELL) { fc.vx = -fc.vx; nx = Math.max(0, Math.min(GAME_W - 2*CELL, fc.x + fc.vx * CELL)); }
        if (ny < 0 || ny > GAME_H - 2*CELL) { fc.vy = -fc.vy; ny = Math.max(0, Math.min(GAME_H - 2*CELL, fc.y + fc.vy * CELL)); }
        fc.x = nx; fc.y = ny; fc.steps--;
      }
    }
  }
  // LV6 two wild snakes (0.6x)
  if (levelIdx === 5 && wildSnakes.length) {
    wildAccum += WILD_SNAKE_SPEED_RATIO;
    while (wildAccum >= 1) {
      wildAccum -= 1;
      const opp = { left:"right", right:"left", up:"down", down:"up" };
      for (const ws of wildSnakes) {
        const dirs = ["up","down","left","right"].sort(() => Math.random() - 0.5);
        if (Math.random() < 0.65) { dirs.splice(dirs.indexOf(ws.dir), 1); dirs.unshift(ws.dir); }
        let moved = false;
        for (const d of dirs) {
          if (d === opp[ws.dir]) continue;
          const [nx, ny] = stepDir(ws.body[0][0], ws.body[0][1], d);
          if (nx >= 0 && nx < GAME_W && ny >= 0 && ny < GAME_H && !obstacles.has(keyOf(nx, ny))) {
            ws.dir = d; ws.body.unshift([nx, ny]); ws.body.pop(); moved = true; break;
          }
        }
        if (!moved) ws.body.reverse();
      }
    }
  }
  // LV7 cyber lasers (0.5x)
  if (levelIdx === 6 && cyberLasers.length) {
    laserAccum += LASER_SPEED_RATIO;
    while (laserAccum >= 1) {
      laserAccum -= 1;
      cyberLasers = cyberLasers.filter(lz => {
        lz.x += lz.dx * CELL; lz.y += lz.dy * CELL;
        const m = LASER_LEN * CELL;
        return lz.x >= -m && lz.x <= GAME_W + m && lz.y >= -m && lz.y <= GAME_H + m;
      });
    }
  }
  // Meteors
  const now = performance.now();
  for (const m of meteors) {
    if (now < m.readyAt) continue;
    if (tickCount % m.moveEvery === 0) {
      m.x += CELL;
      if (m.x >= GAME_W) { m.x = -2 * CELL; m.y = randInt(1, ROWS - 3) * CELL; m.readyAt = now + randInt(800, 2600); }
    }
  }
  // LV10 Boss tracking player head (0.3x * mult)
  if (bossActive) {
    bossAccum += BOSS_SPEED_RATIO * bossSpeedMult;
    while (bossAccum >= 1) {
      bossAccum -= 1;
      const szPx = bossCellsSize * CELL;
      const dx = (snake[0][0] + CELL/2) - (bossPos[0] + szPx/2);
      const dy = (snake[0][1] + CELL/2) - (bossPos[1] + szPx/2);
      const sx = dx > 0 ? CELL : (dx < 0 ? -CELL : 0);
      const sy = dy > 0 ? CELL : (dy < 0 ? -CELL : 0);
      const cands = Math.abs(dx) >= Math.abs(dy) ? [[bossPos[0]+sx, bossPos[1]], [bossPos[0], bossPos[1]+sy]] : [[bossPos[0], bossPos[1]+sy], [bossPos[0]+sx, bossPos[1]]];
      for (const [nx, ny] of cands) {
        if (nx >= 0 && nx <= GAME_W - szPx && ny >= 0 && ny <= GAME_H - szPx) { bossPos = [nx, ny]; break; }
      }
    }
  }
  // LV9 moving starlight food
  if (levelIdx === 8 && food && tickCount % 4 === 0) {
    moveDreamFood();
  }

  if (dirQueue.length) direction = dirQueue.shift();
  let newHead = stepDir(snake[0][0], snake[0][1], direction);

  // LV7 Portals
  if (levelIdx === 6) {
    for (const [p1, p2] of portals) {
      if (newHead[0] === p1[0] && newHead[1] === p1[1]) { newHead = stepDir(p2[0], p2[1], direction); break; }
      if (newHead[0] === p2[0] && newHead[1] === p2[1]) { newHead = stepDir(p1[0], p1[1], direction); break; }
    }
  }

  // 1-second phase-through invulnerability: pass through all obstacles/creatures/boss/self, only auto-steer at canvas bounds
  if (isInvuln()) {
    if (newHead[0] < 0 || newHead[0] >= GAME_W || newHead[1] < 0 || newHead[1] >= GAME_H) {
      newHead = steerInsideBounds(snake[0]);
    }
  } else if (isFatal(newHead)) {
    if (activeShield) {
      newHead = triggerShield(newHead);
    } else {
      endGame(false); return;
    }
  }

  snake.unshift(newHead);

  // LV9 Gate entry
  if (gateOpen && gateCell && newHead[0] === gateCell[0] && newHead[1] === gateCell[1]) {
    snake = [[3*CELL, (ROWS-2)*CELL], [2*CELL, (ROWS-2)*CELL], [CELL, (ROWS-2)*CELL]];
    direction = "right"; dirQueue = [];
    setupLevel(9);
    addTimer(gameTick, effectiveSpeed());
    return;
  }

  // LV3 Ocean current 2x boost
  if (levelIdx === 2) {
    for (const st of currentStreams) {
      if (snake.some(s => s[0] >= st.x && s[0] < st.x + st.w*CELL && s[1] >= st.y && s[1] < st.y + st.h*CELL)) {
        speedBoostUntil = performance.now() + 1000;
      }
    }
  }

  // LV9 Starlight trail tracking (must touch all trail cells before eating food)
  if (levelIdx === 8 && foodTrail.length) {
    for (const tc of foodTrail) {
      if (getFoodCells(tc).some(c => c[0] === newHead[0] && c[1] === newHead[1])) {
        trailTouched.add(keyOf(tc[0], tc[1]));
      }
    }
  }

  // Food check
  const fCells = getFoodCells();
  if (food && fCells.some(c => c[0] === newHead[0] && c[1] === newHead[1])) {
    let canEat = true;
    if (levelIdx === 8 && foodTrail.length) {
      canEat = foodTrail.every(tc => trailTouched.has(keyOf(tc[0], tc[1])));
    }
    if (canEat) {
      score++; levelFoodsEaten++; growthCount++;
      if (bossActive) {
        beamFx = { x1: newHead[0]+10, y1: newHead[1]+10, x2: bossPos[0]+bossCellsSize*10, y2: bossPos[1]+bossCellsSize*10, until: performance.now()+220 };
        bossHp = Math.max(0, bossHp - BOSS_DAMAGE);
        if (bossHp <= 0) { updateHud(); endGame(true); return; }
        onBossDamaged();
        snake.pop();
      } else if (activeHalf && growthCount % 2 === 1) {
        snake.pop();
      }
      foodTrail = []; trailTouched.clear(); foodDirSteps = 0;
      food = findSafeFood();

      if (levelIdx === 8 && !gateOpen) {
        if (levelFoodsEaten >= LV9_POINTS_REQUIRED) {
          obstacles.clear(); food = null; gateOpen = true; gateCell = [(COLS-2)*CELL, (ROWS-2)*CELL];
          showBanner("ENTER THE GATE!", "#FACC15");
        } else {
          showBanner(`STARLIGHT ${levelFoodsEaten}/${LV9_POINTS_REQUIRED}!`, "#E879F9");
        }
      } else if (levelIdx < 8 && !gateOpen && levelFoodsEaten >= POINTS_PER_LEVEL) {
        setupLevel(levelIdx + 1);
      }
    } else {
      showBanner("FOLLOW TRAIL!", "#E879F9");
      moveDreamFood();
      snake.pop();
    }
  } else {
    snake.pop();
  }

  updateHud();
  addTimer(gameTick, effectiveSpeed());
}

function updateHud() {
  hudPause.classList.toggle("hidden", !running);
  hudPause.textContent = paused ? "▶" : "⏸";
  if (bossActive) {
    const h = Math.max(0, Math.min(FINAL_BOSS_HEARTS, Math.ceil(bossHp / BOSS_DAMAGE)));
    hudLeft.classList.add("hidden"); hudCenter.classList.add("hidden"); hudRight.classList.add("hidden");
    bossHeartsCanvas.classList.remove("hidden");
    drawPixelBossHearts(h, FINAL_BOSS_HEARTS);
  } else {
    bossHeartsCanvas.classList.add("hidden");
    hudLeft.classList.remove("hidden"); hudCenter.classList.remove("hidden"); hudRight.classList.remove("hidden");
    const lv = LEVELS[levelIdx];
    hudLeft.textContent = `SCORE: ${score}`;
    hudCenter.textContent = `LV.${lv.id}`;
    hudCenter.style.color = lv.head;
    hudRight.textContent = `BEST: ${Math.max(saveData.best, score)}`;
  }
}

function startGame() {
  document.getElementById("screen-home").classList.add("hidden");
  document.getElementById("screen-shop").classList.add("hidden");
  document.getElementById("screen-end").classList.add("hidden");
  activeShield = saveData.items.shield || testMode;
  activeHalf = saveData.items.half_growth;
  activeBig = saveData.items.big_food;
  if (saveData.items.shield || saveData.items.half_growth || saveData.items.big_food) {
    saveData.items = { shield: false, half_growth: false, big_food: false }; writeSave();
  }
  score = 0; tickCount = 0; growthCount = 0; invulnUntil = 0; speedBoostUntil = 0;
  direction = "right"; dirQueue = [];
  snake = [[3*CELL, (ROWS-2)*CELL], [2*CELL, (ROWS-2)*CELL], [CELL, (ROWS-2)*CELL]];
  running = true; paused = false;
  setupLevel(0); updateHud();
  addTimer(gameTick, effectiveSpeed());
}

// 60 FPS Render Loop (smooth clouds, grass sway, 1.5s GIF animations)
function render() {
  const now = performance.now();
  const lv = LEVELS[levelIdx] || LEVELS[0];
  ctx.fillStyle = lv.bg;
  ctx.fillRect(0, 0, GAME_W, GAME_H);

  // Background with JSON flicker_ms + hide_grid_on_flash
  const flashOn = lv.flicker_ms > 0 && (Math.floor(now / lv.flicker_ms) % 2 === 1);
  let bgImg;
  if (levelIdx === 9 && bossEvolved) {
    bgImg = (flashOn && IMG.bgBossFinalFlash?.complete) ? IMG.bgBossFinalFlash : IMG.bgBossFinal;
  } else {
    bgImg = (flashOn && IMG.bgsFlash[levelIdx]?.complete) ? IMG.bgsFlash[levelIdx] : IMG.bgs[levelIdx];
  }
  if (bgImg && bgImg.complete) ctx.drawImage(bgImg, 0, 0, GAME_W, GAME_H);

  // Grid + 1px inset border (respects JSON hide_grid_on_flash)
  if (!(flashOn && lv.hide_grid_on_flash)) {
    ctx.strokeStyle = lv.grid; ctx.lineWidth = 1;
    ctx.beginPath();
    for (let x = 0; x <= GAME_W; x += CELL) { ctx.moveTo(x, 0); ctx.lineTo(x, GAME_H); }
    for (let y = 0; y <= GAME_H; y += CELL) { ctx.moveTo(0, y); ctx.lineTo(GAME_W, y); }
    ctx.stroke();
    ctx.strokeRect(1, 1, GAME_W - 2, GAME_H - 2);
  }

  if (running) {
    // LV2 Swaying grass (\, |, /)
    if (levelIdx === 1) {
      const sway = [-3, 0, 3, 0][Math.floor(now / 340) % 4];
      for (const [gx, gy] of grassCells) {
        ctx.fillStyle = "rgba(21,128,61,0.45)"; ctx.fillRect(gx, gy, CELL, CELL);
        ctx.strokeStyle = "#4ADE80"; ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(gx+4, gy+18); ctx.lineTo(gx+4+sway, gy+5);
        ctx.moveTo(gx+10, gy+18); ctx.lineTo(gx+10+sway, gy+3);
        ctx.moveTo(gx+16, gy+18); ctx.lineTo(gx+16+sway, gy+6);
        ctx.stroke();
      }
    }
    // LV3 Ocean currents (4x2 half size + semi-transparent mask + border outline + proportional sprite)
    if (levelIdx === 2) {
      const cIdx = [0,1,2,1][Math.floor(now / 375) % 4];
      const cImg = IMG.current[cIdx];
      for (const st of currentStreams) {
        const sw = st.w * CELL, sh = st.h * CELL;
        ctx.fillStyle = "rgba(2, 132, 199, 0.34)";
        ctx.fillRect(st.x + 1, st.y + 1, sw - 2, sh - 2);
        ctx.strokeStyle = "#38BDF8"; ctx.lineWidth = 2;
        ctx.strokeRect(st.x + 1, st.y + 1, sw - 2, sh - 2);
        if (cImg && cImg.complete) ctx.drawImage(cImg, st.x + 2, st.y + 2, sw - 4, sh - 4);
      }
    }
    // Lava (Minecraft 4x4 pixel mosaic)
    if (lavaCells.size) {
      const sub = CELL / 4;
      for (const k of lavaCells) {
        const [lx, ly] = k.split(",").map(Number);
        const pat = lavaPatterns[k];
        if (lavaPhase === "WARN") {
          ctx.strokeStyle = lavaWarnVis ? "#FF3333" : "#7F1D1D";
          ctx.strokeRect(lx+1, ly+1, CELL-2, CELL-2);
          if (lavaWarnVis && pat) {
            for (let i = 0; i < 16; i += 3) {
              ctx.fillStyle = "#DC2626";
              ctx.fillRect(lx + (i%4)*sub, ly + Math.floor(i/4)*sub, sub, sub);
            }
          }
        } else if (lavaPhase === "ACTIVE" && pat) {
          for (let i = 0; i < 16; i++) {
            ctx.fillStyle = pat[i];
            ctx.fillRect(lx + (i%4)*sub, ly + Math.floor(i/4)*sub, sub, sub);
          }
        }
      }
    }
    // Portals (with A/B/C labels)
    if (levelIdx === 6) {
      const cols = ["#00FFFF","#FF00FF","#FFE600"];
      const labels = ["A","B","C"];
      portals.forEach(([p1, p2], idx) => {
        for (const [px, py] of [p1, p2]) {
          ctx.beginPath(); ctx.arc(px+10, py+10, 9, 0, Math.PI*2);
          ctx.fillStyle = "#09020D"; ctx.fill(); ctx.lineWidth = 3; ctx.strokeStyle = cols[idx]; ctx.stroke();
          ctx.fillStyle = "#FFFFFF"; ctx.font = "bold 10px sans-serif"; ctx.textAlign = "center";
          ctx.fillText(labels[idx], px+10, py+14); ctx.textAlign = "start";
        }
      });
      // Cyber Lasers
      for (const lz of cyberLasers) {
        ctx.fillStyle = lz.colors[0];
        ctx.strokeStyle = lz.colors[1]; ctx.lineWidth = 3;
        if (lz.dx !== 0) {
          const x0 = lz.dx > 0 ? lz.x : lz.x - (LASER_LEN-1)*CELL;
          ctx.fillRect(x0, lz.y+4, LASER_LEN*CELL, CELL-8);
          ctx.beginPath(); ctx.moveTo(x0+3, lz.y+10); ctx.lineTo(x0+LASER_LEN*CELL-3, lz.y+10); ctx.stroke();
        } else {
          const y0 = lz.dy > 0 ? lz.y : lz.y - (LASER_LEN-1)*CELL;
          ctx.fillRect(lz.x+4, y0, CELL-8, LASER_LEN*CELL);
          ctx.beginPath(); ctx.moveTo(lz.x+10, y0+3); ctx.lineTo(lz.x+10, y0+LASER_LEN*CELL-3); ctx.stroke();
        }
      }
    }
    // Obstacles
    for (const k of obstacles) {
      const [ox, oy] = k.split(",").map(Number);
      ctx.fillStyle = levelIdx === 6 ? "#1E0B36" : "#7F1D1D";
      ctx.strokeStyle = levelIdx === 6 ? "#00FFFF" : "#EF4444";
      ctx.lineWidth = 2;
      ctx.fillRect(ox+1, oy+1, CELL-2, CELL-2); ctx.strokeRect(ox+1, oy+1, CELL-2, CELL-2);
    }
    // Meteors (1.5s 1234 rotation)
    const mImg = IMG.meteor[Math.floor(now / 375) % 4];
    for (const m of meteors) {
      if (now < m.readyAt) continue;
      if (mImg && mImg.complete) ctx.drawImage(mImg, m.x, m.y, 2*CELL, 2*CELL);
    }
    // Flames (1.5s 1232 ping-pong)
    const fImg = IMG.flame[[0,1,2,1][Math.floor(now / 375) % 4]];
    for (const fc of flames) {
      if (fImg && fImg.complete) ctx.drawImage(fImg, fc.x, fc.y, 2*CELL, 2*CELL);
    }
    // Wild snakes
    for (const ws of wildSnakes) {
      ws.body.forEach(([wx, wy], i) => {
        ctx.fillStyle = i === 0 ? ws.pal[0] : (i % 2 ? ws.pal[1] : ws.pal[2]);
        ctx.beginPath(); ctx.arc(wx+10, wy+10, 8, 0, Math.PI*2); ctx.fill();
      });
    }
    // Fireballs (1.5s 123432 ping-pong)
    const fbImg = IMG.fireball[[0,1,2,3,2,1][Math.floor(now / 250) % 6]];
    for (const fb of fireballs) {
      if (fbImg && fbImg.complete) ctx.drawImage(fbImg, fb.x, fb.y, 2*CELL, 2*CELL);
    }
    // LV10 Boss (bossA for 1-5, bossB for evolved 6-10; 1.5s 123432 ping-pong + red hurt silhouette)
    if (bossActive) {
      const bIdx = [0,1,2,3,2,1][Math.floor(now / 250) % 6];
      const normArr = bossEvolved ? IMG.bossB : IMG.bossA;
      const hurtArr = bossEvolved ? IMG.bossBHurt : IMG.bossAHurt;
      const bImg = (now < bossHurtUntil && hurtArr[bIdx]?.complete) ? hurtArr[bIdx] : normArr[bIdx];
      if (bImg && bImg.complete) ctx.drawImage(bImg, bossPos[0], bossPos[1], bossCellsSize*CELL, bossCellsSize*CELL);
    }
    // Holy Beam FX
    if (beamFx && now < beamFx.until) {
      ctx.strokeStyle = "#FEF08A"; ctx.lineWidth = 7; ctx.beginPath();
      ctx.moveTo(beamFx.x1, beamFx.y1); ctx.lineTo(beamFx.x2, beamFx.y2); ctx.stroke();
      ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 3; ctx.stroke();
    }
    // LV9 Gate + pulsing arrow
    if (gateOpen && gateCell) {
      const [gx, gy] = gateCell;
      ctx.fillStyle = "#4C0519"; ctx.strokeStyle = "#FACC15"; ctx.lineWidth = 2;
      ctx.fillRect(gx+1, gy+1, CELL-2, CELL-2); ctx.strokeRect(gx+1, gy+1, CELL-2, CELL-2);
      const pulse = Math.floor(now / 220) % 2 ? -3 : 0;
      ctx.strokeStyle = "#FACC15"; ctx.lineWidth = 4;
      ctx.beginPath(); ctx.moveTo(gx-28+pulse, gy+10); ctx.lineTo(gx-9+pulse, gy+10); ctx.stroke();
      ctx.fillStyle = "#00FFFF"; ctx.beginPath();
      ctx.moveTo(gx-4+pulse, gy+10); ctx.lineTo(gx-14+pulse, gy+3); ctx.lineTo(gx-14+pulse, gy+17); ctx.closePath(); ctx.fill();
      ctx.fillStyle = "#FACC15"; ctx.font = "bold 10px sans-serif"; ctx.fillText("ENTER", gx-32, gy-4);
    }
    // LV9 Starlight food afterimage trail (matches Python ✓ / · markers)
    if (levelIdx === 8 && foodTrail.length) {
      const tSz = activeBig ? CELL * 2 : CELL;
      foodTrail.forEach(([tx, ty], i) => {
        const touched = trailTouched.has(keyOf(tx, ty));
        const pad = activeBig ? (i >= 3 ? 4 : 7) : (i >= 3 ? 2 : 4);
        ctx.fillStyle = touched ? "rgba(77, 124, 15, 0.72)" : "rgba(74, 4, 78, 0.65)";
        ctx.strokeStyle = touched ? "#A3E635" : "#E879F9";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.ellipse(tx + tSz/2, ty + tSz/2, tSz/2 - pad, tSz/2 - pad, 0, 0, Math.PI*2);
        ctx.fill(); ctx.stroke();
        ctx.fillStyle = touched ? "#FFFFFF" : "#F5D0FE";
        ctx.font = `bold ${activeBig ? 13 : 10}px sans-serif`;
        ctx.textAlign = "center";
        ctx.fillText(touched ? "✓" : "·", tx + tSz/2, ty + tSz/2 + 4);
        ctx.textAlign = "start";
      });
    }
    // Food (pure golden coin without black star)
    if (food) {
      const fSz = activeBig ? CELL * 2 : CELL;
      ctx.strokeStyle = "#FEF08A"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(food[0]+fSz/2, food[1]+fSz/2, fSz/2 + 2, 0, Math.PI*2); ctx.stroke();
      ctx.fillStyle = "#FACC15"; ctx.strokeStyle = "#FFFFFF";
      ctx.beginPath(); ctx.arc(food[0]+fSz/2, food[1]+fSz/2, fSz/2 - 1, 0, Math.PI*2); ctx.fill(); ctx.stroke();
    }
    // Player Snake (styled rounded segments + 1s phase-through translucent blink + shield aura)
    const phasing = isInvuln();
    ctx.save();
    if (phasing) {
      ctx.globalAlpha = (Math.floor(now / 70) % 2 === 0) ? 0.35 : 0.85;
    }
    snake.forEach(([sx, sy], i) => {
      if (phasing || activeShield) {
        ctx.strokeStyle = phasing && (Math.floor(now / 70) % 2 === 0) ? "#FFFFFF" : "#00FFFF";
        ctx.lineWidth = i === 0 ? 2 : 1;
        ctx.beginPath(); ctx.arc(sx + CELL/2, sy + CELL/2, CELL/2 + 2, 0, Math.PI*2); ctx.stroke();
      }
      ctx.fillStyle = i === 0 ? lv.head : lv.body;
      ctx.strokeStyle = lv.outline; ctx.lineWidth = 2;
      const r = i === 0 ? 5 : 4;
      ctx.beginPath(); ctx.roundRect(sx+1, sy+1, CELL-2, CELL-2, r); ctx.fill(); ctx.stroke();
      if (i === 0) {
        ctx.fillStyle = "#0F172A";
        const e1 = direction === "left" ? [sx+5, sy+6] : (direction === "right" ? [sx+14, sy+6] : (direction === "up" ? [sx+6, sy+5] : [sx+6, sy+14]));
        const e2 = direction === "left" ? [sx+5, sy+14] : (direction === "right" ? [sx+14, sy+14] : (direction === "up" ? [sx+14, sy+5] : [sx+14, sy+14]));
        ctx.beginPath(); ctx.arc(e1[0], e1[1], 2.2, 0, Math.PI*2); ctx.arc(e2[0], e2[1], 2.2, 0, Math.PI*2); ctx.fill();
      }
    });
    ctx.restore();
    // LV4 Clouds (foreground, solid white 3-puff shape matching code/LV4/logic.py)
    if (levelIdx === 3) {
      ctx.fillStyle = "#FFFFFF";
      for (const c of clouds) {
        if (!paused) {
          c.x += c.spd * 0.45;
          if ((c.spd > 0 && c.x > GAME_W + 30) || (c.spd < 0 && c.x < -c.w - 30)) {
            const d = choice([1, -1]); c.spd = choice([1.3,2.5,4.0]) * d;
            c.x = d > 0 ? -c.w - 20 : GAME_W + 20; c.y = randInt(40, GAME_H - 100);
          }
        }
        const drawOval = (x0, y0, x1, y1) => {
          ctx.beginPath();
          ctx.ellipse((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, 0, 0, Math.PI * 2);
          ctx.fill();
        };
        drawOval(c.x, c.y + 10, c.x + c.w * 0.55, c.y + c.h);
        drawOval(c.x + c.w * 0.25, c.y, c.x + c.w * 0.8, c.y + c.h - 4);
        drawOval(c.x + c.w * 0.48, c.y + 12, c.x + c.w, c.y + c.h);
      }
    }
    // Floating Banner / Pause
    if (now < bannerUntil) {
      ctx.fillStyle = bannerColor; ctx.font = "bold 22px sans-serif"; ctx.textAlign = "center";
      ctx.fillText(bannerText, GAME_W/2, 80); ctx.textAlign = "start";
    }
    if (paused) {
      ctx.fillStyle = "rgba(0,0,0,0.55)"; ctx.fillRect(0,0,GAME_W,GAME_H);
      ctx.fillStyle = "#FFF"; ctx.font = "bold 32px sans-serif"; ctx.textAlign = "center";
      ctx.fillText("PAUSED", GAME_W/2, GAME_H/2); ctx.textAlign = "start";
    }
  }
  requestAnimationFrame(render);
}

function queueDirection(nd) {
  if (!running || paused) return;
  const opp = { left:"right", right:"left", up:"down", down:"up" };
  const last = dirQueue.length ? dirQueue[dirQueue.length - 1] : direction;
  if (nd !== opp[last] && nd !== last && dirQueue.length < 2) dirQueue.push(nd);
}

function togglePause() {
  if (!running) return;
  paused = !paused;
  updateHud();
  if (!paused) addTimer(gameTick, effectiveSpeed());
}

// Keyboard controls
window.addEventListener("keydown", (e) => {
  const map = { ArrowUp:"up", ArrowDown:"down", ArrowLeft:"left", ArrowRight:"right", w:"up", s:"down", a:"left", d:"right", W:"up", S:"down", A:"left", D:"right" };
  if (map[e.key]) {
    e.preventDefault();
    queueDirection(map[e.key]);
  } else if (e.key === " ") {
    e.preventDefault();
    togglePause();
  } else if (e.key === "Escape") {
    showHome();
  } else if (e.key === "F11") {
    e.preventDefault(); toggleFullscreen();
  }
});

// Mobile Touch Swipe Controls (low-latency continuous swipe on phone/tablet)
let touchStartX = null, touchStartY = null;
const SWIPE_THRESHOLD = 22;
const stageWrap = document.getElementById("stage-wrap");
stageWrap.addEventListener("touchstart", (e) => {
  if (!running || paused || e.touches.length !== 1) return;
  touchStartX = e.touches[0].clientX;
  touchStartY = e.touches[0].clientY;
}, { passive: true });
stageWrap.addEventListener("touchmove", (e) => {
  if (!running || paused || touchStartX === null || e.touches.length !== 1) return;
  e.preventDefault();
  const dx = e.touches[0].clientX - touchStartX;
  const dy = e.touches[0].clientY - touchStartY;
  if (Math.abs(dx) < SWIPE_THRESHOLD && Math.abs(dy) < SWIPE_THRESHOLD) return;
  if (Math.abs(dx) > Math.abs(dy)) {
    queueDirection(dx > 0 ? "right" : "left");
  } else {
    queueDirection(dy > 0 ? "down" : "up");
  }
  touchStartX = e.touches[0].clientX;
  touchStartY = e.touches[0].clientY;
}, { passive: false });
stageWrap.addEventListener("touchend", () => {
  touchStartX = null;
  touchStartY = null;
}, { passive: true });

showHome();
requestAnimationFrame(render);
</script>
</body>
</html>
"""


def build_web_game():
    game_cfg = collect_game_config()
    main_settings = collect_main_quick_settings()
    levels = collect_levels()
    assets = collect_assets()
    html = HTML_TEMPLATE.replace("__GAME_CONFIG_JSON__", json.dumps(game_cfg, ensure_ascii=False))
    html = html.replace("__MAIN_SETTINGS_JSON__", json.dumps(main_settings, ensure_ascii=False))
    html = html.replace("__LEVELS_JSON__", json.dumps(levels, ensure_ascii=False))
    html = html.replace("__ASSETS_JSON__", json.dumps(assets, ensure_ascii=False))
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    with open(OUT_INDEX_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    size_kb = os.path.getsize(OUT_HTML) / 1024.0
    print(f"Built standalone HTML game: {OUT_HTML} & {OUT_INDEX_HTML} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    build_web_game()
