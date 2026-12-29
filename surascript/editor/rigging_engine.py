"""
SuraScript 1-Click Auto-Rigging & Skeletal Skinning Engine.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- 1-Click Instant Biped & Quadruped Auto-Rig fitted to model bounds
- Automated bone heat/distance weight skinning (NO tedious manual weight painting required!)
- Forward Kinematics (FK) skeletal transformation hierarchy
- Interactive joint gizmos with screen-space hit detection
- Fast vectorized Linear Blend Skinning (LBS) mesh deformation
- Professional pose preset library (T-Pose, Walk, Run, Attack, Defend, Jump, Sit)
"""

import math
from typing import Dict, List, Tuple, Optional, Any
import numpy as np

# Standard Bone Names for Humanoid Biped
BONE_ROOT         = "root"
BONE_SPINE        = "spine"
BONE_CHEST        = "chest"
BONE_NECK         = "neck"
BONE_HEAD         = "head"
BONE_SHOULDER_L   = "shoulder_l"
BONE_UPPER_ARM_L  = "upper_arm_l"
BONE_FOREARM_L    = "forearm_l"
BONE_HAND_L       = "hand_l"
BONE_SHOULDER_R   = "shoulder_r"
BONE_UPPER_ARM_R  = "upper_arm_r"
BONE_FOREARM_R    = "forearm_r"
BONE_HAND_R       = "hand_r"
BONE_THIGH_L      = "thigh_l"
BONE_CALF_L       = "calf_l"
BONE_FOOT_L       = "foot_l"
BONE_THIGH_R      = "thigh_r"
BONE_CALF_R       = "calf_r"
BONE_FOOT_R       = "foot_r"


def make_translation_matrix(tx: float, ty: float, tz: float) -> np.ndarray:
    """Returns 4x4 translation matrix."""
    mat = np.eye(4, dtype=np.float32)
    mat[0, 3] = tx
    mat[1, 3] = ty
    mat[2, 3] = tz
    return mat


def make_euler_rotation_matrix(rx: float, ry: float, rz: float) -> np.ndarray:
    """Returns 4x4 Euler rotation matrix (order: Z * Y * X) in radians."""
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)

    # Rx
    rot_x = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, cx,  -sx, 0.0],
        [0.0, sx,   cx, 0.0],
        [0.0, 0.0, 0.0, 1.0]
    ], dtype=np.float32)

    # Ry
    rot_y = np.array([
        [cy,  0.0, sy,  0.0],
        [0.0, 1.0, 0.0, 0.0],
        [-sy, 0.0, cy,  0.0],
        [0.0, 0.0, 0.0, 1.0]
    ], dtype=np.float32)

    # Rz
    rot_z = np.array([
        [cz,  -sz, 0.0, 0.0],
        [sz,   cz, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0]
    ], dtype=np.float32)

    return rot_z @ rot_y @ rot_x


class Bone:
    """Single bone in the skeletal hierarchy."""

    def __init__(
        self,
        name: str,
        head: np.ndarray,
        tail: np.ndarray,
        parent_name: Optional[str] = None,
        color: str = "#4ec9b0"
    ):
        self.name = name
        self.head = np.array(head, dtype=np.float32)
        self.tail = np.array(tail, dtype=np.float32)
        self.parent_name = parent_name
        self.children: List[str] = []
        self.color = color

        # Bone rest length and direction
        vec = self.tail - self.head
        self.length = float(np.linalg.norm(vec))
        if self.length < 1e-5:
            self.length = 0.1

        # Current Animation / FK Transform
        self.rotation_euler = np.zeros(3, dtype=np.float32)  # rx, ry, rz in radians
        self.translation_offset = np.zeros(3, dtype=np.float32)

        # Computed Matrices
        self.local_matrix = np.eye(4, dtype=np.float32)
        self.world_matrix = np.eye(4, dtype=np.float32)
        self.rest_world_matrix = np.eye(4, dtype=np.float32)
        self.inverse_bind_matrix = np.eye(4, dtype=np.float32)

        # Visual handles for viewport
        self.gizmo_radius = 8.0  # screen pixels


