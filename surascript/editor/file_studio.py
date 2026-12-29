# -*- coding: utf-8 -*-
"""
Sura File Studio — Unified File Management & Inspection Environment
===================================================================

Independent desktop tool and integrated SuraScript studio for opening, editing,
validating, analyzing, and converting all Sura Script Ecosystem formats:
  .sproj, .sreplay, .sprof, .strace, .sdiag, .sbench, .sassert, .ssnap
  (plus .ss / .sart workspace awareness).
"""

from __future__ import annotations

import json
import os
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any, Callable, Dict, List, Optional

from surascript.editor.apple_theme import (
    SuraStatusBar,
    TahoeTrafficLights,
    apple_font,
    configure_apple_ttk_styles,
    get_tahoe_palette,
    make_apple_button,
    make_tahoe_card,
)
from surascript.editor.assets_loader import apply_window_icon, get_logo_photo_image
from surascript.engine.file_registry import (
    BINARY_PREFERRED_EXTENSIONS,
    ECOSYSTEM_TREE,
    FORMAT_REGISTRY,
    FORMAT_VERSION,
    ENGINE_NAME,
    ENGINE_VERSION,
    ValidationResult,
    capture_project_snapshot,
    compute_benchmark_comparison,
    compute_diagnostics_health,
    compute_profiler_summary,
    convert_sura_storage,
    count_diagnostic_severities,
    create_template_document,
    ensure_common_header,
    evaluate_assertions,
    get_format_spec,
    list_registered_formats,
    load_sura_file,
    normalize_extension,
    save_sura_file,
    scan_project_to_sproj,
    scan_sura_directory,
    validate_document,
)


def _format_bytes(size_bytes: int) -> str:
    val = float(max(0, size_bytes))
    for unit in ("B", "KB", "MB", "GB"):
        if val < 1024.0 or unit == "GB":
            return f"{int(val)} B" if unit == "B" else f"{val:.1f} {unit}"
        val /= 1024.0
    return f"{size_bytes} B"


