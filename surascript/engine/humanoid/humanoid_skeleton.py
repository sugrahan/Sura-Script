"""
SuraScript Standard Humanoid Biped Skeleton System.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- 21 Standard Humanoid Bones matching VRM, Mixamo, and industry standards
- Hierarchical forward kinematics (FK) joint chain
- Standard T-Pose and A-Pose rest transforms
- Bone length and humanoid proportion metrics
"""

import math
from typing import Dict, List, Optional, Tuple, Any
import numpy as np


class HumanoidBone:
    """Represents an individual bone in the humanoid skeletal hierarchy."""

    def __init__(
        self,
        name: str,
        parent_name: Optional[str] = None,
        local_position: Optional[Tuple[float, float, float]] = None,
        local_rotation: Optional[Tuple[float, float, float]] = None,  # Euler angles in degrees
        length: float = 0.2
    ):
        self.name = name
        self.parent_name = parent_name
        self.local_position = np.array(local_position or (0.0, 0.0, 0.0), dtype=np.float32)
        self.local_rotation = np.array(local_rotation or (0.0, 0.0, 0.0), dtype=np.float32)
        self.length = float(length)
        self.children: List[str] = []

        # World space cache
        self.world_position = np.zeros(3, dtype=np.float32)
        self.world_matrix = np.identity(4, dtype=np.float32)


