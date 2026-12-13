#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "manifold3d>=3.0",
#   "trimesh>=4.4",
#   "numpy>=1.26",
#   "scipy>=1.11",
#   "lxml>=5.0",
#   "networkx>=3.0",
# ]
# ///
"""Universal JSON-driven childhood home 3D print & digital GLB compiler.

Reads any house.json (plus optional USGS 3DEP terrain_dem.npz) and generates:
  - <slug>_base.stl      : Watertight single-body yard + hollow house + sculpted interior (mm)
  - <slug>_roof.stl      : Watertight lift-off horizontal-shingle roof lid w/ 0.35mm lip (mm)
  - <slug>_project.3mf   : Multi-object 3MF ready to open in Bambu Studio / PrusaSlicer / OrcaSlicer
  - <slug>_digital.glb   : Y-up meter-scale GLB with separate roof/interior/base nodes for web viewer
  - audit.json           : Mathematical watertightness, interference, clearance & bed-fit audit
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh as tm
from manifold3d import CrossSection, Manifold as M, Mesh
from scipy.interpolate import RegularGridInterpolator

sys.path.insert(0, str(Path(__file__).resolve().parent))
from furniture_kit import box, build_furniture_item, drum, join, plaque

FT_TO_MM = 304.8


class TerrainField:
    """Evaluates real-world terrain Z (in house-local feet) from a DEM .npz or parametric slope."""

    def __init__(self, spec: dict, dem_path: Path | None = None, rotation_deg: float = 0.0):
        self.spec = spec
        self.interp = None
        self.center_z_m = 0.0
        self.rot = math.radians(rotation_deg)
        if dem_path and dem_path.exists():
            data = np.load(dem_path)
            x_m = np.asarray(data["x_m"], dtype=np.float64)
            y_m = np.asarray(data["y_m"], dtype=np.float64)
            z_m = np.asarray(data["z_m"], dtype=np.float64)
            self.center_z_m = float(z_m[z_m.shape[0] // 2, z_m.shape[1] // 2])
            self.interp = RegularGridInterpolator((y_m, x_m), z_m, bounds_error=False, fill_value=None)

    def z_ft(self, x_ft: float, y_ft: float) -> float:
        if self.interp is not None:
            xm, ym = x_ft * 0.3048, y_ft * 0.3048
            c, s = math.cos(self.rot), math.sin(self.rot)
            rx, ry = xm * c - ym * s, xm * s + ym * c
            z_m = float(self.interp([[ry, rx]])[0])
            return (z_m - self.center_z_m) / 0.3048

        sl = self.spec.get("site", {}).get("slope", {})
        front_g = float(sl.get("front_grade_ft", 0.0))
        rear_g = float(sl.get("rear_grade_ft", -5.0))
        far_g = float(sl.get("far_back_grade_ft", -8.0))
        swale = float(sl.get("road_swale_dip_ft", -0.5))
        hx = float(self.spec["house"]["width_x_ft"]) / 2.0
        if x_ft >= hx:
            t = min((x_ft - hx) / 18.0, 1.0)
            return front_g + swale * math.sin(t * math.pi)
        if x_ft >= -hx:
            t = (hx - x_ft) / (2.0 * hx)
            return front_g + t * (rear_g - front_g)
        t = min((-hx - x_ft) / 25.0, 1.0)
        return rear_g + t * (far_g - rear_g)


def _to_trimesh(shape: M, rgba: tuple[int, int, int, int] | None = None) -> tm.Trimesh:
    raw = shape.to_mesh()
    mesh = tm.Trimesh(np.asarray(raw.vert_properties[:, :3], dtype=np.float64), np.asarray(raw.tri_verts, dtype=np.int64), process=False)
    if rgba is not None:
        mesh.visual = tm.visual.TextureVisuals(
            material=tm.visual.material.PBRMaterial(
                baseColorFactor=[c / 255.0 for c in rgba],
                roughnessFactor=0.80,
                metallicFactor=0.02,
            )
        )
    return mesh


def build_terrain_plinth(spec: dict, terrain: TerrainField, s: float) -> tuple[M, float]:
    """Build watertight contoured terrain plinth (mm), returning (manifold, z_floor_base_mm)."""
    site = spec["site"]
    x0, x1, y0, y1 = [float(v) * s for v in site["plinth_bounds_ft"]]
    base_thick = float(site.get("base_thickness_mm", 12.0))
    nx, ny = 65, 65
    xs = np.linspace(x0, x1, nx)
    ys = np.linspace(y0, y1, ny)
    zs = np.zeros((ny, nx), dtype=np.float64)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            zs[j, i] = terrain.z_ft(x / s, y / s) * s

    z_bot = float(zs.min()) - base_thick
    top_verts = np.column_stack([np.tile(xs, ny), np.repeat(ys, nx), zs.ravel()])
    bot_verts = np.column_stack([np.tile(xs, ny), np.repeat(ys, nx), np.full(nx * ny, z_bot)])
    verts = np.vstack([top_verts, bot_verts]).astype(np.float32)

    N = nx * ny
    faces = []
    # Top surface (+Z) & bottom surface (-Z)
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            b, c, d = a + 1, a + nx, a + nx + 1
            faces.extend([(a, b, d), (a, d, c)])
            faces.extend([(N + a, N + d, N + b), (N + a, N + c, N + d)])
    # Four perimeter skirts
    for i in range(nx - 1):
        a, b = i, i + 1
        faces.extend([(a, N + a, N + b), (a, N + b, b)])
        a2, b2 = (ny - 1) * nx + i, (ny - 1) * nx + i + 1
        faces.extend([(a2, b2, N + b2), (a2, N + b2, N + a2)])
    for j in range(ny - 1):
        a, b = j * nx, (j + 1) * nx
        faces.extend([(a, b, N + b), (a, N + b, N + a)])
        a2, b2 = j * nx + (nx - 1), (j + 1) * nx + (nx - 1)
        faces.extend([(a2, N + a2, N + b2), (a2, N + b2, b2)])

    land = M(Mesh(verts, np.asarray(faces, dtype=np.uint32)))

    # Ease plan corners
    rad = float(site.get("corner_radius_mm", 6.0))
    if rad > 0.5:
        edge = CrossSection.square((x1 - x0 - 2 * rad, y1 - y0 - 2 * rad)).offset(rad, quality=24)
        land ^= edge.extrude(300.0).translate((x0 + rad, y0 + rad, z_bot - 5.0))

    # Optional driveway (recessed + textured gravel or smooth paved)
    drv = site.get("driveway") or {}
    pts_ft = drv.get("points_ft") or []
    if len(pts_ft) >= 2:
        pts = np.asarray(pts_ft, dtype=np.float64) * s
        v = np.gradient(pts, axis=0)
        norms = np.c_[-v[:, 1], v[:, 0]] / np.maximum(np.linalg.norm(v, axis=1)[:, None], 1e-6)
        half_w = float(drv.get("width_ft", 10.5)) * s / 2.0

        def ribbon(offset: float) -> M:
            dr = norms * (half_w + offset)
            poly = np.vstack([pts - dr, (pts + dr)[::-1]])
            return CrossSection([poly]).extrude(300.0).translate((0, 0, z_bot - 5.0))

        drive = ribbon(0.0)
        land -= (ribbon(1.5) - drive) - land.translate((0, 0, -1.0))
        land -= drive - land.translate((0, 0, -0.65))
        if drv.get("style", "gravel") == "gravel":
            rng = np.random.default_rng(1995)
            stones = []
            for a, b in zip(pts, pts[1:]):
                seg_len = float(np.linalg.norm(b - a))
                if seg_len < 1.0:
                    continue
                n_vec = np.array([-(b[1] - a[1]), b[0] - a[0]]) / seg_len
                for t in np.arange(0.02, 0.99, 2.3 / seg_len):
                    for f in np.arange(-0.44, 0.45, 0.075):
                        px, py = a + t * (b - a) + n_vec * (2 * half_w * f) + rng.uniform(-0.6, 0.6, 2)
                        if px < x0 + 2 or px > x1 - 2 or py < y0 + 2 or py > y1 - 2:
                            continue
                        pz = terrain.z_ft(px / s, py / s) * s
                        rock = M.cylinder(rng.uniform(1.1, 1.5), rng.uniform(0.75, 1.1), 0.45, 7)
                        stones.append(rock.scale((1.0, 0.8, 1.0)).rotate((0, 0, rng.uniform(0, 180))).translate((px, py, pz - 1.45)))
            if stones:
                land = land + (join(stones) ^ drive ^ land.translate((0, 0, 0.60)))

    # Raised beveled front plaque on +X face
    title = spec.get("meta", {}).get("plaque_text", "")
    if title:
        plq = plaque(title, max_width_mm=(y1 - y0) * 0.82)
        z_front_mid = z_bot + max((float(zs[:, -1].min()) - z_bot) * 0.50, 9.0)
        land = land + plq.translate((x1, (y0 + y1) / 2.0, z_front_mid))

    return land, z_bot


def build_exterior(spec: dict, terrain: TerrainField, s: float, z_bot: float) -> tuple[M, float, float, float]:
    """Build foundation, hollow pierced clapboard walls, windows/shutters, doors, front entry & back deck."""
    h = spec["house"]
    hx = float(h["width_x_ft"]) * 0.5 * s
    hy = float(h["length_y_ft"]) * 0.5 * s
    floor_z = float(h["main_floor_z_ft"]) * s
    wall_top = floor_z + float(h["wall_height_ft"]) * s
    wall_t = max(0.55 * s, 2.0)

    # Walkout concrete foundation block + water-table trim ring
    f_inset = 0.25 * s
    parts: list[M] = [
        box(0, 0, z_bot, 2 * (hx - f_inset), 2 * (hy - f_inset), floor_z - z_bot + 0.5),
        box(0, 0, floor_z - 0.5, 2 * hx + 0.7, 2 * hy + 0.7, max(0.28 * s, 1.1)),
    ]

    # Basement walkout door + hopper windows + concrete stoop
    bsmt = h.get("basement") or {}
    if bsmt.get("door"):
        bd = bsmt["door"]
        by = float(bd["along_ft"]) * s
        bw = float(bd.get("width_ft", 3.0)) * s
        bh = float(bd.get("height_ft", 6.5)) * s
        bz = floor_z - bh - 0.35 * s
        panel = box(0, 0, 0, 1.75, bw + 0.45, bh)
        for dy in (-bw / 4, bw / 4):
            for z0, hh in [(bh * 0.08, bh * 0.34), (bh * 0.48, bh * 0.36)]:
                panel -= box(0.85, dy, z0, 0.9, bw / 2 - 1.3, hh, 0.14)
        panel += M.sphere(0.95, 16).translate((1.05, bw * 0.36, bh * 0.44))
        parts.append(panel.rotate((0, 0, 180)).translate((-(hx - f_inset) - 0.1, by, bz)))
        stoop_z = terrain.z_ft((-(hx - f_inset) - 2.0 * s) / s, by / s) * s
        parts.append(box(-(hx - f_inset) - 1.9 * s, by, stoop_z - 2.0, 3.8 * s, bw + 1.4 * s, 2.8))

    for hp in bsmt.get("hoppers", []):
        hy_pos = float(hp["along_ft"]) * s
        hw = float(hp.get("width_ft", 3.0)) * s
        hh = float(hp.get("height_ft", 1.6)) * s
        hz = floor_z - 1.8 * s
        frame = box(-(hx - f_inset), hy_pos, hz - hh / 2, 1.35, hw, hh) - box(-(hx - f_inset) - 0.2, hy_pos, hz - hh / 2 + 0.9, 1.2, hw - 1.8, hh - 1.8)
        mull = box(-(hx - f_inset) - 0.2, hy_pos, hz - hh / 2, 1.1, 1.15, hh) + box(-(hx - f_inset) - 0.2, hy_pos, hz - 0.55, 1.1, hw, 1.1)
        parts.extend([frame, mull])

    # Hollow exterior walls + clapboard courses
    outer = box(0, 0, floor_z - 0.5, 2 * hx, 2 * hy, wall_top - floor_z + 0.5)
    inner = box(0, 0, floor_z - 0.1, 2 * (hx - wall_t), 2 * (hy - wall_t), wall_top - floor_z + 2.0)
    shell = outer - inner
    course_h = max(0.75 * s, 2.6)
    relief = max(0.10 * s, 0.40)
    cz = floor_z + course_h * 0.6
    bands = []
    while cz + course_h * 0.35 < wall_top:
        bands.append(
            box(0, 0, cz - course_h * 0.35, 2 * (hx + relief), 2 * (hy + relief), course_h * 0.70)
            - box(0, 0, cz - course_h * 0.5, 2 * (hx - 0.3), 2 * (hy - 0.3), course_h)
        )
        cz += course_h
    shell = shell + join(bands)

    # Cut pierced window & door openings + add trim, mullions, louvered shutters & doors
    cutters: list[M] = []
    trim_parts: list[M] = []
    for op in h.get("openings", []):
        wall = op["wall"]
        along = float(op["along_ft"]) * s
        ow = float(op["width_ft"]) * s
        oh = float(op["height_ft"]) * s
        sill = floor_z + float(op.get("sill_ft", 2.4)) * s
        kind = op.get("kind", "window")
        is_x = wall in ("+x", "-x")
        sign = 1.0 if wall.startswith("+") else -1.0
        angle = (0 if sign > 0 else 180) if is_x else (90 if sign > 0 else -90)
        wx, wy = (sign * hx, along) if is_x else (along, sign * hy)

        # Piercing cutter
        cut = box(0, 0, sill, wall_t * 3.0, ow, oh).rotate((0, 0, angle)).translate((wx, wy, 0))
        cutters.append(cut)

        # Exterior casing + sill
        cw = max(1.15, 0.32 * s)
        frame = (
            box(relief, 0, sill - cw * 0.3, wall_t + 1.1, ow + 2 * cw, oh + 1.3 * cw)
            - box(relief, 0, sill, wall_t + 2.5, ow, oh)
        )
        if kind == "window":
            frame += box(relief + 0.45, 0, sill - cw * 0.6, wall_t + 1.4, ow + 2.6 * cw, cw * 0.85)
            # Recessed window mullions
            frame += box(-0.2, 0, sill, 1.15, 1.15, oh) + box(-0.2, 0, sill + oh * 0.5 - 0.55, 1.15, ow, 1.15)
            if op.get("shutters"):
                sw = max(ow * 0.32, 2.8)
                for side in (-1, 1):
                    sy = side * (ow / 2 + cw + sw / 2 - 0.2)
                    sh = box(relief + 0.55, sy, sill, 1.15, sw, oh)
                    for dz in np.arange(1.0, oh - 0.9, 1.55):
                        sh += box(relief + 0.95, sy, sill + dz, 0.65, sw - 0.9, 0.72, 0.1)
                    frame += sh
        elif kind == "door":
            panel = box(0, 0, sill, 1.65, ow + 0.3, oh)
            for dy in (-ow / 4, ow / 4):
                for z0, hh in [(oh * 0.08, oh * 0.34), (oh * 0.48, oh * 0.34)]:
                    panel -= box(0.8, dy, sill + z0, 0.85, ow / 2 - 1.25, hh, 0.14)
            panel += M.sphere(0.95, 16).translate((1.0, ow * 0.35, sill + oh * 0.44))
            frame += panel
        elif kind == "sliding_door":
            # Open left panel, fixed right glass frame + handle + threshold track
            frame += box(0, 0, sill, 1.65, 1.45, oh)
            frame += box(0, 0, sill - 0.2, 2.8, ow + 0.5, 1.35)
            frame += box(0.3, 1.2, sill + oh * 0.38, 1.25, 1.15, 4.1, 0.2)

        trim_parts.append(frame.rotate((0, 0, angle)).translate((wx, wy, 0)))

    shell = (shell - join(cutters)) + join(trim_parts)

    # Corner trim boards
    cb = max(0.45 * s, 1.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            shell += box(sx * (hx + relief * 0.4), sy * (hy + relief * 0.4), floor_z - 0.3, cb, cb, wall_top - floor_z + 0.3)
    parts.append(shell)

    # Front Entry (Basic Steps or Full Porch)
    fe = spec.get("front_entry") or {}
    if fe:
        yc = float(fe.get("y_center_ft", 0.0)) * s
        fw = float(fe.get("width_y_ft", 4.4)) * s
        ld = float(fe.get("landing_x_ft", 3.0)) * s
        run = float(fe.get("stair_run_x_ft", 4.2)) * s
        n_st = int(fe.get("n_steps", 4))
        fz_e = floor_z - 0.15 * s
        bot_z = terrain.z_ft((hx + ld + run) / s, yc / s) * s
        # Landing deck + support posts
        parts.append(box(hx + ld / 2, yc, fz_e - 1.6, ld + 0.6, fw, 1.6))
        for sy in (-1, 1):
            py = yc + sy * (fw / 2 - 1.0)
            tz = terrain.z_ft((hx + ld - 1.0) / s, py / s) * s - 2.0
            parts.append(box(hx + ld - 1.0, py, tz, 2.0, 2.0, fz_e + 8.8 - tz))
            tz2 = terrain.z_ft((hx + ld + run) / s, py / s) * s - 2.0
            parts.append(box(hx + ld + run - 0.8, py, tz2, 2.0, 2.0, bot_z + 8.8 - tz2))
            parts.append(M.batch_hull([box(hx + ld - 1.0, py, fz_e + 7.4, 1.6, 1.6, 1.6), box(hx + ld + run - 0.8, py, bot_z + 7.4, 1.6, 1.6, 1.6)]))
            parts.append(box(hx + ld / 2, py, fz_e + 7.4, ld, 1.6, 1.6))
        rise = (fz_e - bot_z) / max(n_st, 1)
        for i in range(n_st):
            sx_c = hx + ld + (i + 0.5) * (run / n_st)
            tz_s = fz_e - (i + 1) * rise
            parts.append(box(sx_c, yc, bot_z - 2.0, run / n_st + 0.5, fw, tz_s - bot_z + 2.2))
        parts.append(box(hx + ld + run + 2.0 * s, yc, bot_z - 1.5, 4.2 * s, fw + 1.0 * s, 2.2))

    # Elevated Back Deck + Open-Board Stairs (or solid stairs)
    bd = spec.get("back_deck") or {}
    if bd.get("present"):
        dd = float(bd.get("depth_x_ft", 10.0)) * s
        y0 = float(bd["y_min_ft"]) * s
        y1 = float(bd["y_max_ft"]) * s
        x0, x1 = -hx - dd, -hx
        mid_x, mid_y = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        dz = floor_z - 0.25 * s
        parts.append(box(mid_x + 0.2, mid_y, dz - 2.1, dd + 0.5, y1 - y0, 1.7))
        # Grooved deck planks
        n_planks = max(int(dd / 2.0), 10)
        pitch = dd / n_planks
        for i in range(n_planks):
            parts.append(box(x0 + (i + 0.5) * pitch, mid_y, dz - 0.75, pitch - 0.25, y1 - y0, 0.75, 0.08))
        # Joists & tall posts down to walkout grade
        for py in (y0 + 1.1, mid_y, y1 - 1.1):
            parts.append(box(mid_x, py, dz - 4.3, dd + 0.4, 2.0, 2.4))
            for px in (x0 + 1.2, mid_x):
                tz = terrain.z_ft(px / s, py / s) * s - 2.0
                parts.append(box(px, py, tz, 2.4, 2.4, dz - 3.9 - tz))

        def rail_span(rx: float, ry: float, length: float, angle: float) -> M:
            if length < 2.0:
                return M()
            rp = [box(length / 2, 0, dz + 10.2, length + 1.8, 1.9, 1.55, 0.2), box(length / 2, 0, dz + 1.3, length, 1.3, 1.2)]
            npick = max(round(length / 3.5), 1)
            for i in range(npick + 1):
                w_p = 1.85 if i in (0, npick) or i % 6 == 0 else 1.20
                rp.append(box(i * length / npick, 0, dz - 0.5, w_p, w_p, 11.2))
            return join(rp).rotate((0, 0, angle)).translate((rx, ry, 0))

        s_left = float(bd.get("stair_x_min_ft", -hx / s - dd / s + 1.5)) * s
        s_right = float(bd.get("stair_x_max_ft", s_left / s + 3.6)) * s
        parts.extend([
            rail_span(x0 + 1.0, y0 + 1.0, y1 - y0 - 2.0, 90),
            rail_span(x0 + 1.0, y1 - 1.0, dd - 2.0, 0),
            rail_span(x0 + 1.0, y0 + 1.0, max(s_left - x0 - 2.0, 0.0), 0),
            rail_span(s_right + 1.0, y0 + 1.0, max(x1 - s_right - 2.0, 0.0), 0),
        ])

        run = float(bd.get("stair_run_ft", 10.0)) * s
        n_st = int(bd.get("n_steps", 11))
        foot_z = terrain.z_ft(((s_left + s_right) / 2.0) / s, (y0 - run) / s) * s
        rise = (dz - foot_z) / (n_st + 1)
        if bd.get("stair_style", "open_boards") == "open_boards":
            # Two open angled stringer beams + individual spaced tread boards (wide open underneath!)
            for sx_st in (s_left + 1.35, s_right - 1.35):
                parts.append(M.batch_hull([
                    box(sx_st, y0 + 1.0, dz - 4.0, 1.95, 1.4, 3.8),
                    box(sx_st, y0 - run - 0.4, foot_z - 3.6, 1.95, 1.4, 4.1),
                ]))
            for i in range(n_st):
                parts.append(box((s_left + s_right) / 2.0, y0 - run * (i + 0.5) / n_st, dz - (i + 1) * rise - 1.45, s_right - s_left, run / n_st - 0.30, 1.45, 0.15))
        else:
            for i in range(n_st):
                cy = y0 - run * (i + 0.5) / n_st
                tz_step = dz - (i + 1) * rise
                parts.append(box((s_left + s_right) / 2.0, cy, foot_z - 2.0, s_right - s_left, run / n_st + 0.3, tz_step - foot_z + 2.0))

    return join(parts).trim_by_plane((0, 0, -1), -wall_top), floor_z, wall_top, wall_t


def build_interior_walls(spec: dict, s: float, floor_z: float, wall_top: float, lip_mm: float) -> M:
    """Build interior partition walls trimmed cleanly below the roof registration lip."""
    pt = max(0.38 * s, 1.35)
    top_trim = wall_top - lip_mm - 0.48
    h = top_trim - (floor_z - 0.6)
    parts: list[M] = []
    for p in spec.get("interior", {}).get("partitions", []):
        x1, y1 = float(p["p1"][0]) * s, float(p["p1"][1]) * s
        x2, y2 = float(p["p2"][0]) * s, float(p["p2"][1]) * s
        dx, dy = x2 - x1, y2 - y1
        L = max(abs(dx), abs(dy), 1e-6)
        is_x = abs(dx) >= abs(dy)

        def seg(t0: float, t1: float) -> None:
            if t1 - t0 < 0.02:
                return
            cx, cy = x1 + dx * (t0 + t1) * 0.5, y1 + dy * (t0 + t1) * 0.5
            sx = L * (t1 - t0) if is_x else pt
            sy = pt if is_x else L * (t1 - t0)
            parts.append(box(cx, cy, floor_z - 0.6, sx, sy, h))

        d_t = p.get("door_t")
        if d_t is None:
            seg(0.0, 1.0)
        else:
            dt = (float(p.get("door_w", 2.8)) * s * 0.5) / L
            seg(0.0, max(0.0, float(d_t) - dt))
            seg(min(1.0, float(d_t) + dt), 1.0)
    return join(parts)


def build_shingled_roof(spec: dict, s: float, wall_t: float, lip_mm: float = 1.52, clearance_mm: float = 0.35) -> M:
    """Build a watertight staggered horizontal asphalt-shingle lift-off roof lid with precision lip."""
    h = spec["house"]
    hx = float(h["width_x_ft"]) * 0.5 * s
    hy = float(h["length_y_ft"]) * 0.5 * s
    rx = hx + float(h.get("overhang_eave_ft", 1.1)) * s
    ry = hy + float(h.get("overhang_rake_ft", 1.6)) * s
    slope = float(h.get("roof_pitch", 0.20))
    peak = lip_mm + 1.75 + rx * slope

    def prism(coords: list[tuple[float, float]], y_start: float, length: float) -> M:
        return CrossSection([np.asarray(coords)]).extrude(length).rotate((90, 0, 0)).translate((0, y_start, 0))

    shell = prism([(-rx, lip_mm), (rx, lip_mm), (rx, lip_mm + 1.75), (0, peak), (-rx, lip_mm + 1.75)], ry, 2 * ry)
    lip_box = box(0, 0, 0, 2 * (hx - wall_t - clearance_mm), 2 * (hy - wall_t - clearance_mm), lip_mm + 0.35)
    pieces = [shell, lip_box]

    # Horizontal staggered asphalt shingle courses running parallel to the ridge
    n_rows = 20
    rows = []
    for j in range(n_rows):
        a, b = rx * j / n_rows, rx * (j + 1) / n_rows
        za, zb = peak - a * slope, peak - b * slope
        row = prism([(a, za - 0.28), (b, zb - 0.28), (b, zb + 0.48), (a, za + 0.08)], ry, 2 * ry)
        cuts = [box(b - 0.85, y, zb - 0.4, 1.9, 0.54, 1.6) for y in np.arange(-ry + 3.0 + (j % 2) * 3.8, ry, 7.6)]
        rows.append(row - join(cuts))
    half_roof = join(rows)
    pieces.extend([half_roof, half_roof.mirror((1, 0, 0)), box(0, 0, peak - 0.52, 3.4, 2 * ry, 1.35, 0.35)])

    # Subtle gable rake trim boards
    for y in (ry + 0.45, -ry + 0.45):
        pieces.append(prism([(-rx, lip_mm), (rx, lip_mm), (rx, lip_mm + 2.35), (0, peak + 0.60), (-rx, lip_mm + 2.35)], y, 0.90))

    # Optional roof vent / chimney pipe
    ch = h.get("chimney")
    if ch:
        cx = float(ch.get("x_ft", 0.0)) * s
        cy = float(ch.get("y_ft", 0.0)) * s
        ch_h = float(ch.get("height_above_ridge_ft", 2.2)) * s
        vent = drum(cx, cy, peak - 0.8, 3.6, 1.9, 2.4) + drum(cx, cy, peak + 0.7, 2.0, ch_h - 0.6)
        vent += drum(cx, cy, peak + ch_h - 1.2, 2.7, 1.65) - drum(cx, cy, peak + ch_h - 2.0, 0.9, 3.0)
        pieces.append(vent)

    return join(pieces)


def export_verified_stl(shape: M, path: Path) -> tuple[M, dict]:
    shape = shape.simplify(0.004)
    mesh = _to_trimesh(shape)
    mesh.export(path)
    loaded = tm.load_mesh(path)
    stats = {
        "file": str(path),
        "watertight": bool(loaded.is_watertight),
        "is_volume": bool(loaded.is_volume),
        "body_count": int(loaded.body_count),
        "extents_mm": [round(float(v), 3) for v in loaded.extents],
        "faces": int(len(loaded.faces)),
        "volume_cm3": round(float(loaded.volume) / 1000.0, 2),
    }
    if not (loaded.is_watertight and loaded.is_volume and loaded.body_count == 1):
        raise RuntimeError(f"Mesh failed watertight single-body verification: {stats}")
    return shape, stats


def main() -> None:
    ap = argparse.ArgumentParser(description="Compile house.json into watertight STLs, 3MF, and digital GLB.")
    ap.add_argument("spec", type=Path, help="Path to house.json")
    ap.add_argument("--dem", type=Path, default=None, help="Optional terrain_dem.npz from fetch_site.py")
    ap.add_argument("--dem-rotation-deg", type=float, default=0.0, help="Rotate DEM sample axes to align with house ridge")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory")
    args = ap.parse_args()

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    slug = spec.get("meta", {}).get("slug", "childhood_home")
    scale_denom = float(spec.get("meta", {}).get("print_scale", 96))
    s = FT_TO_MM / scale_denom
    lip_mm = 1.52
    clearance_mm = 0.35

    terrain = TerrainField(spec, dem_path=args.dem, rotation_deg=args.dem_rotation_deg)
    land, z_bot = build_terrain_plinth(spec, terrain, s)
    ext, floor_z, wall_top, wall_t = build_exterior(spec, terrain, s, z_bot)
    int_walls = build_interior_walls(spec, s, floor_z, wall_top, lip_mm)
    furn_items = [build_furniture_item(item) for item in spec.get("interior", {}).get("furniture", [])]
    furn = join(furn_items).scale((s, s, s)).translate((0, 0, floor_z)) if furn_items else M()

    # Shift base so flat plinth bottom sits exactly at Z = 0 mm
    base_raw = join([land, ext, int_walls, furn]).trim_by_plane((0, 0, 1), z_bot).translate((0, 0, -z_bot))
    roof_raw = build_shingled_roof(spec, s, wall_t, lip_mm=lip_mm, clearance_mm=clearance_mm)

    base_m, base_stats = export_verified_stl(base_raw, args.out_dir / f"{slug}_base.stl")
    roof_m, roof_stats = export_verified_stl(roof_raw, args.out_dir / f"{slug}_roof.stl")

    # Verify zero boolean interference when roof lid sits seated on walls
    seated_z = (wall_top - z_bot) - lip_mm
    overlap_mm3 = float((base_m ^ roof_m.translate((0, 0, seated_z))).volume())
    if overlap_mm3 > 0.01:
        raise RuntimeError(f"Lift-off roof interference detected: {overlap_mm3:.4f} mm^3")

    # Export 2-object 3MF (base + roof seated cleanly side-by-side in 3MF scene)
    scene_3mf = tm.Scene()
    m_base = tm.load_mesh(args.out_dir / f"{slug}_base.stl")
    m_roof = tm.load_mesh(args.out_dir / f"{slug}_roof.stl")
    m_roof_shifted = m_roof.copy()
    m_roof_shifted.apply_translation([0.0, float(m_base.bounds[1, 1] - m_roof.bounds[0, 1]) + 15.0, 0.0])
    scene_3mf.add_geometry(m_base, node_name=f"{slug}_base")
    scene_3mf.add_geometry(m_roof_shifted, node_name=f"{slug}_roof")
    path_3mf = args.out_dir / f"{slug}_project.3mf"
    scene_3mf.export(path_3mf)

    # Export digital Y-up meter-scale GLB with separate nodes for interactive web viewer
    to_m = scale_denom / 1000.0
    z_to_y = tm.transformations.rotation_matrix(-math.pi / 2.0, [1, 0, 0])
    glb_scene = tm.Scene()

    def add_glb(shape: M, name: str, rgba: tuple[int, int, int, int], z_off: float = 0.0) -> None:
        if shape.is_empty():
            return
        mesh = _to_trimesh(shape.translate((0, 0, z_off)), rgba)
        mesh.apply_scale(to_m)
        mesh.apply_transform(z_to_y)
        glb_scene.add_geometry(mesh, node_name=name)

    add_glb(land.trim_by_plane((0, 0, 1), z_bot).translate((0, 0, -z_bot)), "terrain_plinth", (156, 178, 140, 255))
    add_glb(ext.translate((0, 0, -z_bot)), "main_floor_shell", (232, 186, 154, 255))
    add_glb(int_walls.translate((0, 0, -z_bot)), "main_floor_interior_wall", (238, 234, 226, 255))
    if not furn.is_empty():
        add_glb(furn.translate((0, 0, -z_bot)), "main_floor_interior_furniture", (184, 154, 122, 255))
    add_glb(roof_m, "roof_assembly", (110, 114, 120, 255), z_off=seated_z)

    path_glb = args.out_dir / f"{slug}_digital.glb"
    glb_scene.export(path_glb)

    bed = spec.get("meta", {}).get("printer_bed_mm", [256, 256])
    fits_bed = base_stats["extents_mm"][0] <= bed[0] and base_stats["extents_mm"][1] <= bed[1]
    audit = {
        "slug": slug,
        "plaque_text": spec.get("meta", {}).get("plaque_text", ""),
        "print_scale": f"1:{int(scale_denom)}",
        "printer_bed_mm": bed,
        "fits_bed": fits_bed,
        "wall_top_mm": round(wall_top - z_bot, 3),
        "roof_seated_z_mm": round(seated_z, 3),
        "roof_lip_clearance_mm": clearance_mm,
        "roof_interference_mm3": round(overlap_mm3, 6),
        "base": base_stats,
        "roof": roof_stats,
        "files": {
            "base_stl": str(args.out_dir / f"{slug}_base.stl"),
            "roof_stl": str(args.out_dir / f"{slug}_roof.stl"),
            "project_3mf": str(path_3mf),
            "digital_glb": str(path_glb),
        },
    }
    audit_path = args.out_dir / "audit.json"
    audit_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
