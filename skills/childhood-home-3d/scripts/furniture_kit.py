"""Reusable manifold3d sculpted miniature furniture, fixture, tree & plaque library.

Furniture coordinates are in local house feet (Z = 0 at finished floor) and are
scaled uniformly to millimeters at 1:print_scale by sculpt_house.py.
Plaque dimensions are directly in millimeters so lettering stays print-safe at any scale.
"""

from __future__ import annotations

import numpy as np
from manifold3d import Manifold as M, Mesh, OpType


def join(pieces: list[M]) -> M:
    if not pieces:
        return M()
    if len(pieces) == 1:
        return pieces[0]
    return M.batch_boolean(pieces, OpType.Add)


def box(x: float, y: float, z: float, w: float, d: float, h: float, r: float = 0.0) -> M:
    """Bottom-anchored cuboid centered at (x, y) with optional rounded edges."""
    if not r:
        return M.cube((w, d, h)).translate((x - w / 2, y - d / 2, z))
    r = min(r, w * 0.45, d * 0.45, h * 0.45)
    ball = M.sphere(r, 12)
    return M.batch_hull([
        ball.translate((x + a * (w / 2 - r), y + b * (d / 2 - r), z + h / 2 + c * (h / 2 - r)))
        for a in (-1, 1)
        for b in (-1, 1)
        for c in (-1, 1)
    ])


def drum(x: float, y: float, z: float, r: float, h: float, top: float | None = None) -> M:
    return M.cylinder(h, r, top if top is not None else r, 24).translate((x, y, z))


def oval(x: float, y: float, z: float, w: float, d: float, h: float) -> M:
    return M.cylinder(h, 1, 1, 36).scale((w / 2, d / 2, 1)).translate((x, y, z))


def pipe(points: list[tuple[float, float, float]], r: float = 0.155) -> M:
    balls = [M.sphere(r, 16).translate(p) for p in points]
    return join([M.batch_hull([a, b]) for a, b in zip(balls, balls[1:])])


# --- Complete print-safe single-stroke engraving font (A-Z, 0-9, punctuation) ---
# Coordinates in a 6-wide x 8-tall cell: pairs of digits (u, v), v=0 baseline -> v=8 cap.
GLYPHS: dict[str, list[str]] = {
    "A": ["003860", "1353"],
    "B": ["00084867654404", "4463614000"],
    "C": ["6758180701105061"],
    "D": ["00084867614000"],
    "E": ["68080060", "0454"],
    "F": ["680800", "0454"],
    "G": ["67581807011050616434"],
    "H": ["0008", "6068", "0464"],
    "I": ["1858", "3830", "1050"],
    "J": ["1868", "4841301001"],
    "K": ["0008", "680460"],
    "L": ["080060"],
    "M": ["0008346860"],
    "N": ["00086068"],
    "O": ["105061675818070110"],
    "P": ["00084867654404"],
    "Q": ["105061675818070110", "4260"],
    "R": ["00084867654404", "3460"],
    "S": ["675818070514546361501001"],
    "T": ["0868", "3830"],
    "U": ["080110506168"],
    "V": ["083068"],
    "W": ["0810345068"],
    "X": ["0860", "6800"],
    "Y": ["083468", "3430"],
    "Z": ["08680060"],
    "0": ["105061675818070110", "1256"],
    "1": ["163830", "1050"],
    "2": ["0618586765010060"],
    "3": ["07185867654424", "446361501001"],
    "4": ["40480363"],
    "5": ["680804546361501001"],
    "6": ["58180701105061635404"],
    "7": ["086820"],
    "8": ["14050718586765541403011050616354"],
    "9": ["0110506167581807051464"],
    "-": ["1454"],
    "'": ["3836"],
    ".": ["3130"],
    "&": ["6016183847460301104063"],
}


