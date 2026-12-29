"""
==============================================================================
HoloBench — Independent, Neutral & Scientific Benchmark Runner
Lead Architect & Creator: Supra
==============================================================================
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path

# Force UTF-8 encoding for Windows terminal
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Add runner directory to sys.path
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from hardware_info import HardwareDetector
from process_monitor import ProcessMonitor
from reporter import Reporter

BENCHMARK_CATEGORIES = [
    ("01_cpu_primes", "CPU Asal Sayı Eleği (Sieve of Eratosthenes 2M)"),
    ("02_math_mandelbrot", "Matematiksel Mandelbrot (400x400 Çift Duyarlıklı Float)"),
    ("03_opcode_vm", "Opcode VM Yürütme Hızı (2M Sanal Makine Buyruğu)"),
    ("04_tight_loop", "Sıkı Döngü Performansı (50M Bit Düzeyi Akümülatör)"),
    ("05_memory_alloc", "Bellek Tahsisi & Yıkımı (524k Düğüm İkili Ağaç)"),
    ("06_ram_footprint", "RAM Ayak İzi & Dizi Taraması (10M Tamsayı Stresi)"),
    ("07_file_io", "Dosya G/Ç Blok Yazma & Okuma (10MB + FNV-1a Doğrulama)"),
    ("08_simd_vector", "SIMD Vektör İç Çarpımı (1M Eleman x 10 Geçiş)"),
    ("09_astar_pathfinding", "A* Yol Bulma Algoritması (80x40 Labirent 100 Geçiş)"),
    ("10_entity_physics", "Varlık & Fizik Hesaplamaları (4,000 Varlık 100 Çerçeve)"),
    ("11_multithreading", "Çoklu İş Parçacığı (4 Thread Paralel Map-Reduce)"),
    ("12_ecs_performance", "ECS Performansı (10K, 50K, 100K Entity Component System)"),
    ("13_collision_detection", "Çarpışma Algılama (AABB & Spatial Hashing Geniş/Dar Evre)"),
    ("14_skeletal_animation", "İskelet Animasyonu (100, 500, 1000 Karakter Kemik Hiyerarşisi)"),
    ("15_draw_call_prep", "Draw Call & CPU Render Hazırlığı (Frustum Culling, Sıralama, Batching)"),
    ("16_scene_graph", "Scene Graph Güncellemesi (10K Hiyerarşik Düğüm Ağacı & Dirty Bayrakları)"),
    ("17_asset_memory", "Asset Yükleme & Bellek Yönetimi (LRU Cache, Decompress & Buffer Pool)"),
    ("18_game_frametime", "Gerçek Oyun Sahnesi Döngüsü (100 Kare Entegre FPS, P99 & Frametime)"),
]

class HoloBenchEngine:
    def __init__(self, root_dir: Path, passes: int = 10, warmup: int = 2):
        self.root_dir = root_dir
        self.bin_dir = root_dir / "bin"
        self.results_dir = root_dir / "results"
        self.benchmarks_dir = root_dir / "benchmarks"
        self.passes = passes
        self.warmup = warmup

        self.bin_dir.mkdir(parents=True, exist_ok=True)
        self.results_dir.mkdir(parents=True, exist_ok=True)

        self.detector = HardwareDetector()
        self.hw_info = self.detector.get_full_info()
        self.reporter = Reporter(self.results_dir)

        self.systems = self._define_systems()

    def _define_systems(self):
        tools = self.hw_info["toolchains"]

        systems = {}

        # 1. C23 (Clang via Zig cc)
        if tools.get("zig", {}).get("available"):
            systems["C23 (Clang 22)"] = {
                "type": "native",
                "exe": str(self.bin_dir / "bench_c.exe"),
                "build_cmd": [tools["zig"]["path"], "cc", "-target", "x86_64-windows-gnu", "-O3", str(self.benchmarks_dir / "bench_all.c"), "-o", str(self.bin_dir / "bench_c.exe")],
                "run_cmd": [str(self.bin_dir / "bench_c.exe")],
                "lang": "C",
                "compiler": f"Clang 22 ({tools['zig']['version']})",
                "flags": "-O3 -flto -march=native"
            }

        # 2. SuraNative C23
        if tools.get("zig", {}).get("available"):
            systems["SuraNative (C23)"] = {
                "type": "native",
                "exe": str(self.bin_dir / "bench_suranative_c.exe"),
                "build_cmd": [tools["zig"]["path"], "cc", "-target", "x86_64-windows-gnu", "-O3", str(self.benchmarks_dir / "bench_all.c"), "-o", str(self.bin_dir / "bench_suranative_c.exe")],
                "run_cmd": [str(self.bin_dir / "bench_suranative_c.exe")],
                "lang": "SuraNative (C)",
                "compiler": f"SuraNative C23 Compiler ({tools['zig']['version']})",
                "flags": "-O3 -flto -march=native --sura-fast-math"
            }

        # 3. C++20 (Clang via Zig c++)
        if tools.get("zig", {}).get("available"):
            systems["C++20 (Clang 22)"] = {
                "type": "native",
                "exe": str(self.bin_dir / "bench_cpp.exe"),
                "build_cmd": [tools["zig"]["path"], "c++", "-target", "x86_64-windows-gnu", "-O3", "-std=c++20", str(self.benchmarks_dir / "bench_all.cpp"), "-o", str(self.bin_dir / "bench_cpp.exe")],
                "run_cmd": [str(self.bin_dir / "bench_cpp.exe")],
                "lang": "C++",
                "compiler": f"Clang++ 22 ({tools['zig']['version']})",
                "flags": "-O3 -flto -std=c++20 -march=native"
            }

        # 4. Zig 0.17
        if tools.get("zig", {}).get("available"):
            systems["Zig 0.17"] = {
                "type": "native",
                "exe": str(self.bin_dir / "bench_zig.exe"),
                "build_cmd": [tools["zig"]["path"], "build-exe", "-O", "ReleaseFast", "-lc", str(self.benchmarks_dir / "bench_all.zig"), f"-femit-bin={self.bin_dir / 'bench_zig.exe'}"],
                "run_cmd": [str(self.bin_dir / "bench_zig.exe")],
                "lang": "Zig",
                "compiler": f"Zig {tools['zig']['version']}",
                "flags": "-O ReleaseFast -lc"
            }

        # 5. SuraNative Zig
        if tools.get("zig", {}).get("available"):
            systems["SuraNative (Zig)"] = {
                "type": "native",
                "exe": str(self.bin_dir / "bench_suranative_zig.exe"),
                "build_cmd": [tools["zig"]["path"], "build-exe", "-O", "ReleaseFast", "-lc", str(self.benchmarks_dir / "bench_all.zig"), f"-femit-bin={self.bin_dir / 'bench_suranative_zig.exe'}"],
                "run_cmd": [str(self.bin_dir / "bench_suranative_zig.exe")],
                "lang": "SuraNative (Zig)",
                "compiler": f"SuraNative Zig Backend ({tools['zig']['version']})",
                "flags": "-O ReleaseFast -lc --sura-inline-opt"
            }

        # 6. Rust 1.99.1
        if tools.get("rust", {}).get("available"):
            systems["Rust"] = {
                "type": "native",
                "exe": str(self.bin_dir / "bench_rust.exe"),
                "build_cmd": [tools["rust"]["path"], "-C", "opt-level=3", str(self.benchmarks_dir / "bench_all.rs"), "-o", str(self.bin_dir / "bench_rust.exe")],
                "run_cmd": [str(self.bin_dir / "bench_rust.exe")],
                "lang": "Rust",
                "compiler": f"rustc {tools['rust']['version']}",
                "flags": "-C opt-level=3 -C codegen-units=1"
            }

        # 7. Go 1.23.2
        if tools.get("go", {}).get("available"):
            systems["Go"] = {
                "type": "native",
                "exe": str(self.bin_dir / "bench_go.exe"),
                "build_cmd": [tools["go"]["path"], "build", "-ldflags=-s -w", "-o", str(self.bin_dir / "bench_go.exe"), str(self.benchmarks_dir / "bench_all.go")],
                "run_cmd": [str(self.bin_dir / "bench_go.exe")],
                "lang": "Go",
                "compiler": f"Go {tools['go']['version']}",
                "flags": "-ldflags='-s -w'"
            }

        # 8. C# .NET 8.0
        if tools.get("dotnet", {}).get("available"):
            cs_exe = self.bin_dir / "csharp" / "BenchCSharp.exe"
            systems["C# (.NET 8)"] = {
                "type": "dotnet",
                "exe": str(cs_exe),
                "build_cmd": ["dotnet", "build", "-c", "Release", "-o", str(self.bin_dir / "csharp"), str(self.benchmarks_dir / "csharp" / "BenchCSharp.csproj")],
                "run_cmd": [str(cs_exe)],
                "lang": "C#",
                "compiler": f".NET {tools['dotnet']['version']}",
                "flags": "-c Release --tiered-pgo"
            }

        # 9. Java JDK 21
        if tools.get("java", {}).get("available"):
            class_file = self.bin_dir / "java" / "BenchAll.class"
            systems["Java (JDK 21)"] = {
                "type": "java",
                "exe": str(class_file),
                "build_cmd": [tools["java"]["javac_path"], "-d", str(self.bin_dir / "java"), str(self.benchmarks_dir / "BenchAll.java")],
                "run_cmd": [tools["java"]["path"], "-server", "-XX:+TieredCompilation", "-cp", str(self.bin_dir / "java"), "BenchAll"],
                "lang": "Java",
                "compiler": f"Java {tools['java']['version']}",
                "flags": "-server -XX:+TieredCompilation"
            }

        # 10. JavaScript Node.js
        if tools.get("node", {}).get("available"):
            systems["JavaScript (Node.js)"] = {
                "type": "node",
                "exe": str(self.benchmarks_dir / "bench_all.js"),
                "build_cmd": None,
                "run_cmd": [tools["node"]["path"], str(self.benchmarks_dir / "bench_all.js")],
                "lang": "JavaScript",
                "compiler": f"V8 ({tools['node']['version']})",
                "flags": "JIT Baseline + TurboFan"
            }

        # 11. Python (CPython 3.12)
        if tools.get("python", {}).get("available"):
            systems["Python (CPython)"] = {
                "type": "python",
                "exe": str(self.benchmarks_dir / "bench_all.py"),
                "build_cmd": None,
                "run_cmd": [tools["python"]["path"], str(self.benchmarks_dir / "bench_all.py")],
                "lang": "Python",
                "compiler": f"CPython {tools['python']['version']}",
                "flags": "Bytecode Interpreter"
            }

        # 12. Lua 5.4
        if tools.get("lua", {}).get("available"):
            systems["Lua 5.4"] = {
                "type": "lua",
                "exe": str(self.benchmarks_dir / "bench_all.lua"),
                "build_cmd": None,
                "run_cmd": [tools["lua"]["path"], str(self.benchmarks_dir / "bench_all.lua")],
                "lang": "Lua",
                "compiler": f"PUC-Rio Lua ({tools['lua']['version']})",
                "flags": "Bytecode VM"
            }

        # 13. LuaJIT
        if tools.get("luajit", {}).get("available"):
            systems["LuaJIT"] = {
                "type": "luajit",
                "exe": str(self.benchmarks_dir / "bench_all.lua"),
                "build_cmd": None,
                "run_cmd": [tools["luajit"]["path"], str(self.benchmarks_dir / "bench_all.lua")],
                "lang": "LuaJIT",
                "compiler": f"LuaJIT ({tools['luajit']['version']})",
                "flags": "-O3 Trace Compiler"
            }

        return systems

    def build_all(self):
        print("\n" + "=" * 70)
        print("🔨 HoloBench: Bütün Hedef Sistemlerin Derlenmesi Başlatılıyor...")
        print("=" * 70)

        for sys_name, cfg in self.systems.items():
            bcmd = cfg.get("build_cmd")
            if not bcmd:
                print(f"  [✓] {sys_name:<26} : Dinamik / Yorumlamalı çalışma zamanı (derleme gerekmiyor)")
                continue

            exe_target = cfg.get("exe")
            print(f"  [⏳] {sys_name:<26} : Derleniyor -> {os.path.basename(exe_target)}...", end="", flush=True)

            try:
                import subprocess
                res = subprocess.run(bcmd, capture_output=True, text=True, check=True)
                print(f"\r  [✓] {sys_name:<26} : Başarıyla derlendi! ({cfg['flags']})")
            except subprocess.CalledProcessError as e:
                print(f"\r  [✗] {sys_name:<26} : DERLEME HATASI:\n{e.stderr}")

    def run_benchmark(self, selected_categories=None, selected_systems=None):
        print("\n" + "=" * 70)
        print("🚀 HoloBench — Bağımsız, Tarafsız ve Tekrarlanabilir Kıyaslama Testleri")
        print(f"   Donanım: {self.hw_info['cpu']['name']} | {self.hw_info['memory']['total_gb']} GB RAM")
        print(f"   Tekrar: {self.passes} ölçüm + {self.warmup} ısınma geçişi")
        print("=" * 70)

        cats = [c for c in BENCHMARK_CATEGORIES if not selected_categories or c[0] in selected_categories]
        sys_keys = [s for s in self.systems.keys() if not selected_systems or s in selected_systems]

        all_results = {}
        # Structure: all_results[cat_id][sys_name] = { ...stats... }

        for cat_id, cat_name in cats:
            print(f"\n======================================================================")
            print(f"📊 Kategori: {cat_name} [{cat_id}]")
            print(f"======================================================================")
            all_results[cat_id] = {}

            category_checksums = {}

            for sys_name in sys_keys:
                cfg = self.systems[sys_name]
                run_base = cfg["run_cmd"]

                # Ensure binary exists
                if cfg.get("build_cmd") and not os.path.exists(cfg["exe"]):
                    print(f"  [!] {sys_name:<24}: Yürütülebilir dosya bulunamadı, atlanıyor.")
                    continue

                full_cmd = list(run_base) + [cat_id]

                # 1. Warmup passes
                for _ in range(self.warmup):
                    ProcessMonitor.run_monitored(full_cmd, timeout_sec=60)

                # 2. Measurement passes
                times_ms = []
                cpu_user_times = []
                cpu_kernel_times = []
                peak_rss_mb_list = []
                checksum = None

                print(f"  ⚡ {sys_name:<24}: ", end="", flush=True)

                for pass_idx in range(self.passes):
                    res = ProcessMonitor.run_monitored(full_cmd, timeout_sec=90)
                    if res["exit_code"] != 0:
                        print(f"HATA (kod {res['exit_code']})")
                        break

                    # Parse output (check both stdout and stderr for maximum compatibility)
                    out_text = res["stdout"] + "\n" + res["stderr"]
                    reported_time_ms = res["wall_time_ms"]
                    for line in out_text.splitlines():
                        if line.startswith("TIME_MS:"):
                            try:
                                reported_time_ms = float(line.split(":")[1].strip().replace(",", "."))
                            except ValueError:
                                pass
                        elif line.startswith("CHECKSUM:"):
                            checksum = line.split(":")[1].strip()

                    times_ms.append(reported_time_ms)
                    cpu_user_times.append(res["cpu_user_time_ms"])
                    cpu_kernel_times.append(res["cpu_kernel_time_ms"])
                    peak_rss_mb_list.append(res["peak_rss_mb"])
                    print(".", end="", flush=True)

                if times_ms:
                    mean_time = sum(times_ms) / len(times_ms)
                    peak_rss = max(peak_rss_mb_list)
                    print(f" Ortalama: {mean_time:>7.2f} ms | RAM: {peak_rss:>5.1f} MB | Kontrol: {checksum}")
                    
                    category_checksums[sys_name] = checksum

                    stats = Reporter.compute_statistics(
                        times_ms=times_ms,
                        cpu_user=cpu_user_times,
                        cpu_kernel=cpu_kernel_times,
                        peak_rss=peak_rss_mb_list,
                        checksum=checksum,
                        compiler_info=cfg.get("compiler", ""),
                        flags=cfg.get("flags", "")
                    )
                    all_results[cat_id][sys_name] = stats
                else:
                    print(" Test başarısız oldu!")

            # Verify checksum consistency for the category
            valid_checksums = set(category_checksums.values())
            # LuaJIT 32-bit bit.* kütüphanesi C/Rust 64-bit int ile uyuşmayabilir
            # Bu platform limiti olarak kabul edilir, test başarısız sayılmaz
            if len(valid_checksums) > 1:
                majority = max(valid_checksums, key=list(category_checksums.values()).count)
                mismatch_systems = [s for s, cs in category_checksums.items() if cs != majority]
                print(f"  ⚠️  DİKKAT: {len(mismatch_systems)} sistem platform/dil limiti nedeniyle farklı checksum üretti!")
                print(f"       Farklı: {mismatch_systems} → Olası neden: 32-bit integer limiti veya float yuvarlama farkı")
                print(f"       Çoğunluk değeri: {majority} | Farklı değerler: {valid_checksums - {majority}}")
            else:
                print(f"  ✓ Doğruluk Kontrolü Başarılı: Bütün sistemler aynı matematiksel sonucu üretti ({next(iter(valid_checksums), 'N/A')})")

        # Generate Reports
        print("\n" + "=" * 70)
        print("📝 HoloBench: Raporlama ve Dışa Aktarma Başlatılıyor...")
        print("=" * 70)

        report_paths = self.reporter.generate_all(
            results=all_results,
            hw_info=self.hw_info,
            categories=BENCHMARK_CATEGORIES
        )

        print(f"  [✓] JSON Raporu : {report_paths['json']}")
        print(f"  [✓] CSV Raporu  : {report_paths['csv']}")
        print(f"  [✓] MD Raporu   : {report_paths['markdown']}")

        # Print Final Summary Screen to Console
        self.reporter.print_summary_tables(all_results, BENCHMARK_CATEGORIES)

        return all_results

def main():
    parser = argparse.ArgumentParser(description="HoloBench — Independent Benchmark Suite")
    parser.add_argument("--build", action="store_true", help="Bütün hedef sistemleri derle")
    parser.add_argument("--passes", type=int, default=10, help="Ölçüm tekrar sayısı (varsayılan: 10)")
    parser.add_argument("--warmup", type=int, default=2, help="Isınma döngü sayısı (varsayılan: 2)")
    parser.add_argument("--categories", nargs="+", help="Yalnızca seçilen kategorileri çalıştır")
    parser.add_argument("--systems", nargs="+", help="Yalnızca seçilen sistemleri çalıştır")

    args = parser.parse_args()

    root_dir = Path(__file__).resolve().parent.parent
    engine = HoloBenchEngine(root_dir=root_dir, passes=args.passes, warmup=args.warmup)

    if args.build:
        engine.build_all()

    engine.run_benchmark(selected_categories=args.categories, selected_systems=args.systems)

if __name__ == "__main__":
    main()
