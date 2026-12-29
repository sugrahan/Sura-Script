# -*- coding: utf-8 -*-
"""
Sura Performance Tools (v1.0.0) — LOD Manager, Frustum & Occlusion Culling,
Mip-Tier Texture Streaming & Real-Time FPS / Memory Profiler & Reporting.
"""

from __future__ import annotations

import json
import math
import os
import time
import tracemalloc
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image


@dataclass
class RenderableVolume:
    object_id: str
    position: Tuple[float, float, float]
    half_extents: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    is_occluder: bool = False


class LODManager:
    """Distance-based LOD0 / LOD1 / LOD2 / CULLED selector."""

    def __init__(self, lod0_max_m: float = 35.0, lod1_max_m: float = 95.0, cull_max_m: float = 240.0):
        self.lod0_max_m = float(lod0_max_m)
        self.lod1_max_m = float(lod1_max_m)
        self.cull_max_m = float(cull_max_m)

    def select_lod(self, cam_pos: Tuple[float, float, float], obj_pos: Tuple[float, float, float]) -> str:
        dist = math.sqrt(
            (obj_pos[0] - cam_pos[0]) ** 2
            + (obj_pos[1] - cam_pos[1]) ** 2
            + (obj_pos[2] - cam_pos[2]) ** 2
        )
        if dist > self.cull_max_m:
            return "CULLED"
        if dist <= self.lod0_max_m:
            return "LOD0"
        if dist <= self.lod1_max_m:
            return "LOD1"
        return "LOD2"


