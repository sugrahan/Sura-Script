"""
SuraScript Multi-Mode Animation Studio Controller.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides 3 selectable professional animation workflows:
1. MODE_TIMELINE: Professional Keyframe & Dopesheet scrubber with Hermite/Linear easing.
2. MODE_DRAW_CARTOONS: 'Draw Cartoons 2' style skeletal puppet posing with interactive
   joint control handles, automatic tweening/inbetweening, and ghost onion skinning.
3. MODE_FRAME_BY_FRAME: Traditional frame reel strip, frame duplicating, custom FPS (8, 12, 24, 30, 60),
   and semi-transparent onion skin ghost layers.
"""

import math
from typing import Dict, List, Tuple, Optional, Any
import numpy as np

MODE_TIMELINE       = "timeline"
MODE_DRAW_CARTOONS  = "draw_cartoons"
MODE_FRAME_BY_FRAME = "frame_by_frame"

ANIMATION_MODES = [
    (MODE_TIMELINE, "⏱️ Zaman Çizelgesi & Anahtar Kare (Timeline & Keyframe)"),
    (MODE_DRAW_CARTOONS, "🎭 Draw Cartoons 2 (Eklem Kukla & Otomatik Ara Kare)"),
    (MODE_FRAME_BY_FRAME, "🎞️ Kare Kare Çizim (Frame by Frame Reel)")
]


def smooth_hermite_interpolation(factor: float) -> float:
    """Smooth Hermite S-curve interpolation [0.0 - 1.0]."""
    t = max(0.0, min(1.0, factor))
    return t * t * (3.0 - 2.0 * t)


def interpolate_poses(
    pose_a: Dict[str, Tuple[float, float, float]],
    pose_b: Dict[str, Tuple[float, float, float]],
    factor: float,
    use_hermite: bool = True
) -> Dict[str, Tuple[float, float, float]]:
    """Interpolates between two skeletal poses smoothly."""
    f = smooth_hermite_interpolation(factor) if use_hermite else max(0.0, min(1.0, factor))
    all_keys = set(pose_a.keys()).union(set(pose_b.keys()))
    res = {}
    for k in all_keys:
        ra = pose_a.get(k, (0.0, 0.0, 0.0))
        rb = pose_b.get(k, (0.0, 0.0, 0.0))
        rx = ra[0] * (1.0 - f) + rb[0] * f
        ry = ra[1] * (1.0 - f) + rb[1] * f
        rz = ra[2] * (1.0 - f) + rb[2] * f
        res[k] = (rx, ry, rz)
    return res


# ==============================================================================
# 1. TIMELINE & KEYFRAME SYSTEM
# ==============================================================================

class Keyframe:
    """Single keyframe on the timeline."""

    def __init__(
        self,
        time_sec: float,
        pose: Dict[str, Tuple[float, float, float]],
        easing: str = "SMOOTH"
    ):
        self.time_sec = max(0.0, float(time_sec))
        self.pose = {k: tuple(float(v) for v in val) for k, val in pose.items()}
        self.easing = easing  # "LINEAR", "SMOOTH", "STEP"

    def to_dict(self) -> dict:
        return {
            "time": self.time_sec,
            "pose": self.pose,
            "easing": self.easing
        }


# ==============================================================================
# 2. DRAW CARTOONS 2 POSE REEL
# ==============================================================================

class DC2PoseNode:
    """Draw Cartoons 2 style pose card in sequence."""

    def __init__(
        self,
        name: str,
        pose: Dict[str, Tuple[float, float, float]],
        hold_duration: float = 0.4,
        transition_duration: float = 0.3
    ):
        self.name = name
        self.pose = {k: tuple(float(v) for v in val) for k, val in pose.items()}
        self.hold_duration = max(0.05, float(hold_duration))
        self.transition_duration = max(0.05, float(transition_duration))

    @property
    def total_duration(self) -> float:
        return self.hold_duration + self.transition_duration


# ==============================================================================
# 3. FRAME BY FRAME REEL
# ==============================================================================

class FBFFrame:
    """Traditional frame in a stop-motion frame strip."""

    def __init__(self, index: int, pose: Dict[str, Tuple[float, float, float]], label: str = ""):
        self.index = index
        self.pose = {k: tuple(float(v) for v in val) for k, val in pose.items()}
        self.label = label or f"Kare {index + 1}"


# ==============================================================================
# MAIN MULTI-MODE ANIMATION CONTROLLER
# ==============================================================================

