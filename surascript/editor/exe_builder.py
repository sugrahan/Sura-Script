"""
SuraScript Standalone Windows EXE Builder & Packager.
Compiles SuraScript games into standalone .exe files using PyInstaller.
Allows customizing Game Name, Icon (.ico/.png/auto-generated), Description,
Version, Developer, and Copyright.
"""

import os
import sys
import json
import subprocess
import threading
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional, Dict

from PIL import Image, ImageDraw
from surascript.engine.security import ProjectSecurity
from surascript.engine.sart import SartCompiler
from surascript.engine.sura_logger import sura_logger
from surascript.platform_linux import open_path_cross_platform
from surascript.editor.assets_loader import apply_window_icon, get_logo_ico_path


def generate_default_game_icon(output_path: str):
    """Generates a retro 8-bit game cartridge / sword icon if none provided."""
    img = Image.new("RGBA", (256, 256), color=(0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Cartridge/shield body
    draw.rounded_rectangle([28, 28, 228, 228], radius=32, fill="#1e1e2e", outline="#00e5ff", width=12)

    # Pixel Sword in center
    # Blade
    draw.line([(128, 60), (128, 170)], fill="#ffffff", width=16)
    draw.polygon([(128, 44), (118, 64), (138, 64)], fill="#ffff55")
    # Crossguard
    draw.rectangle([96, 160, 160, 176], fill="#ffb86c", outline="#ff9900", width=3)
    # Hilt & Pommel
    draw.rectangle([120, 176, 136, 204], fill="#6272a4")
    draw.ellipse([116, 200, 140, 224], fill="#ff5555")

    # Save as multi-resolution ICO
    img.save(output_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])


def convert_image_to_ico(image_path: str, output_ico_path: str):
    """Converts any image (PNG, JPG, BMP) to a high-quality Windows ICO."""
    img = Image.open(image_path).convert("RGBA")
    img.save(output_ico_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])


def generate_version_file(output_path: str, version: str, company: str, desc: str, copyright_text: str, filename: str, product_name: str):
    """Generates a Windows VSVersionInfo file for PyInstaller to embed EXE metadata."""
    parts = [int(p) if p.isdigit() else 0 for p in version.split('.')[:4]]
    while len(parts) < 4:
        parts.append(0)
    v_tuple = tuple(parts)
    content = f'''# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={v_tuple},
    prodvers={v_tuple},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
      StringTable(
        '040904B0',
        [StringStruct('CompanyName', '{company}'),
        StringStruct('FileDescription', '{desc}'),
        StringStruct('FileVersion', '{version}'),
        StringStruct('InternalName', '{filename}'),
        StringStruct('LegalCopyright', '{copyright_text}'),
        StringStruct('OriginalFilename', '{filename}'),
        StringStruct('ProductName', '{product_name}'),
        StringStruct('ProductVersion', '{version}')])
      ]), 
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)'''
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)


