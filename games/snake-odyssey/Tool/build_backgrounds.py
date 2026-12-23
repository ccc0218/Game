import os
from PIL import Image, ImageEnhance

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_BG_DIR = os.path.join(BASE_DIR, "Image", "Raw_Background")
OUT_BG_DIR = os.path.join(BASE_DIR, "Image", "Background")
RENDERED_DIR = os.path.join(OUT_BG_DIR, "_rendered")

TARGET_SIZE = (600, 600)
DEFAULT_CONTRAST = 0.80  # Lower contrast slightly so foreground snake/food pop cleanly
DEFAULT_MASK_COLOR = (10, 12, 18)
DEFAULT_MASK_ALPHA = 0.50
DEFAULT_FLASH_COLOR = (60, 20, 80)
DEFAULT_FLASH_ALPHA = 0.42
SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# Presets for known level raw filenames -> standardized English output & theme tint
PRESETS = {
    "LV1經典街機": {
        "out": "bg_lv1_arcade.png",
        "mask": (5, 10, 5),
        "alpha": 0.50,
        "flash": None,
    },
    "LV2綠意草原": {
        "out": "bg_lv2_grass.png",
        "mask": (5, 18, 8),
        "alpha": 0.48,
        "flash": None,
    },
    "LV3幽暗深海": {
        "out": "bg_lv3_sea.png",
        "mask": (4, 14, 28),
        "alpha": 0.50,
        "flash": ((10, 45, 80), 0.35),
        "flash_out": "bg_lv3_sea_flash.png",
    },
    "LV4晴空雲海": {
        "out": "bg_lv4_sky.png",
        "mask": (12, 24, 42),
        "alpha": 0.52,
        "flash": ((40, 75, 120), 0.38),
        "flash_out": "bg_lv4_sky_flash.png",
    },
    "LV5火山熔岩": {
        "out": "bg_lv5_lava.png",
        "mask": (25, 6, 2),
        "alpha": 0.50,
        "flash": ((120, 25, 5), 0.42),
        "flash_out": "bg_lv5_lava_flash.png",
    },
    "LV6原始叢林": {
        "out": "bg_lv6_jungle.png",
        "mask": (5, 20, 10),
        "alpha": 0.50,
        "flash": ((20, 70, 30), 0.42),
        "flash_out": "bg_lv6_jungle_flash.png",
    },
    "LV9賽博龐克": {
        "out": "bg_lv7_cyber.png",
        "mask": (16, 4, 28),
        "alpha": 0.50,
        "flash": ((110, 10, 140), 0.48),
        "flash_out": "bg_lv7_cyber_flash.png",
    },
    "LV7宇宙星空": {
        "out": "bg_lv8_space.png",
        "mask": (5, 8, 26),
        "alpha": 0.48,
        "flash": ((45, 35, 110), 0.46),
        "flash_out": "bg_lv8_space_flash.png",
    },
    "LV8夢幻可愛": {
        "out": "bg_lv9_dream.png",
        "mask": (28, 12, 32),
        "alpha": 0.52,
        "flash": ((110, 40, 95), 0.44),
        "flash_out": "bg_lv9_dream_flash.png",
    },
    "LV10魔王地獄": {
        "out": "bg_lv10_hell.png",
        "mask": (20, 2, 5),
        "alpha": 0.52,
        "flash": ((160, 10, 20), 0.50),
        "flash_out": "bg_lv10_hell_flash.png",
    },
    "boss": {
        "out": os.path.join("_rendered", "bg_boss_final.png"),
        "mask": (18, 2, 5),
        "alpha": 0.47,
        "flash": ((140, 10, 20), 0.50),
        "flash_out": "bg_boss_final_flash.png",
    },
}


def process_background(src_path: str, stem: str):
    preset = PRESETS.get(stem)
    if preset:
        out_rel = preset["out"]
        mask_color = preset["mask"]
        mask_alpha = preset["alpha"]
        flash_spec = preset.get("flash")
        flash_name = preset.get("flash_out")
    else:
        out_rel = f"{stem}.png"
        mask_color = DEFAULT_MASK_COLOR
        mask_alpha = DEFAULT_MASK_ALPHA
        flash_spec = (DEFAULT_FLASH_COLOR, DEFAULT_FLASH_ALPHA)
        flash_name = f"{stem}_flash.png"

    with Image.open(src_path) as img:
        base = img.convert("RGB").resize(TARGET_SIZE, Image.Resampling.LANCZOS)
        # Reduce contrast so the background stays atmospheric without distracting from gameplay
        toned = ImageEnhance.Contrast(base).enhance(DEFAULT_CONTRAST)

        mask_layer = Image.new("RGB", TARGET_SIZE, mask_color)
        normal_img = Image.blend(toned, mask_layer, mask_alpha)

        out_path = os.path.join(OUT_BG_DIR, out_rel)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        normal_img.save(out_path, format="PNG")

        if flash_spec and flash_name:
            f_color, f_alpha = flash_spec
            flash_layer = Image.new("RGB", TARGET_SIZE, f_color)
            flash_img = Image.blend(toned, flash_layer, f_alpha)
            flash_path = os.path.join(RENDERED_DIR, flash_name)
            flash_img.save(flash_path, format="PNG")

    return out_rel, flash_name


def build_all_backgrounds():
    os.makedirs(RAW_BG_DIR, exist_ok=True)
    os.makedirs(OUT_BG_DIR, exist_ok=True)
    os.makedirs(RENDERED_DIR, exist_ok=True)

    raw_files = sorted(
        f for f in os.listdir(RAW_BG_DIR)
        if os.path.splitext(f)[1].lower() in SUPPORTED_EXTS
    )

    if not raw_files:
        print(f"No raw background images found in: {RAW_BG_DIR}")
        return

    for filename in raw_files:
        stem = os.path.splitext(filename)[0]
        src_path = os.path.join(RAW_BG_DIR, filename)
        out_rel, flash_name = process_background(src_path, stem)
        flash_info = f" (+ _rendered/{flash_name})" if flash_name else ""
        print(f"{filename} -> Image/Background/{out_rel}{flash_info}")


if __name__ == "__main__":
    build_all_backgrounds()
