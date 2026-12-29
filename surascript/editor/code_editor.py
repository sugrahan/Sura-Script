"""
SuraScript Studio: Modern Tkinter-Based IDE and Code Editor with 2D & 3D Assets Hub.
Features syntax highlighting for dot-notation commands, line numbers,
integrated output console, 2D/3D Assets Tab, Pixel Art Studio integration,
and direct F5 execution with automatic 2D/3D detection.
"""

import os
import sys
import threading
import io
import re
import shutil
import subprocess
import time
import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from typing import Optional, List, Dict, Any, Callable

# Adjust path for internal execution
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from surascript.config import settings_mgr
from surascript.engine.runner import SuraScriptRunner
from surascript.engine.commands import commands_hub
from surascript.editor.pixel_editor import SuraScriptPixelEditor
from surascript.editor.exe_builder import SuraScriptExeBuilder
from surascript.editor.project_manager import ProjectManager
from surascript.editor.model_editor import SuraScriptModelEditor
from surascript.editor.assets_loader import apply_window_icon
from surascript.editor.sura_intelligence_panel import SuraIntelligencePanel
from surascript.editor.live_preview import LiveScriptPreviewPanel
from surascript.engine.sura_intelligence import sura_intelligence

_SYNTAX_PATTERNS = [
    ("comment", re.compile(r'(//|#).*$', re.MULTILINE)),
    ("string", re.compile(r'"[^"\n]*"|\'[^\'\n]*\'')),
    ("dot_cmd", re.compile(r'\.[a-zA-Z0-9_\.]+')),
    ("cmd_cat", re.compile(r'\b(GAMEPLAY|ASSETS|MUSIC|IMAGE|ENGINE2D|INPUT|ENEMY|UI|SURAGL):[A-Z0-9_]+\b')),
    ("keyword", re.compile(r'\b(LABEL|GOTO|CALL|RETURN|SLEEP|EXIT|VAR)\b')),
    ("variable", re.compile(r'\$[a-zA-Z0-9_]+')),
    ("number", re.compile(r'\b\d+(\.\d+)?\b')),
]


