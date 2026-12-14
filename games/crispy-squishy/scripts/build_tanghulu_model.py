"""
Photorealistic 3D Modeling Pipeline for Digital Crispy Squishy (數位脆皮捏捏)
Work #03: Crispy Tanghulu Skewer (冰糖脆皮糖葫蘆)

Sculpts a mouthwatering 4-fruit Tanghulu skewer standing cleanly in a tiny pastel ceramic holder:
- 4 individually named plump organic squishy fruits (`fruit_0`..`fruit_3`) with color-neutral juicy
  dimpled albedo + deep specular crater normal maps so the web studio can tint them into:
    * Classic Ruby Strawberries (with 3D golden seeds & green top calyx!)
    * Shine Muscat Emerald Grapes
    * Traditional Beijing Crimson Hawthorns
    * Mixed Fruit Party (Strawberry + Mandarin Orange + Shine Muscat + Blueberry on ONE skewer!)
    * Golden Amber Caramel Tanghulu
- Optional 3D golden berry seeds (`tanghulu_seeds`) & curling green calyx cap (`tanghulu_calyx`)
- Natural warm bamboo skewer (`bamboo_skewer`) + delicate pastel ceramic base (`tanghulu_stand`)
- Glossy crystal sugar drip collars (`sugar_bridge_*`) + ~132 exact spherical-Voronoi glass-candy
  outer shell shards (`shell_shard_000..`) wrapping all 4 fruits with razor-crisp refractive edges!
"""

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy.spatial import SphericalVoronoi
import trimesh

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "assets" / "models"
TEX_DIR = MODEL_DIR / "textures"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)

# 4 plump fruits stacked cleanly along a charming upright skewer!
# (y_center, radius_xz, radius_y, seed_id)
FRUIT_SPECS = [
    (0.38, 0.275, 0.235, 301),  # bottom fruit (fruit_0)
    (0.81, 0.285, 0.240, 302),  # lower-mid fruit (fruit_1)
    (1.24, 0.280, 0.238, 303),  # upper-mid fruit (fruit_2)
    (1.66, 0.265, 0.230, 304),  # top fruit (fruit_3)
]
SHELL_OFFSET = 0.022
SHELL_THICKNESS = 0.019


# =============================================================================
# 1. COLOR-NEUTRAL JUICY FRUIT & CRYSTAL GLASS-SUGAR PBR TEXTURES
# =============================================================================

def height_to_normal_map(height_arr, strength=4.5):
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


