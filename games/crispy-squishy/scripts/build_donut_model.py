"""
Photorealistic 3D Modeling Pipeline for Digital Crispy Squishy (數位脆皮捏捏)
Work #04: Crispy Chocolate-Glazed Brioche Donut (脆皮淋面甜甜圈)

Sculpts an irresistibly plump artisan brioche donut:
- Fluffy golden fried brioche torus (`donut_dough`) with realistic pale golden equatorial fry-line
  (油炸白腰線), organic hand-risen pillowiness, and 1024x1024 porous bread-crumb PBR albedo + normal maps
- Thick, chunky hand-dipped chocolate/icing glaze (`shell_shard_000..115`) wrapping the upper half
  and inner hole with wavy organic glaze drip edges, tessellated into exact periodic 2D-torus
  Voronoi shards (smooth glossy outer skin + chunky crisp chocolate fracture edges!)
- 84 colorful 3D capsule candy sprinkles (`sprinkles` metadata mapped to each exact parent shard ID so
  sprinkles ride, tilt, and tumble onto the desk mat right alongside their broken chocolate glaze shard!)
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

# Cozy, plump artisan brioche donut proportions (Diameter ~ 1.78, Height ~ 0.66)
MAJOR_R = 0.56
TUBE_R = 0.325
FLATTEN_Y = 0.92
CENTER_Y = 0.31
GLAZE_OFFSET = 0.020
GLAZE_THICKNESS = 0.025  # chunky tempered chocolate glaze!


# =============================================================================
# 1. PHOTOREALISTIC BRIOCHE DOUGH & CHOCOLATE GLAZE PBR TEXTURES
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


def generate_donut_textures():
    """
    1024x1024 realistic fried brioche donut dough albedo + porous bread normal map!
    UV v maps tube angle phi in [0, 2*pi):
      - phi ~ 0 (outer equator) & phi ~ pi (inner hole equator) -> iconic pale creamy fry-line!
      - phi ~ pi/2 (top crown) & phi ~ 3*pi/2 (bottom) -> warm golden-toasted fried brioche crust!
    """
    size = 1024
    rng = np.random.default_rng(404)

    low = smooth_noise_2d(rng, 22, size)
    mid = smooth_noise_2d(rng, 84, size)

    # Vertical coordinate v in [0, 1] -> phi = v * 2*pi
    v = np.linspace(0.0, 1.0, size)[:, None]
    phi = v * 2.0 * math.pi
    # Fry-line mask peaks softly near outer equator (phi=0 / 2pi) and slightly on inner equator (phi=pi)
    outer_eq = np.exp(-((np.sin(phi)) ** 2) / 0.14) * np.maximum(0.0, np.cos(phi)) ** 0.7
    inner_eq = np.exp(-((np.sin(phi)) ** 2) / 0.16) * np.maximum(0.0, -np.cos(phi)) ** 0.7 * 0.45
    fry_line = np.clip(outer_eq + inner_eq + low * 0.14, 0.0, 1.0)

    # Golden baked brioche crust RGB: (224, 158, 86) -> Creamy pale fry-line RGB: (248, 224, 174)
    base = np.zeros((size, size, 3), dtype=np.float32)
    base[:, :, 0] = 224.0 * (1.0 - fry_line) + 249.0 * fry_line + low * 14.0 + mid * 7.0
    base[:, :, 1] = 158.0 * (1.0 - fry_line) + 223.0 * fry_line + low * 13.0 + mid * 6.0
    base[:, :, 2] = 88.0 * (1.0 - fry_line) + 170.0 * fry_line + low * 10.0 + mid * 5.0

    # Fluffy airy fried-dough micro-blisters & soft bread crumb pores
    pore_img = Image.new("L", (size, size), 215)
    draw = ImageDraw.Draw(pore_img)
    for _ in range(1100):
        cx, cy = int(rng.integers(0, size)), int(rng.integers(0, size))
        rx, ry = int(rng.integers(2, 7)), int(rng.integers(2, 6))
        d = int(rng.integers(78, 162))
        for dx in (-size, 0, size):
            for dy in (-size, 0, size):
                draw.ellipse([cx + dx - rx, cy + dy - ry, cx + dx + rx, cy + dy + ry], fill=d)
    for _ in range(6000):
        cx, cy = int(rng.integers(0, size)), int(rng.integers(0, size))
        r = int(rng.integers(1, 3))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(rng.integers(112, 188)))

    pore_img = pore_img.filter(ImageFilter.GaussianBlur(radius=0.9))
    pore_arr = np.asarray(pore_img, dtype=np.float32) / 255.0

    cav = (0.85 - pore_arr).clip(0.0, 1.0)
    base[:, :, 0] -= cav * 38.0
    base[:, :, 1] -= cav * 48.0
    base[:, :, 2] -= cav * 44.0

    grain = rng.normal(0, 2.6, (size, size, 1)).astype(np.float32)
    dough_albedo = Image.fromarray(np.clip(base + grain, 0, 255).astype(np.uint8), mode="RGB")
    dough_normal = height_to_normal_map(pore_arr * 0.78 + mid * 0.14 + low * 0.08, strength=4.2)

    # Color-neutral glossy hand-dipped chocolate glaze texture & gentle ripple normal map
    g_low = smooth_noise_2d(rng, 18, 512)
    g_med = smooth_noise_2d(rng, 52, 512)
    g_lum = np.clip(248.0 + g_low * 6.0 + g_med * 3.0, 224, 255).astype(np.uint8)
    glaze_albedo = Image.fromarray(np.stack([g_lum, g_lum, g_lum], axis=-1), mode="RGB")
    glaze_normal = height_to_normal_map(0.5 + g_low * 0.34 + g_med * 0.12, strength=1.8)

    dough_albedo.save(TEX_DIR / "donut_dough_albedo.png")
    dough_normal.save(TEX_DIR / "donut_dough_normal.png")
    glaze_albedo.save(TEX_DIR / "donut_glaze_albedo.png")
    glaze_normal.save(TEX_DIR / "donut_glaze_normal.png")
    return dough_albedo, dough_normal, glaze_albedo, glaze_normal


def create_pbr_material(name, base_color, roughness=0.5, metallic=0.0,
                        base_image=None, normal_image=None):
    kwargs = dict(name=name, baseColorFactor=base_color, roughnessFactor=roughness, metallicFactor=metallic)
    if base_image is not None:
        kwargs["baseColorTexture"] = base_image
    if normal_image is not None:
        kwargs["normalTexture"] = normal_image
    return trimesh.visual.material.PBRMaterial(**kwargs)


# =============================================================================
# 2. ORGANIC BRIOCHE DONUT TORUS SURFACE
# =============================================================================

def donut_point_and_normal(theta, phi, extra_r=0.0):
    """
    Map torus coordinates (theta in [0, 2pi), phi in [0, 2pi)) to plump organic brioche donut surface.
    phi = 0 is outer equator, phi = pi/2 is top crown, phi = pi is inner hole equator, phi = 3pi/2 is bottom!
    """
    # Subtle handmade organic yeast-risen puffiness
    puff = 0.011 * math.sin(3.0 * theta + 0.5) + 0.007 * math.cos(5.0 * theta - 0.9) + 0.005 * math.sin(2.0 * phi)
    tr = TUBE_R + puff + extra_r

    # Gentle soft flat resting bottom so donut sits naturally on desk mat at y ~ 0.01
    cp, sp = math.cos(phi), math.sin(phi)
    y_raw = CENTER_Y + tr * FLATTEN_Y * sp
    if y_raw < 0.032:
        y_val = 0.008 + (y_raw - 0.008) * 0.25 if y_raw > 0.008 else 0.008
    else:
        y_val = y_raw

    r_ring = MAJOR_R + tr * cp
    x = r_ring * math.cos(theta)
    z = r_ring * math.sin(theta)

    # Smooth outward normal
    nx = cp * math.cos(theta)
    ny = sp / FLATTEN_Y
    nz = cp * math.sin(theta)
    nrm = np.array([nx, ny, nz], dtype=np.float64)
    nrm /= (np.linalg.norm(nrm) + 1e-12)
    return np.array([x, y_val, z], dtype=np.float64), nrm


def glaze_drip_phi_bounds(theta):
    """Organic wavy hand-dipped chocolate glaze drip boundaries on outer & inner torus shoulders!"""
    # Outer skirt dips playfully near phi ~ -0.05 to +0.26 rad
    phi_outer = 0.08 + 0.14 * math.sin(7.0 * theta + 0.4) + 0.07 * math.cos(11.0 * theta - 0.6) + 0.05 * math.sin(3.0 * theta)
    # Inner hole skirt dips neatly near phi ~ pi - 0.18 to pi + 0.05
    phi_inner = math.pi - 0.14 + 0.10 * math.sin(6.0 * theta + 1.1) + 0.05 * math.cos(9.0 * theta)
    return phi_outer, phi_inner


def make_brioche_donut_dough(dough_mat):
    """High-res plump brioche donut torus mesh with clean UVs aligned to the equatorial fry-line!"""
    n_theta, n_phi = 112, 56
    verts, uvs, faces = [], [], []

    for it in range(n_theta):
        theta = 2.0 * math.pi * it / n_theta
        for ip in range(n_phi):
            phi = 2.0 * math.pi * ip / n_phi
            pos, _ = donut_point_and_normal(theta, phi, extra_r=0.0)
            verts.append(pos)
            uvs.append([(it / n_theta) * 2.0, ip / n_phi])

    for it in range(n_theta):
        it_n = (it + 1) % n_theta
        r0, r1 = it * n_phi, it_n * n_phi
        for ip in range(n_phi):
            ip_n = (ip + 1) % n_phi
            a, b, c, d = r0 + ip, r0 + ip_n, r1 + ip_n, r1 + ip
            # Outward CCW winding
            faces.append([a, d, c])
            faces.append([a, c, b])

    mesh = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64),
                           faces=np.array(faces, dtype=np.int64), process=False)
    # Explicitly verify outward normals against torus ring centerline
    test_p = mesh.vertices[0]
    ring_c = np.array([MAJOR_R, CENTER_Y, 0.0])
    if float(np.dot(mesh.vertex_normals[0], test_p - ring_c)) < 0:
        mesh.invert()
    mesh = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces,
                           vertex_normals=mesh.vertex_normals.copy(), process=False)
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=dough_mat)
    return mesh


# =============================================================================
# 3. CHUNKY VORONOI CHOCOLATE/ICING GLAZE SHARDS + ATTACHED SPRINKLES!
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


def extrude_glaze_shard(poly_uv, circum_u, glaze_mat):
    """Map periodic (u, s in [0, 1]) Voronoi polygon onto wavy top donut glaze & extrude chunky 3D shell."""
    sub_poly = []
    for i in range(len(poly_uv)):
        p0, p1 = np.array(poly_uv[i]), np.array(poly_uv[(i + 1) % len(poly_uv)])
        steps = max(1, int(math.ceil(float(np.linalg.norm(p1 - p0)) / 0.11)))
        for s in range(steps):
            t = s / steps
            sub_poly.append((p0 * (1.0 - t) + p1 * t).tolist())

    clean_poly = []
    for p in sub_poly:
        if not clean_poly or math.hypot(p[0] - clean_poly[-1][0], p[1] - clean_poly[-1][1]) > 1e-4:
            clean_poly.append(p)
    if len(clean_poly) < 3:
        return None

    def uv_to_surface(u_val, s_val):
        theta = (u_val / circum_u) * 2.0 * math.pi
        phi_out, phi_in = glaze_drip_phi_bounds(theta)
        # s_val in [0, 1] maps smoothly from outer wavy glaze drip -> top crown -> inner hole drip!
        phi = phi_out + s_val * (phi_in - phi_out)
        # Plump rounded bead thickening right at the wavy drip edge (like real thick chocolate drip!)
        edge_dist = min(s_val, 1.0 - s_val)
        drip_lip = 0.008 * math.exp(-((edge_dist - 0.05) / 0.06) ** 2)
        return donut_point_and_normal(theta, phi, extra_r=GLAZE_OFFSET + drip_lip)

    outer_ring, outer_nrms = [], []
    for u_val, s_val in clean_poly:
        p, nrm = uv_to_surface(u_val, s_val)
        outer_ring.append(p)
        outer_nrms.append(nrm)

    c_uv = np.mean(clean_poly, axis=0)
    c_out, c_nrm = uv_to_surface(c_uv[0], c_uv[1])

    v0 = outer_ring[0] - c_out
    v1 = outer_ring[1] - c_out
    if np.dot(np.cross(v0, v1), c_nrm) < 0:
        outer_ring = outer_ring[::-1]
        outer_nrms = outer_nrms[::-1]

    n = len(outer_ring)
    inner_ring = [p - nrm * GLAZE_THICKNESS for p, nrm in zip(outer_ring, outer_nrms)]
    c_in = c_out - c_nrm * GLAZE_THICKNESS

    verts, normals, uvs, faces = [], [], [], []
    for p, nrm in zip(outer_ring, outer_nrms):
        verts.append(p)
        normals.append(nrm)
        uvs.append([0.5 + p[0] * 0.5, 0.5 + p[2] * 0.5])
    out_c = len(verts)
    verts.append(c_out)
    normals.append(c_nrm)
    uvs.append([0.5 + c_out[0] * 0.5, 0.5 + c_out[2] * 0.5])
    for i in range(n):
        faces.append([out_c, i, (i + 1) % n])

    in_start = len(verts)
    for p, nrm in zip(inner_ring, outer_nrms):
        verts.append(p)
        normals.append(-nrm)
        uvs.append([0.5 + p[0] * 0.5, 0.5 + p[2] * 0.5])
    in_c = len(verts)
    verts.append(c_in)
    normals.append(-c_nrm)
    uvs.append([0.5 + c_in[0] * 0.5, 0.5 + c_in[2] * 0.5])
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

    centroid = c_out - c_nrm * (GLAZE_THICKNESS * 0.45)
    mesh = trimesh.Trimesh(
        vertices=np.array(verts, dtype=np.float64) - centroid,
        faces=np.array(faces, dtype=np.int64),
        vertex_normals=np.array(normals, dtype=np.float64),
        process=False,
    )
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float64), material=glaze_mat)
    return mesh, centroid, c_nrm, float(c_uv[1])


def build_donut_glaze_shards_and_sprinkles(glaze_mat):
    """
    Generate ~108 periodic Voronoi chunky chocolate/icing glaze shards across the top half of the donut,
    plus 85 playful 3D sprinkle placements attached directly to their parent glaze shard!
    """
    rng = np.random.default_rng(4026)
    circum_u = 2.0 * math.pi * MAJOR_R  # ~3.52
    cols, rows = 22, 5
    base_pts = []
    for r_i in range(rows):
        for c_i in range(cols):
            u = ((c_i + 0.5 + (0.4 if r_i % 2 else 0.0) + rng.uniform(-0.32, 0.32)) / cols) * circum_u
            u = u % circum_u
            s = (r_i + 0.5 + rng.uniform(-0.30, 0.30)) / rows
            s = float(np.clip(s, 0.05, 0.95))
            base_pts.append([u, s])
    base_pts = np.array(base_pts, dtype=np.float64)

    # Scale s by 1.15 so Voronoi polygons are naturally balanced & chunky
    s_scale = 1.08
    scaled_base = np.column_stack([base_pts[:, 0], base_pts[:, 1] * s_scale])
    tiled = np.vstack([
        scaled_base + np.array([-circum_u, 0.0]),
        scaled_base,
        scaled_base + np.array([circum_u, 0.0]),
    ])
    vor = Voronoi(tiled)
    regions, vertices = voronoi_finite_polygons_2d(vor, radius=5.0)

    n_base = len(base_pts)
    shards_out = []
    for idx in range(n_base):
        poly = vertices[regions[n_base + idx]].tolist()
        poly = clip_polygon_halfplane(poly, 0.0, 1.0, 0.0)
        poly = clip_polygon_halfplane(poly, 0.0, -1.0, s_scale)
        if len(poly) < 3:
            continue
        poly_uv = [[p[0], p[1] / s_scale] for p in poly]
        res = extrude_glaze_shard(poly_uv, circum_u, glaze_mat)
        if res is None:
            continue
        mesh, centroid, nrm, s_center = res
        zone = "crown" if 0.22 <= s_center <= 0.78 else "drip"
        shards_out.append((mesh, centroid, nrm, zone))

    centroids = np.array([s[1] for s in shards_out])
    final_shards, meta_list = [], []
    sprinkles_meta = []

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

        # Place 1-2 cute 3D candy sprinkles riding on top crown shards!
        if zone == "crown" and normal[1] > 0.45 and rng.random() < 0.85:
            count_sp = 2 if rng.random() < 0.38 else 1
            # Tangent basis on shard outer surface
            up = np.array([0.0, 1.0, 0.0]) if abs(normal[1]) < 0.92 else np.array([1.0, 0.0, 0.0])
            t1 = np.cross(normal, up)
            t1 /= (np.linalg.norm(t1) + 1e-12)
            t2 = np.cross(normal, t1)
            for _ in range(count_sp):
                off1, off2 = rng.uniform(-0.045, 0.045), rng.uniform(-0.045, 0.045)
                # Local offset from shard centroid onto outer glossy surface
                local_pos = normal * (GLAZE_THICKNESS * 0.56) + t1 * off1 + t2 * off2
                yaw = float(rng.uniform(0, math.pi))
                dir_vec = t1 * math.cos(yaw) + t2 * math.sin(yaw)
                sprinkles_meta.append({
                    "shard_id": i,
                    "local_pos": [round(float(v), 5) for v in local_pos],
                    "dir": [round(float(v), 5) for v in dir_vec],
                    "normal": [round(float(v), 5) for v in normal],
                    "color_idx": int(rng.integers(0, 6)),
                })

    return final_shards, meta_list, sprinkles_meta


# =============================================================================
# 4. ASSEMBLE PHOTOREALISTIC GLAZED DONUT GLB
# =============================================================================

def build_full_donut_model():
    print("[Donut 1/3] Baking 1024x1024 golden brioche dough & glossy chocolate glaze PBR maps...")
    dough_alb, dough_nrm, glaze_alb, glaze_nrm = generate_donut_textures()

    dough_mat = create_pbr_material("donut_dough_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.84,
                                    base_image=dough_alb, normal_image=dough_nrm)
    glaze_mat = create_pbr_material("donut_glaze_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.14,
                                    base_image=glaze_alb, normal_image=glaze_nrm)

    scene = trimesh.Scene()

    print("[Donut 2/3] Sculpting plump brioche donut torus...")
    dough = make_brioche_donut_dough(dough_mat)
    scene.add_geometry(dough, node_name="donut_dough", geom_name="donut_dough")

    print("[Donut 3/3] Generating chunky Voronoi chocolate glaze shards & sprinkle map...")
    shards, shard_meta, sprinkles_meta = build_donut_glaze_shards_and_sprinkles(glaze_mat)
    for name, shard_mesh, centroid in shards:
        tf = trimesh.transformations.translation_matrix(centroid)
        scene.add_geometry(shard_mesh, node_name=name, geom_name=name, transform=tf)

    glb_path = MODEL_DIR / "crispy_donut.glb"
    scene.export(glb_path)

    meta = {
        "work_id": "crispy_donut",
        "model": "crispy_donut.glb",
        "major_r": MAJOR_R,
        "tube_r": TUBE_R,
        "shard_count": len(shard_meta),
        "shards": shard_meta,
        "sprinkles": sprinkles_meta,
    }
    (MODEL_DIR / "donut_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Exported photorealistic Donut GLB -> {glb_path} ({len(shard_meta)} shards, {len(sprinkles_meta)} sprinkles, {glb_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_full_donut_model()
