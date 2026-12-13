# -*- coding: utf-8 -*-
"""
Comprehensive Unit & Integration Tests for SuraScript AI Code Intelligence & Smart Debugger.
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import os
import tempfile
import shutil
import unittest
import tkinter as tk

from surascript.engine.sura_intelligence import (
    SuraCommandKnowledgeBase, SuraIntelligenceEngine, sura_intelligence, SEVERITY_LEVELS
)
from surascript.editor.sura_intelligence_panel import SuraIntelligencePanel
from surascript.editor.code_editor import SuraScriptCodeEditor


class TestSuraIntelligence(unittest.TestCase):

    def setUp(self):
        self.engine = SuraIntelligenceEngine()
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        if os.path.isdir(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_1_knowledge_base_reads_official_commands(self):
        kb = SuraCommandKnowledgeBase()
        self.assertGreater(len(kb.commands), 500)
        # Verify critical systems are indexed with real signatures
        for cmd in (
            ".gameplay.set.hp", ".gameplaydata.coin", ".assetdata.map",
            ".enemydata.enemy", ".suragldata.suragl", ".npc.create",
            ".behavior.tree.bind", ".engine2d.physics.body.add"
        ):
            spec = kb.lookup(cmd)
            self.assertIsNotNone(spec, f"{cmd} must be indexed from commands_hub")

        # Unknown command from Python/JS must NOT be accepted as valid
        self.assertIsNone(kb.lookup("console.log"))
        self.assertIsNone(kb.lookup(".not.a.real.surascript.command"))

    def test_2_detects_unknown_and_typo_commands_strictly(self):
        script = (
            ".gameplay.set.hp/100\n"
            ".gameply.set.hp/90\n"
            ".foobar.invalid.command/123\n"
        )
        res = self.engine.analyze(script, use_cache=False)
        rule_ids = [d.rule_id for d in res.diagnostics]
        self.assertIn("CMD_TYPO_OR_SHORTHAND", rule_ids)
        self.assertIn("CMD_UNKNOWN", rule_ids)
        self.assertEqual(len(res.unknown_commands), 1)
        self.assertEqual(res.unknown_commands[0].line, 3)
        self.assertTrue(res.unknown_commands[0].is_unknown_command)

    def test_3_detects_params_vars_types_and_order(self):
        script = (
            "$a = 10\n"
            "$bad_math = $missing_var + 5\n"
            ".gameplay.set.hp\n"
            ".engine2d.physics.body.add/player/dynamic/not_a_number/100\n"
            ".gameplay.set.max_hp/100\n"
            ".gameplay.set.hp/250\n"
        )
        res = self.engine.analyze(script, use_cache=False)
        rules = {d.rule_id: d for d in res.diagnostics}
        self.assertIn("VAR_UNDEFINED_REFERENCE", rules)
        self.assertEqual(rules["VAR_UNDEFINED_REFERENCE"].line, 2)
        self.assertIn("PARAM_MISSING_REQUIRED", rules)
        self.assertEqual(rules["PARAM_MISSING_REQUIRED"].line, 3)
        self.assertIn("PARAM_TYPE_OR_ORDER_MISMATCH", rules)
        self.assertEqual(rules["PARAM_TYPE_OR_ORDER_MISMATCH"].line, 4)
        self.assertIn("GAMEPLAYDATA_HP_EXCEEDS_MAX", rules)
        self.assertEqual(rules["GAMEPLAYDATA_HP_EXCEEDS_MAX"].line, 6)

    def test_4_detects_npc_behavior_conflicts_and_missing_refs(self):
        script = (
            ".npc.move.to/ghost_npc/10/0/10\n"
            ".npc.create/guard_1/Muhafiz/Guard\n"
            ".behavior.tree.bind/guard_1/GuardBT\n"
            ".behavior.tree.bind/guard_1/BanditBT\n"
            ".behavior.tree.tick/unbound_npc/0.016\n"
            "GOTO nowhere_label\n"
        )
        res = self.engine.analyze(script, use_cache=False)
        rule_ids = [d.rule_id for d in res.diagnostics]
        self.assertIn("NPC_MISSING_CREATE", rule_ids)
        self.assertIn("NPC_BEHAVIOR_CONFLICT", rule_ids)
        self.assertIn("NPC_TICK_UNBOUND", rule_ids)
        self.assertIn("REF_UNDEFINED_LABEL", rule_ids)

    def test_5_detects_2d_3d_mismatch_assets_and_performance(self):
        script = (
            ".suragl.init/1280/720/Test3D\n"
            ".sprite.draw/missing_hero/10/10/1.0/0/1.0\n"
            "LABEL loop\n"
            ".assets.register.sprite/hero/assets/missing.png\n"
            "GOTO loop\n"
        )
        res = self.engine.analyze(script, project_dir=self.temp_dir, use_cache=False)
        rule_ids = [d.rule_id for d in res.diagnostics]
        self.assertIn("COMPAT_2D_3D_MIXED", rule_ids)
        self.assertIn("ASSET_UNREGISTERED_SPRITE", rule_ids)
        self.assertIn("ASSET_FILE_NOT_FOUND", rule_ids)
        self.assertIn("PERF_TIGHT_LOOP_NO_SLEEP", rule_ids)
        self.assertIn("PERF_HEAVY_INIT_IN_LOOP", rule_ids)
        self.assertGreaterEqual(len(res.performance_notes), 2)

    def test_6_intent_understanding_and_uncertainty(self):
        # Clear 3D NPC system
        npc_script = (
            ".suragl.init/1280/720/RPG\n"
            ".npc.create/guard_01/Muhafiz/Guard\n"
            ".behavior.tree.bind/guard_01/GuardBT\n"
        )
        res_npc = self.engine.analyze(npc_script, use_cache=False)
        self.assertTrue(res_npc.intent.is_certain)
        self.assertIn("NPC", res_npc.intent.primary_purpose)
        self.assertIn("NPC3D System", res_npc.intent.systems_used)

        # Uncertain / minimal script must NOT fabricate a confident story
        vague_res = self.engine.analyze(".time.sleep/10\n", use_cache=False)
        self.assertFalse(vague_res.intent.is_certain)
        self.assertLess(vague_res.intent.confidence, 0.6)

    def test_7_prediction_engine_commands_params_and_next_line(self):
        # Prefix completion
        preds_cmd = self.engine.predict_completions("", ".behav")
        self.assertTrue(any(p.label == ".behavior.tree.bind" for p in preds_cmd))

        # Parameter completion with existing registered ID
        ctx_code = ".npc.create/guard_01/Muhafiz/Guard\n"
        preds_param = self.engine.predict_completions(ctx_code, ".behavior.tree.bind/")
        self.assertTrue(any(p.kind == "param" for p in preds_param))
        self.assertTrue(any(p.label == "guard_01" for p in preds_param))

        # Next-line recommendation after .npc.create
        preds_next = self.engine.predict_completions(ctx_code, "")
        self.assertTrue(any("guard_01" in p.insert_text for p in preds_next))

    def test_8_repair_modes_and_backup_safety(self):
        script_path = os.path.join(self.temp_dir, "test.ss")
        bad_code = (
            "gameplay.set.hp//100\n"
            ".gameplay.log/\"Merhaba\n"
        )
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(bad_code)

        # Without confirmation -> refuses to apply
        denied = self.engine.apply_safe_auto_repair(bad_code, file_path=script_path, user_confirmed=False)
        self.assertFalse(denied["applied"])
        self.assertIsNone(denied["backup_path"])

        # With confirmation -> creates backup and repairs safely
        accepted = self.engine.apply_safe_auto_repair(bad_code, file_path=script_path, user_confirmed=True, create_backup=True)
        self.assertTrue(accepted["applied"])
        self.assertTrue(os.path.isfile(accepted["backup_path"]))
        self.assertIn(".gameplay.set.hp/100", accepted["repaired_code"])
        self.assertIn('.gameplay.log/"Merhaba"', accepted["repaired_code"])

    def test_9_editor_and_sura_intelligence_panel_ui(self):
        root = tk.Tk()
        root.withdraw()
        try:
            editor = SuraScriptCodeEditor(root)
            self.assertIsNotNone(editor.intelligence_panel)
            self.assertIsNotNone(editor.right_sidebar_nb)
            editor.open_sura_intelligence()
            res = sura_intelligence.analyze(editor.text_area.get("1.0", "end-1c"))
            editor.intelligence_panel._on_analysis_done(editor.intelligence_panel._worker_seq, res)
            self.assertIsNotNone(editor.intelligence_panel.current_result)
        finally:
            root.destroy()

    def test_10_natural_language_keyword_search(self):
        """keyword_search returns real commands for Turkish plain-language queries."""
        kb = SuraCommandKnowledgeBase()

        # 1. "arkaplan kırmızı" → commands related to clear / draw / color
        results = kb.keyword_search("arkaplan kırmızı")
        self.assertGreater(len(results), 0, "keyword_search('arkaplan kırmızı') returned nothing")
        names = [s.name for s in results]
        self.assertTrue(
            any("clear" in n or "draw" in n or "image" in n for n in names),
            f"Expected clear/draw/image in results, got: {names[:5]}"
        )

        # 2. "ses efekti çal" → music/sfx commands
        results_ses = kb.keyword_search("ses efekti çal")
        self.assertGreater(len(results_ses), 0)
        names_ses = [s.name for s in results_ses]
        self.assertTrue(
            any("music" in n or "sfx" in n or "audio" in n for n in names_ses),
            f"Expected music/sfx/audio in results, got: {names_ses[:5]}"
        )

        # 3. "oyuncu can" → gameplay/hp commands
        results_can = kb.keyword_search("oyuncu can")
        self.assertGreater(len(results_can), 0)
        names_can = [s.name for s in results_can]
        self.assertTrue(
            any("gameplay" in n or "hp" in n or "heal" in n for n in names_can),
            f"Expected gameplay/hp in results, got: {names_can[:5]}"
        )

        # 4. "düşman" → enemy/npc/behavior commands
        results_enemy = kb.keyword_search("düşman")
        self.assertGreater(len(results_enemy), 0)
        names_enemy = [s.name for s in results_enemy]
        self.assertTrue(
            any("enemy" in n or "npc" in n or "behavior" in n for n in names_enemy),
            f"Expected enemy/npc/behavior in results, got: {names_enemy[:5]}"
        )

        # 5. "kamera" → camera2d commands
        results_cam = kb.keyword_search("kamera takip et")
        self.assertGreater(len(results_cam), 0)

        # 6. All results must be real commands from the registry
        for spec in results + results_ses + results_can + results_enemy + results_cam:
            self.assertFalse(spec.is_legacy, f"keyword_search returned a legacy command: {spec.name}")
            self.assertTrue(
                spec.name.startswith("."),
                f"keyword_search returned a non-dot command: {spec.name}"
            )

    def test_11_all_next_command_suggestions_are_valid(self):
        """Every suggestion template in NEXT_COMMAND_SUGGESTIONS must refer to a real command."""
        from surascript.engine.sura_intelligence import NEXT_COMMAND_SUGGESTIONS
        from surascript.engine.commands import commands_hub
        invalid = []
        for trigger, suggestions in NEXT_COMMAND_SUGGESTIONS.items():
            for cmd_tmpl, _ in suggestions:
                cmd = cmd_tmpl.split("/")[0].replace("{id}", "test")
                norm = commands_hub._normalize_name(cmd)
                exists = norm in commands_hub.registry
                if not exists:
                    invalid.append(f"{trigger} → {cmd_tmpl} (norm={norm})")
        self.assertEqual(invalid, [], f"Invalid suggestion commands found:\n" + "\n".join(invalid))

    def test_12_keyword_search_does_not_hallucinate_commands(self):
        """keyword_search must never return a CommandSpec that isn't in the real registry."""
        from surascript.engine.commands import commands_hub
        kb = SuraCommandKnowledgeBase()
        probes = ["renk", "hareket", "fizik", "ses", "puan", "düşman", "harita", "3d", "kamera", "diyalog"]
        for probe in probes:
            results = kb.keyword_search(probe, limit=15)
            for spec in results:
                norm = commands_hub._normalize_name(spec.name)
                self.assertIn(
                    norm, commands_hub.registry,
                    f"keyword_search('{probe}') returned a hallucinated command: {spec.name}"
                )


if __name__ == "__main__":
    unittest.main()
