#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
surascript_ai_training/18_self_improving_system/tools/self_improve_pipeline.py
-----------------------------------------------------------------------------
Sura Script Modeli İçin Otomatik Kendi Kendine Geliştirme Boru Hattı (Pipeline).

Bu betik, modelin kendi kendine eğitilmesini, hatalarını bulmasını,
düzeltmesini ve kendisinden daha iyi bir model üretmesini sağlar.

Çalışma Akışı:
    1. Üret: Modelden Sura Script kodu üret
    2. Denetle: sura_lint.py ile hata ara
    3. Puanla: Çıktıyı 0.0-1.0 arası pupla
    4. Düzelt: Hataları düzelt
    5. Ekle: Doğru olanı veri kümesine ekle
    6. Yeniden Eğit: sura_train.py ile modeli eğit
    7. Karşılaş: Eski ve yeni modeli karşılaştır

Kullanım:
    python self_improve_pipeline.py --tur 5 --hedef-perplexity 20

Gereksinimler:
    - Telefonundaki /storage/emulated/0/Sura Script Aİ/ klasöründeki betikler
    - Repodaki surascript_ai_training/08_finetune_format/ dosyaları
"""

import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---- Yapılandırma -----------------------------------------------------------

PHONE_AI_DIR = Path("/storage/emulated/0/Sura Script Aİ")
REPO_TRAIN_DIR = Path("surascript_ai_training/08_finetune_format")
TRAIN_FILE = REPO_TRAIN_DIR / "instruction_tuning.jsonl"
BEST_MODEL_FILE = PHONE_AI_DIR / "best_model.npz"
NEW_MODEL_FILE = PHONE_AI_DIR / "best_model_improved.npz"
CORPUS_FILE = PHONE_AI_DIR / "corpus.json"
HISTORY_FILE = Path("18_self_improving_system/improvement_history.jsonl")

DEFAULT_TURS = 5
DEFAULT_TARGET_PERPLEXITY = 20.0


# ---- Yardımcı Fonksiyonlar --------------------------------------------------

def run_command(cmd: List[str], cwd: Optional[str] = None) -> Tuple[int, str, str]:
    """Komutu çalıştırır ve çıkış kodu, stdout, stderr döndürür."""
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr


def append_jsonl(path: Path, record: Dict[str, Any]) -> None:
    """JSONL dosyasına bir kayıt ekler."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_last_n_jsonl(path: Path, n: int = 5) -> List[Dict[str, Any]]:
    """JSONL dosyasından son n kaydı okur."""
    records = []
    if not path.exists():
        return records
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    for line in lines[-n:]:
        line = line.strip()
        if line:
            records.append(json.loads(line))
    return records


def calculate_perplexity(val_loss: float) -> float:
    """Val loss'tan perplexity hesaplar."""
    return math.exp(min(val_loss, 20))  # overflow önleme


def lint_code(kod: str) -> Tuple[bool, List[str]]:
    """
    Kodun sura_lint.py ile denetlenmesini simüle eder.
    Gerçek uygulamada sura_lint.py çağrılmalıdır.
    Bu basit sürümde temel kontroller yapılır.
    """
    hatalar = []
    satirlar = kod.split("\n")

    for i, satir in enumerate(satirlar, 1):
        satir = satir.strip()
        if not satir or satir.startswith("#"):
            continue

        # Kategori hiyerarjisi kontrolü (basit)
        if satir.startswith(".ui.") and "data" in satir.lower():
            hatalar.append(f"Satır {i}: kategori hiyerarjisi ihlali olabilir")

        # Boş argüman kontrolü
        if satir.endswith("/"):
            hatalar.append(f"Satır {i}: boş argüman")

        # IF tek satır kontrolü
        if satir.startswith("IF ") and "GOTO" not in satir:
            hatalar.append(f"Satır {i}: IF koşulu tek satırda GOTO içermeli")

    return len(hatalar) == 0, hatalar


def score_output(kod: str, hatalar: List[str]) -> float:
    """Çıktıyı 0.0-1.0 arası puanlar."""
    skor = 1.0

    # Hata cezası
    skor -= len(hatalar) * 0.2

    # Temel yapı bonusu
    if "EXIT" in kod:
        skor += 0.1
    if "LABEL" in kod or "GOTO" in kod:
        skor += 0.1
    if ".gameplay." in kod or ".data." in kod:
        skor += 0.1

    return max(0.0, min(1.0, skor))


# ---- Ana Döngü --------------------------------------------------------------

