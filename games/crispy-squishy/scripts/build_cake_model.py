"""
Photorealistic 3D Modeling Pipeline (v3) for Digital Crispy Squishy (數位脆皮捏捏)
Work #01: Strawberry Layer Cake Crispy Squishy (草莓千層奶油蛋糕)

Photorealistic upgrades in v3:
- 1024x1024 procedural PBR texture sets (albedo + deep cellular normal maps) for:
  * Japanese chiffon yellow sponge cake (open-cell air pores + subtle golden baked crust rim AO)
  * Glossy ripe strawberry (deep dimple normal map + juicy crimson-to-blush gradient)
  * Hand-dipped glossy crispy wax/sugar shell (subtle organic glaze ripple normal map)
- Organic 3D micro-displacement on sponge cake layers & plump scalloped whipped cream fillings
- 10 lush, deeply-fluted star-tip whipped cream rosettes sculpted around the top rim
- 96x64 high-res dimpled strawberry with 88 golden seeds & 2-tier curling 9-leaf calyx + curved stem
- Tightly-draped, finely subdivided, thin 3D Voronoi crispy shell shards (~124 shards) following the
  sculpted cake & rosette silhouette with zero faceting when intact and crisp broken flakes when cracked!
"""

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import Voronoi
import trimesh

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "assets" / "models"
TEX_DIR = MODEL_DIR / "textures"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)

CAKE_RADIUS = 1.00
CAKE_HEIGHT = 1.02
SHELL_GAP = 0.026
SHELL_THICKNESS = 0.019


# =============================================================================
# 1. HIGH-RES 1024x1024 PROCEDURAL PBR TEXTURE BAKING
# =============================================================================

