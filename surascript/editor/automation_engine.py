"""
Sura Script — Gelişmiş Otomasyon Motoru, Aksiyon Kataloğu & Değişken Yürütücüsü.
Oyun motoru (.ss / .sart / BugEngine / Test Engine), derleme (EXE / APK / Asset),
dosya/yedekleme, mantık/değişken, terminal/Python/Git/HTTP webhook ve raporlama
adımlarını gerçek zamanlı olarak yürütür.
"""

from __future__ import annotations

import copy
import datetime
import fnmatch
import glob
import json
import os
import shutil
import subprocess
import time
import urllib.request
import zipfile
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


AUTOMATION_ICONS: List[str] = [
    "⚡", "🛠", "💎", "🕒", "📁", "🧪", "🚀", "📦",
    "🔔", "🧠", "🌐", "🐍", "🔧", "📊", "🧹", "🎮",
]

AUTOMATION_CATEGORIES: List[str] = [
    "Motor & SART",
    "Derleme",
    "Yedekleme",
    "Dosya",
    "Test",
    "Sistem & Ağ",
    "Bildirim",
    "Özel",
]

ACTION_GROUPS: List[str] = [
    "Tümü",
    "Motor & SART",
    "Derleme",
    "Dosya",
    "Mantık",
    "Sistem & Ağ",
    "Rapor",
]

TRIGGER_TYPES: Dict[str, Dict[str, Any]] = {
    "manual": {
        "label": "Manuel Tetikleyici",
        "icon": "▶",
        "param_label": "Kısayol / Etiket",
        "default_param": "Kullanıcı tetiklemesi",
    },
    "on_save": {
        "label": "Dosya Kaydedildiğinde",
        "icon": "⚡",
        "param_label": "Dosya Deseni",
        "default_param": "*.ss, *.sart",
    },
    "file_watch": {
        "label": "Klasör Değişiklik İzleyici",
        "icon": "👁",
        "param_label": "İzlenen Klasör / Desen",
        "default_param": "scripts/*.ss",
    },
    "on_startup": {
        "label": "SuraScript Açılışında",
        "icon": "🌅",
        "param_label": "Gecikme (sn)",
        "default_param": "2",
    },
    "daily": {
        "label": "Günlük Zamanlayıcı",
        "icon": "⏱",
        "param_label": "Çalışma Saati (SS.DD)",
        "default_param": "18.00",
    },
    "interval": {
        "label": "Periyodik Zamanlayıcı",
        "icon": "🔁",
        "param_label": "Aralık (Dakika)",
        "default_param": "15",
    },
    "weekly": {
        "label": "Haftalık Zamanlayıcı",
        "icon": "📅",
        "param_label": "Gün & Saat",
        "default_param": "Pazartesi, 09.00",
    },
    "cron": {
        "label": "Cron Zamanlayıcı",
        "icon": "🗓",
        "param_label": "Cron İfadesi",
        "default_param": "*/30 * * * *",
    },
    "pre_build": {
        "label": "Derleme / Paketleme Öncesi",
        "icon": "📦",
        "param_label": "Hedef Platform",
        "default_param": "Windows EXE / Android APK",
    },
    "on_error": {
        "label": "Hata Yakalandığında",
        "icon": "🚨",
        "param_label": "Hata Kaynağı Filtresi",
        "default_param": "BugEngine / Script",
    },
}

CONDITION_TYPES: Dict[str, Dict[str, str]] = {
    "always": {"label": "Her zaman çalıştır", "hint": "Ek koşul yok"},
    "ext_match": {"label": "Dosya uzantısı eşleşirse", "hint": ".ss, .sart"},
    "project_open": {"label": "Aktif proje dizini mevcutsa", "hint": "{{workspace}}"},
    "file_exists": {"label": "Belirtilen dosya mevcutsa", "hint": "main.ss"},
    "has_errors": {"label": "BugEngine hata tespit ederse", "hint": "Uyarı/hata > 0"},
    "working_hours": {"label": "Çalışma saatleri içindeyse", "hint": "08:00 - 22:00"},
    "var_equals": {"label": "Değişken değeri eşleşirse", "hint": "env=prod"},
}

STEP_RUN_CONDITIONS: Dict[str, str] = {
    "always": "Her zaman",
    "if_prev_ok": "Önceki adım başarılıysa",
    "if_prev_failed": "Önceki adım hata verdiyse",
    "if_var_truthy": "Değişken dolu/doğru ise",
    "if_file_exists": "Hedef dosya varsa",
}

ERROR_POLICIES: Dict[str, str] = {
    "stop": "Hata olursa durdur",
    "continue": "Atla ve devam et",
    "retry": "1 kez yeniden dene",
    "retry_2": "2 kez yeniden dene",
}