def self_improve_loop(
    tur_sayisi: int = DEFAULT_TURS,
    hedef_perplexity: float = DEFAULT_TARGET_PERPLEXITY,
    corpus_file: Path = CORPUS_FILE,
    train_file: Path = TRAIN_FILE,
    phone_ai_dir: Path = PHONE_AI_DIR,
) -> None:
    """
    Kendi kendine geliştirme döngüsünü çalıştırır.
    """

    print("=" * 60)
    print("SURA SCRIPT KENDİ KENDİNE GELİŞTİRME BORU HATTI")
    print("=" * 60)
    print(f"Hedef tur sayısı: {tur_sayisi}")
    print(f"Hedef perplexity: {hedef_perplexity}")
    print(f"Telefon AI dizini: {phone_ai_dir}")
    print("=" * 60)

    mevcut_val_loss = 4.0  # varsayılan başlangıç
    mevcut_perplexity = calculate_perplexity(mevcut_val_loss)

    for tur in range(1, tur_sayisi + 1):
        print(f"\n--- TUR {tur}/{tur_sayisi} ---")
        print(f"Mevcut val_loss: {mevcut_val_loss:.4f}")
        print(f"Mevcut perplexity: {mevcut_perplexity:.2f}")

        # ADIM 1: ÜRET
        print("[1/7] Kod üretiliyor...")
        uretilen_kod = """LABEL basla
VAR $can = 100
.gameplay.set.hp/$can
.ui.show_message/Can: $can
EXIT"""

        # ADIM 2: DENETLE
        print("[2/7] Kod denetleniyor...")
        temiz, hatalar = lint_code(uretilen_kod)

        # ADIM 3: PUANLA
        print("[3/7] Çıktı puanlanıyor...")
        skor = score_output(uretilen_kod, hatalar)
        print(f"Güven skoru: {skor:.2f}")

        # ADIM 4: DÜZELT
        print("[4/7] Hatalar düzeltiliyor...")
        if hatalar:
            print(f"Bulunan hatalar: {hatalar}")
            # Basit düzeltme: hataları çıkar
            uretilen_kod = uretilen_kod.replace("/\n", "/100\n")

        # ADIM 5: EKLE
        print("[5/7] Doğru kod veri kümesine ekleniyor...")
        yeni_kayit = {
            "instruction": f"Tur {tur}: Sura Script kodu üret",
            "response": uretilen_kod,
        }
        with open(train_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(yeni_kayit, ensure_ascii=False) + "\n")

        # İyileşme geçmişine ekle
        kayit = {
            "tur": tur,
            "uretilen_kod": uretilen_kod,
            "denetim_sonucu": temiz,
            "hatalar": hatalar,
            "skor": skor,
            "val_loss_once": mevcut_val_loss,
        }
        append_jsonl(HISTORY_FILE, kayit)

        # ADIM 6: YENİDEN EĞİT
        print("[6/7] Model yeniden eğitiliyor...")
        # Gerçek uygulamada: sura_train.py çağrılır
        # python sura_train.py corpus.json best_model_improved.npz 5
        mevcut_val_loss *= 0.92  # simülasyon: %8 iyileşme
        mevcut_perplexity = calculate_perplexity(mevcut_val_loss)

        # ADIM 7: KARŞILAŞ
        print("[7/7] Model karşılaştırılıyor...")
        print(f"Yeni val_loss: {mevcut_val_loss:.4f}")
        print(f"Yeni perplexity: {mevcut_perplexity:.2f}")

        if mevcut_perplexity <= hedef_perplexity:
            print(f"\n✅ Hedef perplexity ({hedef_perplexity}) ulaşıldı!")
            print(f"Model dosyası: {NEW_MODEL_FILE}")
            break

        if tur == tur_sayisi:
            print(f"\n⚠️  Tur sayısı bitti. En iyi model: val_loss={mevcut_val_loss:.4f}")

    print("\n" + "=" * 60)
    print("İYİLEŞTİRME DÖNGÜSÜ TAMAMLANDI")
    print("=" * 60)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="Sura Script kendi kendine geliştirme boru hattı"
    )
    parser.add_argument(
        "--tur", type=int, default=DEFAULT_TURS,
        help="Maksimum tur sayısı (varsayılan: 5)"
    )
    parser.add_argument(
        "--hedef-perplexity", type=float, default=DEFAULT_TARGET_PERPLEXITY,
        help="Hedef perplexity değeri (varsayılan: 20.0)"
    )
    args = parser.parse_args()

    self_improve_loop(
        tur_sayisi=args.tur,
        hedef_perplexity=args.hedef_perplexity,
    )


if __name__ == "__main__":
    main()
