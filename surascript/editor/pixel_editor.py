"""
SuraScript 2027.01 — Profesyonel Piksel & Animasyon Stüdyosu (Pixel Studio Pro).
Lead Architect & Creator: Supra

Özellikler:
  - İnteraktif Piksel ve ASCII Karakter Çizimi
  - Çoklu Kare Zaman Çizelgesi (Timeline) ve Soğan Zarı (Onion Skinning)
  - Şekil Araçları: Çizgi (Bresenham), Dikdörtgen (İçi Boş / Dolu), Daire
  - Simetrik / Ayna Çizim Modu (X-Ayna)
  - 50 Seviyeli Geri Al / İleri Al (Undo/Redo — Ctrl+Z / Ctrl+Y)
  - Tuval Dönüştürme: Yatay Çevir (↔), Dikey Çevir (↕), 90° Döndür (↻), 1 Piksel Kaydır (⬆⬇⬅➡)
  - Yakınlaştırma (Zoom In/Out, Ctrl + Fare Tekerleği) ve Izgara Aç/Kapa
  - Zengin Retro Paletler: SuraScript ANSI, Pico-8, GameBoy, Dungeon Amber, Cyberpunk Neon
  - Özel Renk Seçici (En Yakın ANSI Eşleşmesi ve TrueColor)
  - Hazır Şablon Kütüphanesi: Kılıç, Kalkan, İksir, Kalp, Dönen Altın Sikke, vb.
  - Çoklu Dışa Aktarım: SuraScript Kod (Modern Dot-Notation & Klasik), Gerçek PNG,
    Animasyonlu GIF, Sprite Sheet (Kare Dizisi) PNG ve .sart Proje Dosyası.
"""

import os
import sys
import math
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser
from typing import List, Dict, Tuple, Optional, Callable, Set

from surascript.editor.assets_loader import apply_window_icon


# ==============================================================================
# RENK PALETLERİ VE ANSI EŞLEŞTİRME
# ==============================================================================

COLOR_SWATCHES = [
    ("white",          "#ffffff", "Beyaz"),
    ("bright_yellow",  "#ffff55", "Sarı"),
    ("gold",           "#ffb86c", "Altın"),
    ("bright_green",   "#55ff55", "Yeşil"),
    ("lime",           "#50fa7b", "Açık Yeşil"),
    ("bright_cyan",    "#55ffff", "Camgöbeği"),
    ("bright_blue",    "#5555ff", "Mavi"),
    ("bright_magenta", "#ff55ff", "Pembe / Eflatun"),
    ("bright_red",     "#ff5555", "Kırmızı"),
    ("orange",         "#ff9900", "Turuncu"),
    ("dark_red",       "#880000", "Koyu Kırmızı"),
    ("dark_green",     "#008800", "Koyu Yeşil"),
    ("dark_blue",      "#000088", "Koyu Mavi"),
    ("purple",         "#880088", "Mor"),
    ("brown",          "#8b4513", "Kahverengi"),
    ("dark_gray",      "#555555", "Koyu Gri"),
    ("gray",           "#aaaaaa", "Açık Gri"),
    ("black",          "#000000", "Siyah"),
]

COLOR_MAP_HEX_TO_ANSI = {hex_col.lower(): ansi_name for ansi_name, hex_col, _ in COLOR_SWATCHES}
COLOR_MAP_ANSI_TO_HEX = {ansi_name: hex_col for ansi_name, hex_col, _ in COLOR_SWATCHES}

# Retro Palet Ön Tanımları
PALETTE_PRESETS = {
    "SuraScript ANSI (18)": [h for _, h, _ in COLOR_SWATCHES],
    "Pico-8 (16)": [
        "#000000", "#1D2B53", "#7E2553", "#008751", "#AB5236", "#5F574F",
        "#C2C3C7", "#FFF1E8", "#FF004D", "#FFA300", "#FFEC27", "#00E436",
        "#29ADFF", "#83769C", "#FF77A8", "#FFCCAA"
    ],
    "GameBoy Retro (4)": ["#0f380f", "#306230", "#8bac0f", "#9bbc0f"],
    "Dungeon Amber (8)": [
        "#1a0f00", "#3e1f00", "#6b3700", "#995200", "#d48800", "#ffb833",
        "#ffe082", "#ffffff"
    ],
    "Cyberpunk Neon (10)": [
        "#050510", "#180033", "#7700a6", "#f10086", "#ff416c", "#00f5d4",
        "#00bbf9", "#fee440", "#f72585", "#ffffff"
    ],
}


def hex_to_nearest_ansi(hex_col: str) -> str:
    """Hex renk koduna en yakın SuraScript ANSI renk adını hesaplar."""
    hex_col = hex_col.lstrip("#")
    if len(hex_col) == 6:
        try:
            r, g, b = int(hex_col[0:2], 16), int(hex_col[2:4], 16), int(hex_col[4:6], 16)
        except ValueError:
            return "white"
    else:
        return "white"

    best_dist = float("inf")
    best_name = "white"
    for name, h, _ in COLOR_SWATCHES:
        h_clean = h.lstrip("#")
        cr, cg, cb = int(h_clean[0:2], 16), int(h_clean[2:4], 16), int(h_clean[4:6], 16)
        # Ağırlıklı RGB Öklid uzaklığı
        dist = 0.299 * (r - cr) ** 2 + 0.587 * (g - cg) ** 2 + 0.114 * (b - cb) ** 2
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name


# ==============================================================================
# GEOMETRİK ÇİZİM ALGORİTMALARI
# ==============================================================================

def bresenham_line(x0: int, y0: int, x1: int, y1: int) -> List[Tuple[int, int]]:
    """Bresenham çizgi algoritması."""
    points = []
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    while True:
        points.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy
    return points


def get_rect_points(x0: int, y0: int, x1: int, y1: int, filled: bool = False) -> List[Tuple[int, int]]:
    """Dikdörtgen noktaları (içi boş veya dolu)."""
    min_x, max_x = min(x0, x1), max(x0, x1)
    min_y, max_y = min(y0, y1), max(y0, y1)
    pts = []
    if filled:
        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):
                pts.append((x, y))
    else:
        for x in range(min_x, max_x + 1):
            pts.append((x, min_y))
            pts.append((x, max_y))
        for y in range(min_y + 1, max_y):
            pts.append((min_x, y))
            pts.append((max_x, y))
    return pts


def get_ellipse_points(x0: int, y0: int, x1: int, y1: int) -> List[Tuple[int, int]]:
    """Daire/elips sınır noktaları."""
    min_x, max_x = min(x0, x1), max(x0, x1)
    min_y, max_y = min(y0, y1), max(y0, y1)
    rx = (max_x - min_x) / 2.0
    ry = (max_y - min_y) / 2.0
    cx = min_x + rx
    cy = min_y + ry
    if rx < 0.5 or ry < 0.5:
        return bresenham_line(x0, y0, x1, y1)
    pts = set()
    steps = max(16, int(max(rx, ry) * 10))
    for i in range(steps):
        theta = 2.0 * math.pi * i / steps
        px = int(round(cx + rx * math.cos(theta)))
        py = int(round(cy + ry * math.sin(theta)))
        pts.add((px, py))
    return list(pts)


# ==============================================================================
# HAZIR ŞABLON KÜTÜPHANESİ (TEMPLATES)
# ==============================================================================

