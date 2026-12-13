#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Build a standalone zero-server Three.js interactive 3D cutaway viewer HTML.

Embeds the digital .glb directly as base64 so the HTML file can be double-clicked
from disk without starting a local HTTP server.

Usage:
  uv run build_viewer.py work/oakwood_1995_digital.glb --spec house.json --out work/viewer.html
"""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path


def build_viewer(glb_path: Path, spec: dict | None, out_html: Path) -> None:
    b64 = base64.b64encode(glb_path.read_bytes()).decode("ascii")
    title = "Childhood Home 3D"
    rooms_js = "[]"
    hw, hl = 26.0, 48.0
    if spec:
        title = spec.get("meta", {}).get("plaque_text", title)
        hw = float(spec["house"]["width_x_ft"])
        hl = float(spec["house"]["length_y_ft"])
        rooms = [
            [r["name"], float(r["label_xy_ft"][0]) + hw / 2.0, float(r["label_xy_ft"][1]) + hl / 2.0]
            for r in spec.get("interior", {}).get("rooms", [])
        ]
        rooms_js = json.dumps(rooms)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — Interactive 3D Diorama</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{ width: 100%; height: 100%; overflow: hidden; background: #141b24; color: #eef2f7; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; user-select: none; }}
    #stage {{ position: fixed; inset: 0; }}
    #labels {{ position: fixed; inset: 0; pointer-events: none; overflow: hidden; }}
    .pill {{ position: absolute; transform: translate(-50%, -50%); padding: 2px 7px; border-radius: 999px; background: rgba(15,19,27,0.85); border: 1px solid rgba(234,179,84,0.65); color: #f3f6fb; font-size: 10px; font-weight: 600; white-space: nowrap; }}
    .badge {{ position: fixed; top: 16px; left: 16px; padding: 12px 16px; border-radius: 12px; background: rgba(18,22,30,0.82); backdrop-filter: blur(12px); border: 1px solid rgba(255,255,255,0.11); }}
    .eyebrow {{ font-size: 10px; font-weight: 700; letter-spacing: 0.14em; color: #eab354; text-transform: uppercase; }}
    .title {{ font-size: 16px; font-weight: 700; margin-top: 3px; }}
    .dock {{ position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%); display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 8px 12px; border-radius: 14px; background: rgba(18,22,30,0.84); backdrop-filter: blur(14px); border: 1px solid rgba(255,255,255,0.11); }}
    .btn {{ border: 1px solid rgba(255,255,255,0.12); background: rgba(255,255,255,0.05); color: #dce3ee; font-size: 12px; font-weight: 600; padding: 6px 10px; border-radius: 8px; cursor: pointer; }}
    .btn.active {{ background: #eab354; color: #17130b; border-color: #eab354; }}
    .sun {{ display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: #98a4b7; }}
    .sun input {{ width: 96px; accent-color: #eab354; }}
  </style>
</head>
<body>
  <div id="stage"></div>
  <div id="labels"></div>
  <div class="badge">
    <div class="eyebrow">CHILDHOOD HOME 3D</div>
    <div class="title">{title}</div>
  </div>
  <div class="dock">
    <button class="btn active" id="roof-btn" type="button">Lift Roof</button>
    <button class="btn" id="labels-btn" type="button">Room Labels</button>
    <button class="btn" id="clay-btn" type="button">3D Print Clay</button>
    <button class="btn" data-cam="cutaway" type="button">Cutaway</button>
    <button class="btn" data-cam="front" type="button">Front</button>
    <button class="btn" data-cam="rear" type="button">Back</button>
    <button class="btn" data-cam="top" type="button">Top</button>
    <div class="sun"><span>Sun</span><input id="sun" type="range" min="6.5" max="19.5" step="0.25" value="9.5" /></div>
  </div>
  <script src="https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/controls/OrbitControls.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/loaders/GLTFLoader.js"></script>
  <script>
  (function () {{
    const GLB_B64 = "{b64}";
    const ROOMS = {rooms_js};
    const HW = {hw}, HL = {hl};
    const stage = document.getElementById("stage");
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x16202c);
    const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 400);
    const renderer = new THREE.WebGLRenderer({{ antialias: true }});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.outputEncoding = THREE.sRGBEncoding;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 0.88;
    renderer.shadowMap.enabled = true;
    stage.appendChild(renderer.domElement);

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.maxPolarAngle = Math.PI * 0.495;

    scene.add(new THREE.HemisphereLight(0xcbe2ff, 0x3b332b, 0.55));
    const sun = new THREE.DirectionalLight(0xfff1d6, 1.55);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.camera.left = -28; sun.shadow.camera.right = 28; sun.shadow.camera.top = 28; sun.shadow.camera.bottom = -28;
    scene.add(sun);

    const clayMat = new THREE.MeshStandardMaterial({{ color: 0xd8cdb9, roughness: 0.72, metalness: 0.02 }});
    let root = null, roofLifted = true, roofT = 1.0, showLabels = false, clayMode = false;
    let info = {{ center: new THREE.Vector3(), span: 24, hb: null }};

    const labelsWrap = document.getElementById("labels");
    const pills = ROOMS.map(([name]) => {{
      const el = document.createElement("div");
      el.className = "pill"; el.textContent = name; el.style.display = "none";
      labelsWrap.appendChild(el); return el;
    }});

    function updateSun(hr) {{
      const n = (hr - 6.5) / 13.0, el = Math.sin(n * Math.PI) * 1.05 + 0.14, az = (0.5 - n) * Math.PI * 0.9;
      sun.position.set(Math.sin(az) * Math.cos(el) * 40, Math.sin(el) * 40, Math.cos(az) * Math.cos(el) * 40);
    }}
    updateSun(9.5);

    function setCam(preset) {{
      const c = info.center, sp = info.span;
      controls.target.copy(c);
      if (preset === "front") camera.position.set(c.x + sp * 1.1, c.y + sp * 0.35, c.z + sp * 0.55);
      else if (preset === "rear") camera.position.set(c.x - sp * 1.1, c.y + sp * 0.35, c.z + sp * 0.55);
      else if (preset === "top") camera.position.set(c.x + 0.01, c.y + sp * 1.5, c.z + 0.01);
      else camera.position.set(c.x + sp * 0.65, c.y + sp * 0.65, c.z + sp * 0.45);
      controls.update();
    }}

    function applyState() {{
      if (!root) return;
      root.traverse((o) => {{
        if (!o.isMesh) return;
        o.material = clayMode ? clayMat : o.userData.origMat;
        if (o.userData.isRoof) {{
          o.position.y = o.userData.origY + roofT * 6.5;
          o.visible = roofT < 0.88;
        }}
      }});
    }}

    const bin = atob(GLB_B64), bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    new THREE.GLTFLoader().parse(bytes.buffer, "", (gltf) => {{
      root = gltf.scene;
      const box = new THREE.Box3(), hbox = new THREE.Box3();
      root.traverse((o) => {{
        if (!o.isMesh) return;
        o.castShadow = true; o.receiveShadow = true; o.userData.origMat = o.material; o.userData.origY = o.position.y;
        const n = (o.name || "").toLowerCase();
        if (n.includes("roof")) o.userData.isRoof = true;
        const b = new THREE.Box3().setFromObject(o);
        box.union(b);
        if (n.includes("shell") || n.includes("interior")) hbox.union(b);
      }});
      scene.add(root);
      const sz = box.getSize(new THREE.Vector3());
      info = {{ center: box.getCenter(new THREE.Vector3()), span: Math.max(sz.x, sz.z, 16), hb: hbox.isEmpty() ? box : hbox }};
      applyState();
      setCam("cutaway");
    }});

    document.getElementById("roof-btn").onclick = (e) => {{ roofLifted = !roofLifted; e.target.classList.toggle("active", roofLifted); }};
    document.getElementById("labels-btn").onclick = (e) => {{ showLabels = !showLabels; e.target.classList.toggle("active", showLabels); }};
    document.getElementById("clay-btn").onclick = (e) => {{ clayMode = !clayMode; e.target.classList.toggle("active", clayMode); applyState(); }};
    document.getElementById("sun").oninput = (e) => updateSun(parseFloat(e.target.value));
    document.querySelectorAll("[data-cam]").forEach((b) => {{ b.onclick = () => setCam(b.dataset.cam); }});
    window.addEventListener("resize", () => {{ camera.aspect = window.innerWidth / window.innerHeight; camera.updateProjectionMatrix(); renderer.setSize(window.innerWidth, window.innerHeight); }});

    let last = performance.now();
    (function loop(now) {{
      requestAnimationFrame(loop);
      const dt = Math.min((now - last) / 1000, 0.1); last = now;
      const tgt = roofLifted ? 1.0 : 0.0;
      if (Math.abs(roofT - tgt) > 0.002) {{ roofT += (tgt - roofT) * Math.min(1, dt * 8); applyState(); }}
      controls.update();
      renderer.render(scene, camera);
      const active = showLabels && roofT > 0.5 && info.hb;
      pills.forEach((el, i) => {{
        if (!active) {{ el.style.display = "none"; return; }}
        const [, xf, yf] = ROOMS[i], hb = info.hb;
        const v = new THREE.Vector3(hb.min.x + (xf / HW) * (hb.max.x - hb.min.x), hb.max.y + 0.2, hb.max.z - (yf / HL) * (hb.max.z - hb.min.z)).project(camera);
        el.style.display = (v.z > 1 || v.z < -1) ? "none" : "block";
        el.style.left = ((v.x * 0.5 + 0.5) * window.innerWidth) + "px";
        el.style.top = ((-v.y * 0.5 + 0.5) * window.innerHeight) + "px";
      }});
    }})(last);
  }})();
  </script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")
    print(f"Saved interactive viewer -> {out_html} ({out_html.stat().st_size} bytes)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Build standalone interactive Three.js viewer HTML.")
    ap.add_argument("glb", type=Path, help="Input digital .glb path")
    ap.add_argument("--spec", type=Path, default=None, help="Optional house.json for title & room labels")
    ap.add_argument("--out", type=Path, required=True, help="Output .html path")
    args = ap.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8")) if args.spec and args.spec.exists() else None
    build_viewer(args.glb, spec, args.out)


if __name__ == "__main__":
    main()
