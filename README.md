# Childhood Home 3D

An open, cross-agent **Agent Skill** that turns a childhood street address, a few memories, and a rough room sketch into a **real-terrain, fully furnished, watertight 3D-printable miniature keepsake** (with a lift-off shingled roof!) and an interactive 3D web viewer.

Works with **Claude Code**, **Codex**, **Antigravity**, **Cursor**, **OpenCode**, and any agent supporting the open `SKILL.md` standard. Zero paid API keys required — uses 100% free public US GIS/LiDAR datasets and local open-source Python/Blender geometry tools.

![Sample 3D-printable diorama generated from examples/sample_ranch_1995.json](docs/demo_hero.jpg)

| Sculpted Miniature Interior | Open-Board Back Stairs & Walkout |
| :---: | :---: |
| ![Sample sculpted interior](docs/demo_interior.jpg) | ![Sample rear walkout and open-board stairs](docs/demo_rear.jpg) |

*(Shown above: output generated directly from the bundled fictional `examples/sample_ranch_1995.json` demo.)*

---

## How It Works (The 5-Stage Workflow)

Most attempts to 3D-model a real house fail because people try to one-shot from a single tree-blocked Street View screenshot. This skill breaks the problem into five fast, collaborative stages:

1. **Public Data Detective (Zero Effort for You):** Give the agent an address, the years you lived there (e.g., `1988–1997`), and an optional Street View screenshot. It queries free public US sources — geocoders, OpenStreetMap/county building footprints, **USGS 3DEP 1-meter LiDAR elevation**, and historical aerials — to measure exact roof dimensions, pitch, terrain slope, and separate *what existed in your childhood* from later renovations.
2. **Exterior & Era Check:** Builds a quick exterior on the real contoured terrain so you can immediately verify siding/roof style, porches/decks, driveways, stairs, and yard features from memory.
3. **The Blank 2-ft Grid Blueprint Trick:** Generates a clean, scaled, unfurnished PNG blueprint of your exact exterior walls, windows, and doors (`scripts/blank_blueprint.py`) so you can doodle interior walls and furniture straight on top in Snipping Tool, MS Paint, iPad, or on paper — or narrate a 60-second mouse walkthrough!
4. **Rough Mockup -> Max-Plate Sculpt:** Asks your exact 3D printer model, nozzle size, and filament plan (single-color matte PLA vs AMS), renders a rough clay concept first, and then compiles a verified **watertight single-body `manifold3d` base** (with sculpted 3D couches, beds, pillows, 90s CRT computers, appliances, wood stoves, tubs, toilets, open-board stairs, gravel driveway, and a raised custom front plaque!) plus a **precision `0.35 mm` lift-off shingled roof lid** scaled to maximize your exact build plate.
5. **Slicer-Ready Export & Verification:** Exports ready-to-slice `.stl` and `.3mf` files, checks watertightness and zero roof interference mathematically, renders Cycles white-PLA studio previews (if Blender is installed), and includes tailored FDM slicer settings (`Lightning` infill + Variable Layer Height) so large terrain dioramas print fast without warping.

---

## Install the Skill

### Option A: Using `npx skills` (Claude Code, Codex, Cursor, Antigravity, OpenCode)
```bash
npx skills add mrchevyceleb/childhood-home-3d
```

### Option B: Manual Copy
Clone this repo and copy `skills/childhood-home-3d` into your agent's skills directory:
- **Claude Code:** `~/.claude/skills/childhood-home-3d`
- **Codex:** `~/.codex/skills/childhood-home-3d`
- **Antigravity / Workspace:** `.agents/skills/childhood-home-3d`

Then just tell your agent:
> "Use the childhood-home-3d skill to help me recreate my childhood home at [your address] from [years] for my [printer model]."

---

## Prerequisites

- **Python 3.10+** (recommended via [`uv`](https://docs.astral.sh/uv/) — all scripts include PEP 723 inline dependencies so `uv run` installs `trimesh`, `manifold3d`, `numpy`, `scipy`, `pillow`, and `lxml` automatically with zero manual virtualenv setup!)
- **Optional — Blender 4.0+ / 5.0+** for photorealistic white-PLA & dollhouse cutaway Cycles studio renders (`scripts/render_studio.py`).
- **Optional — Bambu Studio / PrusaSlicer / OrcaSlicer** to slice and print the `.3mf` / `.stl` outputs.

---

## Try the Bundled Demo (Zero Personal Data)

Run the included fictional sample house (`OAKWOOD FAMILY 1995`, 26 × 48 ft ranch) end-to-end:

```bash
# 1. Generate the blank 2-ft grid furniture markup template
uv run skills/childhood-home-3d/scripts/blank_blueprint.py \
  skills/childhood-home-3d/examples/sample_ranch_1995.json \
  --out work/blank_template.png

# 2. Build watertight lift-off STLs, 2-part 3MF, digital GLB, and geometry audit
uv run skills/childhood-home-3d/scripts/sculpt_house.py \
  skills/childhood-home-3d/examples/sample_ranch_1995.json \
  --out-dir work/demo_out

# 3. Build a standalone interactive Three.js 3D viewer HTML
uv run skills/childhood-home-3d/scripts/build_viewer.py \
  work/demo_out/oakwood_1995_digital.glb \
  --spec skills/childhood-home-3d/examples/sample_ranch_1995.json \
  --out work/demo_out/viewer.html

# 4. (Optional) Render Cycles white-PLA studio previews with Blender
blender --background --python skills/childhood-home-3d/scripts/render_studio.py -- \
  --base work/demo_out/oakwood_1995_base.stl \
  --roof work/demo_out/oakwood_1995_roof.stl \
  --audit work/demo_out/audit.json \
  --out-dir work/demo_out/renders
```

---

## Privacy & Security

- **100% Free & Keyless:** No API keys, tokens, or paid accounts are needed or stored. All GIS/elevation queries use public unauthenticated government/open endpoints (US Census Geocoder, OpenStreetMap Nominatim/Overpass, USGS 3DEP Elevation Service).
- **Local-Only Personal Data:** Your address, LiDAR cache, floorplan sketches, and exported 3D models live strictly in your local `work/` folder (gitignored by default).
- **No Bypassing Access Controls:** Never automate or bypass Cloudflare/CAPTCHA-gated tax portals; if a county assessor site is gated, rely on open GIS/USGS APIs and user memory.

---

## License

[MIT](./LICENSE)
