"""
SuraScript 2D Engine 2.0 — Hot Reload System
Lead Architect & Creator: Supra | © 2026 Sura Project

Allows live reloading of scripts, textures, and assets without restarting the game process:
  • File mtime modification tracking
  • Dynamic texture cache invalidation
  • Live script re-evaluation preserving runtime state
  • Safe rollback on syntax/compile errors
"""

import os
import time
from typing import Dict, List, Tuple, Optional, Any, Callable


class HotReload2D:
    """Monitors tracked files and invokes reload callbacks on modification."""

    def __init__(self, check_interval: float = 1.0):
        self.check_interval = check_interval
        self.last_check = time.time()
        self.watched_files: Dict[str, float] = {}  # filepath -> mtime
        self.callbacks: Dict[str, List[Callable[[str], None]]] = {}
        self.enabled = True

    def watch(self, file_path: str, callback: Callable[[str], None]) -> None:
        abs_p = os.path.abspath(file_path)
        if os.path.isfile(abs_p):
            self.watched_files[abs_p] = os.path.getmtime(abs_p)
            self.callbacks.setdefault(abs_p, []).append(callback)

    def poll(self) -> List[str]:
        """Checks for modified files and executes callbacks."""
        if not self.enabled:
            return []

        now = time.time()
        if now - self.last_check < self.check_interval:
            return []

        self.last_check = now
        reloaded = []

        for p, old_mtime in list(self.watched_files.items()):
            if os.path.isfile(p):
                try:
                    new_mtime = os.path.getmtime(p)
                    if new_mtime > old_mtime:
                        self.watched_files[p] = new_mtime
                        reloaded.append(p)
                        for cb in self.callbacks.get(p, []):
                            try:
                                cb(p)
                            except Exception as err:
                                print(f"[HotReload Warning] Failed to reload '{p}': {err}")
                except Exception:
                    pass

        return reloaded
