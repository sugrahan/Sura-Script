# -*- coding: utf-8 -*-
"""Sura World Framework (v1.0.0) — Public API Exports."""

__version__ = "1.0.0"

from surascript.frameworks.sura_world.crs import (
    DATA_LICENSES,
    GeoOrigin,
    compute_utm_epsg,
    wgs84_to_web_mercator,
    web_mercator_to_wgs84,
)
from surascript.frameworks.sura_world.gis_formats import (
    GeoFeature,
    read_geojson,
    write_geojson,
    read_geopackage,
    write_geopackage,
    read_geotiff_or_raster,
)
from surascript.frameworks.sura_world.blendergis_bridge import (
    QGISBridge,
    BlenderGISBridge,
)
from surascript.frameworks.sura_world.urban_geometry import (
    detect_road_intersections,
    build_urban_scene_obj,
    generate_satellite_terrain_texture,
)
from surascript.frameworks.sura_world.streaming import (
    RegionChunk,
    WorldRegionStreamer,
)

__all__ = [
    "__version__",
    "DATA_LICENSES",
    "GeoOrigin",
    "compute_utm_epsg",
    "wgs84_to_web_mercator",
    "web_mercator_to_wgs84",
    "GeoFeature",
    "read_geojson",
    "write_geojson",
    "read_geopackage",
    "write_geopackage",
    "read_geotiff_or_raster",
    "QGISBridge",
    "BlenderGISBridge",
    "detect_road_intersections",
    "build_urban_scene_obj",
    "generate_satellite_terrain_texture",
    "RegionChunk",
    "WorldRegionStreamer",
]
