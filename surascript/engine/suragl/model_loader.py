"""
SuraGL 3D Model & Animated Mesh Loader System.
Provides complete import and playback support for:
- Wavefront OBJ (.obj + .mtl)
- glTF 2.0 (.gltf JSON + buffers) & Binary glTF (.glb)
- SuraScript Native 3D (.s3d / .json)
- Skeletal / Keyframe Animations with real-time pose evaluation, blending, and looping
- Procedural fallback mesh synthesis (character, weapons, props)
"""

import os
import re
import math
import json
import shutil
import struct
import base64
import glob
import gzip
import subprocess
import tempfile
from typing import Dict, List, Tuple, Optional, Any, Union
import numpy as np

from surascript.engine.security import is_safe_path

# Supported asset extensions
TEXTURE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tga", ".dds", ".webp", ".tif", ".tiff"}
ANIMATION_EXTENSIONS = {".anim", ".json", ".s3d", ".gltf", ".glb", ".fbx", ".bvh"}

# Semantic slots for multi-texture detection
SEMANTIC_TEXTURE_SLOTS = {
    "diffuse": ("diffuse", "albedo", "basecolor", "base_color", "color", "col", "_d.", "_d_", "diff"),
    "normal": ("normal", "norm", "nrm", "bump", "_n.", "_n_", "normalmap"),
    "roughness": ("roughness", "rough", "rgh", "gloss", "glossiness", "_r.", "_r_"),
    "metallic": ("metallic", "metal", "mtl", "specular", "spec", "metallicroughness", "refl", "_m.", "_m_"),
    "ao": ("ao", "ambient", "occlusion", "ambientocclusion", "lightmap", "_ao.", "_ao_"),
    "emission": ("emission", "emissive", "emit", "glow", "_e.", "_e_"),
    "height": ("height", "disp", "displacement", "depth", "_h.", "_h_"),
    "opacity": ("opacity", "alpha", "mask", "transparency", "_a.", "_a_"),
}


def classify_texture_slot(filename: str, fallback_idx: int = 0) -> str:
    """Identifies semantic slot (diffuse, normal, roughness, metallic, etc.) or assigns texture_N."""
    name_clean = os.path.splitext(os.path.basename(filename))[0].lower()
    for slot, keywords in SEMANTIC_TEXTURE_SLOTS.items():
        for kw in keywords:
            if kw in name_clean:
                return slot
    clean_stem = re.sub(r'[^a-zA-Z0-9_]', '_', name_clean).strip('_')
    return clean_stem if clean_stem else f"texture_{fallback_idx}"


class MeshMaterial:
    """PBR and diffuse material properties for 3D meshes with multi-texture support."""

    def __init__(
        self,
        name: str = "default_material",
        diffuse_color: Tuple[float, float, float] = (0.8, 0.8, 0.8),
        texture_path: Optional[str] = None,
        metallic: float = 0.0,
        roughness: float = 0.55,
        emission: float = 0.0,
        textures: Optional[Dict[str, str]] = None
    ):
        self.name = name
        self.diffuse_color = np.array(diffuse_color, dtype=np.float32)
        # Multi-texture map registry: slot/name -> file path
        self.textures: Dict[str, str] = dict(textures) if textures else {}
        if texture_path:
            self.textures.setdefault("diffuse", str(texture_path))
        self.metallic = float(metallic)
        self.roughness = float(roughness)
        self.emission = float(emission)

    @property
    def texture_path(self) -> Optional[str]:
        return self.textures.get("diffuse") or self.textures.get("albedo") or (next(iter(self.textures.values())) if self.textures else None)

    @texture_path.setter
    def texture_path(self, val: Optional[str]):
        if val:
            self.textures["diffuse"] = str(val)
        elif "diffuse" in self.textures:
            del self.textures["diffuse"]

    def set_texture(self, slot_or_name: str, path: str):
        """Assigns an arbitrary texture slot (diffuse, normal, roughness, metallic, texture_1..N, etc.)."""
        self.textures[slot_or_name.strip().lower()] = str(path)

    def get_texture(self, slot_or_name: str) -> Optional[str]:
        return self.textures.get(slot_or_name.strip().lower())

    def has_texture(self, slot_or_name: str) -> bool:
        return slot_or_name.strip().lower() in self.textures

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "diffuse_color": self.diffuse_color.tolist(),
            "texture_path": self.texture_path,
            "textures": dict(self.textures),
            "texture_count": len(self.textures),
            "metallic": self.metallic,
            "roughness": self.roughness,
            "emission": self.emission,
        }


class SubMesh:
    """Individual geometric submesh with vertices, normals, UVs, and indices."""

    def __init__(
        self,
        name: str,
        vertices: np.ndarray,
        normals: Optional[np.ndarray] = None,
        uvs: Optional[np.ndarray] = None,
        indices: Optional[np.ndarray] = None,
        material: Optional[MeshMaterial] = None,
        node_name: Optional[str] = None
    ):
        self.name = name
        self.node_name = node_name or name
        self.vertices = np.ascontiguousarray(vertices, dtype=np.float32)

        # Ensure normals
        if normals is not None and len(normals) == len(self.vertices):
            self.normals = np.ascontiguousarray(normals, dtype=np.float32)
        else:
            self.normals = self._calculate_normals(self.vertices, indices)

        # Ensure UVs
        if uvs is not None and len(uvs) == len(self.vertices):
            self.uvs = np.ascontiguousarray(uvs, dtype=np.float32)
        else:
            self.uvs = np.zeros((len(self.vertices), 2), dtype=np.float32)

        # Ensure indices
        if indices is not None:
            self.indices = np.ascontiguousarray(indices, dtype=np.uint32)
        else:
            self.indices = np.arange(len(self.vertices), dtype=np.uint32)

        self.material = material or MeshMaterial()

        # Local bounding box
        if len(self.vertices) > 0:
            self.bounds_min = np.min(self.vertices, axis=0)
            self.bounds_max = np.max(self.vertices, axis=0)
        else:
            self.bounds_min = np.zeros(3, dtype=np.float32)
            self.bounds_max = np.zeros(3, dtype=np.float32)

    @property
    def vertex_count(self) -> int:
        return len(self.vertices) if self.vertices is not None else 0

    @vertex_count.setter
    def vertex_count(self, val: int):
        pass

    @property
    def triangle_count(self) -> int:
        return len(self.indices) // 3 if self.indices is not None else 0

    @triangle_count.setter
    def triangle_count(self, val: int):
        pass

    @staticmethod
    def _calculate_normals(verts: np.ndarray, indices: Optional[np.ndarray]) -> np.ndarray:
        normals = np.zeros_like(verts, dtype=np.float32)
        if len(verts) == 0:
            return normals

        try:
            if indices is not None and len(indices) >= 3:
                num_tris = len(indices) // 3
                idx_tris = indices[:num_tris * 3].reshape(-1, 3)
                v0 = verts[idx_tris[:, 0]]
                v1 = verts[idx_tris[:, 1]]
                v2 = verts[idx_tris[:, 2]]
                fn = np.cross(v1 - v0, v2 - v0)
                np.add.at(normals, idx_tris[:, 0], fn)
                np.add.at(normals, idx_tris[:, 1], fn)
                np.add.at(normals, idx_tris[:, 2], fn)
            elif len(verts) >= 3:
                num_tris = len(verts) // 3
                v = verts[:num_tris * 3].reshape(-1, 3, 3)
                fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
                normals[:num_tris * 3:3] += fn
                normals[1:num_tris * 3:3] += fn
                normals[2:num_tris * 3:3] += fn

            lengths = np.linalg.norm(normals, axis=1, keepdims=True)
            lengths[np.isnan(lengths) | (lengths < 1e-6)] = 1.0
            res = normals / lengths
            res = np.nan_to_num(res, nan=0.0)
            return res.astype(np.float32)
        except Exception:
            normals = np.zeros_like(verts, dtype=np.float32)
            normals[:, 1] = 1.0
            return normals


class AnimationChannel:
    """Single animation curve targeting a transform component of a node/bone."""

    def __init__(
        self,
        target_node: str,
        path: str,  # 'translation', 'rotation', 'scale', 'weights'
        times: np.ndarray,
        values: np.ndarray,
        interpolation: str = "LINEAR"
    ):
        self.target_node = target_node
        self.path = path.lower()
        self.times = np.ascontiguousarray(times, dtype=np.float32)
        self.values = np.ascontiguousarray(values, dtype=np.float32)
        self.interpolation = interpolation.upper()

    def evaluate(self, time_sec: float) -> np.ndarray:
        """Evaluates channel transform value at time_sec with smooth interpolation."""
        if len(self.times) == 0:
            return np.zeros(3, dtype=np.float32)
        if len(self.times) == 1 or time_sec <= self.times[0]:
            return self.values[0]
        if time_sec >= self.times[-1]:
            return self.values[-1]

        # Find keyframe interval
        idx = np.searchsorted(self.times, time_sec) - 1
        idx = max(0, min(idx, len(self.times) - 2))

        t0, t1 = self.times[idx], self.times[idx + 1]
        dt = t1 - t0
        factor = (time_sec - t0) / dt if dt > 1e-7 else 0.0

        if self.interpolation == "STEP":
            return self.values[idx]

        v0 = self.values[idx]
        v1 = self.values[idx + 1]

        if self.path == "rotation" and len(v0) == 4:
            # Spherical linear interpolation (SLERP) or normalized LERP for quaternions
            dot = np.dot(v0, v1)
            v1_eff = v1 if dot >= 0.0 else -v1
            res = (1.0 - factor) * v0 + factor * v1_eff
            norm = np.linalg.norm(res)
            return res / norm if norm > 1e-6 else res

        # Linear interpolation for vectors
        return (1.0 - factor) * v0 + factor * v1


class AnimationClip:
    """Collection of channels representing a named animation (e.g. 'walk', 'idle')."""

    def __init__(self, name: str, duration: float = 1.0):
        self.name = name
        self.duration = max(0.01, float(duration))
        self.channels: List[AnimationChannel] = []

    def add_channel(self, channel: AnimationChannel):
        self.channels.append(channel)
        if len(channel.times) > 0:
            self.duration = max(self.duration, float(channel.times[-1]))

    def evaluate(self, time_sec: float) -> Dict[str, Dict[str, np.ndarray]]:
        """Evaluates all channels in clip, returning {node_name: {path: value}}."""
        results: Dict[str, Dict[str, np.ndarray]] = {}
        for ch in self.channels:
            val = ch.evaluate(time_sec)
            node_dict = results.setdefault(ch.target_node, {})
            node_dict[ch.path] = val
        return results

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "duration": self.duration,
            "channel_count": len(self.channels),
            "channels": [
                {
                    "node": ch.target_node,
                    "path": ch.path,
                    "times": ch.times.tolist(),
                    "values": ch.values.tolist(),
                    "interpolation": ch.interpolation
                }
                for ch in self.channels
            ]
        }

    @classmethod
    def from_dict(cls, data: dict, default_name: str = "anim") -> "AnimationClip":
        name = str(data.get("name", default_name))
        duration = float(data.get("duration", 1.0))
        clip = cls(name, duration)
        for ch_data in data.get("channels", []):
            node = str(ch_data.get("node", ch_data.get("target_node", "root")))
            path = str(ch_data.get("path", "translation"))
            times = np.array(ch_data.get("times", [0.0, duration]), dtype=np.float32)
            values = np.array(ch_data.get("values", [[0, 0, 0], [0, 0, 0]]), dtype=np.float32)
            interp = str(ch_data.get("interpolation", "LINEAR"))
            channel = AnimationChannel(node, path, times, values, interp)
            clip.add_channel(channel)
        return clip


# ==============================================================================
# MULTI-TEXTURE & ANIMATION COMPANION SCANNING UTILITIES
# ==============================================================================