class AnimationStudioController:
    """
    Central Manager for the 3 Animation Modes.
    Keeps all data synchronized and provides continuous preview evaluation.
    """

    def __init__(self, on_pose_changed_callback=None):
        self.mode = MODE_TIMELINE
        self.on_pose_changed = on_pose_changed_callback

        # Global Playback State
        self.is_playing = False
        self.playback_time = 0.0
        self.fps = 24
        self.is_looping = True

        # Onion Skinning Settings
        self.onion_skin_enabled = True
        self.onion_skin_prev_color = "#3498db"  # Blue ghost for previous
        self.onion_skin_next_color = "#e67e22"  # Orange ghost for next
        self.onion_skin_alpha = 0.35

        # --- MODE 1: TIMELINE STATE ---
        self.timeline_duration = 3.0  # seconds
        self.keyframes: List[Keyframe] = []

        # --- MODE 2: DRAW CARTOONS 2 STATE ---
        self.dc2_poses: List[DC2PoseNode] = []
        self.active_dc2_index = 0
        self.dc2_auto_tween = True

        # --- MODE 3: FRAME BY FRAME STATE ---
        self.fbf_frames: List[FBFFrame] = []
        self.active_fbf_index = 0
        self.fbf_fps = 12

        # Initialize with default T-Pose
        default_pose = {}
        self.add_timeline_keyframe(0.0, default_pose)
        self.add_timeline_keyframe(1.5, default_pose)
        self.add_dc2_pose("Poz 1 (Başlangıç)", default_pose)
        self.add_fbf_frame(default_pose)

    def set_mode(self, new_mode: str):
        """Switches active animation mode."""
        if new_mode in [MODE_TIMELINE, MODE_DRAW_CARTOONS, MODE_FRAME_BY_FRAME]:
            self.mode = new_mode
            self.playback_time = 0.0

    # --------------------------------------------------------------------------
    # TIMELINE METHODS
    # --------------------------------------------------------------------------

    def add_timeline_keyframe(self, time_sec: float, pose: Dict[str, Tuple[float, float, float]], easing: str = "SMOOTH") -> int:
        if len(self.keyframes) == 1 and not self.keyframes[0].pose and abs(time_sec - self.keyframes[0].time_sec) < 1e-4:
            self.keyframes.pop(0)
        kf = Keyframe(time_sec, pose, easing)
        self.keyframes.append(kf)
        self.keyframes.sort(key=lambda k: k.time_sec)
        if time_sec > self.timeline_duration:
            self.timeline_duration = math.ceil(time_sec + 0.5)
        return self.keyframes.index(kf)

    def remove_timeline_keyframe(self, index: int):
        if 0 <= index < len(self.keyframes) and len(self.keyframes) > 1:
            self.keyframes.pop(index)

    def evaluate_timeline(self, time_sec: float) -> Dict[str, Tuple[float, float, float]]:
        """Evaluates interpolated pose along the timeline."""
        if not self.keyframes:
            return {}
        if len(self.keyframes) == 1 or time_sec <= self.keyframes[0].time_sec:
            return self.keyframes[0].pose
        if time_sec >= self.keyframes[-1].time_sec:
            return self.keyframes[-1].pose

        # Find keyframe pair
        idx = 0
        while idx < len(self.keyframes) - 1 and self.keyframes[idx + 1].time_sec <= time_sec:
            idx += 1

        kf0 = self.keyframes[idx]
        kf1 = self.keyframes[idx + 1]
        dt = kf1.time_sec - kf0.time_sec
        factor = (time_sec - kf0.time_sec) / dt if dt > 1e-6 else 0.0

        use_hermite = (kf0.easing == "SMOOTH")
        if kf0.easing == "STEP":
            return kf0.pose

        return interpolate_poses(kf0.pose, kf1.pose, factor, use_hermite)

    # --------------------------------------------------------------------------
    # DRAW CARTOONS 2 METHODS
    # --------------------------------------------------------------------------

    def add_dc2_pose(self, name: str, pose: Dict[str, Tuple[float, float, float]], hold: float = 0.4, trans: float = 0.3) -> int:
        if len(self.dc2_poses) == 1 and not self.dc2_poses[0].pose:
            self.dc2_poses.pop(0)
        node = DC2PoseNode(name, pose, hold, trans)
        self.dc2_poses.append(node)
        self.active_dc2_index = len(self.dc2_poses) - 1
        return self.active_dc2_index

    def update_active_dc2_pose(self, pose: Dict[str, Tuple[float, float, float]]):
        if 0 <= self.active_dc2_index < len(self.dc2_poses):
            self.dc2_poses[self.active_dc2_index].pose = {k: tuple(float(v) for v in val) for k, val in pose.items()}

    def delete_active_dc2_pose(self):
        if len(self.dc2_poses) > 1 and 0 <= self.active_dc2_index < len(self.dc2_poses):
            self.dc2_poses.pop(self.active_dc2_index)
            self.active_dc2_index = max(0, min(self.active_dc2_index, len(self.dc2_poses) - 1))

    def get_dc2_total_duration(self) -> float:
        return sum(node.total_duration for node in self.dc2_poses)

    def evaluate_draw_cartoons(self, time_sec: float) -> Tuple[Dict[str, Tuple[float, float, float]], Optional[Dict[str, Tuple[float, float, float]]]]:
        """
        Draw Cartoons 2 evaluator:
        Returns (current_interpolated_pose, previous_onion_skin_pose).
        """
        if not self.dc2_poses:
            return {}, None

        total_dur = self.get_dc2_total_duration()
        if total_dur < 1e-5:
            return self.dc2_poses[0].pose, None

        t = time_sec % total_dur if self.is_looping else min(time_sec, total_dur)

        accum = 0.0
        for i, node in enumerate(self.dc2_poses):
            node_end = accum + node.total_duration
            if t <= node_end or i == len(self.dc2_poses) - 1:
                # Within this pose card
                time_in_node = t - accum
                next_idx = (i + 1) % len(self.dc2_poses)
                next_node = self.dc2_poses[next_idx]

                prev_ghost_pose = self.dc2_poses[i - 1].pose if i > 0 else (self.dc2_poses[-1].pose if self.is_looping else None)

                if time_in_node <= node.hold_duration or not self.dc2_auto_tween:
                    return node.pose, prev_ghost_pose
                else:
                    # Tweening phase to next pose
                    factor = (time_in_node - node.hold_duration) / node.transition_duration
                    cur_pose = interpolate_poses(node.pose, next_node.pose, factor, use_hermite=True)
                    return cur_pose, prev_ghost_pose
            accum = node_end

        return self.dc2_poses[-1].pose, None

    # --------------------------------------------------------------------------
    # FRAME BY FRAME METHODS
    # --------------------------------------------------------------------------

    def add_fbf_frame(self, pose: Dict[str, Tuple[float, float, float]]) -> int:
        if len(self.fbf_frames) == 1 and not self.fbf_frames[0].pose:
            self.fbf_frames.pop(0)
        idx = len(self.fbf_frames)
        frame = FBFFrame(idx, pose, f"Kare {idx + 1}")
        self.fbf_frames.append(frame)
        self.active_fbf_index = idx
        return idx

    def duplicate_active_fbf_frame(self) -> int:
        if not self.fbf_frames:
            return self.add_fbf_frame({})
        cur = self.fbf_frames[self.active_fbf_index]
        new_frame = FBFFrame(len(self.fbf_frames), dict(cur.pose), f"Kare {len(self.fbf_frames) + 1}")
        self.fbf_frames.insert(self.active_fbf_index + 1, new_frame)
        # Re-index
        for i, f in enumerate(self.fbf_frames):
            f.index = i
        self.active_fbf_index += 1
        return self.active_fbf_index

    def delete_active_fbf_frame(self):
        if len(self.fbf_frames) > 1 and 0 <= self.active_fbf_index < len(self.fbf_frames):
            self.fbf_frames.pop(self.active_fbf_index)
            for i, f in enumerate(self.fbf_frames):
                f.index = i
            self.active_fbf_index = max(0, min(self.active_fbf_index, len(self.fbf_frames) - 1))

    def evaluate_frame_by_frame(self, time_sec: float) -> Tuple[Dict[str, Tuple[float, float, float]], List[Dict[str, Tuple[float, float, float]]]]:
        """
        Frame-by-Frame evaluator:
        Returns (current_frame_pose, list_of_onion_skin_ghost_poses).
        """
        if not self.fbf_frames:
            return {}, []

        num_frames = len(self.fbf_frames)
        fps = self.fbf_fps

        if self.is_playing:
            frame_idx = int(time_sec * fps)
            if self.is_looping:
                frame_idx = frame_idx % num_frames
            else:
                frame_idx = min(frame_idx, num_frames - 1)
            self.active_fbf_index = frame_idx
        else:
            frame_idx = self.active_fbf_index

        cur_frame = self.fbf_frames[frame_idx]

        # Gather Onion Skinning Poses (previous and next frames)
        ghost_poses = []
        if self.onion_skin_enabled:
            if frame_idx > 0:
                ghost_poses.append(self.fbf_frames[frame_idx - 1].pose)
            if frame_idx < num_frames - 1:
                ghost_poses.append(self.fbf_frames[frame_idx + 1].pose)

        return cur_frame.pose, ghost_poses

    # --------------------------------------------------------------------------
    # UNIFIED ACTIVE POSE EVALUATOR
    # --------------------------------------------------------------------------

    def get_current_evaluated_pose(self) -> Tuple[Dict[str, Tuple[float, float, float]], List[Dict[str, Tuple[float, float, float]]]]:
        """
        Returns (current_pose, list_of_ghost_poses_for_onion_skinning)
        according to the currently active animation mode.
        """
        if self.mode == MODE_TIMELINE:
            pose = self.evaluate_timeline(self.playback_time)
            ghosts = []
            if self.onion_skin_enabled and len(self.keyframes) > 1:
                # Find nearest keyframe before and after for onion skinning
                for kf in self.keyframes:
                    if abs(kf.time_sec - self.playback_time) > 0.05:
                        ghosts.append(kf.pose)
                        if len(ghosts) >= 2:
                            break
            return pose, ghosts

        elif self.mode == MODE_DRAW_CARTOONS:
            pose, ghost = self.evaluate_draw_cartoons(self.playback_time)
            ghosts = [ghost] if (ghost and self.onion_skin_enabled) else []
            return pose, ghosts

        elif self.mode == MODE_FRAME_BY_FRAME:
            return self.evaluate_frame_by_frame(self.playback_time)

        return {}, []