def generate_tanghulu_textures():
    """Color-neutral juicy fruit luminance + dimple normal map, bamboo grain, and glassy sugar ripples."""
    size = 512
    rng = np.random.default_rng(888)

    # A. Neutral juicy fruit luminance (slightly brighter at top shoulder, richer toward bottom)
    y = np.linspace(0.0, 1.0, size)[:, None]
    low = smooth_noise_2d(rng, 20, size)
    fine = smooth_noise_2d(rng, 96, size)
    lum = np.interp(y, [0.0, 0.2, 0.8, 1.0], [250, 244, 232, 212]) + low * 14.0 + fine * 5.0
    lum_u8 = np.clip(lum, 160, 255).astype(np.uint8)
    fruit_albedo = Image.fromarray(np.stack([lum_u8, lum_u8, lum_u8], axis=-1), mode="RGB")

    # Juicy subtle fruit micro-dimple normal map
    h_fruit = 0.72 + low * 0.14 + fine * 0.08
    fruit_normal = height_to_normal_map(h_fruit, strength=2.6)

    # B. Crystal caramelized sugar glaze subtle molten-drip ripple normal map
    g_low = smooth_noise_2d(rng, 14, size)
    g_med = smooth_noise_2d(rng, 40, size)
    # Slight vertical glassy drip ripples
    drip = np.sin(np.linspace(0, 10 * math.pi, size)[None, :]) * 0.06
    sugar_normal = height_to_normal_map(0.5 + g_low * 0.28 + g_med * 0.10 + drip, strength=2.0)

    # C. Natural bamboo skewer wood grain albedo
    w_noise = smooth_noise_2d(rng, 8, size)
    streaks = rng.normal(0, 1, (16, 128)).astype(np.float32)
    streaks_img = Image.fromarray(((streaks - streaks.min()) / (streaks.max() - streaks.min()) * 255).astype(np.uint8))
    streaks_arr = np.asarray(streaks_img.resize((size, size), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0 - 0.5
    b_arr = np.zeros((size, size, 3), dtype=np.float32)
    b_arr[:, :, 0] = 228.0 + streaks_arr * 22.0 + w_noise * 10.0
    b_arr[:, :, 1] = 194.0 + streaks_arr * 20.0 + w_noise * 10.0
    b_arr[:, :, 2] = 142.0 + streaks_arr * 16.0 + w_noise * 8.0
    bamboo_albedo = Image.fromarray(np.clip(b_arr, 0, 255).astype(np.uint8), mode="RGB")

    fruit_albedo.save(TEX_DIR / "tanghulu_fruit_albedo.png")
    fruit_normal.save(TEX_DIR / "tanghulu_fruit_normal.png")
    sugar_normal.save(TEX_DIR / "tanghulu_sugar_normal.png")
    bamboo_albedo.save(TEX_DIR / "bamboo_albedo.png")
    return fruit_albedo, fruit_normal, sugar_normal, bamboo_albedo


def create_pbr_material(name, base_color, roughness=0.3, metallic=0.0,
                        base_image=None, normal_image=None):
    kwargs = dict(name=name, baseColorFactor=base_color, roughnessFactor=roughness, metallicFactor=metallic)
    if base_image is not None:
        kwargs["baseColorTexture"] = base_image
    if normal_image is not None:
        kwargs["normalTexture"] = normal_image
    return trimesh.visual.material.PBRMaterial(**kwargs)


# =============================================================================
# 2. PLUMP FRUITS, 3D SEEDS, CALYX, BAMBOO SKEWER & CERAMIC BASE
# =============================================================================

def fruit_surface_point(ux, uy, uz, yc, rxz, ry, rng_phase=0.0):
    """Map unit sphere direction (ux, uy, uz) onto a plump, slightly organic heart-berry globe."""
    theta = math.atan2(uz, ux)
    # Subtle plump berry taper (slightly wider near middle-bottom, soft shoulder near top!)
    taper = 1.0 - 0.08 * uy + 0.03 * math.cos(2.0 * theta + rng_phase)
    # Softly flatten poles slightly where fruits touch on the skewer
    x = ux * rxz * taper
    z = uz * rxz * taper
    y = yc + uy * ry
    return np.array([x, y, z], dtype=np.float64)


def make_plump_fruit(yc, rxz, ry, material, seed_id):
    """High-res plump organic fruit with subtle dimples & clean smooth normals."""
    rng = np.random.default_rng(seed_id)
    phase = rng.uniform(0, 6.28)
    n_u, n_v = 72, 48

    # Fibonacci seed coordinates (for optional 3D strawberry seeds!)
    seed_coords = []
    n_seeds = 48
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n_seeds):
        t = (i + 0.5) / n_seeds
        # Keep seeds in middle band avoiding skewer poles
        uy = 0.72 - 1.44 * t
        th = (i * golden + phase) % (2.0 * math.pi)
        seed_coords.append((uy, th))

    verts, uvs, faces = [], [], []
    for iv in range(n_v + 1):
        v = iv / n_v
        phi = v * math.pi  # 0 at top pole, pi at bottom pole
        uy = math.cos(phi)
        sin_p = math.sin(phi)
        for iu in range(n_u):
            u = iu / n_u
            theta = 2.0 * math.pi * u
            ux, uz = sin_p * math.cos(theta), sin_p * math.sin(theta)
            pt = fruit_surface_point(ux, uy, uz, yc, rxz, ry, phase)

            # Subtle organic surface softness + gentle dimples at seed sites
            dimple = 0.0
            for suy, sth in seed_coords:
                dy = (uy - suy) * 1.6
                dth = math.atan2(math.sin(theta - sth), math.cos(theta - sth)) * max(0.25, sin_p)
                d2 = dy * dy + dth * dth
                if d2 < 0.032:
                    dimple += 0.008 * math.exp(-d2 / 0.0055)
            radial = np.array([ux, uy * 0.6, uz])
            pt -= radial * dimple

            verts.append(pt)
            uvs.append([u * 1.5, v])

    for iv in range(n_v):
        r0, r1 = iv * n_u, (iv + 1) * n_u
        for iu in range(n_u):
            inext = (iu + 1) % n_u
            a, b, c, d = r0 + iu, r0 + inext, r1 + inext, r1 + iu
            # Ensure outward CCW winding (right-hand rule pointing radially away from fruit center)
            faces.append([a, b, c])
            faces.append([a, c, d])

    mesh = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64),
                           faces=np.array(faces, dtype=np.int64), process=False)
    # Verify outward normals explicitly against radial vector from fruit center (0, yc, 0)
    center = np.array([0.0, yc, 0.0])
    v_rad = mesh.vertices - center
    if float(np.mean(np.sum(mesh.vertex_normals * v_rad, axis=1))) < 0.0:
        mesh.invert()
    mesh = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces,
                           vertex_normals=mesh.vertex_normals.copy(), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=material)

    # Build 3D seeds for this fruit
    seed_meshes = []
    base_seed = trimesh.creation.icosphere(subdivisions=1, radius=0.0105)
    base_seed.apply_scale([0.72, 1.4, 0.55])
    for suy, sth in seed_coords:
        sin_p = math.sqrt(max(0.0, 1.0 - suy * suy))
        ux, uz = sin_p * math.cos(sth), sin_p * math.sin(sth)
        pos = fruit_surface_point(ux, suy, uz, yc, rxz - 0.004, ry - 0.004, phase)
        sm = base_seed.copy()
        sm.apply_transform(trimesh.transformations.rotation_matrix(-sth + math.pi * 0.5, [0, 1, 0]))
        sm.apply_translation(pos)
        seed_meshes.append(sm)

    return mesh, seed_meshes, phase


