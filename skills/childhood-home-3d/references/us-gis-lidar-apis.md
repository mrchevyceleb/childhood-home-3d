# Free Public US GIS, Elevation & Historical Aerial Data Sources

All endpoints below are **public, unauthenticated, and free** (no API keys required). Always send a descriptive `User-Agent` header and respect rate limits.

---

## 1. Geocoding (Address -> Lat/Lon)

- **US Census Geocoder (Best for US street addresses, zero key):**
  `https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?address=<URL_ENCODED>&benchmark=Public_AR_Current&format=json`
- **OpenStreetMap Nominatim (Global fallback, max 1 req/sec, custom User-Agent required):**
  `https://nominatim.openstreetmap.org/search?q=<URL_ENCODED>&format=jsonv2&limit=3`

---

## 2. Real Terrain Elevation & Walkout Slopes (USGS 3DEP)

- **USGS 3DEP ImageServer (Fastest 1-meter DEM grid download!):**
  `https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage`
  - Query parameters:
    - `bbox=<minLon>,<minLat>,<maxLon>,<maxLat>&bboxSR=4326&imageSR=4326`
    - `size=<W>,<H>&format=tiff&pixelType=F32&f=image` (returns a 32-bit float GeoTIFF in meters NAVD88!)
    - Or use `identify` / **Elevation Point Query Service (EPQS)** for targeted point sampling:
      `https://epqs.nationalmap.gov/v1/json?x=<LON>&y=<LAT>&units=Meters&wkid=4326`
- **Why this matters:** Even a 5–6 ft slope across a 26 ft house depth creates a dramatic **walkout basement** and elevated back deck — sampling a 40–60 m terrain grid automatically captures roadside swales, front mounds, driveways, and walkout backyards!

---

## 3. Building Footprints & Road Alignment

- **OpenStreetMap Overpass API (Footprints + nearby road bearings):**
  `https://overpass-api.de/api/interpreter`
  - Query `way["building"](around:60,<LAT>,<LON>);` and `way["highway"](around:90,<LAT>,<LON>);` to extract exact house compass orientation and setback distance from the street centerline.
- **State / County Open ArcGIS REST Portals:**
  - Many US states publish statewide tax parcel & building footprint ArcGIS REST services (e.g., NYS GeoHub, MassGIS, PASDA, Ohio LBRS, NC OneMap, Florida GIO). Search web for `<County> <State> GIS parcels ArcGIS REST`.
  - **Access rule:** If a county assessor portal (e.g., SchneiderCorp Beacon) presents a Cloudflare/CAPTCHA challenge, **stop immediately** — do not bypass it. Fall back to open state GIS REST services, OSM, public real estate listing summaries (year built, sq ft, bed/bath, sales timeline), and user memory.

---

## 4. Current & Historical Aerial Imagery

- **USGS National Map Imagery (NAIP / High-Res Orthos, free WMS/REST):**
  `https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export`
  - Params: `bbox=<minLon>,<minLat>,<maxLon>,<maxLat>&bboxSR=4326&imageSR=4326&size=800,800&format=png&f=image`
- **Historical Aerials (Separating Childhood Era vs Modern Renovations):**
  - State GIS clearinghouses often expose historical ortho layers back to **1994–1996 NAPP** (1m CIR) and 2000s–2020s leaf-off 6-inch/1-foot orthos.
  - USGS EarthExplorer / NAIP historical layers and Google Earth historical imagery timelines help confirm whether garages, additions, walkways, or mature trees existed during the user's childhood years.