class OcclusionAndFrustumCuller:
    """
    Combines horizontal/vertical camera frustum cone culling with deterministic
    occluder-shadow culling (larger near buildings hide smaller objects directly behind them).
    """

    @staticmethod
    def cull_scene(
        cam_pos: Tuple[float, float, float],
        cam_yaw_rad: float,
        fov_deg: float,
        max_dist_m: float,
        objects: List[RenderableVolume],
    ) -> Dict[str, Any]:
        fx, fz = math.sin(cam_yaw_rad), math.cos(cam_yaw_rad)
        half_fov_rad = math.radians(max(20.0, min(160.0, fov_deg)) * 0.55)
        cos_limit = math.cos(half_fov_rad)

        candidates: List[Tuple[float, RenderableVolume, float, float]] = []
        frustum_culled: List[str] = []

        for obj in objects:
            dx = obj.position[0] - cam_pos[0]
            dy = obj.position[1] - cam_pos[1]
            dz = obj.position[2] - cam_pos[2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            radius = math.sqrt(obj.half_extents[0] ** 2 + obj.half_extents[1] ** 2 + obj.half_extents[2] ** 2)

            if dist - radius > max_dist_m:
                frustum_culled.append(obj.object_id)
                continue

            horiz_d = math.hypot(dx, dz)
            if horiz_d > radius:
                dot = (dx * fx + dz * fz) / horiz_d
                # Expand angle allowance by object's angular radius
                ang_pad = math.atan2(radius, horiz_d)
                eff_cos = math.cos(min(math.pi, half_fov_rad + ang_pad))
                if dot < eff_cos:
                    frustum_culled.append(obj.object_id)
                    continue

            azim = math.atan2(dx, dz)
            ang_w = math.atan2(max(obj.half_extents[0], obj.half_extents[2]), max(0.5, horiz_d))
            candidates.append((dist, obj, azim, ang_w))

        # Sort front-to-back for occlusion shadow testing
        candidates.sort(key=lambda item: item[0])
        occluder_spans: List[Tuple[float, float, float, float]] = []  # (dist, azim, half_ang, top_y)
        visible: List[str] = []
        occluded: List[str] = []

        for dist, obj, azim, ang_w in candidates:
            is_hidden = False
            obj_top = obj.position[1] + obj.half_extents[1]
            for occ_dist, occ_az, occ_span, occ_top in occluder_spans:
                if dist <= occ_dist + 1.0:
                    continue
                d_az = abs((azim - occ_az + math.pi) % math.tau - math.pi)
                if d_az + ang_w <= occ_span and obj_top <= occ_top:
                    is_hidden = True
                    break

            if is_hidden:
                occluded.append(obj.object_id)
            else:
                visible.append(obj.object_id)
                if obj.is_occluder and dist > 2.0:
                    occluder_spans.append((dist, azim, ang_w * 0.9, obj.position[1] + obj.half_extents[1]))

        return {
            "visible": visible,
            "frustum_culled": frustum_culled,
            "occluded": occluded,
            "total": len(objects),
            "visible_count": len(visible),
        }


class TextureStreamingManager:
    """Distance-aware mip-tier texture streamer bounded by VRAM budget in MB."""

    def __init__(self, vram_budget_mb: float = 128.0):
        self.vram_budget_bytes = max(1, int(float(vram_budget_mb) * 1024 * 1024))
        self.used_bytes = 0
        self._cache: OrderedDict[str, Tuple[str, int, Tuple[int, int]]] = OrderedDict()
        self.evictions = 0

    @staticmethod
    def _tier_for_distance(distance_m: float) -> Tuple[str, int]:
        if distance_m <= 25.0:
            return "full", 1024
        if distance_m <= 80.0:
            return "mid", 256
        return "low", 64

    def request_texture(self, texture_path: str, distance_m: float) -> Dict[str, Any]:
        tier, max_dim = self._tier_for_distance(distance_m)
        key = f"{os.path.abspath(texture_path)}::{tier}"
        if key in self._cache:
            self._cache.move_to_end(key)
            _, sz, dims = self._cache[key]
            return {"tier": tier, "size_px": dims, "bytes": sz, "cached": True}

        with Image.open(texture_path) as img:
            w, h = img.size
            if max(w, h) > max_dim:
                scale = max_dim / float(max(w, h))
                sw, sh = max(4, int(w * scale)), max(4, int(h * scale))
            else:
                sw, sh = w, h

        est_bytes = sw * sh * 4  # RGBA8 uncompressed GPU footprint
        while self.used_bytes + est_bytes > self.vram_budget_bytes and self._cache:
            _, (_, ev_bytes, _) = self._cache.popitem(last=False)
            self.used_bytes -= ev_bytes
            self.evictions += 1

        self._cache[key] = (texture_path, est_bytes, (sw, sh))
        self.used_bytes += est_bytes
        return {"tier": tier, "size_px": (sw, sh), "bytes": est_bytes, "cached": False}

    def stats(self) -> Dict[str, Any]:
        return {
            "resident_textures": len(self._cache),
            "used_mb": round(self.used_bytes / (1024 * 1024), 4),
            "budget_mb": round(self.vram_budget_bytes / (1024 * 1024), 2),
            "evictions": self.evictions,
        }


class FPSProfiler:
    """Real-time FPS, percentile frame-time, subsystem budget & memory report analyzer."""

    def __init__(self, target_fps: float = 60.0):
        self.target_fps = float(target_fps)
        self.frame_times_ms: List[float] = []
        self.scope_totals_ms: Dict[str, float] = {}
        self._active_scopes: Dict[str, float] = {}
        if not tracemalloc.is_tracing():
            tracemalloc.start()

    def record_frame(self, frame_time_ms: float) -> None:
        self.frame_times_ms.append(max(0.01, float(frame_time_ms)))

    def begin_scope(self, name: str) -> None:
        self._active_scopes[name] = time.perf_counter()

    def end_scope(self, name: str) -> float:
        t0 = self._active_scopes.pop(name, None)
        if t0 is None:
            return 0.0
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.scope_totals_ms[name] = self.scope_totals_ms.get(name, 0.0) + elapsed_ms
        return elapsed_ms

    def summary(self) -> Dict[str, Any]:
        if not self.frame_times_ms:
            return {
                "frames": 0, "avg_fps": 0.0, "one_percent_low_fps": 0.0,
                "avg_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0,
                "memory_current_mb": 0.0, "memory_peak_mb": 0.0,
                "scopes_ms": {},
            }
        sorted_ms = sorted(self.frame_times_ms)
        n = len(sorted_ms)
        avg_ms = sum(sorted_ms) / n
        p95 = sorted_ms[min(n - 1, int(n * 0.95))]
        p99 = sorted_ms[min(n - 1, int(n * 0.99))]
        worst_1pct_slice = sorted_ms[max(0, int(n * 0.99)) :]
        one_pct_ms = sum(worst_1pct_slice) / max(1, len(worst_1pct_slice))

        cur_mem, peak_mem = tracemalloc.get_traced_memory() if tracemalloc.is_tracing() else (0, 0)
        return {
            "frames": n,
            "target_fps": self.target_fps,
            "avg_fps": round(1000.0 / avg_ms, 2),
            "one_percent_low_fps": round(1000.0 / max(0.01, one_pct_ms), 2),
            "avg_ms": round(avg_ms, 3),
            "p95_ms": round(p95, 3),
            "p99_ms": round(p99, 3),
            "memory_current_mb": round(cur_mem / (1024 * 1024), 3),
            "memory_peak_mb": round(peak_mem / (1024 * 1024), 3),
            "scopes_ms": {k: round(v, 3) for k, v in self.scope_totals_ms.items()},
        }

    def export_markdown_report(self, path: str, title: str = "Sura Performance Report") -> str:
        s = self.summary()
        lines = [
            f"# {title}",
            "",
            "| Metrik | Değer |",
            "|---|---|",
            f"| Toplam Kare (Frames) | {s['frames']} |",
            f"| Hedef FPS | {s['target_fps']} |",
            f"| Ortalama FPS | {s['avg_fps']} |",
            f"| %1 Low FPS | {s['one_percent_low_fps']} |",
            f"| Ortalama Kare Süresi (ms) | {s['avg_ms']} |",
            f"| P95 / P99 (ms) | {s['p95_ms']} / {s['p99_ms']} |",
            f"| Anlık / Tepe Python Bellek (MB) | {s['memory_current_mb']} / {s['memory_peak_mb']} |",
        ]
        if s["scopes_ms"]:
            lines.extend(["", "## Alt Sistem Süreleri (ms)", ""])
            for k, v in s["scopes_ms"].items():
                lines.append(f"- `{k}`: **{v} ms**")
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return os.path.abspath(path)
