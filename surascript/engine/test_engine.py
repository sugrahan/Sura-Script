"""
SuraScript Test Engine 2.0 — Enterprise-Grade Verification, Benchmark & Quality Assurance Suite.
Lead Architect & System Engineer: Supra
SuraScript 2027.01 Genesis Edition

Features:
- Categorized test discovery (Core, 2D, 3D, AI, Security, Mobile, Editor, Audio, Healer, All)
- ANSI terminal visualizer with box-drawing and millisecond profiling
- Micro-benchmark and throughput suite (A*, Shadow Memory, Double Buffer, Command Hub, Math)
- Standalone HTML5 and JSON diagnostic report generation
- Thread-safe background execution with real-time UI callbacks
- Self-healing integration with BugEngine 2.0
"""

import os
import sys
import time
import json
import unittest
import threading
from typing import Dict, List, Any, Optional, Callable, Set

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from surascript.version import CURRENT_VERSION, CURRENT_RELEASE_NAME, AUTHOR, COPYRIGHT

# Terminal color codes (safe fallback on raw consoles)
USE_ANSI = sys.platform != "win32" or ("ANSICON" in os.environ or "WT_SESSION" in os.environ or os.environ.get("TERM") == "xterm-256color")
if os.name == "nt":
    # Enable VT100 on modern Windows cmd/powershell
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        USE_ANSI = True
    except Exception:
        pass

C_RESET = "\033[0m" if USE_ANSI else ""
C_BOLD = "\033[1m" if USE_ANSI else ""
C_DIM = "\033[2m" if USE_ANSI else ""
C_GREEN = "\033[32m" if USE_ANSI else ""
C_RED = "\033[31m" if USE_ANSI else ""
C_YELLOW = "\033[33m" if USE_ANSI else ""
C_CYAN = "\033[36m" if USE_ANSI else ""
C_BLUE = "\033[34m" if USE_ANSI else ""
C_MAGENTA = "\033[35m" if USE_ANSI else ""


# ==============================================================================
# SUITE CATEGORY MAPPINGS
# ==============================================================================

CATEGORY_MAP: Dict[str, List[str]] = {
    "core": [
        "TestCommandsHub",
        "TestGameplayEngine",
        "TestSuraScriptRunner",
        "TestModernSuraScriptCommands",
        "TestAllSystemCommandsAndCLI"
    ],
    "render2d": [
        "TestANSIRenderer",
        "TestAnimationAndPixelEditor",
        "TestAssetEngine"
    ],
    "render3d": [
        "TestSuraGLEngine",
        "TestModelAndAnimationEngine",
        "TestBlendModelSupport",
        "TestModelMultiTextureAndCompanionAnimations",
        "TestSuraScriptModelEditor"
    ],
    "ai": [
        "TestEnemyEngine",
        "TestMiniWarAndParodyMultiplayer"
    ],
    "security": [
        "TestShadowMemoryAndSecurity",
        "TestSecurityVulnerabilityMitigations"
    ],
    "mobile": [
        "TestMobileAndApkBuilder",
        "TestMobileVirtualControlsAndHaptics"
    ],
    "editor": [
        "TestProjectManagerAndExeBuilder",
        "TestExeBuilderHelpers",
        "TestAdvancedAssetsStudioAndDocking",
        "TestSettingsRegistryAndExpandedFeatures"
    ],
    "audio": [
        "TestBirdAudioAndShaders"
    ],
    "healer": [
        "TestBugEngine"
    ],
    "testing": [
        "TestTestEngineCore"
    ]
}

CATEGORY_TITLES: Dict[str, str] = {
    "core": "🎮 Çekirdek & Betik Motoru",
    "render2d": "🎨 2D ANSI & Piksel Render",
    "render3d": "🧊 3D SuraGL & Geometri Hattı",
    "ai": "🧠 Yapay Zeka, A* & Karar Ağacı",
    "security": "🛡️ Güvenlik & Shadow Memory",
    "mobile": "📱 Mobil APK & Dokunmatik",
    "editor": "📦 Editör, Varlıklar & Derleyici",
    "audio": "🔊 Ses & Akustik Mikser",
    "healer": "🛠️ BugEngine Deterministik Onarım",
    "testing": "🧪 Test Engine 2.0 Çekirdeği"
}


# ==============================================================================
# CUSTOM TEST RESULT WITH PROFILING & CALLBACKS
# ==============================================================================

