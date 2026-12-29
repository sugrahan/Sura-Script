# -*- coding: utf-8 -*-
"""
Sura Save Framework (v1.0.0) — Cross-Project Versioned Save/Load Engine.
Provides atomic writes, `.bak` backup rotation, SHA-256 tamper detection,
optional gzip compression, and schema migration chains shared by all 5 SUPER GAME projects.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import shutil
import time
from typing import Any, Callable, Dict, List, Optional

__version__ = "1.0.0"


class SuraSaveManager:
    """Versioned, checksum-verified save slot manager."""

    CURRENT_SCHEMA_VERSION = 2

    def __init__(self, save_root: str, project_id: str = "super_game_01"):
        self.save_root = os.path.abspath(save_root)
        self.project_id = project_id
        self._migrations: Dict[int, Callable[[Dict[str, Any]], Dict[str, Any]]] = {
            1: self._migrate_v1_to_v2,
        }

    @staticmethod
    def _migrate_v1_to_v2(data: Dict[str, Any]) -> Dict[str, Any]:
        migrated = dict(data)
        migrated.setdefault("environment", {"time_of_day": 12.0, "weather": "clear"})
        migrated.setdefault("vehicles", [])
        migrated["schema_version"] = 2
        return migrated

    def register_migration(self, from_version: int, fn: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
        self._migrations[int(from_version)] = fn

    @staticmethod
    def _compute_checksum(payload_dict: Dict[str, Any]) -> str:
        canonical = json.dumps(payload_dict, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def _slot_path(self, slot_name: str, compressed: bool = False) -> str:
        safe = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in slot_name) or "slot_0"
        ext = ".ssave.gz" if compressed else ".ssave.json"
        return os.path.join(self.save_root, self.project_id, f"{safe}{ext}")

    def save_slot(
        self,
        slot_name: str,
        game_state: Dict[str, Any],
        compressed: bool = False,
        schema_version: Optional[int] = None,
    ) -> str:
        ver = int(schema_version or self.CURRENT_SCHEMA_VERSION)
        path = self._slot_path(slot_name, compressed=compressed)
        os.makedirs(os.path.dirname(path), exist_ok=True)

        body = {
            "framework_version": __version__,
            "project_id": self.project_id,
            "schema_version": ver,
            "saved_at_unix": time.time(),
            "state": dict(game_state),
        }
        envelope = {
            "payload": body,
            "sha256": self._compute_checksum(body),
        }
        raw_bytes = json.dumps(envelope, ensure_ascii=False, indent=2).encode("utf-8")

        if os.path.isfile(path):
            shutil.copy2(path, path + ".bak")

        tmp_path = path + ".tmp"
        if compressed:
            with gzip.open(tmp_path, "wb") as gf:
                gf.write(raw_bytes)
        else:
            with open(tmp_path, "wb") as f:
                f.write(raw_bytes)
        os.replace(tmp_path, path)
        return path

    def load_slot(self, slot_name: str, compressed: bool = False, verify_checksum: bool = True) -> Dict[str, Any]:
        path = self._slot_path(slot_name, compressed=compressed)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Kayıt dosyası bulunamadı: {path}")

        if compressed:
            with gzip.open(path, "rb") as gf:
                envelope = json.loads(gf.read().decode("utf-8"))
        else:
            with open(path, "r", encoding="utf-8") as f:
                envelope = json.load(f)

        body = envelope["payload"]
        if verify_checksum:
            expected = self._compute_checksum(body)
            if expected != envelope.get("sha256"):
                raise ValueError(f"Kayıt bütünlük doğrulaması başarısız (SHA-256 uyuşmazlığı): {slot_name}")

        state = dict(body.get("state", {}))
        cur_ver = int(body.get("schema_version", 1))
        while cur_ver < self.CURRENT_SCHEMA_VERSION and cur_ver in self._migrations:
            state = self._migrations[cur_ver](state)
            cur_ver = int(state.get("schema_version", cur_ver + 1))

        return {
            "project_id": body.get("project_id", self.project_id),
            "schema_version": cur_ver,
            "saved_at_unix": body.get("saved_at_unix"),
            "state": state,
        }

    def list_slots(self) -> List[str]:
        proj_dir = os.path.join(self.save_root, self.project_id)
        if not os.path.isdir(proj_dir):
            return []
        out: List[str] = []
        for fn in sorted(os.listdir(proj_dir)):
            if fn.endswith(".ssave.json") or fn.endswith(".ssave.gz"):
                out.append(fn)
        return out


__all__ = ["__version__", "SuraSaveManager"]