def plaque(text: str, max_width_mm: float = 240.0) -> M:
    """Create a beveled framed front plinth plaque in mm (normal faces +X)."""
    label = (text or "HOME").upper().strip()
    pitch = min(8.4, (max_width_mm - 20.0) / max(len(label), 1))
    scale_char = pitch / 8.5
    width = (len(label) - 1) * pitch + 18.0
    height = 16.5 * max(scale_char, 0.78)
    plate = box(0, 0, -0.35, width, height, 1.15, 0.48)
    rim = box(0, 0, 0.38, width - 1.0, height - 1.0, 1.0, 0.45) - box(0, 0, 0.12, width - 3.6, height - 3.6, 2.1)
    parts = [plate, rim]
    r_bot = max(0.75, 0.85 * scale_char)
    r_top = max(0.56, 0.62 * scale_char)
    for i, ch in enumerate(label):
        for path in GLYPHS.get(ch, []):
            pts = np.array([int(c) for c in path]).reshape(-1, 2)
            nodes = []
            for u, v in pts:
                px = (i - (len(label) - 1) / 2.0) * pitch + (u - 3.0) * 0.85 * scale_char
                py = (v - 4.0) * 1.12 * scale_char
                nodes.append(drum(px, py, 0.58, r_bot, 0.86) + drum(px, py, 1.44, r_bot, 0.24, r_top))
            if len(nodes) == 1:
                parts.append(nodes[0])
            else:
                parts.extend(M.batch_hull([a, b]) for a, b in zip(nodes, nodes[1:]))
    return join(parts).rotate((90, 0, 90))


# --- Sculpted 3D Furniture & Fixture Primitives (local house feet, Z = 0 floor) ---

def bed(x: float, y: float, width: float = 3.2, length: float = 6.4, angle: float = 0.0, queen: bool = False) -> M:
    """Headboard sits at local +X (foot at -X); rotated by angle deg around Z."""
    hx = length / 2.0
    head = box(hx - 0.05, 0, -0.1, 0.52, width + 0.24, 3.25, 0.11)
    for dy in (-width / 4, width / 4):
        head -= box(hx - 0.33, dy, 1.85, 0.36, width / 2 - 0.33, 0.98, 0.08)
    parts = [
        head,
        box(0, 0, -0.12, length - 0.28, width - 0.22, 1.04, 0.13),
        box(0, 0, 0.72, length, width, 0.90, 0.28),
        box(hx - 0.05, 0, 3.0, 0.62, width + 0.36, 0.32, 0.09),
        box(-0.95, 0, 1.25, length - 1.9, width + 0.06, 0.65, 0.22),
        box(hx - 2.1, 0, 1.60, 0.60, width + 0.08, 0.52, 0.24),
    ]
    for dy in ([-1.22, 1.22] if queen else [0.0]):
        pil = box(hx - 1.05, dy, 1.45, 1.38, 2.20 if queen else min(width - 0.6, 2.3), 0.86, 0.40)
        parts.append(pil)
    return join(parts).rotate((0, 0, angle)).translate((x, y, 0))


def couch(x: float, y: float, width: float = 7.0, depth: float = 3.0, angle: float = 0.0, seats: int = 3) -> M:
    """Local front faces +Y; rotated by angle deg around Z."""
    parts = [box(0, 0, -0.1, width - 0.24, depth - 0.2, 1.22, 0.18)]
    for side in (-1, 1):
        parts.append(box(side * (width / 2 - 0.38), 0, 0.5, 0.76, depth, 1.54, 0.32))
    pitch = (width - 1.36) / max(seats, 1)
    for i in range(max(seats, 1)):
        u = (i - (seats - 1) / 2.0) * pitch
        parts.extend([
            box(u, 0.34, 0.86, pitch - 0.06, depth - 0.72, 0.78, 0.30),
            box(u, 0.42 - depth / 2, 0.76, pitch - 0.05, 0.88, 1.84, 0.35),
        ])
    return join(parts).rotate((0, 0, angle)).translate((x, y, 0))


def chair(x: float, y: float, angle: float = 0.0, office: bool = False) -> M:
    if office:
        parts = [
            drum(0, 0, -0.08, 0.66, 0.43, 0.38),
            drum(0, 0, 0.18, 0.22, 1.09),
            box(0, 0, 1.11, 1.62, 1.58, 0.55, 0.24),
            box(0, -0.7, 1.37, 0.49, 0.32, 1.44, 0.11),
            box(0, -0.7, 1.98, 1.47, 0.53, 1.29, 0.23),
        ]
        for dx in (-0.74, 0.74):
            parts.extend([box(dx, 0, 1.33, 0.3, 0.41, 0.69), box(dx, 0, 1.88, 0.32, 1.11, 0.34, 0.15)])
    else:
        parts = [
            box(0, 0, 1.05, 1.52, 1.45, 0.42, 0.15),
            box(0, -0.54, 2.7, 1.57, 0.42, 0.46, 0.14),
            box(0, -0.55, 1.27, 0.31, 0.31, 1.59),
        ]
        for dx in (-0.55, 0.55):
            parts.extend([box(dx, 0.51, -0.07, 0.32, 0.32, 1.33), box(dx, -0.54, -0.07, 0.33, 0.33, 2.99)])
    return join(parts).rotate((0, 0, angle)).translate((x, y, 0))


