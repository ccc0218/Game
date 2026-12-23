import json
import math
import os
import tkinter as tk
from collections import deque
from tkinter import filedialog, messagebox, simpledialog
from PIL import Image, ImageFilter, ImageSequence

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_DIR = os.path.join(BASE_DIR, "Image")
DEFAULT_OUT_DIR = os.path.join(IMAGE_DIR, "Boss")

# Matching snake.py settings
SPACE_SIZE = 20          # 1 grid cell = 20x20 px (600x600 canvas = 30x30 grid)
DEFAULT_GRID_CELLS = 4   # 4x4 grid = 80x80 px (default Boss size)
CYCLE_DURATION_MS = 1500 # 固定 1.5 秒一個乒乓循環週期 (例如 123432 或 1232 皆為 1500ms)
LOW_RES_BASE = 32        # Pixel-art quantization canvas size

# GIF frame count & duration limits
MIN_FRAMES = 1
MAX_FRAMES = 6
MIN_FRAME_MS = 100          # 0.1s per frame
MAX_FRAME_MS = 1000         # 1.0s per frame
MAX_TOTAL_DURATION_SEC = 5.0

# Standard Chroma-Key Green Screen color: #00FF00 -> RGB(0, 255, 0)
CHROMA_GREEN = (0, 255, 0)
GREEN_DIST_THRESHOLD = 110.0


def is_green_screen_pixel(r: int, g: int, b: int) -> bool:
    """Detect chroma-key green (#00FF00) including JPEG/anti-aliasing tolerance."""
    dr = r - CHROMA_GREEN[0]
    dg = g - CHROMA_GREEN[1]
    db = b - CHROMA_GREEN[2]
    dist = math.sqrt(dr * dr + dg * dg + db * db)
    if dist <= GREEN_DIST_THRESHOLD:
        return True
    # Catch darker/lighter pure green-screen shades where green strongly dominates
    if g >= 135 and (g - max(r, b)) >= 65:
        return True
    return False


def remove_green_bg_protected(img: Image.Image) -> Image.Image:
    """
    Dual-protection green-screen (#00FF00) removal:
    1. Build binary solid mask (0 = green screen, 255 = solid character).
    2. 3x3 Morphological Closing (MaxFilter -> MinFilter) to seal outer contour gaps.
    3. Border-only BFS flood-fill from the 4 outer edges so enclosed interior pixels are preserved.
    4. Mild green-spill suppression on edge pixels to avoid green fringe.
    """
    rgba_src = img.convert("RGBA")
    w, h = rgba_src.size
    src_px = rgba_src.load()

    # Step 1: Build binary solid mask
    mask_img = Image.new("L", (w, h), 0)
    mask_px = mask_img.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = src_px[x, y]
            if a > 128 and not is_green_screen_pixel(r, g, b):
                mask_px[x, y] = 255

    # Step 2: Morphological Closing (3x3 dilation -> 3x3 erosion)
    closed_mask = mask_img.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    closed_px = closed_mask.load()

    # Step 3: Border-only BFS flood-fill on background (closed_px == 0)
    visited = [[False] * w for _ in range(h)]
    queue = deque()

    def try_seed(sx: int, sy: int):
        if not visited[sy][sx] and closed_px[sx, sy] == 0:
            visited[sy][sx] = True
            queue.append((sx, sy))

    for x in range(w):
        try_seed(x, 0)
        try_seed(x, h - 1)
    for y in range(h):
        try_seed(0, y)
        try_seed(w - 1, y)

    while queue:
        cx, cy = queue.popleft()
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and closed_px[nx, ny] == 0:
                visited[ny][nx] = True
                queue.append((nx, ny))

    # Step 4: Output RGBA with green-spill cleanup on border-adjacent solid pixels
    out_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out_px = out_img.load()
    for y in range(h):
        for x in range(w):
            if visited[y][x]:
                out_px[x, y] = (0, 0, 0, 0)
            else:
                r, g, b, a = src_px[x, y]
                if a <= 128:
                    out_px[x, y] = (0, 0, 0, 0)
                    continue
                # Despill edge pixels adjacent to removed green background
                touches_bg = any(
                    0 <= nx < w and 0 <= ny < h and visited[ny][nx]
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
                )
                if touches_bg and g > max(r, b):
                    g = max(r, b)
                out_px[x, y] = (r, g, b, 255)

    return out_img


