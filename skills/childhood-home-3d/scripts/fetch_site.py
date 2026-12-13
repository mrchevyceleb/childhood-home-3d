#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "numpy>=1.26",
#   "pillow>=10.0",
# ]
# ///
"""Free, keyless US public GIS/LiDAR site fetcher for childhood-home-3d.

Queries only open, unauthenticated public services (no API keys required):
  1. US Census Geocoder (with OpenStreetMap Nominatim fallback)
  2. USGS 3DEP 1m Elevation ImageServer (GeoTIFF -> local-meter terrain_dem.npz)
  3. USGS National Map Imagery (centered ortho PNG)
  4. OpenStreetMap Overpass API (nearby building footprints & road bearings)

Usage:
  uv run fetch_site.py --address "1600 Pennsylvania Ave NW, Washington, DC 20500" --out-dir work/site
  uv run fetch_site.py --lat 38.8977 --lon -77.0365 --out-dir work/site
"""

from __future__ import annotations

import argparse
import io
import json
import math
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

USER_AGENT = "childhood-home-3d/1.0 (https://github.com/mrchevyceleb/childhood-home-3d)"
TIMEOUT_SEC = 25


def _https_get(url: str, data: bytes | None = None, content_type: str | None = None) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"Only HTTPS endpoints are permitted: {url}")
    headers = {"User-Agent": USER_AGENT}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
        return resp.read()


def geocode_address(address: str) -> tuple[float, float, str]:
    """Geocode a US address via US Census Geocoder, falling back to OSM Nominatim."""
    q = urllib.parse.urlencode({
        "address": address,
        "benchmark": "Public_AR_Current",
        "format": "json",
    })
    try:
        raw = json.loads(_https_get(f"https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?{q}"))
        matches = raw.get("result", {}).get("addressMatches", [])
        if matches:
            coords = matches[0]["coordinates"]
            return float(coords["y"]), float(coords["x"]), f"US Census ({matches[0].get('matchedAddress', address)})"
    except Exception:
        pass

    q2 = urllib.parse.urlencode({"q": address, "format": "jsonv2", "limit": 1})
    raw2 = json.loads(_https_get(f"https://nominatim.openstreetmap.org/search?{q2}"))
    if not raw2:
        raise RuntimeError(f"Could not geocode address: {address}")
    return float(raw2[0]["lat"]), float(raw2[0]["lon"]), f"OSM Nominatim ({raw2[0].get('display_name', address)})"


def _meters_bbox(lat: float, lon: float, half_m: float) -> tuple[float, float, float, float]:
    dlat = half_m / 111_320.0
    dlon = half_m / (111_320.0 * max(math.cos(math.radians(lat)), 1e-4))
    return lon - dlon, lat - dlat, lon + dlon, lat + dlat


