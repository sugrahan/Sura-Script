"""
SuraScript MakeHuman Bridge & Importer.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- Auto-detection of MakeHuman installation and export folders
- Scanning for exported humanoid models (.obj, .fbx, .mhx2)
- Skeleton topology conversion from MakeHuman default / game rigs to Sura Humanoid Biped
"""

import os
import sys
import shutil
from typing import Dict, List, Optional, Tuple, Any


class MakeHumanBridge:
    """Manages integration with MakeHuman Community software."""

    CANDIDATE_PATHS = [
        r"C:\Program Files\makehuman-community\makehuman.exe",
        r"C:\Program Files\MakeHuman\makehuman.exe",
        r"C:\Program Files (x86)\MakeHuman\makehuman.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\MakeHuman\makehuman.exe"),
    ]

    # Mapping MakeHuman standard Game/Default rig bones to Sura humanoid bones
    MAKEHUMAN_BONE_MAP = {
        "root": "root",
        "hips": "root",
        "pelvis": "root",
        "spine05": "spine",
        "spine04": "spine",
        "spine03": "chest",
        "spine02": "chest",
        "spine01": "chest",
        "neck01": "neck",
        "head": "head",
        "clavicle_l": "shoulder_l",
        "upperarm_l": "upper_arm_l",
        "lowerarm_l": "forearm_l",
        "hand_l": "hand_l",
        "clavicle_r": "shoulder_r",
        "upperarm_r": "upper_arm_r",
        "lowerarm_r": "forearm_r",
        "hand_r": "hand_r",
        "thigh_l": "thigh_l",
        "calf_l": "calf_l",
        "foot_l": "foot_l",
        "toe1-1_l": "foot_l",
        "thigh_r": "thigh_r",
        "calf_r": "calf_r",
        "foot_r": "foot_r",
        "toe1-1_r": "foot_r",
    }

    def __init__(self, custom_path: Optional[str] = None):
        self.custom_path = custom_path
        self._executable_path: Optional[str] = None
        self.detect_installation()

    def detect_installation(self) -> Optional[str]:
        """Locates makehuman.exe in custom path, PATH, or standard locations."""
        if self.custom_path and os.path.isfile(self.custom_path):
            self._executable_path = self.custom_path
            return self._executable_path

        path_mh = shutil.which("makehuman") or shutil.which("makehuman.exe")
        if path_mh and os.path.isfile(path_mh):
            self._executable_path = path_mh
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

    def get_export_directories(self) -> List[str]:
        """Returns standard locations where MakeHuman exports models."""
        dirs = [
            os.path.expandvars(r"%USERPROFILE%\Documents\makehuman\v1py3\exports"),
            os.path.expandvars(r"%USERPROFILE%\Documents\makehuman\v1\exports"),
            os.path.expandvars(r"%APPDATA%\MakeHuman\exports"),
        ]
        return [d for d in dirs if os.path.isdir(d)]

    def scan_for_exports(self, search_paths: Optional[List[str]] = None) -> List[str]:
        """Finds all exported 3D model files from MakeHuman."""
        targets = search_paths if search_paths else self.get_export_directories()
        valid_exts = {".obj", ".fbx", ".dae", ".gltf", ".glb", ".mhx2"}
        found_models: List[str] = []
        for target in targets:
            if os.path.isdir(target):
                for root, _, files in os.walk(target):
                    for f in files:
                        if os.path.splitext(f)[1].lower() in valid_exts:
                            found_models.append(os.path.join(root, f))
        return found_models

    def map_bone_name(self, mh_bone_name: str) -> Optional[str]:
        """Translates a MakeHuman rig bone name to Sura standard humanoid bone name."""
        clean = mh_bone_name.strip().lower()
        return self.MAKEHUMAN_BONE_MAP.get(clean)

    def get_status_report(self) -> Dict[str, Any]:
        """Returns structured diagnostic status dictionary."""
        return {
            "name": "MakeHuman",
            "installed": self.is_installed,
            "executable": self._executable_path,
            "export_dirs": self.get_export_directories(),
            "official_url": "http://www.makehumancommunity.org/content/downloads.html"
        }
