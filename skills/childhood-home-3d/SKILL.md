---
name: childhood-home-3d
description: >-
  Reconstruct any user's childhood home from an address, memories, and rough sketches
  into a real-terrain (USGS 1m LiDAR) 3D model, interactive Three.js cutaway viewer,
  and watertight 3D-printable miniature with fully sculpted 3D interior furniture,
  custom raised family plaque, and precision lift-off shingled roof.
---

# Childhood Home 3D Reconstruction & Print Skill

Turn a childhood address and lived memories into a **real-world contoured, fully furnished, 3D-printable architectural keepsake** with a lift-off roof — without forcing the user to know CAD or own historical blueprints.

## Core Philosophy

1. **Real Measurements Before Guessing:** Never eyeball a house blindly from a single tree-blocked Street View shot. Pull free public parcel/footprint dimensions, USGS 3DEP terrain elevation, and historical aerial clues first so the geometry, walkout slope, and era timeline are grounded in reality.
2. **Memory-Driven Era Separation:** Houses change over 20–40 years (new garages, porches, siding colors, cleared trees). Always distinguish *what was there during the user's childhood* from modern additions.
3. **Visual Iteration Beats Long Questionnaires:** Show real aerials, a crisp blank 2-ft blueprint PNG, and rough clay renders early. Seeing their own walls and yard unlocks vivid memories (galley kitchen loops, wood stoves, 90s computer desks, open-board back stairs!).
4. **Print-First Solid Engineering:** Every printable STL/3MF must be a verified **watertight single-body `manifold3d` solid** (`is_watertight=True`, `is_volume=True`, `body_count=1`) with explicit print-scale feature minimums (`>= 1.2 mm` on a `0.4 mm` nozzle) and measured zero interference on lift-off lids.
5. **Respect Access Controls & Privacy:** Use open public APIs only; never bypass CAPTCHAs or Cloudflare challenges on county tax sites. Keep user addresses, LiDAR downloads, and personal outputs inside a gitignored `work/` directory.

---

## The 5-Stage Playbook

Read `references/us-gis-lidar-apis.md` before Stage 1, and `references/fdm-print-rules.md` before Stage 4.