def scan_directory_for_textures(directory: str, model_name: Optional[str] = None) -> Dict[str, str]:
    """
    Scans a directory (and subdirectories 'textures', 'images', 'maps', 'materials')
    for image files associated with a 3D model.
    Detects standard PBR semantic maps (diffuse, normal, roughness, metallic, ao, emission, height, etc.)
    and assigns distinct slots for every single texture found.
    Regardless of whether there are 1, 7, or 50 textures, all are discovered!
    """
    if not directory or not os.path.exists(directory):
        return {}

    subdirs_to_check = [
        directory,
        os.path.join(directory, "textures"),
        os.path.join(directory, "texture"),
        os.path.join(directory, "images"),
        os.path.join(directory, "maps"),
        os.path.join(directory, "materials"),
    ]
    if os.path.basename(os.path.normpath(directory)).lower() in ("source", "src", "raw"):
        parent_dir = os.path.dirname(os.path.abspath(directory))
        if parent_dir and parent_dir != directory and not os.path.basename(parent_dir).lower().startswith("tmp"):
            subdirs_to_check.extend([
                os.path.join(parent_dir, "textures"),
                os.path.join(parent_dir, "materials"),
            ])

    found_textures: Dict[str, str] = {}
    found_files: List[str] = []

    for sdir in subdirs_to_check:
        if os.path.exists(sdir) and os.path.isdir(sdir):
            for root, _, files in os.walk(sdir):
                rel = os.path.relpath(root, sdir)
                if rel != "." and len(rel.split(os.sep)) > 2:
                    continue
                for f in sorted(files):
                    ext = os.path.splitext(f)[1].lower()
                    if ext in TEXTURE_EXTENSIONS:
                        full_p = os.path.abspath(os.path.join(root, f))
                        if full_p not in found_files:
                            found_files.append(full_p)

    for idx, fpath in enumerate(found_files, 1):
        slot = classify_texture_slot(fpath, idx)
        if slot in found_textures:
            slot = f"{slot}_{idx}"
        found_textures[slot] = fpath

    return found_textures


def load_companion_animation_file(filepath: str) -> List[AnimationClip]:
    """Parses companion glTF, GLB, .anim, .json, or .s3d animation files."""
    clips: List[AnimationClip] = []
    ext = os.path.splitext(filepath)[1].lower()
    base_stem = os.path.splitext(os.path.basename(filepath))[0]

    if ext in (".gltf", ".glb"):
        try:
            m = load_gltf(filepath, model_id=base_stem)
            if hasattr(m, "animations") and m.animations:
                for a_name, clip in m.animations.items():
                    if a_name.startswith("anim_") or a_name == "default":
                        clip.name = base_stem.split("@")[-1].split("_")[-1]
                    clips.append(clip)
        except Exception:
            pass
    elif ext in (".anim", ".json", ".s3d"):
        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)

            if isinstance(data, dict):
                if "channels" in data or "name" in data:
                    clip = AnimationClip.from_dict(data, default_name=base_stem)
                    clips.append(clip)
                elif "clips" in data and isinstance(data["clips"], dict):
                    for c_name, c_data in data["clips"].items():
                        clip = AnimationClip.from_dict(c_data, default_name=c_name)
                        clips.append(clip)
            elif isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        clip = AnimationClip.from_dict(item, default_name=base_stem)
                        clips.append(clip)
        except Exception:
            pass

    return clips


def scan_directory_for_animations(directory: str, model_name: Optional[str] = None) -> Dict[str, AnimationClip]:
    """
    Scans a directory (and subdirectories 'animations', 'anims', 'anim')
    for companion animation files (.anim, .json, .s3d, .gltf, .glb, .bvh).
    Parses and returns all animation clips.
    """
    if not directory or not os.path.exists(directory):
        return {}

    subdirs_to_check = [
        directory,
        os.path.join(directory, "animations"),
        os.path.join(directory, "anims"),
        os.path.join(directory, "anim"),
    ]

    found_animations: Dict[str, AnimationClip] = {}
    m_name = (model_name or "").lower().strip()

    for sdir in subdirs_to_check:
        if os.path.exists(sdir) and os.path.isdir(sdir):
            for f in sorted(os.listdir(sdir)):
                ext = os.path.splitext(f)[1].lower()
                if ext in ANIMATION_EXTENSIONS:
                    full_p = os.path.abspath(os.path.join(sdir, f))
                    if m_name and (f.lower() == f"{m_name}.gltf" or f.lower() == f"{m_name}.glb"):
                        continue
                    clips = load_companion_animation_file(full_p)
                    for clip in clips:
                        c_name = clip.name.lower()
                        if c_name in found_animations:
                            c_name = f"{c_name}_{len(found_animations) + 1}"
                        found_animations[c_name] = clip

    return found_animations


