"""
SuraScript Modern Splash & Loading Screen.
Displays the fiery 'Turn your dream into reality. SuraScript' poster
when creating or opening 2D and 3D projects.
"""

import os
import sys
import time
import tkinter as tk
from tkinter import ttk
from typing import Optional, Callable, Any, List, Tuple


def get_splash_image_path() -> Optional[str]:
    """Finds the splash image on disk across known asset locations."""
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(cur_dir, "assets", "splash.png"),
        os.path.join(cur_dir, "assets", "splash.jpg"),
        os.path.join(cur_dir, "..", "assets", "splash.png"),
        os.path.join(cur_dir, "..", "assets", "splash.jpg"),
        os.path.join(cur_dir, "..", "..", "assets", "images", "splash.png"),
        os.path.join(cur_dir, "..", "..", "assets", "images", "splash.jpg"),
        r"C:\Users\Asus\.gemini\antigravity\brain\d8aec472-6229-4fb1-9258-033d646aede3\.user_uploaded\media_1792251583807.jpg"
    ]
    for c in candidates:
        norm = os.path.normpath(c)
        if os.path.exists(norm):
            return norm
    return None


class SuraScriptSplashScreen:
    """
    Cinematic borderless splash screen with animated progress bar
    and status text during project creation and project opening.
    """

    def __init__(
        self,
        parent: Optional[tk.Tk] = None,
        title_text: str = "SuraScript Studio",
        status_text: str = "Proje Hazırlanıyor...",
        duration_ms: int = 1500,
        on_complete: Optional[Callable[[], None]] = None,
        width: int = 500,
        height: int = 580
    ):
        self.parent = parent
        self.duration_ms = max(600, duration_ms)
        self.on_complete = on_complete
        self.width = width
        self.height = height
        self._closed = False
        self._photo = None  # Prevent GC

        # Create window
        if parent:
            self.win = tk.Toplevel(parent)
        else:
            self.win = tk.Tk()

        # Apply Sura Frost (Sura Script UI.zip) Frosted Glass Splash Design with 3D Floating Syntax
        from surascript.editor.apple_theme import (
            get_tahoe_palette, apple_font, SuraFloatingSyntaxAnimator
        )
        from surascript.editor.assets_loader import get_logo_photo_image
        pal = get_tahoe_palette()

        self.win.overrideredirect(True)
        self.win.configure(bg=pal["bg_primary"], highlightthickness=1, highlightbackground=pal["border"])
        self.win.attributes("-topmost", True)

        # Center on screen
        screen_w = self.win.winfo_screenwidth()
        screen_h = self.win.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        self.win.geometry(f"{width}x{height}+{x}+{y}")

        # Top Frosted Hero Canvas with live 3D drifting </>, {}, (), .surascript symbols
        hero_h = width - 80
        img_container = tk.Frame(self.win, bg=pal["bg_primary"], width=width, height=hero_h)
        img_container.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        cv = tk.Canvas(img_container, width=width, height=hero_h, bg=pal["bg_primary"], highlightthickness=0)
        cv.pack(fill=tk.BOTH, expand=True)
        self._syntax_anim = SuraFloatingSyntaxAnimator(cv, pal=pal, count=12, interval_ms=50)

        # Centered Frosted Glass Card floating above the 3D syntax stream
        card = tk.Frame(
            img_container, bg=pal["bg_secondary"],
            highlightthickness=1, highlightbackground=pal["border"], padx=26, pady=20,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        self._photo = get_logo_photo_image(size=(76, 76))
        if self._photo:
            tk.Label(card, image=self._photo, bg=pal["bg_secondary"], bd=0).pack(pady=(0, 6))
        else:
            tk.Label(card, text="</>", fg=pal["accent_secondary"], bg=pal["bg_secondary"], font=apple_font(32, "bold", mono=True)).pack(pady=(0, 6))

        tk.Label(
            card, text="Sura Script", fg=pal["text_primary"], bg=pal["bg_secondary"],
            font=apple_font(21, "bold"),
        ).pack()
        tk.Label(
            card, text="Kişisel çalışma alanı • 2D / 3D SuraGL & .sart",
            fg=pal["text_secondary"], bg=pal["bg_secondary"], font=apple_font(9),
        ).pack(pady=(2, 8))
        tk.Label(
            card, text="</> Kod   •   📄 Yazı Stüdyosu   •   ⚙ Otomasyon",
            fg=pal["accent_secondary"], bg=pal["bg_secondary"], font=apple_font(9, "bold"),
        ).pack()

        # Bottom Status & Progress Container
        bottom_frame = tk.Frame(self.win, bg=pal["bg_topbar"], height=height - hero_h, padx=24, pady=14)
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X)

        top_line = tk.Frame(bottom_frame, bg=pal["bg_topbar"])
        top_line.pack(fill=tk.X)

        self.lbl_title = tk.Label(
            top_line, text=title_text, font=apple_font(10, "bold"), fg=pal["text_primary"], bg=pal["bg_topbar"]
        )
        self.lbl_title.pack(side=tk.LEFT)

        self.lbl_percent = tk.Label(
            top_line, text="0%", font=apple_font(9, "bold", mono=True), fg=pal["accent_secondary"], bg=pal["bg_topbar"]
        )
        self.lbl_percent.pack(side=tk.RIGHT)

        self.lbl_status = tk.Label(
            bottom_frame, text=status_text, font=apple_font(8), fg=pal["text_secondary"], bg=pal["bg_topbar"], anchor="w"
        )
        self.lbl_status.pack(fill=tk.X, pady=(4, 8))

        # Modern Sura Frost Progress Bar
        style = ttk.Style(self.win)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Splash.Horizontal.TProgressbar",
            troughcolor=pal["bg_input"],
            background=pal["accent_primary"],
            bordercolor=pal["border"],
            lightcolor=pal["accent_primary"],
            darkcolor=pal["accent_secondary"]
        )

        self.progress = ttk.Progressbar(
            bottom_frame, style="Splash.Horizontal.TProgressbar",
            orient="horizontal", mode="determinate", maximum=100
        )
        self.progress.pack(fill=tk.X)

        self.start_time = time.time()
        self._update_progress_step()

    def set_status(self, text: str):
        """Dynamically updates the status text."""
        if not self._closed and self.win.winfo_exists():
            self.lbl_status.config(text=text)
            self.win.update_idletasks()

    def _update_progress_step(self):
        if self._closed or not self.win.winfo_exists():
            return

        elapsed = (time.time() - self.start_time) * 1000.0
        pct = min(100.0, (elapsed / self.duration_ms) * 100.0)

        self.progress["value"] = pct
        self.lbl_percent.config(text=f"{int(pct)}%")
        self.win.update_idletasks()

        if pct < 100.0:
            self.win.after(20, self._update_progress_step)
        else:
            self.win.after(100, self.finish)

    def finish(self):
        """Closes splash and invokes callback."""
        if self._closed:
            return
        self._closed = True
        try:
            self.win.destroy()
        except Exception:
            pass

        if self.on_complete:
            self.on_complete()


def show_splash_and_execute(
    parent: Optional[tk.Tk],
    title: str,
    status: str,
    action: Callable[[], Any],
    on_finish: Optional[Callable[[Any], None]] = None,
    duration_ms: int = 1500
):
    """
    Shows splash screen, runs action in background or sequence,
    smoothly updates progress, and opens the result when done.
    """
    result = [None]
    exception = [None]

    def _do_action():
        try:
            result[0] = action()
        except Exception as e:
            exception[0] = e

    def _on_splash_done():
        if exception[0]:
            from tkinter import messagebox
            messagebox.showerror("Hata", f"İşlem sırasında bir hata oluştu:\n{exception[0]}")
        elif on_finish:
            on_finish(result[0])

    splash = SuraScriptSplashScreen(
        parent=parent,
        title_text=title,
        status_text=status,
        duration_ms=duration_ms,
        on_complete=_on_splash_done
    )

    # Run action immediately or after small delay so UI paints
    if parent:
        parent.after(100, _do_action)
    else:
        _do_action()
