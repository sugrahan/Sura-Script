"""
Sura Script — Official Sura Frost (macOS Tahoe Liquid Glass) Design System & UI Kit.
Implements the Sura Script UI.zip design tokens (Sura Frost, Tahoe Dark & Light Themes),
typography, styled ttk widgets, macOS traffic lights, 3-mode segmented top bar,
workspace-aware frosted sidebar, floating syntax watermarks, and status bar.
"""

from __future__ import annotations

import math
import os
import random
import sys
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple


# ==============================================================================
# SURA SCRIPT UI.ZIP DESIGN TOKENS (SURA FROST / LIGHT / TAHOE DARK)
# ==============================================================================
SURA_FROST: Dict[str, str] = {
    "bg_primary": "#DCE6F5",       # Frosted ice-blue outer window canvas
    "bg_secondary": "#FAF9FE",     # Crisp frosted lavender-white document/code surface
    "bg_sidebar": "#CFE1F7",       # Frosted sky-blue left sidebar
    "bg_inspector": "#EAF1F5",     # Right frosted inspector panel
    "bg_topbar": "#E1E6F6",        # Translucent top header bar
    "bg_input": "#EEF3FA",         # Soft frosted input & pill track
    "bg_hover": "#D5E4F7",         # Gentle ice-blue hover state
    "bg_active_line": "#F0F6FF",   # Active code line highlight
    "active_pill": "#92BFF3",      # Active sidebar pill gradient tone
    "active_pill_fg": "#1B2536",   # Active pill crisp dark slate text
    "glass_surface": "#F4F7FD",    # Frosted card / tab / KPI surface
    "border": "#C5D5EA",           # Hairline frost border
    "accent_primary": "#64A8F4",   # Signature Sura UI Zip sky-blue accent
    "accent_secondary": "#4A90E2", # Deep interactive CTA blue
    "accent_lavender": "#9B9EF8",  # Floating syntax periwinkle accent
    "text_primary": "#252529",     # Obsidian ink for readability
    "text_secondary": "#6C6C74",   # Slate secondary metadata
    "text_muted": "#8E96A4",       # Line numbers & uppercase section titles
    "code_bg": "#FAF9FE",          # Crisp code sheet canvas
    "code_fg": "#373740",          # Default code ink
    "terminal_bg": "#F0F3FA",      # Integrated bottom terminal tint
    "syntax_kw": "#7C3AED",        # Keywords (violet)
    "syntax_fn": "#2563EB",        # Commands / functions (royal blue)
    "syntax_str": "#059669",       # Strings (emerald)
    "syntax_cmt": "#8E96A4",       # Comments (slate)
    "syntax_num": "#D97706",       # Numbers / params (amber)
    "success": "#34C759",          # macOS emerald green toggle / pass
    "success_bg": "#E2F3F0",       # Soft mint status card surface
    "success_fg": "#1F8A5B",       # High-contrast emerald checkmark text
    "warning": "#F59E0B",
    "error": "#EF4444",
    "teal": "#0EA5E9",
    "pink": "#A855F7",
    "watermark_fg": "#CBD4F6",     # Soft floating { } / </> watermark tint
}

TAHOE_LIGHT: Dict[str, str] = {
    **SURA_FROST,
    "bg_primary": "#F3F4F8",
    "bg_secondary": "#FFFFFF",
    "bg_sidebar": "#EAEAEE",
    "bg_inspector": "#F4F5F9",
    "bg_topbar": "#ECEEF5",
    "bg_input": "#E5E6EC",
    "bg_hover": "#DFDFE6",
    "bg_active_line": "#EFF4FC",
    "active_pill": "#6D5DFB",
    "active_pill_fg": "#FFFFFF",
    "glass_surface": "#F8F8FB",
    "border": "#D5D5DC",
    "accent_primary": "#6D5DFB",
    "accent_secondary": "#4A90E2",
    "text_primary": "#1D1D1F",
    "text_secondary": "#6E6E73",
    "text_muted": "#8E8E93",
    "code_bg": "#FFFFFF",
    "code_fg": "#1D1D1F",
    "terminal_bg": "#F4F5F9",
    "success": "#24B46A",
    "success_bg": "#E4F5EC",
    "success_fg": "#177B47",
    "warning": "#E09115",
    "error": "#E5484D",
    "teal": "#0A84FF",
    "pink": "#BF5AF2",
    "watermark_fg": "#DCDFF2",
}

TAHOE_DARK: Dict[str, str] = {
    "bg_primary": "#101014",
    "bg_secondary": "#19191F",
    "bg_sidebar": "#17171D",
    "bg_inspector": "#16161C",
    "bg_topbar": "#1B1B22",
    "bg_input": "#131318",
    "bg_hover": "#24242C",
    "bg_active_line": "#1F1F29",
    "active_pill": "#2A2444",
    "active_pill_fg": "#F5F5F7",
    "glass_surface": "#1D1D24",
    "border": "#2C2C34",
    "accent_primary": "#9B7BFF",
    "accent_secondary": "#6D5DFB",
    "accent_lavender": "#9B7BFF",
    "text_primary": "#F5F5F7",
    "text_secondary": "#9898A3",
    "text_muted": "#6E6E78",
    "code_bg": "#15151B",
    "code_fg": "#E6E6EE",
    "terminal_bg": "#14141A",
    "syntax_kw": "#C084FC",
    "syntax_fn": "#64D2FF",
    "syntax_str": "#34D399",
    "syntax_cmt": "#6E6E78",
    "syntax_num": "#FBBF24",
    "success": "#32D583",
    "success_bg": "#162B23",
    "success_fg": "#32D583",
    "warning": "#FFB547",
    "error": "#FF5C68",
    "teal": "#64D2FF",
    "pink": "#E879F9",
    "watermark_fg": "#232334",
}

# Module-level signature Sura Frost constants (consumed across all studios & tools)
APPLE_BG_WINDOW = SURA_FROST["bg_primary"]
APPLE_BG_SIDEBAR = SURA_FROST["bg_sidebar"]
APPLE_BG_ELEVATED = SURA_FROST["bg_secondary"]
APPLE_BG_HOVER = SURA_FROST["bg_hover"]
APPLE_BG_INPUT = SURA_FROST["bg_input"]
APPLE_GLASS = SURA_FROST["glass_surface"]
APPLE_BORDER = SURA_FROST["border"]

APPLE_TEXT = SURA_FROST["text_primary"]
APPLE_TEXT_SEC = SURA_FROST["text_secondary"]
APPLE_TEXT_MUTED = SURA_FROST["text_muted"]

APPLE_BLUE = SURA_FROST["accent_secondary"]       # #4A90E2 primary interactive fill
APPLE_BLUE_HOVER = SURA_FROST["accent_primary"]   # #64A8F4 hover/highlight glow
APPLE_GREEN = SURA_FROST["success"]               # #34C759
APPLE_ORANGE = SURA_FROST["warning"]              # #F59E0B
APPLE_RED = SURA_FROST["error"]                   # #EF4444
APPLE_PURPLE = SURA_FROST["accent_lavender"]      # #9B9EF8
APPLE_TEAL = SURA_FROST["teal"]                   # #0EA5E9
APPLE_INDIGO = SURA_FROST["accent_secondary"]     # #4A90E2


def is_dark_palette(pal: Optional[Dict[str, str]] = None) -> bool:
    p = pal or get_tahoe_palette()
    bg = p.get("bg_primary", "#DCE6F5").lstrip("#")
    if len(bg) == 6:
        r, g, b = int(bg[0:2], 16), int(bg[2:4], 16), int(bg[4:6], 16)
        return (r * 0.299 + g * 0.587 + b * 0.114) < 128
    return False


def detect_system_dark_mode() -> bool:
    """Detect whether the host operating system is currently set to Dark Mode."""
    if sys.platform == "win32":
        try:
            import winreg
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as k:
                val, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
                return int(val) == 0
        except Exception:
            return False
    if sys.platform == "darwin":
        try:
            import subprocess
            out = subprocess.check_output(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                stderr=subprocess.DEVNULL, text=True, timeout=1,
            )
            return "dark" in out.lower()
        except Exception:
            return False
    return "dark" in os.environ.get("GTK_THEME", "").lower() if "os" in globals() else False


