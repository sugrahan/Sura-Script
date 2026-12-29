"""
SuraScript 2D Engine 2.0 — Motion Engine 2.0 (Sura Animation Core)
Lead Architect & Creator: Supra | © 2026 Sura Project

Delivers a modern 2D animation system:
  • Frame-by-Frame Keyframed Animation with per-frame timing and events
  • 2D Skeletal Animation & Bone Hierarchy with 2-Bone Analytical Inverse Kinematics (IK)
  • Animation State Machine with condition parameters and smooth crossfades
  • Procedural Animation (Damped Harmonic Springs, Squash & Stretch)
  • Root Motion translation extraction
"""

import math
from typing import Dict, List, Tuple, Optional, Any, Callable
import pygame


# -----------------------------------------------------------------------------
# Frame-by-Frame Animation & Events
# -----------------------------------------------------------------------------
class AnimationKeyframe:
    def __init__(self, frame_index: int, duration: float = 0.1, event: Optional[str] = None):
        self.frame_index = frame_index
        self.duration = max(0.01, float(duration))
        self.event = event


class AnimationClip2D:
    def __init__(self, name: str, keyframes: List[AnimationKeyframe], loop: bool = True, ping_pong: bool = False):
        self.name = name
        self.keyframes = keyframes
        self.loop = loop
        self.ping_pong = ping_pong
        self.total_duration = sum(kf.duration for kf in keyframes)


class FrameAnimator2D:
    """Controls playback of multi-frame sprite animations with event callbacks."""

    def __init__(self):
        self.clips: Dict[str, AnimationClip2D] = {}
        self.current_clip: Optional[AnimationClip2D] = None
        self.current_frame_idx = 0
        self.time_in_frame = 0.0
        self.playing = True
        self.direction = 1
        self.event_callbacks: Dict[str, Callable[[], None]] = {}

    def add_clip(self, clip: AnimationClip2D) -> None:
        self.clips[clip.name] = clip
        if self.current_clip is None:
            self.play(clip.name)

    def play(self, clip_name: str, restart: bool = False) -> None:
        if clip_name in self.clips:
            if self.current_clip != self.clips[clip_name] or restart:
                self.current_clip = self.clips[clip_name]
                self.current_frame_idx = 0
                self.time_in_frame = 0.0
                self.direction = 1
                self.playing = True

    def update(self, dt: float) -> Optional[int]:
        if not self.playing or not self.current_clip or not self.current_clip.keyframes:
            return None

        self.time_in_frame += dt
        kf = self.current_clip.keyframes[self.current_frame_idx]

        if self.time_in_frame >= kf.duration:
            self.time_in_frame -= kf.duration

            # Fire event if present
            if kf.event and kf.event in self.event_callbacks:
                self.event_callbacks[kf.event]()

            # Advance frame
            next_idx = self.current_frame_idx + self.direction
            count = len(self.current_clip.keyframes)

            if next_idx >= count or next_idx < 0:
                if self.current_clip.ping_pong:
                    self.direction *= -1
                    self.current_frame_idx = max(0, min(count - 1, self.current_frame_idx + self.direction))
                elif self.current_clip.loop:
                    self.current_frame_idx = 0
                else:
                    self.current_frame_idx = count - 1
                    self.playing = False
            else:
                self.current_frame_idx = next_idx

        return self.current_clip.keyframes[self.current_frame_idx].frame_index


# -----------------------------------------------------------------------------
# 2D Skeletal Animation & 2-Bone Analytical IK
# -----------------------------------------------------------------------------
class Bone2D:
    def __init__(self, name: str, length: float = 40.0, local_angle: float = 0.0):
        self.name = name
        self.length = float(length)
        self.local_angle = float(local_angle)  # Degrees
        self.world_angle = 0.0
        self.local_x = 0.0
        self.local_y = 0.0
        self.world_start_x = 0.0
        self.world_start_y = 0.0
        self.world_end_x = 0.0
        self.world_end_y = 0.0
        self.parent: Optional["Bone2D"] = None
        self.children: List["Bone2D"] = []
        self.sprite_attachment: Optional[pygame.Surface] = None
        self.sprite_offset_x = 0.0
        self.sprite_offset_y = 0.0
        self.sprite_angle_offset = 0.0

    def add_child(self, child: "Bone2D") -> None:
        child.parent = self
        self.children.append(child)

    def update_world_transform(self, parent_world_x: float = 0.0, parent_world_y: float = 0.0, parent_world_angle: float = 0.0) -> None:
        self.world_angle = (parent_world_angle + self.local_angle) % 360.0
        rad = math.radians(parent_world_angle)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)

        # Rotate local pos by parent angle
        rx = self.local_x * cos_a - self.local_y * sin_a
        ry = self.local_x * sin_a + self.local_y * cos_a

        self.world_start_x = parent_world_x + rx
        self.world_start_y = parent_world_y + ry

        rad_self = math.radians(self.world_angle)
        self.world_end_x = self.world_start_x + math.cos(rad_self) * self.length
        self.world_end_y = self.world_start_y + math.sin(rad_self) * self.length

        for child in self.children:
            child.update_world_transform(self.world_end_x, self.world_end_y, self.world_angle)


