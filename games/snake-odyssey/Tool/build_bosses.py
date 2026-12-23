import json
import math
import os
import re
from collections import defaultdict
from PIL import Image, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_BOSS_DIR = os.path.join(BASE_DIR, "Image", "Raw_Boss")

# #00FF00 Global Green-Screen Chroma Key (removes ALL green pixels, including interior!)
CHROMA_GREEN = (0, 255, 0)
GREEN_TOLERANCE = 65.0
BOSS_FINAL_SIZE = 160      # 高解析魔王尺寸 (清晰不糊)
CREATURE_FINAL_SIZE = 80   # 生物尺寸
CYCLE_DURATION_MS = 1500   # 所有 GIF 固定 1.5 秒一個乒乓循環週期 (123432 / 1232 皆為 1.5s)
SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def is_green_screen_pixel(r: int, g: int, b: int) -> bool:
    """Detect #00FF00 green pixels globally (including interior gaps & JPEG anti-alias green)."""
    dr = r - CHROMA_GREEN[0]
    dg = g - CHROMA_GREEN[1]
    db = b - CHROMA_GREEN[2]
    if math.sqrt(dr * dr + dg * dg + db * db) <= GREEN_TOLERANCE:
        return True
    # Catch darker/lighter chroma green shades where green strongly dominates red & blue
    if g >= 120 and (g - max(r, b)) >= 55:
        return True
    return False


def remove_all_green_global(img: Image.Image) -> Image.Image:
    """
    Global #00FF00 green-screen removal (removes ALL green pixels including inside the body):
    1. Classify every pixel: green -> Alpha 0, non-green -> Alpha 255.
    2. Morphological Opening (MinFilter -> MaxFilter) on alpha mask to strip 1px green specks.
    3. Edge Despill: clamp G <= max(R, B) + 15 on pixels bordering transparency to remove green halo.
    """
    rgb_img = img.convert("RGB")
    w, h = rgb_img.size
    rgb_px = rgb_img.load()

    # Step 1: Global green removal mask (255 = solid, 0 = transparent)
    mask_img = Image.new("L", (w, h), 0)
    mask_px = mask_img.load()
    for y in range(h):
        for x in range(w):
            r, g, b = rgb_px[x, y]
            if not is_green_screen_pixel(r, g, b):
                mask_px[x, y] = 255

    # Step 2: Mild morphological opening to remove stray 1px noise around contour
    clean_mask = mask_img.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    c_px = clean_mask.load()

    # Step 3: Build RGBA with edge green-spill suppression
    rgba_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out_px = rgba_img.load()
    for y in range(h):
        for x in range(w):
            if c_px[x, y] == 0:
                continue
            r, g, b = rgb_px[x, y]
            # Check if bordering transparent pixel for despill
            is_edge = (
                x == 0 or y == 0 or x == w - 1 or y == h - 1
                or c_px[x - 1, y] == 0 or c_px[x + 1, y] == 0
                or c_px[x, y - 1] == 0 or c_px[x, y + 1] == 0
            )
            if is_edge and g > max(r, b) + 15:
                g = max(r, b) + 15
            out_px[x, y] = (r, g, b, 255)
    return rgba_img


def compute_union_bbox(rgba_frames: list[Image.Image]):
    """Compute union bounding box across all frames to prevent animation jitter."""
    boxes = [f.getbbox() for f in rgba_frames if f.getbbox() is not None]
    if not boxes:
        return None
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def render_crisp_with_bbox(rgba_img: Image.Image, union_bbox, target_size: int) -> Image.Image:
    """Scale proportionally with LANCZOS into target_size x target_size with crisp alpha & despill."""
    if union_bbox is None:
        return Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))

    cropped = rgba_img.crop(union_bbox)
    cw, ch = cropped.size
    scale = min(target_size / cw, target_size / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))

    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    ox = (target_size - nw) // 2
    oy = (target_size - nh) // 2
    canvas.paste(resized, (ox, oy))

    px = canvas.load()
    for y in range(target_size):
        for x in range(target_size):
            r, g, b, a = px[x, y]
            if a >= 180:
                if g > max(r, b) + 25 and a < 250:
                    g = max(r, b) + 15
                px[x, y] = (r, g, b, 255)
            else:
                px[x, y] = (0, 0, 0, 0)
    return canvas


