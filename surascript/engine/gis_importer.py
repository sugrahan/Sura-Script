# -*- coding: utf-8 -*-
"""
SuraScript GIS Importer — Ücretsiz Gerçek Dünya Harita İçe Aktarıcı.
Lead Architect & Creator: Supra | © 2026 Sura Project

API anahtarı veya ücretli abonelik gerektirmeyen tamamen ücretsiz açık veri kaynakları:
  - OpenStreetMap Nominatim : Şehir / ilçe / mahalle coğrafi kodlama (lat, lon, bbox)
  - OpenStreetMap Overpass API : Binalar, yollar, su yolları, parklar ve ormanlar
  - Open-Meteo Elevation API : Gerçek rakım / yükseklik (DEM) örneklemesi

Çıktılar doğrudan `World2DProject` (Tilemap + Engeller + Oyuncu Başlangıcı) ve
`World3DProject` (Heightmap Arazi + Splat Yollar + 3D Binalar + Bitki Örtüsü) modellerine dönüştürülür.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from surascript.engine.world_builder_core import (
    Level2D,
    World2DProject,
    World3DProject,
    bresenham_cells,
)

USER_AGENT = "SuraScriptGISImporter/1.0 (https://surascript.local)"

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OSM_API_MAP_URL = "https://api.openstreetmap.org/api/0.6/map.json"
OVERPASS_ENDPOINTS: Tuple[str, ...] = (
    "https://ovp.dresel.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
OPEN_METEO_ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"
DEFAULT_CACHE_DIR = os.path.join(os.path.expanduser("~"), ".surascript", "gis_cache")


# ==============================================================================
# HTTP / OPEN DATA HELPERS
# ==============================================================================

def _http_get_json(url: str, timeout: float = 15.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def _http_post_form_json(url: str, form_data: Dict[str, str], timeout: float = 25.0) -> Any:
    encoded = urllib.parse.urlencode(form_data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def geocode_city(city_name: str, timeout: float = 12.0) -> Dict[str, Any]:
    """Resolves a city or place name into lat/lon/boundingbox via OpenStreetMap Nominatim."""
    clean = str(city_name or "").strip().strip("\"'")
    if not clean:
        raise ValueError("Şehir adı boş olamaz.")

    query = urllib.parse.urlencode({"q": clean, "format": "json", "limit": "1"})
    url = f"{NOMINATIM_URL}?{query}"
    try:
        results = _http_get_json(url, timeout=timeout)
    except Exception as exc:
        raise RuntimeError(f"Nominatim coğrafi kodlama hatası ({clean}): {exc}") from exc

    if not isinstance(results, list) or not results:
        raise ValueError(f"Şehir veya konum bulunamadı: '{clean}'")

    hit = results[0]
    lat = float(hit["lat"])
    lon = float(hit["lon"])
    raw_bbox = hit.get("boundingbox", [])
    if len(raw_bbox) == 4:
        # Nominatim order: [south, north, west, east]
        bbox = (float(raw_bbox[0]), float(raw_bbox[2]), float(raw_bbox[1]), float(raw_bbox[3]))
    else:
        bbox = (lat - 0.01, lon - 0.01, lat + 0.01, lon + 0.01)

    return {
        "query": clean,
        "display_name": str(hit.get("display_name", clean)),
        "lat": lat,
        "lon": lon,
        "bbox": bbox,  # (south, west, north, east)
    }


def compute_radius_bbox(lat: float, lon: float, radius_km: float = 0.5) -> Tuple[float, float, float, float]:
    """Computes (south, west, north, east) around (lat, lon) clamped to safe Overpass limits."""
    r_km = max(0.1, min(2.5, float(radius_km)))
    lat_delta = r_km / 111.32
    cos_lat = max(0.2, math.cos(math.radians(lat)))
    lon_delta = r_km / (111.32 * cos_lat)
    return (
        round(lat - lat_delta, 6),
        round(lon - lon_delta, 6),
        round(lat + lat_delta, 6),
        round(lon + lon_delta, 6),
    )


def _normalize_osm06_elements(raw_elements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Converts OSM API 0.6 node+way payload into Overpass-compatible ways with geometry."""
    nodes: Dict[int, Tuple[float, float]] = {}
    for el in raw_elements:
        if el.get("type") == "node" and "id" in el and "lat" in el and "lon" in el:
            nodes[int(el["id"])] = (float(el["lat"]), float(el["lon"]))

    normalized: List[Dict[str, Any]] = []
    for el in raw_elements:
        if el.get("type") == "way":
            tags = el.get("tags") or {}
            if not tags:
                continue
            geom = el.get("geometry")
            if not geom and el.get("nodes"):
                geom = [
                    {"lat": nodes[nid][0], "lon": nodes[nid][1]}
                    for nid in el["nodes"]
                    if int(nid) in nodes
                ]
            if geom:
                normalized.append({
                    "type": "way",
                    "id": el.get("id"),
                    "tags": tags,
                    "geometry": geom,
                })
        elif el.get("geometry") and el.get("tags"):
            normalized.append(el)
    return normalized


