# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine - Professional NPC Templates & Archetype Library
Pre-configured, production-ready configurations for all 13 NPC archetypes.
Lead Architect: Supra | © 2026 Sura Project
"""

from typing import Dict, Any, Callable
from .npc_character import NPCCharacter3D
from .behavior_tree import (
    BehaviorTree, Selector, Sequence, WaitAction, MoveToTargetAction,
    PatrolAction, AttackAction, FleeAction, CheckBlackboardCondition,
    IsTargetSeenCondition, IsHealthLowCondition, Cooldown
)
from .npc_inventory import InventoryItem


def build_guard_behavior() -> BehaviorTree:
    """Builds a classic Guard behavior tree: Combat -> Investigate -> Patrol."""
    root = Selector(name="GuardRoot")

    # Branch 1: In Combat / Threat seen
    combat_seq = Sequence(name="CombatSequence")
    combat_seq.add_child(CheckBlackboardCondition("threat", operator="exists"))
    combat_seq.add_child(MoveToTargetAction(target_key="threat_pos", arrival_dist=2.0))
    combat_seq.add_child(Cooldown(cooldown_duration=1.2).add_child(AttackAction(damage=20.0)))
    root.add_child(combat_seq)

    # Branch 2: Investigate sound or alert
    investigate_seq = Sequence(name="InvestigateSequence")
    investigate_seq.add_child(CheckBlackboardCondition("alert_pos", operator="exists"))
    investigate_seq.add_child(MoveToTargetAction(target_key="alert_pos", arrival_dist=1.5))
    investigate_seq.add_child(WaitAction(duration=4.0))
    root.add_child(investigate_seq)

    # Branch 3: Default Patrol
    root.add_child(PatrolAction(name="PatrolArea"))
    return BehaviorTree(root=root, name="GuardBT")


def build_civilian_behavior() -> BehaviorTree:
    """Builds a Civilian behavior tree: Flee threat -> Wander / Daily Routine."""
    root = Selector(name="CivilianRoot")

    # Branch 1: Flee if threat detected
    flee_seq = Sequence(name="FleeSequence")
    flee_seq.add_child(CheckBlackboardCondition("threat", operator="exists"))
    flee_seq.add_child(FleeAction(threat_key="threat_pos", safe_dist=25.0))
    root.add_child(flee_seq)

    # Branch 2: Move to schedule destination or idle
    wander_seq = Sequence(name="RoutineSequence")
    wander_seq.add_child(CheckBlackboardCondition("schedule_dest", operator="exists"))
    wander_seq.add_child(MoveToTargetAction(target_key="schedule_dest", arrival_dist=1.0))
    wander_seq.add_child(WaitAction(duration=3.0))
    root.add_child(wander_seq)

    # Branch 3: Idle
    root.add_child(WaitAction(duration=2.0, name="IdleWait"))
    return BehaviorTree(root=root, name="CivilianBT")


class NPCTemplateLibrary:
    """
    Factory creating 13 pre-built NPC archetypes with calibrated personality,
    vitals, inventory, and behavior tree configurations.
    """

    @staticmethod
    def create_civilian(npc_id: str = "civilian_01", name: str = "Civilian") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Civilian"
        npc.category = "Humanoid"
        npc.health = 80.0
        npc.max_health = 80.0
        npc.faction_id = "citizens"
        
        p = npc.personality
        p.aggression = 0.05
        p.confidence = 0.25
        p.fear = 0.70
        p.caution = 0.80
        p.sociability = 0.75
        p.friendliness = 0.85
        
        npc.behavior_tree = build_civilian_behavior()
        return npc

    @staticmethod
    def create_merchant(npc_id: str = "merchant_01", name: str = "Merchant") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Merchant"
        npc.category = "Humanoid"
        npc.health = 100.0
        npc.faction_id = "merchants"

        p = npc.personality
        p.patience = 0.90
        p.sociability = 0.85
        p.trust = 0.60
        p.curiosity = 0.65

        # Stock shop items
        npc.inventory.add_item(InventoryItem("item_potion", "Health Potion", "consumable", 0.5, 25.0, quantity=10))
        npc.inventory.add_item(InventoryItem("item_bread", "Ration Bread", "consumable", 0.2, 5.0, quantity=25))
        npc.inventory.add_item(InventoryItem("item_iron_sword", "Iron Sword", "weapon", 3.5, 120.0, stats={"damage": 18}))
        npc.inventory.currency = 500.0

        npc.behavior_tree = build_civilian_behavior()
        return npc

    @staticmethod
    def create_guard(npc_id: str = "guard_01", name: str = "Town Guard") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Guard"
        npc.category = "Humanoid"
        npc.health = 200.0
        npc.max_health = 200.0
        npc.faction_id = "guards"

        p = npc.personality
        p.aggression = 0.65
        p.confidence = 0.80
        p.caution = 0.70
        p.fear = 0.15
        p.loyalty = 0.95

        sword = InventoryItem("wpn_guard_sword", "Guard Longsword", "weapon", 3.0, 150.0, stats={"damage": 25})
        npc.inventory.add_item(sword)
        npc.inventory.equip_item(sword.id, "main_hand")

        npc.behavior_tree = build_guard_behavior()
        return npc

    @staticmethod
    def create_soldier(npc_id: str = "soldier_01", name: str = "Infantry Soldier") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Soldier"
        npc.category = "Humanoid"
        npc.health = 250.0
        npc.max_health = 250.0
        npc.faction_id = "guards"

        p = npc.personality
        p.aggression = 0.80
        p.confidence = 0.85
        p.fear = 0.10
        p.loyalty = 1.0

        npc.behavior_tree = build_guard_behavior()
        return npc

    @staticmethod
    def create_bandit(npc_id: str = "bandit_01", name: str = "Bandit Marauder") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Bandit"
        npc.category = "Humanoid"
        npc.health = 120.0
        npc.max_health = 120.0
        npc.faction_id = "bandits"

        p = npc.personality
        p.aggression = 0.85
        p.hostility = 0.90
        p.trust = 0.05
        p.fear = 0.35

        dagger = InventoryItem("wpn_bandit_dagger", "Rusty Dagger", "weapon", 1.2, 35.0, stats={"damage": 14})
        npc.inventory.add_item(dagger)
        npc.inventory.equip_item(dagger.id, "main_hand")

        npc.behavior_tree = build_guard_behavior()
        return npc

    @staticmethod
    def create_companion(npc_id: str = "companion_01", name: str = "Loyal Companion") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Companion"
        npc.category = "Humanoid"
        npc.health = 220.0
        npc.faction_id = "citizens"

        p = npc.personality
        p.loyalty = 1.0
        p.trust = 0.95
        p.friendliness = 0.90
        p.confidence = 0.75

        npc.behavior_tree = build_guard_behavior()
        return npc

    @staticmethod
    def create_quest_giver(npc_id: str = "questgiver_01", name: str = "Elder Thomas") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Quest Giver"
        npc.category = "Humanoid"
        npc.health = 150.0
        npc.faction_id = "citizens"

        p = npc.personality
        p.intelligence = 0.90
        p.patience = 0.85
        p.sociability = 0.80

        npc.behavior_tree = build_civilian_behavior()
        return npc

    @staticmethod
    def create_villager(npc_id: str = "villager_01", name: str = "Farmer Jacob") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Villager"
        npc.category = "Humanoid"
        npc.health = 90.0
        npc.faction_id = "citizens"

        p = npc.personality
        p.patience = 0.80
        p.sociability = 0.70
        p.aggression = 0.10

        npc.behavior_tree = build_civilian_behavior()
        return npc

    @staticmethod
    def create_animal(npc_id: str = "animal_01", name: str = "Stag") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Animal"
        npc.category = "Creature"
        npc.height = 1.4
        npc.mass = 120.0
        npc.health = 60.0
        npc.faction_id = "wildlife"

        p = npc.personality
        p.fear = 0.95
        p.caution = 0.90
        p.aggression = 0.05
        p.sociability = 0.20

        npc.behavior_tree = build_civilian_behavior()
        return npc

    @staticmethod
    def create_boss(npc_id: str = "boss_01", name: str = "Iron Golem Boss") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Boss"
        npc.category = "Boss"
        npc.height = 3.6
        npc.mass = 850.0
        npc.scale = (1.8, 1.8, 1.8)
        npc.health = 2500.0
        npc.max_health = 2500.0
        npc.faction_id = "bandits"

        p = npc.personality
        p.aggression = 0.98
        p.confidence = 1.0
        p.fear = 0.0
        p.caution = 0.10

        npc.behavior_tree = build_guard_behavior()
        return npc

    @staticmethod
    def create_horror_npc(npc_id: str = "horror_01", name: str = "The Stalker") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Horror NPC"
        npc.category = "Creature"
        npc.health = 400.0
        npc.faction_id = "bandits"

        p = npc.personality
        p.curiosity = 0.90
        p.caution = 0.95
        p.aggression = 0.75
        p.sociability = 0.0

        npc.behavior_tree = build_guard_behavior()
        return npc

    @staticmethod
    def create_survival_npc(npc_id: str = "survival_01", name: str = "Wasteland Scavenger") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Survival NPC"
        npc.category = "Humanoid"
        npc.health = 130.0
        npc.faction_id = "citizens"

        p = npc.personality
        p.caution = 0.85
        p.curiosity = 0.80
        p.intelligence = 0.75
        p.trust = 0.25

        npc.behavior_tree = build_civilian_behavior()
        return npc

    @staticmethod
    def create_custom(npc_id: str = "custom_01", name: str = "Custom NPC") -> NPCCharacter3D:
        npc = NPCCharacter3D(character_id=npc_id, name=name)
        npc.template_name = "Custom"
        npc.category = "Humanoid"
        npc.health = 100.0
        npc.faction_id = "citizens"
        npc.behavior_tree = build_civilian_behavior()
        return npc


TEMPLATES: Dict[str, Callable[[str, str], NPCCharacter3D]] = {
    "Civilian": NPCTemplateLibrary.create_civilian,
    "Merchant": NPCTemplateLibrary.create_merchant,
    "Guard": NPCTemplateLibrary.create_guard,
    "Soldier": NPCTemplateLibrary.create_soldier,
    "Bandit": NPCTemplateLibrary.create_bandit,
    "Companion": NPCTemplateLibrary.create_companion,
    "Quest Giver": NPCTemplateLibrary.create_quest_giver,
    "Villager": NPCTemplateLibrary.create_villager,
    "Animal": NPCTemplateLibrary.create_animal,
    "Boss": NPCTemplateLibrary.create_boss,
    "Horror NPC": NPCTemplateLibrary.create_horror_npc,
    "Survival NPC": NPCTemplateLibrary.create_survival_npc,
    "Custom": NPCTemplateLibrary.create_custom
}