def height_to_normal_map(height_arr, strength=4.2):
    gx = (np.roll(height_arr, -1, axis=1) - np.roll(height_arr, 1, axis=1)) * strength
    gy = (np.roll(height_arr, -1, axis=0) - np.roll(height_arr, 1, axis=0)) * strength
    gz = np.ones_like(height_arr)
    norm = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-8
    nrgb = np.stack([(-gx / norm) * 0.5 + 0.5, (-gy / norm) * 0.5 + 0.5, (gz / norm) * 0.5 + 0.5], axis=-1)
    return Image.fromarray(np.clip(nrgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def smooth_noise_2d(rng, grid_n, out_size):
    raw = rng.normal(0, 1, (grid_n, grid_n)).astype(np.float32)
    normed = (raw - raw.min()) / (raw.max() - raw.min() + 1e-6)
    img = Image.fromarray((normed * 255).astype(np.uint8))
    return np.asarray(img.resize((out_size, out_size), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0 - 0.5


def generate_sponge_textures():
    """1024x1024 photorealistic Japanese chiffon yellow sponge cake PBR textures."""
    size = 1024
    rng = np.random.default_rng(42)

    low = smooth_noise_2d(rng, 24, size)
    mid = smooth_noise_2d(rng, 96, size)

    # Rich warm custard-yellow sponge base matching Nano Banana concept art
    base = np.zeros((size, size, 3), dtype=np.float32)
    base[:, :, 0] = 249.0 + low * 16.0 + mid * 8.0
    base[:, :, 1] = 212.0 + low * 14.0 + mid * 7.0
    base[:, :, 2] = 114.0 + low * 12.0 + mid * 6.0

    # Subtle vertical baked-edge darkening near top/bottom seams of each sponge layer (crevice AO!)
    v_coord = np.linspace(0.0, 1.0, size)[:, None]
    edge_ao = np.minimum(v_coord / 0.14, (1.0 - v_coord) / 0.14).clip(0.0, 1.0)
    edge_warm = (1.0 - edge_ao) ** 1.6
    base[:, :, 0] -= edge_warm * 18.0
    base[:, :, 1] -= edge_warm * 28.0
    base[:, :, 2] -= edge_warm * 34.0

    # Realistic multi-scale sponge air bubbles (cavities)
    pore_img = Image.new("L", (size, size), 220)
    draw = ImageDraw.Draw(pore_img)

    # Larger soft baked air pockets
    for _ in range(750):
        cx, cy = int(rng.integers(0, size)), int(rng.integers(0, size))
        rx, ry = int(rng.integers(3, 9)), int(rng.integers(2, 7))
        depth = int(rng.integers(48, 125))
        for dx in (-size, 0, size):
            for dy in (-size, 0, size):
                draw.ellipse([cx + dx - rx, cy + dy - ry, cx + dx + rx, cy + dy + ry], fill=depth)

    # Medium crumb cells
    for _ in range(3400):
        cx, cy = int(rng.integers(0, size)), int(rng.integers(0, size))
        rx, ry = int(rng.integers(2, 5)), int(rng.integers(1, 4))
        depth = int(rng.integers(75, 155))
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=depth)

    # Fine micro crumb pores
    for _ in range(11000):
        cx, cy = int(rng.integers(0, size)), int(rng.integers(0, size))
        r = int(rng.integers(1, 3))
        depth = int(rng.integers(105, 185))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=depth)

    pore_img = pore_img.filter(ImageFilter.GaussianBlur(radius=0.85))
    pore_arr = np.asarray(pore_img, dtype=np.float32) / 255.0

    # Honey-golden shadow inside every air cell!
    cavity = (0.86 - pore_arr).clip(0.0, 1.0)
    base[:, :, 0] -= cavity * 62.0
    base[:, :, 1] -= cavity * 82.0
    base[:, :, 2] -= cavity * 88.0

    # Soft sugary highlight along sponge cell rims
    rim_hi = (pore_arr - 0.84).clip(0.0, 1.0)
    base += rim_hi[:, :, None] * 22.0

    grain = rng.normal(0, 2.8, (size, size, 1)).astype(np.float32)
    albedo_img = Image.fromarray(np.clip(base + grain, 0, 255).astype(np.uint8), mode="RGB")

    h_map = pore_arr * 0.86 + mid * 0.14 + low * 0.08
    normal_img = height_to_normal_map(h_map, strength=5.4)

    albedo_img.save(TEX_DIR / "sponge_albedo.png")
    normal_img.save(TEX_DIR / "sponge_normal.png")
    return albedo_img, normal_img


def generate_strawberry_textures(seed_coords):
    """
    AAA 1024x1024 photorealistic Japanese Amaou strawberry PBR maps (Albedo + Deep Dimple Normal):
    Bakes tiny recessed warm amber-caramel achenes DEEP inside glossy concave red dimples
    (matching Nano Banana concept art — ZERO protruding yellow 3D dots!).
    """
    w, h = 1024, 1024
    y = np.linspace(0.0, 1.0, h)[:, None]

    # Lush juicy Amaou crimson gradient: soft blush-coral near green calyx -> vibrant glossy crimson -> deep ruby apex
    r = np.interp(y, [0.0, 0.08, 0.22, 0.72, 1.0], [238, 224, 214, 192, 152])
    g = np.interp(y, [0.0, 0.08, 0.22, 0.72, 1.0], [118, 48, 22, 14, 10])
    b = np.interp(y, [0.0, 0.08, 0.22, 0.72, 1.0], [104, 42, 24, 18, 14])

    rng = np.random.default_rng(7)
    mottle = smooth_noise_2d(rng, 24, h)
    fine = smooth_noise_2d(rng, 128, h)

    img_arr = np.zeros((h, w, 3), dtype=np.float32)
    img_arr[:, :, 0] = r + mottle * 12.0 + fine * 4.0
    img_arr[:, :, 1] = g + mottle * 6.0 + fine * 2.5
    img_arr[:, :, 2] = b + mottle * 6.0 + fine * 2.5

    h_map = np.ones((h, w), dtype=np.float32) * 0.84 + fine * 0.012
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    uu = xx / w
    vv = yy / h

    for sv, stheta in seed_coords:
        su = (stheta / (2.0 * math.pi)) % 1.0
        du = np.abs(uu - su)
        du = np.minimum(du, 1.0 - du) * 1.18
        dv = (vv - sv) * 1.38
        # Slightly teardrop-shaped vertical dimple socket!
        d2 = du * du + (dv * 0.82) ** 2

        # Soft concave glossy crater + plump surrounding berry pillow
        crater = np.exp(-d2 / 0.00026)
        pillow = np.exp(-((np.sqrt(d2) - 0.021) / 0.011) ** 2) * 0.16
        # Tiny recessed warm caramel-gold seed tucked INSIDE the center of the dimple!
        seed_d2 = (du * 2.35) ** 2 + ((dv - 0.002) * 1.45) ** 2
        seed_mask = np.exp(-seed_d2 / 0.00018)

        h_map = h_map - crater * 0.56 + pillow + seed_mask * 0.14

        # Deep juicy burgundy AO shadow inside crater pocket
        img_arr[:, :, 0] -= crater * 52.0
        img_arr[:, :, 1] -= crater * 22.0
        img_arr[:, :, 2] -= crater * 16.0

        # Warm translucent amber-caramel seed color (blended naturally into glossy red flesh — NOT neon yellow!)
        blend = np.clip(seed_mask * 0.82, 0.0, 0.85)
        img_arr[:, :, 0] = img_arr[:, :, 0] * (1.0 - blend) + 216.0 * blend
        img_arr[:, :, 1] = img_arr[:, :, 1] * (1.0 - blend) + 152.0 * blend
        img_arr[:, :, 2] = img_arr[:, :, 2] * (1.0 - blend) + 66.0 * blend

    albedo_img = Image.fromarray(np.clip(img_arr, 0, 255).astype(np.uint8), mode="RGB")
    normal_img = height_to_normal_map(h_map, strength=7.2)

    albedo_img.save(TEX_DIR / "strawberry_albedo.png")
    normal_img.save(TEX_DIR / "strawberry_normal.png")
    return albedo_img, normal_img


def generate_shell_textures():
    """512x512 hand-dipped creamy-vanilla wax/candy crispy shell albedo + subtle organic glaze ripple normal map."""
    size = 512
    rng = np.random.default_rng(108)
    low = smooth_noise_2d(rng, 16, size)
    med = smooth_noise_2d(rng, 48, size)

    arr = np.zeros((size, size, 3), dtype=np.float32)
    arr[:, :, 0] = 252.0 + low * 5.0 + med * 2.5
    arr[:, :, 1] = 245.0 + low * 5.0 + med * 2.5
    arr[:, :, 2] = 230.0 + low * 6.0 + med * 3.0
    albedo_img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

    # Subtle hand-dipped glossy wax/sugar micro-waves (makes studio reflections look authentically handmade!)
    h_map = 0.5 + low * 0.35 + med * 0.14
    normal_img = height_to_normal_map(h_map, strength=1.6)

    albedo_img.save(TEX_DIR / "shell_albedo.png")
    normal_img.save(TEX_DIR / "shell_normal.png")
    return albedo_img, normal_img


# =============================================================================
# 2. ORGANIC SCULPTED GEOMETRY
# =============================================================================

def create_pbr_material(name, base_color, roughness=0.5, metallic=0.0,
                        base_image=None, normal_image=None, double_sided=False):
    kwargs = dict(
        name=name,
        baseColorFactor=base_color,
        roughnessFactor=roughness,
        metallicFactor=metallic,
        doubleSided=double_sided,
    )
    if base_image is not None:
        kwargs["baseColorTexture"] = base_image
    if normal_image is not None:
        kwargs["normalTexture"] = normal_image
    return trimesh.visual.material.PBRMaterial(**kwargs)


def make_beveled_disc(y_bottom, y_top, radius, n_theta=64, n_rings_v=10, n_cap=4,
                      bulge=0.022, wave_amp=0.0, wave_freq=10, sponge_rough=0.0,
                      uv_scale=2.2, material=None, seed=1):
    """
    High-res organic cake or piped whipped-cream disc with:
    - Organic sponge micro-irregularity (for realistic soft baked sponge silhouette!)
    - Lush multi-harmonic scalloped piping bulges (for whipped cream layers!)
    - Explicit smooth vertex normals!
    """
    rng = np.random.default_rng(seed)
    verts, uvs, faces = [], [], []
    height = y_top - y_bottom
    bevel = min(0.055, height * 0.30)
    profile = []

    for i in range(1, n_cap + 1):
        t = i / n_cap
        profile.append(((radius - bevel) * t, y_bottom, 0.0))

    for i in range(n_rings_v + 1):
        s = i / n_rings_v
        y_val = y_bottom + s * height
        dist_b = y_val - y_bottom
        dist_t = y_top - y_val
        r_val = radius
        if dist_b < bevel:
            u = 1.0 - dist_b / bevel
            r_val = (radius - bevel) + bevel * math.sqrt(max(0.0, 1.0 - u * u))
        elif dist_t < bevel:
            u = 1.0 - dist_t / bevel
            r_val = (radius - bevel) + bevel * math.sqrt(max(0.0, 1.0 - u * u))
        r_val += bulge * math.sin(math.pi * s)
        profile.append((r_val, y_val, s))

    for i in range(n_cap - 1, 0, -1):
        t = i / n_cap
        profile.append(((radius - bevel) * t, y_top, 1.0))

    bot_center_idx = 0
    verts.append([0.0, y_bottom, 0.0])
    uvs.append([0.5, 0.5])

    ring_start_idx = 1
    phase1 = rng.uniform(0, 6.28)
    phase2 = rng.uniform(0, 6.28)
    for r_i, (r_base, y_val, v_coord) in enumerate(profile):
        for t_i in range(n_theta):
            theta = 2.0 * math.pi * t_i / n_theta
            r_mod = r_base
            y_mod = y_val

            if wave_amp > 0.0 and r_base > radius * 0.70:
                edge_w = (r_base - radius * 0.70) / (radius * 0.30 + 1e-6)
                s_h = (y_val - y_bottom) / max(height, 1e-6)
                bell = math.sin(math.pi * np.clip(s_h, 0.0, 1.0))
                # Plump organic piped cream scallops (like Image 1 & 3!)
                w1 = math.sin(wave_freq * theta + phase1)
                w2 = 0.42 * math.cos((wave_freq * 2 - 1) * theta + phase2)
                w3 = 0.20 * math.sin(3.0 * theta + 0.9)
                r_mod += wave_amp * edge_w * (0.28 + 0.72 * bell) * (0.62 + 0.32 * w1 + 0.22 * w2 + 0.16 * w3)
                y_mod += wave_amp * 0.38 * edge_w * math.sin(wave_freq * theta + phase1 + 0.5) * bell

            if sponge_rough > 0.0 and n_cap <= r_i <= n_cap + n_rings_v:
                # Subtle organic soft baked sponge contour undulation
                s_h = (y_val - y_bottom) / max(height, 1e-6)
                sp = (
                    0.55 * math.sin(5.0 * theta + 4.0 * s_h + phase1)
                    + 0.30 * math.cos(13.0 * theta - 7.0 * s_h + phase2)
                    + 0.15 * math.sin(23.0 * theta + 11.0 * s_h)
                )
                r_mod += sponge_rough * sp * math.sin(math.pi * s_h)

            x = r_mod * math.cos(theta)
            z = r_mod * math.sin(theta)
            verts.append([x, y_mod, z])

            if n_cap <= r_i <= n_cap + n_rings_v:
                uvs.append([(t_i / n_theta) * uv_scale * 2.0, v_coord])
            else:
                uvs.append([0.5 + x * 0.42 * uv_scale, 0.5 + z * 0.42 * uv_scale])

    top_center_idx = len(verts)
    verts.append([0.0, y_top, 0.0])
    uvs.append([0.5, 0.5])

    n_prof = len(profile)
    for t_i in range(n_theta):
        t_next = (t_i + 1) % n_theta
        faces.append([bot_center_idx, ring_start_idx + t_i, ring_start_idx + t_next])

    for r_i in range(n_prof - 1):
        row0 = ring_start_idx + r_i * n_theta
        row1 = ring_start_idx + (r_i + 1) * n_theta
        for t_i in range(n_theta):
            t_next = (t_i + 1) % n_theta
            a, b, c, d = row0 + t_i, row0 + t_next, row1 + t_next, row1 + t_i
            faces.append([a, d, c])
            faces.append([a, c, b])

    last_row = ring_start_idx + (n_prof - 1) * n_theta
    for t_i in range(n_theta):
        t_next = (t_i + 1) % n_theta
        faces.append([top_center_idx, last_row + t_next, last_row + t_i])

    mesh = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64),
                           faces=np.array(faces, dtype=np.int64), process=False)
    mesh.fix_normals()
    mesh = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces,
                           vertex_normals=mesh.vertex_normals.copy(), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=material)
    return mesh