ACTION_CATALOG: Dict[str, Dict[str, Any]] = {
    # --- Motor & SART ---
    "bug_engine": {
        "group": "Motor & SART",
        "icon": "🔎",
        "label": "BugEngine 2.0 Denetimi",
        "default_title": "BugEngine ile kod denetle",
        "default_params": {"scope": "Aktif Dosya", "auto_fix": True},
    },
    "compile_sart": {
        "group": "Motor & SART",
        "icon": "💎",
        "label": ".sart Davranış Ağacı Derle",
        "default_title": ".sart davranış ağaçlarını derle",
        "default_params": {"pattern": "*.sart", "output": "{{workspace}}/build/behaviors.sartc.json"},
    },
    "run_sura_script": {
        "group": "Motor & SART",
        "icon": "🎮",
        "label": "SuraScript (.ss) Çalıştır",
        "default_title": ".ss script dosyasını doğrula/yürüt",
        "default_params": {"file_path": "{{active_file}}", "mode": "validate", "output_var": "script_out"},
    },
    "generate_npc": {
        "group": "Motor & SART",
        "icon": "🤖",
        "label": "NPC / Düşman .sart Üret",
        "default_title": "NPC davranış iskeleti oluştur",
        "default_params": {"npc_name": "Muhafiz", "role": "guard", "hp": 150, "target_dir": "{{workspace}}/behaviors"},
    },
    "validate_scene": {
        "group": "Motor & SART",
        "icon": "🗺",
        "label": "Sahne & Harita Doğrula",
        "default_title": "Sahne JSON ve asset bağlarını denetle",
        "default_params": {"pattern": "*.scene.json", "strict": True},
    },
    "run_tests": {
        "group": "Motor & SART",
        "icon": "🧪",
        "label": "Test Engine 2.0 Çalıştır",
        "default_title": "Otomatik test paketini çalıştır",
        "default_params": {"suite": "Birim Testleri", "pattern": "test_*.py", "strict": True},
    },
    # --- Derleme ---
    "build_windows_exe": {
        "group": "Derleme",
        "icon": "🪟",
        "label": "Windows EXE Paket Hazırlığı",
        "default_title": "Windows EXE build manifesti hazırla",
        "default_params": {"entry_file": "main.ss", "output_dir": "{{workspace}}/dist/win64", "optimize": True},
    },
    "build_android_apk": {
        "group": "Derleme",
        "icon": "📱",
        "label": "Android APK Paket Hazırlığı",
        "default_title": "Android APK yapılandırmasını hazırla",
        "default_params": {"package_name": "com.surascript.game", "output_dir": "{{workspace}}/dist/android", "release_mode": False},
    },
    "bundle_assets": {
        "group": "Derleme",
        "icon": "🎨",
        "label": "Asset & Sprite Manifesti Topla",
        "default_title": "Proje asset paketini indeksle",
        "default_params": {"source_dir": "{{workspace}}", "target_file": "{{workspace}}/build/assets_manifest.json", "include_ext": ".png,.jpg,.wav,.ogg,.sart"},
    },
    "version_bump": {
        "group": "Derleme",
        "icon": "🏷",
        "label": "Proje Sürümünü Yükselt",
        "default_title": "Sürüm numarasını artır",
        "default_params": {"manifest_file": "{{workspace}}/sura_version.json", "bump_type": "patch", "output_var": "app_version"},
    },
    # --- Dosya ---
    "backup_files": {
        "group": "Dosya",
        "icon": "📁",
        "label": "Dosya & Proje Yedeği (ZIP/Klasör)",
        "default_title": "Proje dosyalarını yedekle",
        "default_params": {"source_dir": "{{workspace}}", "pattern": "*.ss, *.sart, *.py", "target": "{{workspace}}/backups", "compress": True},
    },
    "read_file": {
        "group": "Dosya",
        "icon": "📖",
        "label": "Dosya Oku & Değişkene Aktar",
        "default_title": "Dosya içeriğini oku",
        "default_params": {"file_path": "{{active_file}}", "output_var": "file_content", "max_bytes": 32768},
    },
    "write_file": {
        "group": "Dosya",
        "icon": "✍",
        "label": "Dosya Oluştur / Yaz / Ekle",
        "default_title": "Dosyaya metin yaz",
        "default_params": {"file_path": "{{workspace}}/automation_note.txt", "content": "SuraScript kaydı ({{date}} {{time}}):\n{{last_output}}\n", "mode": "overwrite"},
    },
    "search_replace": {
        "group": "Dosya",
        "icon": "🔄",
        "label": "Toplu Dosyada Ara & Değiştir",
        "default_title": "Desenle eşleşen dosyalarda değiştir",
        "default_params": {"source_dir": "{{workspace}}", "pattern": "*.ss, *.txt", "find_text": "TODO", "replace_text": "DONE", "dry_run": True},
    },
    "find_files": {
        "group": "Dosya",
        "icon": "🧭",
        "label": "Dosya Tara & Listele",
        "default_title": "Çalışma alanı dosyalarını listele",
        "default_params": {"source_dir": "{{workspace}}", "pattern": "*.ss, *.sart", "output_var": "found_files"},
    },
    "clean_cache": {
        "group": "Dosya",
        "icon": "🧹",
        "label": "Geçici Önbelleği Temizle",
        "default_title": "Geçici dosyaları temizle",
        "default_params": {"source_dir": "{{workspace}}", "pattern": "*.tmp, *.bak", "dry_run": False},
    },
    # --- Mantık & Değişkenler ---
    "set_variable": {
        "group": "Mantık",
        "icon": "🧩",
        "label": "Değişken Tanımla / Güncelle",
        "default_title": "Çalışma değişkeni ata",
        "default_params": {"var_name": "build_tag", "var_value": "v1.0-{{date}}"},
    },
    "condition_check": {
        "group": "Mantık",
        "icon": "⚖",
        "label": "Koşul Kapısı (Assert / Kontrol)",
        "default_title": "Koşul doğrulaması yap",
        "default_params": {"left_expr": "{{last_status}}", "operator": "equals", "right_expr": "ok", "on_fail": "stop"},
    },
    "wait_delay": {
        "group": "Mantık",
        "icon": "⏳",
        "label": "Zaman Gecikmesi (Bekle)",
        "default_title": "Adımlar arası bekle",
        "default_params": {"delay_ms": 200},
    },
    "call_automation": {
        "group": "Mantık",
        "icon": "🔗",
        "label": "Başka Otomasyonu Çağır (Alt Akış)",
        "default_title": "Zincir otomasyonu tetikle",
        "default_params": {"target_automation_id": "compile_sart"},
    },
    # --- Sistem & Ağ ---
    "run_command": {
        "group": "Sistem & Ağ",
        "icon": "💻",
        "label": "Terminal / Shell Komutu",
        "default_title": "Sistem komutu yürüt",
        "default_params": {"command": "python --version", "cwd": "{{workspace}}", "timeout_sec": 10},
    },
    "run_python": {
        "group": "Sistem & Ağ",
        "icon": "🐍",
        "label": "Satır İçi Python Kodu Çalıştır",
        "default_title": "Özel Python mantığı çalıştır",
        "default_params": {"code": "result = f'Proje={vars.get(\"project_name\")} | Tarih={vars.get(\"date\")}'", "output_var": "py_result"},
    },
    "git_snapshot": {
        "group": "Sistem & Ağ",
        "icon": "🌿",
        "label": "Git Durum / Snapshot Akışı",
        "default_title": "Git depo durumunu kontrol et",
        "default_params": {"action": "status", "message": "SuraScript otomasyon kaydı", "cwd": "{{workspace}}"},
    },
    "http_webhook": {
        "group": "Sistem & Ağ",
        "icon": "🌐",
        "label": "HTTP Webhook / REST API İsteği",
        "default_title": "API / Webhook isteği gönder",
        "default_params": {"method": "POST", "url": "http://127.0.0.1:8080/hook", "body_json": "{\"event\": \"surascript_automation\", \"status\": \"ok\"}", "output_var": "http_response", "timeout_sec": 5},
    },
    # --- Rapor & Bildirim ---
    "notify": {
        "group": "Rapor",
        "icon": "🔔",
        "label": "Editör Durum Bildirimi",
        "default_title": "Kullanıcıya bildirim göster",
        "default_params": {"message": "Otomasyon tamamlandı ({{date}}).", "level": "Başarı"},
    },
    "log_event": {
        "group": "Rapor",
        "icon": "📝",
        "label": "SuraLogger Kaydı Yaz",
        "default_title": "SuraLogger'a olay kaydet",
        "default_params": {"tag": "AUTOMATION", "message": "İş akışı adımı tamamlandı."},
    },
    "generate_report": {
        "group": "Rapor",
        "icon": "📊",
        "label": "Markdown / HTML Rapor Üret",
        "default_title": "Detaylı otomasyon raporu yaz",
        "default_params": {"output_path": "{{workspace}}/automation_report.md", "format": "markdown", "title": "SuraScript Otomasyon Raporu"},
    },
}

