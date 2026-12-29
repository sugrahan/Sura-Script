# -*- coding: utf-8 -*-
"""
Sura Security Center (SSC-UI) — Centralized Security Management Dashboard
==========================================================================

Apple macOS-inspired (`Sura Frost` Light / `Tahoe Dark`) unified security dashboard
reflecting REAL backend capabilities and states across all 11 required sections:
  1. Security Overview
  2. Sura Vault
  3. Encryption Settings
  4. Hardware Security
  5. AI Access Control
  6. Plugin Permissions
  7. Runtime Protection
  8. Trusted Publishers
  9. Security Event Logs
 10. Backup and Recovery
 11. Security Diagnostics (Sura Security Lab)

Never displays simulated protection as real hardware-backed protection.
"""

from __future__ import annotations

import json
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any, Callable, Dict, List, Optional

from surascript.editor.apple_theme import (
    SURA_FROST,
    TAHOE_DARK,
    SuraStatusBar,
    TahoeTrafficLights,
    apple_font,
    configure_apple_ttk_styles,
    get_tahoe_palette,
    make_apple_button,
    make_tahoe_card,
)
from surascript.editor.assets_loader import apply_window_icon, get_logo_photo_image
from surascript.security_shield.ai_gate import ALLOWED_AI_PROVIDERS_EGRESS, SuraAIGate
from surascript.security_shield.core import SecurityPolicyError, get_security_core
from surascript.security_shield.file_guard import SuraFileGuard, inspect_native_file_container
from surascript.security_shield.hardware_bridge import SuraHardwareSecurityBridge
from surascript.security_shield.runtime_guard import SuraRuntimeGuard, VALID_PLUGIN_PERMISSIONS
from surascript.security_shield.security_lab import SuraSecurityLab
from surascript.security_shield.trust_manager import SuraTrustManager
from surascript.security_shield.vault import SuraKeystoreManager, SuraVault, check_crypto_availability


SECTIONS = [
    ("overview", "🛡  Genel Bakış (Overview)"),
    ("vault", "🔐  Sura Vault (Kasa)"),
    ("encryption", "⚙  Şifreleme Ayarları"),
    ("hardware", "💻  Donanım Güvenliği (SHSB)"),
    ("ai_access", "🤖  AI Erişim Kontrolü (SAIG)"),
    ("plugins", "🧩  Eklenti İzinleri (SRG)"),
    ("runtime", "⚡  Çalışma Zamanı Koruması"),
    ("publishers", "📜  Güvenilir Yayıncılar (STM)"),
    ("logs", "📋  Güvenlik Olay Günlükleri"),
    ("backup", "💾  Yedekleme & Kurtarma"),
    ("diagnostics", "🧪  Güvenlik Teşhisi (Lab)"),
]


