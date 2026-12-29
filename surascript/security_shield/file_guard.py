# -*- coding: utf-8 -*-
"""
Sura File Guard — Unified Format Versioning, Schema Integrity & AEAD Enforcement
================================================================================

Covers all 10 native Sura Script formats:
  .ss, .sart, .sproj, .sreplay, .sprof, .strace, .sdiag, .sbench, .sassert, .ssnap

Preserves compatibility with existing files while supporting verified upgrade to
`SURAVAULT1` (AES-256-GCM + Argon2id) and rejecting corruption or downgrade.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional, Tuple

from surascript.engine.file_registry import (
    FORMAT_REGISTRY,
    is_binary_sura_bytes,
    is_exclusive_bytes,
    load_sura_file,
    normalize_extension,
    read_sura_script_text,
    save_sura_file,
    validate_document,
    write_sura_script_text,
)
from surascript.engine.sart import SART_EXTENSION, SartDocument
from surascript.security_shield.core import SecurityPolicyError, SecurityTamperError, get_security_core
from surascript.security_shield.vault import SuraVault, is_suravault_bytes


ALL_NATIVE_EXTENSIONS = (
    ".ss",
    ".sart",
    ".sproj",
    ".sreplay",
    ".sprof",
    ".strace",
    ".sdiag",
    ".sbench",
    ".sassert",
    ".ssnap",
)


def inspect_native_file_container(path: str) -> Dict[str, Any]:
    """Identify encoding, format version, and protection status without executing payload."""
    abs_path = os.path.abspath(path)
    ext = normalize_extension(abs_path)
    if ext not in ALL_NATIVE_EXTENSIONS:
        raise SecurityPolicyError(f"Desteklenmeyen dosya uzantısı reddedildi: {ext!r}")
    with open(abs_path, "rb") as f:
        raw = f.read()

    if is_suravault_bytes(raw):
        vault = SuraVault()
        hdr = vault.inspect_header(raw)
        return {
            "path": abs_path,
            "extension": ext,
            "container": "SURAVAULT1",
            "cipher": hdr.get("cipher", "AES-256-GCM"),
            "kdf": hdr.get("kdf", "Argon2id"),
            "protected": True,
            "legacy": False,
            "size_bytes": len(raw),
        }
    if is_exclusive_bytes(raw):
        return {
            "path": abs_path,
            "extension": ext,
            "container": "SURAEXCL1",
            "cipher": "PBKDF2+HMAC-SHA256 (Legacy Exclusive)",
            "protected": True,
            "legacy": True,
            "size_bytes": len(raw),
        }
    if raw.startswith(b"SURADRM:"):
        return {
            "path": abs_path,
            "extension": ext,
            "container": "SURADRM:V2",
            "cipher": "PBKDF2+HMAC-SHA256 (Legacy DRM)",
            "protected": True,
            "legacy": True,
            "size_bytes": len(raw),
        }
    if is_binary_sura_bytes(raw):
        return {
            "path": abs_path,
            "extension": ext,
            "container": "SURABIN1",
            "cipher": "None (CRC32+SHA256 Compressed)",
            "protected": False,
            "legacy": False,
            "size_bytes": len(raw),
        }
    return {
        "path": abs_path,
        "extension": ext,
        "container": "TEXT" if ext == ".ss" else "JSON",
        "cipher": "None",
        "protected": False,
        "legacy": False,
        "size_bytes": len(raw),
    }


class SuraFileGuard:
    """
    4. Sura File Guard
    Safe parsing, schema validation, corruption rejection, and AEAD sealing across
    all 10 Sura Script native file extensions.
    """

    def __init__(self, vault: Optional[SuraVault] = None):
        self.vault = vault

    def _get_vault(self) -> SuraVault:
        if self.vault is None:
            from surascript.security_shield.hardware_bridge import SuraHardwareSecurityBridge
            self.vault = SuraVault(hardware_bridge=SuraHardwareSecurityBridge())
        return self.vault

    def load_verified(
        self,
        path: str,
        passcode: Optional[str] = None,
        kek: Optional[bytes] = None,
        require_vault: bool = False,
        verify_public_key_b64: Optional[str] = None,
    ) -> Tuple[Any, Dict[str, Any]]:
        """
        Safely load and verify any of the 10 native Sura Script files.
        Rejects unsupported formats, invalid GCM tags, invalid schemas, and silent downgrades.
        """
        abs_path = os.path.abspath(path)
        info = inspect_native_file_container(abs_path)
        ext = info["extension"]
        core = get_security_core()

        if require_vault and info["container"] != "SURAVAULT1":
            core.audit.record("FILE_GUARD", "file_guard", "reject_downgrade", abs_path, False, "SURAVAULT1 zorunlu")
            raise SecurityPolicyError(
                f"Güvenlik politikası düşürmeye izin vermiyor: '{os.path.basename(abs_path)}' SURAVAULT1 formatında değil ({info['container']})."
            )

        with open(abs_path, "rb") as f:
            raw = f.read()

        if info["container"] == "SURAVAULT1":
            from surascript.security_shield.ide_guard import assert_authorized_sura_environment
            assert_authorized_sura_environment(project_dir=None, check_windows=False)
            plaintext, hdr = self._get_vault().unseal_bytes(
                raw,
                passcode=passcode,
                kek=kek,
                verify_public_key_b64=verify_public_key_b64,
            )
            hdr_ext = normalize_extension(str(hdr.get("extension", "")))
            if hdr_ext != ext:
                raise SecurityTamperError(
                    f"Konteyner uzantısı ({hdr_ext}) dosya uzantısıyla ({ext}) uyuşmuyor!"
                )
            if ext == ".ss":
                data: Any = plaintext.decode("utf-8")
            else:
                data = json.loads(plaintext.decode("utf-8"))
                self._validate_parsed_doc(ext, data, abs_path)
            core.audit.record("FILE_GUARD", "file_guard", "load_verified", abs_path, True, "SURAVAULT1 doğrulandı")
            return data, {**info, "header": hdr}

        # Explicit policy check for legacy reads
        if not core.policy.allow_legacy_file_read:
            raise SecurityPolicyError("Eski biçimli dosyaların okunması güvenlik politikasıyla kapatıldı.")

        if ext == ".ss":
            text = read_sura_script_text(abs_path, passcode=passcode or "")
            core.audit.record("FILE_GUARD", "file_guard", "load_verified", abs_path, True, f".ss ({info['container']}) yüklendi")
            return text, info

        if ext == SART_EXTENSION:
            try:
                parsed = json.loads(raw.decode("utf-8"))
                sdoc = SartDocument.from_dict(parsed)
                issues = sdoc.validate()
                if issues:
                    raise SecurityTamperError(f".sart şema doğrulama hatası: {'; '.join(issues)}")
            except SecurityTamperError:
                raise
            except Exception as exc:
                raise SecurityTamperError(f".sart ayrıştırma hatası: {exc}") from exc
            core.audit.record("FILE_GUARD", "file_guard", "load_verified", abs_path, True, ".sart şeması doğrulandı")
            return parsed, info

        doc, meta = load_sura_file(abs_path, passcode=passcode or "")
        self._validate_parsed_doc(ext, doc, abs_path)
        core.audit.record("FILE_GUARD", "file_guard", "load_verified", abs_path, True, f"{ext} şeması doğrulandı")
        return doc, {**info, **meta}

    @staticmethod
    def _validate_parsed_doc(ext: str, doc: Any, abs_path: str) -> None:
        if ext == SART_EXTENSION:
            if not isinstance(doc, dict):
                raise SecurityTamperError(".sart JSON nesnesi olmalıdır.")
            issues = SartDocument.from_dict(doc).validate()
            if issues:
                raise SecurityTamperError(f".sart şema hatası ({abs_path}): {'; '.join(issues)}")
        elif ext in FORMAT_REGISTRY:
            val = validate_document(doc, expected_extension=ext)
            if not val.valid:
                raise SecurityTamperError(f"{ext} şema doğrulaması başarısız: {'; '.join(val.errors)}")

    def save_vault_protected(
        self,
        path: str,
        content: Any,
        passcode: Optional[str] = None,
        kek: Optional[bytes] = None,
        signer_key_id: Optional[str] = None,
        signer_passcode: Optional[str] = None,
        recovery_passphrase: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Validate & save any of the 10 native formats directly into an AES-256-GCM SURAVAULT1 container."""
        abs_path = os.path.abspath(path)
        ext = normalize_extension(abs_path)
        if ext not in ALL_NATIVE_EXTENSIONS:
            raise SecurityPolicyError(f"Desteklenmeyen uzantı: {ext!r}")

        if ext == ".ss":
            fmt_name = "SuraScript Source"
            plaintext = (content if isinstance(content, str) else str(content)).encode("utf-8")
        else:
            self._validate_parsed_doc(ext, content, abs_path)
            spec = FORMAT_REGISTRY.get(ext)
            fmt_name = spec.official_name if spec else "Sura Artificial Runtime Tree"
            plaintext = json.dumps(content, ensure_ascii=False, indent=2).encode("utf-8")

        blob = self._get_vault().seal_bytes(
            plaintext=plaintext,
            extension=ext,
            format_name=fmt_name,
            passcode=passcode,
            kek=kek,
            signer_key_id=signer_key_id,
            signer_passcode=signer_passcode,
            recovery_passphrase=recovery_passphrase,
        )
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        with open(abs_path, "wb") as f:
            f.write(blob)
        return {
            "path": abs_path,
            "extension": ext,
            "container": "SURAVAULT1",
            "bytes_written": len(blob),
        }

    def upgrade_file_to_vault(
        self,
        path: str,
        old_passcode: Optional[str] = None,
        new_passcode: Optional[str] = None,
        new_kek: Optional[bytes] = None,
        recovery_passphrase: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Migrate an existing JSON / SURABIN1 / SURADRM / SURAEXCL1 file into SURAVAULT1 losslessly."""
        content, info = self.load_verified(path, passcode=old_passcode)
        res = self.save_vault_protected(
            path,
            content,
            passcode=new_passcode,
            kek=new_kek,
            recovery_passphrase=recovery_passphrase,
        )
        res["upgraded_from"] = info["container"]
        return res
