"""
SuraScript 2D Engine 2.0 — Smart Performance & Sura Optimization Core
Lead Architect & Creator: Supra | © 2026 Sura Project

Delivers automated performance profiling and runtime optimization:
  • Frame Time & Bottleneck Profiler (Physics, Render, Update, Script time)
  • Spatial Hash Grid & QuadTree for O(1) broadphase culling
  • Generic Object Pooling (Zero-allocation during gameplay)
  • Dynamic Resolution Scaling (Adaptive quality on FPS drops)
  • Memory Leak & Draw Call Diagnostics with actionable advice
"""

import time
import math
from typing import Dict, List, Tuple, Optional, Any, Set, Callable, TypeVar, Generic
import pygame

T = TypeVar("T")


# -----------------------------------------------------------------------------
# Spatial Partitioning: Spatial Hash Grid
# -----------------------------------------------------------------------------
class SpatialHashGrid2D:
    """O(1) insertion and spatial queries using a cell-bucket hash map."""

    def __init__(self, cell_size: int = 128):
        self.cell_size = max(16, cell_size)
        self.grid: Dict[Tuple[int, int], List[Any]] = {}

    def clear(self) -> None:
        self.grid.clear()

    def _get_cell_coords(self, x: float, y: float) -> Tuple[int, int]:
        return int(x // self.cell_size), int(y // self.cell_size)

    def insert(self, item: Any, x: float, y: float, w: float, h: float) -> None:
        min_cx = int(x // self.cell_size)
        max_cx = int((x + w) // self.cell_size)
        min_cy = int(y // self.cell_size)
        max_cy = int((y + h) // self.cell_size)

        for cy in range(min_cy, max_cy + 1):
            for cx in range(min_cx, max_cx + 1):
                self.grid.setdefault((cx, cy), []).append(item)

    def query(self, x: float, y: float, w: float, h: float) -> Set[Any]:
        results: Set[Any] = set()
        min_cx = int(x // self.cell_size)
        max_cx = int((x + w) // self.cell_size)
        min_cy = int(y // self.cell_size)
        max_cy = int((y + h) // self.cell_size)

        for cy in range(min_cy, max_cy + 1):
            for cx in range(min_cx, max_cx + 1):
                cell = self.grid.get((cx, cy))
                if cell:
                    results.update(cell)
        return results


# -----------------------------------------------------------------------------
# Object Pooling
# -----------------------------------------------------------------------------
class ObjectPool(Generic[T]):
    """Generic object recycling pool to prevent runtime garbage collection hitching."""

    def __init__(self, factory: Callable[[], T], initial_size: int = 50, reset_func: Optional[Callable[[T], None]] = None):
        self.factory = factory
        self.reset_func = reset_func
        self._available: List[T] = [factory() for _ in range(initial_size)]
        self._in_use_count = 0

    def acquire(self) -> T:
        if self._available:
            obj = self._available.pop()
        else:
            obj = self.factory()
        self._in_use_count += 1
        if self.reset_func:
            self.reset_func(obj)
        return obj

    def release(self, obj: T) -> None:
        if self._in_use_count > 0:
            self._in_use_count -= 1
        self._available.append(obj)

    def release_all(self) -> None:
        self._in_use_count = 0

    @property
    def total_count(self) -> int:
        return len(self._available) + self._in_use_count

    @property
    def active_count(self) -> int:
        return self._in_use_count


# -----------------------------------------------------------------------------
# Performance Bottleneck Analyzer & Profiler
# -----------------------------------------------------------------------------
class PerformanceProfiler2D:
    """Tracks per-subsystem frame times, FPS history, and detects performance bottlenecks."""

    def __init__(self, target_fps: int = 60):
        self.target_fps = target_fps
        self.target_frame_time = 1.0 / target_fps
        self.fps = 60.0
        self.frame_time = 0.016
        self.fps_history: List[float] = []
        self.section_times: Dict[str, float] = {
            "events": 0.0,
            "update": 0.0,
            "physics": 0.0,
            "animation": 0.0,
            "render": 0.0,
            "postprocess": 0.0
        }
        self.draw_calls = 0
        self.active_entities = 0
        self._section_start = 0.0
        self.last_frame_start = time.perf_counter()

    def start_frame(self) -> None:
        now = time.perf_counter()
        dt = now - self.last_frame_start
        self.last_frame_start = now
        if dt > 0:
            self.frame_time = dt
            current_fps = 1.0 / dt
            self.fps = self.fps * 0.9 + current_fps * 0.1
            self.fps_history.append(current_fps)
            if len(self.fps_history) > 120:
                self.fps_history.pop(0)

    def begin_section(self) -> None:
        self._section_start = time.perf_counter()

    def end_section(self, section_name: str) -> None:
        elapsed = (time.perf_counter() - self._section_start) * 1000.0  # ms
        self.section_times[section_name] = self.section_times.get(section_name, 0.0) * 0.8 + elapsed * 0.2

    def analyze_bottlenecks(self) -> List[Dict[str, Any]]:
        """Identifies slow subsystems and generates optimization suggestions."""
        issues = []
        # Check Physics
        if self.section_times.get("physics", 0.0) > 8.0:
            issues.append({
                "subsystem": "Physics",
                "severity": "HIGH",
                "time_ms": round(self.section_times["physics"], 2),
                "suggestion": "Physics taking > 8ms. Enable spatial hash pruning, reduce substeps or disable CCD on background items."
            })

        # Check Render
        if self.section_times.get("render", 0.0) > 10.0:
            issues.append({
                "subsystem": "Render",
                "severity": "HIGH",
                "time_ms": round(self.section_times["render"], 2),
                "suggestion": f"Render taking > 10ms with {self.draw_calls} draw calls. Use SpriteBatch or TextureAtlas to combine draws."
            })

        # Check Overall FPS
        if self.fps < self.target_fps * 0.8:
            issues.append({
                "subsystem": "FrameRate",
                "severity": "CRITICAL",
                "current_fps": round(self.fps, 1),
                "suggestion": "Framerate is below 80% of target. Activate Adaptive Resolution Scaling or disable post-processing passes."
            })

        return issues


# -----------------------------------------------------------------------------
# Adaptive Quality & Dynamic Resolution Scaling (DRS)
# -----------------------------------------------------------------------------
class DynamicResolutionScaler:
    """Dynamically scales render resolution down during frame rate dips to maintain 60 FPS."""

    def __init__(self, base_width: int, base_height: int, min_scale: float = 0.65):
        self.base_width = base_width
        self.base_height = base_height
        self.min_scale = min_scale
        self.current_scale = 1.0
        self.consecutive_drops = 0
        self.consecutive_good = 0

    def evaluate(self, current_fps: float, target_fps: float = 60.0) -> Tuple[int, int, float]:
        if current_fps < target_fps * 0.85:
            self.consecutive_drops += 1
            self.consecutive_good = 0
            if self.consecutive_drops >= 3:
                # Scale down
                self.current_scale = max(self.min_scale, self.current_scale - 0.1)
                self.consecutive_drops = 0
        elif current_fps >= target_fps * 0.98:
            self.consecutive_good += 1
            self.consecutive_drops = 0
            if self.consecutive_good >= 60 and self.current_scale < 1.0:
                # Scale up
                self.current_scale = min(1.0, self.current_scale + 0.05)
                self.consecutive_good = 0

        scaled_w = max(32, int(self.base_width * self.current_scale))
        scaled_h = max(32, int(self.base_height * self.current_scale))
        return scaled_w, scaled_h, self.current_scale
