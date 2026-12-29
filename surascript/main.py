"""
SuraScript Command Line Interface & Main Launch Point.
Usage:
    python main.py editor              # Launch Tkinter GUI Studio
    python main.py run <script.ss>     # Execute a script
    python main.py demo                # Run the interactive Dungeon RPG demo
    python main.py test                # Run unit tests
"""

import sys
import os

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Ensure package is discoverable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from surascript.engine.runner import SuraScriptRunner
from surascript.editor.code_editor import launch_editor
from surascript.editor.pixel_editor import launch_pixel_editor
from surascript.editor.project_manager import launch_project_manager
from surascript.editor.exe_builder import launch_exe_builder
from surascript.editor.apk_builder import launch_apk_builder, build_apk_headless
from surascript.engine.suragl import launch_suragl_demo
from surascript.version import CURRENT_VERSION, CURRENT_RELEASE_NAME, BUILD_NUMBER, AUTHOR, COPYRIGHT


def _enable_dpi_awareness() -> None:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                import ctypes
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def main():
    _enable_dpi_awareness()
    args = sys.argv[1:]
    if not args:
        print(f"""
===========================================================
  SuraScript {CURRENT_VERSION} ({CURRENT_RELEASE_NAME})
  Geliştirici & Sistem Mimarı: {AUTHOR}
  {COPYRIGHT}
===========================================================
Kullanım:
  python surascript/main.py suragl          -> SuraGL 3D / Hibrit Sinematik Motoru Başlatır
  python surascript/main.py projects        -> Proje Yöneticisini Açar (Project Hub)
  python surascript/main.py filestudio [f]  -> Sura File Studio (8 Format Yönetim & Analiz Aracı)
  python surascript/main.py shield          -> Sura Security Center (Sura Shield SSA Güvenlik Merkezi)
  python surascript/main.py security-lab    -> Sura Security Lab (Kriptografi & Bütünlük Doğrulama)
  python surascript/main.py file-validate f -> Sura Ekosistem Dosyasını (.sproj/.sreplay/...) Doğrular
  python surascript/main.py file-convert f  -> Sura Dosyasını JSON <-> SURABIN1 İkili Dönüştürür
  python surascript/main.py editor          -> SuraScript Studio GUI Editörünü Açar
  python surascript/main.py pixel           -> Pixel & Animasyon Editörünü Açar
  python surascript/main.py sprite          -> Advanced Sprite Studio 2.0 (Dilimleme & Atlas Stüdyosu)
  python surascript/main.py worldbuilder    -> World Building Studio (2D Harita, 3D Arazi & Şehir İçe Aktar)
  python surascript/main.py superinfra      -> SUPER GAME Teknik Altyapı & Araç/GIS Denetimi
  python surascript/main.py npc             -> Professional NPC & Behavior Studio (3D Karakter & AI Editörü)
  python surascript/main.py bench2d         -> Sura 2D Engine 2.0 Benchmark Center (10 Test)
  python surascript/main.py doctor2d        -> 2D Diagnostic Center & Otomatik Onarım
  python surascript/main.py export          -> Gerçek Windows EXE Dönüştürücüyü Açar
  python surascript/main.py apk             -> Gerçek Mobil Android APK Paketleyiciyi Açar / Derler
  python surascript/main.py ai              -> Canlı Yapay Zeka Chatbotunu Başlatır (Chatbot Modu)
  python surascript/main.py native <dosya>  -> C23 / Zig Ultra Yüksek Hızlı Yerel Motorla Çalıştırır
  python surascript/main.py holobench       -> HoloBench Bağımsız & Bilimsel Çoklu-Dil Benchmark Suite (11 Sistem, 11 Kategori)
  python surascript/main.py holobench --gui -> HoloBench Grafiksel Kıyaslama Stüdyosunu Açar
  python surascript/main.py bench           -> HoloBench Kıyaslama Testini Başlatır
  python surascript/main.py demo            -> Oynanabilir Zindan Demosunu Başlatır
  python surascript/main.py run <dosya.ss>  -> Belirtilen script dosyasını çalıştırır
  python surascript/main.py run <dosya.ss> --strict -> Kategori hiyerarşisini zorunlu kılar (hata verir)
  python surascript/main.py settings        -> Ayarlar, Deneysel & İsteğe Bağlı Özellikleri Açar
  python surascript/main.py effort          -> En Çok Uğraşılan Projeler ve Emek Tablosu
  python surascript/main.py version         -> Sürüm ve derleme bilgilerini gösterir
  python surascript/main.py credits         -> Supra ve sistem künyesini gösterir
  python surascript/main.py doctor          -> Motor Sağlık Denetimi & Registry Kontrolü
  python surascript/main.py fix <hedef>     -> Proje veya betikteki bugları deterministik onarır
  python surascript/main.py test            -> Test Engine 2.0 Sistem Doğrulama & Bütünlük Suite
  python surascript/main.py test --gui      -> Test Engine 2.0 Grafiksel Test Stüdyosunu Açar
  python surascript/main.py test --benchmark-> Motor Hız & Algoritma Benchmarklarını Koşturur
  python surascript/main.py logs            -> SuraLogger Çalışma Zamanı & Harita Test Loglarını Gösterir
  python surascript/main.py linux-check     -> Resmi Linux / Masaüstü Uyumluluk Denetimi Yapar
  python surascript/main.py linux-desktop   -> Resmi XDG (.desktop) Linux Kısayolu Kurar
  python surascript/main.py build-linux <p> -> SuraScript Projesini Linux AppDir Paketi Olarak Derler
  python surascript/main.py swift-check     -> Swift 6.x Araç Zinciri ve Apple/Çapraz Platform Denetimi
  python surascript/main.py swift-builder   -> SuraScript Swift 6.x & Apple Paket Stüdyosunu Açar
  python surascript/main.py build-swift <p> -> Projeyi SwiftPM 6.0 (+ Apple SwiftUI/SpriteKit/RealityKit) Paketler
===========================================================
""")
        return

    # --strict flag: kategori sıralama ihlallerini uyarı yerine hata olarak işle
    strict_mode = "--strict" in args
    args = [a for a in args if a != "--strict"]

    mode = args[0].lower()

    if mode == "suragl":
        print("SuraGL 3D & Hibrit Render Motoru başlatılıyor...")
        launch_suragl_demo()

    elif mode == "projects":
        print("SuraScript Proje Yöneticisi başlatılıyor...")
        launch_project_manager()

    elif mode in ("ai", "chatbot", "chat"):
        from surascript.engine.ai_engine import launch_ai_chatbot
        launch_ai_chatbot()

    elif mode in ("native", "c", "zig", "fast"):
        target_file = args[1] if len(args) > 1 else "examples/modern_game.ss"
        exe_path = os.path.join(os.path.dirname(__file__), "native", "surascript_native.exe")
        if os.path.exists(exe_path):
            import subprocess
            subprocess.run([exe_path, target_file])
        else:
            from surascript.engine.native_bridge import native_run_script
            with open(target_file, "r", encoding="utf-8") as f:
                res = native_run_script(f.read())
            print(f"[SuraNative] Betik yerel olarak yürütüldü: {res}")

    elif mode in ("holobench", "holo", "bench", "benchmark", "hiz"):
        if "--gui" in args:
            from surascript.holobench.gui import launch_holobench_gui
            launch_holobench_gui()
        else:
            from pathlib import Path
            import argparse
            from surascript.holobench.runner.holobench import HoloBenchEngine

            holobench_dir = Path(__file__).resolve().parent / "holobench"

            # Parse sub-arguments for holobench
            hb_parser = argparse.ArgumentParser(prog="python surascript/main.py holobench", description="HoloBench — SuraScript Independent Benchmark Suite")
            hb_parser.add_argument("--build", action="store_true", help="Bütün hedef sistemleri derle")
            hb_parser.add_argument("--passes", type=int, default=10, help="Ölçüm tekrar sayısı (varsayılan: 10)")
            hb_parser.add_argument("--warmup", type=int, default=2, help="Isınma döngü sayısı (varsayılan: 2)")
            hb_parser.add_argument("--categories", nargs="+", help="Yalnızca seçilen kategorileri çalıştır")
            hb_parser.add_argument("--systems", nargs="+", help="Yalnızca seçilen sistemleri çalıştır")

            hb_args, _ = hb_parser.parse_known_args(args[1:])

            engine = HoloBenchEngine(root_dir=holobench_dir, passes=hb_args.passes, warmup=hb_args.warmup)
            if hb_args.build:
                engine.build_all()
            engine.run_benchmark(selected_categories=hb_args.categories, selected_systems=hb_args.systems)

    elif mode == "editor":
        print("SuraScript Game Studio başlatılıyor...")
        launch_editor()

    elif mode == "pixel":
        print("SuraScript Pixel & Animasyon Editörü başlatılıyor...")
        launch_pixel_editor()

    elif mode in ("sprite", "spritesheet", "atlas"):
        from surascript.editor.sprite_studio import launch_sprite_studio
        img_arg = args[1] if len(args) > 1 else None
        print("SuraScript Advanced Sprite Studio 2.0 başlatılıyor...")
        launch_sprite_studio(img_arg)

    elif mode in ("npc", "npcstudio", "behavior", "ai-npc"):
        from surascript.editor.npc_studio import launch_npc_studio
        print("Sura Professional NPC & Behavior Studio başlatılıyor...")
        launch_npc_studio()

    elif mode in ("worldbuilder", "world", "harita"):
        from surascript.editor.world_builder_studio import launch_world_builder
        init_mode = args[1].lower() if len(args) > 1 and args[1].lower() in ("2d", "3d") else "2d"
        print(f"SuraScript World Building Studio başlatılıyor ({init_mode.upper()})...")
        launch_world_builder(initial_mode=init_mode)

    elif mode in ("superinfra", "super", "infra"):
        from surascript.frameworks import FRAMEWORK_MANIFEST
        from surascript.frameworks.sura_world import BlenderGISBridge, QGISBridge
        from surascript.frameworks.sura_asset_pipeline import inspect_supported_3d_formats
        print("\n===========================================================")
        print("  SuraScript SUPER GAME Master Infrastructure Audit")
        print("===========================================================")
        for fw, ver in FRAMEWORK_MANIFEST.items():
            print(f"  [OK] {fw:<22} v{ver}")
        b_stat = BlenderGISBridge().get_status_report()
        q_stat = QGISBridge().get_status_report()
        fmts = inspect_supported_3d_formats()
        print(f"\n  Blender Kurulumu    : {b_stat['installed']} ({b_stat.get('version') or 'Kurulu değil'})")
        print(f"  BlenderGIS Eklentisi: {b_stat['blendergis_installed']} ({b_stat.get('blendergis_path') or 'Kurulu değil'})")
        print(f"  QGIS (qgis_process) : {q_stat['installed']} ({q_stat.get('executable') or 'Kurulu değil'})")
        print(f"  3D Mesh Formatları  : {', '.join(fmts['mesh_loaders'])}")
        print("===========================================================\n")

    elif mode in ("bench2d", "test2d", "benchmark2d"):
        from surascript.engine.engine2d_pro import BenchmarkCenter2D
        bench = BenchmarkCenter2D()
        bench.run_all()

    elif mode in ("doctor2d", "diag2d"):
        from surascript.engine.engine2d_pro import DiagnosticCenter2D
        target_dir = args[1] if len(args) > 1 else os.getcwd()
        diag = DiagnosticCenter2D(target_dir)
        res = diag.audit_project()
        print("\n===========================================================")
        print("  SuraScript 2D Engine 2.0 Diagnostic Center")
        print("===========================================================")
        print(f"  Proje Dizini        : {res['project_dir']}")
        print(f"  Sağlık Skoru        : %{res['health_score']}")
        print(f"  Hata Sayısı         : {res['error_count']}")
        print(f"  Uyarı Sayısı        : {res['warning_count']}")
        print(f"  Otomatik Onarılabilir: {res['auto_fixable_count']}")
        if res['issues']:
            print("\n  Tespit Edilen Sorunlar:")
            for iss in res['issues']:
                print(f"   [{iss['severity']}] {iss['system']}: {iss['description']} ({iss['source']})")
                print(f"       -> Öneri: {iss['suggestion']}")
        if "--heal" in sys.argv:
            heal_res = diag.auto_heal()
            print(f"\n  Otomatik Onarım Tamamlandı: {heal_res['fixed_issues']} sorun giderildi.")
        print("===========================================================\n")

    elif mode == "export":
        print("SuraScript EXE Dönüştürücü başlatılıyor...")
        launch_exe_builder()

    elif mode in ("apk", "android", "mobile"):
        if len(args) > 1:
            target_file_or_proj = args[1]
            out_apk = args[2] if len(args) > 2 else None
            print(f"SuraScript Mobil APK derleniyor: {target_file_or_proj}...")
            res_apk = build_apk_headless(target_file_or_proj, output_apk_path=out_apk)
            print(f"APK Başarıyla Üretildi: {res_apk}")
        else:
            print("SuraScript Mobil APK Paketleme Stüdyosu başlatılıyor...")
            launch_apk_builder()

    elif mode in ("run", "play") or mode.endswith(".ss") or os.path.isfile(args[0]):
        if mode in ("run", "play"):
            if len(args) < 2:
                print("Hata: Çalıştırılacak .ss dosya yolu belirtilmedi.")
                print("Örnek: python surascript/main.py run examples/game.ss")
                sys.exit(1)
            target_arg = args[1]
        else:
            target_arg = args[0]
        file_path = os.path.abspath(target_arg)
        script_dir = os.path.dirname(file_path)
        if os.path.exists(script_dir):
            os.chdir(script_dir)
        # enforce_category_order: --strict olmadan sadece uyarı verir, çalışmaya devam eder
        from surascript.engine.file_registry import SuraProjectIntegrityError
        runner = SuraScriptRunner(enforce_category_order=strict_mode)
        try:
            runner.run_file(file_path)
        except SuraProjectIntegrityError as err:
            print(f"\n[PROJE BLOKE EDİLDİ — EKSİK VEYA GEÇERSİZ FORMAT]\n{err}\n")
            sys.exit(1)
        # If the script initialized 3D SuraGL, launch the 3D loop if not already running
        suragl_inst = runner.context.get("suragl")
        if suragl_inst:
            if not getattr(suragl_inst, "running", False):
                suragl_inst.run()
        elif runner.context.get("world_grid"):
            runner.run_game_loop(target_fps=60)
        elif runner.engine2d.window_initialized or (runner.context.get("engine2d") and runner.context["engine2d"].window_initialized):
            e2d = runner.context["engine2d"]
            while e2d.running:
                if not e2d.poll_events():
                    break
                e2d.update()
                e2d.render()

    elif mode == "demo":
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        demo_file = os.path.join(project_root, "examples", "game.ss")
        if not os.path.exists(demo_file):
            print(f"Demo dosyası bulunamadı: {demo_file}")
            sys.exit(1)
        runner = SuraScriptRunner()
        runner.run_file(demo_file)
        if runner.context.get("world_grid"):
            runner.run_game_loop(target_fps=60)

    elif mode == "doctor":
        from surascript.engine.bug_engine import bug_engine
        print("\n===========================================================")
        print("  SuraScript BugEngine Deterministic Health & Integrity Audit")
        print("===========================================================")
        report = bug_engine.audit_engine_integrity()
        print(f"  Motor Durumu        : {report['status']}")
        print(f"  Kayıtlı Komutlar    : {report['total_registered_commands']}")
        print(f"  Bozuk İşleyiciler   : {report['broken_handlers_found']}")
        print(f"  Onarılan Takma Adlar: {report['parity_aliases_healed']}")
        print(f"  Motor Sağlık Skoru  : %{report['engine_health_score']}")
        print("===========================================================\n")

    elif mode == "fix":
        from surascript.engine.bug_engine import bug_engine
        if len(args) < 2:
            print("Kullanım: python surascript/main.py fix <dosya.ss veya proje_klasoru>")
            sys.exit(1)
        target = os.path.abspath(args[1])
        if os.path.isfile(target):
            res = bug_engine.heal_file(target, backup=True)
            print()
            print(res["report"])
            print()
        elif os.path.isdir(target):
            repairs = bug_engine.heal_project_assets_and_config(target)
            report = bug_engine.generate_detailed_report([], project_repairs=repairs)
            print()
            print(report)
            print()

    elif mode in ("version", "-v", "--version"):
        print(f"\nSuraScript v{CURRENT_VERSION} ({CURRENT_RELEASE_NAME})")
        print(f"Derleme Numarası (Build)     : {BUILD_NUMBER}")
        print(f"Geliştirici ve Sistem Mimarı: {AUTHOR}")
        print(f"{COPYRIGHT}\n")

    elif mode in ("credits", "emegi_gecenler", "author"):
        print("\n===========================================================")
        print("  🏆 SuraScript Game Studio — Emeği Geçenler (Credits)")
        print("===========================================================")
        print(f"  Geliştirici & Sistem Mimarı     : {AUTHOR}")
        print(f"  Dot-Notation Betik Motoru       : {AUTHOR}")
        print(f"  SuraGL 3D Deferred PBR Motoru   : {AUTHOR}")
        print(f"  2D ANSI/Piksel Hibrit Motor     : {AUTHOR}")
        print(f"  Shadow Memory Anti-Cheat & DRM  : {AUTHOR}")
        print(f"  3D Model, Doku & Animasyon      : {AUTHOR}")
        print(f"  BugEngine 2.0 Deterministik     : {AUTHOR}")
        print(f"  Bağımsız EXE Derleme Sistemi    : {AUTHOR}")
        print(f"  {COPYRIGHT}")
        print("===========================================================\n")

    elif mode in ("settings", "ayarlar", "config"):
        import tkinter as tk
        from surascript.editor.settings_dialog import show_settings_dialog
        print("SuraScript Ayarlar ve Yapılandırma Paneli açılıyor...")
        root = tk.Tk()
        root.withdraw()
        dlg = show_settings_dialog(root)
        dlg.win.protocol("WM_DELETE_WINDOW", lambda: (dlg.win.destroy(), root.destroy()))
        root.mainloop()

    elif mode in ("about", "hakkinda"):
        import tkinter as tk
        from surascript.editor.about_dialog import show_about_dialog
        print("SuraScript Hakkında ve Mimari Paneli açılıyor...")
        root = tk.Tk()
        root.withdraw()
        dlg = show_about_dialog(root)
        dlg.win.protocol("WM_DELETE_WINDOW", lambda: (dlg.win.destroy(), root.destroy()))
        root.mainloop()

    elif mode in ("effort", "stats", "emek", "efor"):
        from surascript.editor.project_analytics import get_all_projects_effort
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        p_dir = os.path.join(project_root, "projects")
        ranked = get_all_projects_effort(p_dir)
        print("\n=========================================================================")
        print("  📊 SuraScript 2027.01 — Proje Emek ve Çalışma Liderlik Tablosu")
        print("=========================================================================")
        if not ranked:
            print("  Henüz kayıtlı proje bulunamadı.")
        else:
            top_p = ranked[0]
            print(f"  👑 EN ÇOK UĞRAŞILAN BAŞYAPIT : {top_p['title']} ({top_p['engine_display']})")
            print(f"  ⏳ Toplam Çalışma Süresi     : {top_p['time_spent_formatted']}")
            print(f"  🔥 Emek Puanı & Seviyesi    : {top_p['effort_score']} Puan • {top_p['level_name']}")
            print(f"  📈 Toplam Emek Payı          : %{top_p['effort_percentage']}")
            print("-------------------------------------------------------------------------")
            print(f"  {'Sıra':<6} {'Proje Adı':<22} {'Motor':<12} {'Süre':<14} {'Puan':<8} {'Pay':<8}")
            print("  " + "-" * 69)
            for p in ranked:
                r_tag = f"#{p['rank']} 👑" if p['rank'] == 1 else f"#{p['rank']}"
                print(f"  {r_tag:<6} {p['title']:<22} {p['engine_display']:<12} {p['time_spent_formatted']:<14} {p['effort_score']:<8} %{p['effort_percentage']:<8}")
        print("=========================================================================\n")

    elif mode in ("test", "tests", "testengine"):
        from surascript.engine.test_engine import test_engine_2
        sub_args = args[1:]

        # Check GUI mode
        if "--gui" in sub_args or "-g" in sub_args or "gui" in sub_args:
            import tkinter as tk
            from surascript.editor.test_dialog import show_test_dialog
            print("SuraScript Test Engine 2.0 GUI Stüdyosu açılıyor...")
            root = tk.Tk()
            root.withdraw()
            dlg = show_test_dialog(root)
            dlg.win.protocol("WM_DELETE_WINDOW", lambda: (dlg.win.destroy(), root.destroy()))
            root.mainloop()
            return

        # Check Benchmark mode
        if "--benchmark" in sub_args or "-b" in sub_args or "benchmark" in sub_args:
            print("\n🚀 SuraScript Test Engine 2.0 — Mikro-Benchmark & Throughput Testi Başlatılıyor...\n")
            res = test_engine_2.run_benchmarks()
            print("=========================================================================")
            print(f"  🚀 SURASCRIPT MOTOR PERFORMANS İNDEKSİ: {res['performance_index']:,} PUAN")
            print("=========================================================================")
            for b in res["benchmarks"]:
                print(f"  • {b['name']:<34} : {b['metric']}")
            print("=========================================================================\n")
            return

        # Check Suite category
        suite_cat = "all"
        if "--suite" in sub_args:
            idx = sub_args.index("--suite")
            if idx + 1 < len(sub_args):
                suite_cat = sub_args[idx + 1]
        elif len(sub_args) > 0 and not sub_args[0].startswith("-"):
            suite_cat = sub_args[0]

        # Check filter pattern
        pattern_filter = ""
        if "--filter" in sub_args:
            idx = sub_args.index("--filter")
            if idx + 1 < len(sub_args):
                pattern_filter = sub_args[idx + 1]

        gen_html = "--html" in sub_args

        # Run Test Engine 2.0 CLI
        code = test_engine_2.run_cli(
            suite_category=suite_cat,
            pattern_filter=pattern_filter,
            generate_html=gen_html,
            generate_json=True
        )
        if gen_html:
            h_path = os.path.join(test_engine_2.reports_dir, "test_report.html")
            from surascript.platform_linux import open_path_cross_platform
            open_path_cross_platform(h_path)
        sys.exit(code)

    elif mode in ("logs", "log"):
        from surascript.engine.sura_logger import sura_logger
        if "--clear" in args:
            sura_logger.clear()
            print("[SuraLogger] Log geçmişi temizlendi.")
        else:
            tail_n = 50
            if "--tail" in args:
                idx = args.index("--tail")
                if idx + 1 < len(args):
                    try:
                        tail_n = int(args[idx + 1])
                    except ValueError:
                        pass
            print(sura_logger.format_logs(limit=tail_n))

    elif mode in ("linux-check", "linux_check"):
        from surascript.platform_linux import get_linux_support_report
        rep = get_linux_support_report()
        print("\n=== SuraScript Resmi Linux Uyumluluk Raporu ===")
        print(f"Platform       : {rep['platform']} (display={rep['display_server']})")
        print(f"Python Modüller: {rep['python_modules']}")
        print(f"Sistem Araçları: {rep['tools']}")
        print(f"Standart       : {rep['linux_desktop_standard']}\n")

    elif mode in ("linux-desktop", "linux_desktop"):
        from surascript.platform_linux import install_linux_desktop_shortcut
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        p = install_linux_desktop_shortcut(repo_root)
        print(f"[Linux Desktop] Kısayol oluşturuldu: {p}")

    elif mode in ("build-linux", "linux-build", "appdir"):
        if len(args) < 2:
            print("Kullanım: python surascript/main.py build-linux <proje_veya_script.ss>")
            sys.exit(1)
        from surascript.platform_linux import package_linux_bundle
        res = package_linux_bundle(args[1])
        print(f"[Linux Build OK] Paket: {res['bundle_dir']} (SART: {res['compiled_sart_count']})")

    elif mode in ("swift-check", "check-swift"):
        import json
        from surascript.platform_swift import get_swift_support_report
        rep = get_swift_support_report()
        print("=== SuraScript Swift 6.x Platform Uyumluluk Raporu ===")
        print(json.dumps(rep, indent=2, ensure_ascii=False))

    elif mode in ("swift-builder", "swift", "apple-builder"):
        from surascript.editor.swift_builder import launch_swift_builder
        target = args[1] if len(args) > 1 else None
        print("SuraScript Swift 6.x & Apple Paket Stüdyosu açılıyor...")
        launch_swift_builder(prefill_script_path=target)

    elif mode in ("build-swift", "swift-build", "export-swift"):
        if len(args) < 2:
            print("Kullanım: python surascript/main.py build-swift <proje_veya_script.ss> [--out <dir>] [--compile] [--test]")
            sys.exit(1)
        from surascript.platform_swift import package_swift_project
        out_dir = None
        if "--out" in args:
            oidx = args.index("--out")
            if oidx + 1 < len(args):
                out_dir = args[oidx + 1]
        compile_now = "--compile" in args
        run_tests = "--test" in args
        res = package_swift_project(args[1], output_dir=out_dir, compile_native=compile_now, run_tests=run_tests)
        print(
            f"[SwiftPM 6.0 OK] Paket: {res['package_dir']} | Mod: {res['engine_mode'].upper()} "
            f"| Apple: {res['apple_framework']} | Syntax: {res['syntax_valid']} ({res['parsed_files']} dosya)"
        )
        if compile_now:
            print(f"[swift build] ok={res['compiled']} | exe={res['executable_path']}")
            if not res["compiled"] and res.get("build_stderr"):
                print(res["build_stderr"])
        if run_tests:
            print(f"[swift test] ok={res['tests_passed']}")

    elif mode in ("filestudio", "file-studio", "files", "surafile"):
        from surascript.editor.file_studio import launch_file_studio
        target_path = args[1] if len(args) > 1 else None
        print("Sura File Studio başlatılıyor...")
        launch_file_studio(initial_path=target_path)

    elif mode in ("file-validate", "validate-file"):
        if len(args) < 2:
            print("Kullanım: python surascript/main.py file-validate <dosya>")
            sys.exit(1)
        from surascript.engine.file_registry import load_sura_file, validate_document
        doc, meta = load_sura_file(args[1])
        res = validate_document(doc, expected_extension=meta.get("extension"))
        print(f"[Sura File Registry] {res.format_name} ({res.extension}) | Depolama: {meta['encoding']}")
        print(f"Durum: {'GECERLI (PASS)' if res.valid else 'HATALI (FAIL)'}")
        for err in res.errors:
            print(f"  [HATA] {err}")
        for warn in res.warnings:
            print(f"  [UYARI] {warn}")
        sys.exit(0 if res.valid else 1)

    elif mode in ("file-convert", "convert-file"):
        if len(args) < 2:
            print("Kullanım: python surascript/main.py file-convert <dosya> [--binary|--json] [--out <hedef>]")
            sys.exit(1)
        from surascript.engine.file_registry import convert_sura_storage
        to_bin = True if "--binary" in args else (False if "--json" in args else None)
        out_path = None
        if "--out" in args:
            oidx = args.index("--out")
            if oidx + 1 < len(args):
                out_path = args[oidx + 1]
        res = convert_sura_storage(args[1], target_path=out_path, to_binary=to_bin)
        print(f"[Dönüştürme Tamamlandı] {res['source_encoding']} -> {res['encoding']} | Boyut: {res['bytes_written']} bayt | {res['path']}")

    elif mode in ("shield", "security-center", "ssc"):
        from surascript.editor.security_center import launch_security_center
        print("Sura Security Center (Sura Shield SSA v1.0) başlatılıyor...")
        launch_security_center()

    elif mode in ("security-lab", "ssl", "shield-lab"):
        from surascript.security_shield.security_lab import SuraSecurityLab
        lab = SuraSecurityLab()
        rep = lab.run_all()
        print(f"\n[Sura Security Lab] Toplam: {rep['total']} | Gecen: {rep['passed']} | Kalan: {rep['failed']}")
        for item in rep["results"]:
            badge = "PASS" if item["passed"] else "FAIL"
            print(f"  [{badge}] {item['check_id']} ({item['duration_ms']}ms): {item['detail']}")
        if "--sdiag" in args:
            sidx = args.index("--sdiag")
            if sidx + 1 < len(args):
                saved = lab.export_sdiag_report(args[sidx + 1], rep)
                print(f"[Sura Security Lab] .sdiag raporu yazıldı: {saved}")
        sys.exit(0 if rep["all_passed"] else 1)

    elif mode in ("ide-check", "ide-guard"):
        if len(args) < 2:
            print("Kullanım: python surascript/main.py ide-check <proje_klasoru>")
            sys.exit(1)
        from surascript.engine.file_registry import verify_project_ecosystem_integrity
        from surascript.security_shield.ide_guard import SuraExternalIDEBlockedError, assert_authorized_sura_environment
        try:
            assert_authorized_sura_environment(project_dir=args[1], check_windows=True)
            res = verify_project_ecosystem_integrity(args[1], raise_on_error=True)
            print(f"[Sura IDE Guard] YETKİLİ ERİŞİM OK ({len(res['present_formats'])}/8 format)")
            sys.exit(0)
        except Exception as exc:
            print(f"[SURA SHIELD HATA] {exc}", file=sys.stderr)
            sys.exit(1)

    elif mode in ("register-associations", "bind-sura-files"):
        from surascript.security_shield.ide_guard import register_windows_file_associations
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        res = register_windows_file_associations(repo_root)
        print(f"[Sura IDE Guard] İlişkilendirme tamamlandı: {res}")

    else:
        print(f"Bilinmeyen komut: '{mode}'")


if __name__ == "__main__":
    main()