def make_top_calyx_collar(y_base, leaf_mat):
    """Cute decorative 7-leaf strawberry calyx collar crowning the top fruit beneath the bamboo tip."""
    parts = []
    n_leaves = 7
    for i in range(n_leaves):
        ang = 2.0 * math.pi * i / n_leaves + (0.08 if i % 2 else -0.06)
        leaf_len = 0.165 + 0.02 * (i % 2)
        leaf_w = 0.058
        l_verts, l_faces = [], []
        segs = 8
        for s_i in range(segs + 1):
            t = s_i / segs
            w_t = leaf_w * math.sin(math.pi * (t ** 0.72))
            rad = 0.035 + t * leaf_len
            ly = y_base + 0.018 * math.sin(math.pi * t) - 0.062 * (t ** 1.8) + 0.018 * max(0.0, t - 0.65)
            ca, sa = math.cos(ang), math.sin(ang)
            px, pz = -sa, ca
            thick = 0.010 * (1.0 - 0.5 * t)
            l_verts.extend([
                [rad * ca - w_t * px, ly, rad * sa - w_t * pz],
                [rad * ca, ly + thick, rad * sa],
                [rad * ca + w_t * px, ly, rad * sa + w_t * pz],
                [rad * ca, ly - thick * 0.7, rad * sa],
            ])
        for s_i in range(segs):
            b0, b1 = s_i * 4, (s_i + 1) * 4
            for k in range(4):
                kn = (k + 1) % 4
                l_faces.append([b0 + k, b0 + kn, b1 + kn])
                l_faces.append([b0 + k, b1 + kn, b1 + k])
        lm = trimesh.Trimesh(vertices=np.array(l_verts), faces=np.array(l_faces), process=False)
        lm.fix_normals()
        parts.append(lm)

    calyx = trimesh.util.concatenate(parts)
    calyx = trimesh.Trimesh(vertices=calyx.vertices, faces=calyx.faces,
                            vertex_normals=calyx.vertex_normals.copy(), process=False)
    calyx.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(calyx.vertices), 2)), material=leaf_mat)
    return calyx