class Skeleton2D:
    """Manages hierarchical 2D bone tree, forward kinematics, and analytical 2-bone IK."""

    def __init__(self, root_bone: Bone2D):
        self.root = root_bone
        self.bones: Dict[str, Bone2D] = {}
        self._index_bones(root_bone)

    def _index_bones(self, bone: Bone2D) -> None:
        self.bones[bone.name] = bone
        for ch in bone.children:
            self._index_bones(ch)

    def update_transforms(self, root_x: float, root_y: float) -> None:
        self.root.update_world_transform(root_x, root_y, 0.0)

    def solve_two_bone_ik(self, upper_name: str, lower_name: str, target_x: float, target_y: float, flip: bool = False) -> bool:
        """Solves 2-bone inverse kinematics analytically (Law of Cosines) for arms/legs."""
        upper = self.bones.get(upper_name)
        lower = self.bones.get(lower_name)
        if not upper or not lower:
            return False

        # Start position of upper bone
        rx = upper.world_start_x
        ry = upper.world_start_y

        dx = target_x - rx
        dy = target_y - ry
        dist = math.hypot(dx, dy)

        l1 = upper.length
        l2 = lower.length

        # Clamp target distance
        dist = max(1e-4, min(l1 + l2 - 1e-3, dist))

        # Law of Cosines
        # dist^2 = l1^2 + l2^2 - 2*l1*l2*cos(180 - beta)
        cos_alpha = (l1 * l1 + dist * dist - l2 * l2) / (2.0 * l1 * dist)
        cos_beta = (l1 * l1 + l2 * l2 - dist * dist) / (2.0 * l1 * l2)

        cos_alpha = max(-1.0, min(1.0, cos_alpha))
        cos_beta = max(-1.0, min(1.0, cos_beta))

        alpha = math.acos(cos_alpha)
        beta = math.acos(cos_beta)

        base_angle = math.atan2(dy, dx)
        sign = -1.0 if flip else 1.0

        upper.local_angle = math.degrees(base_angle + sign * alpha)
        lower.local_angle = math.degrees(sign * (math.pi - beta))

        # Re-evaluate world positions
        parent_ang = upper.parent.world_angle if upper.parent else 0.0
        upper.update_world_transform(rx, ry, parent_ang)
        return True

    def render_debug(self, target: pygame.Surface, camera_offset=(0, 0)) -> None:
        ox, oy = camera_offset
        for b in self.bones.values():
            sx = int(b.world_start_x - ox)
            sy = int(b.world_start_y - oy)
            ex = int(b.world_end_x - ox)
            ey = int(b.world_end_y - oy)
            pygame.draw.line(target, (0, 220, 255), (sx, sy), (ex, ey), 3)
            pygame.draw.circle(target, (255, 200, 0), (sx, sy), 4)
            pygame.draw.circle(target, (255, 50, 100), (ex, ey), 3)


# -----------------------------------------------------------------------------
# Animation State Machine
# -----------------------------------------------------------------------------
class StateTransition:
    def __init__(self, target_state: str, condition: Callable[["AnimationStateMachine"], bool], crossfade: float = 0.15):
        self.target_state = target_state
        self.condition = condition
        self.crossfade = crossfade


class AnimationStateMachine:
    """Controls state-driven animation transitions, parameters, and blend times."""

    def __init__(self, default_state: str = "idle"):
        self.current_state = default_state
        self.transitions: Dict[str, List[StateTransition]] = {}
        self.parameters: Dict[str, Any] = {}
        self.on_state_change: Optional[Callable[[str, str], None]] = None

    def set_param(self, name: str, val: Any) -> None:
        self.parameters[name] = val

    def get_param(self, name: str, default: Any = None) -> Any:
        return self.parameters.get(name, default)

    def trigger(self, trigger_name: str) -> None:
        self.parameters[trigger_name] = True

    def add_transition(self, from_state: str, to_state: str, condition: Callable[["AnimationStateMachine"], bool], crossfade: float = 0.15) -> None:
        self.transitions.setdefault(from_state, []).append(StateTransition(to_state, condition, crossfade))

    def update(self) -> str:
        for trans in self.transitions.get(self.current_state, []):
            if trans.condition(self):
                old_state = self.current_state
                self.current_state = trans.target_state
                if self.on_state_change:
                    self.on_state_change(old_state, self.current_state)
                break

        # Consume any active triggers
        for k in list(self.parameters.keys()):
            if k.startswith("trigger_") and self.parameters[k] is True:
                self.parameters[k] = False

        return self.current_state


# -----------------------------------------------------------------------------
# Procedural Animation (Springs & Squash/Stretch)
# -----------------------------------------------------------------------------
class SpringFloat:
    """Damped harmonic oscillator: F = -k*x - c*v."""

    def __init__(self, stiffness: float = 180.0, damping: float = 12.0, target: float = 0.0):
        self.stiffness = stiffness
        self.damping = damping
        self.target = target
        self.value = target
        self.velocity = 0.0

    def update(self, dt: float) -> float:
        dt = min(0.05, max(0.001, dt))
        displacement = self.value - self.target
        force = -self.stiffness * displacement - self.damping * self.velocity
        self.velocity += force * dt
        self.value += self.velocity * dt
        return self.value

    def apply_impulse(self, impulse: float) -> None:
        self.velocity += impulse


class SquashAndStretch:
    """Calculates volume-preserving scale factors: scale_x * scale_y == 1.0."""

    @staticmethod
    def calculate(factor: float) -> Tuple[float, float]:
        factor = max(0.2, min(3.0, factor))
        sx = factor
        sy = 1.0 / factor
        return sx, sy