### Stage 1 — Public Data & Era Detective Work
Ask the user (only for what they haven't already shared):
- Street address (and approximate years they lived there, e.g., `1988–1997`).
- Optional: a Google Street View screenshot or any old photo they happen to have.

Then run `scripts/fetch_site.py` (using `uv run`) to gather free public site data into `work/site/`:
- Geocode exact coordinates (US Census Geocoder / Nominatim).
- Query OpenStreetMap building footprints & road geometry around the parcel.
- Sample a real **USGS 3DEP terrain elevation grid** (`terrain_dem.npz`) covering the house, front yard/road, and walkout rear slope.
- Check public web listings/county GIS metadata for `year_built`, living square footage, bedrooms/bathrooms, lot dimensions, and sales timeline (so you know if garages, decks, or porches were added after the user moved out!).

Summarize what you found concisely (core dimensions, roof pitch/style, walkout slope, what changed after their childhood) and check 3–4 quick exterior memory items (siding/roof colors back then, porches vs basic steps, garage/sheds, trees).

### Stage 2 — Exterior & Floorplan Capture (The Blank 2-ft Blueprint Trick)
Once the exterior footprint (`width_x_ft`, `length_y_ft`, doors, windows, decks/steps) is confirmed:
1. Author a clean `work/house.json` following `examples/sample_ranch_1995.json`.
2. If the user wants the interior modeled, ask for a rough walk-through or napkin sketch of rooms — **and double-check compass orientation** (which side is the driveway/road/back deck!) so you never mirror-flip their childhood home!
3. Once room partition walls are locked, run `scripts/blank_blueprint.py work/house.json --out work/blank_template.png` and share the clean **unfurnished 2-ft grid PNG** (with blue windows, orange doors, and empty rooms).
4. Invite the user to scribble furniture right on top (in Snipping Tool, MS Paint, tablet, or paper) or record a quick screen-capture walkthrough pointing with their mouse!

### Stage 3 — Rough Sculpted Concept Mockup First
Before spending time on ultra-fine sculpt polish, ask **4 printer questions** (only the ones not yet answered):
1. **Printer & nozzle** (e.g., Bambu Lab H2D `320×320`, X1C/P1S/A1 `256×256`, A1 mini `180×180`, Prusa MK4S/XL; `0.4 mm` vs `0.2 mm` nozzle).
2. **Filament plan:** Single-color matte white/ivory PLA architectural keepsake vs multi-color AMS.
3. **Yard & trees:** Include contoured surrounding yard? Include peg-in trees or skip trees so the house can scale up larger?
4. **Roof & plaque:** 2-plate **lift-off shingled roof** (Plate 1 = max-size yard + open house, Plate 2 = roof lid) and exact **front plinth plaque text** (e.g., `SMITH HOUSEHOLD 1995`).

Build a fast rough mockup first with `scripts/sculpt_house.py` and render clay studio previews with `scripts/render_studio.py` (or interactive viewer via `scripts/build_viewer.py`) so the user can catch quirky personal details (e.g., *"the back stairs were just open boards, not a solid stairwell!"*, *"the kitchen had a walk-through loop!"*, *"move the basement door to the other side!"*).

### Stage 4 — Final Max-Plate Sculpt & Geometric Verification
Once the user approves the rough mockup:
1. Pick the **largest clean architectural scale** (`1:75`–`1:144`) that fills their exact printer bed with comfortable purge/brim margin (see `references/fdm-print-rules.md`).
2. Populate every room in `work/house.json` using the rich sculpted primitives in `scripts/furniture_kit.py` (`bed`, `couch`, `chair`, `dining_table`, `kitchen_counter`, `stove`, `fridge`, `desk_pc`, `crt_tv`, `wood_stove`, `tub`, `toilet`, `vanity`, `washer`, `dryer`, `water_heater`, `closet`, `bookshelf`, `archway`).
3. Run `scripts/sculpt_house.py work/house.json --dem work/site/terrain_dem.npz --out-dir work/final`:
   - Exports `*_base.stl`, `*_roof.stl`, combined `*_project.3mf`, digital `*_digital.glb`, and `audit.json`.
   - Automatically verifies:
     - `is_watertight == True`, `is_volume == True`, `body_count == 1` on both `base` and `roof`.
     - Zero boolean intersection (`roof_interference_mm3 < 0.001`) when the lift-off roof sits seated with `0.35 mm` per-side registration clearance.
     - Exact bounding box fits inside the target printer envelope.
4. Render studio clay views (`scripts/render_studio.py` if Blender is available) and **visually inspect EVERY rendered PNG** yourself before delivering to the user — check for floating furniture, doorway/hallway obstructions, clipped lettering, or wall/window clashes!
5. If Bambu Studio or PrusaSlicer CLI is installed locally, optionally dry-slice to report realistic filament grams and print time.

### Stage 5 — Slicer Coaching & Hand-Off
Deliver:
- Clickable links to the `.3mf`, individual `.stl`s, interactive `.html` viewer, and studio renders.
- Practical FDM slicer tips tailored to large terrain dioramas:
  - **Sparse Infill Pattern:** `Lightning` (10–15%) — cuts 40–50% of time and filament on a thick contoured terrain plinth and reduces corner warping on PEI!
  - **Layer Height:** `0.20 mm Standard` + **Variable Layer Height** finer (`0.12–0.16 mm`) on the upper house & sculpted furniture layers.
  - **Walls & Supports:** `2–3` wall loops, `Tree (auto)` supports set to **On build plate only** (supports elevated decks/open board stairs without putting supports inside furnished rooms!).

---

## Coordinate System Convention (All Scripts)

Keep every script and `house.json` strictly aligned to one right-handed **house-local coordinate system** (real-world **feet**, converted to mm at `1:scale` on export):
- **`+X` = Front** (toward the street / front steps / front plaque)
- **`-X` = Back** (toward the backyard / back deck)
- **`+Y` = Right** when looking at the house from the street (e.g., North if facing East)
- **`-Y` = Left** when looking at the house from the street
- **`+Z` = Up** (finished main floor at `Z = 0` in furniture local coordinates; plinth bottom trimmed flat at `Z = 0` in final STL mm)

> **Blueprint PNG orientation:** Top = Back (`-X`), Bottom = Front (`+X`), Left = `-Y`, Right = `+Y` — matching how a person naturally imagines standing on the street looking straight into the house!
