"""
SuraScript Modern Settings & Configuration Dialog.
Lead Architect & Creator: Supra
Provides unified control over general preferences, SuraGL graphics, audio,
mobile deployment, security & sandbox, experimental feature flags, and optional modules.
"""

import os
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser
from typing import Optional, Callable, Dict, Any

from surascript.config import (
    settings_mgr, EXPERIMENTAL_FEATURES_INFO, OPTIONAL_FEATURES_INFO
)
from surascript.version import CURRENT_VERSION, CURRENT_RELEASE_NAME, AUTHOR, COPYRIGHT
from surascript.editor.assets_loader import apply_window_icon, get_logo_photo_image
from surascript.editor.apple_theme import (
    CUSTOM_THEME_PRESETS,
    build_custom_palette,
    normalize_theme_mode,
    _normalize_hex,
)


class SuraScriptSettingsDialog:
    """
    Comprehensive Settings & Feature Configuration modal for SuraScript Game Studio.
    """

    def __init__(self, parent: tk.Tk, initial_tab: int = 0, on_saved: Optional[Callable[[], None]] = None):
        self.parent = parent
        self.on_saved = on_saved
        self.win = tk.Toplevel(parent)
        self.win.title("⚙️ SuraScript 2027.01 — Ayarlar & Yapılandırma Stüdyosu")
        self.win.geometry("820x720")
        self.win.minsize(760, 620)

        # Apply official logo as window icon
        apply_window_icon(self.win)

        # macOS Tahoe Theme Colors
        from surascript.editor.apple_theme import get_tahoe_palette, configure_apple_ttk_styles
        pal = get_tahoe_palette()
        self.pal = pal
        configure_apple_ttk_styles(self.win)
        self.bg_main = pal["bg_primary"]
        self.bg_card = pal["glass_surface"]
        self.bg_header = pal["bg_topbar"]
        self.fg_text = pal["text_primary"]
        self.fg_sub = pal["text_secondary"]
        self.accent_blue = pal["accent_secondary"]
        self.accent_green = pal["success_fg"]
        self.accent_orange = pal["warning"]
        self.border_col = pal["border"]
        self.win.configure(bg=self.bg_main)

        # Working settings copy
        self.working_vars: Dict[str, Any] = {}

        self._center_window(820, 720)
        self._create_header()
        self._create_notebook(initial_tab)
        self._create_footer()

    def _center_window(self, w: int, h: int):
        self.win.update_idletasks()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.win.geometry(f"{w}x{h}+{x}+{y}")

    def _bind_canvas_mousewheel(self, canvas: tk.Canvas, inner: tk.Widget, parent: tk.Widget) -> None:
        """Bind mousewheel scrolling strictly to this Settings dialog and tab subtree."""
        def _is_in_subtree(widget) -> bool:
            while widget is not None:
                if widget == canvas or widget == inner or widget == parent:
                    return True
                widget = getattr(widget, "master", None)
            return False

        def _on_mousewheel(event):
            try:
                if not canvas.winfo_exists() or not canvas.winfo_viewable():
                    return
                w = getattr(event, "widget", None)
                if not _is_in_subtree(w):
                    x_root = getattr(event, "x_root", None)
                    y_root = getattr(event, "y_root", None)
                    if x_root is None or y_root is None:
                        return
                    if not _is_in_subtree(canvas.winfo_containing(x_root, y_root)):
                        return
                delta = getattr(event, "delta", 0)
                if delta:
                    canvas.yview_scroll(int(-1 * (delta / 120)), "units")
                elif getattr(event, "num", None) == 4:
                    canvas.yview_scroll(-1, "units")
                elif getattr(event, "num", None) == 5:
                    canvas.yview_scroll(1, "units")
            except tk.TclError:
                pass

        self.win.bind("<MouseWheel>", _on_mousewheel, add="+")
        self.win.bind("<Button-4>", _on_mousewheel, add="+")
        self.win.bind("<Button-5>", _on_mousewheel, add="+")

    def _create_header(self):
        """Top banner with official SuraScript logo and title."""
        hdr = tk.Frame(self.win, bg=self.bg_header, padx=16, pady=10, bd=1, relief=tk.SOLID)
        hdr.pack(side=tk.TOP, fill=tk.X)

        # Official Logo Image
        self._logo_photo = get_logo_photo_image(size=(52, 52))
        if self._logo_photo:
            lbl_logo = tk.Label(hdr, image=self._logo_photo, bg=self.bg_header, bd=0)
            lbl_logo.pack(side=tk.LEFT, padx=(0, 12))

        tb = tk.Frame(hdr, bg=self.bg_header)
        tb.pack(side=tk.LEFT, fill=tk.Y)

        title_line = tk.Frame(tb, bg=self.bg_header)
        title_line.pack(anchor="w")

        tk.Label(
            title_line, text="SuraScript Ayarlar & Tercihler Stüdyosu",
            font=("Segoe UI", 13, "bold"), fg=self.fg_text, bg=self.bg_header
        ).pack(side=tk.LEFT)

        tk.Label(
            title_line, text=f" v{CURRENT_VERSION} ",
            font=("Consolas", 8, "bold"), bg=self.accent_blue, fg="white", padx=4, pady=1
        ).pack(side=tk.LEFT, padx=8)

        tk.Label(
            tb, text="Motor İnce Ayarları, SuraGL 3D Grafik, Mobil APK, Güvenlik, 17+ Deneysel ve İsteğe Bağlı Özellik",
            font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_header
        ).pack(anchor="w", pady=(2, 0))

        # Right release badge
        right_box = tk.Frame(hdr, bg=self.bg_header)
        right_box.pack(side=tk.RIGHT, fill=tk.Y)
        tk.Label(
            right_box, text=CURRENT_RELEASE_NAME,
            font=("Segoe UI", 9, "bold"), fg=self.accent_orange, bg=self.bg_header
        ).pack(anchor="e")
        tk.Label(
            right_box, text=f"Mimar: {AUTHOR}",
            font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_header
        ).pack(anchor="e")

    def _create_notebook(self, initial_tab: int):
        style = ttk.Style(self.win)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Settings.TNotebook", background=self.bg_main, borderwidth=0)
        style.configure(
            "Settings.TNotebook.Tab",
            background=self.bg_card,
            foreground=self.fg_sub,
            padding=[12, 6],
            font=("Segoe UI", 9, "bold")
        )
        style.map(
            "Settings.TNotebook.Tab",
            background=[("selected", self.accent_blue)],
            foreground=[("selected", "white")]
        )

        self.nb = ttk.Notebook(self.win, style="Settings.TNotebook")
        self.nb.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)

        # Tab 1: Genel
        t_gen = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(t_gen, text="⚙️ Genel")
        self._build_general_tab(t_gen)

        # Tab 2: Motor & Grafik
        t_gfx = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(t_gfx, text="🎮 Motor & Grafik")
        self._build_graphics_tab(t_gfx)

        # Tab 3: Ses & Ambiyans
        t_snd = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(t_snd, text="🔊 Ses")
        self._build_audio_tab(t_snd)

        # Tab 4: Mobil & APK (YENİ)
        t_mob = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(t_mob, text="📱 Mobil & APK")
        self._build_mobile_tab(t_mob)

        # Tab 5: Güvenlik & Sandbox (YENİ)
        t_sec = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(t_sec, text="🛡️ Güvenlik")
        self._build_security_tab(t_sec)

        # Tab 6: 🤖 Yapay Zeka API Entegrasyonu (YENİ)
        t_ai = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(t_ai, text="🤖 Yapay Zeka API")
        self._build_ai_tab(t_ai)

        # Tab 7: Deneysel Özellikler (🧪 17)
        t_exp = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(t_exp, text="🧪 Deneysel (17)")
        self._build_experimental_tab(t_exp)

        # Tab 8: İsteğe Bağlı Özellikler (🧩 17)
        t_opt = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(t_opt, text="🧩 İsteğe Bağlı (17)")
        self._build_optional_tab(t_opt)

        # Tab 9: Sura Frost Görünüm & Cam Tasarım
        t_app = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(t_app, text="🎨 Görünüm & Tema")
        self._build_appearance_tab(t_app)

        try:
            self.nb.select(initial_tab)
        except Exception:
            pass

    def _build_appearance_tab(self, parent):
        box = tk.Frame(parent, bg=self.bg_card, highlightthickness=1, highlightbackground=self.border_col, padx=18, pady=16)
        box.pack(fill=tk.BOTH, expand=True, padx=4, pady=6)

        tk.Label(
            box, text="Sura Frost — Görünüm, Tema & Cam Ayarları",
            font=("Segoe UI", 11, "bold"), fg=self.accent_blue, bg=self.bg_card
        ).pack(anchor="w", pady=(0, 12))

        # Appearance Mode (kept in sync with general.theme)
        r1 = tk.Frame(box, bg=self.bg_card, pady=4)
        r1.pack(fill=tk.X)
        tk.Label(r1, text="Tema Modu:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        init_mode = settings_mgr.get("appearance", "mode", settings_mgr.get("general", "theme", "Sura Frost"))
        v_mode = tk.StringVar(value=init_mode)
        self.working_vars["appearance.mode"] = v_mode
        theme_vals = ["Sura Frost", "Light", "Dark", "System", "Custom", "Dark Studio", "Midnight Obsidian", "Classic Slate"]
        cb_app = ttk.Combobox(r1, textvariable=v_mode, state="readonly", width=22, values=theme_vals)
        cb_app.pack(side=tk.LEFT)
        cb_app.bind("<<ComboboxSelected>>", lambda _e: self._sync_theme_vars("appearance.mode"))

        # Accent Color
        r2 = tk.Frame(box, bg=self.bg_card, pady=6)
        r2.pack(fill=tk.X)
        tk.Label(r2, text="Vurgu Rengi (Accent):", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        v_acc = tk.StringVar(value=settings_mgr.get("appearance", "accent_color", "#64A8F4"))
        self.working_vars["appearance.accent_color"] = v_acc
        for hex_c in ("#64A8F4", "#4A90E2", "#9B7BFF", "#34C759", "#F59E0B"):
            tk.Radiobutton(
                r2, text="●", variable=v_acc, value=hex_c, indicatoron=False,
                bg=self.bg_main, fg=hex_c, selectcolor=hex_c, font=("Segoe UI", 11, "bold"),
                padx=8, pady=2, bd=0,
            ).pack(side=tk.LEFT, padx=3)

        # Scaling
        r3 = tk.Frame(box, bg=self.bg_card, pady=4)
        r3.pack(fill=tk.X)
        tk.Label(r3, text="Arayüz Ölçekleme:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        v_scale = tk.DoubleVar(value=float(settings_mgr.get("appearance", "ui_scale", 1.0)))
        self.working_vars["appearance.ui_scale"] = v_scale
        tk.Scale(r3, from_=0.9, to=1.25, resolution=0.05, orient=tk.HORIZONTAL, variable=v_scale, bg=self.bg_card, fg=self.fg_text, highlightthickness=0, length=220).pack(side=tk.LEFT)

        # Glass Transparency
        r4 = tk.Frame(box, bg=self.bg_card, pady=4)
        r4.pack(fill=tk.X)
        tk.Label(r4, text="Cam Şeffaflığı:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        v_glass = tk.DoubleVar(value=float(settings_mgr.get("appearance", "glass_transparency", 0.07)))
        self.working_vars["appearance.glass_transparency"] = v_glass
        tk.Scale(r4, from_=0.04, to=0.25, resolution=0.01, orient=tk.HORIZONTAL, variable=v_glass, bg=self.bg_card, fg=self.fg_text, highlightthickness=0, length=220).pack(side=tk.LEFT)

        # Micro-Animations
        v_anim = tk.BooleanVar(value=bool(settings_mgr.get("appearance", "animations_enabled", True)))
        self.working_vars["appearance.animations_enabled"] = v_anim
        tk.Checkbutton(
            box, text="Sura Frost Mikro Geçiş Animasyonları Etkin", variable=v_anim,
            bg=self.bg_card, fg=self.fg_text, selectcolor=self.bg_main,
            activebackground=self.bg_card, font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", pady=(8, 4))

        # --- CUSTOM TEMA & SMOOTHING STÜDYOSU ---
        tk.Frame(box, bg=self.border_col, height=1).pack(fill=tk.X, pady=(8, 8))
        tk.Label(
            box, text="✨ Custom Tema & Yumuşatma (Smoothing) Stüdyosu",
            font=("Segoe UI", 10, "bold"), fg=self.accent_blue, bg=self.bg_card
        ).pack(anchor="w", pady=(0, 6))

        # Custom Smoothing Slider (0.0 - 1.0)
        r_sm = tk.Frame(box, bg=self.bg_card, pady=3)
        r_sm.pack(fill=tk.X)
        tk.Label(r_sm, text="Tema Yumuşatma (Smoothing):", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        init_smooth = float(settings_mgr.get("appearance", "custom_smoothing", 0.65))
        v_smooth = tk.DoubleVar(value=init_smooth)
        self.working_vars["appearance.custom_smoothing"] = v_smooth
        lbl_smooth_val = tk.Label(r_sm, text=f"%{int(round(init_smooth * 100))}", font=("Segoe UI", 9, "bold"), fg=self.accent_blue, bg=self.bg_card, width=5)
        tk.Scale(
            r_sm, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL,
            variable=v_smooth, bg=self.bg_card, fg=self.fg_text, highlightthickness=0, length=190,
            command=lambda _v: self._refresh_custom_preview()
        ).pack(side=tk.LEFT)
        lbl_smooth_val.pack(side=tk.LEFT, padx=6)
        self._lbl_smooth_val = lbl_smooth_val

        # Crossfade Duration Slider (0 - 500 ms)
        r_ms = tk.Frame(box, bg=self.bg_card, pady=3)
        r_ms.pack(fill=tk.X)
        tk.Label(r_ms, text="Akıcı Geçiş Süresi (ms):", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        init_ms = int(settings_mgr.get("appearance", "smooth_transition_ms", 240))
        v_ms = tk.IntVar(value=init_ms)
        self.working_vars["appearance.smooth_transition_ms"] = v_ms
        tk.Scale(
            r_ms, from_=0, to=500, resolution=20, orient=tk.HORIZONTAL,
            variable=v_ms, bg=self.bg_card, fg=self.fg_text, highlightthickness=0, length=190
        ).pack(side=tk.LEFT)
        tk.Label(r_ms, text="ms (0 = anında)", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

        # Custom Presets
        r_pre = tk.Frame(box, bg=self.bg_card, pady=4)
        r_pre.pack(fill=tk.X)
        tk.Label(r_pre, text="Hazır Özel Şablonlar:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        for preset_name in CUSTOM_THEME_PRESETS:
            tk.Button(
                r_pre, text=preset_name, font=("Segoe UI", 8, "bold"),
                bg=self.bg_main, fg=self.fg_text, relief=tk.FLAT, padx=7, pady=2,
                cursor="hand2", command=lambda pn=preset_name: self._apply_custom_preset(pn)
            ).pack(side=tk.LEFT, padx=2)

        # Custom Color Pickers (2-column grid)
        saved_cc = settings_mgr.get("appearance", "custom_colors", {}) or {}
        default_cc = CUSTOM_THEME_PRESETS["Velvet Dusk"]["colors"]
        self.custom_color_vars: Dict[str, tk.StringVar] = {}
        self._custom_swatches: Dict[str, tk.Button] = {}
        color_labels = [
            ("bg_primary", "Ana Arka Plan"),
            ("bg_secondary", "Kart / Yüzey"),
            ("bg_sidebar", "Kenar Çubuğu"),
            ("bg_topbar", "Üst Çubuk"),
            ("code_bg", "Kod Editörü Zemin"),
            ("code_fg", "Kod Yazı Rengi"),
            ("text_primary", "Ana Metin Rengi"),
            ("accent_color", "Özel Vurgu Rengi"),
        ]
        grid_cc = tk.Frame(box, bg=self.bg_card, pady=4)
        grid_cc.pack(fill=tk.X)
        for idx, (ckey, clabel) in enumerate(color_labels):
            cell = tk.Frame(grid_cc, bg=self.bg_card, pady=2, padx=4)
            cell.grid(row=idx // 2, column=idx % 2, sticky="ew", padx=4)
            grid_cc.columnconfigure(idx % 2, weight=1)
            tk.Label(cell, text=f"{clabel}:", font=("Segoe UI", 8, "bold"), fg=self.fg_text, bg=self.bg_card, width=16, anchor="w").pack(side=tk.LEFT)
            cval = _normalize_hex(str(saved_cc.get(ckey, default_cc[ckey])), default_cc[ckey])
            cvar = tk.StringVar(value=cval)
            self.custom_color_vars[ckey] = cvar
            sw = tk.Button(
                cell, text="  ", width=3, bg=cval, relief=tk.SOLID, bd=1, cursor="hand2",
                command=lambda k=ckey: self._pick_custom_color(k)
            )
            sw.pack(side=tk.LEFT, padx=(2, 4))
            self._custom_swatches[ckey] = sw
            ent = tk.Entry(cell, textvariable=cvar, width=9, font=("Consolas", 9), bg=self.pal["bg_input"], fg=self.fg_text)
            ent.pack(side=tk.LEFT)
            ent.bind("<FocusOut>", lambda _e: self._refresh_custom_preview())
            ent.bind("<Return>", lambda _e: self._refresh_custom_preview())

        # Live Smoothed Preview Card
        prev_outer = tk.Frame(box, bg=self.border_col, padx=1, pady=1)
        prev_outer.pack(fill=tk.X, pady=(6, 0))
        self._preview_outer = prev_outer
        self._preview_topbar = tk.Frame(prev_outer, height=22, padx=8, pady=3)
        self._preview_topbar.pack(fill=tk.X)
        self._preview_top_lbl = tk.Label(self._preview_topbar, text="Custom Tema Ön İzleme — Yumuşatılmış Yüzey", font=("Segoe UI", 8, "bold"))
        self._preview_top_lbl.pack(side=tk.LEFT)
        self._preview_pill = tk.Label(self._preview_topbar, text="Custom Active", font=("Segoe UI", 8, "bold"), padx=8, pady=1)
        self._preview_pill.pack(side=tk.RIGHT)
        self._preview_body = tk.Frame(prev_outer, padx=6, pady=6)
        self._preview_body.pack(fill=tk.X)
        self._preview_side = tk.Frame(self._preview_body, width=80, height=34, padx=6, pady=4)
        self._preview_side.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 6))
        self._preview_side_lbl = tk.Label(self._preview_side, text="Dosyalar", font=("Segoe UI", 8))
        self._preview_side_lbl.pack(anchor="w")
        self._preview_code = tk.Frame(self._preview_body, padx=8, pady=4)
        self._preview_code.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._preview_code_lbl = tk.Label(self._preview_code, text='yazdir "Sura Custom Smooth"', font=("Consolas", 9, "bold"))
        self._preview_code_lbl.pack(anchor="w")
        self._refresh_custom_preview()

    # ==========================================================================
    # TAB 1: GENEL AYARLAR
    # ==========================================================================
    def _build_general_tab(self, parent):
        box = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=18, pady=16)
        box.pack(fill=tk.BOTH, expand=True, padx=4, pady=6)

        tk.Label(
            box, text="Editör ve Çalışma Alanı Tercihleri",
            font=("Segoe UI", 11, "bold"), fg=self.accent_blue, bg=self.bg_card
        ).pack(anchor="w", pady=(0, 10))

        # 1. Theme (kept in sync with appearance.mode)
        r1 = tk.Frame(box, bg=self.bg_card, pady=4)
        r1.pack(fill=tk.X)
        tk.Label(r1, text="Arayüz Teması:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        init_gen = settings_mgr.get("appearance", "mode", settings_mgr.get("general", "theme", "Sura Frost"))
        var_theme = tk.StringVar(value=init_gen)
        self.working_vars["general.theme"] = var_theme
        theme_vals = ["Sura Frost", "Light", "Dark", "System", "Custom", "Dark Studio", "Midnight Obsidian", "Classic Slate"]
        cb_theme = ttk.Combobox(r1, textvariable=var_theme, values=theme_vals, state="readonly", width=24)
        cb_theme.pack(side=tk.LEFT)
        cb_theme.bind("<<ComboboxSelected>>", lambda _e: self._sync_theme_vars("general.theme"))

        # 2. Font Size
        r2 = tk.Frame(box, bg=self.bg_card, pady=4)
        r2.pack(fill=tk.X)
        tk.Label(r2, text="Kod Yazı Boyutu:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_fsize = tk.IntVar(value=settings_mgr.get("general", "editor_font_size", 12))
        self.working_vars["general.editor_font_size"] = var_fsize
        sp_fsize = tk.Spinbox(r2, from_=9, to=24, textvariable=var_fsize, width=6, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9))
        sp_fsize.pack(side=tk.LEFT)
        tk.Label(r2, text=" pt (Önerilen: 12)", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

        # 3. Assets Panel Dock Position
        r_dock = tk.Frame(box, bg=self.bg_card, pady=4)
        r_dock.pack(fill=tk.X)
        tk.Label(r_dock, text="Varlık Paneli Konumu (Dock):", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_dock = tk.StringVar(value=settings_mgr.get("general", "assets_panel_dock", "right"))
        self.working_vars["general.assets_panel_dock"] = var_dock
        cb_dock = ttk.Combobox(r_dock, textvariable=var_dock, values=["right", "left", "floating"], state="readonly", width=24)
        cb_dock.pack(side=tk.LEFT)
        tk.Label(r_dock, text=" (right=Sağ, left=Sol, floating=Ayrı Pencere)", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

        # 4. Auto-Save — Açma/Kapama + Süre Seçenekleri
        # Separator
        tk.Frame(box, bg=self.border_col, height=1).pack(fill=tk.X, pady=(8, 4))
        tk.Label(
            box, text="💾  Otomatik Kaydetme (Auto-Save)",
            font=("Segoe UI", 10, "bold"), fg=self.accent_blue, bg=self.bg_card
        ).pack(anchor="w", pady=(0, 6))

        # Açma/Kapama
        r_as_en = tk.Frame(box, bg=self.bg_card, pady=2)
        r_as_en.pack(fill=tk.X)
        current_interval = settings_mgr.get("general", "auto_save_interval_sec", 60)
        try:
            current_interval = int(current_interval)
        except (ValueError, TypeError):
            current_interval = 60

        var_autosave_enabled = tk.BooleanVar(value=(current_interval > 0))
        self.working_vars["general._autosave_enabled_ui"] = var_autosave_enabled

        def _on_autosave_toggle(*_):
            """Aktif/pasif geçişinde süre spinbox'ını ve etiketini güncelle."""
            if var_autosave_enabled.get():
                sp_asave.config(state="normal")
                cb_asave_preset.config(state="readonly")
                lbl_as_state.config(text="Aktif ✅", fg="#28a745")
                # Spinbox'ı son seçili değere veya varsayılana döndür
                if var_autosave_sec.get() == 0:
                    var_autosave_sec.set(60)
            else:
                sp_asave.config(state="disabled")
                cb_asave_preset.config(state="disabled")
                lbl_as_state.config(text="Devre Dışı ❌", fg="#e74c3c")
                var_autosave_sec.set(0)

        chk_autosave = tk.Checkbutton(
            r_as_en,
            text="Editörde otomatik kaydetmeyi etkinleştir",
            variable=var_autosave_enabled,
            command=_on_autosave_toggle,
            bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        )
        chk_autosave.pack(side=tk.LEFT)
        lbl_as_state = tk.Label(
            r_as_en,
            text="Aktif ✅" if current_interval > 0 else "Devre Dışı ❌",
            font=("Segoe UI", 9, "bold"),
            fg="#28a745" if current_interval > 0 else "#e74c3c",
            bg=self.bg_card
        )
        lbl_as_state.pack(side=tk.LEFT, padx=12)

        # Süre — Hızlı Önayarlar (Combobox)
        r_as_pre = tk.Frame(box, bg=self.bg_card, pady=4)
        r_as_pre.pack(fill=tk.X)
        tk.Label(
            r_as_pre, text="Kaydetme Aralığı (Önayar):",
            font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w"
        ).pack(side=tk.LEFT)

        AUTOSAVE_PRESETS = {
            "30 saniye":    30,
            "1 dakika":     60,
            "2 dakika":     120,
            "3 dakika":     180,
            "5 dakika":     300,
            "10 dakika":    600,
            "Özel...":     -1,
        }

        def _interval_to_preset_label(secs: int) -> str:
            for label, v in AUTOSAVE_PRESETS.items():
                if v == secs:
                    return label
            return "Özel..."

        init_preset = _interval_to_preset_label(current_interval if current_interval > 0 else 60)
        var_preset = tk.StringVar(value=init_preset)

        def _on_preset_selected(*_):
            chosen = var_preset.get()
            v = AUTOSAVE_PRESETS.get(chosen, -1)
            if v > 0:
                var_autosave_sec.set(v)
                sp_asave.config(state="normal")

        cb_asave_preset = ttk.Combobox(
            r_as_pre,
            textvariable=var_preset,
            values=list(AUTOSAVE_PRESETS.keys()),
            state="readonly" if current_interval > 0 else "disabled",
            width=16
        )
        cb_asave_preset.pack(side=tk.LEFT)
        cb_asave_preset.bind("<<ComboboxSelected>>", _on_preset_selected)

        # Süre — Elle Giriş (Spinbox)
        r_as_sp = tk.Frame(box, bg=self.bg_card, pady=2)
        r_as_sp.pack(fill=tk.X)
        tk.Label(
            r_as_sp, text="Özel Süre (saniye):",
            font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w"
        ).pack(side=tk.LEFT)
        var_autosave_sec = tk.IntVar(value=current_interval if current_interval > 0 else 60)

        def _on_spinbox_change(*_):
            """Manuel değiştirme → önayarı 'Özel...' yap."""
            try:
                v = var_autosave_sec.get()
                preset_lbl = _interval_to_preset_label(v)
                var_preset.set(preset_lbl)
            except Exception:
                pass

        sp_asave = tk.Spinbox(
            r_as_sp, from_=5, to=3600, increment=15,
            textvariable=var_autosave_sec,
            width=7, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9),
            state="normal" if current_interval > 0 else "disabled",
            command=_on_spinbox_change
        )
        sp_asave.pack(side=tk.LEFT)
        tk.Label(
            r_as_sp,
            text="  saniye  (5–3600, önerilen: 60)",
            font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card
        ).pack(side=tk.LEFT, padx=4)

        # Gerçek kaydedilecek değer: enabled=False → 0, enabled=True → spinbox
        def _autosave_effective_val():
            if not var_autosave_enabled.get():
                return 0
            try:
                return max(5, int(var_autosave_sec.get()))
            except Exception:
                return 60

        # working_vars'a lambda ile kaydet: save sırasında çağrılır
        class _AutoSaveVar:
            """Pseudo-variable: get() döndürür etkin aralığı (0=disabled)."""
            def get(self_inner):
                return _autosave_effective_val()

        self.working_vars["general.auto_save_interval_sec"] = _AutoSaveVar()

        tk.Frame(box, bg=self.border_col, height=1).pack(fill=tk.X, pady=(8, 4))

        # 5. Console Max Lines
        r_con = tk.Frame(box, bg=self.bg_card, pady=4)
        r_con.pack(fill=tk.X)
        tk.Label(r_con, text="Konsol Arabelleği Limiti:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_con = tk.IntVar(value=settings_mgr.get("general", "console_max_lines", 500))
        self.working_vars["general.console_max_lines"] = var_con
        sp_con = tk.Spinbox(r_con, from_=100, to=2000, increment=100, textvariable=var_con, width=6, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9))
        sp_con.pack(side=tk.LEFT)
        tk.Label(r_con, text=" satır", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

        # 6. Startup Mode
        r4 = tk.Frame(box, bg=self.bg_card, pady=4)
        r4.pack(fill=tk.X)
        tk.Label(r4, text="Varsayılan Başlangıç:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_start = tk.StringVar(value=settings_mgr.get("general", "start_screen", "editor"))
        self.working_vars["general.start_screen"] = var_start
        cb_start = ttk.Combobox(r4, textvariable=var_start, values=["editor", "projects", "suragl"], state="readonly", width=24)
        cb_start.pack(side=tk.LEFT)

        # Toggles frame
        tog_f = tk.Frame(box, bg=self.bg_card, pady=6)
        tog_f.pack(fill=tk.X)

        var_splash = tk.BooleanVar(value=settings_mgr.get("general", "show_splash_on_startup", True))
        self.working_vars["general.show_splash_on_startup"] = var_splash
        tk.Checkbutton(
            tog_f, text="Proje oluştururken veya açarken bekleme ekranını (Splash Screen) göster",
            variable=var_splash, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=2)

        var_ln = tk.BooleanVar(value=settings_mgr.get("general", "editor_line_numbers", True))
        self.working_vars["general.editor_line_numbers"] = var_ln
        tk.Checkbutton(
            tog_f, text="Editör satır numaralarını sol kenarda göster",
            variable=var_ln, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=2)

        var_hl = tk.BooleanVar(value=settings_mgr.get("general", "editor_highlight_active_line", True))
        self.working_vars["general.editor_highlight_active_line"] = var_hl
        tk.Checkbutton(
            tog_f, text="Aktif imleç satırını hafif arka planla vurgula",
            variable=var_hl, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=2)

    # ==========================================================================
    # TAB 2: MOTOR & GRAFİK (3D SuraGL)
    # ==========================================================================
    def _build_graphics_tab(self, parent):
        box = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=18, pady=16)
        box.pack(fill=tk.BOTH, expand=True, padx=4, pady=6)

        tk.Label(
            box, text="3D SuraGL Donanım Hızlandırma & G-Buffer Pipeline",
            font=("Segoe UI", 11, "bold"), fg=self.accent_blue, bg=self.bg_card
        ).pack(anchor="w", pady=(0, 8))

        # Target FPS
        r_fps = tk.Frame(box, bg=self.bg_card, pady=3)
        r_fps.pack(fill=tk.X)
        tk.Label(r_fps, text="Hedef FPS Limiti:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_fps = tk.IntVar(value=settings_mgr.get("graphics", "target_fps", 60))
        self.working_vars["graphics.target_fps"] = var_fps
        cb_fps = ttk.Combobox(r_fps, textvariable=var_fps, values=[30, 60, 120, 144, 240, 0], width=10, state="readonly")
        cb_fps.pack(side=tk.LEFT)
        tk.Label(r_fps, text=" (0 = Sınırsız Donanım Maksimumu)", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

        # MSAA
        r_msaa = tk.Frame(box, bg=self.bg_card, pady=3)
        r_msaa.pack(fill=tk.X)
        tk.Label(r_msaa, text="MSAA Kenar Yumuşatma:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_msaa = tk.IntVar(value=settings_mgr.get("graphics", "msaa_samples", 4))
        self.working_vars["graphics.msaa_samples"] = var_msaa
        cb_msaa = ttk.Combobox(r_msaa, textvariable=var_msaa, values=[0, 2, 4, 8], width=10, state="readonly")
        cb_msaa.pack(side=tk.LEFT)
        tk.Label(r_msaa, text=" Samples (Önerilen: 4x)", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

        # Default LUT
        r_lut = tk.Frame(box, bg=self.bg_card, pady=3)
        r_lut.pack(fill=tk.X)
        tk.Label(r_lut, text="Varsayılan Renk LUT Profili:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_lut = tk.StringVar(value=settings_mgr.get("graphics", "default_lut", "dungeon_amber"))
        self.working_vars["graphics.default_lut"] = var_lut
        cb_lut = ttk.Combobox(r_lut, textvariable=var_lut, values=["natural", "dungeon_amber", "cyberpunk", "noir", "warm_sunset"], width=20, state="readonly")
        cb_lut.pack(side=tk.LEFT)

        # HDR Tone Mapping
        r_hdr = tk.Frame(box, bg=self.bg_card, pady=3)
        r_hdr.pack(fill=tk.X)
        tk.Label(r_hdr, text="HDR Ton Eşleme (Tone Mapping):", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_hdr = tk.StringVar(value=settings_mgr.get("graphics", "hdr_tone_mapping", "ACES Filmic"))
        self.working_vars["graphics.hdr_tone_mapping"] = var_hdr
        cb_hdr = ttk.Combobox(r_hdr, textvariable=var_hdr, values=["ACES Filmic", "Reinhard", "Neutral"], width=20, state="readonly")
        cb_hdr.pack(side=tk.LEFT)

        # Shadow Quality & FOV
        r_sh = tk.Frame(box, bg=self.bg_card, pady=3)
        r_sh.pack(fill=tk.X)
        tk.Label(r_sh, text="Gölge Kalitesi & Haritası:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_sh = tk.StringVar(value=settings_mgr.get("graphics", "shadow_quality", "High"))
        self.working_vars["graphics.shadow_quality"] = var_sh
        cb_sh = ttk.Combobox(r_sh, textvariable=var_sh, values=["Low", "Medium", "High", "Ultra"], width=10, state="readonly")
        cb_sh.pack(side=tk.LEFT)

        tk.Label(r_sh, text=" Kamera FOV: ", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT, padx=(12, 0))
        var_fov = tk.IntVar(value=settings_mgr.get("graphics", "fov", 75))
        self.working_vars["graphics.fov"] = var_fov
        sp_fov = tk.Spinbox(r_sh, from_=50, to=120, textvariable=var_fov, width=5, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9))
        sp_fov.pack(side=tk.LEFT)
        tk.Label(r_sh, text="°", font=("Segoe UI", 9), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT)

        # Post-processing Toggles
        tk.Label(box, text="Sinematik Post-Processing Hattı:", font=("Segoe UI", 9, "bold"), fg=self.accent_blue, bg=self.bg_card).pack(anchor="w", pady=(10, 3))

        tog_frame = tk.Frame(box, bg=self.bg_card)
        tog_frame.pack(fill=tk.X)

        for key, text_label in [
            ("ssao_enabled", "SSAO (Screen-Space Ambient Occlusion / Gerçek Zamanlı Ortam Kapanması)"),
            ("bloom_enabled", "Multi-pass HDR Bloom (Göz Alıcı Dinamik Işıma)"),
            ("god_rays_enabled", "Volumetric God Rays (Hacimsel Işık Huzmeleri)"),
            ("vsync", "Dikey Eşitleme (V-Sync / Ekran Yırtılmasını Önle)")
        ]:
            v = tk.BooleanVar(value=settings_mgr.get("graphics", key, True))
            self.working_vars[f"graphics.{key}"] = v
            chk = tk.Checkbutton(
                tog_frame, text=text_label, variable=v, bg=self.bg_card, fg=self.fg_text,
                selectcolor=self.pal["bg_input"], activebackground=self.bg_card, font=("Segoe UI", 9)
            )
            chk.pack(anchor="w", pady=2)

    # ==========================================================================
    # TAB 3: SES & AMBİYANS
    # ==========================================================================
    def _build_audio_tab(self, parent):
        box = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=18, pady=16)
        box.pack(fill=tk.BOTH, expand=True, padx=4, pady=6)

        tk.Label(
            box, text="Ses ve Akustik Mikser Hattı",
            font=("Segoe UI", 11, "bold"), fg=self.accent_blue, bg=self.bg_card
        ).pack(anchor="w", pady=(0, 10))

        sliders = [
            ("master_volume", "Ana Ses Seviyesi (Master):", 85),
            ("sfx_volume", "Ses Efektleri (SFX):", 90),
            ("music_volume", "Arka Plan Müziği (BGM):", 75),
        ]
        for key, label_t, def_val in sliders:
            row = tk.Frame(box, bg=self.bg_card, pady=5)
            row.pack(fill=tk.X)
            tk.Label(row, text=label_t, font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
            val = settings_mgr.get("audio", key, def_val)
            v_var = tk.IntVar(value=val)
            self.working_vars[f"audio.{key}"] = v_var

            lbl_perc = tk.Label(row, text=f"%{val}", font=("Consolas", 9, "bold"), fg=self.accent_blue, bg=self.bg_card, width=5)

            def _make_cmd(l_p=lbl_perc):
                return lambda v: l_p.config(text=f"%{int(float(v))}")

            sc = tk.Scale(
                row, from_=0, to=100, orient=tk.HORIZONTAL, variable=v_var,
                bg=self.bg_card, fg=self.fg_text, highlightthickness=0, length=240,
                command=_make_cmd()
            )
            sc.pack(side=tk.LEFT, padx=6)
            lbl_perc.pack(side=tk.LEFT)

        # Sample Rate
        r_sr = tk.Frame(box, bg=self.bg_card, pady=6)
        r_sr.pack(fill=tk.X)
        tk.Label(r_sr, text="Örnekleme Frekansı:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=26, anchor="w").pack(side=tk.LEFT)
        var_sr = tk.IntVar(value=settings_mgr.get("audio", "audio_sample_rate", 44100))
        self.working_vars["audio.audio_sample_rate"] = var_sr
        cb_sr = ttk.Combobox(r_sr, textvariable=var_sr, values=[22050, 44100, 48000], width=12, state="readonly")
        cb_sr.pack(side=tk.LEFT)
        tk.Label(r_sr, text=" Hz (Önerilen: 44100 Hz Hi-Fi)", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

        # Spatial & Ambience
        r_spat = tk.Frame(box, bg=self.bg_card, pady=8)
        r_spat.pack(fill=tk.X)
        v_spat = tk.BooleanVar(value=settings_mgr.get("audio", "spatial_audio_3d", True))
        self.working_vars["audio.spatial_audio_3d"] = v_spat
        tk.Checkbutton(
            r_spat, text="3D Uzamsal Ses & Mesafe Zayıflaması (Distance Attenuation)",
            variable=v_spat, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w")

        v_birds = tk.BooleanVar(value=settings_mgr.get("audio", "birds_ambience_default", True))
        self.working_vars["audio.birds_ambience_default"] = v_birds
        tk.Checkbutton(
            r_spat, text="Doğal Orman Kuş Sesleri Ambiyansını Otomatik Aç",
            variable=v_birds, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(4, 0))

    # ==========================================================================
    # TAB 4: MOBİL & ANDROID APK (📱)
    # ==========================================================================
    def _build_mobile_tab(self, parent):
        box = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=18, pady=16)
        box.pack(fill=tk.BOTH, expand=True, padx=4, pady=6)

        tk.Label(
            box, text="Mobil & Android APK Paketleme ve Dokunmatik Ayarları",
            font=("Segoe UI", 11, "bold"), fg=self.accent_orange, bg=self.bg_card
        ).pack(anchor="w", pady=(0, 10))

        # Default Orientation
        r_ori = tk.Frame(box, bg=self.bg_card, pady=4)
        r_ori.pack(fill=tk.X)
        tk.Label(r_ori, text="Varsayılan Ekran Yönü:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=28, anchor="w").pack(side=tk.LEFT)
        var_ori = tk.StringVar(value=settings_mgr.get("mobile", "default_orientation", "landscape"))
        self.working_vars["mobile.default_orientation"] = var_ori
        cb_ori = ttk.Combobox(r_ori, textvariable=var_ori, values=["landscape", "portrait", "sensor"], state="readonly", width=18)
        cb_ori.pack(side=tk.LEFT)
        tk.Label(r_ori, text=" (landscape = Yatay Oyun Modu)", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

        # Virtual Controls
        r_ctrl = tk.Frame(box, bg=self.bg_card, pady=4)
        r_ctrl.pack(fill=tk.X)
        var_vtc = tk.BooleanVar(value=settings_mgr.get("mobile", "virtual_touch_controls", True))
        self.working_vars["mobile.virtual_touch_controls"] = var_vtc
        tk.Checkbutton(
            r_ctrl, text="Sanal Dokunmatik D-Pad ve Aksiyon Tuşlarını Otomatik Ekle",
            variable=var_vtc, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        # Opacity
        r_opac = tk.Frame(box, bg=self.bg_card, pady=4)
        r_opac.pack(fill=tk.X)
        tk.Label(r_opac, text="Dokunmatik Tuş Şeffaflığı:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=28, anchor="w").pack(side=tk.LEFT)
        cur_op = settings_mgr.get("mobile", "touch_controls_opacity", 0.70)
        var_op = tk.DoubleVar(value=cur_op)
        self.working_vars["mobile.touch_controls_opacity"] = var_op
        lbl_op_val = tk.Label(r_opac, text=f"%{int(cur_op * 100)}", font=("Consolas", 9, "bold"), fg=self.accent_blue, bg=self.bg_card, width=5)
        sc_op = tk.Scale(
            r_opac, from_=0.10, to=1.00, resolution=0.05, orient=tk.HORIZONTAL, variable=var_op,
            bg=self.bg_card, fg=self.fg_text, highlightthickness=0, length=200,
            command=lambda v: lbl_op_val.config(text=f"%{int(float(v) * 100)}")
        )
        sc_op.pack(side=tk.LEFT, padx=6)
        lbl_op_val.pack(side=tk.LEFT)

        # Haptic Feedback
        r_hapt = tk.Frame(box, bg=self.bg_card, pady=4)
        r_hapt.pack(fill=tk.X)
        var_hap = tk.BooleanVar(value=settings_mgr.get("mobile", "haptic_feedback_enabled", True))
        self.working_vars["mobile.haptic_feedback_enabled"] = var_hap
        tk.Checkbutton(
            r_hapt, text="Dokunsal Titreşim Geri Bildirimi (Haptic Motor)",
            variable=var_hap, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(side=tk.LEFT)

        tk.Label(r_hapt, text=" Titreşim: ", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=(12, 0))
        var_hms = tk.IntVar(value=settings_mgr.get("mobile", "haptic_duration_ms", 35))
        self.working_vars["mobile.haptic_duration_ms"] = var_hms
        sp_hms = tk.Spinbox(r_hapt, from_=10, to=100, increment=5, textvariable=var_hms, width=5, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9))
        sp_hms.pack(side=tk.LEFT)
        tk.Label(r_hapt, text=" ms", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT)

        # APK Fullscreen
        r_full = tk.Frame(box, bg=self.bg_card, pady=4)
        r_full.pack(fill=tk.X)
        var_full = tk.BooleanVar(value=settings_mgr.get("mobile", "apk_fullscreen_mode", True))
        self.working_vars["mobile.apk_fullscreen_mode"] = var_full
        tk.Checkbutton(
            r_full, text="Tam Ekran Sürükleyici Mod (Android Status & Nav Bar Gizleme)",
            variable=var_full, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w")

        # Compression
        r_comp = tk.Frame(box, bg=self.bg_card, pady=4)
        r_comp.pack(fill=tk.X)
        tk.Label(r_comp, text="APK Arşiv Sıkıştırma Seviyesi:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=28, anchor="w").pack(side=tk.LEFT)
        var_comp = tk.StringVar(value=settings_mgr.get("mobile", "apk_compression", "Deflate Ultra"))
        self.working_vars["mobile.apk_compression"] = var_comp
        cb_comp = ttk.Combobox(r_comp, textvariable=var_comp, values=["Deflate Ultra", "Standard", "Store"], state="readonly", width=18)
        cb_comp.pack(side=tk.LEFT)
        tk.Label(r_comp, text=" (Ultra = En Düşük APK Dosya Boyutu)", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

    # ==========================================================================
    # TAB 5: GÜVENLİK & SANDBOX (🛡️)
    # ==========================================================================
    def _build_security_tab(self, parent):
        box = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=18, pady=16)
        box.pack(fill=tk.BOTH, expand=True, padx=4, pady=6)

        tk.Label(
            box, text="Güvenlik, DRM V2 ve Sandbox Koruma Hattı",
            font=("Segoe UI", 11, "bold"), fg=self.accent_blue, bg=self.bg_card
        ).pack(anchor="w", pady=(0, 10))

        # Shadow Memory
        r_sm = tk.Frame(box, bg=self.bg_card, pady=4)
        r_sm.pack(fill=tk.X)
        var_sm = tk.BooleanVar(value=settings_mgr.get("security", "shadow_memory_active_checks", True))
        self.working_vars["security.shadow_memory_active_checks"] = var_sm
        tk.Checkbutton(
            r_sm, text="Shadow Memory Dinamik Bütünlük & Hata Yakalama Koruması",
            variable=var_sm, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        # Anti Tampering
        r_at = tk.Frame(box, bg=self.bg_card, pady=4)
        r_at.pack(fill=tk.X)
        var_at = tk.BooleanVar(value=settings_mgr.get("security", "prevent_memory_tampering", True))
        self.working_vars["security.prevent_memory_tampering"] = var_at
        tk.Checkbutton(
            r_at, text="Bellek Manipülasyon ve Cheat Engelleme (Değişken Bütünlük İmzası)",
            variable=var_at, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w")

        # Sandbox Strict Mode
        r_sb = tk.Frame(box, bg=self.bg_card, pady=4)
        r_sb.pack(fill=tk.X)
        var_sb = tk.BooleanVar(value=settings_mgr.get("security", "sandbox_strict_mode", True))
        self.working_vars["security.sandbox_strict_mode"] = var_sb
        tk.Checkbutton(
            r_sb, text="Sandbox Strict Mode (Sistem ve Yetkisiz Dosya Çağrılarını Engelle)",
            variable=var_sb, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w")

        # Rollback Buffer Frames
        r_rb = tk.Frame(box, bg=self.bg_card, pady=6)
        r_rb.pack(fill=tk.X)
        tk.Label(r_rb, text="Rollback Arabelleği Çerçeve Sayısı:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=28, anchor="w").pack(side=tk.LEFT)
        var_rb = tk.IntVar(value=settings_mgr.get("security", "memory_rollback_buffer_frames", 60))
        self.working_vars["security.memory_rollback_buffer_frames"] = var_rb
        sp_rb = tk.Spinbox(r_rb, from_=10, to=240, increment=10, textvariable=var_rb, width=6, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9))
        sp_rb.pack(side=tk.LEFT)
        tk.Label(r_rb, text=" kare (60 kare = 1 saniyelik anlık geri sarma)", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=6)

        # DRM Seal on export
        r_drm = tk.Frame(box, bg=self.bg_card, pady=4)
        r_drm.pack(fill=tk.X)
        var_drm = tk.BooleanVar(value=settings_mgr.get("security", "auto_seal_drm_on_export", False))
        self.working_vars["security.auto_seal_drm_on_export"] = var_drm
        tk.Checkbutton(
            r_drm, text="EXE veya APK Dışa Aktarımında DRM V2 Kriptografik Mühürlemeyi Aç",
            variable=var_drm, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w")

    # ==========================================================================
    # TAB 6: 🤖 YAPAY ZEKA API ENTEGRASYONu
    # ==========================================================================
    def _build_ai_tab(self, parent):
        # Üst bilgi bandı
        info_box = tk.Frame(parent, bg="#0d1b2a", bd=1, relief=tk.SOLID, padx=14, pady=10)
        info_box.pack(fill=tk.X, padx=4, pady=(4, 2))
        tk.Label(
            info_box,
            text="🤖  Yapay Zeka API Entegrasyonu",
            font=("Segoe UI", 11, "bold"), fg="#56cfe1", bg="#0d1b2a"
        ).pack(anchor="w")
        tk.Label(
            info_box,
            text=(
                "Oyunlarınızdaki NPC ve düşmanlara gerçek yapay zeka zekası ekleyin.\n"
                "API anahtarınızı girerek .ai.npc.say / .ai.enemy.decide komutlarını kullanabilirsiniz.\n"
                "Her sağlayıcının API anahtarı geçerlidir — OpenAI, Anthropic, Google Gemini veya özel endpoint."
            ),
            font=("Segoe UI", 8), fg="#8ecae6", bg="#0d1b2a", justify=tk.LEFT
        ).pack(anchor="w", pady=(4, 0))

        # Kaydırılabilir içerik alanı
        canvas = tk.Canvas(parent, bg=self.bg_main, bd=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        inner = tk.Frame(canvas, bg=self.bg_card, padx=18, pady=14)
        canvas_win = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_resize(e):
            canvas.itemconfig(canvas_win, width=e.width)
        canvas.bind("<Configure>", _on_resize)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        self._bind_canvas_mousewheel(canvas, inner, parent)

        def _row(label_text, pady=4):
            r = tk.Frame(inner, bg=self.bg_card, pady=pady)
            r.pack(fill=tk.X)
            tk.Label(r, text=label_text, font=("Segoe UI", 9, "bold"),
                     fg=self.fg_text, bg=self.bg_card, width=28, anchor="w").pack(side=tk.LEFT)
            return r

        # ── 1. Etkinleştir / Devre Dışı Bırak ──────────────────────────────
        tk.Label(inner, text="Temel Ayarlar",
                 font=("Segoe UI", 10, "bold"), fg=self.accent_blue, bg=self.bg_card
                 ).pack(anchor="w", pady=(0, 6))

        r_en = tk.Frame(inner, bg=self.bg_card, pady=4)
        r_en.pack(fill=tk.X)
        var_ai_enabled = tk.BooleanVar(value=settings_mgr.get("ai", "ai_enabled", False))
        self.working_vars["ai.ai_enabled"] = var_ai_enabled
        tk.Checkbutton(
            r_en, text="Yapay Zeka API entegrasyonunu etkinleştir",
            variable=var_ai_enabled,
            bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(side=tk.LEFT)
        lbl_ai_badge = tk.Label(
            r_en,
            text="AKTİF ✅" if settings_mgr.get("ai", "ai_enabled", False) else "PASİF",
            font=("Segoe UI", 8, "bold"),
            fg="#28a745" if settings_mgr.get("ai", "ai_enabled", False) else "#6c757d",
            bg=self.bg_card
        )
        lbl_ai_badge.pack(side=tk.LEFT, padx=10)

        # ── 2. Sağlayıcı Seçimi ─────────────────────────────────────────────
        r_prov = _row("Sağlayıcı (Provider):")
        PROVIDERS = {
            "OpenAI (GPT-4o, GPT-3.5...)":                           "openai",
            "Anthropic (Claude 3.5, Haiku...)":                      "anthropic",
            "Google Gemini (1.5 Flash, Pro...)":                     "google",
            "EVREN SAYZEK (Türkiye Yerli AI, e-Devlet)":             "evren",
            "Özel / Yerel (Ollama, LM Studio...)":                   "custom",
        }
        _prov_inv = {v: k for k, v in PROVIDERS.items()}
        current_prov_id = settings_mgr.get("ai", "ai_provider", "openai")
        current_prov_label = _prov_inv.get(current_prov_id, list(PROVIDERS.keys())[0])
        var_provider_label = tk.StringVar(value=current_prov_label)
        # Gerçek kaydedilen değer (provider id)
        var_provider_id = tk.StringVar(value=current_prov_id)

        MODEL_SUGGESTIONS = {
            "openai":    ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
            "anthropic": ["claude-3-5-sonnet-20241022", "claude-3-haiku-20240307", "claude-3-opus-20240229"],
            "google":    ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-1.0-pro"],
            "evren":     ["gemma-4-31b", "deepseek-v4.1-flash", "glm-5.3", "qwen3.8-flash-next",
                          "mimo-v2.6-pro", "deepseek-ocr-2", "qwen3-vl-30b"],
            "custom":    ["local-model", "llama3", "mistral", "phi3"],
        }

        def _on_provider_selected(*_):
            lbl = var_provider_label.get()
            pid = PROVIDERS.get(lbl, "openai")
            var_provider_id.set(pid)
            # Model önerilerini güncelle — sağlayıcıya göre ilk öneriyi varsayılan yap
            suggestions = MODEL_SUGGESTIONS.get(pid, [])
            cb_model["values"] = suggestions
            if suggestions:
                if var_model.get() not in suggestions:
                    var_model.set(suggestions[0])
            # Custom veya EVREN endpoint göster/gizle ve default URL ata
            if pid == "evren":
                r_custom.pack(fill=tk.X, after=r_model)
                var_base_url.set("https://evren-llmapi.ssyz.org.tr/v1")
            elif pid == "custom":
                r_custom.pack(fill=tk.X, after=r_model)
                if not var_base_url.get() or "evren" in var_base_url.get():
                    var_base_url.set("http://localhost:11434/v1")
            else:
                r_custom.pack_forget()
                var_base_url.set("")

        cb_prov = ttk.Combobox(
            r_prov, textvariable=var_provider_label,
            values=list(PROVIDERS.keys()), state="readonly", width=36
        )
        cb_prov.pack(side=tk.LEFT)
        cb_prov.bind("<<ComboboxSelected>>", _on_provider_selected)

        # working_vars için özel bir proxy
        class _ProviderVar:
            def get(self_i):
                return var_provider_id.get()
        self.working_vars["ai.ai_provider"] = _ProviderVar()

        # ── 3. API Anahtarı ──────────────────────────────────────────────────
        r_key = _row("API Anahtarı:")
        var_api_key = tk.StringVar(value=settings_mgr.get("ai", "ai_api_key", ""))
        self.working_vars["ai.ai_api_key"] = var_api_key
        ent_key = tk.Entry(
            r_key, textvariable=var_api_key,
            show="●", width=38,
            bg=self.pal["bg_input"], fg=self.fg_text, insertbackground=self.fg_text,
            font=("Consolas", 9), relief=tk.FLAT, bd=4
        )
        ent_key.pack(side=tk.LEFT)
        # Göster/Gizle butonu
        _show_key = [False]
        def _toggle_key_visibility():
            _show_key[0] = not _show_key[0]
            ent_key.config(show="" if _show_key[0] else "●")
            btn_show_key.config(text="🙈 Gizle" if _show_key[0] else "👁 Göster")
        btn_show_key = tk.Button(
            r_key, text="👁 Göster", bg=self.pal["bg_input"], fg=self.fg_text,
            font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2,
            command=_toggle_key_visibility
        )
        btn_show_key.pack(side=tk.LEFT, padx=(6, 0))

        # ── 4. Model ─────────────────────────────────────────────────────────
        r_model = _row("Model:")
        var_model = tk.StringVar(value=settings_mgr.get("ai", "ai_model", "gpt-4o-mini"))
        self.working_vars["ai.ai_model"] = var_model
        cb_model = ttk.Combobox(
            r_model, textvariable=var_model,
            values=MODEL_SUGGESTIONS.get(current_prov_id, []),
            width=30
        )
        cb_model.pack(side=tk.LEFT)
        tk.Label(r_model, text="  (Elle yazabilirsiniz)", font=("Segoe UI", 8),
                 fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT)

        # ── 5. Özel Endpoint (Custom) ────────────────────────────────────────
        r_custom = tk.Frame(inner, bg=self.bg_card, pady=4)
        tk.Label(r_custom, text="Özel Base URL:", font=("Segoe UI", 9, "bold"),
                 fg=self.fg_text, bg=self.bg_card, width=28, anchor="w").pack(side=tk.LEFT)
        var_base_url = tk.StringVar(value=settings_mgr.get("ai", "ai_base_url", ""))
        self.working_vars["ai.ai_base_url"] = var_base_url
        tk.Entry(
            r_custom, textvariable=var_base_url, width=40,
            bg=self.pal["bg_input"], fg=self.fg_text, insertbackground=self.fg_text,
            font=("Consolas", 9), relief=tk.FLAT, bd=4
        ).pack(side=tk.LEFT)
        tk.Label(r_custom, text="  Örn: http://localhost:11434/v1",
                 font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT, padx=4)
        if current_prov_id in ("custom", "evren"):
            r_custom.pack(fill=tk.X)

        # ── 6. Gelişmiş Parametreler ─────────────────────────────────────────
        tk.Frame(inner, bg=self.border_col, height=1).pack(fill=tk.X, pady=10)
        tk.Label(inner, text="Gelişmiş Parametreler",
                 font=("Segoe UI", 10, "bold"), fg=self.accent_blue, bg=self.bg_card
                 ).pack(anchor="w", pady=(0, 6))

        r_tok = _row("Maks. Token (Yanıt Uzunluğu):")
        var_max_tokens = tk.IntVar(value=int(settings_mgr.get("ai", "ai_max_tokens", 256)))
        self.working_vars["ai.ai_max_tokens"] = var_max_tokens
        tk.Spinbox(r_tok, from_=32, to=4096, increment=32, textvariable=var_max_tokens,
                   width=7, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        tk.Label(r_tok, text="  token  (kısa yanıt: 64–256, uzun: 512+)",
                 font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT)

        r_tmp = _row("Yaratıcılık (Temperature):")
        var_temp = tk.DoubleVar(value=float(settings_mgr.get("ai", "ai_temperature", 0.7)))
        self.working_vars["ai.ai_temperature"] = var_temp
        tk.Spinbox(r_tmp, from_=0.0, to=1.0, increment=0.05, format="%.2f",
                   textvariable=var_temp, width=7,
                   bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        tk.Label(r_tmp, text="  (0.0 = deterministik, 1.0 = çok yaratıcı)",
                 font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT)

        r_tmo = _row("Zaman Aşımı (Timeout):")
        var_timeout = tk.IntVar(value=int(settings_mgr.get("ai", "ai_timeout_sec", 10)))
        self.working_vars["ai.ai_timeout_sec"] = var_timeout
        tk.Spinbox(r_tmo, from_=3, to=60, increment=1, textvariable=var_timeout,
                   width=7, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        tk.Label(r_tmo, text="  saniye",
                 font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT)

        r_cache = tk.Frame(inner, bg=self.bg_card, pady=3)
        r_cache.pack(fill=tk.X)
        var_cache = tk.BooleanVar(value=bool(settings_mgr.get("ai", "ai_response_cache_enabled", True)))
        self.working_vars["ai.ai_response_cache_enabled"] = var_cache
        tk.Checkbutton(
            r_cache, text="Yanıt önbelleği (aynı sorulara hızlı yanıt, API çağrısı yapmaz)",
            variable=var_cache, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w")

        r_fb = tk.Frame(inner, bg=self.bg_card, pady=3)
        r_fb.pack(fill=tk.X)
        var_fallback = tk.BooleanVar(value=bool(settings_mgr.get("ai", "ai_fallback_on_error", True)))
        self.working_vars["ai.ai_fallback_on_error"] = var_fallback
        tk.Checkbutton(
            r_fb, text="Hata durumunda fallback metni kullan (oyun çökmez)",
            variable=var_fallback, bg=self.bg_card, fg=self.fg_text, selectcolor=self.pal["bg_input"],
            activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w")

        # ── 7. Sistem Talimatları (Prompt) ───────────────────────────────────
        tk.Frame(inner, bg=self.border_col, height=1).pack(fill=tk.X, pady=10)
        tk.Label(inner, text="Varsayılan Sistem Talimatları",
                 font=("Segoe UI", 10, "bold"), fg=self.accent_blue, bg=self.bg_card
                 ).pack(anchor="w", pady=(0, 6))

        tk.Label(inner, text="NPC Sistem Talimatı:", font=("Segoe UI", 9, "bold"),
                 fg=self.fg_text, bg=self.bg_card).pack(anchor="w")
        var_npc_sys = tk.StringVar(value=settings_mgr.get(
            "ai", "ai_npc_system_prompt",
            "Sen bir oyun NPC'sisin. Kısa, karakterine uygun ve oyun dünyasıyla tutarlı cevaplar ver."))
        self.working_vars["ai.ai_npc_system_prompt"] = var_npc_sys
        tk.Entry(inner, textvariable=var_npc_sys, width=72,
                 bg=self.pal["bg_input"], fg=self.fg_text, insertbackground=self.fg_text,
                 font=("Segoe UI", 9), relief=tk.FLAT, bd=4).pack(anchor="w", pady=(2, 8))

        tk.Label(inner, text="Düşman Sistem Talimatı:", font=("Segoe UI", 9, "bold"),
                 fg=self.fg_text, bg=self.bg_card).pack(anchor="w")
        var_en_sys = tk.StringVar(value=settings_mgr.get(
            "ai", "ai_enemy_system_prompt",
            "Sen bir oyun düşmanısın. Taktiksel ve tehdit edici, kısa cevaplar ver."))
        self.working_vars["ai.ai_enemy_system_prompt"] = var_en_sys
        tk.Entry(inner, textvariable=var_en_sys, width=72,
                 bg=self.pal["bg_input"], fg=self.fg_text, insertbackground=self.fg_text,
                 font=("Segoe UI", 9), relief=tk.FLAT, bd=4).pack(anchor="w", pady=(2, 8))

        # ── 8. Bağlantı Testi ────────────────────────────────────────────────
        tk.Frame(inner, bg=self.border_col, height=1).pack(fill=tk.X, pady=10)
        test_row = tk.Frame(inner, bg=self.bg_card)
        test_row.pack(fill=tk.X)

        lbl_test_result = tk.Label(
            test_row, text="", font=("Consolas", 9),
            fg="#56cfe1", bg=self.bg_card, wraplength=480, justify=tk.LEFT
        )
        lbl_test_result.pack(side=tk.RIGHT, padx=12)

        def _do_connection_test():
            lbl_test_result.config(text="⏳ Bağlantı test ediliyor...", fg="#f4a261")
            test_row.update()
            # Önce mevcut UI değerlerini geçici olarak settings'e yaz
            from surascript.config import settings_mgr as sm
            sm.set("ai", "ai_enabled", True)
            sm.set("ai", "ai_provider", var_provider_id.get())
            sm.set("ai", "ai_api_key", var_api_key.get())
            sm.set("ai", "ai_model", var_model.get())
            sm.set("ai", "ai_base_url", var_base_url.get())
            sm.set("ai", "ai_timeout_sec", var_timeout.get())
            # AI engine'i yenile (singleton cache'i temizle)
            from surascript.engine.ai_engine import ai_engine
            ai_engine.clear_cache()
            result = ai_engine.test_connection()
            if result["success"]:
                lbl_test_result.config(
                    text=f"✅ {result['message']}  ({result['latency_ms']} ms)",
                    fg="#28a745"
                )
            else:
                lbl_test_result.config(
                    text=f"❌ {result['message']}",
                    fg="#e74c3c"
                )

        tk.Button(
            test_row, text="🔌 Bağlantıyı Test Et",
            bg=self.accent_blue, fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=14, pady=5,
            command=_do_connection_test
        ).pack(side=tk.LEFT)

        # ── 9. Komut Referansı ───────────────────────────────────────────────
        tk.Frame(inner, bg=self.border_col, height=1).pack(fill=tk.X, pady=10)
        tk.Label(inner, text="Kullanılabilir AI Script Komutları",
                 font=("Segoe UI", 10, "bold"), fg="#56cfe1", bg=self.bg_card
                 ).pack(anchor="w", pady=(0, 4))
        CMDS = [
            ".ai.npc.set_personality/npc_id/\"Kişilik açıklaması\"",
            ".ai.npc.say/npc_id/\"Mesaj\"/yanit_degiskeni",
            ".ai.npc.reset/npc_id",
            ".ai.enemy.set_behavior/enemy_id/\"Taktik talimatı\"",
            ".ai.enemy.decide/enemy_id/\"Oyun durumu\"/karar_degiskeni",
            ".ai.ask/\"Genel sorgu\"/degisken/\"Sistem talimatı\"",
            ".ai.cache.clear",
            ".ai.status/durum_degiskeni",
        ]
        cmd_frame = tk.Frame(inner, bg="#0d1b2a", bd=1, relief=tk.SOLID, padx=10, pady=8)
        cmd_frame.pack(fill=tk.X, pady=4)
        for c in CMDS:
            tk.Label(cmd_frame, text=c, font=("Consolas", 9),
                     fg="#56cfe1", bg="#0d1b2a", anchor="w").pack(anchor="w")

    # ==========================================================================
    # TAB 7: DENEYSEL ÖZELLİKLER (🧪 17)
    # ==========================================================================
    def _build_experimental_tab(self, parent):
        warn_box = tk.Frame(parent, bg="#331f00", bd=1, relief=tk.SOLID, padx=12, pady=8)
        warn_box.pack(fill=tk.X, padx=4, pady=(4, 6))

        tk.Label(
            warn_box, text="⚠️ 17 ADET YENİ NESİL DENEYSEL MOTOR ÖZELLİĞİ (ALPHA / BETA / EXPERIMENTAL)",
            font=("Segoe UI", 9, "bold"), fg="#ffaa00", bg="#331f00"
        ).pack(anchor="w")
        tk.Label(
            warn_box,
            text="Bu özellikler SuraScript 2027.01 mimarisinin en gelişmiş render, simülasyon ve optimizasyon yetenekleridir. "
                 "İstediğiniz özelliği tek tıkla aktifleştirebilirsiniz.",
            font=("Segoe UI", 8), fg="#ddc090", bg="#331f00", justify=tk.LEFT, wraplength=730
        ).pack(anchor="w", pady=(2, 0))

        # Search bar for filtering experimental features
        search_bar = tk.Frame(parent, bg=self.bg_main, padx=4, pady=2)
        search_bar.pack(fill=tk.X)
        tk.Label(search_bar, text="🔍 Özellik Ara:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_main).pack(side=tk.LEFT, padx=(0, 6))
        exp_search_var = tk.StringVar()
        ent_exp_search = tk.Entry(search_bar, textvariable=exp_search_var, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9), insertbackground=self.fg_text, width=36)
        ent_exp_search.pack(side=tk.LEFT)

        canvas = tk.Canvas(parent, bg=self.bg_main, highlightthickness=0)
        sb = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        inner = tk.Frame(canvas, bg=self.bg_main)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", width=750)
        canvas.configure(yscrollcommand=sb.set)
        self._bind_canvas_mousewheel(canvas, inner, parent)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(4, 0), pady=2)
        sb.pack(side=tk.RIGHT, fill=tk.Y, pady=2)

        exp_cards = []
        for feat in EXPERIMENTAL_FEATURES_INFO:
            fid = feat["id"]
            current_val = settings_mgr.is_experimental_enabled(fid)
            v = tk.BooleanVar(value=current_val)
            self.working_vars[f"experimental.{fid}"] = v

            card = tk.Frame(inner, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=12, pady=8)
            card.pack(fill=tk.X, pady=3)

            top_line = tk.Frame(card, bg=self.bg_card)
            top_line.pack(fill=tk.X)

            chk = tk.Checkbutton(
                top_line, text=feat["title"], variable=v, bg=self.bg_card, fg=self.fg_text,
                selectcolor=self.bg_main, activebackground=self.bg_card, font=("Segoe UI", 9, "bold")
            )
            chk.pack(side=tk.LEFT)

            badge_text = feat.get("badge", "ALPHA")
            badge_bg = "#d9534f" if badge_text == "ALPHA" else ("#f0ad4e" if badge_text == "BETA" else "#6f42c1")
            tk.Label(top_line, text=f" {badge_text} ", bg=badge_bg, fg="white", font=("Consolas", 8, "bold"), padx=4, pady=1).pack(side=tk.RIGHT)

            tk.Label(top_line, text=feat.get("category", ""), font=("Segoe UI", 8), fg=self.accent_blue, bg=self.bg_card).pack(side=tk.RIGHT, padx=8)

            lbl_d = tk.Label(
                card, text=feat["desc"], font=("Segoe UI", 8), fg=self.fg_sub,
                bg=self.bg_card, justify=tk.LEFT, wraplength=720
            )
            lbl_d.pack(anchor="w", pady=(3, 0))

            exp_cards.append((card, feat["title"].lower(), feat["desc"].lower(), feat.get("category", "").lower()))

        def _filter_exp(*_):
            query = exp_search_var.get().strip().lower()
            for c_widget, t, d, cat in exp_cards:
                if not query or query in t or query in d or query in cat:
                    c_widget.pack(fill=tk.X, pady=3)
                else:
                    c_widget.pack_forget()

        exp_search_var.trace_add("write", _filter_exp)

    # ==========================================================================
    # TAB 7: İSTEĞE BAĞLI ÖZELLİKLER (🧩 17)
    # ==========================================================================
    def _build_optional_tab(self, parent):
        info_box = tk.Frame(parent, bg="#102538", bd=1, relief=tk.SOLID, padx=12, pady=8)
        info_box.pack(fill=tk.X, padx=4, pady=(4, 6))

        tk.Label(
            info_box, text="🧩 17 ADET İSTEĞE BAĞLI GELİŞTİRİCİ MODÜLÜ VE KONFOR ARAÇLARI",
            font=("Segoe UI", 9, "bold"), fg="#58a6ff", bg="#102538"
        ).pack(anchor="w")
        tk.Label(
            info_box,
            text="Bu modüller geliştirme sürecinizi hızlandırır, retro filtreler ekler ve cihaz uyumluluğunu en üst seviyeye çıkarır.",
            font=("Segoe UI", 8), fg="#a0c8e8", bg="#102538", justify=tk.LEFT, wraplength=730
        ).pack(anchor="w", pady=(2, 0))

        # Search bar
        search_bar = tk.Frame(parent, bg=self.bg_main, padx=4, pady=2)
        search_bar.pack(fill=tk.X)
        tk.Label(search_bar, text="🔍 Modül Ara:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_main).pack(side=tk.LEFT, padx=(0, 6))
        opt_search_var = tk.StringVar()
        ent_opt_search = tk.Entry(search_bar, textvariable=opt_search_var, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9), insertbackground=self.fg_text, width=36)
        ent_opt_search.pack(side=tk.LEFT)

        canvas = tk.Canvas(parent, bg=self.bg_main, highlightthickness=0)
        sb = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        inner = tk.Frame(canvas, bg=self.bg_main)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", width=750)
        canvas.configure(yscrollcommand=sb.set)
        self._bind_canvas_mousewheel(canvas, inner, parent)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(4, 0), pady=2)
        sb.pack(side=tk.RIGHT, fill=tk.Y, pady=2)

        opt_cards = []
        for mod in OPTIONAL_FEATURES_INFO:
            mid = mod["id"]
            current_val = settings_mgr.is_optional_enabled(mid)
            v = tk.BooleanVar(value=current_val)
            self.working_vars[f"optional.{mid}"] = v

            card = tk.Frame(inner, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=12, pady=8)
            card.pack(fill=tk.X, pady=3)

            top_line = tk.Frame(card, bg=self.bg_card)
            top_line.pack(fill=tk.X)

            chk = tk.Checkbutton(
                top_line, text=mod["title"], variable=v, bg=self.bg_card, fg=self.fg_text,
                selectcolor=self.bg_main, activebackground=self.bg_card, font=("Segoe UI", 9, "bold")
            )
            chk.pack(side=tk.LEFT)

            tk.Label(top_line, text=f"• {mod.get('category', '')}", font=("Segoe UI", 8), fg=self.accent_blue, bg=self.bg_card).pack(side=tk.RIGHT, padx=4)

            lbl_d = tk.Label(
                card, text=mod["desc"], font=("Segoe UI", 8), fg=self.fg_sub,
                bg=self.bg_card, justify=tk.LEFT, wraplength=720
            )
            lbl_d.pack(anchor="w", pady=(3, 0))

            opt_cards.append((card, mod["title"].lower(), mod["desc"].lower(), mod.get("category", "").lower()))

        def _filter_opt(*_):
            query = opt_search_var.get().strip().lower()
            for c_widget, t, d, cat in opt_cards:
                if not query or query in t or query in d or query in cat:
                    c_widget.pack(fill=tk.X, pady=3)
                else:
                    c_widget.pack_forget()

        opt_search_var.trace_add("write", _filter_opt)

    # ==========================================================================
    # FOOTER & ACTIONS
    # ==========================================================================
    def _create_footer(self):
        ftr = tk.Frame(self.win, bg=self.bg_header, height=44, padx=16, pady=8)
        ftr.pack(side=tk.BOTTOM, fill=tk.X)

        btn_reset = tk.Button(
            ftr, text="🔄 Varsayılanlara Sıfırla", bg=self.pal["glass_surface"], fg=self.fg_text,
            font=("Segoe UI", 9), relief=tk.FLAT, padx=12, pady=4,
            command=self._on_reset_defaults
        )
        btn_reset.pack(side=tk.LEFT)

        btn_cancel = tk.Button(
            ftr, text="İptal", bg=self.pal["glass_surface"], fg=self.fg_text,
            font=("Segoe UI", 9), relief=tk.FLAT, padx=14, pady=4,
            command=self.win.destroy
        )
        btn_cancel.pack(side=tk.RIGHT, padx=(6, 0))

        btn_save = tk.Button(
            ftr, text="💾 Ayarları Kaydet ve Uygula", bg=self.accent_green, fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=16, pady=4,
            command=self._on_save
        )
        btn_save.pack(side=tk.RIGHT)

    def _get_custom_colors_dict(self) -> Dict[str, str]:
        defaults = CUSTOM_THEME_PRESETS["Velvet Dusk"]["colors"]
        out: Dict[str, str] = {}
        color_vars = getattr(self, "custom_color_vars", {})
        for k, dval in defaults.items():
            var = color_vars.get(k)
            raw = var.get() if var is not None else dval
            out[k] = _normalize_hex(raw, dval)
        return out

    def _pick_custom_color(self, color_key: str):
        cur = self.custom_color_vars[color_key].get()
        chosen = colorchooser.askcolor(color=cur, title=f"Renk Seç: {color_key}", parent=self.win)
        if chosen and chosen[1]:
            hx = _normalize_hex(chosen[1], cur)
            self.custom_color_vars[color_key].set(hx)
            if "appearance.mode" in self.working_vars:
                self.working_vars["appearance.mode"].set("Custom")
                self._sync_theme_vars("appearance.mode")
            self._refresh_custom_preview()

    def _apply_custom_preset(self, preset_name: str):
        preset = CUSTOM_THEME_PRESETS.get(preset_name)
        if not preset:
            return
        for k, val in preset.get("colors", {}).items():
            if k in self.custom_color_vars:
                self.custom_color_vars[k].set(_normalize_hex(val, val))
        sm_var = self.working_vars.get("appearance.custom_smoothing")
        if sm_var is not None and "smoothing" in preset:
            sm_var.set(float(preset["smoothing"]))
        if "appearance.mode" in self.working_vars:
            self.working_vars["appearance.mode"].set("Custom")
            self._sync_theme_vars("appearance.mode")
        self._refresh_custom_preview()

    def _refresh_custom_preview(self):
        if not hasattr(self, "custom_color_vars"):
            return
        sm_var = self.working_vars.get("appearance.custom_smoothing")
        smoothing = float(sm_var.get()) if sm_var is not None else 0.65
        if hasattr(self, "_lbl_smooth_val"):
            try:
                self._lbl_smooth_val.configure(text=f"%{int(round(smoothing * 100))}")
            except Exception:
                pass
        cc = self._get_custom_colors_dict()
        for k, btn in getattr(self, "_custom_swatches", {}).items():
            try:
                btn.configure(bg=cc[k])
            except Exception:
                pass
        if not hasattr(self, "_preview_outer"):
            return
        pal = build_custom_palette(cc, smoothing=smoothing)
        try:
            self._preview_outer.configure(bg=pal["border"])
            self._preview_topbar.configure(bg=pal["bg_topbar"])
            self._preview_top_lbl.configure(bg=pal["bg_topbar"], fg=pal["text_primary"])
            self._preview_pill.configure(bg=pal["active_pill"], fg=pal["active_pill_fg"])
            self._preview_body.configure(bg=pal["bg_primary"])
            self._preview_side.configure(bg=pal["bg_sidebar"])
            self._preview_side_lbl.configure(bg=pal["bg_sidebar"], fg=pal["text_secondary"])
            self._preview_code.configure(bg=pal["code_bg"])
            self._preview_code_lbl.configure(bg=pal["code_bg"], fg=pal["code_fg"])
        except Exception:
            pass

    def _sync_theme_vars(self, source_key: str):
        src = self.working_vars.get(source_key)
        if src is None:
            return
        val = src.get()
        other_key = "general.theme" if source_key == "appearance.mode" else "appearance.mode"
        other = self.working_vars.get(other_key)
        if other is not None and other.get() != val:
            other.set(val)

    def _on_save(self):
        """Applies working vars back to SettingsManager and persists to disk."""
        for composite_key, var_obj in self.working_vars.items():
            section, key = composite_key.split(".", 1)
            val = var_obj.get()
            settings_mgr.set(section, key, val)

        if hasattr(self, "custom_color_vars"):
            settings_mgr.set("appearance", "custom_colors", self._get_custom_colors_dict())

        # Keep general.theme and appearance.mode aligned
        app_mode = settings_mgr.get("appearance", "mode", "Sura Frost")
        settings_mgr.set("general", "theme", app_mode)

        saved = settings_mgr.save()
        if saved:
            if self.on_saved:
                try:
                    self.on_saved()
                except Exception:
                    pass
            try:
                parent_vis = True if self.parent is None else bool(self.parent.winfo_viewable())
                if self.win.winfo_viewable() and parent_vis:
                    messagebox.showinfo(
                        "Ayarlar Kaydedildi",
                        "SuraScript 2027.01 ayarları ve tema tercihleri başarıyla uygulandı.",
                        parent=self.win,
                    )
            except Exception:
                pass
            self.win.destroy()
        else:
            messagebox.showerror("Hata", "Ayarlar dosyasına yazılamadı!", parent=self.win)

    def _on_reset_defaults(self):
        if messagebox.askyesno("Varsayılanlara Sıfırla", "Tüm SuraScript ayarları ve özellik bayrakları fabrika ayarlarına sıfırlansın mı?"):
            settings_mgr.reset_to_defaults()
            messagebox.showinfo("Sıfırlandı", "Tüm ayarlar varsayılana döndürüldü. Değişikliklerin görünmesi için panel yeniden açılacak.")
            self.win.destroy()
            show_settings_dialog(self.parent)


def show_settings_dialog(parent: tk.Tk, initial_tab: int = 0, on_saved: Optional[Callable[[], None]] = None):
    """Convenience launcher for SuraScript Settings dialog."""
    return SuraScriptSettingsDialog(parent, initial_tab=initial_tab, on_saved=on_saved)
