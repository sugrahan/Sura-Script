# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine — Professional NPC Creator & Advanced Behavior Suite Test Suite
Verifies: Personality, Perception (Raycast Occlusion & FOV), Dialogue Trees, Inventory/Barter,
Schedule, Faction/Relationship, 3D Steering/Formations, Behavior Trees, Utility AI,
Group Intelligence, Animation Controller & IK, Master NPC Entity, Templates, LOD Throttling,
and SuraScript CLI/Commands.
Lead Architect: Supra | © 2026 Sura Project
"""

import unittest
import math
import time
import os
import tempfile

from surascript.engine.npc3d import (
    NPCPersonality, NPCEmotion,
    NPCPerception3D, AwarenessState,
    NPCNavigation3D,
    NPCAnimationController3D, ANIM_STATES, LookAtIK, FootIK,
    NPCDialogueTree, DialogueNode, DialogueChoice,
    NPCInventory, InventoryItem,
    NPCInteractionHandler, InteractionType,
    NPCScheduleSystem, ScheduleTask,
    NPCFactionManager, NPCRelationshipManager, FactionAlignment,
    NPCBlackboard,
    BehaviorTree, BehaviorNode, NodeStatus, Selector, Sequence, Parallel,
    RandomSelector, Inverter, Repeater, Cooldown, Timeout,
    CheckBlackboardCondition, IsTargetSeenCondition, IsHealthLowCondition,
    WaitAction, MoveToTargetAction, PatrolAction, AttackAction, FleeAction,
    SetBlackboardAction,
    UtilityAI, UtilityAction, UtilityConsideration, ResponseCurve,
    NPCGroup, TacticalRole,
    NPCCharacter3D,
    NPCTemplateLibrary, TEMPLATES,
    NPCManager3D, NPCLODTier
)
from surascript.engine.commands import commands_hub


class TestNPCPersonality(unittest.TestCase):
    def test_12_traits_clamping(self):
        p = NPCPersonality()
        p.aggression = 1.5
        p.fear = -0.5
        self.assertEqual(p.aggression, 1.0)
        self.assertEqual(p.fear, 0.0)

    def test_emotion_trigger_and_decay(self):
        p = NPCPersonality()
        p.trigger_emotion(NPCEmotion.AGGRESSIVE, intensity=0.9)
        self.assertEqual(p.current_emotion, NPCEmotion.AGGRESSIVE)
        self.assertGreater(p.stress_level, 0.5)

        # Update decay
        p.update(dt=10.0)
        self.assertLess(p.stress_level, 0.5)

    def test_utility_evaluations(self):
        p = NPCPersonality()
        p.fear = 0.9
        p.confidence = 0.1
        flee_u = p.calculate_flee_utility(health_percent=0.2, threat_level=0.8)
        self.assertGreater(flee_u, 0.6)

        p.aggression = 0.9
        p.fear = 0.1
        atk_u = p.calculate_attack_utility(health_percent=0.9, target_threat=0.3)
        self.assertGreater(atk_u, 0.5)


class TestNPCPerception3D(unittest.TestCase):
    def test_vision_cone_in_and_out_fov(self):
        perc = NPCPerception3D(vision_range=20.0, vision_fov_degrees=90.0)
        eye_pos = (0.0, 1.5, 0.0)
        heading = 0.0  # Facing +Z (or +X depending on convention: in navigation heading=0 is +X)

        # Target directly in front at distance 10
        # If heading=0 is towards +X:
        target_front = type("Target", (), {"id": "t1", "position": (10.0, 1.5, 0.0)})()
        # Target behind at (-10, 1.5, 0)
        target_behind = type("Target", (), {"id": "t2", "position": (-10.0, 1.5, 0.0)})()

        perc.update_vision(eye_pos, heading, [target_front, target_behind], obstacles=[])
        self.assertTrue(perc.has_active_visual(target_front))
        self.assertFalse(perc.has_active_visual(target_behind))

    def test_liang_barsky_obstacle_occlusion(self):
        """Ensures NPCs cannot see through walls (real 3D Raycast occlusion)."""
        perc = NPCPerception3D(vision_range=30.0, vision_fov_degrees=120.0)
        eye_pos = (0.0, 1.5, 0.0)
        heading = 0.0  # Facing +X
        target = type("Target", (), {"id": "t1", "position": (10.0, 1.5, 0.0)})()

        # Place a solid wall between eye (0, 1.5, 0) and target (10, 1.5, 0)
        # Wall is at X: 4.0 to 6.0, Y: 0.0 to 3.0, Z: -2.0 to 2.0
        wall = {"name": "StoneWall", "min": [4.0, 0.0, -2.0], "max": [6.0, 3.0, 2.0]}

        blocked = perc.is_line_of_sight_blocked(eye_pos, target.position, [wall])
        self.assertTrue(blocked, "Raycast should be blocked by wall box")

        # Update vision: target must NOT be seen due to occlusion
        perc.update_vision(eye_pos, heading, [target], obstacles=[wall])
        self.assertFalse(perc.has_active_visual(target))

    def test_hearing_and_memory(self):
        perc = NPCPerception3D(hearing_radius=15.0, memory_duration=3.0)
        sound_origin = (5.0, 0.0, 5.0)  # dist ~ 7.07m <= 15m
        perc.process_sound(sound_origin, intensity=10.0)
        self.assertIn(perc.awareness_state, [AwarenessState.SUSPICIOUS, AwarenessState.ALERT])


class TestNPCDialogueAndInventory(unittest.TestCase):
    def test_dialogue_branching_and_conditions(self):
        tree = NPCDialogueTree()
        n1 = DialogueNode("start", "Elder", "Selam yolcu, yardıma ihtiyacım var.")
        n1.choices.append(DialogueChoice("Yardım ederim (+10 İtibar)", "quest_accept",
                                         actions={"modify_relationship": 10}))
        n1.choices.append(DialogueChoice("İşim var.", "exit"))
        n2 = DialogueNode("quest_accept", "Elder", "Teşekkürler cesur savaşçı!")
        tree.add_node(n1)
        tree.add_node(n2)
        tree.start_dialogue("start")

        self.assertEqual(tree.current_node_id, "start")
        choice = tree.choose_option(0)
        self.assertEqual(tree.current_node_id, "quest_accept")
        self.assertEqual(choice.actions["modify_relationship"], 10)

    def test_inventory_capacity_and_barter(self):
        inv = NPCInventory(capacity_weight=20.0)
        sword = InventoryItem("swd_01", "Demir Kılıç", "weapon", weight=5.0, value=100.0)
        self.assertTrue(inv.add_item(sword))
        self.assertEqual(inv.current_weight, 5.0)

        # Barter discount calculation
        # High sociability + good relationship gives discount
        buy_price = inv.calculate_buy_price(sword, buyer_sociability=0.8, relationship_score=50.0)
        self.assertLess(buy_price, 100.0)

        # Overweight check
        heavy_rock = InventoryItem("rock", "Büyük Kaya", "misc", weight=25.0, value=1.0)
        self.assertFalse(inv.add_item(heavy_rock), "Overweight item should be rejected")


class TestNPCScheduleAndFaction(unittest.TestCase):
    def test_schedule_24h_evaluation(self):
        sched = NPCScheduleSystem()
        sched.add_task(ScheduleTask(start_hour=8, start_minute=0, task_type="patrol", duration_minutes=240))
        sched.add_task(ScheduleTask(start_hour=12, start_minute=0, task_type="tavern_lunch", duration_minutes=60))

        t8 = sched.get_current_task(world_time_hour=9.0)
        self.assertIsNotNone(t8)
        self.assertEqual(t8.task_type, "patrol")

        t12 = sched.get_current_task(world_time_hour=12.5)
        self.assertIsNotNone(t12)
        self.assertEqual(t12.task_type, "tavern_lunch")

    def test_faction_alignment_and_relationships(self):
        fm = NPCFactionManager()
        # Default guard vs bandit is HOSTILE
        align = fm.get_alignment("guards", "bandits")
        self.assertEqual(align, FactionAlignment.HOSTILE)

        # Guard vs citizen is FRIENDLY
        align2 = fm.get_alignment("guards", "citizens")
        self.assertEqual(align2, FactionAlignment.FRIENDLY)

        # Relationships
        rel = NPCRelationshipManager()
        rel.record_interaction("player", deed_score=25.0, reason="Saved my life")
        self.assertGreater(rel.get_relationship("player"), 0.0)


class TestNPCBlackboardAndBehaviorTree(unittest.TestCase):
    def test_blackboard_ttl_and_delegation(self):
        parent_bb = NPCBlackboard()
        parent_bb.set_value("global_alert", True)

        child_bb = NPCBlackboard(parent=parent_bb)
        child_bb.set_value("local_target", "bandit_01", ttl=0.1)

        # Should retrieve from child
        self.assertEqual(child_bb.get_value("local_target"), "bandit_01")
        # Should delegate to parent
        self.assertTrue(child_bb.get_bool("global_alert"))

        # Wait for TTL to expire
        time.sleep(0.15)
        self.assertIsNone(child_bb.get_value("local_target"))

    def test_behavior_tree_composites_and_decorators(self):
        class DummyChar:
            def __init__(self):
                self.health = 100.0
                self.max_health = 100.0
                self.position = (0.0, 0.0, 0.0)
        char = DummyChar()
        bb = NPCBlackboard()

        # Sequence: CheckBB -> WaitAction
        seq = Sequence(name="TestSeq")
        seq.add_child(CheckBlackboardCondition("can_run", expected_value=True))
        seq.add_child(WaitAction(duration=0.2))

        bt = BehaviorTree(root=seq)

        # First tick without 'can_run' on BB -> FAILURE
        status = bt.tick(char, bb, dt=0.05)
        self.assertEqual(status, NodeStatus.FAILURE)

        # Set BB key -> RUNNING on WaitAction
        bb.set_value("can_run", True)
        bt.reset()
        status = bt.tick(char, bb, dt=0.05)
        self.assertEqual(status, NodeStatus.RUNNING)

        # Advance past wait duration -> SUCCESS
        status = bt.tick(char, bb, dt=0.25)
        self.assertEqual(status, NodeStatus.SUCCESS)

    def test_cooldown_and_inverter(self):
        char = type("Char", (), {"health": 100.0})()
        bb = NPCBlackboard()

        wait = WaitAction(duration=0.01)
        cd = Cooldown(cooldown_duration=0.5).add_child(wait)

        # First run succeeds
        s1 = cd.tick(char, bb, dt=0.02)
        self.assertEqual(s1, NodeStatus.SUCCESS)

        # Immediate second run fails due to cooldown
        s2 = cd.tick(char, bb, dt=0.02)
        self.assertEqual(s2, NodeStatus.FAILURE)

        # Inverter inverts failure to success
        inv = Inverter().add_child(cd)
        s3 = inv.tick(char, bb, dt=0.02)
        self.assertEqual(s3, NodeStatus.SUCCESS)


class TestUtilityAI(unittest.TestCase):
    def test_utility_curves_and_action_scoring(self):
        u_ai = UtilityAI(inertia_bonus=0.1)

        flee_action = UtilityAction("flee")
        flee_action.add_consideration(
            UtilityConsideration(
                "low_hp",
                evaluator=lambda c, ctx: 1.0 - (c.health / 100.0),
                curve_type="linear"
            )
        )
        u_ai.register_action(flee_action)

        char = type("Char", (), {"health": 20.0, "personality": NPCPersonality()})()
        action, score = u_ai.select_action(char, {})
        self.assertEqual(action, "flee")
        self.assertGreater(score, 0.5)


class TestGroupTacticsAndAnimationIK(unittest.TestCase):
    def test_squad_formation_and_leader_election(self):
        group = NPCGroup("alpha_squad", formation_type="wedge", spacing=2.0)
        c1 = NPCCharacter3D("c1", "Leader")
        c1.personality.confidence = 0.9
        c2 = NPCCharacter3D("c2", "Follower")
        c2.personality.confidence = 0.3

        group.add_member(c1, is_leader=True)
        group.add_member(c2)
        self.assertEqual(group.leader_id, "c1")

        # Leader dies or is removed -> c2 elected
        group.remove_member("c1")
        self.assertEqual(group.leader_id, "c2")

    def test_animation_controller_and_ik(self):
        char = NPCCharacter3D("c_anim", "AnimChar")
        ac = char.animation_controller
        self.assertEqual(ac.current_state, "idle")

        # Locomotion blend space
        ac.update_locomotion(speed=4.5)
        self.assertEqual(ac.current_state, "running")

        ac.update_locomotion(speed=8.0)
        self.assertEqual(ac.current_state, "sprinting")

        # Look-At IK
        ik = LookAtIK(max_yaw=75.0, max_pitch=45.0)
        yaw, pitch = ik.compute(
            head_pos=(0.0, 1.8, 0.0),
            head_forward=(0.0, 0.0, 1.0),
            target_pos=(5.0, 2.0, 5.0),
            dt=0.1
        )
        self.assertNotEqual(yaw, 0.0)


class TestMasterNPCAndLODManager(unittest.TestCase):
    def test_all_13_templates_create_valid_npcs(self):
        for name, factory in TEMPLATES.items():
            npc = factory(f"{name.lower()}_test", f"Test {name}")
            self.assertIsNotNone(npc)
            self.assertEqual(npc.template_name, name)
            self.assertGreater(npc.max_health, 0.0)
            self.assertIsNotNone(npc.personality)
            self.assertIsNotNone(npc.behavior_tree)

    def test_lod_distance_throttling(self):
        mgr = NPCManager3D()
        npc_near = NPCCharacter3D("n_near", "Near NPC")
        npc_near.position = (10.0, 0.0, 0.0)
        mgr.add_npc(npc_near)

        npc_mid = NPCCharacter3D("n_mid", "Mid NPC")
        npc_mid.position = (50.0, 0.0, 0.0)
        mgr.add_npc(npc_mid)

        npc_far = NPCCharacter3D("n_far", "Far NPC")
        npc_far.position = (120.0, 0.0, 0.0)
        mgr.add_npc(npc_far)

        player_pos = (0.0, 0.0, 0.0)
        self.assertEqual(mgr.get_lod_tier(npc_near.position, player_pos), NPCLODTier.FULL)
        self.assertEqual(mgr.get_lod_tier(npc_mid.position, player_pos), NPCLODTier.SIMPLIFIED)
        self.assertEqual(mgr.get_lod_tier(npc_far.position, player_pos), NPCLODTier.SLEEP)

    def test_npc_json_save_load(self):
        npc = NPCTemplateLibrary.create_merchant("merc_save", "Tüccar Ali")
        with tempfile.NamedTemporaryFile(suffix=".npc.json", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            npc.save_to_file(tmp_path)
            self.assertTrue(os.path.exists(tmp_path))
            loaded = NPCCharacter3D.load_from_file(tmp_path)
            self.assertEqual(loaded.name, "Tüccar Ali")
            self.assertEqual(loaded.template_name, "Merchant")
            self.assertGreater(loaded.inventory.currency, 0.0)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


class TestSuraScriptCommandsNPC(unittest.TestCase):
    def test_npc_engine_commands(self):
        ctx = {}
        # Create NPC
        cmd_create = commands_hub.get_handler(".npc.create")
        self.assertIsNotNone(cmd_create)
        res = cmd_create(ctx, "guard_cmd", "Komut Muhafızı", "Guard")
        self.assertEqual(res["id"], "guard_cmd")

        # Set Personality
        cmd_pers = commands_hub.get_handler(".npc.personality.set")
        new_val = cmd_pers(ctx, "guard_cmd", "aggression", 0.95)
        self.assertEqual(new_val, 0.95)

        # Set Perception
        cmd_perc = commands_hub.get_handler(".npc.perception.set")
        self.assertTrue(cmd_perc(ctx, "guard_cmd", 35.0, 110.0, 20.0))

        # Set & Get Blackboard
        cmd_bb_set = commands_hub.get_handler(".npc.blackboard.set")
        cmd_bb_get = commands_hub.get_handler(".npc.blackboard.get")
        cmd_bb_set(ctx, "guard_cmd", "target_alert", "high", ttl=10.0)
        self.assertEqual(cmd_bb_get(ctx, "guard_cmd", "target_alert"), "high")

        # Move to
        cmd_move = commands_hub.get_handler(".npc.move.to")
        self.assertTrue(cmd_move(ctx, "guard_cmd", 15.0, 0.0, 25.0))


if __name__ == "__main__":
    unittest.main()