def make_hurt_silhouette(rgba_img: Image.Image) -> Image.Image:
    """Pre-generate pure-red (#FF0000) hurt silhouette preserving exact Alpha == 255 shape."""
    w, h = rgba_img.size
    src_px = rgba_img.load()
    hurt = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    h_px = hurt.load()
    for y in range(h):
        for x in range(w):
            if src_px[x, y][3] == 255:
                h_px[x, y] = (255, 0, 0, 255)
    return hurt


def extract_row_spans(rgba_img: Image.Image):
    """
    Encode exact Alpha == 255 silhouette as compact per-row [x_start, x_end] spans.
    Enables instant O(1) loading & ultra-fast fine-edge pixel collision in main.py with ZERO lag.
    """
    w, h = rgba_img.size
    px = rgba_img.load()
    rows = []
    for y in range(h):
        spans = []
        in_run = False
        start_x = 0
        for x in range(w):
            solid = (px[x, y][3] == 255)
            if solid and not in_run:
                start_x = x
                in_run = True
            elif not solid and in_run:
                spans.append([start_x, x])
                in_run = False
        if in_run:
            spans.append([start_x, w])
        rows.append(spans)
    return {"width": w, "height": h, "rows": rows}


def rgba_to_gif_frame(rgba_img: Image.Image) -> Image.Image:
    alpha = rgba_img.split()[3]
    rgb_q = rgba_img.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q_px = rgb_q.load()
    a_px = alpha.load()
    w, h = rgba_img.size

    out = Image.new("P", (w, h), 0)
    src_pal = rgb_q.getpalette() or [0] * 768
    out.putpalette([0, 0, 0] + src_pal[: 255 * 3])
    out_px = out.load()
    for y in range(h):
        for x in range(w):
            out_px[x, y] = (q_px[x, y] + 1) if a_px[x, y] > 128 else 0
    return out


def _process_group_in_dir(src_dir, items, target_dir, out_prefix, generate_hurt=False):
    items.sort(key=lambda t: t[0])
    rgba_list = []
    for _, fname in items:
        with Image.open(os.path.join(src_dir, fname)) as img:
            rgba_list.append(remove_all_green_global(img))

    union_bbox = compute_union_bbox(rgba_list)
    target_size = BOSS_FINAL_SIZE if out_prefix.lower().startswith("boss") else CREATURE_FINAL_SIZE
    final_frames = [render_crisp_with_bbox(r, union_bbox, target_size) for r in rgba_list]

    os.makedirs(target_dir, exist_ok=True)
    hitbox_frames = []
    for (frame_num, _), final_img in zip(items, final_frames):
        out_png = os.path.join(target_dir, f"{out_prefix}_{frame_num}.png")
        final_img.save(out_png, format="PNG")
        print(f"[PNG] {out_png}")

        if generate_hurt:
            hurt_png = os.path.join(target_dir, f"{out_prefix}_{frame_num}_hurt.png")
            make_hurt_silhouette(final_img).save(hurt_png, format="PNG")
        hitbox_frames.append(extract_row_spans(final_img))

    hitbox_json = os.path.join(target_dir, f"{out_prefix}_hitboxes.json")
    with open(hitbox_json, "w", encoding="utf-8") as f:
        json.dump({"size": target_size, "frames": hitbox_frames}, f)
    print(f"[MASK] {hitbox_json}")

    if len(final_frames) >= 2:
        order = list(range(len(final_frames))) + list(range(len(final_frames) - 2, 0, -1))
        frame_ms = max(50, round(CYCLE_DURATION_MS / len(order)))
        gif_frames = [rgba_to_gif_frame(final_frames[i]) for i in order]
        preview_path = os.path.join(target_dir, f"{out_prefix}_preview.gif")
        gif_frames[0].save(
            preview_path,
            save_all=True,
            append_images=gif_frames[1:],
            duration=frame_ms,
            loop=0,
            transparency=0,
            disposal=2,
            optimize=False,
        )
        print(f"[GIF] {preview_path} (order={[i + 1 for i in order]}, {frame_ms}ms/frame, cycle={frame_ms * len(order)}ms)")


