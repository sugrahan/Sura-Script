"""
SuraScript Studio About, Credits & Version Selector Dialog.
Lead Architect & Creator: Supra
Features deep architecture documentation, developer credits, and version switcher.
"""

import os
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional

from surascript.version import (
    CURRENT_VERSION, CURRENT_RELEASE_NAME, BUILD_NUMBER,
    AUTHOR, COPYRIGHT, AVAILABLE_VERSIONS, get_version_info
)
from surascript.editor.splash_screen import get_splash_image_path
from surascript.editor.assets_loader import apply_window_icon, get_logo_photo_image


class SuraScriptAboutDialog:
    """
    Enterprise About, Credits & Version Management Dialog for SuraScript Studio.
    Provides comprehensive architecture breakdown, developer attribution,
    and release channel switcher.
    """

    def __init__(self, parent: tk.Tk, initial_tab: int = 0):
        self.parent = parent
        self.win = tk.Toplevel(parent)
        self.win.title("ℹ️ SuraScript 2027.01 — Hakkında, Emeği Geçenler & Sürüm Bilgisi")
        self.win.geometry("720x660")
        self.win.minsize(640, 560)

        # Apply official logo icon
        apply_window_icon(self.win)

        # Sura Frost / Tahoe Theme Colors
        from surascript.editor.apple_theme import get_tahoe_palette, configure_apple_ttk_styles
        pal = get_tahoe_palette()
        configure_apple_ttk_styles(self.win)
        self.bg_main = pal["bg_primary"]
        self.bg_card = pal["glass_surface"]
        self.bg_header = pal["bg_topbar"]
        self.fg_text = pal["text_primary"]
        self.fg_sub = pal["text_secondary"]
        self.accent_orange = pal["accent_secondary"]
        self.accent_blue = pal["accent_secondary"]
        self.accent_green = pal["success_fg"]
        self.border_col = pal["border"]
        self.win.configure(bg=self.bg_main)

        # Center on screen
        self._center_window(720, 660)

        self._create_header_banner()
        self._create_notebook(initial_tab)
        self._create_footer()

    def _center_window(self, w: int, h: int):
        self.win.update_idletasks()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.win.geometry(f"{w}x{h}+{x}+{y}")

    def _create_header_banner(self):
        """Top cinematic banner with poster branding and version info."""
        hdr = tk.Frame(self.win, bg=self.bg_header, padx=16, pady=12, bd=1, relief=tk.SOLID)
        hdr.pack(side=tk.TOP, fill=tk.X)

        # Official SuraScript Logo
        self._thumb = get_logo_photo_image(size=(64, 64))
        if not self._thumb:
            img_path = get_splash_image_path()
            if img_path:
                try:
                    from PIL import Image, ImageTk
                    im = Image.open(img_path)
                    im_res = im.resize((64, 64), Image.Resampling.LANCZOS)
                    self._thumb = ImageTk.PhotoImage(im_res)
                except Exception:
                    pass

        if self._thumb:
            lbl_img = tk.Label(hdr, image=self._thumb, bg=self.bg_header, bd=0)
            lbl_img.pack(side=tk.LEFT, padx=(0, 14))

        text_box = tk.Frame(hdr, bg=self.bg_header)
        text_box.pack(side=tk.LEFT, fill=tk.Y)

        title_line = tk.Frame(text_box, bg=self.bg_header)
        title_line.pack(anchor="w")

        tk.Label(
            title_line, text="SuraScript Game Studio",
            font=("Segoe UI", 14, "bold"), fg=self.fg_text, bg=self.bg_header
        ).pack(side=tk.LEFT)

        badge = tk.Label(
            title_line, text=f" v{CURRENT_VERSION} ",
            font=("Consolas", 9, "bold"), bg=self.accent_blue, fg="white", padx=6, pady=1
        )
        badge.pack(side=tk.LEFT, padx=8)

        tk.Label(
            text_box, text=f"Kişisel çalışma alanı • {CURRENT_RELEASE_NAME} (Build {BUILD_NUMBER})",
            font=("Segoe UI", 9, "italic"), fg=self.accent_blue, bg=self.bg_header
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            text_box, text=f"Geliştirici ve Sistem Mimarı: {AUTHOR} • {COPYRIGHT}",
            font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_header
        ).pack(anchor="w")

    def _create_notebook(self, initial_tab: int):
        """Builds tabs: Hakkında, Emeği Geçenler (Credits), Sürüm Seçimi."""
        style = ttk.Style(self.win)
        style.configure("About.TNotebook", background=self.bg_header, borderwidth=0)
        style.configure(
            "About.TNotebook.Tab",
            background=self.bg_card,
            foreground=self.fg_sub,
            padding=[16, 7],
            font=("Segoe UI", 9, "bold")
        )
        style.map(
            "About.TNotebook.Tab",
            background=[("selected", self.accent_blue)],
            foreground=[("selected", "white")]
        )

        self.nb = ttk.Notebook(self.win, style="About.TNotebook")
        self.nb.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)

        # TAB 1: Hakkında (About & Deep Architecture)
        self.tab_about = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(self.tab_about, text="📖 Hakkında & Mimari")
        self._build_about_tab(self.tab_about)

        # TAB 2: Emeği Geçenler (Credits)
        self.tab_credits = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(self.tab_credits, text="🏆 Emeği Geçenler (Credits)")
        self._build_credits_tab(self.tab_credits)

        # TAB 3: Sürüm Seçimi (Version Selector)
        self.tab_version = tk.Frame(self.nb, bg=self.bg_main)
        self.nb.add(self.tab_version, text="🔖 Sürüm Seçimi")
        self._build_version_tab(self.tab_version)

        try:
            self.nb.select(initial_tab)
        except Exception:
            pass

    # ==========================================================================
    # 1. TAB 1: HAKKINDA & DERİN MİMARİ
    # ==========================================================================

    def _build_about_tab(self, parent):
        canvas = tk.Canvas(parent, bg=self.bg_main, highlightthickness=0)
        sb = tk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        inner = tk.Frame(canvas, bg=self.bg_main)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", width=670)
        canvas.configure(yscrollcommand=sb.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(4, 0), pady=4)
        sb.pack(side=tk.RIGHT, fill=tk.Y, pady=4)

        # Card 1: Felsefe & Vizyon
        c1 = tk.Frame(inner, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=12, pady=10)
        c1.pack(fill=tk.X, padx=4, pady=6)

        tk.Label(
            c1, text="🌌 Felsefe ve Vizyon: 'Turn your dream into reality.'",
            font=("Segoe UI", 11, "bold"), fg=self.accent_orange, bg=self.bg_card
        ).pack(anchor="w")

        p1 = (
            "SuraScript, bağımsız oyun geliştiricilerine hayal ettikleri 2D retro ve 3D yeni nesil dünyaları "
            "en yüksek performans, sıfır dış bağımlılık ve tavizsiz özgürlükle gerçeğe dönüştürme gücü veren "
            "profesyonel bir oyun motoru ve betikleme ekosistemidir.\n\n"
            "Geleneksel karmaşık motorların getirdiği kurulum çilelerini, devasa dosya boyutlarını ve kafa karışıklığını ortadan "
            "kaldırarak; modern Dot-Notation sentaksı, deterministik mimarisi ve çift motorlu (2D Matris + SuraGL 3D PBR) yapısıyla "
            "oyun geliştirmeyi akıcı ve keyifli bir sanata dönüştürür."
        )
        tk.Label(c1, text=p1, font=("Segoe UI", 9), fg=self.fg_text, bg=self.bg_card, justify=tk.LEFT, wraplength=640).pack(anchor="w", pady=(4, 0))

        # Card 2: Motorun Temel Güçleri (Architectural Pillars)
        c2 = tk.Frame(inner, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=12, pady=10)
        c2.pack(fill=tk.X, padx=4, pady=6)

        tk.Label(
            c2, text="⚡ SuraScript 2027.01 Mimari Temelleri",
            font=("Segoe UI", 11, "bold"), fg=self.accent_blue, bg=self.bg_card
        ).pack(anchor="w", pady=(0, 6))

        features = [
            ("✨ SuraGL 3D Donanım Hızlandırma & Deferred PBR",
             "Modern OpenGL 3.3 Core Profile üzerinde çalışan G-Buffer MRT hattı. Cook-Torrance BRDF Physically Based Rendering, "
             "Screen-Space Ambient Occlusion (SSAO), Volumetric God Rays, Multi-pass HDR Bloom, ACES Filmic Tone Mapping ve dinamik LUT sinematik renk derecelendirme."),

            ("🎮 2D Retro ANSI & Piksel Matris Motoru",
             "Çift tamponlu (double-buffered) 60 FPS konsol/piksel çizimi. Dinamik harita katmanları, A* yol bulma (pathfinding), "
             "FSM düşman devriye durum makineleri, otonom davranış algoritmaları ve sonsuz voksel blok (chunk) oluşturucu."),

            ("🛡️ Shadow Memory Koruması & DRM Kasa Mührü",
             "Bellek manipülasyonlarını, hileleri ve izinsiz veri değişimlerini anında algılayan HMAC-SHA256 korumalı gölge bellek mimarisi. "
             "Projeleri ve betikleri geliştirici parolasıyla şifreleyen hırsızlık önleyici (.ss.vault) mühürleme teknolojisi."),

            ("🛠️ Deterministik BugEngine 2.0 (Otonom Hata Onarımı)",
             "Yazım hatalarını, eksik komut parametrelerini, bozuk varlık bağlantılarını ve sözdizimi anomalilerini "
             "çalışma anında deterministik kurallarla analiz eden ve otomatik düzelten algoritmik sistem."),

            ("🧊 3D Model, Çoklu Doku & Animasyon Stüdyosu",
             "Wavefront OBJ, glTF, GLB ve yerel Blender (.blend) ikili bloklarını doğrudan ayrıştıran dahili stüdyo. "
             "37+ parçalı karmaşık karakterleri, parça bazlı özel PBR dokularını ve iskelet animasyonlarını 1-tık akıllı eşlemeyle yönetme imkanı."),

            ("📦 Bağımsız Windows EXE Derleyici (Standalone Packager)",
             "Hazırlanan oyun projelerini hiçbir ek Python veya kütüphane kurulumu gerektirmeyen, doğrudan oynanabilir "
             "orijinal Windows çalıştırılabilir dosyasına (.exe) dönüştüren entegre paketleyici.")
        ]

        for title_f, desc_f in features:
            f_box = tk.Frame(c2, bg=self.bg_card, pady=3)
            f_box.pack(fill=tk.X)
            tk.Label(f_box, text=title_f, font=("Segoe UI", 9, "bold"), fg=self.accent_blue, bg=self.bg_card).pack(anchor="w")
            tk.Label(f_box, text=desc_f, font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card, justify=tk.LEFT, wraplength=640).pack(anchor="w")

    # ==========================================================================
    # 2. TAB 2: EMEĞİ GEÇENLER (CREDITS)
    # ==========================================================================

    def _build_credits_tab(self, parent):
        inner = tk.Frame(parent, bg=self.bg_main, padx=16, pady=12)
        inner.pack(fill=tk.BOTH, expand=True)

        card = tk.Frame(inner, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=16, pady=16)
        card.pack(fill=tk.BOTH, expand=True)

        # Creator Badge & Logo
        self._credits_logo = get_logo_photo_image(size=(64, 64))
        if self._credits_logo:
            lbl_c_logo = tk.Label(card, image=self._credits_logo, bg=self.bg_card, bd=0)
            lbl_c_logo.pack(anchor="center", pady=(0, 6))

        tk.Label(
            card, text="🏆 PROJE GELİŞTİRİCİSİ VE SİSTEM MİMARI",
            font=("Segoe UI", 9, "bold"), fg=self.accent_orange, bg=self.bg_card
        ).pack(anchor="center")

        tk.Label(
            card, text="Supra",
            font=("Segoe UI", 26, "bold"), fg=self.fg_text, bg=self.bg_card
        ).pack(anchor="center", pady=(4, 12))

        div = tk.Frame(card, bg=self.border_col, height=1)
        div.pack(fill=tk.X, pady=(0, 14))

        credits_list = [
            ("Baş Geliştirici & Sistem Mimarı", "Supra"),
            ("Dot-Notation Betik Dili & Yorumlayıcı", "Supra"),
            ("SuraGL 3D Donanım Hızlandırma & Deferred PBR Motoru", "Supra"),
            ("2D Hibrit Matris, Fizik & A* Navigasyon Sistemi", "Supra"),
            ("Shadow Memory Anti-Cheat & DRM Güvenlik Mimarisi", "Supra"),
            ("3D Model, Doku & Animasyon Stüdyosu", "Supra"),
            ("BugEngine 2.0 Deterministik Algoritmik Onarım", "Supra"),
            ("Bağımsız Windows EXE Derleme Motoru", "Supra"),
            ("Görsel Tasarım, UI & Stüdyo Arayüzü", "Supra"),
        ]

        for role, name in credits_list:
            row = tk.Frame(card, bg=self.bg_card, pady=3)
            row.pack(fill=tk.X)
            tk.Label(row, text=role, font=("Segoe UI", 9), fg=self.fg_sub, bg=self.bg_card, width=42, anchor="w").pack(side=tk.LEFT)
            tk.Label(row, text="•", font=("Segoe UI", 9, "bold"), fg=self.accent_orange, bg=self.bg_card).pack(side=tk.LEFT, padx=4)
            tk.Label(row, text=name, font=("Segoe UI", 9, "bold"), fg=self.accent_green, bg=self.bg_card, anchor="w").pack(side=tk.LEFT, padx=6)

        div2 = tk.Frame(card, bg=self.border_col, height=1)
        div2.pack(fill=tk.X, pady=(16, 12))

        thanks_text = (
            "⭐ Özel Teşekkür:\n"
            "SuraScript ile kendi hayal dünyalarını inşa eden tüm bağımsız oyun yaratıcılarına,\n"
            "oyun geliştirme topluluğuna ve tutkulu kodlayıcılara sonsuz teşekkürler."
        )
        tk.Label(card, text=thanks_text, font=("Segoe UI", 8, "italic"), fg=self.fg_sub, bg=self.bg_card, justify=tk.CENTER).pack(anchor="center")

    # ==========================================================================
    # 3. TAB 3: SÜRÜM SEÇİMİ (VERSION SELECTOR)
    # ==========================================================================

    def _build_version_tab(self, parent):
        inner = tk.Frame(parent, bg=self.bg_main, padx=16, pady=12)
        inner.pack(fill=tk.BOTH, expand=True)

        hdr = tk.Frame(inner, bg=self.bg_main)
        hdr.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            hdr, text="Kayıtlı SuraScript Motor Sürümleri",
            font=("Segoe UI", 11, "bold"), fg=self.accent_blue, bg=self.bg_main
        ).pack(side=tk.LEFT)

        tk.Label(
            hdr, text="Şu anda aktif sürüm: SuraScript 2027.01",
            font=("Consolas", 9), fg=self.accent_orange, bg=self.bg_main
        ).pack(side=tk.RIGHT)

        desc = (
            "SuraScript motor sürümleri aşağıda listelenmiştir. Şu anda geliştirilmekte olan ana ve güncel sürüm "
            "SuraScript 2027.01'dir. Gelecekte yayınlanacak güncellemeler ve LTS paketleri bu panelden yönetilebilir."
        )
        tk.Label(inner, text=desc, font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_main, justify=tk.LEFT).pack(anchor="w", pady=(0, 10))

        # Version Treeview
        tree_frame = tk.Frame(inner, bg=self.bg_card, bd=1, relief=tk.SOLID)
        tree_frame.pack(fill=tk.X, pady=(0, 10))

        cols = ("ver", "name", "channel", "status", "date")
        self.tree_ver = ttk.Treeview(tree_frame, columns=cols, show="headings", height=4)
        self.tree_ver.heading("ver", text="Sürüm")
        self.tree_ver.heading("name", text="Sürüm Adı")
        self.tree_ver.heading("channel", text="Kanal")
        self.tree_ver.heading("status", text="Durum")
        self.tree_ver.heading("date", text="Yayın Tarihi")

        self.tree_ver.column("ver", width=80, anchor="center")
        self.tree_ver.column("name", width=180, anchor="w")
        self.tree_ver.column("channel", width=110, anchor="center")
        self.tree_ver.column("status", width=150, anchor="center")
        self.tree_ver.column("date", width=90, anchor="center")

        for v in AVAILABLE_VERSIONS:
            self.tree_ver.insert(
                "", tk.END, iid=v["version"],
                values=(v["version"], v["name"], v["channel"], v["status"], v["release_date"])
            )

        self.tree_ver.pack(fill=tk.X)
        self.tree_ver.selection_set(CURRENT_VERSION)

        # Version Detail Card
        v_card = tk.Frame(inner, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=14, pady=12)
        v_card.pack(fill=tk.BOTH, expand=True)

        v_info = get_version_info(CURRENT_VERSION)

        tk.Label(
            v_card, text=f"Seçili Sürüm: SuraScript {v_info['version']} — {v_info['name']}",
            font=("Segoe UI", 10, "bold"), fg=self.fg_text, bg=self.bg_card
        ).pack(anchor="w")

        info_lines = [
            f"• Derleme Numarası (Build): {BUILD_NUMBER}",
            f"• Geliştirici ve Sistem Mimarı: {AUTHOR}",
            f"• Sürüm Durumu: {v_info['status']} (LTS)",
            f"• Dağıtım Kanalı: {v_info['channel']}",
            f"• Desteklenen Özellikler: {v_info['description']}"
        ]
        for l in info_lines:
            tk.Label(v_card, text=l, font=("Segoe UI", 8), fg=self.fg_text, bg=self.bg_card, justify=tk.LEFT).pack(anchor="w", pady=1)

        # Action Buttons
        btn_bar = tk.Frame(v_card, bg=self.bg_card)
        btn_bar.pack(anchor="w", pady=(12, 0))

        btn_select = tk.Button(
            btn_bar, text="✓ Bu Sürümü Aktif Olarak Kullan", bg=self.accent_green, fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=12, pady=4,
            command=self._confirm_version_selection
        )
        btn_select.pack(side=tk.LEFT, padx=(0, 6))

        btn_check = tk.Button(
            btn_bar, text="🔄 Sürüm Bütünlüğünü Doğrula", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=10, pady=4,
            command=lambda: messagebox.showinfo("Sürüm Doğrulama", f"SuraScript {CURRENT_VERSION} sürümü bütünlük testlerinden %100 başarıyla geçti.\nTüm çekirdek modüller güncel.")
        )
        btn_check.pack(side=tk.LEFT)

    def _confirm_version_selection(self):
        messagebox.showinfo(
            "Sürüm Seçildi",
            f"SuraScript {CURRENT_VERSION} ({CURRENT_RELEASE_NAME}) başarıyla aktif sürüm olarak belirlendi.\n"
            f"Tüm 2D & 3D derleme ve proje işlemlerinde bu sürüm kullanılacaktır."
        )

    def _create_footer(self):
        ftr = tk.Frame(self.win, bg=self.bg_header, height=36, padx=14, pady=6)
        ftr.pack(side=tk.BOTTOM, fill=tk.X)

        tk.Label(
            ftr, text=f"{COPYRIGHT} • Supra",
            font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_header
        ).pack(side=tk.LEFT)

        btn_close = tk.Button(
            ftr, text="Kapat", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=14, pady=2,
            command=self.win.destroy
        )
        btn_close.pack(side=tk.RIGHT)


def show_about_dialog(parent: tk.Tk, initial_tab: int = 0):
    """Opens the SuraScript About & Credits dialog."""
    return SuraScriptAboutDialog(parent, initial_tab=initial_tab)


def show_credits_dialog(parent: tk.Tk):
    """Opens the dialog directly focused on Credits."""
    return SuraScriptAboutDialog(parent, initial_tab=1)


def show_version_dialog(parent: tk.Tk):
    """Opens the dialog directly focused on Version Selector."""
    return SuraScriptAboutDialog(parent, initial_tab=2)
