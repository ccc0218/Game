"""
Photorealistic 3D Modeling Pipeline for Digital Crispy Squishy (數位脆皮捏捏)
Work #06: Crispy Chocolate-Coated Ice Cream Popsicle (脆皮雪糕冰棒)

Sculpts a plump artisan Magnum-style rounded-arch ice cream bar standing upright on a birch stick:
- Soft velvety squishy gelato core (`popsicle_core`) with smooth rounded-pill arch profile, subtle
  organic swirl/scoop ripple normal map & neutral luminance albedo for 5 live ice-cream flavors!
- Smooth natural birch wooden popsicle stick (`popsicle_stick`) + minimalist pastel ceramic base
- ~114 exact-clipped thickened 3D Voronoi chilled crispy outer shell shards (`shell_shard_000..`)
  wrapping front, back, sides, and rounded top arch cleanly with zero gaps when intact!
- ~78 crunchy 3D roasted almond / crumble nib positions stored per parent shard ID in
  `popsicle_metadata.json` so almond bits ride & tumble off attached to their broken chocolate shards!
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

# Plump Magnum-style ice cream bar proportions (Width ~0.88, Height ~1.22, Depth ~0.44)
BAR_Y_CENTER = 1.08
BAR_HALF_X = 0.44
BAR_HALF_Y = 0.60
BAR_HALF_Z = 0.22
SHELL_OFFSET = 0.022
SHELL_THICKNESS = 0.022


# =============================================================================
# 1. PHOTOREALISTIC VELVETY GELATO, FROSTED GLAZE & BIRCH WOOD PBR TEXTURES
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


def generate_popsicle_textures():
    """Color-neutral creamy gelato swirl texture, chilled chocolate-glaze ripple, and birch wood grain."""
    size = 512
    rng = np.random.default_rng(606)

    # A. Soft velvety gelato / ice cream core (subtle fine frozen micro-crystals + soft creamy scoop waves)
    low = smooth_noise_2d(rng, 18, size)
    med = smooth_noise_2d(rng, 56, size)
    fine = smooth_noise_2d(rng, 160, size)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    swirl = np.sin(yy * 14.0 + np.sin(xx * 6.28) * 1.4) * 0.04
    lum = np.clip(244.0 + low * 10.0 + med * 6.0 + fine * 6.0 + swirl * 40.0, 200, 255).astype(np.uint8)
    core_albedo = Image.fromarray(np.stack([lum, lum, lum], axis=-1), mode="RGB")
    core_normal = height_to_normal_map(0.6 + low * 0.16 + med * 0.12 + fine * 0.14 + swirl, strength=3.4)

    # B. Chilled crisp chocolate/ice glaze coat (subtle glossy dip waves + tiny frosted sheen)
    g_low = smooth_noise_2d(rng, 16, size)
    g_fine = smooth_noise_2d(rng, 96, size)
    g_lum = np.clip(248.0 + g_low * 6.0 + g_fine * 4.0, 224, 255).astype(np.uint8)
    glaze_albedo = Image.fromarray(np.stack([g_lum, g_lum, g_lum], axis=-1), mode="RGB")
    glaze_normal = height_to_normal_map(0.5 + g_low * 0.30 + g_fine * 0.10, strength=1.8)

    # C. Smooth birch popsicle stick wood grain
    streaks = rng.normal(0, 1, (14, 128)).astype(np.float32)
    s_img = Image.fromarray(((streaks - streaks.min()) / (streaks.max() - streaks.min()) * 255).astype(np.uint8))
    s_arr = np.asarray(s_img.resize((size, size), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0 - 0.5
    wood = np.zeros((size, size, 3), dtype=np.float32)
    wood[:, :, 0] = 234.0 + s_arr * 22.0
    wood[:, :, 1] = 202.0 + s_arr * 20.0
    wood[:, :, 2] = 158.0 + s_arr * 18.0
    wood_albedo = Image.fromarray(np.clip(wood, 0, 255).astype(np.uint8), mode="RGB")

    core_albedo.save(TEX_DIR / "popsicle_core_albedo.png")
    core_normal.save(TEX_DIR / "popsicle_core_normal.png")
    glaze_albedo.save(TEX_DIR / "popsicle_glaze_albedo.png")
    glaze_normal.save(TEX_DIR / "popsicle_glaze_normal.png")
    wood_albedo.save(TEX_DIR / "popsicle_wood_albedo.png")
    return core_albedo, core_normal, glaze_albedo, glaze_normal, wood_albedo


def create_pbr_material(name, base_color, roughness=0.5, metallic=0.0,
                        base_image=None, normal_image=None):
    kwargs = dict(name=name, baseColorFactor=base_color, roughnessFactor=roughness, metallicFactor=metallic)
    if base_image is not None:
        kwargs["baseColorTexture"] = base_image
    if normal_image is not None:
        kwargs["normalTexture"] = normal_image
    return trimesh.visual.material.PBRMaterial(**kwargs)


# =============================================================================
# 2. ROUNDED-ARCH MAGNUM POPSICLE SUPERQUADRIC SURFACE
# =============================================================================

def popsicle_surface_point_and_normal(ux, uy, uz, offset=0.0):
    """
    Map unit-sphere direction (ux, uy, uz) smoothly onto a plump rounded-arch Magnum ice cream bar:
    - Rounded arch crown at the top (uy > 0), softly squared plump pillow shoulders at bottom (uy < 0)
    - Smooth superellipsoid cushion cross-section with zero sharp creases!
    """
    # Normalize with superellipsoid exponent p -> gives iconic plump rounded-rectangle popsicle shape!
    # Top half slightly rounder arch (p_xy = 2.6), bottom half gently fuller squared bar (p_xy = 3.8)
    blend_bot = max(0.0, min(1.0, (-uy + 0.35) / 0.9))
    p_xy = 2.55 + 1.35 * blend_bot
    p_z = 2.75

    hx = BAR_HALF_X + offset
    hy = BAR_HALF_Y + offset
    hz = BAR_HALF_Z + offset

    # Subtle gentle taper slightly narrower toward top arch (iconic Magnum silhouette!)
    top_taper = 1.0 - 0.065 * max(0.0, uy)

    def eval_pt(dx, dy, dz):
        # Project unit direction onto superellipsoid surface: (|x/hx|^p + |y/hy|^p)^(pz/p) + |z/hz|^pz = 1
        ax, ay, az = abs(dx), abs(dy), abs(dz)
        s_xy = math.pow(ax ** p_xy + ay ** p_xy + 1e-12, 1.0 / p_xy)
        denom = math.pow(s_xy ** p_z + az ** p_z + 1e-12, 1.0 / p_z)
        px = (dx / denom) * hx * top_taper
        py = BAR_Y_CENTER + (dy / denom) * hy
        pz = (dz / denom) * hz
        return np.array([px, py, pz], dtype=np.float64)

    pos = eval_pt(ux, uy, uz)

    # Analytic-like smooth outward normal via tiny tangent perturbations on the unit sphere
    up = np.array([0.0, 1.0, 0.0]) if abs(uy) < 0.95 else np.array([1.0, 0.0, 0.0])
    dvec = np.array([ux, uy, uz], dtype=np.float64)
    t1 = np.cross(dvec, up)
    t1 /= (np.linalg.norm(t1) + 1e-12)
    t2 = np.cross(dvec, t1)

    eps = 0.008
    d1 = dvec + t1 * eps
    d1 /= np.linalg.norm(d1)
    d2 = dvec + t2 * eps
    d2 /= np.linalg.norm(d2)

    p1 = eval_pt(d1[0], d1[1], d1[2])
    p2 = eval_pt(d2[0], d2[1], d2[2])
    nrm = np.cross(p1 - pos, p2 - pos)
    if np.dot(nrm, pos - np.array([0.0, BAR_Y_CENTER, 0.0])) < 0:
        nrm = -nrm
    nrm /= (np.linalg.norm(nrm) + 1e-12)
    return pos, nrm


def make_popsicle_gelato_core(core_mat):
    """High-res smooth plump squishy gelato core."""
    n_u, n_v = 84, 56
    verts, uvs, faces = [], [], []

    for iv in range(n_v + 1):
        v = iv / n_v
        phi = v * math.pi
        uy = math.cos(phi)
        sp = math.sin(phi)
        for iu in range(n_u):
            u = iu / n_u
            th = 2.0 * math.pi * u
            ux, uz = sp * math.cos(th), sp * math.sin(th)
            pos, _ = popsicle_surface_point_and_normal(ux, uy, uz, offset=0.0)
            verts.append(pos)
            uvs.append([u * 2.0, v * 1.5])

    for iv in range(n_v):
        r0, r1 = iv * n_u, (iv + 1) * n_u
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            a, b, c, d = r0 + iu, r0 + iun, r1 + iun, r1 + iu
            faces.append([a, b, c])
            faces.append([a, c, d])

    mesh = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64),
                           faces=np.array(faces, dtype=np.int64), process=False)
    center = np.array([0.0, BAR_Y_CENTER, 0.0])
    if float(np.mean(np.sum(mesh.vertex_normals * (mesh.vertices - center), axis=1))) < 0.0:
        mesh.invert()
    mesh = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces,
                           vertex_normals=mesh.vertex_normals.copy(), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=core_mat)
    return mesh


def make_popsicle_stick_and_stand(wood_mat, stand_mat):
    """Rounded flat birch wooden popsicle stick + minimalist matte-cream resting stand."""
    # Flat-rounded stadium cross-section stick (width 0.135, depth 0.032, y = 0.04 .. 0.56)
    n_u = 28
    n_y = 8
    y0, y1 = 0.04, 0.56
    hw, hd = 0.068, 0.017

    verts, uvs, faces = [], [], []
    verts.append([0.0, y0, 0.0])
    uvs.append([0.5, 0.0])

    for iy in range(n_y + 1):
        s = iy / n_y
        yy = y0 + s * (y1 - y0)
        # Cute rounded bottom edge of popsicle stick
        round_w = 1.0 if s > 0.10 else math.sqrt(max(0.04, 1.0 - ((0.10 - s) / 0.10) ** 2))
        for iu in range(n_u):
            th = 2.0 * math.pi * iu / n_u
            # Stadium / superellipse cross-section
            ct, st = math.cos(th), math.sin(th)
            sx = math.copysign(abs(ct) ** 0.55, ct) * hw * round_w
            sz = math.copysign(abs(st) ** 0.70, st) * hd
            verts.append([sx, yy, sz])
            uvs.append([iu / n_u, s])

    top_c = len(verts)
    verts.append([0.0, y1, 0.0])
    uvs.append([0.5, 1.0])

    for iu in range(n_u):
        iun = (iu + 1) % n_u
        faces.append([0, 1 + iu, 1 + iun])
    for iy in range(n_y):
        r0, r1 = 1 + iy * n_u, 1 + (iy + 1) * n_u
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            a, b, c, d = r0 + iu, r0 + iun, r1 + iun, r1 + iu
            faces.append([a, d, c])
            faces.append([a, c, b])
    last_r = 1 + n_y * n_u
    for iu in range(n_u):
        iun = (iu + 1) % n_u
        faces.append([top_c, last_r + iun, last_r + iu])

    stick = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    stick.fix_normals()
    stick = trimesh.Trimesh(vertices=stick.vertices, faces=stick.faces,
                            vertex_normals=stick.vertex_normals.copy(), process=False)
    stick.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs), material=wood_mat)

    # Minimalist low pastel ceramic holder dish at base (y = 0.0 .. 0.11)
    n_s = 48
    stand_prof = [
        (0.001, 0.002),
        (0.34, 0.002),
        (0.38, 0.025),
        (0.37, 0.062),
        (0.30, 0.084),
        (0.14, 0.105),
        (0.075, 0.115),
        (0.030, 0.105),
    ]
    sv, suv, sf = [], [], []
    for r_i, (rad, py) in enumerate(stand_prof):
        for iu in range(n_s):
            th = 2.0 * math.pi * iu / n_s
            sv.append([rad * math.cos(th), py, rad * math.sin(th)])
            suv.append([iu / n_s, r_i / len(stand_prof)])
    for r_i in range(len(stand_prof) - 1):
        r0, r1 = r_i * n_s, (r_i + 1) * n_s
        for iu in range(n_s):
            iun = (iu + 1) % n_s
            a, b, c, d = r0 + iu, r0 + iun, r1 + iun, r1 + iu
            sf.append([a, d, c])
            sf.append([a, c, b])
    stand = trimesh.Trimesh(vertices=np.array(sv), faces=np.array(sf), process=False)
    stand.fix_normals()
    stand = trimesh.Trimesh(vertices=stand.vertices, faces=stand.faces,
                            vertex_normals=stand.vertex_normals.copy(), process=False)
    stand.visual = trimesh.visual.TextureVisuals(uv=np.array(suv), material=stand_mat)
    return stick, stand


# =============================================================================
# 3. 114 SPHERICAL-VORONOI CHILLED CRISPY SHELL SHARDS + ATTACHED ALMOND NIBS!
# =============================================================================

def fibonacci_sphere_points(n, rng, jitter=0.11):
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


def extrude_popsicle_shell_shard(dir_ring, center_dir, thickness, material):
    sub_dirs = []
    m = len(dir_ring)
    for i in range(m):
        d0, d1 = dir_ring[i], dir_ring[(i + 1) % m]
        steps = max(1, int(math.ceil(float(np.linalg.norm(d1 - d0)) / 0.14)))
        for s in range(steps):
            t = s / steps
            dm = d0 * (1.0 - t) + d1 * t
            dm /= (np.linalg.norm(dm) + 1e-12)
            sub_dirs.append(dm)

    n = len(sub_dirs)
    if n < 3:
        return None

    outer_ring, outer_nrms = [], []
    for d in sub_dirs:
        p, nrm = popsicle_surface_point_and_normal(d[0], d[1], d[2], offset=SHELL_OFFSET)
        outer_ring.append(p)
        outer_nrms.append(nrm)

    c_out, c_nrm = popsicle_surface_point_and_normal(center_dir[0], center_dir[1], center_dir[2], offset=SHELL_OFFSET)

    v0 = outer_ring[0] - c_out
    v1 = outer_ring[1] - c_out
    if np.dot(np.cross(v0, v1), c_nrm) < 0:
        outer_ring = outer_ring[::-1]
        outer_nrms = outer_nrms[::-1]

    inner_ring = [p - nrm * thickness for p, nrm in zip(outer_ring, outer_nrms)]
    c_in = c_out - c_nrm * thickness

    verts, normals, uvs, faces = [], [], [], []
    for p, nrm in zip(outer_ring, outer_nrms):
        verts.append(p)
        normals.append(nrm)
        uvs.append([0.5 + p[0] * 0.9, 0.5 + (p[1] - BAR_Y_CENTER) * 0.7])
    out_c = len(verts)
    verts.append(c_out)
    normals.append(c_nrm)
    uvs.append([0.5, 0.5])
    for i in range(n):
        faces.append([out_c, i, (i + 1) % n])

    in_start = len(verts)
    for p, nrm in zip(inner_ring, outer_nrms):
        verts.append(p)
        normals.append(-nrm)
        uvs.append([0.5 + p[0] * 0.9, 0.5 + (p[1] - BAR_Y_CENTER) * 0.7])
    in_c = len(verts)
    verts.append(c_in)
    normals.append(-c_nrm)
    uvs.append([0.5, 0.5])
    for i in range(n):
        faces.append([in_c, in_start + (i + 1) % n, in_start + i])

    for i in range(n):
        j = (i + 1) % n
        p0, p1, p2, p3 = outer_ring[i], inner_ring[i], inner_ring[j], outer_ring[j]
        wn = np.cross(p1 - p0, p2 - p0)
        wn_n = np.linalg.norm(wn)
        wn = wn / wn_n if wn_n > 1e-12 else c_nrm
        base = len(verts)
        verts.extend([p0, p1, p2, p3])
        normals.extend([wn, wn, wn, wn])
        uvs.extend([[0, 0], [0, 1], [1, 1], [1, 0]])
        faces.append([base, base + 1, base + 2])
        faces.append([base, base + 2, base + 3])

    centroid = c_out - c_nrm * (thickness * 0.45)
    mesh = trimesh.Trimesh(
        vertices=np.array(verts, dtype=np.float64) - centroid,
        faces=np.array(faces, dtype=np.int64),
        vertex_normals=np.array(normals, dtype=np.float64),
        process=False,
    )
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=material)
    return mesh, centroid, c_nrm


def build_popsicle_shards_and_almonds(glaze_mat):
    rng = np.random.default_rng(6026)
    pts = fibonacci_sphere_points(114, rng, jitter=0.09)
    sv = SphericalVoronoi(pts)
    sv.sort_vertices_of_regions()

    shards_out = []
    for idx, region in enumerate(sv.regions):
        dir_ring = [sv.vertices[vi] for vi in region]
        res = extrude_popsicle_shell_shard(dir_ring, pts[idx], SHELL_THICKNESS, glaze_mat)
        if res is not None:
            mesh, centroid, nrm = res
            zone = "front" if centroid[2] >= 0 else "back"
            shards_out.append((mesh, centroid, nrm, zone))

    centroids = np.array([s[1] for s in shards_out])
    final_shards, meta_list, almonds_meta = [], [], []

    for i, (mesh, centroid, normal, zone) in enumerate(shards_out):
        name = f"shell_shard_{i:03d}"
        dists = np.linalg.norm(centroids - centroid, axis=1)
        neighbors = [int(j) for j in np.argsort(dists)[1:7] if dists[j] < 0.28]
        final_shards.append((name, mesh, centroid))
        meta_list.append({
            "id": i,
            "name": name,
            "zone": zone,
            "centroid": [round(float(v), 5) for v in centroid],
            "normal": [round(float(v), 5) for v in normal],
            "neighbors": neighbors,
        })

        # Place 1-2 crunchy roasted almond nibs embedded cleanly into outer chocolate shell surface!
        if centroid[1] > 0.58 and rng.random() < 0.72:
            up = np.array([0.0, 1.0, 0.0]) if abs(normal[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
            t1 = np.cross(normal, up)
            t1 /= (np.linalg.norm(t1) + 1e-12)
            t2 = np.cross(normal, t1)
            for _ in range(2 if rng.random() < 0.35 else 1):
                off1, off2 = rng.uniform(-0.042, 0.042), rng.uniform(-0.042, 0.042)
                local_pos = normal * (SHELL_THICKNESS * 0.50) + t1 * off1 + t2 * off2
                scale = [round(float(rng.uniform(0.8, 1.35)), 3),
                         round(float(rng.uniform(0.65, 1.15)), 3),
                         round(float(rng.uniform(0.55, 0.95)), 3)]
                almonds_meta.append({
                    "shard_id": i,
                    "local_pos": [round(float(v), 5) for v in local_pos],
                    "rot": [round(float(rng.uniform(0, 6.28)), 3) for _ in range(3)],
                    "scale": scale,
                })

    return final_shards, meta_list, almonds_meta


# =============================================================================
# 4. ASSEMBLE PHOTOREALISTIC POPSICLE GLB
# =============================================================================

def build_full_popsicle_model():
    print("[Popsicle 1/3] Baking velvety gelato, chilled glaze & birch stick PBR maps...")
    core_alb, core_nrm, glaze_alb, glaze_nrm, wood_alb = generate_popsicle_textures()

    core_mat = create_pbr_material("popsicle_core_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.46,
                                   base_image=core_alb, normal_image=core_nrm)
    glaze_mat = create_pbr_material("popsicle_glaze_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.14,
                                    base_image=glaze_alb, normal_image=glaze_nrm)
    wood_mat = create_pbr_material("popsicle_wood_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.64,
                                   base_image=wood_alb)
    stand_mat = create_pbr_material("popsicle_stand_mat", [0.97, 0.94, 0.90, 1.0], roughness=0.32)

    scene = trimesh.Scene()

    print("[Popsicle 2/3] Sculpting plump gelato bar, birch stick & ceramic stand...")
    core = make_popsicle_gelato_core(core_mat)
    stick, stand = make_popsicle_stick_and_stand(wood_mat, stand_mat)
    scene.add_geometry(core, node_name="popsicle_core", geom_name="popsicle_core")
    scene.add_geometry(stick, node_name="popsicle_stick", geom_name="popsicle_stick")
    scene.add_geometry(stand, node_name="popsicle_stand", geom_name="popsicle_stand")

    print("[Popsicle 3/3] Generating 114 spherical Voronoi chilled shell shards & almond nib map...")
    shards, shard_meta, almonds_meta = build_popsicle_shards_and_almonds(glaze_mat)
    for name, shard_mesh, centroid in shards:
        tf = trimesh.transformations.translation_matrix(centroid)
        scene.add_geometry(shard_mesh, node_name=name, geom_name=name, transform=tf)

    glb_path = MODEL_DIR / "crispy_popsicle.glb"
    scene.export(glb_path)

    meta = {
        "work_id": "popsicle",
        "model": "crispy_popsicle.glb",
        "shard_count": len(shard_meta),
        "shards": shard_meta,
        "almonds": almonds_meta,
    }
    (MODEL_DIR / "popsicle_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Exported photorealistic Popsicle GLB -> {glb_path} ({len(shard_meta)} shards, {len(almonds_meta)} almond nibs, {glb_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_full_popsicle_model()
