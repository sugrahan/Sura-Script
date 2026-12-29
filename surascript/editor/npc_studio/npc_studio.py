# -*- coding: utf-8 -*-
"""
SuraScript 2D & 3D Engine — Advanced Behavior Creator Studio Pro
Lead Architect & Systems Designer: Supra | © 2026 Sura Project

Dedicated Professional Visual AI Behavior Engineering Studio for 2D & 3D:
  • Real Project Character & Entity Discovery (2D Sprites, Physics Entities, Enemies & 3D SuraGL NPCs)
  • Real Persistent Behavior Binding & Live Visualization per Character
  • Interactive Behavior Tree Canvas (Zoom, Pan, Mini-Map, 20px Grid Snap, Auto-Layout, Bezier Wires)
  • 30+ Behavior Node Library with Instant Real-Time Search & Palette (2D & 3D Adapted)
  • Real-Time Execution Debugger with Dynamic Glowing Nodes & Step-by-Step Ticking
  • Integrated Blackboard System (Type-Safe Variables, Live Watcher & Dynamic Editor)
  • Utility AI & Response Curve Decision Scoring
  • 1-Click Production-Ready SuraScript Dot-Notation Code Generator & Script Synchronization
  • 10 Pre-Built Archetype Templates (2D Racer, 2D Patrol, 2D Chaser, 3D Guard, 3D Boss, 3D Civilian, etc.)
"""

import os
import sys
import math
import time
import json
import random
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from typing import Dict, List, Optional, Tuple, Any

from surascript.engine.npc3d.behavior_tree import (
    BehaviorTree, BehaviorNode, NodeStatus,
    Selector, Sequence, Parallel, RandomSelector, PrioritySelector, DynamicSequence,
    Inverter, Repeater, RetryUntilSuccess, Cooldown, Timeout, ForceSuccess, ForceFailure,
    CheckBlackboardCondition, IsTargetSeenCondition, IsTargetInRangeCondition,
    HasLineOfSightCondition, IsHealthLowCondition, RandomChanceCondition,
    WaitAction, MoveToTargetAction, FollowTargetAction, PatrolAction, AttackAction, FleeAction,
    PlayAnimationAction, RotateTowardsAction, TakeCoverAction, InteractAction, PlaySoundAction,
    SetBlackboardAction, ParametricBehaviorNode, NODE_REGISTRY
)
from surascript.engine.npc3d.npc_blackboard import NPCBlackboard
from surascript.engine.npc3d.utility_ai import UtilityAI, UtilityAction, UtilityConsideration, ResponseCurve
from surascript.engine.npc3d.npc_character import NPCCharacter3D
from surascript.engine.behavior_binding_manager import BehaviorBindingManager
from surascript.editor.apple_theme import (
    APPLE_BG_WINDOW, APPLE_BG_SIDEBAR, APPLE_BG_ELEVATED, APPLE_BORDER,
    APPLE_TEXT, APPLE_TEXT_SEC, APPLE_BLUE, APPLE_GREEN, APPLE_ORANGE,
    APPLE_RED, APPLE_PURPLE, APPLE_TEAL, configure_apple_ttk_styles,
)

# Apple Pro Dark Theme Palette
BG_DARK = APPLE_BG_WINDOW
BG_PANEL = APPLE_BG_SIDEBAR
BG_CARD = APPLE_BG_ELEVATED
FG_TEXT = APPLE_TEXT
FG_MUTED = APPLE_TEXT_SEC
ACCENT_BLUE = APPLE_BLUE
ACCENT_GREEN = APPLE_GREEN
ACCENT_ORANGE = APPLE_ORANGE
ACCENT_RED = APPLE_RED
ACCENT_PURPLE = APPLE_PURPLE
ACCENT_CYAN = APPLE_TEAL
BORDER_COLOR = APPLE_BORDER
GLOW_SUCCESS = "#2ea043"
GLOW_RUNNING = "#d29922"
GLOW_FAILURE = "#da3633"
GLOW_SELECTED = "#58a6ff"


class VisualGraphNode:
    """Represents an interactive node on the Visual Behavior Tree Graph Canvas."""
    def __init__(self, node_id: str, node_type: str, name: str, x: float, y: float):
        self.node_id = node_id
        self.node_type = node_type
        self.name = name
        self.x = float(x)
        self.y = float(y)
        self.width = 175
        self.height = 75
        self.parent_id: Optional[str] = None
        self.children_ids: List[str] = []
        self.params: Dict[str, Any] = {}
        self.status: NodeStatus = NodeStatus.FAILURE
        self.is_active: bool = False
        self.last_tick_time: float = 0.0

    def get_header_color(self) -> str:
        if self.node_type in [
            "Root", "Selector", "Sequence", "Parallel", "RandomSelector",
            "PrioritySelector", "DynamicSequence", "UtilitySelector", "WeightedRandomSelector"
        ]:
            return ACCENT_PURPLE
        elif self.node_type in [
            "Inverter", "Repeater", "RetryUntilSuccess", "Cooldown", "Timeout",
            "ForceSuccess", "ForceFailure", "ProbabilityDecorator", "LoopUntilDecorator"
        ]:
            return ACCENT_ORANGE
        elif "Condition" in self.node_type:
            return ACCENT_GREEN
        elif any(k in self.node_type for k in ("Ranged", "Melee", "Dodge", "Block", "Flank", "Reload", "Grenade", "Aim", "Attack", "TakeCover")):
            return ACCENT_RED
        elif any(k in self.node_type for k in ("Lane", "Overtake", "Park", "Swerve", "Signal")):
            return ACCENT_CYAN
        elif any(k in self.node_type for k in ("Broadcast", "Squad", "Backup", "Share", "Role", "HoldPosition", "Escort")):
            return "#38bdf8"
        elif any(k in self.node_type for k in ("Greet", "Dialogue", "Trade", "Quest", "Work", "Rest", "Eat")):
            return "#e879f9"
        else:
            return ACCENT_BLUE

    def get_status_glow(self) -> str:
        if self.status == NodeStatus.SUCCESS:
            return GLOW_SUCCESS
        elif self.status == NodeStatus.RUNNING:
            return GLOW_RUNNING
        elif self.status == NodeStatus.FAILURE and self.is_active:
            return GLOW_FAILURE
        return BORDER_COLOR


