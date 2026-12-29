"""
SuraScript Project Management System (Proje Yönetim Sistemi).
Organizes projects in isolated directories to prevent mixing assets and scripts.
Provides 2D & 3D (SuraGL) project creation wizards, templates, project cloning,
passcode-based DRM security, deletion, and direct integration with SuraScript Studio,
standalone EXE packaging, and instant project launching.
"""

import os
import sys
import json
import shutil
import time
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import List, Dict, Optional, Callable

from surascript.engine.security import ProjectSecurity
from surascript.editor.assets_loader import apply_window_icon, get_logo_photo_image
from surascript.editor.project_analytics import (
    analyze_project_effort, get_all_projects_effort, show_project_effort_dialog
)


class ProjectManager:
    """Project hub for managing, creating, and opening SuraScript 2D & 3D game projects."""

    def __init__(self, root: tk.Tk, on_open_project: Optional[Callable[[str, Dict], None]] = None):
        self.root = root
        apply_window_icon(self.root)
        self.on_open_project = on_open_project
        self.root.title("SuraScript Proje Yöneticisi 2027.01 (Project Hub) - 2D & 3D SuraGL")
        self.root.geometry("980x640")
        self.root.minsize(840, 500)

        # Base projects root directory
        current_dir = os.path.dirname(os.path.abspath(__file__))
        self.projects_dir = os.path.abspath(os.path.join(current_dir, "..", "..", "projects"))
        os.makedirs(self.projects_dir, exist_ok=True)

        self.projects_list: List[Dict] = []
        self.selected_project: Optional[Dict] = None

        self._init_theme()
        self._create_widgets()
        self.refresh_projects()

    def _init_theme(self):
        from surascript.editor.apple_theme import (
            get_tahoe_palette,
            configure_apple_ttk_styles,
        )
        pal = get_tahoe_palette()
        self.pal = pal
        configure_apple_ttk_styles(self.root)
        self.bg_main = pal["bg_primary"]
        self.bg_sidebar = pal["bg_sidebar"]
        self.bg_toolbar = pal["bg_topbar"]
        self.fg_text = pal["text_primary"]
        self.accent_blue = pal["accent_secondary"]
        self.accent_green = pal["success_fg"]
        self.accent_purple = pal["accent_lavender"]
        self.accent_teal = pal["teal"]
        self.root.configure(bg=self.bg_main)

    def _create_widgets(self):
        from surascript.editor.apple_theme import TahoeTrafficLights, make_apple_button, SuraStatusBar
        p = self.pal

        # 1. Frosted Top Bar (Sura Script UI.zip)
        top_bar = tk.Frame(
            self.root, bg=self.bg_toolbar, height=50,
            highlightthickness=1, highlightbackground=p["border"], padx=10,
        )
        top_bar.pack(side=tk.TOP, fill=tk.X)
        top_bar.pack_propagate(False)

        TahoeTrafficLights(top_bar, bg=self.bg_toolbar).pack(side=tk.LEFT, padx=(2, 10))

        self._logo_photo = get_logo_photo_image(size=(28, 28))
        if self._logo_photo:
            tk.Label(top_bar, image=self._logo_photo, bg=self.bg_toolbar, bd=0).pack(side=tk.LEFT, padx=(0, 6))

        tk.Label(
            top_bar, text="Sura Script  •  Proje Yöneticisi",
            bg=self.bg_toolbar, fg=self.fg_text, font=("Segoe UI", 11, "bold")
        ).pack(side=tk.LEFT, padx=4)

        make_apple_button(
            top_bar, "＋ Yeni Proje", self.open_new_project_dialog,
            accent=self.accent_blue, fg="white", size=9, padx=12, pady=4, pal=p
        ).pack(side=tk.RIGHT, padx=(6, 4), pady=8)

        make_apple_button(
            top_bar, "🔄 Yenile", self.refresh_projects,
            accent=p["glass_surface"], fg=self.fg_text, size=8, bold=False, padx=8, pady=4, pal=p
        ).pack(side=tk.RIGHT, padx=3, pady=8)

        make_apple_button(
            top_bar, "⚙ Ayarlar", self.open_settings,
            accent=p["glass_surface"], fg=self.fg_text, size=8, padx=9, pady=4, pal=p
        ).pack(side=tk.RIGHT, padx=3, pady=8)

        make_apple_button(
            top_bar, "📊 Emek", self.open_effort_dialog,
            accent=p["glass_surface"], fg=p["warning"], size=8, padx=9, pady=4, pal=p
        ).pack(side=tk.RIGHT, padx=3, pady=8)

        make_apple_button(
            top_bar, "🔖 2027.01", self.open_version_dialog,
            accent=p["glass_surface"], fg=self.accent_blue, size=8, padx=8, pady=4, pal=p
        ).pack(side=tk.RIGHT, padx=3, pady=8)

        make_apple_button(
            top_bar, "ℹ Hakkında", self.open_about_dialog,
            accent=p["glass_surface"], fg=p["text_secondary"], size=8, bold=False, padx=8, pady=4, pal=p
        ).pack(side=tk.RIGHT, padx=3, pady=8)

        # Bottom global status strip
        self._sura_status_bar = SuraStatusBar(self.root, runtime_info="Sura Workspace • Project Hub", pal=p)
        self._sura_status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        # 2. Main Content (Left: Project List | Right: Project Details & Actions)
        content = tk.Frame(self.root, bg=self.bg_main)
        content.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)
        from surascript.editor.apple_theme import attach_floating_syntax_backdrop
        self._pm_syntax_anim = attach_floating_syntax_backdrop(content, pal=p, count=10)

        # Left List Area
        left_frame = tk.Frame(
            content, bg=p["bg_secondary"], highlightthickness=1, highlightbackground=p["border"]
        )
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        tk.Label(
            left_frame, text="KAYITLI PROJELER & EMEK SIRALAMASI", bg=self.bg_toolbar, fg=p["text_secondary"],
            font=("Segoe UI", 8, "bold"), anchor="w", padx=12, pady=7
        ).pack(side=tk.TOP, fill=tk.X)

        # Treeview list of projects with Effort and Time columns
        columns = ("title", "engine", "effort", "time", "security", "version", "modified")
        self.tree = ttk.Treeview(left_frame, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("title", text="Proje Adı")
        self.tree.heading("engine", text="Motor (2D/3D)")
        self.tree.heading("effort", text="Emek / Sıra")
        self.tree.heading("time", text="Çalışma Süresi")
        self.tree.heading("security", text="Güvenlik")
        self.tree.heading("version", text="Sürüm")
        self.tree.heading("modified", text="Son Değiştirilme")

        self.tree.column("title", width=150)
        self.tree.column("engine", width=95)
        self.tree.column("effort", width=130)
        self.tree.column("time", width=110)
        self.tree.column("security", width=75)
        self.tree.column("version", width=50)
        self.tree.column("modified", width=105)

        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.bind("<Double-1>", lambda e: self.open_selected_in_studio())

        # Right Details Area
        self.right_frame = tk.Frame(
            content, bg=p["bg_inspector"], width=340,
            highlightthickness=1, highlightbackground=p["border"]
        )
        self.right_frame.pack(side=tk.RIGHT, fill=tk.Y)
        self.right_frame.pack_propagate(False)

        tk.Label(
            self.right_frame, text="PROJE DETAYLARI", bg=self.bg_toolbar, fg=p["text_secondary"],
            font=("Segoe UI", 8, "bold"), anchor="w", padx=12, pady=7
        ).pack(side=tk.TOP, fill=tk.X)

        # Engine & Security Badge Container
        badge_frame = tk.Frame(self.right_frame, bg=p["bg_inspector"])
        badge_frame.pack(fill=tk.X, padx=12, pady=(8, 2))

        self.lbl_det_badge = tk.Label(
            badge_frame, text="", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 8, "bold"), padx=6, pady=2
        )
        self.lbl_det_badge.pack(side=tk.LEFT)

        self.lbl_det_sec_badge = tk.Label(
            badge_frame, text="", bg=p["glass_surface"], fg=p["text_primary"],
            font=("Segoe UI", 8, "bold"), padx=6, pady=2
        )
        self.lbl_det_sec_badge.pack(side=tk.LEFT, padx=6)

        self.lbl_det_title = tk.Label(
            self.right_frame, text="Bir proje seçin", bg=p["bg_inspector"],
            fg=self.fg_text, font=("Segoe UI", 12, "bold"), wraplength=310, justify="left"
        )
        self.lbl_det_title.pack(anchor="w", padx=12, pady=(6, 4))

        self.lbl_det_desc = tk.Label(
            self.right_frame, text="", bg=p["bg_inspector"],
            fg=p["text_secondary"], font=("Segoe UI", 9), wraplength=310, justify="left"
        )
        self.lbl_det_desc.pack(anchor="w", padx=12, pady=(0, 6))

        self.lbl_det_info = tk.Label(
            self.right_frame, text="", bg=p["bg_inspector"],
            fg=p["text_muted"], font=("Consolas", 8), wraplength=310, justify="left"
        )
        self.lbl_det_info.pack(anchor="w", padx=12, pady=(0, 6))

        # Effort & Activity Card in Right Panel
        self.card_effort = tk.Frame(
            self.right_frame, bg=p["glass_surface"],
            highlightthickness=1, highlightbackground=p["border"], padx=10, pady=8
        )
        self.card_effort.pack(fill=tk.X, padx=12, pady=(0, 10))

        tk.Label(
            self.card_effort, text="📊 EMEK & ÇALIŞMA EFORU",
            font=("Segoe UI", 8, "bold"), fg=p["warning"], bg=p["glass_surface"]
        ).pack(anchor="w")

        self.lbl_effort_rank = tk.Label(
            self.card_effort, text="", font=("Segoe UI", 9, "bold"),
            fg=self.fg_text, bg=p["glass_surface"]
        )
        self.lbl_effort_rank.pack(anchor="w", pady=(2, 1))

        self.lbl_effort_time = tk.Label(
            self.card_effort, text="", font=("Segoe UI", 8),
            fg=self.accent_blue, bg=p["glass_surface"]
        )
        self.lbl_effort_time.pack(anchor="w")

        self.lbl_effort_details = tk.Label(
            self.card_effort, text="", font=("Segoe UI", 8),
            fg=p["text_secondary"], bg=p["glass_surface"], justify="left"
        )
        self.lbl_effort_details.pack(anchor="w", pady=(2, 0))

        # Big PLAY BUTTON (Projeyi Başlat / Oyna)
        self.btn_play = tk.Button(
            self.right_frame, text="▶ Projeyi Başlat / Oyna", bg=p["success"], fg="white",
            font=("Segoe UI", 10, "bold"), relief=tk.FLAT, pady=6,
            activebackground=p["success_fg"], activeforeground="white",
            state=tk.DISABLED, command=self.play_selected_project
        )
        self.btn_play.pack(fill=tk.X, padx=12, pady=(0, 6))

        # Project Action Buttons
        self.btn_open_studio = tk.Button(
            self.right_frame, text="💻 Stüdyoda Aç", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, pady=5,
            state=tk.DISABLED, command=self.open_selected_in_studio
        )
        self.btn_open_studio.pack(fill=tk.X, padx=12, pady=3)

        self.btn_file_studio = tk.Button(
            self.right_frame, text="🗂 Sura File Studio (.sproj)", bg=p["glass_surface"], fg=p["teal"],
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, pady=5,
            state=tk.DISABLED, command=self.open_selected_in_file_studio
        )
        self.btn_file_studio.pack(fill=tk.X, padx=12, pady=3)

        self.btn_export_exe = tk.Button(
            self.right_frame, text="📦 EXE Olarak Dışa Aktar", bg=p["glass_surface"], fg=self.fg_text,
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, pady=5,
            state=tk.DISABLED, command=self.export_selected_to_exe
        )
        self.btn_export_exe.pack(fill=tk.X, padx=12, pady=3)

        self.btn_export_apk = tk.Button(
            self.right_frame, text="📱 Mobil APK Olarak Aktar", bg=p["glass_surface"], fg=p["success_fg"],
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, pady=5,
            state=tk.DISABLED, command=self.export_selected_to_apk
        )
        self.btn_export_apk.pack(fill=tk.X, padx=12, pady=3)

        self.btn_export_swift = tk.Button(
            self.right_frame, text="🕊 Swift 6.x / Apple Paketle", bg=p["glass_surface"], fg=p["accent_secondary"],
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, pady=5,
            state=tk.DISABLED, command=self.export_selected_to_swift
        )
        self.btn_export_swift.pack(fill=tk.X, padx=12, pady=3)

        self.btn_show_folder = tk.Button(
            self.right_frame, text="📁 Klasörde Göster", bg=p["bg_input"], fg=self.fg_text,
            font=("Segoe UI", 8), relief=tk.FLAT, pady=4,
            state=tk.DISABLED, command=self.open_selected_folder
        )
        self.btn_show_folder.pack(fill=tk.X, padx=12, pady=3)

        self.btn_clone = tk.Button(
            self.right_frame, text="📋 Projeyi Klonla / Çoğalt", bg=p["bg_input"], fg=self.fg_text,
            font=("Segoe UI", 8), relief=tk.FLAT, pady=4,
            state=tk.DISABLED, command=self.clone_selected_project
        )
        self.btn_clone.pack(fill=tk.X, padx=12, pady=3)

        self.btn_heal = tk.Button(
            self.right_frame, text="🛠 Projeyi Onar (Bug Engine)", bg=p["glass_surface"], fg=self.accent_blue,
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, pady=5,
            state=tk.DISABLED, command=self.heal_selected_project
        )
        self.btn_heal.pack(fill=tk.X, padx=12, pady=4)

        self.btn_delete = tk.Button(
            self.right_frame, text="❌ Projeyi Sil", bg=p["error"], fg="white",
            font=("Segoe UI", 8, "bold"), relief=tk.FLAT, pady=4,
            state=tk.DISABLED, command=self.delete_selected_project
        )
        self.btn_delete.pack(fill=tk.X, padx=12, pady=(10, 4))

    def refresh_projects(self):
        self.tree.delete(*self.tree.get_children())
        self.projects_list.clear()

        if not os.path.exists(self.projects_dir):
            return

        # Fetch projects ranked by effort and time spent
        ranked = get_all_projects_effort(self.projects_dir)
        for p in ranked:
            is_protected = bool(p.get("passcode_hash"))
            p["is_protected"] = is_protected
            p["name"] = p.get("name") or p.get("folder") or "SuraScriptGame"
            p["security_display"] = "🔒 Korumalı" if is_protected else "🔓 Açık"
            p["modified"] = p.get("last_worked_at", "")
            p["description"] = p.get("description", f"{p['title']} projesi.")
            p["main_script"] = p.get("main_script", "main.ss")
            p["author"] = p.get("author", "Supra")
            p["version"] = p.get("version", "1.0.0")

            self.projects_list.append(p)
            self.tree.insert("", tk.END, iid=p["folder"], values=(
                p["title"],
                p["engine_display"],
                f"{p['rank_badge']} ({p['effort_score']}p)",
                p["time_spent_formatted"],
                p["security_display"],
                p["version"],
                p["modified"]
            ))

        self.selected_project = None
        self._update_details_panel()

    def _on_tree_select(self, event=None):
        selected_ids = self.tree.selection()
        if not selected_ids:
            self.selected_project = None
        else:
            folder = selected_ids[0]
            for p in self.projects_list:
                if p["folder"] == folder:
                    self.selected_project = p
                    break
        self._update_details_panel()

    def _update_details_panel(self):
        if not self.selected_project:
            self.lbl_det_badge.pack_forget()
            self.lbl_det_sec_badge.pack_forget()
            self.lbl_det_title.config(text="Bir proje seçin")
            self.lbl_det_desc.config(text="2D veya 3D SuraGL projesi oluşturabilir veya kayıtlı projeleri başlatabilirsiniz.")
            self.lbl_det_info.config(text="")
            self.card_effort.pack_forget()
            self.btn_play.config(state=tk.DISABLED)
            self.btn_open_studio.config(state=tk.DISABLED)
            self.btn_file_studio.config(state=tk.DISABLED)
            self.btn_export_exe.config(state=tk.DISABLED)
            self.btn_export_apk.config(state=tk.DISABLED)
            self.btn_export_swift.config(state=tk.DISABLED)
            self.btn_show_folder.config(state=tk.DISABLED)
            self.btn_clone.config(state=tk.DISABLED)
            self.btn_heal.config(state=tk.DISABLED)
            self.btn_delete.config(state=tk.DISABLED)
        else:
            p = self.selected_project
            # Update badges
            if p["engine_type"] == "3d":
                self.lbl_det_badge.config(text="✨ 3D SuraGL Hibrit", bg="#00838f")
            else:
                self.lbl_det_badge.config(text="🎮 2D ANSI Motoru", bg="#0e639c")
            self.lbl_det_badge.pack(side=tk.LEFT)

            if p["is_protected"]:
                self.lbl_det_sec_badge.config(text="🔒 Passcode DRM", bg="#d9534f")
            else:
                self.lbl_det_sec_badge.config(text="🔓 Açık Proje", bg="#28a745")
            self.lbl_det_sec_badge.pack(side=tk.LEFT, padx=6)

            self.lbl_det_title.config(text=p["title"])
            self.lbl_det_desc.config(text=p["description"])
            info_text = (
                f"Dizin: {p['folder']}\n"
                f"Motor Türü: {p['engine_display']}\n"
                f"Güvenlik: {p['security_display']}\n"
                f"Yapımcı: {p['author']}\n"
                f"Sürüm: {p['version']}\n"
                f"Ana Script: {p['main_script']}\n"
                f"Son Güncelleme: {p['modified']}"
            )
            self.lbl_det_info.config(text=info_text)

            # Update and display Effort card
            self.card_effort.pack(fill=tk.X, padx=12, pady=(0, 10))
            self.lbl_effort_rank.config(
                text=f"{p.get('rank_badge', 'Proje')}  (%{p.get('effort_percentage', 0)} Emek Payı)",
                fg=p.get("badge_color", "#ffaa00")
            )
            self.lbl_effort_time.config(
                text=f"⏳ Toplam Çalışma: {p.get('time_spent_formatted', 'Bilinmiyor')}"
            )
            self.lbl_effort_details.config(
                text=f"📝 {p.get('lines_of_code', 0)} satır kod ({p.get('commands_count', 0)} komut)\n"
                     f"📦 {p.get('total_assets', 0)} varlık ({p.get('model_count', 0)} model, {p.get('texture_count', 0)} doku, {p.get('audio_count', 0)} ses)\n"
                     f"🚀 {p.get('runs_count', 0)} test çalıştırması / {p.get('edit_count', 0)} düzenleme"
            )

            self.btn_play.config(state=tk.NORMAL)
            self.btn_open_studio.config(state=tk.NORMAL)
            self.btn_file_studio.config(state=tk.NORMAL)
            self.btn_export_exe.config(state=tk.NORMAL)
            self.btn_export_apk.config(state=tk.NORMAL)
            self.btn_export_swift.config(state=tk.NORMAL)
            self.btn_show_folder.config(state=tk.NORMAL)
            self.btn_clone.config(state=tk.NORMAL)
            self.btn_heal.config(state=tk.NORMAL)
            self.btn_delete.config(state=tk.NORMAL)

    def _verify_passcode_if_needed(self) -> bool:
        """Prompt user for passcode if project is DRM protected."""
        if not self.selected_project or not self.selected_project["is_protected"]:
            return True

        passcode = simpledialog.askstring(
            "Proje Güvenliği (DRM)",
            f"'{self.selected_project['title']}' projesi parola korumalıdır.\nLütfen Proje Parolasını (Passcode) girin:",
            show="*", parent=self.root
        )
        if not passcode:
            return False

        if not ProjectSecurity.verify_passcode(passcode, self.selected_project["passcode_hash"]):
            messagebox.showerror("Hata", "Girdiğiniz Passcode (Parola) hatalı! Erişim reddedildi.")
            return False

        return True

    def open_version_dialog(self):
        """Opens the SuraScript Version Selector dialog."""
        from surascript.editor.about_dialog import show_version_dialog
        show_version_dialog(self.root)

    def open_about_dialog(self):
        """Opens the SuraScript About & Credits dialog."""
        from surascript.editor.about_dialog import show_about_dialog
        show_about_dialog(self.root)

    def open_settings(self, initial_tab: int = 0):
        """Opens the SuraScript Settings & Preferences Dialog."""
        from surascript.editor.settings_dialog import show_settings_dialog
        show_settings_dialog(self.root, initial_tab=initial_tab)

    def open_effort_dialog(self):
        """Opens the Project Effort Leaderboard dialog."""
        show_project_effort_dialog(self.root, self.projects_dir, on_open_project=self.on_open_project)

    def _ensure_project_ecosystem_gate(self, project_dir: str) -> bool:
        """Refuse to open, play, or export any project missing any of the 8 Sura Ecosystem formats."""
        from surascript.engine.file_registry import verify_project_ecosystem_integrity
        res = verify_project_ecosystem_integrity(project_dir, raise_on_error=False)
        if not res["valid"]:
            messagebox.showerror(
                "Sura Ekosistem Bütünlük Hatası",
                f"Proje doğrulanamadı ve çalıştırılamaz!\n\n{res['error_message']}",
                parent=self.root,
            )
            return False
        return True

    def play_selected_project(self):
        """Launches the selected project directly in 2D or 3D engine."""
        if not self.selected_project:
            return

        if not self._verify_passcode_if_needed():
            return

        if not self._ensure_project_ecosystem_gate(self.selected_project["path"]):
            return

        main_script_path = os.path.join(self.selected_project["path"], self.selected_project["main_script"])
        if not os.path.exists(main_script_path):
            messagebox.showerror("Hata", f"Ana script dosyası bulunamadı:\n{main_script_path}")
            return

        python_exe = sys.executable
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        main_py = os.path.join(repo_root, "surascript", "main.py")
        env = dict(os.environ)
        env["PYTHONPATH"] = repo_root + (os.pathsep + env["PYTHONPATH"] if "PYTHONPATH" in env else "")

        # Launch depending on engine type
        def _launch_game():
            if self.selected_project["engine_type"] == "3d":
                cmd = [python_exe, main_py, "play", main_script_path]
                try:
                    subprocess.Popen(cmd, cwd=repo_root, env=env)
                except Exception as e:
                    messagebox.showerror("Başlatma Hatası", f"3D Proje başlatılamadı:\n{e}")
            else:
                try:
                    if sys.platform == "win32":
                        subprocess.Popen([python_exe, main_py, "play", main_script_path],
                                         creationflags=subprocess.CREATE_NEW_CONSOLE,
                                         cwd=repo_root, env=env)
                    else:
                        subprocess.Popen([python_exe, main_py, "play", main_script_path], cwd=repo_root, env=env)
                except Exception as e:
                    messagebox.showerror("Başlatma Hatası", f"2D Proje başlatılamadı:\n{e}")

        from surascript.editor.splash_screen import SuraScriptSplashScreen
        SuraScriptSplashScreen(
            parent=self.root,
            title_text=f"Proje Başlatılıyor: {self.selected_project['title']}",
            status_text=f"SuraScript {self.selected_project.get('engine_display', '2D/3D')} motoru yükleniyor...",
            duration_ms=1300,
            on_complete=_launch_game
        )

    def open_selected_in_file_studio(self):
        if not self.selected_project:
            return
        if not self._verify_passcode_if_needed():
            return
        proj_dir = self.selected_project["path"]
        from surascript.engine.file_registry import verify_project_ecosystem_integrity
        from surascript.editor.file_studio import launch_file_studio

        integrity = verify_project_ecosystem_integrity(proj_dir, raise_on_error=False)
        sproj_candidates = [fn for fn in os.listdir(proj_dir) if fn.lower().endswith(".sproj")]
        initial = os.path.join(proj_dir, sproj_candidates[0]) if sproj_candidates else None
        studio = launch_file_studio(initial_path=initial, master=self.root)
        studio.scan_directory(proj_dir)
        if not integrity["valid"]:
            messagebox.showwarning("Eksik Sura Formatları", integrity["error_message"], parent=studio.root)
        return studio

    def open_selected_in_studio(self):
        if not self.selected_project:
            return

        if not self._verify_passcode_if_needed():
            return

        if not self._ensure_project_ecosystem_gate(self.selected_project["path"]):
            return

        main_script_path = os.path.join(self.selected_project["path"], self.selected_project["main_script"])
        if not os.path.exists(main_script_path):
            messagebox.showerror("Hata", f"Ana script dosyası bulunamadı:\n{main_script_path}")
            return

        def _launch_studio():
            if self.on_open_project:
                self.on_open_project(main_script_path, self.selected_project)
            else:
                from surascript.editor.code_editor import SuraScriptCodeEditor
                win = tk.Toplevel(self.root)
                editor = SuraScriptCodeEditor(win)
                editor.load_project_file(main_script_path, self.selected_project)
                editor.lbl_status.config(text=f"Proje Yüklendi: {self.selected_project['title']} ({self.selected_project['engine_display']})")

        from surascript.editor.splash_screen import SuraScriptSplashScreen
        SuraScriptSplashScreen(
            parent=self.root,
            title_text=f"Proje Açılıyor: {self.selected_project['title']}",
            status_text="SuraScript 2D & 3D Stüdyosu hazırlanıyor...",
            duration_ms=1500,
            on_complete=_launch_studio
        )

    def export_selected_to_exe(self):
        if not self.selected_project:
            return

        if not self._verify_passcode_if_needed():
            return

        if not self._ensure_project_ecosystem_gate(self.selected_project["path"]):
            return

        proj_name = self.selected_project.get("title") or self.selected_project.get("name") or self.selected_project.get("folder") or "SuraScriptGame"
        main_script_path = os.path.join(self.selected_project["path"], self.selected_project.get("main_script", "main.ss"))
        if not os.path.exists(main_script_path):
            main_script_path = self.selected_project["path"]
        from surascript.editor.exe_builder import SuraScriptExeBuilder
        win = tk.Toplevel(self.root)
        builder = SuraScriptExeBuilder(
            win,
            prefill_script_path=main_script_path,
            prefill_name=proj_name
        )
        builder.var_description.set(self.selected_project.get("description", ""))
        builder.var_version.set(self.selected_project.get("version", "1.0.0"))
        builder.var_company.set(self.selected_project.get("author", "Supra"))

    def export_selected_to_apk(self):
        if not self.selected_project:
            return

        if not self._verify_passcode_if_needed():
            return

        if not self._ensure_project_ecosystem_gate(self.selected_project["path"]):
            return

        proj_name = self.selected_project.get("title") or self.selected_project.get("name") or self.selected_project.get("folder") or "SuraScriptGame"
        from surascript.editor.apk_builder import SuraScriptApkBuilder
        win = tk.Toplevel(self.root)
        builder = SuraScriptApkBuilder(
            win,
            prefill_script_path=self.selected_project["path"],
            prefill_name=proj_name
        )
        builder.var_version_name.set(self.selected_project.get("version", "1.0.0"))

    def export_selected_to_swift(self):
        if not self.selected_project:
            return
        if not self._verify_passcode_if_needed():
            return
        if not self._ensure_project_ecosystem_gate(self.selected_project["path"]):
            return

        proj_name = self.selected_project.get("title") or self.selected_project.get("name") or self.selected_project.get("folder") or "SuraSwiftGame"
        from surascript.editor.swift_builder import SuraScriptSwiftBuilder
        win = tk.Toplevel(self.root)
        return SuraScriptSwiftBuilder(
            win,
            prefill_script_path=self.selected_project["path"],
            prefill_name=proj_name,
        )

    def open_selected_folder(self):
        if self.selected_project and os.path.exists(self.selected_project["path"]):
            os.startfile(self.selected_project["path"])

    def clone_selected_project(self):
        if not self.selected_project:
            return

        if not self._verify_passcode_if_needed():
            return

        orig_folder = self.selected_project["path"]
        base_name = self.selected_project.get("name") or self.selected_project.get("folder") or "proje"
        new_folder_name = f"{base_name}_kopya"
        new_folder_path = os.path.join(self.projects_dir, new_folder_name)

        counter = 1
        while os.path.exists(new_folder_path):
            new_folder_name = f"{base_name}_kopya{counter}"
            new_folder_path = os.path.join(self.projects_dir, new_folder_name)
            counter += 1

        shutil.copytree(orig_folder, new_folder_path)

        pj_path = os.path.join(new_folder_path, "project.json")
        try:
            with open(pj_path, "r", encoding="utf-8") as f:
                d = json.load(f)
            d["name"] = new_folder_name
            d["title"] = f"{d.get('title', 'Oyun')} (Kopya)"
            with open(pj_path, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=2, ensure_ascii=False)
        except Exception:
            d = {}

        from surascript.engine.file_registry import provision_project_ecosystem_files
        provision_project_ecosystem_files(
            new_folder_path,
            name=d.get("title", new_folder_name),
            engine_mode=d.get("engine_type", "3d"),
            exclusive=True,
            seal_scripts=True,
        )

        self.refresh_projects()
        messagebox.showinfo("Başarılı", f"Proje kopyalandı:\n{new_folder_name}")

    def heal_selected_project(self):
        """Run deterministic algorithmic BugEngine on selected project."""
        if not self.selected_project:
            return
        if not self._verify_passcode_if_needed():
            return

        from surascript.engine.bug_engine import bug_engine
        proj_dir = self.selected_project["path"]

        # 1. Heal config and assets
        config_repairs = bug_engine.heal_project_assets_and_config(proj_dir)

        # 2. Heal all .ss files in project
        script_repairs = []
        for root, _, files in os.walk(proj_dir):
            for file in files:
                if file.endswith(".ss"):
                    fp = os.path.join(root, file)
                    res = bug_engine.heal_file(fp, backup=True)
                    if res["fixes_applied"] > 0:
                        script_repairs.append(f"{file}: {res['fixes_applied']} düzeltme")

        total = len(config_repairs) + len(script_repairs)
        if total > 0:
            details_msg = "\n".join(config_repairs + script_repairs)
            messagebox.showinfo(
                "Bug Engine Onarımı Tamamlandı",
                f"Proje başarıyla onarıldı!\nToplam Düzeltilen Öğe: {total}\n\nDetaylar:\n{details_msg}"
            )
        else:
            messagebox.showinfo(
                "Bug Engine",
                "Proje ve betikler tamamen sağlıklı! Herhangi bir yazım hatası veya eksik varlık bulunamadı."
            )
        self.refresh_projects()

    def delete_selected_project(self):
        if not self.selected_project:
            return

        if not self._verify_passcode_if_needed():
            return

        p = self.selected_project
        if messagebox.askyesno("Projeyi Sil", f"'{p['title']}' projesini ve tüm dosyalarını kalıcı olarak silmek istediğinize emin misiniz?"):
            shutil.rmtree(p["path"], ignore_errors=True)
            self.refresh_projects()

    def open_new_project_dialog(self):
        """Wizard for creating a new isolated 2D or 3D SuraGL game project."""
        dlg = tk.Toplevel(self.root)
        dlg.title("Yeni Proje Oluştur (2D / 3D SuraGL)")
        dlg.geometry("560x570")
        dlg.resizable(False, False)
        dlg.configure(bg=self.bg_main)

        p_pal = self.pal
        tk.Label(
            dlg, text="Yeni SuraScript Proje Sihirbazı",
            bg=self.bg_main, fg=self.accent_blue, font=("Segoe UI", 12, "bold")
        ).pack(pady=10)

        form = tk.Frame(dlg, bg=self.bg_main)
        form.pack(fill=tk.BOTH, expand=True, padx=20)

        # 1. Engine Selection (2D vs 3D)
        tk.Label(form, text="Motor Türü Seçimi:", bg=self.bg_main, fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(2, 2))
        var_engine = tk.StringVar(value="2d")

        engine_frame = tk.Frame(form, bg=self.bg_main)
        engine_frame.pack(fill=tk.X, pady=(0, 6))

        rb_2d = tk.Radiobutton(
            engine_frame, text="🎮 Sura 2D Engine 2.0 (Pro GPU, Batch, Fizik, Işık & Parallax)", variable=var_engine, value="2d",
            bg=self.bg_main, fg=self.accent_blue, selectcolor=p_pal["bg_input"], activebackground=self.bg_main,
            font=("Segoe UI", 9, "bold")
        )
        rb_2d.pack(side=tk.LEFT, padx=(0, 14))

        rb_3d = tk.Radiobutton(
            engine_frame, text="✨ 3D + SuraGL Hibrit (PBR, Işık, OpenGL 3.3)", variable=var_engine, value="3d",
            bg=self.bg_main, fg=self.accent_green, selectcolor=p_pal["bg_input"], activebackground=self.bg_main,
            font=("Segoe UI", 9, "bold")
        )
        rb_3d.pack(side=tk.LEFT)

        # 2. Title
        tk.Label(form, text="Proje Adı (Görünen Başlık):", bg=self.bg_main, fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(4, 2))
        ent_title = tk.Entry(form, font=("Segoe UI", 10), bg=p_pal["bg_input"], fg=self.fg_text, insertbackground=self.fg_text)
        ent_title.insert(0, "Yeni Macera")
        ent_title.pack(fill=tk.X, pady=(0, 4))

        # 3. Folder Name (Slug)
        tk.Label(form, text="Klasör Adı (Türkçe harf/boşluk olmadan):", bg=self.bg_main, fg=self.fg_text, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 2))
        ent_slug = tk.Entry(form, font=("Consolas", 10), bg=p_pal["bg_input"], fg=self.fg_text, insertbackground=self.fg_text)
        ent_slug.insert(0, "yeni_macera")
        ent_slug.pack(fill=tk.X, pady=(0, 4))

        # 4. Author
        tk.Label(form, text="Yapımcı / Geliştirici:", bg=self.bg_main, fg=self.fg_text, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 2))
        ent_author = tk.Entry(form, font=("Segoe UI", 10), bg=p_pal["bg_input"], fg=self.fg_text, insertbackground=self.fg_text)
        ent_author.insert(0, "Geliştirici")
        ent_author.pack(fill=tk.X, pady=(0, 4))

        # 5. Passcode (Anti-Theft DRM Protection)
        tk.Label(form, text="🛡️ Proje Çalınma Koruması (Geliştirici Passcode / DRM):", bg=self.bg_main, fg=p_pal["warning"], font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(4, 2))
        ent_passcode = tk.Entry(form, font=("Segoe UI", 10), bg=p_pal["bg_input"], fg=self.fg_text, insertbackground=self.fg_text, show="*")
        ent_passcode.pack(fill=tk.X, pady=(0, 2))
        tk.Label(form, text="* Projenizin başkaları tarafından çalınmasını, kopyalanmasını veya decompile edilmesini engeller.", bg=self.bg_main, fg=p_pal["text_secondary"], font=("Segoe UI", 8, "italic")).pack(anchor="w", pady=(0, 6))

        # 6. Template Selection
        tk.Label(form, text="Proje Şablonu:", bg=self.bg_main, fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(6, 2))
        templates_2d = [
            "Kadim Zindan RPG (2D ANSI/Piksel, Düşmanlar, Eşyalar)",
            "Diyalog & Hikaye Macerası (2D Typewriter, Seçimler)",
            "Boş 2D Proje (Sıfırdan Başlangıç)"
        ]
        templates_3d = [
            "SuraGL 3D Zindan (PBR Materyaller, Dinamik Işık, SSAO & Bloom)",
            "Cyberpunk 3D Neon Odası (Volumetrik Sis, VHS Glitch, God Rays)",
            "3D Sonsuz Açık Dünya & Chunk (Dağlar ve Ağaçlar, Sınırsız Alan)",
            "Boş 3D SuraGL Projesi (Haritasız - Sadece 1 Skybox)"
        ]

        combo_template = ttk.Combobox(form, values=templates_2d, state="readonly", font=("Segoe UI", 9))
        combo_template.current(0)
        combo_template.pack(fill=tk.X, pady=(0, 10))

        def _on_engine_change(*args):
            mode = var_engine.get()
            if mode == "3d":
                combo_template.config(values=templates_3d)
                combo_template.current(0)
            else:
                combo_template.config(values=templates_2d)
                combo_template.current(0)

        var_engine.trace_add("write", _on_engine_change)

        def _create_and_finish():
            title = ent_title.get().strip() or "İsimsiz Proje"
            slug = ent_slug.get().strip() or "proje"
            slug = "".join(c for c in slug if c.isalnum() or c in ("_", "-")).lower()
            author = ent_author.get().strip() or "Anonim"
            engine_mode = var_engine.get()
            passcode = ent_passcode.get().strip()
            template_idx = combo_template.current()

            target_path = os.path.join(self.projects_dir, slug)
            if os.path.exists(target_path):
                messagebox.showerror("Hata", f"Bu ada sahip bir proje klasörü zaten mevcut:\n{slug}")
                return

            os.makedirs(target_path, exist_ok=True)
            os.makedirs(os.path.join(target_path, "assets"), exist_ok=True)
            if engine_mode == "3d":
                os.makedirs(os.path.join(target_path, "assets", "models"), exist_ok=True)
            else:
                os.makedirs(os.path.join(target_path, "assets", "sprites"), exist_ok=True)
            os.makedirs(os.path.join(target_path, "assets", "audio"), exist_ok=True)

            passcode_hash = ProjectSecurity.hash_passcode(passcode) if passcode else ""

            # Metadata
            meta = {
                "name": slug,
                "title": title,
                "author": author,
                "engine_type": engine_mode,
                "passcode_hash": passcode_hash,
                "version": "1.0.0",
                "surascript_version": "2027.01",
                "description": f"{title} - SuraScript {'3D SuraGL' if engine_mode == '3d' else '2D'} Oyunu",
                "main_script": "main.ss",
                "exclusive_lock": True,
                "allowed_program": "Sura Script",
                "created_at": time.strftime('%Y-%m-%d')
            }
            with open(os.path.join(target_path, "project.json"), "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)

            # Generate Modern Dot-Syntax Script
            script_path = os.path.join(target_path, "main.ss")
            if engine_mode == "3d":
                if template_idx == 0:
                    # 3D Dungeon PBR
                    code = f"""// SuraGL 3D PBR Zindan: {title}
.data.memory.secure/coin
.data.memory.secure/hp

.suragl.init/1280/720/{title}
.suragl.set.scene_mode/dungeon
.suragl.set.skybox/night
.suragl.set.camera/0.0/1.8/6.5/-4.0/-90.0
.suragl.add.light/kristal_merkez/0.0/1.8/0.0/0.15/0.85/1.0/5.0/14.0
.suragl.add.light/mesale_sol/-5.5/2.3/0.0/1.0/0.55/0.15/3.5/12.0
.suragl.add.light/mesale_sag/5.5/2.3/0.0/1.0/0.55/0.15/3.5/12.0
.suragl.set.lut/dungeon_amber
.suragl.set.post/1/1/1/1

.gameplay.set.hp/100
.gameplay.add.coin/50
.gameplay.log/"SuraGL 3D Zindan başlatıldı!"

.suragl.run.loop
"""
                elif template_idx == 1:
                    # Cyberpunk 3D Room
                    code = f"""// SuraGL 3D Cyberpunk: {title}
.data.memory.secure/coin
.data.memory.secure/hp

.suragl.init/1280/720/{title} - Cyberpunk
.suragl.set.scene_mode/cyberpunk
.suragl.set.skybox/cyberpunk
.suragl.set.camera/0.0/1.8/5.0/-6.0/-90.0
.suragl.add.light/neon_mavi/-4.0/2.5/-2.0/0.0/0.5/1.0/6.0/18.0
.suragl.add.light/neon_pembe/4.0/2.5/-2.0/1.0/0.1/0.8/6.0/18.0
.suragl.volumetric.fog/0.05,0.1,0.2/0.08/true
.suragl.set.lut/cyberpunk
.suragl.post.vhs_glitch/0.5/1.2/0.4
.suragl.set.post/1/1/1/0

.gameplay.set.hp/100
.gameplay.add.coin/1500
.gameplay.log/"SuraGL 3D Cyberpunk odası başlatıldı!"

.suragl.run.loop
"""
                elif template_idx == 2:
                    # 3D Infinite Chunk World with Mountains, Trees, Moving Leaves & Birds
                    audio_target = os.path.join(target_path, "assets", "audio", "birds_ambient.wav")
                    master_audio = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "audio", "birds_ambient.wav")
                    try:
                        if os.path.exists(master_audio):
                            shutil.copy2(master_audio, audio_target)
                        else:
                            from surascript.engine.audio_engine import generate_birds_ambient_wav
                            generate_birds_ambient_wav(audio_target)
                    except Exception:
                        pass

                    code = f"""// SuraGL 3D Sonsuz Açık Dünya & Chunk (Dağlar, Salınan Ağaçlar ve Kuş Sesleri): {title}
.data.memory.secure/player_hp
.data.memory.secure/coin

.suragl.init/1280/720/{title}
.suragl.set.scene_mode/infinite_world
.suragl.set.skybox/day
.suragl.set.camera/0.0/5.5/16.0/-8.0/-90.0

// Orman Kuş Sesleri Ambiyansı (Kesintisiz Döngü)
.audio.play.birds/true

// Sınırsız Açık Dünya Bloğu (Chunk) Oluştur (Kıvrımlı Nehir, Salınan Ağaçlar, Çiçekli Çayırlar)
.chunk.create/ana_dunya/meadow/0/64
.chunk.set.biome/ana_dunya/meadow
.chunk.generate.features/ana_dunya/true/true/true
// 64 blok çizim mesafesi ile GPU Frustum & Occlusion Culling
.chunk.optimize.fps/ana_dunya/64/aggressive

// Gerçekçi Güneş Işığı, Düzey Yumuşak Gölgeler (Penumbra Raymarched Shadows) ve Yaprak Işık Geçirgenliği
.suragl.add.light/gunes/15.0/35.0/10.0/1.0/0.95/0.85/4.5/80.0
.suragl.set.lut/natural
.suragl.set.post/1/1/1/0

.gameplay.set.hp/100
.gameplay.add.coin/25
.gameplay.log/"Sonsuz Dağlar, Rüzgarda Salınan Ağaçlar ve Kuş Sesleri Başlatıldı!"

.suragl.run.loop
"""
                else:
                    # Blank 3D (Completely Empty - Haritasız, Sadece 1 Skybox)
                    code = f"""// SuraGL 3D Boş Şablon (Haritasız - Sadece 1 Skybox): {title}
.suragl.init/1280/720/{title}
.suragl.set.scene_mode/blank
.suragl.set.skybox/day
.suragl.set.camera/0.0/2.0/0.0/0.0/-90.0

// Doğal Gökyüzü Atmosferi (Harita Yok, Zemin/Duvar Yok, Yalnızca 360 Derece Skybox)
.suragl.set.lut/natural
.suragl.set.post/1/0/0/0

.gameplay.set.hp/100
.gameplay.log/"3D Boş Sahne Başlatıldı. Harita Yok, Sadece Skybox."

.suragl.run.loop
"""
            else:
                # 2D Mode Templates
                if template_idx == 0:
                    # 2D Dungeon RPG
                    code = f"""// SuraScript 2D RPG: {title}
.data.memory.secure/coin
.data.memory.secure/hp

.gameplay.set.hp/100
.gameplay.set.max.hp/100
.gameplay.add.coin/25
.gameplay.add.item/iksir/Şifa İksiri/potion/2
.gameplay.log/"2D Macera başladı!"

.music.play.sfx/LEVEL_UP

.assets.register.sprite/duvar/"#"
.assets.load.map/zindan
"""
                elif template_idx == 1:
                    # 2D Story Adventure
                    code = f"""// SuraScript 2D Hikaye: {title}
.surascriptengine.clear.screen
.image.draw.text/10/4/"{title}"/bright_cyan
.ui.typewriter.text/10/7/"Karanlık bir gecede kadim yolculuk başladı..."/white/25
.ui.typewriter.text/10/9/"Uzaklardan gelen kurt ulumaları ormanı sardı."/bright_yellow/20
.music.play.sfx/COIN
"""
                else:
                    # Blank 2D
                    code = f"""// SuraScript 2D Boş Proje: {title}
.gameplay.set.hp/100
.gameplay.add.coin/0
.gameplay.log/"Yeni 2D oyun başlatıldı."
"""

            with open(script_path, "w", encoding="utf-8") as f:
                f.write(code)

            # Generate & exclusively seal ALL 8 Sura Ecosystem formats (.sproj/.sreplay/.sprof/.strace/.sdiag/.sbench/.sassert/.ssnap) + main.ss
            from surascript.engine.file_registry import provision_project_ecosystem_files
            provision_project_ecosystem_files(
                target_path,
                name=title,
                engine_mode=engine_mode,
                entry_script="main.ss",
                exclusive=True,
                seal_scripts=True,
                passcode=passcode,
            )

            dlg.destroy()

            def _on_create_splash_done():
                self.refresh_projects()
                if slug in self.tree.get_children():
                    self.tree.selection_set(slug)
                    self._on_tree_select()
                messagebox.showinfo(
                    "Başarılı",
                    f"'{title}' projesi ({'✨ 3D SuraGL' if engine_mode == '3d' else '🎮 2D'}) başarıyla oluşturuldu!\n"
                    f"{'🔒 Proje Passcode korumalı olarak kilitlendi.' if passcode else ''}\n"
                    "Artık '▶ Projeyi Başlat' veya '💻 Stüdyoda Aç' ile başlayabilirsiniz."
                )

            from surascript.editor.splash_screen import SuraScriptSplashScreen
            SuraScriptSplashScreen(
                parent=self.root,
                title_text=f"Yeni Proje Oluşturuluyor: {title}",
                status_text=f"SuraScript {'3D SuraGL' if engine_mode == '3d' else '2D'} varlıkları ve şablonları hazırlanıyor...",
                duration_ms=1600,
                on_complete=_on_create_splash_done
            )

        btn_finish = tk.Button(
            dlg, text="✓ Projeyi Oluştur", bg="#0e639c", fg="white",
            font=("Segoe UI", 10, "bold"), relief=tk.FLAT, pady=6, command=_create_and_finish
        )
        btn_finish.pack(side=tk.BOTTOM, fill=tk.X, padx=20, pady=12)


def launch_project_manager(on_open_project: Optional[Callable[[str, Dict], None]] = None):
    root = tk.Tk()
    app = ProjectManager(root, on_open_project=on_open_project)
    root.mainloop()


if __name__ == "__main__":
    launch_project_manager()
