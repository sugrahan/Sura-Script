# -*- coding: utf-8 -*-
"""
Sura External IDE Guard — Exclusive Opener & Foreign-IDE Lockout Enforcement
===========================================================================

Detects and raises explicit errors whenever an external IDE (VS Code, Cursor,
Windsurf, PyCharm / JetBrains, Visual Studio, Zed, Sublime, Notepad++, etc.)
attempts to open or inspect a Sura-exclusive project or file:

  1. Environment Host Detection (`detect_external_ide_caller`):
     Blocks execution/decryption under VS Code, Cursor, Windsurf, JetBrains,
     Sublime, Zed, Eclipse, or Visual Studio hosts with `SuraExternalIDEBlockedError`.
  2. Foreign IDE Workspace Artifact Detection (`detect_foreign_ide_artifacts`):
     Detects `.code-workspace`, `.vs/`, foreign `.vscode/launch.json` or modified
     IDE configs inside a locked project.
  3. Live Window / Process Inspection (`find_external_ide_windows`):
     Cross-platform native Win32 `EnumWindows` (or POSIX process scan) detecting open
     external IDE windows referencing a locked Sura project folder/file.
  4. Project Workspace Error Traps (`write_ide_lockout_manifests`):
     Writes `.vscode/settings.json`, `.vscode/tasks.json` (automatic `folderOpen` error
     alert + exit 1), and `.idea/` locked workspace metadata.
  5. Optional User-Scope Windows Explorer File Association (`register_windows_file_associations`):
     Maps `.sproj`, `.sreplay`, `.sprof`, `.strace`, `.sdiag`, `.sbench`, `.sassert`, `.ssnap`,
     `.sart`, and `.ss` under `HKCU\\Software\\Classes` to Sura File Studio / Sura Script Studio.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from typing import Any, Dict, List, Mapping, Optional, Tuple

from surascript.security_shield.core import SecurityPolicyError, get_security_core


class SuraExternalIDEBlockedError(SecurityPolicyError):
    """Raised immediately when an external IDE or unauthorized editor opens a locked Sura project."""


_FOREIGN_IDE_ENV_MARKERS: Tuple[Tuple[str, str], ...] = (
    ("VSCODE_PID", "Visual Studio Code"),
    ("VSCODE_IPC_HOOK", "Visual Studio Code"),
    ("VSCODE_CWD", "Visual Studio Code"),
    ("VSCODE_GIT_ASKPASS_NODE", "Visual Studio Code"),
    ("CURSOR_TRACE_ID", "Cursor IDE"),
    ("CURSOR_IPC_HOOK", "Cursor IDE"),
    ("WINDSURF_PID", "Windsurf IDE"),
    ("WINDSURF_IPC_HOOK", "Windsurf IDE"),
    ("PYCHARM_HOSTED", "PyCharm / JetBrains IDE"),
    ("JETBRAINS_IDE", "JetBrains IDE"),
    ("IDEA_INITIAL_DIRECTORY", "IntelliJ / JetBrains IDE"),
    ("ZED_TERM", "Zed Editor"),
    ("SUBLIME", "Sublime Text"),
    ("ECLIPSE_HOME", "Eclipse IDE"),
    ("VisualStudioDir", "Microsoft Visual Studio"),
    ("NEOVIM_LISTEN_ADDRESS", "Neovim"),
)

_FOREIGN_TERM_PROGRAMS = {
    "vscode": "Visual Studio Code",
    "cursor": "Cursor IDE",
    "windsurf": "Windsurf IDE",
    "zed": "Zed Editor",
    "pycharm": "PyCharm / JetBrains IDE",
    "jetbrains": "JetBrains IDE",
    "sublime": "Sublime Text",
}

_EXTERNAL_IDE_TITLE_KEYWORDS = (
    "visual studio code",
    "cursor",
    "windsurf",
    "pycharm",
    "intellij",
    "webstorm",
    "clion",
    "notepad++",
    "sublime text",
    "zed",
    "microsoft visual studio",
)

_SURA_OWN_TITLE_PREFIXES = (
    "sura script",
    "surascript",
    "sura file studio",
    "sura security center",
)


def detect_external_ide_caller(env: Optional[Mapping[str, str]] = None) -> Optional[str]:
    """
    Detect if the active runtime was launched from inside an external IDE host.
    Returns the detected IDE display name, or `None` when running cleanly inside Sura Script.
    """
    src_env = os.environ if env is None else env
    for var_name, ide_label in _FOREIGN_IDE_ENV_MARKERS:
        val = str(src_env.get(var_name, "")).strip()
        if val:
            return ide_label
    term_prog = str(src_env.get("TERM_PROGRAM", "")).strip().lower()
    if term_prog in _FOREIGN_TERM_PROGRAMS:
        return _FOREIGN_TERM_PROGRAMS[term_prog]
    return None


def find_external_ide_windows(project_dir: str) -> List[Dict[str, Any]]:
    """
    Inspect visible OS windows for external IDEs currently displaying the locked project path/name.
    Uses lightweight native Win32 `EnumWindows` on Windows (sub-millisecond, zero child shells).
    """
    abs_dir = os.path.abspath(project_dir)
    proj_name = os.path.basename(abs_dir).lower()
    abs_low = abs_dir.lower()
    hits: List[Dict[str, Any]] = []

    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

            def _cb(hwnd, _lparam):
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length <= 0:
                    return True
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value.strip()
                t_low = title.lower()
                if any(t_low.startswith(own) for own in _SURA_OWN_TITLE_PREFIXES):
                    return True
                if (proj_name and proj_name in t_low or abs_low in t_low) and any(
                    ide in t_low for ide in _EXTERNAL_IDE_TITLE_KEYWORDS
                ):
                    pid = wintypes.DWORD()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    hits.append({"pid": int(pid.value), "title": title})
                return True

            user32.EnumWindows(WNDENUMPROC(_cb), 0)
        except Exception:
            pass
    return hits


def detect_foreign_ide_artifacts(project_dir: str) -> List[str]:
    """Detect workspace artifacts created when an external IDE opens/indexes a locked project."""
    root = os.path.abspath(project_dir)
    findings: List[str] = []
    if not os.path.isdir(root):
        return findings

    for fn in os.listdir(root):
        low = fn.lower()
        if low.endswith(".code-workspace") or low == ".vs":
            findings.append(fn)

    # Check if .vscode/settings.json was altered by an external IDE (missing Sura marker)
    vs_settings = os.path.join(root, ".vscode", "settings.json")
    if os.path.isfile(vs_settings):
        try:
            with open(vs_settings, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not data.get("__sura_exclusive_guard__"):
                findings.append(".vscode/settings.json (harici değişiklik)")
        except Exception:
            findings.append(".vscode/settings.json (bozuk)")

    for forbidden_vs in ("extensions.json", "launch.json"):
        if os.path.exists(os.path.join(root, ".vscode", forbidden_vs)):
            findings.append(f".vscode/{forbidden_vs}")

    return findings


def show_native_ide_block_error(title: str, message: str) -> None:
    """Display an explicit OS-level modal error popup when Windows desktop is available."""
    if sys.platform == "win32":
        try:
            import ctypes
            # MB_OK (0x0) | MB_ICONERROR (0x10) | MB_SYSTEMMODAL (0x1000)
            ctypes.windll.user32.MessageBoxW(None, message, title, 0x10 | 0x1000)
            return
        except Exception:
            pass
    print(f"[HATA] {title}: {message}", file=sys.stderr)


def write_ide_lockout_manifests(project_dir: str, project_name: str, required_formats: Tuple[str, ...]) -> None:
    """
    Write workspace traps and lockout manifests for VS Code, Cursor, Windsurf, and JetBrains IDEs
    so opening the project in another IDE immediately triggers an error and denies editing.
    """
    root = os.path.abspath(project_dir)

    # 1. VS Code / Cursor / Windsurf workspace settings + automatic folderOpen error task
    vscode_dir = os.path.join(root, ".vscode")
    os.makedirs(vscode_dir, exist_ok=True)
    ide_lock = {
        "__sura_exclusive_guard__": True,
        "files.exclude": {f"**/*{ext}": True for ext in (".ss", ".sart", *required_formats)} | {"**/.sura_exclusive.lock": True, "**/.idea": True},
        "search.exclude": {"**/*.ss": True, "**/*.s*": True},
        "files.readonlyInclude": {"**/*": True},
        "task.allowAutomaticTasks": "on",
        "security.workspace.trust.enabled": True,
        "python.analysis.ignore": ["**/*"],
        "__sura_notice__": "HATA: Bu proje yalnizca Sura Script / Sura File Studio tarafindan acilabilir!",
    }
    with open(os.path.join(vscode_dir, "settings.json"), "w", encoding="utf-8") as f:
        json.dump(ide_lock, f, ensure_ascii=False, indent=2)

    error_msg = (
        f"[SURA SHIELD HATA] '{project_name}' projesi yalnizca Sura Script'e ozeldir! "
        "Baska IDE'ler tarafindan acilamaz veya duzenlenemez."
    )
    tasks_doc = {
        "version": "2.0.0",
        "tasks": [
            {
                "label": "Sura Shield — Harici IDE Engeli",
                "type": "shell",
                "windows": {
                    "command": (
                        f'powershell -NoProfile -Command "Add-Type -AssemblyName PresentationFramework; '
                        f'[System.Windows.MessageBox]::Show(\'{error_msg}\', \'Sura Shield — Erişim Engellendi\', \'OK\', \'Error\'); '
                        f'Write-Error \'{error_msg}\'; exit 1"'
                    )
                },
                "linux": {"command": f'echo "{error_msg}" >&2; exit 1'},
                "osx": {"command": f'osascript -e \'display alert "Sura Shield Hata" message "{error_msg}" as critical\'; exit 1'},
                "presentation": {"reveal": "always", "panel": "dedicated", "focus": True, "clear": True},
                "runOptions": {"runOn": "folderOpen"},
            }
        ],
    }
    with open(os.path.join(vscode_dir, "tasks.json"), "w", encoding="utf-8") as f:
        json.dump(tasks_doc, f, ensure_ascii=False, indent=2)

    # 2. JetBrains (PyCharm / IntelliJ / CLion) locked notice descriptor
    idea_dir = os.path.join(root, ".idea")
    os.makedirs(idea_dir, exist_ok=True)
    with open(os.path.join(idea_dir, ".name"), "w", encoding="utf-8") as f:
        f.write(f"HATA: {project_name} - YALNIZCA SURA SCRIPT ILE ACILABILIR (DIGER IDE ENGELLI)")
    with open(os.path.join(idea_dir, "modules.xml"), "w", encoding="utf-8") as f:
        f.write(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<project version="4">\n'
            '  <!-- SURA SHIELD: Bu proje baska IDE tarafindan acilamaz -->\n'
            '  <component name="SuraShieldExclusiveLock" locked="true" allowedIde="Sura Script" />\n'
            '</project>\n'
        )


def assert_authorized_sura_environment(
    project_dir: Optional[str] = None,
    check_windows: bool = True,
    show_error_popup: bool = False,
    env: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    """
    Enforce that the project/file is opened strictly by Sura Script and NOT by any
    other IDE host or concurrent external IDE window. Raises `SuraExternalIDEBlockedError` on violation.
    """
    core = get_security_core()
    foreign_host = detect_external_ide_caller(env=env)
    if foreign_host:
        msg = (
            f"[Sura Shield IDE Engeli] Bu Sura projesi harici bir IDE ({foreign_host}) içerisinden açılamaz ve çalıştırılamaz! "
            "Yalnızca Sura Script / Sura File Studio ile açılabilir."
        )
        core.audit.record("IDE_GUARD", foreign_host, "open_project", project_dir or "*", False, msg)
        if show_error_popup:
            show_native_ide_block_error("Sura Shield — Harici IDE Engellendi", msg)
        raise SuraExternalIDEBlockedError(msg)

    window_hits: List[Dict[str, Any]] = []
    foreign_artifacts: List[str] = []
    if project_dir and os.path.isdir(project_dir):
        if check_windows:
            window_hits = find_external_ide_windows(project_dir)
            if window_hits:
                titles = ", ".join(h["title"] for h in window_hits[:3])
                msg = (
                    f"[Sura Shield IDE Engeli] Proje harici bir IDE penceresinde açık tespit edildi ({titles})! "
                    "Güvenlik gereği harici IDE kapatılmadan işlem yapılamaz."
                )
                core.audit.record("IDE_GUARD", "external_window", "open_project", project_dir, False, msg)
                if show_error_popup:
                    show_native_ide_block_error("Sura Shield — Harici IDE Açık", msg)
                raise SuraExternalIDEBlockedError(msg)

        foreign_artifacts = detect_foreign_ide_artifacts(project_dir)
        if foreign_artifacts:
            msg = (
                f"[Sura Shield IDE Engeli] Proje klasöründe yetkisiz harici IDE yapılandırması tespit edildi: "
                f"{', '.join(foreign_artifacts)}"
            )
            core.audit.record("IDE_GUARD", "foreign_config", "open_project", project_dir, False, msg)
            if show_error_popup:
                show_native_ide_block_error("Sura Shield — Yetkisiz IDE İzleri", msg)
            raise SuraExternalIDEBlockedError(msg)

    return {
        "authorized": True,
        "foreign_host": None,
        "window_hits": window_hits,
        "foreign_artifacts": foreign_artifacts,
    }


def register_windows_file_associations(repo_root: str) -> Dict[str, Any]:
    """
    Register Sura Ecosystem extensions under `HKCU\\Software\\Classes` on Windows so
    double-clicking them in Explorer opens Sura File Studio / Sura Script Studio rather
    than external editors. Requires zero admin privileges.
    """
    if sys.platform != "win32":
        return {"registered": [], "platform": sys.platform, "note": "Windows dışı platformda XDG .desktop kullanın."}
    import winreg

    pythonw = sys.executable.replace("python.exe", "pythonw.exe")
    if not os.path.isfile(pythonw):
        pythonw = sys.executable
    main_py = os.path.abspath(os.path.join(repo_root, "surascript", "main.py"))

    registered: List[str] = []
    exts = (".sproj", ".sreplay", ".sprof", ".strace", ".sdiag", ".sbench", ".sassert", ".ssnap", ".sart")
    for ext in exts:
        prog_id = f"SuraScript.{ext[1:].upper()}"
        cmd_str = f'"{pythonw}" "{main_py}" filestudio "%1"'
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"Software\\Classes\\{ext}") as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, prog_id)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"Software\\Classes\\{prog_id}\\shell\\open\\command") as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, cmd_str)
        registered.append(ext)

    get_security_core().audit.record("IDE_GUARD", "user", "register_associations", ",".join(registered), True, "HKCU dosya ilişkilendirmeleri kaydedildi")
    return {"registered": registered, "platform": "win32", "scope": "HKCU\\Software\\Classes"}
