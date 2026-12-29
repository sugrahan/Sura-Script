"""
Comprehensive verification tests for SuraScript Legacy (`CATEGORY:ACTION`) compatibility:
  1. Registry parity across all 80 `commands_hub.legacy_aliases` and `LEGACY_COMMAND_MAP`
  2. Real execution of `examples/game.ss` without stderr parser errors
  3. Quote-aware BugEngine preservation (`"W / A / S / D"`, commas inside quotes) & legacy modernization
  4. Case-insensitive legacy syntax, `IF ... GOTO ...`, `CALL ... / RETURN`, `:label`
  5. LivePreview & Swift 6.x SuraScriptRuntime legacy command handling
"""

import io
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from surascript.engine.bug_engine import LEGACY_COMMAND_MAP, bug_engine
from surascript.engine.commands import commands_hub
from surascript.engine.runner import SuraScriptRunner
from surascript.editor.live_preview import parse_live_preview_state
from surascript.platform_swift import get_swift_support_report, package_swift_project


class TestLegacyCompatibility(unittest.TestCase):
    def test_all_legacy_aliases_and_map_targets_valid(self):
        self.assertGreaterEqual(len(commands_hub.legacy_aliases), 80)
        self.assertGreaterEqual(len(LEGACY_COMMAND_MAP), 80)

        for leg, canon in commands_hub.legacy_aliases.items():
            self.assertIn(leg, commands_hub.registry)
            self.assertIn(canon, commands_hub.registry, msg=f"Missing canonical handler for {leg} -> {canon}")
            self.assertIsNotNone(commands_hub.get_handler(leg))
            self.assertIsNotNone(commands_hub.get_handler(leg.lower()))

        for leg, canon in LEGACY_COMMAND_MAP.items():
            dot_alt = canon.replace("_", ".")
            self.assertTrue(
                canon in commands_hub.registry or dot_alt in commands_hub.registry,
                msg=f"LEGACY_COMMAND_MAP invalid target: {leg} -> {canon}",
            )

    def test_examples_game_ss_runs_cleanly_without_parse_errors(self):
        err_buf = io.StringIO()
        runner = SuraScriptRunner(enforce_category_order=False)
        game_path = os.path.join(PROJECT_ROOT, "examples", "game.ss")
        with redirect_stderr(err_buf):
            runner.run_file(game_path)
        stderr_txt = err_buf.getvalue()
        self.assertNotIn("[SuraScript Error]", stderr_txt, msg=f"Unexpected legacy error:\n{stderr_txt}")
        self.assertEqual(runner.gameplay.hp, 100)
        self.assertEqual(runner.gameplay.gold, 15)
        self.assertGreater(len(runner.context.get("world_grid", {})), 100)

    def test_bug_engine_preserves_quoted_slashes_and_commas_on_legacy(self):
        src = (
            'IMAGE:DRAW_TEXT 14, 8, "• W / A / S / D veya Oklar", "white"\n'
            'GAMEPLAY:ADD_GOLD 50\n'
            'UI:TYPEWRITER 2, 3, "Selam, Kahraman!", "yellow", 10\n'
            'SURAGL:SET_SKYBOX night\n'
        )
        healed, diags = bug_engine.heal_script(src)
        self.assertIn('.image.draw.text/14/8/"• W / A / S / D veya Oklar"/"white"', healed)
        self.assertIn('.gameplay.add.coin/50', healed)
        self.assertIn('.ui.typewriter.text/2/3/"Selam, Kahraman!"/"yellow"/10', healed)
        self.assertIn('.suragl.set.skybox/night', healed)

    def test_legacy_flow_control_if_call_return_and_case_insensitivity(self):
        script = """
        $bonus = 25
        gameplay:set_hp 60
        GAMEPLAY:ADD_COIN $bonus
        CALL :boost
        IF $hp >= 80 GOTO :done
        GAMEPLAY:SET_HP 1
        GOTO :end
        :boost
        gameplay:heal 30
        RETURN
        :done
        GAMEPLAY:ADD_GOLD 10
        :end
        """
        runner = SuraScriptRunner(enforce_category_order=False)
        runner.execute_script(script)
        self.assertEqual(runner.gameplay.hp, 90)
        self.assertEqual(runner.gameplay.gold, 35)

    def test_live_preview_and_swift_legacy_support(self):
        lp_2d = parse_live_preview_state(
            'GAMEPLAY:SET_HP 80\nGAMEPLAY:ADD_GOLD 45\nIMAGE:DRAW_BOX 1, 1, 10, 5, "Legacy", "cyan"\nASSETS:LOAD_MAP zindan\n'
        )
        self.assertEqual(lp_2d.mode, "2d")
        self.assertEqual(lp_2d.hud_hp, 80)
        self.assertEqual(lp_2d.hud_coin, 45)
        self.assertGreater(len(lp_2d.tilemap_rows), 0)

        lp_3d = parse_live_preview_state(
            'SURAGL:INIT 1280, 720, "Legacy3D"\nSURAGL:SET_LUT cyberpunk\n'
        )
        self.assertEqual(lp_3d.mode, "3d")
        self.assertEqual(lp_3d.title, "Legacy3D")
        self.assertEqual(lp_3d.lut, "cyberpunk")

        tmp = tempfile.mkdtemp(prefix="surascript_swift_legacy_")
        try:
            ss = os.path.join(tmp, "legacy_demo.ss")
            with open(ss, "w", encoding="utf-8") as f:
                f.write('GAMEPLAY:SET_HP 95\nGAMEPLAY:ADD_GOLD 25\nGAMEPLAY:LOG "Legacy Swift OK"\n')
            res = package_swift_project(ss, output_dir=os.path.join(tmp, "dist"), app_name="LegacySwift")
            runtime_swift = os.path.join(res["package_dir"], "Sources", "SuraRuntimeCore", "SuraRuntime.swift")
            with open(runtime_swift, "r", encoding="utf-8") as f:
                code = f.read()
            self.assertIn("GAMEPLAY:SET_HP", code)
            self.assertIn("GAMEPLAY:ADD_GOLD", code)
            rep = get_swift_support_report()
            if rep["syntax_check_available"]:
                self.assertTrue(res["syntax_valid"], msg=res.get("syntax_errors", ""))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