def make_cream_rosette(center_x, center_y, center_z, radius=0.168, height=0.148,
                       twist_dir=1.0, material=None):
    """Lush, plump, deeply-fluted star-tip whipped cream swirl (60fps optimized polycount!)."""
    n_u, n_v, flutes = 26, 12, 7
    verts, uvs, faces = [], [], []

    for iv in range(n_v + 1):
        v = iv / n_v
        # Plump rounded piping bulb tapering into a cute swirled dairy peak
        r_env = radius * math.pow(math.sin(math.pi * (0.18 + 0.82 * (1.0 - v))), 0.80) * (1.0 - 0.86 * (v ** 1.65))
        if iv == n_v:
            r_env = 0.002
        y_local = height * (v ** 0.88)
        swirl_off = 0.022 * (v ** 2.1)
        swirl_ang = twist_dir * v * 2.5

        for iu in range(n_u):
            u = iu / n_u
            theta = 2.0 * math.pi * u
            ridge = 1.0 + 0.27 * (1.0 - 0.58 * v) * math.cos(flutes * (theta - twist_dir * v * 2.8))
            r = r_env * ridge
            x = center_x + swirl_off * math.cos(swirl_ang) + r * math.cos(theta)
            z = center_z + swirl_off * math.sin(swirl_ang) + r * math.sin(theta)
            verts.append([x, center_y + y_local, z])
            uvs.append([u, v])

    for iv in range(n_v):
        row0, row1 = iv * n_u, (iv + 1) * n_u
        for iu in range(n_u):
            iu_next = (iu + 1) % n_u
            a, b, c, d = row0 + iu, row0 + iu_next, row1 + iu_next, row1 + iu
            faces.append([a, d, c])
            faces.append([a, c, b])

    mesh = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64),
                           faces=np.array(faces, dtype=np.int64), process=False)
    mesh.fix_normals()
    mesh = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces,
                           vertex_normals=mesh.vertex_normals.copy(), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=material)
    return mesh