def build_lv_subfolder_sprites():
    """Scan Image/LV{N}/{type}/ for raw .jpg/.jpeg sprite sets (e.g. Image/LV10/creatureA/creatureA_1..4.jpg)."""
    img_root = os.path.join(BASE_DIR, "Image")
    if not os.path.isdir(img_root):
        return
    for lv_entry in sorted(os.listdir(img_root)):
        if not re.match(r"^LV\d+$", lv_entry, re.IGNORECASE):
            continue
        lv_dir = os.path.join(img_root, lv_entry)
        if not os.path.isdir(lv_dir):
            continue
        for sub in sorted(os.listdir(lv_dir)):
            sub_dir = os.path.join(lv_dir, sub)
            if not os.path.isdir(sub_dir):
                continue
            groups = defaultdict(list)
            for fname in sorted(os.listdir(sub_dir)):
                stem, ext = os.path.splitext(fname)
                if ext.lower() not in {".jpg", ".jpeg", ".bmp", ".webp"}:
                    continue
                m = re.match(r"^(.+)_([1-4])$", stem)
                if m:
                    groups[m.group(1)].append((int(m.group(2)), fname))
            for prefix, items in sorted(groups.items()):
                _process_group_in_dir(
                    sub_dir, items, sub_dir, prefix, generate_hurt=(prefix.lower() == "boss")
                )


def build_item_and_creature_folders():
    """Scan Image/item/{name}/ and Image/creature/{name}/ for raw 4-frame JPG sets."""
    for group_root in ("item", "creature"):
        root_dir = os.path.join(BASE_DIR, "Image", group_root)
        if not os.path.isdir(root_dir):
            continue
        for sub in sorted(os.listdir(root_dir)):
            sub_dir = os.path.join(root_dir, sub)
            if not os.path.isdir(sub_dir):
                continue
            groups = defaultdict(list)
            for fname in sorted(os.listdir(sub_dir)):
                stem, ext = os.path.splitext(fname)
                if ext.lower() not in {".jpg", ".jpeg", ".bmp", ".webp"}:
                    continue
                m = re.match(r"^(.+)_([1-4])$", stem)
                if m:
                    groups[m.group(1)].append((int(m.group(2)), fname))
            for prefix, items in sorted(groups.items()):
                _process_group_in_dir(sub_dir, items, sub_dir, prefix, generate_hurt=False)


def build_all_bosses():
    # 1. Process any raw JPG sets inside Image/LV{N}/{type}/, Image/item/{name}/, Image/creature/{name}/
    build_lv_subfolder_sprites()
    build_item_and_creature_folders()

    # 2. Process raw sets in Image/Raw_Boss/ -> Image/LV{N}/{kind}/{kind}_1..4.png
    if not os.path.isdir(RAW_BOSS_DIR):
        return
    raw_files = sorted(
        f for f in os.listdir(RAW_BOSS_DIR)
        if os.path.splitext(f)[1].lower() in SUPPORTED_EXTS
    )
    groups = defaultdict(list)
    for fname in raw_files:
        stem = os.path.splitext(fname)[0]
        m = re.match(r"^(.+)_([1-4])$", stem)
        if m:
            groups[m.group(1)].append((int(m.group(2)), fname))

    for prefix, items in sorted(groups.items()):
        lv_match = re.match(r"^LV(\d+)_(.+)$", prefix, re.IGNORECASE)
        if lv_match:
            lv_num = lv_match.group(1)
            raw_kind = lv_match.group(2)
            kind = "boss" if raw_kind.lower() == "boss" else raw_kind
            target_dir = os.path.join(BASE_DIR, "Image", f"LV{lv_num}", kind)
            out_prefix = kind
        else:
            target_dir = os.path.join(BASE_DIR, "Image", "LV10", "boss")
            out_prefix = prefix
        _process_group_in_dir(
            RAW_BOSS_DIR, items, target_dir, out_prefix, generate_hurt=(out_prefix.lower() == "boss")
        )


if __name__ == "__main__":
    build_all_bosses()