def crt_monitor(x: float, y: float, z: float, w: float = 1.8, d: float = 1.5, angle: float = 0.0) -> M:
    back = box(0, -0.16, 0.07, w * 0.74, d - 0.32, 1.41, 0.18)
    front = box(0, d / 2 - 0.28, -0.04, w, 0.65, 1.67, 0.14)
    screen = box(0, d / 2 + 0.07, 0.33, w - 0.5, 0.49, 1.04, 0.16)
    return (back + front - screen).rotate((0, 0, angle)).translate((x, y, z))


def cabinet(w: float, d: float, h: float = 2.95, n: int = 2) -> M:
    parts = [box(0, 0, -0.1, w - 0.09, d - 0.14, h - 0.09, 0.07), box(0, 0, h - 0.34, w, d, 0.38, 0.08)]
    for i in range(max(n, 1)):
        cx = (i + 0.5) * w / n - w / 2
        door = box(cx, d / 2 - 0.05, 0.21, w / n - 0.11, 0.26, h - 0.62, 0.06)
        if w / n > 1.1:
            door -= box(cx, d / 2 + 0.08, 0.47, w / n - 0.53, 0.23, h - 1.16, 0.055)
        parts.extend([door, box(cx, d / 2 + 0.08, h - 0.86, 0.36, 0.25, 0.26, 0.1)])
    return join(parts)


def vanity(x: float, y: float, w: float = 2.6, d: float = 1.9, h: float = 2.66, angle: float = 0.0, double: bool = False) -> M:
    p = cabinet(w, d, h, 4 if double else 2)
    for dx in ([-0.79, 0.79] if double else [0.0]):
        p -= box(dx, 0.12, h - 0.72, 1.30 if double else max(w - 0.74, 0.9), max(d - 0.88, 0.8), 1.24, 0.30)
    b = 0.26 - d / 2
    p += pipe([(0, b, h - 0.12), (0, b, h + 0.71), (0, b + 0.14, h + 0.94), (0, b + 0.44, h + 1.0), (0, b + 0.70, h + 0.86), (0, b + 0.74, h + 0.65)])
    for dx in (-0.45, 0.45):
        p += drum(dx, b, h - 0.09, 0.16, 0.38)
    return p.rotate((0, 0, angle)).translate((x, y, 0))


def toilet(x: float, y: float, angle: float = 0.0) -> M:
    p = box(0, -0.67, -0.08, 1.55, 0.63, 2.55, 0.14) + box(0, -0.67, 2.35, 1.66, 0.74, 0.30, 0.10)
    bowl = M.batch_hull([oval(0, 0.17, -0.09, 0.99, 1.15, 0.73), oval(0, 0.23, 1.01, 1.53, 1.68, 0.35)])
    seat = oval(0, 0.23, 1.29, 1.59, 1.74, 0.29)
    return (p + bowl + seat - oval(0, 0.23, 0.89, 0.91, 1.0, 1.0)).rotate((0, 0, angle)).translate((x, y, 0))


def tub(x: float, y: float, length: float = 5.0, angle: float = 0.0, shower: bool = False) -> M:
    shell = box(0, 0, -0.1, 2.55, length, 1.79, 0.18)
    cut = M.batch_hull([box(0, 0.24, 0.39, 1.64, max(length - 1.65, 1.5), 0.62, 0.30), box(0, 0, 1.37, 1.83, max(length - 0.77, 2.0), 0.89, 0.38)])
    shell -= cut
    shell += pipe([(-1.06, 0.9, 1.47), (-1.06, 0.9, 2.15), (-0.49, 0.9, 2.15)])
    if shower:
        shell += pipe([(-1.12, 0.9, 1.4), (-1.12, 0.9, 5.85), (-0.94, 0.9, 6.12), (-0.56, 0.9, 6.12), (-0.43, 0.9, 6.0)])
        shell += drum(-0.43, 0.9, 5.76, 0.33, 0.30, 0.17)
    return shell.rotate((0, 0, angle)).translate((x, y, 0))