def make_bamboo_skewer_and_stand(bamboo_mat, stand_mat):
    """Natural tapered bamboo skewer + cute matte-cream Japanese ceramic mini stand."""
    # Skewer shaft from y=0.05 to y=2.06 with pointed tip at top
    n_u = 18
    profile = [
        (0.026, 0.04),
        (0.026, 1.94),
        (0.018, 2.02),
        (0.004, 2.09),
    ]
    verts, uvs, faces = [], [], []
    for r_i, (rad, py) in enumerate(profile):
        for iu in range(n_u):
            th = 2.0 * math.pi * iu / n_u
            verts.append([rad * math.cos(th), py, rad * math.sin(th)])
            uvs.append([iu / n_u, py * 0.5])
    top_idx = len(verts)
    verts.append([0.0, 2.10, 0.0])
    uvs.append([0.5, 1.0])

    for r_i in range(len(profile) - 1):
        row0, row1 = r_i * n_u, (r_i + 1) * n_u
        for iu in range(n_u):
            inext = (iu + 1) % n_u
            a, b, c, d = row0 + iu, row0 + inext, row1 + inext, row1 + iu
            faces.append([a, d, c])
            faces.append([a, c, b])
    last_row = (len(profile) - 1) * n_u
    for iu in range(n_u):
        inext = (iu + 1) % n_u
        faces.append([top_idx, last_row + inext, last_row + iu])

    skewer = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    skewer.fix_normals()
    skewer = trimesh.Trimesh(vertices=skewer.vertices, faces=skewer.faces,
                             vertex_normals=skewer.vertex_normals.copy(), process=False)
    skewer.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs), material=bamboo_mat)

    # Cute low ceramic holder dish at base (y = 0.0 to 0.14) so Tanghulu stands proudly on desk mat!
    n_s = 48
    stand_prof = [
        (0.001, 0.002),
        (0.32, 0.002),
        (0.36, 0.025),
        (0.35, 0.068),
        (0.28, 0.092),
        (0.14, 0.118),
        (0.055, 0.138),
        (0.026, 0.132),
    ]
    sv, suv, sf = [], [], []
    for r_i, (rad, py) in enumerate(stand_prof):
        for iu in range(n_s):
            th = 2.0 * math.pi * iu / n_s
            sv.append([rad * math.cos(th), py, rad * math.sin(th)])
            suv.append([iu / n_s, r_i / len(stand_prof)])
    for r_i in range(len(stand_prof) - 1):
        row0, row1 = r_i * n_s, (r_i + 1) * n_s
        for iu in range(n_s):
            inext = (iu + 1) % n_s
            a, b, c, d = row0 + iu, row0 + inext, row1 + inext, row1 + iu
            sf.append([a, d, c])
            sf.append([a, c, b])
    stand = trimesh.Trimesh(vertices=np.array(sv), faces=np.array(sf), process=False)
    stand.fix_normals()
    stand = trimesh.Trimesh(vertices=stand.vertices, faces=stand.faces,
                            vertex_normals=stand.vertex_normals.copy(), process=False)
    stand.visual = trimesh.visual.TextureVisuals(uv=np.array(suv), material=stand_mat)
    return skewer, stand


# =============================================================================
# 3. EXACT SPHERICAL-VORONOI CRYSTAL GLASS-SUGAR SHELL SHARDS!
# =============================================================================

