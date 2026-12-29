# -*- coding: utf-8 -*-
"""
Sura Asset Pipeline — Format Audit, Blender Transfer Verification, Auto-LOD & Collision Export.
Reuses SuraScript's native `model_loader`, `MeshOptimizer`, and `ModelImporterValidator`.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

from surascript.engine.humanoid.mesh_optimizer import MeshOptimizer
from surascript.engine.model_importer.model_importer_validator import ModelImporterValidator
from surascript.engine.suragl.model_loader import (
    ANIMATION_EXTENSIONS,
    TEXTURE_EXTENSIONS,
    AnimatedModel3D,
    Model3D,
    load_model,
)


def inspect_supported_3d_formats() -> Dict[str, Any]:
    """
    Source-verified inventory of 3D mesh, material, texture, and animation formats
    supported natively by `surascript.engine.suragl.model_loader` and `ModelImporterValidator`.
    """
    return {
        "mesh_loaders": [".obj", ".mtl", ".gltf", ".glb", ".s3d", ".blend", ".vrm", ".fbx"],
        "blender_bridge_exports": [".glb", ".fbx", ".obj"],
        "texture_extensions": sorted(TEXTURE_EXTENSIONS),
        "animation_extensions": sorted(ANIMATION_EXTENSIONS),
        "native_pbr_slots": ["diffuse", "normal", "roughness", "metallic", "ao", "emission", "height", "opacity"],
    }


def optimize_model_lods_and_collision(
    model: Model3D,
    collision_out_path: Optional[str] = None,
    ratios: Tuple[float, float, float] = (1.0, 0.5, 0.25),
) -> Dict[str, Any]:
    """
    Runs `MeshOptimizer.batch_submeshes_by_material` + `MeshOptimizer.generate_lods`
    and computes AABB + bounding-sphere collision primitives.
    """
    model.calculate_bounds()
    batched = MeshOptimizer.batch_submeshes_by_material(model.submeshes)
    lod_summary: Dict[str, int] = {"LOD0": 0, "LOD1": 0, "LOD2": 0}
    lod_meshes: Dict[str, List[Any]] = {"LOD0": [], "LOD1": [], "LOD2": []}

    for sm in batched:
        lods = MeshOptimizer.generate_lods(sm, ratios=ratios)
        for lvl, lsm in lods.items():
            lod_meshes[lvl].append(lsm)
            lod_summary[lvl] += lsm.triangle_count

    bmin = model.bounds_min.tolist() if hasattr(model.bounds_min, "tolist") else [0.0, 0.0, 0.0]
    bmax = model.bounds_max.tolist() if hasattr(model.bounds_max, "tolist") else [0.0, 0.0, 0.0]
    center = [(bmin[i] + bmax[i]) * 0.5 for i in range(3)]
    half_ext = [max(0.05, (bmax[i] - bmin[i]) * 0.5) for i in range(3)]
    radius = (half_ext[0] ** 2 + half_ext[1] ** 2 + half_ext[2] ** 2) ** 0.5

    collision_data = {
        "schema": "surascript.collision.v1",
        "model_id": model.model_id,
        "aabb_min": bmin,
        "aabb_max": bmax,
        "center": center,
        "half_extents": half_ext,
        "bounding_sphere_radius": round(float(radius), 4),
    }

    if collision_out_path:
        os.makedirs(os.path.dirname(os.path.abspath(collision_out_path)), exist_ok=True)
        with open(collision_out_path, "w", encoding="utf-8") as f:
            json.dump(collision_data, f, indent=2)

    return {
        "submeshes_original": len(model.submeshes),
        "submeshes_batched": len(batched),
        "lod_triangles": lod_summary,
        "lod_meshes": lod_meshes,
        "collision": collision_data,
    }


def resize_texture_to_pot(texture_path: str, max_size: int = 1024) -> Tuple[int, int]:
    """Ensures a texture is Power-of-Two (POT) sized and <= `max_size` for GPU/Mobile VRAM efficiency."""
    img = Image.open(texture_path)
    w, h = img.size

    def _nearest_pot(val: int) -> int:
        p = 1
        while p < val and p < max_size:
            p <<= 1
        return min(p, max_size)

    nw, nh = max(16, _nearest_pot(w)), max(16, _nearest_pot(h))
    if (nw, nh) != (w, h):
        img = img.resize((nw, nh), Image.Resampling.LANCZOS)
        img.save(texture_path)
    return nw, nh


def verify_model_transfer(model_path: str) -> Dict[str, Any]:
    """
    Tests end-to-end 3D asset transfer into SuraGL:
      - Mesh geometry load (`load_model`)
      - 8-Point Inspection (`ModelImporterValidator`)
      - Material & texture presence check
      - Animation & bone check
      - Collision bounds generation
    """
    validator = ModelImporterValidator()
    validated_model, report = validator.validate_and_import(model_path)
    direct_model = load_model(model_path)
    opt = optimize_model_lods_and_collision(direct_model)

    materials_ok = any(
        sm.material is not None and (len(sm.material.textures) > 0 or sm.material.name != "default_material")
        for sm in direct_model.submeshes
    )
    anim_count = len(getattr(direct_model, "animations", {}))

    return {
        "file_path": os.path.abspath(model_path),
        "validator_valid": report.valid,
        "format": report.format,
        "vertices": direct_model.get_total_vertex_count(),
        "submeshes": len(direct_model.submeshes),
        "materials_transferred": materials_ok,
        "animations_count": anim_count,
        "is_animated": isinstance(direct_model, AnimatedModel3D) or anim_count > 0,
        "collision_half_extents": opt["collision"]["half_extents"],
        "lod_triangles": opt["lod_triangles"],
        "warnings": report.warnings,
        "errors": report.errors,
    }
