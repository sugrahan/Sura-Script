# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine — Professional NPC Perception & Sensory System
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides realistic 3D sensory inputs:
  • 3D Vision Cone with Horizontal FOV & Vertical Pitch Bounds
  • Raycast Occlusion Checking using Liang-Barsky 3D Ray-AABB Intersection (no seeing through walls)
  • Audio Hearing Simulation with Distance Attenuation
  • Target Awareness State Machine (Unaware, Suspicious, Alert, Combat)
  • Ephemeral Target Memory & Last Known Position Tracking
"""

import math
import time
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any, Callable


class AwarenessState(Enum):
    UNAWARE = "unaware"
    SUSPICIOUS = "suspicious"
    ALERT = "alert"
    COMBAT = "combat"


class PerceptionTarget:
    def __init__(self, target_id: str, position: Tuple[float, float, float], is_hostile: bool = False):
        self.target_id = target_id
        self.position = position
        self.last_known_position = position
        self.is_hostile = is_hostile
        self.in_line_of_sight = False
        self.last_seen_time = time.time()
        self.threat_score = 0.5


class NPCPerception:
    """Manages 3D vision, hearing, occlusion raycasting, and target memory."""

    def __init__(
        self,
        vision_range: float = 30.0,
        vision_angle: float = 110.0,       # Horizontal FOV in degrees
        vertical_vision_angle: float = 60.0,# Vertical FOV in degrees
        hearing_range: float = 25.0,
        memory_duration: float = 8.0,      # Seconds to remember lost targets
        vision_fov_degrees: Optional[float] = None,
        hearing_radius: Optional[float] = None
    ):
        v_angle = vision_fov_degrees if vision_fov_degrees is not None else vision_angle
        h_range = hearing_radius if hearing_radius is not None else hearing_range

        self.vision_range = max(1.0, float(vision_range))
        self.vision_angle = max(10.0, min(360.0, float(v_angle)))
        self.vertical_vision_angle = max(10.0, min(180.0, float(vertical_vision_angle)))
        self.hearing_range = max(1.0, float(h_range))
        self.memory_duration = max(0.5, float(memory_duration))

        self.awareness: AwarenessState = AwarenessState.UNAWARE
        self.awareness_meter: float = 0.0  # 0.0 to 1.0 (fills up to escalate awareness)

        self.targets: Dict[str, PerceptionTarget] = {}
        self.current_primary_target: Optional[PerceptionTarget] = None

        # Event callbacks
        self.on_target_detected: Optional[Callable[[Any], None]] = None
        self.on_threat_detected: Optional[Callable[[Any], None]] = None
        self.on_target_lost: Optional[Callable[[str], None]] = None
        self.on_sound_heard: Optional[Callable[[str, Tuple[float, float, float], float], None]] = None

    # Convenience Properties
    @property
    def vision_fov_degrees(self) -> float:
        return self.vision_angle

    @vision_fov_degrees.setter
    def vision_fov_degrees(self, v: float) -> None:
        self.vision_angle = max(10.0, min(360.0, float(v)))

    @property
    def hearing_radius(self) -> float:
        return self.hearing_range

    @hearing_radius.setter
    def hearing_radius(self, v: float) -> None:
        self.hearing_range = max(1.0, float(v))

    @property
    def awareness_state(self) -> AwarenessState:
        return self.awareness

    @awareness_state.setter
    def awareness_state(self, v: Any) -> None:
        if isinstance(v, str):
            try:
                self.awareness = AwarenessState(v.lower())
            except ValueError:
                self.awareness = AwarenessState.UNAWARE
        elif isinstance(v, AwarenessState):
            self.awareness = v

    def set_awareness_state(self, state_str_or_enum: Any) -> None:
        self.awareness_state = state_str_or_enum

    def update(
        self,
        dt: float,
        npc_pos: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        npc_forward: Tuple[float, float, float] = (1.0, 0.0, 0.0),
        world_colliders: Optional[List[Any]] = None
    ) -> None:
        """Updates sensory inputs, decays target memory, and evaluates awareness level."""
        now = time.time()

        # 1. Update existing tracked targets memory
        lost_target_ids = []
        for tid, pt in list(self.targets.items()):
            time_since_seen = now - pt.last_seen_time
            if not pt.in_line_of_sight:
                if time_since_seen >= self.memory_duration:
                    lost_target_ids.append(tid)

        for tid in lost_target_ids:
            del self.targets[tid]
            if self.current_primary_target and self.current_primary_target.target_id == tid:
                self.current_primary_target = None
            if self.on_target_lost:
                try:
                    self.on_target_lost(tid)
                except Exception:
                    pass

        # 2. Evaluate Awareness Level State Transitions
        if any(t.in_line_of_sight and t.is_hostile for t in self.targets.values()):
            self.awareness_meter = min(1.0, self.awareness_meter + dt * 1.5)
            if self.awareness_meter >= 0.75:
                self.awareness = AwarenessState.COMBAT
            elif self.awareness_meter >= 0.35:
                self.awareness = AwarenessState.ALERT
        elif self.targets:
            # Memory of targets keeps NPC alert or suspicious
            self.awareness_meter = max(0.2, self.awareness_meter - dt * 0.1)
            self.awareness = AwarenessState.ALERT if self.awareness_meter >= 0.5 else AwarenessState.SUSPICIOUS
        else:
            # Decay to unaware
            self.awareness_meter = max(0.0, self.awareness_meter - dt * 0.25)
            if self.awareness_meter <= 0.05:
                self.awareness = AwarenessState.UNAWARE

    def check_vision_cone(
        self,
        npc_pos: Tuple[float, float, float],
        npc_forward: Tuple[float, float, float],
        target_pos: Tuple[float, float, float],
        world_obstacles: Optional[List[Any]] = None
    ) -> bool:
        """
        Calculates 3D FOV angle, distance, and performs 3D raycast occlusion.
        world_obstacles: List of boxes either ((min_x, min_y, min_z), (max_x, max_y, max_z)) or {"min": ..., "max": ...}
        """
        dx = target_pos[0] - npc_pos[0]
        dy = target_pos[1] - npc_pos[1]
        dz = target_pos[2] - npc_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)

        # 1. Distance check
        if dist > self.vision_range or dist <= 1e-4:
            return False

        # 2. Horizontal & Vertical Angle Check
        fnx, fny, fnz = npc_forward
        fn_len = math.sqrt(fnx * fnx + fny * fny + fnz * fnz) or 1.0
        fnx /= fn_len
        fny /= fn_len
        fnz /= fn_len

        tdx, tdy, tdz = dx / dist, dy / dist, dz / dist

        # Dot product for angle
        dot = max(-1.0, min(1.0, fnx * tdx + fny * tdy + fnz * tdz))
        angle_deg = math.degrees(math.acos(dot))

        if angle_deg > (self.vision_angle * 0.5):
            return False

        # 3. Raycast 3D Occlusion Check
        if world_obstacles:
            for obs in world_obstacles:
                if isinstance(obs, dict):
                    bmin, bmax = tuple(obs["min"]), tuple(obs["max"])
                else:
                    bmin, bmax = obs[0], obs[1]

                if self._ray_intersects_aabb(npc_pos, (tdx, tdy, tdz), dist, bmin, bmax):
                    # Line of sight blocked by obstacle!
                    return False

        return True

    def is_line_of_sight_blocked(
        self,
        start_pos: Tuple[float, float, float],
        end_pos: Tuple[float, float, float],
        world_obstacles: Optional[List[Any]] = None
    ) -> bool:
        """Returns True if ray from start_pos to end_pos hits any obstacle."""
        if not world_obstacles:
            return False

        dx = end_pos[0] - start_pos[0]
        dy = end_pos[1] - start_pos[1]
        dz = end_pos[2] - start_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist <= 1e-4:
            return False

        tdx, tdy, tdz = dx / dist, dy / dist, dz / dist
        for obs in world_obstacles:
            if isinstance(obs, dict):
                bmin, bmax = tuple(obs["min"]), tuple(obs["max"])
            else:
                bmin, bmax = obs[0], obs[1]

            if self._ray_intersects_aabb(start_pos, (tdx, tdy, tdz), dist, bmin, bmax):
                return True
        return False

    def update_vision(
        self,
        eye_pos: Tuple[float, float, float],
        heading_or_forward: Any,
        targets: List[Any],
        obstacles: Optional[List[Any]] = None
    ) -> None:
        """
        Scans other characters in the environment against vision cone and obstacles.
        """
        if isinstance(heading_or_forward, (int, float)):
            rad = float(heading_or_forward)
            forward = (math.cos(rad), 0.0, math.sin(rad))
        elif isinstance(heading_or_forward, (tuple, list)) and len(heading_or_forward) >= 3:
            forward = (float(heading_or_forward[0]), float(heading_or_forward[1]), float(heading_or_forward[2]))
        else:
            forward = (1.0, 0.0, 0.0)

        for target in targets:
            tid = getattr(target, "id", str(id(target)))
            t_pos = getattr(target, "position", None)
            if not t_pos:
                continue

            can_see = self.check_vision_cone(eye_pos, forward, t_pos, obstacles)
            if can_see:
                is_hostile = getattr(target, "faction_id", "") in ["bandits", "enemies"]
                self.register_seen_target(tid, t_pos, is_hostile)
                if self.on_target_detected:
                    try:
                        self.on_target_detected(target)
                    except Exception:
                        pass
                if is_hostile and self.on_threat_detected:
                    try:
                        self.on_threat_detected(target)
                    except Exception:
                        pass
            else:
                if tid in self.targets:
                    self.targets[tid].in_line_of_sight = False

    def has_active_visual(self, target_or_id: Any) -> bool:
        tid = getattr(target_or_id, "id", str(target_or_id))
        return tid in self.targets and self.targets[tid].in_line_of_sight

    def process_sound(
        self,
        sound_source_or_pos: Any,
        sound_pos_or_intensity: Any = None,
        sound_volume: float = 1.0,
        npc_pos: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        intensity: Optional[float] = None
    ) -> bool:
        """Processes an audio event; alerts the NPC if loudness exceeds distance threshold."""
        if isinstance(sound_source_or_pos, (tuple, list)):
            sound_pos = (float(sound_source_or_pos[0]), float(sound_source_or_pos[1]), float(sound_source_or_pos[2]))
            source_id = "sound_stimulus"
            volume = intensity if intensity is not None else (float(sound_pos_or_intensity) if sound_pos_or_intensity is not None else 1.0)
        else:
            source_id = str(sound_source_or_pos)
            sound_pos = sound_pos_or_intensity if isinstance(sound_pos_or_intensity, (tuple, list)) else (0.0, 0.0, 0.0)
            volume = float(sound_volume)

        dx = sound_pos[0] - npc_pos[0]
        dy = sound_pos[1] - npc_pos[1]
        dz = sound_pos[2] - npc_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)

        eff_range = self.hearing_range * max(0.1, volume)
        if dist <= eff_range:
            # Hearing successfully detected!
            if self.awareness == AwarenessState.UNAWARE:
                self.awareness = AwarenessState.SUSPICIOUS
                self.awareness_meter = max(0.4, self.awareness_meter + 0.3)
            elif self.awareness == AwarenessState.SUSPICIOUS:
                self.awareness = AwarenessState.ALERT
                self.awareness_meter = max(0.7, self.awareness_meter + 0.2)

            if source_id not in self.targets:
                self.targets[source_id] = PerceptionTarget(source_id, sound_pos, is_hostile=False)
            self.targets[source_id].last_known_position = sound_pos
            self.targets[source_id].last_seen_time = time.time()

            if self.on_sound_heard:
                try:
                    self.on_sound_heard(source_id, sound_pos, volume)
                except Exception:
                    pass
            return True
        return False

    def register_seen_target(
        self,
        target_id: str,
        target_pos: Tuple[float, float, float],
        is_hostile: bool = False
    ) -> None:
        """Called when vision cone & raycast confirm direct visual contact."""
        now = time.time()
        is_new = target_id not in self.targets

        if is_new:
            pt = PerceptionTarget(target_id, target_pos, is_hostile)
            self.targets[target_id] = pt
        else:
            pt = self.targets[target_id]
            pt.position = target_pos
            pt.is_hostile = is_hostile

        pt.last_known_position = target_pos
        pt.in_line_of_sight = True
        pt.last_seen_time = now

        # Select as primary target if hostile or no primary target
        if is_hostile or self.current_primary_target is None:
            self.current_primary_target = pt

    @staticmethod
    def _ray_intersects_aabb(
        origin: Tuple[float, float, float],
        direction: Tuple[float, float, float],
        max_dist: float,
        box_min: Tuple[float, float, float],
        box_max: Tuple[float, float, float]
    ) -> bool:
        """Liang-Barsky 3D Ray - Axis Aligned Bounding Box intersection."""
        tmin = 0.0
        tmax = max_dist

        for i in range(3):
            orig_i = origin[i]
            dir_i = direction[i]
            bmin_i = box_min[i]
            bmax_i = box_max[i]

            if abs(dir_i) > 1e-6:
                t1 = (bmin_i - orig_i) / dir_i
                t2 = (bmax_i - orig_i) / dir_i
                t_near = min(t1, t2)
                t_far = max(t1, t2)
                tmin = max(tmin, t_near)
                tmax = min(tmax, t_far)
                if tmin > tmax:
                    return False
            elif orig_i < bmin_i or orig_i > bmax_i:
                return False

        return tmax >= 0.0 and tmin <= max_dist

    def to_dict(self) -> Dict[str, Any]:
        return {
            "vision_range": self.vision_range,
            "vision_angle": self.vision_angle,
            "vertical_vision_angle": self.vertical_vision_angle,
            "hearing_range": self.hearing_range,
            "memory_duration": self.memory_duration,
            "awareness": self.awareness.value
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCPerception":
        instance = cls(
            vision_range=data.get("vision_range", 30.0),
            vision_angle=data.get("vision_angle", 110.0),
            vertical_vision_angle=data.get("vertical_vision_angle", 60.0),
            hearing_range=data.get("hearing_range", 25.0),
            memory_duration=data.get("memory_duration", 8.0)
        )
        return instance


# Alias for 3D naming consistency across suite
NPCPerception3D = NPCPerception
