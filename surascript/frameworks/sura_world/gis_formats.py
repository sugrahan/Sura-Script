# -*- coding: utf-8 -*-
"""
Sura World Framework — Pure-Python Open GIS Format Readers & Writers.
Supports without paid libraries:
  - GeoJSON (.geojson / .json RFC 7946)
  - OGC GeoPackage (.gpkg SQLite + GeoPackage Binary WKB geometry)
  - GeoTIFF / Raster DEM & Satellite Imagery (.tif / .tiff + .tfw/.pgw/.jgw WorldFile)
"""

from __future__ import annotations

import json
import os
import sqlite3
import struct
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image


@dataclass
class GeoFeature:
    """Normalized GIS vector feature independent of source format."""

    feature_id: str
    geometry_type: str  # "Point" | "LineString" | "Polygon"
    coordinates: Any    # Point: [lon, lat]; LineString: [[lon, lat], ...]; Polygon: [[[lon, lat], ...]]
    properties: Dict[str, Any] = field(default_factory=dict)

    def to_geojson(self) -> Dict[str, Any]:
        return {
            "type": "Feature",
            "id": self.feature_id,
            "properties": dict(self.properties),
            "geometry": {
                "type": self.geometry_type,
                "coordinates": self.coordinates,
            },
        }


# ==============================================================================
# 1. GEOJSON (.geojson)
# ==============================================================================

def read_geojson(path: str) -> Dict[str, Any]:
    """Reads GeoJSON FeatureCollection into normalized CRS + GeoFeature list."""
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    crs_name = "EPSG:4326"
    if isinstance(raw.get("crs"), dict):
        crs_name = str(raw["crs"].get("properties", {}).get("name", crs_name))

    features: List[GeoFeature] = []
    for idx, feat in enumerate(raw.get("features", [])):
        geom = feat.get("geometry") or {}
        gtype = str(geom.get("type", ""))
        coords = geom.get("coordinates")
        if gtype in ("Point", "LineString", "Polygon") and coords is not None:
            features.append(GeoFeature(
                feature_id=str(feat.get("id", f"feat_{idx}")),
                geometry_type=gtype,
                coordinates=coords,
                properties=dict(feat.get("properties") or {}),
            ))

    return {"crs": crs_name, "features": features, "metadata": raw.get("surascript_meta", {})}


def write_geojson(
    path: str,
    features: List[GeoFeature],
    crs: str = "EPSG:4326",
    metadata: Optional[Dict[str, Any]] = None,
) -> str:
    """Writes normalized GeoFeatures to RFC-7946 GeoJSON."""
    payload: Dict[str, Any] = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": crs}},
        "features": [f.to_geojson() for f in features],
    }
    if metadata:
        payload["surascript_meta"] = metadata
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return os.path.abspath(path)


# ==============================================================================
# 2. OGC GEOPACKAGE (.gpkg via built-in sqlite3 + WKB)
# ==============================================================================

def _encode_gpkg_wkb(geom_type: str, coords: Any, srs_id: int = 4326) -> bytes:
    """Encodes Point / LineString / Polygon into GeoPackage Binary (GP + Little-Endian WKB)."""
    # GP Header: magic 'GP' (2B), version 0 (1B), flags 0x01 (little-endian, no envelope) (1B), srs_id (int32)
    gp_header = b"GP" + struct.pack("<BBi", 0, 0x01, int(srs_id))
    if geom_type == "Point":
        wkb = struct.pack("<BI2d", 1, 1, float(coords[0]), float(coords[1]))
    elif geom_type == "LineString":
        parts = [struct.pack("<BII", 1, 2, len(coords))]
        for pt in coords:
            parts.append(struct.pack("<2d", float(pt[0]), float(pt[1])))
        wkb = b"".join(parts)
    elif geom_type == "Polygon":
        rings = coords if (coords and isinstance(coords[0][0], (list, tuple))) else [coords]
        parts = [struct.pack("<BII", 1, 3, len(rings))]
        for ring in rings:
            parts.append(struct.pack("<I", len(ring)))
            for pt in ring:
                parts.append(struct.pack("<2d", float(pt[0]), float(pt[1])))
        wkb = b"".join(parts)
    else:
        raise ValueError(f"Desteklenmeyen GeoPackage geometri tipi: {geom_type}")
    return gp_header + wkb


