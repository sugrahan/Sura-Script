"""
Sura Script — Genişletilmiş Görsel Otomasyon Oluşturucu (Automation Builder Studio).
Tetikleyici, koşul, hata politikası, özel değişkenler, 27+ kategorize aksiyon,
görsel düğüm akış şeması, JSON içe/dışa aktarma ve canlı test çıktısı sunar.
"""

from __future__ import annotations

import copy
import json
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
from surascript.editor.automation_engine import (
    AUTOMATION_ICONS,
    AUTOMATION_CATEGORIES,
    ACTION_GROUPS,
    TRIGGER_TYPES,
    CONDITION_TYPES,
    STEP_RUN_CONDITIONS,
    ERROR_POLICIES,
    ACTION_CATALOG,
    AUTOMATION_TEMPLATES,
    build_trigger_summary,
    normalize_step,
    format_step_summary,
    resolve_variables,
    matches_event_trigger,
    execute_automation,
)


def _bind_safe_wheel(widget: tk.Widget, canvas: tk.Canvas) -> None:
    """Safely binds mousewheel scrolling only while pointer hovers canvas."""
    def _on_wheel(event: tk.Event) -> None:
        if canvas.winfo_exists():
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    widget.bind("<Enter>", lambda _e: canvas.bind("<MouseWheel>", _on_wheel))
    widget.bind("<Leave>", lambda _e: canvas.unbind("<MouseWheel>"))