class SuraScriptCodeEditor:
    """SuraScript Game Studio GUI IDE with Integrated 2D/3D Assets Hub."""

    def __init__(self, root: tk.Tk):
        self.root = root
        apply_window_icon(self.root)
        self.root.title("Sura Script Studio 2027.01")
        self.root.geometry("1440x900")
        self.root.minsize(1120, 680)

        self.current_file: Optional[str] = None
        self.active_project: Optional[Dict] = None
        self.runner: Optional[SuraScriptRunner] = None
        self.project_engine_mode: str = "2d"
        self._mode_locked_by_project: bool = False
        self.tools_menu: Optional[tk.Menu] = None
        self.btn_toolbar_pixel: Optional[tk.Button] = None
        self.btn_toolbar_suragl: Optional[tk.Button] = None
        self.btn_toolbar_model: Optional[tk.Button] = None
        self.btn_toolbar_map: Optional[tk.Button] = None
        self.btn_mode_pill: Optional[tk.Button] = None
        self.btn_asset_pixel: Optional[tk.Button] = None
        self.btn_asset_3d: Optional[tk.Button] = None
        self._toolbar_frame: Optional[tk.Frame] = None

        # Advanced Project Assets Studio State
        self.assets_dock_mode = settings_mgr.get("general", "assets_panel_dock", "right")
        self.floating_assets_win: Optional[tk.Toplevel] = None
        self.active_asset_filter_category = "all"
        self.asset_search_text = ""
        self.selected_asset_data: Optional[Dict[str, Any]] = None
        self.category_count_badges: Dict[str, tk.Label] = {}
        self.category_buttons: Dict[str, tk.Button] = {}
        self.assets_tree: Optional[ttk.Treeview] = None
        self.intelligence_panel: Optional[SuraIntelligencePanel] = None
        self.live_preview_panel: Optional[LiveScriptPreviewPanel] = None
        self.right_sidebar_nb: Optional[ttk.Notebook] = None
        self.tahoe_topbar = None
        self.tahoe_sidebar = None
        self.home_dashboard = None
        self.code_minimap: Optional[tk.Canvas] = None
        self._minimap_after_id: Optional[str] = None
        self._highlight_after_id: Optional[str] = None
        self._last_line_count: int = -1
        self._autocomplete_win: Optional[tk.Toplevel] = None
        self._autocomplete_items: List[Any] = []

        self._init_theme()
        self._create_menu()
        self._create_toolbar()
        self._create_main_layout()
        self._create_statusbar()
        self._bind_events()
        self._init_syntax_tags()

        # Load default demo script
        self._load_starter_template()
        self.apply_engine_mode("2d", locked=False)

        def _safe_initial_live_refresh():
            try:
                if self.root.winfo_exists() and self.live_preview_panel is not None and self.live_preview_panel.winfo_exists():
                    self.live_preview_panel.refresh_now()
            except Exception:
                pass

        self._initial_live_after_id = self.root.after(150, _safe_initial_live_refresh)
        self._work_time_after_id = None
        self.workspace_shell.bind(
            "<Destroy>",
            self._on_workspace_destroy,
            add="+",
        )

        # Project Effort & Work Time Live Tracker
        self._last_user_activity = time.time()
        self._start_work_time_tracker()

        # Otomatik Kaydetme (Auto-Save) — Ayarlardan okunan süreye göre zamanlanır
        self._autosave_after_id = None   # tk.after() iptal tanıtıcısı
        self._autosave_enabled = False
        self._schedule_autosave()

    def _on_workspace_destroy(self, event=None):
        if event is not None and event.widget is not self.workspace_shell:
            return
        for attr in ("_initial_live_after_id", "_work_time_after_id", "_autosave_after_id", "_highlight_after_id", "_minimap_after_id"):
            aid = getattr(self, attr, None)
            if aid is not None:
                try:
                    self.root.after_cancel(aid)
                except Exception:
                    pass
                setattr(self, attr, None)

    def _init_theme(self):
        from surascript.editor.apple_theme import get_tahoe_palette, configure_apple_ttk_styles
        pal = get_tahoe_palette()
        self.tahoe_pal = pal
        configure_apple_ttk_styles(self.root)
        self.bg_dark = pal["bg_primary"]
        self.bg_secondary = pal["bg_sidebar"]
        self.bg_toolbar = pal["bg_topbar"]
        self.fg_text = pal["text_primary"]
        self.accent_blue = pal["accent_secondary"]
        self.accent_hover = pal["accent_primary"]
        self.line_num_bg = pal["code_bg"]
        self.line_num_fg = pal["text_muted"]

        self.root.configure(bg=self.bg_dark)

    def _create_menu(self):
        menubar = tk.Menu(self.root, bg=self.bg_toolbar, fg=self.fg_text)

        # File Menu
        file_menu = tk.Menu(menubar, tearoff=0, bg=self.bg_secondary, fg=self.fg_text)
        file_menu.add_command(label="Yeni (Ctrl+N)", command=self.new_file)
        file_menu.add_command(label="Aç... (Ctrl+O)", command=self.open_file)
        file_menu.add_command(label="Kaydet (Ctrl+S)", command=self.save_file)
        file_menu.add_command(label="Farklı Kaydet...", command=self.save_as)
        file_menu.add_separator()
        file_menu.add_command(label="Çıkış", command=self.root.quit)
        menubar.add_cascade(label="Dosya", menu=file_menu)

        # Examples Menu
        example_menu = tk.Menu(menubar, tearoff=0, bg=self.bg_secondary, fg=self.fg_text)
        example_menu.add_command(label="3D SuraGL Zindan & PBR Örneği", command=self.load_suragl_3d_example)
        example_menu.add_command(label="3D Sonsuz Açık Dünya (Dağlar & Ağaçlar)", command=self.load_suragl_infinite_world_example)
        example_menu.add_command(label="3D Boş Skybox Sahnesi (Haritasız)", command=self.load_suragl_blank_example)
        example_menu.add_command(label="2D Dungeon RPG Örneği", command=self.load_dungeon_example)
        example_menu.add_command(label="2D Diyalog & Tipwriter Örneği", command=self.load_dialogue_example)
        example_menu.add_command(label="A* Düşman Devriye Örneği", command=self.load_ai_example)
        menubar.add_cascade(label="Örnekler", menu=example_menu)

        # Run Menu
        run_menu = tk.Menu(menubar, tearoff=0, bg=self.bg_secondary, fg=self.fg_text)
        run_menu.add_command(label="Çalıştır (F5)", command=self.run_code)
        menubar.add_cascade(label="Çalıştır", menu=run_menu)

        # Tools Menu
        tools_menu = tk.Menu(menubar, tearoff=0, bg=self.bg_secondary, fg=self.fg_text)
        tools_menu.add_command(label="📁 Proje Yöneticisi", command=self.open_project_manager)
        tools_menu.add_command(label="🗂️ Sura File Studio (8 Format & Analiz Stüdyosu)", command=self.open_file_studio)
        tools_menu.add_command(label="🛡 Sura Security Center (Sura Shield SSA)", command=self.open_security_center)
        tools_menu.add_command(label="🧠 SURA INTELLIGENCE (Kod Zekâsı & Hata Analizi)", command=self.open_sura_intelligence)
        tools_menu.add_command(label="🛠 Bug Engine (Hata Onarıcı)", command=self.run_bug_engine)
        tools_menu.add_command(label="🎨 Pixel & Animasyon Editörü", command=self.open_pixel_editor)
        tools_menu.add_command(label="🎞️ Advanced Sprite Studio 2.0 (Dilim & Atlas)", command=self.open_sprite_studio)
        tools_menu.add_command(label="🧠 Advanced Behavior Creator Studio Pro", command=self.open_npc_studio)
        tools_menu.add_command(label="🗺️ World Building Studio (2D Harita & 3D Arazi)", command=self.open_world_builder)
        tools_menu.add_command(label="🗂️ Harita Galerisi & Türkiye Bölge Haritalama", command=lambda: self.open_world_builder("gallery"))
        tools_menu.add_command(label="🧊 3D Model, Doku & Animasyon Stüdyosu", command=self.open_model_editor)
        tools_menu.add_command(label="✨ SuraGL 3D / Hibrit Motor", command=self.open_suragl)
        tools_menu.add_command(label="⚡ Sura 2D Benchmark Center (10 Test)...", command=self.run_2d_benchmark)
        tools_menu.add_command(label="🩺 2D Diagnostic Center & Health Audit...", command=self.run_2d_diagnostics)
        tools_menu.add_command(label="📦 Gerçek EXE Olarak Dışa Aktar", command=self.open_exe_builder)
        tools_menu.add_command(label="📱 Gerçek Mobil APK Olarak Dışa Aktar (Android)...", command=self.open_apk_builder)
        tools_menu.add_command(label="🕊 Swift 6.x / Apple (SwiftUI + RealityKit/SpriteKit)...", command=self.open_swift_builder)
        tools_menu.add_separator()
        tools_menu.add_command(label="📊 Proje Emek ve Efor Analizi...", command=self.open_effort_dialog)
        tools_menu.add_command(label="🧪 Test Engine 2.0 (Sistem Sınama & Benchmark)...", command=self.open_test_dialog)
        tools_menu.add_separator()
        tools_menu.add_command(label="⚖️ HoloBench Benchmark Suite (Multi-Dil Kıyaslama)...", command=self.open_holobench)
        self.tools_menu = tools_menu
        menubar.add_cascade(label="Araçlar", menu=tools_menu)

        # Settings Menu
        settings_menu = tk.Menu(menubar, tearoff=0, bg=self.bg_secondary, fg=self.fg_text)
        settings_menu.add_command(label="⚙️ Tüm Ayarlar & Yapılandırma...", command=self.open_settings)
        settings_menu.add_separator()
        settings_menu.add_command(label="🧪 Deneysel Özellikler (Experimental)...", command=lambda: self.open_settings(initial_tab=3))
        settings_menu.add_command(label="🧩 İsteğe Bağlı Özellikler (Optional)...", command=lambda: self.open_settings(initial_tab=4))
        menubar.add_cascade(label="Ayarlar", menu=settings_menu)

        # Help Menu
        help_menu = tk.Menu(menubar, tearoff=0, bg=self.bg_secondary, fg=self.fg_text)
        help_menu.add_command(label="Yeni Dot-Notation Komut Kılavuzu", command=self.show_docs)
        help_menu.add_separator()
        help_menu.add_command(label="🏆 Emeği Geçenler (Credits)", command=self.show_credits)
        help_menu.add_command(label="📖 Hakkında & Mimari", command=self.show_about)
        help_menu.add_command(label="🔖 Sürüm Seçimi (2027.01)", command=self.show_version_selector)
        menubar.add_cascade(label="Yardım", menu=help_menu)

        self.root.config(menu=menubar)

    def _create_toolbar(self):
        from surascript.editor.apple_theme import TahoeTopBar, make_apple_button
        p = self.tahoe_pal
        self.tahoe_topbar = TahoeTopBar(
            self.root,
            project_name="SuraScript_Workspace.sura",
            on_search=self._on_tahoe_search,
            on_logs=lambda: __import__("surascript.engine.sura_logger", fromlist=["open_log_viewer"]).open_log_viewer(self.root),
            on_settings=lambda: self.open_settings(initial_tab=8),
            on_theme_toggle=self._toggle_tahoe_theme,
            on_mode_switch=self._on_tahoe_sidebar_select,
            on_quick_new=self.new_file,
            pal=p,
        )
        self.tahoe_topbar.pack(side=tk.TOP, fill=tk.X, padx=10, pady=(8, 4))

        toolbar = tk.Frame(self.root, bg=p["glass_surface"], height=38, highlightthickness=1, highlightbackground=p["border"], padx=6)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=10, pady=(0, 6))
        self._toolbar_frame = toolbar

        make_apple_button(toolbar, "▶ Çalıştır (F5)", self.run_code, accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=12, pady=3, pal=p).pack(side=tk.LEFT, padx=(2, 6), pady=4)
        self.btn_mode_pill = make_apple_button(toolbar, "🎮 2D Modu", self._toggle_project_mode_manual, accent=p["success"], fg="#FFFFFF", size=8, padx=8, pady=3, pal=p)
        self.btn_mode_pill.pack(side=tk.LEFT, padx=(0, 6), pady=4)
        make_apple_button(toolbar, "📁 Projeler", self.open_project_manager, accent=p["bg_input"], fg=p["text_primary"], size=8, padx=8, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "🗂 File Studio", self.open_file_studio, accent=p["bg_input"], fg=p["teal"], size=8, padx=8, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "🛡 Shield", self.open_security_center, accent=p["bg_input"], fg=p["success_fg"], size=8, padx=8, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "💾 Kaydet", self.save_file, accent=p["bg_input"], fg=p["text_primary"], size=8, padx=8, pady=3, bold=False, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        self.btn_toolbar_pixel = make_apple_button(toolbar, "🎨 Pixel", self.open_pixel_editor, accent=p["bg_input"], fg=p["text_primary"], size=8, padx=8, pady=3, pal=p)
        self.btn_toolbar_pixel.pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "📦 EXE", self.open_exe_builder, accent=p["bg_input"], fg=p["text_primary"], size=8, padx=8, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "📱 APK", self.open_apk_builder, accent=p["bg_input"], fg=p["text_primary"], size=8, padx=8, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "🕊 Swift", self.open_swift_builder, accent=p["bg_input"], fg=p["text_primary"], size=8, padx=8, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "🔒 DRM", self.export_as_vault, accent=p["bg_input"], fg=p["text_primary"], size=8, padx=7, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        self.btn_toolbar_suragl = make_apple_button(toolbar, "✨ SuraGL 3D", self.open_suragl, accent=p["bg_input"], fg=p["accent_secondary"], size=8, padx=8, pady=3, pal=p)
        self.btn_toolbar_model = make_apple_button(toolbar, "🧊 Model", self.open_model_editor, accent=p["bg_input"], fg=p["text_primary"], size=8, padx=8, pady=3, pal=p)
        self.btn_toolbar_map = make_apple_button(toolbar, "🗺 2D Harita", self.open_world_builder, accent=p["bg_input"], fg=p["accent_secondary"], size=8, padx=8, pady=3, pal=p)
        self.btn_toolbar_map.pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "🗂 Galeri", lambda: self.open_world_builder("gallery"), accent=p["bg_input"], fg=p["text_primary"], size=8, padx=7, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "🛠 Onar", self.run_bug_engine, accent=p["bg_input"], fg=p["error"], size=8, padx=8, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "🧠 Zekâ", self.open_sura_intelligence, accent=p["bg_input"], fg=p["teal"], size=8, padx=8, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "📋 Loglar", lambda: __import__("surascript.engine.sura_logger", fromlist=["open_log_viewer"]).open_log_viewer(self.root), accent=p["bg_input"], fg=p["text_primary"], size=8, padx=7, pady=3, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "🗑 Konsol", self.clear_console, accent=p["bg_input"], fg=p["text_secondary"], size=8, padx=7, pady=3, bold=False, pal=p).pack(side=tk.LEFT, padx=2, pady=4)
        make_apple_button(toolbar, "📊 Emek", self.open_effort_dialog, accent=p["bg_input"], fg=p["warning"], size=8, padx=7, pady=3, pal=p).pack(side=tk.RIGHT, padx=2, pady=4)
        make_apple_button(toolbar, "⚙ Ayarlar", self.open_settings, accent=p["bg_input"], fg=p["text_primary"], size=8, padx=8, pady=3, pal=p).pack(side=tk.RIGHT, padx=2, pady=4)

    def _create_main_layout(self):
        from surascript.editor.apple_theme import TahoeSidebarNav
        from surascript.editor.tahoe_home import TahoeHomeDashboard
        from surascript.editor.sura_workspace_views import YaziStudyoView, OtomasyonlarView
        p = self.tahoe_pal

        self.workspace_shell = tk.Frame(self.root, bg=self.bg_dark)
        self.workspace_shell.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 6))
        from surascript.editor.apple_theme import attach_floating_syntax_backdrop
        self._ws_syntax_anim = attach_floating_syntax_backdrop(self.workspace_shell, pal=p, count=10)

        self.tahoe_sidebar = TahoeSidebarNav(
            self.workspace_shell,
            active_key="code",
            on_select=self._on_tahoe_sidebar_select,
            on_settings=lambda: self.open_settings(initial_tab=8),
            pal=p,
        )
        self.tahoe_sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        self.workspace_content = tk.Frame(self.workspace_shell, bg=self.bg_dark)
        self.workspace_content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.home_dashboard = TahoeHomeDashboard(
            self.workspace_content,
            on_new_project=self.open_project_manager,
            on_open_project=self.open_file,
            on_load_template=self._load_tahoe_template_key,
            on_open_project_path=lambda _p: self.open_project_manager(),
            pal=p,
        )
        self.yazi_view = YaziStudyoView(
            self.workspace_content,
            pal=p,
            on_status=lambda msg: hasattr(self, "lbl_status") and self.lbl_status.config(text=msg),
        )
        self.otomasyon_view = OtomasyonlarView(
            self.workspace_content,
            pal=p,
            on_run_bug_engine=self.run_bug_engine,
            on_status=lambda msg: hasattr(self, "lbl_status") and self.lbl_status.config(text=msg),
            get_workspace_dir=lambda: os.path.dirname(self.current_file) if getattr(self, "current_file", None) else os.getcwd(),
            get_active_file=lambda: getattr(self, "current_file", None),
        )

        # Master Horizontal Split: Left (Editor & Console) | Right (Inspector / Assets Studio)
        self.master_paned = tk.PanedWindow(self.workspace_content, orient=tk.HORIZONTAL, bg=p["border"], sashwidth=4)
        self.master_paned.pack(fill=tk.BOTH, expand=True)

        # Editor + Console Paned Container
        self.editor_paned = tk.PanedWindow(self.master_paned, orient=tk.VERTICAL, bg=p["border"], sashwidth=4)

        # Editor Area with Line Numbers & Minimap
        editor_card = tk.Frame(
            self.editor_paned, bg=p["code_bg"],
            highlightthickness=1, highlightbackground=p["border"],
        )
        self.editor_paned.add(editor_card, height=480)

        # Breadcrumb + active file pill bar above code sheet (Sura Script UI.zip)
        ed_hdr = tk.Frame(editor_card, bg=p["bg_topbar"], height=34, padx=10)
        ed_hdr.pack(side=tk.TOP, fill=tk.X)
        ed_hdr.pack_propagate(False)
        self.lbl_breadcrumb = tk.Label(
            ed_hdr, text="Sura Workspace  /  src  /  yeni_oyun.ss",
            bg=p["bg_topbar"], fg=p["text_secondary"], font=apple_font(8, "bold") if "apple_font" in globals() else ("Segoe UI", 8, "bold"),
        )
        self.lbl_breadcrumb.pack(side=tk.LEFT)
        tk.Label(
            ed_hdr, text="SuraScript 2027.01", bg=p["glass_surface"], fg=p["text_secondary"],
            font=("Segoe UI", 8), padx=8, pady=1,
        ).pack(side=tk.RIGHT, padx=4)

        editor_frame = tk.Frame(editor_card, bg=p["code_bg"])
        editor_frame.pack(fill=tk.BOTH, expand=True)

        # Line numbers text
        self.line_numbers = tk.Text(
            editor_frame, width=5, bg=self.line_num_bg, fg=self.line_num_fg,
            font=("Consolas", 12), bd=0, padx=6, pady=6, state=tk.DISABLED,
            takefocus=0, cursor="arrow"
        )
        self.line_numbers.pack(side=tk.LEFT, fill=tk.Y)

        # Code Text Area
        self.text_area = tk.Text(
            editor_frame, bg=p["code_bg"], fg=p["code_fg"],
            insertbackground=p["accent_secondary"], selectbackground=p["active_pill"],
            font=("Consolas", 12), bd=0, padx=8, pady=6, undo=True, wrap=tk.NONE
        )
        self.text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Code Minimap Strip
        self.code_minimap = tk.Canvas(
            editor_frame, width=56, bg=p["glass_surface"],
            highlightthickness=1, highlightbackground=p["border"], bd=0
        )
        self.code_minimap.pack(side=tk.RIGHT, fill=tk.Y, padx=(2, 0))
        self.code_minimap.bind("<Button-1>", self._on_minimap_click)
        self.code_minimap.bind("<Destroy>", self._cancel_minimap_after)

        # Scrollbar
        scrollbar = tk.Scrollbar(editor_frame, command=self._on_scroll)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_area.config(yscrollcommand=self._sync_scroll(scrollbar))

        # Bottom Console Output
        console_frame = tk.Frame(
            self.editor_paned, bg=p["terminal_bg"],
            highlightthickness=1, highlightbackground=p["border"],
        )
        self.editor_paned.add(console_frame, height=180)

        lbl_console = tk.Label(
            console_frame, text="Terminal  •  Çıktı  •  Sorunlar 0", bg=p["bg_topbar"],
            fg=p["text_primary"], font=("Segoe UI", 8, "bold"), anchor="w", padx=10, pady=4
        )
        lbl_console.pack(side=tk.TOP, fill=tk.X)

        self.console = tk.Text(
            console_frame, bg=p["terminal_bg"], fg=p["success_fg"], font=("Consolas", 10),
            bd=0, padx=10, pady=6, state=tk.DISABLED
        )
        self.console.pack(fill=tk.BOTH, expand=True)

        # Assets dock frame container
        self.assets_dock_frame = tk.Frame(self.master_paned, bg=p["bg_inspector"], width=320)

        # Dock Assets Studio according to user preference (right / left / floating)
        self.dock_assets_panel(self.assets_dock_mode, initial=True)

    def _on_tahoe_sidebar_select(self, key: str):
        for view in (self.home_dashboard, getattr(self, "yazi_view", None), getattr(self, "otomasyon_view", None), self.master_paned):
            if view is not None and view.winfo_ismapped():
                view.pack_forget()

        if key == "home":
            self.home_dashboard.refresh()
            self.home_dashboard.pack(fill=tk.BOTH, expand=True)
            if self.tahoe_sidebar:
                self.tahoe_sidebar.set_active("home")
            return
        elif key == "docs" and getattr(self, "yazi_view", None) is not None:
            self.yazi_view.pack(fill=tk.BOTH, expand=True)
            if self.tahoe_topbar:
                self.tahoe_topbar.set_active_segment("docs")
            if self.tahoe_sidebar:
                self.tahoe_sidebar.set_active("docs")
            return
        elif key == "automation" and getattr(self, "otomasyon_view", None) is not None:
            self.otomasyon_view.pack(fill=tk.BOTH, expand=True)
            if self.tahoe_topbar:
                self.tahoe_topbar.set_active_segment("automation")
            if self.tahoe_sidebar:
                self.tahoe_sidebar.set_active("automation")
            return

        self.master_paned.pack(fill=tk.BOTH, expand=True)
        if self.tahoe_topbar:
            self.tahoe_topbar.set_active_segment("code")
        if self.tahoe_sidebar and key in ("code",):
            self.tahoe_sidebar.set_active("code")

        if key == "projects":
            self.open_project_manager()
        elif key == "recent":
            self.open_file()
        elif key in ("assets", "asset_mgr"):
            if self.right_sidebar_nb is not None:
                self.right_sidebar_nb.select(0)
        elif key in ("behavior", "npc", "enemy"):
            self.open_npc_studio()
        elif key in ("map", "editor2d"):
            self.open_world_builder("2d" if self.project_engine_mode == "2d" and key == "editor2d" else None)
        elif key == "editor3d":
            self.open_world_builder("3d")
        elif key == "anim":
            self.open_pixel_editor()
        elif key == "model":
            self.open_model_editor()
        elif key == "shader":
            self.open_suragl()
        elif key == "debugger":
            from surascript.engine.sura_logger import open_log_viewer
            open_log_viewer(self.root)
        elif key == "bug_engine":
            self.run_bug_engine()
        elif key == "test_engine":
            self.open_test_dialog()
        elif key == "api_mgr":
            self.open_sura_intelligence()
        elif key == "plugins":
            self.open_settings(initial_tab=7)
        elif key == "exe":
            self.open_exe_builder()
        elif key == "apk":
            self.open_apk_builder()
        elif key == "swift":
            self.open_swift_builder()
        elif key == "settings":
            self.open_settings(initial_tab=8)

    def _on_tahoe_search(self, query: str):
        q = query.strip().lower()
        if not q:
            return
        if ".sart" in q or "davran" in q or "ai" in q:
            self._on_tahoe_sidebar_select("behavior")
        elif "map" in q or "harita" in q:
            self._on_tahoe_sidebar_select("map")
        else:
            self.open_sura_intelligence()

    def apply_live_theme(self, mode: Optional[str] = None, accent: Optional[str] = None):
        """Apply theme palette, ttk styles, editor font, and syntax tags live without restart."""
        from surascript.editor.apple_theme import (
            animate_palette_transition,
            configure_apple_ttk_styles,
            get_tahoe_palette,
        )
        old_pal = dict(getattr(self, "tahoe_pal", {}) or {})
        new_pal = get_tahoe_palette(mode, accent=accent)
        self.tahoe_pal = new_pal

        self.bg_dark = new_pal["bg_primary"]
        self.bg_secondary = new_pal["bg_sidebar"]
        self.bg_toolbar = new_pal["bg_topbar"]
        self.fg_text = new_pal["text_primary"]
        self.accent_blue = new_pal["accent_secondary"]
        self.accent_hover = new_pal["accent_primary"]
        self.line_num_bg = new_pal["code_bg"]
        self.line_num_fg = new_pal["text_muted"]

        font_fam = str(settings_mgr.get("general", "editor_font_family", "Consolas") or "Consolas")
        try:
            font_sz = int(settings_mgr.get("general", "editor_font_size", 12) or 12)
        except Exception:
            font_sz = 12

        def _apply_step_widgets(step_pal: Dict[str, str], is_final: bool):
            try:
                self.root.configure(bg=step_pal["bg_primary"])
            except Exception:
                pass
            if hasattr(self, "text_area") and self.text_area is not None:
                self.text_area.configure(
                    bg=step_pal["code_bg"], fg=step_pal["code_fg"],
                    insertbackground=step_pal["accent_secondary"],
                    font=(font_fam, font_sz),
                )
            if hasattr(self, "line_numbers") and self.line_numbers is not None:
                self.line_numbers.configure(
                    bg=step_pal["code_bg"], fg=step_pal["text_muted"],
                    font=(font_fam, font_sz),
                )
            if hasattr(self, "console") and self.console is not None:
                self.console.configure(bg=step_pal["terminal_bg"], fg=step_pal["code_fg"])
            if is_final:
                for attr in ("tahoe_topbar", "tahoe_sidebar", "_sura_status_bar", "home_dashboard", "yazi_view", "otomasyon_view", "live_preview_panel"):
                    comp = getattr(self, attr, None)
                    if comp is not None and hasattr(comp, "pal"):
                        comp.pal = new_pal
                if hasattr(self, "tahoe_sidebar") and self.tahoe_sidebar is not None:
                    try:
                        self.tahoe_sidebar.set_active(getattr(self.tahoe_sidebar, "active_key", "code"))
                    except Exception:
                        pass

        anim_enabled = bool(settings_mgr.get("appearance", "animations_enabled", True))
        try:
            smooth_ms = int(settings_mgr.get("appearance", "smooth_transition_ms", 240) or 0)
        except Exception:
            smooth_ms = 240

        if old_pal:
            animate_palette_transition(
                self.root, old_pal, new_pal,
                duration_ms=smooth_ms if anim_enabled else 0,
                steps=6,
                on_step=_apply_step_widgets,
            )
        else:
            configure_apple_ttk_styles(self.root, pal=new_pal)
            _apply_step_widgets(new_pal, True)

        self._init_syntax_tags(font_family=font_fam, font_size=font_sz)
        self._highlight_syntax()
        try:
            self._refresh_minimap()
        except Exception:
            pass
        if getattr(self, "live_preview_panel", None) is not None:
            try:
                self.live_preview_panel.refresh_now()
            except Exception:
                pass
        return new_pal

    def _toggle_tahoe_theme(self):
        from surascript.editor.apple_theme import normalize_theme_mode
        cur_canon = normalize_theme_mode(str(settings_mgr.get("appearance", "mode", "Sura Frost")))
        cycle = {"Sura Frost": "Light", "Light": "Dark", "Dark": "Custom", "Custom": "Sura Frost"}
        nxt = cycle.get(cur_canon, "Dark")
        settings_mgr.set("appearance", "mode", nxt)
        settings_mgr.set("general", "theme", nxt)
        settings_mgr.save()
        self.apply_live_theme(nxt)
        if hasattr(self, "lbl_status"):
            self.lbl_status.config(text=f"✓ Sura UI Teması uygulandı: {nxt}")

    def _load_tahoe_template_key(self, tid: str):
        self._on_tahoe_sidebar_select("code")
        if tid == "suragl_3d":
            self.load_suragl_3d_example()
        elif tid == "dungeon":
            self.load_dungeon_example()
        elif tid == "ai":
            self.load_ai_example()
        elif tid == "blank_3d":
            self.load_suragl_blank_example()

    def _on_minimap_click(self, event):
        if not self.code_minimap or not hasattr(self, "text_area"):
            return
        h = max(1, self.code_minimap.winfo_height())
        frac = max(0.0, min(1.0, event.y / h))
        self.text_area.yview_moveto(frac)

    def _cancel_minimap_after(self, _event=None):
        if self._minimap_after_id is not None:
            try:
                self.root.after_cancel(self._minimap_after_id)
            except tk.TclError:
                pass
            self._minimap_after_id = None

    def _refresh_minimap(self):
        self._minimap_after_id = None
        cv = self.code_minimap
        if cv is None or not hasattr(self, "text_area"):
            return
        try:
            if not cv.winfo_exists():
                return
            cv.delete("all")
        except tk.TclError:
            return
        lines = self.text_area.get("1.0", "end-1c").splitlines()
        if not lines:
            return
        max_draw = min(140, len(lines))
        step = max(1, len(lines) // max_draw)
        y = 4
        for idx in range(0, len(lines), step):
            ln = lines[idx].strip()
            if ln:
                col = self.tahoe_pal["text_muted"] if ln.startswith("//") else (
                    self.tahoe_pal["accent_primary"] if ln.startswith(".") else self.tahoe_pal["success"]
                )
                w_bar = max(6, min(48, int(len(ln) * 0.75)))
                cv.create_line(4, y, 4 + w_bar, y, fill=col, width=2)
            y += 4

    def dock_assets_panel(self, mode: str, initial: bool = False):
        """
        Docks the Assets Studio to the Right, Left, or Undocks it into an independent Floating Window.
        """
        if mode not in ("right", "left", "floating"):
            mode = "right"

        self.assets_dock_mode = mode
        settings_mgr.set("general", "assets_panel_dock", mode)
        settings_mgr.save()

        if mode == "floating":
            # Undock from master paned
            try:
                self.master_paned.forget(self.assets_dock_frame)
            except Exception:
                pass

            # Clear dock frame
            for child in self.assets_dock_frame.winfo_children():
                child.destroy()

            # Ensure single editor pane in master_paned
            try:
                self.master_paned.forget(self.editor_paned)
            except Exception:
                pass
            self.master_paned.add(self.editor_paned, width=1180)

            # Create Floating Toplevel Window
            if not self.floating_assets_win or not tk.Toplevel.winfo_exists(self.floating_assets_win):
                self.floating_assets_win = tk.Toplevel(self.root)
                self.floating_assets_win.title("📦 SuraScript 2027.01 — Varlık & Medya Stüdyosu")
                self.floating_assets_win.geometry("440x740")
                self.floating_assets_win.minsize(360, 480)
                apply_window_icon(self.floating_assets_win)
                self.floating_assets_win.protocol("WM_DELETE_WINDOW", lambda: self.dock_assets_panel("right"))

            # Clear floating window contents
            for child in self.floating_assets_win.winfo_children():
                child.destroy()

            # Build into Floating Window
            self._build_right_sidebar(self.floating_assets_win)

        else:
            # Re-docking into Editor (Right or Left)
            if self.floating_assets_win and tk.Toplevel.winfo_exists(self.floating_assets_win):
                try:
                    self.floating_assets_win.destroy()
                except Exception:
                    pass
                self.floating_assets_win = None

            # Re-order inside master paned
            try:
                self.master_paned.forget(self.editor_paned)
            except Exception:
                pass
            try:
                self.master_paned.forget(self.assets_dock_frame)
            except Exception:
                pass

            if mode == "left":
                self.master_paned.add(self.assets_dock_frame, width=420)
                self.master_paned.add(self.editor_paned, width=760)
            else:  # right
                self.master_paned.add(self.editor_paned, width=760)
                self.master_paned.add(self.assets_dock_frame, width=420)

            # Clear dock frame contents
            for child in self.assets_dock_frame.winfo_children():
                child.destroy()

            # Build into dock frame
            self._build_right_sidebar(self.assets_dock_frame)

        self.refresh_assets_panel()
        if self.intelligence_panel is not None:
            self.intelligence_panel.schedule_analysis(200)

    def _build_right_sidebar(self, parent):
        """Builds tabbed sidebar containing Varlık Stüdyosu and SURA INTELLIGENCE."""
        p = self.tahoe_pal
        style = ttk.Style(parent)
        style.configure("Sidebar.TNotebook", background=p["bg_sidebar"], borderwidth=0)
        style.configure("Sidebar.TNotebook.Tab", background=p["glass_surface"], foreground=p["text_secondary"], padding=[10, 4], font=("Segoe UI", 9, "bold"))
        style.map("Sidebar.TNotebook.Tab", background=[("selected", p["accent_secondary"])], foreground=[("selected", "white")])
        self.right_sidebar_nb = ttk.Notebook(parent, style="Sidebar.TNotebook")
        self.right_sidebar_nb.pack(fill=tk.BOTH, expand=True)

        assets_tab = tk.Frame(self.right_sidebar_nb, bg=p["bg_inspector"])
        intel_tab = tk.Frame(self.right_sidebar_nb, bg=p["bg_inspector"])
        live_tab = tk.Frame(self.right_sidebar_nb, bg=p["bg_inspector"])

        self.right_sidebar_nb.add(assets_tab, text="📦 Varlık Stüdyosu")
        self.right_sidebar_nb.add(intel_tab, text="🧠 SURA INTELLIGENCE")
        live_title = "📺 3D Canlı Ekran" if getattr(self, "project_engine_mode", "2d") == "3d" else "📺 2D Canlı Ekran"
        self.right_sidebar_nb.add(live_tab, text=live_title)

        self._build_assets_panel(assets_tab)
        self.intelligence_panel = SuraIntelligencePanel(
            intel_tab,
            get_code_cb=lambda: self.text_area.get("1.0", "end-1c") if hasattr(self, "text_area") else "",
            get_cursor_context_cb=self._get_cursor_context,
            get_file_cb=lambda: self.current_file,
            jump_to_line_cb=self._jump_to_line,
            insert_code_cb=self._insert_intelligence_snippet,
            apply_repaired_code_cb=self._apply_repaired_code,
        )
        self.intelligence_panel.pack(fill=tk.BOTH, expand=True)

        self.live_preview_panel = LiveScriptPreviewPanel(
            live_tab,
            code_getter=lambda: self.text_area.get("1.0", "end-1c") if hasattr(self, "text_area") else "",
            locked_mode=getattr(self, "project_engine_mode", "2d"),
        )
        self.live_preview_panel.pack(fill=tk.BOTH, expand=True)
        try:
            self.right_sidebar_nb.select(2)
        except Exception:
            pass
        self._apply_assets_mode_filter(getattr(self, "project_engine_mode", "2d"))

    def _build_assets_panel(self, parent):
        """Constructs the full-featured Advanced Assets Studio panel with Sura Frost styling."""
        self.assets_panel_root = parent
        p = self.tahoe_pal

        # 1. HEADER & DOCK CONTROLS
        header = tk.Frame(parent, bg=p["bg_topbar"], height=36, padx=8, pady=4, highlightthickness=1, highlightbackground=p["border"])
        header.pack(fill=tk.X)

        title_lbl = tk.Label(
            header, text="📦 VARLIK STÜDYOSU", bg=p["bg_topbar"], fg=p["text_primary"],
            font=("Segoe UI", 9, "bold")
        )
        title_lbl.pack(side=tk.LEFT)

        self.lbl_total_assets_badge = tk.Label(
            header, text="0", bg=p["accent_secondary"], fg="white",
            font=("Consolas", 8, "bold"), padx=5, pady=1
        )
        self.lbl_total_assets_badge.pack(side=tk.LEFT, padx=(6, 0))

        # Docking action buttons on right of header
        btn_refresh = tk.Button(
            header, text="🔄", bg=p["glass_surface"], fg=p["text_primary"], font=("Segoe UI", 9),
            relief=tk.FLAT, padx=5, pady=1, cursor="hand2", command=self.refresh_assets_panel
        )
        btn_refresh.pack(side=tk.RIGHT, padx=2)

        if self.assets_dock_mode == "floating":
            btn_dock_r = tk.Button(
                header, text="📌 Sağa Sabitle", bg=p["success"], fg="white",
                font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=1,
                cursor="hand2", command=lambda: self.dock_assets_panel("right")
            )
            btn_dock_r.pack(side=tk.RIGHT, padx=2)
            btn_dock_l = tk.Button(
                header, text="📌 Sola", bg=p["bg_input"], fg=p["text_primary"],
                font=("Segoe UI", 8), relief=tk.FLAT, padx=5, pady=1,
                cursor="hand2", command=lambda: self.dock_assets_panel("left")
            )
            btn_dock_l.pack(side=tk.RIGHT, padx=2)
        elif self.assets_dock_mode == "right":
            btn_float = tk.Button(
                header, text="🪟 Ayır", bg=p["bg_input"], fg=p["text_primary"],
                font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=1,
                cursor="hand2", command=lambda: self.dock_assets_panel("floating")
            )
            btn_float.pack(side=tk.RIGHT, padx=2)
            btn_move_l = tk.Button(
                header, text="⬅️ Sola Al", bg=p["glass_surface"], fg=p["text_secondary"],
                font=("Segoe UI", 8), relief=tk.FLAT, padx=5, pady=1,
                cursor="hand2", command=lambda: self.dock_assets_panel("left")
            )
            btn_move_l.pack(side=tk.RIGHT, padx=2)
        else:  # left
            btn_float = tk.Button(
                header, text="🪟 Ayır", bg=p["bg_input"], fg=p["text_primary"],
                font=("Segoe UI", 8), relief=tk.FLAT, padx=6, pady=1,
                cursor="hand2", command=lambda: self.dock_assets_panel("floating")
            )
            btn_float.pack(side=tk.RIGHT, padx=2)
            btn_move_r = tk.Button(
                header, text="➡️ Sağa Al", bg=p["glass_surface"], fg=p["text_secondary"],
                font=("Segoe UI", 8), relief=tk.FLAT, padx=5, pady=1,
                cursor="hand2", command=lambda: self.dock_assets_panel("right")
            )
            btn_move_r.pack(side=tk.RIGHT, padx=2)

        # 2. INSTANT SEARCH & FILTER BAR
        search_frame = tk.Frame(parent, bg=p["bg_inspector"], padx=8, pady=5)
        search_frame.pack(fill=tk.X)

        tk.Label(search_frame, text="🔍", bg=p["bg_inspector"], fg=p["text_muted"], font=("Segoe UI", 9)).pack(side=tk.LEFT)

        self.asset_search_var = tk.StringVar(value=self.asset_search_text)
        self.asset_search_entry = tk.Entry(
            search_frame, textvariable=self.asset_search_var, bg=p["bg_input"], fg=p["text_primary"],
            insertbackground=p["accent_secondary"], font=("Segoe UI", 9), relief=tk.FLAT, bd=4
        )
        self.asset_search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
        self.asset_search_entry.bind("<KeyRelease>", self._on_asset_search_change)

        btn_clear_search = tk.Button(
            search_frame, text="✖", bg=p["glass_surface"], fg=p["text_muted"],
            font=("Segoe UI", 8), relief=tk.FLAT, padx=4, pady=0,
            command=self._clear_asset_search
        )
        btn_clear_search.pack(side=tk.RIGHT)

        # 3. HORIZONTAL CATEGORY CHIPS / TABS
        cat_bar = tk.Frame(parent, bg=p["bg_inspector"], padx=4, pady=3)
        cat_bar.pack(fill=tk.X)

        categories = [
            ("all", "🌟 Tümü"),
            ("sprites", "🎨 2D"),
            ("models", "🧊 3D"),
            ("audio", "🎵 Ses"),
            ("scripts", "📜 Kod"),
            ("data", "📦 Veri")
        ]

        self.category_buttons = {}
        for cat_id, cat_label in categories:
            is_active = (self.active_asset_filter_category == cat_id)
            bg_c = p["accent_secondary"] if is_active else p["glass_surface"]
            fg_c = "white" if is_active else p["text_secondary"]
            b = tk.Button(
                cat_bar, text=cat_label, bg=bg_c, fg=fg_c,
                font=("Segoe UI", 8, "bold" if is_active else "normal"),
                relief=tk.FLAT, padx=5, pady=2, cursor="hand2",
                command=lambda cid=cat_id: self._set_asset_filter_category(cid)
            )
            b.pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
            self.category_buttons[cat_id] = b

        # 4. ACTION TOOLBAR (Import / Create)
        action_bar = tk.Frame(parent, bg=p["bg_inspector"], padx=6, pady=4)
        action_bar.pack(fill=tk.X)

        btn_import_file = tk.Button(
            action_bar, text="➕ Dosya", bg=p["accent_secondary"], fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=2,
            cursor="hand2", command=self.import_asset_from_disk
        )
        btn_import_file.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=1)

        btn_import_folder = tk.Button(
            action_bar, text="📁 Klasör", bg=p["accent_primary"], fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=2,
            cursor="hand2", command=self.import_asset_folder_from_disk
        )
        btn_import_folder.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=1)

        btn_pixel = tk.Button(
            action_bar, text="🎨 Pixel", bg=p["glass_surface"], fg=p["text_primary"],
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=4, pady=2,
            cursor="hand2", command=self.open_pixel_editor
        )
        btn_pixel.pack(side=tk.LEFT, padx=1)
        self.btn_asset_pixel = btn_pixel

        btn_3d = tk.Button(
            action_bar, text="🧊 3D", bg=p["glass_surface"], fg=p["accent_secondary"],
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=4, pady=2,
            cursor="hand2", command=self.open_selected_model_in_editor
        )
        btn_3d.pack(side=tk.LEFT, padx=1)
        self.btn_asset_3d = btn_3d

        # 5. ASSET TREEVIEW
        tree_container = tk.Frame(parent, bg=p["bg_inspector"])
        tree_container.pack(fill=tk.BOTH, expand=True, padx=6, pady=2)

        style = ttk.Style(parent)
        style.configure(
            "Assets.Treeview",
            background=p["bg_secondary"],
            foreground=p["text_primary"],
            fieldbackground=p["bg_secondary"],
            rowheight=23,
            font=("Segoe UI", 9)
        )
        style.map(
            "Assets.Treeview",
            background=[("selected", p["active_pill"])],
            foreground=[("selected", p["active_pill_fg"])]
        )

        self.assets_tree = ttk.Treeview(
            tree_container,
            columns=("name", "type", "size"),
            show="headings",
            selectmode="browse",
            style="Assets.Treeview"
        )

        self.assets_tree.heading("name", text="Varlık Adı", anchor="w")
        self.assets_tree.heading("type", text="Tür", anchor="center")
        self.assets_tree.heading("size", text="Boyut", anchor="e")

        self.assets_tree.column("name", width=180, anchor="w")
        self.assets_tree.column("type", width=55, anchor="center")
        self.assets_tree.column("size", width=65, anchor="e")

        sb_y = tk.Scrollbar(tree_container, orient=tk.VERTICAL, command=self.assets_tree.yview)
        self.assets_tree.configure(yscrollcommand=sb_y.set)

        self.assets_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb_y.pack(side=tk.RIGHT, fill=tk.Y)

        # Treeview Bindings
        self.assets_tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.assets_tree.bind("<Double-1>", self._on_tree_double_click)
        self.assets_tree.bind("<Button-3>", self._on_tree_right_click)

        # 6. RIGHT-CLICK CONTEXT MENU
        self.asset_context_menu = tk.Menu(parent, tearoff=0, bg=p["glass_surface"], fg=p["text_primary"], activebackground=p["accent_secondary"], activeforeground="white")
        self.asset_context_menu.add_command(label="⚡ İmleç Noktasına Ekle (Koda Yaz)", command=self.insert_selected_asset_to_code)
        self.asset_context_menu.add_command(label="📋 SuraScript Kod Satırını Kopyala", command=self.copy_asset_code_snippet)
        self.asset_context_menu.add_command(label="📋 Bağıl Dosya Yolunu Kopyala", command=self.copy_asset_path)
        self.asset_context_menu.add_separator()
        self.asset_context_menu.add_command(label="▶️ Önizle / Stüdyoda Aç", command=self._open_asset_in_studio)
        self.asset_context_menu.add_command(label="🔍 Dosya Gezgininde Göster", command=self.reveal_asset_in_explorer)
        self.asset_context_menu.add_command(label="💾 Dosyayı Dışa Aktar...", command=self.export_selected_asset)
        self.asset_context_menu.add_command(label="✏️ Yeniden Adlandır...", command=self.rename_selected_asset)
        self.asset_context_menu.add_command(label="🗑️ Projeden Sil", command=self.delete_selected_asset)

        # 7. ASSET INSPECTOR & DETAILS CARD (At Bottom)
        self.inspector_card = tk.Frame(parent, bg=p["glass_surface"], highlightthickness=1, highlightbackground=p["border"], padx=8, pady=6)
        self.inspector_card.pack(fill=tk.X, side=tk.BOTTOM, padx=6, pady=(2, 6))

        insp_hdr = tk.Frame(self.inspector_card, bg=p["glass_surface"])
        insp_hdr.pack(fill=tk.X)

        self.lbl_insp_title = tk.Label(
            insp_hdr, text="🔍 Varlık Denetçisi",
            bg=p["glass_surface"], fg=p["accent_secondary"], font=("Segoe UI", 9, "bold")
        )
        self.lbl_insp_title.pack(side=tk.LEFT)

        self.lbl_insp_badge = tk.Label(
            insp_hdr, text="", bg=p["bg_input"], fg=p["text_secondary"],
            font=("Consolas", 8), padx=4, pady=0
        )
        self.lbl_insp_badge.pack(side=tk.RIGHT)

        self.lbl_insp_file = tk.Label(
            self.inspector_card, text="Varlık seçin veya üzerine tıklayın",
            bg=p["glass_surface"], fg=p["text_secondary"], font=("Consolas", 8), anchor="w"
        )
        self.lbl_insp_file.pack(fill=tk.X, pady=(2, 0))

        self.lbl_insp_meta = tk.Label(
            self.inspector_card, text="",
            bg=p["glass_surface"], fg=p["text_muted"], font=("Segoe UI", 8), anchor="w"
        )
        self.lbl_insp_meta.pack(fill=tk.X)

        # Snippet box + buttons
        snippet_row = tk.Frame(self.inspector_card, bg=p["glass_surface"], pady=3)
        snippet_row.pack(fill=tk.X)

        self.insp_snippet_var = tk.StringVar(value="")
        self.ent_insp_snippet = tk.Entry(
            snippet_row, textvariable=self.insp_snippet_var, bg=p["bg_input"], fg=p["syntax_fn"],
            font=("Consolas", 8), relief=tk.FLAT, bd=3, state="readonly", readonlybackground=p["bg_input"]
        )
        self.ent_insp_snippet.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        btn_insp_copy = tk.Button(
            snippet_row, text="📋", bg=p["accent_secondary"], fg="white",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=5, pady=1,
            cursor="hand2", command=self.copy_asset_code_snippet
        )
        btn_insp_copy.pack(side=tk.RIGHT, padx=1)

        btn_insp_insert = tk.Button(
            snippet_row, text="⚡ Koda Ekle", bg="#28a745", fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=6, pady=1,
            cursor="hand2", command=self.insert_selected_asset_to_code
        )
        btn_insp_insert.pack(side=tk.RIGHT, padx=1)

    def _on_asset_search_change(self, event=None):
        self.asset_search_text = self.asset_search_var.get().strip().lower()
        self.refresh_assets_panel()

    def _clear_asset_search(self):
        self.asset_search_var.set("")
        self.asset_search_text = ""
        self.refresh_assets_panel()

    def _set_asset_filter_category(self, cat_id: str):
        self.active_asset_filter_category = cat_id
        p = self.tahoe_pal
        for cid, btn in self.category_buttons.items():
            if cid == cat_id:
                btn.config(bg=p["accent_secondary"], fg="white", font=("Segoe UI", 8, "bold"))
            else:
                btn.config(bg=p["glass_surface"], fg=p["text_secondary"], font=("Segoe UI", 8, "normal"))
        self.refresh_assets_panel()

    @staticmethod
    def _detect_code_engine_mode(code: str) -> str:
        up = (code or "").upper()
        for raw_ln in up.splitlines():
            ln = raw_ln.strip()
            if not ln or ln.startswith("//") or ln.startswith("#"):
                continue
            if any(tok in ln for tok in (".SURAGL.", "SURAGL:", ".MODEL.", ".CHUNK.", ".SUPER.VEHICLE.", ".SUPER.ENV.", ".3D.", "PLAYER3D")):
                return "3d"
        return "2d"

    def _toggle_project_mode_manual(self):
        if self._mode_locked_by_project and self.active_project:
            messagebox.showinfo(
                "Proje Modu Sabit",
                f"Açık projeniz ({self.project_engine_mode.upper()}) modunda oluşturulmuştur.\n"
                "3D ve 2D varlıklar birbirine karışmaması için mod kilitlidir.",
                parent=self.root,
            )
            return
        nxt = "3d" if self.project_engine_mode == "2d" else "2d"
        self.apply_engine_mode(nxt, locked=False)

    def _apply_assets_mode_filter(self, mode: str) -> None:
        m = "3d" if mode == "3d" else "2d"
        if m == "3d" and self.active_asset_filter_category == "sprites":
            self.active_asset_filter_category = "all"
        elif m == "2d" and self.active_asset_filter_category == "models":
            self.active_asset_filter_category = "all"

        if "sprites" in self.category_buttons:
            if m == "3d":
                self.category_buttons["sprites"].pack_forget()
            else:
                self.category_buttons["sprites"].pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)
        if "models" in self.category_buttons:
            if m == "2d":
                self.category_buttons["models"].pack_forget()
            else:
                self.category_buttons["models"].pack(side=tk.LEFT, padx=1, expand=True, fill=tk.X)

        if self.btn_asset_pixel:
            if m == "3d":
                self.btn_asset_pixel.pack_forget()
            else:
                self.btn_asset_pixel.pack(side=tk.LEFT, padx=1)
        if self.btn_asset_3d:
            if m == "2d":
                self.btn_asset_3d.pack_forget()
            else:
                self.btn_asset_3d.pack(side=tk.LEFT, padx=1)

    def apply_engine_mode(self, mode: str, locked: Optional[bool] = None) -> None:
        """Switches IDE between pure 2D and pure 3D modes with zero cross-mode leftovers."""
        m = "3d" if str(mode).lower() == "3d" else "2d"
        self.project_engine_mode = m
        if locked is not None:
            self._mode_locked_by_project = bool(locked)

        p = self.tahoe_pal
        if self.btn_mode_pill:
            if m == "3d":
                self.btn_mode_pill.config(text="🧊 3D Modu", bg=p["accent_secondary"], fg="#FFFFFF")
            else:
                self.btn_mode_pill.config(text="🎮 2D Modu", bg=p["success"], fg="#FFFFFF")

        if self.tahoe_sidebar and hasattr(self.tahoe_sidebar, "set_engine_mode"):
            self.tahoe_sidebar.set_engine_mode(m)

        # Isolate Top Toolbar Buttons
        for b in (self.btn_toolbar_pixel, self.btn_toolbar_suragl, self.btn_toolbar_model):
            if b is not None:
                b.pack_forget()
        if m == "3d":
            if self.btn_toolbar_suragl:
                self.btn_toolbar_suragl.pack(side=tk.LEFT, padx=2, pady=4)
            if self.btn_toolbar_model:
                self.btn_toolbar_model.pack(side=tk.LEFT, padx=2, pady=4)
            if self.btn_toolbar_map:
                self.btn_toolbar_map.config(text="🗺 3D Harita")
        else:
            if self.btn_toolbar_pixel:
                self.btn_toolbar_pixel.pack(side=tk.LEFT, padx=2, pady=4)
            if self.btn_toolbar_map:
                self.btn_toolbar_map.config(text="🗺 2D Harita")

        # Isolate Tools Menu entries
        if self.tools_menu:
            labels_2d = {"🎨 Pixel & Animasyon Editörü", "🎞️ Advanced Sprite Studio 2.0 (Dilim & Atlas)", "⚡ Sura 2D Benchmark Center (10 Test)...", "🩺 2D Diagnostic Center & Health Audit..."}
            labels_3d = {"🧊 3D Model, Doku & Animasyon Stüdyosu", "✨ SuraGL 3D / Hibrit Motor"}
            try:
                end_i = self.tools_menu.index("end")
                if end_i is not None:
                    for idx in range(end_i + 1):
                        if self.tools_menu.type(idx) == "command":
                            lbl = self.tools_menu.entrycget(idx, "label")
                            if lbl in labels_2d:
                                self.tools_menu.entryconfig(idx, state=tk.DISABLED if m == "3d" else tk.NORMAL)
                            elif lbl in labels_3d:
                                self.tools_menu.entryconfig(idx, state=tk.DISABLED if m == "2d" else tk.NORMAL)
            except Exception:
                pass

        # Update Varlik Studyosu & Live 2D/3D Viewport Screen
        self._apply_assets_mode_filter(m)
        if self.right_sidebar_nb is not None:
            try:
                self.right_sidebar_nb.tab(2, text="📺 3D Canlı Ekran" if m == "3d" else "📺 2D Canlı Ekran")
                self.right_sidebar_nb.select(2)
            except Exception:
                pass
        if self.live_preview_panel is not None:
            self.live_preview_panel.set_locked_mode(m)
        self.refresh_assets_panel()

    def get_active_assets_dir(self) -> str:
        """Determines the assets directory of the current project or workspace (mode-isolated)."""
        if self.active_project and os.path.exists(self.active_project["path"]):
            assets_path = os.path.join(self.active_project["path"], "assets")
        elif self.current_file:
            proj_dir = os.path.dirname(os.path.abspath(self.current_file))
            assets_path = os.path.join(proj_dir, "assets")
        else:
            assets_path = os.path.join(project_root, "projects", "default", "assets")

        os.makedirs(assets_path, exist_ok=True)
        if self.project_engine_mode == "3d":
            os.makedirs(os.path.join(assets_path, "models"), exist_ok=True)
        else:
            os.makedirs(os.path.join(assets_path, "sprites"), exist_ok=True)
        os.makedirs(os.path.join(assets_path, "audio"), exist_ok=True)
        os.makedirs(os.path.join(assets_path, "scripts"), exist_ok=True)
        return assets_path

    def refresh_assets_panel(self):
        """Scans assets directory and populates the treeview with categorized and filtered items."""
        if not hasattr(self, "assets_tree") or self.assets_tree is None:
            return

        self.assets_tree.delete(*self.assets_tree.get_children())
        assets_dir = self.get_active_assets_dir()

        counts = {"sprites": 0, "models": 0, "audio": 0, "scripts": 0, "data": 0}
        total_count = 0
        search_query = getattr(self, "asset_search_text", "").lower()
        active_cat = getattr(self, "active_asset_filter_category", "all")

        # Extensions catalog
        EXT_MAP = {
            ".png": ("sprites", "🎨 2D", "sprite"),
            ".jpg": ("sprites", "🎨 2D", "sprite"),
            ".jpeg": ("sprites", "🎨 2D", "sprite"),
            ".bmp": ("sprites", "🎨 2D", "sprite"),
            ".webp": ("sprites", "🎨 2D", "sprite"),
            ".tga": ("sprites", "🎨 2D", "sprite"),
            ".sspng": ("sprites", "🎨 2D", "sprite"),
            ".obj": ("models", "🧊 3D", "model"),
            ".blend": ("models", "🧊 Blend", "model"),
            ".gltf": ("models", "🧊 GLTF", "model"),
            ".glb": ("models", "🧊 GLB", "model"),
            ".fbx": ("models", "🧊 FBX", "model"),
            ".s3d": ("models", "🧊 S3D", "model"),
            ".mtl": ("models", "🎨 MTL", "material"),
            ".anim": ("models", "🎬 Anim", "anim"),
            ".bvh": ("models", "🎬 BVH", "anim"),
            ".wav": ("audio", "🎵 WAV", "audio"),
            ".mp3": ("audio", "🎵 MP3", "audio"),
            ".ogg": ("audio", "🎵 OGG", "audio"),
            ".flac": ("audio", "🎵 FLAC", "audio"),
            ".mid": ("audio", "🎵 MIDI", "audio"),
            ".ss": ("scripts", "📜 SS", "script"),
            ".surascript": ("scripts", "📜 SS", "script"),
            ".json": ("data", "📦 JSON", "data"),
            ".txt": ("data", "📦 TXT", "data"),
            ".csv": ("data", "📦 CSV", "data"),
            ".map": ("data", "🗺️ MAP", "data")
        }

        matched_items = []
        for root_path, _, files in os.walk(assets_dir):
            for file in sorted(files):
                ext = os.path.splitext(file)[1].lower()
                cat_info = EXT_MAP.get(ext, ("data", "📦 Veri", "data"))
                cat_id, type_badge, type_id = cat_info

                # Strict mode isolation: never display 2D sprites in 3D or 3D models in 2D
                if self.project_engine_mode == "3d" and cat_id == "sprites":
                    continue
                if self.project_engine_mode == "2d" and cat_id == "models":
                    continue

                counts[cat_id] = counts.get(cat_id, 0) + 1
                total_count += 1

                # Apply category filter
                if active_cat != "all" and active_cat != cat_id:
                    continue

                # Apply search query
                if search_query and search_query not in file.lower() and search_query not in cat_id:
                    continue

                full_path = os.path.join(root_path, file)
                try:
                    fsize = os.path.getsize(full_path)
                    if fsize < 1024:
                        size_str = f"{fsize} B"
                    elif fsize < 1024 * 1024:
                        size_str = f"{fsize / 1024:.1f} KB"
                    else:
                        size_str = f"{fsize / (1024 * 1024):.1f} MB"
                except Exception:
                    size_str = "? KB"

                matched_items.append((file, type_badge, size_str, full_path, type_id, cat_id))

        # Insert items into Treeview
        for file, type_badge, size_str, full_path, type_id, cat_id in matched_items:
            prefix = ""
            if cat_id == "sprites":
                prefix = "🎨 "
            elif cat_id == "models":
                prefix = "🧊 "
            elif cat_id == "audio":
                prefix = "🎵 "
            elif cat_id == "scripts":
                prefix = "📜 "
            else:
                prefix = "📦 "

            item_id = self.assets_tree.insert(
                "", tk.END,
                values=(f"{prefix}{file}", type_badge, size_str)
            )
            # Store full metadata on widget dict
            if not hasattr(self, "_asset_item_map"):
                self._asset_item_map = {}
            self._asset_item_map[item_id] = {
                "file": file,
                "full_path": full_path,
                "type": type_id,
                "cat": cat_id,
                "size_str": size_str
            }

        # Update Header & Category Badges
        if hasattr(self, "lbl_total_assets_badge"):
            self.lbl_total_assets_badge.config(text=str(total_count))

    def _on_tree_select(self, event=None):
        selected = self.assets_tree.selection()
        if not selected or not hasattr(self, "_asset_item_map"):
            return
        item_id = selected[0]
        data = self._asset_item_map.get(item_id)
        if data:
            self.selected_asset_data = data
            self._update_inspector_card(data)

    def _update_inspector_card(self, data: Dict[str, Any]):
        filename = data["file"]
        full_path = data["full_path"]
        asset_type = data["type"]
        size_str = data["size_str"]

        assets_dir = self.get_active_assets_dir()
        try:
            rel_path = os.path.relpath(full_path, os.path.dirname(assets_dir)).replace("\\", "/")
        except Exception:
            rel_path = filename

        try:
            mtime = os.path.getmtime(full_path)
            dt_str = datetime.datetime.fromtimestamp(mtime).strftime("%d.%m.%Y %H:%M")
        except Exception:
            dt_str = ""

        name_no_ext = os.path.splitext(filename)[0]

        # Generate modern SuraScript syntax snippet
        if asset_type == "sprite":
            snippet = f".assets.register.sprite/{name_no_ext}/{rel_path}"
        elif asset_type == "model":
            snippet = f".surascript.3d.spawn.model/{name_no_ext}/{rel_path}/0/0/0"
        elif asset_type == "audio":
            snippet = f".music.play.sfx/{name_no_ext}"
        elif asset_type == "script":
            snippet = f"// Betik Varlığı: {rel_path}"
        else:
            snippet = f".assets.load.map/{name_no_ext}"

        self.lbl_insp_title.config(text=f"🔍 {filename}")
        self.lbl_insp_badge.config(text=f" {data['cat'].upper()} ")
        self.lbl_insp_file.config(text=f"Yol: {rel_path}")
        self.lbl_insp_meta.config(text=f"Boyut: {size_str}  |  Değiştirilme: {dt_str}")

        self.insp_snippet_var.set(snippet)

    def _on_tree_double_click(self, event=None):
        selected = self.assets_tree.selection()
        if not selected or not hasattr(self, "_asset_item_map"):
            return
        data = self._asset_item_map.get(selected[0])
        if not data:
            return

        asset_type = data["type"]
        if asset_type == "model":
            self.open_model_editor(data["full_path"])
        elif asset_type == "sprite":
            self.insert_selected_asset_to_code()
        elif asset_type == "audio":
            self.insert_selected_asset_to_code()
        else:
            self.insert_selected_asset_to_code()

    def _on_tree_right_click(self, event):
        item_id = self.assets_tree.identify_row(event.y)
        if item_id:
            self.assets_tree.selection_set(item_id)
            self._on_tree_select()
            self.asset_context_menu.post(event.x_root, event.y_root)

    def _open_asset_in_studio(self):
        if not self.selected_asset_data:
            return
        asset_type = self.selected_asset_data["type"]
        full_path = self.selected_asset_data["full_path"]
        if asset_type == "model":
            self.open_model_editor(full_path)
        elif asset_type == "sprite":
            self.open_pixel_editor()
        else:
            self.reveal_asset_in_explorer()

    def import_asset_from_disk(self):
        """Imports an external file (PNG, OBJ, GLTF, BLEND, WAV, etc.) into project assets folder scanning companion files."""
        file_path = filedialog.askopenfilename(
            title="Bilgisayardan Asset Seç (Model, Doku, Ses, Betik)",
            filetypes=[
                ("Tüm Desteklenen Assetler", "*.png *.jpg *.jpeg *.bmp *.tga *.webp *.obj *.gltf *.glb *.fbx *.s3d *.blend *.anim *.wav *.mp3 *.ogg *.flac *.ss *.json"),
                ("3D Modeller & Sahneler", "*.obj *.gltf *.glb *.fbx *.s3d *.blend"),
                ("Görseller & Dokular", "*.png *.jpg *.jpeg *.bmp *.tga *.webp"),
                ("Animasyon Dosyaları", "*.anim *.bvh *.gltf *.glb"),
                ("Ses Dosyaları", "*.wav *.mp3 *.ogg *.flac"),
                ("Tüm Dosyalar", "*.*")
            ]
        )
        if not file_path:
            return

        filename = os.path.basename(file_path)
        ext = os.path.splitext(filename)[1].lower()
        assets_dir = self.get_active_assets_dir()

        # Check if 3D model: scan companion textures and animations
        if ext in (".obj", ".gltf", ".glb", ".fbx", ".s3d", ".blend"):
            dest_dir = os.path.join(assets_dir, "models")
            os.makedirs(dest_dir, exist_ok=True)
            try:
                from surascript.engine.suragl.model_loader import scan_and_copy_model_assets
                res = scan_and_copy_model_assets(file_path, dest_dir)
                t_count = res.get("texture_count", 0)
                a_count = res.get("animation_count", 0)
                self.refresh_assets_panel()
                msg = f"3D Model ve Bağlı Varlıklar Projeye Aktarıldı:\n{filename}"
                if t_count > 0:
                    msg += f"\n\n🎨 Taranan ve Aktarılan Dokular: {t_count} adet"
                if a_count > 0:
                    msg += f"\n🎬 Taranan ve Aktarılan Animasyonlar: {a_count} adet"
                messagebox.showinfo("Başarılı", msg)
                return
            except Exception:
                pass

        if ext in (".png", ".jpg", ".jpeg", ".bmp", ".tga", ".webp"):
            dest_dir = os.path.join(assets_dir, "sprites")
        elif ext in (".obj", ".gltf", ".glb", ".fbx", ".mtl", ".s3d", ".blend", ".anim"):
            dest_dir = os.path.join(assets_dir, "models")
        elif ext in (".wav", ".mp3", ".ogg", ".flac"):
            dest_dir = os.path.join(assets_dir, "audio")
        elif ext in (".ss", ".surascript"):
            dest_dir = os.path.join(assets_dir, "scripts")
        else:
            dest_dir = assets_dir

        os.makedirs(dest_dir, exist_ok=True)
        dest_path = os.path.join(dest_dir, filename)
        shutil.copy2(file_path, dest_path)

        self.refresh_assets_panel()
        messagebox.showinfo("Başarılı", f"Asset projeye aktarıldı:\n{filename}")

    def import_asset_folder_from_disk(self):
        """Recursively imports an entire directory of assets into organized project folders."""
        folder_path = filedialog.askdirectory(title="Projeye Aktarılacak Asset Klasörünü Seçin")
        if not folder_path:
            return

        assets_dir = self.get_active_assets_dir()
        imported_count = 0

        for root_p, _, files in os.walk(folder_path):
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                src_file = os.path.join(root_p, file)

                if ext in (".png", ".jpg", ".jpeg", ".bmp", ".tga", ".webp"):
                    dest_sub = "sprites"
                elif ext in (".obj", ".gltf", ".glb", ".fbx", ".mtl", ".s3d", ".blend", ".anim", ".bvh"):
                    dest_sub = "models"
                elif ext in (".wav", ".mp3", ".ogg", ".flac", ".mid"):
                    dest_sub = "audio"
                elif ext in (".ss", ".surascript"):
                    dest_sub = "scripts"
                elif ext in (".json", ".txt", ".csv", ".map"):
                    dest_sub = "data"
                else:
                    dest_sub = ""

                dest_dir = os.path.join(assets_dir, dest_sub) if dest_sub else assets_dir
                os.makedirs(dest_dir, exist_ok=True)
                dest_file = os.path.join(dest_dir, file)
                try:
                    shutil.copy2(src_file, dest_file)
                    imported_count += 1
                except Exception:
                    pass

        self.refresh_assets_panel()
        messagebox.showinfo("Toplu Aktarım Tamamlandı", f"{imported_count} adet varlık başarıyla projeye aktarıldı!")

    def export_selected_asset(self):
        """Exports the selected asset file to an external location chosen by the user."""
        if not self.selected_asset_data:
            messagebox.showwarning("Varlık Seçin", "Lütfen dışa aktarılacak bir varlık seçin.")
            return

        src_path = self.selected_asset_data["full_path"]
        filename = self.selected_asset_data["file"]
        ext = os.path.splitext(filename)[1]

        dest_path = filedialog.asksaveasfilename(
            title="Varlığı Dışa Aktar",
            initialfile=filename,
            defaultextension=ext
        )
        if dest_path:
            shutil.copy2(src_path, dest_path)
            messagebox.showinfo("Başarılı", f"Dosya dışa aktarıldı:\n{dest_path}")

    def reveal_asset_in_explorer(self):
        """Reveals the selected file in Windows File Explorer."""
        if not self.selected_asset_data:
            return
        path = os.path.abspath(self.selected_asset_data["full_path"])
        if os.path.exists(path):
            try:
                subprocess.Popen(f'explorer /select,"{path}"')
            except Exception:
                try:
                    os.startfile(os.path.dirname(path))
                except Exception:
                    pass

    def rename_selected_asset(self):
        """Safely renames an asset on disk and updates the studio."""
        if not self.selected_asset_data:
            return
        old_path = self.selected_asset_data["full_path"]
        old_name = self.selected_asset_data["file"]

        new_name = simpledialog.askstring("Yeniden Adlandır", "Yeni dosya adı:", initialvalue=old_name, parent=self.root)
        if new_name and new_name.strip() and new_name != old_name:
            new_path = os.path.join(os.path.dirname(old_path), new_name.strip())
            try:
                os.rename(old_path, new_path)
                self.refresh_assets_panel()
                self.lbl_status.config(text=f"Yeniden adlandırıldı: {new_name}")
            except Exception as e:
                messagebox.showerror("Hata", f"Yeniden adlandırılamadı: {e}")

    def delete_selected_asset(self):
        """Safely removes an asset from project with user confirmation."""
        if not self.selected_asset_data:
            return
        path = self.selected_asset_data["full_path"]
        filename = self.selected_asset_data["file"]

        if messagebox.askyesno("Varlığı Sil", f"'{filename}' dosyasını projeden tamamen silmek istediğinize emin misiniz?"):
            try:
                os.remove(path)
                self.selected_asset_data = None
                self.refresh_assets_panel()
                self.lbl_status.config(text=f"Varlık silindi: {filename}")
            except Exception as e:
                messagebox.showerror("Hata", f"Dosya silinemedi: {e}")

    def copy_asset_path(self):
        """Copies relative asset path to clipboard."""
        if not self.selected_asset_data:
            return
        assets_dir = self.get_active_assets_dir()
        full_path = self.selected_asset_data["full_path"]
        try:
            rel = os.path.relpath(full_path, os.path.dirname(assets_dir)).replace("\\", "/")
        except Exception:
            rel = os.path.basename(full_path)
        self.root.clipboard_clear()
        self.root.clipboard_append(rel)
        self.lbl_status.config(text=f"Yol kopyalandı: {rel}")

    def copy_asset_code_snippet(self):
        """Copies the ready SuraScript code snippet for the selected asset to clipboard."""
        snippet = getattr(self, "insp_snippet_var", None)
        if snippet and snippet.get():
            self.root.clipboard_clear()
            self.root.clipboard_append(snippet.get())
            self.lbl_status.config(text="SuraScript kod snippetı panoya kopyalandı!")

    def insert_selected_asset_to_code(self):
        """Generates modern SuraScript command referencing the real asset without ANSI conversion."""
        snippet = getattr(self, "insp_snippet_var", None)
        code = snippet.get() if snippet else ""

        if not code and self.selected_asset_data:
            full_path = self.selected_asset_data["full_path"]
            asset_type = self.selected_asset_data["type"]
            filename = self.selected_asset_data["file"]
            name_no_ext = os.path.splitext(filename)[0]
            assets_dir = self.get_active_assets_dir()
            rel_path = os.path.relpath(full_path, os.path.dirname(assets_dir)).replace("\\", "/")

            if asset_type == "sprite":
                code = f".assets.register.sprite/{name_no_ext}/{rel_path}"
            elif asset_type == "model":
                code = f".surascript.3d.spawn.model/{name_no_ext}/{rel_path}/0/0/0"
            elif asset_type == "audio":
                code = f".music.play.sfx/{name_no_ext}"
            else:
                code = f".assets.load.map/{name_no_ext}"

        if not code:
            return

        self.text_area.insert(tk.INSERT, f"\n{code}\n")
        self._update_line_numbers()
        self._highlight_syntax()
        self.lbl_status.config(text="Varlık kodu imleç konumuna eklendi.")

    def _create_statusbar(self):
        p = self.tahoe_pal
        self.statusbar = tk.Frame(
            self.root, bg=p["bg_topbar"], height=26,
            highlightthickness=1, highlightbackground=p["border"], padx=6,
        )
        self.statusbar.pack(side=tk.BOTTOM, fill=tk.X)

        self.lbl_status = tk.Label(
            self.statusbar, text="✓ Hazır", bg=p["bg_topbar"], fg=p["success_fg"],
            font=("Segoe UI", 9, "bold"), anchor="w", padx=8
        )
        self.lbl_status.pack(side=tk.LEFT)

        tk.Label(
            self.statusbar, text="SuraScript 2027.01 • UTF-8", bg=p["bg_topbar"], fg=p["text_secondary"],
            font=("Segoe UI", 8), padx=8,
        ).pack(side=tk.LEFT)

        # Effort & Work Time Status Badge on right
        self.btn_effort_status = tk.Button(
            self.statusbar, text="📊 Emek", bg=p["glass_surface"], fg=p["warning"],
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=1,
            cursor="hand2", command=self.open_effort_dialog
        )
        self.btn_effort_status.pack(side=tk.RIGHT, padx=4, pady=1)

        # Clickable Version Badge on right
        btn_version_badge = tk.Button(
            self.statusbar, text="main • 2027.01 ▾", bg=p["glass_surface"], fg=p["accent_secondary"],
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=1,
            cursor="hand2", command=self.show_version_selector
        )
        btn_version_badge.pack(side=tk.RIGHT, padx=4, pady=1)

        self.lbl_pos = tk.Label(
            self.statusbar, text="Satır: 1 | Sütun: 1", bg=p["bg_topbar"],
            fg=p["text_secondary"], font=("Segoe UI", 8), anchor="e", padx=8
        )
        self.lbl_pos.pack(side=tk.RIGHT)

    def _init_syntax_tags(self, font_family: Optional[str] = None, font_size: Optional[int] = None):
        # Configure theme-aware Sura Frost / Tahoe syntax colors
        p = self.tahoe_pal
        fam = font_family or str(settings_mgr.get("general", "editor_font_family", "Consolas") or "Consolas")
        try:
            sz = int(font_size or settings_mgr.get("general", "editor_font_size", 12) or 12)
        except Exception:
            sz = 12
        self.text_area.tag_configure("dot_cmd", foreground=p["syntax_fn"], font=(fam, sz, "bold"))
        self.text_area.tag_configure("cmd_cat", foreground=p["syntax_kw"], font=(fam, sz, "bold"))
        self.text_area.tag_configure("variable", foreground=p["teal"])
        self.text_area.tag_configure("string", foreground=p["syntax_str"])
        self.text_area.tag_configure("number", foreground=p["syntax_num"])
        self.text_area.tag_configure("comment", foreground=p["syntax_cmt"], font=(fam, sz, "italic"))
        self.text_area.tag_configure("keyword", foreground=p["syntax_kw"], font=(fam, sz, "bold"))
        self.text_area.tag_configure("brackets", foreground=p["accent_secondary"], font=(fam, sz, "bold"))
        self.text_area.tag_configure("intel_highlight", background=p["bg_active_line"])

    def _bind_events(self):
        self.root.bind("<F5>", lambda e: self.run_code())
        self.root.bind("<Control-s>", lambda e: self.save_file())
        self.root.bind("<Control-o>", lambda e: self.open_file())
        self.root.bind("<Control-n>", lambda e: self.new_file())

        self.text_area.bind("<KeyRelease>", self._on_key_release)
        self.text_area.bind("<<Paste>>", lambda _e: self.root.after(30, self._on_key_release))
        self.text_area.bind("<Control-z>", lambda _e: self.root.after(30, self._on_key_release))
        self.text_area.bind("<Control-y>", lambda _e: self.root.after(30, self._on_key_release))
        self.text_area.bind("<Control-space>", lambda e: (self._show_inline_autocomplete(), "break")[1])
        self.text_area.bind("<Escape>", lambda e: self._hide_inline_autocomplete())
        self.text_area.bind("<Button-1>", lambda e: (self._hide_inline_autocomplete(), self._update_cursor_pos(e)))

    def _on_scroll(self, *args):
        self.text_area.yview(*args)
        self.line_numbers.yview(*args)

    def _sync_scroll(self, scrollbar):
        def _set(first, last):
            scrollbar.set(first, last)
            self.line_numbers.yview_moveto(first)
            try:
                if int(self.text_area.index("end-1c").split(".")[0]) > 180:
                    self._schedule_highlight(40)
            except Exception:
                pass
        return _set

    def _on_key_release(self, event=None):
        self._last_user_activity = time.time()
        self._update_line_numbers()
        self._schedule_highlight(65)
        self._update_cursor_pos()
        if self.intelligence_panel is not None:
            self.intelligence_panel.schedule_analysis(450)
        if not self._mode_locked_by_project:
            detected = self._detect_code_engine_mode(self.text_area.get("1.0", "end-1c"))
            if detected != self.project_engine_mode:
                self.apply_engine_mode(detected, locked=False)
        if self.live_preview_panel is not None:
            self.live_preview_panel.schedule_update(delay_ms=120)
        if event is not None and event.keysym not in ("Up", "Down", "Left", "Right", "Return", "Escape", "Tab", "Shift_L", "Shift_R", "Control_L", "Control_R"):
            _, cur_line = self._get_cursor_context()
            stripped = cur_line.lstrip()
            if stripped.startswith(".") and len(stripped) >= 2:
                self._show_inline_autocomplete()
            else:
                self._hide_inline_autocomplete()

    def open_sura_intelligence(self):
        """Focuses SURA INTELLIGENCE tab and triggers instant analysis."""
        if self.right_sidebar_nb is not None:
            try:
                self.right_sidebar_nb.select(1)
            except Exception:
                pass
        if self.intelligence_panel is not None:
            self.intelligence_panel.run_analysis_now()

    def _get_cursor_context(self):
        if not hasattr(self, "text_area"):
            return "", ""
        before_cursor = self.text_area.get("1.0", tk.INSERT)
        line_start = self.text_area.index("insert linestart")
        cur_line = self.text_area.get(line_start, tk.INSERT)
        return before_cursor, cur_line

    def _jump_to_line(self, line_num: int):
        if line_num < 1:
            return
        idx = f"{line_num}.0"
        self.text_area.mark_set(tk.INSERT, idx)
        self.text_area.see(idx)
        self.text_area.tag_remove("intel_highlight", "1.0", tk.END)
        self.text_area.tag_add("intel_highlight", f"{line_num}.0", f"{line_num}.end")
        self.text_area.focus_set()
        self._update_cursor_pos()

    def _insert_intelligence_snippet(self, snippet: str):
        if not snippet:
            return
        line_start = self.text_area.index("insert linestart")
        cur_line = self.text_area.get(line_start, tk.INSERT)
        stripped = cur_line.lstrip()
        if stripped.startswith(".") and "/" not in stripped and snippet.startswith("."):
            # Replace partial command token cleanly
            ws_len = len(cur_line) - len(stripped)
            self.text_area.delete(f"{line_start} + {ws_len} chars", tk.INSERT)
        self.text_area.insert(tk.INSERT, snippet)
        self._hide_inline_autocomplete()
        self._update_line_numbers()
        self._highlight_syntax()
        if self.intelligence_panel is not None:
            self.intelligence_panel.schedule_analysis(250)

    def _apply_repaired_code(self, new_code: str):
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", new_code)
        self._update_line_numbers()
        self._highlight_syntax()
        self.lbl_status.config(text="Sura Intelligence güvenli otomatik onarımı uygulandı.")

    def _hide_inline_autocomplete(self):
        if self._autocomplete_win is not None:
            try:
                self._autocomplete_win.destroy()
            except Exception:
                pass
            self._autocomplete_win = None

    def _show_inline_autocomplete(self):
        before, cur_line = self._get_cursor_context()
        p_dir = os.path.dirname(self.current_file) if self.current_file else None
        preds = sura_intelligence.predict_completions(before, cur_line, project_dir=p_dir, limit=8)
        if not preds:
            self._hide_inline_autocomplete()
            return

        bbox = self.text_area.bbox(tk.INSERT)
        if not bbox:
            return
        bx, by, _, bh = bbox
        abs_x = self.text_area.winfo_rootx() + bx
        abs_y = self.text_area.winfo_rooty() + by + bh + 2

        self._hide_inline_autocomplete()
        win = tk.Toplevel(self.root)
        win.wm_overrideredirect(True)
        win.wm_geometry(f"+{abs_x}+{abs_y}")
        p_pal = self.tahoe_pal
        win.configure(bg=p_pal["glass_surface"], highlightbackground=p_pal["accent_secondary"], highlightthickness=1)

        lb = tk.Listbox(
            win, width=52, height=min(8, len(preds)), bg=p_pal["code_bg"], fg=p_pal["text_primary"],
            selectbackground=p_pal["accent_secondary"], selectforeground="white", font=("Consolas", 9), bd=0
        )
        lb.pack(fill=tk.BOTH, expand=True)
        self._autocomplete_items = preds
        for p in preds:
            lb.insert(tk.END, f"[{p.kind}] {p.label}")
        lb.selection_set(0)

        def _accept(evt=None):
            sel = lb.curselection()
            if sel and sel[0] < len(self._autocomplete_items):
                ins = self._autocomplete_items[sel[0]].insert_text
                if ins:
                    self._insert_intelligence_snippet(ins)
            self._hide_inline_autocomplete()

        lb.bind("<Double-1>", _accept)
        lb.bind("<Return>", _accept)
        win.bind("<Escape>", lambda e: self._hide_inline_autocomplete())
        self._autocomplete_win = win

    def _update_cursor_pos(self, event=None):
        pos = self.text_area.index(tk.INSERT).split(".")
        self.lbl_pos.config(text=f"Satır: {pos[0]} | Sütun: {int(pos[1]) + 1}")

    def _update_line_numbers(self):
        lines_count = int(self.text_area.index('end-1c').split('.')[0])
        if lines_count == self._last_line_count:
            return
        self._last_line_count = lines_count
        line_num_content = "\n".join(str(i) for i in range(1, lines_count + 1))
        self.line_numbers.config(state=tk.NORMAL)
        self.line_numbers.delete("1.0", tk.END)
        self.line_numbers.insert("1.0", line_num_content)
        self.line_numbers.config(state=tk.DISABLED)

    def _schedule_highlight(self, delay_ms: int = 65):
        if self._highlight_after_id is not None:
            try:
                self.root.after_cancel(self._highlight_after_id)
            except Exception:
                pass
        self._highlight_after_id = self.root.after(delay_ms, self._highlight_syntax)

    def _highlight_syntax(self):
        self._highlight_after_id = None
        total_lines = int(self.text_area.index("end-1c").split(".")[0])
        if total_lines > 180:
            try:
                h = max(100, self.text_area.winfo_height())
                top_line = max(1, int(self.text_area.index("@0,0").split(".")[0]) - 25)
                bot_line = min(total_lines, int(self.text_area.index(f"@0,{h}").split(".")[0]) + 25)
            except Exception:
                top_line, bot_line = 1, total_lines
            start_idx = f"{top_line}.0"
            end_idx = f"{bot_line}.end"
        else:
            start_idx = "1.0"
            end_idx = tk.END

        content = self.text_area.get(start_idx, end_idx)
        for tag in ["dot_cmd", "cmd_cat", "variable", "string", "number", "comment", "keyword", "brackets"]:
            self.text_area.tag_remove(tag, start_idx, end_idx)

        for tag, pattern in _SYNTAX_PATTERNS:
            for m in pattern.finditer(content):
                self.text_area.tag_add(tag, f"{start_idx} + {m.start()} chars", f"{start_idx} + {m.end()} chars")

        if self.code_minimap is not None and self._minimap_after_id is None:
            self._minimap_after_id = self.root.after(120, self._refresh_minimap)

    def log_to_console(self, text: str, error: bool = False):
        p = getattr(self, "tahoe_pal", None)
        err_fg = p["error"] if p else "#EF4444"
        norm_fg = p["success_fg"] if p else "#1F8A5B"
        self.console.config(state=tk.NORMAL)
        tag = "err" if error else "norm"
        self.console.tag_configure("err", foreground=err_fg)
        self.console.tag_configure("norm", foreground=norm_fg)
        self.console.insert(tk.END, text + "\n", tag)
        self.console.see(tk.END)
        self.console.config(state=tk.DISABLED)

    def clear_console(self):
        self.console.config(state=tk.NORMAL)
        self.console.delete("1.0", tk.END)
        self.console.config(state=tk.DISABLED)

    def run_code(self):
        code = self.text_area.get("1.0", tk.END).strip()
        if not code:
            messagebox.showwarning("Boş Script", "Çalıştırılacak SuraScript kodu bulunamadı.")
            return

        self.lbl_status.config(text="Script çalıştırılıyor...")
        self.log_to_console("=== [SURASCRIPT BAŞLATILDI] ===")
        self._last_user_activity = time.time()
        self._log_activity_to_project(increment_runs=1)

        # Check if 3D SuraGL or 2D Engine Game script
        code_upper = code.upper()
        is_3d = any(token in code_upper for token in (
            ".SURAGL.", "SURAGL:", ".SURASCRIPT.3D."
        ))
        is_2d_game = any(token in code_upper for token in (
            ".ENGINE2D.", "ENGINE2D:", ".TILEMAP", ".SPRITE", ".DRAW2D", ".LIGHT2D",
            ".PARTICLE", "ASSETS:REGISTER_MAP", "ASSETS:LOAD_MAP", ".ASSETS.LOAD.MAP"
        ))

        if is_3d or is_2d_game:
            import tempfile, subprocess
            from surascript.engine.file_registry import find_project_root, verify_project_ecosystem_integrity
            if self.current_file:
                proj_root = find_project_root(self.current_file)
                if proj_root:
                    integrity = verify_project_ecosystem_integrity(proj_root, raise_on_error=False)
                    if not integrity["valid"]:
                        self.log_to_console(f"✗ {integrity['error_message']}", error=True)
                        self.lbl_status.config(text="Eksik Sura formatı — Çalıştırılamaz")
                        messagebox.showerror("Sura Ekosistem Bütünlük Hatası", integrity["error_message"], parent=self.root)
                        return
                target_script = self.current_file
                self.save_file()
            else:
                tmp = tempfile.NamedTemporaryFile(suffix=".ss", mode="w", encoding="utf-8", delete=False)
                tmp.write(code)
                tmp.close()
                target_script = tmp.name

            repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            main_py = os.path.join(repo_root, "surascript", "main.py")
            env = dict(os.environ)
            env["PYTHONPATH"] = repo_root + (os.pathsep + env["PYTHONPATH"] if "PYTHONPATH" in env else "")

            tag = "[SuraGL 3D]" if is_3d else "[SuraScript 2D]"
            status_tag = "3D SuraGL Penceresi Açıldı" if is_3d else "2D Grafik Penceresi Açıldı"
            self.log_to_console(f"{tag} Harici GPU donanım penceresi başlatılıyor...")
            subprocess.Popen([sys.executable, main_py, "play", target_script], cwd=repo_root, env=env)
            self.lbl_status.config(text=status_tag)
            return

        def _worker():
            from surascript.engine.file_registry import find_project_root, verify_project_ecosystem_integrity
            if self.current_file:
                proj_root = find_project_root(self.current_file)
                if proj_root:
                    integrity = verify_project_ecosystem_integrity(proj_root, raise_on_error=False)
                    if not integrity["valid"]:
                        msg = integrity["error_message"]
                        self.root.after(0, lambda m=msg: self.log_to_console(f"✗ {m}", error=True))
                        self.root.after(0, lambda: self.lbl_status.config(text="Eksik Sura formatı — Çalıştırılamaz"))
                        return
            runner = SuraScriptRunner()
            if self.current_file:
                file_dir = os.path.dirname(os.path.abspath(self.current_file))
                if os.path.exists(file_dir):
                    os.chdir(file_dir)
            try:
                runner.execute_script(code)
                for msg in runner.gameplay.message_log:
                    self.root.after(0, lambda m=msg: self.log_to_console(f"[Oyun Log] {m}"))
                self.root.after(0, lambda: self.log_to_console("✓ Script başarıyla çalıştırıldı."))
                self.root.after(0, lambda: self.lbl_status.config(text="Tamamlandı"))
            except Exception as e:
                self.root.after(0, lambda: self.log_to_console(f"✗ Hata: {e}", error=True))
                self.root.after(0, lambda: self.lbl_status.config(text="Hata oluştu"))

        threading.Thread(target=_worker, daemon=True).start()

    def new_file(self):
        self.text_area.delete("1.0", tk.END)
        self.current_file = None
        self.active_project = None
        self._update_line_numbers()
        self.lbl_status.config(text="Yeni dosya oluşturuldu.")
        self.apply_engine_mode("2d", locked=False)

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("SuraScript Dosyaları", "*.ss;*.ss.vault;*.vault"), ("Swift Dosyaları", "*.swift"), ("Tüm Dosyalar", "*.*")])
        if path:
            from surascript.engine.file_registry import (
                find_project_root,
                is_exclusive_bytes,
                read_sura_script_text,
                verify_project_ecosystem_integrity,
            )
            proj_root = find_project_root(path)
            if proj_root:
                integrity = verify_project_ecosystem_integrity(proj_root, raise_on_error=False)
                if not integrity["valid"]:
                    messagebox.showerror("Sura Ekosistem Bütünlük Hatası", integrity["error_message"], parent=self.root)
                    self.lbl_status.config(text="Eksik format nedeniyle dosya açılamadı.")
                    return

            with open(path, "rb") as f:
                raw_bytes = f.read()

            if is_exclusive_bytes(raw_bytes):
                try:
                    content = read_sura_script_text(path)
                except Exception as ex:
                    messagebox.showerror("Erişim Engellendi", f"Sura özel kilidi açılamadı:\n{ex}", parent=self.root)
                    return
            elif raw_bytes.startswith(b"SURADRM:"):
                from surascript.engine.security import ProjectSecurity
                import tkinter.simpledialog as simpledialog
                passcode = simpledialog.askstring(
                    "Proje Çalınma Koruması (DRM)",
                    f"'{os.path.basename(path)}' dosyası geliştirici şifresiyle mühürlenmiştir.\nLütfen Proje Passcode'unu girin:",
                    show="*", parent=self.root
                )
                if not passcode:
                    self.lbl_status.config(text="Şifreli dosya açılamadı: Parola girilmedi.")
                    return
                try:
                    game_name = os.path.splitext(os.path.basename(path))[0]
                    try:
                        content = ProjectSecurity.unseal_script(raw_bytes, game_name, passcode)
                    except Exception:
                        content = ProjectSecurity.decrypt_data(raw_bytes, passcode).decode("utf-8", errors="replace")
                except ValueError as ve:
                    messagebox.showerror("Erişim Engellendi", f"Hatalı Passcode! Bu proje korumalıdır ve çalınamaz.\n{ve}")
                    return
            else:
                content = raw_bytes.decode("utf-8", errors="replace")

            def _finish_open(c_str):
                self.text_area.delete("1.0", tk.END)
                self.text_area.insert("1.0", c_str)
                self.current_file = path
                self._update_line_numbers()
                self._highlight_syntax()
                self.lbl_status.config(text=f"Yüklendi: {os.path.basename(path)}")
                self.apply_engine_mode(self._detect_code_engine_mode(c_str), locked=False)

            from surascript.editor.splash_screen import SuraScriptSplashScreen
            SuraScriptSplashScreen(
                parent=self.root,
                title_text=f"Dosya Açılıyor: {os.path.basename(path)}",
                status_text="SuraScript kodları ve varlıkları taranıyor...",
                duration_ms=1200,
                on_complete=lambda: _finish_open(content)
            )

    def export_as_vault(self):
        """Encrypt and seal the current script into an anti-theft .ss.vault file."""
        from surascript.engine.security import ProjectSecurity
        import tkinter.simpledialog as simpledialog
        passcode = simpledialog.askstring(
            "Proje Çalınma Koruması (DRM Mührü)",
            "Projeyi şifrelemek ve çalınmasını engellemek için bir Geliştirici Passcode belirleyin:\n(Boş bırakılırsa genel kamusal mühür kullanılır)",
            show="*", parent=self.root
        )
        if passcode is None:
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".ss.vault",
            filetypes=[("SuraScript Korumalı Kasa", "*.ss.vault"), ("Tüm Dosyalar", "*.*")]
        )
        if path:
            game_name = os.path.splitext(os.path.basename(path))[0]
            script_code = self.text_area.get("1.0", tk.END)
            vault_bytes = ProjectSecurity.seal_script(script_code, game_name, passcode.strip())
            with open(path, "wb") as f:
                f.write(vault_bytes)
            messagebox.showinfo("Başarılı", f"Proje başarıyla şifrelendi ve mühürlendi!\nKonum: {path}\n\nBu dosya Passcode olmadan kopyalanamaz, çalınamaz ve decompile edilemez.")
            self.lbl_status.config(text=f"Şifreli Kasa Oluşturuldu: {os.path.basename(path)}")

    def save_file(self):
        if self.current_file:
            from surascript.engine.file_registry import (
                EXCLUSIVE_LOCK_FILENAME,
                find_project_root,
                is_exclusive_file,
                write_sura_script_text,
            )
            text_val = self.text_area.get("1.0", tk.END)
            proj_root = find_project_root(self.current_file)
            is_excl = is_exclusive_file(self.current_file) or bool(
                proj_root and os.path.isfile(os.path.join(proj_root, EXCLUSIVE_LOCK_FILENAME))
            )
            if is_excl:
                write_sura_script_text(self.current_file, text_val, exclusive=True)
            else:
                with open(self.current_file, "w", encoding="utf-8") as f:
                    f.write(text_val)
            self.lbl_status.config(text=f"Kaydedildi: {os.path.basename(self.current_file)}")
            self._last_user_activity = time.time()
            self._log_activity_to_project(increment_edits=1)
            if getattr(self, "otomasyon_view", None) is not None:
                try:
                    self.otomasyon_view.dispatch_event("on_save", {"active_file": self.current_file})
                except Exception:
                    pass
        else:
            self.save_as()

    # ==========================================================================
    # OTOMATİK KAYDETME (AUTO-SAVE) MOTORU
    # ==========================================================================

    def _schedule_autosave(self):
        """
        Ayarlardan auto-save aralığını okur ve tk.after() döngüsünü başlatır.
        İnterval 0 ise auto-save devre dışı bırakılır.
        Ayarlar değiştiğinde bu metot yeniden çağrılarak döngü yeniden kurulur.
        """
        # Önceki zamanlanmış auto-save'i iptal et
        if self._autosave_after_id is not None:
            try:
                self.root.after_cancel(self._autosave_after_id)
            except Exception:
                pass
            self._autosave_after_id = None

        interval_sec = settings_mgr.get("general", "auto_save_interval_sec", 60)
        try:
            interval_sec = int(interval_sec)
        except (ValueError, TypeError):
            interval_sec = 0

        self._autosave_enabled = interval_sec > 0
        if self._autosave_enabled:
            interval_ms = interval_sec * 1000
            self._autosave_after_id = self.root.after(interval_ms, self._do_autosave)

    def _do_autosave(self):
        """
        Otomatik kaydetme işlemi.  Açık bir dosya varsa sessizce kaydeder,
        status bar'a kısa bildirim yazar.  Ardından bir sonraki döngüyü zamanlar.
        """
        try:
            if self.current_file and self._autosave_enabled:
                with open(self.current_file, "w", encoding="utf-8") as f:
                    f.write(self.text_area.get("1.0", tk.END))
                self.lbl_status.config(
                    text=f"💾 Otomatik Kaydedildi: {os.path.basename(self.current_file)}"
                )
        except Exception:
            pass
        finally:
            # Bir sonraki döngüyü yeniden zamanla
            self._schedule_autosave()

    def save_as(self):
        path = filedialog.asksaveasfilename(defaultextension=".ss", filetypes=[("SuraScript Dosyaları", "*.ss")])
        if path:
            self.current_file = path
            self.save_file()
            self.refresh_assets_panel()

    def _load_starter_template(self):
        template = """// SuraScript & SuraGL Next-Gen Başlangıç Şablonu
// Shadow Memory Anti-Cheat & 3D/2D Hibrit Mimari

.data.memory.secure/coin
.data.memory.secure/hp

.gameplay.set.hp/100
.gameplay.add.coin/50
.gameplay.log/"SuraScript Studio 2D & 3D Hazır!"

// 3D SuraGL Ortamını Başlatmak için:
// .suragl.init/1280/720/SuraGL 3D Macera
// .suragl.set.camera/0.0/1.8/6.5/-4.0/-90.0
// .suragl.set.lut/dungeon_amber
// .suragl.run.loop
"""
        self.text_area.insert("1.0", template)
        self._update_line_numbers()
        self._highlight_syntax()
        if self.intelligence_panel is not None:
            self.intelligence_panel.schedule_analysis(200)

    def load_suragl_3d_example(self):
        code = """// SuraGL 3D PBR ve Sinematik Işıklandırma
.data.memory.secure/coin
.data.memory.secure/hp

.suragl.init/1280/720/SuraGL 3D Sinematik Zindan
.suragl.set.camera/0.0/1.8/6.5/-4.0/-90.0

// PBR Işık Kaynakları
.suragl.add.light/kristal/0.0/1.8/0.0/0.15/0.85/1.0/5.0/14.0
.suragl.add.light/mesale_sol/-5.5/2.3/0.0/1.0/0.55/0.15/3.5/12.0
.suragl.add.light/mesale_sag/5.5/2.3/0.0/1.0/0.55/0.15/3.5/12.0

// Renk LUT Teması ve Post Efektler
.suragl.set.lut/dungeon_amber
.suragl.set.post/1/1/1/1

.gameplay.set.hp/100
.gameplay.add.coin/100
.gameplay.log/"SuraGL 3D Motoru Aktif!"

.suragl.run.loop
"""
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", code)
        self._update_line_numbers()
        self._highlight_syntax()
        self.apply_engine_mode("3d", locked=False)
        self.lbl_status.config(text="3D SuraGL PBR örneği yüklendi.")

    def load_suragl_infinite_world_example(self):
        code = """// SuraGL 3D Sonsuz Açık Dünya (Dağlar, Rüzgarda Salınan Ağaçlar ve Kuş Sesleri)
.data.memory.secure/player_hp
.data.memory.secure/coin

.suragl.init/1280/720/Sonsuz Dnya - Dalar ve Aalar
.suragl.set.scene_mode/infinite_world
.suragl.set.skybox/day
.suragl.set.camera/0.0/5.5/16.0/-8.0/-90.0

// Orman Kuş Sesleri Ambiyansı (Looping)
.audio.play.birds/true

// Sınırsız Açık Dünya Bloğu (Chunk) ve Frustum Culling
.chunk.create/sonsuz_arazi/meadow/0/64
.chunk.set.biome/sonsuz_arazi/meadow
.chunk.optimize.fps/sonsuz_arazi/64/aggressive

// Gerçekçi Güneş Işığı, Düzey Yumuşak Gölgeler ve Yaprak Işık Geçirgenliği
.suragl.add.light/gunes/15.0/35.0/10.0/1.0/0.95/0.85/4.5/80.0
.suragl.set.lut/natural
.suragl.set.post/1/1/1/0

.gameplay.set.hp/100
.gameplay.add.coin/50
.gameplay.log/"Sonsuz Dağlar, Salınan Ağaçlar ve Kuş Sesleri Dünyası Aktif!"

.suragl.run.loop
"""
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", code)
        self._update_line_numbers()
        self._highlight_syntax()
        self.apply_engine_mode("3d", locked=False)
        self.lbl_status.config(text="3D Sonsuz Açık Dünya örneği yüklendi.")

    def load_suragl_blank_example(self):
        code = """// SuraGL 3D Boş Şablon (Haritasız - Yalnızca 1 Skybox)
.suragl.init/1280/720/3D Bo Skybox Sahnesi
.suragl.set.scene_mode/blank
.suragl.set.skybox/day
.suragl.set.camera/0.0/2.0/0.0/0.0/-90.0

// Doğal Gökyüzü Atmosferi (Harita Yok, Sadece 360 Derece Skybox)
.suragl.set.lut/natural
.suragl.set.post/1/0/0/0

.gameplay.log/"3D Boş Skybox Sahnesi Hazır."
.suragl.run.loop
"""
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", code)
        self._update_line_numbers()
        self._highlight_syntax()
        self.apply_engine_mode("3d", locked=False)
        self.lbl_status.config(text="3D Boş Skybox örneği yüklendi.")

    def load_dungeon_example(self):
        example_path = os.path.join(project_root, "examples", "game.ss")
        if os.path.exists(example_path):
            with open(example_path, "r", encoding="utf-8") as f:
                content = f.read()
            self.text_area.delete("1.0", tk.END)
            self.text_area.insert("1.0", content)
            self._update_line_numbers()
            self._highlight_syntax()
            self.apply_engine_mode("2d", locked=False)
            self.lbl_status.config(text="Zindan RPG örneği yüklendi.")

    def load_dialogue_example(self):
        code = """// SuraScript Tipwriter & Diyalog Örneği
.surascriptengine.clear.screen
.image.draw.text/8/4/"KADİM BÜYÜCÜ KÜTÜPHANESİ"/bright_blue
.ui.typewriter.text/8/6/"Büyücü Eldrin: 'Hoş geldin gezgin...'"/bright_cyan/30
.ui.typewriter.text/8/8/"Bu topraklar bin yıldır karanlık gölgelerin esiri altında."/white/20
.ui.typewriter.text/8/10/"A* algoritmasıyla devriye atan yaratıklara dikkat et!"/bright_red/20
.music.play.sfx/LEVEL_UP
"""
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", code)
        self._update_line_numbers()
        self._highlight_syntax()
        self.apply_engine_mode("2d", locked=False)

    def load_ai_example(self):
        code = """// SuraScript A* Pathfinding ve Düşman Motoru
.enemy.spawn/20/10/0/goblin_1/Devriye Goblini/g/bright_green/30/6
.enemy.spawn/35/12/0/skel_1/İskelet Muhafız/S/bright_white/40/8
.gameplay.log/"Düşmanlar haritaya yerleştirildi. Hedefe doğru A* yolunu hesaplıyorlar..."
.music.play.sfx/STEP
"""
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", code)
        self._update_line_numbers()
        self._highlight_syntax()
        self.apply_engine_mode("2d", locked=False)

    def open_pixel_editor(self):
        """Open the SuraScript Pixel Studio."""
        win = tk.Toplevel(self.root)
        SuraScriptPixelEditor(win, on_export=self.insert_exported_code)

    def open_sprite_studio(self, image_path: Optional[str] = None):
        """Open the SuraScript Advanced Sprite Studio 2.0."""
        from surascript.editor.sprite_studio import SpriteStudioGUI
        SpriteStudioGUI(self.root, initial_image_path=image_path)

    def open_npc_studio(self):
        """Open the SuraScript Advanced Behavior Creator Studio Pro."""
        from surascript.editor.npc_studio import SuraNPCStudioGUI
        p_dir = os.path.dirname(self.current_file) if (self.current_file and os.path.isfile(self.current_file)) else None
        SuraNPCStudioGUI(self.root, project_dir=p_dir)

    def open_file_studio(self, initial_path: Optional[str] = None):
        """Open Sura File Studio — Unified File Management & Inspection Environment."""
        from surascript.editor.file_studio import launch_file_studio
        return launch_file_studio(initial_path=initial_path, master=self.root)

    def open_security_center(self):
        """Open Sura Security Center (SSC-UI) — Centralized Sura Shield Security Dashboard."""
        from surascript.editor.security_center import launch_security_center
        p_dir = os.path.dirname(self.current_file) if (self.current_file and os.path.isfile(self.current_file)) else None
        dark = (self.tahoe_pal.get("bg_primary") == "#101014") if hasattr(self, "tahoe_pal") else False
        return launch_security_center(master=self.root, project_dir=p_dir, dark_mode=dark)

    def open_world_builder(self, initial_mode: Optional[str] = None):
        """Open the SuraScript World Building Studio locked to the active project's 2D or 3D mode."""
        from surascript.editor.world_builder_studio import SuraWorldBuilderStudio
        p_dir = os.path.dirname(self.current_file) if (self.current_file and os.path.isfile(self.current_file)) else None
        target_mode = initial_mode or self.project_engine_mode
        should_lock = (target_mode in ("2d", "3d")) or (initial_mode == "gallery")
        if initial_mode == "gallery":
            target_mode = "gallery"
            lock_target = self.project_engine_mode
        else:
            lock_target = target_mode

        def _run_world_code(code: str):
            import tempfile
            tmp = tempfile.NamedTemporaryFile(suffix=".ss", mode="w", encoding="utf-8", delete=False)
            tmp.write(code)
            tmp.close()
            repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            main_py = os.path.join(repo_root, "surascript", "main.py")
            env = dict(os.environ)
            env["PYTHONPATH"] = repo_root + (os.pathsep + env["PYTHONPATH"] if "PYTHONPATH" in env else "")
            code_upper = code.upper()
            is_3d = any(token in code_upper for token in (".SURAGL.", "SURAGL:", ".SURASCRIPT.3D."))
            tag = "[World Builder 3D]" if is_3d else "[World Builder 2D]"
            self.log_to_console(f"{tag} Canlı oynatma penceresi başlatılıyor...")
            subprocess.Popen([sys.executable, main_py, "play", tmp.name], cwd=repo_root, env=env)
            self.lbl_status.config(text=f"{tag} Çalıştırıldı")

        studio = SuraWorldBuilderStudio(
            self.root,
            project_dir=p_dir,
            on_export_code=self.insert_exported_code,
            on_run_code=_run_world_code,
            initial_mode=target_mode if target_mode in ("2d", "3d", "gallery") else "2d",
            lock_mode=should_lock,
            locked_target_mode=lock_target,
        )
        return studio

    def run_2d_benchmark(self):
        """Runs the 2D Engine Benchmark Center and shows results."""
        from surascript.engine.engine2d_pro import BenchmarkCenter2D
        import threading
        def _bg():
            bench = BenchmarkCenter2D()
            bench.run_all()
        threading.Thread(target=_bg, daemon=True).start()
        messagebox.showinfo("2D Benchmark", "Sura 2D Engine Benchmark Center arka planda başlatıldı.\nSonuçlar konsol ve günlük çıktılarına yazılıyor.")

    def run_2d_diagnostics(self):
        """Runs the 2D Diagnostic Center audit."""
        from surascript.engine.engine2d_pro import DiagnosticCenter2D
        p_dir = os.path.dirname(self.current_file) if self.current_file else os.getcwd()
        diag = DiagnosticCenter2D(p_dir)
        rep = diag.audit_project()
        msg = f"Proje Sağlık Skoru: %{rep['health_score']}\nHatalar: {rep['error_count']} | Uyarılar: {rep['warning_count']}\nOtomatik Onarılabilir: {rep['auto_fixable_count']}"
        messagebox.showinfo("2D Diagnostic Center", msg)

    def open_model_editor(self, model_path: Optional[str] = None):
        """Open the SuraScript 3D Model, Texture & Animation Studio."""
        SuraScriptModelEditor(self.root, model_path=model_path, on_apply=self.insert_exported_code)

    def open_selected_model_in_editor(self):
        """Opens the selected 3D model asset in the 3D Model Studio."""
        selected = self.assets_tree.selection()
        if not selected:
            self.open_model_editor(None)
            return
        item = self.assets_tree.item(selected[0])
        values = item.get("values", [])
        if values and len(values) >= 1:
            self.open_model_editor(values[0])
        else:
            self.open_model_editor(None)

    def insert_exported_code(self, code_snippet: str):
        """Transfers/inserts generated 2D/3D game or asset code cleanly into the editor & live viewport."""
        snippet = code_snippet or ""
        upper_s = snippet.upper()
        is_full_world = any(
            marker in upper_s
            for marker in (".SURAGL.INIT", ".SURAGL.RUN.LOOP", ".SURASCRIPTENGINE.CLEAR.SCREEN", "WORLD BUILDER")
        )
        if is_full_world:
            self.text_area.delete("1.0", tk.END)
            self.text_area.insert("1.0", snippet.strip() + "\n")
        else:
            self.text_area.insert(tk.INSERT, f"\n{snippet}\n")

        self._update_line_numbers()
        self._highlight_syntax()
        target_mode = self._detect_code_engine_mode(self.text_area.get("1.0", "end-1c"))
        self.apply_engine_mode(target_mode, locked=self._mode_locked_by_project)
        self._on_tahoe_sidebar_select("code")
        if self.live_preview_panel is not None:
            self.live_preview_panel.refresh_now()
        self.lbl_status.config(text=f"✓ Oyun/dünya kodu doğrudan {target_mode.upper()} editöre aktarıldı.")

    def open_project_manager(self):
        """Open the SuraScript Project Manager."""
        win = tk.Toplevel(self.root)
        ProjectManager(win, on_open_project=self.load_project_file)

    def load_project_file(self, script_path: str, project_info: dict):
        """Load project script file into the editor (verifying all 8 ecosystem formats and unsealing SURAEXCL1)."""
        if os.path.exists(script_path):
            from surascript.engine.file_registry import (
                find_project_root,
                read_sura_script_text,
                verify_project_ecosystem_integrity,
            )
            proj_root = find_project_root(script_path)
            if proj_root:
                integrity = verify_project_ecosystem_integrity(proj_root, raise_on_error=False)
                if not integrity["valid"]:
                    try:
                        if self.root.winfo_viewable():
                            messagebox.showerror(
                                "Sura Ekosistem Bütünlük Hatası",
                                integrity["error_message"],
                                parent=self.root,
                            )
                    except Exception:
                        pass
                    self.log_to_console(f"✗ {integrity['error_message']}", error=True)
                    self.lbl_status.config(text="Eksik Sura formatı — Proje açılamadı")
                    return
            content = read_sura_script_text(script_path)
            self.text_area.delete("1.0", tk.END)
            self.text_area.insert("1.0", content)
            self.current_file = script_path
            self.active_project = project_info
            self._update_line_numbers()
            self._highlight_syntax()
            self.lbl_status.config(text=f"Proje Yüklendi: {project_info.get('title', 'İsimsiz Proje')}")
            proj_mode = str(project_info.get("engine_type", "")).lower().strip()
            if proj_mode not in ("2d", "3d"):
                proj_mode = self._detect_code_engine_mode(content)
            self.apply_engine_mode(proj_mode, locked=True)
            self._on_tahoe_sidebar_select("code")
            if self.intelligence_panel is not None:
                self.intelligence_panel.schedule_analysis(200)
            if hasattr(self, "btn_effort_status") and project_info.get("path"):
                try:
                    from surascript.editor.project_analytics import analyze_project_effort
                    info = analyze_project_effort(project_info["path"])
                    if info:
                        self.btn_effort_status.config(text=f"⏳ Emek: {info['time_spent_formatted']}")
                except Exception:
                    pass

    def open_exe_builder(self):
        """Open the EXE packager prefilled with current project/file."""
        if not self.current_file:
            if messagebox.askyesno("Betiği Kaydet", "Projeyi EXE olarak derlemeden önce geçerli betiği kaydetmek ister misiniz?"):
                self.save_file_as()
        elif getattr(self, "is_modified", False):
            self.save_file()

        win = tk.Toplevel(self.root)
        prefill_name = "SuraScriptOyun"
        if self.current_file:
            base = os.path.splitext(os.path.basename(self.current_file))[0]
            if base.lower() not in ("main", "game"):
                prefill_name = base.capitalize()
            elif os.path.dirname(self.current_file):
                folder_name = os.path.basename(os.path.dirname(self.current_file))
                if folder_name and folder_name.lower() != "examples":
                    prefill_name = folder_name.capitalize()

        SuraScriptExeBuilder(win, prefill_script_path=self.current_file or "", prefill_name=prefill_name)

    def open_apk_builder(self):
        """Open SuraScript Mobile APK Builder Studio dialog."""
        if not self.current_file:
            if messagebox.askyesno("Betiği Kaydet", "Projeyi Mobil APK olarak derlemeden önce geçerli betiği kaydetmek ister misiniz?"):
                self.save_file_as()
        elif getattr(self, "is_modified", False):
            self.save_file()

        from surascript.editor.apk_builder import SuraScriptApkBuilder
        win = tk.Toplevel(self.root)
        prefill_name = "SuraScriptGame"
        if self.current_file:
            base = os.path.splitext(os.path.basename(self.current_file))[0]
            if base and base.lower() != "main":
                prefill_name = base.capitalize()
            elif os.path.dirname(self.current_file):
                folder_name = os.path.basename(os.path.dirname(self.current_file))
                if folder_name and folder_name.lower() != "examples":
                    prefill_name = folder_name.capitalize()

        SuraScriptApkBuilder(win, prefill_script_path=self.current_file or "", prefill_name=prefill_name)

    def open_swift_builder(self):
        """Open SuraScript Swift 6.x / Apple SwiftPM Package Builder Studio."""
        if self.current_file and getattr(self, "is_modified", False):
            self.save_file()

        from surascript.editor.swift_builder import SuraScriptSwiftBuilder
        win = tk.Toplevel(self.root)
        prefill_name = "SuraSwiftGame"
        if self.current_file:
            base = os.path.splitext(os.path.basename(self.current_file))[0]
            if base and base.lower() not in ("main", "game"):
                prefill_name = base.capitalize()
            elif os.path.dirname(self.current_file):
                folder_name = os.path.basename(os.path.dirname(self.current_file))
                if folder_name and folder_name.lower() != "examples":
                    prefill_name = folder_name.capitalize()

        return SuraScriptSwiftBuilder(win, prefill_script_path=self.current_file or "", prefill_name=prefill_name)

    def open_suragl(self):
        """Launch the SuraGL 3D & Hybrid showcase in an independent process."""
        python_exe = sys.executable
        proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        demo_script = os.path.join(proj_root, "examples", "suragl_cinematic_demo.py")
        subprocess.Popen([python_exe, demo_script], cwd=proj_root)
        self.lbl_status.config(text="SuraGL 3D & Hibrit Motoru başlatıldı.")

    def run_bug_engine(self):
        """Run deterministic algorithmic BugEngine 2.0 on current code and project."""
        from surascript.engine.bug_engine import bug_engine
        raw_code = self.text_area.get("1.0", tk.END).strip()
        if not raw_code:
            messagebox.showwarning("Bug Engine", "Onarılacak herhangi bir kod bulunamadı.")
            return

        healed_code, fixes = bug_engine.heal_script(raw_code)

        # Also heal project assets if active project exists
        project_fixes = []
        if self.active_project and "path" in self.active_project:
            project_fixes = bug_engine.heal_project_assets_and_config(self.active_project["path"])

        total_fixes = len(fixes) + len(project_fixes)
        if total_fixes > 0:
            self.text_area.delete("1.0", tk.END)
            self.text_area.insert("1.0", healed_code)
            self._update_line_numbers()
            self._highlight_syntax()

            # Output to console
            self.console.config(state=tk.NORMAL)
            self.console.insert(tk.END, f"\n{'=' * 68}\n")
            self.console.insert(tk.END, f"  🛠️ BUG ENGINE 2.0: {total_fixes} Hata Deterministik Olarak Onarıldı\n")
            self.console.insert(tk.END, f"{'=' * 68}\n")
            for f in fixes:
                line_no = f.get('line', '?')
                cat = f.get('category', 'Sözdizimi')
                sev = f.get('severity', 'ORTA')
                self.console.insert(tk.END, f"✔ [Satır {line_no}] [{cat}] ({sev})\n")
                self.console.insert(tk.END, f"   Özet     : {f.get('fix', '')}\n")
                if 'explanation' in f:
                    self.console.insert(tk.END, f"   Açıklama : {f['explanation']}\n")
                if f.get('original') and f.get('repaired') and f['original'] != f['repaired']:
                    self.console.insert(tk.END, f"   Hatalı   : {f['original']}\n")
                    self.console.insert(tk.END, f"   Onarılan : {f['repaired']}\n")
                self.console.insert(tk.END, f"{'-' * 68}\n")
            for p in project_fixes:
                self.console.insert(tk.END, f"✔ [Proje Onarımı] {p}\n")
            self.console.see(tk.END)
            self.console.config(state=tk.DISABLED)

            # Open the dedicated Rich Explanation Dialog
            self.show_bug_engine_report_dialog(fixes, project_fixes)
        else:
            messagebox.showinfo("Bug Engine", "Kod ve proje tamamen sağlıklı! Herhangi bir yazım hatası veya eksik varlık bulunamadı.")

    def show_bug_engine_report_dialog(self, fixes: list, project_fixes: list):
        """Displays a dedicated, rich, dark-mode dialog with in-depth explanations for all repaired bugs."""
        dlg = tk.Toplevel(self.root)
        p = self.tahoe_pal
        dlg.title("🛠️ SuraScript Bug Engine 2.0 - Ayrıntılı Teşhis & Onarım Raporu")
        dlg.geometry("820x620")
        dlg.configure(bg=p["bg_primary"])
        dlg.transient(self.root)

        # Header Frame
        hdr = tk.Frame(dlg, bg=p["bg_topbar"], padx=16, pady=12)
        hdr.pack(fill=tk.X)

        total_fixes = len(fixes) + len(project_fixes)
        tk.Label(
            hdr, text=f"✔ Toplam {total_fixes} Hata Deterministik Algoritmalarla Onarıldı & Doğrulandı",
            font=("Segoe UI", 12, "bold"), fg=p["success_fg"], bg=p["bg_topbar"]
        ).pack(anchor="w")

        # Category and severity stats
        crit_count = sum(1 for f in fixes if f.get("severity") == "KRİTİK")
        high_count = sum(1 for f in fixes if f.get("severity") == "YÜKSEK")
        mid_count = sum(1 for f in fixes if f.get("severity") in ("ORTA", "BİLGİ", None))

        stats_text = f"Kritiklik: {crit_count} Kritik  |  {high_count} Yüksek  |  {mid_count} Orta/Bilgi  •  0 Yapay Zeka (100% Deterministik Kural)"
        tk.Label(hdr, text=stats_text, font=("Segoe UI", 9), fg=p["text_secondary"], bg=p["bg_topbar"]).pack(anchor="w", pady=(3, 0))

        # Main Text Area with Scrollbar
        content_frame = tk.Frame(dlg, bg=p["bg_primary"], padx=12, pady=10)
        content_frame.pack(fill=tk.BOTH, expand=True)

        scroll = tk.Scrollbar(content_frame)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        txt = tk.Text(
            content_frame, bg=p["code_bg"], fg=p["code_fg"], font=("Consolas", 10),
            yscrollcommand=scroll.set, wrap=tk.WORD, bd=0, padx=10, pady=10
        )
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.config(command=txt.yview)

        # Tags styling
        txt.tag_configure("title", font=("Segoe UI", 11, "bold"), foreground=p["accent_secondary"])
        txt.tag_configure("crit", foreground=p["error"], font=("Consolas", 10, "bold"))
        txt.tag_configure("high", foreground=p["warning"], font=("Consolas", 10, "bold"))
        txt.tag_configure("mid", foreground=p["success_fg"], font=("Consolas", 10, "bold"))
        txt.tag_configure("label", foreground=p["accent_secondary"], font=("Consolas", 10, "bold"))
        txt.tag_configure("expl", foreground=p["code_fg"])
        txt.tag_configure("sugg", foreground=p["syntax_str"], font=("Consolas", 10, "italic"))
        txt.tag_configure("diff_orig", foreground=p["error"])
        txt.tag_configure("diff_fixed", foreground="#98c379")
        txt.tag_configure("divider", foreground="#444444")

        from surascript.engine.bug_engine import bug_engine
        raw_report = bug_engine.generate_detailed_report(fixes, project_fixes)

        for idx, f in enumerate(fixes, 1):
            line_no = f.get("line", "?")
            cat = f.get("category", "Sözdizimi")
            sev = f.get("severity", "ORTA")
            tag_sev = "crit" if sev == "KRİTİK" else ("high" if sev == "YÜKSEK" else "mid")

            txt.insert(tk.END, f"[{idx}] Satır {line_no} • ", "label")
            txt.insert(tk.END, f"{cat} ", "title")
            txt.insert(tk.END, f"[{sev}]\n", tag_sev)

            txt.insert(tk.END, f"    📌 Özet: {f.get('fix', '')}\n", "expl")

            orig = f.get("original", "")
            rep = f.get("repaired", "")
            if orig and rep and orig != rep:
                txt.insert(tk.END, f"    🔴 Hatalı Kod  : {orig}\n", "diff_orig")
                txt.insert(tk.END, f"    🟢 Onarılan Kod: {rep}\n", "diff_fixed")

            expl = f.get("explanation", "")
            if expl:
                txt.insert(tk.END, f"    📘 Ayrıntılı Açıklama:\n       {expl}\n", "expl")

            sugg = f.get("suggestion", "")
            if sugg:
                txt.insert(tk.END, f"    💡 Geliştirici Tavsiyesi: {sugg}\n", "sugg")

            txt.insert(tk.END, "-" * 76 + "\n", "divider")

        if project_fixes:
            txt.insert(tk.END, "\n📁 PROJE VE VARLIK BÜTÜNLÜĞÜ ONARIMLARI:\n", "title")
            for p in project_fixes:
                txt.insert(tk.END, f"    ✔ {p}\n", "diff_fixed")

        txt.config(state=tk.DISABLED)

        # Footer Buttons
        ftr = tk.Frame(dlg, bg="#252526", padx=16, pady=8)
        ftr.pack(fill=tk.X)

        def copy_report():
            dlg.clipboard_clear()
            dlg.clipboard_append(raw_report)
            messagebox.showinfo("Kopyalandı", "Ayrıntılı Bug Engine raporu panoya kopyalandı!")

        tk.Button(
            ftr, text="📋 Raporu Panoya Kopyala", bg="#0e639c", fg="white",
            relief=tk.FLAT, padx=12, pady=4, command=copy_report
        ).pack(side=tk.LEFT)

        tk.Button(
            ftr, text="Kapat", bg="#3c3c3c", fg="white",
            relief=tk.FLAT, padx=16, pady=4, command=dlg.destroy
        ).pack(side=tk.RIGHT)

    def show_docs(self):
        messagebox.showinfo(
            "SuraScript 31+ Kategori Kılavuzu",
            "SuraScript Yeni Dot-Notation Komutları:\n\n"
            "• .surascript.gameplaydata.* : Güvenli RAM veri koruması\n"
            "• .data.memory.secure/<degisken> : Shadow Memory XOR hile koruması\n"
            "• .gameplay.set.hp/<deger>, .heal/<miktar>, .take.damage/<miktar>\n"
            "• .suragl.init/<w>/<h>/<baslik> : 3D SuraGL Başlatma\n"
            "• .suragl.material.pbr/nesne/albedo/normal/rough/metal\n"
            "• .chunk.create/<id>/<biyom>/<seed>/<mesafe> : Sınırsız Voksel Dünya (meadow, alpine, autumn, canyon)\n"
            "• .chunk.set.biome/<id>/<biyom>, .chunk.set.water_level/<id>/<seviye>\n"
            "• .chunk.optimize.fps/<id>/<mesafe>/aggressive : GPU Culling & Horizon Blending\n"
            "• .assets.register.sprite, .load.map\n"
            "• .music.play.sfx, .play.3dsfx\n"
            "• .time.rewind, .time.scale\n"
            "• .weapon.create, .fps.recoil.set"
        )

    def show_about(self):
        from surascript.editor.about_dialog import show_about_dialog
        show_about_dialog(self.root)

    def show_credits(self):
        from surascript.editor.about_dialog import show_credits_dialog
        show_credits_dialog(self.root)

    def show_version_selector(self):
        from surascript.editor.about_dialog import show_version_dialog
        show_version_dialog(self.root)

    def open_settings(self, initial_tab: int = 0):
        """Opens the SuraScript Settings & Preferences Dialog."""
        from surascript.editor.settings_dialog import show_settings_dialog
        show_settings_dialog(self.root, initial_tab=initial_tab, on_saved=self._on_settings_applied)

    def _on_settings_applied(self):
        """Callback invoked when user saves changes in Settings Dialog."""
        self.apply_live_theme()
        new_dock = settings_mgr.get("general", "assets_panel_dock", "right")
        if new_dock != self.assets_dock_mode:
            self.dock_assets_panel(new_dock)
        # Auto-save aralığı değişmiş olabilir — döngüyü yeniden kur
        self._schedule_autosave()

    def open_test_dialog(self):
        """Open the SuraScript Test Engine 2.0 Diagnostic Studio."""
        from surascript.editor.test_dialog import show_test_dialog
        show_test_dialog(self.root)

    def open_holobench(self):
        """Open the HoloBench Independent Multi-Language Benchmark Studio."""
        try:
            from surascript.holobench.gui import launch_holobench_gui
            launch_holobench_gui(self.root)
        except ImportError as e:
            import tkinter.messagebox as mb
            mb.showerror("HoloBench Hatası", f"HoloBench modülü yüklenemedi:\n{e}")

    def _start_work_time_tracker(self):
        try:
            if self.root.winfo_exists():
                self._work_time_after_id = self.root.after(30000, self._track_work_time_tick)
        except Exception:
            self._work_time_after_id = None

    def _track_work_time_tick(self):
        self._work_time_after_id = None
        try:
            if not self.root.winfo_exists():
                return
            now = time.time()
            if hasattr(self, "_last_user_activity") and (now - self._last_user_activity < 180):
                self._log_activity_to_project(delta_seconds=30)
            self._work_time_after_id = self.root.after(30000, self._track_work_time_tick)
        except Exception:
            pass

    def _log_activity_to_project(self, delta_seconds: int = 0, increment_runs: int = 0, increment_edits: int = 0):
        try:
            proj_dir = None
            if self.active_project and os.path.exists(self.active_project.get("path", "")):
                proj_dir = self.active_project["path"]
            elif self.current_file:
                cand = os.path.dirname(os.path.abspath(self.current_file))
                if os.path.exists(os.path.join(cand, "project.json")):
                    proj_dir = cand

            if proj_dir:
                from surascript.editor.project_analytics import update_project_work_time, analyze_project_effort
                update_project_work_time(
                    proj_dir,
                    delta_seconds=delta_seconds,
                    increment_runs=increment_runs,
                    increment_edits=increment_edits
                )
                info = analyze_project_effort(proj_dir)
                if info and hasattr(self, "btn_effort_status"):
                    self.btn_effort_status.config(text=f"⏳ Emek: {info['time_spent_formatted']}")
        except Exception:
            pass

    def open_effort_dialog(self):
        """Opens the Project Effort Leaderboard and Analytics Dialog."""
        from surascript.editor.project_analytics import show_project_effort_dialog
        projects_dir = os.path.abspath(os.path.join(project_root, "projects"))
        show_project_effort_dialog(self.root, projects_dir, on_open_project=self.load_project_file)


def launch_editor():
    root = tk.Tk()
    app = SuraScriptCodeEditor(root)
    root.mainloop()


if __name__ == "__main__":
    launch_editor()
