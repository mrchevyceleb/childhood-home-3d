"""Cross-platform headless Blender Cycles white-PLA studio renderer.

Usage:
  blender --background --python render_studio.py -- \
    --base work/oakwood_1995_base.stl \
    --roof work/oakwood_1995_roof.stl \
    --audit work/audit.json \
    --out-dir work/renders [--draft]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, required=True)
    ap.add_argument("--roof", type=Path, required=True)
    ap.add_argument("--audit", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--draft", action="store_true")
    return ap.parse_args(argv)


def _configure_cycles(scene, draft: bool) -> None:
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    gpu_ready = False
    for backend in ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            usable = [d for d in prefs.devices if d.type == backend]
            if usable:
                for d in prefs.devices:
                    d.use = d.type == backend
                scene.cycles.device = "GPU"
                gpu_ready = True
                break
        except Exception:
            continue
    if not gpu_ready:
        scene.cycles.device = "CPU"

    scene.cycles.samples = 16 if draft else 72
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.render.resolution_x = 1280 if draft else 1920
    scene.render.resolution_y = 800 if draft else 1200
    scene.render.image_settings.color_mode = "RGB"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.08, 0.09, 0.11)


def _import_stl(filepath: Path):
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(filepath))
    else:
        bpy.ops.import_mesh.stl(filepath=str(filepath))
    return bpy.context.object


def _material(name: str, color: tuple[float, float, float]):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.64
    if name == "PLA":
        ao = nodes.new("ShaderNodeAmbientOcclusion")
        ao.inputs["Distance"].default_value = 8.0
        ao.inputs["Color"].default_value = (*color, 1.0)
        ao.samples = 8
        m.node_tree.links.new(ao.outputs["Color"], bsdf.inputs["Base Color"])
        bevel = nodes.new("ShaderNodeBevel")
        bevel.inputs["Radius"].default_value = 0.08
        bevel.samples = 4
        m.node_tree.links.new(bevel.outputs[0], bsdf.inputs["Normal"])
    return m


def _aim(obj, target: tuple[float, float, float]) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def _light(pos: tuple[float, float, float], size: float, energy: float, color: tuple[float, float, float]):
    bpy.ops.object.light_add(type="AREA", location=pos)
    obj = bpy.context.object
    obj.data.shape = "DISK"
    obj.data.size = size
    obj.data.energy = energy
    obj.data.color = color
    _aim(obj, (0, 5, 31))
    return obj


def main() -> None:
    args = _parse_args()
    args.base = args.base.resolve()
    args.roof = args.roof.resolve()
    args.audit = args.audit.resolve()
    args.out_dir = args.out_dir.resolve()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    audit = json.loads(args.audit.read_text(encoding="utf-8"))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    _configure_cycles(scene, args.draft)

    pla = _material("PLA", (0.81, 0.797, 0.765))
    bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, -0.02))
    bpy.context.object.data.materials.append(_material("Charcoal", (0.03, 0.04, 0.05)))

    base = _import_stl(args.base)
    base.data.materials.append(pla)
    roof = _import_stl(args.roof)
    roof.data.materials.append(pla)
    objects = [base, roof]

    key = _light((235, -265, 383), 182, 2_500_000, (1.0, 0.90, 0.79))
    fill = _light((85, 282, 226), 206, 900_000, (0.74, 0.86, 1.0))
    rim = _light((-280, 10, 310), 140, 2_000_000, (1.0, 0.94, 0.82))

    bpy.ops.object.camera_add()
    cam = bpy.context.object
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.clip_end = 4000

    def render_shot(name: str, direction: tuple[float, float, float], focus=None, width=None) -> None:
        bpy.context.view_layer.update()
        d = Vector(direction).normalized()
        cam.location = d * 840
        _aim(cam, (0, 0, 0))
        if name == "interior_closeup":
            cam.rotation_euler.rotate_axis("Z", -np.arctan2(d.y, d.x))
        R = np.array(cam.rotation_euler.to_matrix())
        if focus is None:
            vis = [o for o in objects if not o.hide_render]
            xyz = np.vstack([
                np.array([(o.rotation_euler.to_matrix() @ v.co)[:] for v in o.data.vertices]) + np.array(o.location)
                for o in vis
            ])
            view = xyz @ R
            focus = R @ ((view.min(axis=0) + view.max(axis=0)) / 2.0)
            width = max(np.ptp(view[:, 0]), np.ptp(view[:, 1]) * 1.6) * 1.08
        cam.location += Vector(focus)
        cam.data.ortho_scale = width
        out_png = args.out_dir / f"{name}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {out_png}")

    # 1. Hero Overview with lifted roof
    scene.view_settings.exposure = -0.18
    roof.location = (-95, -18, 128)
    roof.rotation_euler.z = 0.12
    render_shot("hero_overview", (1.0, -0.43, 0.87))

    # 2. Top-down interior close-up
    roof.hide_render = True
    key.location = (145, -223, 318)
    key.data.energy = 1_750_000
    fill.data.energy = 680_000
    rim.data.energy = 750_000
    scene.view_settings.exposure = -0.42
    _aim(key, (0, 0, 50))
    house_span = max(audit["roof"]["extents_mm"][:2]) * 1.06
    render_shot("interior_closeup", (0.035, 0.045, 1.0), (0, 0, audit["wall_top_mm"] * 0.8), house_span)

    # 3. Rear walkout & back deck with roof seated
    roof.hide_render = False
    roof.rotation_euler.z = 0.0
    roof.location = (0, 0, audit["roof_seated_z_mm"])
    fill.data.energy = 360_000
    rim.location = (-232, -98, 201)
    rim.data.energy = 1_400_000
    scene.view_settings.exposure = -0.35
    render_shot("rear_walkout", (-1.0, -0.72, 0.30))


if __name__ == "__main__":
    main()
