"""
Official Linux Platform Support for SuraScript Studio & Standalone Packaging.
Handles cross-platform desktop font resolution, XDG .desktop entry generation,
PyInstaller / portable AppDir Linux bundling, and OS environment diagnostics.
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple


def is_linux() -> bool:
    return sys.platform.startswith("linux")


def is_macos() -> bool:
    return sys.platform == "darwin"


def is_windows() -> bool:
    return sys.platform == "win32"


def ui_font(size: int = 9, weight: str = "normal", mono: bool = False) -> Tuple[Any, ...]:
    """Returns crisp cross-platform native typography (macOS / Linux / Windows)."""
    if is_macos():
        family = "SF Mono" if mono else "SF Pro Text"
    elif is_linux():
        family = "DejaVu Sans Mono" if mono else "DejaVu Sans"
    else:
        family = "Consolas" if mono else "Segoe UI"
    if weight == "bold":
        return (family, size, "bold")
    if weight == "italic":
        return (family, size, "italic")
    return (family, size)


def open_path_cross_platform(path: str) -> bool:
    """Opens a file or folder safely on Windows, Linux (xdg-open), and macOS (open)."""
    target = os.path.abspath(path)
    try:
        if is_windows():
            os.startfile(target)  # type: ignore[attr-defined]
            return True
        if is_macos():
            subprocess.Popen(["open", target])
            return True
        subprocess.Popen(["xdg-open", target])
        return True
    except Exception:
        return False


def detect_display_server() -> str:
    if is_windows():
        return "win32"
    if is_macos():
        return "cocoa"
    if os.environ.get("WAYLAND_DISPLAY"):
        return "wayland"
    if os.environ.get("DISPLAY"):
        return "x11"
    return "headless"


def get_linux_support_report() -> Dict[str, Any]:
    """Audits local platform readiness for running and building SuraScript on Linux."""
    tools = {
        "python3": sys.executable,
        "xdg-open": shutil.which("xdg-open"),
        "pyinstaller": shutil.which("pyinstaller"),
        "appimagetool": shutil.which("appimagetool"),
        "dpkg-deb": shutil.which("dpkg-deb"),
        "glxinfo": shutil.which("glxinfo"),
    }
    deps: Dict[str, bool] = {}
    for mod in ("tkinter", "pyglet", "pygame", "PIL", "numpy"):
        try:
            __import__(mod)
            deps[mod] = True
        except Exception:
            deps[mod] = False

    return {
        "platform": sys.platform,
        "is_linux": is_linux(),
        "display_server": detect_display_server(),
        "tools": tools,
        "python_modules": deps,
        "linux_desktop_standard": "XDG FreeDesktop.org v1.0",
    }


def generate_linux_desktop_entry(
    app_name: str,
    exec_cmd: str,
    icon_path: str = "",
    comment: str = "SuraScript 2D & 3D Game Studio",
    categories: str = "Development;Game;IDE;",
    terminal: bool = False,
) -> str:
    """Generates a valid Freedesktop `.desktop` launcher entry."""
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        "Version=1.0",
        f"Name={app_name}",
        f"Comment={comment}",
        f"Exec={exec_cmd}",
        f"Terminal={'true' if terminal else 'false'}",
        f"Categories={categories}",
        "StartupWMClass=SuraScript",
    ]
    if icon_path:
        lines.append(f"Icon={icon_path}")
    return "\n".join(lines) + "\n"


def install_linux_desktop_shortcut(repo_root: Optional[str] = None) -> str:
    """Writes `~/.local/share/applications/surascript.desktop` on Linux (or target folder)."""
    root = os.path.abspath(repo_root or os.path.join(os.path.dirname(__file__), ".."))
    main_py = os.path.join(root, "surascript", "main.py")
    icon_png = os.path.join(root, "surascript", "assets", "surascript_logo.png")
    content = generate_linux_desktop_entry(
        app_name="SuraScript Game Studio",
        exec_cmd=f'"{sys.executable}" "{main_py}" editor',
        icon_path=icon_png if os.path.isfile(icon_png) else "applications-games",
    )
    apps_dir = os.path.expanduser(os.path.join("~", ".local", "share", "applications"))
    os.makedirs(apps_dir, exist_ok=True)
    desktop_path = os.path.join(apps_dir, "surascript.desktop")
    with open(desktop_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    try:
        os.chmod(desktop_path, os.stat(desktop_path).st_mode | stat.S_IXUSR)
    except Exception:
        pass
    return desktop_path


def package_linux_bundle(
    script_or_project_path: str,
    output_dir: Optional[str] = None,
    app_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Packages a SuraScript game or project into a self-contained Linux AppDir bundle
    containing compiled `.sart` runtime bundles, runtime engine, launcher `.sh`,
    and XDG `.desktop` manifest.
    """
    target = os.path.abspath(script_or_project_path)
    if not os.path.exists(target):
        raise FileNotFoundError(f"Hedef bulunamadı: {target}")

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    stem = app_name or (os.path.basename(target) if os.path.isdir(target) else os.path.splitext(os.path.basename(target))[0])
    safe_stem = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in stem).strip("_") or "SuraGame"

    out_base = os.path.abspath(output_dir or os.path.join(repo_root, "dist"))
    bundle_dir = os.path.join(out_base, f"{safe_stem}_Linux_AppDir")
    if os.path.exists(bundle_dir):
        shutil.rmtree(bundle_dir, ignore_errors=True)
    os.makedirs(bundle_dir, exist_ok=True)

    # Copy core runtime engine (exclude bloat/tests/holobench)
    shutil.copytree(
        os.path.join(repo_root, "surascript"),
        os.path.join(bundle_dir, "surascript"),
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "holobench", "dist"),
        dirs_exist_ok=True,
    )

    source_dir = target if os.path.isdir(target) else os.path.dirname(target)
    main_ss = os.path.join(bundle_dir, "main.ss")
    if os.path.isfile(target):
        shutil.copy2(target, main_ss)
    else:
        cand = os.path.join(target, "main.ss")
        if os.path.isfile(cand):
            shutil.copy2(cand, main_ss)
        else:
            for fn in os.listdir(target):
                if fn.endswith(".ss"):
                    shutil.copy2(os.path.join(target, fn), main_ss)
                    break

    # Copy adjacent assets if present
    src_assets = os.path.join(source_dir, "assets")
    if os.path.isdir(src_assets):
        shutil.copytree(src_assets, os.path.join(bundle_dir, "assets"), dirs_exist_ok=True)

    # Compile all .sart project behavior trees into compiled runtime bundle
    from surascript.engine.sart import SartCompiler
    compiled_sart = SartCompiler.compile_project_sart_files(
        source_dir, os.path.join(bundle_dir, "assets", "sart_runtime")
    )

    # Create POSIX LF AppRun shell script
    app_run = os.path.join(bundle_dir, "AppRun")
    launcher_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"\n'
        'export PYTHONPATH="${HERE}:${PYTHONPATH:-}"\n'
        'exec python3 "${HERE}/surascript/main.py" play "${HERE}/main.ss" "$@"\n'
    )
    with open(app_run, "w", encoding="utf-8", newline="\n") as f:
        f.write(launcher_sh)
    try:
        os.chmod(app_run, os.stat(app_run).st_mode | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP)
    except Exception:
        pass

    # Desktop entry
    desktop_path = os.path.join(bundle_dir, f"{safe_stem}.desktop")
    with open(desktop_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(generate_linux_desktop_entry(app_name=stem, exec_cmd="AppRun", categories="Game;"))

    return {
        "bundle_dir": bundle_dir,
        "apprun_path": app_run,
        "desktop_path": desktop_path,
        "compiled_sart_count": len(compiled_sart),
    }