def make_strawberry(base_y, leaf_mat):
    """
    Photorealistic chubby Japanese Amaou strawberry (matching Nano Banana 01_intact_glaze.jpg!):
    - Plump broad rounded shoulders & cute chubby blunt-rounded apex (ZERO pointy spike!)
    - Texture-baked concave glossy dimples + sunken caramel-gold achenes (ZERO jarring protruding dots!)
    - Organic 2-tier 9-petal curling green calyx hugging the shoulder + curved stem
    """
    n_u, n_v = 72, 48
    height, max_r = 0.56, 0.34

    seed_coords = []
    n_seeds = 96
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n_seeds):
        t = (i + 0.5) / n_seeds
        seed_coords.append((0.15 + 0.76 * t, (i * golden_angle) % (2.0 * math.pi)))

    strawberry_albedo, strawberry_normal = generate_strawberry_textures(seed_coords)
    strawberry_mat = create_pbr_material(
        "strawberry_mat",
        [1.0, 1.0, 1.0, 1.0],
        roughness=0.14,
        base_image=strawberry_albedo,
        normal_image=strawberry_normal,
    )

    def berry_radius(v):
        # v=0 is calyx end, v=1 is bottom tip -> plump chubby heart with soft blunt rounded bottom!
        if v <= 0.001 or v >= 0.999:
            return 0.002
        # Rounded chubby dome profile (never pinches into a sharp needle!)
        rounded = math.pow(math.sin(math.pi * v), 0.72)
        shoulder_bias = 1.08 - 0.24 * (v ** 1.35)
        return max_r * rounded * shoulder_bias

    verts, uvs, faces = [], [], []
    for iv in range(n_v + 1):
        v = iv / n_v
        r_base = berry_radius(v)
        # Slightly compress vertical arc near poles for chubby pillowy Amaou proportions
        y_local = 0.5 * height * math.cos(math.pi * v)
        for iu in range(n_u):
            u = iu / n_u
            theta = 2.0 * math.pi * u
            lobe = 1.0 + 0.028 * math.cos(2.0 * theta) + 0.016 * math.sin(3.0 * theta + 0.5)
            r = r_base * lobe
            dimple = 0.0
            for sv, stheta in seed_coords:
                dv = (v - sv) * 3.0
                dth = math.atan2(math.sin(theta - stheta), math.cos(theta - stheta)) * 0.95
                d2 = dv * dv + dth * dth
                if d2 < 0.022:
                    dimple += 0.011 * math.exp(-d2 / 0.0038)
            r = max(0.001, r - dimple)
            verts.append([r * math.cos(theta), y_local, r * math.sin(theta)])
            uvs.append([u, v])

    for iv in range(n_v):
        row0, row1 = iv * n_u, (iv + 1) * n_u
        for iu in range(n_u):
            iu_next = (iu + 1) % n_u
            a, b, c, d = row0 + iu, row0 + iu_next, row1 + iu_next, row1 + iu
            faces.append([a, b, c])
            faces.append([a, c, d])

    berry = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64),
                            faces=np.array(faces, dtype=np.int64), process=False)
    berry.fix_normals()
    berry = trimesh.Trimesh(vertices=berry.vertices, faces=berry.faces,
                            vertex_normals=berry.vertex_normals.copy(), process=False)
    berry.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=strawberry_mat)

    # 2-tier 9-petal organic curling green calyx
    calyx_parts = []
    calyx_y = 0.5 * height - 0.015
    for tier, (n_leaves, len_base, lift, ang_off) in enumerate([(6, 0.24, -0.10, 0.0), (5, 0.175, -0.05, 0.52)]):
        for i in range(n_leaves):
            ang = 2.0 * math.pi * i / n_leaves + ang_off + (0.09 if i % 2 else -0.07)
            leaf_len = len_base + 0.022 * (i % 2)
            leaf_w = 0.076 if tier == 0 else 0.058
            l_verts, l_faces = [], []
            segs = 9
            for s_i in range(segs + 1):
                t = s_i / segs
                w_t = leaf_w * math.sin(math.pi * (t ** 0.72)) * (1.0 - 0.18 * t)
                rad = 0.025 + t * leaf_len
                tip_curl = 0.025 * max(0.0, t - 0.65) ** 1.4
                ly = calyx_y + 0.025 * math.sin(math.pi * t) + lift * (t ** 1.75) + tip_curl
                ca, sa = math.cos(ang), math.sin(ang)
                px, pz = -sa, ca
                thick = 0.011 * (1.0 - 0.55 * t)
                l_verts.extend([
                    [rad * ca - w_t * px, ly, rad * sa - w_t * pz],
                    [rad * ca, ly + thick, rad * sa],
                    [rad * ca + w_t * px, ly, rad * sa + w_t * pz],
                    [rad * ca, ly - thick * 0.75, rad * sa],
                ])
            for s_i in range(segs):
                b0, b1 = s_i * 4, (s_i + 1) * 4
                for k in range(4):
                    kn = (k + 1) % 4
                    l_faces.append([b0 + k, b0 + kn, b1 + kn])
                    l_faces.append([b0 + k, b1 + kn, b1 + k])
            leaf_m = trimesh.Trimesh(vertices=np.array(l_verts), faces=np.array(l_faces), process=False)
            leaf_m.fix_normals()
            calyx_parts.append(leaf_m)

    # Gently curved tapered green stem
    stem_segs, n_ring = 7, 10
    s_verts, s_faces = [], []
    for si in range(stem_segs + 1):
        t = si / stem_segs
        sr = 0.026 * (1.0 - 0.35 * t)
        cx = 0.020 * (t ** 1.8)
        cy = calyx_y + 0.008 + t * 0.105
        for ri in range(n_ring):
            th = 2.0 * math.pi * ri / n_ring
            s_verts.append([cx + sr * math.cos(th), cy, sr * math.sin(th)])
    for si in range(stem_segs):
        r0, r1 = si * n_ring, (si + 1) * n_ring
        for ri in range(n_ring):
            rn = (ri + 1) % n_ring
            s_faces.append([r0 + ri, r0 + rn, r1 + rn])
            s_faces.append([r0 + ri, r1 + rn, r1 + ri])
    stem = trimesh.Trimesh(vertices=np.array(s_verts), faces=np.array(s_faces), process=False)
    stem.fix_normals()
    calyx_parts.append(stem)

    calyx = trimesh.util.concatenate(calyx_parts)
    calyx = trimesh.Trimesh(vertices=calyx.vertices, faces=calyx.faces,
                            vertex_normals=calyx.vertex_normals.copy(), process=False)
    calyx.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(calyx.vertices), 2)), material=leaf_mat)

    # Resting snugly & charmingly tilted on top cushion (blunt plump tip tucked gracefully!)
    rot_z = trimesh.transformations.rotation_matrix(-0.74, [0, 0, 1])
    rot_y = trimesh.transformations.rotation_matrix(0.35, [0, 1, 0])
    trans = trimesh.transformations.translation_matrix([0.02, base_y + 0.275, 0.02])
    tf = trans @ rot_y @ rot_z

    berry.apply_transform(tf)
    calyx.apply_transform(tf)
    return berry, calyx


