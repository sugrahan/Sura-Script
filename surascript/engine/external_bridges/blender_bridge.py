"""
SuraScript Blender Automation & Headless Bridge.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- Auto-detection of Blender executable in PATH and standard installation directories
- Version query and feature capability verification
- Headless conversion of .blend files to GLB, glTF, FBX, and OBJ
- Execution of custom background Python scripts inside Blender
"""

import os
import sys
import shutil
import subprocess
import tempfile
from typing import Dict, List, Optional, Tuple, Any


class BlenderBridge:
    """Manages integration with local Blender installations."""

    CANDIDATE_PATHS = [
        r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 3.6\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender\blender.exe",
        r"C:\Program Files (x86)\Blender Foundation\Blender\blender.exe",
        r"C:\Program Files\Steam\steamapps\common\Blender\blender.exe",
        r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe",
    ]

    def __init__(self, custom_path: Optional[str] = None):
        self.custom_path = custom_path
        self._executable_path: Optional[str] = None
        self._version_info: Optional[str] = None
        self.detect_installation()

    def detect_installation(self) -> Optional[str]:
        """Locates blender.exe in custom path, PATH environment, or standard directories."""
        if self.custom_path and os.path.isfile(self.custom_path):
            self._executable_path = self.custom_path
            return self._executable_path

        # Check PATH
        path_blender = shutil.which("blender") or shutil.which("blender.exe")
        if path_blender and os.path.isfile(path_blender):
            self._executable_path = path_blender
            return self._executable_path

        # Check candidate locations
        for candidate in self.CANDIDATE_PATHS:
            if os.path.isfile(candidate):
                self._executable_path = candidate
                return self._executable_path

        # Check %LOCALAPPDATA%\Programs\Blender
        local_programs = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Blender")
        if os.path.isdir(local_programs):
            for root, _, files in os.walk(local_programs):
                if "blender.exe" in files:
                    found = os.path.join(root, "blender.exe")
                    self._executable_path = found
                    return found

        self._executable_path = None
        return None

    @property
    def is_installed(self) -> bool:
        return self._executable_path is not None and os.path.isfile(self._executable_path)

    @property
    def executable_path(self) -> Optional[str]:
        return self._executable_path

    def get_version(self) -> str:
        """Returns Blender version string or empty string if not installed."""
        if not self.is_installed:
            return "Blender not found"

        if self._version_info:
            return self._version_info

        try:
            res = subprocess.run(
                [self._executable_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                check=True
            )
            lines = res.stdout.strip().splitlines()
            self._version_info = lines[0] if lines else "Blender (Unknown Version)"
            return self._version_info
        except Exception as e:
            return f"Blender (Error querying version: {e})"

    def run_script(
        self,
        script_code_or_file: str,
        args: Optional[List[str]] = None,
        blend_file: Optional[str] = None,
        timeout: int = 60
    ) -> Tuple[bool, str]:
        """Runs a Python script inside Blender headless mode (--background)."""
        if not self.is_installed:
            return False, "Blender is not installed on this system."

        temp_script_path = None
        try:
            if os.path.isfile(script_code_or_file):
                actual_script = script_code_or_file
            else:
                tmp = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8")
                tmp.write(script_code_or_file)
                tmp.close()
                actual_script = tmp.name
                temp_script_path = actual_script

            cmd = [self._executable_path, "--background"]
            if blend_file and os.path.isfile(blend_file):
                cmd.append(blend_file)
            else:
                cmd.extend(["--factory-startup"])

            cmd.extend(["--python", actual_script])
            if args:
                cmd.append("--")
                cmd.extend(args)

            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if res.returncode == 0:
                return True, res.stdout
            return False, f"Blender exited with code {res.returncode}:\n{res.stderr or res.stdout}"
        except Exception as e:
            return False, f"Error running Blender script: {e}"
        finally:
            if temp_script_path and os.path.isfile(temp_script_path):
                try:
                    os.remove(temp_script_path)
                except OSError:
                    pass

    def export_blend_to_glb(self, blend_path: str, output_glb_path: str) -> Tuple[bool, str]:
        """Exports a .blend file to GLB using Blender's native glTF exporter."""
        if not self.is_installed:
            return False, "Blender is not installed."

        py_script = f"""
import bpy
bpy.ops.wm.open_mainfile(filepath={repr(blend_path)})
bpy.ops.export_scene.gltf(
    filepath={repr(output_glb_path)},
    export_format='GLB',
    export_apply=True,
    export_animations=True,
    export_skins=True,
    export_morph=True
)
"""
        success, out = self.run_script(py_script)
        if success and os.path.isfile(output_glb_path):
            return True, f"Successfully converted to GLB: {output_glb_path}"
        return False, f"Failed to export GLB: {out}"

    def export_blend_to_fbx(self, blend_path: str, output_fbx_path: str) -> Tuple[bool, str]:
        """Exports a .blend file to FBX using Blender's native FBX exporter."""
        if not self.is_installed:
            return False, "Blender is not installed."

        py_script = f"""
import bpy
bpy.ops.wm.open_mainfile(filepath={repr(blend_path)})
bpy.ops.export_scene.fbx(
    filepath={repr(output_fbx_path)},
    use_selection=False,
    bake_anim=True
)
"""
        success, out = self.run_script(py_script)
        if success and os.path.isfile(output_fbx_path):
            return True, f"Successfully converted to FBX: {output_fbx_path}"
        return False, f"Failed to export FBX: {out}"

    def get_status_report(self) -> Dict[str, Any]:
        """Returns structured diagnostic status dictionary."""
        return {
            "name": "Blender",
            "installed": self.is_installed,
            "executable": self._executable_path,
            "version": self.get_version() if self.is_installed else None,
            "official_url": "https://www.blender.org/download/",
            "winget_id": "BlenderFoundation.Blender"
        }