class SuraSecurityCenter:
    """2.7 & 9. Sura Security Center (SSC-UI)."""

    def __init__(
        self,
        root: tk.Misc,
        project_dir: Optional[str] = None,
        dark_mode: Optional[bool] = None,
    ):
        self.root = root
        self._owns_window = isinstance(root, (tk.Tk, tk.Toplevel))
        if self._owns_window:
            try:
                apply_window_icon(root)
                root.title("Sura Shield  •  Sura Security Center (SSC-UI)")
                root.geometry("1220x760")
                root.minsize(980, 620)
            except Exception:
                pass

        self.core = get_security_core()
        self.shsb = SuraHardwareSecurityBridge()
        self.keystore = SuraKeystoreManager(hardware_bridge=self.shsb)
        self.trust = SuraTrustManager(keystore=self.keystore)
        self.runtime_guard = SuraRuntimeGuard(trust_manager=self.trust)
        self.vault = SuraVault(keystore=self.keystore, hardware_bridge=self.shsb)
        self.file_guard = SuraFileGuard(vault=self.vault)
        self.ai_gate = SuraAIGate(project_dir=project_dir)
        self.lab = SuraSecurityLab()
        self._last_lab_report: Optional[Dict[str, Any]] = None

        self.dark_mode = bool(dark_mode) if dark_mode is not None else False
        self.pal: Dict[str, str] = dict(TAHOE_DARK if self.dark_mode else SURA_FROST)
        self.active_section = "overview"
        self._nav_buttons: Dict[str, tk.Widget] = {}

        self._build_shell()
        self.select_section("overview")

    def toggle_theme(self) -> None:
        self.dark_mode = not self.dark_mode
        self.pal = dict(TAHOE_DARK if self.dark_mode else SURA_FROST)
        for child in self.root.winfo_children():
            child.destroy()
        self._build_shell()
        self.select_section(self.active_section)

    def _build_shell(self) -> None:
        p = self.pal
        try:
            configure_apple_ttk_styles(self.root, pal=p)
        except Exception:
            try:
                configure_apple_ttk_styles(self.root)
            except Exception:
                pass
        if isinstance(self.root, (tk.Tk, tk.Toplevel, tk.Frame)):
            try:
                self.root.configure(bg=p["bg_primary"])
            except Exception:
                pass

        # Top Frosted Bar
        topbar = tk.Frame(
            self.root, bg=p["bg_topbar"], height=52,
            highlightthickness=1, highlightbackground=p["border"], padx=12,
        )
        topbar.pack(side=tk.TOP, fill=tk.X)
        topbar.pack_propagate(False)

        TahoeTrafficLights(topbar, bg=p["bg_topbar"]).pack(side=tk.LEFT, padx=(0, 10))
        self._logo = get_logo_photo_image(size=(26, 26))
        if self._logo:
            tk.Label(topbar, image=self._logo, bg=p["bg_topbar"], bd=0).pack(side=tk.LEFT, padx=(0, 8))

        title_col = tk.Frame(topbar, bg=p["bg_topbar"])
        title_col.pack(side=tk.LEFT, fill=tk.Y, pady=6)
        tk.Label(
            title_col, text="Sura Security Center",
            bg=p["bg_topbar"], fg=p["text_primary"], font=apple_font(12, "bold"), anchor="w",
        ).pack(anchor="w")
        tk.Label(
            title_col, text="Sura Shield Architecture (SSA v1.0)  •  Gerçek Durum & Yetenek İzleme",
            bg=p["bg_topbar"], fg=p["text_secondary"], font=apple_font(8), anchor="w",
        ).pack(anchor="w")

        mode_txt = "☀ Açık Mod" if self.dark_mode else "🌙 Koyu Mod"
        make_apple_button(
            topbar, mode_txt, self.toggle_theme,
            accent=p["glass_surface"], fg=p["text_primary"], size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.RIGHT, padx=4, pady=9)
        make_apple_button(
            topbar, "🧪 Lab Çalıştır", self.run_security_lab_now,
            accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.RIGHT, padx=4, pady=9)

        caps = self.shsb.detect_capabilities()
        self.status_bar = SuraStatusBar(
            self.root,
            status_text=f"✓ Sura Shield Aktif ({caps.os_family.upper()})",
            runtime_info=f"Koruma: {caps.protection_tier_label}",
            branch_text="SSA 1.0",
            pal=p,
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        body = tk.Frame(self.root, bg=p["bg_primary"])
        body.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        # Left Navigation Sidebar (11 sections)
        sidebar = tk.Frame(
            body, bg=p["bg_sidebar"], width=250,
            highlightthickness=1, highlightbackground=p["border"], padx=8, pady=10,
        )
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar, text="GÜVENLİK MODÜLLERİ", bg=p["bg_sidebar"], fg=p["text_muted"],
            font=apple_font(8, "bold"), anchor="w", padx=6,
        ).pack(fill=tk.X, pady=(0, 6))

        self._nav_buttons.clear()
        for key, label in SECTIONS:
            btn = tk.Button(
                sidebar, text=label, anchor="w", relief=tk.FLAT, bd=0,
                font=apple_font(9, "bold" if key == self.active_section else "normal"),
                padx=10, pady=6, cursor="hand2",
                command=lambda k=key: self.select_section(k),
            )
            btn.pack(fill=tk.X, pady=2)
            self._nav_buttons[key] = btn

        # Right Content Area
        self.content_frame = tk.Frame(
            body, bg=p["bg_secondary"],
            highlightthickness=1, highlightbackground=p["border"], padx=16, pady=14,
        )
        self.content_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def select_section(self, key: str) -> None:
        self.active_section = key
        p = self.pal
        for k, btn in self._nav_buttons.items():
            if k == key:
                btn.configure(bg=p["active_pill"], fg=p["active_pill_fg"], font=apple_font(9, "bold"))
            else:
                btn.configure(bg=p["bg_sidebar"], fg=p["text_primary"], font=apple_font(9))

        for child in self.content_frame.winfo_children():
            child.destroy()

        dispatch = {
            "overview": self._render_overview,
            "vault": self._render_vault,
            "encryption": self._render_encryption,
            "hardware": self._render_hardware,
            "ai_access": self._render_ai_access,
            "plugins": self._render_plugins,
            "runtime": self._render_runtime,
            "publishers": self._render_publishers,
            "logs": self._render_logs,
            "backup": self._render_backup,
            "diagnostics": self._render_diagnostics,
        }
        dispatch.get(key, self._render_overview)()

    def _add_kpi_row(self, items: List[tuple]) -> None:
        p = self.pal
        row = tk.Frame(self.content_frame, bg=p["bg_secondary"])
        row.pack(fill=tk.X, pady=(0, 12))
        for title, val, col in items:
            c = make_tahoe_card(row, pal=p, padx=12, pady=8)
            c.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
            tk.Label(c, text=title, bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(8)).pack(anchor="w")
            tk.Label(c, text=str(val), bg=p["glass_surface"], fg=col, font=apple_font(11, "bold", mono=True)).pack(anchor="w", pady=(2, 0))

    # ------------------------------------------------------------------
    # Section Renderers (All connected to REAL backend telemetry)
    # ------------------------------------------------------------------

    def _render_overview(self) -> None:
        p = self.pal
        summary = self.core.get_status_summary()
        crypto = check_crypto_availability()
        caps = self.shsb.detect_capabilities()
        vaults = self.keystore.list_vaults()

        tk.Label(
            self.content_frame, text="Genel Güvenlik Durumu (Security Overview)",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(14, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 10))

        self._add_kpi_row([
            ("POLİTİKA", "Default-Deny" if summary["default_deny"] else "Permissive", p["success_fg"] if summary["default_deny"] else p["warning"]),
            ("KRİPTOGRAFİ", "AES-GCM + Argon2id" if crypto["ready"] else "EKSİK", p["success_fg"] if crypto["ready"] else p["error"]),
            ("DONANIM / OS", caps.protection_tier_label.split("(")[0].strip(), p["accent_secondary"]),
            ("KORUMALI KASA", len(vaults), p["teal"]),
        ])

        mod_card = make_tahoe_card(self.content_frame, title="Aktif Sura Shield Modülleri & Gerçek Yetenek Durumu", pal=p, padx=12, pady=10)
        mod_card.pack(fill=tk.X, pady=(0, 10))
        rows = [
            ("Sura Security Core (SSC)", f"Default-Deny={summary['default_deny']} | Fail-Closed={summary['fail_closed']} | Strict-TLS={summary['strict_tls']}"),
            ("Sura Vault (SV)", f"AES-256-GCM={crypto['aes_256_gcm']} | Argon2id={crypto['argon2id_available']} | Ed25519={crypto['ed25519']}"),
            ("Hardware Bridge (SHSB)", f"OS={caps.os_family} | Donanım Desteği={caps.hardware_backed_available} | Yöntem={caps.key_protection_method}"),
            ("Sura AI Gate (SAIG)", f"Salt-Okunur={True} | İzinli Dosyalar={len(self.ai_gate.list_allowed_files())}"),
            ("Runtime Guard (SRG)", f"Eklenti İmza Zorunlu={self.core.policy.plugin_require_signature} | DLL Bütünlük={self.core.policy.native_dll_verify_integrity}"),
        ]
        for mname, status in rows:
            r = tk.Frame(mod_card, bg=p["glass_surface"])
            r.pack(fill=tk.X, pady=3)
            tk.Label(r, text=mname, width=26, anchor="w", bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(9, "bold")).pack(side=tk.LEFT)
            tk.Label(r, text=status, anchor="w", bg=p["glass_surface"], fg=p["text_secondary"], font=apple_font(9, mono=True)).pack(side=tk.LEFT, fill=tk.X, expand=True)

        lim_card = make_tahoe_card(self.content_frame, title="Tespit Edilen Platform Sınırlamaları (Gerçek)", pal=p, padx=12, pady=10)
        lim_card.pack(fill=tk.BOTH, expand=True)
        for lim in caps.limitations or ["Ek platform sınırlaması bildirilmedi."]:
            tk.Label(lim_card, text=f"⚠ {lim}", bg=p["glass_surface"], fg=p["warning"], font=apple_font(9), anchor="w", wraplength=820, justify="left").pack(fill=tk.X, pady=2)

    def _render_vault(self) -> None:
        p = self.pal
        tk.Label(
            self.content_frame, text="Sura Vault Yönetimi (AES-256-GCM + Argon2id)",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        bar = tk.Frame(self.content_frame, bg=p["bg_secondary"])
        bar.pack(fill=tk.X, pady=(0, 10))
        make_apple_button(
            bar, "🔐 Dosyayı SURAVAULT1 Olarak Koru...", self._ui_seal_file_to_vault,
            accent=p["accent_secondary"], fg="#FFFFFF", size=9, padx=10, pady=4, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 6))
        make_apple_button(
            bar, "🔄 Vault Anahtarını Döndür (Rotate Key)...", self._ui_rotate_vault_file,
            accent=p["glass_surface"], fg=p["text_primary"], size=9, padx=10, pady=4, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 6))
        make_apple_button(
            bar, "🔍 Konteyner İncele...", self._ui_inspect_container,
            accent=p["glass_surface"], fg=p["teal"], size=9, padx=10, pady=4, pal=p,
        ).pack(side=tk.LEFT)

        card = make_tahoe_card(self.content_frame, title=f"Kayıtlı Korumalı Dosyalar ({self.keystore.store_dir})", pal=p, padx=10, pady=8)
        card.pack(fill=tk.BOTH, expand=True)
        tree = ttk.Treeview(card, columns=("key_id", "method", "updated"), show="tree headings")
        tree.heading("#0", text="Proje / Dosya")
        tree.heading("key_id", text="Key ID")
        tree.heading("method", text="Koruma")
        tree.heading("updated", text="Güncelleme")
        for v in self.keystore.list_vaults():
            tree.insert("", tk.END, text=v.get("path", "?"), values=(v.get("key_id"), v.get("protection_method"), v.get("updated_at")))
        tree.pack(fill=tk.BOTH, expand=True)

    def _ui_seal_file_to_vault(self) -> None:
        path = filedialog.askopenfilename(title="SURAVAULT1 ile Şifrelenecek Sura Dosyasını Seç", parent=self.root)
        if not path:
            return
        pwd = simpledialog.askstring("Sura Vault Parolası", "Argon2id + AES-256-GCM koruma parolası girin:", show="*", parent=self.root)
        if not pwd:
            return
        try:
            res = self.file_guard.upgrade_file_to_vault(path, new_passcode=pwd)
            self.keystore.record_vault_project(os.path.basename(path), path, "argon2id", "AES-256-GCM + Argon2id")
            messagebox.showinfo("Sura Vault Başarılı", f"Dosya SURAVAULT1 olarak mühürlendi:\n{res['path']}", parent=self.root)
            self.select_section("vault")
        except Exception as exc:
            messagebox.showerror("Vault Hatası", str(exc), parent=self.root)

    def _ui_rotate_vault_file(self) -> None:
        path = filedialog.askopenfilename(title="Anahtarı Döndürülecek SURAVAULT1 Dosyasını Seç", parent=self.root)
        if not path:
            return
        old_p = simpledialog.askstring("Mevcut Parola", "Mevcut Vault parolasını girin:", show="*", parent=self.root)
        new_p = simpledialog.askstring("Yeni Parola", "Yeni Vault parolasını girin:", show="*", parent=self.root)
        if not old_p or not new_p:
            return
        try:
            with open(path, "rb") as f:
                raw = f.read()
            rotated = self.vault.rotate_container_key(raw, old_passcode=old_p, new_passcode=new_p)
            with open(path, "wb") as f:
                f.write(rotated)
            messagebox.showinfo("Anahtar Döndürüldü", "DEK ve nonce'lar başarıyla yenilendi.", parent=self.root)
        except Exception as exc:
            messagebox.showerror("Döndürme Hatası", str(exc), parent=self.root)

    def _ui_inspect_container(self) -> None:
        path = filedialog.askopenfilename(title="İncelenecek Sura Dosyasını Seç", parent=self.root)
        if not path:
            return
        try:
            info = inspect_native_file_container(path)
            messagebox.showinfo("Konteyner Bilgisi", json.dumps(info, ensure_ascii=False, indent=2), parent=self.root)
        except Exception as exc:
            messagebox.showerror("İnceleme Hatası", str(exc), parent=self.root)

    def _render_encryption(self) -> None:
        p = self.pal
        tk.Label(
            self.content_frame, text="Şifreleme & Güvenlik Politikası Ayarları",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        card = make_tahoe_card(self.content_frame, title="Sura Security Core Politika Anahtarları", pal=p, padx=14, pady=10)
        card.pack(fill=tk.X, pady=(0, 10))

        self._policy_vars: Dict[str, tk.BooleanVar] = {}
        toggles = [
            ("default_deny", "Varsayılan Red Politikası (Default-Deny)"),
            ("fail_closed", "Hata Durumunda Kapatma (Fail-Closed)"),
            ("strict_tls", "Katı TLS Sertifika Doğrulaması (Downgrade Yasak)"),
            ("enforce_no_crypto_downgrade", "Kriptografik Düşürme Engeli"),
            ("allow_legacy_file_read", "Eski Sura Dosyalarının (SURADRM/JSON) Okunmasına İzin Ver"),
            ("plugin_require_signature", "Eklentiler İçin Ed25519 Dijital İmza Zorunlu"),
            ("native_dll_verify_integrity", "Yerel DLL (surascript_core.dll) Bütünlük Doğrulaması"),
        ]
        for field_name, label in toggles:
            var = tk.BooleanVar(value=bool(getattr(self.core.policy, field_name)))
            self._policy_vars[field_name] = var
            tk.Checkbutton(
                card, text=label, variable=var, bg=p["glass_surface"], fg=p["text_primary"],
                selectcolor=p["bg_input"], activebackground=p["glass_surface"], font=apple_font(9),
            ).pack(anchor="w", pady=3)

        make_apple_button(
            card, "💾 Güvenlik Politikasını Kaydet", self._save_policy_toggles,
            accent=p["accent_secondary"], fg="#FFFFFF", size=9, padx=12, pady=5, pal=p,
        ).pack(anchor="w", pady=(8, 0))

    def _save_policy_toggles(self) -> None:
        updates = {k: bool(v.get()) for k, v in self._policy_vars.items()}
        self.core.update_policy(**updates)
        self.status_bar.set_status("✓ Güvenlik politikası kaydedildi")

    def _render_hardware(self) -> None:
        p = self.pal
        caps = self.shsb.detect_capabilities()
        tk.Label(
            self.content_frame, text="Donanım & İşletim Sistemi Güvenliği (SHSB)",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        self._add_kpi_row([
            ("PLATFORM", caps.os_family.upper(), p["accent_secondary"]),
            ("DONANIM DESTEĞİ", "EVET" if caps.hardware_backed_available else "HAYIR / KISITLI", p["success_fg"] if caps.hardware_backed_available else p["warning"]),
            ("AKTİF KORUMA", caps.key_protection_method, p["teal"]),
        ])

        card = make_tahoe_card(self.content_frame, title="Gerçek Zamanlı Sağlayıcı Tespiti", pal=p, padx=12, pady=8)
        card.pack(fill=tk.BOTH, expand=True)
        txt = tk.Text(card, bg=p["code_bg"], fg=p["code_fg"], font=apple_font(9, mono=True), relief=tk.FLAT)
        txt.insert("1.0", json.dumps(caps.to_dict(), ensure_ascii=False, indent=2))
        txt.configure(state=tk.DISABLED)
        txt.pack(fill=tk.BOTH, expand=True)

    def _render_ai_access(self) -> None:
        p = self.pal
        tk.Label(
            self.content_frame, text="Sura AI Gate — En Az Yetki & Veri Kontrolü (SAIG)",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        bar = tk.Frame(self.content_frame, bg=p["bg_secondary"])
        bar.pack(fill=tk.X, pady=(0, 8))
        make_apple_button(
            bar, "＋ AI İçin Dosya Seç", self._ui_ai_allow_file,
            accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 6))
        for prov in sorted(ALLOWED_AI_PROVIDERS_EGRESS.keys()):
            approved = prov in self.ai_gate.get_status_summary()["approved_providers"]
            make_apple_button(
                bar, f"{'✓' if approved else '○'} {prov.upper()}",
                lambda pr=prov, cur=approved: (self.ai_gate.approve_external_provider(pr, not cur), self.select_section("ai_access")),
                accent=p["success"] if approved else p["glass_surface"],
                fg="#FFFFFF" if approved else p["text_primary"],
                size=8, padx=8, pady=4, pal=p,
            ).pack(side=tk.LEFT, padx=3)

        card = make_tahoe_card(self.content_frame, title="Açıkça İzin Verilmiş Dosyalar (Varsayılan: Proje Geneli Kapalı)", pal=p, padx=10, pady=8)
        card.pack(fill=tk.BOTH, expand=True)
        lst = tk.Listbox(card, bg=p["code_bg"], fg=p["code_fg"], font=apple_font(9, mono=True), relief=tk.FLAT)
        for fp in self.ai_gate.list_allowed_files():
            lst.insert(tk.END, fp)
        lst.pack(fill=tk.BOTH, expand=True)

    def _ui_ai_allow_file(self) -> None:
        path = filedialog.askopenfilename(title="AI Erişimine İzin Verilecek Dosyayı Seç", parent=self.root)
        if not path:
            return
        try:
            self.ai_gate.allow_file(path)
            self.select_section("ai_access")
        except Exception as exc:
            messagebox.showerror("AI Gate Engeli", str(exc), parent=self.root)

    def _render_plugins(self) -> None:
        p = self.pal
        st = self.runtime_guard.get_status_summary()
        tk.Label(
            self.content_frame, text="Eklenti İzinleri & Kum Havuzu (Sura Runtime Guard)",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        card = make_tahoe_card(self.content_frame, title="Eklenti Yetenek Modeli (Ana Uygulama Yetkisi Devredilmez)", pal=p, padx=12, pady=10)
        card.pack(fill=tk.BOTH, expand=True)
        tk.Label(
            card,
            text=(
                f"İmza Zorunlu: {st['plugin_require_signature']}  •  İzole Alt Süreç: {st['plugin_sandbox_required']}\n"
                f"İzinli Yetenek Kümesi: {', '.join(sorted(VALID_PLUGIN_PERMISSIONS))}\n"
                f"Doğrulanmış Eklentiler: {st['verified_plugins'] or 'Henüz doğrulanmış eklenti yok'}"
            ),
            bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(9, mono=True), justify="left", anchor="nw",
        ).pack(fill=tk.BOTH, expand=True)

    def _render_runtime(self) -> None:
        p = self.pal
        tk.Label(
            self.content_frame, text="Çalışma Zamanı Bütünlüğü (Runtime Protection)",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        repo_root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        dll_path = os.path.join(repo_root, "surascript", "native", "surascript_core.dll")
        dll_status = "Bulunamadı"
        if os.path.isfile(dll_path):
            try:
                res = self.runtime_guard.verify_native_component("surascript_core.dll", dll_path, require_pinned=False)
                dll_status = f"{res['status']} (SHA-256: {res['sha256'][:16]}...)"
            except Exception as exc:
                dll_status = f"HATA: {exc}"

        card = make_tahoe_card(self.content_frame, title="Yerel Bileşen & Harici IDE Kilidi (IDE Guard)", pal=p, padx=12, pady=10)
        card.pack(fill=tk.BOTH, expand=True)
        from surascript.security_shield.ide_guard import detect_external_ide_caller
        foreign = detect_external_ide_caller()
        tk.Label(
            card,
            text=(
                f"surascript_core.dll Durumu : {dll_status}\n"
                f"Native DLL Kontrolü Aktif : {self.core.policy.native_dll_verify_integrity}\n"
                f"Harici IDE Çağrısı        : {foreign or 'Yok (Sura Script Doğrudan Oturumu ✓)'}"
            ),
            bg=p["glass_surface"], fg=p["text_primary"], font=apple_font(9, mono=True), justify="left", anchor="nw",
        ).pack(fill=tk.X, pady=(0, 8))
        make_apple_button(
            card, "🔒 Sura Uzantılarını Yalnızca Sura Script'e Bağla (Windows)", self._ui_register_associations,
            accent=p["accent_secondary"], fg="#FFFFFF", size=9, padx=10, pady=5, pal=p,
        ).pack(anchor="w")

    def _ui_register_associations(self) -> None:
        from surascript.security_shield.ide_guard import register_windows_file_associations
        repo_root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        res = register_windows_file_associations(repo_root)
        messagebox.showinfo(
            "Dosya İlişkilendirmesi",
            f"Sura uzantıları bağlandı ({res.get('scope', res.get('platform'))}):\n{', '.join(res.get('registered', []))}",
            parent=self.root,
        )

    def _render_publishers(self) -> None:
        p = self.pal
        tk.Label(
            self.content_frame, text="Güvenilir Yayıncılar & Ed25519 Anahtarları (STM)",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        bar = tk.Frame(self.content_frame, bg=p["bg_secondary"])
        bar.pack(fill=tk.X, pady=(0, 8))
        make_apple_button(
            bar, "🔑 Ed25519 İmza Anahtarı Üret", self._ui_gen_ed25519,
            accent=p["accent_secondary"], fg="#FFFFFF", size=8, padx=10, pady=4, pal=p,
        ).pack(side=tk.LEFT)

        card = make_tahoe_card(self.content_frame, title="Güvenilir Yayıncı Listesi", pal=p, padx=10, pady=8)
        card.pack(fill=tk.BOTH, expand=True)
        tree = ttk.Treeview(card, columns=("name", "trusted", "revoked"), show="tree headings")
        tree.heading("#0", text="Publisher ID")
        tree.heading("name", text="Ad")
        tree.heading("trusted", text="Güvenilir")
        tree.heading("revoked", text="İptal Edildi")
        for pub in self.trust.list_publishers():
            tree.insert("", tk.END, text=pub.get("publisher_id"), values=(pub.get("display_name"), pub.get("trusted"), pub.get("revoked")))
        tree.pack(fill=tk.BOTH, expand=True)

    def _ui_gen_ed25519(self) -> None:
        kid = simpledialog.askstring("Ed25519 Anahtar ID", "Yeni yayıncı/imza anahtarı kimliği:", parent=self.root)
        if not kid:
            return
        res = self.keystore.generate_ed25519_keypair(key_id=kid)
        self.trust.add_trusted_publisher(kid, kid, res["public_key_b64"])
        messagebox.showinfo("Ed25519 Hazır", f"Anahtar üretildi ve yayıncı eklendi:\n{kid}\nKoruma: {res['protection']}", parent=self.root)
        self.select_section("publishers")

    def _render_logs(self) -> None:
        p = self.pal
        tk.Label(
            self.content_frame, text="Güvenlik Olay Günlükleri (Gizli Veriler Maskelenmiş)",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        tree = ttk.Treeview(self.content_frame, columns=("ts", "cat", "actor", "action", "decision", "reason"), show="headings")
        for col, lbl, w in (
            ("ts", "Zaman", 140),
            ("cat", "Kategori", 90),
            ("actor", "Aktör", 110),
            ("action", "İşlem", 120),
            ("decision", "Karar", 70),
            ("reason", "Açıklama", 280),
        ):
            tree.heading(col, text=lbl)
            tree.column(col, width=w)
        for ev in reversed(self.core.audit.get_recent(limit=100)):
            tree.insert("", tk.END, values=(ev.get("ts"), ev.get("category"), ev.get("actor"), ev.get("action"), ev.get("decision"), ev.get("reason")))
        tree.pack(fill=tk.BOTH, expand=True)

    def _render_backup(self) -> None:
        p = self.pal
        tk.Label(
            self.content_frame, text="Yedekleme & Kurtarma (Backup & Recovery)",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))
        bar = tk.Frame(self.content_frame, bg=p["bg_secondary"])
        bar.pack(fill=tk.X, pady=8)
        make_apple_button(
            bar, "💾 Şifreli Vault Yedeği Al...", self._ui_take_vault_backup,
            accent=p["accent_secondary"], fg="#FFFFFF", size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 8))
        make_apple_button(
            bar, "♻ Doğrulanmış Yedekten Geri Yükle...", self._ui_restore_vault_backup,
            accent=p["glass_surface"], fg=p["text_primary"], size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.LEFT)

    def _ui_take_vault_backup(self) -> None:
        src = filedialog.askopenfilename(title="Yedeği Alınacak Vault Dosyası", parent=self.root)
        bdir = filedialog.askdirectory(title="Yedek Klasörü", parent=self.root) if src else ""
        if src and bdir:
            dst = self.vault.create_backup(src, bdir)
            messagebox.showinfo("Yedek Alındı", f"Doğrulanabilir şifreli yedek:\n{dst}", parent=self.root)

    def _ui_restore_vault_backup(self) -> None:
        bak = filedialog.askopenfilename(title="Geri Yüklenecek .bak Dosyası", parent=self.root)
        if not bak:
            return
        pwd = simpledialog.askstring("Doğrulama Parolası", "Yedeğin bütünlüğünü doğrulamak için parolayı girin:", show="*", parent=self.root)
        dst = filedialog.asksaveasfilename(title="Geri Yükleme Hedef Yolu", parent=self.root)
        if pwd and dst:
            try:
                out = self.vault.restore_backup(bak, dst, passcode=pwd)
                messagebox.showinfo("Kurtarma Başarılı", f"Doğrulanmış dosya geri yüklendi:\n{out}", parent=self.root)
            except Exception as exc:
                messagebox.showerror("Kurtarma Hatası", str(exc), parent=self.root)

    def _render_diagnostics(self) -> None:
        p = self.pal
        tk.Label(
            self.content_frame, text="Sura Security Lab — Otomatik Güvenlik Sınama & Teşhis",
            bg=p["bg_secondary"], fg=p["text_primary"], font=apple_font(13, "bold"), anchor="w",
        ).pack(fill=tk.X, pady=(0, 8))

        bar = tk.Frame(self.content_frame, bg=p["bg_secondary"])
        bar.pack(fill=tk.X, pady=(0, 8))
        make_apple_button(
            bar, "▶ Security Lab Testlerini Çalıştır", self.run_security_lab_now,
            accent=p["success"], fg="#FFFFFF", size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.LEFT, padx=(0, 8))
        make_apple_button(
            bar, "📄 .sdiag Raporu Kaydet...", self._ui_export_lab_sdiag,
            accent=p["glass_surface"], fg=p["text_primary"], size=9, padx=12, pady=5, pal=p,
        ).pack(side=tk.LEFT)

        tree = ttk.Treeview(self.content_frame, columns=("cat", "title", "status", "ms", "detail"), show="headings")
        for col, lbl, w in (
            ("cat", "Kategori", 110),
            ("title", "Test", 230),
            ("status", "Durum", 80),
            ("ms", "Süre (ms)", 75),
            ("detail", "Sonuç", 320),
        ):
            tree.heading(col, text=lbl)
            tree.column(col, width=w)
        if self._last_lab_report:
            for item in self._last_lab_report["results"]:
                tree.insert("", tk.END, values=(
                    item["category"], item["title"], "GEÇTİ ✓" if item["passed"] else "KALDI ✗", item["duration_ms"], item["detail"]
                ))
        tree.pack(fill=tk.BOTH, expand=True)

    def run_security_lab_now(self) -> Dict[str, Any]:
        self._last_lab_report = self.lab.run_all()
        self.status_bar.set_status(
            f"Security Lab: {self._last_lab_report['passed']}/{self._last_lab_report['total']} geçti",
            ok=bool(self._last_lab_report["all_passed"]),
        )
        self.select_section("diagnostics")
        return self._last_lab_report

    def _ui_export_lab_sdiag(self) -> None:
        out = filedialog.asksaveasfilename(defaultextension=".sdiag", filetypes=[("Sura Diagnostics", "*.sdiag")], parent=self.root)
        if out:
            saved = self.lab.export_sdiag_report(out, self._last_lab_report)
            messagebox.showinfo("Rapor Kaydedildi", f"Güvenlik .sdiag raporu kaydedildi:\n{saved}", parent=self.root)


def launch_security_center(
    master: Optional[tk.Misc] = None,
    project_dir: Optional[str] = None,
    dark_mode: Optional[bool] = None,
) -> SuraSecurityCenter:
    if master is not None:
        win = tk.Toplevel(master)
        return SuraSecurityCenter(win, project_dir=project_dir, dark_mode=dark_mode)
    root = tk.Tk()
    app = SuraSecurityCenter(root, project_dir=project_dir, dark_mode=dark_mode)
    root.mainloop()
    return app
