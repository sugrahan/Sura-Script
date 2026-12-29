# -*- coding: utf-8 -*-
"""
Sura World Framework — Coordinate Reference Systems (CRS), Tangent-Plane Projection & Data Licenses.
Preserves real-world WGS84 (EPSG:4326), UTM, and Web Mercator (EPSG:3857) coordinates alongside
precision local metric coordinates (1 SuraScript unit = 1.0 meter) to avoid floating-point jitter.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple

EARTH_RADIUS_M = 6378137.0

# Verified open-source & free geospatial data license registry
DATA_LICENSES: Dict[str, Dict[str, Any]] = {
    "openstreetmap": {
        "name": "OpenStreetMap",
        "license": "ODbL 1.0 (Open Data Commons Open Database License)",
        "commercial_use": True,
        "required_attribution": "© OpenStreetMap contributors (https://www.openstreetmap.org/copyright)",
        "url": "https://www.openstreetmap.org/copyright",
    },
    "copernicus_dem": {
        "name": "Copernicus DEM (GLO-30 / GLO-90)",
        "license": "ESA User License for Copernicus Contributing Missions (Free)",
        "commercial_use": True,
        "required_attribution": (
            "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and "
            "© Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved"
        ),
        "doi": "https://doi.org/10.5270/ESA-c5d3d65",
    },
    "nasa_srtm": {
        "name": "NASA SRTMGL1 V003",
        "license": "CC0 (Public Domain / Unrestricted NASA Data)",
        "commercial_use": True,
        "required_attribution": (
            "NASA JPL. (2013). NASA Shuttle Radar Topography Mission Global 1 arc second [Data set]. "
            "NASA LP DAAC. https://doi.org/10.5067/MEASURES/SRTM/SRTMGL1.003"
        ),
        "url": "https://www.earthdata.nasa.gov/data/catalog/lpcloud-srtmgl1-003",
    },
    "open_meteo_elevation": {
        "name": "Open-Meteo Elevation API (GLO-90)",
        "license": "CC BY 4.0 (Free tier strictly non-commercial <10k req/day; AGPLv3+ source)",
        "commercial_use": False,
        "required_attribution": "Elevation data by Open-Meteo.com (https://open-meteo.com/) / Copernicus GLO-90",
        "url": "https://open-meteo.com/en/licence",
    },
}


def compute_utm_epsg(lat: float, lon: float) -> Tuple[int, str]:
    """Computes standard WGS84 UTM EPSG code and zone label from latitude/longitude."""
    zone = max(1, min(60, int(math.floor((float(lon) + 180.0) / 6.0)) + 1))
    north = float(lat) >= 0.0
    epsg = (32600 + zone) if north else (32700 + zone)
    hemi = "N" if north else "S"
    return epsg, f"{zone}{hemi}"


def wgs84_to_web_mercator(lat: float, lon: float) -> Tuple[float, float]:
    """Converts WGS84 (EPSG:4326) lat/lon into Web Mercator (EPSG:3857) meters (x, y)."""
    lat_c = max(-85.05112878, min(85.05112878, float(lat)))
    x = EARTH_RADIUS_M * math.radians(float(lon))
    y = EARTH_RADIUS_M * math.log(math.tan(math.pi / 4.0 + math.radians(lat_c) / 2.0))
    return x, y


def web_mercator_to_wgs84(x: float, y: float) -> Tuple[float, float]:
    """Converts Web Mercator (EPSG:3857) meters back to WGS84 (lat, lon)."""
    lon = math.degrees(float(x) / EARTH_RADIUS_M)
    lat = math.degrees(2.0 * math.atan(math.exp(float(y) / EARTH_RADIUS_M)) - math.pi / 2.0)
    return lat, lon


@dataclass(frozen=True)
class GeoOrigin:
    """
    Tangent-plane local coordinate origin anchored to a real-world WGS84 coordinate.
    Maps real-world (lat, lon, alt_m) <-> SuraScript 3D engine (x=East, y=Up, z=South).
    """

    origin_lat: float
    origin_lon: float
    origin_alt_m: float = 0.0
    source_crs: str = "EPSG:4326"
    utm_epsg: int = 0
    utm_zone: str = ""

    def __post_init__(self) -> None:
        if not self.utm_epsg or not self.utm_zone:
            epsg, zone = compute_utm_epsg(self.origin_lat, self.origin_lon)
            object.__setattr__(self, "utm_epsg", epsg)
            object.__setattr__(self, "utm_zone", zone)

    @property
    def meters_per_deg_lat(self) -> float:
        lat_rad = math.radians(self.origin_lat)
        return 111132.92 - 559.82 * math.cos(2 * lat_rad) + 1.175 * math.cos(4 * lat_rad)

    @property
    def meters_per_deg_lon(self) -> float:
        lat_rad = math.radians(self.origin_lat)
        return 111412.84 * math.cos(lat_rad) - 93.5 * math.cos(3 * lat_rad)

    def latlon_to_local(self, lat: float, lon: float, alt_m: Optional[float] = None) -> Tuple[float, float, float]:
        """Converts WGS84 (lat, lon, alt) to engine local meters (x East, y Up, z South)."""
        dx = (float(lon) - self.origin_lon) * self.meters_per_deg_lon
        dz = -(float(lat) - self.origin_lat) * self.meters_per_deg_lat  # +Z = South in OpenGL/SuraGL
        dy = (float(alt_m) - self.origin_alt_m) if alt_m is not None else 0.0
        return round(dx, 4), round(dy, 4), round(dz, 4)

    def local_to_latlon(self, x: float, y: float, z: float) -> Tuple[float, float, float]:
        """Converts engine local meters (x, y, z) back to WGS84 (lat, lon, alt_m)."""
        lon = self.origin_lon + (float(x) / max(1e-6, self.meters_per_deg_lon))
        lat = self.origin_lat - (float(z) / max(1e-6, self.meters_per_deg_lat))
        alt = self.origin_alt_m + float(y)
        return round(lat, 7), round(lon, 7), round(alt, 3)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GeoOrigin":
        return cls(
            origin_lat=float(data["origin_lat"]),
            origin_lon=float(data["origin_lon"]),
            origin_alt_m=float(data.get("origin_alt_m", 0.0)),
            source_crs=str(data.get("source_crs", "EPSG:4326")),
            utm_epsg=int(data.get("utm_epsg", 0)),
            utm_zone=str(data.get("utm_zone", "")),
        )
