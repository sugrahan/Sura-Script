"""
SuraScript Assets & Logo Loader.
Lead Architect & Creator: Supra
Manages brand assets, official logos, and window icon application across all studio tools.
"""

import os
import sys
import tkinter as tk
from typing import Optional, Tuple


def get_logo_image_path() -> Optional[str]:
    """Locates the official SuraScript logo PNG file."""
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(cur_dir, "assets", "logo.png"),
        os.path.join(cur_dir, "..", "..", "assets", "images", "logo.png"),
        os.path.join(cur_dir, "..", "assets", "logo.png"),
        r"C:\Users\Asus\.gemini\antigravity\brain\d8aec472-6229-4fb1-9258-033d646aede3\.user_uploaded\media_1792253021666.png"
    ]
    for c in candidates:
        norm = os.path.normpath(c)
        if os.path.exists(norm):
            return norm
    return None


def get_logo_ico_path() -> Optional[str]:
    """Locates the official SuraScript logo ICO file for Windows window icons."""
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(cur_dir, "assets", "logo.ico"),
        os.path.join(cur_dir, "..", "..", "assets", "images", "logo.ico"),
        os.path.join(cur_dir, "..", "assets", "logo.ico")
    ]
    for c in candidates:
        norm = os.path.normpath(c)
        if os.path.exists(norm):
            return norm
    return None


def apply_window_icon(window: tk.Tk) -> bool:
    """
    Applies the official SuraScript logo icon to any Tk / Toplevel window.
    Supports both native Windows ICO and Tkinter PhotoImage fallbacks.
    """
    try:
        ico_path = get_logo_ico_path()
        if ico_path and os.path.exists(ico_path):
            try:
                window.iconbitmap(ico_path)
                return True
            except Exception:
                pass

        png_path = get_logo_image_path()
        if png_path and os.path.exists(png_path):
            try:
                from PIL import Image, ImageTk
                im = Image.open(png_path)
                photo = ImageTk.PhotoImage(im.resize((32, 32), Image.Resampling.LANCZOS))
                window.iconphoto(True, photo)
                # Keep reference to prevent Python garbage collection
                setattr(window, "_surascript_logo_ref", photo)
                return True
            except Exception:
                pass
    except Exception:
        pass
    return False


def get_logo_photo_image(size: Tuple[int, int] = (48, 48)):
    """Loads and resizes the official logo as a Tkinter PhotoImage."""
    png_path = get_logo_image_path()
    if not png_path or not os.path.exists(png_path):
        return None
    try:
        from PIL import Image, ImageTk
        im = Image.open(png_path)
        im_resized = im.resize(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(im_resized)
    except Exception:
        return None


def get_floating_syntax_path() -> Optional[str]:
    """Locates the Sura Script floating syntax watermark PNG."""
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(cur_dir, "assets", "sura_floating_syntax.png"),
        os.path.join(cur_dir, "..", "..", "assets", "images", "sura_floating_syntax.png"),
    ]
    for c in candidates:
        norm = os.path.normpath(c)
        if os.path.exists(norm):
            return norm
    return None


def get_floating_syntax_photo_image(size: Tuple[int, int] = (120, 104), opacity: float = 0.42):
    """Loads and fades the Sura floating syntax graphic as a soft translucent PhotoImage."""
    png_path = get_floating_syntax_path()
    if not png_path or not os.path.exists(png_path):
        return None
    try:
        from PIL import Image, ImageTk
        im = Image.open(png_path).convert("RGBA").resize(size, Image.Resampling.LANCZOS)
        r, g, b, a = im.split()
        a = a.point(lambda px: int(px * max(0.05, min(1.0, opacity))))
        faded = Image.merge("RGBA", (r, g, b, a))
        return ImageTk.PhotoImage(faded)
    except Exception:
        return None
