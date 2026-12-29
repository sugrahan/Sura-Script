# -*- coding: utf-8 -*-
"""
Sura AI Gate (SAIG) — Controlled Least-Privilege Layer Between AI Systems & Project Data
========================================================================================

Enforces Section 2.4 & Section 6 requirements:
  - Deny project-wide AI access by default
  - Require explicit file selection (`allow_file` / `set_allowed_files`)
  - Enforce read-only access by default; stage writes pending explicit human approval
  - Block direct access to Vault keys, signing keys, credentials, or system files
  - Redact secrets, API keys, private keys & container headers before AI transmission
  - Require explicit external transmission approval & host allowlisting
  - Execute AI analysis/helper workers in an OS-isolated subprocess over staged copies
  - Validate AI-generated output as untrusted input before execution
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse

from surascript.security_shield.core import (
    SecurityPolicyError,
    get_security_core,
    redact_sensitive_text,
)
from surascript.security_shield.runtime_guard import _attach_windows_job_limit


ALLOWED_AI_PROVIDERS_EGRESS = {
    "openai": ("api.openai.com",),
    "anthropic": ("api.anthropic.com",),
    "google": ("generativelanguage.googleapis.com",),
    "evren": ("evren-llmapi.ssyz.org.tr",),
    "custom": ("localhost", "127.0.0.1"),
}

_FORBIDDEN_FILE_PATTERNS = (
    ".keystore",
    ".store_kek",
    ".shsb_soft",
    "credentials.enc.json",
    "vault_registry.json",
    "keys_store.json",
    "shield_policy.json",
    "sura_shield_audit.jsonl",
    "trusted_publishers.json",
    "component_pins.json",
    ".sura_exclusive.lock",
    "id_rsa",
    "id_ed25519",
)
_FORBIDDEN_EXTS = frozenset({".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".env"})


@dataclass
class AIWriteProposal:
    proposal_id: str
    target_path: str
    new_content: str
    rationale: str
    diff_bytes: int
    status: str = "pending"  # "pending" | "approved" | "rejected" | "applied"


def redact_project_content_for_ai(text: str) -> str:
    """Redact API keys, private keys, tokens, URL credentials, and encrypted container blobs."""
    out = redact_sensitive_text(text)
    out = re.sub(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})\b", "[REDACTED:TOKEN]", out)
    out = re.sub(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", r"\1[REDACTED:BEARER]", out, flags=re.IGNORECASE)
    out = re.sub(r"(https?://)[^/\s:@]+:[^/\s@]+@", r"\1[REDACTED]@", out, flags=re.IGNORECASE)
    out = re.sub(r"SURAVAULT[A-Za-z0-9+/=:\-_]{8,}", "[REDACTED:SURAVAULT_CONTAINER]", out)
    out = re.sub(r"SURAEXCL1:[A-Za-z0-9+/=:\-_]{8,}", "[REDACTED:SURAEXCL_BLOB]", out)
    out = re.sub(r"SURADRM:V\d:[A-Za-z0-9+/=:\-_]{8,}", "[REDACTED:SURADRM_BLOB]", out)
    return out


class SuraAIGate:
    """
    2.4 & 6. Sura AI Gate (SAIG)
    Strict least-privilege, read-only, secret-redacting, OS-isolated gate for AI access.
    """

    def __init__(self, project_dir: Optional[str] = None):
        self.project_dir = os.path.abspath(project_dir) if project_dir else None
        self._allowed_files: Set[str] = set()
        self._approved_egress_providers: Set[str] = set()
        self._pending_proposals: Dict[str, AIWriteProposal] = {}
        self._access_history: List[Dict[str, Any]] = []

    def set_project_dir(self, project_dir: str) -> None:
        self.project_dir = os.path.abspath(project_dir)
        self._allowed_files.clear()

    def _is_forbidden_sensitive_path(self, abs_path: str) -> bool:
        for cand in (os.path.abspath(abs_path), os.path.realpath(abs_path)):
            low = cand.lower().replace("\\", "/")
            name = os.path.basename(low)
            _, ext = os.path.splitext(name)
            if ext in _FORBIDDEN_EXTS or name.startswith(".env"):
                return True
            if any(sub in low for sub in ("/.surascript/keystore/", "/.surascript/trust/", "/.surascript/security/", "/.sura_recovery/")):
                return True
            if any(tok in name for tok in _FORBIDDEN_FILE_PATTERNS):
                return True
        return False

    def allow_file(self, path: str) -> str:
        """Explicitly authorize read-only AI access to a single non-sensitive file."""
        abs_p = os.path.abspath(path)
        real_p = os.path.realpath(abs_p)
        if not os.path.isfile(real_p):
            raise FileNotFoundError(f"Dosya bulunamadı: {abs_p}")
        if self._is_forbidden_sensitive_path(real_p):
            get_security_core().audit.record("AI_GATE", "saig", "allow_file", abs_p, False, "Hassas kimlik/anahtar dosyası AI erişimine kapalı")
            raise SecurityPolicyError(f"Anahtar/kimlik dosyası AI erişimine açılamaz: {abs_p}")
        if self.project_dir:
            real_proj = os.path.realpath(self.project_dir)
            if os.path.commonpath([real_proj, real_p]) != real_proj:
                raise SecurityPolicyError("Seçilen dosya (veya symlink hedefi) aktif proje sınırı dışında.")
        self._allowed_files.add(abs_p)
        get_security_core().audit.record("AI_GATE", "saig", "allow_file", abs_p, True, "Kullanıcı tarafından açık AI dosya seçimi")
        return abs_p

    def revoke_file(self, path: str) -> None:
        self._allowed_files.discard(os.path.abspath(path))

    def list_allowed_files(self) -> List[str]:
        return sorted(self._allowed_files)

    def read_selected_file(self, path: str, actor: str = "ai_assistant") -> str:
        """Read ONLY an explicitly selected file, automatically redacting any embedded secrets."""
        abs_p = os.path.abspath(path)
        core = get_security_core()

        if self._is_forbidden_sensitive_path(abs_p):
            core.audit.record("AI_GATE", actor, "read_file", abs_p, False, "Hassas dosya engellendi")
            raise SecurityPolicyError(f"AI aracı hassas dosyaya erişemez: {abs_p}")

        if core.policy.ai_require_explicit_files and abs_p not in self._allowed_files:
            core.audit.record("AI_GATE", actor, "read_file", abs_p, False, "Açık dosya seçimi yok (Default-Deny)")
            raise SecurityPolicyError(
                f"AI Erişim Reddi: '{os.path.basename(abs_p)}' açıkça seçilmediği için okunamaz."
            )

        with open(abs_p, "rb") as f:
            raw = f.read(512 * 1024)
        # Refuse encrypted containers unless explicitly unlocked via Sura File Guard
        if raw.startswith((b"SURAVAULT", b"SURAEXCL1:", b"SURADRM:")):
            core.audit.record("AI_GATE", actor, "read_file", abs_p, False, "Şifreli kasa AI'ya ham verilemez")
            raise SecurityPolicyError("Şifreli kasa/konteyner ham içeriği AI bağlamına aktarılamaz.")

        redacted = redact_project_content_for_ai(raw.decode("utf-8", errors="replace"))
        ev = core.audit.record("AI_GATE", actor, "read_selected_file", abs_p, True, "Salt-okunur maskeli okuma")
        self._access_history.append(ev)
        return redacted

    def propose_file_write(self, target_path: str, new_content: str, rationale: str = "") -> AIWriteProposal:
        """
        AI cannot write project files directly (read-only by default).
        Creates an explicit approval request that a human must approve before execution.
        """
        abs_p = os.path.abspath(target_path)
        if self._is_forbidden_sensitive_path(abs_p):
            raise SecurityPolicyError("Hassas kimlik/anahtar dosyası için değişiklik önerisi dahi oluşturulamaz.")
        if self.project_dir and os.path.commonpath([self.project_dir, abs_p]) != self.project_dir:
            raise SecurityPolicyError("AI değişiklik önerisi proje sınırı dışına çıkamaz.")

        pid = f"prop_{uuid.uuid4().hex[:10]}"
        prop = AIWriteProposal(
            proposal_id=pid,
            target_path=abs_p,
            new_content=str(new_content),
            rationale=str(rationale),
            diff_bytes=len(str(new_content).encode("utf-8")),
            status="pending",
        )
        self._pending_proposals[pid] = prop
        get_security_core().audit.record("AI_GATE", "ai_assistant", "propose_write", abs_p, True, f"İnsan onayı bekleniyor ({pid})")
        return prop

    def approve_and_apply_write(self, proposal_id: str, approved_by_user: bool) -> str:
        """Apply a staged AI write proposal ONLY when explicitly approved by the human user."""
        prop = self._pending_proposals.get(proposal_id)
        if prop is None:
            raise SecurityPolicyError(f"Yazma önerisi bulunamadı: {proposal_id}")
        if not approved_by_user:
            prop.status = "rejected"
            get_security_core().audit.record("AI_GATE", "user", "reject_write", prop.target_path, False, "Kullanıcı AI yazmasını reddetti")
            raise SecurityPolicyError("AI dosya değişikliği kullanıcı tarafından onaylanmadı.")
        if prop.target_path not in self._allowed_files:
            raise SecurityPolicyError("Hedef dosya AI izin listesinde değil.")

        prop.status = "approved"
        os.makedirs(os.path.dirname(prop.target_path), exist_ok=True)
        with open(prop.target_path, "w", encoding="utf-8") as f:
            f.write(prop.new_content)
        prop.status = "applied"
        get_security_core().audit.record("AI_GATE", "user", "apply_write", prop.target_path, True, f"Kullanıcı onayıyla uygulandı ({proposal_id})")
        return prop.target_path

    def approve_external_provider(self, provider: str, approved: bool = True) -> None:
        prov = str(provider).lower().strip()
        if approved:
            self._approved_egress_providers.add(prov)
        else:
            self._approved_egress_providers.discard(prov)
        get_security_core().audit.record("AI_GATE", "user", "egress_approval", prov, approved, "Dış veri aktarımı izni güncellendi")

    def validate_egress(
        self,
        provider: str,
        endpoint_url: str,
        user_approved: Optional[bool] = None,
    ) -> str:
        """
        Enforce strict TLS + egress host allowlist + SSRF private-IP block + user transmission approval.
        """
        core = get_security_core()
        prov = str(provider or "").lower().strip()
        raw_url = str(endpoint_url).strip()
        if any(ord(c) < 32 or ord(c) == 127 for c in raw_url):
            raise SecurityPolicyError("AI URL içinde yasaklı kontrol karakteri (CRLF/Null) tespit edildi.")
        parsed = urlparse(raw_url)
        if parsed.username or parsed.password:
            raise SecurityPolicyError("AI URL içinde gömülü kimlik bilgisi (@) kullanılamaz.")
        scheme = parsed.scheme.lower()
        host = (parsed.hostname or "").lower()

        is_approved = (prov in self._approved_egress_providers) if user_approved is None else bool(user_approved)
        if core.policy.ai_require_egress_approval and not is_approved:
            core.audit.record("AI_GATE", "saig", "egress", f"{prov}:{host}", False, "Dış veri aktarımı kullanıcı tarafından onaylanmadı")
            raise SecurityPolicyError(f"Dış AI sağlayıcısına ('{prov}') veri aktarımı için açık kullanıcı onayı gereklidir.")

        def _check_non_loopback_ip(ip_str: str) -> None:
            ip_obj = ipaddress.ip_address(ip_str)
            if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
                ip_obj = ip_obj.ipv4_mapped
            if ip_obj.is_private or ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_reserved or ip_obj.is_unspecified:
                raise SecurityPolicyError(f"Özel ağ/metadata adresine SSRF engellendi: {ip_str}")

        allowed_hosts = ALLOWED_AI_PROVIDERS_EGRESS.get(prov, ())
        if prov != "custom":
            if scheme != "https":
                raise SecurityPolicyError(f"Güvenlik ihlali: '{prov}' sağlayıcısı yalnızca HTTPS zorunludur.")
            if host not in allowed_hosts:
                raise SecurityPolicyError(f"Allowlist dışı AI sunucusu engellendi: '{host}'")
        else:
            if scheme not in ("http", "https"):
                raise SecurityPolicyError("Geçersiz custom AI protokolü.")
            if host not in ("localhost", "127.0.0.1", "::1"):
                try:
                    _check_non_loopback_ip(host)
                except ValueError:
                    try:
                        for _f, _t, _p, _c, sa in socket.getaddrinfo(host, None):
                            if sa:
                                _check_non_loopback_ip(sa[0])
                    except OSError:
                        pass

        core.audit.record("AI_GATE", "saig", "egress", f"{prov}:{host}", True, "Dış AI aktarımı doğrulandı")
        return endpoint_url

    def run_isolated_ai_analysis(self, python_analyzer_code: str, timeout_sec: int = 8) -> Dict[str, Any]:
        """
        Execute an AI analysis helper in an OS-isolated child subprocess (`python -I`):
          - Staging directory contains ONLY read-only sanitized copies of `_allowed_files`
          - Environment is scrubbed (zero keystore, credentials, or user home access)
          - Immutable `sys.addaudithook` confines file reads to `STAGE_DIR` (+ stdlib) and blocks net/exec/writes
          - Attached to Win32 Job Object limits on Windows
        """
        with tempfile.TemporaryDirectory(prefix="sura_ai_iso_") as stage_dir:
            staged_files: List[str] = []
            for fpath in sorted(self._allowed_files):
                try:
                    safe_txt = self.read_selected_file(fpath, actor="ai_isolated_worker")
                except Exception:
                    continue
                rel_name = os.path.basename(fpath)
                dst = os.path.join(stage_dir, rel_name)
                with open(dst, "w", encoding="utf-8") as sf:
                    sf.write(safe_txt)
                staged_files.append(rel_name)

            wrapper = (
                "import ast, json, os, sys\n"
                "STAGE = os.path.realpath(os.getcwd())\n"
                "FILES = json.loads(sys.argv[1])\n"
                "CODE = sys.argv[2]\n"
                "tree = ast.parse(CODE, mode='exec')\n"
                "for node in ast.walk(tree):\n"
                "    if isinstance(node, ast.Attribute) and str(node.attr).startswith('_'):\n"
                "        raise PermissionError(f'SuraAIGate blocked dunder attribute: {node.attr}')\n"
                "    if isinstance(node, ast.Name) and str(node.id).startswith('__'):\n"
                "        raise PermissionError(f'SuraAIGate blocked dunder identifier: {node.id}')\n"
                "stdlib_dirs = [os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)]\n"
                "def _under(base, tgt):\n"
                "    try:\n"
                "        return os.path.commonpath([base.lower(), tgt.lower()]) == base.lower()\n"
                "    except Exception:\n"
                "        return False\n"
                "def _ai_audit(ev, args):\n"
                "    if ev in ('subprocess.Popen', 'os.system', 'os.spawn', 'os.posix_spawn', 'ctypes.dlopen', 'ctypes.dlsym', 'socket.connect', 'socket.getaddrinfo', 'winreg.OpenKey', 'webbrowser.open'):\n"
                "        raise PermissionError(f'SuraAIGate blocked {ev}')\n"
                "    if ev == 'open':\n"
                "        p = args[0]\n"
                "        if isinstance(p, int):\n"
                "            return\n"
                "        rp = os.path.realpath(os.path.abspath(str(p)))\n"
                "        is_write = (len(args) > 1 and isinstance(args[1], str) and any(c in args[1] for c in ('w','a','x','+'))) or (len(args) > 2 and isinstance(args[2], int) and bool(args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)))\n"
                "        if is_write:\n"
                "            raise PermissionError(f'SuraAIGate read-only mode blocked write: {rp}')\n"
                "        if not (_under(STAGE, rp) or any(_under(sd, rp) for sd in stdlib_dirs)):\n"
                "            raise PermissionError(f'SuraAIGate blocked out-of-stage read: {rp}')\n"
                "sys.addaudithook(_ai_audit)\n"
                "ns = {'STAGE_DIR': STAGE, 'ALLOWED_FILES': FILES, 'RESULT': None}\n"
                "exec(compile(tree, '<ai_isolated>', 'exec'), {'__builtins__': __builtins__}, ns)\n"
                "print(json.dumps({'ok': True, 'result': ns.get('RESULT')}, ensure_ascii=False))\n"
            )
            clean_env = {
                "PATH": os.environ.get("PATH", ""),
                "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
                "TEMP": stage_dir,
                "TMP": stage_dir,
                "PYTHONNOUSERSITE": "1",
                "SURA_AI_ISOLATED": "1",
            }
            proc = subprocess.Popen(
                [sys.executable, "-I", "-c", wrapper, json.dumps(staged_files), python_analyzer_code],
                cwd=stage_dir,
                env=clean_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
            )
            h_job = _attach_windows_job_limit(proc, mem_limit_mb=128)
            try:
                stdout, stderr = proc.communicate(timeout=max(1, min(20, int(timeout_sec))))
            except subprocess.TimeoutExpired:
                proc.kill()
                raise SecurityPolicyError("Yalıtılmış AI işlemi zaman aşımına uğradı.")
            finally:
                if h_job is not None and sys.platform == "win32":
                    try:
                        import ctypes
                        ctypes.windll.kernel32.CloseHandle(h_job)
                    except Exception:
                        pass

            if proc.returncode != 0:
                raise SecurityPolicyError(f"AI yalıtım süreci hatası: {(stderr or stdout).strip()[:200]}")
            return json.loads(stdout.strip().splitlines()[-1])

    def get_access_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        return self._access_history[-max(1, int(limit)) :]

    def get_pending_proposals(self) -> List[Dict[str, Any]]:
        return [asdict(p) for p in self._pending_proposals.values() if p.status == "pending"]

    def get_status_summary(self) -> Dict[str, Any]:
        return {
            "default_deny": True,
            "read_only_default": True,
            "allowed_files_count": len(self._allowed_files),
            "approved_providers": sorted(self._approved_egress_providers),
            "pending_write_proposals": len(self.get_pending_proposals()),
            "access_events_count": len(self._access_history),
        }