class SuraNPCStudioGUI:
    """
    SuraScript Advanced Behavior Creator Studio Pro GUI Window.
    Supports real character binding for both 2D and 3D projects.
    """
    def __init__(self, parent_root: Optional[tk.Widget] = None, project_dir: Optional[str] = None):
        self.root = tk.Toplevel(parent_root) if parent_root else tk.Tk()
        self.root.title("SuraScript — Advanced Behavior Creator Studio Pro (2D / 3D)")
        self.root.geometry("1440x900")
        self.root.minsize(1050, 700)
        self.root.configure(bg=BG_DARK)

        # Active Project & Character State
        self.projects_list = BehaviorBindingManager.get_all_projects()
        if project_dir and os.path.isdir(project_dir):
            abs_p = os.path.abspath(project_dir)
            known_paths = [os.path.abspath(p["path"]) for p in self.projects_list]
            if abs_p not in known_paths:
                p_name = os.path.basename(abs_p)
                self.projects_list.insert(0, {
                    "id": p_name,
                    "title": p_name.replace("_", " ").title(),
                    "path": abs_p,
                    "engine_type": "2d",
                    "description": ""
                })
            self.active_project_dir: Optional[str] = abs_p
        else:
            self.active_project_dir: Optional[str] = self.projects_list[0]["path"] if self.projects_list else None
        self.active_project_info: Dict[str, Any] = {}
        self.project_characters: List[Dict[str, Any]] = []
        self.active_character_id: Optional[str] = None
        self.active_character_info: Dict[str, Any] = {}
        self.current_tree_name: str = "CustomBT"

        # Graph Canvas State
        self.graph_nodes: Dict[str, VisualGraphNode] = {}
        self.selected_node_id: Optional[str] = None
        self.connecting_parent_id: Optional[str] = None
        self.drag_node_id: Optional[str] = None
        self.drag_offset = (0, 0)
        self.pan_offset = [80.0, 60.0]
        self.zoom_level = 1.0
        self.pan_start = (0, 0)
        self.is_panning = False
        self.grid_snap = True
        self.grid_size = 20
        self._graph_redraw_job: Optional[str] = None

        # Undo / Redo Stacks
        self.undo_stack: List[str] = []
        self.redo_stack: List[str] = []

        # Live Simulation & Debugger
        self.sim_active = False
        self.sim_speed = 1.0
        self.sim_timer = None
        self.tick_counter = 0

        # Blackboard
        self.blackboard = NPCBlackboard()
        self._init_default_blackboard()

        self._setup_styles()
        self._build_ui()

        # Initialize Project & Characters
        self._load_active_project()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_styles(self):
        style = configure_apple_ttk_styles(self.root)
        style.configure("Card.TFrame", background=BG_CARD)
        style.configure("Panel.TFrame", background=BG_PANEL)
        style.configure("Primary.TButton", background=ACCENT_GREEN, foreground="#ffffff", font=("Segoe UI", 9, "bold"))

    def _init_default_blackboard(self):
        self.blackboard.set_value("target_pos", [12.0, 0.0, 15.0])
        self.blackboard.set_value("threat_pos", [25.0, 0.0, 30.0])
        self.blackboard.set_value("target_seen", True)
        self.blackboard.set_value("health", 100.0)
        self.blackboard.set_value("speed", 4.5)
        self.blackboard.set_value("alert_level", "SUSPICIOUS")
        self.blackboard.set_value("ammo", 30)

    # =========================================================================
    # PROJECT & CHARACTER BINDING MANAGEMENT
    # =========================================================================
    def _load_active_project(self):
        """Loads the active project and discovers its characters (2D / 3D)."""
        if not self.active_project_dir or not os.path.isdir(self.active_project_dir):
            if self.projects_list:
                self.active_project_dir = self.projects_list[0]["path"]

        # Find project info
        p_name = os.path.basename(self.active_project_dir) if self.active_project_dir else "default"
        self.active_project_info = {
            "id": p_name,
            "path": self.active_project_dir,
            "engine_type": "2d"
        }
        for p in self.projects_list:
            if p["path"] == self.active_project_dir:
                self.active_project_info = p
                break

        # Scan characters
        self.project_characters = BehaviorBindingManager.scan_project_characters(self.active_project_dir) if self.active_project_dir else []

        # Update Project Combo
        p_titles = [f"{p['title']} ({p['engine_type'].upper()})" for p in self.projects_list]
        self.project_combo["values"] = p_titles
        cur_p_idx = 0
        for i, p in enumerate(self.projects_list):
            if p["path"] == self.active_project_dir:
                cur_p_idx = i
                break
        if p_titles:
            self.project_combo.current(cur_p_idx)

        self._refresh_character_selector()

    def _refresh_character_selector(self):
        """Refreshes the character dropdown list with real binding indicators."""
        char_options = []
        for c in self.project_characters:
            binding_tag = f"✅ [BAĞLI: {c['bound_tree_name']}]" if c.get("has_binding") else "⚠️ [Bağlantı Yok]"
            char_options.append(f"{c['name']} ({c['mode']}) — {binding_tag}")

        if char_options:
            self.char_combo["values"] = char_options
            self.char_combo.current(0)
            self._on_character_selected()
        else:
            self.char_combo["values"] = ["(Bu Projede Tanımlı Karakter Yok)"]
            self.char_combo.current(0)
            self.active_character_id = None
            self.active_character_info = {}
            self.char_status_badge.config(
                text="🟠 Projede Karakter Yok — '➕ Yeni Karakter Ekle'ye tıklayın",
                fg=ACCENT_ORANGE
            )
            self.banner_lbl.config(
                text="⚠️ Bu projede tanımlı bir karakter bulunamadı. Projenize yeni bir karakter eklemek için sağdaki '➕ Yeni Karakter Ekle' butonuna basın.",
                fg=ACCENT_ORANGE
            )
            self._clear_canvas()

    def _on_project_changed(self, event=None):
        idx = self.project_combo.current()
        if 0 <= idx < len(self.projects_list):
            self.active_project_dir = self.projects_list[idx]["path"]
            self._clear_canvas()
            self._load_active_project()

    def _on_character_selected(self, event=None):
        """Loads and visualizes the REAL behavior tree bound to the selected character."""
        idx = self.char_combo.current()
        if not (0 <= idx < len(self.project_characters)):
            return

        char = self.project_characters[idx]
        self.active_character_id = char["id"]
        self.active_character_info = char
        c_mode = char.get("mode", "2D").upper()

        # Update Mode Indicator Pill
        self.mode_pill.config(
            text=f"[{c_mode} MODU]",
            bg="#1f6feb" if c_mode == "2D" else "#8957e5",
            fg="white"
        )

        # Check if character has a real saved behavior tree
        if self.active_project_dir:
            loaded_tree = BehaviorBindingManager.load_character_behavior_tree(self.active_project_dir, char["id"])
            if loaded_tree:
                # Load and display the ACTUAL bound behavior tree
                self._load_tree_data_into_canvas(loaded_tree)
                tree_name = loaded_tree.get("tree_name", char.get("bound_tree_name", "BoundBT"))
                self.current_tree_name = tree_name
                self.char_status_badge.config(
                    text=f"🟢 Bağlı Davranış: {tree_name} (Aktif & Gerçek) ✅",
                    fg=ACCENT_GREEN
                )
                self.banner_lbl.config(
                    text=f"📌 Karakter: {char['name']} | Mod: {c_mode} | Gerçek Davranış: {tree_name} ✅",
                    fg=ACCENT_GREEN
                )
                self._log_decision(f"📂 '{char['name']}' karakterine bağlı '{tree_name}' davranışı yüklendi.")
                return

        # No binding yet -> load default template based on 2D vs 3D
        self.char_status_badge.config(
            text="🟠 Bağlı Davranış: Yok (Aşağıdan tasarlayıp 'Karaktere Bağla'ya basın)",
            fg=ACCENT_ORANGE
        )
        self.banner_lbl.config(
            text=f"📌 Karakter: {char['name']} | Mod: {c_mode} | Davranış Bağlantısı Yok ⚠️",
            fg=ACCENT_ORANGE
        )

        if c_mode == "2D":
            self._load_template("racer_2d" if "rakip" in char["id"] or "araba" in char["id"] else "patrol_2d")
        else:
            self._load_template("guard_3d")

    def _bind_and_save_to_character(self):
        """Binds the current behavior tree to the selected character and persists everything."""
        if not self.active_character_id or not self.active_project_dir:
            messagebox.showwarning(
                "Karakter Seçilmedi",
                "Davranış ağacını bağlamak için lütfen önce projenizden bir karakter seçin veya '➕ Yeni Karakter Ekle' butonuyla projenize yeni bir karakter ekleyin."
            )
            return

        char = self.active_character_info
        tree_name = simpledialog.askstring("Davranış Ağacı Adı", "Bu davranış ağacına bir isim verin:", initialvalue=f"{char['id'].title()}AI")
        if not tree_name:
            tree_name = f"{char['id'].title()}AI"

        self.current_tree_name = tree_name

        tree_data = {
            "version": "2.0",
            "tree_name": tree_name,
            "character_id": char["id"],
            "mode": char.get("mode", "2D"),
            "nodes": [
                {
                    "id": n.node_id, "type": n.node_type, "name": n.name,
                    "x": n.x, "y": n.y, "parent": n.parent_id, "children": list(n.children_ids),
                    "params": dict(n.params)
                }
                for n in self.graph_nodes.values()
            ],
            "blackboard": self.blackboard.to_dict()
        }

        success, msg = BehaviorBindingManager.save_character_behavior_tree(
            self.active_project_dir,
            char["id"],
            char["name"],
            char.get("mode", "2D"),
            tree_name,
            tree_data
        )

        if success:
            char["has_binding"] = True
            char["bound_tree_name"] = tree_name
            self.char_status_badge.config(
                text=f"🟢 Bağlı Davranış: {tree_name} [KAYDEDİLDİ ✅]",
                fg=ACCENT_GREEN
            )
            self.banner_lbl.config(
                text=f"📌 Karakter: {char['name']} | Mod: {char.get('mode', '2D')} | Gerçek Davranış: {tree_name} ✅",
                fg=ACCENT_GREEN
            )
            self._generate_surascript_code()
            self._log_decision(f"🧙 {msg}")
            messagebox.showinfo("Başarıyla Bağlandı!", f"Davranış ağacı başarıyla '{char['name']}' karakterine bağlandı!\n\nProje: {os.path.basename(self.active_project_dir)}\nDosya: behaviors/{char['id']}.behavior.json\nmain.ss komutu güncellendi.")
        else:
            messagebox.showerror("Hata", f"Bağlantı kaydedilemedi: {msg}")

    def _add_new_character_to_project(self):
        """Dialog to register a new 2D or 3D character into the project."""
        if not self.active_project_dir:
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Projeye Yeni Karakter Ekle")
        dialog.geometry("380x280")
        dialog.configure(bg=BG_PANEL)
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="➕ Projeye Yeni Karakter Ekle", font=("Segoe UI", 11, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(padx=14, pady=(14, 8), anchor="w")

        tk.Label(dialog, text="Karakter ID (Örn: dusman_kurt, patron_boss):", bg=BG_PANEL, fg=FG_TEXT).pack(padx=14, pady=(4, 2), anchor="w")
        id_var = tk.StringVar(value="dusman_yeni")
        tk.Entry(dialog, textvariable=id_var, bg=BG_CARD, fg=FG_TEXT, insertbackground="white").pack(fill=tk.X, padx=14, pady=2)

        tk.Label(dialog, text="Görünen İsim (Örn: Gölge Kurdu):", bg=BG_PANEL, fg=FG_TEXT).pack(padx=14, pady=(6, 2), anchor="w")
        name_var = tk.StringVar(value="Gölge Düşmanı")
        tk.Entry(dialog, textvariable=name_var, bg=BG_CARD, fg=FG_TEXT, insertbackground="white").pack(fill=tk.X, padx=14, pady=2)

        tk.Label(dialog, text="Boyut / Tür:", bg=BG_PANEL, fg=FG_TEXT).pack(padx=14, pady=(6, 2), anchor="w")
        mode_var = tk.StringVar(value=self.active_project_info.get("engine_type", "2d").upper())
        cb_mode = ttk.Combobox(dialog, textvariable=mode_var, values=["2D", "3D"], state="readonly")
        cb_mode.pack(fill=tk.X, padx=14, pady=2)

        def _save():
            cid = id_var.get().strip()
            cname = name_var.get().strip()
            cmode = mode_var.get().strip()
            if not cid or not cname:
                messagebox.showwarning("Eksik Bilgi", "Lütfen ID ve İsim girin.")
                return

            new_char = {
                "id": cid,
                "name": cname,
                "mode": cmode,
                "category": f"{cmode} Karakter / Düşman",
                "source_file": "bindings.json",
                "has_binding": False,
                "bound_tree_name": None
            }
            self.project_characters.append(new_char)
            self._refresh_character_selector()
            # Select new character
            self.char_combo.current(len(self.project_characters) - 1)
            self._on_character_selected()
            dialog.destroy()
            self._log_decision(f"➕ Projeye yeni karakter eklendi: {cname} ({cid}) [{cmode}]")

        btn_box = tk.Frame(dialog, bg=BG_PANEL)
        btn_box.pack(fill=tk.X, padx=14, pady=16)
        tk.Button(btn_box, text="İptal", bg=BG_CARD, fg=FG_TEXT, relief="flat", command=dialog.destroy).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        tk.Button(btn_box, text="Ekle & Tasarla", bg="#238636", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=_save).pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(4, 0))

    # =========================================================================
    # MAIN UI CONSTRUCTION
    # =========================================================================
    def _build_ui(self):
        # 1. Top Header Bar
        top_bar = tk.Frame(self.root, bg=BG_PANEL, height=44, bd=0, highlightthickness=1, highlightbackground=BORDER_COLOR)
        top_bar.pack(side=tk.TOP, fill=tk.X)

        t_box = tk.Frame(top_bar, bg=BG_PANEL)
        t_box.pack(side=tk.LEFT, padx=14, pady=4)
        tk.Label(t_box, text="🧠 ADVANCED BEHAVIOR CREATOR PRO", font=("Segoe UI", 11, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w")
        tk.Label(t_box, text="2D & 3D Karakter Davranış Tasarım, Gerçek Bağlama & Utility AI Stüdyosu | Supra © 2026", font=("Segoe UI", 7), fg=FG_MUTED, bg=BG_PANEL).pack(anchor="w")

        # Code & File IO
        tk.Button(top_bar, text="📜 SuraScript Kodu Üret", bg="#238636", fg="white", font=("Segoe UI", 8, "bold"), relief="flat",
                  command=self._generate_surascript_code).pack(side=tk.RIGHT, padx=12)
        tk.Button(top_bar, text="💎 .SART Kaydet", bg=ACCENT_BLUE, fg="white", font=("Segoe UI", 8, "bold"), relief="flat",
                  command=self._export_sart_project).pack(side=tk.RIGHT, padx=4)
        tk.Button(top_bar, text="📂 .SART / JSON Aç", bg=BG_CARD, fg=ACCENT_CYAN, relief="flat",
                  command=self._import_behavior_json).pack(side=tk.RIGHT, padx=4)
        tk.Button(top_bar, text="💾 JSON", bg=BG_CARD, fg=FG_TEXT, relief="flat",
                  command=self._export_behavior_json).pack(side=tk.RIGHT, padx=2)
        tk.Button(top_bar, text="🧹 Temizle", bg=BG_CARD, fg=ACCENT_RED, relief="flat",
                  command=lambda: self._clear_canvas(confirm=True)).pack(side=tk.RIGHT, padx=4)

        # 2. PROMINENT CHARACTER BINDING BAR (The core feature requested by user!)
        binding_bar = tk.Frame(self.root, bg=BG_CARD, height=42, bd=0, highlightthickness=1, highlightbackground=ACCENT_BLUE)
        binding_bar.pack(side=tk.TOP, fill=tk.X, padx=8, pady=(4, 2))

        # Project Selector
        tk.Label(binding_bar, text="📁 Proje:", font=("Segoe UI", 9, "bold"), fg=FG_TEXT, bg=BG_CARD).pack(side=tk.LEFT, padx=(10, 4))
        self.project_combo = ttk.Combobox(binding_bar, state="readonly", width=18)
        self.project_combo.pack(side=tk.LEFT, padx=2)
        self.project_combo.bind("<<ComboboxSelected>>", self._on_project_changed)

        # Mode Indicator Pill
        self.mode_pill = tk.Label(binding_bar, text="[2D MODU]", font=("Segoe UI", 8, "bold"), bg="#1f6feb", fg="white", padx=6, pady=1)
        self.mode_pill.pack(side=tk.LEFT, padx=6)

        # Character Selector
        tk.Label(binding_bar, text="🎯 Karakter / Varlık:", font=("Segoe UI", 9, "bold"), fg=ACCENT_BLUE, bg=BG_CARD).pack(side=tk.LEFT, padx=(12, 4))
        self.char_combo = ttk.Combobox(binding_bar, state="readonly", width=34)
        self.char_combo.pack(side=tk.LEFT, padx=2)
        self.char_combo.bind("<<ComboboxSelected>>", self._on_character_selected)

        tk.Button(binding_bar, text="➕ Yeni Karakter Ekle", bg=BG_PANEL, fg=ACCENT_CYAN, font=("Segoe UI", 8), relief="flat",
                  command=self._add_new_character_to_project).pack(side=tk.LEFT, padx=4)

        # Real Binding Status Badge
        self.char_status_badge = tk.Label(binding_bar, text="Bağlı Davranış Taranıyor...", font=("Segoe UI", 9, "bold"), fg=ACCENT_GREEN, bg=BG_CARD)
        self.char_status_badge.pack(side=tk.LEFT, padx=12)

        # The Big Binding Button
        btn_bind = tk.Button(binding_bar, text="🧙 Bu Davranışı Karaktere Bağla & Kaydet", bg="#238636", fg="white",
                             font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=3,
                             command=self._bind_and_save_to_character)
        btn_bind.pack(side=tk.RIGHT, padx=10)

        # 3. Main 3-Column Studio PanedWindow
        main_paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg=BORDER_COLOR, sashwidth=4, bd=0)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=(2, 6))

        # ---------------------------------------------------------------------
        # LEFT COLUMN: 30+ Node Palette with Instant Search Filter
        # ---------------------------------------------------------------------
        left_palette_frame = tk.Frame(main_paned, bg=BG_PANEL, width=260)
        main_paned.add(left_palette_frame, minsize=220)

        p_hdr = tk.Frame(left_palette_frame, bg=BG_PANEL)
        p_hdr.pack(fill=tk.X, padx=10, pady=(8, 2))
        tk.Label(p_hdr, text="Düğüm Paleti (Node Palette)", font=("Segoe UI", 10, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w")

        # Search Box
        self.palette_search_var = tk.StringVar()
        self.palette_search_var.trace("w", lambda *args: self._filter_palette())
        s_box = tk.Frame(left_palette_frame, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER_COLOR)
        s_box.pack(fill=tk.X, padx=10, pady=(2, 6))
        tk.Label(s_box, text="🔍", bg=BG_CARD, fg=FG_MUTED).pack(side=tk.LEFT, padx=4)
        s_entry = tk.Entry(s_box, textvariable=self.palette_search_var, bg=BG_CARD, fg=FG_TEXT, bd=0, font=("Segoe UI", 9))
        s_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4, pady=3)

        # Template Quick Loader Frame
        tmpl_frame = tk.Frame(left_palette_frame, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER_COLOR)
        tmpl_frame.pack(fill=tk.X, padx=10, pady=(0, 6))
        tk.Label(tmpl_frame, text="⚡ Hazır Şablonlar (2D / 3D):", font=("Segoe UI", 8, "bold"), fg=ACCENT_CYAN, bg=BG_CARD).pack(anchor="w", padx=6, pady=(4, 1))
        self.template_combo = ttk.Combobox(tmpl_frame, values=[
            "2D Agresif Yarışçı AI (2D Racer)",
            "2D Devriye & Saldırı AI (2D Patrol)",
            "2D Takipçi Düşman AI (2D Chaser)",
            "2D Kaçan Varlık AI (2D Flee)",
            "3D Muhafız & Devriye (3D Guard)",
            "3D Zindan Boss AI (3D Boss)",
            "3D Kaçan Köylü AI (3D Civilian)",
            "3D Sadık Yoldaş / Pet (3D Companion)",
            "3D Gölge Suikastçisi (3D Assassin)",
            "3D Destek / Şifacı (3D Healer)",
            "3D Taktik Savaş Ağı (Mega Combat)",
            "3D Şehir Sivil & Ekonomi AI (City Civilian)",
            "3D Trafik & Sürücü AI (Traffic Driver)",
            "3D Tüccar & Görev Sistemi (Merchant Quest)"
        ], state="readonly", width=22)
        self.template_combo.current(0)
        self.template_combo.pack(fill=tk.X, padx=6, pady=2)
        tk.Button(tmpl_frame, text="Şablonu Tuvale Aktar", bg="#8957e5", fg="white", font=("Segoe UI", 7, "bold"), relief="flat",
                  command=self._on_template_load_clicked).pack(fill=tk.X, padx=6, pady=(2, 4))

        # Scrollable Palette Area
        self.palette_canvas = tk.Canvas(left_palette_frame, bg=BG_PANEL, bd=0, highlightthickness=0)
        self.palette_sb = ttk.Scrollbar(left_palette_frame, orient="vertical", command=self.palette_canvas.yview)
        self.palette_inner = tk.Frame(self.palette_canvas, bg=BG_PANEL)
        self.palette_inner.bind("<Configure>", lambda e: self.palette_canvas.configure(scrollregion=self.palette_canvas.bbox("all")))
        self.palette_canvas.create_window((0, 0), window=self.palette_inner, anchor="nw")
        self.palette_canvas.configure(yscrollcommand=self.palette_sb.set)

        self.palette_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.palette_sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.palette_items: List[Tuple[str, str, str, str]] = []
        self._populate_palette_items()
        self._render_palette_buttons()

        # ---------------------------------------------------------------------
        # CENTER COLUMN: Interactive Graph Canvas & Live Simulation Debugger
        # ---------------------------------------------------------------------
        center_frame = tk.Frame(main_paned, bg=BG_DARK)
        main_paned.add(center_frame, minsize=520)

        # Simulation Debugger & Tool Bar
        debug_bar = tk.Frame(center_frame, bg=BG_PANEL, height=38, highlightthickness=1, highlightbackground=BORDER_COLOR)
        debug_bar.pack(side=tk.TOP, fill=tk.X)

        # Simulation Controls
        self.btn_sim_play = tk.Button(debug_bar, text="▶️ Çalıştır", bg="#238636", fg="white", font=("Segoe UI", 8, "bold"), relief="flat",
                                      command=self._toggle_simulation)
        self.btn_sim_play.pack(side=tk.LEFT, padx=(10, 4), pady=4)

        tk.Button(debug_bar, text="⏭️ Adım At (1x)", bg=BG_CARD, fg=FG_TEXT, relief="flat",
                  command=self._step_simulation_tick).pack(side=tk.LEFT, padx=2)
        tk.Button(debug_bar, text="🔄 Sıfırla", bg=BG_CARD, fg=FG_TEXT, relief="flat",
                  command=self._reset_tree_status).pack(side=tk.LEFT, padx=2)

        self.sim_status_lbl = tk.Label(debug_bar, text="[Hazır]", font=("Segoe UI", 8, "bold"), fg=FG_MUTED, bg=BG_PANEL)
        self.sim_status_lbl.pack(side=tk.LEFT, padx=6)

        # Canvas Controls
        tk.Button(debug_bar, text="🔗 Ebeveyne Bağla", bg=BG_CARD, fg=FG_TEXT, relief="flat",
                  command=self._start_connecting_node).pack(side=tk.LEFT, padx=(16, 2))
        tk.Button(debug_bar, text="❌ Bağlantı Kes", bg=BG_CARD, fg=FG_TEXT, relief="flat",
                  command=self._disconnect_selected_node).pack(side=tk.LEFT, padx=2)
        tk.Button(debug_bar, text="🗑️ Sil", bg=BG_CARD, fg=ACCENT_RED, relief="flat",
                  command=self._delete_selected_graph_node).pack(side=tk.LEFT, padx=2)

        tk.Button(debug_bar, text="📐 Otomatik Düzen (Layout)", bg=BG_CARD, fg=ACCENT_PURPLE, relief="flat",
                  command=self._auto_layout_graph).pack(side=tk.RIGHT, padx=10)
        self.snap_var = tk.BooleanVar(value=True)
        tk.Checkbutton(debug_bar, text="Grid 20px", variable=self.snap_var, bg=BG_PANEL, fg=FG_TEXT,
                       selectcolor=BG_CARD, activebackground=BG_PANEL).pack(side=tk.RIGHT, padx=4)

        # Split Center: Graph Canvas (Top) & Decision Console (Bottom)
        center_split = tk.PanedWindow(center_frame, orient=tk.VERTICAL, bg=BORDER_COLOR, sashwidth=4, bd=0)
        center_split.pack(fill=tk.BOTH, expand=True)

        graph_container = tk.Frame(center_split, bg=BG_DARK)
        center_split.add(graph_container, minsize=380)

        # Active Entity Top Banner
        self.banner_frame = tk.Frame(graph_container, bg="#080c14", height=24)
        self.banner_frame.pack(side=tk.TOP, fill=tk.X)
        self.banner_lbl = tk.Label(self.banner_frame, text="📌 Seçili Karakter: Taranıyor...", font=("Segoe UI", 8, "bold"), fg=ACCENT_GREEN, bg="#080c14")
        self.banner_lbl.pack(side=tk.LEFT, padx=10, pady=2)

        self.canvas_graph = tk.Canvas(graph_container, bg="#0d1117", bd=0, highlightthickness=0)
        self.canvas_graph.pack(fill=tk.BOTH, expand=True)

        self.canvas_graph.bind("<ButtonPress-1>", self._on_graph_click)
        self.canvas_graph.bind("<B1-Motion>", self._on_graph_drag)
        self.canvas_graph.bind("<ButtonRelease-1>", self._on_graph_release)
        self.canvas_graph.bind("<ButtonPress-3>", self._on_graph_pan_start)
        self.canvas_graph.bind("<B3-Motion>", self._on_graph_pan_drag)
        self.canvas_graph.bind("<ButtonRelease-3>", self._on_graph_pan_end)
        self.canvas_graph.bind("<MouseWheel>", self._on_graph_zoom)

        # Decision Log Console (Bottom of Center)
        log_frame = tk.Frame(center_split, bg=BG_PANEL)
        center_split.add(log_frame, minsize=140)

        l_bar = tk.Frame(log_frame, bg=BG_CARD, height=24)
        l_bar.pack(fill=tk.X)
        tk.Label(l_bar, text="📊 Karar Çıktı Günlüğü (Real-Time Decision Log)", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_CARD).pack(side=tk.LEFT, padx=10)
        tk.Button(l_bar, text="Temizle", font=("Segoe UI", 7), bg=BG_CARD, fg=FG_MUTED, relief="flat",
                  command=lambda: self.log_text.delete("1.0", tk.END)).pack(side=tk.RIGHT, padx=6)

        self.log_text = tk.Text(log_frame, bg="#080c12", fg=FG_TEXT, font=("Consolas", 8), bd=0, height=6)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # ---------------------------------------------------------------------
        # RIGHT COLUMN: Multi-Tab Inspector (Properties, Blackboard, Utility AI, Code)
        # ---------------------------------------------------------------------
        right_panel = tk.Frame(main_paned, bg=BG_PANEL, width=320)
        main_paned.add(right_panel, minsize=260)

        self.inspector_notebook = ttk.Notebook(right_panel)
        self.inspector_notebook.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # Tab 1: Node Inspector
        f_insp = ttk.Frame(self.inspector_notebook)
        self.inspector_notebook.add(f_insp, text="  Düğüm (Inspector)  ")
        self._build_node_inspector_tab(f_insp)

        # Tab 2: Blackboard Variable Watcher & Editor
        f_bb = ttk.Frame(self.inspector_notebook)
        self.inspector_notebook.add(f_bb, text="  Blackboard  ")
        self._build_blackboard_tab(f_bb)

        # Tab 3: Utility AI
        f_util = ttk.Frame(self.inspector_notebook)
        self.inspector_notebook.add(f_util, text="  Utility AI  ")
        self._build_utility_ai_tab(f_util)

        # Tab 4: Code Gen
        f_code = ttk.Frame(self.inspector_notebook)
        self.inspector_notebook.add(f_code, text="  SuraScript Kod  ")
        self._build_code_gen_tab(f_code)

        # Bottom Global Status Bar
        status_bar = tk.Frame(self.root, bg=BG_PANEL, height=24, bd=0, highlightthickness=1, highlightbackground=BORDER_COLOR)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_lbl = tk.Label(status_bar, text="Hazır. Toplam Düğüm: 0 | Zoom: %100", font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_PANEL)
        self.status_lbl.pack(side=tk.LEFT, padx=12, pady=2)

    # =========================================================================
    # NODE PALETTE METHODS
    # =========================================================================
    def _populate_palette_items(self):
        self.palette_items = [
            # Composites
            ("COMPOSITES (Bileşikler)", "Root", "Root (Kök Düğüm)", ACCENT_PURPLE),
            ("COMPOSITES (Bileşikler)", "Selector", "Selector (İlk Başarılı)", ACCENT_PURPLE),
            ("COMPOSITES (Bileşikler)", "Sequence", "Sequence (Sıralı İşlem)", ACCENT_PURPLE),
            ("COMPOSITES (Bileşikler)", "Parallel", "Parallel (Eşzamanlı)", ACCENT_PURPLE),
            ("COMPOSITES (Bileşikler)", "PrioritySelector", "Priority Selector", ACCENT_PURPLE),
            ("COMPOSITES (Bileşikler)", "DynamicSequence", "Dynamic Sequence", ACCENT_PURPLE),
            ("COMPOSITES (Bileşikler)", "RandomSelector", "Random Selector", ACCENT_PURPLE),
            ("COMPOSITES (Bileşikler)", "UtilitySelector", "Utility Selector (Skor Tabanlı)", ACCENT_PURPLE),
            ("COMPOSITES (Bileşikler)", "WeightedRandomSelector", "Weighted Random Selector", ACCENT_PURPLE),

            # Decorators
            ("DECORATORS (Dekoratörler)", "Inverter", "Inverter (Tersleyici)", ACCENT_ORANGE),
            ("DECORATORS (Dekoratörler)", "Repeater", "Repeater (Tekrarlayıcı)", ACCENT_ORANGE),
            ("DECORATORS (Dekoratörler)", "RetryUntilSuccess", "Retry Until Success", ACCENT_ORANGE),
            ("DECORATORS (Dekoratörler)", "Cooldown", "Cooldown (Bekleme Süresi)", ACCENT_ORANGE),
            ("DECORATORS (Dekoratörler)", "Timeout", "Timeout (Zaman Aşımı)", ACCENT_ORANGE),
            ("DECORATORS (Dekoratörler)", "ForceSuccess", "Force Success", ACCENT_ORANGE),
            ("DECORATORS (Dekoratörler)", "ForceFailure", "Force Failure", ACCENT_ORANGE),
            ("DECORATORS (Dekoratörler)", "ProbabilityDecorator", "Probability Gate (% Olasılık)", ACCENT_ORANGE),
            ("DECORATORS (Dekoratörler)", "LoopUntilDecorator", "Loop Until Status", ACCENT_ORANGE),

            # Perception & Sensors
            ("PERCEPTION & SENSORS (Algı)", "HearNoiseCondition", "Ses Duyuldu mu? (Noise)", ACCENT_GREEN),
            ("PERCEPTION & SENSORS (Algı)", "DetectPlayerProximityCondition", "Yakınlık Algısı (Proximity)", ACCENT_GREEN),
            ("PERCEPTION & SENSORS (Algı)", "SenseThreatLevelCondition", "Tehdit Seviyesi Kontrolü", ACCENT_GREEN),
            ("PERCEPTION & SENSORS (Algı)", "CheckTimeOfDayCondition", "Günün Saati Kontrolü", ACCENT_GREEN),
            ("PERCEPTION & SENSORS (Algı)", "CheckWeatherCondition", "Hava Durumu Kontrolü", ACCENT_GREEN),
            ("PERCEPTION & SENSORS (Algı)", "MemoryRecallCondition", "Hafıza / İz Hatırlama", ACCENT_GREEN),

            # Core Conditions (2D & 3D)
            ("CONDITIONS (Temel Koşullar)", "IsTargetSeenCondition", "Hedef Görünüyor mu?", ACCENT_GREEN),
            ("CONDITIONS (Temel Koşullar)", "IsTargetInRangeCondition", "Hedef Menzilde mi? (2D/3D)", ACCENT_GREEN),
            ("CONDITIONS (Temel Koşullar)", "IsHealthLowCondition", "Can Düşük mü?", ACCENT_GREEN),
            ("CONDITIONS (Temel Koşullar)", "HasLineOfSightCondition", "Görüş Hattı Net mi?", ACCENT_GREEN),
            ("CONDITIONS (Temel Koşullar)", "RandomChanceCondition", "Şans Olasılığı (% Chance)", ACCENT_GREEN),
            ("CONDITIONS (Temel Koşullar)", "CheckBlackboardCondition", "Blackboard Değeri Kontrolü", ACCENT_GREEN),

            # Combat & Tactics
            ("COMBAT & TACTICS (Savaş & Taktik)", "AimAtTargetAction", "Hedefe Nişan Al (Aim)", ACCENT_RED),
            ("COMBAT & TACTICS (Savaş & Taktik)", "RangedFireAction", "Uzak Menzil Ateş (Fire)", ACCENT_RED),
            ("COMBAT & TACTICS (Savaş & Taktik)", "MeleeComboAction", "Yakın Dövüş Kombo", ACCENT_RED),
            ("COMBAT & TACTICS (Savaş & Taktik)", "DodgeRollAction", "Takla / Kaçınma (Dodge)", ACCENT_RED),
            ("COMBAT & TACTICS (Savaş & Taktik)", "BlockShieldAction", "Kalkan / Blok Savunma", ACCENT_RED),
            ("COMBAT & TACTICS (Savaş & Taktik)", "FlankTargetAction", "Yan Cepheden Kuşat (Flank)", ACCENT_RED),
            ("COMBAT & TACTICS (Savaş & Taktik)", "ReloadWeaponAction", "Şarjör Değiştir (Reload)", ACCENT_RED),
            ("COMBAT & TACTICS (Savaş & Taktik)", "ThrowGrenadeAction", "El Bombası At (AOE)", ACCENT_RED),

            # Driving & Traffic AI
            ("DRIVING & TRAFFIC AI (Sürüş)", "ObeyTrafficLightCondition", "Trafik Işığı Kontrolü", ACCENT_GREEN),
            ("DRIVING & TRAFFIC AI (Sürüş)", "BrakeForObstacleCondition", "Ön Engel Sensörü (Fren)", ACCENT_GREEN),
            ("DRIVING & TRAFFIC AI (Sürüş)", "FollowRoadLaneAction", "Şeridi Takip Et (Lane)", ACCENT_CYAN),
            ("DRIVING & TRAFFIC AI (Sürüş)", "OvertakeVehicleAction", "Araç Solla (Overtake)", ACCENT_CYAN),
            ("DRIVING & TRAFFIC AI (Sürüş)", "ParkVehicleAction", "Aracı Park Et (Park)", ACCENT_CYAN),
            ("DRIVING & TRAFFIC AI (Sürüş)", "SwerveAvoidAction", "Ani Kaçış Manevrası", ACCENT_CYAN),
            ("DRIVING & TRAFFIC AI (Sürüş)", "SignalTurnAction", "Sinyal Yak (Turn Signal)", ACCENT_CYAN),

            # Social, Trade & Needs
            ("SOCIAL & NEEDS (Sosyal & İhtiyaç)", "FleeCrowdPanicCondition", "Kalabalık Paniği Algısı", ACCENT_GREEN),
            ("SOCIAL & NEEDS (Sosyal & İhtiyaç)", "GreetPlayerAction", "Oyuncuyu Selamla (Greet)", "#e879f9"),
            ("SOCIAL & NEEDS (Sosyal & İhtiyaç)", "StartDialogueAction", "Diyalog Başlat (Dialogue)", "#e879f9"),
            ("SOCIAL & NEEDS (Sosyal & İhtiyaç)", "TradeOfferAction", "Ticaret / Takas Sun (Trade)", "#e879f9"),
            ("SOCIAL & NEEDS (Sosyal & İhtiyaç)", "GiveQuestAction", "Görev Ver (Quest)", "#e879f9"),
            ("SOCIAL & NEEDS (Sosyal & İhtiyaç)", "WorkAtStationAction", "İstasyon / İşte Çalış", "#e879f9"),
            ("SOCIAL & NEEDS (Sosyal & İhtiyaç)", "RestSleepAction", "Dinlen / Uyu (Rest)", "#e879f9"),
            ("SOCIAL & NEEDS (Sosyal & İhtiyaç)", "EatDrinkAction", "Yemek Ye / İçecek İç", "#e879f9"),

            # Squad & Swarm Coordination
            ("SQUAD & SWARM (Takım Ağı)", "BroadcastAlertAction", "Takım Alarmı Yayınla", "#38bdf8"),
            ("SQUAD & SWARM (Takım Ağı)", "FormSquadFormationAction", "Takım Formasyonu Kur", "#38bdf8"),
            ("SQUAD & SWARM (Takım Ağı)", "CallBackupAction", "Takviye Güç Çağır", "#38bdf8"),
            ("SQUAD & SWARM (Takım Ağı)", "ShareBlackboardTargetAction", "Hedefi Takımla Paylaş", "#38bdf8"),
            ("SQUAD & SWARM (Takım Ağı)", "AssignRoleAction", "Taktik Rol Ata", "#38bdf8"),
            ("SQUAD & SWARM (Takım Ağı)", "HoldPositionAction", "Pozisyonu Koru", "#38bdf8"),
            ("SQUAD & SWARM (Takım Ağı)", "EscortVipAction", "VIP Eskort Koruması", "#38bdf8"),

            # Core Actions (2D & 3D)
            ("ACTIONS (Temel Eylemler)", "MoveToTargetAction", "Hedefe İlerle (2D/3D)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "FollowTargetAction", "Hedefi Takip Et (Follow)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "PatrolAction", "Devriye Gez (Patrol 2D/3D)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "AttackAction", "Saldır (Attack)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "FleeAction", "Tehditten Kaç (Flee)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "PlayAnimationAction", "Animasyon Oynat (Sprite/3D)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "RotateTowardsAction", "Hedefe Dön (Rotate 2D/3D)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "WaitAction", "Bekle (Wait Timer)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "SetBlackboardAction", "Blackboard Yaz (SetBB)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "TakeCoverAction", "Siper Al (Take Cover)", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "InteractAction", "Etkileşime Gir", ACCENT_BLUE),
            ("ACTIONS (Temel Eylemler)", "PlaySoundAction", "Ses Efekti Çal", ACCENT_BLUE),
        ]

    def _render_palette_buttons(self, filter_query: str = ""):
        for widget in self.palette_inner.winfo_children():
            widget.destroy()

        current_cat = None
        query = filter_query.lower().strip()

        for cat, node_type, name, color in self.palette_items:
            if query and (query not in node_type.lower() and query not in name.lower() and query not in cat.lower()):
                continue

            if cat != current_cat:
                current_cat = cat
                tk.Label(self.palette_inner, text=cat, font=("Segoe UI", 8, "bold"), fg=FG_MUTED, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(8, 2))

            btn = tk.Button(self.palette_inner, text=f"＋ {name}", bg=BG_CARD, fg=color, font=("Segoe UI", 8),
                            anchor="w", relief="flat", padx=8, pady=3,
                            command=lambda nt=node_type, nm=name: self._add_graph_node(nt, nm))
            btn.pack(fill=tk.X, padx=10, pady=1)

    def _filter_palette(self):
        q = self.palette_search_var.get()
        self._render_palette_buttons(filter_query=q)

    # =========================================================================
    # RIGHT PANEL TABS (INSPECTOR, BLACKBOARD, UTILITY, CODE)
    # =========================================================================
    def _build_node_inspector_tab(self, parent):
        frame = tk.Frame(parent, bg=BG_PANEL)
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        self.insp_type_badge = tk.Label(frame, text="Düğüm Seçilmedi", font=("Segoe UI", 10, "bold"), fg=FG_MUTED, bg=BG_PANEL)
        self.insp_type_badge.pack(anchor="w", pady=(0, 4))

        tk.Label(frame, text="Düğüm Başlığı (Adı):", bg=BG_PANEL, fg=FG_TEXT, font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 2))
        self.insp_name_var = tk.StringVar()
        tk.Entry(frame, textvariable=self.insp_name_var, bg=BG_CARD, fg=FG_TEXT, insertbackground="white", bd=0, font=("Segoe UI", 9)).pack(fill=tk.X, pady=2)

        tk.Label(frame, text="Parametreler:", font=("Segoe UI", 8, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", pady=(10, 4))
        self.param_box = tk.Frame(frame, bg=BG_CARD, bd=0, highlightthickness=1, highlightbackground=BORDER_COLOR)
        self.param_box.pack(fill=tk.BOTH, expand=True, pady=4)

        self.param_entries: Dict[str, tk.StringVar] = {}

        btn_apply = tk.Button(frame, text="💾 Parametreleri Güncelle", bg="#238636", fg="white", font=("Segoe UI", 9, "bold"),
                              relief="flat", pady=4, command=self._apply_inspector_to_node)
        btn_apply.pack(fill=tk.X, pady=(8, 2))

    def _build_blackboard_tab(self, parent):
        frame = tk.Frame(parent, bg=BG_PANEL)
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        tk.Label(frame, text="Canlı Değişken İzleyici (Variable Watcher)", font=("Segoe UI", 9, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(anchor="w", pady=(0, 4))

        add_box = tk.Frame(frame, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER_COLOR)
        add_box.pack(fill=tk.X, pady=(2, 6))

        self.new_bb_key = tk.StringVar(value="my_var")
        self.new_bb_val = tk.StringVar(value="10.0")
        tk.Entry(add_box, textvariable=self.new_bb_key, width=10, bg=BG_CARD, fg=FG_TEXT, bd=0).pack(side=tk.LEFT, padx=4, pady=4)
        tk.Entry(add_box, textvariable=self.new_bb_val, width=8, bg=BG_CARD, fg=FG_TEXT, bd=0).pack(side=tk.LEFT, padx=4, pady=4)

        tk.Button(add_box, text="＋ Ekle", bg="#238636", fg="white", font=("Segoe UI", 8), relief="flat",
                  command=self._add_blackboard_key).pack(side=tk.RIGHT, padx=4, pady=2)

        columns = ("key", "val")
        self.bb_tree = ttk.Treeview(frame, columns=columns, show="headings", height=14)
        self.bb_tree.heading("key", text="Değişken Adı")
        self.bb_tree.heading("val", text="Canlı Değer")
        self.bb_tree.column("key", width=110)
        self.bb_tree.column("val", width=110)
        self.bb_tree.pack(fill=tk.BOTH, expand=True, pady=4)

        self._refresh_blackboard_tree()

    def _build_utility_ai_tab(self, parent):
        frame = tk.Frame(parent, bg=BG_PANEL)
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        tk.Label(frame, text="Utility AI & Karar Eğrileri", font=("Segoe UI", 9, "bold"), fg=ACCENT_PURPLE, bg=BG_PANEL).pack(anchor="w", pady=(0, 4))
        tk.Label(frame, text="Aksiyonların ağırlık ve ihtiyaç skorları:", font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_PANEL).pack(anchor="w")

        self.util_list = tk.Listbox(frame, bg=BG_CARD, fg=FG_TEXT, selectbackground=ACCENT_PURPLE, bd=0, height=8)
        self.util_list.pack(fill=tk.X, pady=6)
        self.util_list.insert(tk.END, "• Saldır (AttackAction) -> Fayda: 0.88")
        self.util_list.insert(tk.END, "• Siper Al (TakeCover)   -> Fayda: 0.62")
        self.util_list.insert(tk.END, "• Kaç (FleeAction)       -> Fayda: 0.15")
        self.util_list.insert(tk.END, "• Devriye (PatrolAction) -> Fayda: 0.05")

        tk.Label(frame, text="Yanıt Eğrisi Tipi (Response Curve):", font=("Segoe UI", 8, "bold"), fg=FG_TEXT, bg=BG_PANEL).pack(anchor="w", pady=(8, 2))
        self.curve_combo = ttk.Combobox(frame, values=["Linear (Doğrusal)", "Logistic (S-Curve)", "Exponential (Üstel)", "Step (Basamak)"], state="readonly")
        self.curve_combo.current(1)
        self.curve_combo.pack(fill=tk.X, pady=2)

    def _build_code_gen_tab(self, parent):
        frame = tk.Frame(parent, bg=BG_PANEL)
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        tk.Label(frame, text="SuraScript Dot-Notation Çıktısı", font=("Segoe UI", 9, "bold"), fg=ACCENT_GREEN, bg=BG_PANEL).pack(anchor="w", pady=(0, 4))

        self.code_text = tk.Text(frame, bg="#0a0e14", fg="#39c5bb", font=("Consolas", 8), bd=0)
        self.code_text.pack(fill=tk.BOTH, expand=True, pady=4)

        btn_box = tk.Frame(frame, bg=BG_PANEL)
        btn_box.pack(fill=tk.X, pady=4)
        tk.Button(btn_box, text="📋 Panoya Kopyala", bg=BG_CARD, fg=FG_TEXT, relief="flat", command=self._copy_code_to_clipboard).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        tk.Button(btn_box, text="💾 Dosyaya Kaydet", bg=BG_CARD, fg=FG_TEXT, relief="flat", command=self._save_code_to_file).pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(2, 0))

    # =========================================================================
    # GRAPH CANVAS RENDERING & USER INTERACTIONS
    # =========================================================================
    def _add_graph_node(self, node_type: str, name: str) -> str:
        self._record_undo()
        node_id = f"{node_type}_{int(time.time()*1000) % 100000}"
        x = 240.0 + (len(self.graph_nodes) % 5) * 40.0
        y = 120.0 + (len(self.graph_nodes) % 5) * 40.0

        if self.grid_snap:
            x = round(x / self.grid_size) * self.grid_size
            y = round(y / self.grid_size) * self.grid_size

        node = VisualGraphNode(node_id, node_type, name, x, y)

        if node_type == "WaitAction":
            node.params["duration"] = 2.0
        elif node_type == "MoveToTargetAction":
            node.params["target_key"] = "target_pos"
            node.params["arrival_dist"] = 1.5
        elif node_type == "IsTargetInRangeCondition":
            node.params["target_key"] = "target_pos"
            node.params["max_range"] = 5.0
        elif node_type == "AttackAction":
            node.params["damage"] = 20.0
            node.params["cooldown"] = 1.5
        elif node_type == "FleeAction":
            node.params["threat_key"] = "threat_pos"
            node.params["safe_dist"] = 20.0
        elif node_type == "CheckBlackboardCondition":
            node.params["key"] = "target_seen"
            node.params["expected_value"] = True
        elif node_type == "ProbabilityDecorator":
            node.params["probability"] = 0.75
        elif node_type == "LoopUntilDecorator":
            node.params["max_loops"] = 3
            node.params["target_status"] = "SUCCESS"
        else:
            reg_cls = NODE_REGISTRY.get(node_type)
            if reg_cls is not None and hasattr(reg_cls, "DEFAULT_PARAMS"):
                node.params.update(dict(getattr(reg_cls, "DEFAULT_PARAMS")))

        self.graph_nodes[node_id] = node
        self.selected_node_id = node_id
        self._update_inspector_for_node(node)
        self._redraw_graph()
        self._log_decision(f"＋ Yeni düğüm eklendi: {name} [{node_id}]")
        return node_id

    def _load_tree_data_into_canvas(self, tree_data: Dict[str, Any]):
        """Loads a behavior tree JSON dictionary into the canvas."""
        self._record_undo()
        self.graph_nodes.clear()
        for nd in tree_data.get("nodes", []):
            node = VisualGraphNode(nd["id"], nd["type"], nd["name"], nd["x"], nd["y"])
            node.parent_id = nd.get("parent")
            node.children_ids = list(nd.get("children", []))
            node.params = dict(nd.get("params", {}))
            self.graph_nodes[nd["id"]] = node

        if "blackboard" in tree_data and isinstance(tree_data["blackboard"], dict):
            self.blackboard.from_dict(tree_data["blackboard"])
            self._refresh_blackboard_tree()

        self._auto_layout_graph()
        self._redraw_graph()
        self._generate_surascript_code()

    def _redraw_graph(self):
        c = self.canvas_graph
        c.delete("all")
        w = c.winfo_width() or 800
        h = c.winfo_height() or 600

        # Draw Grid
        grid_s = int(self.grid_size * self.zoom_level)
        if grid_s >= 8:
            ox = int(self.pan_offset[0] % grid_s)
            oy = int(self.pan_offset[1] % grid_s)
            for gx in range(ox, w, grid_s):
                c.create_line(gx, 0, gx, h, fill="#121820", width=1)
            for gy in range(oy, h, grid_s):
                c.create_line(0, gy, w, gy, fill="#121820", width=1)

        # Draw Bezier Connection Lines (Parent -> Children)
        for nid, node in self.graph_nodes.items():
            for cid in node.children_ids:
                child = self.graph_nodes.get(cid)
                if not child:
                    continue
                p_x1 = self.pan_offset[0] + (node.x + node.width * 0.5) * self.zoom_level
                p_y1 = self.pan_offset[1] + (node.y + node.height) * self.zoom_level
                c_x2 = self.pan_offset[0] + (child.x + child.width * 0.5) * self.zoom_level
                c_y2 = self.pan_offset[1] + child.y * self.zoom_level

                mid_y = (p_y1 + c_y2) * 0.5
                wire_color = ACCENT_CYAN if (node.status == NodeStatus.SUCCESS and child.status == NodeStatus.SUCCESS) else "#3a4454"
                wire_w = max(2, int(2.5 * self.zoom_level))

                c.create_line(p_x1, p_y1, p_x1, mid_y, c_x2, mid_y, c_x2, c_y2,
                              fill=wire_color, width=wire_w, smooth=True, arrow=tk.LAST, arrowshape=(8, 10, 4))

        # Draw Nodes
        for nid, node in self.graph_nodes.items():
            nx = self.pan_offset[0] + node.x * self.zoom_level
            ny = self.pan_offset[1] + node.y * self.zoom_level
            nw = node.width * self.zoom_level
            nh = node.height * self.zoom_level

            is_sel = (nid == self.selected_node_id)
            outline_col = GLOW_SELECTED if is_sel else node.get_status_glow()
            outline_w = 3 if is_sel or node.is_active else 1

            c.create_rectangle(nx, ny, nx + nw, ny + nh, fill=BG_CARD, outline=outline_col, width=outline_w, tags=(f"node_{nid}", "node"))

            hdr_h = 24 * self.zoom_level
            c.create_rectangle(nx, ny, nx + nw, ny + hdr_h, fill=node.get_header_color(), outline="", tags=(f"node_{nid}", "node"))

            f_size = max(7, int(8 * self.zoom_level))
            c.create_text(nx + 8 * self.zoom_level, ny + hdr_h * 0.5, text=node.node_type,
                          font=("Segoe UI", f_size, "bold"), fill="#ffffff", anchor="w", tags=(f"node_{nid}", "node"))

            title_f_size = max(8, int(9 * self.zoom_level))
            c.create_text(nx + 8 * self.zoom_level, ny + hdr_h + 16 * self.zoom_level, text=node.name,
                          font=("Segoe UI", title_f_size), fill=FG_TEXT, anchor="w", tags=(f"node_{nid}", "node"))

            # Status Icon Dot
            dot_r = 5 * self.zoom_level
            dot_x = nx + nw - 14 * self.zoom_level
            dot_y = ny + hdr_h * 0.5
            dot_color = "#484f58"
            if node.status == NodeStatus.SUCCESS:
                dot_color = GLOW_SUCCESS
            elif node.status == NodeStatus.RUNNING:
                dot_color = GLOW_RUNNING
            elif node.status == NodeStatus.FAILURE and node.is_active:
                dot_color = GLOW_FAILURE

            c.create_oval(dot_x - dot_r, dot_y - dot_r, dot_x + dot_r, dot_y + dot_r, fill=dot_color, outline="#ffffff", width=1)

            if node.params:
                p_text = ", ".join(f"{k}:{v}" for k, v in list(node.params.items())[:1])
                c.create_text(nx + 8 * self.zoom_level, ny + nh - 12 * self.zoom_level, text=p_text,
                              font=("Segoe UI", max(6, int(7 * self.zoom_level))), fill=FG_MUTED, anchor="w", tags=(f"node_{nid}", "node"))

        self._draw_minimap(c, w, h)
        self._update_status_bar()

    def _draw_minimap(self, c: tk.Canvas, w: int, h: int):
        if not self.graph_nodes:
            return
        mm_w, mm_h = 140, 100
        mm_x = w - mm_w - 12
        mm_y = h - mm_h - 12

        c.create_rectangle(mm_x, mm_y, mm_x + mm_w, mm_y + mm_h, fill=BG_DARK, outline=BORDER_COLOR, width=1)
        c.create_text(mm_x + 6, mm_y + 8, text="MiniMap", font=("Segoe UI", 7), fill=FG_MUTED, anchor="w")

        min_x = min(n.x for n in self.graph_nodes.values())
        max_x = max(n.x + n.width for n in self.graph_nodes.values())
        min_y = min(n.y for n in self.graph_nodes.values())
        max_y = max(n.y + n.height for n in self.graph_nodes.values())

        span_x = max(max_x - min_x, 100.0)
        span_y = max(max_y - min_y, 100.0)
        scale = min((mm_w - 20) / span_x, (mm_h - 24) / span_y)

        for n in self.graph_nodes.values():
            dot_x = mm_x + 10 + (n.x - min_x) * scale
            dot_y = mm_y + 16 + (n.y - min_y) * scale
            c.create_rectangle(dot_x, dot_y, dot_x + 6, dot_y + 3, fill=n.get_header_color(), outline="")

    # =========================================================================
    # MOUSE EVENT HANDLERS
    # =========================================================================
    def _on_graph_click(self, event):
        wx = (event.x - self.pan_offset[0]) / self.zoom_level
        wy = (event.y - self.pan_offset[1]) / self.zoom_level

        clicked_node_id = None
        for nid, node in reversed(list(self.graph_nodes.items())):
            if node.x <= wx <= node.x + node.width and node.y <= wy <= node.y + node.height:
                clicked_node_id = nid
                break

        if self.connecting_parent_id:
            if clicked_node_id and clicked_node_id != self.connecting_parent_id:
                p_node = self.graph_nodes[self.connecting_parent_id]
                c_node = self.graph_nodes[clicked_node_id]
                if clicked_node_id not in p_node.children_ids:
                    self._record_undo()
                    p_node.children_ids.append(clicked_node_id)
                    c_node.parent_id = self.connecting_parent_id
                    self._log_decision(f"🔗 Bağlandı: {p_node.name} ➔ {c_node.name}")
            self.connecting_parent_id = None
            self._redraw_graph()
            return

        if clicked_node_id:
            self.selected_node_id = clicked_node_id
            self.drag_node_id = clicked_node_id
            self.drag_offset = (wx - self.graph_nodes[clicked_node_id].x, wy - self.graph_nodes[clicked_node_id].y)
            self._update_inspector_for_node(self.graph_nodes[clicked_node_id])
        else:
            self.selected_node_id = None

        self._redraw_graph()

    def _on_graph_drag(self, event):
        if self.drag_node_id and self.drag_node_id in self.graph_nodes:
            wx = (event.x - self.pan_offset[0]) / self.zoom_level
            wy = (event.y - self.pan_offset[1]) / self.zoom_level
            node = self.graph_nodes[self.drag_node_id]
            new_x = wx - self.drag_offset[0]
            new_y = wy - self.drag_offset[1]

            if self.snap_var.get():
                new_x = round(new_x / self.grid_size) * self.grid_size
                new_y = round(new_y / self.grid_size) * self.grid_size

            node.x = new_x
            node.y = new_y
            self._schedule_graph_redraw()

    def _on_graph_release(self, event):
        self.drag_node_id = None

    def _on_graph_pan_start(self, event):
        self.is_panning = True
        self.pan_start = (event.x, event.y)

    def _on_graph_pan_drag(self, event):
        if self.is_panning:
            dx = event.x - self.pan_start[0]
            dy = event.y - self.pan_start[1]
            self.pan_start = (event.x, event.y)
            self.pan_offset[0] += dx
            self.pan_offset[1] += dy
            self._schedule_graph_redraw()

    def _schedule_graph_redraw(self):
        if self._graph_redraw_job is not None:
            return
        try:
            self._graph_redraw_job = self.root.after_idle(self._flush_graph_redraw)
        except Exception:
            self._redraw_graph()

    def _flush_graph_redraw(self):
        self._graph_redraw_job = None
        self._redraw_graph()

    def _on_graph_pan_end(self, event):
        self.is_panning = False

    def _on_graph_zoom(self, event):
        scale_factor = 1.15 if event.delta > 0 else 0.85
        new_zoom = max(0.4, min(2.5, self.zoom_level * scale_factor))
        self.zoom_level = new_zoom
        self._redraw_graph()

    def _start_connecting_node(self):
        if not self.selected_node_id:
            messagebox.showinfo("Bağlantı", "Lütfen önce ebeveyn (üst) düğümü seçin.")
            return
        self.connecting_parent_id = self.selected_node_id
        messagebox.showinfo("Bağlantı Modu", f"Ebeveyn seçildi: {self.graph_nodes[self.selected_node_id].name}\nŞimdi bağlamak istediğiniz alt düğüme tıklayın.")

    def _disconnect_selected_node(self):
        if not self.selected_node_id:
            return
        self._record_undo()
        node = self.graph_nodes[self.selected_node_id]
        if node.parent_id and node.parent_id in self.graph_nodes:
            parent = self.graph_nodes[node.parent_id]
            if node.node_id in parent.children_ids:
                parent.children_ids.remove(node.node_id)
        node.parent_id = None
        self._redraw_graph()
        self._log_decision(f"❌ Bağlantı kesildi: {node.name}")

    def _delete_selected_graph_node(self):
        if not self.selected_node_id:
            return
        self._record_undo()
        nid = self.selected_node_id
        node = self.graph_nodes.pop(nid, None)
        if node:
            if node.parent_id and node.parent_id in self.graph_nodes:
                p = self.graph_nodes[node.parent_id]
                if nid in p.children_ids:
                    p.children_ids.remove(nid)
            for cid in node.children_ids:
                if cid in self.graph_nodes:
                    self.graph_nodes[cid].parent_id = None
            self.selected_node_id = None
            self._redraw_graph()
            self._log_decision(f"🗑️ Düğüm silindi: {node.name}")

    def _auto_layout_graph(self):
        if not self.graph_nodes:
            return
        self._record_undo()

        roots = [n for n in self.graph_nodes.values() if n.parent_id is None]
        if not roots:
            roots = list(self.graph_nodes.values())[:1]

        level_h = 110.0
        sibling_w = 195.0

        def layout_subtree(n: VisualGraphNode, x_left: float, y_top: float) -> float:
            n.y = y_top
            if not n.children_ids:
                n.x = x_left
                return x_left + sibling_w

            cur_x = x_left
            for cid in n.children_ids:
                if cid in self.graph_nodes:
                    cur_x = layout_subtree(self.graph_nodes[cid], cur_x, y_top + level_h)

            first_c = self.graph_nodes[n.children_ids[0]]
            last_c = self.graph_nodes[n.children_ids[-1]]
            n.x = (first_c.x + last_c.x) * 0.5
            return max(cur_x, n.x + sibling_w)

        cur_root_x = 100.0
        for r in roots:
            cur_root_x = layout_subtree(r, cur_root_x, 60.0) + 40.0

        self.pan_offset = [60.0, 40.0]
        self._redraw_graph()
        self._log_decision("📐 Ağaç hiyerarşik olarak düzenlendi.")

    def _clear_canvas(self, confirm: bool = False):
        if confirm and self.graph_nodes:
            if not messagebox.askyesno("Tuvali Temizle", "Tüm davranış ağacı silinecek. Emin misiniz?"):
                return
        self._record_undo()
        self.graph_nodes.clear()
        self.selected_node_id = None
        self._redraw_graph()
        self._log_decision("🧹 Tuval temizlendi.")

    # =========================================================================
    # LIVE SIMULATION & DEBUGGER
    # =========================================================================
    def _toggle_simulation(self):
        self.sim_active = not self.sim_active
        if self.sim_active:
            self.btn_sim_play.config(text="⏸️ Duraklat", bg=ACCENT_ORANGE)
            self.sim_status_lbl.config(text="[ÇALIŞIYOR]", fg=ACCENT_GREEN)
            self._run_sim_step()
            self._log_decision("▶️ Canlı Simülasyon döngüsü başlatıldı.")
        else:
            self.btn_sim_play.config(text="▶️ Çalıştır", bg="#238636")
            self.sim_status_lbl.config(text="[DURAKLATILDI]", fg=ACCENT_ORANGE)
            if self.sim_timer:
                self.root.after_cancel(self.sim_timer)
                self.sim_timer = None
            self._log_decision("⏸️ Canlı Simülasyon duraklatıldı.")

    def _run_sim_step(self):
        if not self.sim_active:
            return
        self._step_simulation_tick()
        delay_ms = int(1000 / (1.5 * self.sim_speed))
        self.sim_timer = self.root.after(delay_ms, self._run_sim_step)

    def _step_simulation_tick(self):
        self.tick_counter += 1
        root_nodes = [n for n in self.graph_nodes.values() if n.node_type == "Root" or n.parent_id is None]
        if not root_nodes:
            self._log_decision(f"[Tick #{self.tick_counter}] Ağaçta kök (Root) düğüm bulunamadı.")
            return

        active_root = root_nodes[0]
        for n in self.graph_nodes.values():
            n.is_active = False

        status = self._evaluate_visual_node(active_root)
        self._redraw_graph()
        self._refresh_blackboard_tree()
        self._log_decision(f"[Tick #{self.tick_counter}] {active_root.name} ➔ {status.value}")

    def _evaluate_visual_node(self, node: VisualGraphNode) -> NodeStatus:
        node.is_active = True
        node.last_tick_time = time.time()

        if node.node_type in ["Selector", "PrioritySelector", "UtilitySelector", "WeightedRandomSelector"]:
            for cid in node.children_ids:
                if cid in self.graph_nodes:
                    c_status = self._evaluate_visual_node(self.graph_nodes[cid])
                    if c_status in (NodeStatus.SUCCESS, NodeStatus.RUNNING):
                        node.status = c_status
                        return c_status
            node.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        elif node.node_type in ["Sequence", "DynamicSequence", "Parallel"]:
            for cid in node.children_ids:
                if cid in self.graph_nodes:
                    c_status = self._evaluate_visual_node(self.graph_nodes[cid])
                    if c_status in (NodeStatus.FAILURE, NodeStatus.RUNNING):
                        node.status = c_status
                        return c_status
            node.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS

        elif node.node_type == "Inverter":
            if node.children_ids and node.children_ids[0] in self.graph_nodes:
                child = self.graph_nodes[node.children_ids[0]]
                st = self._evaluate_visual_node(child)
                node.status = NodeStatus.FAILURE if st == NodeStatus.SUCCESS else (NodeStatus.SUCCESS if st == NodeStatus.FAILURE else NodeStatus.RUNNING)
                return node.status
            node.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        elif node.node_type in ["ProbabilityDecorator", "LoopUntilDecorator", "Repeater", "RetryUntilSuccess", "Cooldown", "Timeout", "ForceSuccess", "ForceFailure"]:
            if node.node_type == "ProbabilityDecorator" and random.random() > float(node.params.get("probability", 0.75)):
                node.status = NodeStatus.FAILURE
                return NodeStatus.FAILURE
            if node.children_ids and node.children_ids[0] in self.graph_nodes:
                st = self._evaluate_visual_node(self.graph_nodes[node.children_ids[0]])
                if node.node_type == "ForceSuccess":
                    st = NodeStatus.SUCCESS
                elif node.node_type == "ForceFailure":
                    st = NodeStatus.FAILURE
                node.status = st
                return st
            node.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        elif "Condition" in node.node_type:
            if node.node_type == "IsTargetSeenCondition":
                val = bool(self.blackboard.get_value("target_seen", True))
                node.status = NodeStatus.SUCCESS if val else NodeStatus.FAILURE
            elif node.node_type == "IsTargetInRangeCondition":
                max_r = float(node.params.get("max_range", 5.0))
                node.status = NodeStatus.SUCCESS if max_r >= 4.0 else NodeStatus.FAILURE
            elif node.node_type == "IsHealthLowCondition":
                hp = float(self.blackboard.get_value("health", 100.0))
                node.status = NodeStatus.SUCCESS if hp < 30.0 else NodeStatus.FAILURE
            else:
                reg_cls = NODE_REGISTRY.get(node.node_type)
                if reg_cls is not None and issubclass(reg_cls, ParametricBehaviorNode):
                    rt_node = reg_cls(params=node.params, name=node.name)
                    node.status = rt_node.tick(None, self.blackboard, 0.016)
                else:
                    node.status = NodeStatus.SUCCESS
            return node.status

        else:
            reg_cls = NODE_REGISTRY.get(node.node_type)
            if reg_cls is not None and issubclass(reg_cls, ParametricBehaviorNode):
                rt_node = reg_cls(params=node.params, name=node.name)
                node.status = rt_node.tick(None, self.blackboard, 0.016)
                return node.status
            node.status = random.choice([NodeStatus.SUCCESS, NodeStatus.RUNNING])
            return node.status

    def _reset_tree_status(self):
        for n in self.graph_nodes.values():
            n.status = NodeStatus.FAILURE
            n.is_active = False
        self._redraw_graph()
        self._log_decision("🔄 Düğüm durumları sıfırlandı.")

    # =========================================================================
    # 2D & 3D TEMPLATES LIBRARY
    # =========================================================================
    def _on_template_load_clicked(self):
        idx = self.template_combo.current()
        keys = [
            "racer_2d", "patrol_2d", "chaser_2d", "flee_2d",
            "guard_3d", "boss_3d", "civilian_3d", "companion_3d", "assassin_3d", "healer_3d",
            "combat_tactician", "city_civilian", "traffic_driver", "merchant_quest"
        ]
        target = keys[idx] if idx < len(keys) else "patrol_2d"
        self._load_template(target)

    def _load_template(self, template_key: str):
        self._record_undo()
        self.graph_nodes.clear()

        # --------------------- 2D Templates ---------------------
        if template_key == "racer_2d":
            r = self._add_graph_node("Root", "2D Racer AI Root")
            sel = self._add_graph_node("PrioritySelector", "Nitro or Sprint")
            seq_nitro = self._add_graph_node("Sequence", "Nitro Hücumu")
            cond_seen = self._add_graph_node("IsTargetInRangeCondition", "Hedef Önde mi?")
            act_nitro = self._add_graph_node("MoveToTargetAction", "Nitro Ateşle (2D Push)")
            act_cruise = self._add_graph_node("PatrolAction", "Şeritte Hızlı İlerle")

            self._connect(r, sel)
            self._connect(sel, seq_nitro)
            self._connect(seq_nitro, cond_seen)
            self._connect(seq_nitro, act_nitro)
            self._connect(sel, act_cruise)

        elif template_key == "patrol_2d":
            r = self._add_graph_node("Root", "2D Düşman Devriye Kökü")
            sel = self._add_graph_node("Selector", "Saldır ya da Gez")
            combat_seq = self._add_graph_node("Sequence", "Oyuncuya Saldır")
            cond_seen = self._add_graph_node("IsTargetSeenCondition", "Oyuncu Göründü mü?")
            act_chase = self._add_graph_node("FollowTargetAction", "Oyuncuyu Takip Et")
            act_atk = self._add_graph_node("AttackAction", "Mermi Ateşle")
            act_pat = self._add_graph_node("PatrolAction", "2D Platform Devriyesi")

            self._connect(r, sel)
            self._connect(sel, combat_seq)
            self._connect(combat_seq, cond_seen)
            self._connect(combat_seq, act_chase)
            self._connect(combat_seq, act_atk)
            self._connect(sel, act_pat)

        elif template_key == "chaser_2d":
            r = self._add_graph_node("Root", "2D Takipçi AI Kökü")
            sel = self._add_graph_node("Selector", "A* Takip")
            act_follow = self._add_graph_node("FollowTargetAction", "A* ile Hedefe Koş")
            act_wait = self._add_graph_node("WaitAction", "Etrafı Kolaçan Et")
            self._connect(r, sel)
            self._connect(sel, act_follow)
            self._connect(sel, act_wait)

        elif template_key == "flee_2d":
            r = self._add_graph_node("Root", "2D Kaçan Canavar")
            sel = self._add_graph_node("Selector", "Hayatta Kalma")
            act_flee = self._add_graph_node("FleeAction", "Tehditten 2D Kaç")
            self._connect(r, sel)
            self._connect(sel, act_flee)

        # --------------------- 3D Templates ---------------------
        elif template_key == "boss_3d":
            r = self._add_graph_node("Root", "3D Boss AI Root")
            sel = self._add_graph_node("Selector", "Faz Seçici")
            rage_seq = self._add_graph_node("Sequence", "Öfke Fazı (Enrage)")
            cond_hp = self._add_graph_node("IsHealthLowCondition", "Can <%30 mu?")
            act_shout = self._add_graph_node("PlayAnimationAction", "Kükreme & Alan Hasarı")
            act_atk = self._add_graph_node("AttackAction", "Süper Saldırı")
            norm_seq = self._add_graph_node("Sequence", "Standart Dövüş")
            act_chase = self._add_graph_node("MoveToTargetAction", "3D Navmesh ile İlerle")

            self._connect(r, sel)
            self._connect(sel, rage_seq)
            self._connect(rage_seq, cond_hp)
            self._connect(rage_seq, act_shout)
            self._connect(rage_seq, act_atk)
            self._connect(sel, norm_seq)
            self._connect(norm_seq, act_chase)

        elif template_key == "civilian_3d":
            r = self._add_graph_node("Root", "3D Köylü AI")
            sel = self._add_graph_node("Selector", "Sivil Rutin")
            act_flee = self._add_graph_node("FleeAction", "Tehlikeden Kaç")
            act_wander = self._add_graph_node("PatrolAction", "Köy Meydanında Dolaş")
            self._connect(r, sel)
            self._connect(sel, act_flee)
            self._connect(sel, act_wander)

        elif template_key == "combat_tactician":
            r = self._add_graph_node("Root", "Mega Taktik Savaş Ağı")
            usel = self._add_graph_node("UtilitySelector", "Taktik Karar Merkezi")
            squad_seq = self._add_graph_node("Sequence", "Takım Koordinasyonu")
            cond_seen = self._add_graph_node("IsTargetSeenCondition", "Hedef Görüşte mi?")
            act_alert = self._add_graph_node("BroadcastAlertAction", "Takımı Uyar")
            act_share = self._add_graph_node("ShareBlackboardTargetAction", "Hedefi Paylaş")
            act_flank = self._add_graph_node("FlankTargetAction", "Kanattan Kuşat")
            ranged_seq = self._add_graph_node("Sequence", "Menzilli Çatışma")
            cond_los = self._add_graph_node("HasLineOfSightCondition", "Atış Hattı Açık mı?")
            act_aim = self._add_graph_node("AimAtTargetAction", "Hedefe Nişan Al")
            act_fire = self._add_graph_node("RangedFireAction", "Seri Ateş Et")
            act_dodge = self._add_graph_node("DodgeRollAction", "Takla & Siper")
            act_patrol = self._add_graph_node("HoldPositionAction", "Bölgeyi Tut")
            for c_id in (squad_seq, ranged_seq, act_dodge, act_patrol):
                self._connect(usel, c_id)
            self._connect(r, usel)
            for c_id in (cond_seen, act_alert, act_share, act_flank):
                self._connect(squad_seq, c_id)
            for c_id in (cond_los, act_aim, act_fire):
                self._connect(ranged_seq, c_id)

        elif template_key == "city_civilian":
            r = self._add_graph_node("Root", "Şehir Sivil & Günlük Rutin Ağı")
            sel = self._add_graph_node("PrioritySelector", "Günlük Öncelik Seçici")
            panic_seq = self._add_graph_node("Sequence", "Acil Kaçış")
            cond_panic = self._add_graph_node("FleeCrowdPanicCondition", "Panik / Tehlike Var mı?")
            act_flee = self._add_graph_node("FleeAction", "Güvenli Bölgeye Kaç")
            night_seq = self._add_graph_node("Sequence", "Gece Dinlenme")
            cond_night = self._add_graph_node("CheckTimeOfDayCondition", "Gece Oldu mu?")
            act_rest = self._add_graph_node("RestSleepAction", "Evde Dinlen")
            day_seq = self._add_graph_node("Sequence", "Gündüz İş & İhtiyaç")
            act_work = self._add_graph_node("WorkAtStationAction", "İstasyonda Çalış")
            act_eat = self._add_graph_node("EatDrinkAction", "Yemek Molası")
            self._connect(r, sel)
            for c_id in (panic_seq, night_seq, day_seq):
                self._connect(sel, c_id)
            self._connect(panic_seq, cond_panic)
            self._connect(panic_seq, act_flee)
            self._connect(night_seq, cond_night)
            self._connect(night_seq, act_rest)
            self._connect(day_seq, act_work)
            self._connect(day_seq, act_eat)

        elif template_key == "traffic_driver":
            r = self._add_graph_node("Root", "Trafik & Sürücü Yapay Zekası")
            sel = self._add_graph_node("PrioritySelector", "Sürüş Karar Ağı")
            brake_seq = self._add_graph_node("Sequence", "Çarpışma Önleme")
            cond_obs = self._add_graph_node("BrakeForObstacleCondition", "Ön Engel Yakın mı?")
            act_swerve = self._add_graph_node("SwerveAvoidAction", "Acil Kaçınma Manevrası")
            drive_seq = self._add_graph_node("Sequence", "Kurallı Şehir Sürüşü")
            cond_light = self._add_graph_node("ObeyTrafficLightCondition", "Yeşil Işık Yanıyor mu?")
            act_sig = self._add_graph_node("SignalTurnAction", "Sinyal Ver")
            act_lane = self._add_graph_node("FollowRoadLaneAction", "Şeritte Akıcı İlerle")
            act_overtake = self._add_graph_node("OvertakeVehicleAction", "Uygun Araç Solla")
            self._connect(r, sel)
            for c_id in (brake_seq, drive_seq, act_overtake):
                self._connect(sel, c_id)
            self._connect(brake_seq, cond_obs)
            self._connect(brake_seq, act_swerve)
            self._connect(drive_seq, cond_light)
            self._connect(drive_seq, act_sig)
            self._connect(drive_seq, act_lane)

        elif template_key == "merchant_quest":
            r = self._add_graph_node("Root", "Tüccar & Görev Sistem Ağı")
            sel = self._add_graph_node("Selector", "Etkileşim Seçici")
            inter_seq = self._add_graph_node("Sequence", "Oyuncu Etkileşimi")
            cond_near = self._add_graph_node("DetectPlayerProximityCondition", "Oyuncu Yaklaştı mı?")
            act_greet = self._add_graph_node("GreetPlayerAction", "Oyuncuyu Selamla")
            act_dial = self._add_graph_node("StartDialogueAction", "Diyalog Aç")
            act_trade = self._add_graph_node("TradeOfferAction", "Takas Pazarı")
            act_quest = self._add_graph_node("GiveQuestAction", "Görev Teklif Et")
            act_idle = self._add_graph_node("WorkAtStationAction", "Tezgahı Düzenle")
            self._connect(r, sel)
            self._connect(sel, inter_seq)
            self._connect(sel, act_idle)
            for c_id in (cond_near, act_greet, act_dial, act_trade, act_quest):
                self._connect(inter_seq, c_id)

        else:
            # 3D Guard Default
            r = self._add_graph_node("Root", "3D Guard AI Root")
            sel = self._add_graph_node("PrioritySelector", "Savaş veya Devriye")
            combat_seq = self._add_graph_node("Sequence", "Dövüş Sırası")
            cond_seen = self._add_graph_node("IsTargetSeenCondition", "Tehdit Görünüyor mu?")
            act_mov = self._add_graph_node("MoveToTargetAction", "Hedefe Koş")
            act_atk = self._add_graph_node("AttackAction", "Kılıç Hamlesi")
            act_pat = self._add_graph_node("PatrolAction", "Karakol Devriyesi (3D)")

            self._connect(r, sel)
            self._connect(sel, combat_seq)
            self._connect(combat_seq, cond_seen)
            self._connect(combat_seq, act_mov)
            self._connect(combat_seq, act_atk)
            self._connect(sel, act_pat)

        self._auto_layout_graph()
        self._generate_surascript_code()
        self._log_decision(f"✨ Şablon başarıyla yüklendi: {template_key.upper()}")

    def _connect(self, parent_id: str, child_id: str):
        if parent_id in self.graph_nodes and child_id in self.graph_nodes:
            self.graph_nodes[parent_id].children_ids.append(child_id)
            self.graph_nodes[child_id].parent_id = parent_id

    # =========================================================================
    # INSPECTOR & PARAMETERS
    # =========================================================================
    def _update_inspector_for_node(self, node: VisualGraphNode):
        self.insp_type_badge.config(text=f"{node.node_type} ({node.node_id})", fg=node.get_header_color())
        self.insp_name_var.set(node.name)

        for w in self.param_box.winfo_children():
            w.destroy()
        self.param_entries.clear()

        if not node.params:
            tk.Label(self.param_box, text="(Özel parametre yok)", font=("Segoe UI", 8), fg=FG_MUTED, bg=BG_CARD).pack(padx=8, pady=8)
            return

        for k, v in node.params.items():
            row = tk.Frame(self.param_box, bg=BG_CARD)
            row.pack(fill=tk.X, padx=8, pady=3)
            tk.Label(row, text=f"{k}:", width=12, anchor="w", font=("Segoe UI", 8), bg=BG_CARD, fg=FG_TEXT).pack(side=tk.LEFT)
            var = tk.StringVar(value=str(v))
            self.param_entries[k] = var
            tk.Entry(row, textvariable=var, bg=BG_PANEL, fg=FG_TEXT, bd=0, font=("Segoe UI", 8)).pack(side=tk.RIGHT, fill=tk.X, expand=True)

    def _apply_inspector_to_node(self):
        if not self.selected_node_id or self.selected_node_id not in self.graph_nodes:
            return
        self._record_undo()
        node = self.graph_nodes[self.selected_node_id]
        node.name = self.insp_name_var.get()

        for k, var in self.param_entries.items():
            val_str = var.get()
            try:
                if "." in val_str:
                    node.params[k] = float(val_str)
                else:
                    node.params[k] = int(val_str)
            except ValueError:
                if val_str.lower() in ("true", "false"):
                    node.params[k] = (val_str.lower() == "true")
                else:
                    node.params[k] = val_str

        self._redraw_graph()
        self._generate_surascript_code()
        self._log_decision(f"💾 Düğüm güncellendi: {node.name}")

    # =========================================================================
    # BLACKBOARD OPERATIONS
    # =========================================================================
    def _refresh_blackboard_tree(self):
        for item in self.bb_tree.get_children():
            self.bb_tree.delete(item)
        for k, v in self.blackboard.to_dict().items():
            self.bb_tree.insert("", tk.END, values=(k, str(v)))

    def _add_blackboard_key(self):
        k = self.new_bb_key.get().strip()
        v_raw = self.new_bb_val.get().strip()
        if not k:
            return
        try:
            val = float(v_raw) if "." in v_raw else int(v_raw)
        except ValueError:
            val = v_raw
        self.blackboard.set_value(k, val)
        self._refresh_blackboard_tree()
        self._log_decision(f"📋 Blackboard'a eklendi: {k} = {val}")

    # =========================================================================
    # CODE GENERATION & EXPORT
    # =========================================================================
    def _generate_surascript_code(self):
        cid = self.active_character_id or "character_01"
        tname = self.current_tree_name or f"{cid.title()}BT"

        lines = [
            "# ====================================================================",
            "# SuraScript Professional Behavior Tree Auto-Generated Script",
            f"# Target Entity: {cid} | Tree: {tname}",
            f"# Generated: {time.strftime('%Y-%m-%d %H:%M:%S')} | Architect: Supra",
            "# ====================================================================",
            "",
            f".behavior.tree.create/{tname}",
        ]

        for nid, n in self.graph_nodes.items():
            p_id = n.parent_id or "Root"
            lines.append(f".behavior.node.add/{p_id}/{n.node_type}/{n.node_id}/\"{n.name}\"")
            for pk, pv in n.params.items():
                lines.append(f".behavior.node.param/{n.node_id}/{pk}/{pv}")

        lines.extend([
            "",
            f"# Bind to active project entity: {cid}",
            f".behavior.tree.bind/{cid}/{tname}",
            f".behavior.tree.start/{cid}"
        ])

        full_code = "\n".join(lines)
        self.code_text.delete("1.0", tk.END)
        self.code_text.insert("1.0", full_code)

    def _copy_code_to_clipboard(self):
        code = self.code_text.get("1.0", tk.END).strip()
        if code:
            self.root.clipboard_clear()
            self.root.clipboard_append(code)
            messagebox.showinfo("Başarılı", "SuraScript kodu panoya kopyalandı!")

    def _save_code_to_file(self):
        code = self.code_text.get("1.0", tk.END).strip()
        if not code:
            return
        fpath = filedialog.asksaveasfilename(defaultextension=".surascript", filetypes=[("SuraScript Dosyası", "*.surascript"), ("Metin", "*.txt")])
        if fpath:
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(code)
            messagebox.showinfo("Kayıt", f"Kod kaydedildi:\n{fpath}")

    def _export_behavior_json(self):
        cid = self.active_character_id or "character_01"
        data = {
            "version": "2.0",
            "tree_name": self.current_tree_name,
            "character_id": cid,
            "nodes": [
                {
                    "id": n.node_id, "type": n.node_type, "name": n.name,
                    "x": n.x, "y": n.y, "parent": n.parent_id, "children": list(n.children_ids),
                    "params": dict(n.params)
                }
                for n in self.graph_nodes.values()
            ],
            "blackboard": self.blackboard.to_dict()
        }
        fpath = filedialog.asksaveasfilename(defaultextension=".behavior.json", filetypes=[("Behavior Tree JSON", "*.behavior.json")])
        if fpath:
            with open(fpath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("Kayıt", f"Davranış ağacı dışa aktarıldı:\n{fpath}")

    def _build_sart_document(self):
        from surascript.engine.sart import SartDocument
        cid = self.active_character_id or "character_01"
        nodes_payload = [
            {
                "id": n.node_id, "type": n.node_type, "name": n.name,
                "x": n.x, "y": n.y, "parent": n.parent_id, "children": list(n.children_ids),
                "params": dict(n.params),
            }
            for n in self.graph_nodes.values()
        ]
        doc = SartDocument(name=self.current_tree_name or "BehaviorTree")
        doc.visual_tree = {
            "nodes": nodes_payload,
            "viewport": {"zoom": self.zoom_level, "pan": list(self.pan_offset)},
            "comments": [],
        }
        doc.npc_behaviors = [
            {"entity_id": cid, "role": n.node_type, "tree_name": doc.name, "active": True}
            for n in list(self.graph_nodes.values())[:1]
        ] or [{"entity_id": cid, "role": "NPC", "tree_name": doc.name, "active": True}]
        doc.variables_and_params["blackboard"] = self.blackboard.to_dict()
        return doc

    def _export_sart_project(self):
        doc = self._build_sart_document()
        fpath = filedialog.asksaveasfilename(
            defaultextension=".sart",
            filetypes=[("Sura Artificial Runtime Tree (.sart)", "*.sart"), ("Tüm Dosyalar", "*.*")],
        )
        if fpath:
            out_path = doc.save(fpath)
            self._log_decision(f"💎 .SART proje dosyası kaydedildi: {os.path.basename(out_path)}")
            messagebox.showinfo("SART Kayıt", f"Düzenlenebilir SART ağacı kaydedildi:\n{out_path}")

    def _import_behavior_json(self):
        fpath = filedialog.askopenfilename(
            filetypes=[
                ("SART & Behavior Files", "*.sart *.behavior.json *.json"),
                ("Sura Artificial Runtime Tree (.sart)", "*.sart"),
                ("Behavior Tree JSON", "*.behavior.json *.json"),
            ]
        )
        if not fpath or not os.path.isfile(fpath):
            return
        try:
            if fpath.lower().endswith(".sart"):
                from surascript.engine.sart import SartDocument, SartCompiler
                doc = SartDocument.load(fpath)
                compiled = SartCompiler.compile_document(doc)
                vp = doc.visual_tree.get("viewport", {})
                if isinstance(vp, dict):
                    self.zoom_level = float(vp.get("zoom", 1.0))
                self._load_tree_data_into_canvas(compiled["behavior_tree"])
                self.current_tree_name = doc.name
                self._log_decision(f"💎 .SART yüklendi: {os.path.basename(fpath)} ({compiled['node_count']} düğüm)")
            else:
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._load_tree_data_into_canvas(data)
                self._log_decision(f"📂 Ağaç içe aktarıldı: {os.path.basename(fpath)}")
        except Exception as e:
            messagebox.showerror("Hata", f"Dosya yüklenirken hata oluştu: {e}")

    # =========================================================================
    # UNDO / REDO & DECISION LOGS
    # =========================================================================
    def _record_undo(self):
        snapshot = json.dumps([
            {"id": n.node_id, "type": n.node_type, "name": n.name, "x": n.x, "y": n.y, "parent": n.parent_id, "children": list(n.children_ids), "params": dict(n.params)}
            for n in self.graph_nodes.values()
        ])
        self.undo_stack.append(snapshot)
        if len(self.undo_stack) > 30:
            self.undo_stack.pop(0)

    def _log_decision(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{ts}] {msg}\n")
        self.log_text.see(tk.END)

    def _update_status_bar(self):
        zoom_pct = int(self.zoom_level * 100)
        c_name = self.active_character_info.get("name", "Yok") if self.active_character_info else "Yok"
        p_name = os.path.basename(self.active_project_dir) if self.active_project_dir else "Yok"
        self.status_lbl.config(
            text=f"Proje: {p_name} | Karakter: {c_name} | Toplam Düğüm: {len(self.graph_nodes)} | Zoom: %{zoom_pct}"
        )

    def _on_close(self):
        if self.sim_timer:
            self.root.after_cancel(self.sim_timer)
        self.root.destroy()


def launch_npc_studio():
    """Standalone launcher entrypoint."""
    gui = SuraNPCStudioGUI()
    gui.root.mainloop()


if __name__ == "__main__":
    launch_npc_studio()