def _fetch_via_osm06_bbox(
    south: float,
    west: float,
    north: float,
    east: float,
    timeout: float = 12.0,
) -> List[Dict[str, Any]]:
    url = f"{OSM_API_MAP_URL}?bbox={west:.6f},{south:.6f},{east:.6f},{north:.6f}"
    res = _http_get_json(url, timeout=timeout)
    return _normalize_osm06_elements(list(res.get("elements", [])))


def fetch_osm_data(
    lat: float,
    lon: float,
    radius_km: float = 0.5,
    timeout: float = 12.0,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """
    Fetches buildings, roads, waterways & parks using fast official OSM API 0.6
    (`/api/0.6/map.json`, <1s) with automatic 2x2 sub-tiling on dense areas,
    Overpass mirror fallback, and local disk caching (no API key).
    """
    south, west, north, east = compute_radius_bbox(lat, lon, radius_km)
    cache_key = hashlib.sha1(f"{south},{west},{north},{east}".encode("utf-8")).hexdigest()[:16]
    cache_file = os.path.join(DEFAULT_CACHE_DIR, f"osm_{cache_key}.json")

    if use_cache and os.path.isfile(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as cf:
                cached = json.load(cf)
            if isinstance(cached, dict) and "elements" in cached:
                cached["bbox"] = tuple(cached.get("bbox", (south, west, north, east)))
                return cached
        except Exception:
            pass

    elements: Optional[List[Dict[str, Any]]] = None
    last_err: Optional[Exception] = None

    # 1. Policy-compliant read-only primary path: fast Overpass mirrors
    #    (ovp.dresel.systems for Europe/TR ~0.6s, maps.mail.ru global, overpass-api.de)
    bbox_str = f"{south},{west},{north},{east}"
    ql = (
        f"[out:json][timeout:{min(12, int(timeout))}];"
        "("
        f'way["building"]({bbox_str});'
        f'way["highway"]({bbox_str});'
        f'way["waterway"]({bbox_str});'
        f'way["natural"="water"]({bbox_str});'
        f'way["leisure"="park"]({bbox_str});'
        f'way["landuse"="forest"]({bbox_str});'
        ");"
        "out geom qt;"
    )
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            res = _http_post_form_json(endpoint, {"data": ql}, timeout=min(10.0, timeout))
            if isinstance(res, dict) and "elements" in res:
                elements = list(res.get("elements", []))
                break
        except Exception as exc:
            last_err = exc

    # 2. Fallback: Official OSM API v0.6 /map.json (only if all Overpass mirrors fail)
    if elements is None:
        try:
            elements = _fetch_via_osm06_bbox(south, west, north, east, timeout=timeout)
        except urllib.error.HTTPError as http_err:
            last_err = http_err
            if http_err.code == 400:
                mid_lat = (south + north) * 0.5
                mid_lon = (west + east) * 0.5
                sub_boxes = [
                    (south, west, mid_lat, mid_lon),
                    (south, mid_lon, mid_lat, east),
                    (mid_lat, west, north, mid_lon),
                    (mid_lat, mid_lon, north, east),
                ]
                seen_ids = set()
                merged: List[Dict[str, Any]] = []
                try:
                    for sb in sub_boxes:
                        for el in _fetch_via_osm06_bbox(*sb, timeout=timeout):
                            eid = el.get("id")
                            if eid is None or eid not in seen_ids:
                                if eid is not None:
                                    seen_ids.add(eid)
                                merged.append(el)
                    elements = merged
                except Exception as sub_err:
                    last_err = sub_err
        except Exception as exc:
            last_err = exc

    if elements is None:
        raise RuntimeError(f"Harita verisi alınamadı (OSM & Overpass erişilemiyor): {last_err}")

    payload = {
        "lat": float(lat),
        "lon": float(lon),
        "radius_km": float(radius_km),
        "bbox": (south, west, north, east),
        "elements": elements,
    }
    if use_cache:
        try:
            os.makedirs(DEFAULT_CACHE_DIR, exist_ok=True)
            with open(cache_file, "w", encoding="utf-8") as cf:
                json.dump(payload, cf, ensure_ascii=False)
        except Exception:
            pass
    return payload


def fetch_elevations(
    lats: List[float],
    lons: List[float],
    timeout: float = 12.0,
) -> List[float]:
    """Fetches real terrain elevations (meters) in batches of 100 via Open-Meteo Elevation API."""
    count = min(len(lats), len(lons))
    if count == 0:
        return []

    elevations: List[float] = []
    batch_size = 100
    for start in range(0, count, batch_size):
        lat_chunk = lats[start : start + batch_size]
        lon_chunk = lons[start : start + batch_size]
        lat_str = ",".join(f"{float(v):.5f}" for v in lat_chunk)
        lon_str = ",".join(f"{float(v):.5f}" for v in lon_chunk)
        url = f"{OPEN_METEO_ELEVATION_URL}?latitude={lat_str}&longitude={lon_str}"
        try:
            res = _http_get_json(url, timeout=timeout)
            vals = res.get("elevation", []) if isinstance(res, dict) else []
            if len(vals) == len(lat_chunk):
                elevations.extend(float(v if v is not None else 0.0) for v in vals)
            else:
                elevations.extend(0.0 for _ in lat_chunk)
        except Exception:
            elevations.extend(0.0 for _ in lat_chunk)

    return elevations


# ==============================================================================
# GEOMETRY & RASTERIZATION HELPERS
# ==============================================================================

def _extract_bbox(osm_data: Dict[str, Any]) -> Tuple[float, float, float, float]:
    bbox = osm_data.get("bbox")
    if bbox and len(bbox) == 4:
        return float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])
    lat = float(osm_data.get("lat", 0.0))
    lon = float(osm_data.get("lon", 0.0))
    return compute_radius_bbox(lat, lon, float(osm_data.get("radius_km", 0.5)))


