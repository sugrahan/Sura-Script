# -*- coding: utf-8 -*-
"""
SuraScript Turkey Tiled Region Mapper & Global Map Gallery Scanner.
Lead Architect & Creator: Supra | © 2026 Sura Project

Enables:
  1. Viewing/browsing ALL saved 2D maps (.sworld.json), 3D worlds (.sworld3d.json),
     stitched Turkey region packs (region_manifest.json), and cached OSM regions.
  2. Piece-by-piece ("parça parça") mapping of ANY location in Turkey (81 provinces +
     major districts or custom place query) partitioned into seamless N x M metric tiles
     using a shared WGS84 tangent-plane GeoOrigin.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from surascript.engine.gis_importer import (
    DEFAULT_CACHE_DIR,
    build_elevation_sample_grid,
    build_world2d_from_osm,
    build_world3d_from_osm,
    fetch_elevations,
    fetch_osm_data,
    geocode_city,
)
from surascript.frameworks.sura_world.crs import GeoOrigin

DEFAULT_TURKEY_MAPS_DIR = os.path.join(os.path.expanduser("~"), ".surascript", "turkey_maps")

# Quick-lookup WGS84 centers for Turkey's 81 provinces + popular districts (API call not needed)
TURKEY_LOCATIONS: Dict[str, Tuple[float, float]] = {
    "Adana": (37.0000, 35.3213),
    "Adıyaman": (37.7648, 38.2786),
    "Afyonkarahisar": (38.7507, 30.5567),
    "Ağrı": (39.7191, 43.0503),
    "Aksaray": (38.3687, 34.0370),
    "Amasya": (40.6499, 35.8353),
    "Ankara": (39.9334, 32.8597),
    "Çankaya, Ankara": (39.9032, 32.8597),
    "Antalya": (36.8969, 30.7133),
    "Alanya, Antalya": (36.5444, 31.9954),
    "Ardahan": (41.1105, 42.7022),
    "Artvin": (41.1828, 41.8183),
    "Aydın": (37.8560, 27.8416),
    "Balıkesir": (39.6484, 27.8826),
    "Bartın": (41.6344, 32.3375),
    "Batman": (37.8812, 41.1351),
    "Bayburt": (40.2552, 40.2249),
    "Bilecik": (40.1451, 29.9799),
    "Bingöl": (38.8855, 40.4966),
    "Bitlis": (38.4006, 42.1095),
    "Bolu": (40.7350, 31.6061),
    "Burdur": (37.7203, 30.2908),
    "Bursa": (40.1885, 29.0610),
    "Karacabey, Bursa": (40.2159, 28.3591),
    "Nilüfer, Bursa": (40.2111, 28.9439),
    "Osmangazi, Bursa": (40.1932, 29.0558),
    "Çanakkale": (40.1553, 26.4142),
    "Çankırı": (40.6013, 33.6134),
    "Çorum": (40.5506, 34.9556),
    "Denizli": (37.7765, 29.0864),
    "Diyarbakır": (37.9144, 40.2306),
    "Düzce": (40.8438, 31.1565),
    "Edirne": (41.6771, 26.5557),
    "Elazığ": (38.6810, 39.2264),
    "Erzincan": (39.7500, 39.5000),
    "Erzurum": (39.9000, 41.2700),
    "Eskişehir": (39.7767, 30.5206),
    "Gaziantep": (37.0662, 37.3833),
    "Giresun": (40.9128, 38.3895),
    "Gümüşhane": (40.4600, 39.4814),
    "Hakkari": (37.5744, 43.7408),
    "Hatay": (36.2023, 36.1613),
    "Iğdır": (39.9200, 44.0450),
    "Isparta": (37.7648, 30.5566),
    "İstanbul": (41.0082, 28.9784),
    "Kadıköy, İstanbul": (40.9901, 29.0291),
    "Beşiktaş, İstanbul": (41.0430, 29.0077),
    "İzmir": (38.4237, 27.1428),
    "Konak, İzmir": (38.4189, 27.1287),
    "Kahramanmaraş": (37.5858, 36.9371),
    "Karabük": (41.2061, 32.6204),
    "Karaman": (37.1759, 33.2287),
    "Kars": (40.6013, 43.0975),
    "Kastamonu": (41.3887, 33.7827),
    "Kayseri": (38.7312, 35.4787),
    "Kırıkkale": (39.8468, 33.5153),
    "Kırklareli": (41.7333, 27.2167),
    "Kırşehir": (39.1425, 34.1709),
    "Kilis": (36.7184, 37.1212),
    "Kocaeli": (40.7654, 29.9408),
    "Konya": (37.8746, 32.4932),
    "Kütahya": (39.4167, 29.9833),
    "Malatya": (38.3552, 38.3095),
    "Manisa": (38.6191, 27.4289),
    "Mardin": (37.3212, 40.7245),
    "Mersin": (36.8121, 34.6415),
    "Muğla": (37.2153, 28.3636),
    "Bodrum, Muğla": (37.0344, 27.4305),
    "Muş": (38.7432, 41.5064),
    "Nevşehir": (38.6244, 34.7239),
    "Niğde": (37.9667, 34.6833),
    "Ordu": (40.9839, 37.8764),
    "Osmaniye": (37.0742, 36.2478),
    "Rize": (41.0201, 40.5234),
    "Sakarya": (40.7569, 30.3781),
    "Samsun": (41.2867, 36.3300),
    "Siirt": (37.9333, 41.9500),
    "Sinop": (42.0231, 35.1531),
    "Sivas": (39.7477, 37.0179),
    "Şanlıurfa": (37.1674, 38.7955),
    "Şırnak": (37.5164, 42.4611),
    "Tekirdağ": (40.9833, 27.5167),
    "Tokat": (40.3167, 36.5500),
    "Trabzon": (41.0027, 39.7168),
    "Tunceli": (39.1079, 39.5401),
    "Uşak": (38.6823, 29.4082),
    "Van": (38.4891, 43.4089),
    "Yalova": (40.6500, 29.2667),
    "Yozgat": (39.8181, 34.8147),
    "Zonguldak": (41.4564, 31.7987),
}


@dataclass
class RegionTileSpec:
    col: int
    row: int
    tile_id: str
    center_lat: float
    center_lon: float
    radius_km: float
    local_offset_x_m: float
    local_offset_z_m: float
    status: str = "pending"   # pending | imported | error
    file_2d: str = ""
    file_3d: str = ""
    elements_count: int = 0


@dataclass
class TurkeyRegionPlan:
    region_id: str
    region_name: str
    origin_lat: float
    origin_lon: float
    utm_zone: str
    grid_cols: int
    grid_rows: int
    tile_radius_km: float
    tiles: List[RegionTileSpec] = field(default_factory=list)
    created_at: str = ""

    def get_tile(self, col: int, row: int) -> Optional[RegionTileSpec]:
        for t in self.tiles:
            if t.col == col and t.row == row:
                return t
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": "surascript.turkey_region.v1",
            "region_id": self.region_id,
            "region_name": self.region_name,
            "origin_lat": self.origin_lat,
            "origin_lon": self.origin_lon,
            "utm_zone": self.utm_zone,
            "grid_cols": self.grid_cols,
            "grid_rows": self.grid_rows,
            "tile_radius_km": self.tile_radius_km,
            "created_at": self.created_at,
            "tiles": [asdict(t) for t in self.tiles],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TurkeyRegionPlan":
        plan = cls(
            region_id=str(data["region_id"]),
            region_name=str(data["region_name"]),
            origin_lat=float(data["origin_lat"]),
            origin_lon=float(data["origin_lon"]),
            utm_zone=str(data.get("utm_zone", "")),
            grid_cols=int(data["grid_cols"]),
            grid_rows=int(data["grid_rows"]),
            tile_radius_km=float(data["tile_radius_km"]),
            created_at=str(data.get("created_at", "")),
        )
        plan.tiles = [RegionTileSpec(**td) for td in data.get("tiles", [])]
        return plan


def resolve_turkey_location(query: str) -> Tuple[str, float, float]:
    """Resolves a Turkish province/district from local table first, or Nominatim if custom."""
    clean = str(query or "").strip()
    if not clean:
        raise ValueError("Konum adı boş olamaz.")

    for name, (lat, lon) in TURKEY_LOCATIONS.items():
        if name.lower() == clean.lower():
            return name, lat, lon

    # Substring match before network lookup (e.g. "Karacabey" -> "Karacabey, Bursa")
    for name, (lat, lon) in TURKEY_LOCATIONS.items():
        if clean.lower() in name.lower():
            return name, lat, lon

    geo_query = clean if ("türkiye" in clean.lower() or "turkey" in clean.lower()) else f"{clean}, Türkiye"
    geo = geocode_city(geo_query)
    return clean, geo["lat"], geo["lon"]


class TurkeyRegionMapper:
    """Piece-by-piece tiled city/district mapper across Turkey."""

    def __init__(self, storage_root: str = DEFAULT_TURKEY_MAPS_DIR):
        self.storage_root = os.path.abspath(storage_root)

    def plan_region_grid(
        self,
        location_query: str,
        grid_cols: int = 3,
        grid_rows: int = 3,
        tile_radius_km: float = 0.35,
    ) -> TurkeyRegionPlan:
        """Partitions any Turkish location into an N x M grid of contiguous metric tiles."""
        name, lat, lon = resolve_turkey_location(location_query)
        gcols = max(1, min(8, int(grid_cols)))
        grows = max(1, min(8, int(grid_rows)))
        r_km = max(0.15, min(1.5, float(tile_radius_km)))

        origin = GeoOrigin(origin_lat=lat, origin_lon=lon)
        step_m = r_km * 2000.0  # Adjacent tile spacing = 2 * radius in meters

        safe_id = "".join(c if c.isalnum() or c == "_" else "_" for c in name.lower()).strip("_") or "region"
        plan = TurkeyRegionPlan(
            region_id=safe_id,
            region_name=name,
            origin_lat=lat,
            origin_lon=lon,
            utm_zone=origin.utm_zone,
            grid_cols=gcols,
            grid_rows=grows,
            tile_radius_km=r_km,
            created_at=time.strftime("%Y-%m-%d %H:%M:%S"),
        )

        cx_mid = (gcols - 1) * 0.5
        cz_mid = (grows - 1) * 0.5
        for row in range(grows):
            for col in range(gcols):
                off_x = round((col - cx_mid) * step_m, 2)
                off_z = round((row - cz_mid) * step_m, 2)  # +Z = South
                t_lat, t_lon, _ = origin.local_to_latlon(off_x, 0.0, off_z)
                plan.tiles.append(RegionTileSpec(
                    col=col,
                    row=row,
                    tile_id=f"{safe_id}_r{row}_c{col}",
                    center_lat=t_lat,
                    center_lon=t_lon,
                    radius_km=r_km,
                    local_offset_x_m=off_x,
                    local_offset_z_m=off_z,
                ))

        self.save_plan(plan)
        return plan

    def region_dir(self, plan: TurkeyRegionPlan) -> str:
        return os.path.join(self.storage_root, plan.region_id)

    def save_plan(self, plan: TurkeyRegionPlan) -> str:
        rdir = self.region_dir(plan)
        os.makedirs(rdir, exist_ok=True)
        mpath = os.path.join(rdir, "region_manifest.json")
        with open(mpath, "w", encoding="utf-8") as f:
            json.dump(plan.to_dict(), f, ensure_ascii=False, indent=2)
        return mpath

    def import_tile(
        self,
        plan: TurkeyRegionPlan,
        col: int,
        row: int,
        mode: str = "2d",
        use_cache: bool = True,
    ) -> Tuple[RegionTileSpec, Any]:
        """Fetches OSM/elevation data for one tile, exports `.sworld.json`/`.sworld3d.json`, and updates manifest."""
        tile = plan.get_tile(col, row)
        if tile is None:
            raise IndexError(f"Karo bulunamadı: ({col}, {row})")

        osm_data = fetch_osm_data(tile.center_lat, tile.center_lon, radius_km=tile.radius_km, use_cache=use_cache)
        rdir = self.region_dir(plan)
        os.makedirs(rdir, exist_ok=True)

        norm_mode = str(mode).lower().strip()
        if norm_mode == "3d":
            sg = 8
            lats, lons = build_elevation_sample_grid(osm_data["bbox"], grid_size=sg)
            elevs = fetch_elevations(lats, lons)
            proj = build_world3d_from_osm(osm_data, elevations=elevs, proj_name=tile.tile_id, sample_grid_size=sg)
            out_path = os.path.join(rdir, f"{tile.tile_id}.sworld3d.json")
            proj.save_json(out_path)
            tile.file_3d = out_path
        else:
            proj = build_world2d_from_osm(osm_data, proj_name=tile.tile_id)
            proj.active_level.world_x = int(tile.local_offset_x_m)
            proj.active_level.world_y = int(tile.local_offset_z_m)
            out_path = os.path.join(rdir, f"{tile.tile_id}.sworld.json")
            proj.save_json(out_path)
            tile.file_2d = out_path

        tile.status = "imported"
        tile.elements_count = len(osm_data.get("elements", []))
        self.save_plan(plan)
        return tile, proj

    def import_region_batch(
        self,
        plan: TurkeyRegionPlan,
        mode: str = "2d",
        coords_list: Optional[List[Tuple[int, int]]] = None,
        on_progress: Optional[Callable[[int, int, RegionTileSpec], None]] = None,
        use_cache: bool = True,
    ) -> List[RegionTileSpec]:
        targets = (
            [plan.get_tile(c, r) for c, r in coords_list if plan.get_tile(c, r) is not None]
            if coords_list
            else list(plan.tiles)
        )
        done: List[RegionTileSpec] = []
        total = len(targets)
        for idx, t in enumerate(targets, start=1):
            tile, _ = self.import_tile(plan, t.col, t.row, mode=mode, use_cache=use_cache)
            done.append(tile)
            if on_progress:
                on_progress(idx, total, tile)
        return done


def scan_available_maps(extra_dirs: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """
    Discovers all viewable/loadable SuraScript maps across projects, saved turkey maps,
    and cached OSM regions so the user has a dedicated Map Gallery Hub.
    """
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    search_roots = [
        DEFAULT_TURKEY_MAPS_DIR,
        os.path.join(repo_root, "projects"),
        os.path.join(repo_root, "saved_worlds"),
        DEFAULT_CACHE_DIR,
    ]
    for d in extra_dirs or []:
        if d and os.path.abspath(d) not in [os.path.abspath(r) for r in search_roots]:
            search_roots.append(d)

    entries: List[Dict[str, Any]] = []
    seen_paths = set()

    for root in search_roots:
        if not root or not os.path.isdir(root):
            continue
        for cur, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git", "dist", "_stage_")]
            for fn in sorted(files):
                fpath = os.path.abspath(os.path.join(cur, fn))
                if fpath in seen_paths:
                    continue
                low = fn.lower()
                if low.endswith(".sworld.json"):
                    seen_paths.add(fpath)
                    entries.append({
                        "name": fn.replace(".sworld.json", ""),
                        "kind": "2D Dünya (.sworld.json)",
                        "mode": "2d",
                        "path": fpath,
                        "size_kb": round(os.path.getsize(fpath) / 1024.0, 1),
                    })
                elif low.endswith(".sworld3d.json"):
                    seen_paths.add(fpath)
                    entries.append({
                        "name": fn.replace(".sworld3d.json", ""),
                        "kind": "3D Arazi (.sworld3d.json)",
                        "mode": "3d",
                        "path": fpath,
                        "size_kb": round(os.path.getsize(fpath) / 1024.0, 1),
                    })
                elif fn == "region_manifest.json":
                    seen_paths.add(fpath)
                    try:
                        with open(fpath, "r", encoding="utf-8") as mf:
                            mdata = json.load(mf)
                        rname = mdata.get("region_name", os.path.basename(cur))
                        ginfo = f"{mdata.get('grid_cols')}x{mdata.get('grid_rows')} ({mdata.get('utm_zone', '')})"
                    except Exception:
                        rname = os.path.basename(cur)
                        ginfo = "Bölge Paketi"
                    entries.append({
                        "name": f"{rname} [{ginfo}]",
                        "kind": "🇹🇷 Türkiye Bölge Paketi",
                        "mode": "region",
                        "path": fpath,
                        "size_kb": round(os.path.getsize(fpath) / 1024.0, 1),
                    })
                elif low.startswith("osm_") and low.endswith(".json"):
                    seen_paths.add(fpath)
                    entries.append({
                        "name": fn,
                        "kind": "🌍 OSM Önbellek",
                        "mode": "osm_cache",
                        "path": fpath,
                        "size_kb": round(os.path.getsize(fpath) / 1024.0, 1),
                    })
    return entries
