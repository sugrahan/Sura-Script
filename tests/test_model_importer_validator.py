"""
Automated Unit Tests for SuraScript 3D Model Importer & 8-Point Validation Engine.
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import os
import sys
import tempfile
import unittest
import numpy as np

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from surascript.engine.model_importer import ModelImporterValidator, ValidationReport


class TestModelImporterValidator(unittest.TestCase):
    """Tests 8-point verification pipeline on OBJ, FBX, and VRM synthetic models."""

    def setUp(self):
        self.validator = ModelImporterValidator()

    def test_obj_validation_and_scale(self):
        # Create a synthetic OBJ file representing a 1.80m character
        obj_content = """# Sura Character Test OBJ
v -0.25 0.0 0.0
v 0.25 0.0 0.0
v 0.0 1.80 0.0
v -0.2 0.9 0.0
v 0.2 0.9 0.0
vn 0.0 0.0 1.0
vt 0.0 0.0
vt 1.0 0.0
vt 0.5 1.0
f 1/1/1 2/2/1 3/3/1
f 1/1/1 4/1/1 5/2/1
"""
        with tempfile.NamedTemporaryFile("w", suffix=".obj", delete=False, encoding="utf-8") as tmp:
            tmp.write(obj_content)
            tmp_path = tmp.name

        try:
            model, report = self.validator.validate_and_import(tmp_path)
            self.assertIsNotNone(model)
            self.assertTrue(report.valid)
            self.assertEqual(report.format, "OBJ")

            # 1. Mesh check
            self.assertEqual(report.mesh_check["total_vertices"], 5)
            self.assertEqual(report.mesh_check["total_triangles"], 2)
            self.assertEqual(report.mesh_check["status"], "PASS")

            # 7. Polygon check
            self.assertTrue(report.polygon_check["mobile_ready"])
            self.assertTrue(report.polygon_check["desktop_ready"])

            # 8. Scale check
            self.assertAlmostEqual(report.scale_check["model_height"], 1.80, places=2)
            self.assertAlmostEqual(report.scale_check["recommended_scale_to_175m"], 0.9722, places=2)
            self.assertEqual(report.scale_check["status"], "PASS")

        finally:
            if os.path.isfile(tmp_path):
                os.remove(tmp_path)

    def test_degenerate_triangles_detection(self):
        # OBJ with a degenerate face (indices 1 1 2)
        obj_content = """v 0 0 0
v 1 0 0
v 0 1 0
f 1 1 2
f 1 2 3
"""
        with tempfile.NamedTemporaryFile("w", suffix=".obj", delete=False) as tmp:
            tmp.write(obj_content)
            tmp_path = tmp.name

        try:
            model, report = self.validator.validate_and_import(tmp_path)
            self.assertIsNotNone(model)
            self.assertEqual(report.mesh_check["degenerate_triangles"], 1)
            self.assertTrue(any("degenerate" in w.lower() for w in report.warnings))
        finally:
            if os.path.isfile(tmp_path):
                os.remove(tmp_path)

    def test_fbx_mixamo_bone_mapping(self):
        # Synthetic ASCII FBX with Mixamo bones
        fbx_content = """; FBX 7.4.0 project file
Definitions: {
    Model: "Model::mixamorig:Hips", "Null" {
    }
    Model: "Model::mixamorig:Spine", "Null" {
    }
    Model: "Model::mixamorig:Head", "Null" {
    }
    Model: "Model::mixamorig:LeftArm", "Null" {
    }
    Model: "Model::mixamorig:RightArm", "Null" {
    }
    Model: "Model::mixamorig:LeftUpLeg", "Null" {
    }
    Model: "Model::mixamorig:RightUpLeg", "Null" {
    }
}
"""
        with tempfile.NamedTemporaryFile("w", suffix=".fbx", delete=False, encoding="utf-8") as tmp:
            tmp.write(fbx_content)
            tmp_path = tmp.name

        try:
            model, report = self.validator.validate_and_import(tmp_path)
            self.assertIsNotNone(model)
            self.assertEqual(report.format, "FBX")

            # Skeleton and bone mapping checks
            self.assertTrue(report.skeleton_check["has_skeleton"])
            self.assertEqual(report.skeleton_check["bone_count"], 7)

            self.assertTrue(report.bone_mapping_check["is_humanoid"])
            self.assertIn("mixamorig:Hips", report.bone_mapping_check["mapped_bones"])
            self.assertEqual(report.bone_mapping_check["mapped_bones"]["mixamorig:Hips"], "root")
            self.assertEqual(report.bone_mapping_check["mapped_bones"]["mixamorig:Head"], "head")
        finally:
            if os.path.isfile(tmp_path):
                os.remove(tmp_path)


if __name__ == "__main__":
    unittest.main()
