"""
Tests for SuraScript Official Swift 6.x & Apple SwiftPM Compatibility:
  1. Toolchain detection & honest host capability reporting (`get_swift_support_report`)
  2. 2D SuraScript + SART -> SwiftPM 6.0 + SpriteKit + C-Bridge package generation & `swiftc -parse` verification
  3. 3D SuraGL -> SwiftPM 6.0 + RealityKit (non-deprecated) package generation & `swiftc -parse` verification
  4. `SuraScriptSwiftBuilder` studio UI, `SuraScriptCodeEditor.open_swift_builder`, and `main.py` CLI commands
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from surascript.engine.sart import SartDocument
from surascript.platform_swift import (
    get_swift_support_report,
    package_swift_project,
    verify_swift_syntax,
)
from surascript.editor.swift_builder import SuraScriptSwiftBuilder, build_swift_headless


class TestSwiftCompatibility(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="surascript_swift_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_swift_support_report_and_honesty(self):
        rep = get_swift_support_report()
        self.assertIn("swift_available", rep)
        self.assertEqual(rep["swift_tools_version"], "6.0")
        self.assertIn("SpriteKit", rep["recommended_apple_2d_framework"])
        self.assertIn("RealityKit", rep["recommended_apple_3d_framework"])
        self.assertIn("limitations", rep)
        if sys.platform != "darwin":
            self.assertFalse(rep["can_compile_apple_frameworks"])

    def test_2d_swiftpm_generation_sart_and_syntax_check(self):
        proj = os.path.join(self.tmp_dir, "proj_2d")
        os.makedirs(os.path.join(proj, "behaviors"), exist_ok=True)
        with open(os.path.join(proj, "project.json"), "w", encoding="utf-8") as f:
            json.dump({"title": "Yildiz Savascisi", "engine_mode": "2d", "main_script": "main.ss"}, f)
        with open(os.path.join(proj, "main.ss"), "w", encoding="utf-8") as f:
            f.write(
                'VAR hero = "Kaptan"\n'
                '.engine2d.clear/#161b26\n'
                '.gameplay.heal/15\n'
                '.gameplay.coin/40\n'
                '.print/Merhaba $hero\n'
            )
        SartDocument(name="GuardAI").save(os.path.join(proj, "behaviors", "guard.sart"))

        res = package_swift_project(proj, output_dir=os.path.join(self.tmp_dir, "dist"))
        self.assertEqual(res["engine_mode"], "2d")
        self.assertEqual(res["apple_framework"], "SpriteKit + Metal")
        self.assertTrue(res["c_bridge_included"])
        self.assertGreaterEqual(res["compiled_sart_count"], 1)

        pkg = res["package_dir"]
        with open(os.path.join(pkg, "Package.swift"), "r", encoding="utf-8") as f:
            manifest = f.read()
        self.assertTrue(manifest.startswith("// swift-tools-version:6.0"))
        self.assertIn("SuraRuntimeCore", manifest)
        self.assertIn("SuraNativeC", manifest)
        self.assertTrue(os.path.isfile(os.path.join(pkg, "AppleApp", "Sura2DSpriteScene.swift")))
        self.assertFalse(os.path.exists(os.path.join(pkg, "AppleApp", "Sura3DRealityScene.swift")))

        rep = get_swift_support_report()
        if rep["syntax_check_available"]:
            self.assertTrue(res["syntax_valid"], msg=res.get("syntax_errors", ""))
            self.assertGreaterEqual(res["parsed_files"], 6)

    def test_3d_swiftpm_uses_realitykit_not_scenekit(self):
        proj = os.path.join(self.tmp_dir, "proj_3d")
        os.makedirs(proj, exist_ok=True)
        ss_path = os.path.join(proj, "dungeon3d.ss")
        with open(ss_path, "w", encoding="utf-8") as f:
            f.write(
                '.suragl.init/1280/720/Zindan\n'
                '.suragl.camera/0/5/12\n'
                '.print/3D Sahne Hazir\n'
            )

        res = build_swift_headless(ss_path, output_dir=os.path.join(self.tmp_dir, "dist3d"), app_name="Zindan3D")
        self.assertEqual(res["engine_mode"], "3d")
        self.assertEqual(res["apple_framework"], "RealityKit + Metal")

        reality_swift = os.path.join(res["package_dir"], "AppleApp", "Sura3DRealityScene.swift")
        self.assertTrue(os.path.isfile(reality_swift))
        with open(reality_swift, "r", encoding="utf-8") as f:
            code = f.read()
        self.assertIn("import RealityKit", code)
        self.assertIn("RealityView", code)
        self.assertNotIn("import SceneKit", code)

        rep = get_swift_support_report()
        if rep["syntax_check_available"]:
            syn = verify_swift_syntax(res["package_dir"])
            self.assertTrue(syn["success"], msg=syn.get("stderr", ""))

    def test_swift_builder_ui_editor_and_cli_commands(self):
        ss = os.path.join(self.tmp_dir, "oyun.ss")
        with open(ss, "w", encoding="utf-8") as f:
            f.write('VAR hp = 100\n.print/Swift Test OK\n')

        # 1. Headless CLI swift-check & build-swift
        main_py = os.path.join(PROJECT_ROOT, "surascript", "main.py")
        p_chk = subprocess.run(
            [sys.executable, main_py, "swift-check"],
            cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=30,
            encoding="utf-8", errors="replace",
        )
        self.assertEqual(p_chk.returncode, 0, msg=p_chk.stderr)
        self.assertIn("swift_tools_version", p_chk.stdout)

        cli_out = os.path.join(self.tmp_dir, "cli_dist")
        p_bld = subprocess.run(
            [sys.executable, main_py, "build-swift", ss, "--out", cli_out],
            cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=30,
            encoding="utf-8", errors="replace",
        )
        self.assertEqual(p_bld.returncode, 0, msg=p_bld.stderr)
        self.assertIn("[SwiftPM 6.0 OK]", p_bld.stdout)
        self.assertTrue(os.path.isdir(os.path.join(cli_out, "oyun_SwiftPM")))

        # 2. GUI Studio & CodeEditor integration
        root = tk.Tk()
        root.withdraw()
        try:
            win = tk.Toplevel(root)
            sb = SuraScriptSwiftBuilder(win, prefill_script_path=ss, prefill_name="TestSwiftApp")
            self.assertIn("Swift", sb.lbl_toolchain.cget("text"))
            win.destroy()

            from surascript.editor.code_editor import SuraScriptCodeEditor
            ed = SuraScriptCodeEditor(root)
            sw_builder = ed.open_swift_builder()
            self.assertIsNotNone(sw_builder)
            sw_builder.win.destroy()
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
