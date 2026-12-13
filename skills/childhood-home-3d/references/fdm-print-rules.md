# FDM 3D Print Engineering Guide (Architectural Childhood Home Dioramas)

## 1. Common Printer Bed Envelopes & Recommended Scales

Maximize the user's actual build plate so sculpted miniature furniture (couches, pillows, faucets, CRT monitors, stoves, toilets) prints razor-sharp with a standard `0.4 mm` nozzle!

| Printer | Safe Single-Nozzle Bed (mm) | Recommended Plinth (mm) | Typical Scale (26×52 ft home) | House Length |
|---|---:|---:|---:|---:|
| **Bambu Lab H2D** (single nozzle) | `320 × 320` (`325` R) | `~285 × 314` | **`1:75`** | **`~211 mm` (8.3")** |
| **Bambu Lab X1C / P1S / P1P / A1** | `250 × 250` (`256` max) | `~225 × 240` | **`1:100` – `1:120`** | **`~132–158 mm` (5.2–6.2")** |
| **Prusa XL** | `350 × 350` (`360` max) | `~315 × 340` | **`1:68`** | **`~233 mm` (9.2")** |
| **Prusa MK4S / Core One** | `245 × 205` | `~200 × 235` | **`1:110` – `1:120`** | **`~132–144 mm` (5.2–5.7")** |
| **Bambu Lab A1 mini** | `175 × 175` (`180` max) | `~165 × 172` | **`1:144` – `1:160`** | **`~99–110 mm` (3.9–4.3")** |

> **Tip:** Skipping yard trees lets you trim the plinth closer to the house, driveway, and walkout slope — often jumping linear scale by **50–80%** (4–6× more furniture volume!).

---

## 2. Minimum Feature Thicknesses (`0.4 mm` Nozzle)

At target print scale, clamp every thin geometric feature so slicer Arachne/Classic wall generators never drop walls or create brittle parts:

- **Exterior hollow walls:** `>= 1.8 mm` (preferably `2.0–2.4 mm` at `1:75` so clapboard relief + pierced window sills stay rock-solid)
- **Interior room partition walls:** `>= 1.25 mm` (`1.5 mm` ideal at `1:75`)
- **Window mullions, deck railings, stair stringers:** `>= 1.2 mm` (deck posts `>= 2.0 mm`, stair stringers `>= 1.8 mm`, stair tread boards `>= 1.3–1.5 mm`)
- **Raised plinth plaque lettering:** `>= 1.25 mm` face stroke width, beveled base (`~1.7 mm` root -> `1.25 mm` top face) so vertical wall lettering prints cleanly with zero drooping!
- **Lift-off roof underside registration lip:**
  - Depth: **`1.5 mm`** below roof eave seat
  - Per-side XY inset clearance inside outer wall inner face: **`0.35 mm`** (verify `0.000 mm³` boolean overlap when seated!)
  - Partition wall top clearance: trim interior partition walls `0.4–0.5 mm` below the bottom of the roof registration lip so the lid seats strictly on the outer wall perimeter without rocking!

---

## 3. Open-Board Stairs & Elevated Walkout Decks

- For elevated decks (`6–9 ft` above sloping rear yards) and rustic **open-board stairs** (spaced tread boards on open angled side stringers):
  - Keep side stringers sturdy (`~2.0 mm` thick) running cleanly into the sloped terrain plinth (`-2 mm` embed).
  - Bevel individual tread board undersides slightly and space risers cleanly so daylight passes through between boards.
  - In your slicer, enable **Tree (auto) supports** with **On build plate only** checked — this supports the underside of the high deck and stair treads cleanly while keeping the furnished house interior 100% support-free!

---

## 4. Fast, Warp-Free Slicer Settings (Big Terrain Plinths!)

A solid `285 × 314 × 30 mm` terrain plinth printed with default `15% Gyroid` at `0.16 mm` can easily hit **45+ hours and 800+ grams** and pull corners off PEI. Instead:

1. **Sparse Infill Pattern -> `Lightning`** (`10–15%`) — leaves the bottom of the terrain hollow and grows lightweight branching internal supports *only* under the lawn/floor surfaces. Cuts **40–55%** of print time & filament and dramatically cuts corner warping!
2. **Layer Height -> `0.20 mm Standard`** + **Variable Layer Height** (finer `0.12–0.16 mm` only from the main floor up through the sculpted furniture and shingle roof!).
3. **Wall Loops -> `2`** (`3` if printing thin exterior walls at `1:120+`), **Bottom Shell Layers -> `3`**, **Top Shell Layers -> `4–5`**.
4. **Plate 2 (Lift-Off Roof):** Print flat right-side-up with `normal(auto)` or `tree(auto)` support on build plate only (small support inside the `1.5 mm` hollow underside lip — snaps off cleanly in seconds), `0.12–0.16 mm` layer height so the staggered horizontal shingle courses look crisp!
