"""
SuraScript Centralized Runtime & Diagnostic Logger (SuraLogger).
Provides structured JSONL + ring-buffer logging across Script Runner, SuraGL,
World Builder Playtest, SART Compiler, Asset/Build Pipelines, and GUI tools.
"""

from __future__ import annotations

import json
import os
import threading
import time
from collections import deque
from typing import Any, Dict, List, Optional


_DEFAULT_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_LOG_DIR = os.path.join(_DEFAULT_REPO_ROOT, "logs")
DEFAULT_LOG_FILE = os.path.join(DEFAULT_LOG_DIR, "surascript_runtime.jsonl")


class SuraLogger:
    """Thread-safe structured event logger with file persistence and recent memory buffer."""

    def __init__(self, log_file: str = DEFAULT_LOG_FILE, max_entries: int = 1000):
        self.log_file = os.path.abspath(log_file)
        self._lock = threading.RLock()
        self._buffer: deque[Dict[str, Any]] = deque(maxlen=max_entries)

    def set_log_file(self, log_file: str) -> None:
        with self._lock:
            self.log_file = os.path.abspath(log_file)

    def log(
        self,
        category: str,
        message: str,
        level: str = "INFO",
        meta: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        entry: Dict[str, Any] = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "epoch": round(time.time(), 3),
            "level": str(level).upper(),
            "category": str(category).upper(),
            "message": str(message),
            "meta": dict(meta) if meta else {},
        }
        with self._lock:
            self._buffer.append(entry)
            try:
                os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
                with open(self.log_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            except Exception:
                pass
        return entry

    def info(self, category: str, message: str, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.log(category, message, level="INFO", meta=meta)

    def warn(self, category: str, message: str, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.log(category, message, level="WARN", meta=meta)

    def error(self, category: str, message: str, meta: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.log(category, message, level="ERROR", meta=meta)

    def get_recent(
        self,
        limit: int = 100,
        category: Optional[str] = None,
        level: Optional[str] = None,
        include_disk: bool = True,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            items: List[Dict[str, Any]] = list(self._buffer)
            if include_disk and not items and os.path.isfile(self.log_file):
                try:
                    with open(self.log_file, "r", encoding="utf-8", errors="ignore") as f:
                        for raw in f.readlines()[-max(limit * 3, 300):]:
                            raw = raw.strip()
                            if not raw:
                                continue
                            try:
                                items.append(json.loads(raw))
                            except Exception:
                                pass
                except Exception:
                    pass
            elif include_disk and os.path.isfile(self.log_file) and len(items) < limit:
                # Merge persisted entries from subprocesses (e.g. playtest child processes)
                try:
                    disk_items: List[Dict[str, Any]] = []
                    with open(self.log_file, "r", encoding="utf-8", errors="ignore") as f:
                        for raw in f.readlines()[-max(limit * 3, 300):]:
                            raw = raw.strip()
                            if raw:
                                try:
                                    disk_items.append(json.loads(raw))
                                except Exception:
                                    pass
                    if disk_items:
                        items = disk_items
                except Exception:
                    pass

        if category:
            cat_up = category.upper().strip()
            items = [e for e in items if e.get("category", "").upper() == cat_up]
        if level:
            lvl_up = level.upper().strip()
            items = [e for e in items if e.get("level", "").upper() == lvl_up]
        return items[-max(1, limit):]

    def format_logs(self, limit: int = 50, category: Optional[str] = None) -> str:
        entries = self.get_recent(limit=limit, category=category)
        if not entries:
            return "[SuraLogger] Henüz kayıtlı log bulunmuyor."
        lines: List[str] = []
        for e in entries:
            meta_txt = f" | {json.dumps(e['meta'], ensure_ascii=False)}" if e.get("meta") else ""
            lines.append(f"[{e['ts']}] [{e['level']}] [{e['category']}] {e['message']}{meta_txt}")
        return "\n".join(lines)

    def clear(self) -> None:
        with self._lock:
            self._buffer.clear()
            try:
                if os.path.isfile(self.log_file):
                    with open(self.log_file, "w", encoding="utf-8") as f:
                        f.write("")
            except Exception:
                pass


sura_logger = SuraLogger()


def open_log_viewer(parent: Optional[Any] = None) -> None:
    """Opens a sleek Sura Frost / Tahoe real-time log inspector window."""
    import tkinter as tk
    from tkinter import ttk
    from surascript.editor.apple_theme import (
        get_tahoe_palette, configure_apple_ttk_styles, TahoeTrafficLights, make_apple_button, SuraStatusBar
    )

    p = get_tahoe_palette()
    win = tk.Toplevel(parent) if parent is not None else tk.Tk()
    win.title("SuraScript Sistem & Çalışma Zamanı Loglayıcısı")
    win.geometry("980x580")
    win.configure(bg=p["bg_primary"])
    configure_apple_ttk_styles(win)

    top = tk.Frame(win, bg=p["bg_topbar"], padx=12, pady=8, highlightthickness=1, highlightbackground=p["border"])
    top.pack(side=tk.TOP, fill=tk.X)
    TahoeTrafficLights(top, bg=p["bg_topbar"]).pack(side=tk.LEFT, padx=(0, 10))
    tk.Label(top, text="📋 SuraLogger — Gerçek Zamanlı Teşhis Akışı", bg=p["bg_topbar"], fg=p["text_primary"], font=("Segoe UI", 11, "bold")).pack(side=tk.LEFT)

    cat_var = tk.StringVar(value="TÜMÜ")
    cat_cb = ttk.Combobox(top, textvariable=cat_var, state="readonly", width=16, values=["TÜMÜ", "PLAYTEST", "SURAGL", "WORLD", "ENGINE", "SART", "BUILD", "LINUX", "AUTOMATION"])
    cat_cb.pack(side=tk.RIGHT, padx=4)

    txt = tk.Text(
        win, bg=p["code_bg"], fg=p["code_fg"], insertbackground=p["accent_secondary"],
        font=("Consolas", 9), bd=0, padx=12, pady=10,
        highlightthickness=1, highlightbackground=p["border"],
    )
    txt.pack(fill=tk.BOTH, expand=True, padx=10, pady=(8, 6))
    txt.tag_configure("ERROR", foreground=p["error"])
    txt.tag_configure("WARN", foreground=p["warning"])
    txt.tag_configure("INFO", foreground=p["success_fg"])

    bar = SuraStatusBar(win, status_text="✓ Log akışı aktif", runtime_info="SuraLogger JSONL", pal=p)
    bar.pack(side=tk.BOTTOM, fill=tk.X)

    def _reload():
        c = None if cat_var.get() == "TÜMÜ" else cat_var.get()
        entries = sura_logger.get_recent(limit=250, category=c)
        txt.config(state=tk.NORMAL)
        txt.delete("1.0", tk.END)
        for e in entries:
            meta_txt = f"  {json.dumps(e['meta'], ensure_ascii=False)}" if e.get("meta") else ""
            line = f"[{e['ts']}] [{e['level']}] [{e['category']}] {e['message']}{meta_txt}\n"
            lvl = e.get("level", "INFO")
            txt.insert(tk.END, line, lvl if lvl in ("ERROR", "WARN", "INFO") else "INFO")
        txt.see(tk.END)
        txt.config(state=tk.DISABLED)
        bar.set_status(f"✓ {len(entries)} kayıt görüntülendi", ok=True)

    make_apple_button(top, "🧹 Temizle", lambda: (sura_logger.clear(), _reload()), accent=p["glass_surface"], fg=p["error"], size=8, padx=8, pady=3, pal=p).pack(side=tk.RIGHT, padx=4)
    make_apple_button(top, "🔄 Yenile", _reload, accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=10, pady=3, pal=p).pack(side=tk.RIGHT, padx=4)
    cat_cb.bind("<<ComboboxSelected>>", lambda _e: _reload())
    _reload()
