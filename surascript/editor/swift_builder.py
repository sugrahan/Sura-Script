"""
SuraScript Swift 6.x & Apple SwiftPM Package Builder Studio.
Exports SuraScript (.ss / project folders / .sart) into spec-compliant SwiftPM 6.0 packages
with pure-Swift SuraRuntimeCore, Apple SwiftUI + SpriteKit (2D) / RealityKit (3D) app sources,
real `swiftc -parse` syntax validation, and host `swift build` / `swift test` execution.
"""

from __future__ import annotations

import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Any, Dict, Optional

from surascript.editor.apple_theme import apply_apple_window, get_tahoe_palette
from surascript.editor.assets_loader import apply_window_icon
from surascript.platform_linux import open_path_cross_platform
from surascript.platform_swift import (
    build_swift_package,
    get_swift_support_report,
    package_swift_project,
    run_swift_executable,
    test_swift_package,
)


def build_swift_headless(
    script_or_project_path: str,
    output_dir: Optional[str] = None,
    app_name: Optional[str] = None,
    compile_native: bool = False,
    run_tests: bool = False,
) -> Dict[str, Any]:
    """Headless helper to generate, validate, and optionally compile/test a SwiftPM package."""
    return package_swift_project(
        script_or_project_path=script_or_project_path,
        output_dir=output_dir,
        app_name=app_name,
        compile_native=compile_native,
        run_tests=run_tests,
        verify_syntax=True,
    )


