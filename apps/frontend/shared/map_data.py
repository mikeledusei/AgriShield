"""GeoJSON loading and county centroids for the dashboard.

The 6.8 MB county GeoJSON is parsed once per server process, not once per rerun
(Streamlit reruns the whole script on every interaction). Centroids are computed
from the polygons because the file carries no latitude/longitude properties — an
earlier version read those missing properties and silently plotted every county
at (0, 0) off the coast of Africa.
"""
import json
from pathlib import Path

import streamlit as st

_LOADED_MTIME_NS = Path(__file__).stat().st_mtime_ns
ASSETS = Path(__file__).resolve().parents[1] / "assets"
# The simplified file (166k vertices -> 8k, 6.8 MB -> 320 KB) is what the map renders.
# It is generated from the full-resolution copy by scripts/simplify_geojson.py; the
# full file stays for GIS use and higher-detail exports.
GEOJSON_PATH = ASSETS / "kenya_counties_simplified.geojson"
FULL_GEOJSON_PATH = ASSETS / "kenya_counties.geojson"

# Align GeoJSON naming variants (e.g. hyphenated names) with backend canonical names.
_COUNTY_ALIASES: dict[str, str] = {
    "elgeyo marakwet": "Elgeyo Marakwet",
    "elgeyo-marakwet": "Elgeyo Marakwet",
    "homa bay": "Homa Bay",
    "homa-bay": "Homa Bay",
    "murang'a": "Murang'a",
    "muranga": "Murang'a",
    "taita taveta": "Taita Taveta",
    "taita-taveta": "Taita Taveta",
    "tharaka nithi": "Tharaka Nithi",
    "tharaka-nithi": "Tharaka Nithi",
    "trans nzoia": "Trans Nzoia",
    "trans-nzoia": "Trans Nzoia",
    "uasin gishu": "Uasin Gishu",
    "west pokot": "West Pokot",
}


def normalize_county_name(name: str | None) -> str:
    """Return the canonical backend county name for any GeoJSON or API spelling."""
    if not name:
        return ""
    cleaned = " ".join(str(name).strip().split())
    lower = cleaned.lower()
    if lower in _COUNTY_ALIASES:
        return _COUNTY_ALIASES[lower]
    dehyphen = " ".join(lower.replace("-", " ").split())
    if dehyphen in _COUNTY_ALIASES:
        return _COUNTY_ALIASES[dehyphen]
    return cleaned


def _polygons(geometry: dict) -> list[list[list]]:
    kind = geometry.get("type")
    coordinates = geometry.get("coordinates") or []
    if kind == "Polygon":
        return [coordinates] if coordinates else []
    if kind == "MultiPolygon":
        return [polygon for polygon in coordinates if polygon]
    return []


def _rings(geometry: dict) -> list[list]:
    return [ring for polygon in _polygons(geometry) for ring in polygon if ring]


def _ring_area_centroid(ring: list) -> tuple[float, float, float]:
    """Return ``(unsigned_area, cx, cy)`` for one linear ring."""
    signed_area = cross_x = cross_y = 0.0
    for index in range(len(ring) - 1):
        x0, y0 = ring[index][0], ring[index][1]
        x1, y1 = ring[index + 1][0], ring[index + 1][1]
        cross = x0 * y1 - x1 * y0
        signed_area += cross
        cross_x += (x0 + x1) * cross
        cross_y += (y0 + y1) * cross
    signed_area /= 2.0
    if signed_area == 0.0:
        return 0.0, 0.0, 0.0
    return abs(signed_area), cross_x / (6.0 * signed_area), cross_y / (6.0 * signed_area)


def _centroid(geometry: dict) -> tuple[float, float] | None:
    """Area-weighted polygon centroid in (longitude, latitude).

    Each polygon's exterior ring contributes positive area and interior holes
    contribute negative area, regardless of ring winding order.
    """
    total_weight = 0.0
    cx = cy = 0.0
    for polygon in _polygons(geometry):
        for ring_idx, ring in enumerate(polygon):
            if not ring:
                continue
            area, rx, ry = _ring_area_centroid(ring)
            if area == 0.0:
                continue
            weight = area if ring_idx == 0 else -area
            total_weight += weight
            cx += rx * weight
            cy += ry * weight
    if total_weight <= 0.0:
        return None
    return cx / total_weight, cy / total_weight


@st.cache_data(show_spinner=False)
def load_geojson() -> dict | None:
    """Parsed county GeoJSON, or ``None`` when the asset is missing or invalid."""
    if not GEOJSON_PATH.exists():
        return None
    try:
        return json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


@st.cache_data(show_spinner=False)
def county_centroids() -> dict[str, dict[str, float]]:
    """``{canonical county name: {latitude, longitude}}`` derived from the polygons."""
    geo = load_geojson() or {}
    centroids: dict[str, dict[str, float]] = {}
    for feature in geo.get("features", []):
        name = normalize_county_name((feature.get("properties") or {}).get("county"))
        if not name:
            continue
        point = _centroid(feature.get("geometry") or {})
        if point is None:
            continue
        longitude, latitude = point
        centroids[name] = {"latitude": round(latitude, 5), "longitude": round(longitude, 5)}
    return centroids


def county_names() -> list[str]:
    geo = load_geojson() or {}
    return [
        normalize_county_name((feature.get("properties") or {}).get("county"))
        for feature in geo.get("features", [])
        if (feature.get("properties") or {}).get("county")
    ]
