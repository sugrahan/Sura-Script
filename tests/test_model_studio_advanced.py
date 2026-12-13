"""
Unit Test Suite for SuraScript Standalone 3D Modeling, Substance Painting, 
1-Click Auto-Rigging, and 3-Mode Animation Studio.
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import os
import math
import tempfile
import unittest
import numpy as np

from surascript.editor.sculpt_engine import (
    BRUSH_PUSH_PULL, BRUSH_GRAB, BRUSH_SMOOTH, BRUSH_INFLATE, BRUSH_FLATTEN, BRUSH_PINCH,
    apply_sculpt_brush, create_primitive_mesh, create_primitive_cube,
    create_primitive_uv_sphere, create_primitive_cylinder, create_primitive_humanoid_base
)
from surascript.editor.texture_paint_engine import (
    SubstancePainterEngine, TexturePaintCanvas, TexturePaintLayer,
    TOOL_BRUSH, TOOL_ERASER, BLEND_NORMAL, BLEND_MULTIPLY, BLEND_SCREEN
)
from surascript.editor.rigging_engine import (
    Bone, Skeleton, create_auto_rig_biped, create_auto_rig_quadruped,
    compute_auto_skin_weights, deform_mesh_linear_blend, POSE_PRESETS
)
from surascript.editor.animation_modes import (
    AnimationStudioController, MODE_TIMELINE, MODE_DRAW_CARTOONS, MODE_FRAME_BY_FRAME
)


class TestSculptEngine(unittest.TestCase):
    """Verifies procedural primitives and 3D digital clay sculpt brushes."""

    def test_primitives_generation(self):
        # 1. Cube
        cv, cn, cuv, cidx = create_primitive_cube(size=1.0, subdivisions=2)
        self.assertGreater(len(cv), 0)
        self.assertEqual(len(cv), len(cn))
        self.assertEqual(len(cv), len(cuv))
        self.assertEqual(len(cidx) % 3, 0)

        # 2. UV Sphere
        sv, sn, suv, sidx = create_primitive_uv_sphere(radius=1.0, rings=16, sectors=16)
        self.assertGreater(len(sv), 0)

        # 3. Cylinder
        yv, yn, yuv, yidx = create_primitive_cylinder(radius=0.5, height=2.0)
        self.assertGreater(len(yv), 0)

        # 4. Humanoid Base Character
        hv, hn, huv, hidx = create_primitive_humanoid_base()
        self.assertGreater(len(hv), 100)
        self.assertGreater(len(hidx), 100)

    def test_sculpt_brushes(self):
        v, n, uv, idx = create_primitive_cube(size=2.0, subdivisions=3)
        hit_pt = np.array([0.0, 1.0, 0.0], dtype=np.float32)

        # Push / Extrude
        v_push, n_push = apply_sculpt_brush(v, n, hit_pt, BRUSH_PUSH_PULL, radius=0.8, strength=0.4, direction=1.0)
        self.assertEqual(v_push.shape, v.shape)
        # Verify deformation happened
        diff = np.linalg.norm(v_push - v)
        self.assertGreater(diff, 1e-4)

        # Smooth Brush
        v_smooth, _ = apply_sculpt_brush(v_push, n_push, hit_pt, BRUSH_SMOOTH, radius=0.8, strength=0.5)
        self.assertEqual(v_smooth.shape, v.shape)

        # Inflate Brush
        v_inf, _ = apply_sculpt_brush(v, n, hit_pt, BRUSH_INFLATE, radius=0.8, strength=0.5)
        self.assertEqual(v_inf.shape, v.shape)

        # Mirror X Symmetry (Hit at Top Face X=+0.5, Y=+1.0)
        v_sym, _ = apply_sculpt_brush(v, n, np.array([0.5, 1.0, 0.0], dtype=np.float32), BRUSH_PUSH_PULL, radius=0.6, mirror_x=True)
        # Both positive X and negative X should be modified
        pos_moved = np.any(np.abs(v_sym[v[:, 0] > 0.2] - v[v[:, 0] > 0.2]) > 1e-4)
        neg_moved = np.any(np.abs(v_sym[v[:, 0] < -0.2] - v[v[:, 0] < -0.2]) > 1e-4)
        self.assertTrue(pos_moved and neg_moved)


class TestSubstancePainterEngine(unittest.TestCase):
    """Verifies multi-layer stack and PBR texture maps painting/export."""

    def test_layers_and_compositing(self):
        engine = SubstancePainterEngine(256, 256)
        self.assertEqual(len(engine.layers), 1)

        # Add detail layer
        layer2 = engine.add_layer("Decal_Layer", blend_mode=BLEND_MULTIPLY, opacity=0.8)
        self.assertEqual(len(engine.layers), 2)
        self.assertEqual(engine.active_layer, layer2)

        # Paint UV strokes
        engine.color = (255, 0, 0, 255)
        engine.paint_uv_stroke(0.5, 0.5)

        composite = engine.get_composite_albedo()
        self.assertEqual(composite.size, (256, 256))

    def test_export_pbr_maps(self):
        engine = SubstancePainterEngine(128, 128)
        engine.paint_uv_stroke(0.5, 0.5)
        with tempfile.TemporaryDirectory() as tmp_dir:
            res = engine.export_pbr_maps(tmp_dir, "test_hero")
            self.assertIn("albedo", res)
            self.assertIn("normal", res)
            self.assertIn("roughness", res)
            self.assertIn("metallic", res)
            for path in res.values():
                self.assertTrue(os.path.isfile(path))


class TestRiggingAndSkinningEngine(unittest.TestCase):
    """Verifies 1-Click Auto-Rigging, automatic distance skinning, and LBS deformation."""

    def test_auto_rig_biped(self):
        v, n, uv, idx = create_primitive_humanoid_base()
        b_min = np.min(v, axis=0)
        b_max = np.max(v, axis=0)

        rig = create_auto_rig_biped(b_min, b_max)
        self.assertGreater(len(rig.bones), 15)
        self.assertIn("root", rig.bones)
        self.assertIn("spine", rig.bones)
        self.assertIn("head", rig.bones)
        self.assertIn("hand_l", rig.bones)
        self.assertIn("foot_r", rig.bones)

        # Test Automatic Skinning (Zero manual weight painting!)
        b_idx, b_weights = compute_auto_skin_weights(v, rig, max_influences=4)
        self.assertEqual(b_weights.shape, (len(v), 4))
        # Every vertex weights must sum to 1.0
        np.testing.assert_allclose(np.sum(b_weights, axis=1), 1.0, rtol=1e-4)

        # Test Linear Blend Skinning Deformation with Run Pose
        rig.apply_pose_dict(POSE_PRESETS["Koşu (Run Sprint)"])
        v_deformed = deform_mesh_linear_blend(v, b_idx, b_weights, rig)
        self.assertEqual(v_deformed.shape, v.shape)
        # Character must have moved
        diff = np.linalg.norm(v_deformed - v)
        self.assertGreater(diff, 0.1)

    def test_auto_rig_quadruped(self):
        rig = create_auto_rig_quadruped(np.array([-1, 0, -2]), np.array([1, 1.5, 2]))
        self.assertGreater(len(rig.bones), 8)


class TestAnimationModes(unittest.TestCase):
    """Verifies the 3 selectable animation workflows."""

    def test_timeline_mode(self):
        ctrl = AnimationStudioController()
        ctrl.set_mode(MODE_TIMELINE)
        ctrl.add_timeline_keyframe(0.0, {"head": (0.0, 0.0, 0.0)})
        ctrl.add_timeline_keyframe(1.0, {"head": (1.0, 0.0, 0.0)})

        # Evaluate at midway (0.5s)
        pose = ctrl.evaluate_timeline(0.5)
        self.assertIn("head", pose)
        # Should be between 0.0 and 1.0
        self.assertAlmostEqual(pose["head"][0], 0.5, places=1)

    def test_draw_cartoons_2_mode(self):
        ctrl = AnimationStudioController()
        ctrl.set_mode(MODE_DRAW_CARTOONS)
        ctrl.add_dc2_pose("Pose_A", {"arm_r": (0.0, 0.0, 0.0)}, hold=0.2, trans=0.2)
        ctrl.add_dc2_pose("Pose_B", {"arm_r": (1.2, 0.0, 0.0)}, hold=0.2, trans=0.2)

        # Inbetween evaluation with auto-tweening
        pose, ghost = ctrl.evaluate_draw_cartoons(0.3)
        self.assertIn("arm_r", pose)
        self.assertGreater(pose["arm_r"][0], 0.1)

    def test_frame_by_frame_mode(self):
        ctrl = AnimationStudioController()
        ctrl.set_mode(MODE_FRAME_BY_FRAME)
        ctrl.fbf_fps = 12
        ctrl.add_fbf_frame({"root": (0.0, 0.0, 0.0)})
        ctrl.add_fbf_frame({"root": (0.0, 0.5, 0.0)})
        ctrl.duplicate_active_fbf_frame()

        self.assertEqual(len(ctrl.fbf_frames), 3)


if __name__ == "__main__":
    unittest.main()
