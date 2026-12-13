"""
Automated Unit Tests for SuraScript Advanced Behavior Creator Studio Pro.
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import os
import sys
import unittest
import tkinter as tk

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from surascript.editor.npc_studio import SuraNPCStudioGUI, AdvancedBehaviorStudioGUI
from surascript.engine.npc3d.behavior_tree import (
    BehaviorTree, BehaviorNode, NodeStatus,
    PrioritySelector, DynamicSequence, RetryUntilSuccess, ForceSuccess, ForceFailure,
    IsTargetInRangeCondition, HasLineOfSightCondition, RandomChanceCondition,
    FollowTargetAction, PlayAnimationAction, RotateTowardsAction,
    NODE_REGISTRY
)


class TestAdvancedBehaviorStudio(unittest.TestCase):
    """Tests the dedicated Advanced Behavior Creator Studio and new node types."""

    def test_new_behavior_nodes_execution(self):
        # PrioritySelector
        ps = PrioritySelector("TestPriority")
        node_success = ForceSuccess("AlwaysWin")
        node_fail = ForceFailure("AlwaysLose")

        ps.add_child(node_fail)
        ps.add_child(node_success)

        st = ps.tick(None, None, 0.1)
        self.assertEqual(st, NodeStatus.SUCCESS)

        # RetryUntilSuccess
        retry = RetryUntilSuccess(max_retries=3)
        retry.add_child(node_fail)
        st_retry = retry.tick(None, None, 0.1)
        self.assertEqual(st_retry, NodeStatus.RUNNING)

        # RandomChanceCondition
        cond_sure = RandomChanceCondition(chance=1.0)
        self.assertEqual(cond_sure.tick(None, None, 0.1), NodeStatus.SUCCESS)
        cond_never = RandomChanceCondition(chance=0.0)
        self.assertEqual(cond_never.tick(None, None, 0.1), NodeStatus.FAILURE)

    def test_nodes_in_registry(self):
        expected_types = [
            "PrioritySelector", "DynamicSequence", "RetryUntilSuccess",
            "ForceSuccess", "ForceFailure", "IsTargetInRangeCondition",
            "HasLineOfSightCondition", "RandomChanceCondition",
            "FollowTargetAction", "PlayAnimationAction", "RotateTowardsAction",
            "TakeCoverAction", "InteractAction", "PlaySoundAction"
        ]
        for et in expected_types:
            self.assertIn(et, NODE_REGISTRY)

    def test_gui_removed_tabs_and_behavior_focus(self):
        root = tk.Tk()
        root.withdraw()

        gui = SuraNPCStudioGUI(parent_root=root)

        # Verify that NPC Creator Studio, VRoid Studio, and Sandbox tabs are REMOVED
        self.assertFalse(hasattr(gui, "tab_npc"))
        self.assertFalse(hasattr(gui, "tab_vroid"))
        self.assertFalse(hasattr(gui, "tab_sandbox"))
        self.assertFalse(hasattr(gui, "vroid_studio"))

        # Verify Advanced Behavior Creator components are present and active
        self.assertTrue(hasattr(gui, "canvas_graph"))
        self.assertTrue(hasattr(gui, "palette_items"))
        self.assertGreaterEqual(len(gui.palette_items), 25)

        # Verify Blackboard Tab & Inspector
        self.assertTrue(hasattr(gui, "blackboard"))
        self.assertTrue(hasattr(gui, "bb_tree"))
        self.assertTrue(gui.blackboard.has_key("target_pos"))

        # Verify Pre-built Templates
        self.assertGreaterEqual(len(gui.graph_nodes), 1)

        # Verify Code Generator
        self.assertTrue(hasattr(gui, "code_text"))
        code_str = gui.code_text.get("1.0", tk.END)
        self.assertIn(".behavior.tree.create", code_str)

        gui._on_close()
        root.destroy()

    def test_gui_character_selector_no_fake_entities(self):
        root = tk.Tk()
        root.withdraw()

        # 1. Opening empty project testoyun
        gui_empty = SuraNPCStudioGUI(parent_root=root, project_dir="projects/testoyun")
        combo_vals = list(gui_empty.char_combo["values"])
        self.assertEqual(len(combo_vals), 1)
        self.assertIn("Tanımlı Karakter Yok", combo_vals[0])
        self.assertIsNone(gui_empty.active_character_id)
        gui_empty._on_close()

        # 2. Opening populated project araba
        gui_araba = SuraNPCStudioGUI(parent_root=root, project_dir="projects/araba")
        araba_chars = [c["id"] for c in gui_araba.project_characters]
        self.assertIn("rakip", araba_chars)
        self.assertIn("araba", araba_chars)
        self.assertNotIn("dusman_01", araba_chars)
        self.assertNotIn("oyuncu", araba_chars)
        self.assertNotIn("guard_01", araba_chars)
        gui_araba._on_close()

        root.destroy()


if __name__ == "__main__":
    unittest.main()