STARTER_TEMPLATES = {
    "⚔️ Kadim Kılıç (16x16)": {
        "name": "kadim_kilic",
        "w": 16, "h": 16, "fps": 6,
        "frames": [[
            "                ",
            "              # ",
            "             #* ",
            "            #*  ",
            "           #*   ",
            "          #*    ",
            "         #*     ",
            "        #*      ",
            "       #*       ",
            "  +   #*        ",
            "   +++#         ",
            "    +#          ",
            "    o+          ",
            "   o  +         ",
            "  o             ",
            "                ",
        ]],
        "colormap": {"#": "bright_cyan", "*": "white", "+": "gold", "o": "bright_red"}
    },
    "🛡️ Kraliyet Kalkanı (16x16)": {
        "name": "kraliyet_kalkani",
        "w": 16, "h": 16, "fps": 6,
        "frames": [[
            "                ",
            "  ############  ",
            " #############* ",
            " ##   ###   ##* ",
            " ##    #    ##* ",
            " ##   ###   ##* ",
            " #############* ",
            "  ###########*  ",
            "  ###########*  ",
            "   #########*   ",
            "    #######*    ",
            "     #####*     ",
            "      ###*      ",
            "       #*       ",
            "        *       ",
            "                ",
        ]],
        "colormap": {"#": "bright_blue", "*": "gold", " ": "white"}
    },
    "🧪 Can İksiri (16x16)": {
        "name": "can_iksiri",
        "w": 16, "h": 16, "fps": 6,
        "frames": [[
            "                ",
            "      ####      ",
            "      #  #      ",
            "      #  #      ",
            "     ######     ",
            "    #  ..  #    ",
            "   #  ....  #   ",
            "  #  ......  #  ",
            "  # .........#  ",
            "  # .........#  ",
            "  # .........#  ",
            "  # .........#  ",
            "   # .......#   ",
            "    ########    ",
            "                ",
            "                ",
        ]],
        "colormap": {"#": "bright_cyan", ".": "bright_red", " ": "white"}
    },
    "💖 Piksel Kalp (16x16)": {
        "name": "piksel_kalp",
        "w": 16, "h": 16, "fps": 6,
        "frames": [[
            "                ",
            "   ####   ####  ",
            "  ###### ###### ",
            " ###############",
            " #*#############",
            " #*#############",
            " ###############",
            "  ############# ",
            "   ###########  ",
            "    #########   ",
            "     #######    ",
            "      #####     ",
            "       ###      ",
            "        #       ",
            "                ",
            "                ",
        ]],
        "colormap": {"#": "bright_red", "*": "white"}
    },
    "🪙 Dönen Altın Sikke (4 Kare Animasyon)": {
        "name": "altin_sikke",
        "w": 16, "h": 16, "fps": 8,
        "frames": [
            [
                "                ",
                "     ######     ",
                "   ##########   ",
                "  ############  ",
                "  ###  $   ###  ",
                " ##### $ #####  ",
                " ##### $ #####  ",
                "  ###  $   ###  ",
                "  ############  ",
                "   ##########   ",
                "     ######     ",
                "                ",
                "                ",
                "                ",
                "                ",
                "                ",
            ],
            [
                "                ",
                "      ####      ",
                "    ########    ",
                "   ##########   ",
                "   ##  $  ###   ",
                "   ### $ ####   ",
                "   ### $ ####   ",
                "   ##  $  ###   ",
                "   ##########   ",
                "    ########    ",
                "      ####      ",
                "                ",
                "                ",
                "                ",
                "                ",
                "                ",
            ],
            [
                "                ",
                "       ##       ",
                "       ##       ",
                "       ##       ",
                "       ##       ",
                "       ##       ",
                "       ##       ",
                "       ##       ",
                "       ##       ",
                "       ##       ",
                "       ##       ",
                "                ",
                "                ",
                "                ",
                "                ",
                "                ",
            ],
            [
                "                ",
                "      ####      ",
                "    ########    ",
                "   ##########   ",
                "   ###  $  ##   ",
                "   #### $ ###   ",
                "   #### $ ###   ",
                "   ###  $  ##   ",
                "   ##########   ",
                "    ########    ",
                "      ####      ",
                "                ",
                "                ",
                "                ",
                "                ",
                "                ",
            ]
        ],
        "colormap": {"#": "gold", "$": "bright_yellow"}
    },
}


# ==============================================================================
# ANA PİKSEL VE ANİMASYON STÜDYOSU
# ==============================================================================