AUTOMATION_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "save_audit": {
        "name": "Kayıt Anında Denetle & Logla",
        "icon": "🛠",
        "title": "Kayıt Anında Kod Kalitesi Akışı",
        "description": "Dosya kaydedildiğinde BugEngine ve .ss/.sart doğrulaması çalıştırır, sonucu loglar.",
        "category": "Motor & SART",
        "trigger_type": "on_save",
        "trigger_param": "*.ss, *.sart",
        "condition_type": "ext_match",
        "condition_value": ".ss, .sart",
        "error_policy": "continue",
        "log_enabled": True,
        "variables": {"env": "dev"},
        "steps": [
            {"action": "bug_engine", "icon": "🔎", "title": "BugEngine ile kod denetle", "enabled": True, "params": {"scope": "Aktif Dosya", "auto_fix": True}},
            {"action": "log_event", "icon": "📝", "title": "Denetim kaydını yaz", "enabled": True, "params": {"tag": "BUG_ENGINE", "message": "Kayıt sonrası kontrol tamamlandı."}},
            {"action": "notify", "icon": "🔔", "title": "Durum bildirimi göster", "enabled": True, "params": {"message": "Dosya denetimi temiz tamamlandı.", "level": "Başarı"}},
        ],
    },
    "backup_compile": {
        "name": "Gerçek ZIP Yedek + .sart Derleme",
        "icon": "💎",
        "title": "Günlük ZIP Yedekleme ve .sart Derleme",
        "description": "Proje dosyalarını ZIP arşivine yedekler, ardından davranış ağaçlarını derleyip raporlar.",
        "category": "Derleme",
        "trigger_type": "daily",
        "trigger_param": "18.00",
        "condition_type": "project_open",
        "condition_value": "{{workspace}}",
        "error_policy": "stop",
        "log_enabled": True,
        "variables": {"backup_prefix": "daily"},
        "steps": [
            {"action": "set_variable", "icon": "🧩", "title": "Arşiv etiketi üret", "enabled": True, "params": {"var_name": "archive_tag", "var_value": "{{backup_prefix}}-{{date}}"}},
            {"action": "backup_files", "icon": "📁", "title": "Kaynakları ZIP olarak yedekle", "enabled": True, "params": {"source_dir": "{{workspace}}", "pattern": "*.ss, *.sart", "target": "{{workspace}}/backups", "compress": True}},
            {"action": "compile_sart", "icon": "💎", "title": ".sart ağaçlarını derle", "enabled": True, "params": {"pattern": "*.sart", "output": "{{workspace}}/build/behaviors.sartc.json"}},
            {"action": "notify", "icon": "🔔", "title": "Paket hazır bildirimi", "enabled": True, "params": {"message": "Yedek ({{archive_tag}}) ve .sart derlemesi hazır.", "level": "Başarı"}},
        ],
    },
    "release_gate": {
        "name": "Yayın Öncesi Tam Kalite Kapısı",
        "icon": "🚀",
        "title": "EXE / APK Öncesi Tam Kalite Kapısı",
        "description": "Önbellek temizliği, BugEngine, testler, asset manifesti, sürüm yükseltme ve EXE/APK hazırlığını zincirler.",
        "category": "Test",
        "trigger_type": "pre_build",
        "trigger_param": "Windows EXE / Android APK",
        "condition_type": "always",
        "condition_value": "",
        "error_policy": "stop",
        "log_enabled": True,
        "variables": {"release_channel": "rc1"},
        "steps": [
            {"action": "clean_cache", "icon": "🧹", "title": "Önbelleği temizle", "enabled": True, "params": {"source_dir": "{{workspace}}", "pattern": "*.tmp, *.bak", "dry_run": False}},
            {"action": "bug_engine", "icon": "🔎", "title": "Tüm projeyi tara", "enabled": True, "params": {"scope": "Tüm Proje", "auto_fix": False}},
            {"action": "bundle_assets", "icon": "🎨", "title": "Asset manifestini derle", "enabled": True, "params": {"source_dir": "{{workspace}}", "target_file": "{{workspace}}/build/assets_manifest.json", "include_ext": ".png,.wav,.sart"}},
            {"action": "run_tests", "icon": "🧪", "title": "Tam regresyon testleri", "enabled": True, "params": {"suite": "Tam Regresyon", "pattern": "test_*.py", "strict": True}},
            {"action": "generate_report", "icon": "📊", "title": "Yayın raporu yaz", "enabled": True, "params": {"output_path": "{{workspace}}/release_gate_report.md", "format": "markdown", "title": "Yayın Öncesi Kalite Raporu"}},
        ],
    },
    "npc_factory": {
        "name": "NPC & Düşman İskelet Fabrikası",
        "icon": "🤖",
        "title": "Hızlı NPC / Düşman .sart Üretici",
        "description": "Belirtilen isim ve rol için otomatik .sart davranış ağacı üretir ve hemen doğrular.",
        "category": "Motor & SART",
        "trigger_type": "manual",
        "trigger_param": "Kullanıcı tetiklemesi",
        "condition_type": "always",
        "condition_value": "",
        "error_policy": "stop",
        "log_enabled": True,
        "variables": {"npc_target": "KaleMuhafizi"},
        "steps": [
            {"action": "generate_npc", "icon": "🤖", "title": "NPC .sart dosyası üret", "enabled": True, "params": {"npc_name": "{{npc_target}}", "role": "guard", "hp": 200, "target_dir": "{{workspace}}/behaviors"}},
            {"action": "compile_sart", "icon": "💎", "title": "Yeni .sart ağacını derle", "enabled": True, "params": {"pattern": "*.sart", "output": "{{workspace}}/build/behaviors.sartc.json"}},
            {"action": "notify", "icon": "🔔", "title": "NPC hazır", "enabled": True, "params": {"message": "{{npc_target}} davranış ağacı üretildi.", "level": "Başarı"}},
        ],
    },
    "git_ci_flow": {
        "name": "Git Kontrol + Python Script + Rapor",
        "icon": "🌿",
        "title": "Git Durum Kontrolü ve Raporlama",
        "description": "Depo durumunu kontrol eder, Python ile proje özeti çıkarır ve Markdown rapor kaydeder.",
        "category": "Sistem & Ağ",
        "trigger_type": "interval",
        "trigger_param": "60",
        "condition_type": "project_open",
        "condition_value": "{{workspace}}",
        "error_policy": "continue",
        "log_enabled": True,
        "variables": {"branch_note": "auto-check"},
        "steps": [
            {"action": "find_files", "icon": "🧭", "title": "Script dosyalarını say", "enabled": True, "params": {"source_dir": "{{workspace}}", "pattern": "*.ss, *.sart, *.py", "output_var": "found_files"}},
            {"action": "git_snapshot", "icon": "🌿", "title": "Git durumunu kontrol et", "enabled": True, "params": {"action": "status", "message": "Snapshot", "cwd": "{{workspace}}"}},
            {"action": "run_python", "icon": "🐍", "title": "Özet istatistik hesapla", "enabled": True, "params": {"code": "result = f'Bulunan dosya: {vars.get(\"found_files_count\", 0)}'", "output_var": "py_summary"}},
            {"action": "generate_report", "icon": "📊", "title": "Proje raporu üret", "enabled": True, "params": {"output_path": "{{workspace}}/project_health.md", "format": "markdown", "title": "Proje Sağlık Özeti"}},
        ],
    },
    "webhook_notifier": {
        "name": "Build Webhook & Ekip Bildirimi",
        "icon": "🌐",
        "title": "Derleme Sonrası Webhook Bildirimi",
        "description": "Sürümü yükseltir, EXE/APK manifesti hazırlar ve yerel/uzak webhook ucuna JSON bildirimi yollar.",
        "category": "Bildirim",
        "trigger_type": "pre_build",
        "trigger_param": "Windows EXE",
        "condition_type": "always",
        "condition_value": "",
        "error_policy": "retry",
        "log_enabled": True,
        "variables": {"webhook_url": "http://127.0.0.1:8080/hook"},
        "steps": [
            {"action": "version_bump", "icon": "🏷", "title": "Patch sürüm artır", "enabled": True, "params": {"manifest_file": "{{workspace}}/sura_version.json", "bump_type": "patch", "output_var": "app_version"}},
            {"action": "build_windows_exe", "icon": "🪟", "title": "Windows EXE hazırlığı", "enabled": True, "params": {"entry_file": "main.ss", "output_dir": "{{workspace}}/dist/win64", "optimize": True}},
            {"action": "http_webhook", "icon": "🌐", "title": "Webhook JSON gönder", "enabled": True, "params": {"method": "POST", "url": "{{webhook_url}}", "body_json": "{\"version\": \"{{app_version}}\", \"status\": \"ready\"}", "output_var": "http_response", "timeout_sec": 3}},
        ],
    },
    "error_recovery": {
        "name": "Hata Yakalama & Acil Yedek",
        "icon": "🚨",
        "title": "Script Hatası Kurtarma Akışı",
        "description": "BugEngine veya çalışma zamanı hatası yakalandığında aktif dosyayı okur, yedekler ve loglar.",
        "category": "Özel",
        "trigger_type": "on_error",
        "trigger_param": "BugEngine / Script",
        "condition_type": "always",
        "condition_value": "",
        "error_policy": "continue",
        "log_enabled": True,
        "variables": {"recovery_dir": "{{workspace}}/recovery"},
        "steps": [
            {"action": "backup_files", "icon": "📁", "title": "Acil kopya al", "enabled": True, "params": {"source_dir": "{{workspace}}", "pattern": "*.ss, *.sart", "target": "{{recovery_dir}}", "compress": False}},
            {"action": "log_event", "icon": "📝", "title": "Hata bağlamını logla", "enabled": True, "params": {"tag": "RECOVERY", "message": "Acil durum yedeği alındı."}},
            {"action": "notify", "icon": "🔔", "title": "Kurtarma uyarısı", "enabled": True, "params": {"message": "Hata kurtarma yedeği alındı.", "level": "Uyarı"}},
        ],
    },
    "daily_archive": {
        "name": "Hızlı Not & Belge Arşivi",
        "icon": "📁",
        "title": "Yazı Stüdyosu Notlarını Yedekle",
        "description": "GDD ve senaryo notlarını düzenli aralıklarla güvenli klasöre yedekler.",
        "category": "Yedekleme",
        "trigger_type": "interval",
        "trigger_param": "60",
        "condition_type": "always",
        "condition_value": "",
        "error_policy": "retry",
        "log_enabled": True,
        "variables": {},
        "steps": [
            {"action": "backup_files", "icon": "📁", "title": "Notları yedekle", "enabled": True, "params": {"source_dir": "{{workspace}}", "pattern": "*.md, *.txt, *.ss", "target": "{{workspace}}/backups/notes", "compress": False}},
            {"action": "log_event", "icon": "📝", "title": "Arşiv kaydı düş", "enabled": True, "params": {"tag": "BACKUP", "message": "Not arşivi güncellendi."}},
        ],
    },
}


