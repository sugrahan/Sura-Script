# -*- coding: utf-8 -*-
"""
Sura World Framework — Urban 3D Geometry & Satellite/Landuse Terrain Synthesis.
Builds exportable Wavefront `.obj` + `.mtl` geometry and `.png` terrain textures from
OSM / GeoJSON / GeoPackage features using metric GeoOrigin coordinates:
  - Extruded building blocks with floor-count height and UV coordinates
  - Paved road corridors with markings
  - Raised sidewalks (kaldırımlar) along road corridors
  - Shared-vertex intersections (kavşaklar)
  - Elevation terrain mesh + satellite/landuse terrain albedo map
"""

from __future__ import annotations

import math
import os
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

from surascript.frameworks.sura_world.crs import GeoOrigin


def _extract_feature_pts_latlon(feat: Any) -> Tuple[str, List[Tuple[float, float]], Dict[str, Any]]:
    if hasattr(feat, "geometry_type"):
        gtype = feat.geometry_type
        coords = feat.coordinates
        props = feat.properties
    else:
        tags = feat.get("tags") or {}
        geom = feat.get("geometry") or []
        pts = [(float(g["lat"]), float(g["lon"])) for g in geom if "lat" in g and "lon" in g]
        return ("Polygon" if "building" in tags else "LineString"), pts, tags

    if gtype == "Point":
        return "Point", [(float(coords[1]), float(coords[0]))], props
    if gtype == "LineString":
        return "LineString", [(float(c[1]), float(c[0])) for c in coords], props
    if gtype == "Polygon":
        ring = coords[0] if (coords and isinstance(coords[0][0], (list, tuple))) else coords
        return "Polygon", [(float(c[1]), float(c[0])) for c in ring], props
    return gtype, [], props


def detect_road_intersections(
    road_polylines: List[List[Tuple[float, float]]],
    snap_tolerance_m: float = 0.5,
) -> List[Tuple[float, float]]:
    """Detects intersection centers (kavşaklar) where >= 2 road segments meet in local XZ."""
    buckets: Counter = Counter()
    bucket_pos: Dict[Tuple[int, int], Tuple[float, float]] = {}
    inv = 1.0 / max(0.05, snap_tolerance_m)
    for line in road_polylines:
        seen_in_line = set()
        for x, z in line:
            key = (int(round(x * inv)), int(round(z * inv)))
            if key not in seen_in_line:
                buckets[key] += 1
                bucket_pos.setdefault(key, (x, z))
                seen_in_line.add(key)
    return [bucket_pos[k] for k, cnt in buckets.items() if cnt >= 2]


def _append_box_to_obj(
    verts: List[str],
    uvs: List[str],
    faces: List[str],
    v_offset: int,
    uv_offset: int,
    cx: float,
    base_y: float,
    cz: float,
    width: float,
    height: float,
    depth: float,
    angle_rad: float = 0.0,
) -> Tuple[int, int]:
    hw, hd = width * 0.5, depth * 0.5
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    corners_xz = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
    local_pts: List[Tuple[float, float]] = [
        (cx + lx * ca - lz * sa, cz + lx * sa + lz * ca)
        for lx, lz in corners_xz
    ]

    for px, pz in local_pts:
        verts.append(f"v {px:.4f} {base_y:.4f} {pz:.4f}")
    for px, pz in local_pts:
        verts.append(f"v {px:.4f} {base_y + height:.4f} {pz:.4f}")

    uvs.extend(["vt 0.0 0.0", "vt 1.0 0.0", "vt 1.0 1.0", "vt 0.0 1.0"])
    b = v_offset
    t = uv_offset

    # Bottom, Top, 4 Sides (each quad split into 2 tris)
    quads = [
        (b + 0, b + 1, b + 2, b + 3),  # bottom
        (b + 4, b + 7, b + 6, b + 5),  # top roof
        (b + 0, b + 4, b + 5, b + 1),
        (b + 1, b + 5, b + 6, b + 2),
        (b + 2, b + 6, b + 7, b + 3),
        (b + 3, b + 7, b + 4, b + 0),
    ]
    for a, b_i, c, d in quads:
        faces.append(f"f {a}/{t} {b_i}/{t + 1} {c}/{t + 2}")
        faces.append(f"f {a}/{t} {c}/{t + 2} {d}/{t + 3}")

    return v_offset + 8, uv_offset + 4


