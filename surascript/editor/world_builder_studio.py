# -*- coding: utf-8 -*-
"""
SuraScript Studio — World Building & Map Maker Studio Pro (2D + 3D).
Lead Architect & Creator: Supra | © 2026 Sura Project

Professional all-in-one 2D & 3D World Building tool integrated with SuraScript:
  - 2D Map & Level Editor:
      * Multi-level / GridVania / Free / Linear world layout
      * Stacked Tile, Collision & Decor Layers (Visibility, Lock, Opacity, Parallax X/Y)
      * Brush, Eraser, Flood Fill, Line (Bresenham), Rect, Eyedropper, Entity Placement
      * 47-Blob / 16-Tile Bitmask Autotiling edge preview (`BitmaskAutotiler`)
      * Procedural BSP Dungeon, Cellular Automata Cave, Island Biome & Platformer generators
      * Live A* Pathfinding reachability visualizer (`Pathfinding2D`)
      * Project `behaviors/` auto-discovery for Enemy & NPC bindings
  - 3D Terrain, Biome & Scene World Builder:
      * Heightmap Sculpting (Raise, Lower, Flatten, Smooth, Noise, Terrace, Erosion, Ramp, Holes)
      * Multi-Material Splat Painting + Height/Slope Auto-Biome Painting
      * Foliage Scatter Brush (Pine, Oak, Rock, Bush, Torch) respecting slope & water level
      * Grid-Snapped & Free 3D Object / Light / NPC / Player / Custom `.glb/.obj` Model Placement
      * Interactive 3D Orbit Viewport + 2D Top-Down Height/Contour Map
      * SuraGL Skybox, LUT, Fog, Water Level & Chunk Distance Sync
  - Direct Export:
      * Verified SuraScript `.ss` code -> Editor insert & Live Playtest
      * `.sworld.json` / `.sworld3d.json` project save & load
      * `.obj` 3D Terrain Mesh + Heightmap `.png` + Top-Down 2D `.png`
"""

from __future__ import annotations

import os
import sys
import glob
import math
import json
import tempfile
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from typing import Optional, Callable, List, Tuple, Dict, Any

from surascript.editor.assets_loader import apply_window_icon
from surascript.editor.apple_theme import (
    APPLE_BG_WINDOW, APPLE_BG_SIDEBAR, APPLE_BG_ELEVATED, APPLE_BG_INPUT, APPLE_TEXT,
    APPLE_TEXT_SEC, APPLE_TEAL, APPLE_BLUE, APPLE_GREEN, APPLE_PURPLE,
    APPLE_ORANGE, APPLE_RED, APPLE_BORDER, configure_apple_ttk_styles,
)
from surascript.engine.world_builder_core import (
    TILE_CATALOG_2D,
    TILE_BY_ID,
    ENTITY_CATALOG_2D,
    ENTITY_BY_KIND,
    SPLAT_MATERIALS_3D,
    OBJECT_3D_CATALOG,
    MapLayer2D,
    Level2D,
    World2DProject,
    World3DProject,
    bresenham_cells,
)

# Apple Sequoia / Xcode Pro Dark IDE Palette
BG_DARK = APPLE_BG_WINDOW
BG_PANEL = APPLE_BG_SIDEBAR
BG_CARD = APPLE_BG_ELEVATED
FG_TEXT = APPLE_TEXT
FG_MUTED = APPLE_TEXT_SEC
ACCENT_CYAN = APPLE_TEAL
ACCENT_BLUE = APPLE_BLUE
ACCENT_GREEN = APPLE_GREEN
ACCENT_ORANGE = APPLE_ORANGE
ACCENT_RED = APPLE_RED
ACCENT_PURPLE = APPLE_PURPLE
BORDER_COLOR = APPLE_BORDER