class Skeleton:
    """Skeletal rig container managing bone hierarchy, FK evaluation, and poses."""

    def __init__(self, name: str = "Rig"):
        self.name = name
        self.bones: Dict[str, Bone] = {}
        self.bone_names: List[str] = []
        self.root_bone_name: Optional[str] = None
        self.active_bone_name: Optional[str] = None

    def add_bone(self, bone: Bone):
        self.bones[bone.name] = bone
        if bone.name not in self.bone_names:
            self.bone_names.append(bone.name)

        if bone.parent_name:
            if bone.parent_name in self.bones:
                parent = self.bones[bone.parent_name]
                if bone.name not in parent.children:
                    parent.children.append(bone.name)
        else:
            if not self.root_bone_name:
                self.root_bone_name = bone.name

    def get_bone(self, name: str) -> Optional[Bone]:
        return self.bones.get(name)

    def calculate_bind_pose(self):
        """Initializes rest world matrices and inverse bind matrices."""
        self.update_fk_matrices()
        for bone in self.bones.values():
            bone.rest_world_matrix = bone.world_matrix.copy()
            try:
                bone.inverse_bind_matrix = np.linalg.inv(bone.rest_world_matrix)
            except np.linalg.LinAlgError:
                bone.inverse_bind_matrix = np.eye(4, dtype=np.float32)

    def update_fk_matrices(self):
        """Hierarchical Forward Kinematics pass computing world matrices for all bones."""
        # Find root bones
        roots = [b for b in self.bones.values() if not b.parent_name or b.parent_name not in self.bones]

        for root in roots:
            self._eval_bone_recursive(root, np.eye(4, dtype=np.float32))

    def _eval_bone_recursive(self, bone: Bone, parent_world_mat: np.ndarray):
        # Local transform: translation to head + rotation
        t_mat = make_translation_matrix(
            bone.head[0] + bone.translation_offset[0],
            bone.head[1] + bone.translation_offset[1],
            bone.head[2] + bone.translation_offset[2]
        )
        r_mat = make_euler_rotation_matrix(
            bone.rotation_euler[0],
            bone.rotation_euler[1],
            bone.rotation_euler[2]
        )
        bone.local_matrix = t_mat @ r_mat

        if bone.parent_name and bone.parent_name in self.bones:
            parent_bone = self.bones[bone.parent_name]
            # Relative offset from parent head
            rel_head = bone.head - parent_bone.head
            rel_t = make_translation_matrix(rel_head[0], rel_head[1], rel_head[2])
            bone.world_matrix = parent_world_mat @ rel_t @ r_mat
        else:
            bone.world_matrix = bone.local_matrix

        # Traverse children
        for child_name in bone.children:
            child = self.bones.get(child_name)
            if child:
                self._eval_bone_recursive(child, bone.world_matrix)

    def get_current_joint_positions(self) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
        """Returns {bone_name: (current_head_pos, current_tail_pos)} in 3D world space."""
        self.update_fk_matrices()
        res = {}
        for name, bone in self.bones.items():
            h_local = np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)
            rel_tail = bone.tail - bone.head
            t_local = np.array([rel_tail[0], rel_tail[1], rel_tail[2], 1.0], dtype=np.float32)

            h_world = (bone.world_matrix @ h_local)[:3]
            t_world = (bone.world_matrix @ t_local)[:3]
            res[name] = (h_world, t_world)
        return res

    def set_bone_rotation(self, bone_name: str, rx: float, ry: float, rz: float):
        """Sets rotation in radians for the specified bone."""
        bone = self.bones.get(bone_name)
        if bone:
            bone.rotation_euler = np.array([rx, ry, rz], dtype=np.float32)

    def reset_pose(self):
        """Resets all bones to rest (0 rotations and offsets)."""
        for bone in self.bones.values():
            bone.rotation_euler = np.zeros(3, dtype=np.float32)
            bone.translation_offset = np.zeros(3, dtype=np.float32)
        self.update_fk_matrices()

    def apply_pose_dict(self, pose: Dict[str, Tuple[float, float, float]]):
        """Applies a dictionary of {bone_name: (rx, ry, rz in deg or rad)}."""
        for b_name, rot in pose.items():
            if b_name in self.bones:
                self.bones[b_name].rotation_euler = np.array(rot, dtype=np.float32)
        self.update_fk_matrices()

    def get_pose_dict(self) -> Dict[str, List[float]]:
        """Returns snapshot of current bone rotations {bone_name: [rx, ry, rz]}."""
        return {name: bone.rotation_euler.tolist() for name, bone in self.bones.items()}


