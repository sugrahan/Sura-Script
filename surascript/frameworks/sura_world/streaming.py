# -*- coding: utf-8 -*-
"""
Sura World Framework — Regional World Streaming System (Bölgesel Dünya Yükleme).
Partitions large real-world maps into spatial chunks `(chunk_x, chunk_z)` of configurable size
(default 128m x 128m), loads chunks within `active_radius_chunks`, and unloads distant chunks
to keep memory & FPS stable across huge cities in SUPER GAME.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


@dataclass
class RegionChunk:
    chunk_id: Tuple[int, int]
    center_x: float
    center_z: float
    size_m: float
    payload: Dict[str, Any] = field(default_factory=dict)
    loaded: bool = False


class WorldRegionStreamer:
    """Deterministic spatial chunk streamer with load/unload lifecycle callbacks."""

    def __init__(
        self,
        chunk_size_m: float = 128.0,
        active_radius_chunks: int = 2,
        on_chunk_load: Optional[Callable[[RegionChunk], None]] = None,
        on_chunk_unload: Optional[Callable[[RegionChunk], None]] = None,
    ):
        self.chunk_size_m = max(16.0, float(chunk_size_m))
        self.active_radius_chunks = max(0, int(active_radius_chunks))
        self.on_chunk_load = on_chunk_load
        self.on_chunk_unload = on_chunk_unload
        self.registry: Dict[Tuple[int, int], RegionChunk] = {}
        self.loaded_ids: Set[Tuple[int, int]] = set()

    def world_to_chunk_id(self, x: float, z: float) -> Tuple[int, int]:
        import math
        return (int(math.floor(float(x) / self.chunk_size_m)), int(math.floor(float(z) / self.chunk_size_m)))

    def register_item(self, x: float, z: float, bucket: str, item: Any) -> Tuple[int, int]:
        cid = self.world_to_chunk_id(x, z)
        chunk = self.registry.get(cid)
        if chunk is None:
            cx = (cid[0] + 0.5) * self.chunk_size_m
            cz = (cid[1] + 0.5) * self.chunk_size_m
            chunk = RegionChunk(chunk_id=cid, center_x=cx, center_z=cz, size_m=self.chunk_size_m)
            self.registry[cid] = chunk
        chunk.payload.setdefault(bucket, []).append(item)
        return cid

    def update_viewer(self, viewer_x: float, viewer_z: float) -> Dict[str, List[Tuple[int, int]]]:
        """Streams in chunks around (viewer_x, viewer_z) and unloads out-of-range chunks."""
        vcx, vcz = self.world_to_chunk_id(viewer_x, viewer_z)
        desired: Set[Tuple[int, int]] = set()
        r = self.active_radius_chunks
        for dz in range(-r, r + 1):
            for dx in range(-r, r + 1):
                cid = (vcx + dx, vcz + dz)
                if cid in self.registry:
                    desired.add(cid)

        newly_loaded: List[Tuple[int, int]] = []
        newly_unloaded: List[Tuple[int, int]] = []

        for cid in sorted(self.loaded_ids - desired):
            chunk = self.registry[cid]
            chunk.loaded = False
            self.loaded_ids.discard(cid)
            if self.on_chunk_unload:
                self.on_chunk_unload(chunk)
            newly_unloaded.append(cid)

        for cid in sorted(desired - self.loaded_ids):
            chunk = self.registry[cid]
            chunk.loaded = True
            self.loaded_ids.add(cid)
            if self.on_chunk_load:
                self.on_chunk_load(chunk)
            newly_loaded.append(cid)

        return {"loaded": newly_loaded, "unloaded": newly_unloaded, "active_count": len(self.loaded_ids)}
