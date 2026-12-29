"""
SuraScript Project Effort & Work Analytics Engine (Proje Emek ve Efor Analiz Sistemi).
Lead Architect & Creator: Supra
Tracks active work time, code lines, command counts, asset density, and test iterations
to determine and highlight which project has the most effort and dedication.
"""

import os
import json
import time
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import List, Dict, Optional, Callable, Any

from surascript.editor.assets_loader import apply_window_icon, get_logo_photo_image
from surascript.version import CURRENT_VERSION, CURRENT_RELEASE_NAME, AUTHOR


def format_work_time(seconds: int) -> str:
    """Converts total seconds into human-readable Turkish work duration string."""
    if seconds <= 0:
        return "Henüz Başlanmadı"
    
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours > 0:
        if minutes > 0:
            return f"{hours} saat {minutes} dk"
        return f"{hours} saat"
    elif minutes > 0:
        if secs > 0:
            return f"{minutes} dk {secs} sn"
        return f"{minutes} dk"
    else:
        return f"{secs} sn"


def analyze_project_effort(project_dir: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Examines all scripts, assets, and project configurations to calculate a comprehensive
    effort metric, work time, line counts, and activity score.
    """
    if not os.path.exists(project_dir):
        return {}

    folder_name = os.path.basename(project_dir)
    project_json_path = os.path.join(project_dir, "project.json")

    # Load project.json
    data: Dict[str, Any] = {}
    if metadata:
        data = dict(metadata)
    elif os.path.exists(project_json_path):
        try:
            with open(project_json_path, "r", encoding="utf-8", errors="replace") as f:
                data = json.load(f)
        except Exception:
            data = {}

    title = data.get("title", folder_name)
    engine_type = data.get("engine_type", "2d").lower()
    engine_display = "✨ 3D SuraGL" if engine_type == "3d" else "🎮 2D ANSI"
    author = data.get("author", "Geliştirici")
    version = data.get("version", "1.0.0")

    # Read tracking numbers from project.json
    time_spent_seconds = int(data.get("time_spent_seconds", 0))
    runs_count = int(data.get("runs_count", 0))
    edit_count = int(data.get("edit_count", 0))
    created_at = data.get("created_at", "Bilinmiyor")
    last_worked_at = data.get("last_worked_at", "")

    # Scan project directory for scripts and assets
    lines_of_code = 0
    commands_count = 0
    comments_count = 0
    script_count = 0

    model_count = 0
    texture_count = 0
    audio_count = 0
    other_assets_count = 0

    latest_file_mtime = 0

    for root, _, files in os.walk(project_dir):
        for f in files:
            fp = os.path.join(root, f)
            ext = os.path.splitext(f)[1].lower()
            try:
                fm = os.path.getmtime(fp)
                if fm > latest_file_mtime:
                    latest_file_mtime = fm
            except Exception:
                pass

            if ext == ".ss":
                script_count += 1
                try:
                    with open(fp, "r", encoding="utf-8", errors="replace") as sf:
                        for line in sf:
                            stripped = line.strip()
                            if not stripped:
                                continue
                            lines_of_code += 1
                            if stripped.startswith("//") or stripped.startswith("#"):
                                comments_count += 1
                            elif stripped.startswith("."):
                                commands_count += 1
                except Exception:
                    pass

            elif ext in (".obj", ".gltf", ".glb", ".blend", ".s3d"):
                model_count += 1
            elif ext in (".png", ".jpg", ".jpeg", ".bmp", ".tga", ".webp"):
                texture_count += 1
            elif ext in (".wav", ".mp3", ".ogg"):
                audio_count += 1
            elif ext in (".json", ".anim", ".mtl"):
                other_assets_count += 1

    total_assets = model_count + texture_count + audio_count + other_assets_count

    # If time_spent_seconds was never tracked yet, calculate a realistic baseline
    # from code density and edit activity so existing projects are ranked fairly
    if time_spent_seconds == 0:
        base_mins = (lines_of_code * 3) + (commands_count * 2) + (total_assets * 8) + (script_count * 15)
        # Minimum of 10 mins if files exist
        if lines_of_code > 0 or total_assets > 0:
            time_spent_seconds = max(600, base_mins * 60)
        else:
            time_spent_seconds = 180

    if not last_worked_at and latest_file_mtime > 0:
        last_worked_at = time.strftime('%Y-%m-%d %H:%M', time.localtime(latest_file_mtime))

    # Calculate Composite Effort Score (Emek Skoru)
    # Weightings: Work Time (1 hr = 25 pts), Lines (0.4 pt), Commands (0.6 pt), Assets (8 pts), Runs (3 pts), Edits (2 pts)
    hours_worked = time_spent_seconds / 3600.0
    effort_score = int(
        (hours_worked * 25.0) +
        (lines_of_code * 0.4) +
        (commands_count * 0.6) +
        (total_assets * 8.0) +
        (runs_count * 3.0) +
        (edit_count * 2.0)
    )
    if effort_score < 5 and (lines_of_code > 0 or total_assets > 0):
        effort_score = 5

    # Determine qualitative Level Name
    if effort_score >= 180 or hours_worked >= 10:
        level_name = "👑 Efsanevi Başyapıt"
        badge_color = "#ffaa00"
    elif effort_score >= 90 or hours_worked >= 4:
        level_name = "🏆 İleri Seviye Emek"
        badge_color = "#4ec9b0"
    elif effort_score >= 40 or hours_worked >= 1.5:
        level_name = "⭐ Yoğun Çalışma"
        badge_color = "#3794ff"
    elif effort_score >= 15:
        level_name = "🔨 Aktif Geliştirme"
        badge_color = "#9cdcfe"
    else:
        level_name = "🌱 Yeni Başlangıç"
        badge_color = "#858585"

    return {
        "folder": folder_name,
        "path": project_dir,
        "title": title,
        "engine_type": engine_type,
        "engine_display": engine_display,
        "author": author,
        "version": version,
        "time_spent_seconds": time_spent_seconds,
        "time_spent_formatted": format_work_time(time_spent_seconds),
        "lines_of_code": lines_of_code,
        "commands_count": commands_count,
        "comments_count": comments_count,
        "script_count": script_count,
        "model_count": model_count,
        "texture_count": texture_count,
        "audio_count": audio_count,
        "total_assets": total_assets,
        "runs_count": runs_count,
        "edit_count": edit_count,
        "created_at": created_at,
        "last_worked_at": last_worked_at or created_at,
        "effort_score": effort_score,
        "level_name": level_name,
        "badge_color": badge_color,
        "is_top_project": False,
        "rank": 0,
        "effort_percentage": 0.0
    }


def get_all_projects_effort(projects_dir: str) -> List[Dict[str, Any]]:
    """
    Scans and ranks all projects in projects_dir, sorting by highest effort and time.
    Calculates percentage share and assigns rank badges.
    """
    if not os.path.exists(projects_dir):
        return []

    results: List[Dict[str, Any]] = []
    for item in os.listdir(projects_dir):
        fp = os.path.join(projects_dir, item)
        if os.path.isdir(fp):
            # Check if valid project directory
            if os.path.exists(os.path.join(fp, "project.json")) or os.path.exists(os.path.join(fp, "main.ss")):
                analysis = analyze_project_effort(fp)
                if analysis:
                    results.append(analysis)

    if not results:
        return []

    # Sort descending by effort_score, secondary by time_spent_seconds
    results.sort(key=lambda x: (x["effort_score"], x["time_spent_seconds"]), reverse=True)

    total_effort_score = sum(p["effort_score"] for p in results) or 1

    for idx, p in enumerate(results, 1):
        p["rank"] = idx
        p["is_top_project"] = (idx == 1)
        p["effort_percentage"] = round((p["effort_score"] / total_effort_score) * 100.0, 1)

        if idx == 1:
            p["rank_badge"] = "👑 1. Sırada (En Çok Uğraşılan)"
        elif idx == 2:
            p["rank_badge"] = "🥈 2. Sırada"
        elif idx == 3:
            p["rank_badge"] = "🥉 3. Sırada"
        else:
            p["rank_badge"] = f"#{idx} Sırada"

    return results


def update_project_work_time(
    project_dir: str,
    delta_seconds: int = 0,
    increment_runs: int = 0,
    increment_edits: int = 0
) -> bool:
    """Updates time_spent_seconds, runs_count, and edit_count in project.json."""
    project_json_path = os.path.join(project_dir, "project.json")
    if not os.path.exists(project_json_path):
        return False

    try:
        with open(project_json_path, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f)

        cur_time = int(data.get("time_spent_seconds", 0))
        data["time_spent_seconds"] = max(0, cur_time + delta_seconds)

        if increment_runs > 0:
            data["runs_count"] = int(data.get("runs_count", 0)) + increment_runs

        if increment_edits > 0:
            data["edit_count"] = int(data.get("edit_count", 0)) + increment_edits

        data["last_worked_at"] = time.strftime('%Y-%m-%d %H:%M')

        with open(project_json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False


# ==============================================================================
# VISUAL DIALOG: PROJE EMEK VE ÇALIŞMA İSTATİSTİKLERİ
# ==============================================================================

class SuraScriptProjectEffortDialog:
    """
    Dedicated Leaderboard & Effort Analytics Modal Dialog.
    Visualizes which project has the most hours, code lines, assets, and rank.
    """

    def __init__(
        self,
        parent: tk.Tk,
        projects_dir: str,
        on_open_project: Optional[Callable[[str, Dict[str, Any]], None]] = None
    ):
        self.parent = parent
        self.projects_dir = projects_dir
        self.on_open_project = on_open_project

        self.win = tk.Toplevel(parent)
        self.win.title("📊 SuraScript 2027.01 — Proje Emek ve Efor Analizi")
        self.win.geometry("860x700")
        self.win.minsize(740, 580)

        apply_window_icon(self.win)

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
        self.accent_gold = pal["warning"]
        self.border_col = pal["border"]
        self.win.configure(bg=self.bg_main)

        self.projects_ranked: List[Dict[str, Any]] = []

        self._center_window(860, 700)
        self._create_header()
        self._create_content()
        self._create_footer()
        self.refresh_data()

    def _center_window(self, w: int, h: int):
        self.win.update_idletasks()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.win.geometry(f"{w}x{h}+{x}+{y}")

    def _create_header(self):
        hdr = tk.Frame(self.win, bg=self.bg_header, padx=16, pady=10, bd=1, relief=tk.SOLID)
        hdr.pack(side=tk.TOP, fill=tk.X)

        self._logo_photo = get_logo_photo_image(size=(52, 52))
        if self._logo_photo:
            tk.Label(hdr, image=self._logo_photo, bg=self.bg_header, bd=0).pack(side=tk.LEFT, padx=(0, 12))

        tb = tk.Frame(hdr, bg=self.bg_header)
        tb.pack(side=tk.LEFT, fill=tk.Y)

        title_line = tk.Frame(tb, bg=self.bg_header)
        title_line.pack(anchor="w")

        tk.Label(
            title_line, text="Proje Emek & Çalışma İstatistikleri (Project Effort Hub)",
            font=("Segoe UI", 13, "bold"), fg=self.fg_text, bg=self.bg_header
        ).pack(side=tk.LEFT)

        tk.Label(
            title_line, text=f" v{CURRENT_VERSION} ",
            font=("Consolas", 8, "bold"), bg=self.accent_orange, fg="white", padx=4, pady=1
        ).pack(side=tk.LEFT, padx=8)

        tk.Label(
            tb, text="Hangi projede en çok uğraşıldığını, toplam çalışma sürelerini ve kod yoğunluğunu gösterir.",
            font=("Segoe UI", 8), fg=self.fg_sub, bg=self.bg_header
        ).pack(anchor="w", pady=(2, 0))

    def _create_content(self):
        self.content_frame = tk.Frame(self.win, bg=self.bg_main, padx=14, pady=8)
        self.content_frame.pack(fill=tk.BOTH, expand=True)

        # 1. SPOTLIGHT CARD: 1. SIRADA EN ÇOK EMEK VERİLEN PROJE
        self.spotlight_card = tk.Frame(self.content_frame, bg="#2d2208", bd=2, relief=tk.SOLID, padx=16, pady=12)
        self.spotlight_card.pack(fill=tk.X, pady=(0, 8))

        top_crown = tk.Frame(self.spotlight_card, bg="#2d2208")
        top_crown.pack(fill=tk.X)

        tk.Label(
            top_crown, text="👑 EN ÇOK UĞRAŞILAN BAŞYAPIT PROJE (LİDER)",
            font=("Segoe UI", 10, "bold"), fg=self.accent_gold, bg="#2d2208"
        ).pack(side=tk.LEFT)

        self.lbl_top_badge = tk.Label(
            top_crown, text="", font=("Segoe UI", 9, "bold"),
            bg=self.accent_gold, fg="#181818", padx=8, pady=2
        )
        self.lbl_top_badge.pack(side=tk.RIGHT)

        self.lbl_top_title = tk.Label(
            self.spotlight_card, text="",
            font=("Segoe UI", 16, "bold"), fg="#ffffff", bg="#2d2208"
        )
        self.lbl_top_title.pack(anchor="w", pady=(4, 6))

        # Spotlight Stats grid
        self.spotlight_grid = tk.Frame(self.spotlight_card, bg="#2d2208")
        self.spotlight_grid.pack(fill=tk.X)

        self.lbl_spot_time = tk.Label(self.spotlight_grid, text="", font=("Segoe UI", 9), fg="#e0e0e0", bg="#2d2208")
        self.lbl_spot_time.pack(side=tk.LEFT, padx=(0, 16))

        self.lbl_spot_code = tk.Label(self.spotlight_grid, text="", font=("Segoe UI", 9), fg="#9cdcfe", bg="#2d2208")
        self.lbl_spot_code.pack(side=tk.LEFT, padx=(0, 16))

        self.lbl_spot_assets = tk.Label(self.spotlight_grid, text="", font=("Segoe UI", 9), fg="#4ec9b0", bg="#2d2208")
        self.lbl_spot_assets.pack(side=tk.LEFT, padx=(0, 16))

        self.lbl_spot_share = tk.Label(self.spotlight_grid, text="", font=("Segoe UI", 9, "bold"), fg=self.accent_gold, bg="#2d2208")
        self.lbl_spot_share.pack(side=tk.LEFT)

        # 2. STUDIO SUMMARY STATS (Küresel Stüdyo Toplamları)
        summary_bar = tk.Frame(self.content_frame, bg=self.bg_card, highlightthickness=1, highlightbackground=self.border_col, padx=12, pady=6)
        summary_bar.pack(fill=tk.X, pady=(0, 8))

        self.lbl_total_projects = tk.Label(summary_bar, text="", font=("Segoe UI", 8, "bold"), fg=self.fg_text, bg=self.bg_card)
        self.lbl_total_projects.pack(side=tk.LEFT, padx=8)

        self.lbl_total_hours = tk.Label(summary_bar, text="", font=("Segoe UI", 8, "bold"), fg=self.accent_blue, bg=self.bg_card)
        self.lbl_total_hours.pack(side=tk.LEFT, padx=8)

        self.lbl_total_code = tk.Label(summary_bar, text="", font=("Segoe UI", 8, "bold"), fg=self.accent_green, bg=self.bg_card)
        self.lbl_total_code.pack(side=tk.LEFT, padx=8)

        self.lbl_total_assets = tk.Label(summary_bar, text="", font=("Segoe UI", 8, "bold"), fg=self.accent_orange, bg=self.bg_card)
        self.lbl_total_assets.pack(side=tk.LEFT, padx=8)

        # 3. LEADERBOARD TREEVIEW (Tüm Projelerin Emek Sıralaması)
        tk.Label(
            self.content_frame, text="TÜM PROJELERİN EMEK VE ÇALIŞMA SIRALAMASI (LEADERBOARD)",
            font=("Segoe UI", 9, "bold"), fg=self.accent_blue, bg=self.bg_main
        ).pack(anchor="w", pady=(0, 4))

        tree_frame = tk.Frame(self.content_frame, bg=self.bg_card, bd=1, relief=tk.SOLID)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        cols = ("rank", "title", "engine", "time", "score", "share", "code", "assets", "last_active")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")

        self.tree.heading("rank", text="Sıra")
        self.tree.heading("title", text="Proje Başlığı")
        self.tree.heading("engine", text="Motor")
        self.tree.heading("time", text="Toplam Çalışma Süresi")
        self.tree.heading("score", text="Emek Puanı")
        self.tree.heading("share", text="Emek Payı (%)")
        self.tree.heading("code", text="Kod / Komut")
        self.tree.heading("assets", text="Varlık (2D/3D)")
        self.tree.heading("last_active", text="Son Çalışma")

        self.tree.column("rank", width=65, anchor="center")
        self.tree.column("title", width=170, anchor="w")
        self.tree.column("engine", width=95, anchor="center")
        self.tree.column("time", width=140, anchor="center")
        self.tree.column("score", width=85, anchor="center")
        self.tree.column("share", width=90, anchor="center")
        self.tree.column("code", width=105, anchor="center")
        self.tree.column("assets", width=90, anchor="center")
        self.tree.column("last_active", width=110, anchor="center")

        sb = tk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<Double-1>", lambda e: self._open_selected_project())

    def _create_footer(self):
        ftr = tk.Frame(self.win, bg=self.bg_header, height=44, padx=14, pady=8)
        ftr.pack(side=tk.BOTTOM, fill=tk.X)

        btn_open = tk.Button(
            ftr, text="🚀 Seçili Projeyi Stüdyoda Aç", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=4,
            command=self._open_selected_project
        )
        btn_open.pack(side=tk.LEFT)

        btn_manual_time = tk.Button(
            ftr, text="⏱️ Çalışma Süresi Ekle...", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 9), relief=tk.FLAT, padx=10, pady=4,
            command=self._add_manual_time
        )
        btn_manual_time.pack(side=tk.LEFT, padx=6)

        btn_refresh = tk.Button(
            ftr, text="🔄 Yenile", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 9), relief=tk.FLAT, padx=10, pady=4,
            command=self.refresh_data
        )
        btn_refresh.pack(side=tk.LEFT)

        btn_close = tk.Button(
            ftr, text="Kapat", bg="#3a3a3a", fg="white",
            font=("Segoe UI", 9), relief=tk.FLAT, padx=14, pady=4,
            command=self.win.destroy
        )
        btn_close.pack(side=tk.RIGHT)

    def refresh_data(self):
        """Scans all projects, updates analytics, fills spotlight and leaderboard."""
        self.projects_ranked = get_all_projects_effort(self.projects_dir)
        self.tree.delete(*self.tree.get_children())

        if not self.projects_ranked:
            self.lbl_top_title.config(text="Henüz Proje Bulunamadı")
            self.lbl_top_badge.config(text="")
            self.lbl_spot_time.config(text="Proje yöneticisinden yeni bir proje oluşturun.")
            self.lbl_spot_code.config(text="")
            self.lbl_spot_assets.config(text="")
            self.lbl_spot_share.config(text="")
            return

        # 1. Update Spotlight (#1 Project)
        top_p = self.projects_ranked[0]
        self.lbl_top_title.config(text=f"👑 {top_p['title']}  ({top_p['engine_display']})")
        self.lbl_top_badge.config(text=f"Efor Puanı: {top_p['effort_score']} • {top_p['level_name']}")
        self.lbl_spot_time.config(text=f"⏳ Toplam Çalışma: {top_p['time_spent_formatted']}")
        self.lbl_spot_code.config(text=f"📝 Kod Hacmi: {top_p['lines_of_code']} satır ({top_p['commands_count']} komut)")
        self.lbl_spot_assets.config(text=f"📦 Varlık Sayısı: {top_p['total_assets']} adet ({top_p['model_count']} model, {top_p['texture_count']} doku)")
        self.lbl_spot_share.config(text=f"🔥 Toplam Emek Payı: %{top_p['effort_percentage']}")

        # 2. Update Global Summary
        tot_secs = sum(p["time_spent_seconds"] for p in self.projects_ranked)
        tot_lines = sum(p["lines_of_code"] for p in self.projects_ranked)
        tot_cmds = sum(p["commands_count"] for p in self.projects_ranked)
        tot_assets = sum(p["total_assets"] for p in self.projects_ranked)

        self.lbl_total_projects.config(text=f"📁 Toplam Proje: {len(self.projects_ranked)}")
        self.lbl_total_hours.config(text=f"⏳ Toplam Çalışma Süresi: {format_work_time(tot_secs)}")
        self.lbl_total_code.config(text=f"📝 Toplam Kod: {tot_lines} satır ({tot_cmds} komut)")
        self.lbl_total_assets.config(text=f"📦 Toplam 2D/3D Varlık: {tot_assets} adet")

        # 3. Populate Leaderboard
        for p in self.projects_ranked:
            rank_str = f"#{p['rank']} 👑" if p['rank'] == 1 else f"#{p['rank']}"
            code_str = f"{p['lines_of_code']} satır / {p['commands_count']} komut"
            assets_str = f"{p['total_assets']} öğe"
            share_str = f"%{p['effort_percentage']}"

            self.tree.insert("", tk.END, iid=p["folder"], values=(
                rank_str,
                p["title"],
                p["engine_display"],
                p["time_spent_formatted"],
                f"{p['effort_score']} p",
                share_str,
                code_str,
                assets_str,
                p["last_worked_at"]
            ))

        # Select first item by default
        if self.projects_ranked:
            self.tree.selection_set(self.projects_ranked[0]["folder"])

    def _open_selected_project(self):
        sel = self.tree.selection()
        if not sel:
            return
        folder = sel[0]
        selected_p = None
        for p in self.projects_ranked:
            if p["folder"] == folder:
                selected_p = p
                break
        if not selected_p:
            return

        main_script_path = os.path.join(selected_p["path"], "main.ss")
        if not os.path.exists(main_script_path):
            messagebox.showerror("Hata", f"main.ss bulunamadı:\n{main_script_path}")
            return

        if self.on_open_project:
            self.on_open_project(main_script_path, selected_p)
            self.win.destroy()
        else:
            from surascript.editor.code_editor import SuraScriptCodeEditor
            win = tk.Toplevel(self.parent)
            editor = SuraScriptCodeEditor(win)
            with open(main_script_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            editor.text_area.delete("1.0", tk.END)
            editor.text_area.insert("1.0", content)
            editor.current_file = main_script_path
            editor.active_project = selected_p
            editor._update_line_numbers()
            editor._highlight_syntax()
            editor.lbl_status.config(text=f"Proje Yüklendi: {selected_p['title']}")
            self.win.destroy()

    def _add_manual_time(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Lütfen çalışma süresi eklemek istediğiniz projeyi seçin.")
            return
        folder = sel[0]
        p_path = os.path.join(self.projects_dir, folder)

        added_mins_str = simpledialog.askstring(
            "Çalışma Süresi Ekle",
            f"'{folder}' projesine eklenecek çalışma süresini dakika olarak girin (Örn: 60):",
            parent=self.win
        )
        if not added_mins_str:
            return
        try:
            mins = int(added_mins_str.strip())
            if mins > 0:
                update_project_work_time(p_path, delta_seconds=mins * 60, increment_edits=1)
                messagebox.showinfo("Başarılı", f"'{folder}' projesine {mins} dakika ({mins*60} saniye) çalışma süresi eklendi.")
                self.refresh_data()
        except ValueError:
            messagebox.showerror("Hata", "Lütfen geçerli bir sayısal dakika değeri girin.")


def show_project_effort_dialog(
    parent: tk.Tk,
    projects_dir: str,
    on_open_project: Optional[Callable[[str, Dict[str, Any]], None]] = None
):
    """Convenience launcher for the Project Effort & Work Analytics dialog."""
    return SuraScriptProjectEffortDialog(parent, projects_dir, on_open_project=on_open_project)
