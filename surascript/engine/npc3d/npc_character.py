# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine - Master NPC Character 3D Entity
Integrates Model Rig, Physics Capsule, Navigation, Perception, Personality,
Behavior Tree, Schedule, Inventory, Dialogue, and Group Tactics.
Lead Architect: Supra | © 2026 Sura Project
"""

import json
import math
from typing import Dict, List, Optional, Tuple, Any

from .npc_personality import NPCPersonality, NPCEmotion
from .npc_perception import NPCPerception3D, AwarenessState
from .npc_navigation import NPCNavigation3D
from .npc_animation import NPCAnimationController3D
from .npc_dialogue import NPCDialogueTree
from .npc_inventory import NPCInventory
from .npc_interaction import NPCInteractionHandler
from .npc_schedule import NPCScheduleSystem, ScheduleTask
from .npc_faction import NPCFactionManager, NPCRelationshipManager
from .npc_blackboard import NPCBlackboard
from .behavior_tree import BehaviorTree
from .npc_appearance import NPCAppearance


class NPCCharacter3D:
    """
    Master 3D Non-Player Character entity.
    Connects all cognitive, sensory, physical, and behavioral subsystems.
    """
    def __init__(self, character_id: str = "npc_01", name: str = "NPC"):
        self.id: str = character_id
        self.name: str = name
        self.template_name: str = "Civilian"
        self.category: str = "Humanoid"
        self.version: str = "2.0.0"

        # Transform & Physics
        self.position: Tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)  # (pitch, yaw, roll) in deg
        self.scale: Tuple[float, float, float] = (1.0, 1.0, 1.0)
        self.height: float = 1.8
        self.mass: float = 75.0
        self.capsule_radius: float = 0.4
        self.capsule_height: float = 1.8
        self.is_grounded: bool = True
        self.velocity: Tuple[float, float, float] = (0.0, 0.0, 0.0)

        # Rig Configuration
        self.model_path: str = "models/characters/base_male.obj"
        self.skeleton: Dict[str, str] = {
            "root": "root_bone",
            "head": "head_bone",
            "spine": "spine_02",
            "left_hand": "hand_L",
            "right_hand": "hand_R",
            "left_foot": "foot_L",
            "right_foot": "foot_R"
        }

        # Vitals & Combat
        self.health: float = 100.0
        self.max_health: float = 100.0
        self.stamina: float = 100.0
        self.max_stamina: float = 100.0
        self.is_alive: bool = True

        # Faction & Group
        self.faction_id: str = "citizens"
        self.group_id: Optional[str] = None

        # Cognitive Subsystems
        self.blackboard: NPCBlackboard = NPCBlackboard()
        self.personality: NPCPersonality = NPCPersonality()
        self.perception: NPCPerception3D = NPCPerception3D()
        self.navigation: NPCNavigation3D = NPCNavigation3D(self)
        self.animation_controller: NPCAnimationController3D = NPCAnimationController3D(self)
        self.dialogue_tree: Optional[NPCDialogueTree] = None
        self.inventory: NPCInventory = NPCInventory(capacity_weight=45.0)
        self.interaction_handler: NPCInteractionHandler = NPCInteractionHandler(self)
        self.schedule: NPCScheduleSystem = NPCScheduleSystem()
        self.behavior_tree: Optional[BehaviorTree] = None
        self.relationship_manager: NPCRelationshipManager = NPCRelationshipManager()
        self.appearance: NPCAppearance = NPCAppearance()

        # Connect perception callbacks to personality / blackboard
        self.perception.on_target_detected = self._on_target_detected
        self.perception.on_threat_detected = self._on_threat_detected

    def _on_target_detected(self, target: Any) -> None:
        self.blackboard.set_value("target", target, ttl=10.0)
        t_pos = getattr(target, "position", None)
        if t_pos:
            self.blackboard.set_value("target_pos", t_pos, ttl=10.0)

    def _on_threat_detected(self, threat: Any) -> None:
        self.blackboard.set_value("threat", threat, ttl=12.0)
        t_pos = getattr(threat, "position", None)
        if t_pos:
            self.blackboard.set_value("threat_pos", t_pos, ttl=12.0)
        
        # Modulate emotion based on personality traits
        if self.personality.fear > self.personality.confidence:
            self.personality.trigger_emotion(NPCEmotion.SCARED, intensity=0.7)
        else:
            self.personality.trigger_emotion(NPCEmotion.AGGRESSIVE, intensity=0.8)

    def take_damage(self, amount: float, attacker: Optional[Any] = None) -> None:
        if not self.is_alive:
            return
        self.health = max(0.0, self.health - amount)
        self.blackboard.set_value("last_attacker", attacker, ttl=15.0)
        self.blackboard.set_value("damage_taken", amount, ttl=2.0)

        if attacker and hasattr(attacker, "position"):
            self.blackboard.set_value("threat_pos", attacker.position, ttl=15.0)

        if self.health <= 0.0:
            self.die()
        else:
            self.animation_controller.set_state("taking_damage", crossfade_time=0.1)
            self.personality.trigger_emotion(NPCEmotion.PAINED, intensity=0.8)

    def heal(self, amount: float) -> None:
        if self.is_alive:
            self.health = min(self.max_health, self.health + amount)

    def die(self) -> None:
        self.is_alive = False
        self.animation_controller.set_state("death", crossfade_time=0.2)
        self.navigation.stop()
        self.blackboard.set_value("is_dead", True)

    def update(
        self,
        dt: float,
        obstacles: Optional[List[Any]] = None,
        other_characters: Optional[List[Any]] = None,
        world_time_hour: float = 12.0
    ) -> None:
        """
        Master simulation tick for NPC.
        Synchronizes AI, perception, behavior tree, physics and locomotion.
        """
        if not self.is_alive:
            self.animation_controller.update(dt)
            return

        # 1. Update 24h schedule
        active_task = self.schedule.get_current_task(world_time_hour)
        if active_task:
            self.blackboard.set_value("schedule_task", active_task.task_type)
            if active_task.destination:
                self.blackboard.set_value("schedule_dest", active_task.destination)

        # 2. Update perception scans
        if other_characters:
            self.perception.update_vision(
                self.position,
                self.navigation.heading,
                other_characters,
                obstacles or []
            )
        self.perception.update(dt)

        # 3. Emotional decay
        self.personality.update(dt)

        # 4. Tick Behavior Tree
        if self.behavior_tree:
            self.behavior_tree.tick(self, self.blackboard, dt)

        # 5. Physics and Navigation step
        self.navigation.step(dt)

        # 6. Update Animation Locomotion and IK
        speed = self.navigation.current_speed
        self.animation_controller.update_locomotion(speed)

        target = self.blackboard.get_value("target")
        if target and hasattr(target, "position"):
            self.animation_controller.set_look_at(target.position)
        else:
            self.animation_controller.set_look_at(None)

        self.animation_controller.update(dt)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "template": self.template_name,
            "category": self.category,
            "version": self.version,
            "position": list(self.position),
            "rotation": list(self.rotation),
            "scale": list(self.scale),
            "height": self.height,
            "mass": self.mass,
            "health": self.health,
            "max_health": self.max_health,
            "faction_id": self.faction_id,
            "personality": self.personality.to_dict(),
            "inventory": self.inventory.to_dict(),
            "schedule": self.schedule.to_dict(),
            "appearance": self.appearance.to_dict(),
            "behavior_tree": self.behavior_tree.to_dict() if self.behavior_tree else None
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        self.id = data.get("id", self.id)
        self.name = data.get("name", self.name)
        self.template_name = data.get("template", self.template_name)
        self.category = data.get("category", self.category)
        self.position = tuple(data.get("position", self.position))
        self.rotation = tuple(data.get("rotation", self.rotation))
        self.scale = tuple(data.get("scale", self.scale))
        self.height = data.get("height", self.height)
        self.mass = data.get("mass", self.mass)
        self.health = data.get("health", self.health)
        self.max_health = data.get("max_health", self.max_health)
        self.faction_id = data.get("faction_id", self.faction_id)

        if "personality" in data:
            self.personality.from_dict(data["personality"])
        if "inventory" in data:
            self.inventory.from_dict(data["inventory"])
        if "schedule" in data:
            self.schedule.from_dict(data["schedule"])
        if "appearance" in data:
            self.appearance.from_dict(data["appearance"])
        if "behavior_tree" in data and data["behavior_tree"]:
            self.behavior_tree = BehaviorTree.from_dict(data["behavior_tree"])

    def save_to_file(self, file_path: str) -> None:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

    @classmethod
    def load_from_file(cls, file_path: str) -> 'NPCCharacter3D':
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        npc = cls(character_id=data.get("id", "npc_loaded"), name=data.get("name", "NPC"))
        npc.from_dict(data)
        return npc