def fibonacci_sphere_points(n, rng, jitter=0.14):
    pts = []
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n):
        y = 1.0 - 2.0 * (i + 0.5) / n
        r = math.sqrt(max(0.0, 1.0 - y * y))
        th = i * golden
        p = np.array([r * math.cos(th), y, r * math.sin(th)], dtype=np.float64)
        p += rng.normal(0.0, jitter, 3)
        p /= np.linalg.norm(p)
        pts.append(p)
    return np.array(pts, dtype=np.float64)


def extrude_spherical_sugar_shard(dir_ring, center_dir, yc, rxz, ry, phase, thickness, material):
    """
    Build TWO cleanly separated meshes sharing the exact same centroid:
      1) `outer_mesh`: Single-sided smooth curved outer glass skin (exact shared vertices & smooth analytic
         normals -> 100% seamless mirror-smooth transparent crystal coat with ZERO grid lines when intact!)
      2) `wall_mesh`:  Extruded thick fracture walls + inner face (kept hidden when intact, revealed the
         instant a shard cracks -> sparkling crisp broken glass edges ONLY where fractured!)
    """
    sub_dirs = []
    m = len(dir_ring)
    for i in range(m):
        d0, d1 = dir_ring[i], dir_ring[(i + 1) % m]
        steps = max(1, int(math.ceil(float(np.linalg.norm(d1 - d0)) / 0.16)))
        for s in range(steps):
            t = s / steps
            dm = d0 * (1.0 - t) + d1 * t
            dm /= (np.linalg.norm(dm) + 1e-12)
            sub_dirs.append(dm)

    n = len(sub_dirs)
    if n < 3:
        return None

    r_out_xz = rxz + SHELL_OFFSET
    r_out_y = ry + SHELL_OFFSET

    outer_ring, outer_nrms = [], []
    for d in sub_dirs:
        drip_extra = 0.010 * max(0.0, -d[1]) ** 1.5
        p = fruit_surface_point(d[0], d[1], d[2], yc, r_out_xz + drip_extra, r_out_y + drip_extra * 0.6, phase)
        nrm = np.array([d[0] / r_out_xz, d[1] / r_out_y, d[2] / r_out_xz], dtype=np.float64)
        nrm /= (np.linalg.norm(nrm) + 1e-12)
        outer_ring.append(p)
        outer_nrms.append(nrm)

    drip_c = 0.010 * max(0.0, -center_dir[1]) ** 1.5
    c_out = fruit_surface_point(center_dir[0], center_dir[1], center_dir[2], yc,
                                r_out_xz + drip_c, r_out_y + drip_c * 0.6, phase)
    c_nrm = np.array([center_dir[0] / r_out_xz, center_dir[1] / r_out_y, center_dir[2] / r_out_xz], dtype=np.float64)
    c_nrm /= (np.linalg.norm(c_nrm) + 1e-12)

    v0 = outer_ring[0] - c_out
    v1 = outer_ring[1] - c_out
    if np.dot(np.cross(v0, v1), c_nrm) < 0:
        outer_ring = outer_ring[::-1]
        outer_nrms = outer_nrms[::-1]

    centroid = c_out - c_nrm * (thickness * 0.45)

    # 1) Smooth seamless outer crystal glass skin
    o_verts, o_nrms, o_uvs, o_faces = [], [], [], []
    for p, nrm in zip(outer_ring, outer_nrms):
        o_verts.append(p)
        o_nrms.append(nrm)
        o_uvs.append([0.5 + math.atan2(p[2], p[0]) / (2 * math.pi), 0.5 + (p[1] - yc) * 1.4])
    o_verts.append(c_out)
    o_nrms.append(c_nrm)
    o_uvs.append([0.5, 0.5])
    for i in range(n):
        o_faces.append([n, i, (i + 1) % n])

    outer_mesh = trimesh.Trimesh(
        vertices=np.array(o_verts, dtype=np.float64) - centroid,
        faces=np.array(o_faces, dtype=np.int64),
        vertex_normals=np.array(o_nrms, dtype=np.float64),
        process=False,
    )
    outer_mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(o_uvs, dtype=np.float64), material=material)

    # 2) Thick crisp fracture walls + inner glass face (toggled visible ONLY on cracked/hairline shards!)
    inner_ring = [p - nrm * thickness for p, nrm in zip(outer_ring, outer_nrms)]
    c_in = c_out - c_nrm * thickness
    w_verts, w_nrms, w_uvs, w_faces = [], [], [], []

    for p, nrm in zip(inner_ring, outer_nrms):
        w_verts.append(p)
        w_nrms.append(-nrm)
        w_uvs.append([0.5 + math.atan2(p[2], p[0]) / (2 * math.pi), 0.5 + (p[1] - yc) * 1.4])
    in_c = len(w_verts)
    w_verts.append(c_in)
    w_nrms.append(-c_nrm)
    w_uvs.append([0.5, 0.5])
    for i in range(n):
        w_faces.append([in_c, (i + 1) % n, i])

    for i in range(n):
        j = (i + 1) % n
        p0, p1, p2, p3 = outer_ring[i], inner_ring[i], inner_ring[j], outer_ring[j]
        wn = np.cross(p1 - p0, p2 - p0)
        wn_n = np.linalg.norm(wn)
        wn = wn / wn_n if wn_n > 1e-12 else c_nrm
        base = len(w_verts)
        w_verts.extend([p0, p1, p2, p3])
        w_nrms.extend([wn, wn, wn, wn])
        w_uvs.extend([[0, 0], [0, 1], [1, 1], [1, 0]])
        w_faces.append([base, base + 1, base + 2])
        w_faces.append([base, base + 2, base + 3])

    wall_mesh = trimesh.Trimesh(
        vertices=np.array(w_verts, dtype=np.float64) - centroid,
        faces=np.array(w_faces, dtype=np.int64),
        vertex_normals=np.array(w_nrms, dtype=np.float64),
        process=False,
    )
    wall_mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(w_uvs, dtype=np.float64), material=material)

    return outer_mesh, wall_mesh, centroid, c_nrm