def _latlon_to_cell(
    lat: float,
    lon: float,
    bbox: Tuple[float, float, float, float],
    cols: int,
    rows: int,
) -> Tuple[int, int]:
    south, west, north, east = bbox
    lon_span = max(1e-7, east - west)
    lat_span = max(1e-7, north - south)
    nx = (lon - west) / lon_span
    ny = (north - lat) / lat_span  # North at row 0
    col = max(0, min(cols - 1, int(round(nx * (cols - 1)))))
    row = max(0, min(rows - 1, int(round(ny * (rows - 1)))))
    return col, row


def _latlon_to_world3d(
    lat: float,
    lon: float,
    bbox: Tuple[float, float, float, float],
    world_width: float,
    world_depth: float,
) -> Tuple[float, float]:
    south, west, north, east = bbox
    lon_span = max(1e-7, east - west)
    lat_span = max(1e-7, north - south)
    nx = (lon - west) / lon_span - 0.5
    nz = (north - lat) / lat_span - 0.5
    return nx * world_width, nz * world_depth


def _element_points(el: Dict[str, Any]) -> List[Tuple[float, float]]:
    geom = el.get("geometry")
    if isinstance(geom, list) and geom:
        pts: List[Tuple[float, float]] = []
        for g in geom:
            if isinstance(g, dict) and "lat" in g and "lon" in g:
                pts.append((float(g["lat"]), float(g["lon"])))
        if pts:
            return pts
    center = el.get("center")
    if isinstance(center, dict) and "lat" in center and "lon" in center:
        return [(float(center["lat"]), float(center["lon"]))]
    if "lat" in el and "lon" in el:
        return [(float(el["lat"]), float(el["lon"]))]
    return []


