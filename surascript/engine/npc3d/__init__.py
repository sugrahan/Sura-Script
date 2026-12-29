# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine - Professional NPC Creator & Advanced Behavior Creator
Complete Modular AI & Character System
Lead Architect: Supra | © 2026 Sura Project
"""

from .npc_personality import NPCPersonality, NPCEmotion
from .npc_perception import NPCPerception3D, AwarenessState
from .npc_navigation import NPCNavigation3D
from .npc_animation import NPCAnimationController3D, ANIM_STATES, LookAtIK, FootIK
from .npc_dialogue import NPCDialogueTree, DialogueNode, DialogueChoice
from .npc_inventory import NPCInventory, InventoryItem
from .npc_interaction import NPCInteractionHandler, InteractionType
from .npc_schedule import NPCScheduleSystem, ScheduleTask
from .npc_faction import NPCFactionManager, NPCRelationshipManager, FactionAlignment
from .npc_blackboard import NPCBlackboard, BlackboardEntry
from .behavior_tree import (
    BehaviorTree, BehaviorNode, NodeStatus, Selector, Sequence, Parallel,
    RandomSelector, Inverter, Repeater, Cooldown, Timeout,
    CheckBlackboardCondition, IsTargetSeenCondition, IsHealthLowCondition,
    WaitAction, MoveToTargetAction, PatrolAction, AttackAction, FleeAction,
    SetBlackboardAction, NODE_REGISTRY
)
from .utility_ai import UtilityAI, UtilityAction, UtilityConsideration, ResponseCurve
from .group_intelligence import NPCGroup, TacticalRole
from .npc_character import NPCCharacter3D
from .npc_appearance import (
    NPCAppearance, BodyMorphs, FaceMorphs, HairStyle, EyeStyle, OutfitStyle,
    HAIRSTYLE_PRESETS, OUTFIT_PRESETS, ANIME_HAIR_PALETTES, EYE_IRIS_PALETTES, SKIN_TONE_PALETTES
)
from .npc_templates import NPCTemplateLibrary, TEMPLATES
from .npc_manager import NPCManager3D, NPCLODTier

__all__ = [
    "NPCPersonality",
    "NPCEmotion",
    "NPCPerception3D",
    "AwarenessState",
    "NPCNavigation3D",
    "NPCAnimationController3D",
    "ANIM_STATES",
    "LookAtIK",
    "FootIK",
    "NPCDialogueTree",
    "DialogueNode",
    "DialogueChoice",
    "NPCInventory",
    "InventoryItem",
    "NPCInteractionHandler",
    "InteractionType",
    "NPCScheduleSystem",
    "ScheduleTask",
    "NPCFactionManager",
    "NPCRelationshipManager",
    "FactionAlignment",
    "NPCBlackboard",
    "BlackboardEntry",
    "BehaviorTree",
    "BehaviorNode",
    "NodeStatus",
    "Selector",
    "Sequence",
    "Parallel",
    "RandomSelector",
    "Inverter",
    "Repeater",
    "Cooldown",
    "Timeout",
    "CheckBlackboardCondition",
    "IsTargetSeenCondition",
    "IsHealthLowCondition",
    "WaitAction",
    "MoveToTargetAction",
    "PatrolAction",
    "AttackAction",
    "FleeAction",
    "SetBlackboardAction",
    "NODE_REGISTRY",
    "UtilityAI",
    "UtilityAction",
    "UtilityConsideration",
    "ResponseCurve",
    "NPCGroup",
    "TacticalRole",
    "NPCCharacter3D",
    "NPCAppearance",
    "BodyMorphs",
    "FaceMorphs",
    "HairStyle",
    "EyeStyle",
    "OutfitStyle",
    "HAIRSTYLE_PRESETS",
    "OUTFIT_PRESETS",
    "ANIME_HAIR_PALETTES",
    "EYE_IRIS_PALETTES",
    "SKIN_TONE_PALETTES",
    "NPCTemplateLibrary",
    "TEMPLATES",
    "NPCManager3D",
    "NPCLODTier"
]