def pixelate_frame(rgba_img: Image.Image, target_px: int, quant_colors: int = 16) -> Image.Image:
    """
    Auto-crop outer transparency, fit centered into 32x32, binarize Alpha (>128 -> 255),
    quantize to retro palette, and upscale to target_px x target_px using NEAREST.
    """
    bbox = rgba_img.getbbox()
    if bbox is None:
        return Image.new("RGBA", (target_px, target_px), (0, 0, 0, 0))

    cropped = rgba_img.crop(bbox)
    cw, ch = cropped.size
    low_res = min(LOW_RES_BASE, target_px)
    scale = min(low_res / cw, low_res / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))

    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas_low = Image.new("RGBA", (low_res, low_res), (0, 0, 0, 0))
    ox = (low_res - nw) // 2
    oy = (low_res - nh) // 2
    canvas_low.paste(resized, (ox, oy))

    px_low = canvas_low.load()
    alpha_mask = Image.new("L", (low_res, low_res), 0)
    alpha_px = alpha_mask.load()
    for y in range(low_res):
        for x in range(low_res):
            r, g, b, a = px_low[x, y]
            if a > 128:
                alpha_px[x, y] = 255
            else:
                alpha_px[x, y] = 0
                px_low[x, y] = (0, 0, 0, 0)

    rgb_q = canvas_low.convert("RGB").quantize(colors=quant_colors).convert("RGB")
    q_rgba = rgb_q.convert("RGBA")
    q_rgba.putalpha(alpha_mask)

    return q_rgba.resize((target_px, target_px), Image.Resampling.NEAREST)


def rgba_to_gif_frame(rgba_img: Image.Image) -> Image.Image:
    """
    Convert an RGBA frame into a palette ('P') frame with palette index 0 reserved for transparency.
    """
    w, h = rgba_img.size
    alpha = rgba_img.split()[3]
    # Quantize solid RGB to max 255 colors (indices 0..254), then shift by +1 so index 0 is transparent
    rgb_p = rgba_img.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    old_pal = rgb_p.getpalette() or [0] * 768
    new_pal = [0, 0, 0] + old_pal[: 255 * 3]

    out_p = Image.new("P", (w, h), 0)
    out_p.putpalette(new_pal)

    src_p = rgb_p.load()
    a_px = alpha.load()
    dst_p = out_p.load()
    for y in range(h):
        for x in range(w):
            if a_px[x, y] > 128:
                dst_p[x, y] = src_p[x, y] + 1
            else:
                dst_p[x, y] = 0

    out_p.info["transparency"] = 0
    return out_p