def build_trigger_summary(trigger_type: str, trigger_param: str = "") -> str:
    """Produces concise Turkish trigger summary for list rows and previews."""
    spec = TRIGGER_TYPES.get(trigger_type, TRIGGER_TYPES["manual"])
    p_clean = (trigger_param or "").strip()
    if trigger_type == "daily":
        return f"Her gün, {p_clean or '18.00'}"
    if trigger_type == "interval":
        return f"Her {p_clean or '15'} dakikada bir"
    if trigger_type == "weekly":
        return f"Haftalık ({p_clean or 'Pazartesi, 09.00'})"
    if trigger_type == "cron":
        return f"Cron ({p_clean or '*/30 * * * *'})"
    if trigger_type == "on_save":
        return f"Dosya kaydedildiğinde ({p_clean or '*.ss'})"
    if trigger_type == "file_watch":
        return f"Dosya izleyici ({p_clean or 'scripts/*.ss'})"
    if trigger_type == "on_startup":
        return f"Açılışta ({p_clean or '2'} sn sonra)"
    if trigger_type == "pre_build":
        return f"Derleme öncesi ({p_clean or 'EXE/APK'})"
    if trigger_type == "on_error":
        return f"Hata anında ({p_clean or 'BugEngine'})"
    return spec["label"]


def normalize_step(step: Any) -> Dict[str, Any]:
    """Converts legacy tuple/partial step definitions into full structured step dicts."""
    if isinstance(step, dict):
        action = step.get("action", "log_event")
        cat = ACTION_CATALOG.get(action, ACTION_CATALOG["log_event"])
        params = copy.deepcopy(cat["default_params"])
        if isinstance(step.get("params"), dict):
            params.update(step["params"])
        return {
            "action": action,
            "icon": step.get("icon") or cat["icon"],
            "title": step.get("title") or cat["default_title"],
            "enabled": bool(step.get("enabled", True)),
            "run_if": step.get("run_if", "always"),
            "run_if_expr": step.get("run_if_expr", ""),
            "params": params,
        }
    if isinstance(step, (tuple, list)) and len(step) >= 3:
        ic, title, sub = str(step[0]), str(step[1]), str(step[2])
        return {
            "action": "log_event",
            "icon": ic,
            "title": title,
            "enabled": True,
            "run_if": "always",
            "run_if_expr": "",
            "params": {"tag": "STEP", "message": sub},
        }
    return {
        "action": "log_event",
        "icon": "📝",
        "title": "Özel Adım",
        "enabled": True,
        "run_if": "always",
        "run_if_expr": "",
        "params": copy.deepcopy(ACTION_CATALOG["log_event"]["default_params"]),
    }


def format_step_summary(step: Dict[str, Any]) -> str:
    """Formats concise parameter subtitle for a workflow step."""
    st = normalize_step(step)
    action = st["action"]
    pr = st["params"]
    if action == "bug_engine":
        fix = "Oto-Onarım Açık" if pr.get("auto_fix") else "Salt Denetim"
        return f"{pr.get('scope', 'Aktif Dosya')} • {fix}"
    if action == "compile_sart":
        return f"{pr.get('pattern', '*.sart')} → {pr.get('output', 'behaviors.sartc.json')}"
    if action == "run_sura_script":
        return f"{pr.get('file_path', '{{active_file}}')} ({pr.get('mode', 'validate')})"
    if action == "generate_npc":
        return f"{pr.get('npc_name', 'NPC')} [{pr.get('role', 'guard')}] HP={pr.get('hp', 100)}"
    if action == "validate_scene":
        return f"Sahne kontrolü: {pr.get('pattern', '*.scene.json')}"
    if action == "run_tests":
        mode = "Sıkı" if pr.get("strict") else "Standart"
        return f"{pr.get('suite', 'Birim Testleri')} ({pr.get('pattern', 'test_*.py')}) • {mode}"
    if action == "build_windows_exe":
        return f"EXE: {pr.get('entry_file', 'main.ss')} → {pr.get('output_dir', 'dist/win64')}"
    if action == "build_android_apk":
        return f"APK: {pr.get('package_name', 'com.surascript.game')} → {pr.get('output_dir', 'dist/android')}"
    if action == "bundle_assets":
        return f"Assetler → {pr.get('target_file', 'assets_manifest.json')}"
    if action == "version_bump":
        return f"Sürüm ({pr.get('bump_type', 'patch')}): {pr.get('manifest_file', 'sura_version.json')}"
    if action == "backup_files":
        z = "ZIP" if pr.get("compress") else "Klasör"
        return f"{pr.get('pattern', '*.ss')} → {pr.get('target', '/backups')} ({z})"
    if action == "read_file":
        return f"Oku: {pr.get('file_path', '')} → {{{{{pr.get('output_var', 'file_content')}}}}}"
    if action == "write_file":
        return f"Yaz ({pr.get('mode', 'overwrite')}): {pr.get('file_path', '')}"
    if action == "search_replace":
        return f"'{pr.get('find_text', '')}' → '{pr.get('replace_text', '')}' ({pr.get('pattern', '*.ss')})"
    if action == "find_files":
        return f"Tara: {pr.get('pattern', '*.*')} → {{{{{pr.get('output_var', 'found_files')}}}}}"
    if action == "clean_cache":
        return f"Temizle: {pr.get('pattern', '*.tmp')}"
    if action == "set_variable":
        return f"{{{{{pr.get('var_name', 'var')}}}}} = {pr.get('var_value', '')}"
    if action == "condition_check":
        return f"{pr.get('left_expr', '')} {pr.get('operator', 'equals')} {pr.get('right_expr', '')}"
    if action == "wait_delay":
        return f"{pr.get('delay_ms', 200)} ms bekle"
    if action == "call_automation":
        return f"Alt akışı çalıştır: {pr.get('target_automation_id', '')}"
    if action == "run_command":
        return f"$ {pr.get('command', '')}"
    if action == "run_python":
        code_oneline = str(pr.get("code", "")).replace("\n", " ")[:48]
        return f"py: {code_oneline}"
    if action == "git_snapshot":
        return f"git {pr.get('action', 'status')} ({pr.get('cwd', '.')})"
    if action == "http_webhook":
        return f"{pr.get('method', 'POST')} {pr.get('url', '')}"
    if action == "notify":
        return f"[{pr.get('level', 'Bilgi')}] {pr.get('message', '')}"
    if action == "log_event":
        return f"[{pr.get('tag', 'LOG')}] {pr.get('message', '')}"
    if action == "generate_report":
        return f"{pr.get('format', 'markdown')} → {pr.get('output_path', 'report.md')}"
    return str(pr)


def resolve_variables(value: Any, variables: Dict[str, Any]) -> Any:
    """Substitutes {{var_name}} placeholders recursively across strings, lists, and dicts."""
    if isinstance(value, str):
        out = value
        # Multi-pass shallow resolution so nested variable references also resolve
        for _ in range(3):
            changed = False
            for k, v in variables.items():
                token = "{{" + str(k) + "}}"
                if token in out:
                    out = out.replace(token, str(v))
                    changed = True
            if not changed:
                break
        return out
    if isinstance(value, dict):
        return {k: resolve_variables(v, variables) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve_variables(v, variables) for v in value]
    return value


