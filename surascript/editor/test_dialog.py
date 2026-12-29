"""
SuraScript Test Engine 2.0 — Interactive Test Studio GUI.
Lead Architect & System Engineer: Supra
SuraScript 2027.01 Genesis Edition

Provides real-time graphical monitoring of engine tests, pass/fail diagnostics,
live progress bar, category filters, micro-benchmarks, and HTML report viewing.
"""

import os
import sys
import threading
import subprocess
import time
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Dict, Any, List

from surascript.engine.test_engine import test_engine_2, CATEGORY_MAP, CATEGORY_TITLES
from surascript.version import CURRENT_VERSION, CURRENT_RELEASE_NAME, AUTHOR, COPYRIGHT
from surascript.editor.assets_loader import apply_window_icon, get_logo_photo_image


class SuraScriptTestDialog:
    """
    Comprehensive graphical test runner and diagnostic suite for SuraScript.
    """

    def __init__(self, parent: tk.Tk):
        self.parent = parent
        self.win = tk.Toplevel(parent)
        self.win.title("🧪 SuraScript Test Engine 2.0 — Sistem Doğrulama & Benchmark Stüdyosu")
        self.win.geometry("960x720")
        self.win.minsize(840, 580)

        apply_window_icon(self.win)

        # Sura Frost / Tahoe Theme Colors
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
        self.accent_red = pal["error"]
        self.accent_orange = pal["warning"]
        self.border_col = pal["border"]
        self.win.configure(bg=self.bg_main)

        self._is_running = False
        self._stop_requested = False
        self._test_queue: List[Dict[str, Any]] = []

        self._center_window(960, 720)
        self._create_header()
        self._create_toolbar()
        self._create_stats_bar()
        self._create_main_view()
        self._create_footer()

    def _center_window(self, w: int, h: int):
        self.win.update_idletasks()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.win.geometry(f"{w}x{h}+{x}+{y}")

    def _create_header(self):
        """Top banner with SuraScript logo and title."""
        hdr = tk.Frame(self.win, bg=self.bg_header, padx=16, pady=10, bd=1, relief=tk.SOLID)
        hdr.pack(side=tk.TOP, fill=tk.X)

        self._logo_photo = get_logo_photo_image(size=(48, 48))
        if self._logo_photo:
            lbl_logo = tk.Label(hdr, image=self._logo_photo, bg=self.bg_header, bd=0)
            lbl_logo.pack(side=tk.LEFT, padx=(0, 12))

        tb = tk.Frame(hdr, bg=self.bg_header)
        tb.pack(side=tk.LEFT, fill=tk.Y)

        title_line = tk.Frame(tb, bg=self.bg_header)
        title_line.pack(anchor="w")

        tk.Label(
            title_line, text="SuraScript Test Engine 2.0",
            font=("Segoe UI", 13, "bold"), fg=self.fg_text, bg=self.bg_header
        ).pack(side=tk.LEFT)

        tk.Label(
            title_line, text=f" v{CURRENT_VERSION} ",
            font=("Consolas", 8, "bold"), bg=self.accent_blue, fg="white", padx=4, pady=1
        ).pack(side=tk.LEFT, padx=8)

        tk.Label(
            tb, text="Otomatik Sistem Doğrulama, 107+ Birim Testi, Güvenlik Denetimi & Performans Benchmarkı",
            font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_header
        ).pack(anchor="w", pady=(2, 0))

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

    def _create_toolbar(self):
        """Toolbar with category selector, search filter, and action buttons."""
        bar = tk.Frame(self.win, bg=self.bg_card, padx=12, pady=8, bd=1, relief=tk.SOLID)
        bar.pack(fill=tk.X, padx=10, pady=(8, 4))

        tk.Label(bar, text="Kategori:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT, padx=(0, 6))

        cat_options = [
            ("all", "🌟 Tümü (Tüm Motorlar)"),
            ("core", "🎮 Çekirdek & Betik"),
            ("render2d", "🎨 2D ANSI & Piksel"),
            ("render3d", "🧊 3D SuraGL Geometri"),
            ("ai", "🧠 Yapay Zeka & A*"),
            ("security", "🛡️ Güvenlik & Shadow RAM"),
            ("mobile", "📱 Mobil APK & Dokunmatik"),
            ("editor", "📦 Editör & Varlıklar"),
            ("audio", "🔊 Ses & Akustik"),
            ("healer", "🛠️ BugEngine 2.0"),
            ("testing", "🧪 Test Engine 2.0")
        ]
        self.cat_lookup = {opt[1]: opt[0] for opt in cat_options}
        self.var_category = tk.StringVar(value=cat_options[0][1])

        cb_cat = ttk.Combobox(bar, textvariable=self.var_category, values=[o[1] for o in cat_options], state="readonly", width=25)
        cb_cat.pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(bar, text="🔍", font=("Segoe UI", 9), fg=self.fg_sub, bg=self.bg_card).pack(side=tk.LEFT)
        self.var_filter = tk.StringVar()
        ent_filter = tk.Entry(bar, textvariable=self.var_filter, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9), width=18, insertbackground=self.accent_blue)
        ent_filter.pack(side=tk.LEFT, padx=(4, 12))

        self.btn_run = tk.Button(
            bar, text="▶️ Testleri Başlat", bg=self.accent_green, fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=14, pady=3,
            cursor="hand2", command=self._start_tests
        )
        self.btn_run.pack(side=tk.LEFT, padx=4)

        self.btn_benchmark = tk.Button(
            bar, text="🚀 Benchmark", bg="#d35400", fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=3,
            cursor="hand2", command=self._start_benchmarks
        )
        self.btn_benchmark.pack(side=tk.LEFT, padx=4)

        self.btn_html = tk.Button(
            bar, text="🌐 HTML Raporu", bg="#0e639c", fg="white",
            font=("Segoe UI", 9), relief=tk.FLAT, padx=12, pady=3,
            cursor="hand2", command=self._open_html_report
        )
        self.btn_html.pack(side=tk.LEFT, padx=4)

    def _create_stats_bar(self):
        """Live stats bar with progress and pass/fail counters."""
        box = tk.Frame(self.win, bg=self.bg_card, padx=12, pady=6, highlightthickness=1, highlightbackground=self.border_col)
        box.pack(fill=tk.X, padx=10, pady=2)

        # Progress bar
        self.prog_var = tk.DoubleVar(value=0.0)
        self.prog_bar = ttk.Progressbar(box, variable=self.prog_var, maximum=100.0)
        self.prog_bar.pack(fill=tk.X, pady=(0, 4))

        stats_row = tk.Frame(box, bg=self.bg_card)
        stats_row.pack(fill=tk.X)

        self.lbl_stat_total = tk.Label(stats_row, text="Toplam: 0", font=("Segoe UI", 9, "bold"), fg=self.accent_blue, bg=self.bg_card)
        self.lbl_stat_total.pack(side=tk.LEFT, padx=(0, 14))

        self.lbl_stat_pass = tk.Label(stats_row, text="✔ Başarılı: 0", font=("Segoe UI", 9, "bold"), fg=self.accent_green, bg=self.bg_card)
        self.lbl_stat_pass.pack(side=tk.LEFT, padx=(0, 14))

        self.lbl_stat_fail = tk.Label(stats_row, text="✖ Başarısız: 0", font=("Segoe UI", 9, "bold"), fg=self.accent_red, bg=self.bg_card)
        self.lbl_stat_fail.pack(side=tk.LEFT, padx=(0, 14))

        self.lbl_stat_rate = tk.Label(stats_row, text="Oran: %0.0", font=("Segoe UI", 9, "bold"), fg=self.accent_orange, bg=self.bg_card)
        self.lbl_stat_rate.pack(side=tk.LEFT, padx=(0, 14))

        self.lbl_stat_time = tk.Label(stats_row, text="Süre: 0.0s", font=("Segoe UI", 9), fg=self.fg_sub, bg=self.bg_card)
        self.lbl_stat_time.pack(side=tk.RIGHT)

    def _create_main_view(self):
        """Split view: Left (Treeview of tests) | Right (Details & Stacktrace)."""
        paned = tk.PanedWindow(self.win, orient=tk.HORIZONTAL, bg=self.border_col, sashwidth=4)
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        # Left Treeview Frame
        left_f = tk.Frame(paned, bg=self.bg_card)
        paned.add(left_f, width=620)

        tree_header = tk.Frame(left_f, bg=self.bg_header, padx=8, pady=4)
        tree_header.pack(fill=tk.X)
        tk.Label(tree_header, text="📋 Test Yürütme Listesi", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_header).pack(side=tk.LEFT)

        style = ttk.Style(self.win)
        style.configure(
            "TestList.Treeview",
            background=self.pal["bg_secondary"],
            foreground=self.fg_text,
            fieldbackground=self.pal["bg_secondary"],
            rowheight=23,
            font=("Segoe UI", 9)
        )
        style.map(
            "TestList.Treeview",
            background=[("selected", self.pal["active_pill"])],
            foreground=[("selected", self.pal["active_pill_fg"])]
        )

        tree_scroll = tk.Frame(left_f, bg=self.bg_card)
        tree_scroll.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(
            tree_scroll,
            columns=("status", "name", "category", "duration"),
            show="headings",
            selectmode="browse",
            style="TestList.Treeview"
        )
        self.tree.heading("status", text="Durum", anchor="center")
        self.tree.heading("name", text="Test Metodu & Sınıfı", anchor="w")
        self.tree.heading("category", text="Kategori", anchor="center")
        self.tree.heading("duration", text="Süre", anchor="e")

        self.tree.column("status", width=75, anchor="center")
        self.tree.column("name", width=340, anchor="w")
        self.tree.column("category", width=120, anchor="center")
        self.tree.column("duration", width=75, anchor="e")

        sb = tk.Scrollbar(tree_scroll, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<<TreeviewSelect>>", self._on_select_test)

        # Right Inspector Frame
        right_f = tk.Frame(paned, bg=self.bg_card, padx=8, pady=6)
        paned.add(right_f, width=320)

        tk.Label(right_f, text="🔍 Teşhis & İstisna Ayrıntıları", font=("Segoe UI", 9, "bold"), fg=self.accent_blue, bg=self.bg_card).pack(anchor="w", pady=(0, 4))

        self.lbl_detail_title = tk.Label(right_f, text="Bir test seçin", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, anchor="w")
        self.lbl_detail_title.pack(fill=tk.X)

        self.lbl_detail_sub = tk.Label(right_f, text="", font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_card, anchor="w")
        self.lbl_detail_sub.pack(fill=tk.X, pady=(0, 6))

        self.txt_detail = tk.Text(right_f, bg=self.pal["code_bg"], fg=self.pal["code_fg"], font=("Consolas", 9), bd=0, padx=6, pady=6, wrap=tk.WORD)
        self.txt_detail.pack(fill=tk.BOTH, expand=True)

        self._record_map: Dict[str, Dict[str, Any]] = {}

    def _create_footer(self):
        """Bottom bar."""
        ftr = tk.Frame(self.win, bg=self.bg_header, height=36, padx=12, pady=6)
        ftr.pack(side=tk.BOTTOM, fill=tk.X)

        self.lbl_footer_status = tk.Label(
            ftr, text="Hazır. Test başlatmak için 'Testleri Başlat' butonuna tıklayın.",
            font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_header
        )
        self.lbl_footer_status.pack(side=tk.LEFT)

        btn_close = tk.Button(
            ftr, text="Kapat", bg="#333333", fg="white",
            font=("Segoe UI", 9), relief=tk.FLAT, padx=14, pady=2,
            command=self.win.destroy
        )
        btn_close.pack(side=tk.RIGHT)

    # ==========================================================================
    # TEST EXECUTION THREAD
    # ==========================================================================

    def _start_tests(self):
        if self._is_running:
            return

        self._is_running = True
        self.btn_run.config(state=tk.DISABLED, text="⏳ Yürütülüyor...")
        self.btn_benchmark.config(state=tk.DISABLED)
        self.lbl_footer_status.config(text="Testler koşturuluyor...")

        # Clear UI
        self.tree.delete(*self.tree.get_children())
        self._record_map.clear()
        self.txt_detail.delete("1.0", tk.END)
        self.prog_var.set(0.0)

        cat_title = self.var_category.get()
        suite_cat = self.cat_lookup.get(cat_title, "all")
        pattern = self.var_filter.get().strip()

        threading.Thread(target=self._run_tests_worker, args=(suite_cat, pattern), daemon=True).start()

    def _run_tests_worker(self, suite_cat: str, pattern: str):
        suite = test_engine_2.discover_test_suite(suite_category=suite_cat, pattern_filter=pattern)
        total_tests = suite.countTestCases()
        current_count = 0
        pass_count = 0
        fail_count = 0
        start_time = time.time()

        self.win.after(0, lambda: self.lbl_stat_total.config(text=f"Toplam: {total_tests}"))

        def _on_complete(info):
            nonlocal current_count, pass_count, fail_count
            current_count += 1
            st = info["status"]
            if st == "PASS":
                pass_count += 1
            elif st in ("FAIL", "ERROR"):
                fail_count += 1

            pct = (current_count / total_tests * 100.0) if total_tests > 0 else 100.0
            rate = (pass_count / current_count * 100.0) if current_count > 0 else 0.0
            elapsed = time.time() - start_time

            self.win.after(0, lambda inf=info, p=pct, r=rate, c=current_count, pc=pass_count, fc=fail_count, el=elapsed: self._add_test_row(inf, p, r, c, pc, fc, el))

        result = test_engine_2.run_tests(
            suite_category=suite_cat,
            pattern_filter=pattern,
            on_test_complete=_on_complete
        )

        summary = result.get_summary_dict()

        # Save reports automatically
        j_path = os.path.join(test_engine_2.reports_dir, "test_report.json")
        h_path = os.path.join(test_engine_2.reports_dir, "test_report.html")
        test_engine_2.generate_json_report(summary, j_path)
        test_engine_2.generate_html_report(summary, h_path)

        self.win.after(0, lambda: self._on_tests_finished(summary))

    def _add_test_row(self, info: Dict[str, Any], pct: float, rate: float, curr: int, passed: int, failed: int, elapsed: float):
        self.prog_var.set(pct)
        self.lbl_stat_pass.config(text=f"✔ Başarılı: {passed}")
        self.lbl_stat_fail.config(text=f"✖ Başarısız: {failed}")
        self.lbl_stat_rate.config(text=f"Oran: %{rate:.1f}")
        self.lbl_stat_time.config(text=f"Süre: {elapsed:.2f}s")

        st = info["status"]
        icon = "✔ PASS" if st == "PASS" else ("✖ FAIL" if st == "FAIL" else ("🔥 ERR" if st == "ERROR" else "⚡ SKIP"))

        item_id = self.tree.insert(
            "", tk.END,
            values=(icon, f"{info['class']}.{info['method']}", info["category_title"], f"{info['duration_ms']:.1f} ms")
        )
        self._record_map[item_id] = info
        self.tree.see(item_id)

    def _on_tests_finished(self, summary: Dict[str, Any]):
        self._is_running = False
        self.btn_run.config(state=tk.NORMAL, text="▶️ Testleri Başlat")
        self.btn_benchmark.config(state=tk.NORMAL)

        stat = summary["status"]
        if stat == "SUCCESS":
            msg = f"Tüm {summary['total']} test başarıyla tamamlandı! (Geçme Oranı: %{summary['pass_rate_pct']})"
            self.lbl_footer_status.config(text=f"✔ {msg}", fg=self.accent_green)
            messagebox.showinfo("Testler Başarılı", msg, parent=self.win)
        else:
            msg = f"{summary['failed'] + summary['errors']} test başarısız oldu! Ayrıntılar için listeyi inceleyin."
            self.lbl_footer_status.config(text=f"✖ {msg}", fg=self.accent_red)
            messagebox.showwarning("Test Hataları Bulundu", msg, parent=self.win)

    def _on_select_test(self, event=None):
        selected = self.tree.selection()
        if not selected:
            return
        item_id = selected[0]
        data = self._record_map.get(item_id)
        if not data:
            return

        self.lbl_detail_title.config(text=f"{data['class']}.{data['method']}")
        self.lbl_detail_sub.config(text=f"Kategori: {data['category_title']}  |  Süre: {data['duration_ms']} ms  |  Durum: {data['status']}")

        self.txt_detail.delete("1.0", tk.END)
        if data.get("doc"):
            self.txt_detail.insert(tk.END, f"Açıklama:\n{data['doc']}\n\n")

        if data.get("error"):
            self.txt_detail.insert(tk.END, f"--- HATA / İSTİSNA AYRINTILARI ---\n{data['error']}\n")
        elif data.get("reason"):
            self.txt_detail.insert(tk.END, f"Atlanma Nedeni: {data['reason']}\n")
        else:
            self.txt_detail.insert(tk.END, "✔ Bu test doğrulamadan tam puanla başarıyla geçti. Sıfır hata.")

    # ==========================================================================
    # BENCHMARKS
    # ==========================================================================

    def _start_benchmarks(self):
        self.lbl_footer_status.config(text="Sistem benchmarkları koşturuluyor (A*, Shadow RAM, G-Buffer, Komutlar)...")
        self.btn_benchmark.config(state=tk.DISABLED)

        def _worker():
            res = test_engine_2.run_benchmarks()
            self.win.after(0, lambda: self._show_benchmark_results(res))

        threading.Thread(target=_worker, daemon=True).start()

    def _show_benchmark_results(self, res: Dict[str, Any]):
        self.btn_benchmark.config(state=tk.NORMAL)
        self.lbl_footer_status.config(text="Benchmark tamamlandı.")

        dlg = tk.Toplevel(self.win)
        dlg.title("🚀 SuraScript Sistem Performans & Benchmark Raporu")
        dlg.geometry("560x440")
        apply_window_icon(dlg)
        dlg.configure(bg=self.bg_main)

        tk.Label(dlg, text="🚀 SuraScript Motor Performans İndeksi", font=("Segoe UI", 12, "bold"), fg=self.accent_orange, bg=self.bg_main).pack(pady=(14, 2))
        tk.Label(dlg, text=f"Skor: {res['performance_index']:,} Puan (Hi-Speed Engine)", font=("Consolas", 14, "bold"), fg=self.accent_blue, bg=self.bg_main).pack(pady=(0, 10))

        frame = tk.Frame(dlg, bg=self.bg_card, padx=12, pady=10, highlightthickness=1, highlightbackground=self.border_col)
        frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)

        for b in res["benchmarks"]:
            r = tk.Frame(frame, bg=self.bg_card, pady=4)
            r.pack(fill=tk.X)
            tk.Label(r, text=b["name"], font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=28, anchor="w").pack(side=tk.LEFT)
            tk.Label(r, text=b["metric"], font=("Consolas", 9, "bold"), fg=self.accent_green, bg=self.bg_card, anchor="e").pack(side=tk.RIGHT)

        tk.Button(dlg, text="Kapat", bg=self.accent_blue, fg="white", font=("Segoe UI", 9), relief=tk.FLAT, padx=16, pady=4, command=dlg.destroy).pack(pady=10)

    def _open_html_report(self):
        h_path = os.path.join(test_engine_2.reports_dir, "test_report.html")
        if os.path.exists(h_path):
            try:
                os.startfile(h_path)
            except Exception:
                try:
                    subprocess.Popen(["explorer", h_path])
                except Exception:
                    pass
        else:
            messagebox.showwarning("Rapor Bulunamadı", "Önce testleri koşturun, HTML raporu otomatik üretilecektir.", parent=self.win)


def show_test_dialog(parent: tk.Tk):
    """Launcher helper for SuraScript Test Dialog."""
    return SuraScriptTestDialog(parent)
