"""
Photorealistic 3D Modeling Pipeline for Digital Crispy Squishy (數位脆皮捏捏)
Work #05: Crispy Raw Honey Honeycomb (脆皮流心蜂蜜蜂巢)

Sculpts a mouthwatering chunky artisan hexagonal honeycomb block:
- Deeply sculpted 3D hexagonal beeswax chamber core (`honeycomb_wax_core`) featuring 37 actual
  recessed hexagonal prism cavities across the top face + organic honeycomb cellular side walls!
- Luminous golden liquid honey pool & glistening side honey drips (`honeycomb_liquid_honey`)
  brimming inside every hexagonal cavity and cascading softly down the 6 faces!
- 37 individual domed hexagonal sealed beeswax caps (`shell_shard_000..036`, zone='hex_cap') sealing
  every top cell + ~72 Voronoi crystallized-honey crispy side-crust shards wrapping all 6 outer walls
  (`shell_shard_037..`, zone='side') -> pressing anywhere pops open real hexagonal wax chambers &
  exposes gleaming oozing liquid honey!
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

# Cozy chunky artisan hexagonal honeycomb block (Width ~ 1.62, Height ~ 0.84)
HEX_RADIUS = 0.80
BLOCK_HEIGHT = 0.82
CELL_RADIUS = 0.118  # radius of each top hexagonal honeycomb chamber
CELL_DEPTH = 0.24
WALL_THICKNESS = 0.022
CAP_THICKNESS = 0.020


# =============================================================================
# 1. COLOR-NEUTRAL PHOTOREALISTIC BEESWAX & HONEY PBR TEXTURES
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


def generate_honeycomb_textures():
    """Color-neutral organic beeswax cellular normal map + crystallized honey crust texture."""
    size = 512
    rng = np.random.default_rng(505)

    # A. Beeswax chamber wall texture (organic waxy grain + soft hex-cell indentations for sides)
    low = smooth_noise_2d(rng, 20, size)
    fine = smooth_noise_2d(rng, 96, size)

    # Paint subtle hexagonal honeycomb pattern onto side-wall normal/albedo map!
    hex_img = Image.new("L", (size, size), 225)
    draw = ImageDraw.Draw(hex_img)
    r_px = 26
    dx = r_px * 1.5
    dy = r_px * math.sqrt(3.0)
    for row in range(-1, int(size / dy) + 3):
        for col in range(-1, int(size / dx) + 3):
            cx = col * dx
            cy = row * dy + (dy * 0.5 if col % 2 else 0.0)
            pts = [
                (cx + (r_px - 3.2) * math.cos(math.radians(60 * k)),
                 cy + (r_px - 3.2) * math.sin(math.radians(60 * k)))
                for k in range(6)
            ]
            draw.polygon(pts, fill=92)
    hex_img = hex_img.filter(ImageFilter.GaussianBlur(radius=1.6))
    hex_arr = np.asarray(hex_img, dtype=np.float32) / 255.0

    # Neutral luminance so any honey/floral flavor tint works cleanly!
    wax_lum = np.clip(185.0 + hex_arr * 68.0 + low * 12.0 + fine * 5.0, 115, 255).astype(np.uint8)
    wax_albedo = Image.fromarray(np.stack([wax_lum, wax_lum, wax_lum], axis=-1), mode="RGB")
    wax_normal = height_to_normal_map(hex_arr * 0.78 + low * 0.14 + fine * 0.08, strength=5.2)

    # B. Crystallized frosty honey-wax cap texture (subtle granular sugar-wax sparkle)
    cap_low = smooth_noise_2d(rng, 18, size)
    cap_fine = smooth_noise_2d(rng, 128, size)
    cap_lum = np.clip(244.0 + cap_low * 9.0 + cap_fine * 8.0, 210, 255).astype(np.uint8)
    cap_albedo = Image.fromarray(np.stack([cap_lum, cap_lum, cap_lum], axis=-1), mode="RGB")
    cap_normal = height_to_normal_map(0.5 + cap_low * 0.25 + cap_fine * 0.20, strength=2.4)

    wax_albedo.save(TEX_DIR / "honeycomb_wax_albedo.png")
    wax_normal.save(TEX_DIR / "honeycomb_wax_normal.png")
    cap_albedo.save(TEX_DIR / "honeycomb_cap_albedo.png")
    cap_normal.save(TEX_DIR / "honeycomb_cap_normal.png")
    return wax_albedo, wax_normal, cap_albedo, cap_normal


def create_pbr_material(name, base_color, roughness=0.5, metallic=0.0,
                        base_image=None, normal_image=None):
    kwargs = dict(name=name, baseColorFactor=base_color, roughnessFactor=roughness, metallicFactor=metallic)
    if base_image is not None:
        kwargs["baseColorTexture"] = base_image
    if normal_image is not None:
        kwargs["normalTexture"] = normal_image
    return trimesh.visual.material.PBRMaterial(**kwargs)


# =============================================================================
# 2. SCULPTED HEXAGONAL HONEYCOMB BLOCK + 37 REAL 3D RECESSED HEX CHAMBERS!
# =============================================================================

def generate_hex_cell_centers(rings=3, cell_r=CELL_RADIUS):
    """Generate axial hex grid centers for rings=0..3 (37 tightly packed hexagonal cells!)."""
    centers = []
    # Flat-top hexagons spaced seamlessly with tiny shared wax walls
    spacing = cell_r * 1.02
    for q in range(-rings, rings + 1):
        for r in range(-rings, rings + 1):
            s = -q - r
            if max(abs(q), abs(r), abs(s)) <= rings:
                x = spacing * 1.5 * q
                z = spacing * math.sqrt(3.0) * (r + 0.5 * q)
                centers.append((x, z, q, r))
    return centers


def hex_boundary_radius(theta, R=HEX_RADIUS, corner_soft=0.14):
    """Smoothly rounded hexagonal perimeter radius r(theta) for an artisan cut honeycomb slab."""
    # Exact flat-top hexagon radius: R * cos(pi/6) / cos(((theta + pi/6) mod pi/3) - pi/6)
    ang = ((theta + math.pi / 6.0) % (math.pi / 3.0)) - math.pi / 6.0
    r_exact = R * math.cos(math.pi / 6.0) / max(0.5, math.cos(ang))
    # Gently round the 6 corners so it feels organic & hand-cut
    r_round = R * (1.0 - corner_soft) + r_exact * corner_soft if corner_soft > 0.5 else (r_exact * (1.0 - corner_soft) + R * 0.92 * corner_soft)
    return r_round


def make_honeycomb_core_and_honey(cell_centers, wax_mat, honey_mat):
    """
    Build:
      1. `honeycomb_wax_core`: Solid chunky hexagonal wax block with 37 ACTUAL 3D hexagonal prism
         chamber walls sculpted across the top + soft organic beveled hex walls!
      2. `honeycomb_liquid_honey`: Gleaming golden liquid honey brimming inside all 37 chambers +
         lush sculpted viscous honey drips oozing smoothly down the 6 sides!
    """
    wax_parts = []
    honey_parts = []

    # A. Lower solid hexagonal honeycomb body (y = 0.005 to BLOCK_HEIGHT - CELL_DEPTH + 0.04)
    n_theta = 96
    n_v = 16
    y_bot = 0.005
    y_top_base = BLOCK_HEIGHT - CELL_DEPTH + 0.02
    verts, uvs, faces = [], [], []
    verts.append([0.0, y_bot, 0.0])
    uvs.append([0.5, 0.5])

    for iv in range(n_v + 1):
        s = iv / n_v
        y = y_bot + s * (y_top_base - y_bot)
        # Soft pillow bevel at bottom & gentle organic wax bulge
        bevel_s = 1.0 - 0.04 * (1.0 - min(1.0, s / 0.12)) ** 2
        bulge = 1.0 + 0.022 * math.sin(math.pi * s)
        for it in range(n_theta):
            th = 2.0 * math.pi * it / n_theta
            rr = hex_boundary_radius(th, HEX_RADIUS * 0.96, corner_soft=0.18) * bevel_s * bulge
            verts.append([rr * math.cos(th), y, rr * math.sin(th)])
            uvs.append([(it / n_theta) * 3.0, s * 1.1])

    top_c = len(verts)
    verts.append([0.0, y_top_base, 0.0])
    uvs.append([0.5, 0.5])

    for it in range(n_theta):
        itn = (it + 1) % n_theta
        faces.append([0, 1 + it, 1 + itn])
    for iv in range(n_v):
        r0, r1 = 1 + iv * n_theta, 1 + (iv + 1) * n_theta
        for it in range(n_theta):
            itn = (it + 1) % n_theta
            a, b, c, d = r0 + it, r0 + itn, r1 + itn, r1 + it
            faces.append([a, d, c])
            faces.append([a, c, b])
    last_row = 1 + n_v * n_theta
    for it in range(n_theta):
        itn = (it + 1) % n_theta
        faces.append([top_c, last_row + itn, last_row + it])

    base_block = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=False)
    base_block.fix_normals()
    base_block.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs), material=wax_mat)
    wax_parts.append(base_block)

    # B. 37 REAL 3D Sculpted Hexagonal Wax Chambers on top + brimming liquid honey inside each cell!
    y_cell_floor = BLOCK_HEIGHT - CELL_DEPTH
    y_cell_rim = BLOCK_HEIGHT
    r_outer = CELL_RADIUS * 1.03
    r_inner = CELL_RADIUS * 0.80  # crisp hexagonal wax walls!

    for cx, cz, q, r in cell_centers:
        # Hollow hexagonal wax prism wall (outer hex + inner hex + top rim + inner cavity wall)
        cv, cuv, cf = [], [], []
        for ring_i, (rad, py) in enumerate([
            (r_outer, y_cell_floor),
            (r_outer, y_cell_rim),
            (r_inner, y_cell_rim + 0.004),
            (r_inner, y_cell_floor + 0.02),
        ]):
            for k in range(6):
                ang = math.radians(60.0 * k)
                cv.append([cx + rad * math.cos(ang), py, cz + rad * math.sin(ang)])
                cuv.append([k / 6.0, ring_i / 3.0])

        for ring_i in range(3):
            r0, r1 = ring_i * 6, (ring_i + 1) * 6
            for k in range(6):
                kn = (k + 1) % 6
                a, b, c, d = r0 + k, r0 + kn, r1 + kn, r1 + k
                cf.append([a, d, c])
                cf.append([a, c, b])

        cell_wall = trimesh.Trimesh(vertices=np.array(cv), faces=np.array(cf), process=False)
        cell_wall.fix_normals()
        cell_wall.visual = trimesh.visual.TextureVisuals(uv=np.array(cuv), material=wax_mat)
        wax_parts.append(cell_wall)

        # Glistening liquid honey meniscus brimming inside each hexagonal cell!
        hv, huv, hf = [], [], []
        y_honey_edge = y_cell_rim - 0.032
        y_honey_center = y_cell_rim - 0.014  # cute glossy convex liquid surface tension meniscus!
        hv.append([cx, y_honey_center, cz])
        huv.append([0.5, 0.5])
        for k in range(6):
            ang = math.radians(60.0 * k)
            hv.append([cx + (r_inner * 1.04) * math.cos(ang), y_honey_edge, cz + (r_inner * 1.04) * math.sin(ang)])
            huv.append([0.5 + 0.4 * math.cos(ang), 0.5 + 0.4 * math.sin(ang)])
        for k in range(6):
            kn = (k + 1) % 6
            hf.append([0, 1 + kn, 1 + k])

        h_pool = trimesh.Trimesh(vertices=np.array(hv), faces=np.array(hf), process=False)
        h_pool.fix_normals()
        h_pool.visual = trimesh.visual.TextureVisuals(uv=np.array(huv), material=honey_mat)
        honey_parts.append(h_pool)

    # C. Lush glossy thick honey drips cascading visibly down the EXTERIOR of the 6 hexagonal walls!
    rng = np.random.default_rng(509)
    n_drips = 14
    for i in range(n_drips):
        th = 2.0 * math.pi * (i + rng.uniform(-0.22, 0.22)) / n_drips
        rr = hex_boundary_radius(th, HEX_RADIUS * 0.992, corner_soft=0.18)
        drip_len = rng.uniform(0.24, 0.56)
        drip_w = rng.uniform(0.055, 0.085)
        y_start = BLOCK_HEIGHT + 0.012
        y_end = max(0.06, y_start - drip_len)

        # Smooth teardrop drip bead hugging the side wall
        dv, df = [], []
        n_u, n_s = 14, 10
        ca, sa = math.cos(th), math.sin(th)
        tx, tz = -sa, ca
        for iseg in range(n_s + 1):
            s = iseg / n_s  # 0 at top -> 1 at glossy rounded droplet tip
            yy = y_start - s * (y_start - y_end)
            # Bulbous teardrop bulge near bottom tip!
            w_s = drip_w * (0.65 + 0.55 * math.sin(math.pi * (s ** 0.72))) * (1.0 - 0.85 * max(0.0, s - 0.82) / 0.18)
            thick_s = 0.032 * (0.45 + 0.85 * (s ** 1.3)) * (1.0 - 0.8 * max(0.0, s - 0.85) / 0.15)
            for iu in range(n_u):
                phi = 2.0 * math.pi * iu / n_u
                out_r = rr + max(0.0, math.cos(phi)) * thick_s - 0.008
                lat = math.sin(phi) * w_s
                dv.append([out_r * ca + lat * tx, yy, out_r * sa + lat * tz])
        for iseg in range(n_s):
            r0, r1 = iseg * n_u, (iseg + 1) * n_u
            for iu in range(n_u):
                iun = (iu + 1) % n_u
                a, b, c, d = r0 + iu, r0 + iun, r1 + iun, r1 + iu
                df.append([a, d, c])
                df.append([a, c, b])
        dm = trimesh.Trimesh(vertices=np.array(dv), faces=np.array(df), process=False)
        dm.fix_normals()
        dm.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(dm.vertices), 2)), material=honey_mat)
        honey_parts.append(dm)

    # Thin glistening honey puddle ring hugging the base!
    puddle = trimesh.creation.cylinder(radius=HEX_RADIUS * 0.95, height=0.016, sections=48)
    puddle.apply_translation([0.0, 0.010, 0.0])
    puddle.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(puddle.vertices), 2)), material=honey_mat)
    honey_parts.append(puddle)

    wax_core = trimesh.util.concatenate(wax_parts)
    wax_core = trimesh.Trimesh(vertices=wax_core.vertices, faces=wax_core.faces,
                               vertex_normals=wax_core.vertex_normals.copy(), process=False)
    wax_core.visual = trimesh.visual.TextureVisuals(
        uv=np.vstack([p.visual.uv for p in wax_parts]), material=wax_mat
    )

    liquid_honey = trimesh.util.concatenate(honey_parts)
    liquid_honey = trimesh.Trimesh(vertices=liquid_honey.vertices, faces=liquid_honey.faces,
                                   vertex_normals=liquid_honey.vertex_normals.copy(), process=False)
    liquid_honey.visual = trimesh.visual.TextureVisuals(
        uv=np.zeros((len(liquid_honey.vertices), 2)), material=honey_mat
    )
    return wax_core, liquid_honey


# =============================================================================
# 3. 37 SEALED HEXAGONAL WAX CAPS + 72 VORONOI CRYSTALLIZED HONEY SIDE SHARDS!
# =============================================================================

def extrude_shard_from_3d_ring(outer_ring, outer_normals, thickness, material):
    """
    Split every Honeycomb shard cleanly into:
      1) `outer_mesh`: Single-sided smooth seamless outer beeswax skin (ZERO premature crack lines!)
      2) `wall_mesh`:  Extruded thick wax fracture walls + inner face (hidden when intact, revealed on crack!)
    """
    n = len(outer_ring)
    if n < 3:
        return None
    c_out = np.mean(outer_ring, axis=0)
    c_nrm = np.mean(outer_normals, axis=0)
    c_nrm /= (np.linalg.norm(c_nrm) + 1e-12)

    # Robust signed-area winding check across all polygon edges (never fails on subdivided flat edges!)
    area_vec = np.zeros(3, dtype=np.float64)
    for i in range(n):
        area_vec += np.cross(outer_ring[i] - c_out, outer_ring[(i + 1) % n] - c_out)
    if np.dot(area_vec, c_nrm) < 0:
        outer_ring = outer_ring[::-1]
        outer_normals = outer_normals[::-1]

    c_out_domed = c_out + c_nrm * (0.012 if abs(c_nrm[1]) > 0.8 else 0.0)
    centroid = c_out - c_nrm * (thickness * 0.45)

    # 1) Seamless outer skin
    o_verts, o_nrms, o_uvs, o_faces = [], [], [], []
    for p, nrm in zip(outer_ring, outer_normals):
        o_verts.append(p)
        o_nrms.append(nrm)
        o_uvs.append([0.5 + p[0] * 0.6, 0.5 + p[2] * 0.6])
    o_verts.append(c_out_domed)
    o_nrms.append(c_nrm)
    o_uvs.append([0.5 + c_out[0] * 0.6, 0.5 + c_out[2] * 0.6])
    for i in range(n):
        o_faces.append([n, i, (i + 1) % n])

    outer_mesh = trimesh.Trimesh(
        vertices=np.array(o_verts, dtype=np.float64) - centroid,
        faces=np.array(o_faces, dtype=np.int64),
        vertex_normals=np.array(o_nrms, dtype=np.float64),
        process=False,
    )
    outer_mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(o_uvs, dtype=np.float64), material=material)

    # 2) Thick fracture walls + inner face (hidden while intact -> 0% initial cracks on honeycomb!)
    inner_ring = [p - nrm * thickness for p, nrm in zip(outer_ring, outer_normals)]
    c_in = c_out - c_nrm * thickness
    w_verts, w_nrms, w_uvs, w_faces = [], [], [], []

    for p, nrm in zip(inner_ring, outer_normals):
        w_verts.append(p)
        w_nrms.append(-nrm)
        w_uvs.append([0.5 + p[0] * 0.6, 0.5 + p[2] * 0.6])
    in_c = len(w_verts)
    w_verts.append(c_in)
    w_nrms.append(-c_nrm)
    w_uvs.append([0.5 + c_in[0] * 0.6, 0.5 + c_in[2] * 0.6])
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


def build_honeycomb_shards(cell_centers, cap_mat):
    """
    Build:
      - 37 individual domed hexagonal beeswax caps sealing every top honeycomb chamber!
      - 72 periodic Voronoi crystallized-honey wax crust shards wrapping the 6 side walls!
    """
    shards_out = []

    # Part A: 37 Top Sealed Hexagonal Wax Caps (exact match to each chamber!)
    y_cap = BLOCK_HEIGHT + 0.016
    for cx, cz, q, r in cell_centers:
        ring_3d = []
        nrms_3d = []
        for k in range(6):
            ang = math.radians(60.0 * k)
            px = cx + (CELL_RADIUS * 1.03) * math.cos(ang)
            pz = cz + (CELL_RADIUS * 1.03) * math.sin(ang)
            ring_3d.append(np.array([px, y_cap, pz], dtype=np.float64))
            nrms_3d.append(np.array([0.0, 1.0, 0.0], dtype=np.float64))
        res = extrude_shard_from_3d_ring(ring_3d, nrms_3d, CAP_THICKNESS, cap_mat)
        if res is not None:
            outer_m, wall_m, centroid, nrm = res
            shards_out.append((outer_m, wall_m, centroid, nrm, "hex_cap"))

    # Part B: 72 Crystallized Honey-Wax Side Crust Shards around the 6 hexagonal walls
    rng = np.random.default_rng(5026)
    circum = 2.0 * math.pi * HEX_RADIUS
    h_side = BLOCK_HEIGHT + 0.018
    cols, rows = 18, 4
    base_pts = []
    for r_i in range(rows):
        for c_i in range(cols):
            u = ((c_i + 0.5 + (0.38 if r_i % 2 else 0.0) + rng.uniform(-0.32, 0.32)) / cols) * circum
            u = u % circum
            v = ((r_i + 0.5 + rng.uniform(-0.30, 0.30)) / rows) * h_side
            v = float(np.clip(v, 0.04, h_side - 0.04))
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
        poly = clip_polygon_halfplane(poly, 0.0, 1.0, -0.012)
        poly = clip_polygon_halfplane(poly, 0.0, -1.0, h_side)
        if len(poly) < 3:
            continue

        sub_poly = []
        for i in range(len(poly)):
            p0, p1 = np.array(poly[i]), np.array(poly[(i + 1) % len(poly)])
            steps = max(1, int(math.ceil(float(np.linalg.norm(p1 - p0)) / 0.10)))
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
            th = (u_val / circum) * 2.0 * math.pi
            rr = hex_boundary_radius(th, HEX_RADIUS * 1.035, corner_soft=0.18) + 0.012 * math.sin(math.pi * v_val / h_side)
            pos = np.array([rr * math.cos(th), v_val, rr * math.sin(th)], dtype=np.float64)
            # Guaranteed outward hex normal
            eps = 0.02
            r_p = hex_boundary_radius(th + eps, HEX_RADIUS * 1.035, corner_soft=0.18)
            r_m = hex_boundary_radius(th - eps, HEX_RADIUS * 1.035, corner_soft=0.18)
            p_p = np.array([r_p * math.cos(th + eps), v_val, r_p * math.sin(th + eps)])
            p_m = np.array([r_m * math.cos(th - eps), v_val, r_m * math.sin(th - eps)])
            tang = p_p - p_m
            nrm = np.cross(np.array([0.0, 1.0, 0.0]), tang)
            if np.dot(nrm, np.array([math.cos(th), 0.0, math.sin(th)])) < 0:
                nrm = -nrm
            if np.dot(nrm, np.array([math.cos(th), 0.0, math.sin(th)])) < 0:
                nrm = -nrm
            nrm /= (np.linalg.norm(nrm) + 1e-12)
            ring_3d.append(pos)
            nrms_3d.append(nrm)

        res = extrude_shard_from_3d_ring(ring_3d, nrms_3d, WALL_THICKNESS, cap_mat)
        if res is not None:
            outer_m, wall_m, centroid, nrm = res
            shards_out.append((outer_m, wall_m, centroid, nrm, "side"))

    centroids = np.array([s[2] for s in shards_out])
    final_shards, meta_list = [], []
    for i, (outer_m, wall_m, centroid, normal, zone) in enumerate(shards_out):
        name = f"shell_shard_{i:03d}"
        wall_name = f"shell_wall_{i:03d}"
        dists = np.linalg.norm(centroids - centroid, axis=1)
        neighbors = [int(j) for j in np.argsort(dists)[1:7] if dists[j] < 0.34]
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
# 4. ASSEMBLE PHOTOREALISTIC HONEYCOMB GLB
# =============================================================================

def build_full_honeycomb_model():
    print("[Honeycomb 1/3] Baking beeswax cellular & crystallized honey PBR maps...")
    wax_alb, wax_nrm, cap_alb, cap_nrm = generate_honeycomb_textures()

    wax_mat = create_pbr_material("honeycomb_wax_mat", [1.0, 1.0, 1.0, 1.0], roughness=0.46,
                                  base_image=wax_alb, normal_image=wax_nrm)
    honey_mat = create_pbr_material("honeycomb_honey_mat", [1.0, 0.78, 0.18, 0.92], roughness=0.06)
    cap_mat = create_pbr_material("honeycomb_cap_mat", [1.0, 0.96, 0.80, 0.90], roughness=0.18,
                                  base_image=cap_alb, normal_image=cap_nrm)

    scene = trimesh.Scene()
    cell_centers = generate_hex_cell_centers(rings=3, cell_r=CELL_RADIUS)

    print(f"[Honeycomb 2/3] Sculpting {len(cell_centers)} 3D hexagonal chambers & oozing honey drips...")
    wax_core, liquid_honey = make_honeycomb_core_and_honey(cell_centers, wax_mat, honey_mat)
    scene.add_geometry(wax_core, node_name="honeycomb_wax_core", geom_name="honeycomb_wax_core")
    scene.add_geometry(liquid_honey, node_name="honeycomb_liquid_honey", geom_name="honeycomb_liquid_honey")

    print("[Honeycomb 3/3] Generating seamless sealed hex wax caps + zero-crack side shards...")
    shards, shard_meta = build_honeycomb_shards(cell_centers, cap_mat)
    for name, wall_name, outer_m, wall_m, centroid in shards:
        tf = trimesh.transformations.translation_matrix(centroid)
        scene.add_geometry(outer_m, node_name=name, geom_name=name, transform=tf)
        scene.add_geometry(wall_m, node_name=wall_name, geom_name=wall_name, transform=tf)

    glb_path = MODEL_DIR / "crispy_honeycomb.glb"
    scene.export(glb_path)

    meta = {
        "work_id": "honeycomb",
        "model": "crispy_honeycomb.glb",
        "hex_radius": HEX_RADIUS,
        "shard_count": len(shard_meta),
        "shards": shard_meta,
    }
    (MODEL_DIR / "honeycomb_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Exported photorealistic Honeycomb GLB -> {glb_path} ({len(shard_meta)} shards, {glb_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_full_honeycomb_model()
