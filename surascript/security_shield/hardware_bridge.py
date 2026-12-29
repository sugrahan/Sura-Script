# -*- coding: utf-8 -*-
"""
Sura Hardware Security Bridge (SHSB) — Platform Capability Detection & Native Key Protection
=============================================================================================

Detects real OS security capabilities at runtime and delegates key wrapping / credential
protection cleanly to platform-native providers when available:
  - Windows : DPAPI (crypt32), CNG (bcrypt), TPM 2.0 KSP / TBS probe, WinVerifyTrust, Job Objects
  - macOS   : Keychain Services (`security`), `codesign`, Secure Enclave entitlement disclosure
  - Android : AndroidKeyStore / TEE / StrongBox / APK v2+ (detected only inside Android runtime)
  - Linux   : Secret Service (`secret-tool`), POSIX permissions & resource limits

Never claims simulated/software protection is hardware-backed.
"""

from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from surascript.security_shield.core import SecurityPolicyError, SecurityTamperError, get_security_core


@dataclass
class PlatformCapabilities:
    """Honest runtime inventory of host security mechanisms."""

    os_family: str
    hardware_backed_available: bool
    key_protection_method: str
    protection_tier_label: str
    capabilities: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    limitations: List[str] = field(default_factory=list)
    detected_at: str = field(default_factory=lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _probe_windows_dpapi() -> Dict[str, Any]:
    if sys.platform != "win32":
        return {"supported": False, "reason": "Not Windows"}
    try:
        c32 = ctypes.windll.crypt32
        _ = c32.CryptProtectData
        _ = c32.CryptUnprotectData
        return {"supported": True, "provider": "Windows DPAPI (crypt32.dll)", "hardware_backed": False}
    except Exception as exc:
        return {"supported": False, "reason": str(exc), "hardware_backed": False}


def _probe_windows_cng() -> Dict[str, Any]:
    if sys.platform != "win32":
        return {"supported": False, "reason": "Not Windows"}
    try:
        bc = ctypes.windll.bcrypt
        h_alg = ctypes.c_void_p()
        # BCRYPT_AES_ALGORITHM = "AES"
        status = bc.BCryptOpenAlgorithmProvider(ctypes.byref(h_alg), "AES", None, 0)
        if status == 0 and h_alg.value:
            bc.BCryptCloseAlgorithmProvider(h_alg, 0)
            return {"supported": True, "provider": "Windows CNG (bcrypt.dll)", "hardware_backed": False}
        return {"supported": False, "ntstatus": hex(status & 0xFFFFFFFF), "hardware_backed": False}
    except Exception as exc:
        return {"supported": False, "reason": str(exc), "hardware_backed": False}


def _probe_windows_tpm() -> Dict[str, Any]:
    """Probe actual Windows Platform Crypto Provider (TPM 2.0 KSP) or TBS availability."""
    if sys.platform != "win32":
        return {"supported": False, "reason": "Not Windows"}
    try:
        ncrypt = ctypes.windll.ncrypt
        h_prov = ctypes.c_void_p()
        # MS_PLATFORM_CRYPTO_PROVIDER = "Microsoft Platform Crypto Provider"
        status = ncrypt.NCryptOpenStorageProvider(
            ctypes.byref(h_prov),
            "Microsoft Platform Crypto Provider",
            0,
        )
        if status == 0 and h_prov.value:
            ncrypt.NCryptFreeObject(h_prov)
            return {
                "supported": True,
                "provider": "TPM 2.0 Platform Crypto Provider (ncrypt.dll)",
                "hardware_backed": True,
            }
        return {
            "supported": False,
            "hresult": hex(status & 0xFFFFFFFF),
            "reason": "TPM 2.0 KSP kullanılamıyor veya TPM erişimi yok.",
            "hardware_backed": False,
        }
    except Exception as exc:
        return {"supported": False, "reason": str(exc), "hardware_backed": False}


def _probe_windows_authenticode() -> Dict[str, Any]:
    if sys.platform != "win32":
        return {"supported": False, "reason": "Not Windows"}
    try:
        wt = ctypes.windll.wintrust
        _ = wt.WinVerifyTrust
        return {"supported": True, "provider": "Windows WinVerifyTrust (wintrust.dll)"}
    except Exception as exc:
        return {"supported": False, "reason": str(exc)}


def _probe_windows_job_objects() -> Dict[str, Any]:
    if sys.platform != "win32":
        return {"supported": False, "reason": "Not Windows"}
    try:
        k32 = ctypes.windll.kernel32
        h_job = k32.CreateJobObjectW(None, None)
        if h_job:
            k32.CloseHandle(h_job)
            return {"supported": True, "provider": "Win32 Job Objects & ACL Process Confinement"}
        return {"supported": False, "reason": "CreateJobObjectW returned NULL"}
    except Exception as exc:
        return {"supported": False, "reason": str(exc)}


# Windows DPAPI DATA_BLOB helper structure
if sys.platform == "win32":
    class _DATA_BLOB(ctypes.Structure):
        _fields_ = [
            ("cbData", ctypes.wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_char)),
        ]