def fetch_usgs_dem(lat: float, lon: float, half_m: float = 60.0, grid_n: int = 121) -> dict:
    """Download a 32-bit float USGS 3DEP elevation grid centered on (lat, lon)."""
    min_lon, min_lat, max_lon, max_lat = _meters_bbox(lat, lon, half_m)
    params = urllib.parse.urlencode({
        "bbox": f"{min_lon:.7f},{min_lat:.7f},{max_lon:.7f},{max_lat:.7f}",
        "bboxSR": "4326",
        "imageSR": "4326",
        "size": f"{grid_n},{grid_n}",
        "format": "tiff",
        "pixelType": "F32",
        "interpolation": "RSP_BilinearInterpolation",
        "f": "image",
    })
    tiff_bytes = _https_get(
        f"https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?{params}"
    )
    arr = np.array(Image.open(io.BytesIO(tiff_bytes)), dtype=np.float32)
    # Image row 0 is North (+Y); flip so axis 0 increases South -> North to match y_m
    z_m = arr[::-1, :]
    x_m = np.linspace(-half_m, half_m, z_m.shape[1], dtype=np.float32)
    y_m = np.linspace(-half_m, half_m, z_m.shape[0], dtype=np.float32)
    valid = z_m[np.isfinite(z_m) & (z_m > -500) & (z_m < 9000)]
    return {
        "x_m": x_m,
        "y_m": y_m,
        "z_m": z_m,
        "min_m": float(valid.min()) if valid.size else 0.0,
        "max_m": float(valid.max()) if valid.size else 0.0,
        "center_m": float(z_m[z_m.shape[0] // 2, z_m.shape[1] // 2]),
    }


def fetch_usgs_aerial(lat: float, lon: float, half_m: float, out_path: Path, size_px: int = 800) -> bool:
    min_lon, min_lat, max_lon, max_lat = _meters_bbox(lat, lon, half_m)
    params = urllib.parse.urlencode({
        "bbox": f"{min_lon:.7f},{min_lat:.7f},{max_lon:.7f},{max_lat:.7f}",
        "bboxSR": "4326",
        "imageSR": "4326",
        "size": f"{size_px},{size_px}",
        "format": "png",
        "f": "image",
    })
    try:
        data = _https_get(
            f"https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?{params}"
        )
        out_path.write_bytes(data)
        return True
    except Exception:
        return False


def fetch_osm_footprints(lat: float, lon: float, radius_m: float = 65.0) -> list[dict]:
    query = f'[out:json][timeout:20];(way["building"](around:{radius_m},{lat},{lon}););out geom;'
    try:
        raw = json.loads(
            _https_get(
                "https://overpass-api.de/api/interpreter",
                data=urllib.parse.urlencode({"data": query}).encode("utf-8"),
                content_type="application/x-www-form-urlencoded",
            )
        )
    except Exception:
        return []
    cos_lat = math.cos(math.radians(lat))
    out = []
    for el in raw.get("elements", []):
        geom = el.get("geometry", [])
        if len(geom) < 3:
            continue
        pts = [
            (
                round((p["lon"] - lon) * 111_320.0 * cos_lat, 2),
                round((p["lat"] - lat) * 111_320.0, 2),
            )
            for p in geom
        ]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        out.append({
            "osm_id": el.get("id"),
            "tags": el.get("tags", {}),
            "bbox_m": [min(xs), min(ys), max(xs), max(ys)],
            "span_ft": [round((max(xs) - min(xs)) / 0.3048, 1), round((max(ys) - min(ys)) / 0.3048, 1)],
            "local_xy_m": pts,
        })
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Fetch free public USGS 3DEP DEM, aerial, and OSM footprints.")
    ap.add_argument("--address", help="US street address to geocode")
    ap.add_argument("--lat", type=float, help="Latitude (skips geocoding if paired with --lon)")
    ap.add_argument("--lon", type=float, help="Longitude")
    ap.add_argument("--half-m", type=float, default=60.0, help="Half-width of DEM grid in meters (default: 60)")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output folder (e.g. work/site)")
    args = ap.parse_args()

    if args.lat is not None and args.lon is not None:
        lat, lon, source = args.lat, args.lon, "CLI coordinates"
    elif args.address:
        lat, lon, source = geocode_address(args.address)
    else:
        ap.error("Provide either --address or both --lat and --lon.")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    dem = fetch_usgs_dem(lat, lon, half_m=args.half_m)
    dem_path = args.out_dir / "terrain_dem.npz"
    np.savez_compressed(dem_path, x_m=dem["x_m"], y_m=dem["y_m"], z_m=dem["z_m"], lat=lat, lon=lon)

    aerial_ok = fetch_usgs_aerial(lat, lon, half_m=40.0, out_path=args.out_dir / "aerial_80m.png")
    buildings = fetch_osm_footprints(lat, lon)

    report = {
        "lat": lat,
        "lon": lon,
        "geocode_source": source,
        "dem_path": str(dem_path),
        "elevation_m": {"min": dem["min_m"], "max": dem["max_m"], "center": dem["center_m"]},
        "aerial_saved": aerial_ok,
        "osm_buildings_found": len(buildings),
        "osm_buildings": buildings,
    }
    report_path = args.out_dir / "site_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved {dem_path} ({dem['min_m']:.2f}..{dem['max_m']:.2f} m ASL) and {report_path}")


if __name__ == "__main__":
    main()