# =============================================================================
# 3. TIGHTLY-DRAPED THIN 3D VORONOI CRISPY SHELL SHARDS
# =============================================================================

def clip_polygon_halfplane(poly, a, b, c):
    if not poly:
        return []
    out = []
    n = len(poly)
    for i in range(n):
        p1, p2 = poly[i], poly[(i + 1) % n]
        d1 = a * p1[0] + b * p1[1] + c
        d2 = a * p2[0] + b * p2[1] + c
        in1, in2 = d1 >= -1e-9, d2 >= -1e-9
        if in1 and in2:
            out.append(p2)
        elif in1 and not in2:
            t = d1 / (d1 - d2 + 1e-15)
            out.append([p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])])
        elif not in1 and in2:
            t = d1 / (d1 - d2 + 1e-15)
            out.append([p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])])
            out.append(p2)
    return out


def clip_polygon_circle(poly, radius, n_sides=56):
    for i in range(n_sides):
        ang = 2.0 * math.pi * i / n_sides
        poly = clip_polygon_halfplane(poly, -math.cos(ang), -math.sin(ang), radius)
        if not poly:
            return []
    return poly


def voronoi_finite_polygons_2d(vor, radius=10.0):
    new_regions = []
    new_vertices = vor.vertices.tolist()
    center = vor.points.mean(axis=0)
    all_ridges = {}
    for (p1, p2), (v1, v2) in zip(vor.ridge_points, vor.ridge_vertices):
        all_ridges.setdefault(p1, []).append((p2, v1, v2))
        all_ridges.setdefault(p2, []).append((p1, v1, v2))

    for p1, region in enumerate(vor.point_region):
        vertices = vor.regions[region]
        if all(v >= 0 for v in vertices):
            new_regions.append(vertices)
            continue
        ridges = all_ridges[p1]
        new_region = [v for v in vertices if v >= 0]
        for p2, v1, v2 in ridges:
            if v2 < 0:
                v1, v2 = v2, v1
            if v1 >= 0:
                continue
            t = vor.points[p2] - vor.points[p1]
            t /= np.linalg.norm(t)
            n = np.array([-t[1], t[0]])
            midpoint = vor.points[[p1, p2]].mean(axis=0)
            direction = np.sign(np.dot(midpoint - center, n)) * n
            far_point = vor.vertices[v2] + direction * radius
            new_region.append(len(new_vertices))
            new_vertices.append(far_point.tolist())
        vs = np.asarray([new_vertices[v] for v in new_region])
        c = vs.mean(axis=0)
        angles = np.arctan2(vs[:, 1] - c[1], vs[:, 0] - c[0])
        new_regions.append(np.array(new_region)[np.argsort(angles)].tolist())
    return new_regions, np.asarray(new_vertices)