def _normalize_hex(col: Optional[str], fallback: str = "#161B26") -> str:
    """Validate and normalize a CSS-style #RGB or #RRGGBB hex string to uppercase #RRGGBB."""
    if not isinstance(col, str):
        return fallback
    s = col.strip()
    if not s.startswith("#"):
        return fallback
    body = s[1:]
    if len(body) == 3 and all(ch in "0123456789abcdefABCDEF" for ch in body):
        body = "".join(ch * 2 for ch in body)
    if len(body) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in body):
        return "#" + body.upper()
    return fallback


def _hex_to_rgb(col: str) -> Tuple[int, int, int]:
    h = _normalize_hex(col).lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_to_hex(r: float, g: float, b: float) -> str:
    ri = max(0, min(255, int(round(r))))
    gi = max(0, min(255, int(round(g))))
    bi = max(0, min(255, int(round(b))))
    return f"#{ri:02X}{gi:02X}{bi:02X}"


def _lerp_hex(c1: str, c2: str, t: float) -> str:
    k = max(0.0, min(1.0, float(t)))
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return _rgb_to_hex(r1 + (r2 - r1) * k, g1 + (g2 - g1) * k, b1 + (b2 - b1) * k)


def _hex_luminance(col: str) -> float:
    r, g, b = _hex_to_rgb(col)

    def _chan(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    return 0.2126 * _chan(r) + 0.7152 * _chan(g) + 0.0722 * _chan(b)


def _contrast_ratio(c1: str, c2: str) -> float:
    l1 = _hex_luminance(c1)
    l2 = _hex_luminance(c2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


CUSTOM_THEME_PRESETS: Dict[str, Dict[str, Any]] = {
    "Velvet Dusk": {
        "colors": {
            "bg_primary": "#161B26",
            "bg_secondary": "#1F2636",
            "bg_sidebar": "#1A202E",
            "bg_topbar": "#1D2434",
            "code_bg": "#111622",
            "code_fg": "#E6EDF7",
            "text_primary": "#F2F6FC",
            "accent_color": "#7C8CFF",
        },
        "smoothing": 0.65,
    },
    "Nordic Frost": {
        "colors": {
            "bg_primary": "#E5EEF7",
            "bg_secondary": "#F8FBFF",
            "bg_sidebar": "#D9E7F4",
            "bg_topbar": "#EBF2FA",
            "code_bg": "#FCFEFF",
            "code_fg": "#243042",
            "text_primary": "#182230",
            "accent_color": "#3B82F6",
        },
        "smoothing": 0.70,
    },
    "Emerald Midnight": {
        "colors": {
            "bg_primary": "#0E1715",
            "bg_secondary": "#152320",
            "bg_sidebar": "#111C19",
            "bg_topbar": "#13201D",
            "code_bg": "#0B1311",
            "code_fg": "#DCF3EB",
            "text_primary": "#ECFBF6",
            "accent_color": "#2DD4BF",
        },
        "smoothing": 0.68,
    },
    "Sakura Silk": {
        "colors": {
            "bg_primary": "#F6EAEF",
            "bg_secondary": "#FFF9FB",
            "bg_sidebar": "#F0DEE6",
            "bg_topbar": "#F8EEF2",
            "code_bg": "#FFFCFD",
            "code_fg": "#3B2834",
            "text_primary": "#2A1B24",
            "accent_color": "#E11D74",
        },
        "smoothing": 0.78,
    },
    "Cyber Amber": {
        "colors": {
            "bg_primary": "#171411",
            "bg_secondary": "#231E18",
            "bg_sidebar": "#1D1914",
            "bg_topbar": "#201B16",
            "code_bg": "#120F0C",
            "code_fg": "#F8EFE4",
            "text_primary": "#FFF7ED",
            "accent_color": "#F59E0B",
        },
        "smoothing": 0.55,
    },
}


def smooth_palette(pal: Dict[str, str], smoothing: float = 0.65) -> Dict[str, str]:
    """
    Soften sharp borders, chrome seams, and glass surfaces proportionally to `smoothing` (0..1)
    while preserving WCAG-readable contrast for primary text, code ink, and active pills.
    """
    out = {k: _normalize_hex(v, v) if isinstance(v, str) and v.startswith("#") else v for k, v in pal.items()}
    s = max(0.0, min(1.0, float(smoothing)))
    if s <= 0.0:
        return out

    bg_p = out.get("bg_primary", "#161B26")
    bg_s = out.get("bg_secondary", "#1F2636")
    accent = out.get("accent_primary", "#7C8CFF")
    code_bg = out.get("code_bg", bg_s)

    out["bg_sidebar"] = _lerp_hex(out.get("bg_sidebar", bg_p), bg_p, 0.20 * s)
    out["bg_topbar"] = _lerp_hex(out.get("bg_topbar", bg_p), bg_p, 0.24 * s)
    out["bg_inspector"] = _lerp_hex(out.get("bg_inspector", bg_s), bg_s, 0.30 * s)
    out["glass_surface"] = _lerp_hex(bg_s, bg_p, 0.12 + 0.22 * s)
    out["bg_input"] = _lerp_hex(out.get("bg_input", bg_s), bg_p, 0.18 + 0.22 * s)
    out["border"] = _lerp_hex(out.get("border", bg_s), bg_p, 0.30 + 0.52 * s)
    out["bg_hover"] = _lerp_hex(bg_s, accent, 0.12 + 0.10 * s)
    out["bg_active_line"] = _lerp_hex(code_bg, accent, 0.07 + 0.06 * s)
    out["active_pill"] = _lerp_hex(accent, bg_p, 0.08 + 0.18 * s)
    out["terminal_bg"] = _lerp_hex(out.get("terminal_bg", code_bg), bg_p, 0.28 * s)
    out["watermark_fg"] = _lerp_hex(bg_p, out.get("accent_lavender", accent), 0.12 + 0.06 * s)
    out["text_secondary"] = _lerp_hex(out.get("text_primary", "#F2F6FC"), bg_s, 0.22 + 0.10 * s)
    out["text_muted"] = _lerp_hex(out.get("text_primary", "#F2F6FC"), bg_s, 0.36 + 0.12 * s)

    dark_bg = _hex_luminance(bg_p) < 0.35
    if _contrast_ratio(out.get("text_primary", "#F2F6FC"), bg_s) < 4.5 or _contrast_ratio(out.get("text_primary", "#F2F6FC"), bg_p) < 4.5:
        out["text_primary"] = "#F4F6FB" if dark_bg else "#181C24"
    if _contrast_ratio(out.get("code_fg", "#E6EDF7"), code_bg) < 4.5:
        out["code_fg"] = "#EBF1FA" if _hex_luminance(code_bg) < 0.35 else "#1C212B"
    pill = out["active_pill"]
    pill_fg = out.get("active_pill_fg", "#FFFFFF")
    if _contrast_ratio(pill_fg, pill) < 4.5:
        out["active_pill_fg"] = "#FFFFFF" if _contrast_ratio("#FFFFFF", pill) >= _contrast_ratio("#161A22", pill) else "#161A22"
    return out


def build_custom_palette(
    custom_colors: Optional[Dict[str, str]] = None,
    smoothing: float = 0.65,
    accent: Optional[str] = None,
) -> Dict[str, str]:
    """Construct a full theme dictionary from user-chosen colors + smoothing level."""
    defaults = dict(CUSTOM_THEME_PRESETS["Velvet Dusk"]["colors"])
    merged = dict(defaults)
    if isinstance(custom_colors, dict):
        for k, v in custom_colors.items():
            if k in defaults and isinstance(v, str):
                merged[k] = _normalize_hex(v, defaults[k])
    if isinstance(accent, str) and accent.strip().startswith("#"):
        merged["accent_color"] = _normalize_hex(accent, merged["accent_color"])

    is_dark = _hex_luminance(merged["bg_primary"]) < 0.35
    base = dict(TAHOE_DARK if is_dark else TAHOE_LIGHT)
    acc = merged["accent_color"]
    bg_p = merged["bg_primary"]
    bg_s = merged["bg_secondary"]

    base["bg_primary"] = bg_p
    base["bg_secondary"] = bg_s
    base["bg_sidebar"] = merged["bg_sidebar"]
    base["bg_topbar"] = merged["bg_topbar"]
    base["bg_inspector"] = _lerp_hex(bg_s, bg_p, 0.35)
    base["code_bg"] = merged["code_bg"]
    base["code_fg"] = merged["code_fg"]
    base["text_primary"] = merged["text_primary"]
    base["text_secondary"] = _lerp_hex(merged["text_primary"], bg_s, 0.28)
    base["text_muted"] = _lerp_hex(merged["text_primary"], bg_s, 0.44)
    base["accent_primary"] = acc
    base["accent_secondary"] = acc
    base["accent_lavender"] = _lerp_hex(acc, "#9B9EF8", 0.35)
    base["border"] = _lerp_hex(bg_s, merged["text_primary"], 0.14 if is_dark else 0.16)
    base["bg_input"] = _lerp_hex(bg_s, bg_p, 0.35)
    base["bg_hover"] = _lerp_hex(bg_s, acc, 0.14)
    base["bg_active_line"] = _lerp_hex(merged["code_bg"], acc, 0.10)
    base["glass_surface"] = _lerp_hex(bg_s, bg_p, 0.20)
    base["terminal_bg"] = _lerp_hex(merged["code_bg"], bg_p, 0.30)
    base["active_pill"] = acc
    base["active_pill_fg"] = "#FFFFFF" if _contrast_ratio("#FFFFFF", acc) >= _contrast_ratio("#161A22", acc) else "#161A22"
    return smooth_palette(base, smoothing=smoothing)


def normalize_theme_mode(mode: Optional[str]) -> str:
    """Map legacy/display theme names cleanly onto 'Sura Frost', 'Light', 'Dark', or 'Custom'."""
    m = (mode or "").strip().lower()
    if m in ("custom", "custom theme", "özel", "ozel", "özel tema"):
        return "Custom"
    if m in ("system", "sistem", "auto"):
        return "Dark" if detect_system_dark_mode() else "Sura Frost"
    if m in ("dark", "dark studio", "midnight obsidian", "tahoe dark", "koyu", "gece"):
        return "Dark"
    if m in ("light", "tahoe light", "classic slate", "slate", "açık", "acik"):
        return "Light"
    return "Sura Frost"


def get_tahoe_palette(
    mode: Optional[str] = None,
    accent: Optional[str] = None,
    smoothing: Optional[float] = None,
    custom_colors: Optional[Dict[str, str]] = None,
) -> Dict[str, str]:
    """Resolves active Sura Frost / Light / Tahoe Dark / Custom palette from settings or override."""
    resolved_raw = (mode or "").strip()
    resolved_accent = accent
    resolved_smoothing = smoothing
    resolved_custom = custom_colors
    try:
        from surascript.config import settings_mgr
        if not resolved_raw:
            app_mode = str(settings_mgr.get("appearance", "mode", "") or "").strip()
            gen_theme = str(settings_mgr.get("general", "theme", "") or "").strip()
            resolved_raw = app_mode or gen_theme or "Sura Frost"
        if not resolved_accent:
            resolved_accent = settings_mgr.get("appearance", "accent_color", None)
        if resolved_smoothing is None:
            resolved_smoothing = settings_mgr.get("appearance", "custom_smoothing", 0.65)
        if resolved_custom is None:
            resolved_custom = settings_mgr.get("appearance", "custom_colors", None)
    except Exception:
        if not resolved_raw:
            resolved_raw = "Sura Frost"
    if resolved_smoothing is None:
        resolved_smoothing = 0.65

    low = resolved_raw.strip().lower()
    canonical = normalize_theme_mode(resolved_raw)

    if canonical == "Custom":
        cc_accent = None
        if isinstance(resolved_custom, dict) and resolved_custom.get("accent_color"):
            cc_accent = resolved_custom.get("accent_color")
        elif accent and isinstance(accent, str):
            cc_accent = accent
        return build_custom_palette(resolved_custom, smoothing=float(resolved_smoothing), accent=cc_accent)

    if canonical == "Dark":
        base = dict(TAHOE_DARK)
        if "midnight" in low:
            base["bg_primary"] = "#09090D"
            base["bg_secondary"] = "#121218"
            base["code_bg"] = "#0E0E14"
    elif canonical == "Light":
        base = dict(TAHOE_LIGHT)
        if "slate" in low:
            base["bg_primary"] = "#E2E6EE"
            base["bg_sidebar"] = "#D5DCE8"
    else:
        base = dict(SURA_FROST)

    if resolved_accent and isinstance(resolved_accent, str) and resolved_accent.startswith("#") and len(resolved_accent) in (4, 7):
        if resolved_accent.upper() != base["accent_primary"].upper():
            base["accent_primary"] = resolved_accent
            if resolved_accent.upper() not in ("#64A8F4", "#6D5DFB", "#9B7BFF"):
                base["accent_secondary"] = resolved_accent
            elif resolved_accent.upper() == "#9B7BFF":
                base["accent_secondary"] = "#9B7BFF"
    return base


def apple_font(size: int = 9, weight: str = "normal", mono: bool = False) -> Tuple[Any, ...]:
    if sys.platform == "darwin":
        fam = "SF Mono" if mono else "SF Pro Text"
    elif sys.platform.startswith("linux"):
        fam = "DejaVu Sans Mono" if mono else "DejaVu Sans"
    else:
        fam = "Consolas" if mono else "Segoe UI"
    if weight == "bold":
        return (fam, size, "bold")
    if weight == "italic":
        return (fam, size, "italic")
    return (fam, size)


def configure_apple_ttk_styles(
    root: Optional[tk.Misc] = None,
    mode: Optional[str] = None,
    pal: Optional[Dict[str, str]] = None,
    accent: Optional[str] = None,
) -> ttk.Style:
    """Applies cohesive Sura Frost / Tahoe Liquid Glass styling to ttk widgets."""
    pal = pal or get_tahoe_palette(mode, accent=accent)
    style = ttk.Style(root) if root is not None else ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    base_font = apple_font(9)
    bold_font = apple_font(9, "bold")
    sel_fg = "#FFFFFF"

    style.configure(".", background=pal["bg_primary"], foreground=pal["text_primary"], font=base_font)
    style.configure("TFrame", background=pal["bg_primary"])
    style.configure("AppleSidebar.TFrame", background=pal["bg_sidebar"])
    style.configure("AppleCard.TFrame", background=pal["glass_surface"])

    style.configure("TLabel", background=pal["bg_primary"], foreground=pal["text_primary"], font=base_font)
    style.configure("Muted.TLabel", background=pal["bg_primary"], foreground=pal["text_secondary"], font=apple_font(8))

    # Pill-style Frosted Notebook Tabs
    style.configure(
        "TNotebook",
        background=pal["bg_topbar"],
        borderwidth=0,
        tabmargins=[6, 4, 6, 0],
    )
    style.configure(
        "TNotebook.Tab",
        background=pal["glass_surface"],
        foreground=pal["text_secondary"],
        padding=[14, 6],
        font=bold_font,
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", pal["accent_secondary"]), ("active", pal["bg_hover"])],
        foreground=[("selected", sel_fg), ("active", pal["text_primary"])],
    )

    style.configure("Sidebar.TNotebook", background=pal["bg_sidebar"], borderwidth=0, tabmargins=[4, 4, 4, 0])
    style.configure(
        "Sidebar.TNotebook.Tab",
        background=pal["glass_surface"],
        foreground=pal["text_secondary"],
        padding=[12, 5],
        font=bold_font,
        borderwidth=0,
    )
    style.map(
        "Sidebar.TNotebook.Tab",
        background=[("selected", pal["accent_secondary"]), ("active", pal["bg_hover"])],
        foreground=[("selected", sel_fg), ("active", pal["text_primary"])],
    )

    # Treeview
    style.configure(
        "Treeview",
        background=pal["bg_secondary"],
        fieldbackground=pal["bg_secondary"],
        foreground=pal["text_primary"],
        rowheight=26,
        borderwidth=0,
        font=base_font,
    )
    style.configure(
        "Treeview.Heading",
        background=pal["bg_topbar"],
        foreground=pal["text_secondary"],
        relief="flat",
        font=apple_font(8, "bold"),
        padding=[8, 5],
    )
    style.map(
        "Treeview",
        background=[("selected", pal["active_pill"])],
        foreground=[("selected", pal["active_pill_fg"])],
    )

    # Combobox
    style.configure(
        "TCombobox",
        fieldbackground=pal["bg_input"],
        background=pal["glass_surface"],
        foreground=pal["text_primary"],
        arrowcolor=pal["text_secondary"],
        borderwidth=1,
        padding=4,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", pal["bg_input"])],
        selectbackground=[("readonly", pal["accent_secondary"])],
        selectforeground=[("readonly", "#FFFFFF")],
    )

    # Slim macOS Scrollbars
    style.configure(
        "Vertical.TScrollbar",
        background=pal["bg_hover"],
        troughcolor=pal["bg_primary"],
        borderwidth=0,
        arrowcolor=pal["text_muted"],
        width=10,
    )
    style.configure(
        "Horizontal.TScrollbar",
        background=pal["bg_hover"],
        troughcolor=pal["bg_primary"],
        borderwidth=0,
        arrowcolor=pal["text_muted"],
        width=10,
    )
    style.configure(
        "Horizontal.TProgressbar",
        background=pal["accent_primary"],
        troughcolor=pal["bg_input"],
        borderwidth=0,
        thickness=6,
    )
    style.configure("TEntry", fieldbackground=pal["bg_input"], foreground=pal["text_primary"], insertcolor=pal["text_primary"])
    style.configure("TSpinbox", fieldbackground=pal["bg_input"], foreground=pal["text_primary"], background=pal["glass_surface"])
    style.configure("TCheckbutton", background=pal["bg_primary"], foreground=pal["text_primary"])
    style.configure("TRadiobutton", background=pal["bg_primary"], foreground=pal["text_primary"])
    style.configure("TPanedwindow", background=pal["bg_primary"])
    style.configure("TLabelframe", background=pal["glass_surface"], foreground=pal["text_primary"], bordercolor=pal["border"])
    style.configure("TLabelframe.Label", background=pal["glass_surface"], foreground=pal["text_primary"], font=bold_font)
    if root is not None:
        try:
            aid = root.after_idle(lambda r=root, p=pal: ensure_readable_contrast(r, p))

            def _cancel_contrast_idle(e):
                if e.widget is root:
                    try:
                        root.after_cancel(aid)
                    except Exception:
                        pass

            root.bind("<Destroy>", _cancel_contrast_idle, add="+")
        except Exception:
            pass
    return style


def _color_luminance(widget: tk.Misc, col_str: str) -> Optional[float]:
    try:
        r, g, b = widget.winfo_rgb(col_str)
        return (0.299 * (r / 65535.0)) + (0.587 * (g / 65535.0)) + (0.114 * (b / 65535.0))
    except Exception:
        return None


def ensure_readable_contrast(root_widget: tk.Misc, pal: Optional[Dict[str, str]] = None) -> None:
    """Recursively fixes low-contrast text (e.g., white-on-light or light-cyan-on-frost) safely."""
    try:
        if not root_widget.winfo_exists():
            return
    except Exception:
        return

    p = pal or get_tahoe_palette()
    dark_text = p["text_primary"] if not is_dark_palette(p) else "#1D1D1F"
    light_text = "#F5F5F7"
    target_classes = ("Label", "Button", "Checkbutton", "Radiobutton", "Entry", "Spinbox", "Scale", "Listbox", "Labelframe")

    stack: List[tk.Misc] = [root_widget]
    while stack:
        w = stack.pop()
        try:
            if not w.winfo_exists():
                continue
            cls = w.winfo_class()
            if cls in target_classes:
                try:
                    if str(w.cget("text")) == "●":
                        continue
                except Exception:
                    pass
                bg = str(w.cget("bg"))
                fg = str(w.cget("fg"))
                lum_bg = _color_luminance(w, bg)
                lum_fg = _color_luminance(w, fg)
                if lum_bg is not None and lum_fg is not None:
                    # Light background with bright/invisible text
                    if lum_bg >= 0.58 and (lum_fg >= 0.45 or abs(lum_bg - lum_fg) < 0.25):
                        w.configure(fg=dark_text)
                        if cls in ("Entry", "Spinbox"):
                            w.configure(insertbackground=dark_text)
                    # Dark background with dark/invisible text
                    elif lum_bg < 0.30 and (lum_fg < 0.35 or abs(lum_bg - lum_fg) < 0.22):
                        w.configure(fg=light_text)
                        if cls in ("Entry", "Spinbox"):
                            w.configure(insertbackground=light_text)
                if cls in ("Checkbutton", "Radiobutton") and lum_bg is not None and lum_bg >= 0.58:
                    try:
                        sc = str(w.cget("selectcolor"))
                        lum_sc = _color_luminance(w, sc)
                        if lum_sc is not None and lum_sc < 0.35:
                            w.configure(selectcolor=p["bg_input"])
                    except Exception:
                        pass
            for ch in w.winfo_children():
                stack.append(ch)
        except Exception:
            continue


def apply_palette_to_widget_tree(
    root_widget: tk.Misc,
    old_pal: Dict[str, str],
    new_pal: Dict[str, str],
) -> int:
    """
    Live-update existing Tkinter widget hierarchy when switching themes without restart.
    Translates matching hex tokens from `old_pal` into `new_pal` safely.
    """
    if not old_pal or not new_pal:
        return 0
    color_map: Dict[str, str] = {}
    for token, old_hex in old_pal.items():
        if token in new_pal and isinstance(old_hex, str) and old_hex.startswith("#"):
            color_map[old_hex.lower()] = new_pal[token]

    updated = 0
    color_opts = ("bg", "background", "fg", "foreground", "insertbackground", "highlightbackground", "activebackground", "activeforeground", "troughcolor", "selectbackground")
    stack: List[tk.Misc] = [root_widget]
    while stack:
        w = stack.pop()
        try:
            if not w.winfo_exists():
                continue
            cls = w.winfo_class()
            if cls == "Label":
                try:
                    if str(w.cget("text")) == "●":
                        continue
                except Exception:
                    pass
            # Skip ttk widgets (handled by configure_apple_ttk_styles)
            if not cls.startswith("T"):
                for opt in color_opts:
                    try:
                        cur_val = str(w.cget(opt)).lower()
                        if cur_val in color_map:
                            w.configure(**{opt: color_map[cur_val]})
                            updated += 1
                    except tk.TclError:
                        continue
            for ch in w.winfo_children():
                stack.append(ch)
        except Exception:
            continue

    ensure_readable_contrast(root_widget, new_pal)
    return updated


def interpolate_palette(old_pal: Dict[str, str], new_pal: Dict[str, str], t: float) -> Dict[str, str]:
    """Interpolate all hex colors between two palettes with smooth cubic easing."""
    u = max(0.0, min(1.0, float(t)))
    eased = u * u * (3.0 - 2.0 * u)
    out = dict(new_pal)
    for key, end_val in new_pal.items():
        start_val = old_pal.get(key)
        if isinstance(start_val, str) and isinstance(end_val, str) and start_val.startswith("#") and end_val.startswith("#"):
            out[key] = _lerp_hex(start_val, end_val, eased)
    return out


def animate_palette_transition(
    root_widget: tk.Misc,
    old_pal: Dict[str, str],
    new_pal: Dict[str, str],
    duration_ms: int = 240,
    steps: int = 6,
    on_step: Optional[Callable[[Dict[str, str], bool], None]] = None,
    force_animate: bool = False,
) -> int:
    """
    Smoothly crossfade a Tkinter widget hierarchy from `old_pal` to `new_pal`.
    Falls back to immediate application in withdrawn/headless windows unless `force_animate=True`.
    """
    prev_aid = getattr(root_widget, "_sura_theme_anim_after", None)
    if prev_aid is not None:
        try:
            root_widget.after_cancel(prev_aid)
        except Exception:
            pass
        setattr(root_widget, "_sura_theme_anim_after", None)

    can_animate = duration_ms > 0 and steps > 1
    if can_animate and not force_animate:
        try:
            can_animate = bool(root_widget.winfo_viewable())
        except Exception:
            can_animate = False

    if not can_animate:
        updated = apply_palette_to_widget_tree(root_widget, old_pal, new_pal)
        configure_apple_ttk_styles(root_widget, pal=new_pal)
        if on_step is not None:
            on_step(dict(new_pal), True)
        return updated

    if not getattr(root_widget, "_sura_theme_anim_destroy_bound", False):
        def _cancel_on_destroy(e):
            if e.widget is root_widget:
                aid = getattr(root_widget, "_sura_theme_anim_after", None)
                if aid is not None:
                    try:
                        root_widget.after_cancel(aid)
                    except Exception:
                        pass
                    setattr(root_widget, "_sura_theme_anim_after", None)
        try:
            root_widget.bind("<Destroy>", _cancel_on_destroy, add="+")
            setattr(root_widget, "_sura_theme_anim_destroy_bound", True)
        except Exception:
            pass

    step_delay = max(12, int(duration_ms // steps))
    state: Dict[str, Any] = {"prev": dict(old_pal), "idx": 1}

    def _tick():
        setattr(root_widget, "_sura_theme_anim_after", None)
        try:
            if not root_widget.winfo_exists():
                return
        except Exception:
            return
        idx = state["idx"]
        is_final = idx >= steps
        frame_pal = dict(new_pal) if is_final else interpolate_palette(old_pal, new_pal, idx / float(steps))
        apply_palette_to_widget_tree(root_widget, state["prev"], frame_pal)
        state["prev"] = frame_pal
        if is_final:
            configure_apple_ttk_styles(root_widget, pal=new_pal)
        if on_step is not None:
            on_step(frame_pal, is_final)
        if not is_final:
            state["idx"] = idx + 1
            try:
                setattr(root_widget, "_sura_theme_anim_after", root_widget.after(step_delay, _tick))
            except Exception:
                pass

    try:
        setattr(root_widget, "_sura_theme_anim_after", root_widget.after(step_delay, _tick))
    except Exception:
        updated = apply_palette_to_widget_tree(root_widget, old_pal, new_pal)
        configure_apple_ttk_styles(root_widget, pal=new_pal)
        if on_step is not None:
            on_step(dict(new_pal), True)
        return updated
    return 0


def apply_apple_window(win: tk.Misc, mode: Optional[str] = None) -> Dict[str, str]:
    pal = get_tahoe_palette(mode)
    try:
        win.configure(bg=pal["bg_primary"])
    except Exception:
        pass
    configure_apple_ttk_styles(win, mode=mode)
    return pal


def make_apple_button(
    parent: tk.Widget,
    text: str,
    command: Optional[Callable[[], Any]] = None,
    accent: Optional[str] = None,
    hover_bg: Optional[str] = None,
    fg: Optional[str] = None,
    size: int = 9,
    bold: bool = True,
    padx: int = 12,
    pady: int = 5,
    pal: Optional[Dict[str, str]] = None,
) -> tk.Button:
    p = pal or get_tahoe_palette()
    bg_col = accent or p["glass_surface"]
    h_col = hover_bg or (p["accent_primary"] if bg_col == p["accent_secondary"] else p["bg_hover"])
    # Pick legible foreground automatically if caller did not enforce one
    if fg is not None:
        fg_col = fg
    else:
        raw = bg_col.lstrip("#")
        if len(raw) == 6:
            lum = int(raw[0:2], 16) * 0.299 + int(raw[2:4], 16) * 0.587 + int(raw[4:6], 16) * 0.114
            fg_col = p["text_primary"] if lum > 165 else "#FFFFFF"
        else:
            fg_col = p["text_primary"]

    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg_col,
        fg=fg_col,
        activebackground=h_col,
        activeforeground=fg_col,
        relief=tk.FLAT,
        bd=0,
        highlightthickness=1,
        highlightbackground=p["border"],
        cursor="hand2",
        font=apple_font(size, "bold" if bold else "normal"),
        padx=padx,
        pady=pady,
    )
    btn.bind("<Enter>", lambda _e: btn.configure(bg=h_col))
    btn.bind("<Leave>", lambda _e: btn.configure(bg=bg_col))
    return btn


def make_tahoe_card(
    parent: tk.Widget,
    title: str = "",
    pal: Optional[Dict[str, str]] = None,
    padx: int = 12,
    pady: int = 10,
) -> tk.Frame:
    p = pal or get_tahoe_palette()
    card = tk.Frame(
        parent,
        bg=p["glass_surface"],
        highlightthickness=1,
        highlightbackground=p["border"],
        padx=padx,
        pady=pady,
    )
    if title:
        tk.Label(
            card,
            text=title,
            bg=p["glass_surface"],
            fg=p["accent_secondary"],
            font=apple_font(9, "bold"),
            anchor="w",
        ).pack(fill=tk.X, pady=(0, 6))
    return card


def paint_floating_syntax_watermark(canvas: tk.Canvas, pal: Optional[Dict[str, str]] = None) -> None:
    """Renders subtle translucent { } and </> watermarks + zip syntax artwork onto a Canvas."""
    p = pal or get_tahoe_palette()
    col = p.get("watermark_fg", "#CBD4F6")
    try:
        from surascript.editor.assets_loader import get_floating_syntax_photo_image
        img = get_floating_syntax_photo_image(size=(150, 130), opacity=0.28)
        if img is not None:
            setattr(canvas, "_sura_wm_img", img)
            w = max(480, canvas.winfo_width() or 900)
            h = max(320, canvas.winfo_height() or 600)
            canvas.create_image(int(w * 0.82), int(h * 0.72), image=img, tags="sura_wm")
    except Exception:
        pass
    try:
        canvas.create_text(90, 80, text="{  }", fill=col, font=apple_font(44, "bold", mono=True), tags="sura_wm")
        canvas.create_text(440, 210, text="</>", fill=col, font=apple_font(38, "bold", mono=True), tags="sura_wm")
    except Exception:
        pass


class SuraFloatingSyntaxAnimator:
    """
    Gentle 3D weak-perspective animator for </>, {}, (), and .surascript tokens.
    Renders soft translucent pastel extrusion depth at ~20 FPS without obscuring UI text.
    """

    TOKENS = ("</>", "{}", "()", ".surascript")

    def __init__(
        self,
        canvas: tk.Canvas,
        pal: Optional[Dict[str, str]] = None,
        count: int = 10,
        interval_ms: int = 55,
    ):
        self.canvas = canvas
        self.pal = pal or get_tahoe_palette()
        self.interval_ms = interval_ms
        self._after_id: Optional[str] = None
        self._stopped = False
        self._tick = 0.0
        self._particles: List[Dict[str, Any]] = []

        rng = random.Random(2027)
        for i in range(max(4, count)):
            tok = self.TOKENS[i % len(self.TOKENS)]
            self._particles.append({
                "token": tok,
                "nx": rng.uniform(0.06, 0.94),
                "ny": rng.uniform(0.08, 0.92),
                "z": rng.uniform(95.0, 360.0),
                "vx": rng.uniform(-0.00055, 0.00055) or 0.00032,
                "vy": rng.uniform(-0.00045, 0.00045) or -0.00025,
                "phase": rng.uniform(0.0, math.tau),
                "vz_speed": rng.uniform(0.015, 0.032),
            })

        canvas.bind("<Destroy>", self.stop, add="+")
        canvas.bind("<Configure>", lambda _e: self._draw_frame(), add="+")
        self._step()

    def _blend(self, c_a: str, c_b: str, t: float) -> str:
        t = max(0.0, min(1.0, t))
        ha, hb = c_a.lstrip("#"), c_b.lstrip("#")
        if len(ha) != 6 or len(hb) != 6:
            return c_a
        ra, ga, ba = int(ha[0:2], 16), int(ha[2:4], 16), int(ha[4:6], 16)
        rb, gb, bb = int(hb[0:2], 16), int(hb[2:4], 16), int(hb[4:6], 16)
        return f"#{int(ra + (rb - ra) * t):02X}{int(ga + (gb - ga) * t):02X}{int(ba + (bb - ba) * t):02X}"

    def _draw_frame(self) -> None:
        if self._stopped:
            return
        try:
            if not self.canvas.winfo_exists():
                self.stop()
                return
            w = self.canvas.winfo_width()
            h = self.canvas.winfo_height()
            if w <= 1:
                w = int(float(self.canvas.cget("width") or 0))
            if h <= 1:
                h = int(float(self.canvas.cget("height") or 0))
            if w < 24 or h < 24:
                return
            self.canvas.delete("sura_3d_float")

            bg = str(self.canvas.cget("bg"))
            near_fg = "#AEBDF7" if not is_dark_palette(self.pal) else "#363B63"
            shadow_fg = "#D4DDFB" if not is_dark_palette(self.pal) else "#1A1D33"

            ordered = sorted(self._particles, key=lambda p: p["z"], reverse=True)
            for p in ordered:
                z_eff = max(75.0, min(390.0, p["z"] + 42.0 * math.sin(self._tick * p["vz_speed"] + p["phase"])))
                scale = 260.0 / (220.0 + z_eff)
                depth_t = max(0.0, min(1.0, (scale - 0.40) / 0.55))

                px = p["nx"] * w + 10.0 * math.cos(self._tick * 0.02 + p["phase"]) * scale
                py = p["ny"] * h + 8.0 * math.sin(self._tick * 0.024 + p["phase"]) * scale

                base_pt = 21 if p["token"] != ".surascript" else 13
                font_sz = max(8, int(round(base_pt * scale)))
                front_col = self._blend(bg, near_fg, 0.28 + 0.45 * depth_t)
                back_col = self._blend(bg, shadow_fg, 0.25 + 0.35 * depth_t)

                extrude = max(1, int(round(2.5 * scale)))
                fnt = apple_font(font_sz, "bold", mono=True)
                self.canvas.create_text(
                    px + extrude, py + extrude, text=p["token"],
                    fill=back_col, font=fnt, tags="sura_3d_float",
                )
                self.canvas.create_text(
                    px, py, text=p["token"],
                    fill=front_col, font=fnt, tags="sura_3d_float",
                )
        except tk.TclError:
            self.stop()

    def _step(self) -> None:
        if self._stopped:
            return
        try:
            if not self.canvas.winfo_exists():
                self.stop()
                return
            self._tick += 1.0
            for p in self._particles:
                p["nx"] += p["vx"]
                p["ny"] += p["vy"]
                if p["nx"] < 0.04 or p["nx"] > 0.96:
                    p["vx"] *= -1.0
                    p["nx"] = max(0.04, min(0.96, p["nx"]))
                if p["ny"] < 0.06 or p["ny"] > 0.94:
                    p["vy"] *= -1.0
                    p["ny"] = max(0.06, min(0.94, p["ny"]))
            self._draw_frame()
            self._after_id = self.canvas.after(self.interval_ms, self._step)
        except tk.TclError:
            self.stop()

    def stop(self, _event=None) -> None:
        self._stopped = True
        if self._after_id is not None:
            try:
                self.canvas.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None


def attach_floating_syntax_backdrop(
    container: tk.Widget,
    pal: Optional[Dict[str, str]] = None,
    bg: Optional[str] = None,
    count: int = 10,
) -> Optional[SuraFloatingSyntaxAnimator]:
    """Places a silent full-bleed 3D floating syntax canvas lowered behind container children."""
    p = pal or get_tahoe_palette()
    try:
        cv = tk.Canvas(container, bg=bg or p["bg_primary"], highlightthickness=0, bd=0)
        cv.place(relx=0.0, rely=0.0, relwidth=1.0, relheight=1.0)
        tk.Misc.lower(cv)
        return SuraFloatingSyntaxAnimator(cv, pal=p, count=count)
    except Exception:
        return None


class TahoeTrafficLights(tk.Canvas):
    """Authentic macOS window control dots (Red/Yellow/Green)."""

    def __init__(
        self,
        parent: tk.Widget,
        bg: Optional[str] = None,
        on_close: Optional[Callable[[], Any]] = None,
        on_minimize: Optional[Callable[[], Any]] = None,
        on_zoom: Optional[Callable[[], Any]] = None,
    ):
        p = get_tahoe_palette()
        super().__init__(parent, width=56, height=16, bg=bg or p["bg_topbar"], highlightthickness=0, bd=0)
        specs = [
            (8, "#FF5F57", on_close),
            (26, "#FEBC2E", on_minimize),
            (44, "#28C840", on_zoom),
        ]
        for cx, col, cb in specs:
            oid = self.create_oval(cx - 5, 3, cx + 5, 13, fill=col, outline="")
            if cb is not None:
                self.tag_bind(oid, "<Button-1>", lambda _e, fn=cb: fn())


TAHOE_SIDEBAR_SECTIONS: List[Tuple[str, List[Tuple[str, str, str]]]] = [
    ("ÇALIŞMA ALANI", [
        ("code", "</>", "Kod Editörü"),
        ("docs", "📄", "Yazı Stüdyosu"),
        ("automation", "⚙", "Otomasyonlar"),
        ("home", "🏠", "Ana Sayfa"),
    ]),
    ("STÜDYOLAR & MOTORLAR", [
        ("behavior", "💎", "Davranış (.sart)"),
        ("npc", "🤖", "NPC Stüdyosu"),
        ("enemy", "⚔", "Düşman Stüdyosu"),
        ("map", "🗺", "Harita Editörü"),
        ("editor2d", "🎨", "2D Editör"),
        ("editor3d", "🧊", "3D Editör"),
        ("anim", "🎬", "Animasyon"),
        ("model", "🗿", "Model Editör"),
        ("shader", "✨", "Shader Editör"),
    ]),
    ("ARAÇLAR & DERLEME", [
        ("assets", "📦", "Asset Yönetici"),
        ("debugger", "📋", "SuraLogger"),
        ("bug_engine", "🛠", "Bug Engine"),
        ("test_engine", "🧪", "Test Engine"),
        ("api_mgr", "🔌", "API & AI"),
        ("exe", "🖥", "Windows EXE"),
        ("apk", "📱", "Android APK"),
    ]),
]


class TahoeSidebarNav(tk.Frame):
    """Sura Frost floating sidebar with Workspace header, active #92BFF3 pills & bottom Sync/Settings footer."""

    def __init__(
        self,
        parent: tk.Widget,
        active_key: str = "code",
        on_select: Optional[Callable[[str], None]] = None,
        pal: Optional[Dict[str, str]] = None,
        workspace_name: str = "Sura Workspace",
        workspace_meta: str = "Yerel proje • Aktif",
        on_settings: Optional[Callable[[], None]] = None,
    ):
        self.pal = pal or get_tahoe_palette()
        super().__init__(
            parent,
            bg=self.pal["bg_sidebar"],
            width=226,
            highlightthickness=1,
            highlightbackground=self.pal["border"],
        )
        self.pack_propagate(False)
        self.active_key = active_key
        self.on_select = on_select
        self.on_settings = on_settings
        self.workspace_name = workspace_name
        self.workspace_meta = workspace_meta
        self._row_widgets: Dict[str, Tuple[tk.Frame, tk.Label, tk.Label]] = {}
        self._row_order: List[Tuple[str, tk.Frame]] = []
        self.lbl_ws_name: Optional[tk.Label] = None
        self.lbl_ws_meta: Optional[tk.Label] = None
        self.engine_mode: str = "all"
        self._build_nav()

    def _build_nav(self) -> None:
        # 1. Workspace Switcher Card (exact match to Sura Script UI.zip)
        ws_card = tk.Frame(
            self,
            bg=self.pal["glass_surface"],
            highlightthickness=1,
            highlightbackground=self.pal["border"],
            padx=10,
            pady=8,
        )
        ws_card.pack(side=tk.TOP, fill=tk.X, padx=10, pady=(10, 6))
        tk.Label(
            ws_card, text="📁", bg=self.pal["glass_surface"], fg=self.pal["accent_secondary"],
            font=apple_font(12),
        ).pack(side=tk.LEFT, padx=(0, 8))
        ws_txt = tk.Frame(ws_card, bg=self.pal["glass_surface"])
        ws_txt.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.lbl_ws_name = tk.Label(
            ws_txt, text=self.workspace_name, bg=self.pal["glass_surface"], fg=self.pal["text_primary"],
            font=apple_font(9, "bold"), anchor="w",
        )
        self.lbl_ws_name.pack(fill=tk.X)
        self.lbl_ws_meta = tk.Label(
            ws_txt, text=self.workspace_meta, bg=self.pal["glass_surface"], fg=self.pal["text_secondary"],
            font=apple_font(7), anchor="w",
        )
        self.lbl_ws_meta.pack(fill=tk.X)

        # 3. Bottom Footer (Sync badge + Settings shortcut ⌘ ,)
        footer = tk.Frame(
            self, bg=self.pal["bg_sidebar"], padx=12, pady=8,
            highlightthickness=1, highlightbackground=self.pal["border"],
        )
        footer.pack(side=tk.BOTTOM, fill=tk.X)
        tk.Label(
            footer, text="☁ Tüm değişiklikler kaydedildi",
            bg=self.pal["bg_sidebar"], fg=self.pal["text_secondary"],
            font=apple_font(7), anchor="w",
        ).pack(fill=tk.X, pady=(0, 4))
        set_row = tk.Frame(footer, bg=self.pal["bg_sidebar"], cursor="hand2")
        set_row.pack(fill=tk.X)
        lbl_set = tk.Label(
            set_row, text="☀ Ayarlar", bg=self.pal["bg_sidebar"], fg=self.pal["text_primary"],
            font=apple_font(9, "bold"), anchor="w",
        )
        lbl_set.pack(side=tk.LEFT)
        lbl_sc = tk.Label(
            set_row, text="⌘ ,", bg=self.pal["bg_sidebar"], fg=self.pal["text_muted"],
            font=apple_font(8, mono=True), anchor="e",
        )
        lbl_sc.pack(side=tk.RIGHT)
        for w in (set_row, lbl_set, lbl_sc):
            w.bind("<Button-1>", lambda _e: self._handle_footer_settings())

        # 2.5 Ambient 3D floating syntax zone above sync footer (non-intrusive)
        ambient = tk.Canvas(self, bg=self.pal["bg_sidebar"], height=74, highlightthickness=0, bd=0)
        ambient.pack(side=tk.BOTTOM, fill=tk.X, padx=8, pady=(2, 2))
        self._ambient_anim = SuraFloatingSyntaxAnimator(ambient, pal=self.pal, count=6, interval_ms=60)

        # 2. Scrollable Nav List
        cv = tk.Canvas(self, bg=self.pal["bg_sidebar"], highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=cv.yview)
        inner = tk.Frame(cv, bg=self.pal["bg_sidebar"], padx=10, pady=4)
        inner.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
        win_id = cv.create_window((0, 0), window=inner, anchor="nw")
        cv.bind("<Configure>", lambda e: cv.itemconfig(win_id, width=e.width))
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        for sec_name, items in TAHOE_SIDEBAR_SECTIONS:
            tk.Label(
                inner,
                text=sec_name,
                bg=self.pal["bg_sidebar"],
                fg=self.pal["text_muted"],
                font=apple_font(7, "bold"),
                anchor="w",
            ).pack(fill=tk.X, padx=6, pady=(8, 3))

            for key, icon, label in items:
                is_act = (key == self.active_key)
                row_bg = self.pal["active_pill"] if is_act else self.pal["bg_sidebar"]
                row_fg = self.pal["active_pill_fg"] if is_act else self.pal["text_secondary"]
                row = tk.Frame(inner, bg=row_bg, cursor="hand2", padx=8, pady=4)
                row.pack(fill=tk.X, pady=1)

                ic_lbl = tk.Label(
                    row, text=icon, width=3, anchor="center",
                    bg=row_bg, fg=self.pal["active_pill_fg"] if is_act else self.pal["accent_secondary"],
                    font=apple_font(8, "bold"),
                )
                ic_lbl.pack(side=tk.LEFT)
                tx_lbl = tk.Label(
                    row, text=label, anchor="w",
                    bg=row_bg, fg=self.pal["active_pill_fg"] if is_act else self.pal["text_primary"],
                    font=apple_font(9, "bold" if is_act else "normal"),
                )
                tx_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)
                self._row_widgets[key] = (row, ic_lbl, tx_lbl)
                self._row_order.append((key, row))

                for w in (row, ic_lbl, tx_lbl):
                    w.bind("<Button-1>", lambda _e, k=key: self._handle_click(k))
                    w.bind("<Enter>", lambda _e, k=key: self._on_hover(k, True))
                    w.bind("<Leave>", lambda _e, k=key: self._on_hover(k, False))

    def _handle_footer_settings(self) -> None:
        if self.on_settings:
            self.on_settings()
        elif self.on_select:
            self.on_select("settings")

    def set_engine_mode(self, mode: str) -> None:
        """Strictly isolates sidebar items for 2D-only or 3D-only project workspaces."""
        m = mode if mode in ("2d", "3d") else "all"
        self.engine_mode = m
        hidden_in_3d = {"editor2d", "anim"}
        hidden_in_2d = {"editor3d", "model", "shader"}
        for _k, row in self._row_order:
            row.pack_forget()
        for k, row in self._row_order:
            if m == "3d" and k in hidden_in_3d:
                continue
            if m == "2d" and k in hidden_in_2d:
                continue
            row.pack(fill=tk.X, pady=1)
        if "map" in self._row_widgets:
            _, _, tx_lbl = self._row_widgets["map"]
            tx_lbl.config(text="3D Harita Editörü" if m == "3d" else ("2D Harita Editörü" if m == "2d" else "Harita Editörü"))

    def set_workspace_info(self, name: str, meta: str = "") -> None:
        if self.lbl_ws_name:
            self.lbl_ws_name.config(text=name)
        if self.lbl_ws_meta and meta:
            self.lbl_ws_meta.config(text=meta)

    def _handle_click(self, key: str) -> None:
        self.set_active(key)
        if self.on_select:
            self.on_select(key)

    def _on_hover(self, key: str, entering: bool) -> None:
        if key == self.active_key or key not in self._row_widgets:
            return
        row, ic, tx = self._row_widgets[key]
        bg = self.pal["bg_hover"] if entering else self.pal["bg_sidebar"]
        row.configure(bg=bg)
        ic.configure(bg=bg)
        tx.configure(bg=bg)

    def set_active(self, key: str) -> None:
        self.active_key = key
        for k, (row, ic, tx) in self._row_widgets.items():
            act = (k == key)
            bg = self.pal["active_pill"] if act else self.pal["bg_sidebar"]
            row.configure(bg=bg)
            ic.configure(bg=bg, fg=self.pal["active_pill_fg"] if act else self.pal["accent_secondary"])
            tx.configure(
                bg=bg,
                fg=self.pal["active_pill_fg"] if act else self.pal["text_primary"],
                font=apple_font(9, "bold" if act else "normal"),
            )


class TahoeTopBar(tk.Frame):
    """Sura Script UI.zip frosted top header with traffic lights, segmented switcher, search pill & + action."""

    def __init__(
        self,
        parent: tk.Widget,
        project_name: str = "SuraScript Studio",
        subtitle: str = "Kişisel çalışma alanı",
        on_search: Optional[Callable[[str], None]] = None,
        on_logs: Optional[Callable[[], None]] = None,
        on_settings: Optional[Callable[[], None]] = None,
        on_theme_toggle: Optional[Callable[[], None]] = None,
        on_mode_switch: Optional[Callable[[str], None]] = None,
        on_quick_new: Optional[Callable[[], None]] = None,
        pal: Optional[Dict[str, str]] = None,
    ):
        self.pal = pal or get_tahoe_palette()
        self.on_mode_switch = on_mode_switch
        self.active_mode = "code"
        self._seg_buttons: Dict[str, tk.Button] = {}

        super().__init__(
            parent,
            bg=self.pal["bg_topbar"],
            height=50,
            highlightthickness=1,
            highlightbackground=self.pal["border"],
            padx=12,
            pady=6,
        )
        self.pack_propagate(False)

        # Left: Traffic lights + Brand title & subtitle
        left = tk.Frame(self, bg=self.pal["bg_topbar"])
        left.pack(side=tk.LEFT, fill=tk.Y)

        TahoeTrafficLights(left, bg=self.pal["bg_topbar"]).pack(side=tk.LEFT, padx=(0, 12))

        brand_col = tk.Frame(left, bg=self.pal["bg_topbar"])
        brand_col.pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(
            brand_col, text="Sura Script", bg=self.pal["bg_topbar"], fg=self.pal["text_primary"],
            font=apple_font(10, "bold"), anchor="w",
        ).pack(anchor="w")
        tk.Label(
            brand_col, text=subtitle, bg=self.pal["bg_topbar"], fg=self.pal["text_secondary"],
            font=apple_font(7), anchor="w",
        ).pack(anchor="w")

        self.project_pill = tk.Label(
            left, text=project_name,
            bg=self.pal["glass_surface"], fg=self.pal["text_primary"],
            highlightthickness=1, highlightbackground=self.pal["border"],
            font=apple_font(8, "bold"), padx=10, pady=2,
        )
        self.project_pill.pack(side=tk.LEFT, padx=4)

        # Center: 3-Way Segmented Switcher Pill (`</> Kod` | `📄 Yazı` | `⚙ Otomasyon`)
        seg_wrap = tk.Frame(
            self, bg=self.pal["bg_input"],
            highlightthickness=1, highlightbackground=self.pal["border"],
            padx=3, pady=3,
        )
        seg_wrap.pack(side=tk.LEFT, expand=True)

        for key, lbl in [("code", "</> Kod"), ("docs", "📄 Yazı"), ("automation", "⚙ Otomasyon")]:
            is_act = (key == "code")
            btn = tk.Button(
                seg_wrap, text=lbl,
                bg=self.pal["glass_surface"] if is_act else self.pal["bg_input"],
                fg=self.pal["text_primary"] if is_act else self.pal["text_secondary"],
                relief=tk.FLAT, bd=0, padx=12, pady=2, cursor="hand2",
                font=apple_font(8, "bold" if is_act else "normal"),
                command=lambda k=key: self._switch_segment(k),
            )
            btn.pack(side=tk.LEFT, padx=1)
            self._seg_buttons[key] = btn

        # Right: Search Pill + `+` Quick New + Theme + Logs + Settings
        right = tk.Frame(self, bg=self.pal["bg_topbar"])
        right.pack(side=tk.RIGHT, fill=tk.Y)

        self.search_var = tk.StringVar()
        s_wrap = tk.Frame(
            right, bg=self.pal["glass_surface"],
            highlightthickness=1, highlightbackground=self.pal["border"], padx=8, pady=2,
        )
        s_wrap.pack(side=tk.LEFT, padx=6)
        tk.Label(s_wrap, text="🔍", bg=self.pal["glass_surface"], fg=self.pal["text_muted"], font=apple_font(8)).pack(side=tk.LEFT, padx=(0, 4))
        s_entry = tk.Entry(
            s_wrap, textvariable=self.search_var, width=19,
            bg=self.pal["glass_surface"], fg=self.pal["text_primary"],
            insertbackground=self.pal["text_primary"], bd=0, font=apple_font(8),
        )
        s_entry.pack(side=tk.LEFT)
        tk.Label(s_wrap, text="⌘K", bg=self.pal["glass_surface"], fg=self.pal["text_muted"], font=apple_font(7, "bold")).pack(side=tk.LEFT, padx=(4, 0))
        if on_search:
            s_entry.bind("<Return>", lambda _e: on_search(self.search_var.get()))

        if on_quick_new:
            make_apple_button(right, "+", on_quick_new, accent=self.pal["glass_surface"], fg=self.pal["text_primary"], size=9, padx=8, pady=1, pal=self.pal).pack(side=tk.LEFT, padx=2)
        if on_theme_toggle:
            make_apple_button(right, "◐", on_theme_toggle, accent=self.pal["glass_surface"], fg=self.pal["text_primary"], size=9, padx=7, pady=1, pal=self.pal).pack(side=tk.LEFT, padx=2)
        if on_logs:
            make_apple_button(right, "🔔", on_logs, accent=self.pal["glass_surface"], fg=self.pal["accent_secondary"], size=9, padx=7, pady=1, pal=self.pal).pack(side=tk.LEFT, padx=2)
        if on_settings:
            make_apple_button(right, "⚙", on_settings, accent=self.pal["accent_secondary"], fg="#FFFFFF", size=9, padx=8, pady=1, pal=self.pal).pack(side=tk.LEFT, padx=(3, 0))

    def _switch_segment(self, key: str) -> None:
        self.set_active_segment(key)
        if self.on_mode_switch:
            self.on_mode_switch(key)

    def set_active_segment(self, key: str) -> None:
        self.active_mode = key
        for k, btn in self._seg_buttons.items():
            act = (k == key)
            btn.configure(
                bg=self.pal["glass_surface"] if act else self.pal["bg_input"],
                fg=self.pal["text_primary"] if act else self.pal["text_secondary"],
                font=apple_font(8, "bold" if act else "normal"),
            )

    def set_project_name(self, name: str) -> None:
        self.project_pill.config(text=name)


class SuraStatusBar(tk.Frame):
    """Bottom global frosted status strip (`✓ Hazır  |  SuraScript 2027.01 • UTF-8` + branch pill)."""

    def __init__(
        self,
        parent: tk.Widget,
        status_text: str = "✓ Hazır",
        runtime_info: str = "SuraScript 2027.01 • UTF-8",
        branch_text: str = "main",
        pal: Optional[Dict[str, str]] = None,
    ):
        self.pal = pal or get_tahoe_palette()
        super().__init__(
            parent,
            bg=self.pal["bg_topbar"],
            height=24,
            highlightthickness=1,
            highlightbackground=self.pal["border"],
            padx=12,
        )
        self.pack_propagate(False)
        self.lbl_status = tk.Label(
            self, text=status_text, bg=self.pal["bg_topbar"], fg=self.pal["success_fg"],
            font=apple_font(8, "bold"),
        )
        self.lbl_status.pack(side=tk.LEFT)
        self.lbl_runtime = tk.Label(
            self, text=f"   {runtime_info}", bg=self.pal["bg_topbar"], fg=self.pal["text_secondary"],
            font=apple_font(8),
        )
        self.lbl_runtime.pack(side=tk.LEFT)
        self.lbl_branch = tk.Label(
            self, text=f"{branch_text} ▾", bg=self.pal["bg_topbar"], fg=self.pal["text_secondary"],
            font=apple_font(8, mono=True),
        )
        self.lbl_branch.pack(side=tk.RIGHT)

    def set_status(self, text: str, ok: bool = True) -> None:
        self.lbl_status.config(text=text, fg=self.pal["success_fg"] if ok else self.pal["error"])
