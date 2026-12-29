# -*- coding: utf-8 -*-
"""
Sura World Framework — QGIS Processing CLI (`qgis_process`) & BlenderGIS Integration Bridges.
Detects local QGIS LTR / Latest and Blender + BlenderGIS installations honestly (never mocks
unavailable binaries as present) and generates verified headless automation scripts.
"""

from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
from typing import Any, Dict, List, Optional, Tuple

from surascript.engine.external_bridges.blender_bridge import BlenderBridge


class QGISBridge:
    """Headless bridge for QGIS Desktop & `qgis_process` CLI."""

    CANDIDATE_PATTERNS = [
        r"C:\Program Files\QGIS *\bin\qgis_process*.bat",
        r"C:\Program Files\QGIS *\bin\qgis_process*.exe",
        r"C:\OSGeo4W\bin\qgis_process*.bat",
        r"C:\OSGeo4W64\bin\qgis_process*.bat",
    ]

    def __init__(self, custom_path: Optional[str] = None):
        self.custom_path = custom_path
        self._executable: Optional[str] = None
        self.detect_installation()

    def detect_installation(self) -> Optional[str]:
        if self.custom_path and os.path.isfile(self.custom_path):
            self._executable = self.custom_path
            return self._executable

        for name in ("qgis_process", "qgis_process.exe", "qgis_process.bat", "qgis_process-qgis-ltr.bat"):
            found = shutil.which(name)
            if found and os.path.isfile(found):
                self._executable = found
                return found

        for pattern in self.CANDIDATE_PATTERNS:
            hits = sorted(glob.glob(pattern), reverse=True)
            if hits and os.path.isfile(hits[0]):
                self._executable = hits[0]
                return hits[0]

        self._executable = None
        return None

    @property
    def is_installed(self) -> bool:
        return self._executable is not None and os.path.isfile(self._executable)

    @property
    def executable_path(self) -> Optional[str]:
        return self._executable

    def build_reproject_command(
        self,
        input_path: str,
        output_path: str,
        target_crs: str = "EPSG:4326",
    ) -> List[str]:
        exe = self._executable or "qgis_process"
        return [
            exe, "run", "native:reprojectlayer", "--",
            f"INPUT={input_path}",
            f"TARGET_CRS={target_crs}",
            f"OUTPUT={output_path}",
        ]

    def run_algorithm(
        self,
        algorithm_id: str,
        params: Dict[str, Any],
        timeout: int = 120,
    ) -> Tuple[bool, str]:
        if not self.is_installed:
            return False, "QGIS (qgis_process) sistemde kurulu değil."

        env = dict(os.environ)
        env.setdefault("QT_QPA_PLATFORM", "offscreen")
        cmd = [self._executable, "run", algorithm_id, "--json", "-"]
        payload = json.dumps({"inputs": params}, ensure_ascii=False)
        res = subprocess.run(cmd, input=payload, capture_output=True, text=True, timeout=timeout, env=env)
        if res.returncode == 0:
            return True, res.stdout
        return False, res.stderr or res.stdout

    def get_status_report(self) -> Dict[str, Any]:
        return {
            "name": "QGIS (qgis_process)",
            "installed": self.is_installed,
            "executable": self._executable,
            "recommended_ltr": "3.44.15 'Solothurn'",
            "latest_release": "4.2.3 'Belém do Pará'",
            "license": "GPLv2+",
            "official_url": "https://qgis.org/download/",
            "osgeo4w_installer": "https://download.osgeo.org/osgeo4w/v2/osgeo4w-setup.exe",
            "ltr_msi_url": "https://download.qgis.org/downloads/QGIS-OSGeo4W-3.44.15-2.msi",
        }


class BlenderGISBridge(BlenderBridge):
    """Extends SuraScript BlenderBridge with BlenderGIS (v2.2.15, GPL-3.0) setup & pipeline helpers."""

    BLENDERGIS_URL = "https://github.com/domlysz/BlenderGIS"
    BLENDERGIS_RELEASES_URL = "https://github.com/domlysz/BlenderGIS/releases"

    def detect_blendergis_addon(self) -> Optional[str]:
        """Scans user Blender addon folders for an installed BlenderGIS package."""
        appdata = os.environ.get("APPDATA", "")
        if not appdata:
            return None
        patterns = [
            os.path.join(appdata, "Blender Foundation", "Blender", "*", "scripts", "addons", "BlenderGIS*"),
            os.path.join(appdata, "Blender Foundation", "Blender", "*", "extensions", "*", "*blendergis*"),
        ]
        for pat in patterns:
            hits = sorted(glob.glob(pat), reverse=True)
            for h in hits:
                if os.path.isdir(h):
                    return h
        return None

    @staticmethod
    def build_install_addon_script(zip_path: str) -> str:
        """Generates a headless Blender Python script to install & enable BlenderGIS from .zip."""
        return (
            "import bpy\n"
            f"bpy.ops.preferences.addon_install(filepath={repr(os.path.abspath(zip_path))}, overwrite=True)\n"
            "bpy.ops.preferences.addon_enable(module='BlenderGIS')\n"
            "bpy.ops.wm.save_userpref()\n"
            "print('BLENDERGIS_INSTALLED_OK')\n"
        )

    def install_blendergis_zip(self, zip_path: str) -> Tuple[bool, str]:
        if not self.is_installed:
            return False, "Blender sistemde kurulu değil. Önce Blender (v2.83+ / 4.x / 5.x) kurulmalıdır."
        if not os.path.isfile(zip_path):
            return False, f"BlenderGIS arşiv dosyası bulunamadı: {zip_path}"
        return self.run_script(self.build_install_addon_script(zip_path))

    def get_status_report(self) -> Dict[str, Any]:
        base = super().get_status_report()
        addon_dir = self.detect_blendergis_addon()
        base.update({
            "blendergis_installed": bool(addon_dir),
            "blendergis_path": addon_dir,
            "blendergis_version_target": "v2.2.15",
            "blendergis_license": "GPL-3.0",
            "blendergis_url": self.BLENDERGIS_URL,
            "blendergis_releases": self.BLENDERGIS_RELEASES_URL,
            "min_blender_version": "2.83",
        })
        return base
