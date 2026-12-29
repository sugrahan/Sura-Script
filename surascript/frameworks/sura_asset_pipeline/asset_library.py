# -*- coding: utf-8 -*-
"""
Sura Asset Pipeline — Categorized Asset Library & LRU Memory Cache.
Provides cross-project asset indexing, SHA-256 versioning, category filtering,
and byte-budgeted LRU asset caching for SuraScript SUPER GAME titles.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from collections import OrderedDict
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

ASSET_CATEGORIES = (
    "buildings",
    "roads",
    "vehicles",
    "props",
    "foliage",
    "characters",
    "materials",
    "audio",
)


@dataclass
class AssetEntry:
    asset_id: str
    category: str
    file_path: str
    version: str = "1.0.0"
    sha256: str = ""
    size_bytes: int = 0
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class AssetMemoryCache:
    """Byte-budgeted LRU cache preventing redundant disk/parse reloads across regions."""

    def __init__(self, max_budget_mb: float = 256.0):
        self.max_budget_bytes = max(1, int(float(max_budget_mb) * 1024 * 1024))
        self.used_bytes = 0
        self._items: OrderedDict[str, Tuple[Any, int]] = OrderedDict()
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def get(self, key: str) -> Optional[Any]:
        item = self._items.get(key)
        if item is None:
            self.misses += 1
            return None
        self.hits += 1
        self._items.move_to_end(key)
        return item[0]

    def put(self, key: str, value: Any, size_bytes: int = 1024) -> None:
        sz = max(1, int(size_bytes))
        if key in self._items:
            old_sz = self._items[key][1]
            self.used_bytes -= old_sz
            del self._items[key]
        while self.used_bytes + sz > self.max_budget_bytes and self._items:
            _, (_, ev_sz) = self._items.popitem(last=False)
            self.used_bytes -= ev_sz
            self.evictions += 1
        self._items[key] = (value, sz)
        self.used_bytes += sz

    def get_or_load(self, key: str, loader: Callable[[], Any], size_bytes: int = 1024) -> Any:
        cached = self.get(key)
        if cached is not None:
            return cached
        val = loader()
        self.put(key, val, size_bytes=size_bytes)
        return val

    def clear(self) -> None:
        self._items.clear()
        self.used_bytes = 0

    def stats(self) -> Dict[str, Any]:
        return {
            "entries": len(self._items),
            "used_mb": round(self.used_bytes / (1024 * 1024), 4),
            "budget_mb": round(self.max_budget_bytes / (1024 * 1024), 2),
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
        }


class AssetLibrary:
    """Categorized, versioned asset catalog persisted as JSON."""

    def __init__(self, root_dir: str, cache_budget_mb: float = 256.0):
        self.root_dir = os.path.abspath(root_dir)
        self.catalog_path = os.path.join(self.root_dir, "asset_catalog.json")
        self.entries: Dict[str, AssetEntry] = {}
        self.cache = AssetMemoryCache(max_budget_mb=cache_budget_mb)
        if os.path.isfile(self.catalog_path):
            self.load_catalog()

    @staticmethod
    def _compute_file_hash(path: str) -> Tuple[str, int]:
        if not os.path.isfile(path):
            return "", 0
        h = hashlib.sha256()
        sz = 0
        with open(path, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                h.update(chunk)
                sz += len(chunk)
        return h.hexdigest(), sz

    def register_asset(
        self,
        asset_id: str,
        category: str,
        file_path: str,
        version: str = "1.0.0",
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AssetEntry:
        cat = category.lower().strip()
        if cat not in ASSET_CATEGORIES:
            raise ValueError(f"Geçersiz asset kategorisi '{category}'. Geçerliler: {ASSET_CATEGORIES}")
        abs_path = os.path.abspath(file_path)
        digest, sz = self._compute_file_hash(abs_path)
        entry = AssetEntry(
            asset_id=asset_id,
            category=cat,
            file_path=abs_path,
            version=version,
            sha256=digest,
            size_bytes=sz,
            tags=list(tags or []),
            metadata=dict(metadata or {}),
        )
        self.entries[asset_id] = entry
        return entry

    def find(self, category: Optional[str] = None, tag: Optional[str] = None) -> List[AssetEntry]:
        out: List[AssetEntry] = []
        for entry in self.entries.values():
            if category and entry.category != category.lower().strip():
                continue
            if tag and tag not in entry.tags:
                continue
            out.append(entry)
        return out

    def save_catalog(self) -> str:
        os.makedirs(self.root_dir, exist_ok=True)
        payload = {
            "schema": "surascript.asset_library.v1",
            "updated_at": time.time(),
            "entries": {k: asdict(v) for k, v in self.entries.items()},
        }
        with open(self.catalog_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return self.catalog_path

    def load_catalog(self) -> None:
        with open(self.catalog_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        self.entries = {
            k: AssetEntry(**v)
            for k, v in payload.get("entries", {}).items()
        }
