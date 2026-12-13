#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "pillow>=10.0",
# ]
# ///
"""Render a clean unfurnished 2-ft grid blueprint PNG from any house.json.

Orientation matches standing on the street looking straight into the house:
  Top    = Back (-X) / Back Deck
  Bottom = Front (+X) / Front Entry
  Left   = -Y
  Right  = +Y

Users can open this PNG in Snipping Tool, MS Paint, an iPad, or print it out
and doodle their childhood furniture directly onto the rooms!
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["segoeuib.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "Helvetica.ttc"]
        if bold
        else ["segoeui.ttf", "DejaVuSans.ttf", "Arial.ttf", "Helvetica.ttc"]
    )
    for name in candidates:
        for base in [
            Path("C:/Windows/Fonts"),
            Path("/System/Library/Fonts"),
            Path("/usr/share/fonts/truetype/dejavu"),
        ]:
            p = base / name
            if p.exists():
                try:
                    return ImageFont.truetype(str(p), size)
                except Exception:
                    pass
    return ImageFont.load_default()


def render_blueprint(spec: dict, out_path: Path) -> None:
    h = spec["house"]
    wx = float(h["width_x_ft"])
    ly = float(h["length_y_ft"])
    hx, hy = wx / 2.0, ly / 2.0

    scale = 26.0  # px per foot
    pad_x = 130
    pad_top = 310
    pad_bot = 170
    W = int(ly * scale + 2 * pad_x)
    H = int(wx * scale + pad_top + pad_bot)
    ox = pad_x
    oy = pad_top

    img = Image.new("RGB", (W, H), (252, 252, 250))
    d = ImageDraw.Draw(img)

    def pt(x: float, y: float) -> tuple[float, float]:
        return (ox + (y + hy) * scale, oy + (x + hx) * scale)

    def rect(x0: float, y0: float, x1: float, y1: float, **kw) -> None:
        p0, p1 = pt(x0, y0), pt(x1, y1)
        d.rectangle(
            [min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1])],
            **kw,
        )

    # Subtle 2-ft grid inside the house
    for y in range(-int(hy), int(hy) + 1, 2):
        d.line([pt(-hx, y), pt(hx, y)], fill=(234, 238, 243), width=1)
    for x in range(-int(hx), int(hx) + 1, 2):
        d.line([pt(x, -hy), pt(x, hy)], fill=(234, 238, 243), width=1)

    # Optional Back Deck & Front Entry outlines
    bd = spec.get("back_deck") or {}
    if bd.get("present"):
        deck_d = min(float(bd.get("depth_x_ft", 10.0)), 8.0)
        rect(-hx - deck_d, bd["y_min_ft"], -hx, bd["y_max_ft"], fill=(244, 239, 230), outline=(140, 128, 112), width=3)

    fe = spec.get("front_entry") or {}
    if fe:
        yc = float(fe.get("y_center_ft", 0.0))
        fw = float(fe.get("width_y_ft", 4.4))
        fd = float(fe.get("landing_x_ft", 3.0)) + 1.5
        rect(hx, yc - fw / 2, hx + fd, yc + fw / 2, fill=(244, 239, 230), outline=(140, 128, 112), width=3)

    # Exterior walls
    rect(-hx, -hy, hx, hy, outline=(32, 38, 46), width=8)

    # Interior partition walls & doorways
    for part in spec.get("interior", {}).get("partitions", []):
        x1, y1 = part["p1"]
        x2, y2 = part["p2"]
        dx, dy = x2 - x1, y2 - y1
        L = max(abs(dx), abs(dy), 1e-6)
        d_pos = part.get("door_t")
        dw = float(part.get("door_w", 2.8))
        if d_pos is None:
            d.line([pt(x1, y1), pt(x2, y2)], fill=(45, 52, 62), width=6)
        else:
            dt = (dw * 0.5) / L
            ta, tb = max(0.0, d_pos - dt), min(1.0, d_pos + dt)
            d.line([pt(x1, y1), pt(x1 + dx * ta, y1 + dy * ta)], fill=(45, 52, 62), width=6)
            d.line([pt(x1 + dx * tb, y1 + dy * tb), pt(x2, y2)], fill=(45, 52, 62), width=6)
            d.line(
                [pt(x1 + dx * ta, y1 + dy * ta), pt(x1 + dx * tb, y1 + dy * tb)],
                fill=(185, 195, 208),
                width=2,
            )

    # Windows (blue) & Doors (orange)
    for op in h.get("openings", []):
        wall = op["wall"]
        along = float(op["along_ft"])
        ow = float(op["width_ft"])
        is_door = op.get("kind") in ("door", "sliding_door")
        col = (224, 124, 34) if is_door else (46, 134, 214)
        w_px = 12 if is_door else 10
        if wall == "+x":
            d.line([pt(hx, along - ow / 2), pt(hx, along + ow / 2)], fill=col, width=w_px)
        elif wall == "-x":
            d.line([pt(-hx, along - ow / 2), pt(-hx, along + ow / 2)], fill=col, width=w_px)
        elif wall == "+y":
            d.line([pt(along - ow / 2, hy), pt(along + ow / 2, hy)], fill=col, width=w_px)
        elif wall == "-y":
            d.line([pt(along - ow / 2, -hy), pt(along + ow / 2, -hy)], fill=col, width=w_px)

    f_title = _load_font(26, bold=True)
    f_sub = _load_font(16, bold=False)
    f_room = _load_font(16, bold=True)

    title = spec.get("meta", {}).get("plaque_text", "CHILDHOOD HOME")
    d.text((ox, 28), f"{title} — BLANK FURNITURE TEMPLATE ({wx:g} x {ly:g} ft)", fill=(24, 30, 38), font=f_title)
    d.text(
        (ox, 66),
        "Blue = Windows  |  Orange = Doors  |  Grid = 2 ft squares  |  Top = Back (-X)  |  Bottom = Front (+X)",
        fill=(86, 96, 110),
        font=f_sub,
    )

    for room in spec.get("interior", {}).get("rooms", []):
        rx, ry = room["label_xy_ft"]
        px, py = pt(rx, ry)
        txt = room["name"].upper()
        d.text((px - len(txt) * 4.5, py - 8), txt, fill=(142, 152, 166), font=f_room)

    if bd.get("present"):
        bx, by = pt(-hx - min(float(bd.get("depth_x_ft", 10.0)), 8.0) * 0.55, (bd["y_min_ft"] + bd["y_max_ft"]) / 2)
        d.text((bx - 60, by - 8), "BACK DECK", fill=(130, 120, 105), font=f_room)
    if fe:
        fx, fy = pt(hx + 2.2, float(fe.get("y_center_ft", 0.0)))
        d.text((fx - 52, fy - 8), "FRONT ENTRY", fill=(130, 120, 105), font=f_room)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(f"Saved blank blueprint template -> {out_path} ({W}x{H})")


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate a blank 2-ft grid furniture markup PNG.")
    ap.add_argument("spec", type=Path, help="Path to house.json")
    ap.add_argument("--out", type=Path, required=True, help="Output PNG path")
    args = ap.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    render_blueprint(spec, args.out)


if __name__ == "__main__":
    main()