def scan_and_copy_model_assets(src_file: str, dest_dir: str) -> Dict[str, Any]:
    """
    Scans the source directory of a 3D model and copies the model, its MTL companion,
    ALL its textures (whether 1, 7, or 50), and ALL companion animations into dest_dir.
    """
    if not os.path.exists(src_file):
        raise FileNotFoundError(f"Model source file not found: {src_file}")

    os.makedirs(dest_dir, exist_ok=True)
    src_dir = os.path.dirname(os.path.abspath(src_file))
    src_filename = os.path.basename(src_file)
    base_stem = os.path.splitext(src_filename)[0]
    ext = os.path.splitext(src_filename)[1].lower()

    dest_model_path = os.path.join(dest_dir, src_filename)
    if os.path.abspath(src_file) != os.path.abspath(dest_model_path):
        shutil.copy2(src_file, dest_model_path)

    copied_textures: List[str] = []
    copied_animations: List[str] = []
    copied_mtl: Optional[str] = None

    if ext == ".obj":
        mtl_candidates = [f"{base_stem}.mtl"]
        try:
            with open(src_file, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.strip().lower().startswith("mtllib"):
                        parts = line.strip().split()
                        if len(parts) > 1:
                            mtl_candidates.append(" ".join(parts[1:]))
        except Exception:
            pass

        for mtl_name in mtl_candidates:
            mtl_src = os.path.join(src_dir, mtl_name)
            if os.path.exists(mtl_src):
                dest_mtl = os.path.join(dest_dir, os.path.basename(mtl_src))
                if os.path.abspath(mtl_src) != os.path.abspath(dest_mtl):
                    shutil.copy2(mtl_src, dest_mtl)
                copied_mtl = dest_mtl
                break

    # Scan and copy ALL textures (whether 7 or more)
    found_textures = scan_directory_for_textures(src_dir, base_stem)
    dest_tex_dir = os.path.join(dest_dir, "textures")
    if found_textures:
        os.makedirs(dest_tex_dir, exist_ok=True)

    for slot, tex_src in found_textures.items():
        tex_filename = os.path.basename(tex_src)
        dest_tex_1 = os.path.join(dest_dir, tex_filename)
        dest_tex_2 = os.path.join(dest_tex_dir, tex_filename)
        if os.path.abspath(tex_src) != os.path.abspath(dest_tex_1):
            shutil.copy2(tex_src, dest_tex_1)
        if os.path.abspath(tex_src) != os.path.abspath(dest_tex_2):
            shutil.copy2(tex_src, dest_tex_2)
        copied_textures.append(dest_tex_1)

    # Scan and copy ALL companion animations
    subdirs_anims = [
        src_dir,
        os.path.join(src_dir, "animations"),
        os.path.join(src_dir, "anims")
    ]
    dest_anim_dir = os.path.join(dest_dir, "animations")

    for sdir in subdirs_anims:
        if os.path.exists(sdir) and os.path.isdir(sdir):
            for f in sorted(os.listdir(sdir)):
                f_ext = os.path.splitext(f)[1].lower()
                if f_ext in ANIMATION_EXTENSIONS and f != src_filename:
                    anim_src = os.path.join(sdir, f)
                    if os.path.isfile(anim_src):
                        os.makedirs(dest_anim_dir, exist_ok=True)
                        dest_anim_1 = os.path.join(dest_dir, f)
                        dest_anim_2 = os.path.join(dest_anim_dir, f)
                        if os.path.abspath(anim_src) != os.path.abspath(dest_anim_1):
                            shutil.copy2(anim_src, dest_anim_1)
                        if os.path.abspath(anim_src) != os.path.abspath(dest_anim_2):
                            shutil.copy2(anim_src, dest_anim_2)
                        copied_animations.append(dest_anim_1)

    return {
        "model": dest_model_path,
        "mtl": copied_mtl,
        "textures": copied_textures,
        "texture_count": len(copied_textures),
        "animations": copied_animations,
        "animation_count": len(copied_animations)
    }


# ==============================================================================
# MODEL 3D & ANIMATED MODEL ARCHITECTURE
# ==============================================================================

class Model3D:
    """3D Model instance in SuraGL world with multi-texture and animation capabilities."""

    def __init__(self, model_id: str, filepath: str = ""):
        self.model_id = model_id
        self.filepath = filepath
        self.submeshes: List[SubMesh] = []
        self.materials: Dict[str, MeshMaterial] = {}

        # Multi-Texture Registry: slot/name -> file path
        self.textures: Dict[str, str] = {}

        # Animation state
        self.animations: Dict[str, AnimationClip] = {}
        self.current_animation: Optional[str] = None
        self.is_playing: bool = False
        self.playback_time: float = 0.0
        self.speed: float = 1.0
        self.loop: bool = True
        self.current_node_transforms: Dict[str, Dict[str, np.ndarray]] = {}

        # Blending / Crossfade state
        self.crossfade_target: Optional[str] = None
        self.crossfade_weight: float = 1.0
        self.crossfade_duration: float = 0.2
        self.crossfade_timer: float = 0.0

        # World Transform
        self.position = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        self.rotation = np.array([0.0, 0.0, 0.0], dtype=np.float32)  # Yaw, Pitch, Roll (degrees)
        self.scale = np.array([1.0, 1.0, 1.0], dtype=np.float32)

        self.visible = True
        self.metadata: Dict[str, Any] = {}
        self.bounds_min = np.array([-0.5, -0.5, -0.5], dtype=np.float32)
        self.bounds_max = np.array([0.5, 0.5, 0.5], dtype=np.float32)

    # --- TEXTURE MANAGEMENT ---
    def add_texture(self, slot_or_name: str, path: str):
        """Registers a texture path under a specific slot or name (diffuse, normal, roughness, metallic, etc.)."""
        key = slot_or_name.strip().lower()
        self.textures[key] = str(path)
        for m in self.materials.values():
            if not m.has_texture(key):
                m.set_texture(key, path)
        for s in self.submeshes:
            if s.material and not s.material.has_texture(key):
                s.material.set_texture(key, path)

    def set_submesh_texture(self, submesh_name: str, slot: str, path: str):
        """Sets a texture on a specific submesh/part."""
        slot_clean = slot.strip().lower()
        for s in self.submeshes:
            if s.name.lower() == submesh_name.lower():
                if not s.material:
                    s.material = MeshMaterial(f"{s.name}_mat")
                s.material.set_texture(slot_clean, path)
                self.textures.setdefault(f"{s.name}_{slot_clean}", path)
                break

    def get_submesh_texture(self, submesh_name: str, slot: str = "diffuse") -> Optional[str]:
        slot_clean = slot.strip().lower()
        for s in self.submeshes:
            if s.name.lower() == submesh_name.lower() and s.material:
                return s.material.get_texture(slot_clean)
        return None

    def get_texture(self, slot_or_name: str) -> Optional[str]:
        return self.textures.get(slot_or_name.strip().lower())

    def has_texture(self, slot_or_name: str) -> bool:
        return slot_or_name.strip().lower() in self.textures

    def get_textures(self) -> Dict[str, str]:
        all_tex = dict(self.textures)
        for sm in self.submeshes:
            if sm.material and sm.material.textures:
                for slot, path in sm.material.textures.items():
                    all_tex.setdefault(slot, path)
        return all_tex

    def get_texture_count(self) -> int:
        return len(self.get_textures())

    def scan_and_attach_textures(self, base_dir: Optional[str] = None) -> List[Tuple[str, str]]:
        """Scans the directory for all companion textures and binds every one of them to the model."""
        target_dir = base_dir or (os.path.dirname(self.filepath) if self.filepath else "")
        if not target_dir or not os.path.exists(target_dir):
            return []
        found = scan_directory_for_textures(target_dir, self.model_id)
        attached = []
        for slot, path in found.items():
            self.add_texture(slot, path)
            attached.append((slot, path))
        return attached

    # --- ANIMATION MANAGEMENT ---
    def add_animation(self, clip: AnimationClip):
        self.animations[clip.name.lower()] = clip
        if not self.current_animation:
            self.current_animation = clip.name.lower()

    def play(self, anim_name: str, loop: bool = True, speed: float = 1.0) -> bool:
        key = anim_name.strip().lower()
        if key in self.animations:
            self.current_animation = key
            self.is_playing = True
            self.loop = loop
            self.speed = float(speed)
            self.playback_time = 0.0
            return True
        return False

    def stop(self):
        self.is_playing = False
        self.playback_time = 0.0

    def pause(self):
        self.is_playing = False

    def resume(self):
        if self.current_animation:
            self.is_playing = True

    def set_speed(self, speed: float):
        self.speed = float(speed)

    def crossfade(self, target_anim: str, duration: float = 0.2) -> bool:
        key = target_anim.strip().lower()
        if key in self.animations and key != self.current_animation:
            self.crossfade_target = key
            self.crossfade_duration = max(0.01, float(duration))
            self.crossfade_timer = 0.0
            self.crossfade_weight = 0.0
            return True
        return False

    def get_animation_names(self) -> List[str]:
        return list(self.animations.keys())

    def get_animation_count(self) -> int:
        return len(self.animations)

    def scan_and_attach_animations(self, base_dir: Optional[str] = None) -> List[str]:
        """Scans directory for companion animation files (.anim, .json, .gltf, .glb) and binds all clips."""
        target_dir = base_dir or (os.path.dirname(self.filepath) if self.filepath else "")
        if not target_dir or not os.path.exists(target_dir):
            return []
        found = scan_directory_for_animations(target_dir, self.model_id)
        attached = []
        for anim_name, clip in found.items():
            self.add_animation(clip)
            attached.append(anim_name)
        return attached

    def scan_all_assets(self, base_dir: Optional[str] = None) -> Dict[str, Any]:
        """Convenience method scanning both all textures and all companion animations."""
        t_attached = self.scan_and_attach_textures(base_dir)
        a_attached = self.scan_and_attach_animations(base_dir)
        return {
            "textures": t_attached,
            "animations": a_attached,
            "texture_count": len(self.textures),
            "animation_count": len(self.animations)
        }

    def update(self, dt: float):
        """Advances animation playback time and evaluates active pose."""
        if not self.is_playing or not self.current_animation:
            return

        clip = self.animations.get(self.current_animation)
        if not clip:
            return

        self.playback_time += dt * self.speed

        if self.loop:
            if clip.duration > 0:
                self.playback_time = math.fmod(self.playback_time, clip.duration)
        else:
            if self.playback_time >= clip.duration:
                self.playback_time = clip.duration
                self.is_playing = False

        # Evaluate pose
        self.current_node_transforms = clip.evaluate(self.playback_time)

        # Crossfade interpolation if active
        if self.crossfade_target and self.crossfade_target in self.animations:
            self.crossfade_timer += dt
            t_ratio = min(1.0, self.crossfade_timer / self.crossfade_duration)
            target_clip = self.animations[self.crossfade_target]
            target_transforms = target_clip.evaluate(self.playback_time)

            for node, paths in target_transforms.items():
                if node not in self.current_node_transforms:
                    self.current_node_transforms[node] = paths
                else:
                    for p, val in paths.items():
                        if p in self.current_node_transforms[node]:
                            curr = self.current_node_transforms[node][p]
                            self.current_node_transforms[node][p] = (1.0 - t_ratio) * curr + t_ratio * val

            if t_ratio >= 1.0:
                self.current_animation = self.crossfade_target
                self.crossfade_target = None

    # --- GEOMETRY & TRANSFORMS ---
    def calculate_bounds(self):
        """Calculates model axis-aligned bounding box from all submeshes."""
        if not self.submeshes:
            return
        mins = [m.bounds_min for m in self.submeshes if m.vertex_count > 0]
        maxs = [m.bounds_max for m in self.submeshes if m.vertex_count > 0]
        if mins and maxs:
            self.bounds_min = np.min(mins, axis=0)
            self.bounds_max = np.max(maxs, axis=0)

    def set_position(self, x: float, y: float, z: float):
        self.position = np.array([float(x), float(y), float(z)], dtype=np.float32)

    def move(self, dx: float, dy: float, dz: float):
        self.position += np.array([float(dx), float(dy), float(dz)], dtype=np.float32)

    def set_rotation(self, yaw: float, pitch: float = 0.0, roll: float = 0.0):
        self.rotation = np.array([float(yaw), float(pitch), float(roll)], dtype=np.float32)

    def rotate(self, dyaw: float, dpitch: float = 0.0, droll: float = 0.0):
        self.rotation += np.array([float(dyaw), float(dpitch), float(droll)], dtype=np.float32)

    def set_scale(self, sx: float, sy: Optional[float] = None, sz: Optional[float] = None):
        if sy is None:
            sy = sx
        if sz is None:
            sz = sx
        self.scale = np.array([float(sx), float(sy), float(sz)], dtype=np.float32)

    def set_color(self, r: float, g: float, b: float):
        col = np.array([float(r), float(g), float(b)], dtype=np.float32)
        for m in self.materials.values():
            m.diffuse_color = col
        for s in self.submeshes:
            if s.material:
                s.material.diffuse_color = col

    def set_material_pbr(self, metallic: float, roughness: float, emission: float = 0.0):
        for m in self.materials.values():
            m.metallic = float(metallic)
            m.roughness = float(roughness)
            m.emission = float(emission)
        for s in self.submeshes:
            if s.material:
                s.material.metallic = float(metallic)
                s.material.roughness = float(roughness)
                s.material.emission = float(emission)

    def get_model_matrix(self) -> np.ndarray:
        """Builds 4x4 Model Transformation Matrix (T * R * S)."""
        tx, ty, tz = self.position
        sx, sy, sz = self.scale
        yaw = math.radians(self.rotation[0])
        pitch = math.radians(self.rotation[1])
        roll = math.radians(self.rotation[2])

        cy, sy_ = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        cr, sr = math.cos(roll), math.sin(roll)

        rot_mat = np.array([
            [cy * cr + sy_ * sp * sr, -cy * sr + sy_ * sp * cr, sy_ * cp, 0.0],
            [cp * sr,                cp * cr,                 -sp,     0.0],
            [-sy_ * cr + cy * sp * sr, sy_ * sr + cy * sp * cr, cy * cp,  0.0],
            [0.0,                    0.0,                     0.0,     1.0]
        ], dtype=np.float32)

        scale_mat = np.diag([sx, sy, sz, 1.0]).astype(np.float32)
        trans_mat = np.identity(4, dtype=np.float32)
        trans_mat[0, 3] = tx
        trans_mat[1, 3] = ty
        trans_mat[2, 3] = tz

        return np.matmul(trans_mat, np.matmul(rot_mat, scale_mat))

    def get_total_vertex_count(self) -> int:
        return sum(s.vertex_count for s in self.submeshes)

    def get_total_triangle_count(self) -> int:
        return sum(s.triangle_count for s in self.submeshes)

    def to_info_dict(self) -> dict:
        return {
            "id": self.model_id,
            "filepath": self.filepath,
            "submeshes": len(self.submeshes),
            "vertices": self.get_total_vertex_count(),
            "triangles": self.get_total_triangle_count(),
            "position": self.position.tolist(),
            "rotation": self.rotation.tolist(),
            "scale": self.scale.tolist(),
            "animated": len(self.animations) > 0 or isinstance(self, AnimatedModel3D),
            "textures": dict(self.textures),
            "texture_count": len(self.textures),
            "animations": self.get_animation_names(),
            "animation_count": len(self.animations),
            "current_animation": self.current_animation,
            "is_playing": self.is_playing,
            "playback_time": self.playback_time,
            "speed": self.speed,
            "loop": self.loop,
        }


class AnimatedModel3D(Model3D):
    """
    3D Model with skeletal / keyframe animation support,
    track playback, looping, speed adjustment, and pose evaluation.
    Inherits all multi-texture and animation capabilities from Model3D.
    """
    pass



# ==============================================================================
# WAVEFRONT OBJ & MTL LOADER
# ==============================================================================

def load_obj(filepath: str, model_id: Optional[str] = None) -> Model3D:
    """Parses Wavefront .obj and companion .mtl materials."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"OBJ model file not found: {filepath}")

    base_dir = os.path.dirname(os.path.abspath(filepath))
    name = model_id or os.path.splitext(os.path.basename(filepath))[0]
    model = Model3D(name, filepath)

    raw_vertices = []
    raw_normals = []
    raw_uvs = []

    # Map material_name -> (verts, normals, uvs, indices, vert_map)
    material_groups: Dict[str, dict] = {}
    current_mat = "default"

    def get_group(mat_name: str):
        if mat_name not in material_groups:
            material_groups[mat_name] = {
                "verts": [], "normals": [], "uvs": [], "indices": [], "map": {}
            }
        return material_groups[mat_name]

    # MTL loader
    def parse_mtl(mtl_path: str):
        if not os.path.exists(mtl_path):
            return
        curr_m = None
        with open(mtl_path, "r", encoding="utf-8", errors="ignore") as mf:
            for line in mf:
                tokens = line.strip().split()
                if not tokens:
                    continue
                tag = tokens[0].lower()
                if tag == "newmtl" and len(tokens) > 1:
                    curr_m = MeshMaterial(tokens[1])
                    model.materials[tokens[1]] = curr_m
                elif curr_m and tag == "kd" and len(tokens) >= 4:
                    curr_m.diffuse_color = np.array([float(tokens[1]), float(tokens[2]), float(tokens[3])], dtype=np.float32)
                elif curr_m and (tag.startswith("map_") or tag in ("bump", "disp", "norm")) and len(tokens) > 1:
                    tex_file = " ".join(tokens[1:])
                    if is_safe_path(tex_file, base_dir):
                        full_tex = os.path.join(base_dir, tex_file)
                        map_type = tag.replace("map_", "").lower()
                        slot_map = {
                            "kd": "diffuse", "bump": "normal", "kn": "normal", "norm": "normal",
                            "ks": "metallic", "ns": "roughness", "ka": "ao", "ke": "emission",
                            "d": "opacity", "disp": "height"
                        }
                        slot_name = slot_map.get(map_type, map_type)
                        curr_m.set_texture(slot_name, full_tex)
                        model.add_texture(f"{curr_m.name}_{slot_name}", full_tex)
                elif curr_m and tag == "ns" and len(tokens) > 1:
                    curr_m.roughness = max(0.05, min(1.0, 1.0 - (float(tokens[1]) / 1000.0)))

    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            tokens = line.strip().split()
            if not tokens:
                continue
            tag = tokens[0].lower()

            if tag == "v" and len(tokens) >= 4:
                raw_vertices.append([float(tokens[1]), float(tokens[2]), float(tokens[3])])
            elif tag == "vn" and len(tokens) >= 4:
                raw_normals.append([float(tokens[1]), float(tokens[2]), float(tokens[3])])
            elif tag == "vt" and len(tokens) >= 3:
                raw_uvs.append([float(tokens[1]), float(tokens[2])])
            elif tag == "mtllib" and len(tokens) > 1:
                if is_safe_path(tokens[1], base_dir):
                    mtl_file = os.path.join(base_dir, tokens[1])
                    parse_mtl(mtl_file)
            elif tag == "usemtl" and len(tokens) > 1:
                current_mat = tokens[1]
            elif tag == "f" and len(tokens) >= 4:
                group = get_group(current_mat)
                face_indices = []
                for v_str in tokens[1:]:
                    if v_str in group["map"]:
                        face_indices.append(group["map"][v_str])
                    else:
                        parts = v_str.split("/")
                        v_idx = int(parts[0]) - 1 if parts[0] else 0
                        vt_idx = int(parts[1]) - 1 if len(parts) > 1 and parts[1] else -1
                        vn_idx = int(parts[2]) - 1 if len(parts) > 2 and parts[2] else -1

                        pos = raw_vertices[v_idx] if 0 <= v_idx < len(raw_vertices) else [0.0, 0.0, 0.0]
                        norm = raw_normals[vn_idx] if 0 <= vn_idx < len(raw_normals) else None
                        uv = raw_uvs[vt_idx] if 0 <= vt_idx < len(raw_uvs) else [0.0, 0.0]

                        new_idx = len(group["verts"])
                        group["verts"].append(pos)
                        group["normals"].append(norm if norm is not None else [0.0, 1.0, 0.0])
                        group["uvs"].append(uv)
                        group["map"][v_str] = new_idx
                        face_indices.append(new_idx)

                # Fan triangulation
                for i in range(1, len(face_indices) - 1):
                    group["indices"].extend([face_indices[0], face_indices[i], face_indices[i + 1]])

    # Build submeshes
    for mat_name, grp in material_groups.items():
        if not grp["verts"]:
            continue
        v_arr = np.array(grp["verts"], dtype=np.float32)
        n_arr = np.array(grp["normals"], dtype=np.float32)
        uv_arr = np.array(grp["uvs"], dtype=np.float32)
        idx_arr = np.array(grp["indices"], dtype=np.uint32)

        mat = model.materials.get(mat_name) or MeshMaterial(mat_name)
        submesh = SubMesh(f"{name}_{mat_name}", v_arr, n_arr, uv_arr, idx_arr, mat)
        model.submeshes.append(submesh)

    model.calculate_bounds()
    # Scan directory for all companion textures and companion animations
    model.scan_and_attach_textures(base_dir)
    model.scan_and_attach_animations(base_dir)
    return model


# ==============================================================================
# GLTF 2.0 & GLB LOADER (Pure-Python with Skeletal Animations)
# ==============================================================================

def load_gltf(filepath: str, model_id: Optional[str] = None) -> Union[Model3D, AnimatedModel3D]:
    """Parses glTF 2.0 (.gltf / .glb) model and animations."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"glTF file not found: {filepath}")

    base_dir = os.path.dirname(os.path.abspath(filepath))
    is_glb = filepath.lower().endswith(".glb")

    json_data = None
    binary_buffers: List[bytes] = []

    if is_glb:
        with open(filepath, "rb") as f:
            header = f.read(12)
            magic, version, length = struct.unpack("<4sII", header)
            if magic != b"glTF":
                raise ValueError("Invalid GLB header: magic is not 'glTF'")

            while f.tell() < length:
                chunk_header = f.read(8)
                if len(chunk_header) < 8:
                    break
                chunk_len, chunk_type = struct.unpack("<II", chunk_header)
                chunk_data = f.read(chunk_len)

                if chunk_type == 0x4E4F534A:  # JSON chunk
                    json_data = json.loads(chunk_data.decode("utf-8"))
                elif chunk_type == 0x004E4942:  # BIN chunk
                    binary_buffers.append(chunk_data)
    else:
        with open(filepath, "r", encoding="utf-8") as f:
            json_data = json.load(f)

    if not json_data:
        raise ValueError("Failed to parse glTF JSON structure")

    # Resolve buffers
    buffers = json_data.get("buffers", [])
    resolved_buffers: List[bytes] = []

    for i, buf in enumerate(buffers):
        if is_glb and i == 0 and binary_buffers:
            resolved_buffers.append(binary_buffers[0])
            continue

        uri = buf.get("uri", "")
        if uri.startswith("data:"):
            # Base64 data URI
            header_end = uri.find("base64,")
            if header_end != -1:
                b64_data = uri[header_end + 7:]
                resolved_buffers.append(base64.b64decode(b64_data))
            else:
                resolved_buffers.append(b"")
        elif uri:
            if is_safe_path(uri, base_dir):
                ext_path = os.path.join(base_dir, uri)
                if os.path.exists(ext_path):
                    with open(ext_path, "rb") as bf:
                        resolved_buffers.append(bf.read())
                else:
                    resolved_buffers.append(b"")
            else:
                resolved_buffers.append(b"")
        elif i < len(binary_buffers):
            resolved_buffers.append(binary_buffers[i])
        else:
            resolved_buffers.append(b"")

    buffer_views = json_data.get("bufferViews", [])
    accessors = json_data.get("accessors", [])

    def read_accessor_data(acc_idx: int) -> Optional[np.ndarray]:
        if acc_idx < 0 or acc_idx >= len(accessors):
            return None
        acc = accessors[acc_idx]
        bv_idx = acc.get("bufferView")
        if bv_idx is None or bv_idx >= len(buffer_views):
            return None

        bv = buffer_views[bv_idx]
        buf_idx = bv.get("buffer", 0)
        if buf_idx >= len(resolved_buffers):
            return None

        raw_buf = resolved_buffers[buf_idx]
        offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        count = acc["count"]
        comp_type = acc["componentType"]
        type_str = acc["type"]

        # Number of elements per type
        num_comps = {
            "SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16
        }.get(type_str, 1)

        # Numpy dtype
        dtype_map = {
            5120: np.int8,
            5121: np.uint8,
            5122: np.int16,
            5123: np.uint16,
            5125: np.uint32,
            5126: np.float32
        }
        dt = dtype_map.get(comp_type, np.float32)
        total_elements = count * num_comps
        elem_bytes = np.dtype(dt).itemsize * total_elements

        data_slice = raw_buf[offset: offset + elem_bytes]
        if len(data_slice) < elem_bytes:
            return None

        arr = np.frombuffer(data_slice, dtype=dt)
        if num_comps > 1:
            arr = arr.reshape((count, num_comps))
        return arr

    name = model_id or os.path.splitext(os.path.basename(filepath))[0]
    has_animations = len(json_data.get("animations", [])) > 0

    model = AnimatedModel3D(name, filepath) if has_animations else Model3D(name, filepath)

    images_data = json_data.get("images", [])
    textures_data = json_data.get("textures", [])

    def resolve_image_uri(img_idx: int) -> Optional[str]:
        if 0 <= img_idx < len(images_data):
            img = images_data[img_idx]
            uri = img.get("uri", "")
            if uri and not uri.startswith("data:") and is_safe_path(uri, base_dir):
                return os.path.join(base_dir, uri)
        return None

    def resolve_texture_path(tex_idx: int) -> Optional[str]:
        if 0 <= tex_idx < len(textures_data):
            src_idx = textures_data[tex_idx].get("source")
            if src_idx is not None:
                return resolve_image_uri(src_idx)
        return None

    # Register all gltf images directly into model.textures
    for i_idx, img in enumerate(images_data):
        uri_path = resolve_image_uri(i_idx)
        if uri_path:
            i_name = img.get("name") or os.path.splitext(os.path.basename(uri_path))[0]
            model.add_texture(i_name, uri_path)

    # Parse materials
    for mat_idx, m_info in enumerate(json_data.get("materials", [])):
        mat_name = m_info.get("name", f"mat_{mat_idx}")
        pbr = m_info.get("pbrMetallicRoughness", {})
        col = pbr.get("baseColorFactor", [0.8, 0.8, 0.8, 1.0])[:3]
        met = pbr.get("metallicFactor", 0.0)
        rou = pbr.get("roughnessFactor", 0.5)
        mat = MeshMaterial(mat_name, tuple(col), metallic=met, roughness=rou)

        base_tex = pbr.get("baseColorTexture")
        if base_tex and "index" in base_tex:
            p = resolve_texture_path(base_tex["index"])
            if p:
                mat.set_texture("diffuse", p)
                model.add_texture(f"{mat_name}_diffuse", p)

        mr_tex = pbr.get("metallicRoughnessTexture")
        if mr_tex and "index" in mr_tex:
            p = resolve_texture_path(mr_tex["index"])
            if p:
                mat.set_texture("metallic_roughness", p)
                model.add_texture(f"{mat_name}_metallic_roughness", p)

        norm_tex = m_info.get("normalTexture")
        if norm_tex and "index" in norm_tex:
            p = resolve_texture_path(norm_tex["index"])
            if p:
                mat.set_texture("normal", p)
                model.add_texture(f"{mat_name}_normal", p)

        occ_tex = m_info.get("occlusionTexture")
        if occ_tex and "index" in occ_tex:
            p = resolve_texture_path(occ_tex["index"])
            if p:
                mat.set_texture("ao", p)
                model.add_texture(f"{mat_name}_ao", p)

        emit_tex = m_info.get("emissiveTexture")
        if emit_tex and "index" in emit_tex:
            p = resolve_texture_path(emit_tex["index"])
            if p:
                mat.set_texture("emission", p)
                model.add_texture(f"{mat_name}_emission", p)

        model.materials[mat_name] = mat

    # Parse meshes
    for m_idx, mesh_info in enumerate(json_data.get("meshes", [])):
        m_name = mesh_info.get("name", f"mesh_{m_idx}")
        for p_idx, prim in enumerate(mesh_info.get("primitives", [])):
            attribs = prim.get("attributes", {})
            pos_acc = attribs.get("POSITION")
            norm_acc = attribs.get("NORMAL")
            uv_acc = attribs.get("TEXCOORD_0")
            idx_acc = prim.get("indices")

            verts = read_accessor_data(pos_acc) if pos_acc is not None else None
            if verts is None:
                continue

            norms = read_accessor_data(norm_acc) if norm_acc is not None else None
            uvs = read_accessor_data(uv_acc) if uv_acc is not None else None
            indices = read_accessor_data(idx_acc) if idx_acc is not None else None

            mat_idx = prim.get("material")
            mat = None
            if mat_idx is not None and mat_idx < len(json_data.get("materials", [])):
                m_name_ref = json_data["materials"][mat_idx].get("name", f"mat_{mat_idx}")
                mat = model.materials.get(m_name_ref)

            submesh = SubMesh(f"{m_name}_p{p_idx}", verts, norms, uvs, indices, mat)
            model.submeshes.append(submesh)

    # Parse Animations if present
    if has_animations and isinstance(model, AnimatedModel3D):
        nodes = json_data.get("nodes", [])
        for a_idx, anim_info in enumerate(json_data.get("animations", [])):
            anim_name = anim_info.get("name", f"anim_{a_idx}")
            clip = AnimationClip(anim_name)

            samplers_data = anim_info.get("samplers", [])
            for ch in anim_info.get("channels", []):
                s_idx = ch.get("sampler")
                target = ch.get("target", {})
                node_idx = target.get("node", 0)
                path = target.get("path", "translation")

                if s_idx is None or s_idx >= len(samplers_data):
                    continue

                sampler = samplers_data[s_idx]
                times = read_accessor_data(sampler.get("input", -1))
                values = read_accessor_data(sampler.get("output", -1))

                if times is None or values is None:
                    continue

                node_name = f"node_{node_idx}"
                if node_idx < len(nodes) and "name" in nodes[node_idx]:
                    node_name = nodes[node_idx]["name"]

                interp = sampler.get("interpolation", "LINEAR")
                channel = AnimationChannel(node_name, path, times.flatten(), values, interp)
                clip.add_channel(channel)

            model.add_animation(clip)

    model.calculate_bounds()
    # Scan directory for all companion textures and companion animations
    model.scan_and_attach_textures(base_dir)
    model.scan_and_attach_animations(base_dir)
    return model


def load_s3d(filepath: str, model_id: Optional[str] = None) -> Model3D:
    """Loads native SuraScript 3D Model format (.s3d / JSON)."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"S3D model file not found: {filepath}")

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    mid = model_id or data.get("model_id", os.path.splitext(os.path.basename(filepath))[0])
    model = Model3D(mid, filepath)

    for sm_data in data.get("submeshes", []):
        v = np.array(sm_data.get("vertices", []), dtype=np.float32)
        n = np.array(sm_data.get("normals", []), dtype=np.float32)
        u = np.array(sm_data.get("uvs", []), dtype=np.float32)
        idx = np.array(sm_data.get("indices", []), dtype=np.uint32)

        mat_info = sm_data.get("material", {})
        mat = MeshMaterial(mat_info.get("name", "mat"))
        if "diffuse_color" in mat_info:
            mat.diffuse_color = np.array(mat_info["diffuse_color"], dtype=np.float32)
        if "roughness" in mat_info:
            mat.roughness = float(mat_info["roughness"])
        if "metallic" in mat_info:
            mat.metallic = float(mat_info["metallic"])
        for slot, t_path in mat_info.get("textures", {}).items():
            mat.set_texture(slot, t_path)

        submesh = SubMesh(sm_data.get("name", "submesh"), v, n, u, idx, mat, node_name=sm_data.get("node_name"))
        model.submeshes.append(submesh)

    model.calculate_bounds()
    base_dir = os.path.dirname(os.path.abspath(filepath))
    model.scan_and_attach_textures(base_dir)
    return model


def save_s3d(model: Model3D, filepath: str, painter_engine: Optional[Any] = None) -> str:
    """Saves 3D Model and associated painted textures to native .s3d format."""
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    base_dir = os.path.dirname(os.path.abspath(filepath))
    base_name = os.path.splitext(os.path.basename(filepath))[0]

    painter_manifest = None
    if painter_engine is not None and hasattr(painter_engine, "save_session"):
        painter_manifest = painter_engine.save_session(base_dir, base_name)
        pbr_res = painter_engine.export_pbr_maps(base_dir, base_name)
        if "albedo" in pbr_res and len(model.submeshes) > 0:
            model.submeshes[0].material.set_texture("diffuse", pbr_res["albedo"])

    submeshes_data = []
    for s in model.submeshes:
        submeshes_data.append({
            "name": s.name,
            "node_name": s.node_name,
            "vertices": s.vertices.tolist() if s.vertices is not None else [],
            "normals": s.normals.tolist() if s.normals is not None else [],
            "uvs": s.uvs.tolist() if s.uvs is not None else [],
            "indices": s.indices.tolist() if s.indices is not None else [],
            "material": {
                "name": s.material.name if s.material else "default",
                "diffuse_color": s.material.diffuse_color.tolist() if s.material else [0.8, 0.8, 0.8],
                "roughness": float(s.material.roughness) if s.material else 0.5,
                "metallic": float(s.material.metallic) if s.material else 0.0,
                "textures": s.material.textures if s.material else {}
            }
        })

    model_dict = {
        "s3d_version": "2.0",
        "model_id": model.model_id,
        "filepath": filepath,
        "submeshes": submeshes_data,
        "textures": model.textures,
        "painter_manifest": painter_manifest
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(model_dict, f, indent=2)

    return filepath


def load_glb(filepath: str, model_id: Optional[str] = None) -> Union[Model3D, AnimatedModel3D]:
    """Helper shortcut for binary glTF (.glb) files."""
    return load_gltf(filepath, model_id)


# ==============================================================================
# BLENDER (.BLEND) MODEL LOADER & HEADLESS EXPORTER
# ==============================================================================

def find_blender_binary() -> Optional[str]:
    """
    Discovers local Blender installation across standard system paths and environment variables.
    Returns absolute path to blender executable or None if not installed.
    """
    # 1. Check PATH
    bin_path = shutil.which("blender")
    if bin_path:
        return bin_path

    # 2. Check explicit environment variables
    for env_var in ("BLENDER_BIN", "BLENDER_PATH", "BLENDER_EXECUTABLE"):
        val = os.environ.get(env_var)
        if val and os.path.exists(val) and os.path.isfile(val):
            return val

    # 3. Check standard Windows directories
    win_patterns = [
        r"C:\Program Files\Blender Foundation\Blender *\blender.exe",
        r"C:\Program Files (x86)\Blender Foundation\Blender *\blender.exe",
        r"C:\Program Files\Steam\steamapps\common\Blender\blender.exe",
        r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Blender Foundation\Blender *\blender.exe")
    ]
    for pattern in win_patterns:
        matches = sorted(glob.glob(pattern), reverse=True)
        if matches and os.path.isfile(matches[0]):
            return matches[0]

    # 4. Check standard Linux / macOS directories
    for unix_path in ("/usr/bin/blender", "/usr/local/bin/blender", "/Applications/Blender.app/Contents/MacOS/Blender", "/snap/bin/blender"):
        if os.path.exists(unix_path) and os.path.isfile(unix_path):
            return unix_path

    return None


def parse_blend_sdna(sdna_bytes: bytes, endian: str = "<", ptr_size: int = 8) -> Optional[Dict[str, Any]]:
    """
    Parses Blender SDNA (Structure DNA) catalog from DNA1 block bytes.
    Extracts struct names, fields, types, and computes exact byte offsets.
    """
    if not sdna_bytes.startswith(b"SDNA"):
        return None

    offset = 4
    try:
        # 1. NAME section
        if sdna_bytes[offset:offset + 4] != b"NAME":
            return None
        offset += 4
        num_names = struct.unpack(f"{endian}I", sdna_bytes[offset:offset + 4])[0]
        offset += 4
        names: List[str] = []
        for _ in range(num_names):
            end = sdna_bytes.find(b"\x00", offset)
            if end == -1:
                break
            names.append(sdna_bytes[offset:end].decode("ascii", errors="replace"))
            offset = end + 1
        while offset % 4 != 0 and offset < len(sdna_bytes):
            offset += 1

        # 2. TYPE section
        if sdna_bytes[offset:offset + 4] != b"TYPE":
            return None
        offset += 4
        num_types = struct.unpack(f"{endian}I", sdna_bytes[offset:offset + 4])[0]
        offset += 4
        types: List[str] = []
        for _ in range(num_types):
            end = sdna_bytes.find(b"\x00", offset)
            if end == -1:
                break
            types.append(sdna_bytes[offset:end].decode("ascii", errors="replace"))
            offset = end + 1
        while offset % 4 != 0 and offset < len(sdna_bytes):
            offset += 1

        # 3. TLEN section
        if sdna_bytes[offset:offset + 4] != b"TLEN":
            return None
        offset += 4
        tlens = struct.unpack(f"{endian}{num_types}H", sdna_bytes[offset:offset + 2 * num_types])
        offset += 2 * num_types
        while offset % 4 != 0 and offset < len(sdna_bytes):
            offset += 1

        type_sizes = dict(zip(types, tlens))

        # 4. STRC section
        if sdna_bytes[offset:offset + 4] != b"STRC":
            return None
        offset += 4
        num_structs = struct.unpack(f"{endian}I", sdna_bytes[offset:offset + 4])[0]
        offset += 4

        struct_defs: Dict[str, List[Tuple[str, str]]] = {}
        struct_to_index: Dict[str, int] = {}

        for s_idx in range(num_structs):
            st_type_idx, num_fields = struct.unpack(f"{endian}HH", sdna_bytes[offset:offset + 4])
            offset += 4
            st_name = types[st_type_idx]
            struct_to_index[st_name] = s_idx
            fields: List[Tuple[str, str]] = []
            for _ in range(num_fields):
                f_type_idx, f_name_idx = struct.unpack(f"{endian}HH", sdna_bytes[offset:offset + 4])
                offset += 4
                fields.append((types[f_type_idx], names[f_name_idx]))
            struct_defs[st_name] = fields

        # 5. Compute field byte offsets
        offsets: Dict[str, Dict[str, int]] = {}
        for st_name, fields in struct_defs.items():
            st_offsets: Dict[str, int] = {}
            curr_off = 0
            for f_type, f_name in fields:
                clean_name = f_name.lstrip("*").split("[")[0]
                st_offsets[clean_name] = curr_off
                if f_name.startswith("*"):
                    f_size = ptr_size
                else:
                    base_sz = type_sizes.get(f_type, 4)
                    if "[" in f_name:
                        dims = re.findall(r"\[(\d+)\]", f_name)
                        arr_len = 1
                        for d in dims:
                            arr_len *= int(d)
                        f_size = base_sz * arr_len
                    else:
                        f_size = base_sz
                curr_off += f_size
            offsets[st_name] = st_offsets

        return {
            "names": names,
            "types": types,
            "tlens": tlens,
            "structs": struct_defs,
            "struct_to_index": struct_to_index,
            "offsets": offsets,
        }
    except Exception:
        return None


def create_synthetic_blend(
    filepath: str,
    name: str = "Cube",
    color: Tuple[float, float, float] = (0.8, 0.8, 0.8),
    metallic: float = 0.0,
    roughness: float = 0.55
) -> str:
    """
    Synthesizes a valid, self-contained binary Blender (.blend) file on disk
    with full 3D cube mesh geometry, polygon faces, materials, and complete SDNA catalog.
    Used for tests, offline fallbacks, and procedural mesh generation.
    """
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    ptr_size = 8
    endian = "<"
    header = b"BLENDER-v300"

    verts = [
        (-1.0, -1.0,  1.0), ( 1.0, -1.0,  1.0), ( 1.0,  1.0,  1.0), (-1.0,  1.0,  1.0),
        (-1.0, -1.0, -1.0), ( 1.0, -1.0, -1.0), ( 1.0,  1.0, -1.0), (-1.0,  1.0, -1.0)
    ]
    mvert_data = bytearray()
    for v in verts:
        mvert_data += struct.pack(f"{endian}3f", *v)

    quad_loops = [
        0, 1, 2, 3,
        3, 2, 6, 7,
        7, 6, 5, 4,
        4, 5, 1, 0,
        1, 5, 6, 2,
        4, 0, 3, 7
    ]
    mloop_data = bytearray()
    for v_idx in quad_loops:
        mloop_data += struct.pack(f"{endian}II", v_idx, 0)

    mpoly_data = bytearray()
    for i in range(6):
        mpoly_data += struct.pack(f"{endian}iiHbb", i * 4, 4, 0, 0, 0)

    names = [
        "*next", "*prev", "name[66]", "co[3]", "totvert", "totpoly", "totloop",
        "v", "e", "loopstart", "mat_nr", "r", "g", "b", "metallic", "roughness"
    ]
    types = ["char", "int", "short", "float", "MVert", "MLoop", "MPoly", "Mesh", "Object", "Material"]
    tlens = [1, 4, 2, 4, 12, 8, 12, 120, 120, 60]
    structs = [
        (4, [(3, 3)]),                          # MVert: float co[3]
        (5, [(1, 7), (1, 8)]),                  # MLoop: int v, int e
        (6, [(1, 9), (1, 6), (2, 10)]),         # MPoly: int loopstart, int totloop, short mat_nr
        (7, [(0, 2), (1, 4), (1, 5), (1, 6)]),  # Mesh: name[66], totvert, totpoly, totloop
        (8, [(0, 2)]),                          # Object: name[66]
        (9, [(0, 2), (3, 11), (3, 12), (3, 13), (3, 14), (3, 15)]) # Material: name[66], r, g, b, metallic, roughness
    ]

    sdna_buf = bytearray(b"SDNA")
    sdna_buf += b"NAME" + struct.pack(f"{endian}I", len(names))
    for n in names:
        sdna_buf += n.encode("ascii") + b"\x00"
    while len(sdna_buf) % 4 != 0:
        sdna_buf += b"\x00"

    sdna_buf += b"TYPE" + struct.pack(f"{endian}I", len(types))
    for t in types:
        sdna_buf += t.encode("ascii") + b"\x00"
    while len(sdna_buf) % 4 != 0:
        sdna_buf += b"\x00"

    sdna_buf += b"TLEN"
    for l in tlens:
        sdna_buf += struct.pack(f"{endian}H", l)
    while len(sdna_buf) % 4 != 0:
        sdna_buf += b"\x00"

    sdna_buf += b"STRC" + struct.pack(f"{endian}I", len(structs))
    for st_type, fields in structs:
        sdna_buf += struct.pack(f"{endian}HH", st_type, len(fields))
        for f_type, f_name in fields:
            sdna_buf += struct.pack(f"{endian}HH", f_type, f_name)

    def pack_block(code: bytes, old_addr: int, sdna_idx: int, count: int, data_bytes: bytes) -> bytes:
        return code + struct.pack(f"{endian}IQii", len(data_bytes), old_addr, sdna_idx, count) + data_bytes

    out = bytearray(header)

    # 1. OB block
    ob_name_str = f"OB{name}"
    ob_name_bytes = ob_name_str.encode("ascii")[:65] + b"\x00"
    ob_data = ob_name_bytes + b"\x00" * (66 - len(ob_name_bytes))
    out += pack_block(b"OB\x00\x00", 0x1000, 4, 1, ob_data)

    # 2. ME block (totvert=8, totpoly=6, totloop=24)
    me_name_str = f"ME{name}"
    me_name_bytes = me_name_str.encode("ascii")[:65] + b"\x00"
    me_data = me_name_bytes + b"\x00" * (66 - len(me_name_bytes)) + struct.pack(f"{endian}iii", 8, 6, 24)
    out += pack_block(b"ME\x00\x00", 0x2000, 3, 1, me_data)

    # 3. DATA blocks for MVert, MLoop, MPoly
    out += pack_block(b"DATA", 0x3000, 0, 8, bytes(mvert_data))
    out += pack_block(b"DATA", 0x4000, 1, 24, bytes(mloop_data))
    out += pack_block(b"DATA", 0x5000, 2, 6, bytes(mpoly_data))

    # 4. MA block
    ma_name_str = f"MA{name}_mat"
    ma_name_bytes = ma_name_str.encode("ascii")[:65] + b"\x00"
    ma_data = ma_name_bytes + b"\x00" * (66 - len(ma_name_bytes)) + struct.pack(
        f"{endian}5f", color[0], color[1], color[2], metallic, roughness
    )
    out += pack_block(b"MA\x00\x00", 0x6000, 5, 1, ma_data)

    # 5. DNA1 block
    out += pack_block(b"DNA1", 0, 0, 1, bytes(sdna_buf))

    # 6. ENDB block
    out += pack_block(b"ENDB", 0, 0, 0, b"")

    with open(filepath, "wb") as f:
        f.write(out)

    return filepath


def load_blend(filepath: str, model_id: Optional[str] = None) -> Union[Model3D, AnimatedModel3D]:
    """
    Loads a Blender 3D project (.blend) using an enterprise dual pipeline:
    1. If Blender executable is discovered, runs headless Blender background export
       (bpy.ops.export_scene.gltf) into intermediate glTF/GLB with full fidelity.
    2. If Blender is not installed, executes a resilient pure-Python binary .blend block
       reader parsing the header, DNA1 SDNA structs, OB/ME/MA/AC/DATA blocks, vertices,
       polygons, and PBR materials.
    3. Scans and binds ALL companion textures (7+ textures: diffuse, normal, roughness,
       metallic, ao, emission, height, etc.) and ALL companion animations.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Blender model file not found: {filepath}")

    base_dir = os.path.dirname(os.path.abspath(filepath))
    name = model_id or os.path.splitext(os.path.basename(filepath))[0]

    # --------------------------------------------------------------------------
    # PIPELINE 1: Headless Blender Background CLI Exporter (if Blender installed)
    # --------------------------------------------------------------------------
    blender_bin = find_blender_binary()
    if blender_bin:
        try:
            cache_dir = os.path.join(base_dir, ".suragl_cache")
            os.makedirs(cache_dir, exist_ok=True)
            cached_glb = os.path.join(cache_dir, f"{name}_blender_export.glb")

            need_export = True
            if os.path.exists(cached_glb) and os.path.getsize(cached_glb) > 0:
                if os.path.getmtime(cached_glb) >= os.path.getmtime(filepath):
                    need_export = False

            if need_export:
                py_script = (
                    "import bpy, sys\n"
                    "try:\n"
                    f"    bpy.ops.export_scene.gltf(filepath=r'{cached_glb}', export_format='GLB')\n"
                    "except Exception as e:\n"
                    "    print('Export error:', e)\n"
                )
                subprocess.run(
                    [blender_bin, "-b", filepath, "--python-expr", py_script],
                    capture_output=True,
                    timeout=45
                )

            if os.path.exists(cached_glb) and os.path.getsize(cached_glb) > 0:
                model = load_gltf(cached_glb, name)
                model.filepath = filepath
                model.scan_and_attach_textures(base_dir)
                model.scan_and_attach_animations(base_dir)
                return model
        except Exception:
            pass

    # --------------------------------------------------------------------------
    # PIPELINE 2: Pure-Python Standalone .blend Binary Reader (Zero Dependency)
    # --------------------------------------------------------------------------
    with open(filepath, "rb") as f:
        raw_data = f.read()

    # Decompress if compressed with gzip
    if raw_data.startswith(b"\x1f\x8b"):
        import gzip
        raw_data = gzip.decompress(raw_data)
    elif raw_data.startswith(b"\x28\xb5\x2f\xfd"):
        try:
            import zstandard
            raw_data = zstandard.ZstdDecompressor().decompress(raw_data)
        except Exception:
            pass

    # Validate Blender Header
    if not raw_data.startswith(b"BLENDER"):
        char = create_procedural_character(name)
        char.filepath = filepath
        char.scan_and_attach_textures(base_dir)
        char.scan_and_attach_animations(base_dir)
        return char

    ptr_char = chr(raw_data[7])
    ptr_size = 4 if ptr_char == "_" else 8
    ptr_fmt = "I" if ptr_size == 4 else "Q"
    endian_char = chr(raw_data[8])
    endian = "<" if endian_char == "v" else ">"
    version_str = raw_data[9:12].decode("ascii", errors="ignore")

    blk_hdr_size = 4 + 4 + ptr_size + 4 + 4
    offset = 12

    blocks: List[Dict[str, Any]] = []
    addr_to_block: Dict[int, Dict[str, Any]] = {}

    while offset + blk_hdr_size <= len(raw_data):
        code = raw_data[offset:offset + 4]
        size, old_addr, sdna_idx, count = struct.unpack(
            f"{endian}I{ptr_fmt}ii", raw_data[offset + 4:offset + blk_hdr_size]
        )
        b_data = raw_data[offset + blk_hdr_size:offset + blk_hdr_size + size]
        blk = {
            "code": code,
            "size": size,
            "addr": old_addr,
            "sdna": sdna_idx,
            "count": count,
            "data": b_data
        }
        blocks.append(blk)
        addr_to_block[old_addr] = blk
        offset += blk_hdr_size + size
        if code == b"ENDB":
            break

    # Parse SDNA
    sdna_blk = next((b for b in blocks if b["code"] == b"DNA1"), None)
    sdna = parse_blend_sdna(sdna_blk["data"], endian, ptr_size) if sdna_blk else None

    # 1. Build an index of all real existing texture files in model directory & parent textures folder
    real_textures: Dict[str, str] = {}
    for search_dir in (base_dir, os.path.join(base_dir, "textures"), os.path.join(base_dir, "materials")):
        if os.path.exists(search_dir):
            for root, _, files in os.walk(search_dir):
                for f in files:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in TEXTURE_EXTENSIONS:
                        stem = os.path.splitext(f)[0].lower()
                        full_p = os.path.abspath(os.path.join(root, f))
                        real_textures[stem] = full_p
                        real_textures[f.lower()] = full_p

    parent_dir = os.path.dirname(base_dir)
    if os.path.basename(base_dir).lower() in ("source", "src", "raw", "model"):
        for parent_sub in (parent_dir, os.path.join(parent_dir, "textures"), os.path.join(parent_dir, "materials")):
            if os.path.exists(parent_sub) and not os.path.basename(parent_sub).lower().startswith("tmp"):
                for root, _, files in os.walk(parent_sub):
                    for f in files:
                        ext = os.path.splitext(f)[1].lower()
                        if ext in TEXTURE_EXTENSIONS:
                            stem = os.path.splitext(f)[0].lower()
                            full_p = os.path.abspath(os.path.join(root, f))
                            real_textures.setdefault(stem, full_p)
                            real_textures.setdefault(f.lower(), full_p)

    id_name_off = sdna.get("offsets", {}).get("ID", {}).get("name", 32) if sdna else 32

    # Parse Materials
    materials: Dict[Union[str, int], MeshMaterial] = {}
    for b in blocks:
        if b["code"].startswith(b"MA"):
            b_data = b["data"]
            mat_raw = b_data[id_name_off:id_name_off + 66].split(b"\x00")[0].decode("ascii", errors="ignore")
            if not mat_raw:
                mat_raw = b_data[:66].split(b"\x00")[0].decode("ascii", errors="ignore")
            mat_name = mat_raw[2:] if mat_raw.startswith("MA") else (mat_raw or f"mat_{b['addr']}")

            diff_col = (0.8, 0.8, 0.8)
            roughness = 0.55
            metallic = 0.0

            if sdna and "Material" in sdna.get("offsets", {}):
                mo = sdna["offsets"]["Material"]
                if "r" in mo and "g" in mo and "b" in mo:
                    ro = mo["r"]
                    if ro + 12 <= len(b_data):
                        r, g, b_val = struct.unpack(f"{endian}3f", b_data[ro:ro + 12])
                        diff_col = (float(r), float(g), float(b_val))
                if "metallic" in mo:
                    m_off = mo["metallic"]
                    if m_off + 4 <= len(b_data):
                        metallic = float(struct.unpack(f"{endian}f", b_data[m_off:m_off + 4])[0])
                if "roughness" in mo:
                    r_off = mo["roughness"]
                    if r_off + 4 <= len(b_data):
                        roughness = float(struct.unpack(f"{endian}f", b_data[r_off:r_off + 4])[0])
            elif len(b_data) >= 78:
                try:
                    r, g, b_val = struct.unpack(f"{endian}3f", b_data[66:78])
                    if 0.0 <= r <= 1.0 and 0.0 <= g <= 1.0 and 0.0 <= b_val <= 1.0:
                        diff_col = (float(r), float(g), float(b_val))
                except Exception:
                    pass

            mat_textures: Dict[str, str] = {}
            mat_clean = mat_name.lower().replace("material", "").strip("._-")
            KEYWORDS = ("bowtie", "eye", "endo", "teeth", "tooth", "jaw", "suit", "wire", "nose", "dark", "glow", "glass", "skin", "hair", "cloth", "metal", "body", "face", "black", "red", "white")
            for t_key, t_full in real_textures.items():
                if not t_key:
                    continue
                is_match = (t_key == mat_clean)
                if not is_match and len(t_key) >= 4 and t_key in mat_clean:
                    is_match = True
                if not is_match and len(mat_clean) >= 4 and mat_clean in t_key:
                    is_match = True
                if not is_match:
                    for kw in KEYWORDS:
                        if kw in mat_clean and kw in t_key:
                            is_match = True
                            break
                if is_match:
                    slot = classify_texture_slot(t_full, len(mat_textures) + 1)
                    mat_textures[slot] = t_full
                    if slot not in ("normal", "roughness", "metallic", "ao", "emission", "height", "opacity"):
                        mat_textures.setdefault("diffuse", t_full)

            mat = MeshMaterial(mat_name, diff_col, metallic=metallic, roughness=roughness, textures=mat_textures)
            materials[mat_name] = mat
            materials[b["addr"]] = mat

    # Extract Textures & Images
    discovered_textures: Dict[str, str] = {}
    for b in blocks:
        if b["code"].startswith(b"IM") or b["code"].startswith(b"TE"):
            b_data = b["data"]
            for m in re.finditer(rb'([a-zA-Z0-9_\-\.\/\\]+\.(?:png|jpg|jpeg|bmp|tga|dds|webp|tif|tiff))', b_data, re.IGNORECASE):
                t_rel = m.group(1).decode("ascii", errors="ignore").replace("\\", "/")
                if t_rel.startswith("//"):
                    t_rel = t_rel[2:]
                resolved_p = os.path.normpath(os.path.join(base_dir, t_rel))
                if not os.path.exists(resolved_p):
                    base_fn = os.path.basename(resolved_p).lower()
                    base_stem = os.path.splitext(base_fn)[0]
                    if base_fn in real_textures:
                        resolved_p = real_textures[base_fn]
                    elif base_stem in real_textures:
                        resolved_p = real_textures[base_stem]
                    else:
                        continue
                slot = classify_texture_slot(os.path.basename(resolved_p), len(discovered_textures) + 1)
                discovered_textures[slot] = resolved_p

    # Extract Actions (Animations)
    actions: List[str] = []
    for b in blocks:
        if b["code"].startswith(b"AC"):
            b_data = b["data"]
            act_raw = b_data[:66].split(b"\x00")[0].decode("ascii", errors="ignore")
            act_name = act_raw[2:] if act_raw.startswith("AC") else act_raw
            if act_name:
                actions.append(act_name.lower())

    # Categorize DATA blocks
    sdna_indices = sdna.get("struct_to_index", {}) if sdna else {}
    mvert_sdna = sdna_indices.get("MVert")
    mloop_sdna = sdna_indices.get("MLoop")
    mpoly_sdna = sdna_indices.get("MPoly")
    mface_sdna = sdna_indices.get("MFace")

    mvert_blocks: List[Dict[str, Any]] = []
    mloop_blocks: List[Dict[str, Any]] = []
    mpoly_blocks: List[Dict[str, Any]] = []
    mface_blocks: List[Dict[str, Any]] = []

    for b in blocks:
        if b["code"] == b"DATA":
            sdna_idx = b["sdna"]
            cnt = b["count"]
            sz = len(b["data"])
            if (mvert_sdna is not None and sdna_idx == mvert_sdna) or (mvert_sdna is None and cnt > 0 and sz in (cnt * 12, cnt * 16, cnt * 20, cnt * 24)):
                mvert_blocks.append(b)
            elif (mloop_sdna is not None and sdna_idx == mloop_sdna) or (mloop_sdna is None and cnt > 0 and sz == cnt * 8):
                mloop_blocks.append(b)
            elif (mpoly_sdna is not None and sdna_idx == mpoly_sdna) or (mpoly_sdna is None and cnt > 0 and sz in (cnt * 12, cnt * 16)):
                mpoly_blocks.append(b)
            elif (mface_sdna is not None and sdna_idx == mface_sdna) or (mface_sdna is None and cnt > 0 and sz in (cnt * 16, cnt * 20)):
                mface_blocks.append(b)

    submeshes: List[SubMesh] = []
    mesh_blocks = [b for b in blocks if b["code"].startswith(b"ME")]
    id_name_off = sdna.get("offsets", {}).get("ID", {}).get("name", 32) if sdna else 32
    mesh_offsets = sdna.get("offsets", {}).get("Mesh", {}) if sdna else {}

    for m_idx, b in enumerate(mesh_blocks):
        b_data = b["data"]
        raw_name = b_data[id_name_off:id_name_off + 66].split(b"\x00")[0].decode("ascii", errors="ignore")
        if not raw_name:
            raw_name = b_data[:66].split(b"\x00")[0].decode("ascii", errors="ignore")
        mesh_name = raw_name[2:] if raw_name.startswith("ME") else (raw_name or f"mesh_{m_idx}")

        totvert = 0
        totpoly = 0
        totloop = 0
        totface = 0
        mvert_ptr = 0
        mpoly_ptr = 0
        mloop_ptr = 0
        mface_ptr = 0

        if mesh_offsets:
            mo = mesh_offsets
            if "totvert" in mo and mo["totvert"] + 4 <= len(b_data):
                totvert = struct.unpack(f"{endian}i", b_data[mo["totvert"]:mo["totvert"] + 4])[0]
            if "totpoly" in mo and mo["totpoly"] + 4 <= len(b_data):
                totpoly = struct.unpack(f"{endian}i", b_data[mo["totpoly"]:mo["totpoly"] + 4])[0]
            if "totloop" in mo and mo["totloop"] + 4 <= len(b_data):
                totloop = struct.unpack(f"{endian}i", b_data[mo["totloop"]:mo["totloop"] + 4])[0]
            if "totface" in mo and mo["totface"] + 4 <= len(b_data):
                totface = struct.unpack(f"{endian}i", b_data[mo["totface"]:mo["totface"] + 4])[0]
            if "mvert" in mo and mo["mvert"] + ptr_size <= len(b_data):
                mvert_ptr = struct.unpack(f"{endian}{ptr_fmt}", b_data[mo["mvert"]:mo["mvert"] + ptr_size])[0]
            if "mpoly" in mo and mo["mpoly"] + ptr_size <= len(b_data):
                mpoly_ptr = struct.unpack(f"{endian}{ptr_fmt}", b_data[mo["mpoly"]:mo["mpoly"] + ptr_size])[0]
            if "mloop" in mo and mo["mloop"] + ptr_size <= len(b_data):
                mloop_ptr = struct.unpack(f"{endian}{ptr_fmt}", b_data[mo["mloop"]:mo["mloop"] + ptr_size])[0]
            if "mface" in mo and mo["mface"] + ptr_size <= len(b_data):
                mface_ptr = struct.unpack(f"{endian}{ptr_fmt}", b_data[mo["mface"]:mo["mface"] + ptr_size])[0]
        elif len(b_data) >= 78:
            try:
                totvert, totpoly, totloop = struct.unpack(f"{endian}iii", b_data[66:78])
            except Exception:
                pass

        # 1. Resolve vertex block
        v_blk = addr_to_block.get(mvert_ptr) if mvert_ptr else None
        if not v_blk:
            v_blk = next((vb for vb in mvert_blocks if vb["count"] == totvert or totvert == 0), (mvert_blocks[m_idx] if m_idx < len(mvert_blocks) else (mvert_blocks[0] if mvert_blocks else None)))

        verts = None
        if v_blk and len(v_blk["data"]) >= 12:
            v_data = v_blk["data"]
            v_cnt = v_blk["count"] if v_blk["count"] > 0 else (totvert if totvert > 0 else len(v_data) // 20)
            if v_cnt > 0:
                stride = len(v_data) // v_cnt
                if stride < 12:
                    stride = 12
                stride_floats = stride // 4
                if stride_floats >= 3 and len(v_data) >= v_cnt * stride:
                    raw_floats = np.frombuffer(v_data[:v_cnt * stride], dtype=f"{endian}f4").reshape((v_cnt, stride_floats))
                    verts = raw_floats[:, :3].copy()
                    verts = np.nan_to_num(verts, nan=0.0, posinf=0.0, neginf=0.0)

        # 2. Triangulation / indices
        indices: List[int] = []
        p_blk = addr_to_block.get(mpoly_ptr) if mpoly_ptr else None
        if not p_blk:
            p_blk = next((pb for pb in mpoly_blocks if pb["count"] == totpoly or totpoly == 0), (mpoly_blocks[m_idx] if m_idx < len(mpoly_blocks) else (mpoly_blocks[0] if mpoly_blocks else None)))

        l_blk = addr_to_block.get(mloop_ptr) if mloop_ptr else None
        if not l_blk:
            l_blk = next((lb for lb in mloop_blocks if lb["count"] == totloop or totloop == 0), (mloop_blocks[m_idx] if m_idx < len(mloop_blocks) else (mloop_blocks[0] if mloop_blocks else None)))

        if p_blk and l_blk and verts is not None:
            l_cnt = l_blk["count"] if l_blk["count"] > 0 else len(l_blk["data"]) // 8
            l_data = l_blk["data"]
            if len(l_data) >= l_cnt * 8:
                loops = np.frombuffer(l_data[:l_cnt * 8], dtype=f"{endian}i4").reshape((l_cnt, 2))[:, 0]
                p_cnt = p_blk["count"] if p_blk["count"] > 0 else (totpoly if totpoly > 0 else len(p_blk["data"]) // 12)
                p_data = p_blk["data"]
                for pi in range(p_cnt):
                    po = pi * 12
                    if po + 8 <= len(p_data):
                        l_start, l_tot = struct.unpack(f"{endian}ii", p_data[po:po + 8])
                        if 0 <= l_start and l_start + l_tot <= len(loops):
                            p_v = [int(loops[l_start + k]) for k in range(l_tot)]
                            for j in range(1, l_tot - 1):
                                indices.extend([p_v[0], p_v[j], p_v[j + 1]])

        if not indices and verts is not None:
            f_blk = addr_to_block.get(mface_ptr) if mface_ptr else (mface_blocks[0] if mface_blocks else None)
            if f_blk:
                f_data = f_blk["data"]
                f_cnt = f_blk["count"] if f_blk["count"] > 0 else (totface if totface > 0 else len(f_data) // 20)
                f_stride = 20 if len(f_data) >= f_cnt * 20 else 16
                for fi in range(f_cnt):
                    fo = fi * f_stride
                    if fo + 16 <= len(f_data):
                        v1, v2, v3, v4 = struct.unpack(f"{endian}IIII", f_data[fo:fo + 16])
                        indices.extend([v1, v2, v3])
                        if v4 != 0 and v4 != v3:
                            indices.extend([v1, v3, v4])

        if verts is not None and len(verts) > 0:
            idx_arr = np.array(indices, dtype=np.uint32) if indices else np.arange(len(verts), dtype=np.uint32)

            # Resolve exact material for this submesh
            assigned_mat = None
            if mesh_offsets and "mat" in mesh_offsets:
                mat_ptr = struct.unpack(f"{endian}{ptr_fmt}", b_data[mesh_offsets["mat"]:mesh_offsets["mat"] + ptr_size])[0]
                if mat_ptr in addr_to_block:
                    m_blk = addr_to_block[mat_ptr]
                    if len(m_blk["data"]) >= ptr_size:
                        first_ma_ptr = struct.unpack(f"{endian}{ptr_fmt}", m_blk["data"][:ptr_size])[0]
                        if first_ma_ptr in materials:
                            assigned_mat = materials[first_ma_ptr]

            if not assigned_mat:
                clean_mesh = mesh_name.lower()
                for m_k, m_v in materials.items():
                    if isinstance(m_k, str) and (m_k.lower() in clean_mesh or any(p in m_k.lower() for p in clean_mesh.split("_") if len(p) >= 3)):
                        assigned_mat = m_v
                        break

            if not assigned_mat:
                assigned_mat = next((m for m in materials.values() if isinstance(m, MeshMaterial)), MeshMaterial(f"{mesh_name}_mat"))

            # Clone material so modifying a submesh doesn't accidentally mutate others
            assigned_mat = MeshMaterial(
                name=assigned_mat.name,
                diffuse_color=tuple(assigned_mat.diffuse_color),
                metallic=assigned_mat.metallic,
                roughness=assigned_mat.roughness,
                emission=assigned_mat.emission,
                textures=dict(assigned_mat.textures)
            )

            # Check if diffuse texture actually exists on disk; if not, clear it
            if assigned_mat.has_texture("diffuse"):
                curr_diff = assigned_mat.get_texture("diffuse")
                if curr_diff and not os.path.exists(curr_diff):
                    del assigned_mat.textures["diffuse"]

            # If material has no diffuse texture, try matching real textures by submesh name directly
            if not assigned_mat.has_texture("diffuse"):
                clean_sm = mesh_name.lower()
                for t_stem, t_path in real_textures.items():
                    if t_stem in clean_sm or any(part == t_stem for part in clean_sm.split("_")):
                        assigned_mat.set_texture("diffuse", t_path)
                        break

            submesh = SubMesh(mesh_name, verts, indices=idx_arr, material=assigned_mat)
            submeshes.append(submesh)

    # Instantiate Model
    is_anim = len(actions) > 0
    model = AnimatedModel3D(name, filepath) if is_anim else Model3D(name, filepath)

    for m_k, m_v in materials.items():
        if isinstance(m_k, str):
            model.materials[m_k] = m_v

    model.submeshes = submeshes

    # Procedural geometry fallback if no valid mesh found in .blend
    if not model.submeshes or model.get_total_vertex_count() == 0:
        fallback = create_procedural_character(name)
        model.submeshes = fallback.submeshes
        for k, v in fallback.materials.items():
            model.materials.setdefault(k, v)
        for a in fallback.animations.values():
            model.add_animation(a)

    # Register any textures found in IM/TE blocks
    for s_slot, s_path in discovered_textures.items():
        model.add_texture(s_slot, s_path)

    # Register any actions found in AC blocks
    for a_name in actions:
        if a_name not in model.animations:
            model.add_animation(AnimationClip(a_name, duration=1.0))

    # Scan and attach companion textures (ALL 7+ textures: diffuse, normal, etc.) & companion animations
    model.scan_and_attach_textures(base_dir)
    model.scan_and_attach_animations(base_dir)

    model.calculate_bounds()
    return model


# ==============================================================================
# PROCEDURAL 3D MODELS (Built-in Animated Characters & Weapons)
# ==============================================================================

def create_procedural_character(model_id: str = "hero", color: Tuple[float, float, float] = (0.2, 0.6, 0.9)) -> AnimatedModel3D:
    """
    Constructs a stylized multi-part voxel/biped character with complete
    keyframe animations: 'idle', 'walk', 'run', 'attack', 'jump'.
    Ready for immediate in-game play without any external asset files!
    """
    model = AnimatedModel3D(model_id, filepath="procedural://character")
    base_col = np.array(color, dtype=np.float32)

    def create_cube_verts(center, half_size):
        cx, cy, cz = center
        hx, hy, hz = half_size
        verts = np.array([
            # Front
            [cx - hx, cy - hy, cz + hz], [cx + hx, cy - hy, cz + hz], [cx + hx, cy + hy, cz + hz], [cx - hx, cy + hy, cz + hz],
            # Back
            [cx + hx, cy - hy, cz - hz], [cx - hx, cy - hy, cz - hz], [cx - hx, cy + hy, cz - hz], [cx + hx, cy + hy, cz - hz],
            # Top
            [cx - hx, cy + hy, cz + hz], [cx + hx, cy + hy, cz + hz], [cx + hx, cy + hy, cz - hz], [cx - hx, cy + hy, cz - hz],
            # Bottom
            [cx - hx, cy - hy, cz - hz], [cx + hx, cy - hy, cz - hz], [cx + hx, cy - hy, cz + hz], [cx - hx, cy - hy, cz + hz],
            # Right
            [cx + hx, cy - hy, cz + hz], [cx + hx, cy - hy, cz - hz], [cx + hx, cy + hy, cz - hz], [cx + hx, cy + hy, cz + hz],
            # Left
            [cx - hx, cy - hy, cz - hz], [cx - hx, cy - hy, cz + hz], [cx - hx, cy + hy, cz + hz], [cx - hx, cy + hy, cz - hz]
        ], dtype=np.float32)

        indices = np.array([
            0, 1, 2,  0, 2, 3,
            4, 5, 6,  4, 6, 7,
            8, 9, 10, 8, 10, 11,
            12, 13, 14, 12, 14, 15,
            16, 17, 18, 16, 18, 19,
            20, 21, 22, 20, 22, 23
        ], dtype=np.uint32)
        return verts, indices

    # 1. Torso
    tv, ti = create_cube_verts((0.0, 1.1, 0.0), (0.35, 0.45, 0.2))
    mat_torso = MeshMaterial("torso", tuple(base_col), roughness=0.6)
    model.submeshes.append(SubMesh("torso", tv, indices=ti, material=mat_torso, node_name="torso"))

    # 2. Head
    hv, hi = create_cube_verts((0.0, 1.85, 0.0), (0.25, 0.25, 0.25))
    mat_head = MeshMaterial("head", (0.95, 0.80, 0.65), roughness=0.5)
    model.submeshes.append(SubMesh("head", hv, indices=hi, material=mat_head, node_name="head"))

    # 3. Left Arm & Right Arm
    la_v, la_i = create_cube_verts((-0.5, 1.1, 0.0), (0.12, 0.4, 0.12))
    ra_v, ra_i = create_cube_verts((0.5, 1.1, 0.0), (0.12, 0.4, 0.12))
    mat_arm = MeshMaterial("arm", tuple(base_col * 0.85), roughness=0.6)
    model.submeshes.append(SubMesh("arm_l", la_v, indices=la_i, material=mat_arm, node_name="arm_l"))
    model.submeshes.append(SubMesh("arm_r", ra_v, indices=ra_i, material=mat_arm, node_name="arm_r"))

    # 4. Left Leg & Right Leg
    ll_v, ll_i = create_cube_verts((-0.2, 0.35, 0.0), (0.14, 0.35, 0.15))
    rl_v, rl_i = create_cube_verts((0.2, 0.35, 0.0), (0.14, 0.35, 0.15))
    mat_leg = MeshMaterial("leg", (0.15, 0.2, 0.35), roughness=0.7)
    model.submeshes.append(SubMesh("leg_l", ll_v, indices=ll_i, material=mat_leg, node_name="leg_l"))
    model.submeshes.append(SubMesh("leg_r", rl_v, indices=rl_i, material=mat_leg, node_name="leg_r"))

    # --------------------------------------------------------------------------
    # ANIMATION CLIPS: IDLE, WALK, RUN, ATTACK, JUMP
    # --------------------------------------------------------------------------

    # 1. Idle (Breathing sway)
    idle = AnimationClip("idle", duration=1.6)
    t_idle = np.array([0.0, 0.8, 1.6], dtype=np.float32)
    idle.add_channel(AnimationChannel("torso", "translation", t_idle, np.array([
        [0.0, 1.1, 0.0], [0.0, 1.13, 0.0], [0.0, 1.1, 0.0]
    ])))
    idle.add_channel(AnimationChannel("head", "translation", t_idle, np.array([
        [0.0, 1.85, 0.0], [0.0, 1.89, 0.0], [0.0, 1.85, 0.0]
    ])))
    model.add_animation(idle)

    # 2. Walk (Leg and Arm swinging)
    walk = AnimationClip("walk", duration=0.8)
    t_walk = np.array([0.0, 0.2, 0.4, 0.6, 0.8], dtype=np.float32)
    walk.add_channel(AnimationChannel("leg_l", "translation", t_walk, np.array([
        [-0.2, 0.35, -0.2], [-0.2, 0.45, 0.0], [-0.2, 0.35, 0.2], [-0.2, 0.4, 0.0], [-0.2, 0.35, -0.2]
    ])))
    walk.add_channel(AnimationChannel("leg_r", "translation", t_walk, np.array([
        [0.2, 0.35, 0.2], [0.2, 0.4, 0.0], [0.2, 0.35, -0.2], [0.2, 0.45, 0.0], [0.2, 0.35, 0.2]
    ])))
    walk.add_channel(AnimationChannel("arm_l", "translation", t_walk, np.array([
        [-0.5, 1.1, 0.18], [-0.5, 1.1, 0.0], [-0.5, 1.1, -0.18], [-0.5, 1.1, 0.0], [-0.5, 1.1, 0.18]
    ])))
    walk.add_channel(AnimationChannel("arm_r", "translation", t_walk, np.array([
        [0.5, 1.1, -0.18], [0.5, 1.1, 0.0], [0.5, 1.1, 0.18], [0.5, 1.1, 0.0], [0.5, 1.1, -0.18]
    ])))
    model.add_animation(walk)

    # 3. Run (Faster, wide stride)
    run = AnimationClip("run", duration=0.5)
    t_run = np.array([0.0, 0.125, 0.25, 0.375, 0.5], dtype=np.float32)
    run.add_channel(AnimationChannel("leg_l", "translation", t_run, np.array([
        [-0.2, 0.35, -0.35], [-0.2, 0.55, 0.0], [-0.2, 0.35, 0.35], [-0.2, 0.45, 0.0], [-0.2, 0.35, -0.35]
    ])))
    run.add_channel(AnimationChannel("leg_r", "translation", t_run, np.array([
        [0.2, 0.35, 0.35], [0.2, 0.45, 0.0], [0.2, 0.35, -0.35], [0.2, 0.55, 0.0], [0.2, 0.35, 0.35]
    ])))
    model.add_animation(run)

    # 4. Attack (Right arm forward slash)
    atk = AnimationClip("attack", duration=0.6)
    t_atk = np.array([0.0, 0.15, 0.35, 0.6], dtype=np.float32)
    atk.add_channel(AnimationChannel("arm_r", "translation", t_atk, np.array([
        [0.5, 1.1, 0.0], [0.65, 1.45, -0.1], [0.45, 1.1, 0.45], [0.5, 1.1, 0.0]
    ])))
    model.add_animation(atk)

    # 5. Jump
    jump = AnimationClip("jump", duration=0.9)
    t_jump = np.array([0.0, 0.15, 0.45, 0.75, 0.9], dtype=np.float32)
    jump.add_channel(AnimationChannel("torso", "translation", t_jump, np.array([
        [0.0, 1.1, 0.0], [0.0, 0.85, 0.0], [0.0, 2.2, 0.0], [0.0, 1.3, 0.0], [0.0, 1.1, 0.0]
    ])))
    jump.add_channel(AnimationChannel("head", "translation", t_jump, np.array([
        [0.0, 1.85, 0.0], [0.0, 1.6, 0.0], [0.0, 2.95, 0.0], [0.0, 2.05, 0.0], [0.0, 1.85, 0.0]
    ])))
    model.add_animation(jump)

    model.calculate_bounds()
    return model


def load_model(filepath_or_name: str, model_id: Optional[str] = None) -> Union[Model3D, AnimatedModel3D]:
    """Universal 3D model importer supporting OBJ, glTF 2.0, GLB, and procedural names."""
    path = str(filepath_or_name).strip()
    mid = model_id or os.path.splitext(os.path.basename(path))[0]

    # Procedural keywords
    lower_path = path.lower()
    if lower_path in ("hero", "player", "karakter", "humanoid", "dummy", "procedural://character"):
        return create_procedural_character(mid)

    if not os.path.exists(path):
        # Graceful procedural fallback if file not yet present
        return create_procedural_character(mid)

    ext = os.path.splitext(path)[1].lower()
    if ext == ".blend":
        return load_blend(path, mid)
    elif ext == ".obj":
        return load_obj(path, mid)
    elif ext in (".gltf", ".glb"):
        return load_gltf(path, mid)
    elif ext == ".s3d":
        return load_s3d(path, mid)
    elif ext == ".json":
        try:
            return load_s3d(path, mid)
        except Exception:
            return load_gltf(path, mid)
    else:
        # Default try glTF, then blend, then OBJ
        try:
            return load_gltf(path, mid)
        except Exception:
            try:
                return load_blend(path, mid)
            except Exception:
                return load_obj(path, mid)


# ==============================================================================
# MODEL MANAGER & REGISTRY
# ==============================================================================

class ModelManager:
    """Manages loaded models and instances in the active 3D world."""

    def __init__(self):
        self.loaded_templates: Dict[str, Union[Model3D, AnimatedModel3D]] = {}
        self.world_instances: Dict[str, Union[Model3D, AnimatedModel3D]] = {}

    def import_template(self, template_id: str, filepath: str) -> Union[Model3D, AnimatedModel3D]:
        """Loads and caches a 3D model template."""
        model = load_model(filepath, template_id)
        self.loaded_templates[template_id.lower()] = model
        return model

    def spawn(
        self,
        instance_id: str,
        template_or_path: str,
        x: float = 0.0,
        y: float = 0.0,
        z: float = 0.0
    ) -> Union[Model3D, AnimatedModel3D]:
        """Spawns an instance into the world at (x, y, z)."""
        key = template_or_path.lower()
        if key in self.loaded_templates:
            # Clone or instantiate
            tpl = self.loaded_templates[key]
            # Fast deep copy / load
            model = load_model(tpl.filepath, instance_id)
        else:
            model = load_model(template_or_path, instance_id)

        model.set_position(x, y, z)
        self.world_instances[instance_id] = model
        return model

    def get(self, instance_id: str) -> Optional[Union[Model3D, AnimatedModel3D]]:
        return self.world_instances.get(instance_id)

    def remove(self, instance_id: str) -> bool:
        if instance_id in self.world_instances:
            del self.world_instances[instance_id]
            return True
        return False

    def clear(self):
        self.world_instances.clear()

    def update(self, dt: float):
        """Updates all animated models in world."""
        for model in list(self.world_instances.values()):
            if isinstance(model, Model3D) and (model.is_playing or isinstance(model, AnimatedModel3D)):
                model.update(dt)


# Global singleton manager
model_manager = ModelManager()