def build_all_sugar_shell_shards(fruit_phases, sugar_mat):
    """Generate 128 seamless spherical Voronoi crystal glass-sugar shards (outer skin + toggleable fracture walls)."""
    shards_out = []
    for f_idx, ((yc, rxz, ry, seed_id), phase) in enumerate(zip(FRUIT_SPECS, fruit_phases)):
        rng = np.random.default_rng(4000 + seed_id)
        pts = fibonacci_sphere_points(32, rng, jitter=0.12)
        sv = SphericalVoronoi(pts)
        sv.sort_vertices_of_regions()

        for p_idx, region in enumerate(sv.regions):
            dir_ring = [sv.vertices[vi] for vi in region]
            c_dir = pts[p_idx]
            res = extrude_spherical_sugar_shard(
                dir_ring, c_dir, yc, rxz, ry, phase, SHELL_THICKNESS, sugar_mat
            )
            if res is None:
                continue
            outer_m, wall_m, centroid, nrm = res
            shards_out.append((outer_m, wall_m, centroid, nrm, f"fruit_{f_idx}"))

    centroids = np.array([s[2] for s in shards_out])
    final_shards, meta_list = [], []
    for i, (outer_m, wall_m, centroid, normal, zone) in enumerate(shards_out):
        name = f"shell_shard_{i:03d}"
        wall_name = f"shell_wall_{i:03d}"
        dists = np.linalg.norm(centroids - centroid, axis=1)
        neighbors = [int(j) for j in np.argsort(dists)[1:7] if dists[j] < 0.26]
        final_shards.append((name, wall_name, outer_m, wall_m, centroid))
        meta_list.append({
            "id": i,
            "name": name,
            "wall_name": wall_name,
            "zone": zone,
            "centroid": [round(float(v), 5) for v in centroid],
            "normal": [round(float(v), 5) for v in normal],
            "neighbors": neighbors,
        })
    return final_shards, meta_list


