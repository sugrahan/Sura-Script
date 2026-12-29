"""
==============================================================================
HoloBench — SuraScript Studio Grafiksel Kıyaslama Arayüzü (GUI)
Lead Architect & Creator: Supra
Mimari & Tasarım: Supra
==============================================================================
"""

import os
import sys
import threading
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

# Paths
HOLOBENCH_DIR = Path(__file__).resolve().parent
RUNNER_PATH = HOLOBENCH_DIR / "runner" / "holobench.py"
RESULTS_DIR = HOLOBENCH_DIR / "results"

CATEGORIES = [
    ("01_cpu_primes",        "01 — CPU Asal Sayı"),
    ("02_math_mandelbrot",   "02 — Mandelbrot"),
    ("03_opcode_vm",         "03 — Opcode VM"),
    ("04_tight_loop",        "04 — Sıkı Döngü"),
    ("05_memory_alloc",      "05 — Bellek Tahsisi"),
    ("06_ram_footprint",     "06 — RAM Ayak İzi"),
    ("07_file_io",           "07 — Dosya G/Ç"),
    ("08_simd_vector",       "08 — SIMD Vektör"),
    ("09_astar_pathfinding", "09 — A* Yol Bulma"),
    ("10_entity_physics",    "10 — Varlık & Fizik"),
    ("11_multithreading",    "11 — Çoklu İş Parçacığı"),
    ("12_ecs_performance",   "12 — ECS (10K/50K/100K)"),
    ("13_collision_detection","13 — Çarpışma AABB/Spatial"),
    ("14_skeletal_animation","14 — İskelet Animasyonu"),
    ("15_draw_call_prep",    "15 — Draw Call & Culling"),
    ("16_scene_graph",       "16 — Scene Graph"),
    ("17_asset_memory",      "17 — Asset & Bellek LRU"),
    ("18_game_frametime",    "18 — Oyun Sahnesi FPS/P99"),
]

