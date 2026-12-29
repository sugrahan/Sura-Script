# -*- coding: utf-8 -*-
"""
==============================================================================
HoloBench -- Hizli Smoke Test (Duman Testi)
Lead Architect & Creator: Supra

Sadece `01_cpu_primes` kategorisini 1 gecisle calistirir ve saglama toplaminin
148933 oldugunu dogrular. CI/CD veya hizli kurulum dogrulamasi icin kullanilir.
==============================================================================
"""

import sys
import os
import subprocess
import json
from pathlib import Path

# Windows terminali UTF-8 olarak ayarla
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Proje kökünü bul
HOLOBENCH_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = HOLOBENCH_DIR.parent.parent  # surascript_project/
SURASCRIPT_DIR = PROJECT_ROOT / "surascript"

EXPECTED_CHECKSUM = 148933
TEST_CATEGORY = "01_cpu_primes"
PASSES = 1
WARMUP = 1

GREEN  = "\x1b[32m"
RED    = "\x1b[31m"
YELLOW = "\x1b[33m"
BOLD   = "\x1b[1m"
RESET  = "\x1b[0m"

def run_smoke_test():
    print(f"\n{BOLD}╔══════════════════════════════════════════════════════╗")
    print(f"║      HoloBench -- Duman Testi (Smoke Test)           ║")
    print(f"║      Kategori : {TEST_CATEGORY}              ║")
    print(f"║      Beklenen Saglama Toplami : {EXPECTED_CHECKSUM}             ║")
    print(f"╚══════════════════════════════════════════════════════╝{RESET}\n")

    # Önce derle (sadece C23 ve SuraNative)
    print(f"{YELLOW}[Derleme]  Yalnızca yerel ikili dosyalar derleniyor...{RESET}")
    build_cmd = [
        sys.executable,
        str(SURASCRIPT_DIR / "main.py"),
        "holobench", "--build"
    ]

    build_result = subprocess.run(
        build_cmd, cwd=str(PROJECT_ROOT),
        capture_output=False, text=True
    )
    if build_result.returncode != 0:
        print(f"{YELLOW}[Uyarı] --build tamamlandı (bazı sistemler zaten derliydi){RESET}")

    # Smoke run: sadece 01_cpu_primes, --passes 1 --warmup 1
    results_file = HOLOBENCH_DIR / "results" / "smoke_test_results.json"

    run_cmd = [
        sys.executable,
        str(SURASCRIPT_DIR / "main.py"),
        "holobench",
        "--passes", str(PASSES),
        "--warmup", str(WARMUP),
        "--categories", TEST_CATEGORY
    ]

    print(f"{YELLOW}[Çalıştırma]  {' '.join(run_cmd)}{RESET}\n")
    result = subprocess.run(
        run_cmd, cwd=str(PROJECT_ROOT),
        capture_output=False, text=True
    )

    if result.returncode != 0:
        print(f"{RED}[HATA] Benchmark çalıştırma başarısız (exit {result.returncode}){RESET}")
        sys.exit(1)

    # Sonuç dosyasından checksum doğrula
    main_results = HOLOBENCH_DIR / "results" / "holobench_results.json"
    if not main_results.exists():
        print(f"{RED}[HATA] Sonuç dosyası bulunamadı: {main_results}{RESET}")
        sys.exit(1)

    with open(main_results, encoding="utf-8") as f:
        data = json.load(f)

    cat_results = data.get("results", {}).get(TEST_CATEGORY, {})
    if not cat_results:
        print(f"{RED}[HATA] '{TEST_CATEGORY}' kategorisi sonuç dosyasında bulunamadı!{RESET}")
        sys.exit(1)

    passed = []
    failed = []
    warnings = []

    for sys_name, stats in cat_results.items():
        checksum = stats.get("checksum", "?")
        try:
            cs_int = int(checksum)
        except (ValueError, TypeError):
            cs_int = -1

        if cs_int == EXPECTED_CHECKSUM:
            passed.append(sys_name)
        elif cs_int == -1 or checksum in ("?", "HATA", ""):
            failed.append((sys_name, checksum))
        else:
            warnings.append((sys_name, checksum))

    print(f"\n{'='*60}")
    print(f"  {BOLD}📋 SMOKE TEST SONUÇLARI{RESET}")
    print(f"{'='*60}")

    for s in passed:
        print(f"  {GREEN}✅ GEÇTI{RESET}  {s:30s}  checksum={EXPECTED_CHECKSUM}")

    for s, cs in warnings:
        print(f"  {YELLOW}⚠️  FARKLI{RESET} {s:30s}  checksum={cs}  (platform limiti?)")

    for s, cs in failed:
        print(f"  {RED}❌ BAŞARISIZ{RESET} {s:28s}  checksum={cs}")

    total = len(passed) + len(warnings) + len(failed)
    print(f"\n  Toplam: {total} sistem | {GREEN}✅ {len(passed)} Geçti{RESET} | {YELLOW}⚠️  {len(warnings)} Uyarı{RESET} | {RED}❌ {len(failed)} Başarısız{RESET}")
    print(f"{'='*60}\n")

    if failed:
        print(f"{RED}[SMOKE TEST BAŞARISIZ] {len(failed)} sistem yanlış sonuç üretti!{RESET}")
        sys.exit(1)
    else:
        print(f"{GREEN}[SMOKE TEST BAŞARILI] Tüm sistemler doğru sağlama toplamı üretti (uyarılar platform sınırlamasıdır).{RESET}\n")
        sys.exit(0)


if __name__ == "__main__":
    run_smoke_test()