def shell_surface_point_and_normal(theta, v_height, r_outer, h_total, bevel=0.105):
    """Hand-dipped glaze surface tightly echoing the underlying cream layers & delicate wax foot skirt!"""
    # Subtle organic glaze ripple + faint echo of the two plump cream filling bands underneath!
    cream_echo = (
        0.014 * math.exp(-((v_height - 0.32) / 0.075) ** 2) * (0.7 + 0.3 * math.sin(11.0 * theta))
        + 0.014 * math.exp(-((v_height - 0.69) / 0.075) ** 2) * (0.7 + 0.3 * math.sin(12.0 * theta))
    )
    undul = 0.006 * math.sin(3.0 * theta + 2.1 * v_height) + 0.004 * math.cos(5.0 * theta - 2.8 * v_height)

    if v_height > h_total - bevel:
        s = (v_height - (h_total - bevel)) / bevel
        ang = s * (math.pi * 0.5)
        r = (r_outer - bevel) + bevel * math.cos(ang) + undul * (1.0 - 0.6 * s)
        y = (h_total - bevel) + bevel * math.sin(ang)
        nr, ny = math.cos(ang), math.sin(ang)
    elif v_height < 0.055:
        s = (0.055 - v_height) / 0.055
        r = r_outer + 0.028 * (s ** 1.65) + undul
        y = max(0.003, v_height)
        nr, ny = 0.94, 0.34 * s
    else:
        r = r_outer + 0.008 * math.sin(math.pi * v_height / h_total) + cream_echo + undul
        y = v_height
        nr, ny = 1.0, 0.0

    pos = np.array([r * math.cos(theta), y, r * math.sin(theta)], dtype=np.float64)
    nrm = np.array([nr * math.cos(theta), ny, nr * math.sin(theta)], dtype=np.float64)
    nrm /= (np.linalg.norm(nrm) + 1e-12)
    return pos, nrm


def top_cap_height_and_normal(px, pz, h_shell, r_top_outer):
    """Delicately contour-draped top glaze leaving sculpted rosettes proud & visible on the top rim!"""
    def height_fn(x, z):
        rr = math.hypot(x, z)
        # Smooth gently domed glaze plateau covering the outer top ring (rosettes sit gracefully on top rim!)
        dome = 0.018 * max(0.0, 1.0 - (rr / (r_top_outer + 0.05)) ** 2)
        return h_shell + dome

    y = height_fn(px, pz)
    eps = 0.008
    dh_dx = (height_fn(px + eps, pz) - height_fn(px - eps, pz)) / (2.0 * eps)
    dh_dz = (height_fn(px, pz + eps) - height_fn(px, pz - eps)) / (2.0 * eps)
    nrm = np.array([-dh_dx, 1.0, -dh_dz], dtype=np.float64)
    nrm /= (np.linalg.norm(nrm) + 1e-12)
    return np.array([px, y, pz], dtype=np.float64), nrm


def extrude_shard_from_3d_ring(outer_ring, outer_normals, thickness, material):
    n = len(outer_ring)
    if n < 3:
        return None

    c_out = np.mean(outer_ring, axis=0)
    c_nrm = np.mean(outer_normals, axis=0)
    c_nrm /= (np.linalg.norm(c_nrm) + 1e-12)

    v0 = outer_ring[0] - c_out
    v1 = outer_ring[1] - c_out
    if np.dot(np.cross(v0, v1), c_nrm) < 0:
        outer_ring = outer_ring[::-1]
        outer_normals = outer_normals[::-1]

    inner_ring = [p - nrm * thickness for p, nrm in zip(outer_ring, outer_normals)]
    c_in = c_out - c_nrm * thickness

    verts, normals, uvs, faces = [], [], [], []

    for p, nrm in zip(outer_ring, outer_normals):
        verts.append(p)
        normals.append(nrm)
        uvs.append([0.5 + p[0] * 0.42, 0.5 + p[2] * 0.42])
    out_center_idx = len(verts)
    verts.append(c_out)
    normals.append(c_nrm)
    uvs.append([0.5 + c_out[0] * 0.42, 0.5 + c_out[2] * 0.42])

    for i in range(n):
        faces.append([out_center_idx, i, (i + 1) % n])

    in_start = len(verts)
    for p, nrm in zip(inner_ring, outer_normals):
        verts.append(p)
        normals.append(-nrm)
        uvs.append([0.5 + p[0] * 0.42, 0.5 + p[2] * 0.42])
    in_center_idx = len(verts)
    verts.append(c_in)
    normals.append(-c_nrm)
    uvs.append([0.5 + c_in[0] * 0.42, 0.5 + c_in[2] * 0.42])

    for i in range(n):
        faces.append([in_center_idx, in_start + (i + 1) % n, in_start + i])

    for i in range(n):
        j = (i + 1) % n
        p0, p1, p2, p3 = outer_ring[i], inner_ring[i], inner_ring[j], outer_ring[j]
        wn = np.cross(p1 - p0, p2 - p0)
        wn_norm = np.linalg.norm(wn)
        wn = wn / wn_norm if wn_norm > 1e-12 else c_nrm
        base = len(verts)
        verts.extend([p0, p1, p2, p3])
        normals.extend([wn, wn, wn, wn])
        uvs.extend([[0.0, 0.0], [0.0, 1.0], [1.0, 1.0], [1.0, 0.0]])
        faces.append([base, base + 1, base + 2])
        faces.append([base, base + 2, base + 3])

    centroid = c_out - c_nrm * (thickness * 0.45)
    v_arr = np.array(verts, dtype=np.float64) - centroid
    mesh = trimesh.Trimesh(
        vertices=v_arr,
        faces=np.array(faces, dtype=np.int64),
        vertex_normals=np.array(normals, dtype=np.float64),
        process=False,
    )
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=material)
    return mesh, centroid, c_nrm