def appliance_laundry(x: float, y: float, is_dryer: bool = False, angle: float = 0.0) -> M:
    m = box(0, 0, -0.1, 2.46, 2.40, 3.09, 0.12)
    if not is_dryer:
        m -= box(0, 0.26, 2.83, 2.03, 1.63, 0.49, 0.13)
        m += box(0, 0.26, 2.73, 1.78, 1.37, 0.34, 0.08)
    else:
        m += drum(0, 0, 0, 0.88, 0.5).rotate((-90, 0, 0)).translate((0, 0.97, 1.54))
        m -= drum(0, 0, 0, 0.61, 0.5).rotate((-90, 0, 0)).translate((0, 1.12, 1.54))
    panel = box(0, 0, -0.47, 2.42, 0.55, 0.97, 0.09).rotate((24, 0, 0)).translate((0, -0.79, 3.14))
    parts = [m, panel]
    for dx in (-0.70, 0.13, 0.78):
        parts.append(drum(0, 0, 0, 0.195, 0.33).rotate((-62, 0, 0)).translate((dx, -0.66, 3.29)))
    return join(parts).rotate((0, 0, angle)).translate((x, y, 0))


def water_heater(x: float, y: float) -> M:
    parts = [drum(0, 0, -0.1, 0.95, 5.1), drum(0, 0, 4.91, 0.57, 0.49, 0.27), drum(0, 0, 5.24, 0.26, 1.11)]
    for sy in (-0.65, 0.65):
        parts.append(pipe([(0, sy, 4.83), (0, sy, 5.52), (-0.25, sy, 5.74), (-0.95, sy, 5.74)]))
    return join(parts).translate((x, y, 0))


def stove(x: float, y: float, angle: float = 0.0) -> M:
    p = box(0, 0, -0.1, 2.36, 2.81, 3.0, 0.11) + box(-0.94, 0, 2.64, 0.41, 2.77, 1.02, 0.11)
    p -= box(1.18, 0, 0.47, 0.45, 2.04, 1.27, 0.16)
    p += box(1.23, 0, 1.94, 0.41, 2.21, 0.37, 0.13)
    for dx in (-0.42, 0.52):
        for dy in (-0.58, 0.58):
            p += drum(dx, dy, 2.80, 0.38, 0.35) - drum(dx, dy, 3.04, 0.19, 0.21)
    for dy in (-0.96, -0.32, 0.32, 0.96):
        p += drum(1.12, dy, 2.51, 0.17, 0.39)
    return p.rotate((0, 0, angle)).translate((x, y, 0))


def fridge(x: float, y: float, angle: float = 0.0) -> M:
    p = box(0, 0, -0.09, 1.95, 2.60, 5.69, 0.13)
    for z, h in [(0.0, 3.71), (3.87, 1.72)]:
        p += box(-1.12, 0, z, 0.54, 2.60, h, 0.11) + box(-1.48, -0.84, z + 0.28, 0.39, 0.32, h - 0.56, 0.13)
    return p.rotate((0, 0, angle)).translate((x, y, 0))


def desk_pc(x: float, y: float, angle: float = 0.0) -> M:
    parts = [
        box(0, 0, 1.98, 4.8, 2.32, 0.42, 0.09),
        box(-1.75, -0.04, -0.1, 1.21, 2.21, 2.24),
        box(2.10, -0.04, -0.1, 0.43, 2.21, 2.24),
        drum(-0.07, -0.26, 2.31, 0.59, 0.44, 0.41),
        crt_monitor(-0.07, -0.26, 2.67, 1.77, 1.56, 0),
        box(-0.07, 0.79, 2.32, 1.98, 0.66, 0.29, 0.07),
        box(1.52, 0.70, 2.34, 0.86, 0.79, 0.18, 0.06),
        box(1.52, 0.70, 2.43, 0.42, 0.56, 0.27, 0.13),
        chair(0, 2.45, 180, office=True),
    ]
    for i in range(3):
        parts.extend([
            box(-1.75, 1.06, 0.07 + i * 0.64, 1.1, 0.19, 0.54, 0.05),
            box(-1.75, 1.18, 0.23 + i * 0.64, 0.45, 0.21, 0.20, 0.06),
        ])
    tower = box(1.34, -0.33, 2.34, 0.77, 1.51, 1.89, 0.08)
    for z in (3.53, 3.88):
        tower -= box(1.34, 0.42, z, 0.54, 0.24, 0.14)
    return join(parts + [tower]).rotate((0, 0, angle)).translate((x, y, 0))