# ==============================================================================
# 1-CLICK AUTO-RIG TEMPLATES
# ==============================================================================

def create_auto_rig_biped(bounds_min: np.ndarray, bounds_max: np.ndarray) -> Skeleton:
    """
    1-Click Humanoid Auto-Rig:
    Automatically computes anatomically proportional bone pivots fitted
    to the target mesh bounding box.
    """
    rig = Skeleton("Biped_AutoRig")
    b_min = np.nan_to_num(bounds_min, nan=-1.0)
    b_max = np.nan_to_num(bounds_max, nan=1.0)

    center_x = float((b_min[0] + b_max[0]) * 0.5)
    center_z = float((b_min[2] + b_max[2]) * 0.5)
    y_min = float(b_min[1])
    y_max = float(b_max[1])
    height = max(0.5, y_max - y_min)
    width = max(0.3, float(b_max[0] - b_min[0]))

    # Key Vertical Landmarks
    y_feet     = y_min + height * 0.02
    y_knee     = y_min + height * 0.28
    y_pelvis   = y_min + height * 0.52
    y_spine    = y_min + height * 0.65
    y_chest    = y_min + height * 0.78
    y_neck     = y_min + height * 0.85
    y_head_top = y_min + height * 0.98

    # Lateral Offsets
    arm_span = width * 0.45
    hip_span = width * 0.20

    # Spine & Torso Hierarchy
    rig.add_bone(Bone(BONE_ROOT, [center_x, y_pelvis, center_z], [center_x, y_spine, center_z], None, "#569cd6"))
    rig.add_bone(Bone(BONE_SPINE, [center_x, y_spine, center_z], [center_x, y_chest, center_z], BONE_ROOT, "#4ec9b0"))
    rig.add_bone(Bone(BONE_CHEST, [center_x, y_chest, center_z], [center_x, y_neck, center_z], BONE_SPINE, "#4ec9b0"))
    rig.add_bone(Bone(BONE_NECK, [center_x, y_neck, center_z], [center_x, y_neck + height * 0.04, center_z], BONE_CHEST, "#9cdcfe"))
    rig.add_bone(Bone(BONE_HEAD, [center_x, y_neck + height * 0.04, center_z], [center_x, y_head_top, center_z], BONE_NECK, "#dcdcaa"))

    # Left Arm
    sh_l = [center_x + hip_span * 0.5, y_chest, center_z]
    el_l = [center_x + arm_span * 0.55, y_chest - height * 0.08, center_z]
    wr_l = [center_x + arm_span * 0.95, y_chest - height * 0.16, center_z]
    tip_l = [center_x + arm_span * 1.10, y_chest - height * 0.20, center_z]

    rig.add_bone(Bone(BONE_SHOULDER_L, [center_x, y_chest, center_z], sh_l, BONE_CHEST, "#c586c0"))
    rig.add_bone(Bone(BONE_UPPER_ARM_L, sh_l, el_l, BONE_SHOULDER_L, "#ce9178"))
    rig.add_bone(Bone(BONE_FOREARM_L, el_l, wr_l, BONE_UPPER_ARM_L, "#ce9178"))
    rig.add_bone(Bone(BONE_HAND_L, wr_l, tip_l, BONE_FOREARM_L, "#e06c75"))

    # Right Arm (Symmetric)
    sh_r = [center_x - hip_span * 0.5, y_chest, center_z]
    el_r = [center_x - arm_span * 0.55, y_chest - height * 0.08, center_z]
    wr_r = [center_x - arm_span * 0.95, y_chest - height * 0.16, center_z]
    tip_r = [center_x - arm_span * 1.10, y_chest - height * 0.20, center_z]

    rig.add_bone(Bone(BONE_SHOULDER_R, [center_x, y_chest, center_z], sh_r, BONE_CHEST, "#c586c0"))
    rig.add_bone(Bone(BONE_UPPER_ARM_R, sh_r, el_r, BONE_SHOULDER_R, "#ce9178"))
    rig.add_bone(Bone(BONE_FOREARM_R, el_r, wr_r, BONE_UPPER_ARM_R, "#ce9178"))
    rig.add_bone(Bone(BONE_HAND_R, wr_r, tip_r, BONE_FOREARM_R, "#e06c75"))

    # Left Leg
    hip_l = [center_x + hip_span, y_pelvis, center_z]
    kn_l = [center_x + hip_span * 0.95, y_knee, center_z + height * 0.02]
    ank_l = [center_x + hip_span * 0.95, y_feet + height * 0.04, center_z]
    toe_l = [center_x + hip_span * 0.95, y_feet, center_z + height * 0.10]

    rig.add_bone(Bone(BONE_THIGH_L, hip_l, kn_l, BONE_ROOT, "#61afef"))
    rig.add_bone(Bone(BONE_CALF_L, kn_l, ank_l, BONE_THIGH_L, "#61afef"))
    rig.add_bone(Bone(BONE_FOOT_L, ank_l, toe_l, BONE_CALF_L, "#98c379"))

    # Right Leg (Symmetric)
    hip_r = [center_x - hip_span, y_pelvis, center_z]
    kn_r = [center_x - hip_span * 0.95, y_knee, center_z + height * 0.02]
    ank_r = [center_x - hip_span * 0.95, y_feet + height * 0.04, center_z]
    toe_r = [center_x - hip_span * 0.95, y_feet, center_z + height * 0.10]

    rig.add_bone(Bone(BONE_THIGH_R, hip_r, kn_r, BONE_ROOT, "#61afef"))
    rig.add_bone(Bone(BONE_CALF_R, kn_r, ank_r, BONE_THIGH_R, "#61afef"))
    rig.add_bone(Bone(BONE_FOOT_R, ank_r, toe_r, BONE_CALF_R, "#98c379"))

    rig.calculate_bind_pose()
    return rig


