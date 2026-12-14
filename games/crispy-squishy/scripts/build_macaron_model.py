"""
Photorealistic 3D Modeling Pipeline (v2 — Plump & Compact Proportions)
Work #02: Crispy Cream Macaron (脆皮奶油馬卡龍)

Refined proportions matching Nano Banana concept art (`05_macaron_intact.jpg`):
- Compact diameter (radius 0.78 vs old 1.06) and tall plump profile (total height ~1.18, H/D ≈ 0.76)
- Tall pillowy top dome (dome_h 0.40) + rounded plump bottom dome (dome_h 0.355)
- Thick, tall, lush diagonally-piped swirled buttercream filling (y = 0.34 .. 0.80)
- Soft, delicate bubbly ruffled macaron "feet" (smooth rounded lace bubbles, no jagged spikes)
- ~106 concentric-radial Voronoi wafer-thin crispy meringue shards cleanly hugging both domes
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

# Plump, compact, cute Korean fatcaron proportions (Diameter = 1.56, Total Height = 1.18, H/D = 0.76!)
MAC_RADIUS = 0.78
TOP_DOME_H = 0.40
BOT_DOME_H = 0.355
BOT_BASE_Y = 0.36
CREAM_BOTTOM = 0.34
CREAM_TOP = 0.80
TOP_BASE_Y = 0.78
SHELL_THICKNESS = 0.015


# =============================================================================
# 1. COLOR-NEUTRAL PHOTOREALISTIC MACARON PBR MAPS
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


def generate_macaron_textures():
    """Color-neutral PBR luminance + deep normal maps for smooth shell, bubbly feet & porous crumb."""
    size = 512
    rng = np.random.default_rng(777)

    # A. Silky smooth meringue shell with subtle fine almond micro-grain
    low = smooth_noise_2d(rng, 22, size)
    fine = smooth_noise_2d(rng, 128, size)
    shell_lum = np.clip(248.0 + low * 7.0 + fine * 4.0, 218, 255).astype(np.uint8)
    shell_albedo = Image.fromarray(np.stack([shell_lum, shell_lum, shell_lum], axis=-1), mode="RGB")

    shell_h = 0.75 + low * 0.12 + fine * 0.06
    pin_img = Image.new("L", (size, size), 226)
    pdraw = ImageDraw.Draw(pin_img)
    for _ in range(700):
        cx, cy = int(rng.integers(0, size)), int(rng.integers(0, size))
        r = int(rng.integers(1, 3))
        pdraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(rng.integers(145, 200)))
    pin_arr = np.asarray(pin_img.filter(ImageFilter.GaussianBlur(radius=0.65)), dtype=np.float32) / 255.0
    shell_normal = height_to_normal_map(shell_h * 0.72 + pin_arr * 0.28, strength=1.9)

    # B. Bubbly lacy macaron foot & airy porous almond-meringue inner crumb
    foot_img = Image.new("L", (size, size), 232)
    fdraw = ImageDraw.Draw(foot_img)
    for _ in range(900):
        cx, cy = int(rng.integers(0, size)), int(rng.integers(0, size))
        rx, ry = int(rng.integers(2, 7)), int(rng.integers(2, 6))
        d = int(rng.integers(42, 132))
        for dx in (-size, 0, size):
            for dy in (-size, 0, size):
                fdraw.ellipse([cx + dx - rx, cy + dy - ry, cx + dx + rx, cy + dy + ry], fill=d)
    for _ in range(3400):
        cx, cy = int(rng.integers(0, size)), int(rng.integers(0, size))
        r = int(rng.integers(1, 3))
        fdraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(rng.integers(68, 165)))

    foot_img = foot_img.filter(ImageFilter.GaussianBlur(radius=0.85))
    foot_arr = np.asarray(foot_img, dtype=np.float32) / 255.0

    crumb_lum = np.clip(176.0 + foot_arr * 79.0 + low * 9.0, 108, 255).astype(np.uint8)
    crumb_albedo = Image.fromarray(np.stack([crumb_lum, crumb_lum, crumb_lum], axis=-1), mode="RGB")
    crumb_normal = height_to_normal_map(foot_arr * 0.85 + low * 0.15, strength=6.0)

    shell_albedo.save(TEX_DIR / "macaron_shell_albedo.png")
    shell_normal.save(TEX_DIR / "macaron_shell_normal.png")
    crumb_albedo.save(TEX_DIR / "macaron_crumb_albedo.png")
    crumb_normal.save(TEX_DIR / "macaron_crumb_normal.png")
    return shell_albedo, shell_normal, crumb_albedo, crumb_normal


def create_pbr_material(name, base_color, roughness=0.5, metallic=0.0,
                        base_image=None, normal_image=None):
    kwargs = dict(name=name, baseColorFactor=base_color, roughnessFactor=roughness, metallicFactor=metallic)
    if base_image is not None:
        kwargs["baseColorTexture"] = base_image
    if normal_image is not None:
        kwargs["normalTexture"] = normal_image
    return trimesh.visual.material.PBRMaterial(**kwargs)


# =============================================================================
# 2. PLUMP MACARON DOMES, DELICATE BUBBLY FEET & THICK SWIRLED BUTTERCREAM
# =============================================================================

def macaron_dome_y(r, r_max, dome_h, sign=1.0, base_y=TOP_BASE_Y):
    """Tall, plump, pillowy Parisian macaron dome (soft rounded shoulders, lush height!)."""
    u = min(0.9999, r / max(r_max, 1e-6))
    arch = math.pow(max(0.0, 1.0 - math.pow(u, 2.25)), 0.58)
    return base_y + sign * dome_h * arch


def dome_point_and_normal(px, pz, r_max, dome_h, sign=1.0, base_y=TOP_BASE_Y):
    rr = math.hypot(px, pz)
    ang = math.atan2(pz, px)
    r_eff = r_max * (1.0 + 0.006 * math.sin(2.0 * ang + 0.4) + 0.004 * math.cos(3.0 * ang))
    y = macaron_dome_y(min(rr, r_eff * 0.998), r_eff, dome_h, sign=sign, base_y=base_y)

    eps = 0.005
    def hfn(x, z):
        r0 = math.hypot(x, z)
        a0 = math.atan2(z, x)
        re = r_max * (1.0 + 0.006 * math.sin(2.0 * a0 + 0.4) + 0.004 * math.cos(3.0 * a0))
        return macaron_dome_y(min(r0, re * 0.998), re, dome_h, sign=sign, base_y=base_y)

    dhdx = (hfn(px + eps, pz) - hfn(px - eps, pz)) / (2.0 * eps)
    dhdz = (hfn(px, pz + eps) - hfn(px, pz - eps)) / (2.0 * eps)
    nrm = np.array([-dhdx, 1.0, -dhdz], dtype=np.float64) if sign > 0 else np.array([dhdx, -1.0, dhdz], dtype=np.float64)
    nrm /= (np.linalg.norm(nrm) + 1e-12)
    return np.array([px, y, pz], dtype=np.float64), nrm


def make_macaron_inner_dome(sign=1.0, base_y=TOP_BASE_Y, r_max=MAC_RADIUS * 0.962, dome_h=TOP_DOME_H * 0.93,
                            material=None):
    """Porous inner almond-meringue dome visible beneath cracked crispy outer shards."""
    n_u, n_r = 96, 24
    verts, uvs, faces = [], [], []

    verts.append([0.0, base_y + sign * dome_h, 0.0])
    uvs.append([0.5, 0.5])

    for ir in range(1, n_r + 1):
        t = ir / n_r
        r = r_max * math.sin(t * math.pi * 0.5)
        for iu in range(n_u):
            theta = 2.0 * math.pi * iu / n_u
            px, pz = r * math.cos(theta), r * math.sin(theta)
            crumb_bump = 0.0045 * math.sin(14 * theta + 9 * t) * math.cos(11 * theta - 7 * t) * (1.0 - 0.5 * t)
            py = macaron_dome_y(r, r_max, dome_h, sign=sign, base_y=base_y) + sign * crumb_bump
            verts.append([px, py, pz])
            uvs.append([0.5 + px * 1.1, 0.5 + pz * 1.1])

    cap_center_idx = len(verts)
    verts.append([0.0, base_y, 0.0])
    uvs.append([0.5, 0.5])

    for iu in range(n_u):
        inext = (iu + 1) % n_u
        faces.append([0, 1 + inext, 1 + iu] if sign > 0 else [0, 1 + iu, 1 + inext])

    for ir in range(n_r - 1):
        row0 = 1 + ir * n_u
        row1 = 1 + (ir + 1) * n_u
        for iu in range(n_u):
            inext = (iu + 1) % n_u
            a, b, c, d = row0 + iu, row0 + inext, row1 + inext, row1 + iu
            if sign > 0:
                faces.append([a, b, c])
                faces.append([a, c, d])
            else:
                faces.append([a, c, b])
                faces.append([a, d, c])

    last_row = 1 + (n_r - 1) * n_u
    for iu in range(n_u):
        inext = (iu + 1) % n_u
        faces.append([cap_center_idx, last_row + iu, last_row + inext] if sign > 0 else [cap_center_idx, last_row + inext, last_row + iu])

    mesh = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64),
                           faces=np.array(faces, dtype=np.int64), process=False)
    mesh.fix_normals()
    mesh = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces,
                           vertex_normals=mesh.vertex_normals.copy(), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=material)
    return mesh


def make_macaron_ruffled_foot(center_y, major_r=MAC_RADIUS * 0.94, tube_r=0.052,
                              material=None, seed=5):
    """
    Soft, rounded, delicately bubbly Parisian macaron 'feet' (matching Image 5!).
    Uses smooth cushiony multi-harmonic bubbles with ZERO jagged spikes.
    """
    rng = np.random.default_rng(seed)
    n_u, n_v = 144, 24
    verts, uvs, faces = [], [], []
    p1, p2, p3 = rng.uniform(0, 6.28, 3)

    for iu in range(n_u):
        u = iu / n_u
        theta = 2.0 * math.pi * u
        ca, sa = math.cos(theta), math.sin(theta)

        # Gentle organic lacy bubble modulation (soft & rounded, never spiky!)
        ruffle_r = (
            0.0085 * math.sin(24 * theta + p1)
            + 0.0055 * math.cos(37 * theta + p2)
            + 0.0040 * math.sin(11 * theta + p3)
        )
        ruffle_y = 0.006 * math.sin(29 * theta + p2) + 0.0035 * math.cos(47 * theta + p1)

        for iv in range(n_v):
            v = iv / n_v
            phi = 2.0 * math.pi * v
            out_factor = max(0.0, math.cos(phi))
            bub = 1.0 + out_factor * (
                0.11 * math.sin(26 * theta + 2 * phi + p1)
                + 0.07 * math.cos(43 * theta - phi + p2)
            )
            rt = tube_r * bub
            r_local = major_r + ruffle_r * (0.4 + 0.6 * out_factor) + rt * 1.12 * math.cos(phi)
            y_local = center_y + ruffle_y * out_factor + rt * 0.92 * math.sin(phi)
            verts.append([r_local * ca, y_local, r_local * sa])
            uvs.append([u * 4.5, v * 1.4])

    for iu in range(n_u):
        iu_next = (iu + 1) % n_u
        row0, row1 = iu * n_v, iu_next * n_v
        for iv in range(n_v):
            iv_next = (iv + 1) % n_v
            a, b, c, d = row0 + iv, row0 + iv_next, row1 + iv_next, row1 + iv
            faces.append([a, d, c])
            faces.append([a, c, b])

    mesh = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64),
                           faces=np.array(faces, dtype=np.int64), process=False)
    mesh.fix_normals()
    mesh = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces,
                           vertex_normals=mesh.vertex_normals.copy(), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=material)
    return mesh


def make_swirled_buttercream_filling(y_bottom=CREAM_BOTTOM, y_top=CREAM_TOP,
                                     radius=MAC_RADIUS * 0.92, material=None):
    """Tall, thick, lush diagonally-swirled piped buttercream filling (matching Image 5!)."""
    n_theta, n_v, n_cap = 132, 30, 5
    verts, uvs, faces = [], [], []
    height = y_top - y_bottom
    profile = []
    bevel = 0.045

    for i in range(1, n_cap + 1):
        profile.append(((radius - bevel) * (i / n_cap), y_bottom, 0.0))
    for i in range(n_v + 1):
        s = i / n_v
        y_val = y_bottom + s * height
        belly = 0.068 * math.sin(math.pi * s)
        profile.append((radius * 0.91 + belly, y_val, s))
    for i in range(n_cap - 1, 0, -1):
        profile.append(((radius - bevel) * (i / n_cap), y_top, 1.0))

    verts.append([0.0, y_bottom, 0.0])
    uvs.append([0.5, 0.5])

    ring_start = 1
    for r_i, (r_base, y_val, s_coord) in enumerate(profile):
        is_side = (n_cap <= r_i <= n_cap + n_v)
        for t_i in range(n_theta):
            theta = 2.0 * math.pi * t_i / n_theta
            r_mod, y_mod = r_base, y_val
            if is_side:
                bell = math.sin(math.pi * s_coord)
                # Iconic bold diagonal piped buttercream swirl folds!
                swirl_phase = 7.0 * theta - 5.6 * s_coord
                rib = 0.056 * (0.55 + 0.45 * math.cos(swirl_phase)) + 0.018 * math.cos(2.0 * swirl_phase + 0.3)
                scallop = 0.014 * math.sin(9.0 * theta + 0.3)
                r_mod += (rib + scallop) * (0.25 + 0.75 * bell)
                y_mod += 0.018 * math.sin(swirl_phase) * bell

            x, z = r_mod * math.cos(theta), r_mod * math.sin(theta)
            verts.append([x, y_mod, z])
            uvs.append([(t_i / n_theta) * 4.0, s_coord])

    top_center_idx = len(verts)
    verts.append([0.0, y_top, 0.0])
    uvs.append([0.5, 0.5])

    n_prof = len(profile)
    for t_i in range(n_theta):
        tn = (t_i + 1) % n_theta
        faces.append([0, ring_start + t_i, ring_start + tn])
    for r_i in range(n_prof - 1):
        row0 = ring_start + r_i * n_theta
        row1 = ring_start + (r_i + 1) * n_theta
        for t_i in range(n_theta):
            tn = (t_i + 1) % n_theta
            a, b, c, d = row0 + t_i, row0 + tn, row1 + tn, row1 + t_i
            faces.append([a, d, c])
            faces.append([a, c, b])
    last_row = ring_start + (n_prof - 1) * n_theta
    for t_i in range(n_theta):
        tn = (t_i + 1) % n_theta
        faces.append([top_center_idx, last_row + tn, last_row + t_i])

    mesh = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64),
                           faces=np.array(faces, dtype=np.int64), process=False)
    mesh.fix_normals()
    mesh = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces,
                           vertex_normals=mesh.vertex_normals.copy(), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=material)
    return mesh


# =============================================================================
# 3. CONCENTRIC-RADIAL VORONOI WAFER-THIN MERINGUE SHELL SHARDS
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


def clip_polygon_circle(poly, radius, n_sides=64):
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


def extrude_curved_dome_shard(poly_2d, r_max, dome_h, sign, base_y, thickness, material):
    sub_poly = []
    for i in range(len(poly_2d)):
        p0, p1 = np.array(poly_2d[i]), np.array(poly_2d[(i + 1) % len(poly_2d)])
        steps = max(1, int(math.ceil(float(np.linalg.norm(p1 - p0)) / 0.065)))
        for s in range(steps):
            t = s / steps
            sub_poly.append((p0 * (1.0 - t) + p1 * t).tolist())

    clean_poly = []
    for p in sub_poly:
        if not clean_poly or math.hypot(p[0] - clean_poly[-1][0], p[1] - clean_poly[-1][1]) > 1e-4:
            clean_poly.append(p)
    if len(clean_poly) < 3:
        return None

    outer_ring, outer_normals = [], []
    for px, pz in clean_poly:
        pos, nrm = dome_point_and_normal(px, pz, r_max, dome_h, sign=sign, base_y=base_y)
        outer_ring.append(pos)
        outer_normals.append(nrm)

    c2d = np.mean(clean_poly, axis=0)
    c_out, c_nrm = dome_point_and_normal(c2d[0], c2d[1], r_max, dome_h, sign=sign, base_y=base_y)

    v0 = outer_ring[0] - c_out
    v1 = outer_ring[1] - c_out
    if np.dot(np.cross(v0, v1), c_nrm) < 0:
        outer_ring = outer_ring[::-1]
        outer_normals = outer_normals[::-1]

    n = len(outer_ring)
    inner_ring = [p - nrm * thickness for p, nrm in zip(outer_ring, outer_normals)]
    c_in = c_out - c_nrm * thickness

    verts, normals, uvs, faces = [], [], [], []
    for p, nrm in zip(outer_ring, outer_normals):
        verts.append(p)
        normals.append(nrm)
        uvs.append([0.5 + p[0] * 0.55, 0.5 + p[2] * 0.55])
    out_c = len(verts)
    verts.append(c_out)
    normals.append(c_nrm)
    uvs.append([0.5 + c_out[0] * 0.55, 0.5 + c_out[2] * 0.55])
    for i in range(n):
        faces.append([out_c, i, (i + 1) % n])

    in_start = len(verts)
    for p, nrm in zip(inner_ring, outer_normals):
        verts.append(p)
        normals.append(-nrm)
        uvs.append([0.5 + p[0] * 0.55, 0.5 + p[2] * 0.55])
    in_c = len(verts)
    verts.append(c_in)
    normals.append(-c_nrm)
    uvs.append([0.5 + c_in[0] * 0.55, 0.5 + c_in[2] * 0.55])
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


def build_macaron_dome_shards(shell_material):
    """Generate ~106 concentric-radial Voronoi wafer-thin meringue shards scaled to MAC_RADIUS=0.78."""
    rng = np.random.default_rng(3026)
    shards_out = []

    configs = [
        ("top", 1.0, TOP_BASE_Y, TOP_DOME_H, [(0.0, 1), (0.18, 7), (0.37, 14), (0.56, 20), (0.71, 24)]),
        ("bottom", -1.0, BOT_BASE_Y, BOT_DOME_H, [(0.0, 1), (0.21, 6), (0.43, 13), (0.64, 20)]),
    ]

    for zone, sign, base_y, dome_h, rings in configs:
        pts = []
        for r_ring, count in rings:
            if count == 1:
                pts.append([rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)])
            else:
                ang_off = rng.uniform(0, 6.28)
                for k in range(count):
                    ang = ang_off + 2.0 * math.pi * (k + rng.uniform(-0.22, 0.22)) / count
                    rr = r_ring + rng.uniform(-0.032, 0.032)
                    pts.append([rr * math.cos(ang), rr * math.sin(ang)])
        pts = np.array(pts, dtype=np.float64)

        vor = Voronoi(pts)
        regions, vertices = voronoi_finite_polygons_2d(vor, radius=4.0)

        for reg in regions:
            poly = clip_polygon_circle(vertices[reg].tolist(), MAC_RADIUS * 1.005, n_sides=64)
            if len(poly) < 3:
                continue
            res = extrude_curved_dome_shard(
                poly, MAC_RADIUS * 1.012, dome_h * 1.015, sign, base_y, SHELL_THICKNESS, shell_material
            )
            if res is None:
                continue
            mesh, centroid, nrm = res
            shards_out.append((mesh, centroid, nrm, zone))

    centroids = np.array([s[1] for s in shards_out])
    final_shards, meta_list = [], []
    for i, (mesh, centroid, normal, zone) in enumerate(shards_out):
        name = f"shell_shard_{i:03d}"
        dists = np.linalg.norm(centroids - centroid, axis=1)
        neighbors = [int(j) for j in np.argsort(dists)[1:7] if dists[j] < 0.30]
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
# 4. ASSEMBLE REFINED PLUMP CREAM MACARON v2 GLB
# =============================================================================

def build_full_macaron_model():
    print("[Macaron v2 1/4] Baking color-neutral PBR shell, bubbly foot & crumb textures...")
    shell_alb, shell_nrm, crumb_alb, crumb_nrm = generate_macaron_textures()

    shell_mat = create_pbr_material("macaron_shell_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.22,
                                    base_image=shell_alb, normal_image=shell_nrm)
    crumb_mat = create_pbr_material("macaron_crumb_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.82,
                                    base_image=crumb_alb, normal_image=crumb_nrm)
    foot_mat = create_pbr_material("macaron_foot_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.66,
                                   base_image=crumb_alb, normal_image=crumb_nrm)
    cream_mat = create_pbr_material("macaron_cream_mat", [0.995, 0.99, 0.975, 1.0], roughness=0.24)

    scene = trimesh.Scene()

    print("[Macaron v2 2/4] Sculpting plump inner domes & soft bubbly ruffled feet...")
    crumb_top = make_macaron_inner_dome(sign=1.0, base_y=TOP_BASE_Y, dome_h=TOP_DOME_H * 0.93, material=crumb_mat)
    crumb_bot = make_macaron_inner_dome(sign=-1.0, base_y=BOT_BASE_Y, dome_h=BOT_DOME_H * 0.93, material=crumb_mat)
    foot_top = make_macaron_ruffled_foot(center_y=TOP_BASE_Y - 0.015, material=foot_mat, seed=21)
    foot_bot = make_macaron_ruffled_foot(center_y=BOT_BASE_Y + 0.015, material=foot_mat, seed=22)

    scene.add_geometry(crumb_top, node_name="macaron_crumb_top", geom_name="macaron_crumb_top")
    scene.add_geometry(crumb_bot, node_name="macaron_crumb_bottom", geom_name="macaron_crumb_bottom")
    scene.add_geometry(foot_top, node_name="macaron_foot_top", geom_name="macaron_foot_top")
    scene.add_geometry(foot_bot, node_name="macaron_foot_bottom", geom_name="macaron_foot_bottom")

    print("[Macaron v2 3/4] Sculpting tall thick diagonally-swirled buttercream filling...")
    cream_filling = make_swirled_buttercream_filling(material=cream_mat)
    scene.add_geometry(cream_filling, node_name="macaron_cream_filling", geom_name="macaron_cream_filling")

    print("[Macaron v2 4/4] Generating concentric-radial Voronoi wafer-thin crispy meringue shards...")
    shards, shard_meta = build_macaron_dome_shards(shell_mat)
    for name, shard_mesh, centroid in shards:
        tf = trimesh.transformations.translation_matrix(centroid)
        scene.add_geometry(shard_mesh, node_name=name, geom_name=name, transform=tf)

    glb_path = MODEL_DIR / "cream_macaron.glb"
    scene.export(glb_path)

    meta = {
        "work_id": "cream_macaron",
        "model": "cream_macaron.glb",
        "mac_radius": MAC_RADIUS,
        "shard_count": len(shard_meta),
        "shards": shard_meta,
    }
    (MODEL_DIR / "macaron_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Exported plump Macaron v2 GLB -> {glb_path} (radius={MAC_RADIUS}, height~1.18, {len(shard_meta)} shards, {glb_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_full_macaron_model()