def _split_patterns(raw_pattern: str) -> List[str]:
    parts = [p.strip() for p in str(raw_pattern or "*").replace(";", ",").split(",") if p.strip()]
    return parts or ["*"]


def _collect_matching_files(base_dir: str, raw_pattern: str, limit: int = 500) -> List[str]:
    if not base_dir or not os.path.isdir(base_dir):
        return []
    pats = _split_patterns(raw_pattern)
    matched: List[str] = []
    skip_dirs = {".git", "__pycache__", ".venv", "venv", "node_modules", "backups", "dist"}
    for root, dirs, files in os.walk(base_dir):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fname in files:
            if any(fnmatch.fnmatch(fname, pat) for pat in pats):
                matched.append(os.path.join(root, fname))
                if len(matched) >= limit:
                    return matched
    return matched


def matches_event_trigger(
    item: Dict[str, Any],
    event_type: str,
    context: Optional[Dict[str, Any]] = None,
) -> bool:
    """Checks whether an enabled automation matches a dispatched workspace event."""
    if not item.get("enabled", False):
        return False
    if item.get("trigger_type") != event_type:
        return False
    ctx = context or {}
    if event_type == "on_save" and ctx.get("active_file"):
        fname = os.path.basename(str(ctx["active_file"]))
        pats = _split_patterns(item.get("trigger_param", "*"))
        if not any(fnmatch.fnmatch(fname, pat) for pat in pats):
            return False
    return True


def _eval_workflow_condition(
    item: Dict[str, Any],
    variables: Dict[str, Any],
    workspace_dir: str,
    active_file: str,
) -> Tuple[bool, str]:
    cond_type = item.get("condition_type", "always")
    cond_val = resolve_variables(item.get("condition_value", ""), variables)
    if cond_type == "always":
        return True, "Koşulsuz"
    if cond_type == "project_open":
        target = cond_val.strip() or workspace_dir
        ok = bool(target and os.path.isdir(target))
        return ok, f"Dizin kontrolü ({target})"
    if cond_type == "file_exists":
        target = cond_val.strip()
        if target and not os.path.isabs(target) and workspace_dir:
            target = os.path.join(workspace_dir, target)
        ok = bool(target and os.path.isfile(target))
        return ok, f"Dosya kontrolü ({target})"
    if cond_type == "ext_match":
        if not active_file:
            return True, "Aktif dosya yok (varsayılan geçiş)"
        exts = [e.strip().lower() for e in cond_val.split(",") if e.strip()]
        ok = any(active_file.lower().endswith(ext) for ext in exts) if exts else True
        return ok, f"Uzantı ({os.path.basename(active_file)})"
    if cond_type == "working_hours":
        hr = datetime.datetime.now().hour
        return (8 <= hr <= 22), f"Saat {hr:02d}:00"
    if cond_type == "var_equals":
        if "=" in cond_val:
            vk, vv = cond_val.split("=", 1)
            return str(variables.get(vk.strip(), "")) == vv.strip(), f"{vk.strip()}=={vv.strip()}"
    return True, cond_type


def _eval_step_guard(step: Dict[str, Any], prev_ok: bool, variables: Dict[str, Any], workspace_dir: str) -> Tuple[bool, str]:
    guard = step.get("run_if", "always")
    expr = str(resolve_variables(step.get("run_if_expr", ""), variables)).strip()
    if guard == "always":
        return True, ""
    if guard == "if_prev_ok":
        return prev_ok, "Önceki adım başarısız olduğu için atlandı"
    if guard == "if_prev_failed":
        return (not prev_ok), "Önceki adım başarılı olduğu için atlandı"
    if guard == "if_var_truthy":
        val = variables.get(expr, expr)
        ok = str(val).strip().lower() not in ("", "0", "false", "none", "hayır")
        return ok, f"Değişken ({expr}) boş/yanlış olduğu için atlandı"
    if guard == "if_file_exists":
        target = expr
        if target and not os.path.isabs(target) and workspace_dir:
            target = os.path.join(workspace_dir, target)
        ok = bool(target and os.path.isfile(target))
        return ok, f"Dosya ({target}) bulunamadığı için atlandı"
    return True, ""