class SuraScriptExeBuilder:
    """GUI and Engine for compiling SuraScript projects to standalone Windows .exe."""

    def __init__(self, root: tk.Tk, prefill_script_path: Optional[str] = None, prefill_name: Optional[str] = None):
        self.root = root
        apply_window_icon(self.root)
        self.root.title("SuraScript EXE Dönüştürücü & Paketleme Stüdyosu")
        self.root.geometry("820x680")
        self.root.minsize(700, 550)

        # Form Variables
        self.var_game_name = tk.StringVar(value=prefill_name or "SuraScriptGame")
        self.var_script_path = tk.StringVar(value=prefill_script_path or "")
        self.var_output_dir = tk.StringVar(value=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "dist")))
        self.var_icon_path = tk.StringVar(value=get_logo_ico_path() or "")
        self.var_description = tk.StringVar(value="SuraScript 2D Metin Tabanlı Oyun")
        self.var_version = tk.StringVar(value="1.0.0.0")
        self.var_company = tk.StringVar(value="SuraScript Studio")
        self.var_copyright = tk.StringVar(value="Telif Hakkı © 2026")
        self.var_passcode = tk.StringVar(value="")
        self.var_drm_mode = tk.StringVar(value="public")

        self.last_built_exe: Optional[str] = None

        self._init_theme()
        self._create_widgets()

    def _init_theme(self):
        from surascript.editor.apple_theme import get_tahoe_palette, configure_apple_ttk_styles
        pal = get_tahoe_palette()
        self.pal = pal
        configure_apple_ttk_styles(self.root)
        self.bg_main = pal["bg_primary"]
        self.bg_panel = pal["bg_sidebar"]
        self.bg_input = pal["bg_input"]
        self.fg_text = pal["text_primary"]
        self.accent_blue = pal["accent_secondary"]
        self.accent_green = pal["success_fg"]
        self.root.configure(bg=self.bg_main)

    def _create_widgets(self):
        p = self.pal
        # Header Banner
        header = tk.Frame(self.root, bg=p["bg_topbar"], height=50, highlightthickness=1, highlightbackground=p["border"])
        header.pack(side=tk.TOP, fill=tk.X)

        tk.Label(
            header, text="📦 Windows EXE Paketleme & Dağıtım Motoru",
            bg=p["bg_topbar"], fg=self.fg_text, font=("Segoe UI", 12, "bold")
        ).pack(side=tk.LEFT, padx=16, pady=12)

        # Main Form
        main_frame = tk.Frame(self.root, bg=self.bg_main)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=12)

        # 1. Script Selection
        f_script = tk.Frame(main_frame, bg=self.bg_main)
        f_script.pack(fill=tk.X, pady=4)
        tk.Label(f_script, text="Oyun Script Dosyası (.ss):", width=22, anchor="w", bg=self.bg_main, fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        tk.Entry(f_script, textvariable=self.var_script_path, font=("Consolas", 10), bg=self.bg_input, fg=self.fg_text, insertbackground=self.fg_text).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        tk.Button(f_script, text="Seç...", bg=p["glass_surface"], fg=self.fg_text, relief=tk.FLAT, padx=8, command=self._browse_script).pack(side=tk.LEFT)

        # 2. Game Name
        f_name = tk.Frame(main_frame, bg=self.bg_main)
        f_name.pack(fill=tk.X, pady=4)
        tk.Label(f_name, text="Oyun / EXE Adı:", width=22, anchor="w", bg=self.bg_main, fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        tk.Entry(f_name, textvariable=self.var_game_name, font=("Consolas", 10), bg=self.bg_input, fg=self.fg_text, insertbackground=self.fg_text).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)

        # 3. Logo / Icon Selection
        f_icon = tk.Frame(main_frame, bg=self.bg_main)
        f_icon.pack(fill=tk.X, pady=4)
        tk.Label(f_icon, text="Özel Logo / İkon (.ico/.png):", width=22, anchor="w", bg=self.bg_main, fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        tk.Entry(f_icon, textvariable=self.var_icon_path, font=("Consolas", 10), bg=self.bg_input, fg=self.fg_text, insertbackground=self.fg_text).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        tk.Button(f_icon, text="Seç...", bg=p["glass_surface"], fg=self.fg_text, relief=tk.FLAT, padx=8, command=self._browse_icon).pack(side=tk.LEFT)

        # 4. Output Directory
        f_out = tk.Frame(main_frame, bg=self.bg_main)
        f_out.pack(fill=tk.X, pady=4)
        tk.Label(f_out, text="Çıktı Klasörü:", width=22, anchor="w", bg=self.bg_main, fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        tk.Entry(f_out, textvariable=self.var_output_dir, font=("Consolas", 10), bg=self.bg_input, fg=self.fg_text, insertbackground=self.fg_text).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        tk.Button(f_out, text="Değiştir...", bg=p["glass_surface"], fg=self.fg_text, relief=tk.FLAT, padx=8, command=self._browse_output_dir).pack(side=tk.LEFT)

        # 5. Metadata (Description, Version, Developer, Copyright)
        meta_box = tk.LabelFrame(main_frame, text=" Windows Dosya Bilgileri (Açıklama & Sürüm) ", bg=p["glass_surface"], fg=self.accent_blue, font=("Segoe UI", 9, "bold"), padx=10, pady=8)
        meta_box.pack(fill=tk.X, pady=8)

        # Description
        f_desc = tk.Frame(meta_box, bg=p["glass_surface"])
        f_desc.pack(fill=tk.X, pady=2)
        tk.Label(f_desc, text="Oyun Açıklaması:", width=18, anchor="w", bg=p["glass_surface"], fg=self.fg_text).pack(side=tk.LEFT)
        tk.Entry(f_desc, textvariable=self.var_description, font=("Segoe UI", 9), bg=self.bg_input, fg=self.fg_text).pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Version & Company row
        f_row2 = tk.Frame(meta_box, bg=p["glass_surface"])
        f_row2.pack(fill=tk.X, pady=4)
        tk.Label(f_row2, text="Sürüm (Version):", width=18, anchor="w", bg=p["glass_surface"], fg=self.fg_text).pack(side=tk.LEFT)
        tk.Entry(f_row2, textvariable=self.var_version, width=12, font=("Segoe UI", 9), bg=self.bg_input, fg=self.fg_text).pack(side=tk.LEFT, padx=(0, 16))

        tk.Label(f_row2, text="Yapımcı / Şirket:", bg=p["glass_surface"], fg=self.fg_text).pack(side=tk.LEFT, padx=(8, 4))
        tk.Entry(f_row2, textvariable=self.var_company, font=("Segoe UI", 9), bg=self.bg_input, fg=self.fg_text).pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Copyright
        f_copy = tk.Frame(meta_box, bg=p["glass_surface"])
        f_copy.pack(fill=tk.X, pady=2)
        tk.Label(f_copy, text="Telif Hakkı:", width=18, anchor="w", bg=p["glass_surface"], fg=self.fg_text).pack(side=tk.LEFT)
        tk.Entry(f_copy, textvariable=self.var_copyright, font=("Segoe UI", 9), bg=self.bg_input, fg=self.fg_text).pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 6. Anti-Theft & Passcode DRM Protection
        drm_box = tk.LabelFrame(main_frame, text=" 🛡️ Proje Çalınma Koruması & DRM (Anti-Theft) ", bg=p["glass_surface"], fg=p["warning"], font=("Segoe UI", 9, "bold"), padx=10, pady=8)
        drm_box.pack(fill=tk.X, pady=8)

        f_mode = tk.Frame(drm_box, bg=p["glass_surface"])
        f_mode.pack(fill=tk.X, pady=2)
        tk.Label(f_mode, text="Dağıtım / Koruma Modu:", width=22, anchor="w", bg=p["glass_surface"], fg=self.fg_text, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        tk.Radiobutton(f_mode, text="🛡️ Kamusal Yayın (Oyuncuya şifre sorma, kodları mühürle)", variable=self.var_drm_mode, value="public", bg=p["glass_surface"], fg=self.accent_green, selectcolor=self.bg_input, activebackground=p["glass_surface"]).pack(side=tk.LEFT, padx=4)
        tk.Radiobutton(f_mode, text="🔒 Kapalı Test (Başlangıçta Passcode sor)", variable=self.var_drm_mode, value="private", bg=p["glass_surface"], fg=p["error"], selectcolor=self.bg_input, activebackground=p["glass_surface"]).pack(side=tk.LEFT, padx=8)

        f_pass = tk.Frame(drm_box, bg=p["glass_surface"])
        f_pass.pack(fill=tk.X, pady=4)
        tk.Label(f_pass, text="Geliştirici Passcode:", width=22, anchor="w", bg=p["glass_surface"], fg=self.fg_text).pack(side=tk.LEFT)
        tk.Entry(f_pass, textvariable=self.var_passcode, font=("Consolas", 10), bg=self.bg_input, fg=self.fg_text, insertbackground=self.fg_text, show="*").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        tk.Label(drm_box, text="* Kaynak kodlar (game.ss) EXE içine DRM V2 ile şifreli mühürlenir. Decompiler veya ayıklayıcı kullananlar kodlarınızı çalamaz.", bg=p["glass_surface"], fg=p["text_secondary"], font=("Segoe UI", 8, "italic"), anchor="w").pack(fill=tk.X, pady=(2, 0))

        # Action Buttons Area
        btn_area = tk.Frame(main_frame, bg=self.bg_main)
        btn_area.pack(fill=tk.X, pady=8)

        self.btn_build = tk.Button(
            btn_area, text="🚀 Gerçek EXE Olarak Derle", bg=self.accent_blue, fg="white",
            font=("Segoe UI", 11, "bold"), relief=tk.FLAT, padx=16, pady=6,
            activebackground=p["accent_primary"], activeforeground="white", command=self.start_build
        )
        self.btn_build.pack(side=tk.LEFT, padx=4)

        self.btn_open_folder = tk.Button(
            btn_area, text="📂 Çıktı Klasörünü Aç", bg=p["glass_surface"], fg=self.fg_text,
            font=("Segoe UI", 9), relief=tk.FLAT, padx=10, pady=6,
            state=tk.DISABLED, command=self.open_output_folder
        )
        self.btn_open_folder.pack(side=tk.LEFT, padx=4)

        self.btn_play_exe = tk.Button(
            btn_area, text="▶ Üretilen Oyunu Oyna", bg="#28a745", fg="white",
            font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=6,
            state=tk.DISABLED, command=self.play_built_exe
        )
        self.btn_play_exe.pack(side=tk.LEFT, padx=4)

        # Build Console Output
        tk.Label(main_frame, text="Derleme Günlüğü & Terminal Çıktısı:", bg=self.bg_main, fg="#888888", font=("Segoe UI", 8, "bold"), anchor="w").pack(fill=tk.X, pady=(6, 2))
        self.console = tk.Text(main_frame, height=10, bg="#141414", fg="#4ec9b0", font=("Consolas", 9), bd=1, relief=tk.SOLID, state=tk.DISABLED)
        self.console.pack(fill=tk.BOTH, expand=True)

    def _browse_script(self):
        path = filedialog.askopenfilename(filetypes=[("SuraScript Dosyaları", "*.ss"), ("Tüm Dosyalar", "*.*")])
        if path:
            self.var_script_path.set(path)
            # Auto populate game name if empty or default
            name = os.path.splitext(os.path.basename(path))[0]
            if name.lower() not in ("main", "game"):
                self.var_game_name.set(name.capitalize())

    def _browse_icon(self):
        path = filedialog.askopenfilename(filetypes=[("İkon ve Görseller", "*.ico;*.png;*.jpg;*.jpeg;*.bmp;*.webp"), ("Tüm Dosyalar", "*.*")])
        if path:
            self.var_icon_path.set(path)

    def _browse_output_dir(self):
        path = filedialog.askdirectory()
        if path:
            self.var_output_dir.set(path)

    def log(self, text: str):
        self.console.config(state=tk.NORMAL)
        self.console.insert(tk.END, text + "\n")
        self.console.see(tk.END)
        self.console.config(state=tk.DISABLED)

    def start_build(self):
        script_path = self.var_script_path.get().strip()
        if not script_path or not os.path.exists(script_path):
            messagebox.showerror("Hata", "Lütfen geçerli bir .ss oyun script dosyası veya proje klasörü seçin.")
            return

        game_name = "".join(c for c in self.var_game_name.get().strip() if c.isalnum() or c in ("_", "-"))
        if not game_name:
            game_name = "SuraScriptGame"
            self.var_game_name.set(game_name)

        output_dir = os.path.abspath(self.var_output_dir.get().strip() or "dist")
        os.makedirs(output_dir, exist_ok=True)

        self.btn_build.config(state=tk.DISABLED, text="⏳ Derleniyor...")
        self.btn_open_folder.config(state=tk.DISABLED)
        self.btn_play_exe.config(state=tk.DISABLED)

        # Clear console
        self.console.config(state=tk.NORMAL)
        self.console.delete("1.0", tk.END)
        self.console.config(state=tk.DISABLED)

        threading.Thread(target=self._build_worker, args=(script_path, game_name, output_dir), daemon=True).start()

    def _build_worker(self, script_path: str, game_name: str, output_dir: str):
        try:
            self.log("=" * 54)
            self.log("[SURASCRIPT STANDALONE EXE DERLEME BASLADI]")
            self.log("=" * 54)
            self.log(f"Oyun Adi: {game_name}")
            self.log(f"Hedef: {script_path}")

            # Project root resolution
            proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            output_dir = os.path.abspath(output_dir)

            # Auto-resolve if a directory was passed
            source_dir = script_path
            if os.path.isdir(script_path):
                source_dir = script_path
                main_candidate = os.path.join(script_path, "main.ss")
                p_json = os.path.join(script_path, "project.json")
                if os.path.exists(p_json):
                    try:
                        with open(p_json, "r", encoding="utf-8") as jf:
                            pdata = json.load(jf)
                            ms = pdata.get("main_script")
                            if ms and os.path.exists(os.path.join(script_path, ms)):
                                main_candidate = os.path.join(script_path, ms)
                    except Exception:
                        pass
                if not os.path.exists(main_candidate):
                    for f in os.listdir(script_path):
                        if f.endswith(".ss"):
                            main_candidate = os.path.join(script_path, f)
                            break
                script_path = main_candidate
            else:
                source_dir = os.path.dirname(os.path.abspath(script_path))

            if not os.path.exists(script_path):
                raise FileNotFoundError(f"Çalıştırılabilir SuraScript (.ss) dosyası bulunamadı: {script_path}")

            self.log(f"Ana Script: {script_path}")

            # 1. Prepare Staging / Temp Build Directory
            build_temp_dir = os.path.abspath(os.path.join(output_dir, f"_build_temp_{game_name}"))
            if os.path.exists(build_temp_dir):
                shutil.rmtree(build_temp_dir, ignore_errors=True)
            os.makedirs(build_temp_dir, exist_ok=True)

            # 1. Anti-Theft Script Vault Sealing
            # Encrypt source script into an authenticated DRM V2 vault blob so plaintext .ss is NEVER exposed in the EXE
            passcode_val = self.var_passcode.get().strip()
            drm_mode = self.var_drm_mode.get()
            passcode_hash = ProjectSecurity.hash_passcode(passcode_val) if passcode_val else ""

            from surascript.engine.file_registry import (
                find_project_root,
                read_sura_script_text,
                verify_project_ecosystem_integrity,
            )
            proj_dir_gate = find_project_root(script_path)
            if proj_dir_gate:
                verify_project_ecosystem_integrity(proj_dir_gate, raise_on_error=True, passcode=passcode_val)

            script_code = read_sura_script_text(script_path, passcode=passcode_val, game_name=game_name)

            sealed_vault_bytes = ProjectSecurity.seal_script(script_code, game_name, passcode_val)
            vault_file_path = os.path.abspath(os.path.join(build_temp_dir, "game.ss.vault"))
            with open(vault_file_path, "wb") as vf:
                vf.write(sealed_vault_bytes)

            self.log("[GUVENLIK] Proje kaynak kodlari DRM V2 ile sifreli kasaya muhurlendi (game.ss.vault).")
            if drm_mode == "public":
                self.log("[GUVENLIK] Dagitim Modu: Kamusal Yayin (Oyuncuya sifre sormaz, kodlar ayiklamaya karsi calinamaz).")
            else:
                self.log("[GUVENLIK] Dagitim Modu: Kapali Test (Oyuncu baslangicta Passcode girmek zorundadir).")

            # Copy surascript package
            target_surascript = os.path.abspath(os.path.join(build_temp_dir, "surascript"))
            shutil.copytree(os.path.join(proj_root, "surascript"), target_surascript, dirs_exist_ok=True)

            # Check and bundle project assets/ folder
            has_assets = False
            target_assets = os.path.abspath(os.path.join(build_temp_dir, "assets"))
            proj_assets = os.path.join(source_dir, "assets")
            if os.path.exists(proj_assets) and os.path.isdir(proj_assets):
                shutil.copytree(proj_assets, target_assets, dirs_exist_ok=True)
                has_assets = True
                self.log(f"[OK] Proje varliklari (assets/) pakete dahil edildi: {proj_assets}")
            elif os.path.exists(os.path.join(proj_root, "assets")):
                shutil.copytree(os.path.join(proj_root, "assets"), target_assets, dirs_exist_ok=True)
                has_assets = True
                self.log(f"[OK] Genel varliklar (assets/) pakete dahil edildi.")

            # Compile all project .sart behavior trees into runtime bundle
            sart_compiled = SartCompiler.compile_project_sart_files(source_dir, os.path.join(target_assets, "sart_runtime"))
            if sart_compiled:
                has_assets = True
                self.log(f"[SART] {len(sart_compiled)} çalışma zamanı SART paketi derlendi ve gömüldü.")
                sura_logger.info("BUILD", f"EXE için {len(sart_compiled)} SART dosyası derlendi", {"game": game_name})

            # 2. Icon Handling
            icon_input = self.var_icon_path.get().strip()
            final_ico_path = os.path.abspath(os.path.join(build_temp_dir, "game_icon.ico"))

            if icon_input and os.path.exists(icon_input):
                if icon_input.lower().endswith(".ico"):
                    shutil.copy2(icon_input, final_ico_path)
                    self.log(f"[OK] Ozel ICO ikonu kullanildi: {os.path.basename(icon_input)}")
                else:
                    self.log(f"Donusturuluyor: {os.path.basename(icon_input)} -> Windows ICO...")
                    convert_image_to_ico(icon_input, final_ico_path)
                    self.log(f"[OK] Yuksek kaliteli coklu cozunurluklu ICO uretildi.")
            else:
                self.log("Ikon secilmedi; dahili 8-bit retro oyun ikonu otomatik uretiliyor...")
                generate_default_game_icon(final_ico_path)
                self.log(f"[OK] Dahili retro ikon olusturuldu.")

            # 3. Windows Version & Metadata Information
            version_path = os.path.abspath(os.path.join(build_temp_dir, "version_info.txt"))
            desc_val = self.var_description.get().strip() or f"{game_name} Oyunu"
            ver_val = self.var_version.get().strip() or "1.0.0.0"
            comp_val = self.var_company.get().strip() or "SuraScript Studio"
            copy_val = self.var_copyright.get().strip() or "Telif Hakki 2026"
            generate_version_file(
                version_path,
                version=ver_val,
                company=comp_val,
                desc=desc_val,
                copyright_text=copy_val,
                filename=f"{game_name}.exe",
                product_name=game_name
            )
            self.log(f"[OK] Windows meta veri dosyasi hazirlandi (Surum: {ver_val}, Gelistirici: {comp_val})")

            # 4. Create Standalone Anti-Theft Bootstrap Launcher script
            launcher_path = os.path.abspath(os.path.join(build_temp_dir, "bootstrap_launcher.py"))
            escaped_game_name = json.dumps(game_name)
            escaped_passcode_hash = json.dumps(passcode_hash)
            escaped_drm_mode = json.dumps(drm_mode)
            vault_release_key = ProjectSecurity.derive_vault_key(game_name, passcode_val)
            escaped_vault_key = json.dumps(vault_release_key)

            with open(launcher_path, "w", encoding="utf-8") as f:
                f.write(f'''# Standalone SuraScript Anti-Theft Protected Bootstrap
import sys
import os

# Set terminal title
if os.name == 'nt':
    import ctypes
    ctypes.windll.kernel32.SetConsoleTitleW({escaped_game_name})

# Resolve bundled asset path
if getattr(sys, 'frozen', False):
    base_dir = sys._MEIPASS
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, base_dir)
os.chdir(base_dir)

from surascript.engine.security import ProjectSecurity
from surascript.engine.runner import SuraScriptRunner

GAME_NAME = {escaped_game_name}
PASSCODE_HASH = {escaped_passcode_hash}
DRM_MODE = {escaped_drm_mode}
SEALED_VAULT_KEY = {escaped_vault_key}

def resolve_and_decrypt_script():
    vault_path = os.path.join(base_dir, "game.ss.vault")
    plain_path = os.path.join(base_dir, "game.ss")

    if os.path.exists(vault_path):
        with open(vault_path, "rb") as vf:
            vault_bytes = vf.read()

        if DRM_MODE == "private":
            print("=" * 56)
            print("🔒 BU OYUN GELİSTİRİCİ PASSCODE İLE KORUNMAKTADIR")
            print("=" * 56)
            import getpass
            for attempt in range(3):
                try:
                    entered = getpass.getpass("Lütfen Oyun Sifresini (Passcode) Girin: ")
                except Exception:
                    entered = input("Lütfen Oyun Sifresini (Passcode) Girin: ")
                if ProjectSecurity.verify_passcode(entered, PASSCODE_HASH):
                    print("✅ Parola doğrulandı! Oyun RAM bellekte baslatiliyor...\\n")
                    return ProjectSecurity.unseal_script(vault_bytes, GAME_NAME, entered)
                else:
                    print("❌ Hatalı şifre! Kalan deneme:", 2 - attempt)
            print("⛔ Cok sayida hatali deneme. Erisim engellendi.")
            input("\\nCıkmak için Enter'a basın...")
            sys.exit(1)
        else:
            # Public Release: Decrypt directly into RAM using sealed key
            # Plain text .ss is NEVER written to disk!
            try:
                decrypted_bytes = ProjectSecurity.decrypt_data(vault_bytes, SEALED_VAULT_KEY)
                return decrypted_bytes.decode("utf-8", errors="replace")
            except Exception as e:
                print(f"Hata: DRM Kasa verisi cozumlenemedi: {{e}}", file=sys.stderr)
                sys.exit(1)

    elif os.path.exists(plain_path):
        with open(plain_path, "r", encoding="utf-8", errors="replace") as pf:
            return pf.read()
    else:
        print("Hata: Oyun kaynak dosyasi bulunamadi!", file=sys.stderr)
        sys.exit(1)

def run():
    # Load and execute directly in-memory from RAM (Zero disk write)
    script_code = resolve_and_decrypt_script()
    runner = SuraScriptRunner()
    runner.execute_script(script_code)
    if runner.context.get("suragl"):
        pass
    elif runner.context.get("world_grid"):
        runner.run_game_loop(target_fps=60)
    else:
        input("\\n[Oyun bitti. Cıkmak için Enter tusuna basiniz...]")

if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        print(f"Hata: {{e}}", file=sys.stderr)
        input("\\nCıkmak için Enter tusuna basiniz...")
''')

            # 5. Build PyInstaller Command
            sep = os.pathsep
            python_exe = sys.executable
            pyinstaller_args = [
                python_exe, "-m", "PyInstaller",
                "--noconfirm",
                "--onefile",
                "--console",
                f"--name={game_name}",
                f"--icon={final_ico_path}",
                f"--version-file={version_path}",
                f"--paths={proj_root}",
                f"--add-data={vault_file_path}{sep}.",
                f"--add-data={target_surascript}{sep}surascript",
            ]
            if has_assets:
                pyinstaller_args.append(f"--add-data={target_assets}{sep}assets")
            pyinstaller_args.extend([
                f"--distpath={output_dir}",
                f"--workpath={os.path.join(build_temp_dir, 'work')}",
                f"--specpath={build_temp_dir}",
                launcher_path
            ])

            self.log("PyInstaller derleme motoru calistiriliyor...")
            env = dict(os.environ)
            env["PYTHONPATH"] = proj_root + (os.pathsep + env["PYTHONPATH"] if "PYTHONPATH" in env else "")
            process = subprocess.Popen(
                pyinstaller_args,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=build_temp_dir,
                env=env
            )

            for line in process.stdout:
                line_str = line.strip()
                if line_str:
                    self.log(f"> {line_str}")

            process.wait()

            if process.returncode == 0:
                final_exe = os.path.join(output_dir, f"{game_name}.exe")
                self.last_built_exe = final_exe
                self.log("\n" + "=" * 54)
                self.log("*** TEBRIKLER! EXE DOSYANIZ BASARIYLA OLUSTURULDU! ***")
                self.log(f"Konum: {final_exe}")
                self.log(f"Boyut: {os.path.getsize(final_exe) / (1024*1024):.2f} MB")
                self.log("=" * 54)

                self.root.after(0, lambda: self._on_build_success(final_exe))
            else:
                self.log(f"\n[-] Derleme basarisiz oldu (Hata kodu: {process.returncode})")
                self.root.after(0, lambda: self._on_build_failed())

        except Exception as e:
            self.log(f"\n[-] Beklenmeyen Hata: {e}")
            self.root.after(0, lambda: self._on_build_failed())

    def _on_build_success(self, exe_path: str):
        self.btn_build.config(state=tk.NORMAL, text="🚀 Gerçek EXE Olarak Derle")
        self.btn_open_folder.config(state=tk.NORMAL)
        self.btn_play_exe.config(state=tk.NORMAL)
        messagebox.showinfo(
            "Derleme Tamamlandı!",
            f"Oyununuz bağımsız bir Windows .exe dosyasına dönüştürüldü!\n\n"
            f"Dosya: {os.path.basename(exe_path)}\n"
            f"Klasör: {os.path.dirname(exe_path)}\n\n"
            f"Artık Python yüklü olmayan herhangi bir bilgisayarda doğrudan oynatabilirsiniz!"
        )

    def _on_build_failed(self):
        self.btn_build.config(state=tk.NORMAL, text="🚀 Gerçek EXE Olarak Derle")
        messagebox.showerror("Derleme Hatası", "EXE oluşturulurken bir hata oluştu. Lütfen konsol günlüğünü inceleyin.")

    def open_output_folder(self):
        out_dir = self.var_output_dir.get().strip()
        if os.path.exists(out_dir):
            open_path_cross_platform(out_dir)

    def play_built_exe(self):
        if self.last_built_exe and os.path.exists(self.last_built_exe):
            open_path_cross_platform(self.last_built_exe)


def launch_exe_builder(script_path: Optional[str] = None, name: Optional[str] = None):
    root = tk.Tk()
    app = SuraScriptExeBuilder(root, prefill_script_path=script_path, prefill_name=name)
    root.mainloop()


if __name__ == "__main__":
    launch_exe_builder()