def dining_table(x: float, y: float, w: float = 5.9, d: float = 3.8, n_chairs: int = 4, angle: float = 0.0) -> M:
    parts = [oval(0, 0, -0.11, w * 0.56, d * 0.45, 0.41), oval(0, 0, 2.12, w, d, 0.39), oval(0, 0, 2.36, w - 0.18, d - 0.18, 0.25)]
    for px in (-w * 0.20, w * 0.20):
        parts.extend([drum(px, 0, 0.18, 0.50, 1.42, 0.29), drum(px, 0, 1.39, 0.31, 0.81, 0.75)])
    if n_chairs >= 4:
        for cx, cy, ca in [(-w / 2 - 0.65, 0, -90), (w / 2 + 0.65, 0, 90), (0, -d / 2 - 0.58, 0), (0, d / 2 + 0.58, 180)]:
            parts.append(chair(cx, cy, ca))
    return join(parts).rotate((0, 0, angle)).translate((x, y, 0))


def archway(x: float, y: float, width: float = 4.4, angle: float = 0.0) -> M:
    arch = box(0, 0, -0.1, width, 0.68, 7.62)
    half = width / 2.0 - 0.30
    for dx in (-half, half):
        arch += box(dx, 0, -0.1, 0.50, 0.92, 5.23) + box(dx, 0, 4.80, 0.66, 1.0, 0.39, 0.06)
    arch += box(0, 0, 7.11, width + 0.10, 0.96, 0.47, 0.08)
    r_arch = max(width * 0.37, 1.2)
    opening = box(0, 0, -0.2, 2 * r_arch, 1.4, 5.16) + drum(0, 0, 0, r_arch, 1.4).rotate((-90, 0, 0)).translate((0, -0.7, 4.93))
    return (arch - opening).rotate((0, 0, angle)).translate((x, y, 0))


def wood_stove(x: float, y: float, angle: float = 0.0) -> M:
    parts = [box(0, 0, -0.1, 4.6, 4.6, 0.33)]
    for j in range(7):
        edges = [0, 1.5, 3.1, 4.6] if j % 2 == 0 else [0, 0.75, 2.3, 3.85, 4.6]
        for a, b in zip(edges, edges[1:]):
            parts.append(box(-2.3 + (a + b) / 2, (j - 3) * 0.65, 0.15, b - a - 0.12, 0.53, 0.25, 0.04))
    for dx in (-0.72, 0.72):
        for dy in (-0.79, 0.79):
            parts.append(box(-0.3 + dx, dy, 0.31, 0.39, 0.39, 0.84))
    body = box(-0.3, 0, 1.02, 2.0, 2.21, 1.64, 0.12) + box(0.71, 0, 1.18, 0.45, 1.94, 1.29, 0.14)
    body -= box(0.91, 0, 1.46, 0.48, 1.32, 0.77, 0.15)
    parts.extend([
        body,
        box(1.01, 0.81, 1.78, 0.35, 0.57, 0.28, 0.11),
        box(-0.3, 0, 2.49, 2.27, 2.47, 0.40, 0.12),
        drum(-0.7, 0, 2.81, 0.43, 0.50),
        drum(-0.7, 0, 3.16, 0.31, 4.52),
        drum(-0.7, 0, 5.67, 0.37, 0.31),
    ])
    return join(parts).rotate((0, 0, angle)).translate((x, y, 0))


def closet_doors(x: float, y: float, width: float = 4.2, angle: float = 0.0) -> M:
    c = box(0, 0, -0.08, width, 0.75, 7.28)
    for dx in (-width * 0.24, width * 0.24):
        c -= box(dx, 0.37, 0.41, width * 0.39, 0.47, 6.11, 0.09)
        c += box(dx, 0.17, 2.93, 0.29, 0.38, 0.98, 0.10)
    return c.rotate((0, 0, angle)).translate((x, y, 0))


def crt_tv_stand(x: float, y: float, angle: float = 0.0) -> M:
    return (cabinet(2.6, 1.95, 2.4, 2) + crt_monitor(0, 0.05, 2.4, 2.15, 1.45, 0)).rotate((0, 0, angle)).translate((x, y, 0))


