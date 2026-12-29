# -*- coding: utf-8 -*-
"""
SuraScript Studio — SURA INTELLIGENCE Panel & Live Prediction UI.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides the 7-section SURA INTELLIGENCE sidebar panel:
  1. Kodun Amacı        (Intent, Certainty, Systems, Mechanics, Missing Parts)
  2. Kod Tahmini        (Live Command/Param/Next-Line Predictions)
  3. Hata Analizi       (Severity-classified Issues + Jump-to-Line)
  4. Çözüm Önerileri    (Root Cause, Failure Reason, Real SuraScript Fix & Diff)
  5. Performans Analizi (Loops, Heavy Inits, Redundancy, Unused Vars)
  6. Otomatik Onarım    (Mode A: Analyze / Mode B: Proposed Diff / Mode C: Confirmed Backup Repair)
  7. Komut Referansları (Live Index Search over Official SuraScript Commands)
"""

import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Callable, List, Dict, Any

from surascript.engine.sura_intelligence import (
    sura_intelligence, AnalysisResult, DiagnosticIssue, PredictionItem, SEVERITY_LEVELS
)
from surascript.editor.apple_theme import (
    APPLE_BG_WINDOW, APPLE_BG_SIDEBAR, APPLE_GLASS, APPLE_TEXT, APPLE_TEXT_SEC,
    APPLE_TEAL, APPLE_BLUE, APPLE_GREEN, APPLE_ORANGE, APPLE_RED, APPLE_PURPLE,
)