# =============================================================================
# 4. ASSEMBLE PHOTOREALISTIC TANGHULU GLB
# =============================================================================

def build_full_tanghulu_model():
    print("[Tanghulu 1/4] Baking juicy fruit, crystal sugar & bamboo PBR textures...")
    fruit_alb, fruit_nrm, sugar_nrm, bamboo_alb = generate_tanghulu_textures()

    fruit_mat = create_pbr_material("tanghulu_fruit_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.22,
                                    base_image=fruit_alb, normal_image=fruit_nrm)
    seed_mat = create_pbr_material("tanghulu_seed_mat", [0.97, 0.85, 0.45, 1.0], roughness=0.30)
    leaf_mat = create_pbr_material("tanghulu_leaf_mat", [0.24, 0.56, 0.19, 1.0], roughness=0.38)
    bamboo_mat = create_pbr_material("bamboo_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.62, base_image=bamboo_alb)
    stand_mat = create_pbr_material("stand_mat", [0.97, 0.94, 0.90, 1.0], roughness=0.34)
    sugar_mat = create_pbr_material("tanghulu_sugar_mat", [1.0, 0.99, 0.95, 0.48], roughness=0.05,
                                    normal_image=sugar_nrm)

    scene = trimesh.Scene()

    print("[Tanghulu 2/4] Sculpting 4 plump squishy fruits + 3D berry seeds + top calyx...")
    all_seeds = []
    fruit_phases = []
    for idx, (yc, rxz, ry, seed_id) in enumerate(FRUIT_SPECS):
        f_mesh, seeds_list, phase = make_plump_fruit(yc, rxz, ry, fruit_mat, seed_id)
        name = f"fruit_{idx}"
        scene.add_geometry(f_mesh, node_name=name, geom_name=name)
        all_seeds.extend(seeds_list)
        fruit_phases.append(phase)

    seeds_combined = trimesh.util.concatenate(all_seeds)
    seeds_combined.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(seeds_combined.vertices), 2)), material=seed_mat)
    scene.add_geometry(seeds_combined, node_name="tanghulu_seeds", geom_name="tanghulu_seeds")

    calyx = make_top_calyx_collar(FRUIT_SPECS[-1][0] + FRUIT_SPECS[-1][2] - 0.015, leaf_mat)
    scene.add_geometry(calyx, node_name="tanghulu_calyx", geom_name="tanghulu_calyx")

    print("[Tanghulu 3/4] Sculpting natural bamboo skewer & ceramic mini stand...")
    skewer, stand = make_bamboo_skewer_and_stand(bamboo_mat, stand_mat)
    scene.add_geometry(skewer, node_name="bamboo_skewer", geom_name="bamboo_skewer")
    scene.add_geometry(stand, node_name="tanghulu_stand", geom_name="tanghulu_stand")

    print("[Tanghulu 4/4] Generating 128 seamless crystal glass-sugar shards (outer skin + hidden fracture walls)...")
    shards, shard_meta = build_all_sugar_shell_shards(fruit_phases, sugar_mat)
    for name, wall_name, outer_m, wall_m, centroid in shards:
        tf = trimesh.transformations.translation_matrix(centroid)
        scene.add_geometry(outer_m, node_name=name, geom_name=name, transform=tf)
        scene.add_geometry(wall_m, node_name=wall_name, geom_name=wall_name, transform=tf)

    glb_path = MODEL_DIR / "tanghulu.glb"
    scene.export(glb_path)

    meta = {
        "work_id": "tanghulu",
        "model": "tanghulu.glb",
        "shard_count": len(shard_meta),
        "shards": shard_meta,
    }
    (MODEL_DIR / "tanghulu_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Exported photorealistic Tanghulu GLB -> {glb_path} ({len(shard_meta)} shards, {glb_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_full_tanghulu_model()
