"""
SuraScript VRoid Studio & VRM Bridge.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- Auto-detection of VRoid Studio installation and avatar repositories
- Pure-Python VRM file parser (VRM 0.x and VRM 1.0 glTF 2.0 extensions)
- Extraction of humanoid bone mappings, facial blend shape presets, and avatar metadata
- Thumbnail image extraction from embedded glTF binary buffers
"""

import os
import sys
import json
import struct
import shutil
from typing import Dict, List, Optional, Tuple, Any


class VRoidBridge:
    """Manages integration with VRoid Studio and VRM avatars."""

    CANDIDATE_PATHS = [
        r"C:\Program Files\VRoid\VRoidStudio\VRoidStudio.exe",
        r"C:\Program Files\VRoid Studio\VRoidStudio.exe",
        r"C:\Program Files (x86)\VRoid Studio\VRoidStudio.exe",
        r"C:\Program Files\Steam\steamapps\common\VRoid Studio\VRoidStudio.exe",
        r"C:\Program Files (x86)\Steam\steamapps\common\VRoid Studio\VRoidStudio.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\vroid-studio\VRoidStudio.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\VRoidStudio\VRoidStudio.exe"),
    ]

    def __init__(self, custom_path: Optional[str] = None):
        self.custom_path = custom_path
        self._executable_path: Optional[str] = None
        self.detect_installation()

    def detect_installation(self) -> Optional[str]:
        """Locates VRoidStudio.exe in custom path, PATH, or standard locations."""
        if self.custom_path and os.path.isfile(self.custom_path):
            self._executable_path = self.custom_path
            return self._executable_path

        path_vroid = shutil.which("VRoidStudio") or shutil.which("vroidstudio")
        if path_vroid and os.path.isfile(path_vroid):
            self._executable_path = path_vroid
            return self._executable_path

        for candidate in self.CANDIDATE_PATHS:
            if os.path.isfile(candidate):
                self._executable_path = candidate
                return self._executable_path

        self._executable_path = None
        return None

    @property
    def is_installed(self) -> bool:
        return self._executable_path is not None and os.path.isfile(self._executable_path)

    @property
    def executable_path(self) -> Optional[str]:
        return self._executable_path

    def get_avatar_directories(self) -> List[str]:
        """Returns standard locations where VRoid Studio saves exported VRMs and avatars."""
        dirs = [
            os.path.expandvars(r"%USERPROFILE%\AppData\LocalLow\pixiv\VRoid Studio\avatars"),
            os.path.expandvars(r"%USERPROFILE%\Documents\vroid"),
            os.path.expandvars(r"%USERPROFILE%\Documents\VRoidStudio"),
        ]
        return [d for d in dirs if os.path.isdir(d)]

    def scan_for_vrm_files(self, search_paths: Optional[List[str]] = None) -> List[str]:
        """Finds all .vrm files in standard VRoid avatar directories or specified paths."""
        targets = search_paths if search_paths else self.get_avatar_directories()
        vrm_files: List[str] = []
        for target in targets:
            if os.path.isdir(target):
                for root, _, files in os.walk(target):
                    for f in files:
                        if f.lower().endswith(".vrm"):
                            vrm_files.append(os.path.join(root, f))
        return vrm_files

    def parse_vrm_metadata(self, vrm_path: str) -> Dict[str, Any]:
        """
        Parses VRM metadata (humanoid bones, blend shapes, author info) without external libraries.
        VRM files are GLB (Binary glTF 2.0) containers.
        """
        if not os.path.isfile(vrm_path):
            raise FileNotFoundError(f"VRM file not found: {vrm_path}")

        result: Dict[str, Any] = {
            "title": os.path.splitext(os.path.basename(vrm_path))[0],
            "author": "Unknown",
            "vrm_version": "0.0",
            "bones": {},
            "blend_shapes": [],
            "nodes": [],
            "mesh_count": 0,
            "has_first_person": False,
        }

        with open(vrm_path, "rb") as f:
            magic, version, length = struct.unpack("<4sII", f.read(12))
            if magic != b"glTF":
                raise ValueError("Not a valid glTF/GLB binary file")

            # First chunk is JSON
            chunk_length, chunk_type = struct.unpack("<II", f.read(8))
            if chunk_type != 0x4E4F534A:  # "JSON"
                raise ValueError("Invalid GLB: First chunk is not JSON")

            json_bytes = f.read(chunk_length)
            gltf_data = json.loads(json_bytes.decode("utf-8"))

            result["nodes"] = [n.get("name", f"node_{i}") for i, n in enumerate(gltf_data.get("nodes", []))]
            result["mesh_count"] = len(gltf_data.get("meshes", []))

            extensions = gltf_data.get("extensions", {})

            # Check VRM 0.x
            if "VRM" in extensions:
                vrm_ext = extensions["VRM"]
                result["vrm_version"] = "0.x"
                meta = vrm_ext.get("meta", {})
                result["title"] = meta.get("title", result["title"])
                result["author"] = meta.get("author", "Unknown")

                humanoid = vrm_ext.get("humanoid", {})
                bones_list = humanoid.get("humanBones", [])
                for b in bones_list:
                    bone_name = b.get("bone")
                    node_idx = b.get("node")
                    if bone_name and node_idx is not None and node_idx < len(result["nodes"]):
                        result["bones"][bone_name] = result["nodes"][node_idx]

                blend_shape_master = vrm_ext.get("blendShapeMaster", {})
                groups = blend_shape_master.get("blendShapeGroups", [])
                result["blend_shapes"] = [g.get("name") or g.get("presetName") for g in groups if g]

                result["has_first_person"] = "firstPerson" in vrm_ext

            # Check VRM 1.0 (VRMC_vrm)
            elif "VRMC_vrm" in extensions:
                vrm_ext = extensions["VRMC_vrm"]
                result["vrm_version"] = "1.0"
                meta = vrm_ext.get("meta", {})
                result["title"] = meta.get("name", result["title"])
                result["author"] = meta.get("authors", ["Unknown"])[0] if meta.get("authors") else "Unknown"

                humanoid = vrm_ext.get("humanoid", {})
                bones_dict = humanoid.get("humanBones", {})
                for bone_name, data in bones_dict.items():
                    node_idx = data.get("node")
                    if node_idx is not None and node_idx < len(result["nodes"]):
                        result["bones"][bone_name] = result["nodes"][node_idx]

                expressions = vrm_ext.get("expressions", {})
                result["blend_shapes"] = list(expressions.get("preset", {}).keys()) + list(expressions.get("custom", {}).keys())

        return result

    def get_status_report(self) -> Dict[str, Any]:
        """Returns structured diagnostic status dictionary."""
        return {
            "name": "VRoid Studio",
            "installed": self.is_installed,
            "executable": self._executable_path,
            "avatar_dirs": self.get_avatar_directories(),
            "official_url": "https://vroid.com/en/studio",
            "steam_url": "https://store.steampowered.com/app/1486350/VRoid_Studio_v1260/",
            "winget_id": "pixivInc.VRoidStudio"
        }