class SuraFileStudio:
    """
    Unified File Management & Inspection Environment for the Sura Script Ecosystem.
    Can run standalone (`launch_file_studio`) or as a Toplevel inside SuraScript Studio.
    """

    def __init__(
        self,
        root: tk.Misc,
        initial_path: Optional[str] = None,
        initial_dir: Optional[str] = None,
    ):
        self.root = root
        self._owns_window = isinstance(root, (tk.Tk, tk.Toplevel))
        if self._owns_window:
            try:
                apply_window_icon(root)
                root.title("Sura File Studio  •  Unified File Management & Inspection Environment")
                root.geometry("1260x780")
                root.minsize(1020, 640)
            except Exception:
                pass

        self.pal = get_tahoe_palette()
        try:
            configure_apple_ttk_styles(self.root)
        except Exception:
            pass
        if isinstance(self.root, (tk.Tk, tk.Toplevel, tk.Frame)):
            try:
                self.root.configure(bg=self.pal["bg_primary"])
            except Exception:
                pass

        repo_root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        default_dir = initial_dir or os.path.join(repo_root, "projects")
        if not os.path.isdir(default_dir):
            default_dir = repo_root
        self.workspace_dir = os.path.abspath(default_dir)

        self.current_path: Optional[str] = None
        self.current_ext: str = ".sproj"
        self.current_doc: Dict[str, Any] = create_template_document(".sproj", name="SuraProject", engine_mode="3d")
        self.current_meta: Dict[str, Any] = {
            "encoding": "JSON",
            "file_size": 0,
            "uncompressed_size": 0,
            "chunk_count": 1,
            "sha256": "-",
        }
        self.last_validation: ValidationResult = validate_document(self.current_doc, ".sproj")
        self._scanned_files: List[Dict[str, Any]] = []
        self._replay_after_id: Optional[str] = None
        self._replay_playing: bool = False
        self._replay_index: int = 0
        self._diag_severity_filter: str = "all"

        self._build_ui()
        self.root.bind("<Destroy>", self._on_destroy, add="+")

        self.scan_directory(self.workspace_dir)
        if initial_path and os.path.isfile(initial_path):
            self.open_file_path(initial_path)
        else:
            self._refresh_all_views()

    def _on_destroy(self, event=None) -> None:
        if event is None or event.widget is self.root:
            self._stop_replay_timer()

    def _stop_replay_timer(self) -> None:
        self._replay_playing = False
        if self._replay_after_id is not None:
            try:
                self.root.after_cancel(self._replay_after_id)
            except Exception:
                pass
            self._replay_after_id = None

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        p = self.pal

        # Top Bar
        topbar = tk.Frame(
            self.root, bg=p["bg_topbar"], height=52,
            highlightthickness=1, highlightbackground=p["border"], padx=10,
        )
        topbar.pack(side=tk.TOP, fill=tk.X)
        topbar.pack_propagate(False)

        TahoeTrafficLights(topbar, bg=p["bg_topbar"]).pack(side=tk.LEFT, padx=(2, 10))
        self._logo_photo = get_logo_photo_image(size=(26, 26))
        if self._logo_photo:
            tk.Label(topbar, image=self._logo_photo, bg=p["bg_topbar"], bd=0).pack(side=tk.LEFT, padx=(0, 8))

        title_box = tk.Frame(topbar, bg=p["bg_topbar"])
        title_box.pack(side=tk.LEFT, fill=tk.Y, pady=6)
        tk.Label(
            title_box, text="Sura File Studio",
            bg=p["bg_topbar"], fg=p["text_primary"], font=apple_font(12, "bold"), anchor="w",
        ).pack(anchor="w")
        tk.Label(
            title_box, text="Unified File Management & Inspection Environment",
            bg=p["bg_topbar"], fg=p["text_secondary"], font=apple_font(8), anchor="w",
        ).pack(anchor="w")

        # Action Buttons on right
        make_apple_button(
            topbar, "✓ Doğrula", self.validate_current,
            accent=p["success"], fg="#FFFFFF", size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.RIGHT, padx=3, pady=9)
        make_apple_button(
            topbar, "⇄ JSON / Binary", self.toggle_storage_format,
            accent=p["accent_lavender"], fg="#FFFFFF", size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.RIGHT, padx=3, pady=9)
        make_apple_button(
            topbar, "💾 Kaydet", self.save_current_file,
            accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.RIGHT, padx=3, pady=9)
        make_apple_button(
            topbar, "📂 Dosya Aç", self.open_file_dialog,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=9, pady=4, pal=p,
        ).pack(side=tk.RIGHT, padx=3, pady=9)
        make_apple_button(
            topbar, "＋ Yeni", self.open_new_format_menu,
            accent=p["glass_surface"], fg=p["accent_secondary"], size=8, padx=9, pady=4, pal=p,
        ).pack(side=tk.RIGHT, padx=3, pady=9)

        # Bottom Status Bar
        self.status_bar = SuraStatusBar(
            self.root,
            runtime_info=f"Sura File Registry v{FORMAT_VERSION} • {ENGINE_NAME} {ENGINE_VERSION}",
            pal=p,
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # Main Paned Layout (Left Explorer | Right Multi-Tab Inspector)
        paned = tk.PanedWindow(
            self.root, orient=tk.HORIZONTAL, bg=p["bg_primary"],
            sashwidth=6, sashrelief=tk.FLAT, bd=0,
        )
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        # ---------------- LEFT EXPLORER SIDEBAR ----------------
        left_panel = tk.Frame(
            paned, bg=p["bg_sidebar"], width=340,
            highlightthickness=1, highlightbackground=p["border"],
        )
        paned.add(left_panel, minsize=280)

        # Section 1: Ecosystem Registry Quick Create / Switch
        tk.Label(
            left_panel, text="SURA EKOSİSTEM FORMATLARI (8 FORMAT)",
            bg=p["bg_topbar"], fg=p["text_secondary"], font=apple_font(8, "bold"),
            anchor="w", padx=10, pady=6,
        ).pack(fill=tk.X)

        reg_grid = tk.Frame(left_panel, bg=p["bg_sidebar"], padx=8, pady=6)
        reg_grid.pack(fill=tk.X)

        for idx, spec in enumerate(list_registered_formats()):
            r, c = divmod(idx, 2)
            bin_tag = " [BIN]" if spec.binary_recommended else ""
            btn = make_apple_button(
                reg_grid,
                f"{spec.extension}{bin_tag}",
                lambda e=spec.extension: self.new_document(e),
                accent=p["glass_surface"], fg=p["text_primary"],
                size=8, bold=True, padx=6, pady=4, pal=p,
            )
            btn.grid(row=r, column=c, sticky="ew", padx=3, pady=2)
        reg_grid.grid_columnconfigure(0, weight=1)
        reg_grid.grid_columnconfigure(1, weight=1)

        # Project Helper Buttons
        proj_actions = tk.Frame(left_panel, bg=p["bg_sidebar"], padx=8, pady=4)
        proj_actions.pack(fill=tk.X)
        make_apple_button(
            proj_actions, "📁 Klasör Tara", self.choose_workspace_dir,
            accent=p["bg_input"], fg=p["text_primary"], size=8, bold=False, padx=7, pady=3, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 4), fill=tk.X, expand=True)
        make_apple_button(
            proj_actions, "📦 .sproj Üret", self.generate_sproj_from_dir,
            accent=p["bg_input"], fg=p["accent_secondary"], size=8, bold=True, padx=7, pady=3, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 4), fill=tk.X, expand=True)
        make_apple_button(
            proj_actions, "📸 .ssnap Al", self.capture_snapshot_from_dir,
            accent=p["bg_input"], fg=p["teal"], size=8, bold=True, padx=7, pady=3, pal=p,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Section 2: Scanned Workspace Files
        self.lbl_workspace = tk.Label(
            left_panel, text="ÇALIŞMA ALANI DOSYALARI",
            bg=p["bg_topbar"], fg=p["text_secondary"], font=apple_font(8, "bold"),
            anchor="w", padx=10, pady=6,
        )
        self.lbl_workspace.pack(fill=tk.X, pady=(4, 0))

        tree_wrap = tk.Frame(left_panel, bg=p["bg_secondary"])
        tree_wrap.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        self.file_tree = ttk.Treeview(
            tree_wrap,
            columns=("ext", "enc", "size"),
            show="tree headings",
            selectmode="browse",
        )
        self.file_tree.heading("#0", text="Dosya")
        self.file_tree.heading("ext", text="Uzantı")
        self.file_tree.heading("enc", text="Biçim")
        self.file_tree.heading("size", text="Boyut")
        self.file_tree.column("#0", width=155)
        self.file_tree.column("ext", width=62, anchor="center")
        self.file_tree.column("enc", width=68, anchor="center")
        self.file_tree.column("size", width=55, anchor="e")
        self.file_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        sb = ttk.Scrollbar(tree_wrap, orient=tk.VERTICAL, command=self.file_tree.yview)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_tree.configure(yscrollcommand=sb.set)
        self.file_tree.bind("<<TreeviewSelect>>", self._on_workspace_tree_select)

        # ---------------- RIGHT WORKSPACE ----------------
        right_panel = tk.Frame(
            paned, bg=p["bg_secondary"],
            highlightthickness=1, highlightbackground=p["border"],
        )
        paned.add(right_panel, minsize=620)

        # Active File Banner
        banner = tk.Frame(right_panel, bg=p["glass_surface"], padx=14, pady=10)
        banner.pack(fill=tk.X)
        self.lbl_active_title = tk.Label(
            banner, text="Sura Project (.sproj)", bg=p["glass_surface"],
            fg=p["text_primary"], font=apple_font(12, "bold"), anchor="w",
        )
        self.lbl_active_title.pack(side=tk.LEFT)

        self.lbl_active_badge = tk.Label(
            banner, text="GEÇERLİ ✓", bg=p["success_bg"], fg=p["success_fg"],
            font=apple_font(8, "bold"), padx=8, pady=3,
        )
        self.lbl_active_badge.pack(side=tk.RIGHT)

        self.lbl_active_path = tk.Label(
            banner, text="Bellek Belgesi (Kaydedilmedi)", bg=p["glass_surface"],
            fg=p["text_secondary"], font=apple_font(8, mono=True), anchor="e",
        )
        self.lbl_active_path.pack(side=tk.RIGHT, padx=12)

        # Tabs
        self.notebook = ttk.Notebook(right_panel)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 10))

        self.tab_inspector = tk.Frame(self.notebook, bg=p["bg_secondary"], padx=10, pady=10)
        self.tab_header_schema = tk.Frame(self.notebook, bg=p["bg_secondary"], padx=10, pady=10)
        self.tab_editor = tk.Frame(self.notebook, bg=p["bg_secondary"], padx=10, pady=10)
        self.tab_convert = tk.Frame(self.notebook, bg=p["bg_secondary"], padx=10, pady=10)
        self.tab_registry = tk.Frame(self.notebook, bg=p["bg_secondary"], padx=10, pady=10)

        self.notebook.add(self.tab_inspector, text=" 🔍 Stüdyo İnceleyici ")
        self.notebook.add(self.tab_header_schema, text=" 📋 Başlık & Doğrulama ")
        self.notebook.add(self.tab_editor, text=" 📝 Yapısal Düzenleyici ")
        self.notebook.add(self.tab_convert, text=" ⇄ Dönüştür & İkili Veri ")
        self.notebook.add(self.tab_registry, text=" 📚 Ekosistem Kayıt Defteri ")

        self._build_header_schema_tab()
        self._build_editor_tab()
        self._build_convert_tab()
        self._build_registry_tab()

    # ------------------------------------------------------------------
    # Tab Builders
    # ------------------------------------------------------------------

    def _build_header_schema_tab(self) -> None:
        p = self.pal
        card_hdr = make_tahoe_card(self.tab_header_schema, title="Standart Sura Dosya Başlığı (Common Header)", pal=p, padx=12, pady=10)
        card_hdr.pack(fill=tk.X, pady=(0, 10))

        self._header_labels: Dict[str, tk.Label] = {}
        fields = [
            ("format", "Biçim (format)"),
            ("extension", "Uzantı (extension)"),
            ("format_version", "Biçim Sürümü"),
            ("engine", "Motor (engine)"),
            ("engine_version", "Motor Sürümü"),
            ("encoding", "Depolama (encoding)"),
            ("sha256", "SHA-256"),
        ]
        for key, label in fields:
            row = tk.Frame(card_hdr, bg=p["glass_surface"])
            row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=label, width=22, anchor="w", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(9)).pack(side=tk.LEFT)
            val_lbl = tk.Label(row, text="-", anchor="w", bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(9, "bold", mono=True))
            val_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)
            self._header_labels[key] = val_lbl

        btn_row = tk.Frame(self.tab_header_schema, bg=p["bg_secondary"])
        btn_row.pack(fill=tk.X, pady=(0, 8))
        make_apple_button(
            btn_row, "✓ Şema Doğrulaması Çalıştır", self.validate_current,
            accent=p["success"], fg="#FFFFFF", size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 6))
        make_apple_button(
            btn_row, "🛠 Eksik Başlık / Şema Alanlarını Onar", self.repair_current_document,
            accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.LEFT)

        card_val = make_tahoe_card(self.tab_header_schema, title="Doğrulama Sonuçları & İstatistikler", pal=p, padx=12, pady=10)
        card_val.pack(fill=tk.BOTH, expand=True)
        self.txt_validation = tk.Text(
            card_val, bg=p["code_bg"], fg=p["code_fg"], font=apple_font(9, mono=True),
            relief=tk.FLAT, wrap=tk.WORD, height=14,
        )
        self.txt_validation.pack(fill=tk.BOTH, expand=True)

    def _build_editor_tab(self) -> None:
        p = self.pal
        bar = tk.Frame(self.tab_editor, bg=p["bg_secondary"])
        bar.pack(fill=tk.X, pady=(0, 6))
        make_apple_button(
            bar, "✨ Biçimlendir (Prettify)", self.prettify_editor_json,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=8, pady=3, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 6))
        make_apple_button(
            bar, "✔ Değişiklikleri Uygula", self.apply_editor_changes,
            accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=10, pady=3, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 6))
        make_apple_button(
            bar, "💾 Farklı Kaydet...", self.save_current_file_as,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=8, pady=3, pal=p,
        ).pack(side=tk.LEFT)
        self.lbl_editor_status = tk.Label(
            bar, text="JSON hazır", bg=p["bg_secondary"], fg=p["success_fg"], font=apple_font(8, "bold"),
        )
        self.lbl_editor_status.pack(side=tk.RIGHT)

        self.txt_json_editor = tk.Text(
            self.tab_editor, bg=p["code_bg"], fg=p["code_fg"], insertbackground=p["accent_secondary"],
            font=apple_font(10, mono=True), relief=tk.FLAT, undo=True, wrap=tk.NONE,
        )
        y_scroll = ttk.Scrollbar(self.tab_editor, orient=tk.VERTICAL, command=self.txt_json_editor.yview)
        x_scroll = ttk.Scrollbar(self.tab_editor, orient=tk.HORIZONTAL, command=self.txt_json_editor.xview)
        self.txt_json_editor.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.txt_json_editor.pack(fill=tk.BOTH, expand=True)

    def _build_convert_tab(self) -> None:
        p = self.pal
        card = make_tahoe_card(self.tab_convert, title="Büyük Dosya İkili Konteyneri (SURABIN1) & Dönüştürme", pal=p, padx=14, pady=12)
        card.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            card,
            text=(
                "Özellikle .sreplay, .ssnap ve .sprof gibi büyük hacimli dosyalar için tasarlanan SURABIN1 ikili formatı;\n"
                "parçalı (chunked) zlib sıkıştırma, CRC32 parça sağlama toplamı, SHA-256 bütünlük doğrulaması ve\n"
                "standart 5 alanlı Sura dosya başlığını tek konteynerde birleştirir. JSON <-> SURABIN1 dönüşümü kayıpsızdır."
            ),
            bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(9), justify="left", anchor="w",
        ).pack(fill=tk.X, pady=(0, 10))

        self.lbl_convert_info = tk.Label(
            card, text="", bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(9, "bold", mono=True),
            justify="left", anchor="w",
        )
        self.lbl_convert_info.pack(fill=tk.X, pady=(0, 10))

        row = tk.Frame(card, bg=p["glass_surface"])
        row.pack(fill=tk.X)
        make_apple_button(
            row, "📦 SURABIN1 İkili Olarak Kaydet", lambda: self.convert_active_storage(to_binary=True),
            accent=p["accent_lavender"], fg="#FFFFFF", size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 8))
        make_apple_button(
            row, "📄 UTF-8 JSON Olarak Kaydet", lambda: self.convert_active_storage(to_binary=False),
            accent=p["accent_secondary"], fg="#FFFFFF", size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 8))
        make_apple_button(
            row, "📑 Analiz Raporu (.md) Dışa Aktar", self.export_markdown_report,
            accent=p["glass_surface"], fg=p["text_primary"], size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.LEFT)

        card_tree = make_tahoe_card(self.tab_convert, title="Sura Script Dosya Ailesi Yapısı", pal=p, padx=14, pady=12)
        card_tree.pack(fill=tk.BOTH, expand=True)
        eco_text = (
            "SURA SCRIPT ECOSYSTEM\n"
            "│\n"
            "├── DEVELOPMENT\n"
            "│   ├── .ss      (SuraScript Source Code)\n"
            "│   ├── .sart    (Sura Artificial Runtime Tree)\n"
            "│   └── .sproj   (Sura Project & Dependencies)\n"
            "│\n"
            "├── DEBUGGING & ANALYSIS\n"
            "│   ├── .sreplay (Replay Studio — Binary Supported)\n"
            "│   ├── .sprof   (Performance Lab — Binary Supported)\n"
            "│   ├── .strace  (Diagnostic Center — Execution Trace)\n"
            "│   ├── .sdiag   (Diagnostic Center — Health & Errors)\n"
            "│   ├── .sbench  (Performance Lab — Version Comparison)\n"
            "│   ├── .sassert (Validation Engine — Automated Rules)\n"
            "│   └── .ssnap   (Snapshot Manager — Binary Supported)\n"
            "│\n"
            "└── EXPORT\n"
            "    ├── Windows EXE\n"
            "    └── Android APK\n"
        )
        lbl = tk.Label(
            card_tree, text=eco_text, bg=p["code_bg"], fg=p["code_fg"],
            font=apple_font(9, mono=True), justify="left", anchor="nw", padx=12, pady=10,
        )
        lbl.pack(fill=tk.BOTH, expand=True)

    def _build_registry_tab(self) -> None:
        p = self.pal
        cols = ("ext", "name", "category", "studio", "binary", "role")
        tree = ttk.Treeview(self.tab_registry, columns=cols, show="headings", selectmode="browse")
        tree.heading("ext", text="Uzantı")
        tree.heading("name", text="Resmî Adı")
        tree.heading("category", text="Kategori")
        tree.heading("studio", text="Stüdyo Modülü")
        tree.heading("binary", text="İkili Konteyner")
        tree.heading("role", text="Görevi")

        tree.column("ext", width=80, anchor="center")
        tree.column("name", width=130)
        tree.column("category", width=155)
        tree.column("studio", width=140)
        tree.column("binary", width=120, anchor="center")
        tree.column("role", width=260)

        for spec in list_registered_formats():
            bin_txt = "Önerilen (Büyük)" if spec.binary_recommended else "Destekli"
            tree.insert("", tk.END, values=(
                spec.extension, spec.official_name, spec.category, spec.studio_name, bin_txt, spec.role_tr
            ))
        tree.pack(fill=tk.BOTH, expand=True)
        tree.bind("<Double-1>", lambda _e: self._create_from_registry_row(tree))

    def _create_from_registry_row(self, tree: ttk.Treeview) -> None:
        sel = tree.selection()
        if not sel:
            return
        ext = tree.item(sel[0], "values")[0]
        self.new_document(ext)
        self.notebook.select(self.tab_inspector)

    # ------------------------------------------------------------------
    # Dynamic Studio Inspector Rendering (Adapts per Extension!)
    # ------------------------------------------------------------------

    def _render_inspector_tab(self) -> None:
        self._stop_replay_timer()
        for child in self.tab_inspector.winfo_children():
            child.destroy()

        p = self.pal
        ext = self.current_ext
        doc = self.current_doc
        spec = get_format_spec(ext)

        # Header card describing the dedicated studio tool for this extension
        studio_title = spec.studio_name if spec else "Sura Inspector"
        official_name = spec.official_name if spec else ext
        desc = spec.description_tr if spec else ""
        top_card = make_tahoe_card(self.tab_inspector, pal=p, padx=12, pady=10)
        top_card.pack(fill=tk.X, pady=(0, 10))
        tk.Label(
            top_card, text=f"{studio_title}  •  {official_name} ({ext})",
            bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(11, "bold"), anchor="w",
        ).pack(anchor="w")
        if desc:
            tk.Label(
                top_card, text=desc, bg=p["glass_surface"], fg=p["text_secondary"],
                font=apple_font(9), anchor="w",
            ).pack(anchor="w", pady=(2, 0))

        if ext == ".sproj":
            self._render_sproj_inspector(doc)
        elif ext == ".sreplay":
            self._render_sreplay_inspector(doc)
        elif ext == ".sprof":
            self._render_sprof_inspector(doc)
        elif ext == ".sbench":
            self._render_sbench_inspector(doc)
        elif ext == ".strace":
            self._render_strace_inspector(doc)
        elif ext == ".sdiag":
            self._render_sdiag_inspector(doc)
        elif ext == ".sassert":
            self._render_sassert_inspector(doc)
        elif ext == ".ssnap":
            self._render_ssnap_inspector(doc)
        else:
            tk.Label(
                self.tab_inspector,
                text="Genel Sura belgesi. Ayrıntılar için Düzenleyici veya Doğrulama sekmesini kullanın.",
                bg=p["bg_secondary"], fg=p["text_secondary"], font=apple_font(10),
            ).pack(anchor="w", pady=12)

    def _add_kpi_row(self, parent: tk.Misc, items: List[tuple]) -> None:
        p = self.pal
        row = tk.Frame(parent, bg=p["bg_secondary"])
        row.pack(fill=tk.X, pady=(0, 10))
        for title, value, color in items:
            card = make_tahoe_card(row, pal=p, padx=12, pady=8)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
            tk.Label(card, text=title, bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(anchor="w")
            tk.Label(card, text=str(value), bg=p["glass_surface"], fg=color, font=apple_font(13, "bold", mono=True)).pack(anchor="w", pady=(2, 0))

    def _render_sproj_inspector(self, doc: Dict[str, Any]) -> None:
        p = self.pal
        proj = doc.get("project", {}) if isinstance(doc.get("project"), dict) else {}
        files = doc.get("files", {}) if isinstance(doc.get("files"), dict) else {}
        deps = doc.get("dependencies", []) if isinstance(doc.get("dependencies"), list) else []
        build = doc.get("build", {}) if isinstance(doc.get("build"), dict) else {}

        total_files = sum(len(v) for v in files.values() if isinstance(v, list))
        self._add_kpi_row(self.tab_inspector, [
            ("PROJE ADI", proj.get("name", "-"), p["text_primary"]),
            ("MOTOR MODU", str(proj.get("mode", "-")).upper(), p["accent_secondary"]),
            ("YÖNETİLEN DOSYA", total_files, p["teal"]),
            ("BAĞIMLILIK", len(deps), p["accent_lavender"]),
        ])

        body = tk.Frame(self.tab_inspector, bg=p["bg_secondary"])
        body.pack(fill=tk.BOTH, expand=True)

        # Managed Files Tree
        left_c = make_tahoe_card(body, title=f"Proje Dosyaları (Giriş: {proj.get('entry_script', 'main.ss')})", pal=p, padx=10, pady=8)
        left_c.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        ftree = ttk.Treeview(left_c, columns=("group",), show="tree headings")
        ftree.heading("#0", text="Yol")
        ftree.heading("group", text="Grup")
        ftree.column("#0", width=260)
        ftree.column("group", width=110)
        for grp in ("scripts", "behavior_trees", "scenes", "assets"):
            for item in files.get(grp, []) or []:
                ftree.insert("", tk.END, text=str(item), values=(grp,))
        ftree.pack(fill=tk.BOTH, expand=True)

        # Dependencies & Build Targets
        right_c = make_tahoe_card(body, title="Bağımlılıklar & Hedef Platformlar", pal=p, padx=10, pady=8)
        right_c.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 0))
        dtree = ttk.Treeview(right_c, columns=("ver", "opt"), show="tree headings")
        dtree.heading("#0", text="Modül / Paket")
        dtree.heading("ver", text="Sürüm")
        dtree.heading("opt", text="Zorunluluk")
        dtree.column("#0", width=160)
        dtree.column("ver", width=90)
        dtree.column("opt", width=90)
        for d in deps:
            if isinstance(d, dict):
                dtree.insert("", tk.END, text=d.get("name", "?"), values=(d.get("version", "*"), "İsteğe Bağlı" if d.get("optional") else "Zorunlu"))
            else:
                dtree.insert("", tk.END, text=str(d), values=("*", "Zorunlu"))
        dtree.pack(fill=tk.BOTH, expand=True)
        targets = ", ".join(build.get("targets", []) or [])
        tk.Label(
            right_c, text=f"Derleme Hedefleri: {targets or '-'}  •  Strict Mod: {build.get('strict_mode', False)}",
            bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8, mono=True), anchor="w",
        ).pack(fill=tk.X, pady=(6, 0))

    def _render_sreplay_inspector(self, doc: Dict[str, Any]) -> None:
        p = self.pal
        sess = doc.get("session", {}) if isinstance(doc.get("session"), dict) else {}
        frames = doc.get("frames", []) if isinstance(doc.get("frames"), list) else []
        events = doc.get("events", []) if isinstance(doc.get("events"), list) else []

        self._add_kpi_row(self.tab_inspector, [
            ("TOPLAM KARE", len(frames), p["accent_secondary"]),
            ("TİCK HIZI", f"{sess.get('tick_rate_hz', 60)} Hz", p["teal"]),
            ("SÜRE", f"{sess.get('duration_sec', 0)} sn", p["success_fg"]),
            ("OLAYLAR", len(events), p["warning"]),
        ])

        ctrl = make_tahoe_card(self.tab_inspector, title="Replay Studio — Kare Oynatıcı", pal=p, padx=10, pady=8)
        ctrl.pack(fill=tk.X, pady=(0, 8))

        self._replay_index = 0
        self._lbl_replay_frame = tk.Label(
            ctrl, text="", bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(9, "bold", mono=True), anchor="w",
        )
        self._lbl_replay_frame.pack(fill=tk.X, pady=(0, 6))

        btn_bar = tk.Frame(ctrl, bg=p["glass_surface"])
        btn_bar.pack(fill=tk.X)
        make_apple_button(
            btn_bar, "▶ Oynat / Duraklat", self._toggle_replay_playback,
            accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 8))

        max_idx = max(0, len(frames) - 1)
        self._replay_scale = tk.Scale(
            btn_bar, from_=0, to=max_idx, orient=tk.HORIZONTAL, showvalue=False,
            bg=p["glass_surface"], fg=p["text_primary"], troughcolor=p["bg_input"],
            highlightthickness=0, command=self._on_replay_scrub,
        )
        self._replay_scale.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self._txt_replay_detail = tk.Text(
            self.tab_inspector, bg=p["code_bg"], fg=p["code_fg"], font=apple_font(9, mono=True), relief=tk.FLAT,
        )
        self._txt_replay_detail.pack(fill=tk.BOTH, expand=True)
        self._update_replay_frame_view(0)

    def _on_replay_scrub(self, val_str: str) -> None:
        try:
            self._update_replay_frame_view(int(float(val_str)))
        except Exception:
            pass

    def _toggle_replay_playback(self) -> None:
        if self._replay_playing:
            self._stop_replay_timer()
            return
        frames = self.current_doc.get("frames", [])
        if not frames:
            return
        self._replay_playing = True
        self._advance_replay_step()

    def _advance_replay_step(self) -> None:
        if not self._replay_playing:
            return
        frames = self.current_doc.get("frames", [])
        if not frames:
            self._stop_replay_timer()
            return
        self._replay_index = (self._replay_index + 1) % len(frames)
        try:
            if hasattr(self, "_replay_scale"):
                self._replay_scale.set(self._replay_index)
        except Exception:
            pass
        self._update_replay_frame_view(self._replay_index)
        self._replay_after_id = self.root.after(180, self._advance_replay_step)

    def _update_replay_frame_view(self, index: int) -> None:
        frames = self.current_doc.get("frames", []) if isinstance(self.current_doc.get("frames"), list) else []
        if not frames:
            if hasattr(self, "_lbl_replay_frame"):
                self._lbl_replay_frame.configure(text="Kare kaydı bulunmuyor.")
            return
        idx = max(0, min(len(frames) - 1, index))
        self._replay_index = idx
        fr = frames[idx]
        if hasattr(self, "_lbl_replay_frame"):
            self._lbl_replay_frame.configure(
                text=f"Kare {idx + 1}/{len(frames)}  •  Tick: {fr.get('tick')}  •  dt: {fr.get('dt')}s  •  Girişler: {fr.get('inputs', [])}"
            )
        if hasattr(self, "_txt_replay_detail"):
            self._txt_replay_detail.delete("1.0", tk.END)
            self._txt_replay_detail.insert("1.0", json.dumps(fr, ensure_ascii=False, indent=2))

    def _render_sprof_inspector(self, doc: Dict[str, Any]) -> None:
        p = self.pal
        samples = doc.get("samples", []) if isinstance(doc.get("samples"), list) else []
        summary = doc.get("summary") or compute_profiler_summary(samples)
        scopes = doc.get("scopes", []) if isinstance(doc.get("scopes"), list) else []

        self._add_kpi_row(self.tab_inspector, [
            ("ORT. FPS", summary.get("avg_fps", 0), p["success_fg"]),
            ("P95 KARE SÜRESİ", f"{summary.get('p95_frame_ms', 0)} ms", p["accent_secondary"]),
            ("TEPE BELLEK", f"{summary.get('peak_memory_mb', 0)} MB", p["warning"]),
            ("ÖRNEK SAYISI", len(samples), p["teal"]),
        ])

        # Frame Time Bar Chart on Canvas
        chart_card = make_tahoe_card(self.tab_inspector, title="Performance Lab — Kare Süresi Grafiği (ms)", pal=p, padx=10, pady=8)
        chart_card.pack(fill=tk.X, pady=(0, 8))
        cv = tk.Canvas(chart_card, height=160, bg=p["code_bg"], highlightthickness=0)
        cv.pack(fill=tk.X)

        if samples:
            w, h = 760, 150
            max_ms = max(max(float(s.get("frame_ms", 1.0)) for s in samples), 16.7)
            bar_w = max(8, min(42, (w - 40) // max(1, len(samples))))
            # 60 FPS target line (16.67 ms)
            target_y = h - 20 - (16.67 / max_ms) * (h - 36)
            cv.create_line(16, target_y, w - 16, target_y, fill=p["success"], dash=(4, 3))
            cv.create_text(w - 20, target_y - 8, text="16.67ms (60 FPS)", fill=p["success_fg"], anchor="e", font=("Consolas", 8))

            for idx, s in enumerate(samples[:50]):
                ms = float(s.get("frame_ms", 0.0))
                bh = (ms / max_ms) * (h - 36)
                x0 = 20 + idx * (bar_w + 3)
                y0 = h - 20 - bh
                col = p["error"] if ms > 20.0 else (p["warning"] if ms > 16.7 else p["accent_primary"])
                cv.create_rectangle(x0, y0, x0 + bar_w, h - 20, fill=col, outline="")
                cv.create_text(x0 + bar_w / 2, h - 10, text=str(s.get("frame", idx)), fill=p["text_muted"], font=("Consolas", 7))

        # Scopes Breakdown
        scope_card = make_tahoe_card(self.tab_inspector, title="Kapsam (Scope) Süre Dökümü", pal=p, padx=10, pady=8)
        scope_card.pack(fill=tk.BOTH, expand=True)
        stree = ttk.Treeview(scope_card, columns=("total", "self", "calls"), show="tree headings")
        stree.heading("#0", text="Kapsam")
        stree.heading("total", text="Toplam (ms)")
        stree.heading("self", text="Öz (ms)")
        stree.heading("calls", text="Çağrı")
        for sc in scopes:
            if isinstance(sc, dict):
                stree.insert("", tk.END, text=sc.get("name", "?"), values=(sc.get("total_ms", 0), sc.get("self_ms", 0), sc.get("calls", 0)))
        stree.pack(fill=tk.BOTH, expand=True)

    def _render_sbench_inspector(self, doc: Dict[str, Any]) -> None:
        p = self.pal
        suite = doc.get("benchmark_suite", {}) if isinstance(doc.get("benchmark_suite"), dict) else {}
        cases = doc.get("cases", []) if isinstance(doc.get("cases"), list) else []
        comp = compute_benchmark_comparison(cases)

        self._add_kpi_row(self.tab_inspector, [
            ("ORTALAMA HIZLANMA", f"{comp.get('avg_speedup', 1.0)}x", p["success_fg"]),
            ("TABAN SÜRÜM", suite.get("baseline_version", "-"), p["text_secondary"]),
            ("ADAY SÜRÜM", suite.get("candidate_version", "-"), p["accent_secondary"]),
            ("GERİLEME", len(comp.get("regressions", [])), p["error"] if comp.get("regressions") else p["success_fg"]),
        ])

        card = make_tahoe_card(self.tab_inspector, title="Performance Lab — Benchmark Karşılaştırma Tablosu", pal=p, padx=10, pady=8)
        card.pack(fill=tk.BOTH, expand=True)
        btree = ttk.Treeview(card, columns=("base", "cand", "ratio", "status"), show="tree headings")
        btree.heading("#0", text="Test Senaryosu")
        btree.heading("base", text="Taban (ms)")
        btree.heading("cand", text="Aday (ms)")
        btree.heading("ratio", text="Hızlanma")
        btree.heading("status", text="Durum")
        for c in cases:
            if isinstance(c, dict):
                ratio = c.get("speedup_ratio", "-")
                status = "İYİLEŞTİ ✓" if c.get("passed", True) else "GERİLEDİ ⚠"
                btree.insert("", tk.END, text=c.get("name", "?"), values=(c.get("baseline_ms"), c.get("candidate_ms"), f"{ratio}x", status))
        btree.pack(fill=tk.BOTH, expand=True)

    def _render_strace_inspector(self, doc: Dict[str, Any]) -> None:
        p = self.pal
        meta = doc.get("trace_meta", {}) if isinstance(doc.get("trace_meta"), dict) else {}
        events = doc.get("events", []) if isinstance(doc.get("events"), list) else []
        max_ts = max((float(e.get("ts_us", 0)) for e in events if isinstance(e, dict)), default=0.0)

        self._add_kpi_row(self.tab_inspector, [
            ("BETİK", meta.get("script", "-"), p["accent_secondary"]),
            ("İZ OLAYI", len(events), p["teal"]),
            ("TOPLAM SÜRE", f"{round(max_ts / 1000.0, 2)} ms", p["success_fg"]),
            ("STRICT KATEGORİ", meta.get("category_strict", False), p["text_primary"]),
        ])

        card = make_tahoe_card(self.tab_inspector, title="Diagnostic Center — Çalışma Zamanı İz Kayıtları (.strace)", pal=p, padx=10, pady=8)
        card.pack(fill=tk.BOTH, expand=True)
        ttree = ttk.Treeview(card, columns=("ts", "cat", "phase", "thread", "line"), show="tree headings")
        ttree.heading("#0", text="Komut / Olay")
        ttree.heading("ts", text="Zaman (µs)")
        ttree.heading("cat", text="Kategori")
        ttree.heading("phase", text="Faz")
        ttree.heading("thread", text="Thread")
        ttree.heading("line", text="Satır")
        for ev in events:
            if isinstance(ev, dict):
                ttree.insert(
                    "", tk.END,
                    text=ev.get("name", "?"),
                    values=(ev.get("ts_us", 0), ev.get("category", "-"), ev.get("phase", "-"), ev.get("thread", "main"), ev.get("line", "-")),
                )
        ttree.pack(fill=tk.BOTH, expand=True)

    def _render_sdiag_inspector(self, doc: Dict[str, Any]) -> None:
        p = self.pal
        diags = doc.get("diagnostics", []) if isinstance(doc.get("diagnostics"), list) else []
        counts = count_diagnostic_severities(diags)
        score = doc.get("health_score", compute_diagnostics_health(diags))

        self._add_kpi_row(self.tab_inspector, [
            ("SAĞLIK PUANI", f"{score} / 100", p["success_fg"] if float(score) >= 80 else p["warning"]),
            ("KRİTİK / HATA", counts["critical"] + counts["error"], p["error"] if (counts["critical"] + counts["error"]) > 0 else p["success_fg"]),
            ("UYARI", counts["warning"], p["warning"]),
            ("BİLGİ", counts["info"], p["teal"]),
        ])

        fbar = tk.Frame(self.tab_inspector, bg=p["bg_secondary"])
        fbar.pack(fill=tk.X, pady=(0, 6))
        for sev in ("all", "critical", "error", "warning", "info"):
            make_apple_button(
                fbar, sev.upper(), lambda s=sev: self._set_diag_filter(s),
                accent=p["accent_secondary"] if self._diag_severity_filter == sev else p["glass_surface"],
                fg="#FFFFFF" if self._diag_severity_filter == sev else p["text_primary"],
                size=8, padx=8, pady=3, pal=p,
            ).pack(side=tk.LEFT, padx=(0, 4))

        card = make_tahoe_card(self.tab_inspector, title="Diagnostic Center — Hata & Öneri Listesi", pal=p, padx=10, pady=8)
        card.pack(fill=tk.BOTH, expand=True)
        dtree = ttk.Treeview(card, columns=("sev", "line", "msg", "sug"), show="tree headings")
        dtree.heading("#0", text="Kod")
        dtree.heading("sev", text="Önem")
        dtree.heading("line", text="Satır")
        dtree.heading("msg", text="Mesaj")
        dtree.heading("sug", text="Öneri")
        dtree.column("#0", width=100)
        dtree.column("sev", width=80, anchor="center")
        dtree.column("line", width=60, anchor="center")
        dtree.column("msg", width=320)
        dtree.column("sug", width=240)
        for d in diags:
            if not isinstance(d, dict):
                continue
            sev = str(d.get("severity", "info")).lower()
            if self._diag_severity_filter != "all" and sev != self._diag_severity_filter:
                continue
            dtree.insert("", tk.END, text=d.get("code", "DIAG"), values=(sev.upper(), d.get("line", "-"), d.get("message", ""), d.get("suggestion", "")))
        dtree.pack(fill=tk.BOTH, expand=True)

    def _set_diag_filter(self, sev: str) -> None:
        self._diag_severity_filter = sev
        self._render_inspector_tab()

    def _render_sassert_inspector(self, doc: Dict[str, Any]) -> None:
        p = self.pal
        policy = doc.get("policy", {}) if isinstance(doc.get("policy"), dict) else {}
        rules = doc.get("rules", []) if isinstance(doc.get("rules"), list) else []
        last_run = doc.get("last_run", {}) if isinstance(doc.get("last_run"), dict) else {}

        self._add_kpi_row(self.tab_inspector, [
            ("POLİTİKA", policy.get("name", "-"), p["text_primary"]),
            ("KURAL SAYISI", len(rules), p["accent_secondary"]),
            ("SON GEÇEN", last_run.get("passed", 0), p["success_fg"]),
            ("SON KALAN", last_run.get("failed", 0), p["error"] if last_run.get("failed", 0) else p["success_fg"]),
        ])

        bar = tk.Frame(self.tab_inspector, bg=p["bg_secondary"])
        bar.pack(fill=tk.X, pady=(0, 8))
        make_apple_button(
            bar, "▶ Hedef Sura Dosyasına Karşı Çalıştır...", self.run_assertions_against_file,
            accent=p["success"], fg="#FFFFFF", size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 8))
        make_apple_button(
            bar, "🧪 Örnek Proje (.sproj) Üzerinde Sına", self.run_assertions_against_sample_sproj,
            accent=p["accent_secondary"], fg="#FFFFFF", size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.LEFT)

        card = make_tahoe_card(self.tab_inspector, title="Validation Engine — Doğrulama Kuralları", pal=p, padx=10, pady=8)
        card.pack(fill=tk.BOTH, expand=True)
        rtree = ttk.Treeview(card, columns=("target", "op", "exp", "sev"), show="tree headings")
        rtree.heading("#0", text="Kural ID")
        rtree.heading("target", text="Hedef Alan")
        rtree.heading("op", text="Operatör")
        rtree.heading("exp", text="Beklenen")
        rtree.heading("sev", text="Önem")
        for r in rules:
            if isinstance(r, dict):
                rtree.insert("", tk.END, text=r.get("id", "?"), values=(r.get("target"), r.get("operator"), repr(r.get("expected")), r.get("severity", "error")))
        rtree.pack(fill=tk.BOTH, expand=True)

    def _render_ssnap_inspector(self, doc: Dict[str, Any]) -> None:
        p = self.pal
        snap = doc.get("snapshot", {}) if isinstance(doc.get("snapshot"), dict) else {}
        rt = doc.get("runtime_state", {}) if isinstance(doc.get("runtime_state"), dict) else {}
        ps = doc.get("project_state", {}) if isinstance(doc.get("project_state"), dict) else {}
        entities = rt.get("entities", []) if isinstance(rt.get("entities"), list) else []

        self._add_kpi_row(self.tab_inspector, [
            ("ANLIK ETİKET", snap.get("label", "-"), p["text_primary"]),
            ("TİCK", rt.get("tick", 0), p["accent_secondary"]),
            ("VARLIK (ENTITY)", len(entities), p["teal"]),
            ("DOSYA HASH", len(ps.get("checksums", {}) or {}), p["accent_lavender"]),
        ])

        card = make_tahoe_card(self.tab_inspector, title=f"Snapshot Manager — Sahne: {rt.get('scene', '-')}", pal=p, padx=10, pady=8)
        card.pack(fill=tk.BOTH, expand=True)
        txt = tk.Text(card, bg=p["code_bg"], fg=p["code_fg"], font=apple_font(9, mono=True), relief=tk.FLAT)
        txt.insert("1.0", json.dumps({"snapshot": snap, "runtime_state": rt, "project_state": ps}, ensure_ascii=False, indent=2))
        txt.configure(state=tk.DISABLED)
        txt.pack(fill=tk.BOTH, expand=True)

    # ------------------------------------------------------------------
    # Core Actions & File Operations
    # ------------------------------------------------------------------

    def scan_directory(self, directory: str) -> List[Dict[str, Any]]:
        self.workspace_dir = os.path.abspath(directory)
        self._scanned_files = scan_sura_directory(self.workspace_dir)
        short = os.path.basename(self.workspace_dir) or self.workspace_dir
        self.lbl_workspace.configure(text=f"ÇALIŞMA ALANI: {short} ({len(self._scanned_files)})")

        from surascript.engine.file_registry import find_project_root, verify_project_ecosystem_integrity
        proj_root = find_project_root(self.workspace_dir)
        if proj_root:
            integrity = verify_project_ecosystem_integrity(proj_root, raise_on_error=False)
            if integrity["valid"]:
                lock_tag = "🔒 Özel Kilit" if integrity["exclusive_locked"] else "🔓 Açık"
                self.status_bar.set_status(f"✓ 8/8 Sura Formatı Tam ({lock_tag}) — {short}", ok=True)
            else:
                self.status_bar.set_status(f"✗ BLOKE: {integrity['error_message']}", ok=False)

        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        for idx, info in enumerate(self._scanned_files):
            self.file_tree.insert(
                "", tk.END, iid=str(idx),
                text=info["rel_path"],
                values=(info["extension"], info["encoding"], _format_bytes(info["size_bytes"])),
            )
        return self._scanned_files

    def choose_workspace_dir(self) -> None:
        chosen = filedialog.askdirectory(title="Sura Çalışma Klasörü Seç", initialdir=self.workspace_dir)
        if chosen:
            self.scan_directory(chosen)

    def _on_workspace_tree_select(self, _event=None) -> None:
        sel = self.file_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self._scanned_files):
            info = self._scanned_files[idx]
            if info["extension"] in FORMAT_REGISTRY:
                self.open_file_path(info["path"])
            else:
                self.status_bar.set_status(f"Kaynak/Ağaç dosyası: {info['rel_path']} ({info['official_name']})")

    def new_document(self, extension: str, name: Optional[str] = None, engine_mode: str = "3d") -> Dict[str, Any]:
        ext = normalize_extension(extension)
        doc_name = name or f"Sura{ext.replace('.', '').capitalize()}"
        self.current_path = None
        self.current_ext = ext
        self.current_doc = create_template_document(ext, name=doc_name, engine_mode=engine_mode)
        self.current_meta = {
            "encoding": "JSON",
            "file_size": 0,
            "uncompressed_size": 0,
            "chunk_count": 1,
            "sha256": "-",
        }
        self._refresh_all_views()
        return self.current_doc

    def open_new_format_menu(self) -> None:
        dlg = tk.Toplevel(self.root)
        dlg.title("Yeni Sura Ekosistem Dosyası Oluştur")
        dlg.geometry("420x360")
        dlg.configure(bg=self.pal["bg_primary"])
        apply_window_icon(dlg)

        tk.Label(
            dlg, text="Oluşturulacak Formatı Seçin:", bg=self.pal["bg_primary"],
            fg=self.pal["text_primary"], font=apple_font(10, "bold"),
        ).pack(anchor="w", padx=14, pady=(12, 6))

        name_var = tk.StringVar(value="YeniSuraDosyasi")
        tk.Entry(dlg, textvariable=name_var, font=apple_font(10)).pack(fill=tk.X, padx=14, pady=(0, 8))

        for spec in list_registered_formats():
            make_apple_button(
                dlg, f"{spec.extension:<8} •  {spec.official_name} ({spec.studio_name})",
                lambda e=spec.extension: (self.new_document(e, name=name_var.get().strip() or None), dlg.destroy()),
                accent=self.pal["glass_surface"], fg=self.pal["text_primary"], size=9, padx=10, pady=4, pal=self.pal,
            ).pack(fill=tk.X, padx=14, pady=2)

    def open_file_dialog(self) -> None:
        patterns = " ".join(f"*{ext}" for ext in FORMAT_REGISTRY.keys())
        path = filedialog.askopenfilename(
            title="Sura Ekosistem Dosyası Aç",
            initialdir=self.workspace_dir,
            filetypes=[("Sura Ecosystem Files", patterns), ("All Files", "*.*")],
        )
        if path:
            self.open_file_path(path)

    def open_file_path(self, path: str) -> None:
        try:
            doc, meta = load_sura_file(path)
            ext = meta.get("extension") or normalize_extension(path)
            self.current_path = os.path.abspath(path)
            self.current_ext = ext if ext in FORMAT_REGISTRY else normalize_extension(path)
            self.current_doc = doc
            self.current_meta = meta
            self._refresh_all_views()
            self.status_bar.set_status(f"Açıldı: {os.path.basename(path)} [{meta['encoding']}]")
        except Exception as exc:
            messagebox.showerror("Dosya Açma Hatası", f"Dosya okunamadı:\n{exc}", parent=self.root)

    def save_current_file(self) -> Optional[str]:
        self.apply_editor_changes(silent=True)
        if not self.current_path:
            return self.save_current_file_as()
        use_bin = "SURABIN1" in str(self.current_meta.get("encoding", ""))
        res = save_sura_file(self.current_path, self.current_doc, binary=use_bin)
        self.current_meta["encoding"] = res["encoding"]
        self.current_meta["file_size"] = res["bytes_written"]
        self.current_meta["sha256"] = res["sha256"]
        self._refresh_all_views()
        self.scan_directory(self.workspace_dir)
        self.status_bar.set_status(f"Kaydedildi: {os.path.basename(self.current_path)} ({res['encoding']})")
        return self.current_path

    def save_current_file_as(self) -> Optional[str]:
        self.apply_editor_changes(silent=True)
        ext = self.current_ext or ".sproj"
        path = filedialog.asksaveasfilename(
            title="Sura Dosyasını Kaydet",
            initialdir=self.workspace_dir,
            defaultextension=ext,
            filetypes=[(f"Sura {ext}", f"*{ext}"), ("All Files", "*.*")],
        )
        if not path:
            return None
        self.current_path = os.path.abspath(path)
        return self.save_current_file()

    def validate_current(self) -> ValidationResult:
        self.apply_editor_changes(silent=True)
        self.last_validation = validate_document(self.current_doc, expected_extension=self.current_ext)
        self._refresh_header_and_validation()
        self.notebook.select(self.tab_header_schema)
        return self.last_validation

    def repair_current_document(self) -> None:
        self.apply_editor_changes(silent=True)
        self.current_doc = ensure_common_header(self.current_doc, self.current_ext)
        self._refresh_all_views()
        self.status_bar.set_status("Standart başlık ve eksik şema bölümleri onarıldı.")

    def toggle_storage_format(self) -> None:
        to_bin = "SURABIN1" not in str(self.current_meta.get("encoding", ""))
        self.convert_active_storage(to_binary=to_bin)

    def convert_active_storage(self, to_binary: bool) -> None:
        self.apply_editor_changes(silent=True)
        if not self.current_path:
            saved = self.save_current_file_as()
            if not saved:
                return
        res = save_sura_file(self.current_path, self.current_doc, binary=to_binary)
        self.current_meta["encoding"] = res["encoding"]
        self.current_meta["file_size"] = res["bytes_written"]
        self.current_meta["sha256"] = res["sha256"]
        self._refresh_all_views()
        self.scan_directory(self.workspace_dir)
        self.status_bar.set_status(
            f"Dönüştürüldü -> {res['encoding']} ({_format_bytes(res['bytes_written'])})"
        )

    def prettify_editor_json(self) -> None:
        try:
            raw = self.txt_json_editor.get("1.0", tk.END).strip()
            parsed = json.loads(raw)
            self.txt_json_editor.delete("1.0", tk.END)
            self.txt_json_editor.insert("1.0", json.dumps(parsed, ensure_ascii=False, indent=2))
            self.lbl_editor_status.configure(text="JSON geçerli ✓", fg=self.pal["success_fg"])
        except Exception as exc:
            self.lbl_editor_status.configure(text=f"JSON Hatası: {exc}", fg=self.pal["error"])

    def apply_editor_changes(self, silent: bool = False) -> bool:
        try:
            raw = self.txt_json_editor.get("1.0", tk.END).strip()
            if not raw:
                return False
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                raise ValueError("Kök JSON nesne (dict) olmalıdır.")
            self.current_doc = parsed
            if parsed.get("extension") in FORMAT_REGISTRY:
                self.current_ext = parsed["extension"]
            self.last_validation = validate_document(self.current_doc, expected_extension=self.current_ext)
            self.lbl_editor_status.configure(text="Uygulandı ✓", fg=self.pal["success_fg"])
            if not silent:
                self._refresh_all_views()
            return True
        except Exception as exc:
            self.lbl_editor_status.configure(text=f"Hata: {exc}", fg=self.pal["error"])
            if not silent:
                messagebox.showerror("JSON Ayrıştırma Hatası", str(exc), parent=self.root)
            return False

    def generate_sproj_from_dir(self) -> None:
        chosen = filedialog.askdirectory(title="Proje Klasörü Seç (.sproj Üret)", initialdir=self.workspace_dir)
        if not chosen:
            return
        self.current_doc = scan_project_to_sproj(chosen)
        self.current_ext = ".sproj"
        slug = os.path.basename(os.path.abspath(chosen)) or "project"
        out_path = os.path.join(chosen, f"{slug}.sproj")
        res = save_sura_file(out_path, self.current_doc, binary=False)
        self.current_path = res["path"]
        self.current_meta = {"encoding": res["encoding"], "file_size": res["bytes_written"], "sha256": res["sha256"], "chunk_count": 1}
        self._refresh_all_views()
        self.scan_directory(self.workspace_dir)

    def capture_snapshot_from_dir(self) -> None:
        chosen = filedialog.askdirectory(title="Anlık Görüntü Alınacak Klasör (.ssnap)", initialdir=self.workspace_dir)
        if not chosen:
            return
        self.current_doc = capture_project_snapshot(chosen, label=f"Snapshot {time.strftime('%H:%M:%S')}")
        self.current_ext = ".ssnap"
        out_path = os.path.join(chosen, f"snapshot_{int(time.time())}.ssnap")
        res = save_sura_file(out_path, self.current_doc, binary=True)
        self.current_path = res["path"]
        self.current_meta = {"encoding": res["encoding"], "file_size": res["bytes_written"], "sha256": res["sha256"], "chunk_count": 1}
        self._refresh_all_views()
        self.scan_directory(self.workspace_dir)

    def run_assertions_against_file(self) -> None:
        patterns = " ".join(f"*{ext}" for ext in FORMAT_REGISTRY.keys())
        target = filedialog.askopenfilename(
            title="Doğrulanacak Sura Dosyasını Seç",
            initialdir=self.workspace_dir,
            filetypes=[("Sura Ecosystem Files", patterns), ("All Files", "*.*")],
        )
        if not target:
            return
        target_doc, _ = load_sura_file(target)
        res = evaluate_assertions(self.current_doc, target_doc)
        self._refresh_all_views()
        messagebox.showinfo(
            "Validation Engine Sonucu",
            f"Hedef: {os.path.basename(target)}\nGeçen: {res['passed']} / {res['total']}  •  Kalan: {res['failed']}",
            parent=self.root,
        )

    def run_assertions_against_sample_sproj(self) -> None:
        sample = create_template_document(".sproj", name="VerificationSample", engine_mode="3d")
        res = evaluate_assertions(self.current_doc, sample)
        self._refresh_all_views()
        self.status_bar.set_status(f"Validation Engine: {res['passed']}/{res['total']} kural geçti.")

    def export_markdown_report(self) -> None:
        out = filedialog.asksaveasfilename(
            title="Analiz Raporunu Kaydet (.md)",
            initialdir=self.workspace_dir,
            defaultextension=".md",
            filetypes=[("Markdown Report", "*.md")],
        )
        if not out:
            return
        v = self.last_validation
        lines = [
            f"# Sura File Studio Analiz Raporu",
            f"- **Biçim**: {v.format_name} (`{v.extension}`)",
            f"- **Durum**: {'GEÇERLİ' if v.valid else 'HATALI'}",
            f"- **Depolama**: {self.current_meta.get('encoding', 'JSON')} ({_format_bytes(self.current_meta.get('file_size', 0))})",
            f"- **SHA-256**: `{self.current_meta.get('sha256', '-')}`",
            "",
            "## İstatistikler",
            "```json",
            json.dumps(v.stats, ensure_ascii=False, indent=2),
            "```",
            "",
            "## Hatalar & Uyarılar",
        ]
        for err in v.errors:
            lines.append(f"- ❌ {err}")
        for warn in v.warnings:
            lines.append(f"- ⚠️ {warn}")
        if not v.errors and not v.warnings:
            lines.append("- ✅ Şema ve ortak başlık tam uyumlu.")
        with open(out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        self.status_bar.set_status(f"Rapor kaydedildi: {os.path.basename(out)}")

    # ------------------------------------------------------------------
    # Refreshers
    # ------------------------------------------------------------------

    def _refresh_all_views(self) -> None:
        self.last_validation = validate_document(self.current_doc, expected_extension=self.current_ext)
        spec = get_format_spec(self.current_ext)
        fmt_label = f"{spec.official_name} ({spec.extension})" if spec else self.current_ext
        self.lbl_active_title.configure(text=fmt_label)
        self.lbl_active_path.configure(text=self.current_path or "Bellek Belgesi (Kaydedilmedi)")

        if self.last_validation.valid:
            self.lbl_active_badge.configure(
                text="GEÇERLİ ✓", bg=self.pal["success_bg"], fg=self.pal["success_fg"]
            )
        else:
            self.lbl_active_badge.configure(
                text=f"HATALI ({len(self.last_validation.errors)})", bg=self.pal["error"], fg="#FFFFFF"
            )

        self._refresh_header_and_validation()

        # Sync JSON editor text without triggering invalid parse
        self.txt_json_editor.delete("1.0", tk.END)
        self.txt_json_editor.insert("1.0", json.dumps(self.current_doc, ensure_ascii=False, indent=2))
        self.lbl_editor_status.configure(text="Senkronize ✓", fg=self.pal["success_fg"])

        # Sync Convert tab info
        raw_len = len(json.dumps(self.current_doc, ensure_ascii=False, indent=2).encode("utf-8"))
        self.lbl_convert_info.configure(
            text=(
                f"Aktif Uzantı: {self.current_ext}  |  Depolama: {self.current_meta.get('encoding', 'JSON')}\n"
                f"JSON Boyutu: {_format_bytes(raw_len)}  |  Disk Boyutu: {_format_bytes(self.current_meta.get('file_size', raw_len))}"
            )
        )

        self._render_inspector_tab()

    def _refresh_header_and_validation(self) -> None:
        doc = self.current_doc if isinstance(self.current_doc, dict) else {}
        for k in ("format", "extension", "format_version", "engine", "engine_version"):
            self._header_labels[k].configure(text=str(doc.get(k, "<EKSİK>")))
        self._header_labels["encoding"].configure(
            text=f"{self.current_meta.get('encoding', 'JSON')} (Chunks: {self.current_meta.get('chunk_count', 1)})"
        )
        self._header_labels["sha256"].configure(text=str(self.current_meta.get("sha256", "-")))

        v = self.last_validation
        lines = [
            f"Durum  : {'GEÇERLİ (PASS)' if v.valid else 'GEÇERSİZ (FAIL)'}",
            f"Format : {v.format_name} ({v.extension})",
            "",
        ]
        if v.errors:
            lines.append("Hatalar:")
            lines.extend(f"  [HATA] {e}" for e in v.errors)
            lines.append("")
        if v.warnings:
            lines.append("Uyarılar:")
            lines.extend(f"  [UYARI] {w}" for w in v.warnings)
            lines.append("")
        if v.stats:
            lines.append("İstatistikler:")
            lines.append(json.dumps(v.stats, ensure_ascii=False, indent=2))

        self.txt_validation.configure(state=tk.NORMAL)
        self.txt_validation.delete("1.0", tk.END)
        self.txt_validation.insert("1.0", "\n".join(lines))
        self.txt_validation.configure(state=tk.DISABLED)


def launch_file_studio(initial_path: Optional[str] = None, master: Optional[tk.Misc] = None) -> SuraFileStudio:
    """Launch Sura File Studio standalone or as a child Toplevel window."""
    if master is not None:
        win = tk.Toplevel(master)
        return SuraFileStudio(win, initial_path=initial_path)
    root = tk.Tk()
    app = SuraFileStudio(root, initial_path=initial_path)
    root.mainloop()
    return app


if __name__ == "__main__":
    arg_path = sys.argv[1] if len(sys.argv) > 1 else None
    launch_file_studio(initial_path=arg_path)
