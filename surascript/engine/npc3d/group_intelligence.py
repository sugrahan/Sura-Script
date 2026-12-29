# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine - Group Intelligence & Squad Tactical Coordination
Leader election, formation management, shared threat broadcasting, and flanking assignments.
Lead Architect: Supra | © 2026 Sura Project
"""

import math
from typing import Dict, List, Optional, Tuple, Any
from .npc_blackboard import NPCBlackboard


class TacticalRole:
    LEADER = "LEADER"
    POINTMAN = "POINTMAN"
    FLANKER_LEFT = "FLANKER_LEFT"
    FLANKER_RIGHT = "FLANKER_RIGHT"
    REAR_GUARD = "REAR_GUARD"
    SUPPORT = "SUPPORT"


class NPCGroup:
    """
    Squad / Group coordinator managing multi-NPC synchronization, formation slots,
    and shared sensory broadcasting.
    """
    def __init__(self, group_id: str, formation_type: str = "wedge", spacing: float = 3.0):
        self.group_id: str = group_id
        self.formation_type: str = formation_type
        self.spacing: float = spacing
        self.members: Dict[str, Any] = {}  # member_id -> NPCCharacter3D
        self.member_roles: Dict[str, str] = {}
        self.leader_id: Optional[str] = None
        self.shared_blackboard: NPCBlackboard = NPCBlackboard()

    def add_member(self, character: Any, is_leader: bool = False) -> None:
        cid = getattr(character, "id", str(id(character)))
        self.members[cid] = character
        character.group_id = self.group_id
        
        # Link shared blackboard
        if hasattr(character, "blackboard") and character.blackboard is not None:
            character.blackboard.parent = self.shared_blackboard

        if is_leader or self.leader_id is None:
            self.leader_id = cid
            self.member_roles[cid] = TacticalRole.LEADER
        else:
            self._assign_role(cid)

        self.recalculate_formation_slots()

    def remove_member(self, character_id: str) -> None:
        if character_id in self.members:
            del self.members[character_id]
        if character_id in self.member_roles:
            del self.member_roles[character_id]

        if self.leader_id == character_id:
            self.elect_new_leader()
            
        self.recalculate_formation_slots()

    def elect_new_leader(self) -> Optional[str]:
        """Elects member with highest confidence and intelligence."""
        if not self.members:
            self.leader_id = None
            return None

        best_score = -1.0
        best_candidate = None

        for cid, char in self.members.items():
            score = 1.0
            if hasattr(char, "personality"):
                score = char.personality.confidence * 2.0 + char.personality.intelligence * 1.5
            if score > best_score:
                best_score = score
                best_candidate = cid

        self.leader_id = best_candidate
        if best_candidate:
            self.member_roles[best_candidate] = TacticalRole.LEADER
        return self.leader_id

    def _assign_role(self, cid: str) -> None:
        existing_roles = set(self.member_roles.values())
        if TacticalRole.POINTMAN not in existing_roles:
            self.member_roles[cid] = TacticalRole.POINTMAN
        elif TacticalRole.FLANKER_LEFT not in existing_roles:
            self.member_roles[cid] = TacticalRole.FLANKER_LEFT
        elif TacticalRole.FLANKER_RIGHT not in existing_roles:
            self.member_roles[cid] = TacticalRole.FLANKER_RIGHT
        else:
            self.member_roles[cid] = TacticalRole.REAR_GUARD

    def broadcast_threat(self, threat_entity: Any, threat_pos: Tuple[float, float, float]) -> None:
        """Broadcasts spotted threat to all squad members."""
        self.shared_blackboard.set_value("squad_threat", threat_entity, ttl=15.0)
        self.shared_blackboard.set_value("threat_pos", threat_pos, ttl=15.0)
        self.shared_blackboard.set_value("squad_alert", True, ttl=15.0)

        for cid, member in self.members.items():
            if hasattr(member, "blackboard"):
                member.blackboard.set_value("target", threat_entity, ttl=15.0)
                member.blackboard.set_value("threat_pos", threat_pos, ttl=15.0)
            if hasattr(member, "perception"):
                member.perception.set_awareness_state("COMBAT")

    def recalculate_formation_slots(self) -> Dict[str, Tuple[float, float, float]]:
        """
        Calculates world target coordinates for each member relative to leader.
        """
        slots: Dict[str, Tuple[float, float, float]] = {}
        if not self.leader_id or self.leader_id not in self.members:
            return slots

        leader = self.members[self.leader_id]
        lx, ly, lz = leader.position
        heading = getattr(leader.navigation, "heading", 0.0) if hasattr(leader, "navigation") else 0.0

        cos_h = math.cos(heading)
        sin_h = math.sin(heading)

        slot_idx = 1
        for cid, member in self.members.items():
            if cid == self.leader_id:
                slots[cid] = (lx, ly, lz)
                continue

            # Compute formation offset based on type
            ox, oz = 0.0, 0.0
            if self.formation_type == "line":
                side = 1.0 if (slot_idx % 2 == 1) else -1.0
                rank = (slot_idx + 1) // 2
                ox = side * rank * self.spacing
                oz = 0.0
            elif self.formation_type == "column":
                ox = 0.0
                oz = -slot_idx * self.spacing
            elif self.formation_type == "circle":
                angle = (2.0 * math.pi / max(1, len(self.members) - 1)) * (slot_idx - 1)
                ox = math.cos(angle) * self.spacing * 2.0
                oz = math.sin(angle) * self.spacing * 2.0
            else:  # wedge / v_shape (default)
                side = 1.0 if (slot_idx % 2 == 1) else -1.0
                rank = (slot_idx + 1) // 2
                ox = side * rank * self.spacing
                oz = -rank * self.spacing

            slot_idx += 1

            # Rotate offset by leader's heading
            world_x = lx + (ox * cos_h - oz * sin_h)
            world_z = lz + (ox * sin_h + oz * cos_h)
            slots[cid] = (world_x, ly, world_z)

        return slots

    def update(self, dt: float) -> None:
        """Ticks squad positioning and sync."""
        if not self.leader_id or self.leader_id not in self.members:
            self.elect_new_leader()

        slots = self.recalculate_formation_slots()
        for cid, target_pos in slots.items():
            if cid == self.leader_id:
                continue
            member = self.members.get(cid)
            if member and hasattr(member, "navigation"):
                # Steer towards formation slot if not in direct combat
                if member.blackboard.get_value("threat_pos") is None:
                    member.navigation.set_destination(target_pos)
                    member.navigation.step(dt)