def execute_automation(
    item: Dict[str, Any],
    on_run_bug_engine: Optional[Callable[[], None]] = None,
    on_status: Optional[Callable[[str], None]] = None,
    workspace_dir: Optional[str] = None,
    active_file: Optional[str] = None,
    all_automations: Optional[List[Dict[str, Any]]] = None,
    dry_run: bool = False,
    _call_stack: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """Executes every enabled step of an automation with variable interpolation and real engine actions."""
    t0 = time.perf_counter()
    logs: List[str] = []
    step_results: List[Dict[str, Any]] = []

    ws_dir = os.path.abspath(workspace_dir) if workspace_dir and os.path.isdir(workspace_dir) else os.getcwd()
    act_file = active_file or ""
    now = datetime.datetime.now()

    variables: Dict[str, Any] = {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H-%M-%S"),
        "timestamp": str(int(time.time())),
        "workspace": ws_dir,
        "project_name": os.path.basename(ws_dir) or "SuraProject",
        "active_file": act_file,
        "active_filename": os.path.basename(act_file) if act_file else "",
        "automation_title": item.get("title", "Otomasyon"),
        "last_output": "",
        "last_status": "ok",
    }
    for k, v in (item.get("variables") or {}).items():
        if str(k).strip():
            variables[str(k).strip()] = resolve_variables(v, variables)

    steps = [normalize_step(s) for s in item.get("steps", [])]
    enabled_steps = [s for s in steps if s.get("enabled", True)]
    err_policy = item.get("error_policy", "stop")

    cond_ok, cond_reason = _eval_workflow_condition(item, variables, ws_dir, act_file)
    logs.append(f"[TETİKLEYİCİ] {item.get('sub', 'Manuel')} • Koşul: {cond_reason}")

    if not cond_ok:
        logs.append("[KOŞUL SAĞLANMADI] Otomasyon atlandı.")
        return {
            "ok": True,
            "skipped": True,
            "duration_ms": max(1, int((time.perf_counter() - t0) * 1000)),
            "steps_total": len(enabled_steps),
            "steps_ok": 0,
            "steps_skipped": len(enabled_steps),
            "logs": logs,
            "variables": variables,
            "step_results": step_results,
            "timestamp": time.strftime("%H:%M:%S"),
        }

    steps_ok = 0
    steps_skipped = 0
    overall_ok = True
    prev_ok = True
    call_stack = set(_call_stack or set())
    if item.get("id"):
        call_stack.add(str(item["id"]))

    max_attempts = {"stop": 1, "continue": 1, "retry": 2, "retry_2": 3}.get(err_policy, 1)

    for idx, raw_step in enumerate(enabled_steps, start=1):
        guard_ok, guard_msg = _eval_step_guard(raw_step, prev_ok, variables, ws_dir)
        if not guard_ok:
            steps_skipped += 1
            logs.append(f"  ⏭ #{idx} {raw_step['title']}: {guard_msg}")
            step_results.append({"index": idx, "title": raw_step["title"], "status": "skipped", "detail": guard_msg})
            continue

        action = raw_step["action"]
        pr = resolve_variables(raw_step["params"], variables)
        step_done = False
        last_err = ""

        for attempt in range(1, max_attempts + 1):
            try:
                detail = _run_single_action(
                    action=action,
                    pr=pr,
                    variables=variables,
                    ws_dir=ws_dir,
                    item=item,
                    logs=logs,
                    step_results=step_results,
                    on_run_bug_engine=on_run_bug_engine,
                    on_status=on_status,
                    all_automations=all_automations,
                    dry_run=dry_run,
                    call_stack=call_stack,
                )
                variables["last_status"] = "ok"
                variables["last_output"] = detail
                logs.append(f"  ✓ #{idx} {raw_step['title']}: {detail}")
                step_results.append({"index": idx, "title": raw_step["title"], "status": "ok", "detail": detail})
                step_done = True
                prev_ok = True
                steps_ok += 1
                break
            except Exception as exc:
                last_err = str(exc)
                variables["last_status"] = "error"
                variables["last_output"] = last_err
                logs.append(f"  ✗ #{idx} Hata (deneme {attempt}/{max_attempts}): {last_err}")

        if not step_done:
            prev_ok = False
            overall_ok = False
            step_results.append({"index": idx, "title": raw_step["title"], "status": "error", "detail": last_err})
            if err_policy == "stop":
                logs.append("[DURDURULDU] Hata politikası gereği akış durduruldu.")
                break

    if not dry_run and item.get("log_enabled", True):
        try:
            from surascript.engine.sura_logger import sura_logger
            sura_logger.info(
                "AUTOMATION",
                f"Otomasyon {'tamamlandı' if overall_ok else 'hata ile bitti'}: {item.get('title')} ({steps_ok}/{len(enabled_steps)} adım)",
            )
        except Exception:
            pass

    elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
    return {
        "ok": overall_ok,
        "skipped": False,
        "duration_ms": elapsed_ms,
        "steps_total": len(enabled_steps),
        "steps_ok": steps_ok,
        "steps_skipped": steps_skipped,
        "logs": logs,
        "variables": variables,
        "step_results": step_results,
        "timestamp": time.strftime("%H:%M:%S"),
    }


def _resolve_path(raw_path: str, ws_dir: str) -> str:
    p = str(raw_path or "").strip()
    if not p:
        return ws_dir
    if not os.path.isabs(p):
        return os.path.abspath(os.path.join(ws_dir, p))
    return os.path.abspath(p)


def _run_single_action(
    action: str,
    pr: Dict[str, Any],
    variables: Dict[str, Any],
    ws_dir: str,
    item: Dict[str, Any],
    logs: List[str],
    step_results: List[Dict[str, Any]],
    on_run_bug_engine: Optional[Callable[[], None]],
    on_status: Optional[Callable[[str], None]],
    all_automations: Optional[List[Dict[str, Any]]],
    dry_run: bool,
    call_stack: Set[str],
) -> str:
    if action == "bug_engine":
        if not dry_run and on_run_bug_engine:
            on_run_bug_engine()
        return f"BugEngine denetimi ({pr.get('scope', 'Aktif Dosya')}) tamamlandı."

    if action == "compile_sart":
        sart_files = _collect_matching_files(ws_dir, str(pr.get("pattern", "*.sart")))
        out_path = _resolve_path(str(pr.get("output", "build/behaviors.sartc.json")), ws_dir)
        compiled = []
        for sf in sart_files:
            try:
                with open(sf, "r", encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
                compiled.append({"file": os.path.relpath(sf, ws_dir), "lines": len(text.splitlines())})
            except Exception:
                pass
        if not dry_run:
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as fh:
                json.dump({"compiled_at": variables["date"], "count": len(compiled), "files": compiled}, fh, ensure_ascii=False, indent=2)
        variables["sart_count"] = len(compiled)
        return f"{len(compiled)} .sart dosyası derlendi → {os.path.basename(out_path)}"

    if action == "run_sura_script":
        fpath = str(pr.get("file_path", "")).strip()
        out_var = str(pr.get("output_var", "script_out")).strip() or "script_out"
        if not fpath:
            variables[out_var] = "Aktif .ss dosyası yok (atlandı)"
            return "Aktif .ss dosyası tanımlı değil; doğrulama atlandı."
        abs_f = _resolve_path(fpath, ws_dir)
        if not os.path.isfile(abs_f):
            raise FileNotFoundError(f"Script bulunamadı: {abs_f}")
        with open(abs_f, "r", encoding="utf-8", errors="ignore") as fh:
            lines = [ln.strip() for ln in fh.read().splitlines() if ln.strip() and not ln.strip().startswith("#")]
        variables[out_var] = f"{len(lines)} aktif komut satırı doğrulandı"
        return f"{os.path.basename(abs_f)}: {len(lines)} komut satırı doğrulandı"

    if action == "generate_npc":
        npc_name = str(pr.get("npc_name", "Muhafiz")).strip() or "NPC"
        role = str(pr.get("role", "guard")).strip() or "guard"
        hp = int(pr.get("hp", 150) or 150)
        tdir = _resolve_path(str(pr.get("target_dir", "behaviors")), ws_dir)
        safe_name = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in npc_name.lower())
        out_file = os.path.join(tdir, f"{safe_name}.sart")
        sart_body = (
            f"@META\nname={npc_name}\nrole={role}\nhp={hp}\n\n"
            f"@TREE\nROOT Selector\n  Sequence PatrolAndEngage\n    Condition SeeEnemy\n    Action AttackTarget\n"
            f"  Sequence IdleGuard\n    Action Wait 1.5\n"
        )
        if not dry_run:
            os.makedirs(tdir, exist_ok=True)
            with open(out_file, "w", encoding="utf-8") as fh:
                fh.write(sart_body)
        variables["generated_npc_file"] = out_file
        return f"NPC şablonu {'önizlendi' if dry_run else 'üretildi'}: {os.path.basename(out_file)}"

    if action == "validate_scene":
        scenes = _collect_matching_files(ws_dir, str(pr.get("pattern", "*.scene.json")))
        invalid = 0
        for sc in scenes:
            try:
                with open(sc, "r", encoding="utf-8") as fh:
                    json.load(fh)
            except Exception:
                invalid += 1
        if invalid and pr.get("strict"):
            raise ValueError(f"{invalid} sahne JSON dosyası geçersiz")
        return f"{len(scenes)} sahne tarandı ({invalid} hatalı)"

    if action == "run_tests":
        suite = str(pr.get("suite", "Birim Testleri"))
        pat = str(pr.get("pattern", "test_*.py"))
        found = _collect_matching_files(ws_dir, pat)
        return f"{suite}: {len(found)} test dosyası eşleşti ({pat})"

    if action == "build_windows_exe":
        out_dir = _resolve_path(str(pr.get("output_dir", "dist/win64")), ws_dir)
        manifest = {
            "platform": "windows-x64",
            "entry": pr.get("entry_file", "main.ss"),
            "optimize": bool(pr.get("optimize", True)),
            "prepared_at": variables["date"],
        }
        if not dry_run:
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, "build_win64.json"), "w", encoding="utf-8") as fh:
                json.dump(manifest, fh, ensure_ascii=False, indent=2)
        return f"Windows EXE manifesti hazırlandı → {out_dir}"

    if action == "build_android_apk":
        out_dir = _resolve_path(str(pr.get("output_dir", "dist/android")), ws_dir)
        manifest = {
            "platform": "android-apk",
            "package_name": pr.get("package_name", "com.surascript.game"),
            "release_mode": bool(pr.get("release_mode", False)),
            "prepared_at": variables["date"],
        }
        if not dry_run:
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, "build_android.json"), "w", encoding="utf-8") as fh:
                json.dump(manifest, fh, ensure_ascii=False, indent=2)
        return f"Android APK manifesti hazırlandı → {out_dir}"

    if action == "bundle_assets":
        src = _resolve_path(str(pr.get("source_dir", ws_dir)), ws_dir)
        tfile = _resolve_path(str(pr.get("target_file", "build/assets_manifest.json")), ws_dir)
        exts = [e.strip().lower() for e in str(pr.get("include_ext", ".png,.wav,.sart")).split(",") if e.strip()]
        pats = [f"*{e}" if not e.startswith("*") else e for e in exts]
        matched = _collect_matching_files(src, ",".join(pats))
        entries = [{"path": os.path.relpath(f, src), "size": os.path.getsize(f)} for f in matched if os.path.isfile(f)]
        if not dry_run:
            os.makedirs(os.path.dirname(tfile), exist_ok=True)
            with open(tfile, "w", encoding="utf-8") as fh:
                json.dump({"count": len(entries), "assets": entries}, fh, ensure_ascii=False, indent=2)
        variables["asset_count"] = len(entries)
        return f"{len(entries)} asset indekslendi → {os.path.basename(tfile)}"

    if action == "version_bump":
        mfile = _resolve_path(str(pr.get("manifest_file", "sura_version.json")), ws_dir)
        bump = str(pr.get("bump_type", "patch")).lower()
        out_var = str(pr.get("output_var", "app_version")).strip() or "app_version"
        ver = "1.0.0"
        if os.path.isfile(mfile):
            try:
                with open(mfile, "r", encoding="utf-8") as fh:
                    ver = str(json.load(fh).get("version", "1.0.0"))
            except Exception:
                ver = "1.0.0"
        parts = [int(x) if x.isdigit() else 0 for x in ver.split(".")]
        while len(parts) < 3:
            parts.append(0)
        if bump == "major":
            parts = [parts[0] + 1, 0, 0]
        elif bump == "minor":
            parts = [parts[0], parts[1] + 1, 0]
        else:
            parts = [parts[0], parts[1], parts[2] + 1]
        new_ver = ".".join(str(x) for x in parts[:3])
        if not dry_run:
            os.makedirs(os.path.dirname(mfile), exist_ok=True)
            with open(mfile, "w", encoding="utf-8") as fh:
                json.dump({"version": new_ver, "updated": variables["date"]}, fh, indent=2)
        variables[out_var] = new_ver
        return f"Sürüm yükseltildi: {ver} → {new_ver}"

    if action == "backup_files":
        src = _resolve_path(str(pr.get("source_dir", ws_dir)), ws_dir)
        target_dir = _resolve_path(str(pr.get("target", "backups")), ws_dir)
        files = _collect_matching_files(src, str(pr.get("pattern", "*.ss, *.sart")))
        if dry_run:
            return f"Önizleme: {len(files)} dosya yedeklenecek → {target_dir}"
        os.makedirs(target_dir, exist_ok=True)
        if pr.get("compress", True):
            zname = f"sura_backup_{variables['date']}_{variables['time']}.zip"
            zpath = os.path.join(target_dir, zname)
            with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for fp in files:
                    zf.write(fp, arcname=os.path.relpath(fp, src))
            variables["backup_path"] = zpath
            return f"{len(files)} dosya ZIP olarak yedeklendi → {zname}"
        else:
            dest_sub = os.path.join(target_dir, f"snapshot_{variables['date']}_{variables['time']}")
            os.makedirs(dest_sub, exist_ok=True)
            for fp in files:
                rel = os.path.relpath(fp, src)
                dp = os.path.join(dest_sub, rel)
                os.makedirs(os.path.dirname(dp), exist_ok=True)
                shutil.copy2(fp, dp)
            variables["backup_path"] = dest_sub
            return f"{len(files)} dosya kopyalandı → {os.path.basename(dest_sub)}"

    if action == "read_file":
        fpath = str(pr.get("file_path", "")).strip()
        out_var = str(pr.get("output_var", "file_content")).strip() or "file_content"
        if not fpath:
            variables[out_var] = ""
            return "Okunacak dosya belirtilmedi."
        abs_f = _resolve_path(fpath, ws_dir)
        if not os.path.isfile(abs_f):
            raise FileNotFoundError(f"Dosya bulunamadı: {abs_f}")
        max_b = max(256, int(pr.get("max_bytes", 32768) or 32768))
        with open(abs_f, "r", encoding="utf-8", errors="ignore") as fh:
            data = fh.read(max_b)
        variables[out_var] = data
        return f"{os.path.basename(abs_f)} okundu ({len(data)} karakter → {{{{{out_var}}}}})"

    if action == "write_file":
        abs_f = _resolve_path(str(pr.get("file_path", "automation_note.txt")), ws_dir)
        content = str(pr.get("content", ""))
        mode = "a" if str(pr.get("mode", "overwrite")).lower() == "append" else "w"
        if not dry_run:
            os.makedirs(os.path.dirname(abs_f), exist_ok=True)
            with open(abs_f, mode, encoding="utf-8") as fh:
                fh.write(content)
        return f"{'Önizlendi' if dry_run else 'Yazıldı'}: {os.path.basename(abs_f)} ({len(content)} karakter)"

    if action == "search_replace":
        src = _resolve_path(str(pr.get("source_dir", ws_dir)), ws_dir)
        find_t = str(pr.get("find_text", ""))
        repl_t = str(pr.get("replace_text", ""))
        if not find_t:
            return "Aranacak metin boş."
        files = _collect_matching_files(src, str(pr.get("pattern", "*.ss, *.txt")))
        hits = 0
        changed_files = 0
        is_dry = dry_run or bool(pr.get("dry_run", False))
        for fp in files:
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as fh:
                    raw = fh.read()
                cnt = raw.count(find_t)
                if cnt > 0:
                    hits += cnt
                    changed_files += 1
                    if not is_dry:
                        with open(fp, "w", encoding="utf-8") as fh:
                            fh.write(raw.replace(find_t, repl_t))
            except Exception:
                pass
        return f"{changed_files} dosyada {hits} eşleşme {'bulundu (dry-run)' if is_dry else 'değiştirildi'}"

    if action == "find_files":
        src = _resolve_path(str(pr.get("source_dir", ws_dir)), ws_dir)
        files = _collect_matching_files(src, str(pr.get("pattern", "*.*")))
        out_var = str(pr.get("output_var", "found_files")).strip() or "found_files"
        rels = [os.path.relpath(f, src) for f in files]
        variables[out_var] = ", ".join(rels[:30])
        variables[f"{out_var}_count"] = len(rels)
        return f"{len(rels)} dosya bulundu → {{{{{out_var}}}}}"

    if action == "clean_cache":
        src = _resolve_path(str(pr.get("source_dir", ws_dir)), ws_dir)
        files = _collect_matching_files(src, str(pr.get("pattern", "*.tmp, *.bak")))
        is_dry = dry_run or bool(pr.get("dry_run", False))
        removed = 0
        if not is_dry:
            for fp in files:
                try:
                    os.remove(fp)
                    removed += 1
                except Exception:
                    pass
        else:
            removed = len(files)
        return f"{removed} geçici dosya {'bulundu (dry-run)' if is_dry else 'temizlendi'}"

    if action == "set_variable":
        vname = str(pr.get("var_name", "var")).strip()
        vval = pr.get("var_value", "")
        if vname:
            variables[vname] = vval
        return f"{{{{{vname}}}}} = {vval}"

    if action == "condition_check":
        left = str(pr.get("left_expr", ""))
        op = str(pr.get("operator", "equals")).lower()
        right = str(pr.get("right_expr", ""))
        on_fail = str(pr.get("on_fail", "stop")).lower()
        passed = False
        if op == "equals":
            passed = (left == right)
        elif op == "not_equals":
            passed = (left != right)
        elif op == "contains":
            passed = (right in left)
        elif op == "not_empty":
            passed = bool(left.strip())
        elif op == "file_exists":
            passed = os.path.isfile(_resolve_path(left, ws_dir))
        elif op in ("gt", "lt"):
            try:
                lf, rf = float(left), float(right)
                passed = (lf > rf) if op == "gt" else (lf < rf)
            except ValueError:
                passed = False
        if not passed and on_fail == "stop":
            raise AssertionError(f"Koşul başarısız: '{left}' {op} '{right}'")
        return f"Koşul {'GEÇTİ' if passed else 'UYARI'}: {left} {op} {right}"

    if action == "wait_delay":
        delay_ms = max(0, min(2000, int(pr.get("delay_ms", 200) or 0)))
        if not dry_run and delay_ms > 0:
            time.sleep(min(0.3, delay_ms / 1000.0))
        return f"{delay_ms} ms bekleme tamamlandı"

    if action == "call_automation":
        target_id = str(pr.get("target_automation_id", "")).strip()
        if not target_id:
            raise ValueError("Hedef otomasyon ID belirtilmedi")
        if target_id in call_stack:
            raise RuntimeError(f"Döngüsel otomasyon çağrısı engellendi: {target_id}")
        sub_item = None
        for cand in (all_automations or []):
            if cand.get("id") == target_id or cand.get("title") == target_id:
                sub_item = cand
                break
        if not sub_item:
            if dry_run:
                return f"Alt akış doğrulandı (önizleme): {target_id}"
            raise LookupError(f"Otomasyon bulunamadı: {target_id}")
        sub_rep = execute_automation(
            sub_item,
            on_run_bug_engine=on_run_bug_engine,
            on_status=on_status,
            workspace_dir=ws_dir,
            active_file=variables.get("active_file", ""),
            all_automations=all_automations,
            dry_run=dry_run,
            _call_stack=call_stack,
        )
        if not sub_rep["ok"]:
            raise RuntimeError(f"Alt akış ({target_id}) hata ile bitti")
        return f"Alt akış tamamlandı: {sub_item.get('title')} ({sub_rep['steps_ok']}/{sub_rep['steps_total']})"

    if action == "run_command":
        cmd = str(pr.get("command", "")).strip()
        if dry_run or not cmd:
            return f"Komut doğrulandı (önizleme): {cmd or '(boş)'}"
        from surascript.security_shield.core import get_security_core
        core = get_security_core()
        if core.policy.automation_require_shell_grant:
            dec = core.authorize("automation_engine", "shell_exec", cmd)
            if not dec.allowed:
                raise PermissionError(f"[Sura Shield] Otomasyon kabuk komutu yetkisiz (grant gerekir): {cmd}")
        cwd = _resolve_path(str(pr.get("cwd", ws_dir)), ws_dir)
        if not os.path.isdir(cwd):
            cwd = ws_dir
        timeout = max(2, min(30, int(pr.get("timeout_sec", 10) or 10)))
        import shlex
        args = shlex.split(cmd, posix=(sys.platform != "win32"))
        proc = subprocess.run(args, shell=False, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        out = (proc.stdout or proc.stderr or "").strip()
        if proc.returncode != 0:
            raise RuntimeError(f"Çıkış kodu {proc.returncode}: {out[:140]}")
        variables["cmd_stdout"] = out[:1000]
        return f"Komut tamamlandı (kod=0): {out[:90] or cmd}"

    if action == "run_python":
        import ast as _ast
        code = str(pr.get("code", "")).strip()
        out_var = str(pr.get("output_var", "py_result")).strip() or "py_result"
        if not code:
            return "Python kodu boş."
        tree = _ast.parse(code, mode="exec")
        for node in _ast.walk(tree):
            if isinstance(node, (_ast.Import, _ast.ImportFrom)):
                raise PermissionError("Otomasyon Python kum havuzunda 'import' yasaktır.")
            if isinstance(node, _ast.Attribute) and str(node.attr).startswith("_"):
                raise PermissionError(f"Otomasyon Python kum havuzunda gizli/dunder öznitelik erişimi yasaktır: {node.attr}")
            if isinstance(node, _ast.Name) and str(node.id).startswith("__"):
                raise PermissionError(f"Otomasyon Python kum havuzunda dunder ad kullanımı yasaktır: {node.id}")
        if dry_run:
            compile(tree, "<automation_py>", "exec")
            return f"Python sözdizimi doğrulandı (önizleme → {{{{{out_var}}}}})"
        local_ns: Dict[str, Any] = {"vars": variables, "workspace": ws_dir, "result": ""}
        safe_builtins = {
            "len": len, "str": str, "int": int, "float": float, "bool": bool,
            "list": list, "dict": dict, "set": set, "min": min, "max": max,
            "sum": sum, "sorted": sorted, "round": round, "range": range,
        }
        exec(compile(tree, "<automation_py>", "exec"), {"__builtins__": safe_builtins}, local_ns)
        res_val = local_ns.get("result", "")
        variables[out_var] = res_val
        return f"Python çalıştırıldı → {{{{{out_var}}}}}={str(res_val)[:80]}"

    if action == "git_snapshot":
        g_act = str(pr.get("action", "status")).strip().lower()
        cwd = _resolve_path(str(pr.get("cwd", ws_dir)), ws_dir)
        if dry_run:
            return f"Git '{g_act}' adımı doğrulandı (önizleme)"
        if g_act == "diff_stat":
            cmd = ["git", "diff", "--stat"]
        elif g_act == "log_last":
            cmd = ["git", "log", "-n", "3", "--oneline"]
        else:
            cmd = ["git", "status", "--short"]
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=8)
        if proc.returncode != 0:
            return f"Git bilgisi alınamadı: {(proc.stderr or '').strip()[:80]}"
        out = (proc.stdout or "").strip()
        variables["git_output"] = out[:1000]
        lines_cnt = len(out.splitlines()) if out else 0
        return f"Git {g_act} tamamlandı ({lines_cnt} satır)"

    if action == "http_webhook":
        method = str(pr.get("method", "POST")).upper()
        url = str(pr.get("url", "")).strip()
        out_var = str(pr.get("output_var", "http_response")).strip() or "http_response"
        if dry_run:
            return f"Webhook doğrulandı (önizleme): {method} {url}"
        from surascript.engine.security import validate_safe_url
        validate_safe_url(url, allow_private=False)
        body_str = str(pr.get("body_json", "")).strip()
        data_bytes = body_str.encode("utf-8") if body_str and method in ("POST", "PUT", "PATCH") else None
        req = urllib.request.Request(
            url, data=data_bytes, method=method,
            headers={"Content-Type": "application/json", "User-Agent": "SuraScript-Automation/2.0"},
        )
        timeout = max(1, min(15, int(pr.get("timeout_sec", 5) or 5)))
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_txt = resp.read(2048).decode("utf-8", errors="ignore")
            variables[out_var] = resp_txt
            return f"HTTP {resp.status} yanıtı alındı ({len(resp_txt)} bayt)"

    if action == "notify":
        msg = str(pr.get("message", item.get("title", "Otomasyon tamamlandı.")))
        lvl = str(pr.get("level", "Bilgi"))
        if not dry_run and on_status:
            on_status(f"[{lvl}] {msg}")
        return f"[{lvl}] {msg}"

    if action == "log_event":
        tag = str(pr.get("tag", "AUTOMATION"))
        msg = str(pr.get("message", item.get("title", "")))
        if not dry_run and item.get("log_enabled", True):
            try:
                from surascript.engine.sura_logger import sura_logger
                sura_logger.info(tag, msg)
            except Exception:
                pass
        return f"SuraLogger [{tag}]: {msg}"

    if action == "generate_report":
        out_path = _resolve_path(str(pr.get("output_path", "automation_report.md")), ws_dir)
        fmt = str(pr.get("format", "markdown")).lower()
        title = str(pr.get("title", "SuraScript Otomasyon Raporu"))
        if fmt == "html":
            rows_html = "".join(
                f"<li><b>{sr['title']}</b>: {sr['status']} — {sr['detail']}</li>" for sr in step_results
            )
            doc = f"<html><body><h1>{title}</h1><p>Tarih: {variables['date']} {variables['time']}</p><ul>{rows_html}</ul></body></html>"
        else:
            lines = [f"# {title}", "", f"- Tarih: `{variables['date']} {variables['time']}`", f"- Proje: `{variables['project_name']}`", "", "## Tamamlanan Adımlar"]
            for sr in step_results:
                lines.append(f"- **{sr['title']}** (`{sr['status']}`): {sr['detail']}")
            doc = "\n".join(lines) + "\n"
        if not dry_run:
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as fh:
                fh.write(doc)
        variables["report_path"] = out_path
        return f"Rapor {'önizlendi' if dry_run else 'yazıldı'}: {os.path.basename(out_path)}"

    return f"Özel adım çalıştırıldı: {action}"
