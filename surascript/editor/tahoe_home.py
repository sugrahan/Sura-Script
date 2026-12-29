"""
Sura Script — macOS Tahoe Home Dashboard View.
Implements Figma Screen 01/02 (`Home Dashboard`) natively in Tkinter:
  - Welcome Glass Banner with New Project / Open Project CTAs
  - Recent Projects Glass Cards scanned from `projects/`
  - Project Templates quick-launch grid
  - Recent Activity feed connected live to `SuraLogger`
  - Engine Version & System Performance panel
"""

from __future__ import annotations

import os
import json
import tkinter as tk
from typing import Any, Callable, Dict, List, Optional

from surascript.version import CURRENT_VERSION, BUILD_NUMBER
from surascript.engine.sura_logger import sura_logger
from surascript.editor.apple_theme import (
    get_tahoe_palette,
    apple_font,
    make_apple_button,
    make_tahoe_card,
    attach_floating_syntax_backdrop,
)


class TahoeHomeDashboard(tk.Frame):
    """Real interactive Home Dashboard embedded in Sura Script Tahoe Workspace."""

    def __init__(
        self,
        parent: tk.Widget,
        on_new_project: Optional[Callable[[], Any]] = None,
        on_open_project: Optional[Callable[[], Any]] = None,
        on_load_template: Optional[Callable[[str], Any]] = None,
        on_open_project_path: Optional[Callable[[str], Any]] = None,
        pal: Optional[Dict[str, str]] = None,
    ):
        self.pal = pal or get_tahoe_palette()
        super().__init__(parent, bg=self.pal["bg_primary"], padx=18, pady=14)
        self.on_new_project = on_new_project
        self.on_open_project = on_open_project
        self.on_load_template = on_load_template
        self.on_open_project_path = on_open_project_path

        self.projects_list_frame: Optional[tk.Frame] = None
        self.activity_frame: Optional[tk.Frame] = None
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        p = self.pal
        self._syntax_anim = attach_floating_syntax_backdrop(self, pal=p, count=12)

        # 1. Hero Welcome Glass Banner
        hero = make_tahoe_card(self, pal=p, padx=22, pady=18)
        hero.pack(fill=tk.X, pady=(0, 14))

        hero_left = tk.Frame(hero, bg=p["glass_surface"])
        hero_left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tk.Label(
            hero_left,
            text="Welcome back to Sura Script Studio",
            bg=p["glass_surface"], fg=p["text_primary"],
            font=apple_font(16, "bold"), anchor="w",
        ).pack(anchor="w")
        tk.Label(
            hero_left,
            text="SuraGL 3D Deferred Engine  •  Engine 2D Pro  •  .sart Visual AI Ecosystem",
            bg=p["glass_surface"], fg=p["text_secondary"],
            font=apple_font(10), anchor="w",
        ).pack(anchor="w", pady=(3, 0))

        hero_btns = tk.Frame(hero, bg=p["glass_surface"])
        hero_btns.pack(side=tk.RIGHT)
        make_apple_button(
            hero_btns, "＋ New Project", self.on_new_project,
            accent=p["accent_secondary"], hover_bg=p["accent_primary"], fg="#FFFFFF", padx=14, pady=7, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 8))
        make_apple_button(
            hero_btns, "Open Project...", self.on_open_project,
            accent=p["bg_secondary"], fg=p["text_primary"], padx=14, pady=7, pal=p,
        ).pack(side=tk.LEFT)

        # 2. Recent Projects & Worlds
        tk.Label(
            self, text="Recent Projects & Worlds",
            bg=p["bg_primary"], fg=p["text_primary"],
            font=apple_font(11, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        self.projects_list_frame = tk.Frame(self, bg=p["bg_primary"])
        self.projects_list_frame.pack(fill=tk.X, pady=(0, 14))

        # 3. Project Templates
        tk.Label(
            self, text="Start from a Template",
            bg=p["bg_primary"], fg=p["text_primary"],
            font=apple_font(11, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        tpl_row = tk.Frame(self, bg=p["bg_primary"])
        tpl_row.pack(fill=tk.X, pady=(0, 14))
        templates = [
            ("suragl_3d", "3D Custom World", "Custom terrain, PBR & SuraGL shaders"),
            ("dungeon", "2D Dungeon RPG", "Tilemap, A* pathfinding & retro HUD"),
            ("ai", "Visual AI Sandbox", "Behavior tree (.sart) & NPC perception"),
            ("blank_3d", "Blank SuraGL Shell", "Clean OpenGL 3.3 skybox starter"),
        ]
        for tid, title, desc in templates:
            tc = make_tahoe_card(tpl_row, pal=p, padx=14, pady=12)
            tc.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
            tc.configure(cursor="hand2")
            l1 = tk.Label(tc, text=title, bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(10, "bold"), anchor="w")
            l1.pack(fill=tk.X)
            l2 = tk.Label(tc, text=desc, bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8), anchor="w")
            l2.pack(fill=tk.X, pady=(3, 0))
            for w in (tc, l1, l2):
                w.bind("<Button-1>", lambda _e, k=tid: self.on_load_template and self.on_load_template(k))

        # 4. Bottom Row: Recent Activity + System Performance & Engine
        bot = tk.Frame(self, bg=p["bg_primary"])
        bot.pack(fill=tk.BOTH, expand=True)

        self.activity_frame = make_tahoe_card(bot, title="Recent Activity (SuraLogger)", pal=p, padx=16, pady=12)
        self.activity_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        perf = make_tahoe_card(bot, title="System Performance & Engine", pal=p, padx=16, pady=12)
        perf.configure(width=330)
        perf.pack_propagate(False)
        perf.pack(side=tk.RIGHT, fill=tk.Y)

        perf_rows = [
            ("Engine Version", f"SuraScript {CURRENT_VERSION} (Build {BUILD_NUMBER})", p["accent_primary"]),
            ("SuraGL Scale", "0.85 HD+ Scale (60+ FPS)", p["success"]),
            ("Behavior Format", "Editable .sart v1.0.0", p["teal"]),
            ("Appearance", str(p["bg_primary"]).upper(), p["text_primary"]),
        ]
        for k, v, col in perf_rows:
            row = tk.Frame(perf, bg=p["glass_surface"])
            row.pack(fill=tk.X, pady=4)
            tk.Label(row, text=k, bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(9)).pack(side=tk.LEFT)
            tk.Label(row, text=v, bg=p["glass_surface"], fg=col, font=apple_font(9, "bold", mono=True)).pack(side=tk.RIGHT)

    def refresh(self) -> None:
        p = self.pal
        # Discover real projects under projects/
        if self.projects_list_frame is not None:
            for w in self.projects_list_frame.winfo_children():
                w.destroy()
            repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            proj_dir = os.path.join(repo_root, "projects")
            cards: List[Dict[str, str]] = []
            if os.path.isdir(proj_dir):
                for name in sorted(os.listdir(proj_dir))[:3]:
                    full = os.path.join(proj_dir, name)
                    if not os.path.isdir(full):
                        continue
                    pj = os.path.join(full, "project.json")
                    mode = "2D / 3D"
                    desc = "SuraScript Workspace"
                    if os.path.isfile(pj):
                        try:
                            with open(pj, "r", encoding="utf-8") as f:
                                jd = json.load(f)
                            mode = str(jd.get("engine_type", "2D")).upper()
                            desc = str(jd.get("description") or jd.get("title") or name)[:46]
                        except Exception:
                            pass
                    cards.append({"name": name, "mode": mode, "desc": desc, "path": full})

            if not cards:
                cards = [{"name": "default", "mode": "2D / 3D", "desc": "Yeni proje oluşturmak için '+ New Project' tıklayın", "path": proj_dir}]

            for idx, c in enumerate(cards):
                card = make_tahoe_card(self.projects_list_frame, pal=p, padx=14, pady=12)
                card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
                card.configure(cursor="hand2")
                badge_col = p["accent_secondary"] if "3D" in c["mode"] else p["success_fg"]
                tk.Label(
                    card, text=c["mode"], bg=p["bg_input"], fg=badge_col,
                    font=apple_font(8, "bold"), padx=6, pady=2,
                ).pack(anchor="w")
                tk.Label(
                    card, text=c["name"], bg=p["glass_surface"], fg=p["text_primary"],
                    font=apple_font(12, "bold"), anchor="w",
                ).pack(fill=tk.X, pady=(6, 2))
                tk.Label(
                    card, text=c["desc"], bg=p["glass_surface"], fg=p["text_secondary"],
                    font=apple_font(8), anchor="w",
                ).pack(fill=tk.X)
                card.bind("<Button-1>", lambda _e, cp=c["path"]: self.on_open_project_path and self.on_open_project_path(cp))

        if self.activity_frame is not None:
            children = self.activity_frame.winfo_children()
            for w in children[1:]:
                w.destroy()
            entries = sura_logger.get_recent(limit=6)
            if not entries:
                tk.Label(
                    self.activity_frame,
                    text="• Henüz çalışma zamanı kaydı yok. Kodu çalıştırın veya harita açın.",
                    bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(9), anchor="w",
                ).pack(fill=tk.X, pady=3)
            else:
                for e in reversed(entries):
                    lvl = e.get("level", "INFO")
                    col = p["error"] if lvl == "ERROR" else (p["warning"] if lvl == "WARN" else p["success"])
                    row = tk.Frame(self.activity_frame, bg=p["glass_surface"])
                    row.pack(fill=tk.X, pady=2)
                    tk.Label(
                        row, text=f"[{e.get('category', 'SYS')}] {e.get('message', '')[:64]}",
                        bg=p["glass_surface"], fg=col, font=apple_font(9), anchor="w",
                    ).pack(side=tk.LEFT, fill=tk.X, expand=True)
                    tk.Label(
                        row, text=str(e.get("ts", ""))[-8:],
                        bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(8, mono=True),
                    ).pack(side=tk.RIGHT)
