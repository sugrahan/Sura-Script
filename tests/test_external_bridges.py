"""
Automated Unit Tests for SuraScript External 3D Software Bridges.
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import os
import sys
import json
import struct
import tempfile
import unittest

# Ensure project root in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from surascript.engine.external_bridges import (
    BlenderBridge,
    VRoidBridge,
    MakeHumanBridge,
    MixamoBridge
)


class TestExternalBridges(unittest.TestCase):
    """Verifies all external 3D software bridges, detection, and parsers."""

    def test_blender_bridge_status(self):
        bridge = BlenderBridge()
        report = bridge.get_status_report()
        self.assertEqual(report["name"], "Blender")
        self.assertIn("official_url", report)
        self.assertIn("winget_id", report)
        self.assertEqual(report["winget_id"], "BlenderFoundation.Blender")
        if not bridge.is_installed:
            self.assertIn("Blender not found", bridge.get_version())

    def test_makehuman_bridge_bone_mapping(self):
        bridge = MakeHumanBridge()
        report = bridge.get_status_report()
        self.assertEqual(report["name"], "MakeHuman")
        self.assertIn("official_url", report)

        # Test bone mapping
        self.assertEqual(bridge.map_bone_name("hips"), "root")
        self.assertEqual(bridge.map_bone_name("spine03"), "chest")
        self.assertEqual(bridge.map_bone_name("head"), "head")
        self.assertEqual(bridge.map_bone_name("upperarm_l"), "upper_arm_l")
        self.assertEqual(bridge.map_bone_name("thigh_r"), "thigh_r")
        self.assertIsNone(bridge.map_bone_name("unknown_nonexistent_bone"))

    def test_mixamo_bridge_mapping_and_detection(self):
        report = MixamoBridge.get_status_report()
        self.assertEqual(report["name"], "Mixamo")
        self.assertTrue(report["installed"])  # Cloud service

        # Clean bone name
        self.assertEqual(MixamoBridge.clean_bone_name("mixamorig:Hips"), "hips")
        self.assertEqual(MixamoBridge.clean_bone_name("mixamorig1:LeftArm"), "leftarm")
        self.assertEqual(MixamoBridge.clean_bone_name("bip01_head"), "head")

        # Map bone name
        self.assertEqual(MixamoBridge.map_bone_name("mixamorig:Hips"), "root")
        self.assertEqual(MixamoBridge.map_bone_name("mixamorig:Spine2"), "chest")
        self.assertEqual(MixamoBridge.map_bone_name("mixamorig:LeftShoulder"), "shoulder_l")
        self.assertEqual(MixamoBridge.map_bone_name("mixamorig:RightFoot"), "foot_r")

        # Rig detection
        mixamo_skeleton = [
            "mixamorig:Hips", "mixamorig:Spine", "mixamorig:Spine1", "mixamorig:Neck",
            "mixamorig:Head", "mixamorig:LeftArm", "mixamorig:RightArm"
        ]
        self.assertTrue(MixamoBridge.is_mixamo_rig(mixamo_skeleton))

        random_skeleton = ["prop_wheel_01", "exhaust_pipe", "steering_column"]
        self.assertFalse(MixamoBridge.is_mixamo_rig(random_skeleton))

    def test_vroid_bridge_vrm_parser(self):
        bridge = VRoidBridge()
        report = bridge.get_status_report()
        self.assertEqual(report["name"], "VRoid Studio")
        self.assertIn("winget_id", report)
        self.assertEqual(report["winget_id"], "pixivInc.VRoidStudio")

        # Synthesize a minimal valid VRM (GLB container with VRM JSON extension)
        vrm_gltf = {
            "asset": {"version": "2.0", "generator": "VRoid-Test"},
            "nodes": [
                {"name": "RootNode"},
                {"name": "J_Bip_C_Hips"},
                {"name": "J_Bip_C_Head"}
            ],
            "meshes": [],
            "extensions": {
                "VRM": {
                    "meta": {
                        "title": "SuraTestAvatar",
                        "author": "Supra"
                    },
                    "humanoid": {
                        "humanBones": [
                            {"bone": "hips", "node": 1},
                            {"bone": "head", "node": 2}
                        ]
                    },
                    "blendShapeMaster": {
                        "blendShapeGroups": [
                            {"name": "Joy"},
                            {"name": "Angry"},
                            {"name": "Blink"}
                        ]
                    }
                }
            }
        }

        json_bytes = json.dumps(vrm_gltf).encode("utf-8")
        # Pad to 4-byte boundary
        padding = (4 - (len(json_bytes) % 4)) % 4
        json_bytes += b" " * padding

        header = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(json_bytes))
        chunk_header = struct.pack("<II", len(json_bytes), 0x4E4F534A)  # "JSON"

        with tempfile.NamedTemporaryFile("wb", suffix=".vrm", delete=False) as tmp:
            tmp.write(header)
            tmp.write(chunk_header)
            tmp.write(json_bytes)
            tmp_path = tmp.name

        try:
            meta = bridge.parse_vrm_metadata(tmp_path)
            self.assertEqual(meta["title"], "SuraTestAvatar")
            self.assertEqual(meta["author"], "Supra")
            self.assertEqual(meta["vrm_version"], "0.x")
            self.assertEqual(meta["bones"].get("hips"), "J_Bip_C_Hips")
            self.assertEqual(meta["bones"].get("head"), "J_Bip_C_Head")
            self.assertIn("Joy", meta["blend_shapes"])
            self.assertIn("Blink", meta["blend_shapes"])
        finally:
            if os.path.isfile(tmp_path):
                os.remove(tmp_path)


if __name__ == "__main__":
    unittest.main()