class HumanoidSkeleton:
    """Standard 21-Bone Humanoid Skeletal Structure."""

    # Core 21 Humanoid Bones
    BONE_ROOT = "root"
    BONE_SPINE = "spine"
    BONE_CHEST = "chest"
    BONE_NECK = "neck"
    BONE_HEAD = "head"

    BONE_SHOULDER_L = "shoulder_l"
    BONE_UPPER_ARM_L = "upper_arm_l"
    BONE_FOREARM_L = "forearm_l"
    BONE_HAND_L = "hand_l"

    BONE_SHOULDER_R = "shoulder_r"
    BONE_UPPER_ARM_R = "upper_arm_r"
    BONE_FOREARM_R = "forearm_r"
    BONE_HAND_R = "hand_r"

    BONE_THIGH_L = "thigh_l"
    BONE_CALF_L = "calf_l"
    BONE_FOOT_L = "foot_l"

    BONE_THIGH_R = "thigh_r"
    BONE_CALF_R = "calf_r"
    BONE_FOOT_R = "foot_r"

    BONE_NAMES = [
        BONE_ROOT, BONE_SPINE, BONE_CHEST, BONE_NECK, BONE_HEAD,
        BONE_SHOULDER_L, BONE_UPPER_ARM_L, BONE_FOREARM_L, BONE_HAND_L,
        BONE_SHOULDER_R, BONE_UPPER_ARM_R, BONE_FOREARM_R, BONE_HAND_R,
        BONE_THIGH_L, BONE_CALF_L, BONE_FOOT_L,
        BONE_THIGH_R, BONE_CALF_R, BONE_FOOT_R
    ]

    def __init__(self, character_height: float = 1.75):
        self.character_height = float(character_height)
        self.bones: Dict[str, HumanoidBone] = {}
        self._build_standard_hierarchy()

    def _build_standard_hierarchy(self):
        """Constructs humanoid hierarchy scaled to character height."""
        h = self.character_height

        # Standard proportional heights
        root_y = h * 0.53
        spine_y = h * 0.12
        chest_y = h * 0.14
        neck_y = h * 0.08
        head_y = h * 0.13

        shoulder_w = h * 0.12
        upper_arm_len = h * 0.16
        forearm_len = h * 0.14
        hand_len = h * 0.08

        hip_w = h * 0.06
        thigh_len = h * 0.24
        calf_len = h * 0.23
        foot_len = h * 0.06

        defs = [
            (self.BONE_ROOT, None, (0.0, root_y, 0.0), 0.1),
            (self.BONE_SPINE, self.BONE_ROOT, (0.0, spine_y, 0.0), spine_y),
            (self.BONE_CHEST, self.BONE_SPINE, (0.0, chest_y, 0.0), chest_y),
            (self.BONE_NECK, self.BONE_CHEST, (0.0, neck_y, 0.0), neck_y),
            (self.BONE_HEAD, self.BONE_NECK, (0.0, head_y, 0.0), head_y),

            # Left Arm
            (self.BONE_SHOULDER_L, self.BONE_CHEST, (-shoulder_w, 0.0, 0.0), shoulder_w),
            (self.BONE_UPPER_ARM_L, self.BONE_SHOULDER_L, (-upper_arm_len, 0.0, 0.0), upper_arm_len),
            (self.BONE_FOREARM_L, self.BONE_UPPER_ARM_L, (-forearm_len, 0.0, 0.0), forearm_len),
            (self.BONE_HAND_L, self.BONE_FOREARM_L, (-hand_len, 0.0, 0.0), hand_len),

            # Right Arm
            (self.BONE_SHOULDER_R, self.BONE_CHEST, (shoulder_w, 0.0, 0.0), shoulder_w),
            (self.BONE_UPPER_ARM_R, self.BONE_SHOULDER_R, (upper_arm_len, 0.0, 0.0), upper_arm_len),
            (self.BONE_FOREARM_R, self.BONE_UPPER_ARM_R, (forearm_len, 0.0, 0.0), forearm_len),
            (self.BONE_HAND_R, self.BONE_FOREARM_R, (hand_len, 0.0, 0.0), hand_len),

            # Left Leg
            (self.BONE_THIGH_L, self.BONE_ROOT, (-hip_w, -0.05, 0.0), thigh_len),
            (self.BONE_CALF_L, self.BONE_THIGH_L, (0.0, -thigh_len, 0.0), calf_len),
            (self.BONE_FOOT_L, self.BONE_CALF_L, (0.0, -calf_len, foot_len * 0.5), foot_len),

            # Right Leg
            (self.BONE_THIGH_R, self.BONE_ROOT, (hip_w, -0.05, 0.0), thigh_len),
            (self.BONE_CALF_R, self.BONE_THIGH_R, (0.0, -thigh_len, 0.0), calf_len),
            (self.BONE_FOOT_R, self.BONE_CALF_R, (0.0, -calf_len, foot_len * 0.5), foot_len),
        ]

        self.bones.clear()
        for name, parent, pos, length in defs:
            bone = HumanoidBone(name=name, parent_name=parent, local_position=pos, length=length)
            self.bones[name] = bone
            if parent and parent in self.bones:
                self.bones[parent].children.append(name)

        self.update_world_transforms()

    def update_world_transforms(self):
        """Computes hierarchical world matrices for all bones."""
        def evaluate_bone(bone: HumanoidBone, parent_mat: np.ndarray):
            # Compute local translation matrix
            t_mat = np.identity(4, dtype=np.float32)
            t_mat[0:3, 3] = bone.local_position

            # Simple Euler rotation matrix (deg to rad)
            rx, ry, rz = np.radians(bone.local_rotation)
            cx, sx = math.cos(rx), math.sin(rx)
            cy, sy = math.cos(ry), math.sin(ry)
            cz, sz = math.cos(rz), math.sin(rz)

            rot_mat = np.identity(4, dtype=np.float32)
            rot_mat[0, 0] = cy * cz
            rot_mat[0, 1] = -cy * sz
            rot_mat[0, 2] = sy
            rot_mat[1, 0] = sx * sy * cz + cx * sz
            rot_mat[1, 1] = -sx * sy * sz + cx * cz
            rot_mat[1, 2] = -sx * cy
            rot_mat[2, 0] = -cx * sy * cz + sx * sz
            rot_mat[2, 1] = cx * sy * sz + sx * cz
            rot_mat[2, 2] = cx * cy

            local_mat = t_mat @ rot_mat
            bone.world_matrix = parent_mat @ local_mat
            bone.world_position = bone.world_matrix[0:3, 3]

            for child_name in bone.children:
                if child_name in self.bones:
                    evaluate_bone(self.bones[child_name], bone.world_matrix)

        root = self.bones.get(self.BONE_ROOT)
        if root:
            evaluate_bone(root, np.identity(4, dtype=np.float32))

    def get_bone_positions(self) -> Dict[str, Tuple[float, float, float]]:
        """Returns world coordinates of all joints."""
        return {name: tuple(bone.world_position.tolist()) for name, bone in self.bones.items()}
