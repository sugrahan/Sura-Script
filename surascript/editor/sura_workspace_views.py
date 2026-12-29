"""
Sura Script UI — Yazı Stüdyosu (GDD & Notlar) & Otomasyonlar (İş Akışları) Views.
Implements the second & third workspace views from Sura Script UI.zip cleanly inside SuraScript.
"""

from __future__ import annotations

import copy
import json
import os
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Any, Callable, Dict, List, Optional

from surascript.editor.apple_theme import (
    get_tahoe_palette,
    apple_font,
    make_apple_button,
    make_tahoe_card,
    attach_floating_syntax_backdrop,
)
from surascript.editor.automation_builder import (
    AutomationBuilderDialog,
    AUTOMATION_CATEGORIES,
    CONDITION_TYPES,
    ERROR_POLICIES,
    execute_automation,
    format_step_summary,
    matches_event_trigger,
    normalize_step,
)


class YaziStudyoView(tk.Frame):
    """Rich frosted-paper Document / GDD / Script Notes studio matching Sura Script UI.zip panel 2."""

    def __init__(
        self,
        parent: tk.Widget,
        pal: Optional[Dict[str, str]] = None,
        on_status: Optional[Callable[[str], None]] = None,
    ):
        self.pal = pal or get_tahoe_palette()
        self.on_status = on_status
        super().__init__(parent, bg=self.pal["bg_primary"])

        self.focus_mode = False
        self.daily_goal: Optional[int] = None
        self.lbl_saved: Optional[tk.Label] = None
        self.lbl_words: Optional[tk.Label] = None
        self.lbl_goal_num: Optional[tk.Label] = None
        self.lbl_char_stats: Optional[tk.Label] = None
        self.toc_frame: Optional[tk.Frame] = None
        self.right_inspector: Optional[tk.Frame] = None

        self._build_ui()
        self._load_default_doc()

    def _build_ui(self) -> None:
        p = self.pal
        self._syntax_anim = attach_floating_syntax_backdrop(self, pal=p, count=12)
        sub_hdr = tk.Frame(
            self, bg=p["bg_topbar"], height=40,
            highlightthickness=1, highlightbackground=p["border"], padx=14, pady=6,
        )
        sub_hdr.pack(side=tk.TOP, fill=tk.X)
        sub_hdr.pack_propagate(False)

        tk.Label(
            sub_hdr, text="Belgeler  /  Başlangıç rehberi",
            bg=p["bg_topbar"], fg=p["text_secondary"], font=apple_font(9, "bold"),
        ).pack(side=tk.LEFT)

        make_apple_button(
            sub_hdr, "Dışa aktar ↗", self._export_markdown,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=10, pady=2, pal=p,
        ).pack(side=tk.RIGHT, padx=(6, 0))
        make_apple_button(
            sub_hdr, "Odak modu", self._toggle_focus,
            accent=p["bg_input"], fg=p["accent_secondary"], size=8, padx=10, pady=2, pal=p,
        ).pack(side=tk.RIGHT, padx=4)
        self.lbl_saved = tk.Label(
            sub_hdr, text="✓ Kaydedildi", bg=p["bg_topbar"], fg=p["success_fg"], font=apple_font(8, "bold"),
        )
        self.lbl_saved.pack(side=tk.RIGHT, padx=10)

        # Formatting toolbar
        fmt = tk.Frame(
            self, bg=p["glass_surface"], height=36,
            highlightthickness=1, highlightbackground=p["border"], padx=14, pady=4,
        )
        fmt.pack(side=tk.TOP, fill=tk.X)
        fmt.pack_propagate(False)

        tk.Label(fmt, text="Gövde metni ▾", bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(8, "bold")).pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(fmt, text="Inter ▾", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(fmt, text="15 ▾", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(side=tk.LEFT, padx=(0, 14))

        for lbl, tag in [("B", "bold"), ("I", "italic"), ("U", "underline"), ("❝ Alıntı", "quote"), ("H1", "h1")]:
            make_apple_button(
                fmt, lbl, lambda t=tag: self._toggle_tag(t),
                accent=p["bg_input"], fg=p["text_primary"], size=8, padx=8, pady=1, pal=p,
            ).pack(side=tk.LEFT, padx=2)

        make_apple_button(
            fmt, "💾 Kaydet", self._save_doc,
            accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=10, pady=1, pal=p,
        ).pack(side=tk.RIGHT)

        # Main split: Document Sheet + Right Inspector
        body = tk.Frame(self, bg=p["bg_primary"])
        body.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        # Right Document Inspector (`Belge`)
        self.right_inspector = tk.Frame(
            body, bg=p["bg_inspector"], width=250,
            highlightthickness=1, highlightbackground=p["border"], padx=12, pady=12,
        )
        self.right_inspector.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        self.right_inspector.pack_propagate(False)

        tk.Label(
            self.right_inspector, text="Belge", bg=p["bg_inspector"], fg=p["text_primary"],
            font=apple_font(11, "bold"), anchor="w",
        ).pack(fill=tk.X)
        tk.Label(
            self.right_inspector, text="Düşünceleriniz, düzenli.", bg=p["bg_inspector"], fg=p["text_secondary"],
            font=apple_font(8), anchor="w",
        ).pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            self.right_inspector, text="İÇİNDEKİLER", bg=p["bg_inspector"], fg=p["text_muted"],
            font=apple_font(7, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(4, 4))
        self.toc_frame = tk.Frame(self.right_inspector, bg=p["bg_inspector"])
        self.toc_frame.pack(fill=tk.X, pady=(0, 12))

        tk.Label(
            self.right_inspector, text="BELGE BİLGİLERİ", bg=p["bg_inspector"], fg=p["text_muted"],
            font=apple_font(7, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(4, 4))
        info_card = make_tahoe_card(self.right_inspector, pal=p, padx=10, pady=8)
        info_card.pack(fill=tk.X, pady=(0, 12))
        for k_lbl, v_lbl in [("Koleksiyon", "Sura notları"), ("Tür", "GDD / Metin belgesi"), ("Oluşturulma", "2 Ara 2026"), ("Son düzenleme", "Az önce")]:
            r = tk.Frame(info_card, bg=p["glass_surface"])
            r.pack(fill=tk.X, pady=2)
            tk.Label(r, text=k_lbl, bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(side=tk.LEFT)
            tk.Label(r, text=v_lbl, bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(8, "bold")).pack(side=tk.RIGHT)

        # Unlimited writing stats card (no word limit)
        goal_card = make_tahoe_card(self.right_inspector, pal=p, padx=10, pady=10)
        goal_card.pack(side=tk.BOTTOM, fill=tk.X)
        tk.Label(
            goal_card, text="Yazım İstatistikleri", bg=p["glass_surface"], fg=p["text_secondary"],
            font=apple_font(8), anchor="w",
        ).pack(fill=tk.X)
        goal_row = tk.Frame(goal_card, bg=p["glass_surface"])
        goal_row.pack(fill=tk.X, pady=(4, 4))
        self.lbl_goal_num = tk.Label(
            goal_row, text="0", bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(15, "bold"),
        )
        self.lbl_goal_num.pack(side=tk.LEFT)
        tk.Label(
            goal_row, text=" kelime (Sınırsız)", bg=p["glass_surface"], fg=p["accent_secondary"],
            font=apple_font(8, "bold"),
        ).pack(side=tk.LEFT, pady=(4, 0))
        self.lbl_char_stats = tk.Label(
            goal_card, text="0 karakter", bg=p["glass_surface"], fg=p["text_muted"],
            font=apple_font(8), anchor="w",
        )
        self.lbl_char_stats.pack(fill=tk.X)

        # Center Paper Card
        paper = tk.Frame(
            body, bg=p["bg_secondary"],
            highlightthickness=1, highlightbackground=p["border"], padx=28, pady=20,
        )
        paper.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(
            paper, text="SURA NOTLARI  /  BÖLÜM 01",
            bg=p["bg_secondary"], fg=p["text_muted"], font=apple_font(7, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 6))

        self.text = tk.Text(
            paper, bg=p["bg_secondary"], fg=p["text_primary"], insertbackground=p["accent_secondary"],
            font=apple_font(10), bd=0, wrap=tk.WORD, undo=True, padx=4, pady=4,
        )
        self.text.pack(fill=tk.BOTH, expand=True)

        self.text.tag_configure("h1", font=apple_font(18, "bold"), foreground=p["text_primary"], spacing3=8)
        self.text.tag_configure("h2", font=apple_font(12, "bold"), foreground=p["text_primary"], spacing1=10, spacing3=4)
        self.text.tag_configure("bold", font=apple_font(10, "bold"))
        self.text.tag_configure("italic", font=apple_font(10, "italic"))
        self.text.tag_configure("underline", underline=True)
        self.text.tag_configure("quote", background=p["bg_active_line"], foreground=p["text_primary"], lmargin1=14, lmargin2=14, spacing1=6, spacing3=6)

        self.text.bind("<KeyRelease>", lambda _e: self._refresh_stats())

        bottom = tk.Frame(paper, bg=p["bg_secondary"])
        bottom.pack(side=tk.BOTTOM, fill=tk.X, pady=(8, 0))
        self.lbl_words = tk.Label(bottom, text="0 kelime • 1 dk okuma", bg=p["bg_secondary"], fg=p["text_muted"], font=apple_font(8))
        self.lbl_words.pack(side=tk.LEFT)
        tk.Label(bottom, text="100% ▾", bg=p["bg_secondary"], fg=p["text_muted"], font=apple_font(8)).pack(side=tk.RIGHT)

    def _load_default_doc(self) -> None:
        self.text.delete("1.0", tk.END)
        self.text.insert(tk.END, "Her büyük fikir, küçük bir notla başlar.\n", "h1")
        self.text.insert(tk.END, "Düşünmek, yazmak ve oyun dünyaları üretmek için tek bir sakin alan.\n\n")
        self.text.insert(tk.END, "Yaratıcılığa yer açın\n", "h2")
        self.text.insert(
            tk.END,
            "Bazen bir cümle, bazen birkaç satır SuraScript kodu. Hikâyenizi, NPC diyaloglarını ve "
            ".sart davranış tasarımlarınızı burada toplayın; düşünceleriniz arasında kolayca geçiş yapın.\n\n",
        )
        self.text.insert(tk.END, "“İyi bir başlangıç, mükemmel bir plandan daha değerlidir.”\n\n", "quote")
        self.text.insert(tk.END, "Bir sonraki adım\n", "h2")
        self.text.insert(tk.END, "Bir fikir seçin, ilk satırı yazın ve doğrudan Kod Editörü veya Stüdyolar ile birleştirin.\n")
        self._refresh_stats()

    def _toggle_tag(self, tag: str) -> None:
        try:
            start, end = self.text.index(tk.SEL_FIRST), self.text.index(tk.SEL_LAST)
        except tk.TclError:
            line = self.text.index(tk.INSERT).split(".")[0]
            start, end = f"{line}.0", f"{line}.end"
        if tag in self.text.tag_names(start):
            self.text.tag_remove(tag, start, end)
        else:
            self.text.tag_add(tag, start, end)
        self._refresh_stats()

    def _toggle_focus(self) -> None:
        if not self.right_inspector:
            return
        self.focus_mode = not self.focus_mode
        if self.focus_mode:
            self.right_inspector.pack_forget()
        else:
            self.right_inspector.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))

    def _save_doc(self) -> None:
        if self.lbl_saved:
            self.lbl_saved.config(text=f"✓ Kaydedildi ({time.strftime('%H:%M')})")
        if self.on_status:
            self.on_status("Yazı Stüdyosu belgesi kaydedildi.")

    def _export_markdown(self) -> None:
        fp = filedialog.asksaveasfilename(title="Belgeyi Dışa Aktar", defaultextension=".md", filetypes=[("Markdown", "*.md"), ("Metin", "*.txt")])
        if fp:
            with open(fp, "w", encoding="utf-8") as f:
                f.write(self.text.get("1.0", "end-1c"))
            messagebox.showinfo("Dışa Aktarıldı", f"Belge kaydedildi:\n{fp}")

    def _refresh_stats(self) -> None:
        raw = self.text.get("1.0", "end-1c")
        words = len([w for w in raw.split() if w.strip()])
        chars = len(raw)
        mins = max(1, (words + 179) // 180)
        if self.lbl_words:
            self.lbl_words.config(text=f"{words} kelime • {mins} dk okuma")
        if self.lbl_goal_num:
            self.lbl_goal_num.config(text=str(words))
        if self.lbl_char_stats:
            self.lbl_char_stats.config(text=f"{chars} karakter • Sınır yok")
        if self.toc_frame:
            for ch in self.toc_frame.winfo_children():
                ch.destroy()
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()][:5]
            for i, ln in enumerate(lines[:3]):
                bg = self.pal["glass_surface"] if i == 0 else self.pal["bg_inspector"]
                fg = self.pal["accent_secondary"] if i == 0 else self.pal["text_secondary"]
                tk.Label(
                    self.toc_frame, text=(ln[:28] + "..." if len(ln) > 28 else ln),
                    bg=bg, fg=fg, font=apple_font(8, "bold" if i == 0 else "normal"),
                    anchor="w", padx=6, pady=3,
                ).pack(fill=tk.X, pady=1)


class OtomasyonlarView(tk.Frame):
    """Comprehensive Workspace Automations Hub + Multi-Step Studio + Live Event/Scheduler Engine."""

    def __init__(
        self,
        parent: tk.Widget,
        pal: Optional[Dict[str, str]] = None,
        on_run_bug_engine: Optional[Callable[[], None]] = None,
        on_status: Optional[Callable[[str], None]] = None,
        storage_path: Optional[str] = None,
        get_workspace_dir: Optional[Callable[[], Optional[str]]] = None,
        get_active_file: Optional[Callable[[], Optional[str]]] = None,
    ):
        self.pal = pal or get_tahoe_palette()
        self.on_run_bug_engine = on_run_bug_engine
        self.on_status = on_status
        self.get_workspace_dir = get_workspace_dir
        self.get_active_file = get_active_file
        self.storage_path = storage_path or os.path.join(
            os.path.expanduser("~"), ".surascript", "automations.json"
        )
        super().__init__(parent, bg=self.pal["bg_primary"])

        self.filter_mode = "all"
        self.category_filter = tk.StringVar(value="Tümü")
        self.search_var = tk.StringVar(value="")
        self.selected_id = "backup_notes"
        self.runs_today = 12
        self.success_count = 12
        self.total_runs = 12
        self.scheduler_enabled = False
        self._scheduler_after_id: Optional[str] = None
        self._last_interval_run: Dict[str, float] = {}
        self.inspector_tab = "preview"

        self.automations: List[Dict[str, Any]] = self._default_automations()
        self._load_persisted()

        self.lbl_kpi_active: Optional[tk.Label] = None
        self.lbl_kpi_runs: Optional[tk.Label] = None
        self.lbl_kpi_rate: Optional[tk.Label] = None
        self.btn_scheduler: Optional[tk.Button] = None
        self.list_frame: Optional[tk.Frame] = None
        self.preview_box: Optional[tk.Frame] = None
        self._build_ui()
        self._render_all()
        self.bind("<Destroy>", self._on_destroy)

    @staticmethod
    def _default_automations() -> List[Dict[str, Any]]:
        return [
            {
                "id": "backup_notes",
                "icon": "📁",
                "title": "Notları ve projeyi yedekle",
                "description": "Tüm .ss ve .sart çalışma dosyalarını günlük yedek klasörüne arşivler.",
                "category": "Yedekleme",
                "trigger_type": "daily",
                "trigger_param": "18.00",
                "sub": "Her gün, 18.00",
                "condition_type": "project_open",
                "condition_value": "Proje dizini mevcut",
                "error_policy": "stop",
                "last": "Bugün, 18.00",
                "enabled": True,
                "log_enabled": True,
                "steps": [
                    {"action": "backup_files", "icon": "📁", "title": "Belgeleri arşivle", "enabled": True, "params": {"pattern": "*.ss, *.sart", "target": "/backups/sura-notlari", "compress": True}},
                    {"action": "log_event", "icon": "📝", "title": "Yedek kaydı düş", "enabled": True, "params": {"tag": "BACKUP", "message": "Günlük arşiv güncellendi."}},
                ],
                "history": [],
            },
            {
                "id": "bug_heal",
                "icon": "🛠",
                "title": "BugEngine ile otomatik onarım",
                "description": "Dosya kaydedildiğinde sözdizimi ve tip denetimi yaparak otomatik onarım uygular.",
                "category": "Kod Kalitesi",
                "trigger_type": "on_save",
                "trigger_param": "*.ss, *.sart",
                "sub": "Dosya kaydedildiğinde (*.ss, *.sart)",
                "condition_type": "ext_match",
                "condition_value": ".ss, .sart",
                "error_policy": "continue",
                "last": "Bugün, 17.42",
                "enabled": True,
                "log_enabled": True,
                "steps": [
                    {"action": "bug_engine", "icon": "🔎", "title": "Sözdizimi denetle", "enabled": True, "params": {"scope": "Aktif Dosya", "auto_fix": True}},
                    {"action": "notify", "icon": "🔔", "title": "Durum bildirimi", "enabled": True, "params": {"message": "BugEngine otomatik denetimi tamamlandı.", "level": "Başarı"}},
                ],
                "history": [],
            },
            {
                "id": "compile_sart",
                "icon": "💎",
                "title": ".sart davranış ağaçlarını derle",
                "description": "Davranış ağaçlarını doğrular ve çalışma zamanı .sartc.json çıktısı üretir.",
                "category": "Derleme",
                "trigger_type": "manual",
                "trigger_param": "Kullanıcı tetiklemesi",
                "sub": "Manuel Tetikleyici",
                "condition_type": "always",
                "condition_value": "",
                "error_policy": "stop",
                "last": "Bugün, 16.15",
                "enabled": True,
                "log_enabled": True,
                "steps": [
                    {"action": "compile_sart", "icon": "💎", "title": "Düğümleri doğrula ve derle", "enabled": True, "params": {"pattern": "behaviors/*.sart", "output": ".sartc.json"}},
                    {"action": "log_event", "icon": "📝", "title": "Derleme kaydı", "enabled": True, "params": {"tag": "SART", "message": "Davranış ağaçları başarıyla derlendi."}},
                ],
                "history": [],
            },
            {
                "id": "weekly_report",
                "icon": "🕒",
                "title": "Haftalık performans raporu",
                "description": "Haftalık regresyon testlerini ve temizlik adımlarını çalıştırıp rapor üretir.",
                "category": "Test",
                "trigger_type": "weekly",
                "trigger_param": "Pazartesi, 09.00",
                "sub": "Haftalık (Pazartesi, 09.00)",
                "condition_type": "always",
                "condition_value": "",
                "error_policy": "retry",
                "last": "30 Kas, 09.00",
                "enabled": False,
                "log_enabled": True,
                "steps": [
                    {"action": "clean_cache", "icon": "🧹", "title": "Önbellek temizle", "enabled": True, "params": {"pattern": "__pycache__, *.tmp"}},
                    {"action": "run_tests", "icon": "🧪", "title": "Test Engine 2.0", "enabled": True, "params": {"suite": "Tam Regresyon", "strict": True}},
                ],
                "history": [],
            },
        ]

    def _load_persisted(self) -> None:
        if not self.storage_path or not os.path.isfile(self.storage_path):
            return
        try:
            with open(self.storage_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list) and data:
                for item in data:
                    item["steps"] = [normalize_step(s) for s in item.get("steps", [])]
                self.automations = data
                self.selected_id = data[0].get("id", self.selected_id)
        except Exception:
            pass

    def _save_persisted(self) -> None:
        if not self.storage_path:
            return
        try:
            os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
            with open(self.storage_path, "w", encoding="utf-8") as fh:
                json.dump(self.automations, fh, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _on_destroy(self, _e: Any = None) -> None:
        if self._scheduler_after_id is not None:
            try:
                self.after_cancel(self._scheduler_after_id)
            except Exception:
                pass
            self._scheduler_after_id = None

    def _current_workspace(self) -> Optional[str]:
        if self.get_workspace_dir:
            try:
                return self.get_workspace_dir()
            except Exception:
                return None
        return None

    def _current_active_file(self) -> Optional[str]:
        if self.get_active_file:
            try:
                return self.get_active_file()
            except Exception:
                return None
        return None

    def _build_ui(self) -> None:
        p = self.pal
        self._syntax_anim = attach_floating_syntax_backdrop(self, pal=p, count=12)
        # Top Header
        hdr = tk.Frame(self, bg=p["bg_primary"], padx=18, pady=12)
        hdr.pack(fill=tk.X)
        left_h = tk.Frame(hdr, bg=p["bg_primary"])
        left_h.pack(side=tk.LEFT)
        tk.Label(left_h, text="Otomasyonlar", bg=p["bg_primary"], fg=p["text_primary"], font=apple_font(16, "bold")).pack(anchor="w")
        tk.Label(
            left_h,
            text="10 tetikleyici, 27 aksiyon, değişkenler ve canlı zamanlayıcı ile sınırsız SuraScript akışları.",
            bg=p["bg_primary"], fg=p["text_secondary"], font=apple_font(9),
        ).pack(anchor="w")

        hdr_btns = tk.Frame(hdr, bg=p["bg_primary"])
        hdr_btns.pack(side=tk.RIGHT)
        make_apple_button(
            hdr_btns, "⚡ Kayıt Olayı Simüle Et", lambda: self.dispatch_event("on_save"),
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=10, pady=6, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 6))
        make_apple_button(
            hdr_btns, "📥 İçe Aktar", self._import_automations_json,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=10, pady=6, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 6))
        make_apple_button(
            hdr_btns, "📤 Dışa Aktar", self._export_automations_json,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=10, pady=6, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 8))
        make_apple_button(
            hdr_btns, "+ Yeni otomasyon", self._add_automation,
            accent=p["accent_secondary"], fg="#FFFFFF", size=9, padx=14, pady=6, pal=p,
        ).pack(side=tk.LEFT)

        # KPI Cards Row (4 cards)
        kpi_row = tk.Frame(self, bg=p["bg_primary"], padx=18)
        kpi_row.pack(fill=tk.X, pady=(0, 10))
        kpi_row.columnconfigure((0, 1, 2, 3), weight=1)

        c1 = make_tahoe_card(kpi_row, pal=p, padx=12, pady=10)
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        tk.Label(c1, text="Etkin otomasyon", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(anchor="w")
        self.lbl_kpi_active = tk.Label(c1, text="3", bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(17, "bold"))
        self.lbl_kpi_active.pack(anchor="w")

        c2 = make_tahoe_card(kpi_row, pal=p, padx=12, pady=10)
        c2.grid(row=0, column=1, sticky="nsew", padx=4)
        tk.Label(c2, text="Bugünkü çalıştırma", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(anchor="w")
        self.lbl_kpi_runs = tk.Label(c2, text=str(self.runs_today), bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(17, "bold"))
        self.lbl_kpi_runs.pack(anchor="w")

        c3 = make_tahoe_card(kpi_row, pal=p, padx=12, pady=10)
        c3.grid(row=0, column=2, sticky="nsew", padx=4)
        tk.Label(c3, text="Başarı oranı", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(anchor="w")
        self.lbl_kpi_rate = tk.Label(c3, text="%100", bg=p["glass_surface"], fg=p["success_fg"], font=apple_font(17, "bold"))
        self.lbl_kpi_rate.pack(anchor="w")

        c4 = make_tahoe_card(kpi_row, pal=p, padx=12, pady=10)
        c4.grid(row=0, column=3, sticky="nsew", padx=(6, 0))
        tk.Label(c4, text="Canlı Zamanlayıcı", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(anchor="w")
        self.btn_scheduler = tk.Button(
            c4, text="○ Beklemede (Başlat)", bg=p["bg_input"], fg=p["text_primary"],
            relief=tk.FLAT, bd=0, padx=10, pady=4, font=apple_font(8, "bold"), cursor="hand2",
            command=self.toggle_scheduler,
        )
        self.btn_scheduler.pack(anchor="w", pady=(4, 0))

        # Main Split: Left Filter+List | Right Flow Preview
        body = tk.Frame(self, bg=p["bg_primary"], padx=18, pady=4)
        body.pack(fill=tk.BOTH, expand=True)

        self.preview_box = tk.Frame(
            body, bg=p["bg_inspector"], width=360,
            highlightthickness=1, highlightbackground=p["border"], padx=14, pady=12,
        )
        self.preview_box.pack(side=tk.RIGHT, fill=tk.Y, padx=(12, 0))
        self.preview_box.pack_propagate(False)

        left_col = tk.Frame(body, bg=p["bg_primary"])
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Filter pills + Category Filter + Search Bar
        fbar = tk.Frame(left_col, bg=p["bg_primary"])
        fbar.pack(fill=tk.X, pady=(0, 8))
        for fid, flbl in [("all", "Tümü"), ("enabled", "Etkin"), ("paused", "Duraklatılan")]:
            make_apple_button(
                fbar, flbl, lambda m=fid: self._set_filter(m),
                accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=10, pady=3, pal=p,
            ).pack(side=tk.LEFT, padx=(0, 4))

        cmb_cat = ttk.Combobox(
            fbar, textvariable=self.category_filter,
            values=["Tümü", *AUTOMATION_CATEGORIES, "Kod Kalitesi"],
            state="readonly", width=15, font=apple_font(8),
        )
        cmb_cat.pack(side=tk.LEFT, padx=(8, 0))
        cmb_cat.bind("<<ComboboxSelected>>", lambda _e: self._render_all())

        ent_search = tk.Entry(
            fbar, textvariable=self.search_var, bg=p["bg_input"], fg=p["text_primary"],
            insertbackground=p["accent_secondary"], relief=tk.FLAT, font=apple_font(8),
            width=22, highlightthickness=1, highlightbackground=p["border"],
        )
        ent_search.pack(side=tk.RIGHT, ipady=3)
        ent_search.bind("<KeyRelease>", lambda _e: self._render_all())
        tk.Label(fbar, text="🔎", bg=p["bg_primary"], fg=p["text_secondary"], font=apple_font(9)).pack(side=tk.RIGHT, padx=(0, 4))

        list_wrap = tk.Frame(
            left_col, bg=p["glass_surface"],
            highlightthickness=1, highlightbackground=p["border"], padx=6, pady=6,
        )
        list_wrap.pack(fill=tk.BOTH, expand=True)
        list_cv = tk.Canvas(list_wrap, bg=p["glass_surface"], highlightthickness=0)
        list_sb = ttk.Scrollbar(list_wrap, orient="vertical", command=list_cv.yview)
        self.list_frame = tk.Frame(list_cv, bg=p["glass_surface"], padx=4, pady=2)
        self.list_frame.bind("<Configure>", lambda _e: list_cv.configure(scrollregion=list_cv.bbox("all")))
        lwin = list_cv.create_window((0, 0), window=self.list_frame, anchor="nw")
        list_cv.bind("<Configure>", lambda e: list_cv.itemconfigure(lwin, width=e.width))
        list_cv.configure(yscrollcommand=list_sb.set)
        list_cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        list_sb.pack(side=tk.RIGHT, fill=tk.Y)

    def toggle_scheduler(self) -> None:
        p = self.pal
        self.scheduler_enabled = not self.scheduler_enabled
        if self.btn_scheduler:
            if self.scheduler_enabled:
                self.btn_scheduler.config(text="● Zamanlayıcı Aktif", bg=p["success"], fg="#FFFFFF")
            else:
                self.btn_scheduler.config(text="○ Beklemede (Başlat)", bg=p["bg_input"], fg=p["text_primary"])
        if self.scheduler_enabled:
            self._schedule_next_tick()
        elif self._scheduler_after_id is not None:
            try:
                self.after_cancel(self._scheduler_after_id)
            except Exception:
                pass
            self._scheduler_after_id = None

    def _schedule_next_tick(self) -> None:
        if not self.scheduler_enabled:
            return
        self._scheduler_after_id = self.after(15000, self._scheduler_tick)

    def _scheduler_tick(self) -> None:
        self._scheduler_after_id = None
        if not self.scheduler_enabled or not self.winfo_exists():
            return
        now_ts = time.time()
        ran = False
        for item in list(self.automations):
            if not item.get("enabled") or item.get("trigger_type") != "interval":
                continue
            try:
                mins = max(1, int(str(item.get("trigger_param", "15")).strip()))
            except ValueError:
                mins = 15
            last_ts = self._last_interval_run.get(item["id"], 0.0)
            if now_ts - last_ts >= mins * 60:
                self._last_interval_run[item["id"]] = now_ts
                self._run_automation_item(item)
                ran = True
        if ran:
            self._render_all()
        self._schedule_next_tick()

    def dispatch_event(self, event_type: str, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Fires all enabled automations matching event_type ('on_save', 'pre_build', 'on_error', etc.)."""
        ctx = dict(context or {})
        if not ctx.get("active_file"):
            ctx["active_file"] = self._current_active_file() or ""
        reports: List[Dict[str, Any]] = []
        for item in list(self.automations):
            if matches_event_trigger(item, event_type, ctx):
                rep = self._run_automation_item(item, active_file_override=ctx.get("active_file"))
                reports.append(rep)
        if reports:
            self._save_persisted()
            self._render_all()
        if self.on_status and not reports:
            self.on_status(f"'{event_type}' olayı için eşleşen etkin otomasyon yok.")
        return reports

    def _import_automations_json(self) -> None:
        fp = filedialog.askopenfilename(
            parent=self.winfo_toplevel(),
            title="Otomasyon Paketi İçe Aktar (.json)",
            filetypes=[("JSON Dosyası", "*.json")],
        )
        if not fp:
            return
        try:
            with open(fp, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            items = data if isinstance(data, list) else [data]
            added = 0
            for raw in items:
                if isinstance(raw, dict) and raw.get("title"):
                    raw.setdefault("id", f"imp_{int(time.time())}_{added}")
                    self.add_automation_data(raw)
                    added += 1
            if self.on_status:
                self.on_status(f"{added} otomasyon içe aktarıldı.")
        except Exception as exc:
            messagebox.showerror("İçe Aktarma Hatası", str(exc), parent=self.winfo_toplevel())

    def _export_automations_json(self) -> None:
        fp = filedialog.asksaveasfilename(
            parent=self.winfo_toplevel(),
            title="Otomasyonları JSON Olarak Dışa Aktar",
            defaultextension=".json",
            filetypes=[("JSON Dosyası", "*.json")],
        )
        if not fp:
            return
        with open(fp, "w", encoding="utf-8") as fh:
            json.dump(self.automations, fh, ensure_ascii=False, indent=2)
        if self.on_status:
            self.on_status(f"{len(self.automations)} otomasyon dışa aktarıldı.")

    def _set_filter(self, m: str) -> None:
        self.filter_mode = m
        self._render_all()

    def _toggle_enabled(self, aid: str) -> None:
        for item in self.automations:
            if item["id"] == aid:
                item["enabled"] = not item["enabled"]
                break
        self._save_persisted()
        self._render_all()

    def _select_item(self, aid: str) -> None:
        self.selected_id = aid
        self._render_all()

    def open_builder(self, initial: Optional[Dict[str, Any]] = None, wait: bool = True) -> AutomationBuilderDialog:
        """Opens the detailed Automation Builder dialog (optionally editing an existing automation)."""
        dlg = AutomationBuilderDialog(
            self,
            pal=self.pal,
            initial=initial,
            on_run_bug_engine=self.on_run_bug_engine,
            on_status=self.on_status,
            workspace_dir=self._current_workspace(),
            active_file=self._current_active_file(),
            all_automations=self.automations,
        )
        if wait:
            self.wait_window(dlg.win)
        return dlg

    def add_automation_data(self, payload: Dict[str, Any], replace_id: Optional[str] = None) -> None:
        """Inserts or updates a structured automation payload and persists it."""
        item = copy.deepcopy(payload)
        item["steps"] = [normalize_step(s) for s in item.get("steps", [])]
        if replace_id:
            for idx, existing in enumerate(self.automations):
                if existing["id"] == replace_id:
                    self.automations[idx] = item
                    break
            else:
                self.automations.insert(0, item)
        else:
            self.automations.insert(0, item)
        self.selected_id = item["id"]
        self._save_persisted()
        self._render_all()

    def _add_automation(self) -> None:
        dlg = self.open_builder(initial=None, wait=True)
        if dlg.result:
            self.add_automation_data(dlg.result)
            if self.on_status:
                self.on_status(f"Yeni otomasyon oluşturuldu: {dlg.result['title']}")

    def _edit_selected(self) -> None:
        item = next((a for a in self.automations if a["id"] == self.selected_id), None)
        if not item:
            return
        dlg = self.open_builder(initial=item, wait=True)
        if dlg.result:
            self.add_automation_data(dlg.result, replace_id=item["id"])
            if self.on_status:
                self.on_status(f"Otomasyon güncellendi: {dlg.result['title']}")

    def _duplicate_selected(self) -> None:
        item = next((a for a in self.automations if a["id"] == self.selected_id), None)
        if not item:
            return
        dup = copy.deepcopy(item)
        dup["id"] = f"{item['id']}_copy_{int(time.time())}"
        dup["title"] = f"{item['title']} (Kopya)"
        dup["last"] = "Henüz çalışmadı"
        dup["history"] = []
        self.add_automation_data(dup)

    def _delete_selected(self) -> None:
        if len(self.automations) <= 1:
            messagebox.showinfo("Otomasyonlar", "En az 1 otomasyon kaydı bulunmalıdır.", parent=self.winfo_toplevel())
            return
        self.automations = [a for a in self.automations if a["id"] != self.selected_id]
        self.selected_id = self.automations[0]["id"]
        self._save_persisted()
        self._render_all()

    def _run_automation_item(
        self,
        item: Dict[str, Any],
        active_file_override: Optional[str] = None,
    ) -> Dict[str, Any]:
        report = execute_automation(
            item,
            on_run_bug_engine=self.on_run_bug_engine,
            on_status=self.on_status,
            workspace_dir=self._current_workspace(),
            active_file=active_file_override or self._current_active_file(),
            all_automations=self.automations,
        )
        self.runs_today += 1
        self.total_runs += 1
        if report["ok"]:
            self.success_count += 1
        item["last"] = f"Bugün, {time.strftime('%H.%M')} ({report['duration_ms']} ms)"
        hist = item.setdefault("history", [])
        hist.insert(0, report)
        item["history"] = hist[:8]
        return report

    def _run_selected(self) -> None:
        item = next((a for a in self.automations if a["id"] == self.selected_id), None)
        if not item:
            return
        report = self._run_automation_item(item)
        self._save_persisted()
        if self.on_status:
            self.on_status(f"Otomasyon tamamlandı: {item['title']} ({report['steps_ok']}/{report['steps_total']} adım)")
        self._render_all()

    def _set_inspector_tab(self, tab_key: str) -> None:
        self.inspector_tab = tab_key
        self._render_all()

    def _render_all(self) -> None:
        p = self.pal
        active_cnt = sum(1 for a in self.automations if a["enabled"])
        if self.lbl_kpi_active:
            self.lbl_kpi_active.config(text=str(active_cnt))
        if self.lbl_kpi_runs:
            self.lbl_kpi_runs.config(text=str(self.runs_today))
        if self.lbl_kpi_rate and self.total_runs > 0:
            pct = int(round((self.success_count / self.total_runs) * 100))
            self.lbl_kpi_rate.config(text=f"%{pct}")

        q = self.search_var.get().strip().lower()
        cat_sel = self.category_filter.get()
        if self.list_frame:
            for ch in self.list_frame.winfo_children():
                ch.destroy()
            for item in self.automations:
                if self.filter_mode == "enabled" and not item["enabled"]:
                    continue
                if self.filter_mode == "paused" and item["enabled"]:
                    continue
                if cat_sel != "Tümü" and item.get("category", "Özel") != cat_sel:
                    continue
                if q and q not in item["title"].lower() and q not in item.get("category", "").lower() and q not in item.get("sub", "").lower():
                    continue
                is_sel = (item["id"] == self.selected_id)
                rbg = p["bg_active_line"] if is_sel else p["glass_surface"]
                row = tk.Frame(
                    self.list_frame, bg=rbg, padx=10, pady=8, cursor="hand2",
                    highlightthickness=1 if is_sel else 0,
                    highlightbackground=p["accent_secondary"],
                )
                row.pack(fill=tk.X, pady=3)
                tk.Label(row, text=item["icon"], bg=rbg, fg=p["accent_secondary"], font=apple_font(12)).pack(side=tk.LEFT, padx=(0, 10))
                txt = tk.Frame(row, bg=rbg)
                txt.pack(side=tk.LEFT, fill=tk.X, expand=True)
                tk.Label(txt, text=item["title"], bg=rbg, fg=p["text_primary"], font=apple_font(9, "bold"), anchor="w").pack(fill=tk.X)
                cat = item.get("category", "Özel")
                step_cnt = len(item.get("steps", []))
                var_cnt = len(item.get("variables") or {})
                var_info = f"  •  {var_cnt} değ." if var_cnt else ""
                tk.Label(
                    txt, text=f"{item['sub']}  •  {cat}  •  {step_cnt} adım{var_info}",
                    bg=rbg, fg=p["text_secondary"], font=apple_font(8), anchor="w",
                ).pack(fill=tk.X)

                tk.Label(row, text=item["last"], bg=rbg, fg=p["text_muted"], font=apple_font(8)).pack(side=tk.LEFT, padx=10)
                t_bg = p["success"] if item["enabled"] else p["border"]
                t_fg = "#FFFFFF" if item["enabled"] else p["text_secondary"]
                t_lbl = "● Açık" if item["enabled"] else "○ Kapalı"
                tk.Button(
                    row, text=t_lbl, bg=t_bg, fg=t_fg, relief=tk.FLAT, bd=0, padx=8, pady=2,
                    font=apple_font(8, "bold"), cursor="hand2",
                    command=lambda aid=item["id"]: self._toggle_enabled(aid),
                ).pack(side=tk.RIGHT)

                for w in (row, txt):
                    w.bind("<Button-1>", lambda _e, aid=item["id"]: self._select_item(aid))

        if self.preview_box and self.automations:
            for ch in self.preview_box.winfo_children():
                ch.destroy()
            item = next((a for a in self.automations if a["id"] == self.selected_id), self.automations[0])

            # Inspector Sub-Tab Bar (Akış Önizlemesi | Çalışma Geçmişi)
            tab_row = tk.Frame(self.preview_box, bg=p["bg_inspector"])
            tab_row.pack(fill=tk.X, pady=(0, 8))
            tab_row.columnconfigure((0, 1), weight=1)
            make_apple_button(
                tab_row, "Akış & Adımlar", lambda: self._set_inspector_tab("preview"),
                accent=p["accent_secondary"] if self.inspector_tab == "preview" else p["glass_surface"],
                fg="#FFFFFF" if self.inspector_tab == "preview" else p["text_primary"],
                size=8, padx=6, pady=3, pal=p,
            ).grid(row=0, column=0, sticky="ew", padx=(0, 2))
            make_apple_button(
                tab_row, f"Geçmiş ({len(item.get('history', []))})", lambda: self._set_inspector_tab("history"),
                accent=p["accent_secondary"] if self.inspector_tab == "history" else p["glass_surface"],
                fg="#FFFFFF" if self.inspector_tab == "history" else p["text_primary"],
                size=8, padx=6, pady=3, pal=p,
            ).grid(row=0, column=1, sticky="ew", padx=(2, 0))

            tk.Label(self.preview_box, text=f"{item['icon']}  {item['title']}", bg=p["bg_inspector"], fg=p["text_primary"], font=apple_font(11, "bold"), anchor="w", wraplength=325, justify=tk.LEFT).pack(fill=tk.X)
            desc = item.get("description", "Belgeleriniz ve kodlarınız güvende.")
            tk.Label(self.preview_box, text=desc, bg=p["bg_inspector"], fg=p["text_secondary"], font=apple_font(8), anchor="w", wraplength=325, justify=tk.LEFT).pack(fill=tk.X, pady=(2, 6))

            if self.inspector_tab == "history":
                hist = item.get("history", [])
                if not hist:
                    tk.Label(
                        self.preview_box,
                        text="Bu otomasyon henüz çalıştırılmadı.\nAlttaki 'Şimdi çalıştır' düğmesini kullanın.",
                        bg=p["bg_inspector"], fg=p["text_muted"], font=apple_font(8), justify=tk.LEFT, pady=12,
                    ).pack(fill=tk.X)
                else:
                    for rep in hist[:3]:
                        hc = make_tahoe_card(self.preview_box, pal=p, padx=8, pady=6)
                        hc.pack(fill=tk.X, pady=3)
                        badge_fg = p["success_fg"] if rep.get("ok") else p["error"]
                        hdr_txt = f"{'✓' if rep.get('ok') else '✗'} {rep.get('timestamp', '')} • {rep.get('steps_ok', 0)}/{rep.get('steps_total', 0)} adım • {rep.get('duration_ms', 0)} ms"
                        tk.Label(hc, text=hdr_txt, bg=p["glass_surface"], fg=badge_fg, font=apple_font(8, "bold"), anchor="w").pack(fill=tk.X)
                        log_txt = "\n".join(rep.get("logs", [])[:5])
                        tk.Label(hc, text=log_txt, bg=p["glass_surface"], fg=p["text_secondary"], font=("Consolas", 7), anchor="w", justify=tk.LEFT, wraplength=310).pack(fill=tk.X, pady=(2, 0))
            else:
                cond_lbl = CONDITION_TYPES.get(item.get("condition_type", "always"), CONDITION_TYPES["always"])["label"]
                err_lbl = ERROR_POLICIES.get(item.get("error_policy", "stop"), "Hata olursa durdur")
                tk.Label(
                    self.preview_box,
                    text=f"Koşul: {cond_lbl}  •  Hata: {err_lbl}",
                    bg=p["bg_inspector"], fg=p["text_muted"], font=apple_font(7), anchor="w", wraplength=325,
                ).pack(fill=tk.X, pady=(0, 6))

                for idx, raw_step in enumerate(item.get("steps", [])[:5], start=1):
                    st = normalize_step(raw_step)
                    sc = make_tahoe_card(self.preview_box, pal=p, padx=10, pady=5)
                    sc.pack(fill=tk.X, pady=2)
                    state_txt = "" if st.get("enabled", True) else " (Pasif)"
                    tk.Label(sc, text=f"#{idx} {st['icon']}  {st['title']}{state_txt}", bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(8, "bold"), anchor="w").pack(fill=tk.X)
                    tk.Label(sc, text=f"    {format_step_summary(st)}", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(7), anchor="w").pack(fill=tk.X)

                if len(item.get("steps", [])) > 5:
                    tk.Label(
                        self.preview_box, text=f"+ {len(item['steps']) - 5} adım daha...",
                        bg=p["bg_inspector"], fg=p["accent_secondary"], font=apple_font(7, "bold"), anchor="w",
                    ).pack(fill=tk.X, pady=(2, 0))

            tk.Label(
                self.preview_box, text=f"✓ Son çalışma: {item['last']}",
                bg=p["bg_inspector"], fg=p["success_fg"], font=apple_font(8, "bold"), anchor="w",
            ).pack(fill=tk.X, pady=(8, 4))

            make_apple_button(
                self.preview_box, "▶  Şimdi çalıştır", self._run_selected,
                accent=p["accent_secondary"], fg="#FFFFFF", size=9, padx=12, pady=6, pal=p,
            ).pack(fill=tk.X, pady=(4, 6))

            act_row = tk.Frame(self.preview_box, bg=p["bg_inspector"])
            act_row.pack(fill=tk.X)
            act_row.columnconfigure((0, 1, 2), weight=1)
            make_apple_button(
                act_row, "✎ Düzenle", self._edit_selected,
                accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=6, pady=4, pal=p,
            ).grid(row=0, column=0, sticky="ew", padx=(0, 3))
            make_apple_button(
                act_row, "⧉ Çoğalt", self._duplicate_selected,
                accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=6, pady=4, pal=p,
            ).grid(row=0, column=1, sticky="ew", padx=2)
            make_apple_button(
                act_row, "🗑 Sil", self._delete_selected,
                accent=p["glass_surface"], fg=p["error"], size=8, padx=6, pady=4, pal=p,
            ).grid(row=0, column=2, sticky="ew", padx=(3, 0))