def _blend_hex(hex_a: str, hex_b: str, t: float) -> str:
    """Blends two #RRGGBB hex colors by factor t in [0, 1]."""
    t = max(0.0, min(1.0, t))
    ha = hex_a.lstrip("#")
    hb = hex_b.lstrip("#")
    if len(ha) != 6 or len(hb) != 6:
        return hex_a
    ra, ga, ba = int(ha[0:2], 16), int(ha[2:4], 16), int(ha[4:6], 16)
    rb, gb, bb = int(hb[0:2], 16), int(hb[2:4], 16), int(hb[4:6], 16)
    r = int(ra + (rb - ra) * t)
    g = int(ga + (gb - ga) * t)
    b = int(ba + (bb - ba) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


class SuraWorldBuilderStudio:
    """All-in-one 2D & 3D World Building & Map Maker Studio."""

    def __init__(
        self,
        parent: Optional[tk.Misc] = None,
        project_dir: Optional[str] = None,
        on_export_code: Optional[Callable[[str], None]] = None,
        on_run_code: Optional[Callable[[str], None]] = None,
        initial_mode: str = "2d",
        lock_mode: bool = False,
        locked_target_mode: Optional[str] = None,
    ):
        self.is_standalone = parent is None
        self.lock_mode = bool(lock_mode)
        resolved_lock = locked_target_mode or (initial_mode if initial_mode in ("2d", "3d") else "2d")
        self.locked_target_mode = resolved_lock if resolved_lock in ("2d", "3d") else "2d"
        self.root = tk.Tk() if self.is_standalone else tk.Toplevel(parent)
        self.root.title("🗺️ SuraScript World Building Studio Pro — 2D Harita & 3D Dünya Editörü")
        self.root.geometry("1440x900")
        self.root.minsize(1080, 680)
        self.root.configure(bg=BG_DARK)
        try:
            apply_window_icon(self.root)
        except Exception:
            pass

        self.project_dir = project_dir or os.getcwd()
        self.on_export_code = on_export_code
        self.on_run_code = on_run_code

        # Core Models
        self.world2d = World2DProject("Yeni 2D Dünya")
        self.world2d.generate_procedural("bsp_dungeon", seed=7)
        self.world3d = World3DProject("Yeni 3D Dünya", cols=36, rows=36)

        # Active Workspace Mode: "2d" | "3d" | "gallery"
        self.active_mode_var = tk.StringVar(value=initial_mode if initial_mode in ("2d", "3d", "gallery") else "2d")

        # 2D Editor State
        self.tool_2d_var = tk.StringVar(value="brush")  # brush|erase|fill|line|rect|eyedrop|entity|select
        self.selected_tile_id = 1
        self.selected_entity_kind = "EnemySpawn"
        self.brush_size_2d_var = tk.IntVar(value=1)
        self.autotile_2d_var = tk.BooleanVar(value=True)
        self.show_grid_2d_var = tk.BooleanVar(value=True)
        self.symmetry_2d_var = tk.BooleanVar(value=False)
        self._redraw_2d_pending = False
        self._redraw_3d_pending = False
        self.active_layer_name = "Walls"
        self.selected_entity_ref: Optional[Any] = None
        self.astar_paths_overlay: List[List[Tuple[int, int]]] = []
        self.zoom_2d = 1.0
        self.pan_2d_x = 24.0
        self.pan_2d_y = 24.0
        self._drag_start_cell_2d: Optional[Tuple[int, int]] = None
        self._hover_cell_2d: Optional[Tuple[int, int]] = None
        self._pan_start_2d: Optional[Tuple[int, int]] = None

        # 3D Editor State
        self.mode_3d_var = tk.StringVar(value="sculpt")  # sculpt|splat|foliage|object|erase_obj
        self.sculpt_brush_var = tk.StringVar(value="raise")
        self.splat_id_var = tk.IntVar(value=0)
        self.foliage_kind_var = tk.StringVar(value="tree_pine")
        self.object_kind_var = tk.StringVar(value="house")
        self.view_3d_type_var = tk.StringVar(value="iso3d")  # iso3d | top2d
        self.brush_radius_3d_var = tk.DoubleVar(value=8.0)
        self.brush_strength_3d_var = tk.DoubleVar(value=0.9)
        self.falloff_3d_var = tk.StringVar(value="smooth")
        self.snap_3d_var = tk.BooleanVar(value=True)
        self.show_wireframe_3d_var = tk.BooleanVar(value=True)
        self.cam_yaw_3d = 38.0
        self.cam_pitch_3d = 34.0
        self.cam_zoom_3d = 8.2
        self.selected_obj_3d_idx: Optional[int] = None
        self._ramp_start_3d: Optional[Tuple[float, float, float]] = None
        self._orbit_start_3d: Optional[Tuple[int, int]] = None
        self._projected_3d_cells: List[Tuple[int, int, float, float, float, float]] = []

        self._build_ui()
        self._bind_shortcuts()
        self._switch_workspace_mode(self.active_mode_var.get())

    # ==========================================================================
    # TOP-LEVEL UI & SHORTCUTS
    # ==========================================================================
    def _build_ui(self) -> None:
        configure_apple_ttk_styles(self.root)
        # 1. Header / Mode Switcher / Actions
        top = tk.Frame(self.root, bg=BG_PANEL, height=48, padx=10, pady=6)
        top.pack(side=tk.TOP, fill=tk.X)

        tk.Label(
            top, text="🗺️ WORLD BUILDING STUDIO PRO",
            bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 11, "bold")
        ).pack(side=tk.LEFT, padx=(0, 12))

        # Mode Switcher
        mode_frame = tk.Frame(top, bg=BG_DARK, padx=3, pady=2)
        mode_frame.pack(side=tk.LEFT, padx=4)
        mode_buttons = [
            ("2d", "🗺️ 2D Harita & Level", ACCENT_BLUE),
            ("3d", "🏔️ 3D Arazi & Dünya", ACCENT_PURPLE),
            ("gallery", "🗂️ Haritalar & Türkiye Bölge", "#0e7490"),
        ]
        if self.lock_mode:
            mode_buttons = [m for m in mode_buttons if m[0] in (self.locked_target_mode, "gallery")]
        for val, lbl, col in mode_buttons:
            tk.Radiobutton(
                mode_frame, text=lbl, variable=self.active_mode_var, value=val,
                indicatoron=False, bg=BG_CARD, fg=FG_TEXT, selectcolor=col,
                activebackground=col, activeforeground="white",
                font=("Segoe UI", 9, "bold"), padx=10, pady=4, bd=0,
                command=lambda m=val: self._switch_workspace_mode(m)
            ).pack(side=tk.LEFT, padx=2)

        # File & Engine Actions
        actions = [
            ("🆕 Yeni", self._on_new_world, BG_CARD, FG_TEXT),
            ("📂 Aç", self._on_open_world, BG_CARD, FG_TEXT),
            ("💾 Kaydet", self._on_save_world, "#238636", "white"),
            ("↩ Geri", self._on_undo, BG_CARD, FG_TEXT),
            ("↪ İleri", self._on_redo, BG_CARD, FG_TEXT),
            ("📝 Kodu Editöre Aktar", self._on_export_to_editor, ACCENT_BLUE, "white"),
            ("▶ Canlı Çalıştır", self._on_playtest_world, ACCENT_ORANGE, "white"),
            ("📋 Loglar", lambda: __import__("surascript.engine.sura_logger", fromlist=["open_log_viewer"]).open_log_viewer(self.root), BG_CARD, ACCENT_CYAN),
        ]
        for lbl, cmd, bgc, fgc in actions:
            tk.Button(
                top, text=lbl, bg=bgc, fg=fgc, relief=tk.FLAT,
                font=("Segoe UI", 8, "bold"), padx=8, pady=4, cursor="hand2",
                command=cmd
            ).pack(side=tk.LEFT, padx=3)

        # 1b. Free Real-World City GIS Importer Bar (2D + 3D)
        gis_bar = tk.Frame(self.root, bg="#131922", padx=10, pady=4)
        gis_bar.pack(side=tk.TOP, fill=tk.X)
        tk.Label(
            gis_bar,
            text="🌍 Gerçek Dünya Haritası (Ücretsiz OSM + Open-Meteo):",
            bg="#131922", fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.city_entry_var = tk.StringVar(value="Karacabey, Bursa")
        tk.Entry(
            gis_bar, textvariable=self.city_entry_var, width=28,
            bg=BG_DARK, fg=FG_TEXT, insertbackground="white",
            relief=tk.FLAT, font=("Segoe UI", 9),
        ).pack(side=tk.LEFT, padx=4, ipady=2)

        tk.Label(gis_bar, text="Yarıçap (km):", bg="#131922", fg=FG_MUTED, font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(6, 2))
        self.city_radius_var = tk.StringVar(value="0.5")
        ttk.Combobox(
            gis_bar, textvariable=self.city_radius_var, state="readonly",
            values=["0.3", "0.5", "1.0", "1.5"], width=5,
        ).pack(side=tk.LEFT, padx=2)

        self._btn_import_city = tk.Button(
            gis_bar, text="🌍 Şehir İçe Aktar", bg="#0e7490", fg="white", relief=tk.FLAT,
            font=("Segoe UI", 8, "bold"), padx=10, pady=3, cursor="hand2",
            command=self._on_import_city,
        )
        self._btn_import_city.pack(side=tk.LEFT, padx=6)

        # 2. Main Container switching between 2D Frame & 3D Frame
        self.workspace_host = tk.Frame(self.root, bg=BG_DARK)
        self.workspace_host.pack(fill=tk.BOTH, expand=True)

        self.frame_2d = tk.Frame(self.workspace_host, bg=BG_DARK)
        self.frame_3d = tk.Frame(self.workspace_host, bg=BG_DARK)
        self.frame_gallery = tk.Frame(self.workspace_host, bg=BG_DARK)

        self._build_2d_workspace(self.frame_2d)
        self._build_3d_workspace(self.frame_3d)
        self._build_gallery_workspace(self.frame_gallery)

        # 3. Bottom Status Bar
        self.status_bar = tk.Label(
            self.root, text="Hazır — Sol tık: Boya/Yont | Sağ tık: Sil/Döndür | Orta tık: Kaydır | Tekerlek: Yakınlaştır",
            bg="#0b0f17", fg=FG_MUTED, font=("Consolas", 9), anchor="w", padx=10, pady=4
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-z>", lambda e: self._on_undo())
        self.root.bind("<Control-y>", lambda e: self._on_redo())
        self.root.bind("<Control-s>", lambda e: self._on_save_world())
        key_tools = {
            "b": "brush", "e": "erase", "g": "fill", "l": "line",
            "r": "rect", "i": "eyedrop", "o": "entity", "m": "select"
        }
        for k, tool_id in key_tools.items():
            self.root.bind(f"<Key-{k}>", lambda e, t=tool_id: self._shortcut_2d_tool(t, e))
        self.root.bind("[", lambda e: self._adjust_brush_size(-1))
        self.root.bind("]", lambda e: self._adjust_brush_size(1))

    def _shortcut_2d_tool(self, tool_id: str, event) -> None:
        if isinstance(event.widget, (tk.Entry, tk.Text, ttk.Combobox)):
            return
        if self.active_mode_var.get() == "2d":
            self.tool_2d_var.set(tool_id)
            self.status_bar.config(text=f"2D Araç seçildi: {tool_id.upper()}")

    def _adjust_brush_size(self, delta: int) -> None:
        if self.active_mode_var.get() == "2d":
            nv = max(1, min(5, self.brush_size_2d_var.get() + delta))
            self.brush_size_2d_var.set(nv)
        else:
            nv = max(2.0, min(24.0, self.brush_radius_3d_var.get() + delta * 1.5))
            self.brush_radius_3d_var.set(nv)

    def _switch_workspace_mode(self, mode: str) -> None:
        self.frame_2d.pack_forget()
        self.frame_3d.pack_forget()
        self.frame_gallery.pack_forget()
        if mode == "3d":
            self.frame_3d.pack(fill=tk.BOTH, expand=True)
            self._redraw_3d_viewport()
            self._refresh_3d_objects_list()
        elif mode == "gallery":
            self.frame_gallery.pack(fill=tk.BOTH, expand=True)
            self._refresh_map_gallery()
        else:
            self.frame_2d.pack(fill=tk.BOTH, expand=True)
            self._refresh_2d_levels_combo()
            self._refresh_2d_layers_list()
            self._redraw_2d_canvas()

    # ==========================================================================
    # 2D MAP & LEVEL EDITOR WORKSPACE
    # ==========================================================================
    def _build_2d_workspace(self, parent: tk.Frame) -> None:
        # Sub-toolbar for Levels & Procedural Map Generators
        sub = tk.Frame(parent, bg="#1b2028", padx=8, pady=5)
        sub.pack(side=tk.TOP, fill=tk.X)

        tk.Label(sub, text="Bölüm:", bg="#1b2028", fg=FG_MUTED, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
        self.combo_2d_level = ttk.Combobox(sub, state="readonly", width=22)
        self.combo_2d_level.pack(side=tk.LEFT, padx=4)
        self.combo_2d_level.bind("<<ComboboxSelected>>", self._on_select_2d_level)

        tk.Button(sub, text="+ Bölüm", bg=BG_CARD, fg=ACCENT_GREEN, relief=tk.FLAT, font=("Segoe UI", 8, "bold"),
                  command=self._on_add_2d_level).pack(side=tk.LEFT, padx=2)
        tk.Button(sub, text="📐 Boyut", bg=BG_CARD, fg=FG_TEXT, relief=tk.FLAT, font=("Segoe UI", 8),
                  command=self._on_resize_2d_level).pack(side=tk.LEFT, padx=2)

        tk.Label(sub, text=" | Dünya Düzeni:", bg="#1b2028", fg=FG_MUTED, font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(8, 2))
        self.layout_2d_var = tk.StringVar(value=self.world2d.layout_mode)
        cb_lay = ttk.Combobox(sub, textvariable=self.layout_2d_var, state="readonly", width=10,
                              values=["gridvania", "free", "linear"])
        cb_lay.pack(side=tk.LEFT, padx=2)
        cb_lay.bind("<<ComboboxSelected>>", lambda e: setattr(self.world2d, "layout_mode", self.layout_2d_var.get()))

        tk.Label(sub, text=" | Prosedürel Üret:", bg="#1b2028", fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(10, 4))
        for pid, plbl in [
            ("bsp_dungeon", "🏰 Zindan"),
            ("cave", "🕳️ Mağara"),
            ("island", "🏝️ Ada/Biyom"),
            ("platformer", "🪜 Platform"),
        ]:
            tk.Button(
                sub, text=plbl, bg=BG_CARD, fg=FG_TEXT, relief=tk.FLAT, font=("Segoe UI", 8),
                padx=6, command=lambda p=pid: self._on_procgen_2d(p)
            ).pack(side=tk.LEFT, padx=2)

        tk.Button(
            sub, text="🧭 A* Yol Testi", bg="#2ea043", fg="white", relief=tk.FLAT,
            font=("Segoe UI", 8, "bold"), padx=8, command=self._on_test_astar_2d
        ).pack(side=tk.RIGHT, padx=4)

        # Paned 3-Column Body
        paned = tk.PanedWindow(parent, orient=tk.HORIZONTAL, bg=BORDER_COLOR, sashwidth=4)
        paned.pack(fill=tk.BOTH, expand=True)

        # --- LEFT: Tools & Palette ---
        left = tk.Frame(paned, bg=BG_PANEL, width=255, padx=6, pady=6)
        paned.add(left, minsize=220)

        tk.Label(left, text="ARAÇLAR", bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tools_grid = tk.Frame(left, bg=BG_PANEL)
        tools_grid.pack(fill=tk.X, pady=4)
        tools_spec = [
            ("brush",   "🖌️ Fırça (B)"),
            ("erase",   "🧹 Silgi (E)"),
            ("fill",    "🪣 Doldur (G)"),
            ("line",    "📏 Çizgi (L)"),
            ("rect",    "▭ Kutu (R)"),
            ("eyedrop", "💧 Al (I)"),
            ("entity",  "👾 Varlık (O)"),
            ("select",  "🔍 Seç (M)"),
        ]
        for idx, (tid, tlbl) in enumerate(tools_spec):
            rb = tk.Radiobutton(
                tools_grid, text=tlbl, variable=self.tool_2d_var, value=tid,
                indicatoron=False, bg=BG_CARD, fg=FG_TEXT, selectcolor=ACCENT_BLUE,
                font=("Segoe UI", 8), width=14, pady=3, bd=0
            )
            rb.grid(row=idx // 2, column=idx % 2, padx=2, pady=2, sticky="ew")

        opts_row = tk.Frame(left, bg=BG_PANEL)
        opts_row.pack(fill=tk.X, pady=3)
        tk.Label(opts_row, text="Boyut:", bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        tk.Spinbox(opts_row, from_=1, to=5, textvariable=self.brush_size_2d_var, width=3,
                   bg=BG_DARK, fg="white", relief=tk.FLAT).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(opts_row, text="Oto-Tile", variable=self.autotile_2d_var,
                       bg=BG_PANEL, fg=ACCENT_GREEN, selectcolor=BG_DARK, font=("Segoe UI", 8),
                       command=self._redraw_2d_canvas).pack(side=tk.LEFT, padx=4)
        tk.Checkbutton(opts_row, text="Izgara", variable=self.show_grid_2d_var,
                       bg=BG_PANEL, fg=FG_MUTED, selectcolor=BG_DARK, font=("Segoe UI", 8),
                       command=self._redraw_2d_canvas).pack(side=tk.LEFT)
        tk.Checkbutton(opts_row, text="Simetri", variable=self.symmetry_2d_var,
                       bg=BG_PANEL, fg=ACCENT_CYAN, selectcolor=BG_DARK, font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=2)

        # Tile Palette
        tk.Label(left, text="KARO & ZEMİN PALETİ", bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(6, 2))
        tile_frame = tk.Frame(left, bg=BG_DARK, padx=4, pady=4)
        tile_frame.pack(fill=tk.X)
        self._tile_btns: Dict[int, tk.Button] = {}
        for idx, tdef in enumerate(TILE_CATALOG_2D):
            btn = tk.Button(
                tile_frame, text=f"{tdef.glyph} {tdef.name[:11]}",
                bg=tdef.color if tdef.tile_id > 0 else "#1c2128",
                fg="white", relief=tk.RAISED if tdef.tile_id == self.selected_tile_id else tk.FLAT,
                font=("Consolas", 8, "bold"), anchor="w", padx=4, pady=2,
                command=lambda tid=tdef.tile_id: self._select_tile_2d(tid)
            )
            btn.grid(row=idx // 2, column=idx % 2, padx=2, pady=2, sticky="ew")
            self._tile_btns[tdef.tile_id] = btn
        tile_frame.columnconfigure(0, weight=1)
        tile_frame.columnconfigure(1, weight=1)

        # Entity Palette
        tk.Label(left, text="VARLIKLAR & TETİKLEYİCİLER", bg=BG_PANEL, fg=ACCENT_ORANGE, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(8, 2))
        ent_frame = tk.Frame(left, bg=BG_DARK, padx=4, pady=4)
        ent_frame.pack(fill=tk.X)
        self._ent_btns: Dict[str, tk.Button] = {}
        for idx, edef in enumerate(ENTITY_CATALOG_2D):
            btn = tk.Button(
                ent_frame, text=f"{edef.glyph} {edef.label[:12]}",
                bg=BG_CARD, fg=edef.color, relief=tk.FLAT,
                font=("Segoe UI", 8, "bold"), anchor="w", padx=4, pady=2,
                command=lambda k=edef.kind: self._select_entity_2d(k)
            )
            btn.grid(row=idx // 2, column=idx % 2, padx=2, pady=2, sticky="ew")
            self._ent_btns[edef.kind] = btn
        ent_frame.columnconfigure(0, weight=1)
        ent_frame.columnconfigure(1, weight=1)

        # --- CENTER: Interactive 2D Canvas ---
        center = tk.Frame(paned, bg="#090c12")
        paned.add(center, minsize=460)

        self.canvas_2d = tk.Canvas(center, bg="#090c12", highlightthickness=0, cursor="crosshair")
        self.canvas_2d.pack(fill=tk.BOTH, expand=True)
        self.canvas_2d.bind("<Button-1>", self._on_2d_left_down)
        self.canvas_2d.bind("<B1-Motion>", self._on_2d_left_drag)
        self.canvas_2d.bind("<ButtonRelease-1>", self._on_2d_left_up)
        self.canvas_2d.bind("<Button-3>", self._on_2d_right_click)
        self.canvas_2d.bind("<B3-Motion>", self._on_2d_right_click)
        self.canvas_2d.bind("<Button-2>", self._on_2d_pan_start)
        self.canvas_2d.bind("<B2-Motion>", self._on_2d_pan_drag)
        self.canvas_2d.bind("<Motion>", self._on_2d_hover)
        self.canvas_2d.bind("<MouseWheel>", self._on_2d_wheel)

        # --- RIGHT: Layers & Inspector ---
        right = tk.Frame(paned, bg=BG_PANEL, width=290, padx=8, pady=6)
        paned.add(right, minsize=250)

        tk.Label(right, text="KATMANLAR (LAYERS)", bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.layers_listbox = tk.Listbox(
            right, bg=BG_DARK, fg=FG_TEXT, selectbackground=ACCENT_BLUE,
            height=5, font=("Segoe UI", 9), bd=0, highlightthickness=0
        )
        self.layers_listbox.pack(fill=tk.X, pady=4)
        self.layers_listbox.bind("<<ListboxSelect>>", self._on_select_layer_2d)

        lyr_btns = tk.Frame(right, bg=BG_PANEL)
        lyr_btns.pack(fill=tk.X)
        for txt, cmd in [
            ("+ Ekle", self._on_add_layer_2d),
            ("👁 Görünür", self._on_toggle_layer_vis),
            ("🔒 Kilit", self._on_toggle_layer_lock),
            ("Sil", self._on_del_layer_2d),
        ]:
            tk.Button(lyr_btns, text=txt, bg=BG_CARD, fg=FG_TEXT, relief=tk.FLAT,
                      font=("Segoe UI", 7, "bold"), padx=4, command=cmd).pack(side=tk.LEFT, padx=2)

        par_row = tk.Frame(right, bg=BG_PANEL, pady=4)
        par_row.pack(fill=tk.X)
        tk.Label(par_row, text="Parallax X/Y:", bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        self.layer_px_var = tk.DoubleVar(value=1.0)
        self.layer_py_var = tk.DoubleVar(value=1.0)
        tk.Spinbox(par_row, from_=0.0, to=2.0, increment=0.1, textvariable=self.layer_px_var, width=4,
                   bg=APPLE_BG_INPUT, fg=FG_TEXT, relief=tk.FLAT, command=self._apply_layer_props_2d).pack(side=tk.LEFT, padx=2)
        tk.Spinbox(par_row, from_=0.0, to=2.0, increment=0.1, textvariable=self.layer_py_var, width=4,
                   bg=APPLE_BG_INPUT, fg=FG_TEXT, relief=tk.FLAT, command=self._apply_layer_props_2d).pack(side=tk.LEFT, padx=2)

        # Selected Entity Inspector
        tk.Label(right, text="VARLIK ÖZELLİKLERİ", bg=BG_PANEL, fg=ACCENT_ORANGE, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(8, 2))
        self.ent_info_lbl = tk.Label(right, text="Seçili varlık yok (Araç 'O' ile ekle, 'M' ile seç).",
                                     bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 8), anchor="w", padx=6, pady=4)
        self.ent_info_lbl.pack(fill=tk.X)

        ent_form = tk.Frame(right, bg=BG_PANEL, pady=4)
        ent_form.pack(fill=tk.X)
        self.ent_id_var = tk.StringVar()
        self.ent_name_var = tk.StringVar()
        self.ent_hp_var = tk.StringVar()
        self.ent_behavior_var = tk.StringVar()

        for row_i, (lbl, var) in enumerate([
            ("ID:", self.ent_id_var),
            ("İsim:", self.ent_name_var),
            ("HP/Değer:", self.ent_hp_var),
        ]):
            tk.Label(ent_form, text=lbl, bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8)).grid(row=row_i, column=0, sticky="w", pady=2)
            tk.Entry(ent_form, textvariable=var, bg=APPLE_BG_INPUT, fg=FG_TEXT, insertbackground=FG_TEXT, relief=tk.FLAT, font=("Consolas", 8)).grid(row=row_i, column=1, sticky="ew", padx=4, pady=2)

        tk.Label(ent_form, text="Davranış:", bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8)).grid(row=3, column=0, sticky="w", pady=2)
        self.ent_behavior_cb = ttk.Combobox(ent_form, textvariable=self.ent_behavior_var, values=self._discover_behaviors())
        self.ent_behavior_cb.grid(row=3, column=1, sticky="ew", padx=4, pady=2)
        ent_form.columnconfigure(1, weight=1)

        ebtns = tk.Frame(right, bg=BG_PANEL)
        ebtns.pack(fill=tk.X, pady=2)
        tk.Button(ebtns, text="Uygula", bg=ACCENT_BLUE, fg="white", relief=tk.FLAT, font=("Segoe UI", 8, "bold"),
                  command=self._apply_entity_props_2d).pack(side=tk.LEFT, padx=2)
        tk.Button(ebtns, text="Varlığı Sil", bg=ACCENT_RED, fg="white", relief=tk.FLAT, font=("Segoe UI", 8),
                  command=self._delete_selected_entity_2d).pack(side=tk.LEFT, padx=4)

        # Quick Export Buttons
        tk.Label(right, text="2D DIŞA AKTARIM", bg=BG_PANEL, fg=ACCENT_BLUE, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(10, 2))
        tk.Button(right, text="🖼️ Mini-Harita PNG Kaydet", bg=BG_CARD, fg=FG_TEXT, relief=tk.FLAT,
                  font=("Segoe UI", 8), command=self._export_2d_png).pack(fill=tk.X, pady=2)
        tk.Button(right, text="👁️ SuraScript Kod Önizleme", bg=BG_CARD, fg=ACCENT_BLUE, relief=tk.FLAT,
                  font=("Segoe UI", 8, "bold"), command=self._preview_current_code).pack(fill=tk.X, pady=2)

    # --- 2D Helper / Actions ---
    def _discover_behaviors(self) -> List[str]:
        found = ["Guard", "Civilian", "PatrolAI", "ChaserAI"]
        bdir = os.path.join(self.project_dir, "behaviors")
        if os.path.isdir(bdir):
            for fpath in glob.glob(os.path.join(bdir, "*.behavior.json")):
                stem = os.path.basename(fpath).replace(".behavior.json", "")
                if stem not in found:
                    found.append(stem)
        return found

    def _select_tile_2d(self, tile_id: int) -> None:
        self.selected_tile_id = tile_id
        self.tool_2d_var.set("erase" if tile_id == 0 else "brush")
        for tid, btn in self._tile_btns.items():
            btn.config(relief=tk.RAISED if tid == tile_id else tk.FLAT)
        tdef = TILE_BY_ID.get(tile_id)
        if tdef:
            self.status_bar.config(text=f"Karo seçildi: [{tdef.glyph}] {tdef.name} (Katı={tdef.is_solid})")

    def _select_entity_2d(self, kind: str) -> None:
        self.selected_entity_kind = kind
        self.tool_2d_var.set("entity")
        for k, btn in self._ent_btns.items():
            btn.config(relief=tk.RAISED if k == kind else tk.FLAT)
        edef = ENTITY_BY_KIND.get(kind)
        if edef:
            self.status_bar.config(text=f"Varlık yerleştirme modu: {edef.label} ({edef.glyph})")

    def _refresh_2d_levels_combo(self) -> None:
        names = [f"{i + 1}. {l.name} ({l.cols}x{l.rows})" for i, l in enumerate(self.world2d.levels)]
        self.combo_2d_level["values"] = names
        self.combo_2d_level.current(self.world2d.active_level_idx)

    def _on_select_2d_level(self, event=None) -> None:
        idx = self.combo_2d_level.current()
        if 0 <= idx < len(self.world2d.levels):
            self.world2d.active_level_idx = idx
            self.astar_paths_overlay.clear()
            self._refresh_2d_layers_list()
            self._redraw_2d_canvas()

    def _on_add_2d_level(self) -> None:
        name = simpledialog.askstring("Yeni Bölüm", "Bölüm / Oda adı:", parent=self.root)
        if not name:
            return
        idx = len(self.world2d.levels) + 1
        lvl = Level2D(level_id=f"level_{idx}", name=name, cols=36, rows=22, world_x=(idx - 1) * 36)
        self.world2d.levels.append(lvl)
        self.world2d.active_level_idx = len(self.world2d.levels) - 1
        self._refresh_2d_levels_combo()
        self._refresh_2d_layers_list()
        self._redraw_2d_canvas()

    def _on_resize_2d_level(self) -> None:
        lvl = self.world2d.active_level
        cols = simpledialog.askinteger("Harita Genişliği", "Sütun sayısı (12-120):", initialvalue=lvl.cols, minvalue=12, maxvalue=120, parent=self.root)
        if not cols:
            return
        rows = simpledialog.askinteger("Harita Yüksekliği", "Satır sayısı (10-100):", initialvalue=lvl.rows, minvalue=10, maxvalue=100, parent=self.root)
        if not rows:
            return
        self.world2d.push_undo()
        lvl.cols, lvl.rows = cols, rows
        self._refresh_2d_levels_combo()
        self._redraw_2d_canvas()

    def _refresh_2d_layers_list(self) -> None:
        self.layers_listbox.delete(0, tk.END)
        lvl = self.world2d.active_level
        sel_idx = 0
        for idx, lyr in enumerate(lvl.layers):
            vis = "👁" if lyr.visible else "🚫"
            lck = "🔒" if lyr.locked else ""
            self.layers_listbox.insert(tk.END, f"{vis} {lyr.name} ({lyr.layer_type}) {lck}")
            if lyr.name == self.active_layer_name:
                sel_idx = idx
        if lvl.layers:
            self.layers_listbox.selection_set(sel_idx)
            self.active_layer_name = lvl.layers[sel_idx].name
            self.layer_px_var.set(lvl.layers[sel_idx].parallax_x)
            self.layer_py_var.set(lvl.layers[sel_idx].parallax_y)

    def _on_select_layer_2d(self, event=None) -> None:
        sel = self.layers_listbox.curselection()
        if not sel:
            return
        lyr = self.world2d.active_level.layers[sel[0]]
        self.active_layer_name = lyr.name
        self.layer_px_var.set(lyr.parallax_x)
        self.layer_py_var.set(lyr.parallax_y)

    def _on_add_layer_2d(self) -> None:
        name = simpledialog.askstring("Yeni Katman", "Katman adı (örn: Foreground):", parent=self.root)
        if name:
            self.world2d.push_undo()
            self.world2d.active_level.layers.append(MapLayer2D(name=name.strip(), layer_type="decor"))
            self.active_layer_name = name.strip()
            self._refresh_2d_layers_list()
            self._redraw_2d_canvas()

    def _on_toggle_layer_vis(self) -> None:
        lyr = self.world2d.active_level.get_layer(self.active_layer_name)
        if lyr:
            lyr.visible = not lyr.visible
            self._refresh_2d_layers_list()
            self._redraw_2d_canvas()

    def _on_toggle_layer_lock(self) -> None:
        lyr = self.world2d.active_level.get_layer(self.active_layer_name)
        if lyr:
            lyr.locked = not lyr.locked
            self._refresh_2d_layers_list()

    def _on_del_layer_2d(self) -> None:
        lvl = self.world2d.active_level
        if len(lvl.layers) <= 1:
            messagebox.showwarning("Katman", "En az 1 katman kalmalıdır.", parent=self.root)
            return
        self.world2d.push_undo()
        lvl.layers = [l for l in lvl.layers if l.name != self.active_layer_name]
        self.active_layer_name = lvl.layers[0].name
        self._refresh_2d_layers_list()
        self._redraw_2d_canvas()

    def _apply_layer_props_2d(self) -> None:
        lyr = self.world2d.active_level.get_layer(self.active_layer_name)
        if lyr:
            lyr.parallax_x = float(self.layer_px_var.get())
            lyr.parallax_y = float(self.layer_py_var.get())

    def _on_procgen_2d(self, preset: str) -> None:
        self.astar_paths_overlay.clear()
        self.world2d.generate_procedural(preset)
        self._refresh_2d_layers_list()
        self._redraw_2d_canvas()
        self.status_bar.config(text=f"Prosedürel 2D harita üretildi: {preset}")

    def _on_test_astar_2d(self) -> None:
        rep = self.world2d.validate_astar_connectivity()
        self.astar_paths_overlay = rep.get("paths", [])
        self._redraw_2d_canvas()
        self.status_bar.config(text=f"A* Yol Testi: {rep['message']}")
        if not rep["ok"]:
            messagebox.showwarning("A* Yol Testi", rep["message"], parent=self.root)

    def _canvas_to_cell_2d(self, cx: float, cy: float) -> Tuple[int, int]:
        ts = self.world2d.active_level.tile_size * self.zoom_2d
        col = int(math.floor((cx - self.pan_2d_x) / max(4.0, ts)))
        row = int(math.floor((cy - self.pan_2d_y) / max(4.0, ts)))
        return col, row

    def _schedule_2d_redraw(self) -> None:
        if not self._redraw_2d_pending:
            self._redraw_2d_pending = True
            self.root.after_idle(self._flush_2d_redraw)

    def _flush_2d_redraw(self) -> None:
        self._redraw_2d_pending = False
        self._redraw_2d_canvas()

    def _update_2d_hover_cursor(self) -> None:
        cv = self.canvas_2d
        cv.delete("hover_cursor")
        if self._hover_cell_2d is None:
            return
        lvl = self.world2d.active_level
        hc, hr = self._hover_cell_2d
        if not (0 <= hc < lvl.cols and 0 <= hr < lvl.rows):
            return
        ts = lvl.tile_size * self.zoom_2d
        bs = max(1, self.brush_size_2d_var.get())
        half = bs // 2
        x0 = self.pan_2d_x + max(0, hc - half) * ts
        y0 = self.pan_2d_y + max(0, hr - half) * ts
        x1 = self.pan_2d_x + min(lvl.cols, hc + bs - half) * ts
        y1 = self.pan_2d_y + min(lvl.rows, hr + bs - half) * ts
        cv.create_rectangle(x0, y0, x1, y1, outline="#ffbe0b", width=2, tags=("hover_cursor",))

    def _on_2d_hover(self, event) -> None:
        c, r = self._canvas_to_cell_2d(event.x, event.y)
        lvl = self.world2d.active_level
        if (c, r) != self._hover_cell_2d:
            self._hover_cell_2d = (c, r)
            if 0 <= c < lvl.cols and 0 <= r < lvl.rows:
                lyr = lvl.get_layer(self.active_layer_name)
                tid = lyr.get_cell(c, r) if lyr else 0
                tdef = TILE_BY_ID.get(tid)
                tname = tdef.name if tdef else "Boş"
                self.status_bar.config(
                    text=f"2D Konum: ({c}, {r}) | Katman: {self.active_layer_name} | Karo: {tname} | Varlıklar: {len(lvl.entities)}"
                )
            if self._drag_start_cell_2d is None:
                self._update_2d_hover_cursor()
            else:
                self._schedule_2d_redraw()

    def _on_2d_left_down(self, event) -> None:
        c, r = self._canvas_to_cell_2d(event.x, event.y)
        lvl = self.world2d.active_level
        if not (0 <= c < lvl.cols and 0 <= r < lvl.rows):
            return
        tool = self.tool_2d_var.get()
        if tool == "eyedrop":
            lyr = lvl.get_layer(self.active_layer_name)
            if lyr:
                tid = lyr.get_cell(c, r)
                self._select_tile_2d(tid)
            return
        if tool == "select":
            ent = next((e for e in lvl.entities if e.col == c and e.row == r), None)
            self._load_entity_inspector_2d(ent)
            return
        if tool == "entity":
            self.world2d.push_undo()
            ent = self.world2d.place_entity(self.selected_entity_kind, c, r)
            self._load_entity_inspector_2d(ent)
            self._redraw_2d_canvas()
            return
        if tool == "fill":
            self.world2d.push_undo()
            self.world2d.flood_fill(self.active_layer_name, c, r, self.selected_tile_id)
            self._redraw_2d_canvas()
            return
        if tool in ("line", "rect"):
            self._drag_start_cell_2d = (c, r)
            return
        # brush or erase (with optional X Symmetry)
        self.world2d.push_undo()
        tid = 0 if tool == "erase" else self.selected_tile_id
        bs = self.brush_size_2d_var.get()
        self.world2d.paint_cell(self.active_layer_name, c, r, tid, brush_size=bs)
        if self.symmetry_2d_var.get():
            mc = (lvl.cols - 1) - c
            self.world2d.paint_cell(self.active_layer_name, mc, r, tid, brush_size=bs)
        self._redraw_2d_canvas()

    def _on_2d_left_drag(self, event) -> None:
        c, r = self._canvas_to_cell_2d(event.x, event.y)
        lvl = self.world2d.active_level
        if not (0 <= c < lvl.cols and 0 <= r < lvl.rows):
            return
        self._hover_cell_2d = (c, r)
        tool = self.tool_2d_var.get()
        if tool in ("brush", "erase"):
            tid = 0 if tool == "erase" else self.selected_tile_id
            bs = self.brush_size_2d_var.get()
            changed = self.world2d.paint_cell(self.active_layer_name, c, r, tid, brush_size=bs)
            if self.symmetry_2d_var.get():
                mc = (lvl.cols - 1) - c
                changed += self.world2d.paint_cell(self.active_layer_name, mc, r, tid, brush_size=bs)
            if changed > 0:
                self._schedule_2d_redraw()
        elif tool in ("line", "rect"):
            self._schedule_2d_redraw()

    def _on_2d_left_up(self, event) -> None:
        if self._drag_start_cell_2d is None:
            return
        c1, r1 = self._canvas_to_cell_2d(event.x, event.y)
        c0, r0 = self._drag_start_cell_2d
        self._drag_start_cell_2d = None
        tool = self.tool_2d_var.get()
        self.world2d.push_undo()
        if tool == "line":
            self.world2d.paint_line(self.active_layer_name, c0, r0, c1, r1, self.selected_tile_id)
        elif tool == "rect":
            self.world2d.paint_rect(self.active_layer_name, c0, r0, c1, r1, self.selected_tile_id, filled=True)
        self._redraw_2d_canvas()

    def _on_2d_right_click(self, event) -> None:
        c, r = self._canvas_to_cell_2d(event.x, event.y)
        lvl = self.world2d.active_level
        if not (0 <= c < lvl.cols and 0 <= r < lvl.rows):
            return
        self.world2d.push_undo()
        if not self.world2d.remove_entity_at(c, r):
            self.world2d.paint_cell(self.active_layer_name, c, r, 0, brush_size=1)
        self._redraw_2d_canvas()

    def _on_2d_pan_start(self, event) -> None:
        self._pan_start_2d = (event.x, event.y)

    def _on_2d_pan_drag(self, event) -> None:
        if self._pan_start_2d:
            dx = event.x - self._pan_start_2d[0]
            dy = event.y - self._pan_start_2d[1]
            self.pan_2d_x += dx
            self.pan_2d_y += dy
            self._pan_start_2d = (event.x, event.y)
            self._redraw_2d_canvas()

    def _on_2d_wheel(self, event) -> None:
        factor = 1.12 if event.delta > 0 else 0.89
        self.zoom_2d = max(0.35, min(2.5, self.zoom_2d * factor))
        self._redraw_2d_canvas()

    def _load_entity_inspector_2d(self, ent: Optional[Any]) -> None:
        self.selected_entity_ref = ent
        if ent is None:
            self.ent_info_lbl.config(text="Seçili varlık yok.")
            self.ent_id_var.set("")
            self.ent_name_var.set("")
            self.ent_hp_var.set("")
            self.ent_behavior_var.set("")
            return
        self.ent_info_lbl.config(text=f"Tür: {ent.kind} @ ({ent.col}, {ent.row})", fg=ACCENT_CYAN)
        self.ent_id_var.set(str(ent.props.get("id", ent.entity_id)))
        self.ent_name_var.set(str(ent.props.get("name", "")))
        val = ent.props.get("hp", ent.props.get("gold", ent.props.get("radius", ent.props.get("heal", ""))))
        self.ent_hp_var.set(str(val))
        self.ent_behavior_var.set(str(ent.props.get("behavior", "")))

    def _apply_entity_props_2d(self) -> None:
        ent = self.selected_entity_ref
        if not ent:
            return
        self.world2d.push_undo()
        if self.ent_id_var.get().strip():
            ent.props["id"] = self.ent_id_var.get().strip()
        if self.ent_name_var.get().strip():
            ent.props["name"] = self.ent_name_var.get().strip()
        if self.ent_hp_var.get().strip().isdigit():
            v = int(self.ent_hp_var.get().strip())
            if ent.kind == "Chest":
                ent.props["gold"] = v
            elif ent.kind == "Light2D":
                ent.props["radius"] = v
            elif ent.kind == "Potion":
                ent.props["heal"] = v
            else:
                ent.props["hp"] = v
        if self.ent_behavior_var.get().strip():
            ent.props["behavior"] = self.ent_behavior_var.get().strip()
        self._redraw_2d_canvas()
        self.status_bar.config(text=f"Varlık güncellendi: {ent.kind} ({ent.props.get('id', ent.entity_id)})")

    def _delete_selected_entity_2d(self) -> None:
        ent = self.selected_entity_ref
        if not ent:
            return
        self.world2d.push_undo()
        lvl = self.world2d.active_level
        lvl.entities = [e for e in lvl.entities if e is not ent]
        self._load_entity_inspector_2d(None)
        self._redraw_2d_canvas()

    def _redraw_2d_canvas(self) -> None:
        cv = self.canvas_2d
        cv.delete("all")
        lvl = self.world2d.active_level
        ts = lvl.tile_size * self.zoom_2d
        ox, oy = self.pan_2d_x, self.pan_2d_y
        w_px, h_px = lvl.cols * ts, lvl.rows * ts

        # Map bounds background
        cv.create_rectangle(ox, oy, ox + w_px, oy + h_px, fill="#111622", outline=ACCENT_CYAN, width=1)

        use_auto = self.autotile_2d_var.get()
        # Draw visible layers
        for lyr in lvl.layers:
            if not lyr.visible:
                continue
            for (c, r), tid in lyr.grid.items():
                if not (0 <= c < lvl.cols and 0 <= r < lvl.rows) or tid <= 0:
                    continue
                tdef = TILE_BY_ID.get(tid)
                if not tdef:
                    continue
                x0 = ox + c * ts
                y0 = oy + r * ts
                x1, y1 = x0 + ts, y0 + ts
                cv.create_rectangle(x0, y0, x1, y1, fill=tdef.color, outline="")

                # Autotile connection highlight (4-neighbor edges when neighbor differs)
                if use_auto and tdef.autotile and lyr.autotile:
                    edge_col = _blend_hex(tdef.color, "#ffffff", 0.35)
                    if lyr.get_cell(c, r - 1) != tid:
                        cv.create_line(x0, y0 + 1, x1, y0 + 1, fill=edge_col, width=2)
                    if lyr.get_cell(c, r + 1) != tid:
                        cv.create_line(x0, y1 - 1, x1, y1 - 1, fill="#090c12", width=2)
                    if lyr.get_cell(c - 1, r) != tid:
                        cv.create_line(x0 + 1, y0, x0 + 1, y1, fill=edge_col, width=2)
                    if lyr.get_cell(c + 1, r) != tid:
                        cv.create_line(x1 - 1, y0, x1 - 1, y1, fill="#090c12", width=2)

                if ts >= 18 and tdef.glyph not in (".", ","):
                    cv.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=tdef.glyph, fill="#e2e8f0", font=("Consolas", max(7, int(ts * 0.36))))

        # Grid lines
        if self.show_grid_2d_var.get() and ts >= 10:
            for c in range(lvl.cols + 1):
                gx = ox + c * ts
                cv.create_line(gx, oy, gx, oy + h_px, fill="#1e2636")
            for r in range(lvl.rows + 1):
                gy = oy + r * ts
                cv.create_line(ox, gy, ox + w_px, gy, fill="#1e2636")

        # A* Connectivity Overlay
        for path in self.astar_paths_overlay:
            if len(path) >= 2:
                pts = []
                for pc, pr in path:
                    pts.extend([ox + (pc + 0.5) * ts, oy + (pr + 0.5) * ts])
                cv.create_line(*pts, fill="#00ff88", width=2, dash=(4, 3))

        # Entities & Gizmos
        for ent in lvl.entities:
            edef = ENTITY_BY_KIND.get(ent.kind)
            col = edef.color if edef else "#ffffff"
            glyph = edef.glyph if edef else "?"
            ex = ox + (ent.col + 0.5) * ts
            ey = oy + (ent.row + 0.5) * ts
            rad = max(5.0, ts * 0.36)
            if ent.kind == "Light2D":
                lrad = (float(ent.props.get("radius", 180)) / max(8, lvl.tile_size)) * ts
                cv.create_oval(ex - lrad, ey - lrad, ex + lrad, ey + lrad, outline="#ff9f1c", dash=(3, 4))
            outline_w = 3 if ent is self.selected_entity_ref else 1
            cv.create_oval(ex - rad, ey - rad, ex + rad, ey + rad, fill=col, outline="white", width=outline_w)
            cv.create_text(ex, ey, text=glyph, fill="#090c12", font=("Consolas", max(8, int(ts * 0.4)), "bold"))

        # Drag line / rect preview
        if self._drag_start_cell_2d and self._hover_cell_2d:
            c0, r0 = self._drag_start_cell_2d
            c1, r1 = self._hover_cell_2d
            tool = self.tool_2d_var.get()
            if tool == "line":
                for lc, lr in bresenham_cells(c0, r0, c1, r1):
                    cv.create_rectangle(ox + lc * ts, oy + lr * ts, ox + (lc + 1) * ts, oy + (lr + 1) * ts, outline=ACCENT_CYAN, width=2)
            elif tool == "rect":
                mc, xc = min(c0, c1), max(c0, c1)
                mr, xr = min(r0, r1), max(r0, r1)
                cv.create_rectangle(ox + mc * ts, oy + mr * ts, ox + (xc + 1) * ts, oy + (xr + 1) * ts, outline=ACCENT_CYAN, width=2)

        # Hover footprint
        if self._hover_cell_2d:
            hc, hr = self._hover_cell_2d
            if 0 <= hc < lvl.cols and 0 <= hr < lvl.rows:
                bs = self.brush_size_2d_var.get() if self.tool_2d_var.get() in ("brush", "erase") else 1
                half = bs // 2
                x0 = ox + max(0, hc - half) * ts
                y0 = oy + max(0, hr - half) * ts
                x1 = ox + min(lvl.cols, hc + bs - half) * ts
                y1 = oy + min(lvl.rows, hr + bs - half) * ts
                cv.create_rectangle(x0, y0, x1, y1, outline="#ffbe0b", width=2, tags=("hover_cursor",))

    # ==========================================================================
    # 3D TERRAIN, BIOME & SCENE WORLD BUILDER WORKSPACE
    # ==========================================================================
    def _build_3d_workspace(self, parent: tk.Frame) -> None:
        # Sub-toolbar for 3D View & Terrain Generators
        sub = tk.Frame(parent, bg="#1b2028", padx=8, pady=5)
        sub.pack(side=tk.TOP, fill=tk.X)

        tk.Label(sub, text="Görünüm:", bg="#1b2028", fg=FG_MUTED, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT)
        for vid, vlbl in [("iso3d", "🧊 3D Perspektif"), ("top2d", "🗺️ Üstten Harita")]:
            tk.Radiobutton(
                sub, text=vlbl, variable=self.view_3d_type_var, value=vid,
                indicatoron=False, bg=BG_CARD, fg=FG_TEXT, selectcolor=ACCENT_PURPLE,
                font=("Segoe UI", 8, "bold"), padx=8, pady=3, bd=0,
                command=self._redraw_3d_viewport
            ).pack(side=tk.LEFT, padx=2)

        tk.Checkbutton(sub, text="Tel Kafes", variable=self.show_wireframe_3d_var,
                       bg="#1b2028", fg=FG_MUTED, selectcolor=BG_DARK, font=("Segoe UI", 8),
                       command=self._redraw_3d_viewport).pack(side=tk.LEFT, padx=6)

        tk.Label(sub, text=" | Prosedürel Arazi:", bg="#1b2028", fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=(8, 4))
        for pid, plbl in [
            ("alpine_peaks", "🏔️ Dağlar"),
            ("archipelago_island", "🏝️ Ada"),
            ("canyon_valley", "🏜️ Kanyon"),
            ("rolling_meadow", "🌾 Çayır"),
            ("flat", "⬜ Düz"),
        ]:
            tk.Button(sub, text=plbl, bg=BG_CARD, fg=FG_TEXT, relief=tk.FLAT, font=("Segoe UI", 8),
                      padx=6, command=lambda p=pid: self._on_procgen_3d(p)).pack(side=tk.LEFT, padx=2)

        tk.Button(sub, text="🎨 Oto-Biyom Boya", bg="#238636", fg="white", relief=tk.FLAT,
                  font=("Segoe UI", 8, "bold"), padx=8, command=self._on_auto_biome_3d).pack(side=tk.RIGHT, padx=4)

        paned = tk.PanedWindow(parent, orient=tk.HORIZONTAL, bg=BORDER_COLOR, sashwidth=4)
        paned.pack(fill=tk.BOTH, expand=True)

        # --- LEFT: 3D Tools, Brushes & Prefabs ---
        left = tk.Frame(paned, bg=BG_PANEL, width=265, padx=6, pady=6)
        paned.add(left, minsize=230)

        tk.Label(left, text="3D DÜNYA MODU", bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        m_frame = tk.Frame(left, bg=BG_PANEL)
        m_frame.pack(fill=tk.X, pady=4)
        for idx, (mid, mlbl) in enumerate([
            ("sculpt",   "⛰️ Yontma"),
            ("splat",    "🎨 Doku Boya"),
            ("foliage",  "🌲 Bitki Saç"),
            ("object",   "🏠 3D Nesne"),
            ("erase_obj","🗑️ Obje Sil"),
        ]):
            tk.Radiobutton(
                m_frame, text=mlbl, variable=self.mode_3d_var, value=mid,
                indicatoron=False, bg=BG_CARD, fg=FG_TEXT, selectcolor=ACCENT_PURPLE,
                font=("Segoe UI", 8, "bold"), width=13, pady=3, bd=0,
                command=self._refresh_3d_palette_frame
            ).grid(row=idx // 2, column=idx % 2, padx=2, pady=2, sticky="ew")

        # Brush sliders
        tk.Label(left, text="FIRÇA AYARLARI", bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(6, 2))
        tk.Label(left, text="Yarıçap (m):", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 8)).pack(anchor="w")
        tk.Scale(left, from_=2.0, to=24.0, resolution=1.0, orient=tk.HORIZONTAL,
                 variable=self.brush_radius_3d_var, bg=BG_PANEL, fg=FG_TEXT, highlightthickness=0).pack(fill=tk.X)
        tk.Label(left, text="Güç / Yoğunluk:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 8)).pack(anchor="w")
        tk.Scale(left, from_=0.1, to=3.0, resolution=0.1, orient=tk.HORIZONTAL,
                 variable=self.brush_strength_3d_var, bg=BG_PANEL, fg=FG_TEXT, highlightthickness=0).pack(fill=tk.X)

        snap_row = tk.Frame(left, bg=BG_PANEL)
        snap_row.pack(fill=tk.X, pady=3)
        tk.Checkbutton(snap_row, text="Grid Snap (2m)", variable=self.snap_3d_var,
                       bg=BG_PANEL, fg=ACCENT_CYAN, selectcolor=BG_DARK, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        ttk.Combobox(snap_row, textvariable=self.falloff_3d_var, state="readonly", width=9,
                     values=["smooth", "linear", "constant"]).pack(side=tk.RIGHT)

        # Dynamic sub-palette frame
        self.palette_3d_box = tk.LabelFrame(left, text="Alt Araç Seçimi", bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold"), padx=4, pady=4)
        self.palette_3d_box.pack(fill=tk.BOTH, expand=True, pady=(6, 0))
        self._refresh_3d_palette_frame()

        # --- CENTER: Interactive 3D & Top-Down Viewport ---
        center = tk.Frame(paned, bg="#070a10")
        paned.add(center, minsize=480)

        self.canvas_3d = tk.Canvas(center, bg="#070a10", highlightthickness=0, cursor="crosshair")
        self.canvas_3d.pack(fill=tk.BOTH, expand=True)
        self.canvas_3d.bind("<Button-1>", self._on_3d_left_down)
        self.canvas_3d.bind("<B1-Motion>", self._on_3d_left_drag)
        self.canvas_3d.bind("<Button-3>", self._on_3d_orbit_start)
        self.canvas_3d.bind("<B3-Motion>", self._on_3d_orbit_drag)
        self.canvas_3d.bind("<Button-2>", self._on_3d_orbit_start)
        self.canvas_3d.bind("<B2-Motion>", self._on_3d_orbit_drag)
        self.canvas_3d.bind("<MouseWheel>", self._on_3d_wheel)

        # --- RIGHT: Environment, SuraGL & Objects Inspector ---
        right = tk.Frame(paned, bg=BG_PANEL, width=295, padx=8, pady=6)
        paned.add(right, minsize=250)

        tk.Label(right, text="SURAGL ATMOSFER & CHUNK", bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        env = tk.Frame(right, bg=BG_PANEL, pady=4)
        env.pack(fill=tk.X)

        self.biome_3d_var = tk.StringVar(value=self.world3d.biome)
        self.skybox_3d_var = tk.StringVar(value=self.world3d.skybox)
        self.lut_3d_var = tk.StringVar(value=self.world3d.lut)
        self.water_3d_var = tk.DoubleVar(value=self.world3d.water_level)
        self.fog_3d_var = tk.DoubleVar(value=self.world3d.fog_density)

        for r_i, (lbl, var, vals) in enumerate([
            ("Biyom:", self.biome_3d_var, ["meadow", "alpine", "autumn", "canyon"]),
            ("Gökyüzü:", self.skybox_3d_var, ["day", "sunset", "night", "cyberpunk"]),
            ("LUT Tema:", self.lut_3d_var, ["natural", "dungeon_amber", "cyberpunk", "matrix", "noir"]),
        ]):
            tk.Label(env, text=lbl, bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8)).grid(row=r_i, column=0, sticky="w", pady=2)
            cb = ttk.Combobox(env, textvariable=var, state="readonly", values=vals, width=16)
            cb.grid(row=r_i, column=1, sticky="ew", padx=4, pady=2)
            cb.bind("<<ComboboxSelected>>", lambda e: self._sync_env_3d())
        env.columnconfigure(1, weight=1)

        tk.Label(right, text="Su Seviyesi:", bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8)).pack(anchor="w")
        tk.Scale(right, from_=-4.0, to=8.0, resolution=0.25, orient=tk.HORIZONTAL,
                 variable=self.water_3d_var, bg=BG_PANEL, fg=ACCENT_CYAN, highlightthickness=0,
                 command=lambda v: self._sync_env_3d()).pack(fill=tk.X)

        tk.Label(right, text="SAHNE OBJELERİ & NPC", bg=BG_PANEL, fg=ACCENT_ORANGE, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(8, 2))
        self.objs_3d_listbox = tk.Listbox(
            right, bg=BG_DARK, fg=FG_TEXT, selectbackground=ACCENT_PURPLE,
            height=8, font=("Consolas", 8), bd=0, highlightthickness=0
        )
        self.objs_3d_listbox.pack(fill=tk.BOTH, expand=True, pady=2)
        self.objs_3d_listbox.bind("<<ListboxSelect>>", self._on_select_obj_3d)

        obtn_row = tk.Frame(right, bg=BG_PANEL)
        obtn_row.pack(fill=tk.X, pady=3)
        tk.Button(obtn_row, text="↻ +45° Döndür", bg=BG_CARD, fg=FG_TEXT, relief=tk.FLAT, font=("Segoe UI", 8),
                  command=self._rotate_selected_obj_3d).pack(side=tk.LEFT, padx=2)
        tk.Button(obtn_row, text="🗑️ Seçiliyi Sil", bg=ACCENT_RED, fg="white", relief=tk.FLAT, font=("Segoe UI", 8),
                  command=self._delete_selected_obj_3d).pack(side=tk.LEFT, padx=4)

        tk.Label(right, text="3D DIŞA AKTARIM", bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(8, 2))
        tk.Button(right, text="🧊 .OBJ 3D Arazi Mesh Kaydet", bg="#5c2d91", fg="white", relief=tk.FLAT,
                  font=("Segoe UI", 8, "bold"), command=self._export_3d_obj).pack(fill=tk.X, pady=2)
        tk.Button(right, text="🖼️ Heightmap .PNG Kaydet", bg=BG_CARD, fg=FG_TEXT, relief=tk.FLAT,
                  font=("Segoe UI", 8), command=self._export_3d_png).pack(fill=tk.X, pady=2)
        tk.Button(right, text="⛰️ Heightmap / GeoTIFF İçe Aktar", bg="#0e7490", fg="white", relief=tk.FLAT,
                  font=("Segoe UI", 8, "bold"), command=self._import_3d_heightmap).pack(fill=tk.X, pady=2)
        tk.Button(right, text="👁️ SuraGL Kodu Önizleme", bg=BG_CARD, fg="#4ec9b0", relief=tk.FLAT,
                  font=("Segoe UI", 8, "bold"), command=self._preview_current_code).pack(fill=tk.X, pady=2)

    def _refresh_3d_palette_frame(self) -> None:
        for ch in self.palette_3d_box.winfo_children():
            ch.destroy()
        mode = self.mode_3d_var.get()
        if mode == "sculpt":
            brushes = [
                ("raise", "⬆ Yükselt"), ("lower", "⬇ Alçalt"), ("flatten", "═ Düzleştir"),
                ("smooth", "〰 Yumuşat"), ("noise", "⛰ Gürültü"), ("terrace", "▤ Teras"),
                ("erosion", "💧 Erozyon"), ("ramp", "📐 Rampa"), ("hole", "🕳️ Delik Aç"),
                ("unhole", "🧱 Delik Kapat"),
            ]
            for i, (bid, blbl) in enumerate(brushes):
                tk.Radiobutton(
                    self.palette_3d_box, text=blbl, variable=self.sculpt_brush_var, value=bid,
                    indicatoron=False, bg=BG_CARD, fg=FG_TEXT, selectcolor=ACCENT_BLUE,
                    font=("Segoe UI", 8), pady=3, bd=0
                ).grid(row=i // 2, column=i % 2, padx=2, pady=2, sticky="ew")
            self.palette_3d_box.columnconfigure(0, weight=1)
            self.palette_3d_box.columnconfigure(1, weight=1)
        elif mode == "splat":
            for mid, mname, mcol in SPLAT_MATERIALS_3D:
                tk.Radiobutton(
                    self.palette_3d_box, text=f"■ {mname}", variable=self.splat_id_var, value=mid,
                    indicatoron=False, bg=mcol, fg="white" if mid != 3 else "#111111",
                    selectcolor=ACCENT_BLUE, font=("Segoe UI", 8, "bold"), pady=3, bd=0, anchor="w"
                ).pack(fill=tk.X, pady=2)
        elif mode == "foliage":
            for fk, flbl in [
                ("tree_pine", "🌲 Çam Ağacı"),
                ("tree_oak", "🌳 Meşe Ağacı"),
                ("rock", "🪨 Kaya Kümesi"),
                ("bush", "🌿 Çalı & Ot"),
                ("torch", "🔥 Meşale Dizisi"),
            ]:
                tk.Radiobutton(
                    self.palette_3d_box, text=flbl, variable=self.foliage_kind_var, value=fk,
                    indicatoron=False, bg=BG_CARD, fg=FG_TEXT, selectcolor=ACCENT_GREEN,
                    font=("Segoe UI", 8, "bold"), pady=4, bd=0, anchor="w"
                ).pack(fill=tk.X, pady=2)
        elif mode == "object":
            for ok, olbl, ocol, _ in OBJECT_3D_CATALOG:
                tk.Radiobutton(
                    self.palette_3d_box, text=olbl, variable=self.object_kind_var, value=ok,
                    indicatoron=False, bg=BG_CARD, fg=ocol, selectcolor=ACCENT_PURPLE,
                    font=("Segoe UI", 8), pady=2, bd=0, anchor="w"
                ).pack(fill=tk.X, pady=1)
        else:
            tk.Label(
                self.palette_3d_box,
                text="Silgi modu aktif.\nHaritaya tıklayarak fırça\nyarıçapındaki 3D objeleri silin.",
                bg=BG_PANEL, fg=ACCENT_RED, font=("Segoe UI", 8), justify="left"
            ).pack(anchor="w", pady=8)

    def _sync_env_3d(self) -> None:
        self.world3d.biome = self.biome_3d_var.get()
        self.world3d.skybox = self.skybox_3d_var.get()
        self.world3d.lut = self.lut_3d_var.get()
        self.world3d.water_level = float(self.water_3d_var.get())
        self._redraw_3d_viewport()

    def _on_procgen_3d(self, preset: str) -> None:
        self.world3d.push_undo()
        self.world3d.terrain.generate_preset(preset, water_level=self.world3d.water_level)
        self._redraw_3d_viewport()
        self.status_bar.config(text=f"3D prosedürel arazi üretildi: {preset}")

    def _on_auto_biome_3d(self) -> None:
        self.world3d.push_undo()
        self.world3d.terrain.auto_paint_biomes(water_level=self.world3d.water_level)
        self._redraw_3d_viewport()
        self.status_bar.config(text="Yükseklik ve eğime göre biyom dokuları otomatik boyandı.")

    def _project_3d_point(self, wx: float, wy: float, wz: float, cw: float, ch: float) -> Tuple[float, float, float]:
        """Projects 3D world point (wx, wy, wz) to 2D canvas coordinates + depth."""
        yaw = math.radians(self.cam_yaw_3d)
        pitch = math.radians(self.cam_pitch_3d)
        # Rotate around Y
        rx = wx * math.cos(yaw) - wz * math.sin(yaw)
        rz = wx * math.sin(yaw) + wz * math.cos(yaw)
        # Rotate around X (pitch)
        ry = wy * math.cos(pitch) - rz * math.sin(pitch)
        depth = wy * math.sin(pitch) + rz * math.cos(pitch)
        scale = self.cam_zoom_3d
        sx = cw * 0.5 + rx * scale
        sy = ch * 0.54 - ry * scale
        return sx, sy, depth

    def _canvas_to_world_3d(self, sx: float, sy: float) -> Optional[Tuple[float, float]]:
        """Maps a 2D canvas click onto world (wx, wz) in either Top-Down or 3D Iso view."""
        cv = self.canvas_3d
        cw = max(100.0, float(cv.winfo_width()))
        ch = max(100.0, float(cv.winfo_height()))
        t = self.world3d.terrain

        if self.view_3d_type_var.get() == "top2d":
            margin = 24.0
            side = min(cw - 2 * margin, ch - 2 * margin)
            ox = (cw - side) * 0.5
            oy = (ch - side) * 0.5
            nx = (sx - ox) / max(1.0, side)
            nz = (sy - oy) / max(1.0, side)
            if 0.0 <= nx <= 1.0 and 0.0 <= nz <= 1.0:
                wx = (nx - 0.5) * t.world_width
                wz = (nz - 0.5) * t.world_depth
                return wx, wz
            return None

        # Pick nearest projected terrain vertex in 3D view
        best_dist = 1e9
        best_pos: Optional[Tuple[float, float]] = None
        for _, _, wx, wz, px, py in self._projected_3d_cells:
            d = (px - sx) ** 2 + (py - sy) ** 2
            if d < best_dist:
                best_dist = d
                best_pos = (wx, wz)
        if best_pos is not None and best_dist < 4200.0:
            return best_pos
        return None

    def _apply_3d_tool_at(self, wx: float, wz: float, is_click: bool) -> None:
        mode = self.mode_3d_var.get()
        rad = float(self.brush_radius_3d_var.get())
        strength = float(self.brush_strength_3d_var.get())
        falloff = self.falloff_3d_var.get()

        if mode == "sculpt":
            btype = self.sculpt_brush_var.get()
            if btype == "ramp" and is_click:
                if self._ramp_start_3d is None:
                    self._ramp_start_3d = (wx, wz, self.world3d.terrain.get_height_at(wx, wz))
                    self.status_bar.config(text=f"Rampa başlangıcı seçildi ({wx:.1f}, {wz:.1f}) — bitişe tıklayın.")
                    return
                self.world3d.terrain.apply_brush(
                    wx, wz, "ramp", radius=rad, strength=strength, falloff=falloff, ramp_start=self._ramp_start_3d
                )
                self._ramp_start_3d = None
            else:
                self.world3d.terrain.apply_brush(
                    wx, wz, btype, radius=rad, strength=strength * (1.0 if is_click else 0.45), falloff=falloff
                )
        elif mode == "splat":
            self.world3d.terrain.apply_brush(
                wx, wz, "splat", radius=rad, strength=strength, falloff=falloff, splat_id=self.splat_id_var.get()
            )
        elif mode == "foliage":
            cnt = max(1, int(round(strength * 4))) if is_click else 2
            self.world3d.scatter_foliage(wx, wz, radius=rad, kind=self.foliage_kind_var.get(), count=cnt)
            self._refresh_3d_objects_list()
        elif mode == "object" and is_click:
            kind = self.object_kind_var.get()
            mpath = ""
            if kind == "custom_model":
                mpath = filedialog.askopenfilename(
                    title="3D Model Seç (.glb / .obj / .gltf)",
                    filetypes=[("3D Models", "*.glb *.gltf *.obj *.fbx"), ("All", "*.*")],
                    parent=self.root
                ) or ""
                if not mpath:
                    return
            self.world3d.place_object(kind, wx, wz, snap=self.snap_3d_var.get(), model_path=mpath)
            self._refresh_3d_objects_list()
        elif mode == "erase_obj":
            removed = self.world3d.remove_objects_near(wx, wz, radius=max(2.0, rad * 0.5))
            if removed > 0:
                self._refresh_3d_objects_list()

        self._redraw_3d_viewport()
        h = self.world3d.terrain.get_height_at(wx, wz)
        self.status_bar.config(text=f"3D Konum: ({wx:.1f}, {h:.2f}m, {wz:.1f}) | Objeler: {len(self.world3d.objects)}")

    def _on_3d_left_down(self, event) -> None:
        pos = self._canvas_to_world_3d(event.x, event.y)
        if pos is None:
            return
        self.world3d.push_undo()
        self._apply_3d_tool_at(pos[0], pos[1], is_click=True)

    def _on_3d_left_drag(self, event) -> None:
        pos = self._canvas_to_world_3d(event.x, event.y)
        if pos is None:
            return
        if self.mode_3d_var.get() in ("sculpt", "splat", "foliage", "erase_obj"):
            self._apply_3d_tool_at(pos[0], pos[1], is_click=False)

    def _on_3d_orbit_start(self, event) -> None:
        self._orbit_start_3d = (event.x, event.y)

    def _on_3d_orbit_drag(self, event) -> None:
        if not self._orbit_start_3d:
            return
        dx = event.x - self._orbit_start_3d[0]
        dy = event.y - self._orbit_start_3d[1]
        self._orbit_start_3d = (event.x, event.y)
        self.cam_yaw_3d = (self.cam_yaw_3d + dx * 0.6) % 360.0
        self.cam_pitch_3d = max(10.0, min(85.0, self.cam_pitch_3d + dy * 0.45))
        self._redraw_3d_viewport()

    def _on_3d_wheel(self, event) -> None:
        factor = 1.1 if event.delta > 0 else 0.9
        self.cam_zoom_3d = max(3.0, min(25.0, self.cam_zoom_3d * factor))
        self._redraw_3d_viewport()

    def _refresh_3d_objects_list(self) -> None:
        self.objs_3d_listbox.delete(0, tk.END)
        for o in self.world3d.objects:
            self.objs_3d_listbox.insert(tk.END, f"{o.obj_id} ({o.x:.1f}, {o.y:.1f}, {o.z:.1f})")

    def _on_select_obj_3d(self, event=None) -> None:
        sel = self.objs_3d_listbox.curselection()
        self.selected_obj_3d_idx = sel[0] if sel else None
        self._redraw_3d_viewport()

    def _rotate_selected_obj_3d(self) -> None:
        if self.selected_obj_3d_idx is not None and 0 <= self.selected_obj_3d_idx < len(self.world3d.objects):
            self.world3d.push_undo()
            o = self.world3d.objects[self.selected_obj_3d_idx]
            o.yaw = (o.yaw + 45.0) % 360.0
            self._redraw_3d_viewport()

    def _delete_selected_obj_3d(self) -> None:
        if self.selected_obj_3d_idx is not None and 0 <= self.selected_obj_3d_idx < len(self.world3d.objects):
            self.world3d.push_undo()
            self.world3d.objects.pop(self.selected_obj_3d_idx)
            self.selected_obj_3d_idx = None
            self._refresh_3d_objects_list()
            self._redraw_3d_viewport()

    def _redraw_3d_viewport(self) -> None:
        cv = self.canvas_3d
        cv.delete("all")
        cw = max(400.0, float(cv.winfo_width() or 700))
        ch = max(300.0, float(cv.winfo_height() or 560))
        t = self.world3d.terrain
        splat_cols = {mid: mcol for mid, _, mcol in SPLAT_MATERIALS_3D}

        # Sky gradient hint based on skybox
        sky_bg = {"day": "#0f1c2e", "sunset": "#281523", "night": "#060812", "cyberpunk": "#190726"}.get(self.world3d.skybox, "#070a10")
        cv.configure(bg=sky_bg)

        if self.view_3d_type_var.get() == "top2d":
            margin = 24.0
            side = min(cw - 2 * margin, ch - 2 * margin)
            ox, oy = (cw - side) * 0.5, (ch - side) * 0.5
            dx = side / max(1, t.cols - 1)
            dz = side / max(1, t.rows - 1)
            for gz in range(t.rows - 1):
                for gx in range(t.cols - 1):
                    x0, y0 = ox + gx * dx, oy + gz * dz
                    if t.holes[gz][gx]:
                        cv.create_rectangle(x0, y0, x0 + dx, y0 + dz, fill="#000000", outline="")
                        continue
                    h = t.heights[gz][gx]
                    base = splat_cols.get(t.splats[gz][gx], "#3a7d44")
                    if h < self.world3d.water_level:
                        col = _blend_hex(base, "#1d6fa5", 0.65)
                    else:
                        shade = max(0.0, min(1.0, (h + 4.0) / 16.0))
                        col = _blend_hex("#152018", base, 0.35 + shade * 0.65)
                    cv.create_rectangle(x0, y0, x0 + dx + 1, y0 + dz + 1, fill=col, outline="")
            for idx, o in enumerate(self.world3d.objects):
                nx = o.x / max(1.0, t.world_width) + 0.5
                nz = o.z / max(1.0, t.world_depth) + 0.5
                px, py = ox + nx * side, oy + nz * side
                r = 5 if idx == self.selected_obj_3d_idx else 3.5
                cv.create_oval(px - r, py - r, px + r, py + r, fill=o.color, outline="white")
            return

        # 3D Isometric / Perspective Terrain Mesh
        proj = [[None for _ in range(t.cols)] for _ in range(t.rows)]
        self._projected_3d_cells.clear()
        for gz in range(t.rows):
            for gx in range(t.cols):
                wx, wz = t.grid_to_world(gx, gz)
                wy = t.heights[gz][gx]
                sx, sy, depth = self._project_3d_point(wx, wy, wz, cw, ch)
                proj[gz][gx] = (sx, sy, depth, wy)
                self._projected_3d_cells.append((gx, gz, wx, wz, sx, sy))

        quads = []
        wire_col = "#243044" if self.show_wireframe_3d_var.get() else ""
        for gz in range(t.rows - 1):
            for gx in range(t.cols - 1):
                if t.holes[gz][gx] or t.holes[gz][gx + 1] or t.holes[gz + 1][gx] or t.holes[gz + 1][gx + 1]:
                    continue
                p00 = proj[gz][gx]
                p10 = proj[gz][gx + 1]
                p11 = proj[gz + 1][gx + 1]
                p01 = proj[gz + 1][gx]
                avg_depth = (p00[2] + p10[2] + p11[2] + p01[2]) * 0.25
                avg_h = (p00[3] + p10[3] + p11[3] + p01[3]) * 0.25

                base = splat_cols.get(t.splats[gz][gx], "#3a7d44")
                slope_x = p10[3] - p00[3]
                slope_z = p01[3] - p00[3]
                sun_dot = max(0.2, min(1.0, 0.65 + (slope_x * -0.18 + slope_z * 0.12)))
                if avg_h < self.world3d.water_level:
                    col = _blend_hex("#0d3b66", "#2a9df4", max(0.2, min(0.9, 0.7 + avg_h * 0.05)))
                else:
                    col = _blend_hex("#0b1116", base, sun_dot)
                quads.append((avg_depth, p00[0], p00[1], p10[0], p10[1], p11[0], p11[1], p01[0], p01[1], col))

        # Painter's algorithm (back to front)
        quads.sort(key=lambda q: q[0])
        for _, x0, y0, x1, y1, x2, y2, x3, y3, col in quads:
            cv.create_polygon(x0, y0, x1, y1, x2, y2, x3, y3, fill=col, outline=wire_col)

        # Render 3D Objects depth-sorted
        obj_draw = []
        for idx, o in enumerate(self.world3d.objects):
            sx, sy, depth = self._project_3d_point(o.x, o.y, o.z, cw, ch)
            obj_draw.append((depth, idx, o, sx, sy))
        obj_draw.sort(key=lambda item: item[0])

        for _, idx, o, sx, sy in obj_draw:
            s = max(4.0, o.scale * (self.cam_zoom_3d * 0.7))
            sel_out = "#ffffff" if idx == self.selected_obj_3d_idx else "#111622"
            if o.kind in ("tree_pine", "tree_oak"):
                cv.create_line(sx, sy, sx, sy - s * 0.6, fill="#6b4423", width=max(2, int(s * 0.25)))
                cv.create_polygon(sx - s * 0.7, sy - s * 0.4, sx + s * 0.7, sy - s * 0.4, sx, sy - s * 2.1, fill=o.color, outline=sel_out)
            elif o.kind in ("house", "tower"):
                h_mult = 2.1 if o.kind == "tower" else 1.15
                cv.create_rectangle(sx - s * 0.8, sy - s * h_mult, sx + s * 0.8, sy, fill=o.color, outline=sel_out)
                cv.create_polygon(sx - s * 0.95, sy - s * h_mult, sx + s * 0.95, sy - s * h_mult, sx, sy - s * (h_mult + 0.7), fill="#8b2635", outline=sel_out)
            elif o.kind in ("light_point", "torch"):
                cv.create_oval(sx - s * 0.9, sy - s * 1.4, sx + s * 0.9, sy + s * 0.4, outline="#ffe066", dash=(2, 2))
                cv.create_oval(sx - s * 0.35, sy - s * 0.85, sx + s * 0.35, sy - s * 0.15, fill="#ffbe0b", outline=sel_out)
            else:
                cv.create_oval(sx - s * 0.45, sy - s * 0.9, sx + s * 0.45, sy, fill=o.color, outline=sel_out)

    # ==========================================================================
    # MAP GALLERY & TURKEY PIECE-BY-PIECE REGION MAPPER WORKSPACE
    # ==========================================================================
    def _build_gallery_workspace(self, parent: tk.Frame) -> None:
        from surascript.engine.turkey_mapper import TURKEY_LOCATIONS, TurkeyRegionMapper
        self.turkey_mapper = TurkeyRegionMapper()
        self.current_region_plan = None
        self.selected_region_tile: Tuple[int, int] = (0, 0)
        self._gallery_entries: List[Dict[str, Any]] = []

        paned = tk.PanedWindow(parent, orient=tk.HORIZONTAL, bg=BORDER_COLOR, sashwidth=4)
        paned.pack(fill=tk.BOTH, expand=True)

        # LEFT: Turkey Piece-by-Piece Region Planner & Tile Grid
        left = tk.Frame(paned, bg=BG_PANEL, width=410, padx=10, pady=8)
        paned.add(left, minsize=360)

        tk.Label(
            left, text="🇹🇷 TÜRKİYE PARÇA PARÇA HARİTALAMA SİSTEMİ",
            bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")
        tk.Label(
            left, text="81 il + ilçe seçin veya yazın; bölgeyi N×M karolara bölüp parça parça indirin.",
            bg=BG_PANEL, fg=FG_MUTED, font=("Segoe UI", 8), wraplength=380, justify="left"
        ).pack(anchor="w", pady=(2, 6))

        form = tk.Frame(left, bg=BG_DARK, padx=8, pady=6)
        form.pack(fill=tk.X)

        tk.Label(form, text="Konum (İl/İlçe):", bg=BG_DARK, fg=FG_TEXT, font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w", pady=3)
        self.tr_loc_var = tk.StringVar(value="Karacabey, Bursa")
        ttk.Combobox(
            form, textvariable=self.tr_loc_var,
            values=sorted(TURKEY_LOCATIONS.keys()), width=24
        ).grid(row=0, column=1, columnspan=3, sticky="ew", padx=4, pady=3)

        tk.Label(form, text="Izgara (SxS):", bg=BG_DARK, fg=FG_TEXT, font=("Segoe UI", 8)).grid(row=1, column=0, sticky="w", pady=3)
        self.tr_grid_var = tk.StringVar(value="3x3")
        ttk.Combobox(form, textvariable=self.tr_grid_var, state="readonly", values=["2x2", "3x3", "4x4"], width=7).grid(row=1, column=1, sticky="w", padx=4)

        tk.Label(form, text="Karo Yarıçap:", bg=BG_DARK, fg=FG_TEXT, font=("Segoe UI", 8)).grid(row=1, column=2, sticky="w", padx=(6, 2))
        self.tr_radius_var = tk.StringVar(value="0.35")
        ttk.Combobox(form, textvariable=self.tr_radius_var, state="readonly", values=["0.25", "0.35", "0.50"], width=6).grid(row=1, column=3, sticky="w", padx=2)

        tk.Label(form, text="Hedef Mod:", bg=BG_DARK, fg=FG_TEXT, font=("Segoe UI", 8)).grid(row=2, column=0, sticky="w", pady=3)
        self.tr_mode_var = tk.StringVar(value="2d")
        ttk.Combobox(form, textvariable=self.tr_mode_var, state="readonly", values=["2d", "3d"], width=7).grid(row=2, column=1, sticky="w", padx=4)
        form.columnconfigure(1, weight=1)

        btn_row = tk.Frame(left, bg=BG_PANEL, pady=6)
        btn_row.pack(fill=tk.X)
        tk.Button(
            btn_row, text="📐 Bölge Planla", bg=ACCENT_BLUE, fg="white", relief=tk.FLAT,
            font=("Segoe UI", 8, "bold"), padx=8, pady=4, command=self._on_plan_turkey_region
        ).pack(side=tk.LEFT, padx=2)
        tk.Button(
            btn_row, text="📥 Seçili Parçayı İndir", bg="#0e7490", fg="white", relief=tk.FLAT,
            font=("Segoe UI", 8, "bold"), padx=8, pady=4, command=self._on_import_selected_region_tile
        ).pack(side=tk.LEFT, padx=2)
        tk.Button(
            btn_row, text="📥 Tüm Parçaları İndir", bg="#238636", fg="white", relief=tk.FLAT,
            font=("Segoe UI", 8, "bold"), padx=8, pady=4, command=self._on_import_all_region_tiles
        ).pack(side=tk.LEFT, padx=2)

        self.region_grid_canvas = tk.Canvas(left, bg="#090c12", height=250, highlightthickness=1, highlightbackground=BORDER_COLOR)
        self.region_grid_canvas.pack(fill=tk.BOTH, expand=True, pady=4)
        self.region_grid_canvas.bind("<Button-1>", self._on_click_region_grid)

        self.region_info_lbl = tk.Label(
            left, text="Başlamak için 'Bölge Planla'ya tıklayın; parçalar halinde indirip inceleyin.",
            bg=BG_CARD, fg=FG_MUTED, font=("Consolas", 8), anchor="w", padx=6, pady=4
        )
        self.region_info_lbl.pack(fill=tk.X)

        # RIGHT: Saved & Imported Maps Gallery + Preview Canvas
        right = tk.Frame(paned, bg=BG_PANEL, padx=10, pady=8)
        paned.add(right, minsize=500)

        hdr = tk.Frame(right, bg=BG_PANEL)
        hdr.pack(fill=tk.X)
        tk.Label(
            hdr, text="🗺️ KAYITLI & İÇE AKTARILMIŞ HARİTALAR GALERİSİ",
            bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 10, "bold")
        ).pack(side=tk.LEFT)
        tk.Button(
            hdr, text="🔄 Yenile", bg=BG_CARD, fg=FG_TEXT, relief=tk.FLAT,
            font=("Segoe UI", 8, "bold"), padx=8, command=self._refresh_map_gallery
        ).pack(side=tk.RIGHT, padx=2)

        cols = ("name", "kind", "size")
        self.gallery_tree = ttk.Treeview(right, columns=cols, show="headings", height=10)
        self.gallery_tree.heading("name", text="Harita / Bölge Adı")
        self.gallery_tree.heading("kind", text="Tür")
        self.gallery_tree.heading("size", text="Boyut")
        self.gallery_tree.column("name", width=260)
        self.gallery_tree.column("kind", width=180)
        self.gallery_tree.column("size", width=70, anchor="e")
        self.gallery_tree.pack(fill=tk.X, pady=6)
        self.gallery_tree.bind("<<TreeviewSelect>>", self._on_gallery_select)
        self.gallery_tree.bind("<Double-1>", lambda e: self._open_selected_gallery_map())

        gbtns = tk.Frame(right, bg=BG_PANEL)
        gbtns.pack(fill=tk.X, pady=(0, 6))
        tk.Button(
            gbtns, text="📂 Seçili Haritayı Editörde Aç", bg="#1f6feb", fg="white", relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"), padx=10, pady=4, command=self._open_selected_gallery_map
        ).pack(side=tk.LEFT, padx=2)
        tk.Button(
            gbtns, text="▶ Seçili Haritayı Canlı Çalıştır", bg="#d97706", fg="white", relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"), padx=10, pady=4, command=self._play_selected_gallery_map
        ).pack(side=tk.LEFT, padx=6)

        tk.Label(right, text="HARİTA ÖNİZLEME", bg=BG_PANEL, fg=ACCENT_ORANGE, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.gallery_preview_canvas = tk.Canvas(right, bg="#090c12", height=250, highlightthickness=1, highlightbackground=BORDER_COLOR)
        self.gallery_preview_canvas.pack(fill=tk.BOTH, expand=True, pady=4)

    def _on_plan_turkey_region(self) -> None:
        loc = self.tr_loc_var.get().strip()
        try:
            gc_str, gr_str = self.tr_grid_var.get().split("x")
            gcols, grows = int(gc_str), int(gr_str)
            r_km = float(self.tr_radius_var.get())
            plan = self.turkey_mapper.plan_region_grid(loc, grid_cols=gcols, grid_rows=grows, tile_radius_km=r_km)
            self.current_region_plan = plan
            self.selected_region_tile = (0, 0)
            self._redraw_region_grid()
            self._refresh_map_gallery()
            self.region_info_lbl.config(
                text=f"Plan hazır: {plan.region_name} ({plan.grid_cols}x{plan.grid_rows} parça, UTM {plan.utm_zone})",
                fg=ACCENT_GREEN,
            )
        except Exception as exc:
            messagebox.showerror("Bölge Planlama Hatası", str(exc), parent=self.root)

    def _redraw_region_grid(self) -> None:
        cv = self.region_grid_canvas
        cv.delete("all")
        plan = self.current_region_plan
        if not plan:
            cv.create_text(180, 110, text="Henüz bölge planlanmadı.", fill=FG_MUTED, font=("Segoe UI", 9))
            return
        w = max(240, cv.winfo_width() or 360)
        h = max(180, cv.winfo_height() or 240)
        pad = 14
        cw = (w - 2 * pad) / max(1, plan.grid_cols)
        ch = (h - 2 * pad) / max(1, plan.grid_rows)
        for t in plan.tiles:
            x0 = pad + t.col * cw
            y0 = pad + t.row * ch
            x1, y1 = x0 + cw - 3, y0 + ch - 3
            is_sel = (t.col, t.row) == self.selected_region_tile
            fill_c = "#1f5f3b" if t.status == "imported" else "#1c2432"
            out_c = "#ffbe0b" if is_sel else ("#3fb950" if t.status == "imported" else "#334155")
            cv.create_rectangle(x0, y0, x1, y1, fill=fill_c, outline=out_c, width=2 if is_sel else 1)
            cv.create_text((x0 + x1) * 0.5, (y0 + y1) * 0.5 - 8, text=f"({t.col},{t.row})", fill="white", font=("Consolas", 9, "bold"))
            sub_txt = f"{t.elements_count} öğe" if t.status == "imported" else "Bekliyor"
            cv.create_text((x0 + x1) * 0.5, (y0 + y1) * 0.5 + 10, text=sub_txt, fill=FG_MUTED, font=("Segoe UI", 7))

    def _on_click_region_grid(self, event) -> None:
        plan = self.current_region_plan
        if not plan:
            return
        w = max(240, self.region_grid_canvas.winfo_width() or 360)
        h = max(180, self.region_grid_canvas.winfo_height() or 240)
        pad = 14
        cw = (w - 2 * pad) / max(1, plan.grid_cols)
        ch = (h - 2 * pad) / max(1, plan.grid_rows)
        col = max(0, min(plan.grid_cols - 1, int((event.x - pad) // cw)))
        row = max(0, min(plan.grid_rows - 1, int((event.y - pad) // ch)))
        self.selected_region_tile = (col, row)
        t = plan.get_tile(col, row)
        if t:
            self.region_info_lbl.config(
                text=f"Karo ({col},{row}): {t.center_lat:.5f}, {t.center_lon:.5f} | Ofset: ({t.local_offset_x_m}m, {t.local_offset_z_m}m) | {t.status}",
                fg=ACCENT_CYAN,
            )
            if t.file_2d and os.path.isfile(t.file_2d):
                self._draw_gallery_preview({"mode": "2d", "path": t.file_2d})
            elif t.file_3d and os.path.isfile(t.file_3d):
                self._draw_gallery_preview({"mode": "3d", "path": t.file_3d})
        self._redraw_region_grid()

    def _on_import_selected_region_tile(self, sync: bool = False) -> None:
        if not self.current_region_plan:
            self._on_plan_turkey_region()
        plan = self.current_region_plan
        if not plan:
            return
        col, row = self.selected_region_tile
        mode = self.tr_mode_var.get()
        self.region_info_lbl.config(text=f"⏳ Parça indiriliyor: ({col},{row}) [{mode.upper()}]...", fg=ACCENT_ORANGE)

        def _work() -> None:
            try:
                tile, proj = self.turkey_mapper.import_tile(plan, col, row, mode=mode)
                def _done() -> None:
                    self._redraw_region_grid()
                    self._refresh_map_gallery()
                    self.region_info_lbl.config(text=f"✅ Parça hazır: {tile.tile_id} ({tile.elements_count} öğe)", fg=ACCENT_GREEN)
                    self._draw_gallery_preview({"mode": mode, "path": tile.file_3d if mode == "3d" else tile.file_2d})
                if sync:
                    _done()
                else:
                    self.root.after(0, _done)
            except Exception as exc:
                err = str(exc)
                if sync:
                    self.region_info_lbl.config(text=f"Hata: {err}", fg=ACCENT_RED)
                else:
                    self.root.after(0, lambda: self.region_info_lbl.config(text=f"Hata: {err}", fg=ACCENT_RED))

        if sync:
            _work()
        else:
            threading.Thread(target=_work, daemon=True).start()

    def _on_import_all_region_tiles(self, sync: bool = False) -> None:
        if not self.current_region_plan:
            self._on_plan_turkey_region()
        plan = self.current_region_plan
        if not plan:
            return
        mode = self.tr_mode_var.get()
        self.region_info_lbl.config(text=f"⏳ Tüm {len(plan.tiles)} parça indiriliyor...", fg=ACCENT_ORANGE)

        def _work() -> None:
            try:
                def _prog(i, total, tile):
                    if not sync:
                        self.root.after(0, lambda idx=i, tot=total, tid=tile.tile_id: (
                            self._redraw_region_grid(),
                            self.region_info_lbl.config(text=f"⏳ İndiriliyor [{idx}/{tot}]: {tid}", fg=ACCENT_ORANGE)
                        ))
                self.turkey_mapper.import_region_batch(plan, mode=mode, on_progress=_prog)
                def _done() -> None:
                    self._redraw_region_grid()
                    self._refresh_map_gallery()
                    self.region_info_lbl.config(text=f"✅ Tüm bölge tamamlandı: {plan.region_name} ({len(plan.tiles)} parça)", fg=ACCENT_GREEN)
                if sync:
                    _done()
                else:
                    self.root.after(0, _done)
            except Exception as exc:
                err = str(exc)
                if sync:
                    self.region_info_lbl.config(text=f"Hata: {err}", fg=ACCENT_RED)
                else:
                    self.root.after(0, lambda: self.region_info_lbl.config(text=f"Hata: {err}", fg=ACCENT_RED))

        if sync:
            _work()
        else:
            threading.Thread(target=_work, daemon=True).start()

    def _refresh_map_gallery(self) -> None:
        from surascript.engine.turkey_mapper import scan_available_maps
        self._gallery_entries = scan_available_maps(extra_dirs=[self.project_dir])
        self.gallery_tree.delete(*self.gallery_tree.get_children())
        for idx, ent in enumerate(self._gallery_entries):
            self.gallery_tree.insert("", tk.END, iid=str(idx), values=(ent["name"], ent["kind"], f"{ent['size_kb']} KB"))

    def _get_selected_gallery_entry(self) -> Optional[Dict[str, Any]]:
        sel = self.gallery_tree.selection()
        if not sel:
            return None
        idx = int(sel[0])
        if 0 <= idx < len(self._gallery_entries):
            return self._gallery_entries[idx]
        return None

    def _on_gallery_select(self, event=None) -> None:
        ent = self._get_selected_gallery_entry()
        if ent:
            self._draw_gallery_preview(ent)

    def _draw_gallery_preview(self, ent: Dict[str, Any]) -> None:
        cv = self.gallery_preview_canvas
        cv.delete("all")
        w = max(240, cv.winfo_width() or 520)
        h = max(180, cv.winfo_height() or 240)
        mode = ent.get("mode")
        path = ent.get("path", "")
        if not path or not os.path.isfile(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if mode == "region":
                plan = __import__("surascript.engine.turkey_mapper", fromlist=["TurkeyRegionPlan"]).TurkeyRegionPlan.from_dict(data)
                self.current_region_plan = plan
                self._redraw_region_grid()
                cv.create_text(w * 0.5, h * 0.5, text=f"🇹🇷 {plan.region_name}\n{plan.grid_cols}x{plan.grid_rows} Parça | UTM {plan.utm_zone}", fill=ACCENT_CYAN, font=("Segoe UI", 11, "bold"), justify="center")
            elif mode == "2d":
                w2d = World2DProject.from_dict(data)
                lvl = w2d.active_level
                cell = min((w - 20) / max(1, lvl.cols), (h - 20) / max(1, lvl.rows))
                ox = (w - lvl.cols * cell) * 0.5
                oy = (h - lvl.rows * cell) * 0.5
                for lyr in lvl.layers:
                    if not lyr.visible:
                        continue
                    for (c, r), tid in lyr.grid.items():
                        tdef = TILE_BY_ID.get(tid)
                        if tdef and tid > 0:
                            cv.create_rectangle(ox + c * cell, oy + r * cell, ox + (c + 1) * cell, oy + (r + 1) * cell, fill=tdef.color, outline="")
            elif mode == "3d":
                w3d = World3DProject.from_dict(data)
                t = w3d.terrain
                side = min(w - 24, h - 24)
                ox, oy = (w - side) * 0.5, (h - side) * 0.5
                dx, dz = side / max(1, t.cols - 1), side / max(1, t.rows - 1)
                splat_cols = {mid: mcol for mid, _, mcol in SPLAT_MATERIALS_3D}
                for gz in range(0, t.rows - 1, 2):
                    for gx in range(0, t.cols - 1, 2):
                        col = splat_cols.get(t.splats[gz][gx], "#3a7d44")
                        cv.create_rectangle(ox + gx * dx, oy + gz * dz, ox + (gx + 2) * dx + 1, oy + (gz + 2) * dz + 1, fill=col, outline="")
                for o in w3d.objects[:150]:
                    nx = o.x / max(1.0, t.world_width) + 0.5
                    nz = o.z / max(1.0, t.world_depth) + 0.5
                    cv.create_oval(ox + nx * side - 2, oy + nz * side - 2, ox + nx * side + 2, oy + nz * side + 2, fill=o.color, outline="")
            elif mode == "osm_cache":
                els = data.get("elements", [])
                cv.create_text(w * 0.5, h * 0.5, text=f"🌍 Önbellekli OSM Verisi\nKonum: {data.get('lat'):.4f}, {data.get('lon'):.4f}\nÖğe Sayısı: {len(els)}", fill=ACCENT_GREEN, font=("Segoe UI", 10, "bold"), justify="center")
        except Exception as exc:
            cv.create_text(w * 0.5, h * 0.5, text=f"Önizleme hatası: {exc}", fill=ACCENT_RED)

    def _open_selected_gallery_map(self) -> None:
        ent = self._get_selected_gallery_entry()
        if not ent:
            return
        mode = ent.get("mode")
        path = ent.get("path", "")
        if mode == "osm_cache":
            with open(path, "r", encoding="utf-8") as f:
                osm_data = json.load(f)
            target_m = self.locked_target_mode if self.lock_mode else "2d"
            if target_m == "3d":
                from surascript.engine.gis_importer import build_world3d_from_osm
                self.world3d = build_world3d_from_osm(osm_data, proj_name=ent["name"])
                self.active_mode_var.set("3d")
                self._switch_workspace_mode("3d")
            else:
                from surascript.engine.gis_importer import build_world2d_from_osm
                self.world2d = build_world2d_from_osm(osm_data, proj_name=ent["name"])
                self.active_mode_var.set("2d")
                self._switch_workspace_mode("2d")
        elif mode in ("2d", "3d"):
            if self.lock_mode and mode != self.locked_target_mode:
                messagebox.showinfo(
                    "Mod Kilitli",
                    f"Aktif projeniz yalnızca {self.locked_target_mode.upper()} desteklemektedir.",
                    parent=self.root,
                )
                return
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if mode == "3d":
                self.world3d = World3DProject.from_dict(data)
                self.active_mode_var.set("3d")
                self._switch_workspace_mode("3d")
            else:
                self.world2d = World2DProject.from_dict(data)
                self.active_mode_var.set("2d")
                self._switch_workspace_mode("2d")

    def _play_selected_gallery_map(self) -> None:
        self._open_selected_gallery_map()
        if self.active_mode_var.get() in ("2d", "3d"):
            self._on_playtest_world()

    def _import_3d_heightmap(self) -> None:
        path = filedialog.askopenfilename(
            title="Heightmap PNG veya GeoTIFF Seç",
            initialdir=self.project_dir,
            filetypes=[("Heightmap / GeoTIFF", "*.png *.tif *.tiff"), ("All", "*.*")],
            parent=self.root,
        )
        if not path:
            return
        try:
            from PIL import Image
            img = Image.open(path).convert("L").resize((self.world3d.terrain.cols, self.world3d.terrain.rows))
            import numpy as np
            arr = np.asarray(img, dtype=np.float32) / 255.0 * 14.0 - 2.0
            self.world3d.push_undo()
            self.world3d.terrain.heights = arr.tolist()
            self.world3d.terrain.auto_paint_biomes(water_level=self.world3d.water_level)
            self._redraw_3d_viewport()
            self.status_bar.config(text=f"⛰️ Heightmap içe aktarıldı: {os.path.basename(path)}")
        except Exception as exc:
            messagebox.showerror("Heightmap Hatası", str(exc), parent=self.root)

    # ==========================================================================
    # SHARED SAVE / LOAD / UNDO / CODE EXPORT / PLAYTEST ACTIONS
    # ==========================================================================
    def _on_undo(self) -> None:
        if self.active_mode_var.get() == "2d":
            if self.world2d.undo():
                self._refresh_2d_levels_combo()
                self._refresh_2d_layers_list()
                self._redraw_2d_canvas()
        else:
            if self.world3d.undo():
                self._refresh_3d_objects_list()
                self._redraw_3d_viewport()

    def _on_redo(self) -> None:
        if self.active_mode_var.get() == "2d":
            if self.world2d.redo():
                self._refresh_2d_levels_combo()
                self._refresh_2d_layers_list()
                self._redraw_2d_canvas()
        else:
            if self.world3d.redo():
                self._refresh_3d_objects_list()
                self._redraw_3d_viewport()

    def _on_new_world(self) -> None:
        if self.active_mode_var.get() == "2d":
            self.world2d = World2DProject("Yeni 2D Dünya")
            self.astar_paths_overlay.clear()
            self._refresh_2d_levels_combo()
            self._refresh_2d_layers_list()
            self._redraw_2d_canvas()
        else:
            self.world3d = World3DProject("Yeni 3D Dünya", cols=36, rows=36)
            self._refresh_3d_objects_list()
            self._redraw_3d_viewport()

    def _on_open_world(self) -> None:
        path = filedialog.askopenfilename(
            title="Dünya Projesi Aç (.sworld.json / .sworld3d.json)",
            initialdir=self.project_dir,
            filetypes=[("Sura World Files", "*.sworld.json *.sworld3d.json *.json"), ("All", "*.*")],
            parent=self.root,
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("schema", "").startswith("surascript.world3d") or "terrain" in data:
                self.world3d = World3DProject.from_dict(data)
                self.active_mode_var.set("3d")
                self._switch_workspace_mode("3d")
            else:
                self.world2d = World2DProject.from_dict(data)
                self.active_mode_var.set("2d")
                self._switch_workspace_mode("2d")
            self.status_bar.config(text=f"Açıldı: {os.path.basename(path)}")
        except Exception as e:
            messagebox.showerror("Açma Hatası", str(e), parent=self.root)

    def _on_save_world(self) -> None:
        is_3d = self.active_mode_var.get() == "3d"
        ext = ".sworld3d.json" if is_3d else ".sworld.json"
        path = filedialog.asksaveasfilename(
            title="Dünya Projesini Kaydet",
            initialdir=self.project_dir,
            defaultextension=ext,
            filetypes=[("Sura World JSON", f"*{ext}"), ("JSON", "*.json")],
            parent=self.root,
        )
        if not path:
            return
        if is_3d:
            self.world3d.save_json(path)
        else:
            self.world2d.save_json(path)
        self.status_bar.config(text=f"Kaydedildi: {path}")

    def _generate_active_code(self) -> str:
        if self.active_mode_var.get() == "3d":
            return self.world3d.export_surascript()
        return self.world2d.export_surascript()

    def _preview_current_code(self) -> None:
        code = self._generate_active_code()
        win = tk.Toplevel(self.root)
        win.title("Üretilen SuraScript Dünya Kodu")
        win.geometry("760x540")
        win.configure(bg=BG_DARK)
        txt = tk.Text(win, bg=BG_PANEL, fg="#4ec9b0", font=("Consolas", 10), bd=0, padx=10, pady=10)
        txt.pack(fill=tk.BOTH, expand=True)
        txt.insert("1.0", code)
        if self.on_export_code:
            tk.Button(
                win, text="📝 Editöre Gönder", bg="#1f6feb", fg="white", relief=tk.FLAT,
                font=("Segoe UI", 9, "bold"), pady=6,
                command=lambda: (self.on_export_code(code), win.destroy())
            ).pack(fill=tk.X)

    def _on_export_to_editor(self) -> None:
        code = self._generate_active_code()
        if self.on_export_code:
            self.on_export_code(code)
            messagebox.showinfo("World Building Studio", "Oluşturulan dünya kodu SuraScript kod editörüne aktarıldı.", parent=self.root)
        else:
            self._preview_current_code()

    def _launch_playtest_script(self, code: str) -> None:
        """Writes generated 2D/3D script to a clean temp .ss file and launches SuraScript Play."""
        from surascript.engine.sura_logger import sura_logger
        tmp = tempfile.NamedTemporaryFile(suffix=".ss", mode="w", encoding="utf-8", delete=False)
        tmp.write(code)
        tmp.close()
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        main_py = os.path.join(repo_root, "surascript", "main.py")
        env = dict(os.environ)
        env["PYTHONPATH"] = repo_root + (os.pathsep + env["PYTHONPATH"] if "PYTHONPATH" in env else "")
        mode_tag = "3D SuraGL" if self.active_mode_var.get() == "3d" else "2D Engine"
        sura_logger.info(
            "PLAYTEST",
            f"World Builder canlı test başlatıldı ({mode_tag})",
            {"temp_script": tmp.name, "mode": self.active_mode_var.get(), "preview_lines": code.splitlines()[:8]},
        )
        subprocess.Popen([sys.executable, main_py, "play", tmp.name], cwd=repo_root, env=env)
        self.status_bar.config(text=f"▶ {mode_tag} canlı test başlatıldı ({os.path.basename(tmp.name)})")

    def _on_playtest_world(self) -> None:
        from surascript.engine.sura_logger import sura_logger
        code = self._generate_active_code()
        sura_logger.info(
            "PLAYTEST",
            f"_on_playtest_world tetiklendi (mod={self.active_mode_var.get()}, host_cb={bool(self.on_run_code)})",
            {"code_len": len(code)},
        )
        if self.on_run_code:
            self.on_run_code(code)
            mode_tag = "3D SuraGL" if self.active_mode_var.get() == "3d" else "2D Engine"
            self.status_bar.config(text=f"▶ {mode_tag} canlı test editör üzerinden başlatıldı")
        else:
            self._launch_playtest_script(code)

    def _apply_imported_city_world(self, proj: Any, city_name: str, mode: str) -> None:
        if mode == "3d":
            self.world3d = proj
            self.biome_3d_var.set(proj.biome)
            self.skybox_3d_var.set(proj.skybox)
            self.lut_3d_var.set(proj.lut)
            self.water_3d_var.set(proj.water_level)
            self._refresh_3d_objects_list()
            self._redraw_3d_viewport()
            msg = f"🌍 3D Şehir Haritası Yüklendi: {city_name} ({len(proj.objects)} obje)"
        else:
            self.world2d = proj
            self.astar_paths_overlay.clear()
            self.layout_2d_var.set(proj.layout_mode)
            self._refresh_2d_levels_combo()
            self._refresh_2d_layers_list()
            self._redraw_2d_canvas()
            lvl = proj.active_level
            msg = f"🌍 2D Şehir Haritası Yüklendi: {city_name} ({lvl.cols}x{lvl.rows})"
        self.status_bar.config(text=msg)
        self._btn_import_city.config(state=tk.NORMAL, text="🌍 Şehir İçe Aktar")
        messagebox.showinfo("Gerçek Dünya Haritası", msg, parent=self.root)

    def _on_import_city(self, sync: bool = False) -> None:
        city_name = self.city_entry_var.get().strip()
        if not city_name:
            messagebox.showwarning("Şehir İçe Aktar", "Lütfen bir şehir veya ilçe adı girin (ör. Karacabey, Bursa).", parent=self.root)
            return
        try:
            radius_km = float(self.city_radius_var.get())
        except ValueError:
            radius_km = 0.5
        mode = self.locked_target_mode if self.lock_mode else self.active_mode_var.get()
        if mode == "gallery":
            mode = self.locked_target_mode if self.lock_mode else "3d"

        self._btn_import_city.config(state=tk.DISABLED, text="⏳ Yükleniyor...")
        self.status_bar.config(text=f"🌍 OpenStreetMap verisi çekiliyor: {city_name} ({mode.upper()})...")

        def _worker() -> None:
            from surascript.engine.gis_importer import import_city
            try:
                proj = import_city(
                    city_name,
                    radius_km=radius_km,
                    mode=mode,
                    on_progress=lambda m: (None if sync else self.root.after(0, lambda msg=m: self.status_bar.config(text=msg))),
                )
                if sync:
                    self._apply_imported_city_world(proj, city_name, mode)
                else:
                    self.root.after(0, lambda p=proj: self._apply_imported_city_world(p, city_name, mode))
            except Exception as exc:
                err_msg = str(exc)
                def _on_err() -> None:
                    self._btn_import_city.config(state=tk.NORMAL, text="🌍 Şehir İçe Aktar")
                    self.status_bar.config(text=f"Şehir içe aktarma hatası: {err_msg}")
                    messagebox.showerror("Şehir İçe Aktarma Hatası", err_msg, parent=self.root)
                if sync:
                    _on_err()
                else:
                    self.root.after(0, _on_err)

        if sync:
            _worker()
        else:
            threading.Thread(target=_worker, daemon=True).start()

    def _export_2d_png(self) -> None:
        path = filedialog.asksaveasfilename(
            title="2D Harita PNG Kaydet", initialdir=self.project_dir,
            defaultextension=".png", filetypes=[("PNG Image", "*.png")], parent=self.root
        )
        if path:
            out = self.world2d.export_png(path)
            messagebox.showinfo("Dışa Aktarım", f"2D Harita PNG kaydedildi:\n{out}", parent=self.root)

    def _export_3d_obj(self) -> None:
        path = filedialog.asksaveasfilename(
            title="3D Terrain .OBJ Mesh Kaydet", initialdir=self.project_dir,
            defaultextension=".obj", filetypes=[("Wavefront OBJ", "*.obj")], parent=self.root
        )
        if path:
            out = self.world3d.terrain.export_obj(path)
            messagebox.showinfo("Dışa Aktarım", f"3D Arazi Mesh (.obj) kaydedildi:\n{out}", parent=self.root)

    def _export_3d_png(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Heightmap PNG Kaydet", initialdir=self.project_dir,
            defaultextension=".png", filetypes=[("PNG Image", "*.png")], parent=self.root
        )
        if path:
            out = self.world3d.terrain.export_heightmap_png(path)
            messagebox.showinfo("Dışa Aktarım", f"Heightmap PNG kaydedildi:\n{out}", parent=self.root)


def launch_world_builder(project_dir: Optional[str] = None, initial_mode: str = "2d") -> None:
    studio = SuraWorldBuilderStudio(parent=None, project_dir=project_dir, initial_mode=initial_mode)
    studio.root.mainloop()