def create_auto_rig_quadruped(bounds_min: np.ndarray, bounds_max: np.ndarray) -> Skeleton:
    """1-Click Quadruped (4-Legged Creature) Auto-Rig."""
    rig = Skeleton("Quadruped_AutoRig")
    b_min = np.nan_to_num(bounds_min, nan=-1.0)
    b_max = np.nan_to_num(bounds_max, nan=1.0)

    center_x = float((b_min[0] + b_max[0]) * 0.5)
    y_min, y_max = float(b_min[1]), float(b_max[1])
    z_min, z_max = float(b_min[2]), float(b_max[2])
    height = max(0.5, y_max - y_min)
    length = max(0.5, z_max - z_min)
    width = max(0.3, float(b_max[0] - b_min[0]))

    y_back = y_min + height * 0.70
    z_rear = z_min + length * 0.25
    z_front = z_min + length * 0.75
    hip_w = width * 0.35

    # Spine line
    rig.add_bone(Bone("pelvis", [center_x, y_back, z_rear], [center_x, y_back, (z_rear + z_front) * 0.5], None, "#569cd6"))
    rig.add_bone(Bone("spine_front", [center_x, y_back, (z_rear + z_front) * 0.5], [center_x, y_back, z_front], "pelvis", "#4ec9b0"))
    rig.add_bone(Bone("neck", [center_x, y_back, z_front], [center_x, y_back + height * 0.2, z_max], "spine_front", "#9cdcfe"))
    rig.add_bone(Bone("head", [center_x, y_back + height * 0.2, z_max], [center_x, y_back + height * 0.25, z_max + length * 0.15], "neck", "#dcdcaa"))
    rig.add_bone(Bone("tail", [center_x, y_back, z_rear], [center_x, y_back - height * 0.1, z_min], "pelvis", "#c586c0"))

    # 4 Legs
    for side, sign in [("_l", 1.0), ("_r", -1.0)]:
        x_leg = center_x + sign * hip_w
        # Front Leg
        rig.add_bone(Bone(f"leg_front_up{side}", [x_leg, y_back, z_front], [x_leg, y_min + height * 0.35, z_front], "spine_front", "#ce9178"))
        rig.add_bone(Bone(f"leg_front_low{side}", [x_leg, y_min + height * 0.35, z_front], [x_leg, y_min, z_front], f"leg_front_up{side}", "#ce9178"))

        # Rear Leg
        rig.add_bone(Bone(f"leg_rear_up{side}", [x_leg, y_back, z_rear], [x_leg, y_min + height * 0.35, z_rear], "pelvis", "#61afef"))
        rig.add_bone(Bone(f"leg_rear_low{side}", [x_leg, y_min + height * 0.35, z_rear], [x_leg, y_min, z_rear], f"leg_rear_up{side}", "#61afef"))

    rig.calculate_bind_pose()
    return rig