def build_furniture_item(item: dict) -> M:
    """Dispatch a JSON furniture record to its sculpted manifold3d primitive."""
    t = item["type"]
    x, y = float(item["x"]), float(item["y"])
    a = float(item.get("angle", 0.0))
    if t == "bed":
        return bed(x, y, float(item.get("width", 3.2)), float(item.get("length", 6.4)), a, bool(item.get("queen", False)))
    if t == "couch":
        return couch(x, y, float(item.get("width", 7.0)), float(item.get("depth", 3.0)), a, int(item.get("seats", 3)))
    if t == "chair":
        return chair(x, y, a, bool(item.get("office", False)))
    if t == "dining_table":
        return dining_table(x, y, float(item.get("width", 5.8)), float(item.get("depth", 3.7)), int(item.get("chairs", 4)), a)
    if t == "archway":
        return archway(x, y, float(item.get("width", 4.4)), a)
    if t == "cabinet":
        return cabinet(float(item.get("width", 2.8)), float(item.get("depth", 2.1)), float(item.get("height", 2.94))).rotate((0, 0, a)).translate((x, y, 0))
    if t == "vanity":
        return vanity(x, y, float(item.get("width", 2.6)), float(item.get("depth", 1.9)), float(item.get("height", 2.66)), a, False)
    if t == "kitchen_sink":
        return vanity(x, y, float(item.get("width", 4.0)), float(item.get("depth", 2.25)), float(item.get("height", 2.98)), a, True)
    if t == "toilet":
        return toilet(x, y, a)
    if t == "tub":
        return tub(x, y, float(item.get("length", 5.0)), a, bool(item.get("shower", False)))
    if t == "washer":
        return appliance_laundry(x, y, is_dryer=False, angle=a)
    if t == "dryer":
        return appliance_laundry(x, y, is_dryer=True, angle=a)
    if t == "water_heater":
        return water_heater(x, y)
    if t == "stove":
        return stove(x, y, a)
    if t == "fridge":
        return fridge(x, y, a)
    if t == "desk_pc":
        return desk_pc(x, y, a)
    if t == "crt_tv":
        return crt_tv_stand(x, y, a)
    if t == "wood_stove":
        return wood_stove(x, y, a)
    if t == "closet":
        return closet_doors(x, y, float(item.get("width", 4.2)), a)
    if t == "bookshelf":
        return cabinet(float(item.get("width", 3.2)), float(item.get("depth", 1.2)), float(item.get("height", 5.5)), 2).rotate((0, 0, a)).translate((x, y, 0))
    raise ValueError(f"Unknown furniture type: {t}")


def printable_tree(height_mm: float, pine: bool = False, seed: int = 1) -> M:
    """Single watertight low-overhang stylized printable miniature tree (mm)."""
    rad = height_mm * (0.24 if pine else 0.31)
    base = height_mm * (0.24 if pine else 0.32)
    profile = (
        [(0, 2.1), (0.19, rad), (0.39, rad * 0.55), (0.48, rad * 0.85), (0.64, rad * 0.42), (0.72, rad * 0.63), (1.0, 0.8)]
        if pine
        else [(0, 2.2), (0.32, rad * 0.88), (0.49, rad), (0.61, rad * 0.95), (0.75, rad * 0.83), (0.87, rad * 0.65), (0.96, rad * 0.40), (1.0, 1.8)]
    )
    n = 24
    theta = np.arange(n) * np.pi * 2 / n
    rng = np.random.default_rng(seed)
    rings = []
    for j, (t, r) in enumerate(profile):
        a = theta + j * 0.045
        radius = 1.9 if t == 0 else r if t == 1 else r * (1 + 0.07 * np.sin(5 * a + seed) + rng.uniform(-0.05, 0.05, n))
        z = base + t * (height_mm - base) + rng.uniform(-0.6, 0.6, n) * (0 < t < 1)
        rings.append(np.c_[radius * np.cos(a), radius * np.sin(a), z])
    for lo, hi in zip(rings, rings[1:]):
        for k in range(n):
            for p in (lo[k], lo[(k - 1) % n]):
                q = hi[k]
                reach = max(q[2] - p[2], 0.1) * 0.91
                delta = q[:2] - p[:2]
                if np.linalg.norm(delta) > reach and np.linalg.norm(q[:2]) > np.linalg.norm(p[:2]):
                    q[:2] = p[:2] + delta * reach / np.linalg.norm(delta)
    faces = []
    for j in range(len(rings) - 1):
        for k in range(n):
            a_i, b_i = j * n + k, j * n + (k + 1) % n
            faces.extend([(a_i, b_i, b_i + n), (a_i, b_i + n, a_i + n)])
    last = n * (len(rings) - 1)
    for k in range(1, n - 1):
        faces.extend([(0, k + 1, k), (last, last + k, last + k + 1)])
    crown = M(Mesh(np.vstack(rings).astype("f"), np.array(faces, "I")))
    return join([drum(0, 0, 0, 3.0, 5.2), drum(0, 0, 5.1, 3.0, max(base - 4.0, 2.0), 2.0), crown])
