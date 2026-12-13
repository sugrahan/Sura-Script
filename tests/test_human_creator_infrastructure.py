"""
Comprehensive Master Test Suite for SuraScript Professional Human Character Creation Infrastructure.
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import os
import sys
import unittest
import numpy as np

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from surascript.engine.npc3d.npc_appearance import (
    NPCAppearance, BodyMorphs, FaceMorphs, HairStyle, EyeStyle, OutfitStyle,
    HAIRSTYLE_PRESETS, OUTFIT_PRESETS, ANIME_HAIR_PALETTES, EYE_IRIS_PALETTES, SKIN_TONE_PALETTES
)
from surascript.engine.humanoid import (
    HumanoidSkeleton, TwoBoneIKSolver, LookAtIKSolver,
    FacialBlendShapeManager, MeshOptimizer, HumanoidBoneMapper
)
from surascript.engine.model_importer import ModelImporterValidator
from surascript.engine.external_bridges import (
    BlenderBridge, VRoidBridge, MakeHumanBridge, MixamoBridge
)
from surascript.engine.suragl.model_loader import SubMesh, MeshMaterial


class TestHumanCharacterInfrastructure(unittest.TestCase):
    """Verifies all components of the Human Character Creation Infrastructure."""

    def test_face_editor_parameters(self):
        face = FaceMorphs()
        self.assertTrue(hasattr(face, "head_width"))
        self.assertTrue(hasattr(face, "chin_length"))
        self.assertTrue(hasattr(face, "chin_width"))
        self.assertTrue(hasattr(face, "cheek_fullness"))
        self.assertTrue(hasattr(face, "eye_size"))
        self.assertTrue(hasattr(face, "eye_spacing"))
        self.assertTrue(hasattr(face, "nose_height"))
        self.assertTrue(hasattr(face, "nose_size"))
        self.assertTrue(hasattr(face, "mouth_width"))
        self.assertTrue(hasattr(face, "lip_thickness"))
        self.assertTrue(hasattr(face, "ear_size"))
        self.assertTrue(hasattr(face, "ear_pointiness"))

        # Test value clamping
        face.from_dict({"chin_length": 1.5, "eye_size": -0.5})
        self.assertEqual(face.chin_length, 1.0)
        self.assertEqual(face.eye_size, 0.0)

    def test_body_editor_parameters(self):
        body = BodyMorphs()
        self.assertTrue(hasattr(body, "height"))
        self.assertTrue(hasattr(body, "head_ratio"))
        self.assertTrue(hasattr(body, "shoulder_width"))
        self.assertTrue(hasattr(body, "chest_size"))
        self.assertTrue(hasattr(body, "waist_size"))
        self.assertTrue(hasattr(body, "hip_size"))
        self.assertTrue(hasattr(body, "arm_length"))
        self.assertTrue(hasattr(body, "leg_length"))
        self.assertTrue(hasattr(body, "muscularity"))
        self.assertTrue(hasattr(body, "weight_body"))

    def test_hair_editor_and_ahoge(self):
        hair = HairStyle()
        self.assertTrue(hasattr(hair, "preset_id"))
        self.assertTrue(hasattr(hair, "hair_length"))
        self.assertTrue(hasattr(hair, "hair_volume"))
        self.assertTrue(hasattr(hair, "curliness"))
        self.assertTrue(hasattr(hair, "has_ahoge"))
        self.assertTrue(hasattr(hair, "ahoge_size"))
        self.assertTrue(hasattr(hair, "color_base"))
        self.assertTrue(hasattr(hair, "color_shadow"))
        self.assertTrue(hasattr(hair, "color_highlight"))
        self.assertGreaterEqual(len(HAIRSTYLE_PRESETS), 12)

    def test_eye_editor_and_heterochromia(self):
        app = NPCAppearance()
        self.assertFalse(app.heterochromia_enabled)
        app.heterochromia_enabled = True
        app.heterochromia_right_color = "#eab308"
        d = app.to_dict()
        self.assertTrue(d["heterochromia_enabled"])
        self.assertEqual(d["heterochromia_right_color"], "#eab308")

        app2 = NPCAppearance()
        app2.from_dict(d)
        self.assertTrue(app2.heterochromia_enabled)
        self.assertEqual(app2.heterochromia_right_color, "#eab308")

    def test_skin_texture_editor_parameters(self):
        app = NPCAppearance()
        self.assertTrue(hasattr(app, "skin_melanin"))
        self.assertTrue(hasattr(app, "skin_roughness"))
        self.assertTrue(hasattr(app, "blush_intensity"))
        self.assertTrue(hasattr(app, "lip_gloss_intensity"))
        self.assertTrue(hasattr(app, "has_freckles"))
        self.assertGreaterEqual(len(SKIN_TONE_PALETTES), 10)

    def test_clothing_editor_presets(self):
        self.assertGreaterEqual(len(OUTFIT_PRESETS), 12)
        categories = {o["category"] for o in OUTFIT_PRESETS}
        self.assertIn("modern", categories)
        self.assertIn("fantasy", categories)
        self.assertIn("scifi", categories)

    def test_facial_expression_editor_blend_shapes(self):
        app = NPCAppearance()
        self.assertIn("Joy", app.expressions)
        self.assertIn("Angry", app.expressions)
        self.assertIn("Sorrow", app.expressions)
        self.assertIn("Blink", app.expressions)
        self.assertIn("Viseme_A", app.expressions)

        app.expressions["Joy"] = 0.85
        d = app.to_dict()
        self.assertAlmostEqual(d["expressions"]["Joy"], 0.85, places=2)

    def test_character_proportions_presets(self):
        app = NPCAppearance()
        self.assertEqual(app.proportions_preset, "anime_6")
        app.proportions_preset = "chibi_3"
        d = app.to_dict()
        self.assertEqual(d["proportions_preset"], "chibi_3")

    def test_humanoid_skeleton_and_bone_mapper(self):
        skel = HumanoidSkeleton(1.75)
        self.assertIn("head", skel.bones)
        self.assertIn("root", skel.bones)

        mapped, unmapped, cov = HumanoidBoneMapper.map_skeleton([
            "mixamorig:Hips", "mixamorig:Spine", "mixamorig:Head",
            "mixamorig:LeftArm", "mixamorig:RightArm",
            "mixamorig:LeftUpLeg", "mixamorig:RightUpLeg"
        ])
        self.assertIn("mixamorig:Hips", mapped)
        self.assertEqual(mapped["mixamorig:Hips"], "root")
        self.assertGreater(cov, 30.0)

    def test_two_bone_ik_and_look_at(self):
        # Two-Bone Leg IK
        mid, end = TwoBoneIKSolver.solve(
            np.array([0, 1.0, 0]), np.array([0, 0.1, 0.2]), 0.45, 0.45, np.array([0, 0, 1])
        )
        self.assertGreater(mid[2], 0.0)

        # Look-At IK
        solver = LookAtIKSolver()
        res = solver.solve(np.array([0, 1.6, 0]), np.array([0, 0, 1]), np.array([0.5, 1.6, 1.5]))
        self.assertTrue(res["in_view"])
        self.assertGreater(res["total_yaw"], 0.0)

    def test_mesh_optimizer_decimation(self):
        # 4-quad grid (8 triangles)
        verts = np.array([
            [0, 0, 0], [1, 0, 0], [2, 0, 0],
            [0, 1, 0], [1, 1, 0], [2, 1, 0],
            [0, 2, 0], [1, 2, 0], [2, 2, 0]
        ], dtype=np.float32)
        indices = np.array([
            0, 1, 3,  1, 4, 3,
            1, 2, 4,  2, 5, 4,
            3, 4, 6,  4, 7, 6,
            4, 5, 7,  5, 8, 7
        ], dtype=np.uint32)
        sm = SubMesh(name="TestQuadGrid", vertices=verts, indices=indices)
        lods = MeshOptimizer.generate_lods(sm)
        self.assertEqual(len(lods), 3)
        self.assertIn("LOD0", lods)
        self.assertIn("LOD1", lods)
        self.assertIn("LOD2", lods)

    def test_external_bridges_status(self):
        b_blender = BlenderBridge()
        self.assertEqual(b_blender.get_status_report()["name"], "Blender")

        b_vroid = VRoidBridge()
        self.assertEqual(b_vroid.get_status_report()["name"], "VRoid Studio")

        b_mh = MakeHumanBridge()
        self.assertEqual(b_mh.get_status_report()["name"], "MakeHuman")

        b_mix = MixamoBridge()
        self.assertEqual(b_mix.get_status_report()["name"], "Mixamo")


if __name__ == "__main__":
    unittest.main()
