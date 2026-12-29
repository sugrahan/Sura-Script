"""
SuraScript Studio — Advanced Sprite Studio (2D Sprite Sheet & Atlas Editor)
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides a professional 2D Sprite editing and atlas generation interface:
  • Multi-Sprite & Sprite Sheet Viewport with zoom/pan and transparent checkerboard
  • Uniform Grid Slicing & Alpha-based Automatic Sprite Slicing
  • Interactive Pivot Point & Collision Hitbox Shape Editor
  • Texture Atlas Generator with automatic bin-packing
  • Real-time Frame-by-Frame Animation Timeline & Previewer
  • Automated SuraScript Code Exporter (.assets.register.sprite / .physics.hitbox)
"""

import os
import sys
import math
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Dict, List, Tuple, Optional, Any
from PIL import Image, ImageTk, ImageDraw

from surascript.engine.engine2d_pro.render_core import TextureAtlas
from surascript.editor.apple_theme import get_tahoe_palette, configure_apple_ttk_styles


class SpriteFrame:
    def __init__(self, name: str, x: int, y: int, w: int, h: int):
        self.name = name
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.pivot_x = 0.5  # Normalized 0..1
        self.pivot_y = 0.5
        self.hitbox_x = 0
        self.hitbox_y = 0
        self.hitbox_w = w
        self.hitbox_h = h