class AutomationBuilderDialog:
    """Full-featured Sura Frost / macOS Tahoe studio for creating & editing automations."""

    def __init__(
        self,
        parent: tk.Widget,
        pal: Optional[Dict[str, str]] = None,
        initial: Optional[Dict[str, Any]] = None,
        on_run_bug_engine: Optional[Callable[[], None]] = None,
        on_status: Optional[Callable[[str], None]] = None,
        workspace_dir: Optional[str] = None,
        active_file: Optional[str] = None,
        all_automations: Optional[List[Dict[str, Any]]] = None,
    ):
        self.parent = parent
        self.pal = pal or get_tahoe_palette()
        self.on_run_bug_engine = on_run_bug_engine
        self.on_status = on_status
        self.workspace_dir = workspace_dir
        self.active_file = active_file
        self.all_automations = all_automations or []
        self.result: Optional[Dict[str, Any]] = None
        self.is_edit = initial is not None

        base = copy.deepcopy(initial) if initial else {
            "id": f"custom_{int(time.time())}",
            "icon": "⚡",
            "title": "",
            "description": "",
            "category": "Özel",
            "trigger_type": "manual",
            "trigger_param": TRIGGER_TYPES["manual"]["default_param"],
            "condition_type": "always",
            "condition_value": "",
            "error_policy": "stop",
            "enabled": True,
            "log_enabled": True,
            "last": "Henüz çalışmadı",
            "variables": {"build_env": "dev"},
            "steps": [
                {
                    "action": "bug_engine",
                    "icon": ACTION_CATALOG["bug_engine"]["icon"],
                    "title": ACTION_CATALOG["bug_engine"]["default_title"],
                    "enabled": True,
                    "run_if": "always",
                    "run_if_expr": "",
                    "params": copy.deepcopy(ACTION_CATALOG["bug_engine"]["default_params"]),
                },
                {
                    "action": "log_event",
                    "icon": ACTION_CATALOG["log_event"]["icon"],
                    "title": ACTION_CATALOG["log_event"]["default_title"],
                    "enabled": True,
                    "run_if": "if_prev_ok",
                    "run_if_expr": "",
                    "params": copy.deepcopy(ACTION_CATALOG["log_event"]["default_params"]),
                },
            ],
            "history": [],
        }

        self.editing_id = base.get("id", f"custom_{int(time.time())}")
        self.history = list(base.get("history", []))
        self.last_run = base.get("last", "Henüz çalışmadı")

        # Form state
        self.var_icon = tk.StringVar(value=base.get("icon", "⚡"))
        self.var_title = tk.StringVar(value=base.get("title", ""))
        self.var_desc = tk.StringVar(value=base.get("description", ""))
        self.var_category = tk.StringVar(value=base.get("category", "Özel"))
        self.var_trigger_type = tk.StringVar(value=base.get("trigger_type", "manual"))
        self.var_trigger_param = tk.StringVar(value=base.get("trigger_param", TRIGGER_TYPES["manual"]["default_param"]))
        self.var_cond_type = tk.StringVar(value=base.get("condition_type", "always"))
        self.var_cond_value = tk.StringVar(value=base.get("condition_value", ""))
        self.var_error_policy = tk.StringVar(value=base.get("error_policy", "stop"))
        self.var_enabled = tk.BooleanVar(value=bool(base.get("enabled", True)))
        self.var_log_enabled = tk.BooleanVar(value=bool(base.get("log_enabled", True)))

        self.custom_variables: Dict[str, str] = {
            str(k): str(v) for k, v in (base.get("variables") or {}).items()
        }
        self.var_new_vkey = tk.StringVar(value="")
        self.var_new_vval = tk.StringVar(value="")

        self.action_group_filter: str = "Tümü"
        self.var_action_search = tk.StringVar(value="")

        self.steps: List[Dict[str, Any]] = [normalize_step(s) for s in base.get("steps", [])]
        self.selected_step_idx: int = 0 if self.steps else -1

        self.win = tk.Toplevel(parent)
        self.win.title(
            "Gelişmiş Otomasyon Oluşturucu — Sura Script"
            if not self.is_edit
            else "Otomasyonu Düzenle — Sura Script"
        )
        self.win.configure(bg=self.pal["bg_primary"])
        self.win.geometry("1160x760")
        self.win.minsize(980, 640)
        self.win.transient(parent.winfo_toplevel())
        self.win.grab_set()

        self.icon_buttons: Dict[str, tk.Button] = {}
        self.lbl_trigger_param: Optional[tk.Label] = None
        self.catalog_container: Optional[tk.Frame] = None
        self.steps_container: Optional[tk.Frame] = None
        self.vars_container: Optional[tk.Frame] = None
        self.step_editor_frame: Optional[tk.Frame] = None
        self.flow_canvas: Optional[tk.Canvas] = None
        self.test_output_text: Optional[tk.Text] = None
        self.preview_summary_lbl: Optional[tk.Label] = None
        self.lbl_feedback: Optional[tk.Label] = None
        self.right_nb: Optional[ttk.Notebook] = None

        self._build_ui()
        self._refresh_icon_buttons()
        self._refresh_trigger_label()
        self._render_variables_list()
        self._render_action_catalog()
        self._render_steps()
        self._render_step_editor()
        self._render_flow_diagram()
        self._refresh_live_preview()
        self._center_window()

    def _center_window(self) -> None:
        self.win.update_idletasks()
        try:
            px = self.parent.winfo_rootx()
            py = self.parent.winfo_rooty()
            pw = self.parent.winfo_width()
            ph = self.parent.winfo_height()
            ww, wh = 1160, 760
            x = max(16, px + (pw - ww) // 2)
            y = max(16, py + (ph - wh) // 2)
            self.win.geometry(f"{ww}x{wh}+{x}+{y}")
        except Exception:
            pass

    def _build_ui(self) -> None:
        p = self.pal
        self._syntax_anim = attach_floating_syntax_backdrop(self.win, pal=p, count=12)

        # Header Bar
        hdr = tk.Frame(self.win, bg=p["bg_topbar"], padx=16, pady=10, highlightthickness=1, highlightbackground=p["border"])
        hdr.pack(fill=tk.X)

        left_h = tk.Frame(hdr, bg=p["bg_topbar"])
        left_h.pack(side=tk.LEFT)
        heading = "Gelişmiş Otomasyon Stüdyosu" if not self.is_edit else "Otomasyon İş Akışını Düzenle"
        tk.Label(left_h, text=heading, bg=p["bg_topbar"], fg=p["text_primary"], font=apple_font(14, "bold")).pack(anchor="w")
        tk.Label(
            left_h,
            text=f"{len(TRIGGER_TYPES)} Tetikleyici • {len(ACTION_CATALOG)} Aksiyon • Özel Değişkenler • Görsel Akış Şeması",
            bg=p["bg_topbar"], fg=p["text_secondary"], font=apple_font(8),
        ).pack(anchor="w")

        right_h = tk.Frame(hdr, bg=p["bg_topbar"])
        right_h.pack(side=tk.RIGHT)
        tk.Label(right_h, text="Şablon:", bg=p["bg_topbar"], fg=p["text_secondary"], font=apple_font(8)).pack(side=tk.LEFT, padx=(0, 4))
        tpl_names = [f"{k} — {v['name']}" for k, v in AUTOMATION_TEMPLATES.items()]
        self.cmb_template = ttk.Combobox(right_h, values=tpl_names, state="readonly", width=28, font=apple_font(8))
        self.cmb_template.current(0)
        self.cmb_template.pack(side=tk.LEFT, padx=(0, 4))
        make_apple_button(
            right_h, "Yükle", self._apply_selected_template,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=8, pady=4, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 8))
        make_apple_button(
            right_h, "📥 JSON Al", self._import_json,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=8, pady=4, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 4))
        make_apple_button(
            right_h, "📤 JSON Ver", self._export_json,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=8, pady=4, pal=p,
        ).pack(side=tk.LEFT)

        # Main 3-Column Body
        body = tk.Frame(self.win, bg=p["bg_primary"], padx=14, pady=8)
        body.pack(fill=tk.BOTH, expand=True)
        body.columnconfigure(0, weight=4)
        body.columnconfigure(1, weight=5)
        body.columnconfigure(2, weight=5)
        body.rowconfigure(0, weight=1)

        col1 = tk.Frame(body, bg=p["bg_primary"])
        col1.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self._build_left_tabs(col1)

        col2 = tk.Frame(body, bg=p["bg_primary"])
        col2.grid(row=0, column=1, sticky="nsew", padx=4)
        self._build_center_pipeline(col2)

        col3 = tk.Frame(body, bg=p["bg_primary"])
        col3.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        self._build_right_tabs(col3)

        # Footer Bar
        ftr = tk.Frame(self.win, bg=p["bg_topbar"], padx=16, pady=10, highlightthickness=1, highlightbackground=p["border"])
        ftr.pack(fill=tk.X, side=tk.BOTTOM)

        self.lbl_feedback = tk.Label(
            ftr, text="Kütüphaneden aksiyon seçip çok adımlı iş akışınızı kurun.",
            bg=p["bg_topbar"], fg=p["text_secondary"], font=apple_font(8), anchor="w",
        )
        self.lbl_feedback.pack(side=tk.LEFT, fill=tk.X, expand=True)

        make_apple_button(
            ftr, "🧪 Test Çalıştır (Önizleme)", self._test_dry_run,
            accent=p["glass_surface"], fg=p["text_primary"], size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.RIGHT, padx=(6, 0))

        make_apple_button(
            ftr, "İptal", self._on_cancel,
            accent=p["glass_surface"], fg=p["text_secondary"], size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.RIGHT, padx=(6, 0))

        save_lbl = "💾 Otomasyonu Kaydet" if self.is_edit else "✨ Otomasyon Oluştur"
        make_apple_button(
            ftr, save_lbl, self._on_save,
            accent=p["accent_secondary"], fg="#FFFFFF", size=9, padx=16, pady=5, pal=p,
        ).pack(side=tk.RIGHT)

    def _build_left_tabs(self, parent: tk.Frame) -> None:
        p = self.pal
        nb = ttk.Notebook(parent)
        nb.pack(fill=tk.BOTH, expand=True)

        tab_gen = tk.Frame(nb, bg=p["bg_primary"], padx=4, pady=6)
        tab_var = tk.Frame(nb, bg=p["bg_primary"], padx=4, pady=6)
        nb.add(tab_gen, text="Genel & Tetikleyici")
        nb.add(tab_var, text="Koşul & Değişkenler")

        # --- Tab 1: Identity & Trigger ---
        id_card = make_tahoe_card(tab_gen, pal=p, padx=10, pady=8)
        id_card.pack(fill=tk.X, pady=(0, 8))
        tk.Label(id_card, text="KİMLİK & KATEGORİ", bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(7, "bold"), anchor="w").pack(fill=tk.X, pady=(0, 4))

        tk.Label(id_card, text="Otomasyon Adı *", bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(8, "bold"), anchor="w").pack(fill=tk.X)
        ent_title = tk.Entry(
            id_card, textvariable=self.var_title, bg=p["bg_input"], fg=p["text_primary"],
            insertbackground=p["accent_secondary"], relief=tk.FLAT, font=apple_font(9),
            highlightthickness=1, highlightbackground=p["border"],
        )
        ent_title.pack(fill=tk.X, ipady=4, pady=(2, 5))
        ent_title.bind("<KeyRelease>", lambda _e: (self._refresh_live_preview(), self._render_flow_diagram()))

        tk.Label(id_card, text="Açıklama", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8), anchor="w").pack(fill=tk.X)
        tk.Entry(
            id_card, textvariable=self.var_desc, bg=p["bg_input"], fg=p["text_primary"],
            insertbackground=p["accent_secondary"], relief=tk.FLAT, font=apple_font(8),
            highlightthickness=1, highlightbackground=p["border"],
        ).pack(fill=tk.X, ipady=3, pady=(2, 5))

        row_cat = tk.Frame(id_card, bg=p["glass_surface"])
        row_cat.pack(fill=tk.X, pady=(0, 5))
        tk.Label(row_cat, text="Kategori:", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(side=tk.LEFT)
        cmb_cat = ttk.Combobox(row_cat, textvariable=self.var_category, values=AUTOMATION_CATEGORIES, state="readonly", width=18, font=apple_font(8))
        cmb_cat.pack(side=tk.RIGHT)
        cmb_cat.bind("<<ComboboxSelected>>", lambda _e: self._refresh_live_preview())

        tk.Label(id_card, text="Simge Seçimi:", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8), anchor="w").pack(fill=tk.X)
        ic_grid = tk.Frame(id_card, bg=p["glass_surface"])
        ic_grid.pack(fill=tk.X, pady=(2, 0))
        for idx, ic in enumerate(AUTOMATION_ICONS):
            r, c = divmod(idx, 8)
            btn = tk.Button(
                ic_grid, text=ic, width=2, relief=tk.FLAT, bd=0, cursor="hand2",
                font=apple_font(9), command=lambda val=ic: self._select_icon(val),
            )
            btn.grid(row=r, column=c, padx=1, pady=1)
            self.icon_buttons[ic] = btn

        trig_card = make_tahoe_card(tab_gen, pal=p, padx=10, pady=8)
        trig_card.pack(fill=tk.X, pady=(0, 8))
        tk.Label(trig_card, text="TETİKLEYİCİ (10 TİP)", bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(7, "bold"), anchor="w").pack(fill=tk.X, pady=(0, 4))

        trig_items = [f"{k} — {v['label']}" for k, v in TRIGGER_TYPES.items()]
        self.cmb_trig = ttk.Combobox(trig_card, values=trig_items, state="readonly", font=apple_font(8))
        tkeys = list(TRIGGER_TYPES.keys())
        self.cmb_trig.current(tkeys.index(self.var_trigger_type.get()) if self.var_trigger_type.get() in tkeys else 0)
        self.cmb_trig.pack(fill=tk.X, pady=(0, 5))
        self.cmb_trig.bind("<<ComboboxSelected>>", self._on_trigger_changed)

        self.lbl_trigger_param = tk.Label(trig_card, text="Parametre", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8), anchor="w")
        self.lbl_trigger_param.pack(fill=tk.X)
        ent_tp = tk.Entry(
            trig_card, textvariable=self.var_trigger_param, bg=p["bg_input"], fg=p["text_primary"],
            insertbackground=p["accent_secondary"], relief=tk.FLAT, font=apple_font(8),
            highlightthickness=1, highlightbackground=p["border"],
        )
        ent_tp.pack(fill=tk.X, ipady=3, pady=(2, 4))
        ent_tp.bind("<KeyRelease>", lambda _e: (self._refresh_live_preview(), self._render_flow_diagram()))

        tk.Checkbutton(
            trig_card, text="Oluşturulur oluşturulmaz etkinleştir", variable=self.var_enabled,
            bg=p["glass_surface"], fg=p["text_primary"], selectcolor=p["bg_input"],
            activebackground=p["glass_surface"], font=apple_font(8), anchor="w",
        ).pack(fill=tk.X)
        tk.Checkbutton(
            trig_card, text="SuraLogger kaydı tut", variable=self.var_log_enabled,
            bg=p["glass_surface"], fg=p["text_primary"], selectcolor=p["bg_input"],
            activebackground=p["glass_surface"], font=apple_font(8), anchor="w",
        ).pack(fill=tk.X)

        # --- Tab 2: Condition, Policy & Variables ---
        cond_card = make_tahoe_card(tab_var, pal=p, padx=10, pady=8)
        cond_card.pack(fill=tk.X, pady=(0, 8))
        tk.Label(cond_card, text="ÇALIŞMA KOŞULU & HATA POLİTİKASI", bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(7, "bold"), anchor="w").pack(fill=tk.X, pady=(0, 4))

        cond_items = [f"{k} — {v['label']}" for k, v in CONDITION_TYPES.items()]
        self.cmb_cond = ttk.Combobox(cond_card, values=cond_items, state="readonly", font=apple_font(8))
        ckeys = list(CONDITION_TYPES.keys())
        self.cmb_cond.current(ckeys.index(self.var_cond_type.get()) if self.var_cond_type.get() in ckeys else 0)
        self.cmb_cond.pack(fill=tk.X, pady=(0, 4))
        self.cmb_cond.bind("<<ComboboxSelected>>", self._on_condition_changed)

        tk.Entry(
            cond_card, textvariable=self.var_cond_value, bg=p["bg_input"], fg=p["text_primary"],
            insertbackground=p["accent_secondary"], relief=tk.FLAT, font=apple_font(8),
            highlightthickness=1, highlightbackground=p["border"],
        ).pack(fill=tk.X, ipady=3, pady=(0, 6))

        tk.Label(cond_card, text="Hata Politikası:", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8), anchor="w").pack(fill=tk.X)
        err_items = [f"{k} — {v}" for k, v in ERROR_POLICIES.items()]
        self.cmb_err = ttk.Combobox(cond_card, values=err_items, state="readonly", font=apple_font(8))
        ekeys = list(ERROR_POLICIES.keys())
        self.cmb_err.current(ekeys.index(self.var_error_policy.get()) if self.var_error_policy.get() in ekeys else 0)
        self.cmb_err.pack(fill=tk.X, pady=(2, 2))
        self.cmb_err.bind("<<ComboboxSelected>>", self._on_err_policy_changed)

        vars_card = make_tahoe_card(tab_var, pal=p, padx=10, pady=8)
        vars_card.pack(fill=tk.BOTH, expand=True)
        tk.Label(vars_card, text="ÖZEL DEĞİŞKENLER ({{ad}})", bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(7, "bold"), anchor="w").pack(fill=tk.X, pady=(0, 4))
        tk.Label(
            vars_card,
            text="Hazır değişkenler: {{date}}, {{time}}, {{workspace}}, {{project_name}}, {{active_file}}, {{last_output}}",
            bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(7), anchor="w", wraplength=260, justify=tk.LEFT,
        ).pack(fill=tk.X, pady=(0, 6))

        add_vr = tk.Frame(vars_card, bg=p["glass_surface"])
        add_vr.pack(fill=tk.X, pady=(0, 6))
        tk.Entry(add_vr, textvariable=self.var_new_vkey, width=10, bg=p["bg_input"], fg=p["text_primary"], relief=tk.FLAT, font=apple_font(8), highlightthickness=1, highlightbackground=p["border"]).pack(side=tk.LEFT, ipady=2, padx=(0, 3))
        tk.Entry(add_vr, textvariable=self.var_new_vval, bg=p["bg_input"], fg=p["text_primary"], relief=tk.FLAT, font=apple_font(8), highlightthickness=1, highlightbackground=p["border"]).pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=2, padx=(0, 4))
        make_apple_button(add_vr, "+ Ekle", self._add_variable, accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=8, pady=2, pal=p).pack(side=tk.RIGHT)

        self.vars_container = tk.Frame(vars_card, bg=p["glass_surface"])
        self.vars_container.pack(fill=tk.BOTH, expand=True)

    def _build_center_pipeline(self, parent: tk.Frame) -> None:
        p = self.pal
        # Searchable & Categorized Action Catalog
        pal_card = make_tahoe_card(parent, pal=p, padx=10, pady=8)
        pal_card.pack(fill=tk.X, pady=(0, 8))

        top_cat = tk.Frame(pal_card, bg=p["glass_surface"])
        top_cat.pack(fill=tk.X, pady=(0, 4))
        tk.Label(top_cat, text=f"AKSİYON KÜTÜPHANESİ ({len(ACTION_CATALOG)})", bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(7, "bold")).pack(side=tk.LEFT)
        ent_s = tk.Entry(
            top_cat, textvariable=self.var_action_search, width=16, bg=p["bg_input"], fg=p["text_primary"],
            relief=tk.FLAT, font=apple_font(8), highlightthickness=1, highlightbackground=p["border"],
        )
        ent_s.pack(side=tk.RIGHT, ipady=2)
        ent_s.bind("<KeyRelease>", lambda _e: self._render_action_catalog())
        tk.Label(top_cat, text="🔎", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(side=tk.RIGHT, padx=(0, 3))

        grp_bar = tk.Frame(pal_card, bg=p["glass_surface"])
        grp_bar.pack(fill=tk.X, pady=(0, 4))
        for g in ACTION_GROUPS:
            make_apple_button(
                grp_bar, g.split(" & ")[0], lambda grp=g: self._set_action_group(grp),
                accent=p["bg_input"], fg=p["text_primary"], size=7, padx=6, pady=2, pal=p,
            ).pack(side=tk.LEFT, padx=1)

        cat_wrap = tk.Frame(pal_card, bg=p["glass_surface"], height=165)
        cat_wrap.pack(fill=tk.X)
        cat_wrap.pack_propagate(False)
        cat_cv = tk.Canvas(cat_wrap, bg=p["glass_surface"], highlightthickness=0)
        cat_sb = ttk.Scrollbar(cat_wrap, orient="vertical", command=cat_cv.yview)
        self.catalog_container = tk.Frame(cat_cv, bg=p["glass_surface"])
        self.catalog_container.bind("<Configure>", lambda _e: cat_cv.configure(scrollregion=cat_cv.bbox("all")))
        cwin = cat_cv.create_window((0, 0), window=self.catalog_container, anchor="nw")
        cat_cv.bind("<Configure>", lambda e: cat_cv.itemconfigure(cwin, width=e.width))
        cat_cv.configure(yscrollcommand=cat_sb.set)
        cat_cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        cat_sb.pack(side=tk.RIGHT, fill=tk.Y)
        _bind_safe_wheel(cat_cv, cat_cv)

        # Pipeline Card
        pipe_card = make_tahoe_card(parent, pal=p, padx=10, pady=8)
        pipe_card.pack(fill=tk.BOTH, expand=True)

        hdr = tk.Frame(pipe_card, bg=p["glass_surface"])
        hdr.pack(fill=tk.X, pady=(0, 4))
        tk.Label(hdr, text="İŞ AKIŞI ADIMLARI", bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(7, "bold")).pack(side=tk.LEFT)
        self.lbl_step_count = tk.Label(hdr, text="0 adım", bg=p["glass_surface"], fg=p["accent_secondary"], font=apple_font(8, "bold"))
        self.lbl_step_count.pack(side=tk.RIGHT)

        canvas = tk.Canvas(pipe_card, bg=p["glass_surface"], highlightthickness=0)
        sb = ttk.Scrollbar(pipe_card, orient="vertical", command=canvas.yview)
        self.steps_container = tk.Frame(canvas, bg=p["glass_surface"])
        self.steps_container.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=self.steps_container, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win_id, width=e.width))
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        _bind_safe_wheel(canvas, canvas)

    def _build_right_tabs(self, parent: tk.Frame) -> None:
        p = self.pal
        self.right_nb = ttk.Notebook(parent)
        self.right_nb.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        tab_edit = tk.Frame(self.right_nb, bg=p["glass_surface"], padx=8, pady=8)
        tab_flow = tk.Frame(self.right_nb, bg=p["glass_surface"], padx=6, pady=6)
        tab_out = tk.Frame(self.right_nb, bg=p["glass_surface"], padx=8, pady=8)
        self.right_nb.add(tab_edit, text="Adım Ayarları")
        self.right_nb.add(tab_flow, text="Görsel Akış Şeması")
        self.right_nb.add(tab_out, text="Test Çıktısı")

        # Scrollable step editor inside Tab 1
        ed_cv = tk.Canvas(tab_edit, bg=p["glass_surface"], highlightthickness=0)
        ed_sb = ttk.Scrollbar(tab_edit, orient="vertical", command=ed_cv.yview)
        self.step_editor_frame = tk.Frame(ed_cv, bg=p["glass_surface"])
        self.step_editor_frame.bind("<Configure>", lambda _e: ed_cv.configure(scrollregion=ed_cv.bbox("all")))
        ewin = ed_cv.create_window((0, 0), window=self.step_editor_frame, anchor="nw")
        ed_cv.bind("<Configure>", lambda e: ed_cv.itemconfigure(ewin, width=e.width))
        ed_cv.configure(yscrollcommand=ed_sb.set)
        ed_cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ed_sb.pack(side=tk.RIGHT, fill=tk.Y)
        _bind_safe_wheel(ed_cv, ed_cv)

        # Tab 2: Visual Flow Graph Canvas
        self.flow_canvas = tk.Canvas(tab_flow, bg=p["bg_input"], highlightthickness=1, highlightbackground=p["border"])
        f_sb = ttk.Scrollbar(tab_flow, orient="vertical", command=self.flow_canvas.yview)
        self.flow_canvas.configure(yscrollcommand=f_sb.set)
        self.flow_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        f_sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.flow_canvas.bind("<Configure>", lambda _e: self._render_flow_diagram())
        _bind_safe_wheel(self.flow_canvas, self.flow_canvas)

        # Tab 3: Live Test Output Log
        self.test_output_text = tk.Text(
            tab_out, bg=p["terminal_bg"], fg=p["code_fg"], relief=tk.FLAT,
            font=("Consolas", 9), wrap=tk.WORD, padx=8, pady=8,
        )
        self.test_output_text.pack(fill=tk.BOTH, expand=True)
        self.test_output_text.insert("1.0", "Henüz test çalıştırılmadı. Alttaki 'Test Çalıştır' butonuna tıklayın.\n")
        self.test_output_text.config(state=tk.DISABLED)

        prev_card = make_tahoe_card(parent, pal=p, padx=10, pady=8)
        prev_card.pack(fill=tk.X)
        tk.Label(prev_card, text="CANLI AKIŞ ÖZETİ", bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(7, "bold"), anchor="w").pack(fill=tk.X, pady=(0, 3))
        self.preview_summary_lbl = tk.Label(
            prev_card, text="", bg=p["glass_surface"], fg=p["text_primary"],
            font=apple_font(8), anchor="w", justify=tk.LEFT, wraplength=330,
        )
        self.preview_summary_lbl.pack(fill=tk.X)

    # ------------------------------------------------------------------
    # Variable Editor & Action Catalog Rendering
    # ------------------------------------------------------------------
    def _add_variable(self) -> None:
        k = self.var_new_vkey.get().strip().replace(" ", "_")
        v = self.var_new_vval.get()
        if not k:
            return
        self.custom_variables[k] = v
        self.var_new_vkey.set("")
        self.var_new_vval.set("")
        self._render_variables_list()
        self._render_flow_diagram()
        self._refresh_live_preview()

    def _delete_variable(self, key: str) -> None:
        self.custom_variables.pop(key, None)
        self._render_variables_list()
        self._render_flow_diagram()
        self._refresh_live_preview()

    def _render_variables_list(self) -> None:
        if not self.vars_container:
            return
        p = self.pal
        for ch in self.vars_container.winfo_children():
            ch.destroy()
        if not self.custom_variables:
            tk.Label(
                self.vars_container, text="Özel değişken tanımlı değil.",
                bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(8), anchor="w",
            ).pack(fill=tk.X, pady=4)
            return
        for k, v in list(self.custom_variables.items()):
            row = tk.Frame(self.vars_container, bg=p["bg_input"], padx=6, pady=4, highlightthickness=1, highlightbackground=p["border"])
            row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=f"{{{{{k}}}}}", bg=p["bg_input"], fg=p["accent_secondary"], font=apple_font(8, "bold")).pack(side=tk.LEFT)
            tk.Label(row, text=f" = {v}", bg=p["bg_input"], fg=p["text_primary"], font=apple_font(8)).pack(side=tk.LEFT, fill=tk.X, expand=True)
            tk.Button(
                row, text="✕", bg=p["bg_input"], fg=p["error"], relief=tk.FLAT, bd=0,
                font=apple_font(8, "bold"), cursor="hand2", command=lambda key=k: self._delete_variable(key),
            ).pack(side=tk.RIGHT)

    def _set_action_group(self, group: str) -> None:
        self.action_group_filter = group
        self._render_action_catalog()

    def _render_action_catalog(self) -> None:
        if not self.catalog_container:
            return
        p = self.pal
        for ch in self.catalog_container.winfo_children():
            ch.destroy()
        q = self.var_action_search.get().strip().lower()
        items = []
        for ak, spec in ACTION_CATALOG.items():
            if self.action_group_filter != "Tümü" and spec.get("group") != self.action_group_filter:
                continue
            if q and q not in spec["label"].lower() and q not in ak.lower() and q not in spec.get("group", "").lower():
                continue
            items.append((ak, spec))

        grid = tk.Frame(self.catalog_container, bg=p["glass_surface"])
        grid.pack(fill=tk.X)
        grid.columnconfigure((0, 1), weight=1)
        for idx, (ak, spec) in enumerate(items):
            r, c = divmod(idx, 2)
            btn = make_apple_button(
                grid, f"{spec['icon']} {spec['label']}", lambda key=ak: self._add_step(key),
                accent=p["bg_input"], fg=p["text_primary"], size=8, padx=6, pady=4, pal=p,
            )
            btn.grid(row=r, column=c, sticky="ew", padx=2, pady=2)

    # ------------------------------------------------------------------
    # Handlers & Pipeline Rendering
    # ------------------------------------------------------------------
    def _select_icon(self, icon: str) -> None:
        self.var_icon.set(icon)
        self._refresh_icon_buttons()
        self._render_flow_diagram()
        self._refresh_live_preview()

    def _refresh_icon_buttons(self) -> None:
        p = self.pal
        cur = self.var_icon.get()
        for ic, btn in self.icon_buttons.items():
            if ic == cur:
                btn.config(bg=p["accent_secondary"], fg="#FFFFFF")
            else:
                btn.config(bg=p["bg_input"], fg=p["text_primary"])

    def _on_trigger_changed(self, _e: Any = None) -> None:
        key = self.cmb_trig.get().split(" — ")[0].strip()
        if key in TRIGGER_TYPES:
            self.var_trigger_type.set(key)
            self.var_trigger_param.set(TRIGGER_TYPES[key]["default_param"])
            self._refresh_trigger_label()
            self._render_flow_diagram()
            self._refresh_live_preview()

    def _refresh_trigger_label(self) -> None:
        if self.lbl_trigger_param:
            spec = TRIGGER_TYPES.get(self.var_trigger_type.get(), TRIGGER_TYPES["manual"])
            self.lbl_trigger_param.config(text=spec["param_label"])

    def _on_condition_changed(self, _e: Any = None) -> None:
        key = self.cmb_cond.get().split(" — ")[0].strip()
        if key in CONDITION_TYPES:
            self.var_cond_type.set(key)
            if not self.var_cond_value.get().strip() and key != "always":
                self.var_cond_value.set(CONDITION_TYPES[key]["hint"])
            self._render_flow_diagram()
            self._refresh_live_preview()

    def _on_err_policy_changed(self, _e: Any = None) -> None:
        key = self.cmb_err.get().split(" — ")[0].strip()
        if key in ERROR_POLICIES:
            self.var_error_policy.set(key)
            self._refresh_live_preview()

    def _load_payload_into_form(self, tpl: Dict[str, Any]) -> None:
        self.var_icon.set(tpl.get("icon", "⚡"))
        self.var_title.set(tpl.get("title", ""))
        self.var_desc.set(tpl.get("description", ""))
        self.var_category.set(tpl.get("category", "Özel"))
        self.var_trigger_type.set(tpl.get("trigger_type", "manual"))
        self.var_trigger_param.set(tpl.get("trigger_param", ""))
        self.var_cond_type.set(tpl.get("condition_type", "always"))
        self.var_cond_value.set(tpl.get("condition_value", ""))
        self.var_error_policy.set(tpl.get("error_policy", "stop"))
        self.var_log_enabled.set(bool(tpl.get("log_enabled", True)))
        self.custom_variables = {str(k): str(v) for k, v in (tpl.get("variables") or {}).items()}

        tkeys = list(TRIGGER_TYPES.keys())
        if self.var_trigger_type.get() in tkeys:
            self.cmb_trig.current(tkeys.index(self.var_trigger_type.get()))
        ckeys = list(CONDITION_TYPES.keys())
        if self.var_cond_type.get() in ckeys:
            self.cmb_cond.current(ckeys.index(self.var_cond_type.get()))
        ekeys = list(ERROR_POLICIES.keys())
        if self.var_error_policy.get() in ekeys:
            self.cmb_err.current(ekeys.index(self.var_error_policy.get()))

        self.steps = [normalize_step(s) for s in tpl.get("steps", [])]
        self.selected_step_idx = 0 if self.steps else -1
        self._refresh_icon_buttons()
        self._refresh_trigger_label()
        self._render_variables_list()
        self._render_steps()
        self._render_step_editor()
        self._render_flow_diagram()
        self._refresh_live_preview()

    def _apply_selected_template(self) -> None:
        key = self.cmb_template.get().split(" — ")[0].strip()
        tpl = AUTOMATION_TEMPLATES.get(key)
        if not tpl:
            return
        self._load_payload_into_form(tpl)
        if self.lbl_feedback:
            self.lbl_feedback.config(text=f"Şablon yüklendi: {tpl['name']}", fg=self.pal["success_fg"])

    def _import_json(self) -> None:
        fp = filedialog.askopenfilename(
            parent=self.win,
            title="Otomasyon JSON İçe Aktar",
            filetypes=[("JSON Dosyası", "*.json"), ("Tüm Dosyalar", "*.*")],
        )
        if not fp:
            return
        try:
            with open(fp, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list) and data:
                data = data[0]
            if not isinstance(data, dict):
                raise ValueError("Geçersiz otomasyon JSON yapısı")
            self._load_payload_into_form(data)
            if self.lbl_feedback:
                self.lbl_feedback.config(text=f"JSON yüklendi: {data.get('title', fp)}", fg=self.pal["success_fg"])
        except Exception as exc:
            messagebox.showerror("JSON İçe Aktarma Hatası", str(exc), parent=self.win)

    def _export_json(self) -> None:
        payload = self._build_payload()
        if not payload:
            return
        fp = filedialog.asksaveasfilename(
            parent=self.win,
            title="Otomasyonu JSON Olarak Dışa Aktar",
            defaultextension=".json",
            filetypes=[("JSON Dosyası", "*.json")],
        )
        if not fp:
            return
        with open(fp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        if self.lbl_feedback:
            self.lbl_feedback.config(text="Otomasyon JSON olarak dışa aktarıldı.", fg=self.pal["success_fg"])

    def _add_step(self, action_key: str) -> None:
        spec = ACTION_CATALOG.get(action_key, ACTION_CATALOG["log_event"])
        self.steps.append({
            "action": action_key,
            "icon": spec["icon"],
            "title": spec["default_title"],
            "enabled": True,
            "run_if": "always",
            "run_if_expr": "",
            "params": copy.deepcopy(spec["default_params"]),
        })
        self.selected_step_idx = len(self.steps) - 1
        self._render_steps()
        self._render_step_editor()
        self._render_flow_diagram()
        self._refresh_live_preview()

    def _move_step(self, idx: int, delta: int) -> None:
        ni = idx + delta
        if 0 <= idx < len(self.steps) and 0 <= ni < len(self.steps):
            self.steps[idx], self.steps[ni] = self.steps[ni], self.steps[idx]
            self.selected_step_idx = ni
            self._render_steps()
            self._render_step_editor()
            self._render_flow_diagram()
            self._refresh_live_preview()

    def _duplicate_step(self, idx: int) -> None:
        if 0 <= idx < len(self.steps):
            dup = copy.deepcopy(self.steps[idx])
            dup["title"] = f"{dup['title']} (Kopya)"
            self.steps.insert(idx + 1, dup)
            self.selected_step_idx = idx + 1
            self._render_steps()
            self._render_step_editor()
            self._render_flow_diagram()
            self._refresh_live_preview()

    def _delete_step(self, idx: int) -> None:
        if 0 <= idx < len(self.steps):
            self.steps.pop(idx)
            self.selected_step_idx = -1 if not self.steps else min(idx, len(self.steps) - 1)
            self._render_steps()
            self._render_step_editor()
            self._render_flow_diagram()
            self._refresh_live_preview()

    def _select_step(self, idx: int) -> None:
        self.selected_step_idx = idx
        self._render_steps()
        self._render_step_editor()
        self._render_flow_diagram()

    def _render_steps(self) -> None:
        if not self.steps_container:
            return
        p = self.pal
        for ch in self.steps_container.winfo_children():
            ch.destroy()

        if hasattr(self, "lbl_step_count"):
            self.lbl_step_count.config(text=f"{len(self.steps)} adım")

        if not self.steps:
            tk.Label(
                self.steps_container,
                text="Henüz adım eklenmedi.\nYukarıdaki aksiyon kütüphanesinden adım ekleyin.",
                bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(8), justify=tk.CENTER, pady=24,
            ).pack(fill=tk.X)
            return

        for idx, st in enumerate(self.steps):
            is_sel = (idx == self.selected_step_idx)
            bg = p["bg_active_line"] if is_sel else p["bg_input"]
            brd = p["accent_secondary"] if is_sel else p["border"]
            card = tk.Frame(
                self.steps_container, bg=bg, padx=8, pady=6, cursor="hand2",
                highlightthickness=1, highlightbackground=brd,
            )
            card.pack(fill=tk.X, pady=3)

            top = tk.Frame(card, bg=bg)
            top.pack(fill=tk.X)
            tk.Label(top, text=f"#{idx + 1}", bg=bg, fg=p["accent_secondary"], font=apple_font(8, "bold")).pack(side=tk.LEFT, padx=(0, 5))
            title_txt = f"{st['icon']}  {st['title']}" + ("" if st.get("enabled", True) else " (Pasif)")
            tk.Label(top, text=title_txt, bg=bg, fg=p["text_primary"], font=apple_font(8, "bold")).pack(side=tk.LEFT)

            btns = tk.Frame(top, bg=bg)
            btns.pack(side=tk.RIGHT)
            for lbl, cmd in [
                ("↑", lambda i=idx: self._move_step(i, -1)),
                ("↓", lambda i=idx: self._move_step(i, 1)),
                ("⧉", lambda i=idx: self._duplicate_step(i)),
                ("✕", lambda i=idx: self._delete_step(i)),
            ]:
                tk.Button(
                    btns, text=lbl, bg=p["glass_surface"], fg=p["text_secondary"],
                    relief=tk.FLAT, bd=0, padx=4, pady=0, font=apple_font(7, "bold"), cursor="hand2",
                    command=cmd,
                ).pack(side=tk.LEFT, padx=1)

            guard_lbl = STEP_RUN_CONDITIONS.get(st.get("run_if", "always"), "Her zaman")
            guard_prefix = f"[{guard_lbl}] " if st.get("run_if", "always") != "always" else ""
            sub_lbl = tk.Label(card, text=f"{guard_prefix}{format_step_summary(st)}", bg=bg, fg=p["text_secondary"], font=apple_font(7), anchor="w")
            sub_lbl.pack(fill=tk.X, pady=(2, 0))

            for w in (card, top, sub_lbl):
                w.bind("<Button-1>", lambda _e, i=idx: self._select_step(i))

    def _render_step_editor(self) -> None:
        if not self.step_editor_frame:
            return
        p = self.pal
        for ch in self.step_editor_frame.winfo_children():
            ch.destroy()

        if not (0 <= self.selected_step_idx < len(self.steps)):
            tk.Label(
                self.step_editor_frame,
                text="Düzenlemek için soldan bir iş akışı adımı seçin.",
                bg=p["glass_surface"], fg=p["text_muted"], font=apple_font(8), wraplength=260, justify=tk.LEFT,
            ).pack(anchor="w", pady=12)
            return

        step = self.steps[self.selected_step_idx]
        act_spec = ACTION_CATALOG.get(step["action"], ACTION_CATALOG["log_event"])

        tk.Label(
            self.step_editor_frame, text=f"{step['icon']}  {act_spec['label']}",
            bg=p["glass_surface"], fg=p["accent_secondary"], font=apple_font(9, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 6))

        tk.Label(self.step_editor_frame, text="Adım Başlığı", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8), anchor="w").pack(fill=tk.X)
        v_title = tk.StringVar(value=step["title"])
        e_title = tk.Entry(
            self.step_editor_frame, textvariable=v_title, bg=p["bg_input"], fg=p["text_primary"],
            relief=tk.FLAT, font=apple_font(8), highlightthickness=1, highlightbackground=p["border"],
        )
        e_title.pack(fill=tk.X, ipady=3, pady=(2, 6))
        e_title.bind("<KeyRelease>", lambda _e: (step.__setitem__("title", v_title.get()), self._render_steps(), self._render_flow_diagram(), self._refresh_live_preview()))

        v_en = tk.BooleanVar(value=bool(step.get("enabled", True)))
        tk.Checkbutton(
            self.step_editor_frame, text="Bu adımı çalıştır (Etkin)", variable=v_en,
            bg=p["glass_surface"], fg=p["text_primary"], selectcolor=p["bg_input"],
            activebackground=p["glass_surface"], font=apple_font(8), anchor="w",
            command=lambda: (step.__setitem__("enabled", v_en.get()), self._render_steps(), self._render_flow_diagram(), self._refresh_live_preview()),
        ).pack(fill=tk.X, pady=(0, 6))

        tk.Label(self.step_editor_frame, text="Adım Koşulu (Ne Zaman Çalışsın?):", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8), anchor="w").pack(fill=tk.X)
        guard_items = [f"{k} — {v}" for k, v in STEP_RUN_CONDITIONS.items()]
        cmb_g = ttk.Combobox(self.step_editor_frame, values=guard_items, state="readonly", font=apple_font(8))
        gkeys = list(STEP_RUN_CONDITIONS.keys())
        cur_g = step.get("run_if", "always")
        cmb_g.current(gkeys.index(cur_g) if cur_g in gkeys else 0)
        cmb_g.pack(fill=tk.X, pady=(2, 4))
        cmb_g.bind("<<ComboboxSelected>>", lambda _e: (step.__setitem__("run_if", cmb_g.get().split(" — ")[0].strip()), self._render_steps(), self._render_flow_diagram()))

        v_gexpr = tk.StringVar(value=step.get("run_if_expr", ""))
        e_gexpr = tk.Entry(
            self.step_editor_frame, textvariable=v_gexpr, bg=p["bg_input"], fg=p["text_primary"],
            relief=tk.FLAT, font=apple_font(8), highlightthickness=1, highlightbackground=p["border"],
        )
        e_gexpr.pack(fill=tk.X, ipady=2, pady=(0, 8))
        e_gexpr.bind("<KeyRelease>", lambda _e: step.__setitem__("run_if_expr", v_gexpr.get()))

        param_labels = {
            "scope": "Denetim Kapsamı",
            "auto_fix": "Otomatik Düzeltme Uygula",
            "pattern": "Dosya Deseni",
            "output": "Çıktı Dosyası",
            "file_path": "Dosya Yolu ({{workspace}} destekli)",
            "mode": "Çalışma / Yazma Modu",
            "output_var": "Sonuç Değişken Adı",
            "npc_name": "NPC / Düşman Adı",
            "role": "NPC Rolü",
            "hp": "Can (HP)",
            "target_dir": "Hedef Klasör",
            "suite": "Test Paketi",
            "strict": "Sıkı Doğrulama Modu",
            "entry_file": "Giriş Scripti",
            "output_dir": "Çıktı Dizini",
            "optimize": "Optimizasyon Açık",
            "package_name": "Android Paket Adı",
            "release_mode": "Release Modu",
            "source_dir": "Kaynak Dizin",
            "target_file": "Manifest Dosyası",
            "include_ext": "Dahil Uzantılar",
            "manifest_file": "Sürüm JSON Dosyası",
            "bump_type": "Artış Türü",
            "target": "Hedef Dizin",
            "compress": "ZIP Arşivi Olarak Sıkıştır",
            "max_bytes": "Maks. Okuma (Bayt)",
            "content": "Dosya İçeriği ({{var}} destekli)",
            "find_text": "Aranacak Metin",
            "replace_text": "Yeni Metin",
            "dry_run": "Güvenli Önizleme (Dry-Run)",
            "var_name": "Değişken Adı",
            "var_value": "Değişken Değeri",
            "left_expr": "Sol İfade",
            "operator": "Karşılaştırma Operatörü",
            "right_expr": "Sağ İfade",
            "on_fail": "Başarısızlıkta",
            "delay_ms": "Bekleme Süresi (ms)",
            "target_automation_id": "Hedef Otomasyon ID",
            "command": "Çalıştırılacak Komut",
            "cwd": "Çalışma Dizini",
            "timeout_sec": "Zaman Aşımı (sn)",
            "code": "Python Kodu (vars, result)",
            "action": "Git İşlemi",
            "method": "HTTP Metodu",
            "url": "Webhook / API URL",
            "body_json": "JSON Gövde",
            "message": "Bildirim / Kayıt Mesajı",
            "level": "Önem Düzeyi",
            "tag": "Logger Etiketi",
            "output_path": "Rapor Çıktı Dosyası",
            "format": "Rapor Formatı",
            "title": "Rapor Başlığı",
        }
        combo_choices: Dict[str, List[str]] = {
            "scope": ["Aktif Dosya", "Tüm Proje", "Sadece .sart"],
            "mode": ["validate", "overwrite", "append"],
            "role": ["guard", "merchant", "boss", "companion", "patrol"],
            "suite": ["Birim Testleri", "Tam Regresyon", "SART Doğrulama"],
            "bump_type": ["patch", "minor", "major"],
            "operator": ["equals", "not_equals", "contains", "not_empty", "file_exists", "gt", "lt"],
            "on_fail": ["stop", "warn"],
            "action": ["status", "diff_stat", "log_last"],
            "method": ["POST", "GET", "PUT"],
            "level": ["Bilgi", "Başarı", "Uyarı", "Hata"],
            "format": ["markdown", "html"],
        }

        params = step["params"]
        for pkey, pval in list(params.items()):
            lbl_text = param_labels.get(pkey, pkey)
            if isinstance(pval, bool):
                vb = tk.BooleanVar(value=pval)
                tk.Checkbutton(
                    self.step_editor_frame, text=lbl_text, variable=vb,
                    bg=p["glass_surface"], fg=p["text_primary"], selectcolor=p["bg_input"],
                    activebackground=p["glass_surface"], font=apple_font(8), anchor="w",
                    command=lambda k=pkey, v=vb: (params.__setitem__(k, v.get()), self._render_steps(), self._render_flow_diagram()),
                ).pack(fill=tk.X, pady=2)
                continue

            tk.Label(self.step_editor_frame, text=lbl_text, bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8), anchor="w").pack(fill=tk.X, pady=(2, 0))
            if pkey in ("content", "code", "body_json"):
                txt = tk.Text(
                    self.step_editor_frame, height=4, bg=p["bg_input"], fg=p["code_fg"],
                    relief=tk.FLAT, font=("Consolas", 8), highlightthickness=1, highlightbackground=p["border"],
                )
                txt.insert("1.0", str(pval))
                txt.pack(fill=tk.X, pady=(2, 4))
                txt.bind("<KeyRelease>", lambda _e, k=pkey, w=txt: (params.__setitem__(k, w.get("1.0", "end-1c")), self._render_steps()))
            elif pkey in combo_choices:
                vs = tk.StringVar(value=str(pval))
                cb = ttk.Combobox(self.step_editor_frame, textvariable=vs, values=combo_choices[pkey], state="readonly", font=apple_font(8))
                cb.pack(fill=tk.X, pady=(2, 4))
                cb.bind("<<ComboboxSelected>>", lambda _e, k=pkey, v=vs: (params.__setitem__(k, v.get()), self._render_steps(), self._render_flow_diagram()))
            else:
                vs = tk.StringVar(value=str(pval))
                ent = tk.Entry(
                    self.step_editor_frame, textvariable=vs, bg=p["bg_input"], fg=p["text_primary"],
                    relief=tk.FLAT, font=apple_font(8), highlightthickness=1, highlightbackground=p["border"],
                )
                ent.pack(fill=tk.X, ipady=3, pady=(2, 4))

                def _sync_p(_e: Any = None, k: str = pkey, v: tk.StringVar = vs, orig: Any = pval) -> None:
                    raw_v = v.get()
                    if isinstance(orig, int):
                        try:
                            params[k] = int(raw_v)
                        except ValueError:
                            params[k] = 0
                    else:
                        params[k] = raw_v
                    self._render_steps()
                    self._render_flow_diagram()
                    self._refresh_live_preview()

                ent.bind("<KeyRelease>", _sync_p)

    def _render_flow_diagram(self) -> None:
        cv = self.flow_canvas
        if not cv or not cv.winfo_exists():
            return
        p = self.pal
        cv.delete("all")
        w = max(300, cv.winfo_width() or 320)
        cx = w // 2
        bw = min(260, w - 36)
        x0, x1 = cx - bw // 2, cx + bw // 2
        y = 18

        nodes: List[Dict[str, Any]] = [
            {
                "kind": "trigger",
                "title": f"{TRIGGER_TYPES.get(self.var_trigger_type.get(), {}).get('icon', '▶')} Tetikleyici",
                "sub": build_trigger_summary(self.var_trigger_type.get(), self.var_trigger_param.get()),
                "fill": p["bg_sidebar"],
                "border": p["accent_secondary"],
                "idx": -1,
            },
            {
                "kind": "cond",
                "title": "⚖ Koşul & Değişkenler",
                "sub": f"{CONDITION_TYPES.get(self.var_cond_type.get(), CONDITION_TYPES['always'])['label']} ({len(self.custom_variables)} var)",
                "fill": p["glass_surface"],
                "border": p["border"],
                "idx": -1,
            },
        ]
        for idx, st in enumerate(self.steps):
            is_sel = (idx == self.selected_step_idx)
            nodes.append({
                "kind": "step",
                "title": f"#{idx + 1} {st['icon']} {st['title']}",
                "sub": format_step_summary(st)[:38],
                "fill": p["bg_active_line"] if is_sel else p["glass_surface"],
                "border": p["accent_secondary"] if is_sel else p["border"],
                "idx": idx,
            })
        nodes.append({
            "kind": "done",
            "title": "✅ Akış Sonu & SuraLogger",
            "sub": ERROR_POLICIES.get(self.var_error_policy.get(), "Hata olursa durdur"),
            "fill": p["success_bg"],
            "border": p["success_fg"],
            "idx": -1,
        })

        for n_i, node in enumerate(nodes):
            bh = 44
            rect_id = cv.create_rectangle(x0, y, x1, y + bh, fill=node["fill"], outline=node["border"], width=2 if node["idx"] == self.selected_step_idx else 1)
            t1 = cv.create_text(x0 + 10, y + 14, text=node["title"], anchor="w", fill=p["text_primary"], font=apple_font(8, "bold"))
            t2 = cv.create_text(x0 + 10, y + 30, text=node["sub"], anchor="w", fill=p["text_secondary"], font=apple_font(7))
            if node["idx"] >= 0:
                s_idx = node["idx"]
                for cid in (rect_id, t1, t2):
                    cv.tag_bind(cid, "<Button-1>", lambda _e, si=s_idx: self._select_step(si))
            if n_i < len(nodes) - 1:
                cv.create_line(cx, y + bh, cx, y + bh + 16, fill=p["accent_secondary"], width=2, arrow=tk.LAST)
            y += bh + 16

        cv.configure(scrollregion=(0, 0, w, y + 20))

    def _refresh_live_preview(self) -> None:
        if not self.preview_summary_lbl:
            return
        title = self.var_title.get().strip() or "Adsız Otomasyon"
        trig_str = build_trigger_summary(self.var_trigger_type.get(), self.var_trigger_param.get())
        cond_lbl = CONDITION_TYPES.get(self.var_cond_type.get(), CONDITION_TYPES["always"])["label"]
        err_lbl = ERROR_POLICIES.get(self.var_error_policy.get(), "Hata olursa durdur")
        active_steps = [s for s in self.steps if s.get("enabled", True)]
        chain = " → ".join([f"{s['icon']} {s['title']}" for s in active_steps[:4]])
        if len(active_steps) > 4:
            chain += f" (+{len(active_steps) - 4})"
        txt = (
            f"{self.var_icon.get()}  {title}  [{self.var_category.get()}]\n"
            f"Tetikleyici: {trig_str}  •  Değişken: {len(self.custom_variables)}\n"
            f"Koşul: {cond_lbl}  •  Hata: {err_lbl}\n"
            f"Akış ({len(active_steps)} adım): {chain or 'Adım yok'}"
        )
        self.preview_summary_lbl.config(text=txt)

    def _build_payload(self) -> Optional[Dict[str, Any]]:
        title = self.var_title.get().strip()
        if not title:
            if self.lbl_feedback:
                self.lbl_feedback.config(text="Lütfen otomasyon için bir ad girin.", fg=self.pal["error"])
            return None
        if not self.steps:
            if self.lbl_feedback:
                self.lbl_feedback.config(text="En az 1 iş akışı adımı eklemelisiniz.", fg=self.pal["error"])
            return None
        trig_type = self.var_trigger_type.get()
        trig_param = self.var_trigger_param.get().strip()
        return {
            "id": self.editing_id,
            "icon": self.var_icon.get(),
            "title": title,
            "description": self.var_desc.get().strip() or "Özel yapılandırılmış SuraScript otomasyonu.",
            "category": self.var_category.get(),
            "trigger_type": trig_type,
            "trigger_param": trig_param,
            "sub": build_trigger_summary(trig_type, trig_param),
            "condition_type": self.var_cond_type.get(),
            "condition_value": self.var_cond_value.get().strip(),
            "error_policy": self.var_error_policy.get(),
            "enabled": bool(self.var_enabled.get()),
            "log_enabled": bool(self.var_log_enabled.get()),
            "variables": copy.deepcopy(self.custom_variables),
            "last": self.last_run,
            "steps": copy.deepcopy(self.steps),
            "history": self.history,
        }

    def _test_dry_run(self) -> None:
        payload = self._build_payload()
        if not payload:
            return
        report = execute_automation(
            payload,
            on_run_bug_engine=self.on_run_bug_engine,
            on_status=self.on_status,
            workspace_dir=self.workspace_dir,
            active_file=self.active_file,
            all_automations=self.all_automations,
            dry_run=True,
        )
        if self.test_output_text:
            self.test_output_text.config(state=tk.NORMAL)
            self.test_output_text.delete("1.0", tk.END)
            lines = [
                f"=== TEST ÖNİZLEME SONUCU ({report['timestamp']}, {report['duration_ms']} ms) ===",
                f"Durum: {'BAŞARILI' if report['ok'] else 'HATALI'} ({report['steps_ok']}/{report['steps_total']} adım)",
                "",
                *report["logs"],
                "",
                "--- ÇÖZÜMLENEN DEĞİŞKENLER ---",
            ]
            for vk, vv in report.get("variables", {}).items():
                lines.append(f"  {{{{{vk}}}}} = {str(vv)[:120]}")
            self.test_output_text.insert("1.0", "\n".join(lines))
            self.test_output_text.config(state=tk.DISABLED)
            if self.right_nb:
                self.right_nb.select(2)
        if self.lbl_feedback:
            self.lbl_feedback.config(
                text=f"Test önizlemesi başarılı: {report['steps_ok']}/{report['steps_total']} adım ({report['duration_ms']} ms)",
                fg=self.pal["success_fg"],
            )

    def _on_save(self) -> None:
        payload = self._build_payload()
        if not payload:
            return
        self.result = payload
        self.win.destroy()

    def _on_cancel(self) -> None:
        self.result = None
        self.win.destroy()