class SuraScriptTestResult(unittest.TestResult):
    """
    Detailed test result tracker providing millisecond timings, category tagging,
    and live callback notifications for GUI or terminal outputs.
    """

    def __init__(self,
                 on_test_start: Optional[Callable[[Dict[str, Any]], None]] = None,
                 on_test_complete: Optional[Callable[[Dict[str, Any]], None]] = None):
        super().__init__()
        self.on_test_start = on_test_start
        self.on_test_complete = on_test_complete
        self.test_records: List[Dict[str, Any]] = []
        self._start_time: float = 0.0
        self._current_test_start: float = 0.0
        self._total_start_time = time.time()
        self.total_elapsed_sec: float = 0.0

    def startTest(self, test: unittest.TestCase):
        super().startTest(test)
        self._current_test_start = time.perf_counter()
        test_info = self._get_test_info(test, status="RUNNING", duration_ms=0.0)
        if self.on_test_start:
            try:
                self.on_test_start(test_info)
            except Exception:
                pass

    def addSuccess(self, test: unittest.TestCase):
        super().addSuccess(test)
        elapsed_ms = (time.perf_counter() - self._current_test_start) * 1000.0
        rec = self._get_test_info(test, status="PASS", duration_ms=elapsed_ms)
        self.test_records.append(rec)
        if self.on_test_complete:
            try:
                self.on_test_complete(rec)
            except Exception:
                pass

    def addFailure(self, test: unittest.TestCase, err):
        super().addFailure(test, err)
        elapsed_ms = (time.perf_counter() - self._current_test_start) * 1000.0
        err_msg = self._exc_info_to_string(err, test)
        rec = self._get_test_info(test, status="FAIL", duration_ms=elapsed_ms, error=err_msg)
        self.test_records.append(rec)
        if self.on_test_complete:
            try:
                self.on_test_complete(rec)
            except Exception:
                pass

    def addError(self, test: unittest.TestCase, err):
        super().addError(test, err)
        elapsed_ms = (time.perf_counter() - self._current_test_start) * 1000.0
        err_msg = self._exc_info_to_string(err, test)
        rec = self._get_test_info(test, status="ERROR", duration_ms=elapsed_ms, error=err_msg)
        self.test_records.append(rec)
        if self.on_test_complete:
            try:
                self.on_test_complete(rec)
            except Exception:
                pass

    def addSkip(self, test: unittest.TestCase, reason: str):
        super().addSkip(test, reason)
        elapsed_ms = (time.perf_counter() - self._current_test_start) * 1000.0
        rec = self._get_test_info(test, status="SKIP", duration_ms=elapsed_ms, reason=reason)
        self.test_records.append(rec)
        if self.on_test_complete:
            try:
                self.on_test_complete(rec)
            except Exception:
                pass

    def stopTestRun(self):
        super().stopTestRun()
        self.total_elapsed_sec = time.time() - self._total_start_time

    def _get_test_info(self, test: unittest.TestCase, status: str, duration_ms: float, error: str = "", reason: str = "") -> Dict[str, Any]:
        cls_name = test.__class__.__name__
        method_name = test._testMethodName
        doc = getattr(getattr(test, method_name, None), "__doc__", "") or ""
        doc = doc.strip().split("\n")[0] if doc else ""

        # Determine category
        cat = "other"
        for c_id, classes in CATEGORY_MAP.items():
            if cls_name in classes:
                cat = c_id
                break

        return {
            "id": f"{cls_name}.{method_name}",
            "class": cls_name,
            "method": method_name,
            "category": cat,
            "category_title": CATEGORY_TITLES.get(cat, cat.title()),
            "doc": doc,
            "status": status,
            "duration_ms": round(duration_ms, 2),
            "error": error,
            "reason": reason
        }

    def get_summary_dict(self) -> Dict[str, Any]:
        total = len(self.test_records)
        passed = sum(1 for r in self.test_records if r["status"] == "PASS")
        failed = sum(1 for r in self.test_records if r["status"] == "FAIL")
        errors = sum(1 for r in self.test_records if r["status"] == "ERROR")
        skipped = sum(1 for r in self.test_records if r["status"] == "SKIP")
        pass_rate = (passed / total * 100.0) if total > 0 else 0.0

        # Category breakdown
        cat_stats: Dict[str, Dict[str, Any]] = {}
        for r in self.test_records:
            c = r["category"]
            if c not in cat_stats:
                cat_stats[c] = {
                    "category": c,
                    "title": CATEGORY_TITLES.get(c, c),
                    "total": 0, "pass": 0, "fail": 0, "error": 0, "skip": 0,
                    "total_ms": 0.0
                }
            cat_stats[c]["total"] += 1
            if r["status"] == "PASS":
                cat_stats[c]["pass"] += 1
            elif r["status"] == "FAIL":
                cat_stats[c]["fail"] += 1
            elif r["status"] == "ERROR":
                cat_stats[c]["error"] += 1
            elif r["status"] == "SKIP":
                cat_stats[c]["skip"] += 1
            cat_stats[c]["total_ms"] += r["duration_ms"]

        return {
            "engine": "SuraScript Test Engine 2.0",
            "author": AUTHOR,
            "version": CURRENT_VERSION,
            "release": CURRENT_RELEASE_NAME,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_elapsed_sec": round(self.total_elapsed_sec, 3),
            "total": total,
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "skipped": skipped,
            "pass_rate_pct": round(pass_rate, 2),
            "status": "SUCCESS" if (failed == 0 and errors == 0) else "FAILED",
            "categories": list(cat_stats.values()),
            "records": self.test_records
        }