class SuraScriptSwiftBuilder:
    """GUI Studio modal for exporting and verifying Swift 6.x / Apple SwiftUI packages."""

    def __init__(
        self,
        parent_win: tk.Misc,
        prefill_script_path: str = "",
        prefill_name: str = "SuraSwiftGame",
    ):
        self.win = parent_win
        try:
            self.win.title("🕊 SuraScript Swift 6.x & Apple Paket Stüdyosu")
            self.win.geometry("760x660")
            self.win.minsize(680, 560)
        except Exception:
            pass
        apply_window_icon(self.win)
        self.pal = apply_apple_window(self.win)

        self.bg_main = self.pal["bg_primary"]
        self.bg_card = self.pal["glass_surface"]
        self.fg_text = self.pal["text_primary"]
        self.fg_sub = self.pal["text_secondary"]
        self.accent_blue = self.pal["accent_secondary"]
        self.accent_green = self.pal["success"]

        default_out = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "dist"))
        self.var_script_path = tk.StringVar(value=prefill_script_path)
        self.var_app_name = tk.StringVar(value=prefill_name or "SuraSwiftGame")
        self.var_output_dir = tk.StringVar(value=default_out)
        self.var_target_profile = tk.StringVar(value="Cross-Platform SwiftPM + Apple SwiftUI")
        self.var_compile_after = tk.BooleanVar(value=False)

        self.last_result: Optional[Dict[str, Any]] = None
        self.built_package_dir: Optional[str] = None
        self.built_exe_path: Optional[str] = None

        self._build_ui()
        self.refresh_toolchain_status()

    def _build_ui(self):
        main = tk.Frame(self.win, bg=self.bg_main, padx=18, pady=14)
        main.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            main, text="🕊 SuraScript Swift 6.x Uyumluluk & Paketleme Stüdyosu",
            font=("Segoe UI", 14, "bold"), fg=self.accent_blue, bg=self.bg_main
        ).pack(anchor="w")
        tk.Label(
            main,
            text="Projeyi SwiftPM 6.0 paketine (SuraRuntimeCore + XCTest + Apple SwiftUI / SpriteKit / RealityKit) dönüştürür.",
            font=("Segoe UI", 9), fg=self.fg_sub, bg=self.bg_main
        ).pack(anchor="w", pady=(2, 10))

        # Toolchain Status Card
        status_card = tk.Frame(
            main, bg=self.bg_card, highlightthickness=1, highlightbackground=self.pal["border"],
            padx=12, pady=10
        )
        status_card.pack(fill=tk.X, pady=(0, 10))
        self.lbl_toolchain = tk.Label(
            status_card, text="Swift araç zinciri denetleniyor...",
            font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, justify="left", anchor="w"
        )
        self.lbl_toolchain.pack(fill=tk.X)
        self.lbl_limitations = tk.Label(
            status_card, text="", font=("Segoe UI", 8), fg=self.fg_sub,
            bg=self.bg_card, justify="left", anchor="w", wraplength=690
        )
        self.lbl_limitations.pack(fill=tk.X, pady=(4, 0))

        # Config Form Card
        form = tk.Frame(
            main, bg=self.bg_card, highlightthickness=1, highlightbackground=self.pal["border"],
            padx=14, pady=12
        )
        form.pack(fill=tk.X, pady=(0, 10))

        self._add_path_row(form, "Proje Klasörü / .ss Betiği:", self.var_script_path, self._browse_target)
        self._add_entry_row(form, "Swift Uygulama / Paket Adı:", self.var_app_name)
        self._add_path_row(form, "Çıktı Klasörü (dist):", self.var_output_dir, self._browse_output)

        r_prof = tk.Frame(form, bg=self.bg_card, pady=3)
        r_prof.pack(fill=tk.X)
        tk.Label(r_prof, text="Hedef Profil:", font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=24, anchor="w").pack(side=tk.LEFT)
        ttk.Combobox(
            r_prof,
            textvariable=self.var_target_profile,
            state="readonly",
            width=42,
            values=[
                "Cross-Platform SwiftPM + Apple SwiftUI",
                "Apple macOS / iOS (SwiftUI + SpriteKit/RealityKit)",
                "Cross-Platform CLI & SuraRuntimeCore Library",
                "Android Swift SDK + JNI C-ABI Bridge",
            ],
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Checkbutton(
            form, text="Paketledikten sonra yerel `swift build` ile derlemeyi dene",
            variable=self.var_compile_after, bg=self.bg_card, fg=self.fg_text,
            selectcolor=self.bg_main, activebackground=self.bg_card, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(6, 0))

        # Action Buttons
        btn_row = tk.Frame(main, bg=self.bg_main)
        btn_row.pack(fill=tk.X, pady=(0, 8))

        self.btn_generate = tk.Button(
            btn_row, text="🕊 SwiftPM Paketi Oluştur", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=6, cursor="hand2",
            command=self.start_export
        )
        self.btn_generate.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_compile = tk.Button(
            btn_row, text="🔨 swift build", bg=self.bg_card, fg=self.fg_text,
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=6, state=tk.DISABLED,
            command=self.start_compile
        )
        self.btn_compile.pack(side=tk.LEFT, padx=4)

        self.btn_test = tk.Button(
            btn_row, text="🧪 swift test", bg=self.bg_card, fg=self.fg_text,
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=6, state=tk.DISABLED,
            command=self.start_tests
        )
        self.btn_test.pack(side=tk.LEFT, padx=4)

        self.btn_run = tk.Button(
            btn_row, text="▶ Çalıştır", bg=self.accent_green, fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=6, state=tk.DISABLED,
            command=self.run_built_binary
        )
        self.btn_run.pack(side=tk.LEFT, padx=4)

        self.btn_open = tk.Button(
            btn_row, text="📁 Klasörü Aç", bg=self.pal["bg_input"], fg=self.fg_text,
            font=("Segoe UI", 9), relief=tk.FLAT, padx=10, pady=6, state=tk.DISABLED,
            command=self.open_package_folder
        )
        self.btn_open.pack(side=tk.RIGHT)

        # Output Log
        tk.Label(
            main, text="Swift 6.x Çıktısı & Doğrulama Günlüğü:",
            font=("Segoe UI", 8, "bold"), fg=self.fg_sub, bg=self.bg_main, anchor="w"
        ).pack(fill=tk.X)
        self.console = tk.Text(
            main, height=11, bg=self.pal["terminal_bg"], fg=self.pal["code_fg"],
            font=("Consolas", 9), relief=tk.SOLID, bd=1, state=tk.DISABLED
        )
        self.console.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

    def _add_entry_row(self, parent: tk.Widget, label: str, var: tk.StringVar):
        row = tk.Frame(parent, bg=self.bg_card, pady=3)
        row.pack(fill=tk.X)
        tk.Label(row, text=label, font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=24, anchor="w").pack(side=tk.LEFT)
        tk.Entry(row, textvariable=var, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9)).pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _add_path_row(self, parent: tk.Widget, label: str, var: tk.StringVar, browse_cmd):
        row = tk.Frame(parent, bg=self.bg_card, pady=3)
        row.pack(fill=tk.X)
        tk.Label(row, text=label, font=("Segoe UI", 9, "bold"), fg=self.fg_text, bg=self.bg_card, width=24, anchor="w").pack(side=tk.LEFT)
        tk.Entry(row, textvariable=var, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 9)).pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(row, text="Seç...", command=browse_cmd, bg=self.pal["bg_input"], fg=self.fg_text, font=("Segoe UI", 8), relief=tk.FLAT, padx=8).pack(side=tk.LEFT, padx=(6, 0))

    def _browse_target(self):
        path = filedialog.askopenfilename(filetypes=[("SuraScript Dosyaları", "*.ss"), ("Tüm Dosyalar", "*.*")])
        if path:
            self.var_script_path.set(path)
            base = os.path.splitext(os.path.basename(path))[0]
            if base and base.lower() not in ("main", "game"):
                self.var_app_name.set(base.capitalize())

    def _browse_output(self):
        path = filedialog.askdirectory()
        if path:
            self.var_output_dir.set(path)

    def log(self, text: str):
        try:
            self.console.config(state=tk.NORMAL)
            self.console.insert(tk.END, text + "\n")
            self.console.see(tk.END)
            self.console.config(state=tk.DISABLED)
        except Exception:
            pass

    def refresh_toolchain_status(self) -> Dict[str, Any]:
        rep = get_swift_support_report()
        if rep["swift_available"]:
            native_tag = "Hazır" if rep["can_compile_host_native"] else "SDK/MSVC Eksik (Syntax OK)"
            self.lbl_toolchain.config(
                text=f"✓ Swift {rep['swift_version'] or '?'} ({rep['target_triple'] or rep['platform']}) | Yerel Derleme: {native_tag}",
                fg=self.accent_green if rep["can_compile_host_native"] else self.accent_blue,
            )
        else:
            self.lbl_toolchain.config(
                text="⚠ Sistemde Swift toolchain kurulu değil — Paket dışa aktarma yine de kullanılabilir.",
                fg=self.pal["warning"],
            )
        self.lbl_limitations.config(text="\n".join(f"• {item}" for item in rep.get("limitations", [])))
        return rep

    def start_export(self):
        target = self.var_script_path.get().strip()
        if not target or not os.path.exists(target):
            messagebox.showerror("Hata", "Lütfen geçerli bir .ss betiği veya proje klasörü seçin.", parent=self.win)
            return
        out_dir = os.path.abspath(self.var_output_dir.get().strip() or "dist")
        app_name = self.var_app_name.get().strip() or "SuraSwiftGame"
        compile_now = bool(self.var_compile_after.get())

        self.btn_generate.config(state=tk.DISABLED, text="⏳ Oluşturuluyor...")
        threading.Thread(
            target=self._export_worker,
            args=(target, out_dir, app_name, compile_now),
            daemon=True,
        ).start()

    def _export_worker(self, target: str, out_dir: str, app_name: str, compile_now: bool):
        try:
            res = package_swift_project(
                target, output_dir=out_dir, app_name=app_name,
                compile_native=compile_now, verify_syntax=True,
            )
            self.last_result = res
            self.built_package_dir = res["package_dir"]
            self.built_exe_path = res.get("executable_path")

            def _ui_done():
                self.log("=" * 56)
                self.log(f"[SwiftPM 6.0 Paketi Oluşturuldu] {res['package_dir']}")
                self.log(f"Mod: {res['engine_mode'].upper()} | Apple Çerçeve: {res['apple_framework']} | C-Bridge: {res['c_bridge_included']}")
                self.log(f"SART Davranış Sayısı: {res['compiled_sart_count']}")
                self.log(f"Swift 6 Sözdizimi Kontrolü (swiftc -parse): {'PASS' if res['syntax_valid'] else 'N/A'} ({res['parsed_files']} dosya)")
                if res.get("syntax_errors"):
                    self.log(res["syntax_errors"])
                if compile_now:
                    self.log(f"swift build Sonucu: {'BASARILI' if res['compiled'] else 'BASARISIZ'}")
                    if res.get("build_stderr"):
                        self.log(res["build_stderr"])
                self.btn_generate.config(state=tk.NORMAL, text="🕊 SwiftPM Paketi Oluştur")
                self.btn_compile.config(state=tk.NORMAL)
                self.btn_test.config(state=tk.NORMAL)
                self.btn_open.config(state=tk.NORMAL)
                if self.built_exe_path:
                    self.btn_run.config(state=tk.NORMAL)

            self.win.after(0, _ui_done)
        except Exception as exc:
            self.win.after(0, lambda: (
                self.log(f"[HATA] {exc}"),
                self.btn_generate.config(state=tk.NORMAL, text="🕊 SwiftPM Paketi Oluştur"),
            ))

    def start_compile(self):
        if not self.built_package_dir:
            return
        self.btn_compile.config(state=tk.DISABLED)
        threading.Thread(target=self._compile_worker, daemon=True).start()

    def _compile_worker(self):
        exe_target = self.last_result.get("exe_target") if self.last_result else None
        res = build_swift_package(self.built_package_dir, exe_target=exe_target)
        def _done():
            self.log(f"[swift build] rc={res.get('returncode')} | ok={res.get('success')}")
            if res.get("stdout"):
                self.log(res["stdout"])
            if res.get("stderr"):
                self.log(res["stderr"])
            if res.get("executable_path"):
                self.built_exe_path = res["executable_path"]
                self.log(f"Binary: {self.built_exe_path}")
                self.btn_run.config(state=tk.NORMAL)
            self.btn_compile.config(state=tk.NORMAL)
        self.win.after(0, _done)

    def start_tests(self):
        if not self.built_package_dir:
            return
        self.btn_test.config(state=tk.DISABLED)
        threading.Thread(target=self._test_worker, daemon=True).start()

    def _test_worker(self):
        res = test_swift_package(self.built_package_dir)
        def _done():
            self.log(f"[swift test] ok={res.get('success')}")
            if res.get("stdout"):
                self.log(res["stdout"])
            if res.get("stderr"):
                self.log(res["stderr"])
            self.btn_test.config(state=tk.NORMAL)
        self.win.after(0, _done)

    def run_built_binary(self):
        if not self.built_exe_path or not os.path.isfile(self.built_exe_path):
            messagebox.showwarning("Uyarı", "Henüz derlenmiş Swift çalıştırılabilir dosyası yok.", parent=self.win)
            return
        res = run_swift_executable(self.built_exe_path, ["--json"])
        self.log("[Swift Çalıştırıldı]")
        if res.get("stdout"):
            self.log(res["stdout"])
        if res.get("stderr"):
            self.log(res["stderr"])

    def open_package_folder(self):
        if self.built_package_dir and os.path.isdir(self.built_package_dir):
            open_path_cross_platform(self.built_package_dir)


def launch_swift_builder(prefill_script_path: Optional[str] = None, prefill_name: Optional[str] = None):
    root = tk.Tk()
    SuraScriptSwiftBuilder(
        root,
        prefill_script_path=prefill_script_path or "",
        prefill_name=prefill_name or "SuraSwiftGame",
    )
    root.mainloop()