def _classify_element(tags: Dict[str, Any]) -> str:
    if "highway" in tags:
        return "road"
    if "waterway" in tags or tags.get("natural") == "water" or tags.get("landuse") == "reservoir":
        return "water"
    if tags.get("leisure") == "park" or tags.get("landuse") in (
        "forest", "grass", "meadow", "park", "recreation_ground"
    ) or tags.get("natural") in ("wood", "scrub"):
        return "park"
    if "building" in tags:
        return "building"
    return "other"


def _fill_cell_bbox(
    cells: List[Tuple[int, int]],
    cols: int,
    rows: int,
    max_span: int = 12,
) -> List[Tuple[int, int]]:
    """Returns rasterized perimeter + clamped interior cells for a polygon."""
    out: List[Tuple[int, int]] = []
    if len(cells) == 1:
        return cells
    for i in range(len(cells) - 1):
        c0, r0 = cells[i]
        c1, r1 = cells[i + 1]
        out.extend(bresenham_cells(c0, r0, c1, r1))

    xs = [c for c, _ in cells]
    ys = [r for _, r in cells]
    min_c, max_c = max(0, min(xs)), min(cols - 1, max(xs))
    min_r, max_r = max(0, min(ys)), min(rows - 1, max(ys))
    if (max_c - min_c) <= max_span and (max_r - min_r) <= max_span:
        for r in range(min_r, max_r + 1):
            for c in range(min_c, max_c + 1):
                out.append((c, r))
    return out


# ==============================================================================
# 2D & 3D WORLD CONVERSION
# ==============================================================================

def build_world2d_from_osm(
    osm_data: Dict[str, Any],
    proj_name: str = "Şehir Haritası",
    cols: int = 64,
    rows: int = 48,
) -> World2DProject:
    """Converts fetched OSM elements into a playable multi-layer `World2DProject`."""
    bbox = _extract_bbox(osm_data)
    elements = osm_data.get("elements", [])

    proj = World2DProject(name=proj_name, layout_mode="free")
    safe_id = "".join(c if c.isalnum() or c == "_" else "_" for c in proj_name.lower()) or "city_map"
    lvl = Level2D(
        level_id=safe_id,
        name=proj_name,
        cols=max(16, int(cols)),
        rows=max(16, int(rows)),
        tile_size=24,
        ambient_color="#141b24",
        ambient_alpha=0.15,
    )
    proj.levels = [lvl]
    proj.active_level_idx = 0

    ground = lvl.get_layer("Ground")
    walls = lvl.get_layer("Walls")
    decor = lvl.get_layer("Decor")

    # Fill urban base ground
    for r in range(lvl.rows):
        for c in range(lvl.cols):
            ground.set_cell(c, r, 2)  # Taş Zemin

    roads: List[List[Tuple[int, int]]] = []
    waters: List[List[Tuple[int, int]]] = []
    parks: List[List[Tuple[int, int]]] = []
    buildings: List[List[Tuple[int, int]]] = []

    for el in elements:
        tags = el.get("tags") or {}
        kind = _classify_element(tags)
        pts = _element_points(el)
        if not pts:
            continue
        cells = [_latlon_to_cell(lat, lon, bbox, lvl.cols, lvl.rows) for lat, lon in pts]
        if kind == "park":
            parks.append(cells)
        elif kind == "water":
            waters.append(cells)
        elif kind == "road":
            roads.append(cells)
        elif kind == "building":
            buildings.append(cells)

    # 1. Parks & Green Spaces
    for cells in parks:
        for c, r in _fill_cell_bbox(cells, lvl.cols, lvl.rows, max_span=20):
            ground.set_cell(c, r, 3)  # Çimen
        if decor is not None and cells:
            cx = sum(c for c, _ in cells) // len(cells)
            cy = sum(r for _, r in cells) // len(cells)
            decor.set_cell(cx, cy, 11)  # Ağaç

    # 2. Water Bodies & Rivers
    for cells in waters:
        if len(cells) == 1:
            ground.set_cell(cells[0][0], cells[0][1], 4)
        else:
            for i in range(len(cells) - 1):
                for c, r in bresenham_cells(cells[i][0], cells[i][1], cells[i + 1][0], cells[i + 1][1]):
                    ground.set_cell(c, r, 4)  # Su

    # 3. Buildings (Walls)
    for cells in buildings:
        for c, r in _fill_cell_bbox(cells, lvl.cols, lvl.rows, max_span=6):
            if ground.get_cell(c, r) != 4:
                walls.set_cell(c, r, 12)  # Tuğla Duvar

    # 4. Roads (always walkable, carve through building overlaps)
    road_cells: List[Tuple[int, int]] = []
    for cells in roads:
        if len(cells) == 1:
            c, r = cells[0]
            ground.set_cell(c, r, 8)
            walls.set_cell(c, r, 0)
            road_cells.append((c, r))
            continue
        for i in range(len(cells) - 1):
            for c, r in bresenham_cells(cells[i][0], cells[i][1], cells[i + 1][0], cells[i + 1][1]):
                if ground.get_cell(c, r) == 4:
                    ground.set_cell(c, r, 5)  # Köprü su üzerinden geçerken
                else:
                    ground.set_cell(c, r, 8)  # Kum / Patika / Yol
                walls.set_cell(c, r, 0)
                road_cells.append((c, r))

    # 5. Place PlayerStart safely near center (preferring road cell)
    center_c, center_r = lvl.cols // 2, lvl.rows // 2
    if road_cells:
        spawn_c, spawn_r = min(
            road_cells,
            key=lambda pt: (pt[0] - center_c) ** 2 + (pt[1] - center_r) ** 2,
        )
    else:
        spawn_c, spawn_r = center_c, center_r
        walls.set_cell(spawn_c, spawn_r, 0)
        ground.set_cell(spawn_c, spawn_r, 2)

    proj.place_entity("PlayerStart", spawn_c, spawn_r)
    return proj