class SuraIntelligencePanel(tk.Frame):
    """Modular Tkinter panel embedding all SURA INTELLIGENCE views."""

    BG_DARK = APPLE_BG_WINDOW
    BG_PANEL = APPLE_BG_SIDEBAR
    BG_CARD = APPLE_GLASS
    FG_TEXT = APPLE_TEXT
    FG_MUTED = APPLE_TEXT_SEC
    ACCENT_CYAN = APPLE_TEAL
    ACCENT_BLUE = APPLE_BLUE
    ACCENT_GREEN = APPLE_GREEN
    ACCENT_ORANGE = APPLE_ORANGE
    ACCENT_RED = APPLE_RED
    ACCENT_PURPLE = APPLE_PURPLE

    SEVERITY_COLORS = {
        "Kritik": APPLE_RED,
        "Yüksek": APPLE_ORANGE,
        "Orta": APPLE_ORANGE,
        "Düşük": APPLE_BLUE,
        "Bilgilendirme": APPLE_TEXT_SEC,
    }

    def __init__(
        self,
        parent: tk.Widget,
        get_code_cb: Callable[[], str],
        get_cursor_context_cb: Callable[[], tuple],
        get_file_cb: Callable[[], Optional[str]],
        jump_to_line_cb: Callable[[int], None],
        insert_code_cb: Callable[[str], None],
        apply_repaired_code_cb: Callable[[str], None],
    ):
        super().__init__(parent, bg=self.BG_DARK)
        self.get_code_cb = get_code_cb
        self.get_cursor_context_cb = get_cursor_context_cb
        self.get_file_cb = get_file_cb
        self.jump_to_line_cb = jump_to_line_cb
        self.insert_code_cb = insert_code_cb
        self.apply_repaired_code_cb = apply_repaired_code_cb

        self.current_result: Optional[AnalysisResult] = None
        self.current_predictions: List[PredictionItem] = []
        self._filtered_issues: List[DiagnosticIssue] = []
        self._debounce_id: Optional[str] = None
        self._worker_seq: int = 0
        self.repair_mode_var = tk.StringVar(value="analyze")
        self.sev_filter_var = tk.StringVar(value="Tümü")
        self.bind("<Destroy>", self._on_panel_destroy, add="+")

        self._build_ui()

    def _on_panel_destroy(self, event=None) -> None:
        if event is not None and event.widget is not self:
            return
        if self._debounce_id is not None:
            try:
                self.after_cancel(self._debounce_id)
            except Exception:
                pass
            self._debounce_id = None

    def _build_ui(self) -> None:
        from surascript.editor.apple_theme import get_tahoe_palette
        p = get_tahoe_palette()
        # Header
        hdr = tk.Frame(self, bg=p["bg_topbar"], padx=8, pady=6)
        hdr.pack(fill=tk.X)

        tk.Label(
            hdr, text="🧠 SURA INTELLIGENCE", bg=p["bg_topbar"], fg=p["text_primary"],
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT)

        self.lbl_meta = tk.Label(
            hdr, text=f"{len(sura_intelligence.kb.commands)} Komut",
            bg=p["accent_secondary"], fg="white", font=("Consolas", 8, "bold"), padx=5, pady=1
        )
        self.lbl_meta.pack(side=tk.LEFT, padx=(6, 0))

        tk.Button(
            hdr, text="🔄 Analiz Et", bg=p["success"], fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=1,
            cursor="hand2", command=self.run_analysis_now
        ).pack(side=tk.RIGHT)

        # Quick Severity Summary Strip
        self.summary_bar = tk.Frame(self, bg=self.BG_PANEL, padx=6, pady=4)
        self.summary_bar.pack(fill=tk.X)
        self.sev_badges: Dict[str, tk.Label] = {}
        for sev in SEVERITY_LEVELS:
            lbl = tk.Label(
                self.summary_bar, text=f"{sev[:3]}:0", bg=self.BG_CARD,
                fg=self.SEVERITY_COLORS[sev], font=("Consolas", 8, "bold"), padx=4, pady=1
            )
            lbl.pack(side=tk.LEFT, padx=2)
            self.sev_badges[sev] = lbl

        # 7-Section Notebook
        style = ttk.Style(self)
        style.configure("SuraInt.TNotebook", background=self.BG_DARK, borderwidth=0)
        style.configure("SuraInt.TNotebook.Tab", background=self.BG_CARD, foreground=self.FG_TEXT, padding=[6, 3], font=("Segoe UI", 8, "bold"))
        style.map("SuraInt.TNotebook.Tab", background=[("selected", p["accent_secondary"])], foreground=[("selected", "white")])

        self.nb = ttk.Notebook(self, style="SuraInt.TNotebook")
        self.nb.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        self.tab_intent = tk.Frame(self.nb, bg=self.BG_DARK)
        self.tab_predict = tk.Frame(self.nb, bg=self.BG_DARK)
        self.tab_errors = tk.Frame(self.nb, bg=self.BG_DARK)
        self.tab_solutions = tk.Frame(self.nb, bg=self.BG_DARK)
        self.tab_perf = tk.Frame(self.nb, bg=self.BG_DARK)
        self.tab_repair = tk.Frame(self.nb, bg=self.BG_DARK)
        self.tab_refs = tk.Frame(self.nb, bg=self.BG_DARK)

        self.nb.add(self.tab_intent, text="🎯 Amaç")
        self.nb.add(self.tab_predict, text="🔮 Tahmin")
        self.nb.add(self.tab_errors, text="🚨 Hatalar")
        self.nb.add(self.tab_solutions, text="💡 Çözüm")
        self.nb.add(self.tab_perf, text="⚡ Perf")
        self.nb.add(self.tab_repair, text="🛠 Onarım")
        self.nb.add(self.tab_refs, text="📚 Komutlar")

        self._build_intent_tab()
        self._build_predict_tab()
        self._build_errors_tab()
        self._build_solutions_tab()
        self._build_perf_tab()
        self._build_repair_tab()
        self._build_refs_tab()

    # ------------------------------------------------------------------
    # Tab Builders
    # ------------------------------------------------------------------
    def _build_intent_tab(self) -> None:
        self.intent_text = tk.Text(
            self.tab_intent, bg=self.BG_PANEL, fg=self.FG_TEXT,
            font=("Segoe UI", 9), wrap=tk.WORD, bd=0, padx=8, pady=8, state=tk.DISABLED
        )
        self.intent_text.pack(fill=tk.BOTH, expand=True)
        self.intent_text.tag_configure("hdr", foreground=self.ACCENT_BLUE, font=("Segoe UI", 10, "bold"))
        self.intent_text.tag_configure("key", foreground=self.ACCENT_PURPLE, font=("Segoe UI", 9, "bold"))
        self.intent_text.tag_configure("warn", foreground=self.ACCENT_ORANGE)
        self.intent_text.tag_configure("ok", foreground=self.ACCENT_GREEN)

    def _build_predict_tab(self) -> None:
        top = tk.Frame(self.tab_predict, bg=self.BG_PANEL, padx=6, pady=4)
        top.pack(fill=tk.X)
        tk.Label(top, text="İmleç Bağlamından Canlı Tahmin (Çift tıkla -> Ekle)", bg=self.BG_PANEL, fg=self.FG_MUTED, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        tk.Button(top, text="Yenile", bg=self.BG_CARD, fg=self.FG_TEXT, relief=tk.FLAT, font=("Segoe UI", 8), command=self.refresh_predictions).pack(side=tk.RIGHT)

        self.predict_list = tk.Listbox(
            self.tab_predict, bg=self.BG_PANEL, fg=self.FG_TEXT, selectbackground=self.ACCENT_BLUE, selectforeground="white",
            font=("Consolas", 9), bd=0, highlightthickness=0
        )
        self.predict_list.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        self.predict_list.bind("<Double-1>", self._on_insert_prediction)
        self.predict_list.bind("<<ListboxSelect>>", self._on_select_prediction)

        self.lbl_predict_detail = tk.Label(
            self.tab_predict, text="", bg=self.BG_CARD, fg=self.FG_TEXT,
            font=("Segoe UI", 8), wraplength=290, justify="left", padx=6, pady=6, anchor="w"
        )
        self.lbl_predict_detail.pack(fill=tk.X, padx=4, pady=(0, 4))

    def _build_errors_tab(self) -> None:
        flt = tk.Frame(self.tab_errors, bg=self.BG_PANEL, padx=6, pady=4)
        flt.pack(fill=tk.X)
        tk.Label(flt, text="Önem:", bg=self.BG_PANEL, fg=self.FG_MUTED, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        cb = ttk.Combobox(
            flt, textvariable=self.sev_filter_var, state="readonly", width=15,
            values=["Tümü", *SEVERITY_LEVELS]
        )
        cb.pack(side=tk.LEFT, padx=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self._render_errors_list())

        tk.Label(flt, text="(Tıkla -> Satıra Git)", bg=self.BG_PANEL, fg=self.FG_MUTED, font=("Segoe UI", 8)).pack(side=tk.RIGHT)

        self.errors_list = tk.Listbox(
            self.tab_errors, bg=self.BG_PANEL, fg=self.FG_TEXT, selectbackground="#0e639c",
            font=("Segoe UI", 9), bd=0, highlightthickness=0
        )
        self.errors_list.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        self.errors_list.bind("<<ListboxSelect>>", self._on_error_selected)

    def _build_solutions_tab(self) -> None:
        self.solution_text = tk.Text(
            self.tab_solutions, bg=self.BG_PANEL, fg=self.FG_TEXT,
            font=("Segoe UI", 9), wrap=tk.WORD, bd=0, padx=8, pady=8, state=tk.DISABLED
        )
        self.solution_text.pack(fill=tk.BOTH, expand=True)
        self.solution_text.tag_configure("title", foreground=self.ACCENT_ORANGE, font=("Segoe UI", 10, "bold"))
        self.solution_text.tag_configure("lbl", foreground=self.ACCENT_BLUE, font=("Segoe UI", 9, "bold"))
        self.solution_text.tag_configure("bad", foreground=self.ACCENT_RED, font=("Consolas", 9))
        self.solution_text.tag_configure("good", foreground=self.ACCENT_GREEN, font=("Consolas", 9))

    def _build_perf_tab(self) -> None:
        self.perf_text = tk.Text(
            self.tab_perf, bg=self.BG_PANEL, fg=self.FG_TEXT,
            font=("Segoe UI", 9), wrap=tk.WORD, bd=0, padx=8, pady=8, state=tk.DISABLED
        )
        self.perf_text.pack(fill=tk.BOTH, expand=True)
        self.perf_text.tag_configure("hdr", foreground=self.ACCENT_BLUE, font=("Segoe UI", 9, "bold"))
        self.perf_text.tag_configure("warn", foreground=self.ACCENT_ORANGE)
        self.perf_text.tag_configure("ok", foreground=self.ACCENT_GREEN)

    def _build_repair_tab(self) -> None:
        modes = tk.Frame(self.tab_repair, bg=self.BG_PANEL, padx=6, pady=6)
        modes.pack(fill=tk.X)
        tk.Label(modes, text="Çalışma Modu:", bg=self.BG_PANEL, fg=self.ACCENT_BLUE, font=("Segoe UI", 9, "bold")).pack(anchor="w")

        for val, lbl in [
            ("analyze", "A. Sadece Analiz (Kod değiştirilmez)"),
            ("propose", "B. Önerilen Düzeltme (Ayrı önizleme & diff)"),
            ("auto", "C. Otomatik Onarım (Yedekli + Kullanıcı Onaylı)"),
        ]:
            tk.Radiobutton(
                modes, text=lbl, variable=self.repair_mode_var, value=val,
                bg=self.BG_PANEL, fg=self.FG_TEXT, selectcolor=self.BG_CARD,
                activebackground=self.BG_PANEL, activeforeground=self.FG_TEXT,
                command=self._render_repair_tab
            ).pack(anchor="w")

        btn_row = tk.Frame(self.tab_repair, bg=self.BG_DARK, padx=6, pady=4)
        btn_row.pack(fill=tk.X)
        tk.Button(
            btn_row, text="🛡️ Onaylı Otomatik Onarımı Uygula", bg=self.ACCENT_GREEN, fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=4,
            cursor="hand2", command=self._execute_confirmed_repair
        ).pack(fill=tk.X)

        self.repair_preview = tk.Text(
            self.tab_repair, bg=self.BG_PANEL, fg=self.FG_TEXT,
            font=("Consolas", 9), wrap=tk.NONE, bd=0, padx=6, pady=6, state=tk.DISABLED
        )
        self.repair_preview.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        self.repair_preview.tag_configure("old", foreground=self.ACCENT_RED)
        self.repair_preview.tag_configure("new", foreground=self.ACCENT_GREEN)
        self.repair_preview.tag_configure("info", foreground=self.ACCENT_BLUE)

    def _build_refs_tab(self) -> None:
        # ── Mode bar ────────────────────────────────────────────────────
        mode_bar = tk.Frame(self.tab_refs, bg=self.BG_PANEL, padx=6, pady=4)
        mode_bar.pack(fill=tk.X)
        self._refs_mode_var = tk.StringVar(value="keyword")

        tk.Radiobutton(
            mode_bar, text="🔍 Ne yapmak istiyorum?", variable=self._refs_mode_var,
            value="keyword", bg=self.BG_PANEL, fg=self.ACCENT_BLUE,
            selectcolor=self.BG_CARD, activebackground=self.BG_PANEL,
            font=("Segoe UI", 8, "bold"), command=self._refresh_refs_list
        ).pack(side=tk.LEFT)
        tk.Radiobutton(
            mode_bar, text="📋 Komut ara (.cmd)", variable=self._refs_mode_var,
            value="exact", bg=self.BG_PANEL, fg=self.FG_MUTED,
            selectcolor=self.BG_CARD, activebackground=self.BG_PANEL,
            font=("Segoe UI", 8), command=self._refresh_refs_list
        ).pack(side=tk.LEFT, padx=8)

        # ── Search entry ─────────────────────────────────────────────────
        sbar = tk.Frame(self.tab_refs, bg=self.BG_PANEL, padx=6, pady=0)
        sbar.pack(fill=tk.X)

        self._refs_placeholder = "arkaplan kırmızı yap  |  ses çal  |  düşman ekle…"
        self.ref_search_var = tk.StringVar()
        self._ref_entry = tk.Entry(
            sbar, textvariable=self.ref_search_var,
            bg=self.BG_CARD, fg=self.FG_MUTED,
            insertbackground=self.FG_TEXT, relief=tk.FLAT,
            font=("Segoe UI", 9)
        )
        self._ref_entry.pack(fill=tk.X, expand=True, pady=4)
        self._ref_entry.insert(0, self._refs_placeholder)

        def _on_focus_in(e):
            if self.ref_search_var.get() == self._refs_placeholder:
                self._ref_entry.delete(0, tk.END)
                self._ref_entry.config(fg=self.FG_TEXT)

        def _on_focus_out(e):
            if not self.ref_search_var.get().strip():
                self._ref_entry.insert(0, self._refs_placeholder)
                self._ref_entry.config(fg=self.FG_MUTED)

        self._ref_entry.bind("<FocusIn>", _on_focus_in)
        self._ref_entry.bind("<FocusOut>", _on_focus_out)
        self._ref_entry.bind("<KeyRelease>", lambda e: self._refresh_refs_list())

        # ── Hint label ───────────────────────────────────────────────────
        self._refs_hint_lbl = tk.Label(
            self.tab_refs, text="Türkçe kelime veya .komut adı yazın → eşleşen komutlar listelenir",
            bg=self.BG_PANEL, fg=self.FG_MUTED, font=("Segoe UI", 7), anchor="w", padx=6
        )
        self._refs_hint_lbl.pack(fill=tk.X)

        # ── Results list ─────────────────────────────────────────────────
        self.refs_list = tk.Listbox(
            self.tab_refs, bg=self.BG_CARD, fg=self.ACCENT_BLUE, selectbackground=self.ACCENT_BLUE, selectforeground="white",
            font=("Consolas", 9), bd=0, highlightthickness=0
        )
        self.refs_list.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        self.refs_list.bind("<Double-1>", self._on_insert_ref_cmd)
        self.refs_list.bind("<<ListboxSelect>>", self._on_select_ref_cmd)

        # ── Detail card ──────────────────────────────────────────────────
        self.lbl_ref_detail = tk.Label(
            self.tab_refs, text="Bir komut seçin veya çift tıklayarak koda ekleyin.",
            bg=self.BG_CARD, fg=self.FG_TEXT, font=("Segoe UI", 8),
            wraplength=290, justify="left", padx=6, pady=6, anchor="w"
        )
        self.lbl_ref_detail.pack(fill=tk.X, padx=4, pady=(0, 4))
        self._ref_specs: List[Any] = []
        self._refresh_refs_list()

    # ------------------------------------------------------------------
    # Background Debounced Analysis & Rendering
    # ------------------------------------------------------------------
    def schedule_analysis(self, delay_ms: int = 450) -> None:
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        if self._debounce_id is not None:
            try:
                self.after_cancel(self._debounce_id)
            except Exception:
                pass
        self._debounce_id = self.after(delay_ms, self.run_analysis_now)

    def run_analysis_now(self) -> None:
        self._debounce_id = None
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        code = self.get_code_cb()
        file_path = self.get_file_cb()
        proj_dir = os.path.dirname(file_path) if file_path else None

        self._worker_seq += 1
        seq = self._worker_seq

        def _worker():
            res = sura_intelligence.analyze(code, project_dir=proj_dir)
            try:
                self.after(0, lambda: self._on_analysis_done(seq, res))
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()
        self.refresh_predictions()

    def _on_analysis_done(self, seq: int, res: AnalysisResult) -> None:
        if seq != self._worker_seq:
            return
        self.current_result = res

        sev_counts = res.severity_counts
        for sev, lbl in self.sev_badges.items():
            lbl.config(text=f"{sev[:3]}:{sev_counts.get(sev, 0)}")

        self.lbl_meta.config(text=f"{len(sura_intelligence.kb.commands)} Komut • {res.analysis_ms}ms")
        self._render_intent_tab(res)
        self._render_errors_list()
        self._render_perf_tab(res)
        self._render_repair_tab()

    def _render_intent_tab(self, res: AnalysisResult) -> None:
        it = res.intent
        txt = self.intent_text
        txt.config(state=tk.NORMAL)
        txt.delete("1.0", tk.END)

        txt.insert(tk.END, "🎯 Kod Analizi & Amaç\n", "hdr")
        txt.insert(tk.END, f"Amaç: ", "key")
        txt.insert(tk.END, f"{it.primary_purpose}\n", "ok" if it.is_certain else "warn")
        cert_str = f"Kesin (%{it.confidence*100:.0f})" if it.is_certain else f"Kesin değil (%{it.confidence*100:.0f})"
        txt.insert(tk.END, f"Tahmin Güveni: ", "key")
        txt.insert(tk.END, f"{cert_str}\n\n")

        txt.insert(tk.END, "Kullanılan Sistemler:\n", "key")
        txt.insert(tk.END, ("  • " + "\n  • ".join(it.systems_used) + "\n\n") if it.systems_used else "  (Henüz sistem algılanmadı)\n\n")

        txt.insert(tk.END, "Algılanan Mekanikler:\n", "key")
        txt.insert(tk.END, ("  • " + "\n  • ".join(it.detected_mechanics) + "\n\n") if it.detected_mechanics else "  (Belirgin mekanik algılanmadı)\n\n")

        if it.missing_components:
            txt.insert(tk.END, "Eksik Bileşenler:\n", "key")
            for mc in it.missing_components:
                txt.insert(tk.END, f"  ⚠ {mc}\n", "warn")
            txt.insert(tk.END, "\n")

        if it.potential_issues:
            txt.insert(tk.END, "Olası Sorunlar:\n", "key")
            for pi in it.potential_issues:
                txt.insert(tk.END, f"  • {pi}\n", "warn")

        txt.config(state=tk.DISABLED)

    def _render_errors_list(self) -> None:
        self.errors_list.delete(0, tk.END)
        if not self.current_result:
            return
        flt = self.sev_filter_var.get()
        self._filtered_issues = [
            d for d in self.current_result.diagnostics
            if flt == "Tümü" or d.severity == flt
        ]
        for idx, d in enumerate(self._filtered_issues):
            unk_tag = "[BİLİNMEYEN] " if d.is_unknown_command else ""
            self.errors_list.insert(tk.END, f"[{d.severity}] S{d.line}: {unk_tag}{d.title}")
            self.errors_list.itemconfig(idx, fg=self.SEVERITY_COLORS.get(d.severity, self.FG_TEXT))

        if not self._filtered_issues:
            self.errors_list.insert(tk.END, "✅ Seçili önem derecesinde hata bulunamadı.")
            self.errors_list.itemconfig(0, fg=self.ACCENT_GREEN)

    def _on_error_selected(self, event=None) -> None:
        sel = self.errors_list.curselection()
        if not sel or sel[0] >= len(self._filtered_issues):
            return
        issue = self._filtered_issues[sel[0]]
        self.jump_to_line_cb(issue.line)
        self._show_solution_for_issue(issue)

    def _show_solution_for_issue(self, d: DiagnosticIssue) -> None:
        txt = self.solution_text
        txt.config(state=tk.NORMAL)
        txt.delete("1.0", tk.END)
        txt.insert(tk.END, f"1. Hatanın Adı:\n", "lbl")
        txt.insert(tk.END, f"   {d.title} [{d.severity}]\n\n", "title")
        txt.insert(tk.END, f"2. Bulunduğu Satır:\n", "lbl")
        txt.insert(tk.END, f"   Satır {d.line} ({d.category})\n\n")
        txt.insert(tk.END, f"3. Neden Oluştu:\n", "lbl")
        txt.insert(tk.END, f"   {d.reason}\n\n")
        txt.insert(tk.END, f"4. Neden Çalışmayabilir:\n", "lbl")
        txt.insert(tk.END, f"   {d.impact}\n\n")
        txt.insert(tk.END, f"5. SuraScript Çözümü:\n", "lbl")
        txt.insert(tk.END, f"   {d.solution}\n\n")
        if d.original_line or d.fixed_line:
            txt.insert(tk.END, f"6. Düzeltilmiş Kod Örneği:\n", "lbl")
            if d.original_line:
                txt.insert(tk.END, f"   - Eski: {d.original_line}\n", "bad")
            if d.fixed_line:
                txt.insert(tk.END, f"   + Yeni: {d.fixed_line}\n", "good")
        txt.config(state=tk.DISABLED)

    def _render_perf_tab(self, res: AnalysisResult) -> None:
        txt = self.perf_text
        txt.config(state=tk.NORMAL)
        txt.delete("1.0", tk.END)
        txt.insert(tk.END, f"⚡ Performans & Kalite Analizi ({res.analysis_ms} ms)\n\n", "hdr")

        perf_issues = [
            d for d in res.diagnostics
            if d.category in ("Performans", "Tekrarlanan Kod")
        ]
        if not perf_issues:
            txt.insert(tk.END, "✅ Performans darboğazı, ağır döngü içi yükleme veya tekrarlayan kod tespit edilmedi.", "ok")
        else:
            for d in perf_issues:
                txt.insert(tk.END, f"[{d.severity}] Satır {d.line} — {d.title}\n", "warn")
                txt.insert(tk.END, f"   Neden: {d.reason}\n   Öneri: {d.solution}\n\n")
        txt.config(state=tk.DISABLED)

    def _render_repair_tab(self) -> None:
        txt = self.repair_preview
        txt.config(state=tk.NORMAL)
        txt.delete("1.0", tk.END)
        mode = self.repair_mode_var.get()
        if not self.current_result:
            txt.insert(tk.END, "Analiz bekleniyor...", "info")
            txt.config(state=tk.DISABLED)
            return

        diffs = self.current_result.diff_lines
        if mode == "analyze":
            txt.insert(tk.END, "[Mod A: Sadece Analiz]\nKod değiştirilmez. Bulunan otomatik onarılabilir satır sayısı: "
                       f"{len(diffs)}\nToplam bulgu: {len(self.current_result.diagnostics)}", "info")
        elif mode == "propose":
            txt.insert(tk.END, f"[Mod B: Önerilen Düzeltme Önizlemesi ({len(diffs)} satır)]\n\n", "info")
            if not diffs:
                txt.insert(tk.END, "Otomatik onarım gerektiren sözdizimi farkı yok.\n", "new")
            else:
                for ln, orig, prop in diffs:
                    txt.insert(tk.END, f"Satır {ln}:\n", "info")
                    txt.insert(tk.END, f"  - {orig}\n", "old")
                    txt.insert(tk.END, f"  + {prop}\n", "new")
        else:
            txt.insert(tk.END, f"[Mod C: Güvenli Otomatik Onarım]\nOnay verildiğinde:\n"
                       f"• Diskte dosya varsa zaman damgalı .bak yedeği alınır\n"
                       f"• Yalnızca {len(diffs)} güvenli satır güncellenir\n"
                       f"• Çalışan kodlar ve yorumlar korunur\n\n", "info")
            for ln, orig, prop in diffs:
                txt.insert(tk.END, f"Satır {ln}: {orig}  ==>  {prop}\n", "new")
        txt.config(state=tk.DISABLED)

    def _execute_confirmed_repair(self) -> None:
        code = self.get_code_cb()
        fpath = self.get_file_cb()
        res_preview = sura_intelligence.analyze(code, project_dir=os.path.dirname(fpath) if fpath else None)
        if not res_preview.diff_lines:
            messagebox.showinfo("Sura Intelligence", "Otomatik onarım uygulanacak güvenli bir sözdizimi farkı bulunmadı.")
            return

        diff_summary = "\n".join(f"Satır {ln}: {o.strip()} -> {n.strip()}" for ln, o, n in res_preview.diff_lines[:8])
        if not messagebox.askyesno(
            "Otomatik Onarım Onayı",
            f"{len(res_preview.diff_lines)} satır güvenli biçimde onarılacak (orijinal kod yedeklenecek):\n\n{diff_summary}\n\nDevam edilsin mi?"
        ):
            return

        rep = sura_intelligence.apply_safe_auto_repair(code, file_path=fpath, user_confirmed=True, create_backup=True)
        if rep.get("applied"):
            self.apply_repaired_code_cb(rep["repaired_code"])
            bkp_msg = f"\nYedek: {os.path.basename(rep['backup_path'])}" if rep.get("backup_path") else ""
            messagebox.showinfo("Onarım Tamamlandı", f"{rep['repaired_count']} satır güncellendi.{bkp_msg}")
            self.run_analysis_now()

    def refresh_predictions(self) -> None:
        before_cursor, cur_line = self.get_cursor_context_cb()
        fpath = self.get_file_cb()
        proj_dir = os.path.dirname(fpath) if fpath else None
        self.current_predictions = sura_intelligence.predict_completions(before_cursor, cur_line, project_dir=proj_dir)
        self.predict_list.delete(0, tk.END)
        for p in self.current_predictions:
            self.predict_list.insert(tk.END, f"[{p.kind.upper()}] {p.label}")
        if self.current_predictions:
            self.lbl_predict_detail.config(text=self.current_predictions[0].detail)

    def _on_select_prediction(self, event=None) -> None:
        sel = self.predict_list.curselection()
        if sel and sel[0] < len(self.current_predictions):
            self.lbl_predict_detail.config(text=self.current_predictions[sel[0]].detail)

    def _on_insert_prediction(self, event=None) -> None:
        sel = self.predict_list.curselection()
        if sel and sel[0] < len(self.current_predictions):
            txt = self.current_predictions[sel[0]].insert_text
            if txt:
                self.insert_code_cb(txt)

    def _refresh_refs_list(self) -> None:
        raw_q = self.ref_search_var.get()
        q = raw_q.strip()
        # Ignore placeholder text
        if q == getattr(self, "_refs_placeholder", ""):
            q = ""
        mode = getattr(self, "_refs_mode_var", None)
        use_keyword = (mode is None or mode.get() == "keyword")

        if use_keyword and q and not q.startswith("."):
            self._ref_specs = sura_intelligence.kb.keyword_search(q, limit=20)
            hint = f"🔍 '{q}' için {len(self._ref_specs)} komut bulundu (çift tıkla → koda ekle)"
        else:
            self._ref_specs = sura_intelligence.kb.search(q, limit=80)
            hint = f"📋 {len(self._ref_specs)} komut listelendi"

        if hasattr(self, "_refs_hint_lbl"):
            self._refs_hint_lbl.config(text=hint)

        self.refs_list.delete(0, tk.END)
        for sp in self._ref_specs:
            prefix = "🌟" if not q else ("✅" if use_keyword else "📌")
            self.refs_list.insert(tk.END, f"{prefix} {sp.name}  ({sp.system})")

    def _on_select_ref_cmd(self, event=None) -> None:
        sel = self.refs_list.curselection()
        if sel and sel[0] < len(self._ref_specs):
            sp = self._ref_specs[sel[0]]
            # Build a beginner-friendly concrete usage example
            example_parts = [sp.name]
            for p in sp.params[:4]:
                if p.has_varargs:
                    continue
                if p.inferred_type == "color":
                    example_parts.append("#ff0000")
                elif p.inferred_type == "id":
                    example_parts.append("karakter1")
                elif p.inferred_type == "path":
                    example_parts.append("dosya/resim.png")
                elif p.inferred_type == "float":
                    example_parts.append(str(p.default) if p.default is not None else "1.0")
                elif p.inferred_type == "int":
                    example_parts.append(str(p.default) if p.default is not None else "100")
                elif p.inferred_type == "bool":
                    example_parts.append("true")
                elif p.inferred_type == "label":
                    example_parts.append("baslangic")
                else:
                    example_parts.append(f'"{p.name}"' if p.required else f'"{p.default}"')
            example_line = "/".join(example_parts)

            legacy_note = ""
            if sp.is_legacy and sp.canonical_target:
                legacy_note = f"\n⚠️ Eski komut → Yeni: {sp.canonical_target}"

            self.lbl_ref_detail.config(
                text=(
                    f"📌 Komut: {sp.name}\n"
                    f"🔧 İmza: {sp.signature_text}\n"
                    f"🏷️ Sistem: {sp.system}\n"
                    f"📖 Açıklama: {sp.description}\n"
                    f"💡 Örnek kullanım:\n   {example_line}{legacy_note}"
                )
            )

    def _on_insert_ref_cmd(self, event=None) -> None:
        sel = self.refs_list.curselection()
        if sel and sel[0] < len(self._ref_specs):
            sp = self._ref_specs[sel[0]]
            self.insert_code_cb(sp.name + ("/" if sp.params else ""))