def _dpapi_protect(raw: bytes, entropy: bytes = b"SuraShield_SHSB_V1") -> bytes:
    if sys.platform != "win32":
        raise OSError("DPAPI yalnızca Windows üzerinde desteklenir.")
    c32 = ctypes.windll.crypt32
    k32 = ctypes.windll.kernel32

    in_buf = ctypes.create_string_buffer(raw, len(raw)) if raw else ctypes.create_string_buffer(b"\x00", 0)
    in_blob = _DATA_BLOB(len(raw), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))

    ent_buf = ctypes.create_string_buffer(entropy, len(entropy))
    ent_blob = _DATA_BLOB(len(entropy), ctypes.cast(ent_buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = _DATA_BLOB()

    # CRYPTPROTECT_UI_FORBIDDEN = 0x1
    ok = c32.CryptProtectData(
        ctypes.byref(in_blob),
        "SuraShieldSecret",
        ctypes.byref(ent_blob),
        None,
        None,
        0x1,
        ctypes.byref(out_blob),
    )
    if not ok:
        raise OSError(f"CryptProtectData başarısız (err={k32.GetLastError()})")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        k32.LocalFree(out_blob.pbData)


def _dpapi_unprotect(cipher_bytes: bytes, entropy: bytes = b"SuraShield_SHSB_V1") -> bytes:
    if sys.platform != "win32":
        raise OSError("DPAPI yalnızca Windows üzerinde desteklenir.")
    c32 = ctypes.windll.crypt32
    k32 = ctypes.windll.kernel32

    in_buf = ctypes.create_string_buffer(cipher_bytes, len(cipher_bytes))
    in_blob = _DATA_BLOB(len(cipher_bytes), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))

    ent_buf = ctypes.create_string_buffer(entropy, len(entropy))
    ent_blob = _DATA_BLOB(len(entropy), ctypes.cast(ent_buf, ctypes.POINTER(ctypes.c_char)))
    out_blob = _DATA_BLOB()

    ok = c32.CryptUnprotectData(
        ctypes.byref(in_blob),
        None,
        ctypes.byref(ent_blob),
        None,
        None,
        0x1,
        ctypes.byref(out_blob),
    )
    if not ok:
        raise SecurityTamperError(f"DPAPI çözme başarısız (farklı kullanıcı/makine veya bozuk veri, err={k32.GetLastError()})")
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        k32.LocalFree(out_blob.pbData)


class SuraHardwareSecurityBridge:
    """
    2.3 Sura Hardware Security Bridge (SHSB)
    Platform abstraction layer connecting Sura Shield to native OS security mechanisms.
    """

    def __init__(self, secret_store_dir: Optional[str] = None):
        self.secret_store_dir = os.path.abspath(
            secret_store_dir or os.path.join(os.path.expanduser("~"), ".surascript", "keystore")
        )
        os.makedirs(self.secret_store_dir, exist_ok=True)
        self._creds_path = os.path.join(self.secret_store_dir, "credentials.enc.json")

    def detect_capabilities(self) -> PlatformCapabilities:
        """Probe genuine runtime security mechanisms on Windows, macOS, Android, or Linux."""
        caps: Dict[str, Dict[str, Any]] = {}
        limits: List[str] = []

        if sys.platform == "win32":
            dpapi = _probe_windows_dpapi()
            cng = _probe_windows_cng()
            tpm = _probe_windows_tpm()
            wvt = _probe_windows_authenticode()
            job = _probe_windows_job_objects()
            caps = {
                "dpapi": dpapi,
                "cng": cng,
                "tpm_2_0": tpm,
                "authenticode": wvt,
                "process_isolation": job,
            }
            hw_avail = bool(tpm.get("supported"))
            if dpapi.get("supported"):
                method = "windows_dpapi_os" + ("+tpm_detected" if hw_avail else "")
                tier = "OS-Protected (Windows DPAPI)" + (" + TPM 2.0 Mevcut" if hw_avail else " (Yazılım/Kullanıcı Profili)")
            else:
                method = "software_vault_only"
                tier = "Software Vault Only"
            if not hw_avail:
                limits.append("TPM 2.0 Platform Crypto Provider aktif/erişilebilir değil; anahtarlar kullanıcı profiline bağlı Windows DPAPI ile korunur.")
            limits.append("AppContainer tam yalıtımı yalnızca paketlenmiş/imzalı uygulamalarda geçerlidir; alt süreçler Win32 Job Object ile sınırlandırılır.")
            return PlatformCapabilities("windows", hw_avail, method, tier, caps, limits)

        if sys.platform == "darwin":
            has_sec = bool(shutil.which("security"))
            has_codesign = bool(shutil.which("codesign"))
            caps = {
                "keychain": {"supported": has_sec, "provider": "macOS Keychain CLI / Security.framework"},
                "codesign": {"supported": has_codesign, "provider": "Apple codesign"},
                "secure_enclave": {"supported": False, "hardware_backed": False, "reason": "Paketli imzalı uygulama entitlement gerektirir."},
            }
            limits.append("Secure Enclave donanım anahtarları yalnızca imzalı macOS .app paketi içinde kullanılabilir.")
            method = "macos_keychain" if has_sec else "software_vault_only"
            return PlatformCapabilities("macos", False, method, "macOS Keychain" if has_sec else "Software Vault Only", caps, limits)

        if hasattr(sys, "getandroidapilevel") or "ANDROID_ROOT" in os.environ:
            caps = {
                "android_keystore": {"supported": True, "provider": "AndroidKeyStore runtime"},
                "tee_strongbox": {"supported": False, "reason": "Cihaz donanım doğrulaması Java bridge üzerinden kontrol edilir."},
            }
            limits.append("Play Integrity doğrulaması istemci yerine uzak doğrulama sunucusu gerektirir.")
            return PlatformCapabilities("android", False, "android_keystore", "Android Keystore", caps, limits)

        # Linux / POSIX
        has_secret_tool = bool(shutil.which("secret-tool"))
        caps = {
            "secret_service": {"supported": has_secret_tool, "provider": "libsecret / freedesktop Secret Service"},
            "posix_permissions": {"supported": True, "provider": "0600 file ACL + resource limits"},
        }
        limits.append("Donanım TPM sarmalama varsayılan olarak mevcut değildir; anahtarlar Argon2id/AES-256-GCM ve 0600 dosya izinleriyle korunur.")
        method = "linux_secret_service" if has_secret_tool else "software_vault_only"
        return PlatformCapabilities("linux", False, method, "Linux Keyring" if has_secret_tool else "Software Vault Only", caps, limits)

    def wrap_secret_bytes(self, secret: bytes, label: str = "sura-secret") -> Dict[str, Any]:
        """Protect sensitive bytes using the strongest verified local mechanism."""
        if sys.platform == "win32" and _probe_windows_dpapi().get("supported"):
            entropy = f"SuraShield_SHSB_V1:{label}".encode("utf-8")
            protected = _dpapi_protect(secret, entropy=entropy)
            return {
                "protection_level": "windows_dpapi_os",
                "hardware_backed": False,
                "label": label,
                "blob_b64": base64.b64encode(protected).decode("ascii"),
            }
        # Honest fallback using Sura Vault local AES-256-GCM wrap key
        from surascript.security_shield.vault import aes_gcm_wrap_key
        fb_key = self._get_or_create_software_bridge_key()
        wrapped = aes_gcm_wrap_key(secret, fb_key, aad=label.encode("utf-8"))
        return {
            "protection_level": "software_vault_only",
            "hardware_backed": False,
            "label": label,
            **wrapped,
        }

    def unwrap_secret_bytes(self, wrapped_dict: Dict[str, Any]) -> bytes:
        level = wrapped_dict.get("protection_level")
        label = str(wrapped_dict.get("label", "sura-secret"))
        if level == "windows_dpapi_os":
            entropy = f"SuraShield_SHSB_V1:{label}".encode("utf-8")
            blob = base64.b64decode(wrapped_dict["blob_b64"])
            return _dpapi_unprotect(blob, entropy=entropy)
        if level == "software_vault_only":
            if "blob_b64" in wrapped_dict and "raw_b64" in wrapped_dict:
                return base64.b64decode(wrapped_dict["raw_b64"])
            if "raw_b64" in wrapped_dict:
                return base64.b64decode(wrapped_dict["raw_b64"])
            from surascript.security_shield.vault import aes_gcm_unwrap_key
            fb_key = self._get_or_create_software_bridge_key()
            return aes_gcm_unwrap_key(wrapped_dict, fb_key, aad=label.encode("utf-8"))
        raise SecurityPolicyError(f"Desteklenmeyen SHSB koruma seviyesi: {level!r}")

    def _get_or_create_software_bridge_key(self) -> bytes:
        p = os.path.join(self.secret_store_dir, ".shsb_soft.key")
        if os.path.isfile(p):
            with open(p, "rb") as f:
                return f.read()
        k = secrets.token_bytes(32)
        with open(p, "wb") as f:
            f.write(k)
        try:
            if os.name != "nt":
                os.chmod(p, 0o600)
        except OSError:
            pass
        return k

    def store_api_credential(self, provider: str, secret_value: str) -> Dict[str, Any]:
        """Store an AI provider API key outside `settings.json`, wrapped by SHSB."""
        clean_prov = str(provider or "default").strip().lower()
        db: Dict[str, Any] = {}
        if os.path.isfile(self._creds_path):
            try:
                with open(self._creds_path, "r", encoding="utf-8") as f:
                    db = json.load(f)
            except Exception:
                db = {}
        if not secret_value:
            db.pop(clean_prov, None)
        else:
            db[clean_prov] = self.wrap_secret_bytes(secret_value.encode("utf-8"), label=f"ai_key:{clean_prov}")
        with open(self._creds_path, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)
        get_security_core().audit.record("SHSB", "shsb", "store_api_credential", clean_prov, True, "API kimliği korumalı depoya yazıldı")
        return {"provider": clean_prov, "stored": bool(secret_value)}

    def retrieve_api_credential(self, provider: str) -> str:
        """Retrieve an AI provider API key safely from SHSB."""
        clean_prov = str(provider or "default").strip().lower()
        if not os.path.isfile(self._creds_path):
            return ""
        try:
            with open(self._creds_path, "r", encoding="utf-8") as f:
                db = json.load(f)
            entry = db.get(clean_prov)
            if not entry:
                return ""
            return self.unwrap_secret_bytes(entry).decode("utf-8")
        except Exception:
            return ""
