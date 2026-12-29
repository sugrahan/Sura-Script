# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine - NPC Manager 3D & World Coordinator
Crowd simulation, 3-tier distance LOD optimization, 24-hour world clock, and group tactics.
Lead Architect: Supra | © 2026 Sura Project
"""

import math
import time
from typing import Dict, List, Optional, Tuple, Any
from .npc_character import NPCCharacter3D
from .npc_faction import NPCFactionManager
from .group_intelligence import NPCGroup


class NPCLODTier:
    FULL = 0        # < 25m: Full 60 FPS, 3D raycasts, IK, full physics
    SIMPLIFIED = 1  # 25m - 75m: 20 FPS, simplified kinematics, no IK
    SLEEP = 2       # > 75m: 1 Hz, schedule clock only, hibernation


class NPCManager3D:
    """
    World-level container managing all 3D NPCs, distance-based LOD throttling,
    faction politics, and squad groups.
    """
    def __init__(self):
        self.npcs: Dict[str, NPCCharacter3D] = {}
        self.groups: Dict[str, NPCGroup] = {}
        self.faction_manager: NPCFactionManager = NPCFactionManager()

        # 24-Hour World Clock
        self.world_time_hour: float = 8.0  # 8:00 AM start
        self.time_scale: float = 60.0      # 1 real sec = 60 in-game sec (1 min per sec)
        self.weather: str = "clear"

        # LOD Distances
        self.lod0_distance: float = 25.0
        self.lod1_distance: float = 75.0

        # LOD Execution accumulators
        self._lod1_timer: float = 0.0
        self._lod2_timer: float = 0.0

    def add_npc(self, npc: NPCCharacter3D) -> None:
        self.npcs[npc.id] = npc

    def remove_npc(self, npc_id: str) -> Optional[NPCCharacter3D]:
        if npc_id in self.npcs:
            npc = self.npcs.pop(npc_id)
            if npc.group_id and npc.group_id in self.groups:
                self.groups[npc.group_id].remove_member(npc_id)
            return npc
        return None

    def get_npc(self, npc_id: str) -> Optional[NPCCharacter3D]:
        return self.npcs.get(npc_id)

    def create_group(self, group_id: str, formation_type: str = "wedge", spacing: float = 3.0) -> NPCGroup:
        group = NPCGroup(group_id, formation_type, spacing)
        self.groups[group_id] = group
        return group

    def get_lod_tier(self, npc_pos: Tuple[float, float, float], viewer_pos: Tuple[float, float, float]) -> int:
        dx = npc_pos[0] - viewer_pos[0]
        dy = npc_pos[1] - viewer_pos[1]
        dz = npc_pos[2] - viewer_pos[2]
        dist_sq = dx*dx + dy*dy + dz*dz

        if dist_sq <= self.lod0_distance * self.lod0_distance:
            return NPCLODTier.FULL
        elif dist_sq <= self.lod1_distance * self.lod1_distance:
            return NPCLODTier.SIMPLIFIED
        else:
            return NPCLODTier.SLEEP

    def update(
        self,
        dt: float,
        player_pos: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        obstacles: Optional[List[Any]] = None
    ) -> None:
        """
        Ticks all NPCs with multi-tiered distance LOD performance throttling.
        """
        # Advance 24-hour world clock
        hours_passed = (dt * self.time_scale) / 3600.0
        self.world_time_hour = (self.world_time_hour + hours_passed) % 24.0

        self._lod1_timer += dt
        self._lod2_timer += dt

        run_lod1 = False
        if self._lod1_timer >= 0.05:  # 20 Hz
            run_lod1 = True
            self._lod1_timer = 0.0

        run_lod2 = False
        if self._lod2_timer >= 1.0:   # 1 Hz
            run_lod2 = True
            self._lod2_timer = 0.0

        all_characters = list(self.npcs.values())

        for npc in all_characters:
            lod = self.get_lod_tier(npc.position, player_pos)

            if lod == NPCLODTier.FULL:
                # Full 60 FPS update with Raycast Occlusion and IK
                npc.update(dt, obstacles=obstacles, other_characters=all_characters, world_time_hour=self.world_time_hour)

            elif lod == NPCLODTier.SIMPLIFIED:
                # 20 FPS update, bypass expensive raycasting
                if run_lod1:
                    npc.schedule.get_current_task(self.world_time_hour)
                    npc.personality.update(dt * 3.0)
                    if npc.behavior_tree:
                        npc.behavior_tree.tick(npc, npc.blackboard, dt * 3.0)
                    npc.navigation.step(dt * 3.0)
                    npc.animation_controller.update_locomotion(npc.navigation.current_speed)
                    npc.animation_controller.update(dt * 3.0)

            else:  # NPCLODTier.SLEEP
                # 1 Hz Hibernation update: schedule clock only
                if run_lod2:
                    active_task = npc.schedule.get_current_task(self.world_time_hour)
                    if active_task and active_task.destination:
                        # Advance position towards destination directly
                        npc.position = active_task.destination

        # Tick squad tactics
        for group in self.groups.values():
            group.update(dt)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "world_time_hour": self.world_time_hour,
            "weather": self.weather,
            "npcs": [npc.to_dict() for npc in self.npcs.values()]
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        self.world_time_hour = data.get("world_time_hour", 8.0)
        self.weather = data.get("weather", "clear")
        self.npcs.clear()
        for npc_data in data.get("npcs", []):
            npc = NPCCharacter3D(character_id=npc_data.get("id", "npc"), name=npc_data.get("name", "NPC"))
            npc.from_dict(npc_data)
            self.add_npc(npc)