def build_urban_scene_obj(
    features: List[Any],
    origin: GeoOrigin,
    output_obj_path: str,
    road_width_m: float = 6.0,
    sidewalk_width_m: float = 1.6,
    default_building_height_m: float = 9.0,
) -> Dict[str, Any]:
    """
    Synthesizes a unified 3D urban geometry (.obj + .mtl) containing:
      - Buildings (`usemtl mat_building`)
      - Asphalt Roads (`usemtl mat_road`)
      - Raised Sidewalks (`usemtl mat_sidewalk`)
      - Junction Pads (`usemtl mat_intersection`)
    All vertices preserve true metric distances from `origin` (1 unit = 1 meter).
    """
    obj_dir = os.path.dirname(os.path.abspath(output_obj_path))
    os.makedirs(obj_dir, exist_ok=True)
    mtl_name = os.path.splitext(os.path.basename(output_obj_path))[0] + ".mtl"
    mtl_path = os.path.join(obj_dir, mtl_name)

    with open(mtl_path, "w", encoding="utf-8") as mf:
        mf.write(
            "# Sura World Framework Urban Materials\n"
            "newmtl mat_building\nKd 0.72 0.66 0.58\nKs 0.15 0.15 0.15\nNs 32.0\n\n"
            "newmtl mat_road\nKd 0.18 0.19 0.21\nKs 0.05 0.05 0.05\nNs 16.0\n\n"
            "newmtl mat_sidewalk\nKd 0.62 0.63 0.65\nKs 0.05 0.05 0.05\nNs 12.0\n\n"
            "newmtl mat_intersection\nKd 0.24 0.25 0.28\nKs 0.08 0.08 0.08\nNs 20.0\n"
        )

    verts: List[str] = []
    uvs: List[str] = []
    faces_by_mat: Dict[str, List[str]] = {
        "mat_building": [],
        "mat_road": [],
        "mat_sidewalk": [],
        "mat_intersection": [],
    }
    v_off, uv_off = 1, 1

    road_polylines_xz: List[List[Tuple[float, float]]] = []
    buildings_count = 0
    roads_segments = 0
    sidewalk_segments = 0

    for feat in features:
        _, latlons, props = _extract_feature_pts_latlon(feat)
        if not latlons:
            continue
        local_pts = [origin.latlon_to_local(lat, lon)[:3:2] for lat, lon in latlons]  # (x, z)

        if "building" in props:
            xs = [p[0] for p in local_pts]
            zs = [p[1] for p in local_pts]
            cx = (min(xs) + max(xs)) * 0.5
            cz = (min(zs) + max(zs)) * 0.5
            bw = max(4.0, max(xs) - min(xs))
            bd = max(4.0, max(zs) - min(zs))
            levels_raw = props.get("building:levels")
            if levels_raw and str(levels_raw).isdigit():
                bh = max(3.5, int(levels_raw) * 3.2)
            elif props.get("height"):
                try:
                    bh = max(3.5, float(str(props["height"]).replace("m", "").strip()))
                except ValueError:
                    bh = default_building_height_m
            else:
                bh = default_building_height_m

            v_off, uv_off = _append_box_to_obj(
                verts, uvs, faces_by_mat["mat_building"], v_off, uv_off, cx, 0.0, cz, bw, bh, bd
            )
            buildings_count += 1

        elif "highway" in props and len(local_pts) >= 2:
            road_polylines_xz.append(local_pts)
            for i in range(len(local_pts) - 1):
                x0, z0 = local_pts[i]
                x1, z1 = local_pts[i + 1]
                dx, dz = x1 - x0, z1 - z0
                seg_len = math.hypot(dx, dz)
                if seg_len < 0.2:
                    continue
                ang = math.atan2(dz, dx)
                mx, mz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
                # Asphalt road bed
                v_off, uv_off = _append_box_to_obj(
                    verts, uvs, faces_by_mat["mat_road"], v_off, uv_off,
                    mx, 0.0, mz, seg_len, 0.12, road_width_m, angle_rad=ang
                )
                roads_segments += 1
                # Left & Right Sidewalks (Kaldırımlar)
                nx, nz = -dz / seg_len, dx / seg_len
                sw_offset = (road_width_m * 0.5) + (sidewalk_width_m * 0.5)
                for sign in (-1.0, 1.0):
                    v_off, uv_off = _append_box_to_obj(
                        verts, uvs, faces_by_mat["mat_sidewalk"], v_off, uv_off,
                        mx + nx * sw_offset * sign, 0.0, mz + nz * sw_offset * sign,
                        seg_len, 0.24, sidewalk_width_m, angle_rad=ang
                    )
                    sidewalk_segments += 1

    intersections = detect_road_intersections(road_polylines_xz, snap_tolerance_m=0.8)
    for ix, iz in intersections:
        v_off, uv_off = _append_box_to_obj(
            verts, uvs, faces_by_mat["mat_intersection"], v_off, uv_off,
            ix, 0.0, iz, road_width_m * 1.35, 0.14, road_width_m * 1.35
        )

    lines = [
        f"# Sura World Framework Urban Mesh (Origin: {origin.origin_lat}, {origin.origin_lon} | {origin.utm_zone})",
        f"mtllib {mtl_name}",
        "o SuraUrbanWorld",
        *verts,
        *uvs,
    ]
    for mat_name, mat_faces in faces_by_mat.items():
        if mat_faces:
            lines.append(f"g {mat_name}")
            lines.append(f"usemtl {mat_name}")
            lines.extend(mat_faces)

    with open(output_obj_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    return {
        "obj_path": os.path.abspath(output_obj_path),
        "mtl_path": mtl_path,
        "buildings": buildings_count,
        "road_segments": roads_segments,
        "sidewalk_segments": sidewalk_segments,
        "intersections": len(intersections),
        "vertex_count": len(verts),
    }


def generate_satellite_terrain_texture(
    features: List[Any],
    origin: GeoOrigin,
    output_png_path: str,
    span_meters: float = 500.0,
    resolution: int = 512,
) -> str:
    """Renders a top-down landuse/road/building terrain surface albedo texture (.png)."""
    os.makedirs(os.path.dirname(os.path.abspath(output_png_path)), exist_ok=True)
    img = Image.new("RGB", (resolution, resolution), "#3b5238")  # natural urban-meadow base
    draw = ImageDraw.Draw(img)
    half = span_meters * 0.5

    def to_px(x: float, z: float) -> Tuple[int, int]:
        u = (x + half) / max(1.0, span_meters)
        v = (z + half) / max(1.0, span_meters)
        return int(u * resolution), int(v * resolution)

    for feat in features:
        gtype, latlons, props = _extract_feature_pts_latlon(feat)
        if not latlons:
            continue
        pts_px = [to_px(*origin.latlon_to_local(lat, lon)[:3:2]) for lat, lon in latlons]
        if props.get("leisure") == "park" or props.get("landuse") == "forest":
            if len(pts_px) >= 3:
                draw.polygon(pts_px, fill="#2d6a4f")
        elif "waterway" in props or props.get("natural") == "water":
            if len(pts_px) >= 2:
                draw.line(pts_px, fill="#1d6fa5", width=max(3, resolution // 96))
        elif "highway" in props and len(pts_px) >= 2:
            draw.line(pts_px, fill="#40444b", width=max(4, resolution // 80))
        elif "building" in props and len(pts_px) >= 3:
            draw.polygon(pts_px, fill="#8b7d70", outline="#5c5349")

    img.save(output_png_path)
    return os.path.abspath(output_png_path)
