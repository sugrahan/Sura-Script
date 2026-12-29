"""
Real-Time Live Script Preview Screen for SuraScript Studio.
Parses 2D, 3D (SuraGL), and Gameplay commands in real time on every code edit
and renders an interactive visual 2D or 3D editor viewport inside the IDE.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple
import tkinter as tk

_NAMED_COLORS: Dict[str, str] = {
    "red": "#ef4444",
    "bright_red": "#ff5555",
    "green": "#22c55e",
    "bright_green": "#4ade80",
    "blue": "#3b82f6",
    "bright_blue": "#60a5fa",
    "cyan": "#06b6d4",
    "bright_cyan": "#22d3ee",
    "yellow": "#eab308",
    "bright_yellow": "#facc15",
    "magenta": "#d946ef",
    "purple": "#a855f7",
    "orange": "#f97316",
    "white": "#f8fafc",
    "gray": "#94a3b8",
    "grey": "#94a3b8",
    "black": "#090d16",
}

_SKYBOX_PALETTES: Dict[str, Tuple[str, str, str]] = {
    "day": ("#2563eb", "#93c5fd", "#1e3a2f"),
    "daylight": ("#2563eb", "#93c5fd", "#1e3a2f"),
    "clear": ("#2563eb", "#93c5fd", "#1e3a2f"),
    "natural": ("#2563eb", "#93c5fd", "#1e3a2f"),
    "cyberpunk": ("#090418", "#581c87", "#0f172a"),
    "sunset": ("#451a03", "#ea580c", "#1c1917"),
    "night": ("#020617", "#0f172a", "#090d16"),
    "dungeon": ("#09080a", "#291d18", "#14100d"),
    "void": ("#05070c", "#111827", "#0b0f17"),
}


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(str(val).strip().strip('"').strip("'"))
    except (TypeError, ValueError):
        return default


def _clamp_byte(val: float) -> int:
    return max(0, min(255, int(round(val))))


def _rgb_to_hex(r: float, g: float, b: float) -> str:
    if r <= 1.0 and g <= 1.0 and b <= 1.0:
        r, g, b = r * 255.0, g * 255.0, b * 255.0
    return f"#{_clamp_byte(r):02x}{_clamp_byte(g):02x}{_clamp_byte(b):02x}"


def _shade_hex(hex_col: str, factor: float) -> str:
    h = hex_col.lstrip("#")
    if len(h) != 6:
        return hex_col
    try:
        r = _clamp_byte(int(h[0:2], 16) * factor)
        g = _clamp_byte(int(h[2:4], 16) * factor)
        b = _clamp_byte(int(h[4:6], 16) * factor)
        return f"#{r:02x}{g:02x}{b:02x}"
    except ValueError:
        return hex_col


def _resolve_color(token: str, default: str = "#60a5fa") -> str:
    t = str(token).strip().strip('"').strip("'").lower()
    if not t:
        return default
    if t.startswith("#") and len(t) in (4, 7):
        return t
    if t in _NAMED_COLORS:
        return _NAMED_COLORS[t]
    if "," in t:
        parts = [p.strip() for p in t.split(",")]
        if len(parts) >= 3:
            return _rgb_to_hex(_safe_float(parts[0]), _safe_float(parts[1]), _safe_float(parts[2]))
    return default


def _split_cmd_parts(line: str) -> List[str]:
    """Splits slash-delimited command arguments while keeping quoted text intact."""
    parts: List[str] = []
    buf: List[str] = []
    in_quote: Optional[str] = None
    for ch in line:
        if ch in ('"', "'"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
            buf.append(ch)
        elif ch == "/" and in_quote is None:
            parts.append("".join(buf).strip())
            buf.clear()
        else:
            buf.append(ch)
    if buf or line.endswith("/"):
        parts.append("".join(buf).strip())
    return parts


@dataclass
class LivePreviewState:
    mode: str = "2d"  # "2d", "3d", "hybrid", "empty"
    command_count: int = 0
    screen_w: int = 800
    screen_h: int = 600
    title: str = "SuraScript Sahne"
    clear_color: str = "#0d1320"
    skybox: str = "day"
    scene_mode: str = "dungeon"
    lut: str = "default"
    weather: str = "clear"
    fog_density: float = 0.0
    fog_color: str = "#1e293b"
    time_of_day: float = 12.0
    hud_hp: Optional[int] = None
    hud_max_hp: int = 100
    hud_coin: int = 0
    hud_logs: List[str] = field(default_factory=list)
    registered_sprites: List[str] = field(default_factory=list)
    tilemap_rows: List[str] = field(default_factory=list)
    shapes_2d: List[Dict[str, Any]] = field(default_factory=list)
    entities_2d: List[Dict[str, Any]] = field(default_factory=list)
    lights_2d: List[Dict[str, Any]] = field(default_factory=list)
    lights_3d: List[Dict[str, Any]] = field(default_factory=list)
    objects_3d: List[Dict[str, Any]] = field(default_factory=list)
    chunks_3d: List[Dict[str, Any]] = field(default_factory=list)
    terrain_grid: Optional[Dict[str, Any]] = None
    dialogues: List[str] = field(default_factory=list)
    behaviors_bound: List[str] = field(default_factory=list)


def parse_live_preview_state(code: str) -> LivePreviewState:
    """Parses SuraScript code statically into a structured preview scene model."""
    state = LivePreviewState()
    if not code or not code.strip():
        state.mode = "empty"
        return state

    has_2d = False
    has_3d = False

    for raw_line in code.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("//") or line.startswith("#"):
            continue
        if not line.startswith(".") and ":" not in line:
            continue

        state.command_count += 1
        # Support both dot-notation (.cat.act/a/b) and legacy uppercase (CAT:ACT a, b)
        if not line.startswith(".") and ":" in line:
            try:
                from surascript.engine.commands import commands_hub
                from surascript.engine.bug_engine import LEGACY_COMMAND_MAP
                head_raw, _, rest_raw = line.partition(" ")
                leg_key = head_raw.strip().upper()
                mapped = commands_hub.legacy_aliases.get(leg_key) or LEGACY_COMMAND_MAP.get(leg_key)
                if mapped:
                    cmd = mapped.lower()
                    import re as _re
                    args = [
                        t.strip() for t in _re.findall(r'(?:[^,"\']|"[^"]*"|\'[^\']*\')+', rest_raw)
                        if t.strip()
                    ]
                else:
                    parts = _split_cmd_parts(line)
                    cmd = parts[0].lower()
                    args = parts[1:]
            except Exception:
                parts = _split_cmd_parts(line)
                cmd = parts[0].lower()
                args = parts[1:]
        else:
            parts = _split_cmd_parts(line)
            cmd = parts[0].lower()
            args = parts[1:]

        # ---------------- Window / Screen / Gameplay HUD ----------------
        if cmd.startswith(".app.window.title") and args:
            state.title = args[0].strip('"').strip("'")
        elif "init.screen" in cmd or cmd.startswith(".engine2d.init"):
            has_2d = True
            if len(args) >= 2:
                state.screen_w = max(160, int(_safe_float(args[0], 800)))
                state.screen_h = max(120, int(_safe_float(args[1], 600)))
        elif cmd.startswith(".gameplay.set.hp") and args:
            state.hud_hp = int(_safe_float(args[0], 100))
        elif cmd.startswith(".gameplay.set.max.hp") and args:
            state.hud_max_hp = max(1, int(_safe_float(args[0], 100)))
        elif (cmd.startswith(".gameplay.add.coin") or cmd.startswith(".gameplay.add.gold")) and args:
            state.hud_coin += int(_safe_float(args[0], 0))
        elif cmd.startswith(".gameplay.log") and args:
            state.hud_logs.append(args[0].strip('"').strip("'"))

        # ---------------- 3D & SuraGL ----------------
        elif cmd.startswith(".suragl.") or cmd.startswith("suragl:"):
            has_3d = True
            if "init" in cmd:
                if len(args) >= 2:
                    state.screen_w = max(320, int(_safe_float(args[0], 1280)))
                    state.screen_h = max(240, int(_safe_float(args[1], 720)))
                if len(args) >= 3:
                    state.title = args[2].strip('"').strip("'")
            elif "set.skybox" in cmd and args:
                state.skybox = args[0].lower()
            elif "set.scene_mode" in cmd or "scene.mode" in cmd:
                if args:
                    state.scene_mode = args[0].lower()
            elif "set.lut" in cmd and args:
                state.lut = args[0].lower()
            elif ("set.fog" in cmd or "volumetric.fog" in cmd) and args:
                state.fog_color = _resolve_color(args[0], "#1e293b")
                if len(args) >= 2:
                    state.fog_density = _safe_float(args[1], 0.03)
            elif "set.time" in cmd and args:
                state.time_of_day = _safe_float(args[0], 12.0)
            elif "world.set_terrain" in cmd and len(args) >= 6:
                try:
                    import base64
                    import json as _json
                    import zlib

                    c = max(2, int(args[0]))
                    r = max(2, int(args[1]))
                    ww = _safe_float(args[2], 120.0)
                    wd = _safe_float(args[3], 120.0)
                    raw = zlib.decompress(base64.urlsafe_b64decode(args[5].encode("ascii"))).decode("utf-8")
                    td = _json.loads(raw)
                    state.terrain_grid = {
                        "cols": c,
                        "rows": r,
                        "w": ww,
                        "d": wd,
                        "h": td.get("h", []),
                        "s": td.get("s", []),
                    }
                except Exception:
                    pass
            elif "add.light" in cmd and len(args) >= 4:
                name = args[0]
                x, y, z = _safe_float(args[1]), _safe_float(args[2], 2.0), _safe_float(args[3])
                if len(args) >= 7:
                    col = _rgb_to_hex(_safe_float(args[4], 1.0), _safe_float(args[5], 0.9), _safe_float(args[6], 0.7))
                else:
                    col = "#ffd166"
                intensity = _safe_float(args[7], 3.0) if len(args) >= 8 else 3.0
                radius = _safe_float(args[8], 10.0) if len(args) >= 9 else 10.0
                state.lights_3d.append({"name": name, "x": x, "y": y, "z": z, "color": col, "intensity": intensity, "radius": radius})

        elif cmd.startswith(".chunk.create") and len(args) >= 3:
            has_3d = True
            state.chunks_3d.append({
                "name": args[0],
                "x": _safe_float(args[1]),
                "z": _safe_float(args[2]),
                "size": _safe_float(args[3], 16.0) if len(args) >= 4 else 16.0,
            })

        elif cmd.startswith(".model.spawn") or cmd.startswith(".3d.model.spawn") or cmd.startswith(".super.vehicle.spawn"):
            has_3d = True
            is_veh = "vehicle" in cmd
            obj_name = args[0] if args else ("vehicle" if is_veh else "model")
            obj_kind_arg = str(args[1]).lower() if len(args) >= 2 else ""
            if len(args) >= 5:
                x = _safe_float(args[-3], 0.0)
                y = _safe_float(args[-2], 0.0)
                z = _safe_float(args[-1], 0.0)
            elif len(args) >= 4:
                x = _safe_float(args[1], 0.0)
                y = _safe_float(args[2], 0.0)
                z = _safe_float(args[3], 0.0)
            else:
                x = len(state.objects_3d) * 2.5
                y, z = 0.0, 0.0
            k_tag = "vehicle" if is_veh else obj_kind_arg or "model"
            col = "#38bdf8" if is_veh else ("#22c55e" if "tree" in k_tag else ("#f59e0b" if "tower" in k_tag or "house" in k_tag else "#a78bfa"))
            state.objects_3d.append({"name": obj_name, "kind": k_tag, "x": x, "y": y, "z": z, "color": col})

        elif "spawn.moveable.player3d" in cmd:
            has_3d = True
            x = _safe_float(args[0], 0.0) if args else 0.0
            y = _safe_float(args[1], 0.0) if len(args) >= 2 else 0.0
            z = _safe_float(args[2], 0.0) if len(args) >= 3 else 0.0
            state.objects_3d.append({"name": "Oyuncu3D", "kind": "player", "x": x, "y": y, "z": z, "color": "#facc15"})

        elif cmd.startswith(".super.env.set_weather") and args:
            has_3d = True
            state.weather = args[0].lower()
        elif cmd.startswith(".super.env.set_time") and args:
            has_3d = True
            state.time_of_day = _safe_float(args[0], 12.0)

        # ---------------- 2D Engine & Gameplay ----------------
        elif cmd.startswith(".engine2d.clear") or cmd.startswith(".surascriptengine.clear.screen"):
            has_2d = True
            if len(args) >= 3:
                state.clear_color = _rgb_to_hex(_safe_float(args[0]), _safe_float(args[1]), _safe_float(args[2]))
            elif args:
                state.clear_color = _resolve_color(args[0], "#0d1320")

        elif (cmd.startswith(".draw.rect") or cmd.startswith(".image.draw.rect") or cmd.startswith(".image.draw.box") or cmd.startswith(".surascriptengine.draw.box")) and len(args) >= 4:
            has_2d = True
            state.shapes_2d.append({
                "kind": "rect",
                "x": _safe_float(args[0]),
                "y": _safe_float(args[1]),
                "w": _safe_float(args[2], 40.0),
                "h": _safe_float(args[3], 40.0),
                "color": _resolve_color(args[4], "#38bdf8") if len(args) >= 5 else "#38bdf8",
            })

        elif cmd.startswith(".physics.hitbox.box") and len(args) >= 3:
            has_2d = True
            idx = len(state.shapes_2d)
            w_val = _safe_float(args[1], 48.0)
            h_val = _safe_float(args[2], 48.0)
            state.shapes_2d.append({
                "kind": "rect",
                "x": 60 + (idx % 4) * 140,
                "y": 140 + (idx // 4) * 110,
                "w": max(20.0, min(240.0, w_val)),
                "h": max(20.0, min(180.0, h_val)),
                "color": "#10b981",
                "label": args[0],
            })

        elif (cmd.startswith(".draw.circle") or cmd.startswith(".image.draw.circle")) and len(args) >= 3:
            has_2d = True
            state.shapes_2d.append({
                "kind": "circle",
                "x": _safe_float(args[0]),
                "y": _safe_float(args[1]),
                "r": _safe_float(args[2], 18.0),
                "color": _resolve_color(args[3], "#facc15") if len(args) >= 4 else "#facc15",
            })

        elif (cmd.startswith(".draw.line") or cmd.startswith(".image.draw.line")) and len(args) >= 4:
            has_2d = True
            state.shapes_2d.append({
                "kind": "line",
                "x1": _safe_float(args[0]),
                "y1": _safe_float(args[1]),
                "x2": _safe_float(args[2]),
                "y2": _safe_float(args[3]),
                "color": _resolve_color(args[4], "#f8fafc") if len(args) >= 5 else "#f8fafc",
            })

        elif (cmd.startswith(".draw.text") or cmd.startswith(".surascriptengine.draw.text")) and len(args) >= 3:
            has_2d = True
            state.shapes_2d.append({
                "kind": "text",
                "text": args[0].strip('"').strip("'"),
                "x": _safe_float(args[1]),
                "y": _safe_float(args[2]),
                "color": _resolve_color(args[3], "#f8fafc") if len(args) >= 4 else "#f8fafc",
            })

        elif (cmd.startswith(".image.draw.text") or cmd.startswith(".ui.typewriter.text")) and len(args) >= 3:
            has_2d = True
            state.shapes_2d.append({
                "kind": "text",
                "text": args[2].strip('"').strip("'"),
                "x": _safe_float(args[0], 10.0) * 18.0,
                "y": _safe_float(args[1], 5.0) * 28.0,
                "color": _resolve_color(args[3], "#f8fafc") if len(args) >= 4 else "#f8fafc",
            })

        elif cmd.startswith(".assets.register.sprite") and args:
            has_2d = True
            state.registered_sprites.append(args[0])

        elif cmd.startswith(".assets.load.map"):
            has_2d = True
            if not state.tilemap_rows:
                state.tilemap_rows = [
                    "################",
                    "#..#...........#",
                    "#..#..#######..#",
                    "#........#.....#",
                    "####.###.#..$..#",
                    "#...........#..#",
                    "################",
                ]

        elif "tilemap" in cmd and args:
            has_2d = True
            raw_rows = "/".join(args).replace("\\n", "\n")
            rows = [r.strip('"').strip("'") for r in raw_rows.splitlines() if r.strip()]
            if rows:
                state.tilemap_rows = rows[:32]

        elif "procgen.dungeon.bsp" in cmd:
            has_2d = True
            if not state.tilemap_rows:
                state.tilemap_rows = [
                    "################",
                    "#....#.........#",
                    "#....#..#####..#",
                    "#.......#...#..#",
                    "####.###....#..#",
                    "#...........#..#",
                    "################",
                ]

        elif "spawn.moveable.player2d" in cmd or cmd.startswith(".player2d") or cmd.startswith(".enemy.spawn") or cmd.startswith(".npc.create"):
            is_player = "player" in cmd
            if has_3d and not has_2d and (cmd.startswith(".enemy.spawn") or cmd.startswith(".npc.create")):
                # World3D NPC/Enemy placement
                ename = args[1].strip('"').strip("'") if len(args) >= 2 else (args[0] if args else "NPC")
                ex = _safe_float(args[2], 0.0) if len(args) >= 3 else 0.0
                ez = _safe_float(args[3], 0.0) if len(args) >= 4 else 0.0
                state.objects_3d.append({
                    "name": ename,
                    "kind": "enemy" if "enemy" in cmd else "npc",
                    "x": ex, "y": 0.0, "z": ez,
                    "color": "#ef4444" if "enemy" in cmd else "#22c55e",
                })
            else:
                has_2d = True
                if cmd.startswith(".enemy.spawn") and len(args) >= 6:
                    x = _safe_float(args[0], 6.0)
                    y = _safe_float(args[1], 4.0)
                    ename = args[4].strip('"').strip("'") if len(args) >= 5 else args[0]
                    col = _resolve_color(args[6], "#ef4444") if len(args) >= 7 else "#ef4444"
                else:
                    x = _safe_float(args[0], 6.0) if args else 6.0
                    y = _safe_float(args[1], 4.0) if len(args) >= 2 else 4.0
                    ename = "Player" if is_player else (args[0].strip('"').strip("'") if args else "NPC")
                    col = _resolve_color(args[-1], "#facc15" if is_player else "#ef4444") if args else "#facc15"
                state.entities_2d.append({
                    "name": ename,
                    "kind": "player" if is_player else "enemy",
                    "x": x, "y": y,
                    "glyph": "@" if is_player else "E",
                    "color": col,
                })

        elif "light2d" in cmd and len(args) >= 3:
            has_2d = True
            state.lights_2d.append({
                "x": _safe_float(args[1] if len(args) >= 4 else args[0]),
                "y": _safe_float(args[2] if len(args) >= 4 else args[1]),
                "radius": _safe_float(args[3] if len(args) >= 4 else args[2], 80.0),
                "color": "#ff9f1c",
            })

        elif cmd.startswith(".npc.bind_behavior") or cmd.startswith(".behavior."):
            state.behaviors_bound.append("/".join(args) if args else cmd)
        elif cmd.startswith(".dialogue.show") and len(args) >= 2:
            state.dialogues.append(args[1].strip('"').strip("'"))

    if has_2d and has_3d:
        state.mode = "hybrid"
    elif has_3d:
        state.mode = "3d"
    elif has_2d:
        state.mode = "2d"
    elif state.command_count > 0:
        state.mode = "2d"
    else:
        state.mode = "empty"
    return state


class LiveScriptPreviewPanel(tk.Frame):
    """
    Docked real-time visual 2D / 3D preview screen rendered inside SuraScript Studio.
    Supports interactive 3D orbit/zoom, shaded buildings/terrain, 2D stage grid & HUD.
    """

    def __init__(
        self,
        parent: tk.Widget,
        code_getter: Optional[Callable[[], str]] = None,
        locked_mode: Optional[str] = None,
        **kwargs: Any,
    ):
        from surascript.editor.apple_theme import get_tahoe_palette
        self.pal = get_tahoe_palette()
        super().__init__(parent, bg=self.pal["bg_primary"], **kwargs)
        self.code_getter = code_getter
        self.locked_mode: Optional[str] = locked_mode if locked_mode in ("2d", "3d") else None
        self.auto_live_var = tk.BooleanVar(value=True)
        self.animate_var = tk.BooleanVar(value=False)
        self.yaw_deg: float = 35.0
        self.pitch_deg: float = 28.0
        self.zoom_factor: float = 1.0
        self.anim_phase: float = 0.0
        self._drag_last: Optional[Tuple[int, int]] = None
        self._debounce_job: Optional[str] = None
        self._anim_job: Optional[str] = None
        self._last_state: LivePreviewState = LivePreviewState(mode=self.locked_mode or "empty")

        self._build_ui()
        self.bind("<Destroy>", self._on_destroy)

    def _on_destroy(self, _e: Any = None) -> None:
        for attr in ("_debounce_job", "_anim_job"):
            job = getattr(self, attr, None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
                setattr(self, attr, None)

    def set_locked_mode(self, mode: Optional[str]) -> None:
        """Restricts live viewport strictly to '2d' or '3d' (no cross-mode rendering)."""
        self.locked_mode = mode if mode in ("2d", "3d") else None
        self.refresh_now()

    def _build_ui(self) -> None:
        p = self.pal
        bar = tk.Frame(self, bg=p["bg_topbar"], padx=8, pady=5)
        bar.pack(side=tk.TOP, fill=tk.X)

        self.mode_badge = tk.Label(
            bar, text="2D EDİTÖR EKRANI", bg=p["glass_surface"], fg=p["accent_secondary"],
            font=("Segoe UI", 8, "bold"), padx=8, pady=2
        )
        self.mode_badge.pack(side=tk.LEFT)

        tk.Checkbutton(
            bar, text="Canlı", variable=self.auto_live_var,
            bg=p["bg_topbar"], fg=p["text_primary"], selectcolor=p["bg_input"],
            activebackground=p["bg_topbar"], font=("Segoe UI", 8), bd=0
        ).pack(side=tk.LEFT, padx=(6, 2))

        tk.Button(
            bar, text="🔄", bg=p["glass_surface"], fg=p["text_primary"], relief=tk.FLAT, padx=6, pady=2,
            font=("Segoe UI", 8, "bold"), cursor="hand2", command=self.refresh_now
        ).pack(side=tk.LEFT, padx=2)

        tk.Button(
            bar, text="↺", bg=p["glass_surface"], fg=p["text_primary"], relief=tk.FLAT, padx=5, pady=2,
            font=("Segoe UI", 8), cursor="hand2", command=lambda: self._rotate_camera(-15.0)
        ).pack(side=tk.LEFT, padx=1)
        tk.Button(
            bar, text="↻", bg=p["glass_surface"], fg=p["text_primary"], relief=tk.FLAT, padx=5, pady=2,
            font=("Segoe UI", 8), cursor="hand2", command=lambda: self._rotate_camera(15.0)
        ).pack(side=tk.LEFT, padx=1)

        self.anim_btn = tk.Checkbutton(
            bar, text="▶", variable=self.animate_var, indicatoron=False,
            bg=p["glass_surface"], fg=p["success_fg"], selectcolor=p["accent_secondary"],
            font=("Segoe UI", 8, "bold"), padx=6, pady=2, bd=0,
            command=self._toggle_animation
        )
        self.anim_btn.pack(side=tk.RIGHT, padx=2)

        self.canvas = tk.Canvas(self, bg="#0d1320", highlightthickness=1, highlightbackground=p["border"], bd=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=6, pady=(6, 3))
        self.canvas.bind("<Configure>", lambda _e: self.render_state(self._last_state))
        self.canvas.bind("<Button-1>", self._on_canvas_down)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", lambda _e: setattr(self, "_drag_last", None))
        self.canvas.bind("<MouseWheel>", self._on_canvas_wheel)

        self.status_lbl = tk.Label(
            self, text="Kod değiştikçe anlık önizleme burada görünür.",
            bg=p["bg_topbar"], fg=p["text_secondary"], font=("Segoe UI", 8), anchor="w", padx=8, pady=4
        )
        self.status_lbl.pack(side=tk.BOTTOM, fill=tk.X)

    def _on_canvas_down(self, event: tk.Event) -> None:
        self._drag_last = (event.x, event.y)

    def _on_canvas_drag(self, event: tk.Event) -> None:
        if self._drag_last is None:
            self._drag_last = (event.x, event.y)
            return
        dx = event.x - self._drag_last[0]
        dy = event.y - self._drag_last[1]
        self._drag_last = (event.x, event.y)
        active_mode = self.locked_mode or self._last_state.mode
        if active_mode in ("3d", "hybrid"):
            self.yaw_deg = (self.yaw_deg + dx * 0.6) % 360.0
            self.pitch_deg = max(8.0, min(75.0, self.pitch_deg + dy * 0.4))
            self.render_state(self._last_state)

    def _on_canvas_wheel(self, event: tk.Event) -> None:
        step = 1.12 if event.delta > 0 else 0.89
        self.zoom_factor = max(0.45, min(2.6, self.zoom_factor * step))
        self.render_state(self._last_state)

    def _rotate_camera(self, delta_deg: float) -> None:
        self.yaw_deg = (self.yaw_deg + delta_deg) % 360.0
        self.render_state(self._last_state)

    def _toggle_animation(self) -> None:
        if self.animate_var.get():
            self._tick_animation()
        elif self._anim_job is not None:
            try:
                self.after_cancel(self._anim_job)
            except Exception:
                pass
            self._anim_job = None

    def _tick_animation(self) -> None:
        if not self.animate_var.get():
            return
        self.anim_phase += 0.25
        active_mode = self.locked_mode or self._last_state.mode
        if active_mode in ("3d", "hybrid"):
            self.yaw_deg = (self.yaw_deg + 1.5) % 360.0
        self.render_state(self._last_state)
        self._anim_job = self.after(90, self._tick_animation)

    def schedule_update(self, code: Optional[str] = None, delay_ms: int = 120) -> None:
        """Debounced live update triggered on every editor key release."""
        if not self.auto_live_var.get():
            return
        if self._debounce_job is not None:
            try:
                self.after_cancel(self._debounce_job)
            except Exception:
                pass
            self._debounce_job = None
        self._debounce_job = self.after(delay_ms, lambda: self.update_from_code(code))

    def refresh_now(self) -> None:
        self.update_from_code(None)

    def update_from_code(self, code: Optional[str] = None) -> LivePreviewState:
        self._debounce_job = None
        if code is None and self.code_getter is not None:
            try:
                code = self.code_getter()
            except Exception:
                code = ""
        state = parse_live_preview_state(code or "")
        self._last_state = state
        self.render_state(state)
        return state

    def _project_3d(self, x: float, y: float, z: float, cx: float, cy: float, scale: float) -> Tuple[float, float, float]:
        rad = math.radians(self.yaw_deg)
        prad = math.radians(self.pitch_deg)
        rx = x * math.cos(rad) - z * math.sin(rad)
        rz = x * math.sin(rad) + z * math.cos(rad)
        sy = cy - y * scale + rz * math.sin(prad) * scale * 0.65
        sx = cx + rx * scale
        return sx, sy, rz

    def render_state(self, state: LivePreviewState) -> None:
        cv = self.canvas
        cv.delete("all")
        w = max(240, cv.winfo_width() or 360)
        h = max(200, cv.winfo_height() or 320)

        active_mode = self.locked_mode or state.mode
        mode_names = {
            "2d": ("2D EDİTÖR EKRANI", "#22c55e"),
            "3d": ("3D EDİTÖR EKRANI", "#a855f7"),
            "hybrid": ("2D + 3D HİBRİT", "#38bdf8"),
            "empty": ("BOŞ", "#64748b"),
        }
        badge_txt, badge_fg = mode_names.get(active_mode, ("CANLI", "#38bdf8"))
        self.mode_badge.config(text=badge_txt, fg=badge_fg)

        if active_mode == "empty":
            cv.configure(bg="#0b111d")
            cv.create_text(
                w / 2, h / 2,
                text="📺 Canlı Ekran\nKod yazdıkça sahne\nburada anında güncellenir",
                fill="#94a3b8", font=("Segoe UI", 9), justify=tk.CENTER
            )
            self.status_lbl.config(text="Hazır • Komut bekleniyor")
            return

        if active_mode == "2d":
            self._render_2d(cv, state, w, h)
        elif active_mode == "3d":
            self._render_3d(cv, state, w, h)
        else:
            h3 = int(h * 0.62)
            self._render_3d(cv, state, w, h3)
            cv.create_line(0, h3, w, h3, fill="#334155", width=2)
            self._render_2d(cv, state, w, h - h3, y_offset=h3)

        info_parts = [f"Komut: {state.command_count}"]
        if active_mode in ("3d", "hybrid"):
            info_parts.append(f"Sky: {state.skybox}")
            info_parts.append(f"Işık: {len(state.lights_3d)}")
            info_parts.append(f"Nesne: {len(state.objects_3d)}")
        if active_mode in ("2d", "hybrid"):
            info_parts.append(f"Varlık: {len(state.entities_2d)}")
            info_parts.append(f"Şekil: {len(state.shapes_2d)}")
        if state.weather != "clear":
            info_parts.append(f"Hava: {state.weather}")
        self.status_lbl.config(text=" • ".join(info_parts))

    def _render_2d(self, cv: tk.Canvas, state: LivePreviewState, w: int, h: int, y_offset: int = 0) -> None:
        # Crisp 2D Canvas backdrop + grid + virtual screen border (never blank black!)
        cv.create_rectangle(0, y_offset, w, y_offset + h, fill=state.clear_color, outline="")

        grid_step = 28
        for gx in range(0, w, grid_step):
            cv.create_line(gx, y_offset, gx, y_offset + h, fill="#162033", width=1)
        for gy in range(y_offset, y_offset + h, grid_step):
            cv.create_line(0, gy, w, gy, fill="#162033", width=1)

        # Virtual 2D stage outline
        pad = 10
        cv.create_rectangle(pad, y_offset + pad, w - pad, y_offset + h - pad, outline="#26354d", dash=(4, 4), width=1)
        cv.create_text(
            w - 14, y_offset + 14, anchor="ne",
            text=f"2D Sahne ({state.screen_w}x{state.screen_h})",
            fill="#64748b", font=("Consolas", 7, "bold")
        )

        # Tilemap rendering
        if state.tilemap_rows:
            rows = len(state.tilemap_rows)
            cols = max(len(r) for r in state.tilemap_rows)
            ts = max(5.0, min((w - 36) / max(1, cols), (h - 56) / max(1, rows)))
            ox = (w - cols * ts) / 2.0
            oy = y_offset + (h - rows * ts) / 2.0
            for r_idx, row in enumerate(state.tilemap_rows):
                for c_idx, ch in enumerate(row):
                    if ch in (".", " "):
                        continue
                    col = "#475569" if ch == "#" else ("#f59e0b" if ch in ("$", "C") else "#0ea5e9")
                    x0 = ox + c_idx * ts
                    y0 = oy + r_idx * ts
                    cv.create_rectangle(x0, y0, x0 + ts, y0 + ts, fill=col, outline="#1e293b")

        ref_w = float(max(320, state.screen_w))
        ref_h = float(max(240, state.screen_h))
        sx_scale = (w - 24) / ref_w
        sy_scale = (h - 24) / ref_h
        for shp in state.shapes_2d:
            k = shp["kind"]
            if k == "rect":
                x = 12 + shp["x"] * sx_scale
                y = y_offset + 12 + shp["y"] * sy_scale
                sw = max(6.0, shp["w"] * sx_scale)
                sh = max(6.0, shp["h"] * sy_scale)
                cv.create_rectangle(x, y, x + sw, y + sh, fill=shp["color"], outline="#f8fafc", width=1)
                if shp.get("label"):
                    cv.create_text(x + sw * 0.5, y + sh * 0.5, text=shp["label"][:12], fill="#ffffff", font=("Segoe UI", 7, "bold"))
            elif k == "circle":
                cx = 12 + shp["x"] * sx_scale
                cy = y_offset + 12 + shp["y"] * sy_scale
                r = max(4.0, shp["r"] * min(sx_scale, sy_scale))
                cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=shp["color"], outline="#ffffff", width=1)
            elif k == "line":
                cv.create_line(
                    12 + shp["x1"] * sx_scale, y_offset + 12 + shp["y1"] * sy_scale,
                    12 + shp["x2"] * sx_scale, y_offset + 12 + shp["y2"] * sy_scale,
                    fill=shp["color"], width=2
                )
            elif k == "text":
                tx = max(24, min(w - 24, 12 + shp["x"] * sx_scale))
                ty = max(y_offset + 28, min(y_offset + h - 24, y_offset + 12 + shp["y"] * sy_scale))
                cv.create_text(tx, ty, text=shp["text"], fill=shp["color"], font=("Segoe UI", 8, "bold"))

        # Lights 2D
        for lt in state.lights_2d:
            lx = 12 + lt["x"] * sx_scale
            ly = y_offset + 12 + lt["y"] * sy_scale
            lr = max(14.0, lt["radius"] * min(sx_scale, sy_scale))
            cv.create_oval(lx - lr, ly - lr, lx + lr, ly + lr, outline=lt["color"], dash=(3, 3), width=2)
            cv.create_oval(lx - 4, ly - 4, lx + 4, ly + 4, fill=lt["color"], outline="")

        # Entities 2D
        for ent in state.entities_2d:
            ex, ey = ent["x"], ent["y"]
            if ex <= 50 and ey <= 50 and state.tilemap_rows:
                rows = len(state.tilemap_rows)
                cols = max(len(r) for r in state.tilemap_rows)
                ts = max(5.0, min((w - 36) / max(1, cols), (h - 56) / max(1, rows)))
                ox = (w - cols * ts) / 2.0
                oy = y_offset + (h - rows * ts) / 2.0
                px = ox + ex * ts
                py = oy + ey * ts
            else:
                px = 18 + (ex % ref_w) * sx_scale
                py = y_offset + 18 + (ey % ref_h) * sy_scale
            rad = 7
            cv.create_oval(px - rad, py - rad, px + rad, py + rad, fill=ent["color"], outline="#ffffff", width=1.5)
            cv.create_text(px, py - 12, text=ent["name"][:12], fill="#f8fafc", font=("Segoe UI", 7, "bold"))

        # Registered Sprite Badges (if sprites registered without explicit draw calls)
        if state.registered_sprites:
            sp_txt = "Sprite'lar: " + ", ".join(state.registered_sprites[:4])
            cv.create_text(16, y_offset + h - 42, anchor="nw", text=sp_txt, fill="#38bdf8", font=("Consolas", 8))

        # Gameplay HUD Overlay (HP, Coin, Log)
        if state.hud_hp is not None or state.hud_coin > 0 or state.hud_logs:
            hp_str = f"❤ HP: {state.hud_hp if state.hud_hp is not None else state.hud_max_hp}/{state.hud_max_hp}"
            coin_str = f"🪙 {state.hud_coin}"
            cv.create_rectangle(14, y_offset + 14, 210, y_offset + 36, fill="#111827", outline="#334155")
            cv.create_text(22, y_offset + 25, anchor="w", text=f"{hp_str}  •  {coin_str}", fill="#4ade80", font=("Segoe UI", 8, "bold"))

        if state.dialogues or state.hud_logs:
            msg = state.dialogues[-1] if state.dialogues else state.hud_logs[-1]
            cv.create_rectangle(16, y_offset + h - 34, w - 16, y_offset + h - 14, fill="#0f172a", outline="#38bdf8")
            cv.create_text(24, y_offset + h - 24, anchor="w", text=f"💬 {msg[:44]}", fill="#e2e8f0", font=("Segoe UI", 8))

    def _render_3d(self, cv: tk.Canvas, state: LivePreviewState, w: int, h: int) -> None:
        top_c, hor_c, gnd_c = _SKYBOX_PALETTES.get(state.skybox, _SKYBOX_PALETTES["day"])
        horizon_y = int(h * 0.42)

        cv.create_rectangle(0, 0, w, horizon_y, fill=top_c, outline="")
        cv.create_rectangle(0, horizon_y - 16, w, horizon_y, fill=hor_c, outline="")
        cv.create_rectangle(0, horizon_y, w, h, fill=gnd_c, outline="")

        # Sun disc in sky
        if state.skybox in ("day", "daylight", "clear", "natural", "sunset"):
            sun_x = w * 0.78
            sun_y = horizon_y * 0.36
            cv.create_oval(sun_x - 14, sun_y - 14, sun_x + 14, sun_y + 14, fill="#fde68a", outline="")

        cx = w * 0.5
        cy = h * 0.62
        max_span = 12.0
        for obj in state.objects_3d:
            max_span = max(max_span, abs(obj["x"]) + 2.0, abs(obj["z"]) + 2.0)
        if state.terrain_grid:
            max_span = max(max_span, state.terrain_grid.get("w", 80.0) * 0.5, state.terrain_grid.get("d", 80.0) * 0.5)
        scale = max(2.2, (min(w, h) / max(24.0, max_span * 1.45)) * self.zoom_factor)

        # Perspective ground grid
        grid_half = int(min(44, max(10, max_span)))
        step_g = max(2, grid_half // 5)
        for g in range(-grid_half, grid_half + 1, step_g):
            p1 = self._project_3d(g, 0.0, -grid_half, cx, cy, scale)
            p2 = self._project_3d(g, 0.0, grid_half, cx, cy, scale)
            cv.create_line(p1[0], p1[1], p2[0], p2[1], fill="#243247", width=1)
            p3 = self._project_3d(-grid_half, 0.0, g, cx, cy, scale)
            p4 = self._project_3d(grid_half, 0.0, g, cx, cy, scale)
            cv.create_line(p3[0], p3[1], p4[0], p4[1], fill="#243247", width=1)

        # Custom World Heightmap / Road Wireframe Relief
        if state.terrain_grid and state.terrain_grid.get("h"):
            tg = state.terrain_grid
            tc, tr = tg["cols"], tg["rows"]
            tw, td = tg["w"], tg["d"]
            hs_list = tg["h"]
            sp_list = tg.get("s") or []
            stride = max(2, min(tc, tr) // 10)
            pts_grid: Dict[Tuple[int, int], Tuple[float, float, int]] = {}
            for gz in range(0, tr, stride):
                for gx in range(0, tc, stride):
                    idx = gz * tc + gx
                    if idx >= len(hs_list):
                        continue
                    wx = (gx / max(1, tc - 1) - 0.5) * tw
                    wz = (gz / max(1, tr - 1) - 0.5) * td
                    wy = hs_list[idx]
                    sp = sp_list[idx] if idx < len(sp_list) else 0
                    px, py, _ = self._project_3d(wx, wy, wz, cx, cy, scale)
                    pts_grid[(gx, gz)] = (px, py, sp)
            for (gx, gz), (px, py, sp) in pts_grid.items():
                if (gx + stride, gz) in pts_grid:
                    nx, ny, _ = pts_grid[(gx + stride, gz)]
                    lcol = "#64748b" if sp == 4 else ("#0ea5e9" if sp == 5 else "#22c55e")
                    cv.create_line(px, py, nx, ny, fill=lcol, width=1.5 if sp == 4 else 1)
                if (gx, gz + stride) in pts_grid:
                    nx, ny, _ = pts_grid[(gx, gz + stride)]
                    lcol = "#64748b" if sp == 4 else ("#0ea5e9" if sp == 5 else "#22c55e")
                    cv.create_line(px, py, nx, ny, fill=lcol, width=1.5 if sp == 4 else 1)

        # Infinite World Procedural Preview Hills & Trees
        if state.scene_mode == "infinite_world" and not state.objects_3d:
            for hx, hz, h_size, h_col in [(-5, -4, 3.0, "#15803d"), (5, -5, 3.6, "#166534"), (-4, 4, 2.2, "#22c55e"), (4, 3, 2.6, "#15803d")]:
                self._draw_shaded_box(cv, hx, 0.0, hz, 1.8, h_size, 1.8, cx, cy, scale, h_col, label="Ağaç")

        # Chunks
        for ch in state.chunks_3d:
            hs = min(8.0, ch["size"] * 0.25)
            pts = [
                self._project_3d(ch["x"] - hs, 0.0, ch["z"] - hs, cx, cy, scale),
                self._project_3d(ch["x"] + hs, 0.0, ch["z"] - hs, cx, cy, scale),
                self._project_3d(ch["x"] + hs, 0.0, ch["z"] + hs, cx, cy, scale),
                self._project_3d(ch["x"] - hs, 0.0, ch["z"] + hs, cx, cy, scale),
            ]
            flat = [coord for p2 in pts for coord in p2[:2]]
            cv.create_polygon(*flat, fill="", outline="#10b981", width=2)

        # Scene mode signature shaded props when Dungeon / Cyberpunk active
        if not state.objects_3d and state.scene_mode in ("dungeon", "cyberpunk", "island"):
            col = "#b45309" if state.scene_mode == "dungeon" else ("#0ea5e9" if state.scene_mode == "cyberpunk" else "#22c55e")
            for px, pz, bh in [(-4, -3, 3.2), (4, -3, 3.2), (-4, 3, 2.4), (4, 3, 2.4)]:
                self._draw_shaded_box(cv, px, 0.0, pz, 1.0, bh, 1.0, cx, cy, scale, col)
            if state.scene_mode == "dungeon":
                self._draw_shaded_box(cv, 0.0, 0.8, 0.0, 0.8, 1.2, 0.8, cx, cy, scale, "#06b6d4", label="Kristal")

        # Spawned 3D objects sorted back-to-front (smaller rz = farther back drawn first)
        projected_objs = []
        for obj in state.objects_3d:
            _, _, rz = self._project_3d(obj["x"], obj["y"], obj["z"], cx, cy, scale)
            projected_objs.append((rz, obj))
        projected_objs.sort(key=lambda pair: pair[0])

        for _, obj in projected_objs[:64]:
            k = str(obj.get("kind", "")).lower()
            if "vehicle" in k:
                bw, bh = 1.6, 1.0
            elif "tower" in k:
                bw, bh = 2.0, 5.2
            elif "house" in k or "building" in k:
                bw, bh = 2.2, 2.8
            elif "tree" in k:
                bw, bh = 1.2, 3.0
            else:
                bw, bh = 1.2, 2.0
            self._draw_shaded_box(
                cv, obj["x"], obj["y"], obj["z"], bw, bh, bw,
                cx, cy, scale, obj["color"],
                label=obj["name"][:12] if len(projected_objs) <= 14 else "",
            )

        # 3D Lights with radial glow ring
        pulse = 1.0 + 0.15 * math.sin(self.anim_phase)
        for lt in state.lights_3d:
            lx, ly, _ = self._project_3d(lt["x"], lt["y"], lt["z"], cx, cy, scale)
            r = max(8.0, min(30.0, lt["radius"] * 1.3) * pulse)
            cv.create_oval(lx - r, ly - r, lx + r, ly + r, outline=lt["color"], dash=(3, 3), width=2)
            cv.create_oval(lx - 4, ly - 4, lx + 4, ly + 4, fill=lt["color"], outline="#ffffff")
            cv.create_text(lx, ly - 10, text=lt["name"][:12], fill=lt["color"], font=("Segoe UI", 7, "bold"))

        # Weather streaks
        if state.weather in ("rain", "storm", "snow"):
            streak_col = "#93c5fd" if state.weather != "snow" else "#f8fafc"
            for i in range(14):
                rx = ((i * 53 + int(self.anim_phase * 25)) % w)
                ry = ((i * 37 + int(self.anim_phase * 40)) % h)
                cv.create_line(rx, ry, rx - (3 if state.weather != "snow" else 0), ry + 10, fill=streak_col)

        # Top-left HUD badge
        cv.create_rectangle(8, 8, min(w - 8, 250), 26, fill="#0f172a", outline="#334155")
        cv.create_text(
            14, 17, anchor="w",
            text=f"{state.scene_mode.upper()} | Sky: {state.skybox} | Sürükle: Döndür",
            fill="#e2e8f0", font=("Consolas", 7, "bold")
        )

    def _draw_shaded_box(
        self, cv: tk.Canvas, x: float, y: float, z: float,
        bw: float, bh: float, bd: float,
        cx: float, cy: float, scale: float, color: str, label: str = ""
    ) -> None:
        hx, hz = bw * 0.5, bd * 0.5
        b = [
            self._project_3d(x - hx, y, z - hz, cx, cy, scale),
            self._project_3d(x + hx, y, z - hz, cx, cy, scale),
            self._project_3d(x + hx, y, z + hz, cx, cy, scale),
            self._project_3d(x - hx, y, z + hz, cx, cy, scale),
        ]
        t = [
            self._project_3d(x - hx, y + bh, z - hz, cx, cy, scale),
            self._project_3d(x + hx, y + bh, z - hz, cx, cy, scale),
            self._project_3d(x + hx, y + bh, z + hz, cx, cy, scale),
            self._project_3d(x - hx, y + bh, z + hz, cx, cy, scale),
        ]
        front_col = _shade_hex(color, 0.88)
        side_col = _shade_hex(color, 0.68)
        top_col = _shade_hex(color, 1.12)
        edge_col = _shade_hex(color, 1.30)

        # Pick 2 closest vertical faces (largest projected rz = lower screen y = closer to viewer)
        faces = []
        for i in range(4):
            ni = (i + 1) % 4
            avg_z = (b[i][2] + b[ni][2]) * 0.5
            faces.append((avg_z, i, ni))
        faces.sort(key=lambda f: -f[0])
        for rank, (_, i, ni) in enumerate(faces[:2]):
            poly = [b[i][0], b[i][1], b[ni][0], b[ni][1], t[ni][0], t[ni][1], t[i][0], t[i][1]]
            cv.create_polygon(*poly, fill=front_col if rank == 0 else side_col, outline=edge_col, width=1)

        top_flat = [coord for pt in t for coord in pt[:2]]
        cv.create_polygon(*top_flat, fill=top_col, outline=edge_col, width=1)

        if label:
            cv.create_text((t[0][0] + t[2][0]) * 0.5, min(pt[1] for pt in t) - 7, text=label, fill="#f8fafc", font=("Segoe UI", 7, "bold"))
