# -*- coding: utf-8 -*-
"""
Sura Vault (SV) — Authenticated Encryption, Key Derivation & Key Lifecycle Management
=====================================================================================

Uses established, audited cryptographic primitives:
  - AES-256-GCM (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`)
  - Argon2id (`argon2.low_level.hash_secret_raw`, Type.ID)
  - HKDF-SHA-256 (`cryptography.hazmat.primitives.kdf.hkdf.HKDF`)
  - SHA-256 (`hashlib.sha256`)
  - Ed25519 (`cryptography.hazmat.primitives.asymmetric.ed25519`)
  - CSPRNG (`secrets.token_bytes`)

Refuses to silently downgrade to custom or weak ciphers if required libraries are missing.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import secrets
import shutil
import struct
import time
import uuid
import zlib
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from surascript.security_shield.core import SecurityPolicyError, SecurityTamperError, get_security_core

try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    _HAS_CRYPTOGRAPHY = True
except ImportError:
    _HAS_CRYPTOGRAPHY = False

try:
    from argon2.low_level import Type as Argon2Type, hash_secret_raw
    _HAS_ARGON2 = True
except ImportError:
    _HAS_ARGON2 = False


SURAVAULT_MAGIC = b"SURAVAULT"
SURAVAULT_FORMAT_VERSION = 1
DEFAULT_VAULT_CHUNK_SIZE = 1024 * 1024  # 1 MiB
MAX_VAULT_CHUNK_SIZE = 16 * 1024 * 1024

ARGON2_TIME_COST = 3
ARGON2_MEMORY_COST = 65536  # 64 MiB
ARGON2_PARALLELISM = 4
ARGON2_HASH_LEN = 32
AES_KEY_LEN = 32
GCM_NONCE_LEN = 12


def check_crypto_availability() -> Dict[str, Any]:
    """Report honest runtime availability of audited cryptography primitives."""
    return {
        "cryptography_available": _HAS_CRYPTOGRAPHY,
        "argon2id_available": _HAS_ARGON2,
        "aes_256_gcm": _HAS_CRYPTOGRAPHY,
        "hkdf_sha256": _HAS_CRYPTOGRAPHY,
        "ed25519": _HAS_CRYPTOGRAPHY,
        "ready": _HAS_CRYPTOGRAPHY and _HAS_ARGON2,
    }


def require_audited_crypto() -> None:
    """Fail closed if audited primitives are missing — never silently downgrade."""
    if not _HAS_CRYPTOGRAPHY or not _HAS_ARGON2:
        raise SecurityPolicyError(
            "Sura Vault gereksinimleri eksik ('cryptography' veya 'argon2-cffi'). "
            "Kriptografik düşürmeye izin verilmez."
        )


def derive_kek_argon2id(
    passcode: str,
    salt: Optional[bytes] = None,
    time_cost: int = ARGON2_TIME_COST,
    memory_cost: int = ARGON2_MEMORY_COST,
    parallelism: int = ARGON2_PARALLELISM,
) -> Tuple[bytes, Dict[str, Any]]:
    """Derive a 256-bit Key Encryption Key (KEK) from a passcode using Argon2id."""
    require_audited_crypto()
    if not passcode:
        raise ValueError("Argon2id anahtar türetme için parola boş olamaz.")
    salt_bytes = salt if salt is not None else secrets.token_bytes(16)
    if len(salt_bytes) < 16:
        raise ValueError("Argon2id salt en az 16 bayt olmalıdır.")
    kek = hash_secret_raw(
        secret=passcode.encode("utf-8"),
        salt=salt_bytes,
        time_cost=int(time_cost),
        memory_cost=int(memory_cost),
        parallelism=int(parallelism),
        hash_len=AES_KEY_LEN,
        type=Argon2Type.ID,
    )
    params = {
        "kdf": "Argon2id",
        "t": int(time_cost),
        "m": int(memory_cost),
        "p": int(parallelism),
        "salt_b64": base64.b64encode(salt_bytes).decode("ascii"),
    }
    return kek, params


def hkdf_derive_subkey(
    root_key: bytes,
    info: bytes,
    salt: Optional[bytes] = None,
    length: int = AES_KEY_LEN,
) -> bytes:
    """Derive a domain-separated cryptographic key via HKDF-SHA-256."""
    require_audited_crypto()
    if len(root_key) < 16:
        raise ValueError("HKDF kök anahtarı en az 16 bayt olmalıdır.")
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=int(length),
        salt=salt,
        info=info,
    )
    return hkdf.derive(root_key)


def aes_gcm_wrap_key(dek: bytes, kek: bytes, aad: bytes = b"sura-vault:keywrap:v1") -> Dict[str, str]:
    """Wrap a 256-bit DEK with a KEK using AES-256-GCM."""
    require_audited_crypto()
    wrap_key = hkdf_derive_subkey(kek, b"sura-shield:v1:keywrap")
    nonce = secrets.token_bytes(GCM_NONCE_LEN)
    ct = AESGCM(wrap_key).encrypt(nonce, dek, aad)
    return {
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "wrapped_b64": base64.b64encode(ct).decode("ascii"),
    }


def aes_gcm_unwrap_key(wrapped: Dict[str, str], kek: bytes, aad: bytes = b"sura-vault:keywrap:v1") -> bytes:
    """Unwrap an AES-256-GCM wrapped DEK, rejecting invalid tags."""
    require_audited_crypto()
    try:
        wrap_key = hkdf_derive_subkey(kek, b"sura-shield:v1:keywrap")
        nonce = base64.b64decode(wrapped["nonce_b64"])
        ct = base64.b64decode(wrapped["wrapped_b64"])
        return AESGCM(wrap_key).decrypt(nonce, ct, aad)
    except Exception as exc:
        raise SecurityTamperError(f"DEK çözülemedi (yanlış anahtar veya bozuk doğrulama etiketi): {exc}") from exc


def is_suravault_bytes(raw: bytes) -> bool:
    return len(raw) >= len(SURAVAULT_MAGIC) + 1 and raw[: len(SURAVAULT_MAGIC)] == SURAVAULT_MAGIC


class SuraKeystoreManager:
    """
    Manages project KEKs, wrapped DEKs, recovery kits, and Ed25519 signing keys
    OUTSIDE ordinary project directories (`~/.surascript/keystore/` or explicit store_dir).
    """

    def __init__(self, store_dir: Optional[str] = None, hardware_bridge: Any = None):
        self.store_dir = os.path.abspath(
            store_dir or os.path.join(os.path.expanduser("~"), ".surascript", "keystore")
        )
        os.makedirs(self.store_dir, exist_ok=True)
        self.hardware_bridge = hardware_bridge
        self._metadata_path = os.path.join(self.store_dir, "vault_registry.json")
        self._keys_path = os.path.join(self.store_dir, "keys_store.json")

    def _load_json(self, path: str, default: Any) -> Any:
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return default
        return default

    def _save_json(self, path: str, data: Any) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        try:
            if os.name != "nt":
                os.chmod(path, 0o600)
        except OSError:
            pass

    def generate_ed25519_keypair(
        self,
        key_id: Optional[str] = None,
        passcode: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate an Ed25519 signing keypair; never stores private keys inside projects."""
        require_audited_crypto()
        kid = key_id or f"ed25519_{uuid.uuid4().hex[:10]}"
        priv = Ed25519PrivateKey.generate()
        pub_raw = priv.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        priv_raw = priv.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        )
        pub_b64 = base64.b64encode(pub_raw).decode("ascii")

        # Protect private key via hardware bridge or Argon2id passcode
        protection = "software_unwrapped"
        if self.hardware_bridge is not None and not passcode:
            wrapped = self.hardware_bridge.wrap_secret_bytes(priv_raw, label=f"sura-sign:{kid}")
            priv_entry = {"mode": "hardware_bridge", **wrapped}
            protection = wrapped.get("protection_level", "hardware_bridge")
        elif passcode:
            kek, kdf_params = derive_kek_argon2id(passcode)
            priv_entry = {"mode": "argon2id", "kdf_params": kdf_params, **aes_gcm_wrap_key(priv_raw, kek, aad=kid.encode("utf-8"))}
            protection = "argon2id_passcode"
        else:
            # Generate ephemeral store master key wrapped by OS if possible or random file KEK
            store_kek = self._get_or_create_local_store_kek()
            priv_entry = {"mode": "store_kek", **aes_gcm_wrap_key(priv_raw, store_kek, aad=kid.encode("utf-8"))}
            protection = "software_keystore_kek"

        keys_db = self._load_json(self._keys_path, {"signing_keys": {}, "keks": {}})
        keys_db.setdefault("signing_keys", {})[kid] = {
            "key_id": kid,
            "algorithm": "Ed25519",
            "public_key_b64": pub_b64,
            "private_key": priv_entry,
            "protection": protection,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "revoked": False,
        }
        self._save_json(self._keys_path, keys_db)
        get_security_core().audit.record("VAULT", "keystore", "generate_ed25519", kid, True, f"İmza anahtarı üretildi ({protection})")
        return {"key_id": kid, "public_key_b64": pub_b64, "protection": protection}

    def load_ed25519_private_key(self, key_id: str, passcode: Optional[str] = None) -> Ed25519PrivateKey:
        require_audited_crypto()
        keys_db = self._load_json(self._keys_path, {"signing_keys": {}, "keks": {}})
        entry = keys_db.get("signing_keys", {}).get(key_id)
        if not entry:
            raise SecurityTamperError(f"İmza anahtarı bulunamadı: {key_id}")
        if entry.get("revoked"):
            raise SecurityPolicyError(f"İmza anahtarı iptal edilmiş (revoked): {key_id}")
        priv_info = entry["private_key"]
        mode = priv_info.get("mode")
        if mode == "hardware_bridge" and self.hardware_bridge is not None:
            raw = self.hardware_bridge.unwrap_secret_bytes(priv_info)
        elif mode == "argon2id":
            if not passcode:
                raise SecurityPolicyError("İmza anahtarı parola gerektiriyor.")
            salt = base64.b64decode(priv_info["kdf_params"]["salt_b64"])
            kek, _ = derive_kek_argon2id(
                passcode,
                salt=salt,
                time_cost=priv_info["kdf_params"]["t"],
                memory_cost=priv_info["kdf_params"]["m"],
                parallelism=priv_info["kdf_params"]["p"],
            )
            raw = aes_gcm_unwrap_key(priv_info, kek, aad=key_id.encode("utf-8"))
        else:
            store_kek = self._get_or_create_local_store_kek()
            raw = aes_gcm_unwrap_key(priv_info, store_kek, aad=key_id.encode("utf-8"))
        return Ed25519PrivateKey.from_private_bytes(raw)

    def _get_or_create_local_store_kek(self) -> bytes:
        kek_file = os.path.join(self.store_dir, ".store_kek.dat")
        if os.path.isfile(kek_file):
            with open(kek_file, "rb") as f:
                blob = json.loads(f.read().decode("utf-8"))
            if self.hardware_bridge is not None:
                return self.hardware_bridge.unwrap_secret_bytes(blob)
            return base64.b64decode(blob["raw_b64"])

        raw_kek = secrets.token_bytes(AES_KEY_LEN)
        if self.hardware_bridge is not None:
            blob = self.hardware_bridge.wrap_secret_bytes(raw_kek, label="sura-keystore-kek")
        else:
            blob = {"protection_level": "software_vault_only", "raw_b64": base64.b64encode(raw_kek).decode("ascii")}
        with open(kek_file, "wb") as f:
            f.write(json.dumps(blob).encode("utf-8"))
        try:
            if os.name != "nt":
                os.chmod(kek_file, 0o600)
        except OSError:
            pass
        return raw_kek

    def record_vault_project(self, project_name: str, vault_path: str, key_id: str, protection_method: str) -> None:
        reg = self._load_json(self._metadata_path, {"vaults": {}})
        abs_vp = os.path.abspath(vault_path)
        reg.setdefault("vaults", {})[abs_vp] = {
            "project_name": project_name,
            "path": abs_vp,
            "key_id": key_id,
            "protection_method": protection_method,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self._save_json(self._metadata_path, reg)

    def list_vaults(self) -> List[Dict[str, Any]]:
        reg = self._load_json(self._metadata_path, {"vaults": {}})
        return list(reg.get("vaults", {}).values())


class SuraVault:
    """
    2.2 Sura Vault (SV)
    Authenticated AES-256-GCM encrypted containers (single & chunked),
    key rotation, and recovery workflows.
    """

    def __init__(self, keystore: Optional[SuraKeystoreManager] = None, hardware_bridge: Any = None):
        require_audited_crypto()
        self.hardware_bridge = hardware_bridge
        self.keystore = keystore or SuraKeystoreManager(hardware_bridge=hardware_bridge)

    def seal_bytes(
        self,
        plaintext: bytes,
        extension: str,
        format_name: str,
        passcode: Optional[str] = None,
        kek: Optional[bytes] = None,
        chunk_size: int = DEFAULT_VAULT_CHUNK_SIZE,
        compress: bool = True,
        signer_key_id: Optional[str] = None,
        signer_passcode: Optional[str] = None,
        recovery_passphrase: Optional[str] = None,
    ) -> bytes:
        """Encrypt `plaintext` into a `SURAVAULT1` authenticated chunked container."""
        require_audited_crypto()
        if not plaintext and plaintext != b"":
            raise ValueError("Şifrelenecek veri boş olamaz.")
        if passcode is None and kek is None and self.hardware_bridge is None:
            raise SecurityPolicyError("Şifreleme için passcode, KEK veya Hardware Security Bridge gereklidir.")

        dek = secrets.token_bytes(AES_KEY_LEN)
        key_id = f"dek_{uuid.uuid4().hex[:12]}"
        kdf_params: Dict[str, Any] = {}
        wrap_method = "direct_kek"
        wrapped_dek: Dict[str, Any] = {}

        if passcode:
            derived_kek, kdf_params = derive_kek_argon2id(passcode)
            wrapped_dek = aes_gcm_wrap_key(dek, derived_kek, aad=key_id.encode("utf-8"))
            wrap_method = "argon2id+aes256gcm"
        elif kek is not None:
            wrapped_dek = aes_gcm_wrap_key(dek, kek, aad=key_id.encode("utf-8"))
            wrap_method = "kek+aes256gcm"
        else:
            hw_wrapped = self.hardware_bridge.wrap_secret_bytes(dek, label=f"sura-vault:{key_id}")
            wrapped_dek = hw_wrapped
            wrap_method = f"hardware_bridge:{hw_wrapped.get('protection_level', 'os')}"

        recovery_meta: Optional[Dict[str, Any]] = None
        if recovery_passphrase:
            rec_kek, rec_kdf = derive_kek_argon2id(recovery_passphrase)
            recovery_meta = {
                "recovery_id": f"rec_{uuid.uuid4().hex[:8]}",
                "kdf_params": rec_kdf,
                **aes_gcm_wrap_key(dek, rec_kek, aad=b"sura-vault:recovery:v1"),
            }

        eff_chunk_size = max(4096, min(MAX_VAULT_CHUNK_SIZE, int(chunk_size)))
        raw_payload = zlib.compress(plaintext, level=6) if compress else plaintext

        chunk_key = hkdf_derive_subkey(dek, b"sura-shield:v1:chunk", salt=key_id.encode("utf-8"))

        # Split raw_payload into chunks (at least 1 chunk even for empty plaintext)
        slices: List[bytes] = []
        if len(raw_payload) == 0:
            slices.append(b"")
        else:
            for offset in range(0, len(raw_payload), eff_chunk_size):
                slices.append(raw_payload[offset : offset + eff_chunk_size])

        header_obj: Dict[str, Any] = {
            "container": "SURAVAULT1",
            "container_version": SURAVAULT_FORMAT_VERSION,
            "format": str(format_name),
            "extension": str(extension),
            "format_version": "1.0",
            "engine": "Sura Script",
            "engine_version": "1.0.0",
            "cipher": "AES-256-GCM",
            "kdf": "Argon2id" if passcode else wrap_method,
            "kdf_params": kdf_params,
            "key_id": key_id,
            "wrap_method": wrap_method,
            "wrapped_dek": wrapped_dek,
            "recovery": recovery_meta,
            "compression": "zlib" if compress else "none",
            "chunk_size": eff_chunk_size,
            "chunk_count": len(slices),
            "plaintext_sha256": hashlib.sha256(plaintext).hexdigest(),
            "plaintext_size": len(plaintext),
            "signer_key_id": signer_key_id or "",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        header_bytes = json.dumps(header_obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
        header_digest = hashlib.sha256(header_bytes).digest()

        body_buf = io.BytesIO()
        body_buf.write(SURAVAULT_MAGIC)
        body_buf.write(struct.pack("<BI", SURAVAULT_FORMAT_VERSION, len(header_bytes)))
        body_buf.write(header_bytes)

        aes = AESGCM(chunk_key)
        used_nonces = set()
        chunk_count = len(slices)
        for idx, slice_bytes in enumerate(slices):
            nonce = secrets.token_bytes(GCM_NONCE_LEN)
            while nonce in used_nonces:
                nonce = secrets.token_bytes(GCM_NONCE_LEN)
            used_nonces.add(nonce)
            aad = header_digest + struct.pack("<II", idx, chunk_count)
            cipher_chunk = aes.encrypt(nonce, slice_bytes, aad)
            body_buf.write(struct.pack("<I", idx))
            body_buf.write(nonce)
            body_buf.write(struct.pack("<I", len(cipher_chunk)))
            body_buf.write(cipher_chunk)

        core_bytes = body_buf.getvalue()
        if signer_key_id:
            priv_key = self.keystore.load_ed25519_private_key(signer_key_id, passcode=signer_passcode)
            sig = priv_key.sign(hashlib.sha256(core_bytes).digest())
            sig_trailer = struct.pack("<I", len(sig)) + sig
        else:
            sig_trailer = struct.pack("<I", 0)

        get_security_core().audit.record(
            "VAULT", "sura_vault", "seal_bytes", extension, True,
            f"SURAVAULT1 oluşturuldu ({chunk_count} parça, {wrap_method})",
            {"key_id": key_id},
        )
        return core_bytes + sig_trailer

    def inspect_header(self, container_bytes: bytes) -> Dict[str, Any]:
        """Inspect container metadata without exposing plaintext."""
        if not is_suravault_bytes(container_bytes):
            raise SecurityTamperError("Geçerli bir SURAVAULT1 konteyneri değil.")
        pos = len(SURAVAULT_MAGIC)
        ver, header_len = struct.unpack("<BI", container_bytes[pos : pos + 5])
        pos += 5
        if ver != SURAVAULT_FORMAT_VERSION:
            raise SecurityTamperError(f"Desteklenmeyen SURAVAULT sürümü: {ver}")
        if pos + header_len > len(container_bytes):
            raise SecurityTamperError("Bozulmuş SURAVAULT1 başlık uzunluğu.")
        header = json.loads(container_bytes[pos : pos + header_len].decode("utf-8"))
        return header

    def _unwrap_container_dek(
        self,
        header: Dict[str, Any],
        passcode: Optional[str] = None,
        kek: Optional[bytes] = None,
        recovery_passphrase: Optional[str] = None,
    ) -> bytes:
        key_id = str(header["key_id"])
        if recovery_passphrase and isinstance(header.get("recovery"), dict):
            rec = header["recovery"]
            kp = rec["kdf_params"]
            rec_kek, _ = derive_kek_argon2id(
                recovery_passphrase,
                salt=base64.b64decode(kp["salt_b64"]),
                time_cost=kp["t"],
                memory_cost=kp["m"],
                parallelism=kp["p"],
            )
            return aes_gcm_unwrap_key(rec, rec_kek, aad=b"sura-vault:recovery:v1")

        wrap_method = str(header.get("wrap_method", ""))
        wrapped_dek = header["wrapped_dek"]
        if wrap_method.startswith("argon2id"):
            if not passcode:
                raise SecurityPolicyError("Bu Vault dosyası parola (Passcode) gerektirir.")
            kp = header["kdf_params"]
            derived_kek, _ = derive_kek_argon2id(
                passcode,
                salt=base64.b64decode(kp["salt_b64"]),
                time_cost=kp["t"],
                memory_cost=kp["m"],
                parallelism=kp["p"],
            )
            return aes_gcm_unwrap_key(wrapped_dek, derived_kek, aad=key_id.encode("utf-8"))
        elif wrap_method.startswith("kek"):
            if kek is None:
                raise SecurityPolicyError("Bu Vault dosyası doğrudan KEK gerektirir.")
            return aes_gcm_unwrap_key(wrapped_dek, kek, aad=key_id.encode("utf-8"))
        elif wrap_method.startswith("hardware_bridge"):
            if self.hardware_bridge is None:
                raise SecurityPolicyError("Hardware Security Bridge olmadan donanım kilitli DEK çözülemez.")
            return self.hardware_bridge.unwrap_secret_bytes(wrapped_dek)
        raise SecurityTamperError(f"Desteklenmeyen DEK sarmalama yöntemi: {wrap_method}")

    def unseal_bytes(
        self,
        container_bytes: bytes,
        passcode: Optional[str] = None,
        kek: Optional[bytes] = None,
        recovery_passphrase: Optional[str] = None,
        verify_public_key_b64: Optional[str] = None,
    ) -> Tuple[bytes, Dict[str, Any]]:
        """
        Authenticate and decrypt a `SURAVAULT1` container.
        Never exposes unauthenticated plaintext on failure.
        """
        require_audited_crypto()
        if not is_suravault_bytes(container_bytes):
            raise SecurityTamperError("Geçerli bir SURAVAULT1 konteyneri değil.")

        pos = len(SURAVAULT_MAGIC)
        ver, header_len = struct.unpack("<BI", container_bytes[pos : pos + 5])
        pos += 5
        if ver != SURAVAULT_FORMAT_VERSION:
            raise SecurityTamperError(f"Desteklenmeyen SURAVAULT sürümü: {ver}")

        header_bytes = container_bytes[pos : pos + header_len]
        pos += header_len
        header = json.loads(header_bytes.decode("utf-8"))
        if header.get("cipher") != "AES-256-GCM":
            raise SecurityTamperError(f"Güvenilmeyen şifreleme algoritması: {header.get('cipher')}")
        header_digest = hashlib.sha256(header_bytes).digest()

        dek = self._unwrap_container_dek(header, passcode=passcode, kek=kek, recovery_passphrase=recovery_passphrase)
        key_id = str(header["key_id"])
        chunk_key = hkdf_derive_subkey(dek, b"sura-shield:v1:chunk", salt=key_id.encode("utf-8"))
        aes = AESGCM(chunk_key)

        chunk_count = int(header["chunk_count"])
        if chunk_count < 1 or chunk_count > 100000:
            raise SecurityTamperError(f"Geçersiz parça sayısı: {chunk_count}")
        expected_pt_size = int(header.get("plaintext_size", 0))
        if expected_pt_size < 0 or expected_pt_size > 256 * 1024 * 1024:
            raise SecurityTamperError("Geçersiz veya aşırı büyük düz metin boyutu.")
        out_buf = io.BytesIO()
        for expected_idx in range(chunk_count):
            if pos + 4 + GCM_NONCE_LEN + 4 > len(container_bytes):
                raise SecurityTamperError(f"Eksik/kesilmiş parça başlığı (parça {expected_idx}).")
            (idx,) = struct.unpack("<I", container_bytes[pos : pos + 4])
            pos += 4
            if idx != expected_idx:
                raise SecurityTamperError(f"Parça sırası ihlali: beklenen {expected_idx}, gelen {idx}.")
            nonce = container_bytes[pos : pos + GCM_NONCE_LEN]
            pos += GCM_NONCE_LEN
            (cipher_len,) = struct.unpack("<I", container_bytes[pos : pos + 4])
            pos += 4
            if pos + cipher_len > len(container_bytes):
                raise SecurityTamperError(f"Kesilmiş şifreli parça gövdesi (parça {idx}).")
            cipher_chunk = container_bytes[pos : pos + cipher_len]
            pos += cipher_len
            aad = header_digest + struct.pack("<II", idx, chunk_count)
            try:
                plain_slice = aes.decrypt(nonce, cipher_chunk, aad)
            except Exception as exc:
                raise SecurityTamperError(f"AES-256-GCM doğrulama etiketi başarısız (parça {idx}): {exc}") from exc
            out_buf.write(plain_slice)

        core_end = pos
        if pos + 4 > len(container_bytes):
            raise SecurityTamperError("Eksik imza sonu (trailer).")
        (sig_len,) = struct.unpack("<I", container_bytes[pos : pos + 4])
        pos += 4
        if sig_len == 0:
            if verify_public_key_b64 or header.get("signer_key_id"):
                raise SecurityTamperError("Beklenen Ed25519 dijital imzası eksik veya soyulmuş!")
        if sig_len > 0:
            sig = container_bytes[pos : pos + sig_len]
            if pos + sig_len != len(container_bytes):
                raise SecurityTamperError("Fazla/bozuk imza baytları.")
            if verify_public_key_b64:
                pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(verify_public_key_b64))
                try:
                    pub.verify(sig, hashlib.sha256(container_bytes[:core_end]).digest())
                except Exception as exc:
                    raise SecurityTamperError(f"Ed25519 konteyner imzası doğrulanamadı: {exc}") from exc
        elif pos != len(container_bytes):
            raise SecurityTamperError("Beklenmeyen veri sonu fazlalığı tespit edildi.")

        assembled = out_buf.getvalue()
        if header.get("compression") == "zlib":
            try:
                decomp = zlib.decompressobj()
                plaintext = decomp.decompress(assembled, max_length=max(1, expected_pt_size + 1))
                if decomp.unconsumed_tail or len(plaintext) != expected_pt_size:
                    raise SecurityTamperError("Sıkıştırılmış veri boyutu başlıkla uyuşmuyor (olası sıkıştırma bombası).")
            except SecurityTamperError:
                raise
            except Exception as exc:
                raise SecurityTamperError(f"Sıkıştırılmış veri açılamadı: {exc}") from exc
        else:
            plaintext = assembled

        expected_sha = header.get("plaintext_sha256")
        if expected_sha and hashlib.sha256(plaintext).hexdigest() != expected_sha:
            raise SecurityTamperError("SHA-256 içerik özeti uyuşmuyor.")

        get_security_core().audit.record(
            "VAULT", "sura_vault", "unseal_bytes", str(header.get("extension", "")), True,
            f"SURAVAULT1 doğrulandı ve çözüldü ({chunk_count} parça)",
            {"key_id": key_id},
        )
        return plaintext, header

    def rotate_container_key(
        self,
        container_bytes: bytes,
        old_passcode: Optional[str] = None,
        old_kek: Optional[bytes] = None,
        new_passcode: Optional[str] = None,
        new_kek: Optional[bytes] = None,
        recovery_passphrase: Optional[str] = None,
    ) -> bytes:
        """Rotate DEK + nonces + wrapping key by re-encrypting the verified payload with a fresh 256-bit DEK."""
        plaintext, header = self.unseal_bytes(container_bytes, passcode=old_passcode, kek=old_kek)
        new_blob = self.seal_bytes(
            plaintext=plaintext,
            extension=str(header.get("extension", ".sproj")),
            format_name=str(header.get("format", "Sura Project")),
            passcode=new_passcode,
            kek=new_kek,
            chunk_size=int(header.get("chunk_size", DEFAULT_VAULT_CHUNK_SIZE)),
            compress=(header.get("compression", "zlib") == "zlib"),
            recovery_passphrase=recovery_passphrase,
        )
        get_security_core().audit.record("VAULT", "sura_vault", "rotate_key", header.get("key_id", ""), True, "Proje DEK anahtarı yenilendi")
        return new_blob

    def create_backup(self, container_path: str, backup_dir: str) -> str:
        os.makedirs(backup_dir, exist_ok=True)
        src = os.path.abspath(container_path)
        ts = time.strftime("%Y%m%d_%H%M%S")
        dst = os.path.join(backup_dir, f"{os.path.basename(src)}.{ts}.bak")
        shutil.copy2(src, dst)
        get_security_core().audit.record("VAULT", "sura_vault", "backup", dst, True, "Şifreli yedek alındı")
        return dst

    def restore_backup(self, backup_path: str, target_path: str, passcode: Optional[str] = None, kek: Optional[bytes] = None) -> str:
        """Verify integrity of backup before restoring it to `target_path`."""
        with open(backup_path, "rb") as f:
            raw = f.read()
        self.unseal_bytes(raw, passcode=passcode, kek=kek)
        shutil.copy2(backup_path, target_path)
        get_security_core().audit.record("VAULT", "sura_vault", "restore_backup", target_path, True, "Doğrulanmış yedek geri yüklendi")
        return os.path.abspath(target_path)