# ==============================================================================
# AUTOMATED BONE WEIGHT SKINNING (Zero Manual Painting Needed!)
# ==============================================================================

def compute_auto_skin_weights(
    vertices: np.ndarray,
    skeleton: Skeleton,
    max_influences: int = 4
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Computes smooth skinning weights for every vertex using Euclidean distance falloff:
    w = 1.0 / (dist(v, bone_segment)^2 + eps)
    Normalized so each vertex weights sum to 1.0.

    Returns:
    - bone_indices: np.ndarray of shape (num_verts, max_influences), dtype uint32
    - bone_weights: np.ndarray of shape (num_verts, max_influences), dtype float32
    """
    num_verts = len(vertices)
    num_bones = len(skeleton.bone_names)
    if num_verts == 0 or num_bones == 0:
        return np.zeros((num_verts, max_influences), dtype=np.uint32), np.zeros((num_verts, max_influences), dtype=np.float32)

    bone_segments = []
    for name in skeleton.bone_names:
        bone = skeleton.bones[name]
        h = bone.head
        t = bone.tail
        bone_segments.append((h, t))

    # Compute distances from each vertex to each bone segment
    all_weights = np.zeros((num_verts, num_bones), dtype=np.float32)

    for b_idx, (head, tail) in enumerate(bone_segments):
        ab = tail - head
        ab_len_sq = float(np.dot(ab, ab))

        if ab_len_sq < 1e-6:
            # Point bone
            dists = np.linalg.norm(vertices - head, axis=1)
        else:
            # Segment distance: project point onto segment [head, tail]
            av = vertices - head
            t = np.clip(np.sum(av * ab, axis=1) / ab_len_sq, 0.0, 1.0)
            proj = head + np.outer(t, ab)
            dists = np.linalg.norm(vertices - proj, axis=1)

        # Smooth falloff: inverse quadratic heat diffusion
        all_weights[:, b_idx] = 1.0 / (dists * dists + 0.008)

    # Pick top max_influences bones per vertex
    top_indices = np.zeros((num_verts, max_influences), dtype=np.uint32)
    top_weights = np.zeros((num_verts, max_influences), dtype=np.float32)

    for v in range(num_verts):
        row = all_weights[v]
        best_b_indices = np.argsort(row)[::-1][:max_influences]
        best_w = row[best_b_indices]
        w_sum = float(np.sum(best_w))
        if w_sum > 1e-6:
            best_w = best_w / w_sum
        else:
            best_w[0] = 1.0

        top_indices[v] = best_b_indices
        top_weights[v] = best_w

    return top_indices, top_weights


def deform_mesh_linear_blend(
    base_vertices: np.ndarray,
    bone_indices: np.ndarray,
    bone_weights: np.ndarray,
    skeleton: Skeleton
) -> np.ndarray:
    """
    Linear Blend Skinning (LBS) mesh deformation:
    v' = sum_i( w_i * M_world,i * M_bind_inv,i * v )
    """
    if len(base_vertices) == 0 or len(skeleton.bone_names) == 0:
        return base_vertices

    # Precalculate skinning matrix for each bone: M_skin = M_world @ M_inv_bind
    num_bones = len(skeleton.bone_names)
    skin_matrices = np.zeros((num_bones, 4, 4), dtype=np.float32)

    for i, name in enumerate(skeleton.bone_names):
        bone = skeleton.bones[name]
        skin_matrices[i] = bone.world_matrix @ bone.inverse_bind_matrix

    # Homogeneous coordinates (N, 4)
    num_verts = len(base_vertices)
    homo_verts = np.ones((num_verts, 4), dtype=np.float32)
    homo_verts[:, :3] = base_vertices

    deformed = np.zeros((num_verts, 3), dtype=np.float32)
    max_influences = bone_indices.shape[1]

    for inf in range(max_influences):
        b_idxs = bone_indices[:, inf]
        w = bone_weights[:, inf, np.newaxis]  # (N, 1)

        # Gather bone matrices
        mats = skin_matrices[b_idxs]  # (N, 4, 4)

        # Batch matrix multiplication: (N, 4, 4) x (N, 4, 1)
        v_trans = np.einsum('nij,nj->ni', mats, homo_verts)  # (N, 4)
        deformed += v_trans[:, :3] * w

    return deformed


# ==============================================================================
# READY-TO-USE POSE PRESETS LIBRARY
# ==============================================================================

POSE_PRESETS: Dict[str, Dict[str, Tuple[float, float, float]]] = {
    "T-Pose (Dinlenme)": {
        BONE_ROOT: (0.0, 0.0, 0.0),
        BONE_UPPER_ARM_L: (0.0, 0.0, 0.0),
        BONE_UPPER_ARM_R: (0.0, 0.0, 0.0),
        BONE_FOREARM_L: (0.0, 0.0, 0.0),
        BONE_FOREARM_R: (0.0, 0.0, 0.0),
        BONE_THIGH_L: (0.0, 0.0, 0.0),
        BONE_THIGH_R: (0.0, 0.0, 0.0),
        BONE_CALF_L: (0.0, 0.0, 0.0),
        BONE_CALF_R: (0.0, 0.0, 0.0),
    },
    "Yürüyüş (Walk Contact)": {
        BONE_ROOT: (0.05, 0.0, 0.0),
        BONE_SPINE: (0.05, 0.0, 0.0),
        BONE_UPPER_ARM_L: (-0.35, 0.0, 0.0),
        BONE_FOREARM_L: (0.25, 0.0, 0.0),
        BONE_UPPER_ARM_R: (0.35, 0.0, 0.0),
        BONE_FOREARM_R: (0.20, 0.0, 0.0),
        BONE_THIGH_L: (0.45, 0.0, 0.0),
        BONE_CALF_L: (-0.15, 0.0, 0.0),
        BONE_FOOT_L: (0.10, 0.0, 0.0),
        BONE_THIGH_R: (-0.40, 0.0, 0.0),
        BONE_CALF_R: (0.30, 0.0, 0.0),
        BONE_FOOT_R: (-0.15, 0.0, 0.0),
    },
    "Koşu (Run Sprint)": {
        BONE_ROOT: (0.18, 0.0, 0.0),
        BONE_SPINE: (0.15, 0.0, 0.0),
        BONE_CHEST: (0.10, 0.0, 0.0),
        BONE_UPPER_ARM_L: (-0.75, 0.0, 0.0),
        BONE_FOREARM_L: (0.90, 0.0, 0.0),
        BONE_UPPER_ARM_R: (0.75, 0.0, 0.0),
        BONE_FOREARM_R: (0.85, 0.0, 0.0),
        BONE_THIGH_L: (0.80, 0.0, 0.0),
        BONE_CALF_L: (-0.60, 0.0, 0.0),
        BONE_THIGH_R: (-0.70, 0.0, 0.0),
        BONE_CALF_R: (0.85, 0.0, 0.0),
    },
    "Saldırı / Kılıç Vuruşu (Attack Slash)": {
        BONE_ROOT: (0.10, -0.30, 0.0),
        BONE_SPINE: (0.10, -0.25, 0.0),
        BONE_CHEST: (0.15, -0.20, 0.0),
        BONE_UPPER_ARM_R: (1.20, -0.40, 0.50),
        BONE_FOREARM_R: (0.60, 0.0, 0.0),
        BONE_HAND_R: (0.30, 0.0, 0.0),
        BONE_UPPER_ARM_L: (-0.40, 0.30, -0.30),
        BONE_FOREARM_L: (0.80, 0.0, 0.0),
        BONE_THIGH_R: (0.50, -0.20, 0.0),
        BONE_CALF_R: (-0.30, 0.0, 0.0),
        BONE_THIGH_L: (-0.40, 0.20, 0.0),
        BONE_CALF_L: (0.50, 0.0, 0.0),
    },
    "Savunma / Siper (Shield Defend)": {
        BONE_ROOT: (0.15, 0.0, 0.0),
        BONE_CHEST: (0.10, 0.0, 0.0),
        BONE_UPPER_ARM_L: (0.70, 0.40, -0.40),
        BONE_FOREARM_L: (1.20, 0.0, 0.0),
        BONE_UPPER_ARM_R: (0.50, -0.30, 0.30),
        BONE_FOREARM_R: (1.00, 0.0, 0.0),
        BONE_THIGH_L: (0.40, 0.0, 0.0),
        BONE_CALF_L: (-0.50, 0.0, 0.0),
        BONE_THIGH_R: (-0.30, 0.0, 0.0),
        BONE_CALF_R: (0.40, 0.0, 0.0),
    },
    "Zıplama (Air Jump)": {
        BONE_ROOT: (-0.15, 0.0, 0.0),
        BONE_SPINE: (-0.10, 0.0, 0.0),
        BONE_UPPER_ARM_L: (1.40, 0.0, 0.30),
        BONE_FOREARM_L: (0.40, 0.0, 0.0),
        BONE_UPPER_ARM_R: (1.40, 0.0, -0.30),
        BONE_FOREARM_R: (0.40, 0.0, 0.0),
        BONE_THIGH_L: (0.60, 0.0, 0.20),
        BONE_CALF_L: (-1.10, 0.0, 0.0),
        BONE_THIGH_R: (0.50, 0.0, -0.20),
        BONE_CALF_R: (-1.00, 0.0, 0.0),
    },
    "Oturma (Sit)": {
        BONE_ROOT: (0.0, 0.0, 0.0),
        BONE_THIGH_L: (1.50, 0.0, 0.0),
        BONE_CALF_L: (-1.50, 0.0, 0.0),
        BONE_THIGH_R: (1.50, 0.0, 0.0),
        BONE_CALF_R: (-1.50, 0.0, 0.0),
        BONE_UPPER_ARM_L: (0.30, 0.0, 0.0),
        BONE_FOREARM_L: (0.50, 0.0, 0.0),
        BONE_UPPER_ARM_R: (0.30, 0.0, 0.0),
        BONE_FOREARM_R: (0.50, 0.0, 0.0),
    }
}
