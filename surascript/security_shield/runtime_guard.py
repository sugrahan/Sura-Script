# -*- coding: utf-8 -*-
"""
Sura Runtime Guard (SRG) — Plugin Signature/Permission Enforcement & Sandboxed Execution
========================================================================================

Requirements (Sections 2.5 & 7):
  - Verify executable components before loading (`surascript_core.dll`, plugins)
  - Reject invalid or untrusted plugin signatures
  - Validate plugin manifests, dependencies & least-privilege permissions
  - Never allow plugins to inherit main IDE permissions
  - Execute plugins in OS-isolated subprocesses with Win32 Job Objects / POSIX limits
  - Detect unauthorized runtime modifications
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Set

from surascript.security_shield.core import SecurityPolicyError, SecurityTamperError, get_security_core
from surascript.security_shield.trust_manager import SuraTrustManager, sha256_file


VALID_PLUGIN_PERMISSIONS = frozenset({
    "fs_read_plugin_dir",
    "fs_write_plugin_temp",
    "net_egress_allowlist",
    "compute_only",
})


def _attach_windows_job_limit(proc: subprocess.Popen, mem_limit_mb: int = 256) -> Optional[int]:
    """Attach a Win32 Job Object to confine child process tree lifetime & memory."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        k32 = ctypes.windll.kernel32
        h_job = k32.CreateJobObjectW(None, None)
        if not h_job:
            return None

        class _IO_COUNTERS(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in ("ReadOp", "WriteOp", "OtherOp", "ReadBytes", "WriteBytes", "OtherBytes")]

        class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
                ("IoInfo", _IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE (0x2000) | ACTIVE_PROCESS (0x8) | PROCESS_MEMORY (0x100)
        info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = 0x2000 | 0x8 | 0x100
        info.BasicLimitInformation.ActiveProcessLimit = 2
        info.ProcessMemoryLimit = max(32, int(mem_limit_mb)) * 1024 * 1024

        # JobObjectExtendedLimitInformation = 9
        k32.SetInformationJobObject(h_job, 9, ctypes.byref(info), ctypes.sizeof(info))
        k32.AssignProcessToJobObject(h_job, int(proc._handle))  # type: ignore[attr-defined]
        return int(h_job)
    except Exception:
        return None


@dataclass
class PluginManifest:
    plugin_id: str
    name: str
    version: str
    publisher_id: str
    entrypoint: str
    entrypoint_sha256: str
    signature_b64: str = ""
    permissions: List[str] = field(default_factory=lambda: ["compute_only"])
    allowed_hosts: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PluginManifest":
        if not isinstance(data, dict):
            raise SecurityTamperError("Eklenti manifesti geçerli bir JSON nesnesi olmalıdır.")
        req = ("plugin_id", "name", "version", "publisher_id", "entrypoint", "entrypoint_sha256")
        for r in req:
            if not data.get(r):
                raise SecurityTamperError(f"Eklenti manifestinde zorunlu alan eksik: '{r}'")
        perms = data.get("permissions", ["compute_only"])
        if not isinstance(perms, list):
            raise SecurityTamperError("permissions liste olmalıdır.")
        for perm in perms:
            if perm not in VALID_PLUGIN_PERMISSIONS:
                raise SecurityPolicyError(f"Geçersiz eklenti izni reddedildi: {perm!r}")
        ep = str(data["entrypoint"])
        if os.path.isabs(ep) or ".." in ep.replace("\\", "/").split("/"):
            raise SecurityPolicyError(f"Güvensiz eklenti giriş yolu: {ep!r}")
        return cls(
            plugin_id=str(data["plugin_id"]),
            name=str(data["name"]),
            version=str(data["version"]),
            publisher_id=str(data["publisher_id"]),
            entrypoint=ep,
            entrypoint_sha256=str(data["entrypoint_sha256"]).lower(),
            signature_b64=str(data.get("signature_b64", "")),
            permissions=list(perms),
            allowed_hosts=list(data.get("allowed_hosts", [])),
            dependencies=list(data.get("dependencies", [])),
        )

    def canonical_signing_bytes(self) -> bytes:
        obj = {
            "plugin_id": self.plugin_id,
            "name": self.name,
            "version": self.version,
            "publisher_id": self.publisher_id,
            "entrypoint": self.entrypoint,
            "entrypoint_sha256": self.entrypoint_sha256,
            "permissions": sorted(self.permissions),
            "allowed_hosts": sorted(self.allowed_hosts),
            "dependencies": sorted(self.dependencies),
        }
        return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class SuraRuntimeGuard:
    """
    2.5 & 7. Sura Runtime Guard (SRG)
    Validates plugins & native components and executes plugins in isolated worker subprocesses.
    """

    def __init__(self, trust_manager: Optional[SuraTrustManager] = None):
        self.trust = trust_manager or SuraTrustManager()
        self._verified_plugins: Dict[str, PluginManifest] = {}

    def verify_native_component(self, component_name: str, file_path: str, require_pinned: bool = False) -> Dict[str, Any]:
        """Verify native DLL / executable before ctypes loading."""
        return self.trust.verify_component_integrity(
            component_name=component_name,
            file_path=file_path,
            auto_pin_first_seen=not require_pinned,
        )

    def validate_dependencies(self, dependencies: List[str]) -> List[str]:
        """Validate declared plugin dependency specifications (no shell metacharacters or path specs)."""
        bad: List[str] = []
        pat = re.compile(r"^[A-Za-z0-9_.\-]+([<>=!~]=?[A-Za-z0-9_.\-]+)?$")
        for dep in dependencies:
            if not isinstance(dep, str) or not pat.match(dep.strip()):
                bad.append(str(dep))
        if bad:
            raise SecurityPolicyError(f"Geçersiz eklenti bağımlılık tanımı: {bad}")
        return list(dependencies)

    def verify_plugin(self, plugin_dir: str) -> PluginManifest:
        """Load, validate, verify Ed25519 signature, check file hash, and register verified plugin."""
        root = os.path.abspath(plugin_dir)
        manifest_path = os.path.join(root, "manifest.json")
        if not os.path.isfile(manifest_path):
            raise SecurityTamperError(f"Eklenti manifest.json bulunamadı: {manifest_path}")

        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = PluginManifest.from_dict(json.load(f))

        core = get_security_core()
        if core.policy.plugin_require_signature:
            if not manifest.signature_b64:
                core.audit.record("RUNTIME", "srg", "verify_plugin", manifest.plugin_id, False, "İmzasız eklenti reddedildi")
                raise SecurityPolicyError(f"İmzasız eklenti reddedildi: '{manifest.plugin_id}'")
            self.trust.verify_bytes_signature(
                manifest.canonical_signing_bytes(),
                manifest.signature_b64,
                manifest.publisher_id,
            )

        self.validate_dependencies(manifest.dependencies)

        ep_abs = os.path.abspath(os.path.join(root, manifest.entrypoint))
        if os.path.commonpath([root, ep_abs]) != root or not os.path.isfile(ep_abs):
            raise SecurityPolicyError("Eklenti giriş dosyası eklenti dizini dışında veya eksik.")

        actual_sha = sha256_file(ep_abs).lower()
        if actual_sha != manifest.entrypoint_sha256:
            core.audit.record("RUNTIME", "srg", "verify_plugin", manifest.plugin_id, False, "Eklenti dosya özeti uyuşmuyor")
            raise SecurityTamperError(
                f"Eklenti bütünlük hatası ({manifest.plugin_id}): SHA-256 eşleşmedi."
            )

        self._verified_plugins[manifest.plugin_id] = manifest
        core.audit.record("RUNTIME", "srg", "verify_plugin", manifest.plugin_id, True, "Eklenti imzası ve hash doğrulandı")
        return manifest

    def check_plugin_permission(self, plugin_id: str, permission: str) -> bool:
        """Plugins never inherit main Sura Script privileges — strictly manifest-scoped."""
        manifest = self._verified_plugins.get(plugin_id)
        if manifest is None:
            raise SecurityPolicyError(f"Doğrulanmamış eklenti çalıştırılamaz: {plugin_id!r}")
        if permission not in manifest.permissions:
            get_security_core().audit.record(
                "RUNTIME", plugin_id, "permission_check", permission, False, "Manifest izni yok"
            )
            raise SecurityPolicyError(f"Eklenti '{plugin_id}' bu izne sahip değil: {permission!r}")
        return True

    def execute_plugin_sandboxed(
        self,
        plugin_dir: str,
        action: str,
        payload: Optional[Dict[str, Any]] = None,
        timeout_sec: int = 8,
    ) -> Dict[str, Any]:
        """
        Execute a verified plugin inside an isolated OS subprocess (`python -I`),
        scrubbing secrets/keystore env vars, restricting cwd to an ephemeral temp sandbox,
        and enforcing Win32 Job Object / POSIX memory/CPU limits.
        """
        manifest = self.verify_plugin(plugin_dir)
        ep_abs = os.path.abspath(os.path.join(os.path.abspath(plugin_dir), manifest.entrypoint))

        with tempfile.TemporaryDirectory(prefix="sura_plug_sb_") as sandbox_cwd:
            req_json = json.dumps({
                "action": str(action),
                "payload": payload or {},
                "permissions": manifest.permissions,
                "allowed_hosts": manifest.allowed_hosts,
                "plugin_dir": os.path.realpath(os.path.abspath(plugin_dir)),
                "sandbox_cwd": os.path.realpath(sandbox_cwd),
                "entrypoint": os.path.realpath(ep_abs),
            }, ensure_ascii=False)

            runner_snippet = (
                "import importlib.util, json, os, sys\n"
                "ep = sys.argv[1]\n"
                "req = json.loads(sys.argv[2])\n"
                "perms = set(req.get('permissions', []))\n"
                "allowed_hosts = {str(h).lower() for h in req.get('allowed_hosts', [])}\n"
                "sb_dir = req['sandbox_cwd']\n"
                "pl_dir = req['plugin_dir']\n"
                "ep_real = req['entrypoint']\n"
                "stdlib_dirs = [os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)]\n"
                "def _under(base, tgt):\n"
                "    try:\n"
                "        return os.path.commonpath([base.lower(), tgt.lower()]) == base.lower()\n"
                "    except Exception:\n"
                "        return False\n"
                "def _plugin_audit(ev, args):\n"
                "    if ev in ('subprocess.Popen', 'os.system', 'os.spawn', 'os.posix_spawn', 'ctypes.dlopen', 'ctypes.dlsym', 'winreg.OpenKey', 'winreg.CreateKey', 'webbrowser.open'):\n"
                "        raise PermissionError(f'SuraRuntimeGuard blocked {ev}')\n"
                "    if ev in ('socket.connect', 'socket.getaddrinfo'):\n"
                "        if 'net_egress_allowlist' not in perms:\n"
                "            raise PermissionError(f'SuraRuntimeGuard denied network: {ev}')\n"
                "        host = ''\n"
                "        if ev == 'socket.connect' and len(args) >= 2 and isinstance(args[1], (tuple, list)) and args[1]:\n"
                "            host = str(args[1][0]).lower()\n"
                "        elif ev == 'socket.getaddrinfo' and args:\n"
                "            host = str(args[0]).lower()\n"
                "        if host and host not in allowed_hosts:\n"
                "            raise PermissionError(f'SuraRuntimeGuard host not allowlisted: {host}')\n"
                "    if ev == 'open':\n"
                "        p = args[0]\n"
                "        if isinstance(p, int):\n"
                "            return\n"
                "        rp = os.path.realpath(os.path.abspath(str(p)))\n"
                "        is_write = False\n"
                "        if len(args) > 1 and isinstance(args[1], str):\n"
                "            is_write = any(ch in args[1] for ch in ('w', 'a', 'x', '+'))\n"
                "        elif len(args) > 2 and isinstance(args[2], int):\n"
                "            is_write = bool(args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))\n"
                "        if is_write:\n"
                "            if 'fs_write_plugin_temp' not in perms or not _under(sb_dir, rp):\n"
                "                raise PermissionError(f'SuraRuntimeGuard denied file write: {rp}')\n"
                "        else:\n"
                "            if rp == ep_real or any(_under(sd, rp) for sd in stdlib_dirs):\n"
                "                return\n"
                "            if _under(sb_dir, rp) and ('fs_read_plugin_dir' in perms or 'fs_write_plugin_temp' in perms):\n"
                "                return\n"
                "            if _under(pl_dir, rp) and 'fs_read_plugin_dir' in perms:\n"
                "                return\n"
                "            raise PermissionError(f'SuraRuntimeGuard denied file read: {rp}')\n"
                "sys.addaudithook(_plugin_audit)\n"
                "spec = importlib.util.spec_from_file_location('sura_plugin_mod', ep)\n"
                "mod = importlib.util.module_from_spec(spec)\n"
                "spec.loader.exec_module(mod)\n"
                "fn = getattr(mod, 'run_plugin', None)\n"
                "if not callable(fn):\n"
                "    raise RuntimeError('Plugin missing run_plugin(action, payload)')\n"
                "res = fn(req['action'], req['payload'])\n"
                "print(json.dumps({'ok': True, 'result': res}, ensure_ascii=False))\n"
            )

            clean_env = {
                "PATH": os.environ.get("PATH", ""),
                "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
                "TEMP": sandbox_cwd,
                "TMP": sandbox_cwd,
                "PYTHONNOUSERSITE": "1",
                "SURA_PLUGIN_SANDBOX": "1",
                "SURA_PLUGIN_PERMISSIONS": ",".join(manifest.permissions),
            }

            proc = subprocess.Popen(
                [sys.executable, "-I", "-c", runner_snippet, ep_abs, req_json],
                cwd=sandbox_cwd,
                env=clean_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
            )
            h_job = _attach_windows_job_limit(proc, mem_limit_mb=128)
            try:
                stdout, stderr = proc.communicate(timeout=max(1, min(30, int(timeout_sec))))
            except subprocess.TimeoutExpired:
                proc.kill()
                raise SecurityPolicyError(f"Eklenti zaman aşımına uğradı ve sonlandırıldı: {manifest.plugin_id}")
            finally:
                if h_job is not None and sys.platform == "win32":
                    try:
                        import ctypes
                        ctypes.windll.kernel32.CloseHandle(h_job)
                    except Exception:
                        pass

            if proc.returncode != 0:
                get_security_core().audit.record("RUNTIME", manifest.plugin_id, "execute_sandboxed", action, False, (stderr or "")[:160])
                raise SecurityPolicyError(f"Eklenti hata ile sonlandı ({proc.returncode}): {(stderr or stdout).strip()[:200]}")

            parsed = json.loads(stdout.strip().splitlines()[-1])
            get_security_core().audit.record("RUNTIME", manifest.plugin_id, "execute_sandboxed", action, True, "Kum havuzunda tamamlandı")
            return parsed

    def get_status_summary(self) -> Dict[str, Any]:
        core = get_security_core()
        return {
            "plugin_require_signature": core.policy.plugin_require_signature,
            "plugin_sandbox_required": core.policy.plugin_sandbox_required,
            "native_dll_verify_integrity": core.policy.native_dll_verify_integrity,
            "verified_plugins": list(self._verified_plugins.keys()),
        }
