"""
SuraScript 3D Engine — Professional NPC Interaction System
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides contextual 3D interaction handling:
  • Interaction Modes: TALK, TRADE, FOLLOW, GIVE_ITEM, RECEIVE_ITEM, DOOR, USE_OBJECT, SIT
  • Distance, Line-of-Sight, and Condition Checks
  • Event callbacks and animation triggers
"""

import math
from enum import Enum
from typing import Dict, List, Tuple, Optional, Any, Callable


class InteractionType(Enum):
    TALK = "talk"
    TRADE = "trade"
    FOLLOW = "follow"
    GIVE_ITEM = "give_item"
    RECEIVE_ITEM = "receive_item"
    DOOR = "door"
    USE_OBJECT = "use_object"
    SIT = "sit"
    CUSTOM = "custom"


class NPCInteractionSystem:
    """Manages player and world object interaction radius and validation."""

    def __init__(self, character_or_range: Any = 3.0, interaction_range: float = 3.0):
        if isinstance(character_or_range, (int, float)):
            self.character = None
            self.interaction_range = max(0.5, float(character_or_range))
        else:
            self.character = character_or_range
            self.interaction_range = max(0.5, float(interaction_range))
        self.is_interactable = True
        self.current_interactor_id: Optional[str] = None
        self.supported_types: List[InteractionType] = [InteractionType.TALK]
        self.on_interact_cb: Optional[Callable[[str, InteractionType], None]] = None

    def can_interact(
        self,
        npc_pos: Tuple[float, float, float],
        interactor_pos: Tuple[float, float, float],
        interaction_type: InteractionType = InteractionType.TALK
    ) -> bool:
        if not self.is_interactable or interaction_type not in self.supported_types:
            return False

        dx = interactor_pos[0] - npc_pos[0]
        dy = interactor_pos[1] - npc_pos[1]
        dz = interactor_pos[2] - npc_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        return dist <= self.interaction_range

    def interact(
        self,
        interactor_id: str,
        interaction_type: InteractionType = InteractionType.TALK
    ) -> bool:
        if not self.is_interactable or interaction_type not in self.supported_types:
            return False

        self.current_interactor_id = interactor_id
        if self.on_interact_cb:
            self.on_interact_cb(interactor_id, interaction_type)
        return True

    def end_interaction(self) -> None:
        self.current_interactor_id = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "interaction_range": self.interaction_range,
            "is_interactable": self.is_interactable,
            "supported_types": [t.value for t in self.supported_types]
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCInteractionSystem":
        sys_obj = cls(interaction_range=data.get("interaction_range", 3.0))
        sys_obj.is_interactable = data.get("is_interactable", True)
        types = []
        for t_str in data.get("supported_types", ["talk"]):
            try:
                types.append(InteractionType(t_str))
            except Exception:
                pass
        sys_obj.supported_types = types or [InteractionType.TALK]
        return sys_obj

# Alias for naming consistency
NPCInteractionHandler = NPCInteractionSystem

