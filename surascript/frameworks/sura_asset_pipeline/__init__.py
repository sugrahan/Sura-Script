# -*- coding: utf-8 -*-
"""Sura Asset Pipeline (v1.0.0) — Public API Exports."""

__version__ = "1.0.0"

from surascript.frameworks.sura_asset_pipeline.procedural_assets import (
    generate_pbr_texture_set,
    export_procedural_building,
    export_procedural_vehicle,
    export_procedural_road_module,
    export_procedural_prop,
)
from surascript.frameworks.sura_asset_pipeline.pipeline import (
    inspect_supported_3d_formats,
    optimize_model_lods_and_collision,
    resize_texture_to_pot,
    verify_model_transfer,
)
from surascript.frameworks.sura_asset_pipeline.asset_library import (
    ASSET_CATEGORIES,
    AssetEntry,
    AssetMemoryCache,
    AssetLibrary,
)

__all__ = [
    "__version__",
    "generate_pbr_texture_set",
    "export_procedural_building",
    "export_procedural_vehicle",
    "export_procedural_road_module",
    "export_procedural_prop",
    "inspect_supported_3d_formats",
    "optimize_model_lods_and_collision",
    "resize_texture_to_pot",
    "verify_model_transfer",
    "ASSET_CATEGORIES",
    "AssetEntry",
    "AssetMemoryCache",
    "AssetLibrary",
]