class HoloBenchDialog:
    def __init__(self, parent=None):
        from surascript.editor.apple_theme import get_tahoe_palette, configure_apple_ttk_styles
        pal = get_tahoe_palette()
        self.pal = pal

        self.win = tk.Toplevel(parent) if parent else tk.Tk()
        self.win.title("⚖️ HoloBench — SuraScript Bağımsız Multi-Dil Benchmark Stüdyosu")
        self.win.geometry("1100x780")
        self.win.minsize(900, 640)
        self.win.configure(bg=pal["bg_primary"])
        configure_apple_ttk_styles(self.win)

        # Sura Frost / Tahoe theme colors
        self.bg_main    = pal["bg_primary"]
        self.bg_card    = pal["glass_surface"]
        self.bg_log     = pal["code_bg"]
        self.fg_text    = pal["text_primary"]
        self.fg_dim     = pal["text_secondary"]
        self.accent_p   = pal["accent_lavender"]
        self.accent_g   = pal["success"]
        self.accent_b   = pal["accent_secondary"]
        self.accent_r   = pal["error"]

        self.is_running = False
        self._proc = None

        # Category checkboxes
        self.cat_vars = {cid: tk.BooleanVar(value=True) for cid, _ in CATEGORIES}

        self._build_ui()

    def _build_ui(self):
        from surascript.editor.apple_theme import TahoeTrafficLights
        p = self.pal
        # 1. Header
        header = tk.Frame(self.win, bg=p["bg_topbar"], padx=20, pady=12, highlightthickness=1, highlightbackground=p["border"])
        header.pack(fill=tk.X)
        hdr_top = tk.Frame(header, bg=p["bg_topbar"])
        hdr_top.pack(fill=tk.X)
        TahoeTrafficLights(hdr_top, bg=p["bg_topbar"]).pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(
            hdr_top, text="⚖️ HOLOBENCH — RESMİ KIYASLAMA STÜDYOSU",
            font=("Segoe UI", 14, "bold"), fg=self.accent_b, bg=p["bg_topbar"]
        ).pack(side=tk.LEFT)
        tk.Label(
            header,
            text="SuraScript & SuraNative vs. Rust, C23, C++, Go, C#, Java, JS, Python, Lua, LuaJIT  |  Lead Architect: Supra",
            font=("Segoe UI", 9), fg=self.fg_dim, bg=p["bg_topbar"]
        ).pack(anchor="w", pady=(3, 0))

        # 2. Controls Row
        ctrl_frame = tk.Frame(self.win, bg=self.bg_card, padx=15, pady=10, highlightthickness=1, highlightbackground=p["border"])
        ctrl_frame.pack(fill=tk.X, padx=15, pady=(10, 0))

        tk.Label(ctrl_frame, text="Mod:", font=("Segoe UI", 9, "bold"),
                 fg=self.fg_text, bg=self.bg_card).pack(side=tk.LEFT)

        self.mode_var = tk.StringVar(value="quick")
        for val, lbl in [("quick", "Hızlı (3 Tekrar)"), ("full", "Tam Bilimsel (10 Tekrar)")]:
            tk.Radiobutton(
                ctrl_frame, text=lbl, variable=self.mode_var, value=val,
                font=("Segoe UI", 9), bg=self.bg_card, fg=self.fg_text,
                selectcolor=p["bg_input"], activebackground=self.bg_card
            ).pack(side=tk.LEFT, padx=(5, 10))

        self.rebuild_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            ctrl_frame, text="Sistemleri Yeniden Derle (--build)",
            variable=self.rebuild_var,
            font=("Segoe UI", 9), bg=self.bg_card, fg=self.fg_text,
            selectcolor=p["bg_input"], activebackground=self.bg_card
        ).pack(side=tk.LEFT, padx=(0, 20))

        self.btn_run = tk.Button(
            ctrl_frame, text="▶  Kıyaslamayı Başlat",
            font=("Segoe UI", 9, "bold"),
            bg=self.accent_g, fg="white", relief=tk.FLAT,
            padx=16, pady=5, cursor="hand2",
            command=self._start_benchmark
        )
        self.btn_run.pack(side=tk.LEFT, padx=5)

        self.btn_stop = tk.Button(
            ctrl_frame, text="⏹  Durdur",
            font=("Segoe UI", 9),
            bg=self.accent_r, fg="white", relief=tk.FLAT,
            padx=12, pady=5, cursor="hand2",
            state=tk.DISABLED, command=self._stop_benchmark
        )
        self.btn_stop.pack(side=tk.LEFT, padx=5)

        self.btn_report = tk.Button(
            ctrl_frame, text="📄 Raporu Aç",
            font=("Segoe UI", 9, "bold"),
            bg=self.accent_b, fg="white", relief=tk.FLAT,
            padx=12, pady=5, cursor="hand2",
            command=self._open_markdown_report
        )
        self.btn_report.pack(side=tk.RIGHT, padx=5)

        # 3. Category Selector Panel
        cat_outer = tk.LabelFrame(
            self.win, text="  📋 Benchmark Kategorileri  ",
            font=("Segoe UI", 9, "bold"), fg=self.accent_b,
            bg=self.bg_card, bd=1, relief=tk.SOLID, padx=12, pady=6
        )
        cat_outer.pack(fill=tk.X, padx=15, pady=(8, 0))

        # Action bar: Select All / None
        btn_bar = tk.Frame(cat_outer, bg=self.bg_card)
        btn_bar.pack(fill=tk.X, pady=(0, 4))
        btn_all = tk.Button(
            btn_bar, text="Tümü ✓", font=("Segoe UI", 8, "bold"),
            bg=p["bg_input"], fg=self.fg_text, relief=tk.FLAT,
            padx=8, pady=2, cursor="hand2",
            command=lambda: [v.set(True) for v in self.cat_vars.values()]
        )
        btn_all.pack(side=tk.LEFT, padx=(0, 4))
        btn_none = tk.Button(
            btn_bar, text="Hiçbiri ✗", font=("Segoe UI", 8),
            bg=p["bg_input"], fg=self.fg_text, relief=tk.FLAT,
            padx=8, pady=2, cursor="hand2",
            command=lambda: [v.set(False) for v in self.cat_vars.values()]
        )
        btn_none.pack(side=tk.LEFT, padx=(0, 12))

        cat_grid = tk.Frame(cat_outer, bg=self.bg_card)
        cat_grid.pack(fill=tk.X)

        for i, (cid, lbl) in enumerate(CATEGORIES):
            r = i // 6
            c = i % 6
            cb = tk.Checkbutton(
                cat_grid, text=lbl, variable=self.cat_vars[cid],
                font=("Segoe UI", 8), bg=self.bg_card, fg=self.fg_text,
                selectcolor=p["bg_input"], activebackground=self.bg_card, anchor="w"
            )
            cb.grid(row=r, column=c, sticky="w", padx=4, pady=2)

        # 4. Progress
        prog_frame = tk.Frame(self.win, bg=self.bg_main, padx=15, pady=5)
        prog_frame.pack(fill=tk.X)

        self.lbl_status = tk.Label(
            prog_frame,
            text="Hazır. 'Kıyaslamayı Başlat' düğmesine tıklayın.",
            font=("Segoe UI", 9), fg=self.fg_dim, bg=self.bg_main
        )
        self.lbl_status.pack(anchor="w", pady=(0, 3))

        self.prog_bar = ttk.Progressbar(prog_frame, mode="indeterminate")
        self.prog_bar.pack(fill=tk.X)

        # 5. Console Log
        log_frame = tk.Frame(self.win, bg=self.bg_main, padx=15, pady=4)
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.txt_log = tk.Text(
            log_frame, bg=self.bg_log, fg=self.fg_text,
            insertbackground=self.accent_b,
            font=("Consolas", 9), relief=tk.FLAT,
            highlightthickness=1, highlightbackground=p["border"],
            padx=10, pady=8, wrap=tk.NONE
        )
        scr_y = tk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.txt_log.yview)
        scr_x = tk.Scrollbar(log_frame, orient=tk.HORIZONTAL, command=self.txt_log.xview)
        self.txt_log.configure(xscrollcommand=scr_x.set, yscrollcommand=scr_y.set)

        scr_y.pack(side=tk.RIGHT, fill=tk.Y)
        scr_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.txt_log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.txt_log.tag_config("green",  foreground=p["success_fg"])
        self.txt_log.tag_config("cyan",   foreground=p["accent_secondary"])
        self.txt_log.tag_config("yellow", foreground=p["warning"])
        self.txt_log.tag_config("red",    foreground=p["error"])
        self.txt_log.tag_config("bold",   font=("Consolas", 9, "bold"))

        # 6. Footer
        footer = tk.Frame(self.win, bg=p["bg_topbar"], height=28, padx=15, highlightthickness=1, highlightbackground=p["border"])
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        tk.Label(
            footer,
            text="Kural #5: Tarafsız & Gerçek Sonuçlar  |  PSAPI Peak RSS  |  "
                 "DCE Önleyici Deterministik Checksum  |  © 2026 Sura Project",
            font=("Segoe UI", 8), fg=p["text_secondary"], bg=p["bg_topbar"]
        ).pack(side=tk.LEFT, pady=4)

    def _get_selected_categories(self):
        return [cid for cid, _ in CATEGORIES if self.cat_vars[cid].get()]

    def _start_benchmark(self):
        if self.is_running:
            return

        selected_cats = self._get_selected_categories()
        if not selected_cats:
            messagebox.showwarning("Kategori Seçilmedi", "Lütfen en az bir benchmark kategorisi seçin.")
            return

        passes = 3 if self.mode_var.get() == "quick" else 10
        warmup = 1 if self.mode_var.get() == "quick" else 2
        rebuild = self.rebuild_var.get()

        self.is_running = True
        self.btn_run.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)
        self.prog_bar.start(15)
        self.lbl_status.config(
            text=f"Benchmark yürütülüyor ({passes} ölçüm, {warmup} ısınma, {len(selected_cats)} kategori)...",
            fg="#f39c12"
        )

        self.txt_log.delete("1.0", tk.END)
        self._append_log("=" * 90 + "\n", "bold")
        self._append_log("⚖️  HoloBench SuraScript Bağımsız Multi-Dil Benchmark Stüdyosu\n", "cyan")
        self._append_log(f"   Mod: {self.mode_var.get().upper()} | Tekrar: {passes} | Isınma: {warmup} | Kategori: {len(selected_cats)}\n")
        self._append_log("=" * 90 + "\n\n")

        thread = threading.Thread(
            target=self._run_process,
            args=(passes, warmup, rebuild, selected_cats),
            daemon=True
        )
        thread.start()

    def _run_process(self, passes: int, warmup: int, rebuild: bool, categories: list):
        cmd = [
            sys.executable, str(RUNNER_PATH),
            "--passes", str(passes),
            "--warmup", str(warmup),
        ]
        if rebuild:
            cmd.append("--build")
        if categories:
            cmd += ["--categories"] + categories

        try:
            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(HOLOBENCH_DIR)
            )
            for line in iter(self._proc.stdout.readline, ""):
                if not line:
                    break
                self._append_log(line)
            self._proc.wait()
            rc = self._proc.returncode
            self.win.after(0, self._on_finish, rc)
        except Exception as e:
            self._append_log(f"\nHATA: Süreç başlatılamadı: {e}\n", "red")
            self.win.after(0, self._on_finish, -1)

    def _append_log(self, text: str, tag: str = None):
        import re
        def _do():
            clean = re.sub(r'\x1b\[[0-9;]*[a-zA-Z]', '', text)
            if tag:
                self.txt_log.insert(tk.END, clean, tag)
            elif "👑" in clean or "Başarılı" in clean or "[OK]" in clean:
                self.txt_log.insert(tk.END, clean, "green")
            elif "HATA" in clean or "FAIL" in clean or "[FAIL]" in clean:
                self.txt_log.insert(tk.END, clean, "red")
            elif "DİKKAT" in clean or "platform" in clean.lower():
                self.txt_log.insert(tk.END, clean, "yellow")
            elif "Ortalama:" in clean or "Kategori:" in clean or "📊" in clean:
                self.txt_log.insert(tk.END, clean, "cyan")
            else:
                self.txt_log.insert(tk.END, clean)
            self.txt_log.see(tk.END)
        self.win.after(0, _do)

    def _stop_benchmark(self):
        if self._proc and self.is_running:
            self._proc.terminate()
            self._append_log("\n[!] Kullanıcı tarafından durduruldu.\n", "yellow")
            self._on_finish(-99)

    def _on_finish(self, returncode: int):
        self.is_running = False
        self.btn_run.config(state=tk.NORMAL)
        self.btn_stop.config(state=tk.DISABLED)
        self.prog_bar.stop()
        if returncode == 0:
            self.lbl_status.config(
                text="✓ Benchmark başarıyla tamamlandı. Raporlar kaydedildi.",
                fg=self.accent_g
            )
            messagebox.showinfo(
                "HoloBench Tamamlandı",
                "Kıyaslama başarıyla tamamlandı!\nSonuçlar Markdown, JSON ve CSV olarak kaydedildi."
            )
        elif returncode == -99:
            self.lbl_status.config(text="Benchmark durduruldu.", fg="#f39c12")
        else:
            self.lbl_status.config(
                text=f"Benchmark tamamlanamadı (Hata Kodu: {returncode})",
                fg="#e74c3c"
            )

    def _open_markdown_report(self):
        md_file = RESULTS_DIR / "holobench_report.md"
        if md_file.exists():
            os.startfile(str(md_file))
        else:
            messagebox.showwarning(
                "Rapor Bulunamadı",
                "Henüz bir rapor üretilmedi. Lütfen önce kıyaslamayı çalıştırın."
            )


def launch_holobench_gui(parent=None):
    """SuraScript HoloBench Grafiksel Stüdyosunu Başlatır."""
    dialog = HoloBenchDialog(parent)
    if not parent:
        dialog.win.mainloop()
    return dialog


if __name__ == "__main__":
    launch_holobench_gui()