# ==============================================================================
# TEST ENGINE 2.0 CORE CONTROLLER
# ==============================================================================

class SuraScriptTestEngine:
    """
    Main controller for SuraScript Test Engine 2.0.
    Handles test discovery, filtered execution, benchmarking, and reporting.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SuraScriptTestEngine, cls).__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        self.project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        self.reports_dir = os.path.join(self.project_root, "reports")
        os.makedirs(self.reports_dir, exist_ok=True)
        self.last_results: Optional[Dict[str, Any]] = None

    def discover_test_suite(self, suite_category: str = "all", pattern_filter: str = "") -> unittest.TestSuite:
        """
        Discovers tests from `tests/test_engines.py` filtered by category or name pattern.
        """
        from tests import test_engines

        loader = unittest.TestLoader()
        full_suite = loader.loadTestsFromModule(test_engines)

        if suite_category == "all" and not pattern_filter:
            return full_suite

        filtered_suite = unittest.TestSuite()

        # Target class filter
        target_classes: Optional[Set[str]] = None
        if suite_category != "all" and suite_category in CATEGORY_MAP:
            target_classes = set(CATEGORY_MAP[suite_category])

        for test_case in self._flatten_suite(full_suite):
            cls_name = test_case.__class__.__name__
            method_name = test_case._testMethodName

            # Category match
            if target_classes is not None and cls_name not in target_classes:
                continue

            # Pattern match
            if pattern_filter:
                pf = pattern_filter.lower()
                if pf not in cls_name.lower() and pf not in method_name.lower():
                    continue

            filtered_suite.addTest(test_case)

        return filtered_suite

    def _flatten_suite(self, suite: unittest.TestSuite) -> List[unittest.TestCase]:
        tests = []
        for item in suite:
            if isinstance(item, unittest.TestSuite):
                tests.extend(self._flatten_suite(item))
            elif isinstance(item, unittest.TestCase):
                tests.append(item)
        return tests

    def run_tests(self,
                  suite_category: str = "all",
                  pattern_filter: str = "",
                  on_test_start: Optional[Callable[[Dict[str, Any]], None]] = None,
                  on_test_complete: Optional[Callable[[Dict[str, Any]], None]] = None) -> SuraScriptTestResult:
        """
        Runs the test suite and returns the rich SuraScriptTestResult instance.
        """
        suite = self.discover_test_suite(suite_category=suite_category, pattern_filter=pattern_filter)
        result = SuraScriptTestResult(on_test_start=on_test_start, on_test_complete=on_test_complete)
        suite.run(result)
        result.stopTestRun()
        self.last_results = result.get_summary_dict()
        return result

    # ==========================================================================
    # CLI VISUAL RUNNER
    # ==========================================================================

    def run_cli(self,
                suite_category: str = "all",
                pattern_filter: str = "",
                generate_html: bool = False,
                generate_json: bool = True) -> int:
        """
        CLI execution with SuraScript box drawing, real-time colors, and summaries.
        """
        suite_title = CATEGORY_TITLES.get(suite_category, suite_category.title()) if suite_category != "all" else "Tüm Sistem Motorları (Full Suite)"

        print(f"\n{C_CYAN}╔══════════════════════════════════════════════════════════════════════════════════╗{C_RESET}")
        print(f"{C_CYAN}║{C_BOLD}   🧪 SURASCRIPT TEST ENGINE 2.0 — SİSTEM BÜTÜNLÜK & DOĞRULAMA SUITE             {C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}   Sistem Mimarı: {AUTHOR:<16} Sürüm: {CURRENT_VERSION} ({CURRENT_RELEASE_NAME}) {C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}║{C_RESET}   Hedef Kategori: {suite_title:<62} {C_CYAN}║{C_RESET}")
        print(f"{C_CYAN}╚══════════════════════════════════════════════════════════════════════════════════╝{C_RESET}\n")

        print(f"{C_DIM}Testler hazırlanıyor ve dinamik modül keşfi yapılıyor...{C_RESET}\n")

        def _cli_on_start(info):
            pass

        def _cli_on_complete(info):
            st = info["status"]
            dur = f"{info['duration_ms']:>6.1f}ms"
            cat = f"[{info['category']}]"
            name = f"{info['class']}.{info['method']}"

            if st == "PASS":
                print(f"  {C_GREEN}✔ [PASS]{C_RESET} [{dur}] {C_DIM}{cat:<12}{C_RESET} {name}")
            elif st == "FAIL":
                print(f"  {C_RED}✖ [FAIL]{C_RESET} [{dur}] {C_RED}{cat:<12} {name}{C_RESET}")
                if info.get("error"):
                    print(f"      {C_YELLOW}↳ Hata: {info['error'].strip().splitlines()[-1]}{C_RESET}")
            elif st == "ERROR":
                print(f"  {C_RED}🔥 [ERR!]{C_RESET} [{dur}] {C_RED}{cat:<12} {name}{C_RESET}")
                if info.get("error"):
                    print(f"      {C_RED}↳ İstisna: {info['error'].strip().splitlines()[-1]}{C_RESET}")
            elif st == "SKIP":
                print(f"  {C_YELLOW}⚡ [SKIP]{C_RESET} [{dur}] {C_YELLOW}{cat:<12} {name} ({info.get('reason','')}){C_RESET}")

        result = self.run_tests(
            suite_category=suite_category,
            pattern_filter=pattern_filter,
            on_test_start=_cli_on_start,
            on_test_complete=_cli_on_complete
        )

        summary = result.get_summary_dict()

        # Print Category Table
        print(f"\n{C_CYAN}┌──────────────────────────────────────────────────────────────────────────────────┐{C_RESET}")
        print(f"{C_CYAN}│  KATEGORİ ANALİZ TABLOSU                                                         │{C_RESET}")
        print(f"{C_CYAN}├──────────────────────────────────────┬───────┬───────┬───────┬──────────┬────────┤{C_RESET}")
        print(f"{C_CYAN}│{C_RESET} {'Kategori':<36} │ {'Top.':<5} │ {'Baş.':<5} │ {'Hata':<5} │ {'Oran %':<8} │ {'Süre':<6} {C_CYAN}│{C_RESET}")
        print(f"{C_CYAN}├──────────────────────────────────────┼───────┼───────┼───────┼──────────┼────────┤{C_RESET}")

        for cat in summary["categories"]:
            c_name = cat["title"][:36]
            tot = cat["total"]
            p = cat["pass"]
            f = cat["fail"] + cat["error"]
            rate = f"%{(p/tot*100):.1f}" if tot > 0 else "%0"
            s_sec = f"{cat['total_ms']/1000.0:.2f}s"
            status_col = C_GREEN if f == 0 else C_RED
            print(f"{C_CYAN}│{C_RESET} {c_name:<36} │ {tot:<5} │ {p:<5} │ {status_col}{f:<5}{C_RESET} │ {rate:<8} │ {s_sec:<6} {C_CYAN}│{C_RESET}")

        print(f"{C_CYAN}└──────────────────────────────────────┴───────┴───────┴───────┴──────────┴────────┘{C_RESET}")

        # Summary box
        status_banner = f"{C_GREEN}BAŞARILI (TÜM TESTLER GEÇTİ){C_RESET}" if summary["status"] == "SUCCESS" else f"{C_RED}BAŞARISIZ (HATALAR BULUNDU){C_RESET}"
        print(f"\n{C_BOLD}SONUÇ:{C_RESET} {status_banner}")
        print(f"Toplam Test: {summary['total']}  |  {C_GREEN}Başarılı: {summary['passed']}{C_RESET}  |  {C_RED}Başarısız: {summary['failed']}{C_RESET}  |  {C_RED}Hata: {summary['errors']}{C_RESET}  |  Başarı Oranı: %{summary['pass_rate_pct']}  |  Süre: {summary['total_elapsed_sec']} sn\n")

        # Save reports
        if generate_json:
            j_path = os.path.join(self.reports_dir, "test_report.json")
            self.generate_json_report(summary, j_path)
            print(f"{C_DIM}JSON Raporu Kaydedildi : {j_path}{C_RESET}")

        if generate_html:
            h_path = os.path.join(self.reports_dir, "test_report.html")
            self.generate_html_report(summary, h_path)
            print(f"{C_CYAN}HTML Raporu Üretildi   : {h_path}{C_RESET}")

        return 0 if summary["status"] == "SUCCESS" else 1

    # ==========================================================================
    # BENCHMARK SUITE
    # ==========================================================================

    def run_benchmarks(self) -> Dict[str, Any]:
        """
        Runs comprehensive micro-benchmarks on core SuraScript algorithms.
        """
        from surascript.engine.enemy_engine import a_star_pathfind
        from surascript.engine.renderer import ANSIRenderer
        from surascript.engine.commands import commands_hub
        from surascript.engine.runner import SuraScriptRunner
        import numpy as np

        benchmarks: List[Dict[str, Any]] = []

        # 1. A* Pathfinding Benchmark
        start_t = time.perf_counter()
        obstacles = {(i, 10) for i in range(5, 30)}
        a_star_ops = 0
        while time.perf_counter() - start_t < 0.25:
            a_star_pathfind((0, 0), (25, 20), obstacles)
            a_star_ops += 1
        a_star_time = time.perf_counter() - start_t
        ops_per_sec = int(a_star_ops / a_star_time)
        benchmarks.append({
            "name": "A* Pathfinding Engine",
            "metric": f"{ops_per_sec:,} yol/sn",
            "category": "Yapay Zeka & Arama",
            "score": ops_per_sec
        })

        # 2. Shadow Memory Integrity Benchmark
        from surascript.engine.security import ShadowMemory
        sm = ShadowMemory()
        start_t = time.perf_counter()
        sm_ops = 0
        while time.perf_counter() - start_t < 0.25:
            sm.set_value("hp", 100 + sm_ops)
            _ = sm.get_value("hp")
            sm_ops += 1
        sm_time = time.perf_counter() - start_t
        sm_ops_sec = int(sm_ops / sm_time)
        benchmarks.append({
            "name": "Shadow Memory Anti-Tampering",
            "metric": f"{sm_ops_sec:,} XOR doğrulama/sn",
            "category": "Bellek Güvenliği",
            "score": sm_ops_sec
        })

        # 3. ANSI Double-Buffering Render Throughput
        import io
        old_stdout = sys.stdout
        capture_io = io.StringIO()
        try:
            sys.stdout = capture_io
            renderer = ANSIRenderer(width=60, height=30)
            start_t = time.perf_counter()
            frames = 0
            while time.perf_counter() - start_t < 0.25:
                renderer.clear_buffer()
                renderer.draw_text(2, 2, f"FPS Test Frame {frames}")
                renderer.draw_box(4, 4, 30, 15, title="Benchmark")
                renderer.render()
                frames += 1
            fps_time = time.perf_counter() - start_t
        finally:
            sys.stdout = old_stdout

        fps = int(frames / fps_time)
        benchmarks.append({
            "name": "2D ANSI Çift Tamponlu Render",
            "metric": f"{fps:,} FPS Tampon Çizimi",
            "category": "2D Grafik Hattı",
            "score": fps * 10
        })

        # 4. Dot-Notation Command Dispatcher
        runner = SuraScriptRunner()
        start_t = time.perf_counter()
        disp_calls = 0
        while time.perf_counter() - start_t < 0.25:
            commands_hub.execute("GAMEPLAY:SET_HP", runner.context, "100")
            commands_hub.execute("GAMEPLAY:ADD_GOLD", runner.context, "10")
            disp_calls += 2
        disp_time = time.perf_counter() - start_t
        disp_ops_sec = int(disp_calls / disp_time)
        benchmarks.append({
            "name": "Dot-Notation Komut Dağıtım Hattı",
            "metric": f"{disp_ops_sec:,} çağrı/sn",
            "category": "Komut Yürütme",
            "score": disp_ops_sec
        })

        # 5. 3D Matrix & Math Projections
        start_t = time.perf_counter()
        m_ops = 0
        m1 = np.eye(4, dtype=np.float32)
        m2 = np.ones((4, 4), dtype=np.float32)
        while time.perf_counter() - start_t < 0.25:
            _ = np.dot(m1, m2)
            m_ops += 1
        m_time = time.perf_counter() - start_t
        m_ops_sec = int(m_ops / m_time)
        benchmarks.append({
            "name": "SuraGL 3D Matris & Vektör Hattı",
            "metric": f"{m_ops_sec:,} 4x4 çarpım/sn",
            "category": "3D Matematik",
            "score": m_ops_sec
        })

        # Calculate unified SuraScript Performance Index
        total_score = sum(b["score"] for b in benchmarks)
        perf_index = int(total_score / 1000)

        res = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "author": AUTHOR,
            "version": CURRENT_VERSION,
            "performance_index": perf_index,
            "benchmarks": benchmarks
        }
        return res

    # ==========================================================================
    # REPORT GENERATORS (JSON & HTML)
    # ==========================================================================

    def generate_json_report(self, summary: Dict[str, Any], filepath: str):
        """Saves machine-readable JSON report."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    def generate_html_report(self, summary: Dict[str, Any], filepath: str):
        """Generates rich, self-contained, responsive HTML5 diagnostic report."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        rows_html = []
        for r in summary["records"]:
            st = r["status"]
            badge_class = "badge-pass" if st == "PASS" else ("badge-fail" if st in ("FAIL", "ERROR") else "badge-skip")
            dur = f"{r['duration_ms']:.1f} ms"
            err_box = f"<pre class='error-box'>{r['error']}</pre>" if r.get("error") else ""
            rows_html.append(f"""
            <tr>
                <td><span class='badge {badge_class}'>{st}</span></td>
                <td><strong>{r['method']}</strong><br><span class='subtext'>{r['class']}</span></td>
                <td><span class='tag'>{r['category_title']}</span></td>
                <td style='text-align: right;'>{dur}</td>
                <td>{r['doc']}{err_box}</td>
            </tr>
            """)

        cat_cards_html = []
        for c in summary["categories"]:
            rate = (c['pass'] / c['total'] * 100.0) if c['total'] > 0 else 0
            color = "#28a745" if c['fail'] + c['error'] == 0 else "#dc3545"
            cat_cards_html.append(f"""
            <div class='cat-card'>
                <div class='cat-title'>{c['title']}</div>
                <div class='cat-rate' style='color: {color};'>%{rate:.1f}</div>
                <div class='cat-sub'>{c['pass']}/{c['total']} Test Geçti • {c['total_ms']/1000.0:.2f}s</div>
            </div>
            """)

        html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>SuraScript Test Engine 2.0 Raporu</title>
    <style>
        body {{
            background: linear-gradient(135deg, #DCE6F5 0%, #E6ECFA 55%, #D5E5F8 100%);
            color: #252529;
            font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif;
            margin: 0;
            padding: 28px;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        .header {{
            background: rgba(250, 249, 254, 0.85);
            backdrop-filter: blur(18px);
            border: 1px solid #C5D5EA;
            border-radius: 14px;
            padding: 20px 26px;
            margin-bottom: 22px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 8px 24px rgba(37, 37, 41, 0.06);
        }}
        .header h1 {{
            margin: 0 0 6px 0;
            font-size: 22px;
            color: #252529;
        }}
        .header .meta {{
            color: #6C6C74;
            font-size: 13px;
        }}
        .kpi-row {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 16px;
            margin-bottom: 22px;
        }}
        .kpi-card {{
            background: rgba(250, 249, 254, 0.88);
            border: 1px solid #C5D5EA;
            border-radius: 12px;
            padding: 16px;
            text-align: center;
        }}
        .kpi-num {{
            font-size: 28px;
            font-weight: bold;
            margin: 4px 0;
            color: #4A90E2;
        }}
        .kpi-lbl {{
            font-size: 12px;
            color: #6C6C74;
            text-transform: uppercase;
        }}
        .cats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
            gap: 12px;
            margin-bottom: 24px;
        }}
        .cat-card {{
            background: rgba(250, 249, 254, 0.88);
            border: 1px solid #C5D5EA;
            border-radius: 12px;
            padding: 14px 16px;
        }}
        .cat-title {{
            font-size: 14px;
            font-weight: bold;
            color: #252529;
            margin-bottom: 4px;
        }}
        .cat-rate {{
            font-size: 20px;
            font-weight: bold;
        }}
        .cat-sub {{
            font-size: 12px;
            color: #6C6C74;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background: #FAF9FE;
            border: 1px solid #C5D5EA;
            border-radius: 12px;
            overflow: hidden;
            font-size: 13px;
        }}
        th, td {{
            padding: 10px 14px;
            border-bottom: 1px solid #DCE6F5;
            text-align: left;
        }}
        th {{
            background: #E1E6F6;
            color: #252529;
            font-weight: 600;
        }}
        tr:hover {{
            background: #F0F6FF;
        }}
        .badge {{
            display: inline-block;
            padding: 3px 8px;
            border-radius: 6px;
            font-size: 11px;
            font-weight: bold;
        }}
        .badge-pass {{ background: #34C759; color: white; }}
        .badge-fail {{ background: #EF4444; color: white; }}
        .badge-skip {{ background: #F59E0B; color: white; }}
        .tag {{
            background: #DCE9FA;
            color: #2563EB;
            padding: 2px 8px;
            border-radius: 6px;
            font-size: 11px;
        }}
        .subtext {{
            font-size: 11px;
            color: #6C6C74;
        }}
        .error-box {{
            background: #FEE2E2;
            color: #B91C1C;
            padding: 8px;
            border-radius: 8px;
            font-family: monospace;
            font-size: 11px;
            overflow-x: auto;
            margin-top: 6px;
        }}
        .footer {{
            margin-top: 32px;
            text-align: center;
            color: #6C6C74;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1>🧪 SuraScript Test Engine 2.0 Raporu</h1>
                <div class="meta">
                    Mimar: <strong>{summary['author']}</strong> • Sürüm: <strong>{summary['version']} ({summary['release']})</strong> • Tarih: {summary['timestamp']}
                </div>
            </div>
            <div style="text-align: right;">
                <div style="font-size: 24px; font-weight: bold; color: {'#28a745' if summary['status']=='SUCCESS' else '#dc3545'};">
                    {summary['status']}
                </div>
                <div class="meta">Toplam Süre: {summary['total_elapsed_sec']} sn</div>
            </div>
        </div>

        <div class="kpi-row">
            <div class="kpi-card">
                <div class="kpi-lbl">Toplam Test</div>
                <div class="kpi-num" style="color: #00e5ff;">{summary['total']}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-lbl">Başarılı</div>
                <div class="kpi-num" style="color: #28a745;">{summary['passed']}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-lbl">Başarısız / Hata</div>
                <div class="kpi-num" style="color: #dc3545;">{summary['failed'] + summary['errors']}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-lbl">Başarı Oranı</div>
                <div class="kpi-num" style="color: #ffaa00;">%{summary['pass_rate_pct']}</div>
            </div>
        </div>

        <h3 style="color: #9cdcfe; margin-bottom: 12px;">📊 Kategori Özetleri</h3>
        <div class="cats-grid">
            {''.join(cat_cards_html)}
        </div>

        <h3 style="color: #9cdcfe; margin-bottom: 12px;">📋 Ayrıntılı Test Kayıtları</h3>
        <table>
            <thead>
                <tr>
                    <th style="width: 70px;">Durum</th>
                    <th style="width: 280px;">Test Adı & Sınıfı</th>
                    <th style="width: 170px;">Kategori</th>
                    <th style="width: 80px; text-align: right;">Süre</th>
                    <th>Açıklama / Teşhis</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows_html)}
            </tbody>
        </table>

        <div class="footer">
            SuraScript 2027.01 Genesis Edition • Geliştirici & Mimar: {AUTHOR} • {COPYRIGHT}
        </div>
    </div>
</body>
</html>
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)


# Global Singleton Instance
test_engine_2 = SuraScriptTestEngine()