class SuraScriptPixelEditor:
    """
    SuraScript Profesyonel Piksel & Çoklu Kare Animasyon Stüdyosu.
    """

    def __init__(self, root: tk.Tk, on_export: Optional[Callable[[str], None]] = None):
        self.root = root
        apply_window_icon(self.root)
        self.on_export = on_export
        self.root.title("SuraScript Pixel & Animation Studio Pro 2027.01")
        self.root.geometry("1160x780")
        self.root.minsize(980, 680)

        # Tuval ve Izgara Durumu
        self.grid_width = 16
        self.grid_height = 16
        self.cell_size = 24  # piksel başına ekran boyutu
        self.show_grid_lines = True
        self.symmetry_mode = False  # X-ekseni ayna modu

        # Çizim Araçları: pencil, eraser, fill, line, rect, rect_filled, circle, picker
        self.current_tool = "pencil"
        self.current_char = "█"
        self.current_color_ansi = "bright_yellow"
        self.current_color_hex = COLOR_MAP_ANSI_TO_HEX.get(self.current_color_ansi, "#ffff55")
        self.onion_skin_enabled = True

        # Etkileşimli Şekil Çizim Durumu (Sürükleme)
        self.drag_start_coords: Optional[Tuple[int, int]] = None
        self.drag_current_coords: Optional[Tuple[int, int]] = None

        # Animasyon Durumu: frames[frame_idx][y][x] = {"char": str, "color": str}
        self.frames: List[List[List[Dict[str, str]]]] = [self._create_empty_grid()]
        self.current_frame_idx = 0
        self.animation_fps = 6
        self.is_anim_playing = True
        self.anim_timer_id = None
        self.preview_frame_idx = 0

        # Geri Al / İleri Al Yığınları (Maks 50 işlem)
        self.undo_stack: List[Tuple[int, List[List[Dict[str, str]]]]] = []
        self.redo_stack: List[Tuple[int, List[List[Dict[str, str]]]]] = []

        # Ayarlar ve Arayüz Değişkenleri
        self.asset_name_var = tk.StringVar(value="hero_anim")
        self.export_format_var = tk.StringVar(value="classic")  # "classic" veya "dot_notation"
        self.selected_palette_name = tk.StringVar(value="SuraScript ANSI (18)")

        self._init_theme()
        self._create_layout()
        self._bind_canvas_events()
        self._bind_keyboard_shortcuts()
        self._start_animation_loop()

    def _init_theme(self):
        from surascript.editor.apple_theme import get_tahoe_palette, configure_apple_ttk_styles
        pal = get_tahoe_palette()
        configure_apple_ttk_styles(self.root)
        self.bg_main = pal["bg_primary"]
        self.bg_panel = pal["bg_sidebar"]
        self.bg_toolbar = pal["bg_secondary"]
        self.fg_text = pal["text_primary"]
        self.accent_blue = pal["accent_secondary"]
        self.accent_hover = pal["accent_primary"]
        self.border_color = pal["border"]
        self.root.configure(bg=self.bg_main)

    def _create_empty_grid(self) -> List[List[Dict[str, str]]]:
        return [
            [{"char": " ", "color": "white"} for _ in range(self.grid_width)]
            for _ in range(self.grid_height)
        ]

    # --------------------------------------------------------------------------
    # GERİ AL / İLERİ AL (UNDO / REDO)
    # --------------------------------------------------------------------------

    def _save_undo_state(self):
        """Mevcut karenin ızgarasını geri alma yığınına kaydeder."""
        grid_copy = [
            [dict(cell) for cell in row]
            for row in self.frames[self.current_frame_idx]
        ]
        self.undo_stack.append((self.current_frame_idx, grid_copy))
        if len(self.undo_stack) > 50:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self._update_undo_button_states()

    def undo(self, event=None):
        """Önceki çizim eylemini geri alır."""
        if not self.undo_stack:
            return
        current_state = [
            [dict(cell) for cell in row]
            for row in self.frames[self.current_frame_idx]
        ]
        self.redo_stack.append((self.current_frame_idx, current_state))
        frame_idx, restored_grid = self.undo_stack.pop()
        if frame_idx < len(self.frames):
            self.current_frame_idx = frame_idx
            self.frames[frame_idx] = restored_grid
        self._refresh_timeline_buttons()
        self.redraw_canvas()
        self._update_code_preview()
        self._update_undo_button_states()

    def redo(self, event=None):
        """Geri alınan eylemi tekrar uygular."""
        if not self.redo_stack:
            return
        current_state = [
            [dict(cell) for cell in row]
            for row in self.frames[self.current_frame_idx]
        ]
        self.undo_stack.append((self.current_frame_idx, current_state))
        frame_idx, restored_grid = self.redo_stack.pop()
        if frame_idx < len(self.frames):
            self.current_frame_idx = frame_idx
            self.frames[frame_idx] = restored_grid
        self._refresh_timeline_buttons()
        self.redraw_canvas()
        self._update_code_preview()
        self._update_undo_button_states()

    def _update_undo_button_states(self):
        if hasattr(self, "btn_undo") and hasattr(self, "btn_redo"):
            self.btn_undo.config(state="normal" if self.undo_stack else "disabled")
            self.btn_redo.config(state="normal" if self.redo_stack else "disabled")

    # --------------------------------------------------------------------------
    # ARAYÜZ YERLEŞİMİ (LAYOUT)
    # --------------------------------------------------------------------------

    def _create_layout(self):
        # 1. Üst Araç Çubuğu (Top Bar)
        top_bar = tk.Frame(self.root, bg=self.bg_toolbar, height=44)
        top_bar.pack(side=tk.TOP, fill=tk.X)

        tk.Label(top_bar, text="Asset Adı:", bg=self.bg_toolbar, fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(10, 4), pady=8)
        ent_name = tk.Entry(top_bar, textvariable=self.asset_name_var, width=13, font=("Consolas", 10), bg="#1e1e1e", fg="white", insertbackground="white")
        ent_name.pack(side=tk.LEFT, padx=2, pady=8)

        tk.Label(top_bar, text="Boyut:", bg=self.bg_toolbar, fg=self.fg_text, font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(8, 2), pady=8)
        self.size_combo = ttk.Combobox(top_bar, values=["8x8", "12x12", "16x16", "24x24", "32x32"], width=7, state="readonly")
        self.size_combo.set(f"{self.grid_width}x{self.grid_height}")
        self.size_combo.bind("<<ComboboxSelected>>", self._on_size_change)
        self.size_combo.pack(side=tk.LEFT, padx=2, pady=8)

        # Geri Al / İleri Al Düğmeleri
        self.btn_undo = tk.Button(top_bar, text="↩ Geri Al", bg="#3c3c3c", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), padx=6, pady=2, state="disabled", command=self.undo)
        self.btn_undo.pack(side=tk.LEFT, padx=(8, 2), pady=8)

        self.btn_redo = tk.Button(top_bar, text="↪ İleri Al", bg="#3c3c3c", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), padx=6, pady=2, state="disabled", command=self.redo)
        self.btn_redo.pack(side=tk.LEFT, padx=2, pady=8)

        # Şablonlar Açılır Menüsü
        tk.Label(top_bar, text="Şablon:", bg=self.bg_toolbar, fg=self.fg_text, font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(8, 2), pady=8)
        self.template_combo = ttk.Combobox(top_bar, values=list(STARTER_TEMPLATES.keys()), width=16, state="readonly")
        self.template_combo.set("✨ Şablon Seç...")
        self.template_combo.bind("<<ComboboxSelected>>", self._on_template_selected)
        self.template_combo.pack(side=tk.LEFT, padx=2, pady=8)

        # Sağ Taraftaki Eylem Düğmeleri
        btn_export = tk.Button(top_bar, text="🚀 Koda Aktar", bg="#0e639c", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=8, pady=4, command=self.export_to_project)
        btn_export.pack(side=tk.RIGHT, padx=6, pady=6)

        btn_sheet = tk.Button(top_bar, text="📜 Dizi PNG", bg="#17a2b8", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=4, command=self.export_spritesheet_dialog)
        btn_sheet.pack(side=tk.RIGHT, padx=3, pady=6)

        btn_gif = tk.Button(top_bar, text="🎞️ GIF Kaydet", bg="#e056fd", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=4, command=self.export_gif_dialog)
        btn_gif.pack(side=tk.RIGHT, padx=3, pady=6)

        btn_png = tk.Button(top_bar, text="🖼️ PNG Kaydet", bg="#28a745", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=4, command=self.export_as_png_dialog)
        btn_png.pack(side=tk.RIGHT, padx=3, pady=6)

        btn_save = tk.Button(top_bar, text="💾 Kaydet", bg="#3c3c3c", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), padx=6, pady=4, command=self.save_asset_file)
        btn_save.pack(side=tk.RIGHT, padx=2, pady=6)

        btn_load = tk.Button(top_bar, text="📂 Aç", bg="#3c3c3c", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), padx=6, pady=4, command=self.load_asset_file)
        btn_load.pack(side=tk.RIGHT, padx=2, pady=6)

        # 2. Ana Çalışma Alanı (Sol: Araçlar & Palet | Orta: Tuval & Zaman Çizgisi | Sağ: Önizleme & Kod)
        main_frame = tk.Frame(self.root, bg=self.bg_main)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)

        # SOL PANEL: Çizim Araçları, Palet, Modlar ve Dönüşümler
        left_panel = tk.Frame(main_frame, bg=self.bg_panel, width=220, bd=1, relief=tk.SOLID)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 6))
        self._build_tools_panel(left_panel)

        # SAĞ PANEL: Canlı Önizleme ve Kod Çıktısı
        right_panel = tk.Frame(main_frame, bg=self.bg_panel, width=260, bd=1, relief=tk.SOLID)
        right_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(6, 0))
        self._build_preview_panel(right_panel)

        # ORTA ALAN: Çizim Tuvali ve Alt Zaman Çizgisi
        center_area = tk.Frame(main_frame, bg=self.bg_main)
        center_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Tuval Üst Bilgi / Yakınlaştırma Çubuğu
        canvas_top = tk.Frame(center_area, bg=self.bg_toolbar, height=28)
        canvas_top.pack(fill=tk.X, pady=(0, 4))

        tk.Button(canvas_top, text="🔍+", bg="#3c3c3c", fg="white", relief=tk.FLAT, font=("Segoe UI", 8, "bold"), padx=5, command=self.zoom_in).pack(side=tk.LEFT, padx=3, pady=2)
        tk.Button(canvas_top, text="🔍-", bg="#3c3c3c", fg="white", relief=tk.FLAT, font=("Segoe UI", 8, "bold"), padx=5, command=self.zoom_out).pack(side=tk.LEFT, padx=2, pady=2)
        tk.Button(canvas_top, text="100%", bg="#3c3c3c", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), padx=5, command=self.zoom_reset).pack(side=tk.LEFT, padx=2, pady=2)

        self.lbl_zoom = tk.Label(canvas_top, text=f"Ölçek: {self.cell_size}px", bg=self.bg_toolbar, fg="#aaaaaa", font=("Segoe UI", 8))
        self.lbl_zoom.pack(side=tk.LEFT, padx=6)

        self.lbl_coords = tk.Label(canvas_top, text="X: - | Y: -", bg=self.bg_toolbar, fg="#56cfe1", font=("Consolas", 8))
        self.lbl_coords.pack(side=tk.RIGHT, padx=10)

        # Tuval Konteyneri
        canvas_container = tk.Frame(center_area, bg=self.bg_panel, bd=1, relief=tk.SOLID)
        canvas_container.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(
            canvas_container, bg="#141414", highlightthickness=0,
            cursor="crosshair"
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Alt Zaman Çizgisi (Timeline)
        timeline_bar = tk.Frame(center_area, bg=self.bg_toolbar, height=72, bd=1, relief=tk.SOLID)
        timeline_bar.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))
        self._build_timeline(timeline_bar)

    # --------------------------------------------------------------------------
    # SOL PANEL: ARAÇLAR, MODLAR, PALET
    # --------------------------------------------------------------------------

    def _build_tools_panel(self, parent):
        # Kaydırılabilir Sol Panel
        c = tk.Canvas(parent, bg=self.bg_panel, bd=0, highlightthickness=0)
        sb = ttk.Scrollbar(parent, orient="vertical", command=c.yview)
        c.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        c.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        inner = tk.Frame(c, bg=self.bg_panel, padx=6, pady=6)
        c_win = c.create_window((0, 0), window=inner, anchor="nw")

        def _on_resize(e):
            c.itemconfig(c_win, width=e.width)
        c.bind("<Configure>", _on_resize)
        inner.bind("<Configure>", lambda e: c.configure(scrollregion=c.bbox("all")))

        # --- 1. Çizim Araçları ---
        tk.Label(inner, text="ÇİZİM ARAÇLARI", bg=self.bg_panel, fg="#569cd6", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(2, 4))
        tool_frame = tk.Frame(inner, bg=self.bg_panel)
        tool_frame.pack(fill=tk.X, pady=2)

        self.tool_buttons = {}
        tools = [
            ("pencil",      "✏️ Kalem (B)"),
            ("eraser",      "🧹 Silgi (E)"),
            ("fill",        "🪣 Kova (G)"),
            ("line",        "📏 Çizgi (L)"),
            ("rect",        "⬜ Kutu (R)"),
            ("rect_filled", "⬛ Dolu Kutu"),
            ("circle",      "⭕ Daire (C)"),
            ("picker",      "🔍 Damlalık (I)"),
        ]
        r, col = 0, 0
        for key, label in tools:
            btn = tk.Button(
                tool_frame, text=label, bg=self.accent_blue if key == self.current_tool else "#333333",
                fg="white", relief=tk.FLAT, font=("Segoe UI", 8), pady=3,
                command=lambda k=key: self._select_tool(k)
            )
            btn.grid(row=r, column=col, sticky="ew", padx=2, pady=2)
            self.tool_buttons[key] = btn
            col += 1
            if col > 1:
                col = 0
                r += 1
        tool_frame.grid_columnconfigure(0, weight=1)
        tool_frame.grid_columnconfigure(1, weight=1)

        # --- 2. Çizim Modları ---
        tk.Label(inner, text="MODLAR & AYARLAR", bg=self.bg_panel, fg="#569cd6", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 2))
        
        self.var_symmetry = tk.BooleanVar(value=False)
        chk_sym = tk.Checkbutton(
            inner, text="🪞 X-Ayna (Simetrik)", variable=self.var_symmetry,
            bg=self.bg_panel, fg=self.fg_text, selectcolor="#1e1e1e",
            activebackground=self.bg_panel, activeforeground=self.fg_text, font=("Segoe UI", 8),
            command=self.redraw_canvas
        )
        chk_sym.pack(anchor="w", pady=1)

        self.var_onion = tk.BooleanVar(value=True)
        chk_onion = tk.Checkbutton(
            inner, text="🧅 Soğan Zarı (Onion)", variable=self.var_onion,
            bg=self.bg_panel, fg=self.fg_text, selectcolor="#1e1e1e",
            activebackground=self.bg_panel, activeforeground=self.fg_text, font=("Segoe UI", 8),
            command=self._toggle_onion_skin
        )
        chk_onion.pack(anchor="w", pady=1)

        self.var_grid_lines = tk.BooleanVar(value=True)
        chk_grid = tk.Checkbutton(
            inner, text="▦ Izgara Çizgileri", variable=self.var_grid_lines,
            bg=self.bg_panel, fg=self.fg_text, selectcolor="#1e1e1e",
            activebackground=self.bg_panel, activeforeground=self.fg_text, font=("Segoe UI", 8),
            command=self._toggle_grid_lines
        )
        chk_grid.pack(anchor="w", pady=1)

        # --- 3. Tuval Dönüştürme (Transform) ---
        tk.Label(inner, text="DÖNÜŞTÜRME & ÇEVİRME", bg=self.bg_panel, fg="#569cd6", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 2))
        tr_frame = tk.Frame(inner, bg=self.bg_panel)
        tr_frame.pack(fill=tk.X, pady=2)

        tk.Button(tr_frame, text="↔ Yatay", bg="#333333", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), command=self.flip_horizontal).grid(row=0, column=0, sticky="ew", padx=2, pady=2)
        tk.Button(tr_frame, text="↕ Dikey", bg="#333333", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), command=self.flip_vertical).grid(row=0, column=1, sticky="ew", padx=2, pady=2)
        tk.Button(tr_frame, text="↻ 90° Döndür", bg="#333333", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), command=self.rotate_90_cw).grid(row=1, column=0, columnspan=2, sticky="ew", padx=2, pady=2)
        tr_frame.grid_columnconfigure(0, weight=1)
        tr_frame.grid_columnconfigure(1, weight=1)

        # Kaydırma Butonları (Nudge)
        shift_frame = tk.Frame(inner, bg=self.bg_panel)
        shift_frame.pack(fill=tk.X, pady=2)
        tk.Label(shift_frame, text="Kaydır:", bg=self.bg_panel, fg=self.fg_text, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        tk.Button(shift_frame, text="⬅", bg="#333333", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), width=2, command=lambda: self.shift_grid(-1, 0)).pack(side=tk.LEFT, padx=1)
        tk.Button(shift_frame, text="⬆", bg="#333333", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), width=2, command=lambda: self.shift_grid(0, -1)).pack(side=tk.LEFT, padx=1)
        tk.Button(shift_frame, text="⬇", bg="#333333", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), width=2, command=lambda: self.shift_grid(0, 1)).pack(side=tk.LEFT, padx=1)
        tk.Button(shift_frame, text="➡", bg="#333333", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), width=2, command=lambda: self.shift_grid(1, 0)).pack(side=tk.LEFT, padx=1)

        # --- 4. Karakter Paleti ---
        tk.Label(inner, text="PİKSEL & ASCII KARAKTER", bg=self.bg_panel, fg="#569cd6", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(8, 2))
        char_frame = tk.Frame(inner, bg=self.bg_panel)
        char_frame.pack(fill=tk.X, pady=2)

        chars = ["█", "▓", "▒", "░", "■", "▪", "@", "g", "S", "*", "#", "+", "$", "o", "X", "^", "/", "\\", "!", "?"]
        c_row, c_col = 0, 0
        self.char_buttons = {}
        for ch in chars:
            btn = tk.Button(
                char_frame, text=ch, width=2, bg="#333333", fg="white", font=("Consolas", 10, "bold"),
                relief=tk.FLAT, command=lambda c_val=ch: self._select_char(c_val)
            )
            btn.grid(row=c_row, column=c_col, padx=1, pady=1)
            self.char_buttons[ch] = btn
            c_col += 1
            if c_col > 4:
                c_col = 0
                c_row += 1

        # Özel Karakter Girişi
        cust_f = tk.Frame(inner, bg=self.bg_panel)
        cust_f.pack(fill=tk.X, pady=(3, 6))
        tk.Label(cust_f, text="Özel:", bg=self.bg_panel, fg=self.fg_text, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        self.ent_custom_char = tk.Entry(cust_f, width=4, font=("Consolas", 10), bg="#1e1e1e", fg="white")
        self.ent_custom_char.pack(side=tk.LEFT, padx=3)
        tk.Button(cust_f, text="Seç", bg="#3c3c3c", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), command=self._apply_custom_char).pack(side=tk.LEFT)

        # --- 5. Renk Paleti ---
        tk.Label(inner, text="RENK PALETİ", bg=self.bg_panel, fg="#569cd6", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(6, 2))
        
        # Palet Seçici Dropdown
        cb_pal = ttk.Combobox(inner, textvariable=self.selected_palette_name, values=list(PALETTE_PRESETS.keys()), state="readonly", font=("Segoe UI", 8))
        cb_pal.pack(fill=tk.X, pady=(0, 4))
        cb_pal.bind("<<ComboboxSelected>>", self._on_palette_preset_changed)

        self.palette_container = tk.Frame(inner, bg=self.bg_panel)
        self.palette_container.pack(fill=tk.X, pady=2)
        self._refresh_palette_buttons()

        # Özel Renk Seçici (Color Picker Dialog)
        tk.Button(inner, text="🎨 Özel Renk Seç...", bg="#3c3c3c", fg="white", relief=tk.FLAT, font=("Segoe UI", 8), command=self._open_custom_color_picker).pack(fill=tk.X, pady=4)

        # Aktif Renk & Karakter Bilgisi
        info_f = tk.Frame(inner, bg="#1a1a1a", bd=1, relief=tk.SOLID, padx=6, pady=4)
        info_f.pack(fill=tk.X, pady=(6, 4))
        self.lbl_active_swatch = tk.Label(info_f, text="  ", bg=self.current_color_hex, width=3, relief=tk.SOLID, bd=1)
        self.lbl_active_swatch.pack(side=tk.LEFT, padx=(0, 6))
        self.lbl_active_info = tk.Label(info_f, text=f"'{self.current_char}' ({self.current_color_ansi})", bg="#1a1a1a", fg="white", font=("Segoe UI", 8, "bold"))
        self.lbl_active_info.pack(side=tk.LEFT)

    def _refresh_palette_buttons(self):
        """Mevcut palet renk butonlarını yeniden çizer."""
        for w in self.palette_container.winfo_children():
            w.destroy()

        colors = PALETTE_PRESETS.get(self.selected_palette_name.get(), PALETTE_PRESETS["SuraScript ANSI (18)"])
        p_row, p_col = 0, 0
        for hex_val in colors:
            ansi_name = COLOR_MAP_HEX_TO_ANSI.get(hex_val.lower(), hex_to_nearest_ansi(hex_val))
            btn = tk.Button(
                self.palette_container, bg=hex_val, width=2, height=1, relief=tk.RAISED, bd=1,
                command=lambda a=ansi_name, h=hex_val: self._select_color(a, h)
            )
            btn.grid(row=p_row, column=p_col, padx=2, pady=2)
            p_col += 1
            if p_col > 4:
                p_col = 0
                p_row += 1

    def _on_palette_preset_changed(self, event=None):
        self._refresh_palette_buttons()

    def _open_custom_color_picker(self):
        """Kullanıcının serbest renk seçmesini sağlar."""
        chosen = colorchooser.askcolor(color=self.current_color_hex, title="Özel Renk Seç")[1]
        if chosen:
            ansi_nearest = hex_to_nearest_ansi(chosen)
            self._select_color(ansi_nearest, chosen)

    # --------------------------------------------------------------------------
    # SAĞ PANEL: ANİMASYON ÖNİZLEME & KOD ÇIKTISI
    # --------------------------------------------------------------------------

    def _build_preview_panel(self, parent):
        tk.Label(parent, text="CANLI ANİMASYON", bg=self.bg_panel, fg="#4ec9b0", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=8, pady=(8, 2))

        # Önizleme Tuvali
        self.preview_canvas = tk.Canvas(parent, width=190, height=190, bg="#111111", bd=1, relief=tk.SOLID, highlightthickness=0)
        self.preview_canvas.pack(padx=8, pady=4)

        # Kontroller (Oynat, FPS)
        ctrl_frame = tk.Frame(parent, bg=self.bg_panel)
        ctrl_frame.pack(fill=tk.X, padx=8, pady=2)

        self.btn_play_pause = tk.Button(ctrl_frame, text="⏸ Durdur", bg="#3c3c3c", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, command=self._toggle_animation_playback)
        self.btn_play_pause.pack(side=tk.LEFT, padx=2)

        tk.Label(ctrl_frame, text="FPS:", bg=self.bg_panel, fg=self.fg_text, font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(8, 2))
        self.spin_fps = tk.Spinbox(ctrl_frame, from_=1, to=30, width=3, font=("Segoe UI", 8), command=self._on_fps_change)
        self.spin_fps.delete(0, tk.END)
        self.spin_fps.insert(0, str(self.animation_fps))
        self.spin_fps.pack(side=tk.LEFT)

        # Kod Çıktı Formatı
        tk.Frame(parent, bg=self.border_color, height=1).pack(fill=tk.X, padx=8, pady=(8, 4))
        tk.Label(parent, text="KOD ÇIKTISI FORMATI", bg=self.bg_panel, fg="#569cd6", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=8, pady=2)

        fmt_f = tk.Frame(parent, bg=self.bg_panel)
        fmt_f.pack(fill=tk.X, padx=8, pady=2)
        tk.Radiobutton(
            fmt_f, text="Klasik", variable=self.export_format_var, value="classic",
            bg=self.bg_panel, fg=self.fg_text, selectcolor="#1e1e1e",
            activebackground=self.bg_panel, font=("Segoe UI", 8),
            command=self._update_code_preview
        ).pack(side=tk.LEFT)
        tk.Radiobutton(
            fmt_f, text="Dot-Notation (2027.01)", variable=self.export_format_var, value="dot_notation",
            bg=self.bg_panel, fg=self.fg_text, selectcolor="#1e1e1e",
            activebackground=self.bg_panel, font=("Segoe UI", 8),
            command=self._update_code_preview
        ).pack(side=tk.LEFT, padx=6)

        # Kod Metin Kutusu
        self.txt_code_preview = tk.Text(parent, height=10, bg="#141414", fg="#ce9178", font=("Consolas", 8), bd=1, relief=tk.SOLID, wrap=tk.NONE)
        self.txt_code_preview.pack(fill=tk.BOTH, expand=True, padx=8, pady=(2, 6))

        # Hızlı Panoya Kopyala Düğmesi
        tk.Button(parent, text="📋 Kodu Panoya Kopyala", bg="#3c3c3c", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, command=self._copy_code_clipboard).pack(fill=tk.X, padx=8, pady=(0, 6))

    def _copy_code_clipboard(self):
        code = self.txt_code_preview.get("1.0", tk.END).strip()
        if code:
            self.root.clipboard_clear()
            self.root.clipboard_append(code)
            messagebox.showinfo("Kopyalandı", "SuraScript kodu panoya kopyalandı!")

    # --------------------------------------------------------------------------
    # ALT PANEL: ZAMAN ÇİZELGESİ (TIMELINE)
    # --------------------------------------------------------------------------

    def _build_timeline(self, parent):
        header = tk.Frame(parent, bg=self.bg_toolbar)
        header.pack(side=tk.TOP, fill=tk.X, padx=6, pady=(4, 2))

        tk.Label(header, text="Kareler (Timeline):", bg=self.bg_toolbar, fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=4)

        btn_add_frame = tk.Button(header, text="➕ Yeni Kare", bg="#0e639c", fg="white", font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=2, command=self.add_frame)
        btn_add_frame.pack(side=tk.LEFT, padx=3)

        btn_dup_frame = tk.Button(header, text="📋 Kareyi Çoğalt", bg="#3c3c3c", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self.duplicate_frame)
        btn_dup_frame.pack(side=tk.LEFT, padx=3)

        btn_del_frame = tk.Button(header, text="❌ Kareyi Sil", bg="#a83232", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self.delete_frame)
        btn_del_frame.pack(side=tk.LEFT, padx=3)

        btn_clear_frame = tk.Button(header, text="🗑 Tuvali Temizle", bg="#3c3c3c", fg="white", font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=2, command=self.clear_current_frame)
        btn_clear_frame.pack(side=tk.RIGHT, padx=4)

        # Kare Butonları Çubuğu
        self.frame_strip = tk.Frame(parent, bg=self.bg_toolbar)
        self.frame_strip.pack(side=tk.BOTTOM, fill=tk.X, padx=6, pady=(0, 4))
        self._refresh_timeline_buttons()

    def _refresh_timeline_buttons(self):
        for widget in self.frame_strip.winfo_children():
            widget.destroy()

        for idx, _ in enumerate(self.frames):
            is_active = (idx == self.current_frame_idx)
            btn = tk.Button(
                self.frame_strip, text=f"Kare {idx + 1}",
                bg=self.accent_blue if is_active else "#333333",
                fg="white", font=("Segoe UI", 8, "bold" if is_active else "normal"),
                relief=tk.FLAT, padx=8, pady=3,
                command=lambda i=idx: self.select_frame(i)
            )
            btn.pack(side=tk.LEFT, padx=2)

    # --------------------------------------------------------------------------
    # ARAÇ SEÇİMİ VE TUVAL DÖNÜŞÜMLERİ
    # --------------------------------------------------------------------------

    def _select_tool(self, tool_name: str):
        self.current_tool = tool_name
        for k, btn in self.tool_buttons.items():
            btn.config(bg=self.accent_blue if k == tool_name else "#333333")

    def _select_char(self, char: str):
        self.current_char = char
        self._update_active_label()

    def _apply_custom_char(self):
        val = self.ent_custom_char.get()
        if val:
            self.current_char = val[0]
            self._update_active_label()

    def _select_color(self, ansi_name: str, hex_val: str):
        self.current_color_ansi = ansi_name
        self.current_color_hex = hex_val
        self._update_active_label()

    def _update_active_label(self):
        self.lbl_active_info.config(
            text=f"'{self.current_char}' ({self.current_color_ansi})"
        )
        self.lbl_active_swatch.config(bg=self.current_color_hex)

    def _toggle_onion_skin(self):
        self.onion_skin_enabled = self.var_onion.get()
        self.redraw_canvas()

    def _toggle_grid_lines(self):
        self.show_grid_lines = self.var_grid_lines.get()
        self.redraw_canvas()

    def _on_size_change(self, event=None):
        val = self.size_combo.get()
        w, h = map(int, val.split("x"))
        if w != self.grid_width or h != self.grid_height:
            if messagebox.askyesno("Boyut Değiştir", f"Izgara boyutu {w}x{h} olarak değiştirilsin mi?\n(Mevcut çizim uyarlanacaktır)"):
                self._save_undo_state()
                self.grid_width = w
                self.grid_height = h
                new_frames = []
                for old_f in self.frames:
                    new_f = self._create_empty_grid()
                    for y in range(min(len(old_f), h)):
                        for x in range(min(len(old_f[0]), w)):
                            new_f[y][x] = old_f[y][x]
                    new_frames.append(new_f)
                self.frames = new_frames
                self.redraw_canvas()
                self._update_code_preview()

    def _on_template_selected(self, event=None):
        tname = self.template_combo.get()
        tpl = STARTER_TEMPLATES.get(tname)
        if not tpl:
            return
        if messagebox.askyesno("Şablon Yükle", f"'{tname}' şablonu yüklensin mi?\nMevcut çizimin üzerine yazılacaktır."):
            self._save_undo_state()
            self.asset_name_var.set(tpl["name"])
            self.grid_width = tpl["w"]
            self.grid_height = tpl["h"]
            self.animation_fps = tpl.get("fps", 6)
            self.size_combo.set(f"{self.grid_width}x{self.grid_height}")

            cmap = tpl.get("colormap", {})
            new_frames = []
            for raw_frame in tpl["frames"]:
                grid = self._create_empty_grid()
                for y, row_str in enumerate(raw_frame):
                    for x, ch in enumerate(row_str):
                        if x < self.grid_width and y < self.grid_height:
                            if ch != " ":
                                col = cmap.get(ch, "white")
                                grid[y][x] = {"char": ch, "color": col}
                new_frames.append(grid)
            self.frames = new_frames
            self.current_frame_idx = 0
            self.spin_fps.delete(0, tk.END)
            self.spin_fps.insert(0, str(self.animation_fps))
            self._refresh_timeline_buttons()
            self.redraw_canvas()
            self._update_code_preview()

    # --- Dönüşümler (Transforms) ---
    def flip_horizontal(self):
        """Mevcut kareyi yatay olarak aynalar."""
        self._save_undo_state()
        grid = self.frames[self.current_frame_idx]
        for row in grid:
            row.reverse()
        self.redraw_canvas()
        self._update_code_preview()

    def flip_vertical(self):
        """Mevcut kareyi dikey olarak ters çevirir."""
        self._save_undo_state()
        self.frames[self.current_frame_idx].reverse()
        self.redraw_canvas()
        self._update_code_preview()

    def rotate_90_cw(self):
        """Mevcut kareyi saat yönünde 90 derece döndürür."""
        if self.grid_width != self.grid_height:
            messagebox.showinfo("Döndürme", "Döndürme işlemi yalnızca kare (örn: 16x16, 32x32) ızgaralarda desteklenir.")
            return
        self._save_undo_state()
        grid = self.frames[self.current_frame_idx]
        new_grid = [
            [grid[self.grid_height - 1 - y][x] for y in range(self.grid_height)]
            for x in range(self.grid_width)
        ]
        self.frames[self.current_frame_idx] = new_grid
        self.redraw_canvas()
        self._update_code_preview()

    def shift_grid(self, dx: int, dy: int):
        """Çizimi istenen yönde 1 piksel kaydırır."""
        self._save_undo_state()
        grid = self.frames[self.current_frame_idx]
        new_grid = self._create_empty_grid()
        for y in range(self.grid_height):
            for x in range(self.grid_width):
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.grid_width and 0 <= ny < self.grid_height:
                    new_grid[ny][nx] = dict(grid[y][x])
        self.frames[self.current_frame_idx] = new_grid
        self.redraw_canvas()
        self._update_code_preview()

    # --- Yakınlaştırma (Zoom) ---
    def zoom_in(self, event=None):
        if self.cell_size < 48:
            self.cell_size = min(48, self.cell_size + 4)
            self.lbl_zoom.config(text=f"Ölçek: {self.cell_size}px")
            self.redraw_canvas()

    def zoom_out(self, event=None):
        if self.cell_size > 10:
            self.cell_size = max(10, self.cell_size - 4)
            self.lbl_zoom.config(text=f"Ölçek: {self.cell_size}px")
            self.redraw_canvas()

    def zoom_reset(self, event=None):
        self.cell_size = 24
        self.lbl_zoom.config(text=f"Ölçek: {self.cell_size}px")
        self.redraw_canvas()

    # --------------------------------------------------------------------------
    # TUVAL OLAYLARI VE ETKİLEŞİMLİ ÇİZİM
    # --------------------------------------------------------------------------

    def _bind_canvas_events(self):
        self.canvas.bind("<Configure>", lambda e: self.redraw_canvas())
        self.canvas.bind("<Button-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_motion)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)
        self.canvas.bind("<Motion>", self._on_mouse_hover)
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)

    def _bind_keyboard_shortcuts(self):
        self.root.bind("<Control-z>", self.undo)
        self.root.bind("<Control-y>", self.redo)
        self.root.bind("<Control-Z>", self.undo)
        self.root.bind("<Control-Y>", self.redo)
        self.root.bind("<space>", lambda e: self._toggle_animation_playback())
        self.root.bind("b", lambda e: self._select_tool("pencil"))
        self.root.bind("e", lambda e: self._select_tool("eraser"))
        self.root.bind("g", lambda e: self._select_tool("fill"))
        self.root.bind("l", lambda e: self._select_tool("line"))
        self.root.bind("r", lambda e: self._select_tool("rect"))
        self.root.bind("c", lambda e: self._select_tool("circle"))
        self.root.bind("i", lambda e: self._select_tool("picker"))

    def _on_mouse_wheel(self, event):
        if event.delta > 0:
            self.zoom_in()
        elif event.delta < 0:
            self.zoom_out()

    def _get_cell_coords(self, event) -> Optional[Tuple[int, int]]:
        total_w = self.grid_width * self.cell_size
        total_h = self.grid_height * self.cell_size
        offset_x = (self.canvas.winfo_width() - total_w) // 2
        offset_y = (self.canvas.winfo_height() - total_h) // 2

        cx = (event.x - offset_x) // self.cell_size
        cy = (event.y - offset_y) // self.cell_size

        if 0 <= cx < self.grid_width and 0 <= cy < self.grid_height:
            return cx, cy
        return None

    def _on_mouse_hover(self, event):
        coords = self._get_cell_coords(event)
        if coords:
            self.lbl_coords.config(text=f"X: {coords[0]} | Y: {coords[1]}")
        else:
            self.lbl_coords.config(text="X: - | Y: -")

    def _on_canvas_press(self, event):
        coords = self._get_cell_coords(event)
        if not coords:
            return
        cx, cy = coords
        self._save_undo_state()

        if self.current_tool in ("pencil", "eraser", "picker", "fill"):
            self._apply_direct_tool(cx, cy)
        else:
            # Şekil araçları (line, rect, rect_filled, circle)
            self.drag_start_coords = (cx, cy)
            self.drag_current_coords = (cx, cy)

    def _on_canvas_motion(self, event):
        coords = self._get_cell_coords(event)
        if not coords:
            return
        cx, cy = coords

        if self.current_tool in ("pencil", "eraser"):
            self._apply_direct_tool(cx, cy)
        elif self.current_tool in ("line", "rect", "rect_filled", "circle"):
            self.drag_current_coords = (cx, cy)
            self.redraw_canvas()

    def _on_canvas_release(self, event):
        if self.current_tool in ("line", "rect", "rect_filled", "circle") and self.drag_start_coords:
            coords = self._get_cell_coords(event)
            if not coords:
                coords = self.drag_current_coords or self.drag_start_coords
            self._bake_shape(self.drag_start_coords, coords)
            self.drag_start_coords = None
            self.drag_current_coords = None
            self.redraw_canvas()
            self._update_code_preview()

    def _apply_direct_tool(self, cx: int, cy: int):
        grid = self.frames[self.current_frame_idx]

        if self.current_tool == "pencil":
            self._set_cell(grid, cx, cy, self.current_char, self.current_color_ansi)
            self.redraw_canvas()
            self._update_code_preview()

        elif self.current_tool == "eraser":
            self._set_cell(grid, cx, cy, " ", "white")
            self.redraw_canvas()
            self._update_code_preview()

        elif self.current_tool == "picker":
            cell = grid[cy][cx]
            if cell["char"] != " ":
                self.current_char = cell["char"]
                self.current_color_ansi = cell["color"]
                self.current_color_hex = COLOR_MAP_ANSI_TO_HEX.get(cell["color"], "#ffffff")
                self._update_active_label()
                self._select_tool("pencil")

        elif self.current_tool == "fill":
            target_char = grid[cy][cx]["char"]
            target_color = grid[cy][cx]["color"]
            new_char = self.current_char
            new_color = self.current_color_ansi

            if target_char == new_char and target_color == new_color:
                return

            queue = [(cx, cy)]
            visited = set()
            while queue:
                x, y = queue.pop(0)
                if (x, y) in visited:
                    continue
                visited.add((x, y))

                if 0 <= x < self.grid_width and 0 <= y < self.grid_height:
                    c = grid[y][x]
                    if c["char"] == target_char and c["color"] == target_color:
                        self._set_cell(grid, x, y, new_char, new_color)
                        queue.append((x + 1, y))
                        queue.append((x - 1, y))
                        queue.append((x, y + 1))
                        queue.append((x, y - 1))

            self.redraw_canvas()
            self._update_code_preview()

    def _set_cell(self, grid: List[List[Dict[str, str]]], x: int, y: int, ch: str, col: str):
        """Hücre değerini ayarlar, simetri modu açıksa ayna pikseli de çizer."""
        grid[y][x] = {"char": ch, "color": col}
        if self.var_symmetry.get():
            mx = self.grid_width - 1 - x
            if 0 <= mx < self.grid_width:
                grid[y][mx] = {"char": ch, "color": col}

    def _bake_shape(self, p0: Tuple[int, int], p1: Tuple[int, int]):
        """Geometrik şekli ızgaraya işler."""
        grid = self.frames[self.current_frame_idx]
        x0, y0 = p0
        x1, y1 = p1

        if self.current_tool == "line":
            pts = bresenham_line(x0, y0, x1, y1)
        elif self.current_tool == "rect":
            pts = get_rect_points(x0, y0, x1, y1, filled=False)
        elif self.current_tool == "rect_filled":
            pts = get_rect_points(x0, y0, x1, y1, filled=True)
        elif self.current_tool == "circle":
            pts = get_ellipse_points(x0, y0, x1, y1)
        else:
            pts = []

        for px, py in pts:
            if 0 <= px < self.grid_width and 0 <= py < self.grid_height:
                self._set_cell(grid, px, py, self.current_char, self.current_color_ansi)

    # --------------------------------------------------------------------------
    # TUVAL ÇİZİMİ (REDRAW CANVAS)
    # --------------------------------------------------------------------------

    def redraw_canvas(self):
        self.canvas.delete("all")
        w_px = self.canvas.winfo_width()
        h_px = self.canvas.winfo_height()
        if w_px <= 1 or h_px <= 1:
            return

        total_w = self.grid_width * self.cell_size
        total_h = self.grid_height * self.cell_size
        offset_x = (w_px - total_w) // 2
        offset_y = (h_px - total_h) // 2

        # 1. Izgara Arka Planı
        self.canvas.create_rectangle(
            offset_x, offset_y, offset_x + total_w, offset_y + total_h,
            fill="#181818", outline="#3e3e42", width=2
        )

        # 2. Soğan Zarı (Onion Skinning - Bir önceki kareyi soluk göster)
        if self.onion_skin_enabled and self.current_frame_idx > 0:
            prev_grid = self.frames[self.current_frame_idx - 1]
            for y in range(self.grid_height):
                for x in range(self.grid_width):
                    prev_cell = prev_grid[y][x]
                    if prev_cell["char"] != " ":
                        x1 = offset_x + x * self.cell_size
                        y1 = offset_y + y * self.cell_size
                        self.canvas.create_text(
                            x1 + self.cell_size // 2, y1 + self.cell_size // 2,
                            text=prev_cell["char"], fill="#383838",
                            font=("Consolas", max(7, int(self.cell_size * 0.7)), "bold")
                        )

        # 3. Mevcut Kare Hücreleri
        curr_grid = self.frames[self.current_frame_idx]
        grid_outline_col = "#252525" if self.show_grid_lines else ""

        for y in range(self.grid_height):
            for x in range(self.grid_width):
                x1 = offset_x + x * self.cell_size
                y1 = offset_y + y * self.cell_size
                x2 = x1 + self.cell_size
                y2 = y1 + self.cell_size

                if self.show_grid_lines:
                    self.canvas.create_rectangle(x1, y1, x2, y2, outline=grid_outline_col, width=1)

                cell = curr_grid[y][x]
                if cell["char"] != " ":
                    hex_color = COLOR_MAP_ANSI_TO_HEX.get(cell["color"], "#ffffff")
                    self.canvas.create_text(
                        x1 + self.cell_size // 2, y1 + self.cell_size // 2,
                        text=cell["char"], fill=hex_color,
                        font=("Consolas", max(7, int(self.cell_size * 0.7)), "bold")
                    )

        # 4. Etkileşimli Şekil Önizlemesi (Sürükleme anında)
        if self.drag_start_coords and self.drag_current_coords:
            p0 = self.drag_start_coords
            p1 = self.drag_current_coords
            if self.current_tool == "line":
                pts = bresenham_line(p0[0], p0[1], p1[0], p1[1])
            elif self.current_tool == "rect":
                pts = get_rect_points(p0[0], p0[1], p1[0], p1[1], filled=False)
            elif self.current_tool == "rect_filled":
                pts = get_rect_points(p0[0], p0[1], p1[0], p1[1], filled=True)
            elif self.current_tool == "circle":
                pts = get_ellipse_points(p0[0], p0[1], p1[0], p1[1])
            else:
                pts = []

            for px, py in pts:
                if 0 <= px < self.grid_width and 0 <= py < self.grid_height:
                    x1 = offset_x + px * self.cell_size
                    y1 = offset_y + py * self.cell_size
                    # Önizleme hücresi (yarı saydam / vurgulu)
                    self.canvas.create_rectangle(x1, y1, x1 + self.cell_size, y1 + self.cell_size, outline="#fffa65", width=1)
                    self.canvas.create_text(
                        x1 + self.cell_size // 2, y1 + self.cell_size // 2,
                        text=self.current_char, fill=self.current_color_hex,
                        font=("Consolas", max(7, int(self.cell_size * 0.7)), "bold")
                    )

        # 5. Ayna Çizgisi (Symmetry Indicator)
        if self.var_symmetry.get():
            center_x = offset_x + (self.grid_width * self.cell_size) // 2
            self.canvas.create_line(
                center_x, offset_y, center_x, offset_y + total_h,
                fill="#56cfe1", dash=(4, 4), width=1
            )

    # --------------------------------------------------------------------------
    # ZAMAN ÇİZELGESİ İŞLEMLERİ
    # --------------------------------------------------------------------------

    def select_frame(self, index: int):
        self.current_frame_idx = index
        self._refresh_timeline_buttons()
        self.redraw_canvas()

    def add_frame(self):
        self._save_undo_state()
        new_grid = self._create_empty_grid()
        self.frames.append(new_grid)
        self.current_frame_idx = len(self.frames) - 1
        self._refresh_timeline_buttons()
        self.redraw_canvas()
        self._update_code_preview()

    def duplicate_frame(self):
        self._save_undo_state()
        curr_grid = self.frames[self.current_frame_idx]
        new_grid = [
            [dict(cell) for cell in row]
            for row in curr_grid
        ]
        self.frames.insert(self.current_frame_idx + 1, new_grid)
        self.current_frame_idx += 1
        self._refresh_timeline_buttons()
        self.redraw_canvas()
        self._update_code_preview()

    def delete_frame(self):
        if len(self.frames) <= 1:
            messagebox.showinfo("Bilgi", "Animasyonda en az bir kare bulunmalıdır.")
            return
        self._save_undo_state()
        del self.frames[self.current_frame_idx]
        if self.current_frame_idx >= len(self.frames):
            self.current_frame_idx = len(self.frames) - 1
        self._refresh_timeline_buttons()
        self.redraw_canvas()
        self._update_code_preview()

    def clear_current_frame(self):
        self._save_undo_state()
        self.frames[self.current_frame_idx] = self._create_empty_grid()
        self.redraw_canvas()
        self._update_code_preview()

    # --------------------------------------------------------------------------
    # ANİMASYON CANLI ÖNİZLEME DÖNGÜSÜ
    # --------------------------------------------------------------------------

    def _start_animation_loop(self):
        self._tick_preview()

    def _tick_preview(self):
        if self.is_anim_playing and self.frames:
            self.preview_frame_idx = (self.preview_frame_idx + 1) % len(self.frames)
            self._render_preview_frame(self.preview_frame_idx)

        delay_ms = max(40, int(1000 / max(1, self.animation_fps)))
        self.anim_timer_id = self.root.after(delay_ms, self._tick_preview)

    def _render_preview_frame(self, frame_idx: int):
        self.preview_canvas.delete("all")
        if not self.frames:
            return

        grid = self.frames[frame_idx]
        cw = self.preview_canvas.winfo_width()
        ch = self.preview_canvas.winfo_height()
        if cw <= 1 or ch <= 1:
            cw, ch = 190, 190

        p_cell = min(cw // self.grid_width, ch // self.grid_height)
        start_x = (cw - self.grid_width * p_cell) // 2
        start_y = (ch - self.grid_height * p_cell) // 2

        for y in range(self.grid_height):
            for x in range(self.grid_width):
                cell = grid[y][x]
                if cell["char"] != " ":
                    hex_color = COLOR_MAP_ANSI_TO_HEX.get(cell["color"], "#ffffff")
                    px = start_x + x * p_cell + p_cell // 2
                    py = start_y + y * p_cell + p_cell // 2
                    self.preview_canvas.create_text(
                        px, py, text=cell["char"], fill=hex_color,
                        font=("Consolas", max(6, int(p_cell * 0.75)), "bold")
                    )

        self.preview_canvas.create_text(
            10, 10, text=f"Kare {frame_idx + 1}/{len(self.frames)}",
            fill="#888888", anchor="nw", font=("Segoe UI", 8)
        )

    def _toggle_animation_playback(self):
        self.is_anim_playing = not self.is_anim_playing
        self.btn_play_pause.config(text="▶ Oynat" if not self.is_anim_playing else "⏸ Durdur")

    def _on_fps_change(self):
        try:
            self.animation_fps = int(self.spin_fps.get())
            self._update_code_preview()
        except ValueError:
            pass

    # --------------------------------------------------------------------------
    # KOD ÜRETİMİ VE PROJE AKTARIMI
    # --------------------------------------------------------------------------

    def generate_surascript_code(self, format_type: Optional[str] = None) -> str:
        """
        SuraScript kodunu üretir.
        format_type: 'classic' veya 'dot_notation'
        Varsayılan: self.export_format_var değeri (varsayılan 'classic').
        """
        if format_type is None:
            format_type = getattr(self, "export_format_var", None)
            format_type = format_type.get() if format_type else "classic"

        asset_name = self.asset_name_var.get().strip() or "my_asset"
        ticks_per_frame = max(1, int(60 / max(1, self.animation_fps)))
        color = self.current_color_ansi

        if len(self.frames) == 1:
            # Tek Karelik Sprite
            lines = []
            for row in self.frames[0]:
                line_str = "".join(cell["char"] for cell in row).rstrip()
                lines.append(line_str)
            joined_lines = "|".join(lines)

            if format_type == "dot_notation":
                return f'.assets.register.sprite/{asset_name}/"{joined_lines}"/"{color}"\n'
            else:
                return f'ASSETS:REGISTER_SPRITE {asset_name}, "{joined_lines}", "{color}"\n'
        else:
            # Çok Kareli Animasyon
            frame_strings = []
            for grid in self.frames:
                lines = []
                for row in grid:
                    line_str = "".join(cell["char"] for cell in row).rstrip()
                    lines.append(line_str)
                frame_strings.append("|".join(lines))
            full_data = "#".join(frame_strings)

            if format_type == "dot_notation":
                return (
                    f'// {len(self.frames)} Kareli Animasyon: {asset_name}\n'
                    f'.assets.register.animation/{asset_name}/"{full_data}"/{ticks_per_frame}/"{color}"\n'
                )
            else:
                return (
                    f'// {len(self.frames)} Kareli Animasyon: {asset_name}\n'
                    f'ASSETS:REGISTER_ANIMATION {asset_name}, "{full_data}", {ticks_per_frame}, "{color}"\n'
                )

    def _update_code_preview(self):
        code = self.generate_surascript_code()
        self.txt_code_preview.delete("1.0", tk.END)
        self.txt_code_preview.insert("1.0", code)

    def export_to_project(self):
        code = self.generate_surascript_code()
        if self.on_export:
            self.on_export(code)
            messagebox.showinfo("Başarılı", "Asset SuraScript koduna dönüştürüldü ve açık olan projeye eklendi!")
        else:
            self.root.clipboard_clear()
            self.root.clipboard_append(code)
            messagebox.showinfo("Panoya Kopyalandı", "SuraScript kodu panoya kopyalandı! Projenize yapıştırabilirsiniz.")

    # --------------------------------------------------------------------------
    # DOSYA DIŞA AKTARIMLARI (PNG, ANIMATED GIF, SPRITESHEET, SART)
    # --------------------------------------------------------------------------

    def export_as_png(self, save_path: str, scale: int = 4) -> str:
        """Aktif kareyi yüksek çözünürlüklü şeffaf PNG olarak dışa aktarır."""
        from PIL import Image
        img = Image.new("RGBA", (self.grid_width * scale, self.grid_height * scale), (0, 0, 0, 0))
        pixels = img.load()
        grid = self.frames[self.current_frame_idx]

        for y in range(self.grid_height):
            for x in range(self.grid_width):
                cell = grid[y][x]
                if cell["char"] != " ":
                    hex_col = COLOR_MAP_ANSI_TO_HEX.get(cell["color"], "#ffffff")
                    r = int(hex_col[1:3], 16)
                    g = int(hex_col[3:5], 16)
                    b = int(hex_col[5:7], 16)
                    for sy in range(scale):
                        for sx in range(scale):
                            pixels[x * scale + sx, y * scale + sy] = (r, g, b, 255)

        img.save(save_path, "PNG")
        return save_path

    def export_as_png_dialog(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG Görsel Dosyası", "*.png"), ("Tüm Dosyalar", "*.*")],
            initialfile=f"{self.asset_name_var.get().strip() or 'sprite'}.png"
        )
        if not path:
            return
        self.export_as_png(path, scale=6)
        messagebox.showinfo("Başarılı", f"Piksel varlığı PNG olarak kaydedildi:\n{os.path.basename(path)}")

    def export_as_animated_gif(self, save_path: str, scale: int = 6) -> str:
        """Tüm kareleri döngülü animasyonlu GIF dosyası olarak kaydeder."""
        from PIL import Image
        pil_frames = []
        duration_ms = max(40, int(1000 / max(1, self.animation_fps)))

        for grid in self.frames:
            img = Image.new("RGBA", (self.grid_width * scale, self.grid_height * scale), (20, 20, 20, 255))
            pixels = img.load()
            for y in range(self.grid_height):
                for x in range(self.grid_width):
                    cell = grid[y][x]
                    if cell["char"] != " ":
                        hex_col = COLOR_MAP_ANSI_TO_HEX.get(cell["color"], "#ffffff")
                        r = int(hex_col[1:3], 16)
                        g = int(hex_col[3:5], 16)
                        b = int(hex_col[5:7], 16)
                        for sy in range(scale):
                            for sx in range(scale):
                                pixels[x * scale + sx, y * scale + sy] = (r, g, b, 255)
            pil_frames.append(img.convert("RGB"))

        if pil_frames:
            pil_frames[0].save(
                save_path,
                save_all=True,
                append_images=pil_frames[1:],
                duration=duration_ms,
                loop=0,
                optimize=False
            )
        return save_path

    def export_gif_dialog(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".gif",
            filetypes=[("Animasyonlu GIF Dosyası", "*.gif"), ("Tüm Dosyalar", "*.*")],
            initialfile=f"{self.asset_name_var.get().strip() or 'anim'}.gif"
        )
        if not path:
            return
        self.export_as_animated_gif(path, scale=6)
        messagebox.showinfo("Başarılı", f"Animasyonlu GIF başarıyla kaydedildi:\n{os.path.basename(path)}")

    def export_as_spritesheet(self, save_path: str, scale: int = 4) -> str:
        """Tüm kareleri yan yana yatay Sprite Sheet PNG olarak dışa aktarır."""
        from PIL import Image
        num_frames = len(self.frames)
        fw = self.grid_width * scale
        fh = self.grid_height * scale
        sheet = Image.new("RGBA", (fw * num_frames, fh), (0, 0, 0, 0))
        sheet_pixels = sheet.load()

        for f_idx, grid in enumerate(self.frames):
            frame_offset_x = f_idx * fw
            for y in range(self.grid_height):
                for x in range(self.grid_width):
                    cell = grid[y][x]
                    if cell["char"] != " ":
                        hex_col = COLOR_MAP_ANSI_TO_HEX.get(cell["color"], "#ffffff")
                        r = int(hex_col[1:3], 16)
                        g = int(hex_col[3:5], 16)
                        b = int(hex_col[5:7], 16)
                        for sy in range(scale):
                            for sx in range(scale):
                                px = frame_offset_x + x * scale + sx
                                py = y * scale + sy
                                sheet_pixels[px, py] = (r, g, b, 255)

        sheet.save(save_path, "PNG")
        return save_path

    def export_spritesheet_dialog(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("Sprite Sheet PNG", "*.png"), ("Tüm Dosyalar", "*.*")],
            initialfile=f"{self.asset_name_var.get().strip() or 'spritesheet'}_sheet.png"
        )
        if not path:
            return
        self.export_as_spritesheet(path, scale=4)
        messagebox.showinfo("Başarılı", f"Sprite Sheet (Kare Dizisi) kaydedildi:\n{os.path.basename(path)}")

    def save_asset_file(self):
        """Projeyi .sart veya JSON olarak kaydeder."""
        path = filedialog.asksaveasfilename(
            defaultextension=".sart",
            filetypes=[("SuraScript Art Dosyası", "*.sart"), ("JSON Dosyası", "*.json"), ("Tüm Dosyalar", "*.*")]
        )
        if not path:
            return
        data = {
            "name": self.asset_name_var.get(),
            "width": self.grid_width,
            "height": self.grid_height,
            "fps": self.animation_fps,
            "frames": self.frames
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        messagebox.showinfo("Kaydedildi", f"Asset kaydedildi:\n{os.path.basename(path)}")

    def load_asset_file(self):
        """Kaydedilmiş .sart veya JSON projesini açar."""
        path = filedialog.askopenfilename(
            filetypes=[("SuraScript Art Dosyası", "*.sart"), ("JSON Dosyası", "*.json"), ("Tüm Dosyalar", "*.*")]
        )
        if not path:
            return
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self._save_undo_state()
        self.asset_name_var.set(data.get("name", "asset"))
        self.grid_width = data.get("width", 16)
        self.grid_height = data.get("height", 16)
        self.animation_fps = data.get("fps", 6)
        self.size_combo.set(f"{self.grid_width}x{self.grid_height}")
        self.frames = data.get("frames", [self._create_empty_grid()])
        self.current_frame_idx = 0

        self.spin_fps.delete(0, tk.END)
        self.spin_fps.insert(0, str(self.animation_fps))

        self._refresh_timeline_buttons()
        self.redraw_canvas()
        self._update_code_preview()


def launch_pixel_editor(on_export: Optional[Callable[[str], None]] = None):
    root = tk.Tk()
    app = SuraScriptPixelEditor(root, on_export=on_export)
    root.mainloop()


if __name__ == "__main__":
    launch_pixel_editor()