def extract_hitbox_metadata(rgba_img: Image.Image) -> dict:
    """
    Scan all Alpha == 255 pixels to compute irregular grid-cell hitbox offsets (aligned to SPACE_SIZE=20).
    """
    w, h = rgba_img.size
    px = rgba_img.load()
    solid_cells = set()
    solid_pixel_count = 0

    for y in range(h):
        for x in range(w):
            if px[x, y][3] == 255:
                solid_pixel_count += 1
                solid_cells.add((x // SPACE_SIZE, y // SPACE_SIZE))

    return {
        "solid_pixel_count": solid_pixel_count,
        "solid_cell_offsets": sorted([list(c) for c in solid_cells]),
    }


def load_input_frames(file_paths: tuple[str, ...]) -> list[Image.Image]:
    """Load multiple image files or GIFs in selected order, extracting all GIF frames."""
    frames = []
    for path in file_paths:
        with Image.open(path) as img:
            if getattr(img, "is_animated", False):
                for frame in ImageSequence.Iterator(img):
                    frames.append(frame.convert("RGBA"))
            else:
                frames.append(img.convert("RGBA"))
    return frames


def main():
    os.makedirs(IMAGE_DIR, exist_ok=True)
    os.makedirs(DEFAULT_OUT_DIR, exist_ok=True)

    root = tk.Tk()
    root.withdraw()

    file_paths = filedialog.askopenfilenames(
        title="Select Images or GIFs to Remove Green Screen (#00FF00) & Stitch GIF",
        initialdir=IMAGE_DIR,
        filetypes=[
            ("Images & GIFs", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
            ("All Files", "*.*"),
        ],
    )
    if not file_paths:
        root.destroy()
        return

    raw_frames = load_input_frames(file_paths)
    if not raw_frames:
        messagebox.showerror("Error", "No valid frames could be loaded.", parent=root)
        root.destroy()
        return

    if len(raw_frames) < MIN_FRAMES or len(raw_frames) > MAX_FRAMES:
        messagebox.showerror(
            "Frame Limit Exceeded",
            f"GIF frame count must be between {MIN_FRAMES} and {MAX_FRAMES} frames.\n"
            f"Currently selected: {len(raw_frames)} frames.",
            parent=root,
        )
        root.destroy()
        return

    grid_cells = simpledialog.askinteger(
        "Sprite Grid Size",
        f"Enter sprite size in grid cells (1 cell = {SPACE_SIZE}x{SPACE_SIZE} px):\n"
        f"e.g. 1 = 20x20 (Snake), 3 = 60x60, 4 = 80x80 (Boss), 6 = 120x120",
        initialvalue=DEFAULT_GRID_CELLS,
        minvalue=1,
        maxvalue=15,
        parent=root,
    )
    if grid_cells is None:
        root.destroy()
        return

    # Build ping-pong cycle order (e.g. 4 frames -> [0,1,2,3,2,1], 3 frames -> [0,1,2,1])
    if len(raw_frames) >= 2:
        ping_pong_order = list(range(len(raw_frames))) + list(range(len(raw_frames) - 2, 0, -1))
    else:
        ping_pong_order = [0]
    duration_ms = max(50, round(CYCLE_DURATION_MS / len(ping_pong_order)))

    out_gif_path = filedialog.asksaveasfilename(
        title="Save Stitched Transparent GIF As",
        initialdir=DEFAULT_OUT_DIR,
        initialfile="LV10_Boss.gif",
        defaultextension=".gif",
        filetypes=[("Animated GIF", "*.gif")],
    )
    if not out_gif_path:
        root.destroy()
        return

    target_px = grid_cells * SPACE_SIZE

    processed_rgba = []
    gif_frames = []
    hitbox_frames = []

    for frame in raw_frames:
        cleaned = remove_green_bg_protected(frame)
        pixelated = pixelate_frame(cleaned, target_px=target_px, quant_colors=16)
        processed_rgba.append(pixelated)
        gif_frames.append(rgba_to_gif_frame(pixelated))
        hitbox_frames.append(extract_hitbox_metadata(pixelated))

    # Save looping ping-pong transparent GIF (fixed 1.5s cycle)
    ping_pong_frames = [gif_frames[i] for i in ping_pong_order]
    ping_pong_frames[0].save(
        out_gif_path,
        save_all=True,
        append_images=ping_pong_frames[1:],
        duration=duration_ms,
        loop=0,
        disposal=2,
        transparency=0,
        optimize=False,
    )

    # Save companion irregular hitbox JSON aligned to snake.py's 20x20 grid
    stem = os.path.splitext(out_gif_path)[0]
    hitbox_path = f"{stem}_hitbox.json"
    hitbox_doc = {
        "source_gif": os.path.basename(out_gif_path),
        "space_size": SPACE_SIZE,
        "grid_cells": grid_cells,
        "pixel_size": target_px,
        "frame_count": len(hitbox_frames),
        "duration_ms": duration_ms,
        "chroma_key_hex": "#00FF00",
        "frames": hitbox_frames,
    }
    with open(hitbox_path, "w", encoding="utf-8") as f:
        json.dump(hitbox_doc, f, indent=2)

    messagebox.showinfo(
        "Success",
        f"Created {os.path.basename(out_gif_path)} ({len(gif_frames)} frames, {target_px}x{target_px} px)\n"
        f"Hitbox data saved to: {os.path.basename(hitbox_path)}",
        parent=root,
    )
    root.destroy()


if __name__ == "__main__":
    main()
