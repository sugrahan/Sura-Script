# -*- coding: utf-8 -*-
"""
Tests for SuraScript 2D & 3D Character Behavior Binding System.
Lead Architect: Supra | © 2026 Sura Project
"""

import os
import shutil
import tempfile
import unittest

from surascript.engine.behavior_binding_manager import BehaviorBindingManager
from surascript.engine.npc3d.behavior_tree import (
    BehaviorTree, Sequence, Selector, PrioritySelector,
    WaitAction, NodeStatus, NODE_REGISTRY
)
from surascript.engine.npc3d.npc_blackboard import NPCBlackboard
from surascript.engine.commands import commands_hub


class TestBehaviorBindingManager(unittest.TestCase):
    """Tests discovery, binding, persistence and script synchronization."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.project_dir = os.path.join(self.temp_dir, "test_game")
        os.makedirs(self.project_dir)

        # Write dummy main.ss with 2D and 3D character markers
        self.main_ss = os.path.join(self.project_dir, "main.ss")
        with open(self.main_ss, "w", encoding="utf-8") as f:
            f.write(
                "// Test SuraScript Script\n"
                ".assets.register.sprite/hero/assets/hero.png\n"
                ".physics.hitbox.box/hero/32/32\n"
                ".assets.register.sprite/goblin/assets/goblin.png\n"
                ".enemy.spawn/boss_dragon/100/200\n"
                ".npc.create/npc_guard/Guard\n"
            )

    def tearDown(self):
        if os.path.isdir(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_scan_characters(self):
        chars = BehaviorBindingManager.scan_project_characters(self.project_dir)
        char_ids = {c["id"]: c for c in chars}

        self.assertIn("hero", char_ids)
        self.assertIn("goblin", char_ids)
        self.assertIn("boss_dragon", char_ids)
        self.assertIn("npc_guard", char_ids)

        self.assertEqual(char_ids["hero"]["mode"], "2D")
        self.assertEqual(char_ids["npc_guard"]["mode"], "3D")
        self.assertFalse(char_ids["hero"]["has_binding"])

    def test_save_and_load_behavior_tree(self):
        tree_data = {
            "version": "2.0",
            "tree_name": "PatrolAndAlert",
            "nodes": [
                {
                    "id": "root",
                    "type": "PrioritySelector",
                    "name": "Root Decision",
                    "x": 200, "y": 50,
                    "parent": None,
                    "children": ["seq_patrol"]
                },
                {
                    "id": "seq_patrol",
                    "type": "Sequence",
                    "name": "Patrol Loop",
                    "x": 200, "y": 150,
                    "parent": "root",
                    "children": []
                }
            ],
            "blackboard": {
                "alert_level": 0.0,
                "patrol_speed": 4.5
            }
        }

        success, msg = BehaviorBindingManager.save_character_behavior_tree(
            project_dir=self.project_dir,
            character_id="goblin",
            character_name="Goblin Scout",
            mode="2D",
            tree_name="PatrolAndAlert",
            tree_data=tree_data
        )

        self.assertTrue(success, msg)
        self.assertIn("başarıyla bağlandı", msg)

        # Check file persistence
        tree_file = os.path.join(self.project_dir, "behaviors", "goblin.behavior.json")
        self.assertTrue(os.path.isfile(tree_file))

        bindings_file = os.path.join(self.project_dir, "behaviors", "bindings.json")
        self.assertTrue(os.path.isfile(bindings_file))

        # Check script synchronization
        with open(self.main_ss, "r", encoding="utf-8") as f:
            script_content = f.read()
        self.assertIn(".behavior.tree.bind/goblin/PatrolAndAlert", script_content)

        # Verify scanning now reports binding active
        chars_after = BehaviorBindingManager.scan_project_characters(self.project_dir)
        goblin_entry = next(c for c in chars_after if c["id"] == "goblin")
        self.assertTrue(goblin_entry["has_binding"])
        self.assertEqual(goblin_entry["bound_tree_name"], "PatrolAndAlert")

        # Load back
        loaded = BehaviorBindingManager.load_character_behavior_tree(self.project_dir, "goblin")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["tree_name"], "PatrolAndAlert")
        self.assertEqual(len(loaded["nodes"]), 2)

    def test_behavior_tree_from_dict_canvas_format(self):
        data = {
            "version": "2.0",
            "tree_name": "TestCanvasTree",
            "nodes": [
                {
                    "id": "root",
                    "type": "PrioritySelector",
                    "name": "Decision",
                    "x": 100, "y": 40,
                    "parent": None,
                    "children": ["seq1", "seq2"]
                },
                {
                    "id": "seq1",
                    "type": "Sequence",
                    "name": "Action Sequence",
                    "x": 50, "y": 120,
                    "parent": "root",
                    "children": ["wait1"]
                },
                {
                    "id": "seq2",
                    "type": "Sequence",
                    "name": "Fallback Sequence",
                    "x": 150, "y": 120,
                    "parent": "root",
                    "children": []
                },
                {
                    "id": "wait1",
                    "type": "WaitAction",
                    "name": "Brief Pause",
                    "x": 50, "y": 200,
                    "parent": "seq1",
                    "children": [],
                    "properties": {"duration": 0.05}
                }
            ],
            "blackboard": {
                "health": 100,
                "target_detected": False
            }
        }

        tree = BehaviorTree.from_dict(data)
        self.assertEqual(tree.name, "TestCanvasTree")
        self.assertIsNotNone(tree.root)
        self.assertEqual(tree.root.name, "Decision")
        self.assertIsInstance(tree.root, PrioritySelector)
        self.assertEqual(len(tree.root.children), 2)
        self.assertEqual(len(tree.root.children[0].children), 1)

        bb = NPCBlackboard()
        for k, v in tree.initial_blackboard.items():
            bb.set_value(k, v)

        self.assertEqual(bb.get_value("health"), 100)
        st = tree.tick(None, bb, 0.016)
        self.assertIn(st, (NodeStatus.SUCCESS, NodeStatus.RUNNING))

    def test_runtime_commands_suite(self):
        # 1. Bind behavior in araba project
        ctx = {"project_dir": "projects/araba"}
        bind_res = commands_hub.execute(".behavior.tree.bind/rakip/RacerAggressiveAI", ctx)
        self.assertEqual(bind_res, "RacerAggressiveAI")

        # 2. Tick behavior
        tick_res = commands_hub.execute(".behavior.tree.tick/rakip/0.016", ctx)
        self.assertIn(tick_res, ("SUCCESS", "RUNNING", "FAILURE"))

        # 3. Set and get blackboard
        commands_hub.execute(".behavior.tree.set_blackboard/rakip/turbo_boost/true", ctx)
        val = commands_hub.execute(".behavior.tree.get_blackboard/rakip/turbo_boost", ctx)
        self.assertEqual(val, "true")

        # 4. Status inspection
        status = commands_hub.execute(".behavior.tree.status/rakip", ctx)
        self.assertEqual(status["character_id"], "rakip")
        self.assertEqual(status["tree_name"], "RacerAggressiveAI")

        # 5. Tick all
        all_res = commands_hub.execute(".behavior.tree.tick_all/0.016", ctx)
        self.assertIn("rakip", all_res)

    def test_empty_project_returns_no_fake_characters(self):
        empty_project_dir = os.path.join(self.temp_dir, "empty_game")
        os.makedirs(empty_project_dir)
        chars = BehaviorBindingManager.scan_project_characters(empty_project_dir)
        self.assertEqual(chars, [], "Empty project must return exactly 0 characters, never inject fake defaults!")

        # Also test real projects
        testoyun_chars = BehaviorBindingManager.scan_project_characters("projects/testoyun")
        self.assertEqual(testoyun_chars, [], "testoyun has no characters and must return empty list!")

        araba_chars = BehaviorBindingManager.scan_project_characters("projects/araba")
        araba_ids = [c["id"] for c in araba_chars]
        self.assertIn("rakip", araba_ids)
        self.assertIn("araba", araba_ids)
        self.assertNotIn("dusman_01", araba_ids)
        self.assertNotIn("oyuncu", araba_ids)
        self.assertNotIn("guard_01", araba_ids)

    def test_3d_npc_runtime_commands(self):
        ctx = {"project_dir": "projects/yeni_macera"}
        commands_hub.execute(".npc.create/guard_test/Muhafiz/Guard", ctx)
        bind_res = commands_hub.execute(".behavior.tree.bind/guard_test/Guard", ctx)
        self.assertEqual(bind_res, "GuardBT")

        tick_res = commands_hub.execute(".behavior.tree.tick/guard_test/0.016", ctx)
        self.assertIn(tick_res, ("RUNNING", "SUCCESS", "FAILURE"))


if __name__ == "__main__":
    unittest.main()
