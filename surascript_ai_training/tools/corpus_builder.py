#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
surascript_ai_training/tools/corpus_builder.py
----------------------------------------------
Sura Script AI eğitim korusu derleyicisi.

Repodaki Sura Script kaynak kodundan (ve opsiyonel olarak telefondaki mevcut
kaynaklardan) metin okur, karakter sözlüğü kurar ve %80 eğitim / %20 doğrulama
olarak ayırıp corpus.json dosyasına kaydeder.

Çıktı, telefondaki mevcut Sura Script AI kurulumu
(/storage/emulated/0/Sura Script Aİ/) ile uyumludur: sura_train.py,
sura_model.py, sura_generate.py ile doğrudan kullanılabilir.

Kullanım:
    python3 corpus_builder.py [cikti_dosyasi.json]

Varsayılan çıkış: surascript_ai_training/08_finetune_format/corpus.json
"""

import json
import os
import sys
from pathlib import Path

# --- Yapılandırma -----------------------------------------------------------

# Depodaki Sura Script kaynak dizinleri (eğitim kaynağı)
CORPUS_DIRS = [
    "surascript",            # ana motor paketi (komutlar, renderer, runner, suragl, engine2d, engine2d_pro, ...)
    "config",                # ayarlar
    "tests",                 # test dosyaları (örnek kod içerebilir)
    "examples",              # örnekler
    "scripts",               # betikler
    "docs",                  # belgeler
    "surascript_ai_training", # kendi eğitim veri kümesi (döngüsel iyileşme)
]

# Opsiyonel: telefon üzerindeki mevcut Sura Script AI ortamı.
# Bu klasör varsa corpus'a eklenir (büyük olabilir; corpus_chunk dosyaları hariç tutulur).
PHONE_AI_DIR = "/storage/emulated/0/Sura Script Aİ"
PHONE_AI_INCLUDE = False  # True yaparsak telefon corpus'u da dahil edilir

# Çıktı dosyası
DEFAULT_OUTPUT = "surascript_ai_training/08_finetune_format/corpus.json"

# Desteklenen dosya uzantıları
EXTENSIONS = (
    ".ss", ".txt", ".md",
    ".py", ".json",
    ".sart", ".sproj", ".sreplay", ".sprof", ".strace",
    ".sdiag", ".sbench", ".sassert", ".ssnap",
    ".zig", ".c", ".h",
)

# Yaratıcı bilgisi (modelin bildiği sabit metin)
CREATOR_INFO = """===== YARATICI BILGILERI =====
Bu modelin yaraticısı Supra'dır.
Supra, SuraScript oyun motorunun ve bu dil modelinin sahibidir.
Model, Supra tarafından eğitilmiştir ve Supra'nın talimatları ile çalışmaktadır.
Yaraticı: Supra
Rol: SuraScript Yaratıcı & Geliştirici
===============================

"""

# Eğitim / doğrulama oranı
TRAIN_RATIO = 0.8


def find_files(root_dir):
    """root_dir altındaki tüm desteklenen dosya yollarını döndürür."""
    found = []
    for dirpath, _dirs, files in os.walk(root_dir):
        for fname in files:
            if fname.lower().endswith(EXTENSIONS):
                found.append(os.path.join(dirpath, fname))
    return found


def clean_text(text):
    """Metni temizler (satır sonlarını normalize eder, kontrol karakterlerini kaldırır)."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text


def build_corpus(corpus_dirs, output_file):
    """Tüm kaynak dizinlerden korusu derler ve corpus.json olarak kaydeder."""
    all_files = []
    parts = []

    # Telefon AI ortamını opsiyonel olarak ekle
    effective_dirs = list(corpus_dirs)
    if PHONE_AI_INCLUDE and os.path.isdir(PHONE_AI_DIR):
        effective_dirs.append(PHONE_AI_DIR)

    for cd in effective_dirs:
        if not os.path.isdir(cd):
            print(f"[UYARI] Klasör bulunamadı, atlanıyor: {cd}")
            continue
        files = find_files(cd)
        all_files.extend(files)
        for path in files:
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()
            except OSError as exc:
                print(f"[UYARI] Okunamadı: {path} -> {exc}")
                continue
            header = f"\n\n===== DOSYA: {path} =====\n\n"
            parts.append(header + clean_text(text))

    if not all_files:
        print("[HATA] Hiçbir kaynak dosya bulunamadı.")
        return False

    full_text = CREATOR_INFO + "\n".join(parts)

    # Karakter sözlüğü (stoi / itos)
    chars = sorted(set(full_text))
    stoi = {ch: i for i, ch in enumerate(chars)}
    itos = {i: ch for i, ch in enumerate(chars)}

    # %80 eğitim / %20 doğrulama ayırı (karakter bazlı)
    n = len(full_text)
    split = int(n * TRAIN_RATIO)
    train_text = full_text[:split]
    val_text = full_text[split:]

    corpus = {
        "source_dirs": [cd for cd in effective_dirs if os.path.isdir(cd)],
        "files": all_files,
        "file_count": len(all_files),
        "total_chars": n,
        "vocab_size": len(chars),
        "chars": chars,
        "stoi": stoi,
        "itos": itos,
        "train": train_text,
        "val": val_text,
        "train_chars": len(train_text),
        "val_chars": len(val_text),
    }

    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False, indent=2)

    print(f"[OK] Kaynak klasör sayısı: {len(corpus['source_dirs'])}")
    print(f"[OK] Dosya sayısı        : {len(all_files)}")
    print(f"[OK] Toplam karakter     : {n:,}")
    print(f"[OK] Sözlük boyutu       : {len(chars)}")
    print(f"[OK] Eğitim karakter     : {len(train_text):,}  (%80)")
    print(f"[OK] Doğrulama karakter  : {len(val_text):,}  (%20)")
    print(f"[OK] Çıktı dosyası       : {output_file}")
    return True


if __name__ == "__main__":
    output = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUTPUT
    ok = build_corpus(CORPUS_DIRS, output)
    if not ok:
        raise SystemExit(1)