class SpriteStudioGUI:
    """Tkinter-based Advanced Sprite Studio."""

    def __init__(self, root: Optional[tk.Tk] = None, initial_image_path: Optional[str] = None):
        self.is_standalone = root is None
        self.root = tk.Tk() if self.is_standalone else tk.Toplevel(root)
        self.pal = get_tahoe_palette()
        self.root.title("SuraScript 2D Engine — Advanced Sprite Studio 2.0")
        self.root.geometry("1440x900")
        self.root.minsize(900, 600)
        self.root.configure(bg=self.pal["bg_primary"])

        self.image_path: Optional[str] = initial_image_path
        self.original_image: Optional[Image.Image] = None
        self.zoom = 1.0
        self.pan_x = 50
        self.pan_y = 50
        self.is_panning = False
        self.pan_start = (0, 0)

        self.frames: List[SpriteFrame] = []
        self.selected_frame_idx: Optional[int] = None

        # Animation Preview
        self.anim_fps = 10
        self.anim_playing = False
        self.anim_frame_idx = 0
        self.anim_job = None

        # Active Mode: "slice", "pivot", "hitbox"
        self.active_mode = "slice"

        self._build_ui()

        if initial_image_path and os.path.isfile(initial_image_path):
            self.load_image(initial_image_path)

    def _build_ui(self) -> None:
        pal = self.pal
        configure_apple_ttk_styles(self.root)

        # Top Toolbar
        top_bar = tk.Frame(self.root, bg=pal["bg_sidebar"], height=42, padx=10, pady=5)
        top_bar.pack(side=tk.TOP, fill=tk.X)

        tk.Button(top_bar, text="📂 Görsel Aç", bg=pal["success"], fg="#101014", font=("Segoe UI", 9, "bold"),
                  relief=tk.FLAT, command=self._on_open_image).pack(side=tk.LEFT, padx=4)
        tk.Button(top_bar, text="⚡ Otomatik Dilimle (Alpha)", bg=pal["accent_secondary"], fg="white", font=("Segoe UI", 9),
                  relief=tk.FLAT, command=self.auto_slice_alpha).pack(side=tk.LEFT, padx=4)
        tk.Button(top_bar, text="⊞ Izgara Dilimle", bg=pal["glass_surface"], fg=pal["text_primary"], font=("Segoe UI", 9),
                  relief=tk.FLAT, command=self._open_grid_slice_dialog).pack(side=tk.LEFT, padx=4)
        tk.Button(top_bar, text="🗺️ Atlas Üret (Pack)", bg=pal["accent_primary"], fg="white", font=("Segoe UI", 9),
                  relief=tk.FLAT, command=self.generate_atlas).pack(side=tk.LEFT, padx=4)
        tk.Button(top_bar, text="💾 JSON & Kod Dışa Aktar", bg=pal["glass_surface"], fg=pal["accent_primary"], font=("Segoe UI", 9),
                  relief=tk.FLAT, command=self.export_metadata).pack(side=tk.LEFT, padx=4)

        # Mode Selector Buttons
        tk.Label(top_bar, text="|", bg=pal["bg_sidebar"], fg=pal["border"]).pack(side=tk.LEFT, padx=8)
        self.mode_var = tk.StringVar(value="slice")
        for mode_id, mode_label in [("slice", "Dilim"), ("pivot", "Pivot"), ("hitbox", "Hitbox")]:
            rb = tk.Radiobutton(top_bar, text=mode_label, variable=self.mode_var, value=mode_id,
                                bg=pal["bg_sidebar"], fg=pal["text_primary"], selectcolor=pal["bg_secondary"],
                                activebackground=pal["bg_sidebar"], command=self._on_mode_change)
            rb.pack(side=tk.LEFT, padx=3)

        # Main Split Layout
        main_paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg=pal["border"], sashwidth=4)
        main_paned.pack(fill=tk.BOTH, expand=True)

        # Left: Controls & Slice Settings
        left_panel = tk.Frame(main_paned, bg=pal["bg_primary"], width=220, padx=10, pady=10)
        main_paned.add(left_panel, minsize=180)

        tk.Label(left_panel, text="IZGARA AYARLARI", bg=pal["bg_primary"], fg=pal["accent_primary"], font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=4)
        self.grid_w_var = tk.IntVar(value=32)
        self.grid_h_var = tk.IntVar(value=32)

        f_gw = tk.Frame(left_panel, bg=pal["bg_primary"])
        f_gw.pack(fill=tk.X, pady=2)
        tk.Label(f_gw, text="Genişlik (W):", bg=pal["bg_primary"], fg=pal["text_secondary"], width=12, anchor=tk.W).pack(side=tk.LEFT)
        tk.Entry(f_gw, textvariable=self.grid_w_var, width=6, bg=pal["bg_secondary"], fg=pal["text_primary"]).pack(side=tk.LEFT)

        f_gh = tk.Frame(left_panel, bg=pal["bg_primary"])
        f_gh.pack(fill=tk.X, pady=2)
        tk.Label(f_gh, text="Yükseklik (H):", bg=pal["bg_primary"], fg=pal["text_secondary"], width=12, anchor=tk.W).pack(side=tk.LEFT)
        tk.Entry(f_gh, textvariable=self.grid_h_var, width=6, bg=pal["bg_secondary"], fg=pal["text_primary"]).pack(side=tk.LEFT)

        tk.Button(left_panel, text="Izgara Uygula", bg=pal["success"], fg="#101014", relief=tk.FLAT,
                  command=self.slice_grid).pack(fill=tk.X, pady=6)

        # Frame List
        tk.Label(left_panel, text="DİLİMLER", bg=pal["bg_primary"], fg=pal["accent_primary"], font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=(12, 4))
        self.frame_listbox = tk.Listbox(left_panel, bg=pal["bg_secondary"], fg=pal["text_primary"],
                                        selectbackground=pal["accent_secondary"], relief=tk.FLAT, height=14)
        self.frame_listbox.pack(fill=tk.BOTH, expand=True)
        self.frame_listbox.bind("<<ListboxSelect>>", self._on_frame_selected)

        # Center: Canvas with Checkerboard
        center_frame = tk.Frame(main_paned, bg=pal["bg_primary"])
        main_paned.add(center_frame, minsize=400)

        self.canvas = tk.Canvas(center_frame, bg=pal["bg_primary"], highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<ButtonPress-1>", self._on_canvas_click)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonPress-2>", self._start_pan)
        self.canvas.bind("<B2-Motion>", self._do_pan)
        self.canvas.bind("<ButtonPress-3>", self._start_pan)
        self.canvas.bind("<B3-Motion>", self._do_pan)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)

        # Right: Frame Inspector & Animation Preview
        right_panel = tk.Frame(main_paned, bg=pal["bg_primary"], width=250, padx=10, pady=10)
        main_paned.add(right_panel, minsize=200)

        tk.Label(right_panel, text="ÖZELLİKLER", bg=pal["bg_primary"], fg=pal["accent_primary"], font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=4)
        self.prop_name_var = tk.StringVar()
        self.prop_rect_var = tk.StringVar(value="X: 0, Y: 0, W: 0, H: 0")
        self.prop_pivot_var = tk.StringVar(value="Pivot: (0.50, 0.50)")
        self.prop_hitbox_var = tk.StringVar(value="Hitbox: 0, 0, 0, 0")

        tk.Label(right_panel, text="Dilim Adı:", bg=pal["bg_primary"], fg=pal["text_secondary"]).pack(anchor=tk.W)
        tk.Entry(right_panel, textvariable=self.prop_name_var, bg=pal["bg_secondary"], fg=pal["text_primary"]).pack(fill=tk.X, pady=2)
        tk.Label(right_panel, textvariable=self.prop_rect_var, bg=pal["bg_primary"], fg=pal["text_primary"]).pack(anchor=tk.W, pady=2)
        tk.Label(right_panel, textvariable=self.prop_pivot_var, bg=pal["bg_primary"], fg=pal["success"]).pack(anchor=tk.W, pady=2)
        tk.Label(right_panel, textvariable=self.prop_hitbox_var, bg=pal["bg_primary"], fg=pal["warning"]).pack(anchor=tk.W, pady=2)

        # Animation Preview Box
        tk.Label(right_panel, text="ANİMASYON ÖNİZLEME", bg=pal["bg_primary"], fg=pal["accent_primary"],
                 font=("Segoe UI", 9, "bold")).pack(anchor=tk.W, pady=(16, 4))
        self.anim_canvas = tk.Canvas(right_panel, width=128, height=128, bg=pal["bg_secondary"], highlightthickness=1,
                                     highlightbackground=pal["border"])
        self.anim_canvas.pack(pady=4)

        anim_ctrl = tk.Frame(right_panel, bg=pal["bg_primary"])
        anim_ctrl.pack(fill=tk.X, pady=4)
        tk.Button(anim_ctrl, text="▶ Oynat", bg=pal["success"], fg="#101014", relief=tk.FLAT,
                  command=self.start_anim).pack(side=tk.LEFT, padx=2)
        tk.Button(anim_ctrl, text="⏸ Durdur", bg=pal["glass_surface"], fg=pal["text_primary"], relief=tk.FLAT,
                  command=self.stop_anim).pack(side=tk.LEFT, padx=2)

        f_fps = tk.Frame(right_panel, bg=pal["bg_primary"])
        f_fps.pack(fill=tk.X, pady=4)
        tk.Label(f_fps, text="FPS:", bg=pal["bg_primary"], fg=pal["text_secondary"]).pack(side=tk.LEFT)
        self.fps_scale = tk.Scale(f_fps, from_=1, to=60, orient=tk.HORIZONTAL, bg=pal["bg_primary"], fg=pal["text_primary"],
                                  highlightthickness=0, command=lambda v: setattr(self, "anim_fps", int(v)))
        self.fps_scale.set(10)
        self.fps_scale.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Bottom Status Bar
        self.status_bar = tk.Label(self.root, text="Hazır | Bir sprite görseli açın.", bg="#161b22", fg="#8b949e",
                                   anchor=tk.W, padx=10, pady=3, font=("Segoe UI", 8))
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def load_image(self, file_path: str) -> None:
        try:
            self.image_path = file_path
            self.original_image = Image.open(file_path).convert("RGBA")
            self.frames.clear()
            self.frame_listbox.delete(0, tk.END)
            self.zoom = 1.0
            self.pan_x = 50
            self.pan_y = 50
            w, h = self.original_image.size
            self.status_bar.config(text=f"Yüklendi: {os.path.basename(file_path)} | {w}x{h} px | Format: {self.original_image.format or 'RGBA'}")
            self.redraw()
        except Exception as e:
            messagebox.showerror("Hata", f"Görsel yüklenemedi:\n{e}")

    def _on_open_image(self) -> None:
        fp = filedialog.askopenfilename(title="Sprite Görseli Seç",
                                        filetypes=[("Görsel Dosyaları", "*.png *.jpg *.jpeg *.bmp *.tga"), ("Tüm Dosyalar", "*.*")])
        if fp:
            self.load_image(fp)

    def _on_mode_change(self) -> None:
        self.active_mode = self.mode_var.get()
        self.redraw()

    def _start_pan(self, event) -> None:
        self.is_panning = True
        self.pan_start = (event.x, event.y)

    def _do_pan(self, event) -> None:
        if self.is_panning:
            dx = event.x - self.pan_start[0]
            dy = event.y - self.pan_start[1]
            self.pan_x += dx
            self.pan_y += dy
            self.pan_start = (event.x, event.y)
            self.redraw()

    def _on_mousewheel(self, event) -> None:
        if event.delta > 0:
            self.zoom = min(8.0, self.zoom * 1.15)
        else:
            self.zoom = max(0.2, self.zoom / 1.15)
        self.redraw()

    def redraw(self) -> None:
        self.canvas.delete("all")
        if self.original_image is None:
            return

        w, h = self.original_image.size
        disp_w = max(1, int(w * self.zoom))
        disp_h = max(1, int(h * self.zoom))

        # 1. Draw Checkerboard background
        check_size = max(8, int(16 * self.zoom))
        for y in range(0, disp_h, check_size):
            for x in range(0, disp_w, check_size):
                col = "#1b222d" if ((x // check_size) + (y // check_size)) % 2 == 0 else "#141922"
                self.canvas.create_rectangle(self.pan_x + x, self.pan_y + y,
                                            self.pan_x + min(disp_w, x + check_size),
                                            self.pan_y + min(disp_h, y + check_size),
                                            fill=col, outline="")

        # 2. Resample and draw main image
        resized = self.original_image.resize((disp_w, disp_h), Image.NEAREST)
        self.tk_image = ImageTk.PhotoImage(resized)
        self.canvas.create_image(self.pan_x, self.pan_y, anchor=tk.NW, image=self.tk_image)

        # 3. Draw Frame Bounding Boxes
        for idx, frame in enumerate(self.frames):
            fx = self.pan_x + int(frame.x * self.zoom)
            fy = self.pan_y + int(frame.y * self.zoom)
            fw = int(frame.w * self.zoom)
            fh = int(frame.h * self.zoom)

            is_sel = (idx == self.selected_frame_idx)
            color = "#00e5ff" if is_sel else "#58a6ff"
            self.canvas.create_rectangle(fx, fy, fx + fw, fy + fh, outline=color, width=2 if is_sel else 1)
            self.canvas.create_text(fx + 4, fy + 4, text=frame.name, anchor=tk.NW, fill=color, font=("Segoe UI", 8))

            # Pivot crosshair
            if self.active_mode in ("pivot", "all") or is_sel:
                px = fx + int(fw * frame.pivot_x)
                py = fy + int(fh * frame.pivot_y)
                self.canvas.create_line(px - 5, py, px + 5, py, fill="#3fb950", width=2)
                self.canvas.create_line(px, py - 5, px, py + 5, fill="#3fb950", width=2)
                self.canvas.create_oval(px - 3, py - 3, px + 3, py + 3, outline="#3fb950", width=1)

            # Hitbox rect
            if self.active_mode in ("hitbox", "all") or is_sel:
                hx = fx + int(frame.hitbox_x * self.zoom)
                hy = fy + int(frame.hitbox_y * self.zoom)
                hw = int(frame.hitbox_w * self.zoom)
                hh = int(frame.hitbox_h * self.zoom)
                self.canvas.create_rectangle(hx, hy, hx + hw, hy + hh, outline="#d29922", dash=(2, 2))

    def _on_canvas_click(self, event) -> None:
        if not self.original_image:
            return

        # Check if clicked inside any existing frame
        for idx, frame in enumerate(self.frames):
            fx = self.pan_x + int(frame.x * self.zoom)
            fy = self.pan_y + int(frame.y * self.zoom)
            fw = int(frame.w * self.zoom)
            fh = int(frame.h * self.zoom)

            if fx <= event.x <= fx + fw and fy <= event.y <= fy + fh:
                self.selected_frame_idx = idx
                self.frame_listbox.selection_clear(0, tk.END)
                self.frame_listbox.selection_set(idx)
                self.frame_listbox.see(idx)
                self._update_inspector()

                # Pivot edit
                if self.active_mode == "pivot":
                    frame.pivot_x = (event.x - fx) / float(fw)
                    frame.pivot_y = (event.y - fy) / float(fh)
                    self._update_inspector()

                self.redraw()
                return

    def _on_canvas_drag(self, event) -> None:
        if self.selected_frame_idx is not None and self.active_mode == "pivot":
            frame = self.frames[self.selected_frame_idx]
            fx = self.pan_x + int(frame.x * self.zoom)
            fy = self.pan_y + int(frame.y * self.zoom)
            fw = int(frame.w * self.zoom)
            fh = int(frame.h * self.zoom)
            frame.pivot_x = max(0.0, min(1.0, (event.x - fx) / float(fw)))
            frame.pivot_y = max(0.0, min(1.0, (event.y - fy) / float(fh)))
            self._update_inspector()
            self.redraw()

    def _on_frame_selected(self, event) -> None:
        sel = self.frame_listbox.curselection()
        if sel:
            self.selected_frame_idx = sel[0]
            self._update_inspector()
            self.redraw()

    def _update_inspector(self) -> None:
        if self.selected_frame_idx is None or self.selected_frame_idx >= len(self.frames):
            return
        frame = self.frames[self.selected_frame_idx]
        self.prop_name_var.set(frame.name)
        self.prop_rect_var.set(f"X: {frame.x}, Y: {frame.y}, W: {frame.w}, H: {frame.h}")
        self.prop_pivot_var.set(f"Pivot: ({frame.pivot_x:.2f}, {frame.pivot_y:.2f})")
        self.prop_hitbox_var.set(f"Hitbox: {frame.hitbox_x}, {frame.hitbox_y}, {frame.hitbox_w}, {frame.hitbox_h}")
        self._update_preview_canvas()

    def _open_grid_slice_dialog(self) -> None:
        self.slice_grid()

    def slice_grid(self) -> None:
        if not self.original_image:
            return
        gw = self.grid_w_var.get()
        gh = self.grid_h_var.get()
        if gw <= 0 or gh <= 0:
            return

        w, h = self.original_image.size
        cols = w // gw
        rows = h // gh

        self.frames.clear()
        self.frame_listbox.delete(0, tk.END)

        count = 0
        for r in range(rows):
            for c in range(cols):
                count += 1
                fname = f"frame_{count:03d}"
                f = SpriteFrame(fname, c * gw, r * gh, gw, gh)
                self.frames.append(f)
                self.frame_listbox.insert(tk.END, fname)

        self.status_bar.config(text=f"Izgara dilimleme tamamlandı: {count} dilim ({cols}x{rows}).")
        if self.frames:
            self.selected_frame_idx = 0
            self.frame_listbox.selection_set(0)
            self._update_inspector()
        self.redraw()

    def auto_slice_alpha(self) -> None:
        """Extracts non-transparent connected sprite islands automatically."""
        if not self.original_image:
            return

        w, h = self.original_image.size
        alpha = self.original_image.split()[-1]
        alpha_data = alpha.load()

        visited = [[False for _ in range(w)] for _ in range(h)]
        self.frames.clear()
        self.frame_listbox.delete(0, tk.END)

        count = 0
        for y in range(h):
            for x in range(w):
                if alpha_data[x, y] > 10 and not visited[y][x]:
                    # Flood fill to find bounding box
                    min_x, max_x = x, x
                    min_y, max_y = y, y
                    queue = [(x, y)]
                    visited[y][x] = True

                    while queue:
                        cx, cy = queue.pop(0)
                        min_x = min(min_x, cx)
                        max_x = max(max_x, cx)
                        min_y = min(min_y, cy)
                        max_y = max(max_y, cy)

                        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and alpha_data[nx, ny] > 10:
                                visited[ny][nx] = True
                                queue.append((nx, ny))

                    fw = max_x - min_x + 1
                    fh = max_y - min_y + 1
                    if fw >= 4 and fh >= 4:
                        count += 1
                        fname = f"sprite_{count:03d}"
                        frame = SpriteFrame(fname, min_x, min_y, fw, fh)
                        self.frames.append(frame)
                        self.frame_listbox.insert(tk.END, fname)

        self.status_bar.config(text=f"Otomatik Alpha dilimleme tamamlandı: {count} nesne bulundu.")
        if self.frames:
            self.selected_frame_idx = 0
            self.frame_listbox.selection_set(0)
            self._update_inspector()
        self.redraw()

    def generate_atlas(self) -> None:
        if not self.frames or not self.original_image:
            messagebox.showwarning("Uyarı", "Paketlenecek dilim bulunamadı.")
            return

        atlas = TextureAtlas(max_width=2048, max_height=2048, padding=2)
        # Import pygame surfaces for compilation
        import pygame
        for f in self.frames:
            cropped = self.original_image.crop((f.x, f.y, f.x + f.w, f.y + f.h))
            pg_surf = pygame.image.fromstring(cropped.tobytes(), cropped.size, cropped.mode)
            atlas.add_texture(f.name, pg_surf)

        atlas_surf = atlas.compile()
        save_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Atlas", "*.png")])
        if save_path:
            pygame.image.save(atlas_surf, save_path)
            json_path = os.path.splitext(save_path)[0] + ".json"
            meta = {name: reg.to_dict() for name, reg in atlas.regions.items()}
            with open(json_path, "w", encoding="utf-8") as jf:
                json.dump(meta, jf, indent=2)
            messagebox.showinfo("Başarılı", f"Atlas ve JSON başarıyla kaydedildi:\n{save_path}")

    def export_metadata(self) -> None:
        if not self.frames:
            return
        save_p = filedialog.asksaveasfilename(defaultextension=".ss", filetypes=[("SuraScript", "*.ss"), ("JSON", "*.json")])
        if not save_p:
            return

        if save_p.endswith(".json"):
            data = [{
                "name": f.name, "x": f.x, "y": f.y, "w": f.w, "h": f.h,
                "pivot": [f.pivot_x, f.pivot_y],
                "hitbox": [f.hitbox_x, f.hitbox_y, f.hitbox_w, f.hitbox_h]
            } for f in self.frames]
            with open(save_p, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        else:
            lines = ["// SURASCRIPT SPRITE SHEET & HITBOX EXPORT", f"// Kaynak: {os.path.basename(self.image_path or '')}\n"]
            for f in self.frames:
                lines.append(f".assets.register.sprite/{f.name}/[{self.image_path}]")
                lines.append(f".physics.hitbox.box/{f.name}/{f.hitbox_w}/{f.hitbox_h}")
            with open(save_p, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
        messagebox.showinfo("Dışa Aktarım", f"Veriler başarıyla kaydedildi:\n{save_p}")

    def _update_preview_canvas(self) -> None:
        self.anim_canvas.delete("all")
        if self.selected_frame_idx is None or not self.original_image:
            return
        f = self.frames[self.selected_frame_idx]
        cropped = self.original_image.crop((f.x, f.y, f.x + f.w, f.y + f.h))
        # Scale to fit 120x120
        ratio = min(120 / max(1, f.w), 120 / max(1, f.h))
        pw = max(1, int(f.w * ratio))
        ph = max(1, int(f.h * ratio))
        resized = cropped.resize((pw, ph), Image.NEAREST)
        self.preview_tk = ImageTk.PhotoImage(resized)
        self.anim_canvas.create_image(64, 64, anchor=tk.CENTER, image=self.preview_tk)

    def start_anim(self) -> None:
        self.anim_playing = True
        self._anim_tick()

    def stop_anim(self) -> None:
        self.anim_playing = False
        if self.anim_job:
            self.root.after_cancel(self.anim_job)
            self.anim_job = None

    def _anim_tick(self) -> None:
        if not self.anim_playing or not self.frames:
            return
        self.anim_frame_idx = (self.anim_frame_idx + 1) % len(self.frames)
        self.selected_frame_idx = self.anim_frame_idx
        self._update_preview_canvas()
        delay = max(16, int(1000 / max(1, self.anim_fps)))
        self.anim_job = self.root.after(delay, self._anim_tick)


def launch_sprite_studio(image_path: Optional[str] = None):
    app = SpriteStudioGUI(initial_image_path=image_path)
    if app.is_standalone:
        app.root.mainloop()


if __name__ == "__main__":
    img_arg = sys.argv[1] if len(sys.argv) > 1 else None
    launch_sprite_studio(img_arg)
