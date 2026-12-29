"""
SuraScript Universal Humanoid Bone Mapper.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- Bone name normalization and fuzzy regex matching for:
  * Mixamo (mixamorig:Hips, mixamorig:Spine, etc.)
  * VRoid / VRM (J_Bip_C_Hips, hips, etc.)
  * MakeHuman Community (spine05, clavicle_l, thigh_l, etc.)
  * Blender Rigify (DEF-spine, DEF-upper_arm.L, etc.)
  * Unreal Engine Mannequin (pelvis, spine_01, upperarm_l, etc.)
- Auto-mapping arbitrary external skeletons to Sura 21 Standard Humanoid Bones
"""

import re
from typing import Dict, List, Optional, Tuple, Set

from .humanoid_skeleton import HumanoidSkeleton


class HumanoidBoneMapper:
    """Universal bone mapper to Sura Standard Humanoid Rig."""

    # Explicit alias dictionary
    EXPLICIT_MAP = {
        # Root / Pelvis
        "hips": HumanoidSkeleton.BONE_ROOT,
        "pelvis": HumanoidSkeleton.BONE_ROOT,
        "root": HumanoidSkeleton.BONE_ROOT,
        "j_bip_c_hips": HumanoidSkeleton.BONE_ROOT,
        "def_pelvis": HumanoidSkeleton.BONE_ROOT,

        # Spine & Chest
        "spine": HumanoidSkeleton.BONE_SPINE,
        "spine1": HumanoidSkeleton.BONE_SPINE,
        "spine_01": HumanoidSkeleton.BONE_SPINE,
        "j_bip_c_spine": HumanoidSkeleton.BONE_SPINE,
        "def_spine": HumanoidSkeleton.BONE_SPINE,
        "spine2": HumanoidSkeleton.BONE_CHEST,
        "spine_02": HumanoidSkeleton.BONE_CHEST,
        "spine_03": HumanoidSkeleton.BONE_CHEST,
        "chest": HumanoidSkeleton.BONE_CHEST,
        "upper_chest": HumanoidSkeleton.BONE_CHEST,
        "j_bip_c_chest": HumanoidSkeleton.BONE_CHEST,
        "def_chest": HumanoidSkeleton.BONE_CHEST,

        # Neck & Head
        "neck": HumanoidSkeleton.BONE_NECK,
        "neck_01": HumanoidSkeleton.BONE_NECK,
        "j_bip_c_neck": HumanoidSkeleton.BONE_NECK,
        "def_neck": HumanoidSkeleton.BONE_NECK,
        "head": HumanoidSkeleton.BONE_HEAD,
        "j_bip_c_head": HumanoidSkeleton.BONE_HEAD,
        "def_head": HumanoidSkeleton.BONE_HEAD,

        # Left Arm
        "leftshoulder": HumanoidSkeleton.BONE_SHOULDER_L,
        "clavicle_l": HumanoidSkeleton.BONE_SHOULDER_L,
        "j_bip_l_shoulder": HumanoidSkeleton.BONE_SHOULDER_L,
        "def_shoulder_l": HumanoidSkeleton.BONE_SHOULDER_L,
        "leftarm": HumanoidSkeleton.BONE_UPPER_ARM_L,
        "upperarm_l": HumanoidSkeleton.BONE_UPPER_ARM_L,
        "j_bip_l_upperarm": HumanoidSkeleton.BONE_UPPER_ARM_L,
        "def_upper_arm_l": HumanoidSkeleton.BONE_UPPER_ARM_L,
        "leftforearm": HumanoidSkeleton.BONE_FOREARM_L,
        "lowerarm_l": HumanoidSkeleton.BONE_FOREARM_L,
        "j_bip_l_lowerarm": HumanoidSkeleton.BONE_FOREARM_L,
        "def_forearm_l": HumanoidSkeleton.BONE_FOREARM_L,
        "lefthand": HumanoidSkeleton.BONE_HAND_L,
        "hand_l": HumanoidSkeleton.BONE_HAND_L,
        "j_bip_l_hand": HumanoidSkeleton.BONE_HAND_L,
        "def_hand_l": HumanoidSkeleton.BONE_HAND_L,

        # Right Arm
        "rightshoulder": HumanoidSkeleton.BONE_SHOULDER_R,
        "clavicle_r": HumanoidSkeleton.BONE_SHOULDER_R,
        "j_bip_r_shoulder": HumanoidSkeleton.BONE_SHOULDER_R,
        "def_shoulder_r": HumanoidSkeleton.BONE_SHOULDER_R,
        "rightarm": HumanoidSkeleton.BONE_UPPER_ARM_R,
        "upperarm_r": HumanoidSkeleton.BONE_UPPER_ARM_R,
        "j_bip_r_upperarm": HumanoidSkeleton.BONE_UPPER_ARM_R,
        "def_upper_arm_r": HumanoidSkeleton.BONE_UPPER_ARM_R,
        "rightforearm": HumanoidSkeleton.BONE_FOREARM_R,
        "lowerarm_r": HumanoidSkeleton.BONE_FOREARM_R,
        "j_bip_r_lowerarm": HumanoidSkeleton.BONE_FOREARM_R,
        "def_forearm_r": HumanoidSkeleton.BONE_FOREARM_R,
        "righthand": HumanoidSkeleton.BONE_HAND_R,
        "hand_r": HumanoidSkeleton.BONE_HAND_R,
        "j_bip_r_hand": HumanoidSkeleton.BONE_HAND_R,
        "def_hand_r": HumanoidSkeleton.BONE_HAND_R,

        # Left Leg
        "leftupleg": HumanoidSkeleton.BONE_THIGH_L,
        "thigh_l": HumanoidSkeleton.BONE_THIGH_L,
        "j_bip_l_upperleg": HumanoidSkeleton.BONE_THIGH_L,
        "def_thigh_l": HumanoidSkeleton.BONE_THIGH_L,
        "leftleg": HumanoidSkeleton.BONE_CALF_L,
        "calf_l": HumanoidSkeleton.BONE_CALF_L,
        "j_bip_l_lowerleg": HumanoidSkeleton.BONE_CALF_L,
        "def_shin_l": HumanoidSkeleton.BONE_CALF_L,
        "leftfoot": HumanoidSkeleton.BONE_FOOT_L,
        "foot_l": HumanoidSkeleton.BONE_FOOT_L,
        "j_bip_l_foot": HumanoidSkeleton.BONE_FOOT_L,
        "def_foot_l": HumanoidSkeleton.BONE_FOOT_L,

        # Right Leg
        "rightupleg": HumanoidSkeleton.BONE_THIGH_R,
        "thigh_r": HumanoidSkeleton.BONE_THIGH_R,
        "j_bip_r_upperleg": HumanoidSkeleton.BONE_THIGH_R,
        "def_thigh_r": HumanoidSkeleton.BONE_THIGH_R,
        "rightleg": HumanoidSkeleton.BONE_CALF_R,
        "calf_r": HumanoidSkeleton.BONE_CALF_R,
        "j_bip_r_lowerleg": HumanoidSkeleton.BONE_CALF_R,
        "def_shin_r": HumanoidSkeleton.BONE_CALF_R,
        "rightfoot": HumanoidSkeleton.BONE_FOOT_R,
        "foot_r": HumanoidSkeleton.BONE_FOOT_R,
        "j_bip_r_foot": HumanoidSkeleton.BONE_FOOT_R,
        "def_foot_r": HumanoidSkeleton.BONE_FOOT_R,
    }

    @classmethod
    def normalize_bone_name(cls, raw_name: str) -> str:
        """Strips common prefix/suffix noise (mixamorig:, DEF-, .L, .R, etc.)."""
        name = raw_name.strip()
        # Remove namespace prefixes
        name = re.sub(r"^(mixamorig\d*|bip01_|def_?|mch_?|org_?)", "", name, flags=re.IGNORECASE)
        # Convert .l or .r to _l or _r
        name = re.sub(r"\.([lrLR])$", r"_\1", name)
        # Clean non-alphanumeric
        name = re.sub(r"[^a-zA-Z0-9_]", "_", name).lower().strip("_")
        return name

    @classmethod
    def map_bone(cls, raw_name: str) -> Optional[str]:
        """Maps an individual raw bone name to Sura standard humanoid bone name."""
        norm = cls.normalize_bone_name(raw_name)

        if norm in cls.EXPLICIT_MAP:
            return cls.EXPLICIT_MAP[norm]

        # Direct check against standard bone names
        for std in HumanoidSkeleton.BONE_NAMES:
            if std == norm:
                return std

        # Fuzzy regex rules
        is_left = ("_l" in norm or "left" in norm)
        is_right = ("_r" in norm or "right" in norm)

        if "head" in norm:
            return HumanoidSkeleton.BONE_HEAD
        if "neck" in norm:
            return HumanoidSkeleton.BONE_NECK
        if "spine" in norm:
            return HumanoidSkeleton.BONE_SPINE
        if "chest" in norm:
            return HumanoidSkeleton.BONE_CHEST
        if "hip" in norm or "pelvis" in norm or "root" in norm:
            return HumanoidSkeleton.BONE_ROOT

        if is_left:
            if "shoulder" in norm or "clavicle" in norm:
                return HumanoidSkeleton.BONE_SHOULDER_L
            if "upperarm" in norm or "arm" in norm:
                return HumanoidSkeleton.BONE_UPPER_ARM_L
            if "forearm" in norm or "lowerarm" in norm:
                return HumanoidSkeleton.BONE_FOREARM_L
            if "hand" in norm or "wrist" in norm:
                return HumanoidSkeleton.BONE_HAND_L
            if "thigh" in norm or "upperleg" in norm:
                return HumanoidSkeleton.BONE_THIGH_L
            if "calf" in norm or "shin" in norm or "lowerleg" in norm:
                return HumanoidSkeleton.BONE_CALF_L
            if "foot" in norm or "ankle" in norm:
                return HumanoidSkeleton.BONE_FOOT_L

        if is_right:
            if "shoulder" in norm or "clavicle" in norm:
                return HumanoidSkeleton.BONE_SHOULDER_R
            if "upperarm" in norm or "arm" in norm:
                return HumanoidSkeleton.BONE_UPPER_ARM_R
            if "forearm" in norm or "lowerarm" in norm:
                return HumanoidSkeleton.BONE_FOREARM_R
            if "hand" in norm or "wrist" in norm:
                return HumanoidSkeleton.BONE_HAND_R
            if "thigh" in norm or "upperleg" in norm:
                return HumanoidSkeleton.BONE_THIGH_R
            if "calf" in norm or "shin" in norm or "lowerleg" in norm:
                return HumanoidSkeleton.BONE_CALF_R
            if "foot" in norm or "ankle" in norm:
                return HumanoidSkeleton.BONE_FOOT_R

        return None

    @classmethod
    def map_skeleton(cls, bone_names: List[str]) -> Tuple[Dict[str, str], List[str], float]:
        """
        Maps an entire bone list to Sura standard bones.

        Returns:
            Tuple of (mapped_dict, unmapped_list, coverage_percentage)
        """
        mapped: Dict[str, str] = {}
        unmapped: List[str] = []

        for b in bone_names:
            target = cls.map_bone(b)
            if target:
                mapped[b] = target
            else:
                unmapped.append(b)

        unique_mapped = set(mapped.values())
        coverage = round((len(unique_mapped) / len(HumanoidSkeleton.BONE_NAMES)) * 100, 1)
        return mapped, unmapped, coverage
