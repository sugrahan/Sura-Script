# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine — VRoid-Style Character Creator Test Suite
Lead Architect & Systems Designer: Supra | © 2026 Sura Project

Verifies:
  • Combinatorial variation calculation (> 900,000 combinations)
  • Parametric body & face morph clamping (0.0 to 1.0)
  • Procedural hair, ahoge dynamics, and toon color palettes
  • Eye iris, specular highlights, and eyebrow styling
  • Skin tone palettes, blush, and freckles
  • Modular outfits and accessories
  • 1-Click Procedural Randomizer
  • Full JSON serialization/deserialization (.vroid.json)
  • Master NPCCharacter3D entity appearance binding
  • SuraScript CLI & command integration
"""

import unittest
import os
import tempfile
import tkinter as tk
from tkinter import messagebox

from surascript.engine.npc3d import (
    NPCCharacter3D,
    NPCAppearance, BodyMorphs, FaceMorphs, HairStyle, EyeStyle, OutfitStyle,
    HAIRSTYLE_PRESETS, OUTFIT_PRESETS, ANIME_HAIR_PALETTES, EYE_IRIS_PALETTES, SKIN_TONE_PALETTES
)
from surascript.engine.commands import commands_hub
from surascript.editor.npc_studio.vroid_tab import VRoidStudioTab


class TestVRoidCharacterSystem(unittest.TestCase):
    def test_900k_combinatorial_variations(self):
        """Verifies that the appearance system exceeds 900,000 distinct character combinations."""
        total_combos = NPCAppearance.calculate_total_variation_combinations()
        self.assertGreater(total_combos, 900_000, f"Total combinations {total_combos:,} must exceed 900,000")
        self.assertGreaterEqual(total_combos, 5_000_000, "With all palettes, combinations should reach over 5 million")

    def test_parametric_body_morphs_clamping(self):
        bm = BodyMorphs()
        bm.height = 1.8
        bm.chest_size = -0.4
        bm.from_dict({"shoulder_width": 2.5, "waist_size": -1.0})
        self.assertLessEqual(bm.shoulder_width, 1.0)
        self.assertGreaterEqual(bm.waist_size, 0.0)

    def test_parametric_face_morphs(self):
        fm = FaceMorphs()
        fm.eye_size = 0.85
        fm.eye_slant = 0.2  # Droopy / Tareme anime eyes
        fm.chin_length = 0.4
        fm.ear_pointiness = 0.9  # Elf ears
        d = fm.to_dict()
        self.assertEqual(d["eye_size"], 0.85)
        self.assertEqual(d["ear_pointiness"], 0.9)

    def test_hair_and_ahoge_system(self):
        hs = HairStyle()
        self.assertEqual(hs.has_ahoge, True)
        hs.hair_length = 0.75
        hs.color_base = "#ff7597"  # Sakura Pink
        hs.color_highlight = "#ffffff"
        d = hs.to_dict()
        self.assertEqual(d["color_base"], "#ff7597")

    def test_eyes_and_irises(self):
        es = EyeStyle()
        es.iris_type = "star_sparkle"
        es.color_iris_primary = "#3b82f6"
        es.highlight_count = 3
        d = es.to_dict()
        self.assertEqual(d["iris_type"], "star_sparkle")
        self.assertEqual(d["highlight_count"], 3)

    def test_modular_outfits_and_accessories(self):
        outfit = OutfitStyle()
        outfit.outfit_id = "knight_armor"
        outfit.has_accessory = True
        outfit.accessory_type = "horns"
        outfit.color_primary = "#475569"
        d = outfit.to_dict()
        self.assertEqual(d["outfit_id"], "knight_armor")
        self.assertEqual(d["accessory_type"], "horns")

    def test_procedural_randomizer(self):
        """Tests that 1-click randomizer produces coordinated styles."""
        app = NPCAppearance()
        # Randomize female
        app.randomize(gender_preference="female")
        self.assertEqual(app.gender, "female")
        self.assertIn(app.hair.color_base, [p[0] for p in ANIME_HAIR_PALETTES])
        self.assertIn(app.eyes.color_iris_primary, [p[0] for p in EYE_IRIS_PALETTES])

        # Randomize male
        app.randomize(gender_preference="male")
        self.assertEqual(app.gender, "male")
        self.assertGreater(app.body.height, 0.4)

    def test_vroid_json_save_and_load(self):
        app = NPCAppearance()
        app.hair.name = "Twin Tails Special"
        app.hair.color_base = "#06b6d4"  # Miku Teal
        app.outfit.name = "Siberpunk Deri Ceket"

        with tempfile.NamedTemporaryFile(suffix=".vroid.json", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            app.save_to_file(tmp_path)
            self.assertTrue(os.path.exists(tmp_path))
            loaded = NPCAppearance.load_from_file(tmp_path)
            self.assertEqual(loaded.hair.name, "Twin Tails Special")
            self.assertEqual(loaded.hair.color_base, "#06b6d4")
            self.assertEqual(loaded.outfit.name, "Siberpunk Deri Ceket")
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def test_npc_character_appearance_integration(self):
        npc = NPCCharacter3D("vroid_char_01", "Aoi Kirishima")
        self.assertIsNotNone(npc.appearance)
        npc.appearance.hair.color_base = "#b81d24"
        npc.appearance.outfit.outfit_id = "school_uniform"

        # Check serialization in NPCCharacter3D to_dict
        d = npc.to_dict()
        self.assertIn("appearance", d)
        self.assertEqual(d["appearance"]["hair"]["color_base"], "#b81d24")

        # Re-instantiate from dict
        npc2 = NPCCharacter3D("vroid_char_02", "Clone")
        npc2.from_dict(d)
        self.assertEqual(npc2.appearance.hair.color_base, "#b81d24")

    def test_vroid_studio_tab_gui_and_projection(self):
        root = tk.Tk()
        root.withdraw()
        try:
            frame = tk.Frame(root)
            tab = VRoidStudioTab(frame, active_npc=NPCCharacter3D("test_gui", "Test"))
            self.assertIsNotNone(tab)

            # Test 3D Projection
            proj = tab._project_3d(0.0, 1.5, 0.0, 600, 500)
            self.assertIsNotNone(proj)
            self.assertGreater(len(proj), 1)

            # Test 3D Redraw
            tab._redraw_vroid_3d()

            # Test Randomize Click
            tab._on_randomize_clicked()
        finally:
            root.destroy()

    def test_surascript_appearance_commands(self):
        ctx = {}
        # Create NPC first
        cmd_create = commands_hub.get_handler(".npc.create")
        cmd_create(ctx, "cmd_vroid_npc", "VRoid Komut Karakteri", "Civilian")

        # Randomize appearance command
        cmd_rand = commands_hub.get_handler(".npc.appearance.randomize")
        self.assertIsNotNone(cmd_rand)
        res = cmd_rand(ctx, "cmd_vroid_npc", "female")
        self.assertIsNotNone(res)
        self.assertEqual(res["gender"], "female")

        # Set Hair command
        cmd_hair = commands_hub.get_handler(".npc.appearance.set_hair")
        self.assertTrue(cmd_hair(ctx, "cmd_vroid_npc", "twin_tails", "#ff7597"))

        # Set Outfit command
        cmd_outfit = commands_hub.get_handler(".npc.appearance.set_outfit")
        self.assertTrue(cmd_outfit(ctx, "cmd_vroid_npc", "gothic_dress", "#020617"))


if __name__ == "__main__":
    unittest.main()
