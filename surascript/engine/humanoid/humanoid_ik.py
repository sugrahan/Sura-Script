"""
SuraScript Humanoid Inverse Kinematics (IK) Suite.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- Analytical Two-Bone IK Solver for legs (foot placement / terrain adaptation) and arms (reaching / grasping)
- Look-At IK Solver for natural gaze and head tracking with physiological angle clamping
- Pole Vector support to control knee and elbow bending direction
"""

import math
from typing import Dict, List, Optional, Tuple, Any
import numpy as np


class TwoBoneIKSolver:
    """
    Solves 2-joint kinematic chains (Upper Leg -> Lower Leg -> Foot, or Upper Arm -> Forearm -> Hand)
    using closed-form analytical Law of Cosines.
    """

    @staticmethod
    def solve(
        root_pos: np.ndarray,
        target_pos: np.ndarray,
        l1: float,
        l2: float,
        pole_vector: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Calculates the 3D position of the middle joint (knee/elbow) and end effector (foot/hand).

        Args:
            root_pos: 3D origin of chain (e.g. thigh joint)
            target_pos: Desired end effector target position
            l1: Length of upper segment
            l2: Length of lower segment
            pole_vector: Direction hinting bend direction (e.g. [0, 0, 1] for knees facing forward)

        Returns:
            Tuple of (mid_joint_pos, end_effector_pos)
        """
        root_pos = np.asarray(root_pos, dtype=np.float32)
        target_pos = np.asarray(target_pos, dtype=np.float32)
        pole_vector = np.asarray(pole_vector, dtype=np.float32)

        to_target = target_pos - root_pos
        dist = float(np.linalg.norm(to_target))

        # Clamp distance to prevent unreachable singularity or hyper-extension
        max_reach = (l1 + l2) * 0.9999
        min_reach = max(abs(l1 - l2) + 0.001, 0.01)

        if dist < 1e-5:
            to_target = np.array([0.0, -1.0, 0.0], dtype=np.float32)
            dist = 1e-5

        target_dir = to_target / dist
        clamped_dist = max(min_reach, min(dist, max_reach))

        # Law of Cosines for root angle alpha
        cos_alpha = (l1 * l1 + clamped_dist * clamped_dist - l2 * l2) / (2.0 * l1 * clamped_dist)
        cos_alpha = max(-1.0, min(1.0, cos_alpha))
        alpha = math.acos(cos_alpha)

        # Build orthonormal basis: target_dir, bend_axis, normal_axis
        proj = pole_vector - np.dot(pole_vector, target_dir) * target_dir
        proj_len = float(np.linalg.norm(proj))
        if proj_len > 1e-4:
            bend_axis = proj / proj_len
        else:
            # Fallback perpendicular
            arbitrary = np.array([0.0, 1.0, 0.0], dtype=np.float32)
            if abs(np.dot(target_dir, arbitrary)) > 0.9:
                arbitrary = np.array([1.0, 0.0, 0.0], dtype=np.float32)
            bend_axis = np.cross(target_dir, arbitrary)
            bend_axis = bend_axis / np.linalg.norm(bend_axis)

        # Mid joint vector = cos(alpha)*target_dir + sin(alpha)*bend_axis
        mid_dir = math.cos(alpha) * target_dir + math.sin(alpha) * bend_axis
        mid_pos = root_pos + mid_dir * l1

        # End position matches clamped target direction
        end_pos = root_pos + target_dir * clamped_dist

        return mid_pos, end_pos


class LookAtIKSolver:
    """
    Computes natural head and neck rotations to track a target point in 3D space,
    distributing the rotation smoothly between neck (30%) and head (70%) with angular clamping.
    """

    def __init__(
        self,
        max_yaw_deg: float = 75.0,
        max_pitch_deg: float = 45.0,
        neck_weight: float = 0.35,
        head_weight: float = 0.65
    ):
        self.max_yaw_deg = float(max_yaw_deg)
        self.max_pitch_deg = float(max_pitch_deg)
        self.neck_weight = float(neck_weight)
        self.head_weight = float(head_weight)

    def solve(
        self,
        head_pos: np.ndarray,
        head_forward: np.ndarray,
        target_pos: np.ndarray
    ) -> Dict[str, Tuple[float, float]]:
        """
        Calculates (yaw_deg, pitch_deg) for neck and head.

        Args:
            head_pos: 3D position of head/neck
            head_forward: Facing direction of body (usually [0, 0, 1] or [0, 0, -1])
            target_pos: 3D point character is looking at

        Returns:
            Dict with "neck" -> (yaw, pitch), "head" -> (yaw, pitch)
        """
        head_pos = np.asarray(head_pos, dtype=np.float32)
        target_pos = np.asarray(target_pos, dtype=np.float32)
        forward = np.asarray(head_forward, dtype=np.float32)
        forward = forward / (np.linalg.norm(forward) + 1e-7)

        delta = target_pos - head_pos
        dist = float(np.linalg.norm(delta))
        if dist < 1e-4:
            return {"neck": (0.0, 0.0), "head": (0.0, 0.0), "total_yaw": 0.0, "total_pitch": 0.0}

        dir_norm = delta / dist

        # Project on horizontal X-Z plane for yaw
        proj_horiz = np.array([dir_norm[0], 0.0, dir_norm[2]], dtype=np.float32)
        horiz_len = float(np.linalg.norm(proj_horiz))

        if horiz_len > 1e-4:
            proj_horiz /= horiz_len
            # Angle relative to forward
            dot_y = float(np.clip(np.dot(forward, proj_horiz), -1.0, 1.0))
            cross_y = forward[2] * proj_horiz[0] - forward[0] * proj_horiz[2]
            yaw_rad = math.atan2(cross_y, dot_y)
            yaw_deg = math.degrees(yaw_rad)
        else:
            yaw_deg = 0.0

        # Pitch from elevation Y
        pitch_rad = math.asin(np.clip(dir_norm[1], -1.0, 1.0))
        pitch_deg = math.degrees(pitch_rad)

        # Clamp within physiological limits
        clamped_yaw = max(-self.max_yaw_deg, min(self.max_yaw_deg, yaw_deg))
        clamped_pitch = max(-self.max_pitch_deg, min(self.max_pitch_deg, pitch_deg))

        return {
            "neck": (clamped_yaw * self.neck_weight, clamped_pitch * self.neck_weight),
            "head": (clamped_yaw * self.head_weight, clamped_pitch * self.head_weight),
            "total_yaw": clamped_yaw,
            "total_pitch": clamped_pitch,
            "in_view": abs(yaw_deg) <= self.max_yaw_deg and abs(pitch_deg) <= self.max_pitch_deg
        }
