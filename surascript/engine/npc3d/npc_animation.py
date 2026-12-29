# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine - NPC Animation Controller 3D
State Machine, crossfade blending, blend spaces, procedural IK (Look-At, Foot IK), and Lip Sync.
Lead Architect: Supra | © 2026 Sura Project
"""

import math
from typing import Dict, List, Optional, Tuple, Callable, Any


# 18 Standard 3D NPC Animation States
ANIM_STATES = [
    "idle", "walking", "running", "sprinting", "jumping", "falling",
    "landing", "crouching", "sitting", "standing", "turning", "looking_around",
    "talking", "interacting", "attacking", "defending", "taking_damage", "death"
]


class AnimationEvent:
    def __init__(self, time_normalized: float, callback: Callable[[Any, str], None], name: str = ""):
        self.time_normalized: float = time_normalized  # 0.0 to 1.0
        self.callback: Callable[[Any, str], None] = callback
        self.name: str = name
        self.triggered_this_cycle: bool = False


class AnimationClip:
    def __init__(self, name: str, duration: float = 1.0, is_looping: bool = True):
        self.name = name
        self.duration = duration
        self.is_looping = is_looping
        self.events: List[AnimationEvent] = []

    def add_event(self, time_normalized: float, callback: Callable[[Any, str], None], name: str = "") -> None:
        self.events.append(AnimationEvent(time_normalized, callback, name))


class LookAtIK:
    """Calculates procedural head/neck rotation towards target within yaw/pitch limits."""
    def __init__(self, max_yaw: float = 75.0, max_pitch: float = 45.0, weight: float = 1.0):
        self.max_yaw: float = max_yaw
        self.max_pitch: float = max_pitch
        self.weight: float = weight
        self.current_yaw: float = 0.0
        self.current_pitch: float = 0.0

    def compute(
        self,
        head_pos: Tuple[float, float, float],
        head_forward: Tuple[float, float, float],
        target_pos: Tuple[float, float, float],
        dt: float
    ) -> Tuple[float, float]:
        dx = target_pos[0] - head_pos[0]
        dy = target_pos[1] - head_pos[1]
        dz = target_pos[2] - head_pos[2]
        dist_xz = math.sqrt(dx*dx + dz*dz)

        if dist_xz < 0.001:
            return 0.0, 0.0

        target_yaw = math.degrees(math.atan2(dx, dz))
        target_pitch = math.degrees(math.atan2(-dy, dist_xz))

        # Clamp to max range
        clamped_yaw = max(-self.max_yaw, min(self.max_yaw, target_yaw))
        clamped_pitch = max(-self.max_pitch, min(self.max_pitch, target_pitch))

        # Smooth damping
        lerp_rate = 8.0 * dt
        self.current_yaw += (clamped_yaw - self.current_yaw) * min(1.0, lerp_rate)
        self.current_pitch += (clamped_pitch - self.current_pitch) * min(1.0, lerp_rate)

        return self.current_yaw * self.weight, self.current_pitch * self.weight


class FootIK:
    """Adjusts foot bone height based on ground raycast contact points."""
    def __init__(self, raycast_distance: float = 0.5):
        self.raycast_distance = raycast_distance
        self.left_foot_offset: float = 0.0
        self.right_foot_offset: float = 0.0

    def compute(self, left_ground_y: float, right_ground_y: float, base_ground_y: float, dt: float) -> Tuple[float, float]:
        target_left = left_ground_y - base_ground_y
        target_right = right_ground_y - base_ground_y

        lerp_rate = 12.0 * dt
        self.left_foot_offset += (target_left - self.left_foot_offset) * min(1.0, lerp_rate)
        self.right_foot_offset += (target_right - self.right_foot_offset) * min(1.0, lerp_rate)
        return self.left_foot_offset, self.right_foot_offset


class NPCAnimationController3D:
    """
    Advanced 3D Animation Controller with crossfade blending, 1D blend space (speed),
    procedural IK, and facial visemes.
    """
    def __init__(self, character: Optional[Any] = None):
        self.character = character
        self.clips: Dict[str, AnimationClip] = {}
        for state in ANIM_STATES:
            self.clips[state] = AnimationClip(state)

        self.current_state: str = "idle"
        self.previous_state: Optional[str] = None
        self.blend_factor: float = 1.0  # 1.0 = 100% current state
        self.blend_duration: float = 0.25
        self.blend_timer: float = 0.25

        self.current_time: float = 0.0
        self.speed_param: float = 0.0  # For blend space

        # IK Subsystems
        self.look_at_ik = LookAtIK()
        self.foot_ik = FootIK()
        self.look_at_target: Optional[Tuple[float, float, float]] = None

        # Facial / Viseme State
        self.current_viseme: str = "neutral"
        self.facial_expression: str = "neutral"

    def set_state(self, new_state: str, crossfade_time: float = 0.25) -> None:
        if new_state not in self.clips:
            new_state = "idle"
        if new_state == self.current_state:
            return

        self.previous_state = self.current_state
        self.current_state = new_state
        self.blend_duration = max(0.01, crossfade_time)
        self.blend_timer = 0.0
        self.blend_factor = 0.0
        self.current_time = 0.0

        # Reset event triggers for new state
        clip = self.clips.get(new_state)
        if clip:
            for ev in clip.events:
                ev.triggered_this_cycle = False

    def update_locomotion(self, speed: float) -> None:
        """Automatically selects locomotion state using 1D blend space thresholds."""
        self.speed_param = speed
        if speed < 0.2:
            target = "idle"
        elif speed < 3.0:
            target = "walking"
        elif speed < 6.0:
            target = "running"
        else:
            target = "sprinting"

        # Do not override non-locomotion actions (attacking, talking, death, damage)
        if self.current_state in ["idle", "walking", "running", "sprinting"]:
            if self.current_state != target:
                self.set_state(target, crossfade_time=0.2)

    def set_look_at(self, target_pos: Optional[Tuple[float, float, float]]) -> None:
        self.look_at_target = target_pos

    def update(self, dt: float) -> None:
        clip = self.clips.get(self.current_state)
        if not clip:
            return

        # Advance playback time
        self.current_time += dt
        normalized_time = (self.current_time / max(0.01, clip.duration))

        if normalized_time >= 1.0:
            if clip.is_looping:
                self.current_time = self.current_time % clip.duration
                for ev in clip.events:
                    ev.triggered_this_cycle = False
            else:
                self.current_time = clip.duration

        # Fire animation events
        norm = (self.current_time / max(0.01, clip.duration))
        for ev in clip.events:
            if not ev.triggered_this_cycle and norm >= ev.time_normalized:
                ev.triggered_this_cycle = True
                try:
                    ev.callback(self.character, ev.name)
                except Exception:
                    pass

        # Advance crossfade blend
        if self.blend_factor < 1.0:
            self.blend_timer += dt
            self.blend_factor = min(1.0, self.blend_timer / self.blend_duration)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "current_state": self.current_state,
            "speed_param": self.speed_param,
            "facial_expression": self.facial_expression,
            "current_viseme": self.current_viseme
        }
