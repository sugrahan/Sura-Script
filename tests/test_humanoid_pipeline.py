"""
Automated Unit Tests for SuraScript Advanced Humanoid Pipeline.
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import os
import sys
import math
import unittest
import numpy as np

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from surascript.engine.humanoid import (
    HumanoidSkeleton,
    TwoBoneIKSolver,
    LookAtIKSolver,
    FacialBlendShapeManager,
    MeshOptimizer,
    HumanoidBoneMapper
)
from surascript.engine.suragl.model_loader import SubMesh


class TestHumanoidPipeline(unittest.TestCase):
    """Verifies all components of the humanoid character pipeline."""

    def test_humanoid_skeleton_hierarchy(self):
        skel = HumanoidSkeleton(character_height=1.80)
        self.assertEqual(len(skel.bones), 19)
        self.assertIn(HumanoidSkeleton.BONE_ROOT, skel.bones)
        self.assertIn(HumanoidSkeleton.BONE_HEAD, skel.bones)

        positions = skel.get_bone_positions()
        # Head should be near top of character height
        head_y = positions[HumanoidSkeleton.BONE_HEAD][1]
        self.assertGreater(head_y, 1.40)
        self.assertLessEqual(head_y, 1.90)

    def test_two_bone_ik_solver(self):
        root = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        target = np.array([0.0, 0.1, 0.2], dtype=np.float32)
        l1 = 0.45
        l2 = 0.45
        pole = np.array([0.0, 0.0, 1.0], dtype=np.float32)  # Knee bends forward

        mid_pos, end_pos = TwoBoneIKSolver.solve(root, target, l1, l2, pole)

        self.assertFalse(np.isnan(mid_pos).any())
        self.assertFalse(np.isnan(end_pos).any())

        # Mid pos must be forward (+Z) due to pole vector
        self.assertGreater(mid_pos[2], 0.0)

        # Distance between root and mid should equal l1
        dist1 = float(np.linalg.norm(mid_pos - root))
        self.assertAlmostEqual(dist1, l1, places=3)

        # Distance between mid and end should equal l2
        dist2 = float(np.linalg.norm(end_pos - mid_pos))
        self.assertAlmostEqual(dist2, l2, places=3)

    def test_look_at_ik_solver(self):
        head_pos = np.array([0.0, 1.65, 0.0], dtype=np.float32)
        head_fwd = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        target = np.array([1.0, 1.70, 2.0], dtype=np.float32)  # Target is to the right (+X) and forward (+Z)

        solver = LookAtIKSolver(max_yaw_deg=75.0, max_pitch_deg=45.0)
        result = solver.solve(head_pos, head_fwd, target)

        self.assertTrue(result["in_view"])
        self.assertGreater(result["total_yaw"], 0.0)  # Should yaw right
        self.assertAlmostEqual(result["neck"][0] + result["head"][0], result["total_yaw"], places=3)

    def test_facial_blend_shapes(self):
        mgr = FacialBlendShapeManager()
        self.assertEqual(mgr.get_weight("Joy"), 0.0)

        mgr.set_weight("Joy", 0.8)
        self.assertAlmostEqual(mgr.get_weight("Joy"), 0.8, places=3)

        # Preset test
        mgr.apply_preset("angry", intensity=1.0)
        self.assertEqual(mgr.get_weight("Joy"), 0.0)
        self.assertEqual(mgr.get_weight("Angry"), 1.0)

        # Deformation test
        base_verts = np.array([[0, 0, 0], [1, 1, 1]], dtype=np.float32)
        delta = np.array([[0, 0.1, 0], [0, 0.2, 0]], dtype=np.float32)
        mgr.register_delta("Angry", delta)

        deformed = mgr.evaluate_mesh(base_verts)
        self.assertAlmostEqual(deformed[0, 1], 0.1, places=3)
        self.assertAlmostEqual(deformed[1, 1], 1.2, places=3)

    def test_bone_mapper_various_standards(self):
        # Mixamo
        self.assertEqual(HumanoidBoneMapper.map_bone("mixamorig:Hips"), "root")
        self.assertEqual(HumanoidBoneMapper.map_bone("mixamorig:LeftArm"), "upper_arm_l")

        # VRoid / VRM
        self.assertEqual(HumanoidBoneMapper.map_bone("J_Bip_C_Head"), "head")
        self.assertEqual(HumanoidBoneMapper.map_bone("J_Bip_L_Foot"), "foot_l")

        # Blender Rigify
        self.assertEqual(HumanoidBoneMapper.map_bone("DEF-spine"), "spine")
        self.assertEqual(HumanoidBoneMapper.map_bone("DEF-thigh.L"), "thigh_l")

        # Unreal
        self.assertEqual(HumanoidBoneMapper.map_bone("pelvis"), "root")
        self.assertEqual(HumanoidBoneMapper.map_bone("upperarm_l"), "upper_arm_l")

    def test_mesh_optimizer_decimation_and_lods(self):
        # Create a simple grid of triangles
        vertices = np.array([
            [0, 0, 0], [1, 0, 0], [2, 0, 0],
            [0, 1, 0], [1, 1, 0], [2, 1, 0]
        ], dtype=np.float32)
        indices = np.array([
            0, 1, 3,  1, 4, 3,
            1, 2, 4,  2, 5, 4
        ], dtype=np.uint32)

        sm = SubMesh(name="TestGrid", vertices=vertices, indices=indices)
        lods = MeshOptimizer.generate_lods(sm, ratios=(1.0, 0.5, 0.25))

        self.assertIn("LOD0", lods)
        self.assertIn("LOD1", lods)
        self.assertIn("LOD2", lods)
        self.assertEqual(len(lods["LOD0"].indices), len(indices))


if __name__ == "__main__":
    unittest.main()