def build_world3d_from_osm(
    osm_data: Dict[str, Any],
    elevations: Optional[List[float]] = None,
    proj_name: str = "3D Şehir Dünyası",
    cols: int = 40,
    rows: int = 40,
    sample_grid_size: int = 8,
) -> World3DProject:
    """Converts fetched OSM vector data & Open-Meteo elevations into a `World3DProject`."""
    bbox = _extract_bbox(osm_data)
    elements = osm_data.get("elements", [])

    proj = World3DProject(name=proj_name, cols=cols, rows=rows)
    proj.terrain.generate_preset("flat", water_level=0.0)
    proj.biome = "meadow"
    proj.skybox = "day"
    proj.water_level = -0.5

    # 1. Apply Elevation Heightmap via Bilinear Grid Interpolation
    sg = max(2, int(sample_grid_size))
    if elevations and len(elevations) >= sg * sg:
        grid_vals = elevations[: sg * sg]
        min_e = min(grid_vals)
        max_e = max(grid_vals)
        span_e = max_e - min_e
        scale_y = 0.25 if span_e <= 60.0 else (15.0 / span_e)

        for gz in range(proj.terrain.rows):
            vz = (gz / max(1, proj.terrain.rows - 1)) * (sg - 1)
            z0 = min(sg - 2, int(math.floor(vz)))
            tz = vz - z0
            for gx in range(proj.terrain.cols):
                vx = (gx / max(1, proj.terrain.cols - 1)) * (sg - 1)
                x0 = min(sg - 2, int(math.floor(vx)))
                tx = vx - x0
                e00 = grid_vals[z0 * sg + x0] - min_e
                e10 = grid_vals[z0 * sg + (x0 + 1)] - min_e
                e01 = grid_vals[(z0 + 1) * sg + x0] - min_e
                e11 = grid_vals[(z0 + 1) * sg + (x0 + 1)] - min_e
                interp = (e00 * (1 - tx) + e10 * tx) * (1 - tz) + (e01 * (1 - tx) + e11 * tx) * tz
                proj.terrain.heights[gz][gx] = round(interp * scale_y, 3)

    # 2. Paint Splats & Place 3D Buildings / Trees
    w_width = proj.terrain.world_width
    w_depth = proj.terrain.world_depth
    building_count = 0
    tree_count = 0
    max_buildings = 44
    max_trees = 18

    for el in elements:
        tags = el.get("tags") or {}
        kind = _classify_element(tags)
        pts = _element_points(el)
        if not pts:
            continue

        if kind == "road":
            cells = [_latlon_to_cell(lat, lon, bbox, proj.terrain.cols, proj.terrain.rows) for lat, lon in pts]
            for i in range(max(1, len(cells) - 1)):
                c0, r0 = cells[i]
                c1, r1 = cells[i + 1] if i + 1 < len(cells) else cells[i]
                for c, r in bresenham_cells(c0, r0, c1, r1):
                    proj.terrain.splats[r][c] = 4  # Taş Yol (Cobble)
        elif kind == "water":
            cells = [_latlon_to_cell(lat, lon, bbox, proj.terrain.cols, proj.terrain.rows) for lat, lon in pts]
            for c, r in cells:
                proj.terrain.splats[r][c] = 5  # Su Yatağı
                proj.terrain.heights[r][c] = min(proj.terrain.heights[r][c], proj.water_level - 0.3)
        elif kind == "park":
            avg_lat = sum(p[0] for p in pts) / len(pts)
            avg_lon = sum(p[1] for p in pts) / len(pts)
            wx, wz = _latlon_to_world3d(avg_lat, avg_lon, bbox, w_width, w_depth)
            pc, pr = _latlon_to_cell(avg_lat, avg_lon, bbox, proj.terrain.cols, proj.terrain.rows)
            proj.terrain.splats[pr][pc] = 0
            if tree_count < max_trees:
                proj.place_object("tree_oak", wx, wz, snap=False)
                tree_count += 1
        elif kind == "building" and building_count < max_buildings:
            avg_lat = sum(p[0] for p in pts) / len(pts)
            avg_lon = sum(p[1] for p in pts) / len(pts)
            wx, wz = _latlon_to_world3d(avg_lat, avg_lon, bbox, w_width, w_depth)
            levels = tags.get("building:levels")
            obj_kind = "tower" if (levels and str(levels).isdigit() and int(levels) >= 5) else "house"
            proj.place_object(obj_kind, wx, wz, snap=True)
            building_count += 1

    # 3. Player Spawn snapped to terrain near center
    proj.place_object("player_spawn", 0.0, 0.0, snap=True)
    proj.fog_color = [0.64, 0.78, 0.92]
    proj.fog_density = 0.005
    return proj