def build_voronoi_shell_shards(shell_material):
    """Generate ~124 fine, thin, smoothly curved Voronoi crispy shell shards."""
    r_outer = CAKE_RADIUS + SHELL_GAP
    h_shell = CAKE_HEIGHT + 0.048
    bevel = 0.105
    circum = 2.0 * math.pi * r_outer

    rng = np.random.default_rng(2026)
    shards_out = []

    # Part A: Side wall + rounded shoulder (periodic in theta)
    cols, rows = 20, 5
    base_pts = []
    for r_i in range(rows):
        for c_i in range(cols):
            u = ((c_i + 0.5 + (0.38 if r_i % 2 else 0.0) + rng.uniform(-0.34, 0.34)) / cols) * circum
            u = u % circum
            v = ((r_i + 0.5 + rng.uniform(-0.32, 0.32)) / rows) * h_shell
            v = np.clip(v, 0.04, h_shell - 0.04)
            base_pts.append([u, v])
    base_pts = np.array(base_pts, dtype=np.float64)

    tiled = np.vstack([
        base_pts + np.array([-circum, 0.0]),
        base_pts,
        base_pts + np.array([circum, 0.0]),
    ])
    vor = Voronoi(tiled)
    regions, vertices = voronoi_finite_polygons_2d(vor, radius=5.0)

    n_base = len(base_pts)
    for idx in range(n_base):
        poly = vertices[regions[n_base + idx]].tolist()
        poly = clip_polygon_halfplane(poly, 0.0, 1.0, -0.004)
        poly = clip_polygon_halfplane(poly, 0.0, -1.0, h_shell)
        if len(poly) < 3:
            continue

        # Finer edge subdivision (0.08) -> buttery smooth cylinder curvature!
        sub_poly = []
        for i in range(len(poly)):
            p0, p1 = np.array(poly[i]), np.array(poly[(i + 1) % len(poly)])
            steps = max(1, int(math.ceil(float(np.linalg.norm(p1 - p0)) / 0.08)))
            for s in range(steps):
                t = s / steps
                sub_poly.append((p0 * (1.0 - t) + p1 * t).tolist())

        clean_poly = []
        for p in sub_poly:
            if not clean_poly or math.hypot(p[0] - clean_poly[-1][0], p[1] - clean_poly[-1][1]) > 1e-4:
                clean_poly.append(p)
        if len(clean_poly) < 3:
            continue

        ring_3d, nrms_3d = [], []
        for u_val, v_val in clean_poly:
            pos, nrm = shell_surface_point_and_normal(u_val / r_outer, v_val, r_outer, h_shell, bevel=bevel)
            ring_3d.append(pos)
            nrms_3d.append(nrm)

        res = extrude_shard_from_3d_ring(ring_3d, nrms_3d, SHELL_THICKNESS, shell_material)
        if res is None:
            continue
        mesh, centroid, normal = res
        zone = "shoulder" if centroid[1] > h_shell - bevel * 1.15 else "side"
        shards_out.append((mesh, centroid, normal, zone))

    # Part B: Top shoulder glaze shards wrapping around the rosettes cleanly
    r_top_outer = r_outer - bevel + 0.006
    r_straw_hole = 0.27

    top_pts = []
    for ring_r, count in [(0.42, 10), (0.74, 14)]:
        for k in range(count):
            ang = 2.0 * math.pi * (k + rng.uniform(-0.26, 0.26)) / count + (0.2 if ring_r > 0.5 else 0.0)
            rr = ring_r + rng.uniform(-0.06, 0.06)
            top_pts.append([rr * math.cos(ang), rr * math.sin(ang)])
    top_pts = np.array(top_pts, dtype=np.float64)

    vor_top = Voronoi(top_pts)
    top_regions, top_verts = voronoi_finite_polygons_2d(vor_top, radius=4.0)

    for reg in top_regions:
        poly = clip_polygon_circle(top_verts[reg].tolist(), r_top_outer, n_sides=56)
        if len(poly) < 3:
            continue

        adj_poly = []
        for px, pz in poly:
            rr = math.hypot(px, pz)
            if rr < r_straw_hole:
                if rr < 1e-6:
                    continue
                px *= r_straw_hole / rr
                pz *= r_straw_hole / rr
            adj_poly.append([px, pz])

        clean_poly = []
        for p in adj_poly:
            if not clean_poly or math.hypot(p[0] - clean_poly[-1][0], p[1] - clean_poly[-1][1]) > 1e-3:
                clean_poly.append(p)
        if len(clean_poly) < 3:
            continue

        ring_3d, nrms_3d = [], []
        for px, pz in clean_poly:
            pos, nrm = top_cap_height_and_normal(px, pz, h_shell, r_top_outer)
            ring_3d.append(pos)
            nrms_3d.append(nrm)

        res = extrude_shard_from_3d_ring(ring_3d, nrms_3d, SHELL_THICKNESS * 0.72, shell_material)
        if res is None:
            continue
        mesh, centroid, normal = res
        shards_out.append((mesh, centroid, normal, "top"))

    centroids = np.array([s[1] for s in shards_out])
    final_shards, meta_list = [], []
    for i, (mesh, centroid, normal, zone) in enumerate(shards_out):
        name = f"shell_shard_{i:03d}"
        dists = np.linalg.norm(centroids - centroid, axis=1)
        neighbors = [int(j) for j in np.argsort(dists)[1:7] if dists[j] < 0.42]
        final_shards.append((name, mesh, centroid))
        meta_list.append({
            "id": i,
            "name": name,
            "zone": zone,
            "centroid": [round(float(v), 5) for v in centroid],
            "normal": [round(float(v), 5) for v in normal],
            "neighbors": neighbors,
        })

    return final_shards, meta_list