def _decode_gpkg_wkb(blob: bytes) -> Tuple[str, Any, int]:
    """Decodes GeoPackage Binary (GP header + WKB) into (geom_type, coords, srs_id)."""
    if not blob or len(blob) < 13:
        raise ValueError("Geçersiz GeoPackage geometri bloğu")
    offset = 0
    srs_id = 4326
    if blob[:2] == b"GP":
        flags = blob[3]
        srs_id = struct.unpack("<i" if (flags & 0x01) else ">i", blob[4:8])[0]
        env_indicator = (flags >> 1) & 0x07
        env_sizes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
        offset = 8 + env_sizes.get(env_indicator, 0)

    endian = "<" if blob[offset] == 1 else ">"
    wkb_type = struct.unpack(f"{endian}I", blob[offset + 1 : offset + 5])[0] & 0xFF
    pos = offset + 5

    if wkb_type == 1:  # Point
        x, y = struct.unpack(f"{endian}2d", blob[pos : pos + 16])
        return "Point", [x, y], srs_id
    if wkb_type == 2:  # LineString
        cnt = struct.unpack(f"{endian}I", blob[pos : pos + 4])[0]
        pos += 4
        pts = []
        for _ in range(cnt):
            x, y = struct.unpack(f"{endian}2d", blob[pos : pos + 16])
            pts.append([x, y])
            pos += 16
        return "LineString", pts, srs_id
    if wkb_type == 3:  # Polygon
        ring_cnt = struct.unpack(f"{endian}I", blob[pos : pos + 4])[0]
        pos += 4
        rings = []
        for _ in range(ring_cnt):
            pt_cnt = struct.unpack(f"{endian}I", blob[pos : pos + 4])[0]
            pos += 4
            ring = []
            for _ in range(pt_cnt):
                x, y = struct.unpack(f"{endian}2d", blob[pos : pos + 16])
                ring.append([x, y])
                pos += 16
            rings.append(ring)
        return "Polygon", rings, srs_id

    raise ValueError(f"Desteklenmeyen WKB tipi: {wkb_type}")


def write_geopackage(
    path: str,
    features: List[GeoFeature],
    layer_name: str = "city_features",
    srs_id: int = 4326,
) -> str:
    """Writes GeoFeatures into a standards-compliant OGC GeoPackage (.gpkg) SQLite database."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if os.path.exists(path):
        os.remove(path)

    safe_table = "".join(c if c.isalnum() or c == "_" else "_" for c in layer_name) or "city_features"
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE gpkg_spatial_ref_sys (
                srs_name TEXT NOT NULL,
                srs_id INTEGER NOT NULL PRIMARY KEY,
                organization TEXT NOT NULL,
                organization_coordsys_id INTEGER NOT NULL,
                definition TEXT NOT NULL,
                description TEXT
            )
        """)
        cur.execute(
            "INSERT INTO gpkg_spatial_ref_sys VALUES (?, ?, ?, ?, ?, ?)",
            ("WGS 84 geodetic", int(srs_id), "EPSG", int(srs_id), 'GEOGCS["WGS 84"]', "Default WGS84"),
        )
        cur.execute("""
            CREATE TABLE gpkg_contents (
                table_name TEXT NOT NULL PRIMARY KEY,
                data_type TEXT NOT NULL,
                identifier TEXT UNIQUE,
                description TEXT DEFAULT '',
                last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE,
                srs_id INTEGER
            )
        """)
        cur.execute("""
            CREATE TABLE gpkg_geometry_columns (
                table_name TEXT NOT NULL,
                column_name TEXT NOT NULL,
                geometry_type_name TEXT NOT NULL,
                srs_id INTEGER NOT NULL,
                z TINYINT NOT NULL,
                m TINYINT NOT NULL,
                CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name)
            )
        """)
        cur.execute(f"""
            CREATE TABLE "{safe_table}" (
                fid INTEGER PRIMARY KEY AUTOINCREMENT,
                feature_id TEXT,
                geom BLOB,
                properties_json TEXT
            )
        """)
        cur.execute(
            "INSERT INTO gpkg_contents (table_name, data_type, identifier, srs_id) VALUES (?, 'features', ?, ?)",
            (safe_table, safe_table, int(srs_id)),
        )
        cur.execute(
            "INSERT INTO gpkg_geometry_columns VALUES (?, 'geom', 'GEOMETRY', ?, 0, 0)",
            (safe_table, int(srs_id)),
        )
        for feat in features:
            blob = _encode_gpkg_wkb(feat.geometry_type, feat.coordinates, srs_id=srs_id)
            cur.execute(
                f'INSERT INTO "{safe_table}" (feature_id, geom, properties_json) VALUES (?, ?, ?)',
                (feat.feature_id, blob, json.dumps(feat.properties, ensure_ascii=False)),
            )
        conn.commit()
    finally:
        conn.close()
    return os.path.abspath(path)


