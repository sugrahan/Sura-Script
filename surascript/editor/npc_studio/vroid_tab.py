# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine — VRoid Character Creator Studio GUI
Lead Architect & Systems Designer: Supra | © 2026 Sura Project

Complete VRoid-Style Character Creation Tab:
  • Real-time 3D Cel-Shaded Anime Viewport with Orbit Camera
  • Parametric Face, Eye, and Body Morphs (Shape Keys)
  • Procedural Multi-layer Hair with Ahoge & Angel Ring Highlights
  • 12 Stylized Outfits, 15 Hair Palettes, 10 Eye Colors, 10 Skin Tones
  • Over 900,000+ Procedural Combinations & 1-Click Randomizer
  • Import / Export (.vroid.json) & Direct Active NPC Binding
"""

import os
import math
import random
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Dict, List, Optional, Tuple, Any

from surascript.engine.npc3d.npc_appearance import (
    NPCAppearance, BodyMorphs, FaceMorphs, HairStyle, EyeStyle, OutfitStyle,
    HAIRSTYLE_PRESETS, OUTFIT_PRESETS, ANIME_HAIR_PALETTES, EYE_IRIS_PALETTES, SKIN_TONE_PALETTES
)

from surascript.editor.apple_theme import (
    APPLE_BG_WINDOW, APPLE_BG_SIDEBAR, APPLE_GLASS, APPLE_TEXT, APPLE_TEXT_SEC,
    APPLE_BLUE, APPLE_GREEN, APPLE_ORANGE, APPLE_RED, APPLE_PURPLE, APPLE_BORDER,
)

# Sura Frost / Tahoe Palette
BG_DARK = APPLE_BG_WINDOW
BG_PANEL = APPLE_BG_SIDEBAR
BG_CARD = APPLE_GLASS
FG_TEXT = APPLE_TEXT
FG_MUTED = APPLE_TEXT_SEC
ACCENT_BLUE = APPLE_BLUE
ACCENT_GREEN = APPLE_GREEN
ACCENT_ORANGE = APPLE_ORANGE
ACCENT_RED = APPLE_RED
ACCENT_PURPLE = APPLE_PURPLE
ACCENT_PINK = "#A855F7"
BORDER_COLOR = APPLE_BORDER


class VRoidStudioTab:
    """
    High-end VRoid-style procedural character creation interface.
    """
    def __init__(self, parent: tk.Widget, active_npc: Optional[Any] = None, on_update_callback: Optional[Any] = None):
        self.parent = parent
        self.active_npc = active_npc
        self.on_update_callback = on_update_callback

        # Appearance Model
        if active_npc and hasattr(active_npc, "appearance"):
            self.appearance: NPCAppearance = active_npc.appearance
        else:
            self.appearance: NPCAppearance = NPCAppearance()

        # Viewport Orbit Camera
        self.cam_yaw = 0.0      # Front view initially
        self.cam_pitch = 5.0
        self.cam_dist = 3.6
        self.cam_target = [0.0, 1.1, 0.0]  # Focus around chest/face
        self.last_mouse = (0, 0)
        self.show_wireframe = False
        self.show_outlines = True

        self._build_ui()
        self._sync_appearance_to_ui()

    def _build_ui(self):
        paned = tk.PanedWindow(self.parent, orient=tk.HORIZONTAL, bg=BORDER_COLOR, sashwidth=4, bd=0)
        paned.pack(fill=tk.BOTH, expand=True)

        # ---------------------------------------------------------------------
        # LEFT COLUMN: Quick Presets & 1-Click Generator
        # ---------------------------------------------------------------------
        left_col = tk.Frame(paned, bg=BG_PANEL, width=280)
        paned.add(left_col, minsize=240)

        # Header Badge
        badge_frame = tk.Frame(left_col, bg=BG_CARD, bd=0, highlightthickness=1, highlightbackground=ACCENT_PINK)
        badge_frame.pack(fill=tk.X, padx=12, pady=(12, 8))
        tk.Label(badge_frame, text="✨ VRoid Studio Engine", font=("Segoe UI", 10, "bold"), fg=ACCENT_PINK, bg=BG_CARD).pack(anchor="w", padx=8, pady=(4, 1))
        combos = self.appearance.calculate_total_variation_combinations()
        tk.Label(badge_frame, text=f"900.000+ Hazır Kombinasyon ({combos:,} Çeşit)", font=("Segoe UI", 8), fg=FG_TEXT, bg=BG_CARD).pack(anchor="w", padx=8, pady=(0, 4))

        # 1-Click Randomizer Button
        btn_random = tk.Button(left_col, text="🎲 1-Tıkla Rastgele VRoid Üret", bg="#8957e5", fg="#ffffff",
                               font=("Segoe UI", 9, "bold"), relief="flat", padx=8, pady=6,
                               command=self._on_randomize_clicked)
        btn_random.pack(fill=tk.X, padx=12, pady=6)

        # Gender Selector
        g_row = tk.Frame(left_col, bg=BG_PANEL)
        g_row.pack(fill=tk.X, padx=12, pady=4)
        tk.Label(g_row, text="Karakter Tipi:", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.gender_var = tk.StringVar(value=self.appearance.gender)
        g_cb = ttk.Combobox(g_row, textvariable=self.gender_var, values=["female", "male"], state="readonly", width=10)
        g_cb.pack(side=tk.RIGHT)
        g_cb.bind("<<ComboboxSelected>>", lambda e: self._on_gender_changed())

        # Hair Preset Selector
        tk.Label(left_col, text="Saç Şablonu:", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", padx=12, pady=(10, 2))
        hair_names = [h["name"] for h in HAIRSTYLE_PRESETS]
        self.hair_combo = ttk.Combobox(left_col, values=hair_names, state="readonly")
        self.hair_combo.set(self.appearance.hair.name)
        self.hair_combo.pack(fill=tk.X, padx=12, pady=2)
        self.hair_combo.bind("<<ComboboxSelected>>", self._on_hair_preset_selected)

        # Hair Color Preset
        tk.Label(left_col, text="Saç Rengi:", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", padx=12, pady=(8, 2))
        self.hair_color_combo = ttk.Combobox(left_col, values=[
            "Kömür Siyahı", "Koyu Kestane", "Bal Kahve", "Altın Sarısı", "Platin Sarısı",
            "Ateş Kızılı", "Yakut Kırmızı", "Sakura Pembesi", "Ametist Moru", "Okyanus Mavisi",
            "Miku Turkuazı", "Zümrüt Yeşili", "Fıstık Yeşili", "Gümüş / Beyaz", "Kurşun Gri"
        ], state="readonly")
        self.hair_color_combo.current(3)
        self.hair_color_combo.pack(fill=tk.X, padx=12, pady=2)
        self.hair_color_combo.bind("<<ComboboxSelected>>", self._on_hair_color_selected)

        # Outfit Preset Selector
        tk.Label(left_col, text="Kıyafet & Kostüm:", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", padx=12, pady=(10, 2))
        outfit_names = [o["name"] for o in OUTFIT_PRESETS]
        self.outfit_combo = ttk.Combobox(left_col, values=outfit_names, state="readonly")
        self.outfit_combo.set(self.appearance.outfit.name)
        self.outfit_combo.pack(fill=tk.X, padx=12, pady=2)
        self.outfit_combo.bind("<<ComboboxSelected>>", self._on_outfit_preset_selected)

        # Skin Tone Preset
        tk.Label(left_col, text="Ten Rengi Tonu:", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", padx=12, pady=(10, 2))
        skin_names = [s["name"] for s in SKIN_TONE_PALETTES]
        self.skin_combo = ttk.Combobox(left_col, values=skin_names, state="readonly")
        self.skin_combo.current(1)
        self.skin_combo.pack(fill=tk.X, padx=12, pady=2)
        self.skin_combo.bind("<<ComboboxSelected>>", self._on_skin_tone_selected)

        # Eye Color Preset
        tk.Label(left_col, text="Göz İris Rengi:", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", padx=12, pady=(10, 2))
        self.eye_color_combo = ttk.Combobox(left_col, values=[
            "Safir Mavisi", "Zümrüt Yeşili", "Amber Altını", "Kraliyet Moru", "Yakut Kırmızı",
            "Elektrik Camgöbeği", "Ela Kahve", "Oniks Siyahı", "Günbatımı Turuncusu", "Mistik Sarı"
        ], state="readonly")
        self.eye_color_combo.current(0)
        self.eye_color_combo.pack(fill=tk.X, padx=12, pady=2)
        self.eye_color_combo.bind("<<ComboboxSelected>>", self._on_eye_color_selected)

        # IO Buttons
        io_box = tk.Frame(left_col, bg=BG_PANEL)
        io_box.pack(fill=tk.X, side=tk.BOTTOM, padx=12, pady=12)

        btn_apply = tk.Button(io_box, text="🧙 Aktif NPC'ye Uygula", bg="#238636", fg="white",
                              font=("Segoe UI", 9, "bold"), relief="flat", padx=6, pady=4,
                              command=self._apply_appearance_to_npc)
        btn_apply.pack(fill=tk.X, pady=(0, 4))

        btn_row = tk.Frame(io_box, bg=BG_PANEL)
        btn_row.pack(fill=tk.X)
        tk.Button(btn_row, text="💾 Dışa Aktar", bg=BG_CARD, fg=FG_TEXT, relief="flat",
                  command=self._export_vroid_json).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        tk.Button(btn_row, text="📂 İçe Aktar", bg=BG_CARD, fg=FG_TEXT, relief="flat",
                  command=self._import_vroid_json).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 0))

        # ---------------------------------------------------------------------
        # CENTER COLUMN: 3D Cel-Shaded Anime Viewport
        # ---------------------------------------------------------------------
        center_col = tk.Frame(paned, bg=BG_DARK)
        paned.add(center_col, minsize=450)

        # Viewport Toolbar
        v_tool = tk.Frame(center_col, bg=BG_PANEL, height=36, highlightthickness=1, highlightbackground=BORDER_COLOR)
        v_tool.pack(side=tk.TOP, fill=tk.X)

        tk.Label(v_tool, text="VRoid 3D Viewport", font=("Segoe UI", 9, "bold"), fg=ACCENT_PINK, bg=BG_PANEL).pack(side=tk.LEFT, padx=12, pady=6)

        # Pose Selector
        tk.Label(v_tool, text="Duruş (Pose):", font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_PANEL).pack(side=tk.LEFT, padx=(6, 2))
        self.pose_var = tk.StringVar(value="Standby")
        pose_cb = ttk.Combobox(v_tool, textvariable=self.pose_var, values=["Standby", "T-Pose", "Walk", "Action"], width=9, state="readonly")
        pose_cb.pack(side=tk.LEFT, padx=2)
        pose_cb.bind("<<ComboboxSelected>>", lambda e: self._redraw_vroid_3d())

        self.wireframe_var = tk.BooleanVar(value=False)
        tk.Checkbutton(v_tool, text="Tel Kafes", variable=self.wireframe_var, bg=BG_PANEL, fg=FG_TEXT,
                       selectcolor=BG_CARD, activebackground=BG_PANEL, command=self._redraw_vroid_3d).pack(side=tk.LEFT, padx=6)

        self.outline_var = tk.BooleanVar(value=True)
        tk.Checkbutton(v_tool, text="Toon Kontur", variable=self.outline_var, bg=BG_PANEL, fg=FG_TEXT,
                       selectcolor=BG_CARD, activebackground=BG_PANEL, command=self._redraw_vroid_3d).pack(side=tk.LEFT, padx=6)

        tk.Button(v_tool, text="🔄 Görüşü Sıfırla", bg=BG_CARD, fg=FG_TEXT, relief="flat",
                  command=self._reset_camera).pack(side=tk.RIGHT, padx=10)

        self.canvas_vroid = tk.Canvas(center_col, bg="#0a0e17", bd=0, highlightthickness=0)
        self.canvas_vroid.pack(fill=tk.BOTH, expand=True)
        self.canvas_vroid.bind("<ButtonPress-1>", self._on_orbit_press)
        self.canvas_vroid.bind("<B1-Motion>", self._on_orbit_drag)
        self.canvas_vroid.bind("<MouseWheel>", self._on_orbit_zoom)

        # ---------------------------------------------------------------------
        # RIGHT COLUMN: Parametric Morphs & Customizer Inspector
        # ---------------------------------------------------------------------
        right_col = tk.Frame(paned, bg=BG_PANEL, width=380)
        paned.add(right_col, minsize=320)

        morph_nb = ttk.Notebook(right_col)
        morph_nb.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        # Sub-tab 1: Yüz Editörü (Face)
        f_face = ttk.Frame(morph_nb)
        morph_nb.add(f_face, text="Yüz")
        self._build_face_editor(f_face)

        # Sub-tab 2: Vücut Editörü (Body)
        f_body = ttk.Frame(morph_nb)
        morph_nb.add(f_body, text="Vücut")
        self._build_body_editor(f_body)

        # Sub-tab 3: Orantı Editörü (Proportions)
        f_prop = ttk.Frame(morph_nb)
        morph_nb.add(f_prop, text="Orantı")
        self._build_proportions_editor(f_prop)

        # Sub-tab 4: Saç Editörü (Hair)
        f_hair = ttk.Frame(morph_nb)
        morph_nb.add(f_hair, text="Saç")
        self._build_hair_editor(f_hair)

        # Sub-tab 5: Göz Editörü (Eyes)
        f_eyes = ttk.Frame(morph_nb)
        morph_nb.add(f_eyes, text="Gözler")
        self._build_eye_editor(f_eyes)

        # Sub-tab 6: Ten Dokusu Editörü (Skin)
        f_skin = ttk.Frame(morph_nb)
        morph_nb.add(f_skin, text="Ten Dokusu")
        self._build_skin_editor(f_skin)

        # Sub-tab 7: Kıyafet Editörü (Clothing)
        f_outfit = ttk.Frame(morph_nb)
        morph_nb.add(f_outfit, text="Kıyafet")
        self._build_clothing_editor(f_outfit)

        # Sub-tab 8: Mimik / İfade Editörü (Expressions)
        f_expr = ttk.Frame(morph_nb)
        morph_nb.add(f_expr, text="Mimikler")
        self._build_expression_editor(f_expr)

    # =========================================================================
    # PARAMETRIC SLIDER BUILDERS
    # =========================================================================
    def _create_scrollable_frame(self, parent):
        c = tk.Canvas(parent, bg=BG_PANEL, bd=0, highlightthickness=0)
        sb = ttk.Scrollbar(parent, orient="vertical", command=c.yview)
        frame = tk.Frame(c, bg=BG_PANEL)
        frame.bind("<Configure>", lambda e: c.configure(scrollregion=c.bbox("all")))
        c.create_window((0, 0), window=frame, anchor="nw")
        c.configure(yscrollcommand=sb.set)
        c.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        return frame

    def _add_slider_row(self, parent, label_text, target_obj, attr_name, min_v=0.0, max_v=1.0):
        row = tk.Frame(parent, bg=BG_PANEL)
        row.pack(fill=tk.X, padx=10, pady=2)
        tk.Label(row, text=label_text, width=18, anchor="w", font=("Segoe UI", 8), bg=BG_PANEL, fg=FG_TEXT).pack(side=tk.LEFT)

        init_val = getattr(target_obj, attr_name, 0.5) if not isinstance(target_obj, dict) else target_obj.get(attr_name, 0.0)
        var = tk.DoubleVar(value=init_val)
        val_lbl = tk.Label(row, text=f"{init_val:.2f}", width=5, font=("Segoe UI", 8, "bold"), fg=ACCENT_PINK, bg=BG_PANEL)
        val_lbl.pack(side=tk.RIGHT)

        def _on_change(val):
            fval = float(val)
            val_lbl.config(text=f"{fval:.2f}")
            if isinstance(target_obj, dict):
                target_obj[attr_name] = fval
            else:
                setattr(target_obj, attr_name, fval)
            self._redraw_vroid_3d()

        scale = ttk.Scale(row, from_=min_v, to=max_v, variable=var, command=_on_change)
        scale.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=4)
        return var, val_lbl

    def _build_face_editor(self, parent):
        frame = self._create_scrollable_frame(parent)
        tk.Label(frame, text="Parametrik Yüz Editörü (Face Editor)", font=("Segoe UI", 9, "bold"), fg=ACCENT_PINK, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(8, 4))

        self.face_sliders = {}
        self.face_sliders["head_width"] = self._add_slider_row(frame, "Kafa Genişliği:", self.appearance.face, "head_width", 0.2, 0.9)
        self.face_sliders["chin_length"] = self._add_slider_row(frame, "Çene Boyu / Sivrilik:", self.appearance.face, "chin_length", 0.2, 0.9)
        self.face_sliders["chin_width"] = self._add_slider_row(frame, "Çene Genişliği:", self.appearance.face, "chin_width", 0.2, 0.9)
        self.face_sliders["cheek_fullness"] = self._add_slider_row(frame, "Yanak Dolgunluğu:", self.appearance.face, "cheek_fullness", 0.1, 0.9)
        self.face_sliders["nose_height"] = self._add_slider_row(frame, "Burun Yüksekliği:", self.appearance.face, "nose_height", 0.1, 0.9)
        self.face_sliders["nose_size"] = self._add_slider_row(frame, "Burun Boyutu:", self.appearance.face, "nose_size", 0.1, 0.9)
        self.face_sliders["mouth_width"] = self._add_slider_row(frame, "Ağız Genişliği:", self.appearance.face, "mouth_width", 0.2, 0.9)
        self.face_sliders["lip_thickness"] = self._add_slider_row(frame, "Dudak Kalınlığı:", self.appearance.face, "lip_thickness", 0.1, 0.9)
        self.face_sliders["ear_size"] = self._add_slider_row(frame, "Kulak Boyutu:", self.appearance.face, "ear_size", 0.2, 1.0)
        self.face_sliders["ear_pointiness"] = self._add_slider_row(frame, "Elf Kulağı Sivrilme:", self.appearance.face, "ear_pointiness", 0.0, 1.0)

    def _build_body_editor(self, parent):
        frame = self._create_scrollable_frame(parent)
        tk.Label(frame, text="Parametrik Vücut Editörü (Body Editor)", font=("Segoe UI", 9, "bold"), fg=ACCENT_PINK, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(8, 4))

        self.body_sliders = {}
        self.body_sliders["height"] = self._add_slider_row(frame, "Boy (Height 1.45-1.95m):", self.appearance.body, "height", 0.0, 1.0)
        self.body_sliders["shoulder_width"] = self._add_slider_row(frame, "Omuz Genişliği:", self.appearance.body, "shoulder_width", 0.1, 0.9)
        self.body_sliders["chest_size"] = self._add_slider_row(frame, "Göğüs / Gövde Hacmi:", self.appearance.body, "chest_size", 0.0, 1.0)
        self.body_sliders["waist_size"] = self._add_slider_row(frame, "Bel İnceliği (Waist):", self.appearance.body, "waist_size", 0.1, 0.9)
        self.body_sliders["hip_size"] = self._add_slider_row(frame, "Kalça Genişliği (Hips):", self.appearance.body, "hip_size", 0.1, 0.9)
        self.body_sliders["leg_length"] = self._add_slider_row(frame, "Bacak Uzunluğu (Legs):", self.appearance.body, "leg_length", 0.2, 0.9)
        self.body_sliders["arm_length"] = self._add_slider_row(frame, "Kol Uzunluğu (Arms):", self.appearance.body, "arm_length", 0.2, 0.9)
        self.body_sliders["muscularity"] = self._add_slider_row(frame, "Kas Tonusu (Muscle):", self.appearance.body, "muscularity", 0.0, 1.0)
        self.body_sliders["weight_body"] = self._add_slider_row(frame, "Gövde Ağırlığı:", self.appearance.body, "weight_body", 0.1, 0.9)

    def _build_proportions_editor(self, parent):
        frame = self._create_scrollable_frame(parent)
        tk.Label(frame, text="Karakter Orantıları (Proportions)", font=("Segoe UI", 9, "bold"), fg=ACCENT_PINK, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(8, 4))

        tk.Label(frame, text="Orantı Şablonu:", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(4, 2))
        prop_types = ["Anime Standart (6-Kafa)", "Chibi / Deforme (3-Kafa)", "Gerçekçi İnsan (7.5-Kafa)", "Kahraman / Heroic (8.5-Kafa)"]
        self.prop_combo = ttk.Combobox(frame, values=prop_types, state="readonly")
        self.prop_combo.current(0)
        self.prop_combo.pack(fill=tk.X, padx=10, pady=2)

        def _on_prop_selected(e):
            sel = self.prop_combo.get()
            if "Chibi" in sel:
                self.appearance.body.head_ratio = 0.15
                self.appearance.proportions_preset = "chibi_3"
            elif "Gerçekçi" in sel:
                self.appearance.body.head_ratio = 0.75
                self.appearance.proportions_preset = "realistic_7_5"
            elif "Kahraman" in sel:
                self.appearance.body.head_ratio = 0.85
                self.appearance.proportions_preset = "heroic_8"
            else:
                self.appearance.body.head_ratio = 0.50
                self.appearance.proportions_preset = "anime_6"
            self._sync_appearance_to_ui()
            self._redraw_vroid_3d()

        self.prop_combo.bind("<<ComboboxSelected>>", _on_prop_selected)

        self.prop_sliders = {}
        self.prop_sliders["head_ratio"] = self._add_slider_row(frame, "Kafa-Gövde Oranı:", self.appearance.body, "head_ratio", 0.1, 0.9)

    def _build_hair_editor(self, parent):
        frame = self._create_scrollable_frame(parent)
        tk.Label(frame, text="Saç Editörü (Hair Editor)", font=("Segoe UI", 9, "bold"), fg=ACCENT_PINK, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(8, 4))

        self.hair_sliders = {}
        self.hair_sliders["hair_length"] = self._add_slider_row(frame, "Saç Uzunluğu (Length):", self.appearance.hair, "hair_length", 0.1, 1.0)
        self.hair_sliders["hair_volume"] = self._add_slider_row(frame, "Saç Hacmi (Volume):", self.appearance.hair, "hair_volume", 0.2, 1.0)
        self.hair_sliders["curliness"] = self._add_slider_row(frame, "Dalga / Bukle (Curl):", self.appearance.hair, "curliness", 0.0, 1.0)
        self.hair_sliders["ahoge_size"] = self._add_slider_row(frame, "Ahoge Boyutu (Cowlick):", self.appearance.hair, "ahoge_size", 0.1, 1.0)

        # Ahoge Toggle
        self.ahoge_var = tk.BooleanVar(value=self.appearance.hair.has_ahoge)
        cb = tk.Checkbutton(frame, text="Sevimli Saç Teli (Ahoge) Göster", variable=self.ahoge_var,
                            bg=BG_PANEL, fg=FG_TEXT, selectcolor=BG_CARD, activebackground=BG_PANEL,
                            command=self._on_ahoge_toggled)
        cb.pack(anchor="w", padx=10, pady=6)

    def _build_eye_editor(self, parent):
        frame = self._create_scrollable_frame(parent)
        tk.Label(frame, text="Göz Editörü (Eye Editor)", font=("Segoe UI", 9, "bold"), fg=ACCENT_PINK, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(8, 4))

        tk.Label(frame, text="İris Tipi:", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(4, 2))
        self.iris_combo = ttk.Combobox(frame, values=["radiant_ring", "classic_anime", "cat_slit", "star_sparkle"], state="readonly")
        self.iris_combo.set(self.appearance.eyes.iris_type)
        self.iris_combo.pack(fill=tk.X, padx=10, pady=2)
        self.iris_combo.bind("<<ComboboxSelected>>", lambda e: [setattr(self.appearance.eyes, "iris_type", self.iris_combo.get()), self._redraw_vroid_3d()])

        self.eye_sliders = {}
        self.eye_sliders["eye_size"] = self._add_slider_row(frame, "Göz Boyutu (Eye Size):", self.appearance.face, "eye_size", 0.2, 1.0)
        self.eye_sliders["eye_slant"] = self._add_slider_row(frame, "Göz Eğimi (Tareme/Tsurime):", self.appearance.face, "eye_slant", 0.0, 1.0)
        self.eye_sliders["eye_spacing"] = self._add_slider_row(frame, "Göz Aralığı (Spacing):", self.appearance.face, "eye_spacing", 0.2, 0.8)
        self.eye_sliders["pupil_scale"] = self._add_slider_row(frame, "Gözbebeği Büyüklüğü:", self.appearance.eyes, "pupil_scale", 0.2, 0.9)
        self.eye_sliders["eyelash_thickness"] = self._add_slider_row(frame, "Kirpik Kalınlığı:", self.appearance.eyes, "eyelash_thickness", 0.1, 1.0)

        # Heterochromia (Dual Colors)
        self.hetero_var = tk.BooleanVar(value=self.appearance.heterochromia_enabled)
        cb_het = tk.Checkbutton(frame, text="Çift Renkli Göz (Heterokromi)", variable=self.hetero_var,
                                bg=BG_PANEL, fg=FG_TEXT, selectcolor=BG_CARD, activebackground=BG_PANEL,
                                command=lambda: [setattr(self.appearance, "heterochromia_enabled", self.hetero_var.get()), self._redraw_vroid_3d()])
        cb_het.pack(anchor="w", padx=10, pady=6)

    def _build_skin_editor(self, parent):
        frame = self._create_scrollable_frame(parent)
        tk.Label(frame, text="Ten Dokusu Editörü (Skin Texture Editor)", font=("Segoe UI", 9, "bold"), fg=ACCENT_PINK, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(8, 4))

        self.skin_sliders = {}
        self.skin_sliders["melanin"] = self._add_slider_row(frame, "Melanin / Bronzluk:", self.appearance, "skin_melanin", 0.0, 1.0)
        self.skin_sliders["roughness"] = self._add_slider_row(frame, "Ten Pürüzlülüğü (Rough):", self.appearance, "skin_roughness", 0.0, 1.0)
        self.skin_sliders["blush"] = self._add_slider_row(frame, "Yanak Allığı (Blush):", self.appearance, "blush_intensity", 0.0, 1.0)
        self.skin_sliders["gloss"] = self._add_slider_row(frame, "Dudak Parlatıcısı (Gloss):", self.appearance, "lip_gloss_intensity", 0.0, 1.0)

        self.freckles_var = tk.BooleanVar(value=self.appearance.has_freckles)
        tk.Checkbutton(frame, text="Yanak Çilleri (Freckles)", variable=self.freckles_var,
                       bg=BG_PANEL, fg=FG_TEXT, selectcolor=BG_CARD, activebackground=BG_PANEL,
                       command=lambda: [setattr(self.appearance, "has_freckles", self.freckles_var.get()), self._redraw_vroid_3d()]).pack(anchor="w", padx=10, pady=4)

    def _build_clothing_editor(self, parent):
        frame = self._create_scrollable_frame(parent)
        tk.Label(frame, text="Kıyafet & Kostüm Editörü (Clothing Editor)", font=("Segoe UI", 9, "bold"), fg=ACCENT_PINK, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(8, 4))

        tk.Label(frame, text="Aksesuar Seçimi:", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(6, 2))
        self.acc_combo = ttk.Combobox(frame, values=["ribbon_tie", "glasses", "horns", "cape", "hat"], state="readonly")
        self.acc_combo.set(self.appearance.outfit.accessory_type)
        self.acc_combo.pack(fill=tk.X, padx=10, pady=2)
        self.acc_combo.bind("<<ComboboxSelected>>", self._on_accessory_changed)

    def _build_expression_editor(self, parent):
        frame = self._create_scrollable_frame(parent)
        tk.Label(frame, text="Yüz Mimikleri (Facial Expression Editor)", font=("Segoe UI", 9, "bold"), fg=ACCENT_PINK, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(8, 4))

        # Preset Quick Buttons
        p_row = tk.Frame(frame, bg=BG_PANEL)
        p_row.pack(fill=tk.X, padx=10, pady=4)

        def _set_preset(name):
            for k in self.appearance.expressions:
                self.appearance.expressions[k] = 0.0
            if name in self.appearance.expressions:
                self.appearance.expressions[name] = 1.0
            self._sync_appearance_to_ui()
            self._redraw_vroid_3d()

        tk.Button(p_row, text="😊 Sevinç", bg=BG_CARD, fg=FG_TEXT, relief="flat", command=lambda: _set_preset("Joy")).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=1)
        tk.Button(p_row, text="😠 Öfke", bg=BG_CARD, fg=FG_TEXT, relief="flat", command=lambda: _set_preset("Angry")).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=1)
        tk.Button(p_row, text="😢 Hüzün", bg=BG_CARD, fg=FG_TEXT, relief="flat", command=lambda: _set_preset("Sorrow")).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=1)
        tk.Button(p_row, text="😐 Nötr", bg=BG_CARD, fg=FG_TEXT, relief="flat", command=lambda: _set_preset("Neutral")).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=1)

        self.expr_sliders = {}
        self.expr_sliders["Joy"] = self._add_slider_row(frame, "Sevinç (Joy):", self.appearance.expressions, "Joy", 0.0, 1.0)
        self.expr_sliders["Angry"] = self._add_slider_row(frame, "Öfke (Angry):", self.appearance.expressions, "Angry", 0.0, 1.0)
        self.expr_sliders["Sorrow"] = self._add_slider_row(frame, "Hüzün (Sorrow):", self.appearance.expressions, "Sorrow", 0.0, 1.0)
        self.expr_sliders["Fun"] = self._add_slider_row(frame, "Eğlence (Fun):", self.appearance.expressions, "Fun", 0.0, 1.0)
        self.expr_sliders["Surprised"] = self._add_slider_row(frame, "Şaşkınlık:", self.appearance.expressions, "Surprised", 0.0, 1.0)
        self.expr_sliders["Blink"] = self._add_slider_row(frame, "Göz Kırpma (Blink):", self.appearance.expressions, "Blink", 0.0, 1.0)
        self.expr_sliders["Viseme_A"] = self._add_slider_row(frame, "Dudak (Ses A):", self.appearance.expressions, "Viseme_A", 0.0, 1.0)

    # =========================================================================
    # EVENT HANDLERS & PRESET APPLICATIONS
    # =========================================================================
    def _on_randomize_clicked(self):
        self.appearance.randomize(gender_preference=self.gender_var.get())
        self._sync_appearance_to_ui()
        self._redraw_vroid_3d()

    def _on_gender_changed(self):
        self.appearance.gender = self.gender_var.get()
        self._redraw_vroid_3d()

    def _on_hair_preset_selected(self, event):
        sel_name = self.hair_combo.get()
        for h in HAIRSTYLE_PRESETS:
            if h["name"] == sel_name:
                self.appearance.hair.preset_id = h["id"]
                self.appearance.hair.name = h["name"]
                self.appearance.hair.has_ahoge = h["ahoge"]
                self.ahoge_var.set(h["ahoge"])
                break
        self._redraw_vroid_3d()

    def _on_hair_color_selected(self, event):
        idx = self.hair_color_combo.current()
        if 0 <= idx < len(ANIME_HAIR_PALETTES):
            pal = ANIME_HAIR_PALETTES[idx]
            self.appearance.hair.color_base = pal[0]
            self.appearance.hair.color_shadow = pal[1]
            self.appearance.hair.color_highlight = pal[2]
            self._redraw_vroid_3d()

    def _on_skin_tone_selected(self, event):
        idx = self.skin_combo.current()
        if 0 <= idx < len(SKIN_TONE_PALETTES):
            st = SKIN_TONE_PALETTES[idx]
            self.appearance.skin_color_base = st["base"]
            self.appearance.skin_color_shadow = st["shadow"]
            self.appearance.blush_color = st["blush"]
            self._redraw_vroid_3d()

    def _on_eye_color_selected(self, event):
        idx = self.eye_color_combo.current()
        if 0 <= idx < len(EYE_IRIS_PALETTES):
            pal = EYE_IRIS_PALETTES[idx]
            self.appearance.eyes.color_iris_primary = pal[0]
            self.appearance.eyes.color_iris_secondary = pal[1]
            self._redraw_vroid_3d()

    def _on_outfit_preset_selected(self, event):
        sel_name = self.outfit_combo.get()
        for o in OUTFIT_PRESETS:
            if o["name"] == sel_name:
                self.appearance.outfit.outfit_id = o["id"]
                self.appearance.outfit.name = o["name"]
                self.appearance.outfit.category = o["category"]
                self.appearance.outfit.color_primary = o["top_color"]
                self.appearance.outfit.color_secondary = o["bot_color"]
                self.appearance.outfit.color_accent = o["acc_color"]
                break
        self._redraw_vroid_3d()

    def _on_ahoge_toggled(self):
        self.appearance.hair.has_ahoge = self.ahoge_var.get()
        self._redraw_vroid_3d()

    def _on_accessory_changed(self, event):
        self.appearance.outfit.accessory_type = self.acc_combo.get()
        self.appearance.outfit.has_accessory = True
        self._redraw_vroid_3d()

    def _apply_appearance_to_npc(self):
        if self.active_npc:
            self.active_npc.appearance = self.appearance
            if self.on_update_callback:
                self.on_update_callback()
            messagebox.showinfo("Başarılı", f"VRoid görünüm tasarımı aktif NPC'ye ({self.active_npc.name}) başarıyla işlendi!")

    def _export_vroid_json(self):
        f = filedialog.asksaveasfilename(defaultextension=".vroid.json", filetypes=[("VRoid Preset JSON", "*.vroid.json")])
        if f:
            self.appearance.save_to_file(f)
            messagebox.showinfo("Dışa Aktarıldı", f"VRoid karakter şablonu kaydedildi:\n{f}")

    def _import_vroid_json(self):
        f = filedialog.askopenfilename(filetypes=[("VRoid Preset JSON", "*.vroid.json")])
        if f and os.path.isfile(f):
            self.appearance = NPCAppearance.load_from_file(f)
            self._sync_appearance_to_ui()
            self._redraw_vroid_3d()

    def _sync_appearance_to_ui(self):
        self.gender_var.set(self.appearance.gender)
        self.hair_combo.set(self.appearance.hair.name)
        self.outfit_combo.set(self.appearance.outfit.name)
        self.ahoge_var.set(self.appearance.hair.has_ahoge)
        self.acc_combo.set(self.appearance.outfit.accessory_type)
        self.freckles_var.set(self.appearance.has_freckles)
        if hasattr(self, "iris_combo"):
            self.iris_combo.set(self.appearance.eyes.iris_type)
        if hasattr(self, "hetero_var"):
            self.hetero_var.set(self.appearance.heterochromia_enabled)

        # Refresh Sliders
        for k, (var, lbl) in getattr(self, "face_sliders", {}).items():
            val = getattr(self.appearance.face, k, 0.5)
            var.set(val)
            lbl.config(text=f"{val:.2f}")

        for k, (var, lbl) in getattr(self, "body_sliders", {}).items():
            val = getattr(self.appearance.body, k, 0.5)
            var.set(val)
            lbl.config(text=f"{val:.2f}")

        for k, (var, lbl) in getattr(self, "prop_sliders", {}).items():
            val = getattr(self.appearance.body, k, 0.5)
            var.set(val)
            lbl.config(text=f"{val:.2f}")

        for k, (var, lbl) in getattr(self, "hair_sliders", {}).items():
            val = getattr(self.appearance.hair, k, 0.5)
            var.set(val)
            lbl.config(text=f"{val:.2f}")

        for k, (var, lbl) in getattr(self, "eye_sliders", {}).items():
            if hasattr(self.appearance.eyes, k):
                val = getattr(self.appearance.eyes, k, 0.5)
            else:
                val = getattr(self.appearance.face, k, 0.5)
            var.set(val)
            lbl.config(text=f"{val:.2f}")

        for k, (var, lbl) in getattr(self, "skin_sliders", {}).items():
            if k == "melanin":
                val = getattr(self.appearance, "skin_melanin", 0.2)
            elif k == "roughness":
                val = getattr(self.appearance, "skin_roughness", 0.5)
            elif k == "blush":
                val = self.appearance.blush_intensity
            elif k == "gloss":
                val = self.appearance.lip_gloss_intensity
            else:
                val = getattr(self.appearance, k, 0.5)
            var.set(val)
            lbl.config(text=f"{val:.2f}")

        for k, (var, lbl) in getattr(self, "expr_sliders", {}).items():
            val = self.appearance.expressions.get(k, 0.0)
            var.set(val)
            lbl.config(text=f"{val:.2f}")

    # =========================================================================
    # 3D PERSPECTIVE PROJECTION & CAMERA ORBIT
    # =========================================================================
    def _reset_camera(self):
        self.cam_yaw = 0.0
        self.cam_pitch = 5.0
        self.cam_dist = 3.6
        self._redraw_vroid_3d()

    def _on_orbit_press(self, event):
        self.last_mouse = (event.x, event.y)

    def _on_orbit_drag(self, event):
        dx = event.x - self.last_mouse[0]
        dy = event.y - self.last_mouse[1]
        self.last_mouse = (event.x, event.y)

        self.cam_yaw = (self.cam_yaw + dx * 0.6) % 360.0
        self.cam_pitch = max(-75.0, min(75.0, self.cam_pitch + dy * 0.6))
        self._redraw_vroid_3d()

    def _on_orbit_zoom(self, event):
        delta = -1 if event.delta < 0 else 1
        self.cam_dist = max(1.5, min(10.0, self.cam_dist - delta * 0.3))
        self._redraw_vroid_3d()

    def _project_3d(self, x: float, y: float, z: float, w: int, h: int) -> Optional[Tuple[float, float, float]]:
        rad_yaw = math.radians(self.cam_yaw)
        rad_pitch = math.radians(self.cam_pitch)

        cam_x = self.cam_target[0] + self.cam_dist * math.cos(rad_pitch) * math.sin(rad_yaw)
        cam_y = self.cam_target[1] + self.cam_dist * math.sin(rad_pitch)
        cam_z = self.cam_target[2] + self.cam_dist * math.cos(rad_pitch) * math.cos(rad_yaw)

        rx = x - cam_x
        ry = y - cam_y
        rz = z - cam_z

        x1 = rx * math.cos(-rad_yaw) - rz * math.sin(-rad_yaw)
        z1 = rx * math.sin(-rad_yaw) + rz * math.cos(-rad_yaw)
        y1 = ry

        y2 = y1 * math.cos(rad_pitch) - z1 * math.sin(rad_pitch)
        z2 = y1 * math.sin(rad_pitch) + z1 * math.cos(rad_pitch)
        x2 = x1

        if z2 >= -0.1:
            return None

        fov_scale = 550.0
        screen_x = w / 2.0 - (x2 / z2) * fov_scale
        screen_y = h / 2.0 + (y2 / z2) * fov_scale
        depth = -z2
        return screen_x, screen_y, depth

    # =========================================================================
    # CEL-SHADED STYLIZED ANIME RENDER ENGINE
    # =========================================================================
    def _redraw_vroid_3d(self):
        c = self.canvas_vroid
        c.delete("all")
        w = c.winfo_width() or 600
        h = c.winfo_height() or 550

        app = self.appearance
        body = app.body
        face = app.face
        hair = app.hair
        eyes = app.eyes
        outfit = app.outfit

        # Draw Viewport Background Grid & Lighting Rim
        grid_step = 0.5
        for i in range(-4, 5):
            pA = self._project_3d(i * grid_step, 0.0, -2.0, w, h)
            pB = self._project_3d(i * grid_step, 0.0, 2.0, w, h)
            if pA and pB:
                c.create_line(pA[0], pA[1], pB[0], pB[1], fill="#161f2e", width=1)
            pC = self._project_3d(-2.0, 0.0, i * grid_step, w, h)
            pD = self._project_3d(2.0, 0.0, i * grid_step, w, h)
            if pC and pD:
                c.create_line(pC[0], pC[1], pD[0], pD[1], fill="#161f2e", width=1)

        # Morphological Proportions
        char_h = 1.45 + body.height * 0.45                  # 1.45m to 1.90m
        head_scale = 0.22 * (1.15 - (body.head_ratio - 0.5) * 0.3)
        head_y = char_h - head_scale * 0.9
        sh_w = 0.22 + (body.shoulder_width - 0.5) * 0.16
        chest_y = head_y - head_scale * 1.3
        waist_y = chest_y - 0.25
        hip_y = waist_y - 0.22
        hip_w = 0.18 + (body.hip_size - 0.5) * 0.12
        leg_len = 0.75 + (body.leg_length - 0.5) * 0.25
        foot_y = 0.05

        out_w = 2 if self.show_outlines else 1
        ink = "#0a0a0f"

        # ---------------------------------------------------------------------
        # 1. Back Hair Layer (Behind head & shoulders)
        # ---------------------------------------------------------------------
        if hair.hair_length > 0.2:
            bh_bottom = head_y - (hair.hair_length * 0.7)
            pts_back_hair = []
            for angle in [120, 150, 180, 210, 240]:
                rad = math.radians(angle)
                hx = math.cos(rad) * (head_scale * (1.1 + hair.hair_volume * 0.2))
                hz = math.sin(rad) * (head_scale * 1.1)
                pt = self._project_3d(hx, bh_bottom, hz, w, h)
                if pt:
                    pts_back_hair.append(pt)
            if len(pts_back_hair) >= 3:
                flat_pts = [coord for pt in pts_back_hair for coord in (pt[0], pt[1])]
                c.create_polygon(flat_pts, fill=hair.color_shadow, outline=ink, width=out_w)

        # ---------------------------------------------------------------------
        # 2. Lower Body (Legs, Skirt / Pants, Shoes)
        # ---------------------------------------------------------------------
        # Legs / Tights
        leg_col = app.skin_color_base if outfit.category in ("casual", "summer_casual") else outfit.color_secondary
        for side in (-1, 1):
            lx = side * (hip_w * 0.5)
            p_hip = self._project_3d(lx, hip_y, 0.0, w, h)
            p_knee = self._project_3d(lx, hip_y - leg_len * 0.5, 0.0, w, h)
            p_ankle = self._project_3d(lx, foot_y + 0.1, 0.0, w, h)
            p_foot = self._project_3d(lx, foot_y, 0.06, w, h)

            if p_hip and p_knee and p_ankle and p_foot:
                # Leg segments
                c.create_line(p_hip[0], p_hip[1], p_knee[0], p_knee[1], fill=leg_col, width=11)
                c.create_line(p_knee[0], p_knee[1], p_ankle[0], p_ankle[1], fill=leg_col, width=9)
                # Shoe / Boot
                c.create_line(p_ankle[0], p_ankle[1], p_foot[0], p_foot[1], fill=outfit.color_primary, width=10)
                if self.show_outlines:
                    c.create_line(p_hip[0], p_hip[1], p_ankle[0], p_ankle[1], fill=ink, width=out_w)

        # Skirt or Coat Flap
        p_w_l = self._project_3d(-hip_w * 0.7, waist_y, 0.0, w, h)
        p_w_r = self._project_3d(hip_w * 0.7, waist_y, 0.0, w, h)
        p_sk_l = self._project_3d(-hip_w * 1.25, hip_y - 0.15, 0.0, w, h)
        p_sk_r = self._project_3d(hip_w * 1.25, hip_y - 0.15, 0.0, w, h)
        if p_w_l and p_w_r and p_sk_l and p_sk_r:
            c.create_polygon(p_w_l[0], p_w_l[1], p_w_r[0], p_w_r[1],
                             p_sk_r[0], p_sk_r[1], p_sk_l[0], p_sk_l[1],
                             fill=outfit.color_secondary, outline=ink, width=out_w)

        # ---------------------------------------------------------------------
        # 3. Torso, Chest & Upper Outfit
        # ---------------------------------------------------------------------
        p_sh_l = self._project_3d(-sh_w, chest_y + 0.12, 0.0, w, h)
        p_sh_r = self._project_3d(sh_w, chest_y + 0.12, 0.0, w, h)
        p_chst = self._project_3d(0.0, chest_y, 0.06 * (0.8 + body.chest_size * 0.6), w, h)
        p_w_mid = self._project_3d(0.0, waist_y, 0.02, w, h)

        if p_sh_l and p_sh_r and p_w_l and p_w_r:
            c.create_polygon(p_sh_l[0], p_sh_l[1], p_sh_r[0], p_sh_r[1],
                             p_w_r[0], p_w_r[1], p_w_l[0], p_w_l[1],
                             fill=outfit.color_primary, outline=ink, width=out_w)

            # Neck
            p_neck_bot = self._project_3d(0.0, chest_y + 0.12, 0.0, w, h)
            p_neck_top = self._project_3d(0.0, head_y - head_scale * 0.8, 0.0, w, h)
            if p_neck_bot and p_neck_top:
                c.create_line(p_neck_bot[0], p_neck_bot[1], p_neck_top[0], p_neck_top[1],
                              fill=app.skin_color_shadow, width=10)

            # Collar / Ribbon Accessory
            if outfit.has_accessory and outfit.accessory_type == "ribbon_tie" and p_chst:
                c.create_oval(p_chst[0] - 8, p_chst[1] - 8, p_chst[0] + 8, p_chst[1] + 8,
                              fill=outfit.color_accent, outline=ink, width=1)
                c.create_line(p_chst[0] - 8, p_chst[1] + 4, p_chst[0] - 14, p_chst[1] + 20, fill=outfit.color_accent, width=4)
                c.create_line(p_chst[0] + 8, p_chst[1] + 4, p_chst[0] + 14, p_chst[1] + 20, fill=outfit.color_accent, width=4)

        # Arms with Pose Support
        current_pose = getattr(self, "pose_var", None)
        pose_str = current_pose.get() if current_pose else "Standby"

        for side in (-1, 1):
            p_shoulder = self._project_3d(side * sh_w, chest_y + 0.1, 0.0, w, h)
            if pose_str == "T-Pose":
                p_elbow = self._project_3d(side * (sh_w + 0.18), chest_y + 0.1, 0.0, w, h)
                p_wrist = self._project_3d(side * (sh_w + 0.32), chest_y + 0.1, 0.0, w, h)
                p_hand = self._project_3d(side * (sh_w + 0.38), chest_y + 0.1, 0.0, w, h)
            elif pose_str == "Action":
                p_elbow = self._project_3d(side * (sh_w + 0.1), chest_y + 0.05, 0.15, w, h)
                p_wrist = self._project_3d(side * (sh_w + 0.05), chest_y + 0.15, 0.25, w, h)
                p_hand = self._project_3d(side * (sh_w + 0.02), chest_y + 0.18, 0.28, w, h)
            elif pose_str == "Walk":
                z_arm = side * 0.18
                p_elbow = self._project_3d(side * (sh_w + 0.08), waist_y + 0.05, z_arm * 0.5, w, h)
                p_wrist = self._project_3d(side * (sh_w + 0.05), hip_y + 0.08, z_arm, w, h)
                p_hand = self._project_3d(side * (sh_w + 0.05), hip_y, z_arm * 1.1, w, h)
            else:  # Standby / Idle
                p_elbow = self._project_3d(side * (sh_w + 0.08), waist_y + 0.05, 0.0, w, h)
                p_wrist = self._project_3d(side * (sh_w + 0.05), hip_y + 0.08, 0.05, w, h)
                p_hand = self._project_3d(side * (sh_w + 0.05), hip_y, 0.06, w, h)

            if p_shoulder and p_elbow and p_wrist and p_hand:
                # Sleeve
                c.create_line(p_shoulder[0], p_shoulder[1], p_elbow[0], p_elbow[1], fill=outfit.color_primary, width=9)
                c.create_line(p_elbow[0], p_elbow[1], p_wrist[0], p_wrist[1], fill=app.skin_color_base, width=7)
                c.create_oval(p_hand[0] - 5, p_hand[1] - 5, p_hand[0] + 5, p_hand[1] + 5, fill=app.skin_color_base, outline=ink)

        # ---------------------------------------------------------------------
        # 4. Parametric Head & Anime Face
        # ---------------------------------------------------------------------
        p_head = self._project_3d(0.0, head_y, 0.0, w, h)
        p_chin = self._project_3d(0.0, head_y - head_scale * (0.85 + face.chin_length * 0.25), 0.04, w, h)
        p_cheek_l = self._project_3d(-head_scale * (0.8 + face.cheek_fullness * 0.2), head_y - head_scale * 0.25, 0.0, w, h)
        p_cheek_r = self._project_3d(head_scale * (0.8 + face.cheek_fullness * 0.2), head_y - head_scale * 0.25, 0.0, w, h)
        p_top_head = self._project_3d(0.0, head_y + head_scale * 0.95, 0.0, w, h)

        if p_head and p_chin and p_cheek_l and p_cheek_r and p_top_head:
            # Face Contour Polygon (Anime V-Line Chin)
            c.create_polygon(
                p_top_head[0], p_top_head[1],
                p_cheek_r[0], p_cheek_r[1],
                p_chin[0], p_chin[1],
                p_cheek_l[0], p_cheek_l[1],
                fill=app.skin_color_base, outline=ink, width=out_w, smooth=True
            )

            # Elf Ears if pointiness active
            if face.ear_pointiness > 0.2:
                for s in (-1, 1):
                    tip = self._project_3d(s * (head_scale * (1.1 + face.ear_pointiness * 0.5)), head_y + head_scale * 0.15, 0.0, w, h)
                    base = self._project_3d(s * head_scale * 0.8, head_y - head_scale * 0.1, 0.0, w, h)
                    if tip and base:
                        c.create_line(base[0], base[1], tip[0], tip[1], fill=app.skin_color_base, width=5)
                        c.create_line(base[0], base[1], tip[0], tip[1], fill=ink, width=1)

            # Anime Eyes (Left and Right)
            eye_sp = 0.06 * (0.8 + face.eye_spacing * 0.4)
            eye_sz = 14 * (0.7 + face.eye_size * 0.6)
            eye_y_off = head_y - head_scale * 0.2 + (face.eye_vertical_pos - 0.5) * 0.04
            is_blinking = app.expressions.get("Blink", 0.0) > 0.45

            for s in (-1, 1):
                p_eye = self._project_3d(s * eye_sp, eye_y_off, 0.08, w, h)
                if p_eye:
                    ex, ey = p_eye[0], p_eye[1]
                    if is_blinking:
                        # Closed Happy Eye Arc (^_^)
                        c.create_line(ex - eye_sz * 0.8, ey, ex, ey - 5, ex + eye_sz * 0.8, ey,
                                      fill=eyes.eyelash_color, width=3, smooth=True)
                    else:
                        # Sclera (White)
                        c.create_oval(ex - eye_sz * 0.8, ey - eye_sz, ex + eye_sz * 0.8, ey + eye_sz,
                                      fill=eyes.color_sclera, outline="")

                        # Iris with Heterochromia Support
                        iris_primary = app.heterochromia_right_color if (app.heterochromia_enabled and s == 1) else eyes.color_iris_primary
                        iris_sec = "#ffffff" if (app.heterochromia_enabled and s == 1) else eyes.color_iris_secondary

                        c.create_oval(ex - eye_sz * 0.6, ey - eye_sz * 0.8, ex + eye_sz * 0.6, ey + eye_sz * 0.8,
                                      fill=iris_primary, outline="")
                        # Inner Iris Gradient
                        c.create_oval(ex - eye_sz * 0.4, ey - eye_sz * 0.4, ex + eye_sz * 0.4, ey + eye_sz * 0.7,
                                      fill=iris_sec, outline="")
                        # Pupil
                        p_sz = eye_sz * 0.3 * eyes.pupil_scale
                        c.create_oval(ex - p_sz, ey - p_sz, ex + p_sz, ey + p_sz, fill="#020617")

                        # Specular Highlights (Sparkle)
                        c.create_oval(ex - eye_sz * 0.3, ey - eye_sz * 0.5, ex, ey - eye_sz * 0.2, fill="#ffffff")
                        c.create_oval(ex + eye_sz * 0.1, ey + eye_sz * 0.2, ex + eye_sz * 0.25, ey + eye_sz * 0.35, fill="#ffffff")

                        # Eyelash Arc (Slanted based on face.eye_slant)
                        slant_dy = (face.eye_slant - 0.5) * 8.0 * s
                        c.create_line(ex - eye_sz * 0.9, ey - eye_sz * 0.8 + slant_dy,
                                      ex + eye_sz * 0.9, ey - eye_sz * 0.8 - slant_dy,
                                      fill=eyes.eyelash_color, width=3, smooth=True)

                    # Eyebrow
                    brow_y = ey - eye_sz * 1.3
                    c.create_line(ex - eye_sz * 0.7, brow_y + (face.eye_slant - 0.5) * 4,
                                  ex + eye_sz * 0.7, brow_y - (face.eye_slant - 0.5) * 4,
                                  fill=hair.color_base, width=int(2 + eyes.eyebrow_thickness * 2), smooth=True)

            # Delicate Anime Blush
            if app.blush_intensity > 0.1:
                b_sz = 12 * app.blush_intensity
                for s in (-1, 1):
                    p_blush = self._project_3d(s * (eye_sp * 1.25), eye_y_off - 0.04, 0.07, w, h)
                    if p_blush:
                        c.create_oval(p_blush[0] - b_sz, p_blush[1] - b_sz * 0.5,
                                      p_blush[0] + b_sz, p_blush[1] + b_sz * 0.5,
                                      fill=app.blush_color, outline="")

            # Nose (Subtle anime dot/triangle)
            p_nose = self._project_3d(0.0, eye_y_off - 0.035, 0.09, w, h)
            if p_nose:
                c.create_line(p_nose[0], p_nose[1] - 3, p_nose[0] + 2, p_nose[1] + 2, fill=app.skin_color_shadow, width=2)

            # Mouth
            p_mouth = self._project_3d(0.0, eye_y_off - 0.075, 0.07, w, h)
            if p_mouth:
                m_w = 9 * face.mouth_width
                c.create_line(p_mouth[0] - m_w, p_mouth[1], p_mouth[0] + m_w, p_mouth[1], fill="#e11d48", width=2, smooth=True)

            # Glasses Accessory
            if outfit.has_accessory and outfit.accessory_type == "glasses":
                for s in (-1, 1):
                    p_gl = self._project_3d(s * eye_sp, eye_y_off, 0.1, w, h)
                    if p_gl:
                        c.create_rectangle(p_gl[0] - 16, p_gl[1] - 13, p_gl[0] + 16, p_gl[1] + 13, outline="#e2e8f0", width=2)
                p_bridge_l = self._project_3d(-eye_sp * 0.5, eye_y_off, 0.1, w, h)
                p_bridge_r = self._project_3d(eye_sp * 0.5, eye_y_off, 0.1, w, h)
                if p_bridge_l and p_bridge_r:
                    c.create_line(p_bridge_l[0], p_bridge_l[1], p_bridge_r[0], p_bridge_r[1], fill="#e2e8f0", width=2)

        # ---------------------------------------------------------------------
        # 5. Front Hair, Bangs & Angel Ring Highlight
        # ---------------------------------------------------------------------
        h_rad = head_scale * (1.1 + hair.hair_volume * 0.25)
        pts_hair_dome = []
        for a in range(-90, 100, 30):
            rad = math.radians(a)
            hx = math.sin(rad) * h_rad
            hy = head_y + math.cos(rad) * h_rad * 0.95
            hz = 0.03
            pt = self._project_3d(hx, hy, hz, w, h)
            if pt:
                pts_hair_dome.append(pt)

        # Bangs strands over forehead
        for bx, b_len in [(-0.06, 0.08), (0.0, 0.11), (0.06, 0.08)]:
            pt_bang = self._project_3d(bx, head_y + head_scale * 0.2 - b_len, 0.09, w, h)
            if pt_bang:
                pts_hair_dome.append(pt_bang)

        if len(pts_hair_dome) >= 4:
            flat_pts = [coord for pt in pts_hair_dome for coord in (pt[0], pt[1])]
            c.create_polygon(flat_pts, fill=hair.color_base, outline=ink, width=out_w, smooth=True)

        # Angel Ring Specular Hair Highlight
        p_ring_l = self._project_3d(-head_scale * 0.65, head_y + head_scale * 0.55, 0.05, w, h)
        p_ring_r = self._project_3d(head_scale * 0.65, head_y + head_scale * 0.55, 0.05, w, h)
        if p_ring_l and p_ring_r:
            c.create_line(p_ring_l[0], p_ring_l[1], p_ring_r[0], p_ring_r[1], fill=hair.color_highlight, width=3, dash=(6, 3))

        # Expressive Ahoge Cowlick Strand
        if hair.has_ahoge:
            p_root = self._project_3d(0.0, head_y + head_scale * 0.9, 0.0, w, h)
            ah_len = 0.18 * hair.ahoge_size
            p_apex = self._project_3d(0.06, head_y + head_scale + ah_len, 0.0, w, h)
            p_tip = self._project_3d(0.12, head_y + head_scale + ah_len * 0.6, 0.0, w, h)
            if p_root and p_apex and p_tip:
                c.create_line(p_root[0], p_root[1], p_apex[0], p_apex[1], p_tip[0], p_tip[1],
                              fill=hair.color_base, width=3, smooth=True)
                if self.show_outlines:
                    c.create_line(p_root[0], p_root[1], p_apex[0], p_apex[1], p_tip[0], p_tip[1],
                                  fill=ink, width=1, smooth=True)

        # Viewport HUD Info
        c.create_text(16, 20, anchor="nw", text=f"VRoid Şablonu: {hair.name} / {outfit.name}",
                      fill=FG_TEXT, font=("Segoe UI", 10, "bold"))
        c.create_text(16, 40, anchor="nw", text=f"Cinsiyet: {app.gender.upper()} | Kombinasyon Havuzu: >900.000",
                      fill=ACCENT_PINK, font=("Segoe UI", 9))
        c.create_text(16, 60, anchor="nw", text="[Sol Tık + Sürükle]: 3D Döndür | [Tekerlek]: Yakınlaştır",
                      fill=FG_MUTED, font=("Segoe UI", 8))