# =============================================================================
# 4. ASSEMBLE PHOTOREALISTIC v3 STRAWBERRY CAKE GLB
# =============================================================================

def build_full_cake_model():
    print("[Cake v3 1/4] Baking 1024x1024 procedural PBR maps...")
    sponge_albedo, sponge_normal = generate_sponge_textures()
    shell_albedo, shell_normal = generate_shell_textures()

    sponge_mat = create_pbr_material("sponge_cake_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.86,
                                     base_image=sponge_albedo, normal_image=sponge_normal)
    cream_mat = create_pbr_material("whipped_cream_mat", [0.995, 0.990, 0.972, 1.0], roughness=0.28)
    seed_mat = create_pbr_material("strawberry_seed_mat", [0.96, 0.84, 0.46, 1.0], roughness=0.30)
    leaf_mat = create_pbr_material("strawberry_leaf_mat", [0.24, 0.56, 0.18, 1.0], roughness=0.38)
    shell_mat = create_pbr_material("crispy_shell_mat", [1.0, 0.985, 0.955, 0.95], roughness=0.12,
                                    metallic=0.01, base_image=shell_albedo, normal_image=shell_normal)

    scene = trimesh.Scene()

    print("[Cake v3 2/4] Sculpting organic 3-layer chiffon sponge, scalloped cream & lush top rosettes...")
    sponge_0 = make_beveled_disc(0.005, 0.255, CAKE_RADIUS * 0.965, bulge=0.022, sponge_rough=0.012, material=sponge_mat, seed=11)
    cream_0 = make_beveled_disc(0.230, 0.395, CAKE_RADIUS * 0.978, bulge=0.028, wave_amp=0.048, wave_freq=11, material=cream_mat, seed=12)
    sponge_1 = make_beveled_disc(0.370, 0.625, CAKE_RADIUS * 0.965, bulge=0.022, sponge_rough=0.012, material=sponge_mat, seed=13)
    cream_1 = make_beveled_disc(0.600, 0.765, CAKE_RADIUS * 0.978, bulge=0.028, wave_amp=0.048, wave_freq=12, material=cream_mat, seed=14)
    sponge_2 = make_beveled_disc(0.740, 0.995, CAKE_RADIUS * 0.962, bulge=0.020, sponge_rough=0.012, material=sponge_mat, seed=15)
    cream_top_bed = make_beveled_disc(0.968, 1.032, CAKE_RADIUS * 0.91, bulge=0.012, wave_amp=0.016, wave_freq=10, material=cream_mat, seed=16)

    for nm, m in [
        ("sponge_0", sponge_0), ("cream_mid_0", cream_0),
        ("sponge_1", sponge_1), ("cream_mid_1", cream_1),
        ("sponge_2", sponge_2), ("cream_top_bed", cream_top_bed),
    ]:
        scene.add_geometry(m, node_name=nm, geom_name=nm)

    # 10 lush star-tip whipped cream rosettes proudly crowning the top rim (just like Image 1 & 3!)
    rosettes = []
    for i in range(10):
        ang = 2.0 * math.pi * i / 10
        ros = make_cream_rosette(0.66 * math.cos(ang), 1.055, 0.66 * math.sin(ang),
                                 radius=0.168, height=0.155, twist_dir=(1.0 if i % 2 == 0 else -1.0),
                                 material=cream_mat)
        rosettes.append(ros)
    center_cushion = make_cream_rosette(0.0, 1.045, 0.0, radius=0.29, height=0.13, twist_dir=1.0, material=cream_mat)
    rosettes.append(center_cushion)
    all_rosettes = trimesh.util.concatenate(rosettes)
    scene.add_geometry(all_rosettes, node_name="cream_rosettes", geom_name="cream_rosettes")

    print("[Cake v4 3/4] Sculpting plump Amaou strawberry with texture-baked recessed dimples...")
    berry, calyx = make_strawberry(1.09, leaf_mat)
    scene.add_geometry(berry, node_name="strawberry_body", geom_name="strawberry_body")
    scene.add_geometry(calyx, node_name="strawberry_calyx", geom_name="strawberry_calyx")

    print("[Cake v3 4/4] Generating tightly-draped thin 3D Voronoi crispy shell shards...")
    shards, shard_meta = build_voronoi_shell_shards(shell_mat)
    for name, shard_mesh, centroid in shards:
        tf = trimesh.transformations.translation_matrix(centroid)
        scene.add_geometry(shard_mesh, node_name=name, geom_name=name, transform=tf)

    glb_path = MODEL_DIR / "strawberry_crispy_cake.glb"
    scene.export(glb_path)

    meta = {
        "work_id": "strawberry_cake",
        "model": "strawberry_crispy_cake.glb",
        "cake_radius": CAKE_RADIUS,
        "cake_height": CAKE_HEIGHT,
        "shard_count": len(shard_meta),
        "shards": shard_meta,
    }
    (MODEL_DIR / "cake_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Exported photorealistic Cake v3 GLB -> {glb_path} ({len(shard_meta)} shards, {glb_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_full_cake_model()