def read_geopackage(path: str, layer_name: Optional[str] = None) -> Dict[str, Any]:
    """Reads vector features from an OGC GeoPackage (.gpkg) file."""
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        if not layer_name:
            row = cur.execute(
                "SELECT table_name, srs_id FROM gpkg_contents WHERE data_type='features' LIMIT 1"
            ).fetchone()
            if not row:
                raise ValueError("GeoPackage içinde vektör katmanı bulunamadı.")
            layer_name, srs_id = str(row[0]), int(row[1] or 4326)
        else:
            row = cur.execute(
                "SELECT srs_id FROM gpkg_contents WHERE table_name=?", (layer_name,)
            ).fetchone()
            srs_id = int(row[0] if row and row[0] else 4326)

        geom_col_row = cur.execute(
            "SELECT column_name FROM gpkg_geometry_columns WHERE table_name=? LIMIT 1",
            (layer_name,),
        ).fetchone()
        geom_col = str(geom_col_row[0]) if geom_col_row else "geom"

        cols_info = cur.execute(f'PRAGMA table_info("{layer_name}")').fetchall()
        col_names = [c[1] for c in cols_info]

        features: List[GeoFeature] = []
        for row_idx, r in enumerate(cur.execute(f'SELECT * FROM "{layer_name}"')):
            rec = dict(zip(col_names, r))
            blob = rec.get(geom_col)
            if not blob:
                continue
            gtype, coords, feat_srs = _decode_gpkg_wkb(blob)
            srs_id = feat_srs
            props: Dict[str, Any] = {}
            if "properties_json" in rec and rec["properties_json"]:
                props = json.loads(rec["properties_json"])
            else:
                props = {k: v for k, v in rec.items() if k not in (geom_col, "fid")}
            fid = str(rec.get("feature_id") or rec.get("fid") or f"gpkg_{row_idx}")
            features.append(GeoFeature(feature_id=fid, geometry_type=gtype, coordinates=coords, properties=props))

        return {"layer": layer_name, "crs": f"EPSG:{srs_id}", "features": features}
    finally:
        conn.close()


# ==============================================================================
# 3. GEOTIFF / RASTER DEM & SATELLITE IMAGERY (.tif + WorldFile)
# ==============================================================================

def _read_world_file(image_path: str) -> Optional[Dict[str, float]]:
    """Reads companion ESRI World File (.tfw, .pgw, .jgw, .wld) if present."""
    stem, ext = os.path.splitext(image_path)
    ext_map = {".tif": ".tfw", ".tiff": ".tfw", ".png": ".pgw", ".jpg": ".jgw", ".jpeg": ".jgw"}
    candidates = [stem + ext_map.get(ext.lower(), ".wld"), stem + ".wld"]
    for wf in candidates:
        if os.path.isfile(wf):
            with open(wf, "r", encoding="utf-8") as f:
                nums = [float(line.strip()) for line in f.read().splitlines() if line.strip()]
            if len(nums) >= 6:
                return {
                    "pixel_size_x": nums[0],
                    "rot_y": nums[1],
                    "rot_x": nums[2],
                    "pixel_size_y": nums[3],
                    "origin_x": nums[4],
                    "origin_y": nums[5],
                }
    return None


def read_geotiff_or_raster(path: str) -> Dict[str, Any]:
    """
    Reads GeoTIFF tags (33550 ModelPixelScale, 33922 ModelTiepoint, 34735 GeoKeyDirectory)
    or WorldFile metadata along with raster pixel dimensions & sample matrix via Pillow.
    """
    img = Image.open(path)
    width, height = img.size
    tags = getattr(img, "tag_v2", {}) or {}

    pixel_scale = tags.get(33550)  # (sx, sy, sz)
    tiepoint = tags.get(33922)     # (i, j, k, x, y, z)
    geo_keys = tags.get(34735)
    world_file = _read_world_file(path)

    bbox: Optional[Tuple[float, float, float, float]] = None
    if pixel_scale and tiepoint and len(pixel_scale) >= 2 and len(tiepoint) >= 6:
        sx, sy = float(pixel_scale[0]), float(pixel_scale[1])
        west = float(tiepoint[3]) - float(tiepoint[0]) * sx
        north = float(tiepoint[4]) + float(tiepoint[1]) * sy
        east = west + width * sx
        south = north - height * sy
        bbox = (south, west, north, east)
    elif world_file:
        west = world_file["origin_x"]
        north = world_file["origin_y"]
        east = west + width * world_file["pixel_size_x"]
        south = north + height * world_file["pixel_size_y"]
        bbox = (min(south, north), min(west, east), max(south, north), max(west, east))

    # Extract normalized float array for DEM or RGB imagery
    mode = img.mode
    if mode in ("L", "I;16", "I", "F"):
        import numpy as np
        arr = np.asarray(img, dtype=np.float32)
        rows = arr.tolist()
    else:
        rows = []

    return {
        "path": os.path.abspath(path),
        "width": width,
        "height": height,
        "mode": mode,
        "has_geotiff_tags": bool(pixel_scale or tiepoint or geo_keys),
        "bbox": bbox,
        "elevation_grid": rows,
    }
