# -*- coding: utf-8 -*-
"""
Sura Trust Manager (STM) — Publisher Identity, Ed25519 Signatures & Revocation
==============================================================================

Manages trusted publishers, Ed25519 signature validation, certificate/key
revocation, and SHA-256 component integrity pins.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional

from surascript.security_shield.core import SecurityPolicyError, SecurityTamperError, get_security_core
from surascript.security_shield.vault import SuraKeystoreManager, require_audited_crypto

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
except ImportError:
    Ed25519PublicKey = None  # type: ignore[misc, assignment]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


@dataclass
class PublisherRecord:
    publisher_id: str
    display_name: str
    public_key_b64: str
    trusted: bool = True
    revoked: bool = False
    revoked_reason: str = ""
    added_at: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SuraTrustManager:
    """
    2.6 Sura Trust Manager (STM)
    Verifies digital signatures, trusted publishers, component pins, and revocations.
    """

    def __init__(self, trust_dir: Optional[str] = None, keystore: Optional[SuraKeystoreManager] = None):
        self.trust_dir = os.path.abspath(
            trust_dir or os.path.join(os.path.expanduser("~"), ".surascript", "trust")
        )
        os.makedirs(self.trust_dir, exist_ok=True)
        self.trust_db_path = os.path.join(self.trust_dir, "trusted_publishers.json")
        self.pins_path = os.path.join(self.trust_dir, "component_pins.json")
        self.keystore = keystore

    def _load_db(self) -> Dict[str, Any]:
        if os.path.isfile(self.trust_db_path):
            try:
                with open(self.trust_db_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {"publishers": {}, "revoked_hashes": []}
        return {"publishers": {}, "revoked_hashes": []}

    def _save_db(self, db: Dict[str, Any]) -> None:
        with open(self.trust_db_path, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)

    def add_trusted_publisher(
        self,
        publisher_id: str,
        display_name: str,
        public_key_b64: str,
    ) -> PublisherRecord:
        require_audited_crypto()
        # Validate Ed25519 public key bytes immediately
        raw_pub = base64.b64decode(public_key_b64)
        Ed25519PublicKey.from_public_bytes(raw_pub)

        rec = PublisherRecord(
            publisher_id=str(publisher_id),
            display_name=str(display_name),
            public_key_b64=str(public_key_b64),
            trusted=True,
            revoked=False,
            added_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        db = self._load_db()
        db.setdefault("publishers", {})[rec.publisher_id] = rec.to_dict()
        self._save_db(db)
        get_security_core().audit.record("TRUST", "stm", "add_publisher", rec.publisher_id, True, f"Güvenilir yayıncı eklendi: {display_name}")
        return rec

    def revoke_publisher(self, publisher_id: str, reason: str = "Kullanıcı tarafından iptal edildi") -> None:
        db = self._load_db()
        pubs = db.setdefault("publishers", {})
        if publisher_id in pubs:
            pubs[publisher_id]["revoked"] = True
            pubs[publisher_id]["trusted"] = False
            pubs[publisher_id]["revoked_reason"] = str(reason)
            self._save_db(db)
        get_security_core().audit.record("TRUST", "stm", "revoke_publisher", publisher_id, True, reason)

    def revoke_component_hash(self, sha256_hex: str) -> None:
        db = self._load_db()
        revs = set(db.get("revoked_hashes", []))
        revs.add(str(sha256_hex).lower())
        db["revoked_hashes"] = sorted(revs)
        self._save_db(db)
        get_security_core().audit.record("TRUST", "stm", "revoke_hash", sha256_hex, True, "Bileşen özeti iptal listesine eklendi")

    def list_publishers(self) -> List[Dict[str, Any]]:
        db = self._load_db()
        return list(db.get("publishers", {}).values())

    def verify_bytes_signature(
        self,
        payload: bytes,
        signature_b64: str,
        publisher_id: str,
    ) -> bool:
        """Verify Ed25519 signature against a non-revoked trusted publisher."""
        require_audited_crypto()
        db = self._load_db()
        pub_entry = db.get("publishers", {}).get(str(publisher_id))
        if not pub_entry:
            get_security_core().audit.record("TRUST", "stm", "verify_sig", publisher_id, False, "Bilinmeyen yayıncı")
            raise SecurityPolicyError(f"Güvenilmeyen / kayıtsız yayıncı: {publisher_id!r}")
        if pub_entry.get("revoked"):
            get_security_core().audit.record("TRUST", "stm", "verify_sig", publisher_id, False, "İptal edilmiş yayıncı")
            raise SecurityPolicyError(f"Yayıncı sertifikası iptal edilmiş (revoked): {publisher_id!r}")
        if not pub_entry.get("trusted"):
            raise SecurityPolicyError(f"Yayıncı güvenilir olarak işaretli değil: {publisher_id!r}")

        try:
            pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(pub_entry["public_key_b64"]))
            sig = base64.b64decode(signature_b64)
            pub.verify(sig, payload)
        except Exception as exc:
            get_security_core().audit.record("TRUST", "stm", "verify_sig", publisher_id, False, f"Geçersiz Ed25519 imza: {exc}")
            raise SecurityTamperError(f"Geçersiz dijital imza ({publisher_id}): {exc}") from exc

        get_security_core().audit.record("TRUST", "stm", "verify_sig", publisher_id, True, "Ed25519 imza doğrulandı")
        return True

    def sign_payload(self, payload: bytes, key_id: str, passcode: Optional[str] = None) -> str:
        """Sign bytes using an Ed25519 private key in external keystore."""
        if self.keystore is None:
            raise SecurityPolicyError("İmzalama için SuraKeystoreManager gereklidir.")
        priv = self.keystore.load_ed25519_private_key(key_id, passcode=passcode)
        sig = priv.sign(payload)
        return base64.b64encode(sig).decode("ascii")

    def pin_component_hash(self, component_name: str, file_path: str) -> str:
        digest = sha256_file(file_path)
        pins = self._load_pins()
        pins[str(component_name)] = {
            "path": os.path.abspath(file_path),
            "sha256": digest,
            "pinned_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self._save_pins(pins)
        get_security_core().audit.record("TRUST", "stm", "pin_component", component_name, True, f"SHA-256 sabitlendi: {digest[:12]}")
        return digest

    def verify_component_integrity(
        self,
        component_name: str,
        file_path: str,
        auto_pin_first_seen: bool = False,
    ) -> Dict[str, Any]:
        """Verify component binary/file hash against revocations and pinned SHA-256."""
        abs_p = os.path.abspath(file_path)
        if not os.path.isfile(abs_p):
            raise FileNotFoundError(f"Bileşen bulunamadı: {abs_p}")

        digest = sha256_file(abs_p)
        db = self._load_db()
        if digest.lower() in set(db.get("revoked_hashes", [])):
            get_security_core().audit.record("TRUST", "stm", "verify_component", component_name, False, "İptal edilen bileşen özeti")
            raise SecurityTamperError(f"Bileşen iptal listesinde yer alıyor: {component_name}")

        pins = self._load_pins()
        pinned = pins.get(str(component_name))
        if not pinned:
            if auto_pin_first_seen:
                self.pin_component_hash(component_name, abs_p)
                return {"verified": True, "status": "auto_pinned_dev", "sha256": digest}
            return {"verified": False, "status": "unpinned", "sha256": digest}

        if pinned.get("sha256") != digest:
            get_security_core().audit.record(
                "TRUST", "stm", "verify_component", component_name, False,
                f"Yetkisiz değişiklik! Beklenen={pinned.get('sha256')[:12]}, Bulunan={digest[:12]}",
            )
            raise SecurityTamperError(
                f"Bileşen bütünlük hatası ({component_name}): Yetkisiz değişiklik tespit edildi."
            )

        return {"verified": True, "status": "pinned_match", "sha256": digest}

    def _load_pins(self) -> Dict[str, Any]:
        if os.path.isfile(self.pins_path):
            try:
                with open(self.pins_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_pins(self, pins: Dict[str, Any]) -> None:
        with open(self.pins_path, "w", encoding="utf-8") as f:
            json.dump(pins, f, ensure_ascii=False, indent=2)