def build_elevation_sample_grid(
    bbox: Tuple[float, float, float, float],
    grid_size: int = 8,
) -> Tuple[List[float], List[float]]:
    """Builds a row-major lat/lon sampling grid (north->south, west->east) across bbox."""
    south, west, north, east = bbox
    sg = max(2, int(grid_size))
    lats: List[float] = []
    lons: List[float] = []
    for gz in range(sg):
        lat = north - (north - south) * (gz / (sg - 1))
        for gx in range(sg):
            lon = west + (east - west) * (gx / (sg - 1))
            lats.append(lat)
            lons.append(lon)
    return lats, lons


def import_city(
    city_name: str,
    radius_km: float = 0.5,
    mode: str = "2d",
    on_progress: Optional[Callable[[str], None]] = None,
) -> Union[World2DProject, World3DProject]:
    """
    Imports a real city/town (e.g. 'Karacabey, Bursa') from OpenStreetMap + Open-Meteo
    into either a `World2DProject` ('2d') or a `World3DProject` ('3d'). Completely free, no API key.
    """
    def _notify(msg: str) -> None:
        if on_progress:
            on_progress(msg)

    _notify(f"Konum aranıyor (Nominatim): {city_name}...")
    geo = geocode_city(city_name)

    _notify(f"Bina ve yol verileri çekiliyor (Overpass API): {geo['display_name'][:48]}...")
    osm_data = fetch_osm_data(geo["lat"], geo["lon"], radius_km=radius_km)

    short_name = geo["query"]
    norm_mode = str(mode or "2d").strip().lower()
    if norm_mode == "3d":
        _notify("Gerçek rakım verileri alınıyor (Open-Meteo Elevation)...")
        sg = 8
        lats, lons = build_elevation_sample_grid(osm_data["bbox"], grid_size=sg)
        elevs = fetch_elevations(lats, lons)
        _notify("3D şehir dünyası inşa ediliyor...")
        return build_world3d_from_osm(osm_data, elevations=elevs, proj_name=short_name, sample_grid_size=sg)

    _notify("2D şehir haritası inşa ediliyor...")
    return build_world2d_from_osm(osm_data, proj_name=short_name)
