# -*- coding: utf-8 -*-
"""
Unit & Integration Tests for SuraScript World Building & Map Maker Studio (2D + 3D).
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import os
import shutil
import tempfile
import unittest
from unittest.mock import patch
import tkinter as tk

from surascript.engine.world_builder_core import (
    World2DProject,
    Level2D,
    World3DProject,
    TerrainHeightmap3D,
)
from surascript.engine.sura_intelligence import sura_intelligence
from surascript.engine.commands import commands_hub
from surascript.engine.asset_engine import AssetEngine
from surascript.engine.gameplay_engine import GameplayEngine
from surascript.engine.enemy_engine import EnemyEngine
from surascript.engine.suragl.suragl_engine import SuraGLFallbackEngine
from surascript.editor.world_builder_studio import SuraWorldBuilderStudio
from surascript.editor.code_editor import SuraScriptCodeEditor


class TestWorldBuilder(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        if os.path.isdir(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_1_2d_painting_tools_autotile_and_undo_redo(self):
        proj = World2DProject("Test2D")
        proj.active_level.cols = 20
        proj.active_level.rows = 15

        # Brush + Line + Rect + Flood Fill + Undo/Redo
        proj.push_undo()
        proj.paint_rect("Walls", 0, 0, 19, 14, 1, filled=False)
        self.assertEqual(proj.active_level.get_layer("Walls").get_cell(0, 0), 1)
        self.assertEqual(proj.active_level.get_layer("Walls").get_cell(5, 5), 0)

        # Autotile bitmask at top-left corner: only East (2) and South (4) neighbors match -> mask16 = 6
        mask16 = proj.compute_autotile_mask("Walls", 0, 0, mode="mask16")
        self.assertEqual(mask16, 6)

        proj.push_undo()
        filled = proj.flood_fill("Ground", 5, 5, 3)  # grass everywhere on Ground
        self.assertEqual(filled, 20 * 15)

        proj.push_undo()
        lined = proj.paint_line("Walls", 2, 2, 6, 2, 1)
        self.assertEqual(lined, 5)

        # Undo line
        self.assertTrue(proj.undo())
        self.assertEqual(proj.active_level.get_layer("Walls").get_cell(4, 2), 0)
        # Redo line
        self.assertTrue(proj.redo())
        self.assertEqual(proj.active_level.get_layer("Walls").get_cell(4, 2), 1)

    def test_2_2d_procgen_astar_and_valid_surascript_export(self):
        proj = World2DProject("DungeonTest")
        for preset in ("bsp_dungeon", "cave", "island", "platformer"):
            proj.generate_procedural(preset, seed=123)
            self.assertGreater(len(proj.active_level.to_ascii_lines()), 10)

        # Test A* connectivity on open room
        proj.active_level = Level2D("open_room", "Açık Oda", cols=16, rows=12)
        proj.levels = [proj.active_level]
        proj.paint_rect("Walls", 0, 0, 15, 11, 1, filled=False)
        proj.place_entity("PlayerStart", 2, 2)
        proj.place_entity("Chest", 12, 9)
        ok_rep = proj.validate_astar_connectivity()
        self.assertTrue(ok_rep["ok"], ok_rep["message"])
        self.assertEqual(len(ok_rep["paths"]), 1)

        # Wall off the chest -> A* should detect unreachable target
        proj.paint_line("Walls", 10, 1, 10, 10, 1)
        blocked_rep = proj.validate_astar_connectivity()
        self.assertFalse(blocked_rep["ok"])

        # Export JSON & PNG & SuraScript
        json_path = os.path.join(self.temp_dir, "map.sworld.json")
        png_path = os.path.join(self.temp_dir, "map.png")
        proj.save_json(json_path)
        proj.export_png(png_path)
        self.assertTrue(os.path.isfile(json_path))
        self.assertTrue(os.path.isfile(png_path))

        loaded = World2DProject.load_json(json_path)
        self.assertEqual(loaded.name, "DungeonTest")

        code = proj.export_surascript()
        analysis = sura_intelligence.analyze(code, use_cache=False)
        self.assertEqual(
            len(analysis.unknown_commands), 0,
            f"Exported 2D code contains unknown commands: {[u.title for u in analysis.unknown_commands]}"
        )

    def test_3_3d_terrain_sculpt_foliage_obj_and_surascript_export(self):
        w3d = World3DProject("Highlands", cols=24, rows=24)
        h_before = w3d.terrain.get_height_at(0.0, 0.0)

        # Sculpt raise -> flatten -> smooth -> erosion -> hole
        w3d.push_undo()
        w3d.terrain.apply_brush(0.0, 0.0, "raise", radius=6.0, strength=2.5)
        self.assertGreater(w3d.terrain.get_height_at(0.0, 0.0), h_before)

        w3d.terrain.apply_brush(4.0, 4.0, "noise", radius=8.0, strength=1.2)
        w3d.terrain.apply_brush(0.0, 0.0, "erosion", radius=8.0, strength=1.0)
        w3d.terrain.apply_brush(2.0, 2.0, "splat", radius=5.0, splat_id=3)
        w3d.terrain.apply_brush(-10.0, -10.0, "hole", radius=2.5)

        self.assertTrue(w3d.undo())
        self.assertAlmostEqual(w3d.terrain.get_height_at(0.0, 0.0), h_before, places=3)
        self.assertTrue(w3d.redo())

        # Procedural terrain & foliage scatter
        w3d.terrain.generate_preset("archipelago_island", water_level=0.0, seed=99)
        w3d.place_object("player_spawn", 0.0, 0.0)
        w3d.place_object("house", 3.3, 3.3, snap=True)
        w3d.place_object("npc_spawn", 4.0, 2.0, props={"name": "Bilge", "template": "Civilian"})
        w3d.scatter_foliage(0.0, 0.0, radius=14.0, kind="tree_pine", count=6, seed=11)
        self.assertGreaterEqual(len(w3d.objects), 3)

        # Exports: .sworld3d.json, .obj, heightmap .png, SuraScript .ss
        json3d = os.path.join(self.temp_dir, "world3d.sworld3d.json")
        obj_path = os.path.join(self.temp_dir, "terrain.obj")
        hpng_path = os.path.join(self.temp_dir, "height.png")
        w3d.save_json(json3d)
        w3d.terrain.export_obj(obj_path)
        w3d.terrain.export_heightmap_png(hpng_path)
        self.assertTrue(os.path.isfile(json3d))
        self.assertTrue(os.path.isfile(obj_path))
        self.assertTrue(os.path.isfile(hpng_path))

        with open(obj_path, "r", encoding="utf-8") as f:
            obj_text = f.read()
        self.assertIn("v ", obj_text)
        self.assertIn("f ", obj_text)

        loaded3d = World3DProject.load_json(json3d)
        self.assertEqual(loaded3d.name, "Highlands")
        self.assertEqual(len(loaded3d.objects), len(w3d.objects))

        code3d = w3d.export_surascript(terrain_obj_path=obj_path)
        analysis3d = sura_intelligence.analyze(code3d, use_cache=False)
        self.assertEqual(
            len(analysis3d.unknown_commands), 0,
            f"Exported 3D code contains unknown commands: {[u.title for u in analysis3d.unknown_commands]}"
        )

    def test_4_runtime_world_commands_execution(self):
        # Save both 2D and 3D worlds and load them through official commands_hub
        w2d = World2DProject("Runtime2D")
        w2d.generate_procedural("island", seed=5)
        p2d = os.path.join(self.temp_dir, "rt2d.sworld.json")
        w2d.save_json(p2d)

        w3d = World3DProject("Runtime3D", cols=16, rows=16)
        w3d.biome = "alpine"
        w3d.skybox = "sunset"
        w3d.place_object("player_spawn", 2.0, 2.0)
        w3d.place_object("npc_spawn", 6.0, 4.0, props={"name": "Rehber"})
        p3d = os.path.join(self.temp_dir, "rt3d.sworld3d.json")
        w3d.save_json(p3d)

        ctx = {
            "assets": AssetEngine(),
            "gameplay": GameplayEngine(),
            "enemy_engine": EnemyEngine(),
            "suragl": SuraGLFallbackEngine(320, 240),
            "world_grid": {},
            "solid_tiles": set(),
            "variables": {},
        }

        res2 = commands_hub.execute(f'.world.load.2d/"{p2d}"', ctx)
        self.assertEqual(res2, "level_1")
        self.assertGreater(len(ctx["world_grid"]), 0)

        res_iso = commands_hub.execute(".world.procgen.island/my_isle/24/16/42", ctx)
        self.assertEqual(res_iso, "my_isle")

        res3 = commands_hub.execute(f'.world.load.3d/"{p3d}"', ctx)
        self.assertEqual(res3, "Runtime3D")
        self.assertEqual(ctx["suragl"].chunk_biome, 1)  # alpine
        self.assertEqual(ctx["suragl"].skybox_theme, 1)  # sunset

    def test_5_world_builder_studio_ui_and_editor_integration(self):
        root = tk.Tk()
        root.withdraw()
        exported = []
        try:
            with patch("surascript.editor.world_builder_studio.messagebox") as mock_mb:
                studio = SuraWorldBuilderStudio(
                    parent=root,
                    project_dir=self.temp_dir,
                    on_export_code=lambda c: exported.append(c),
                    initial_mode="2d",
                )
                studio._on_procgen_2d("island")
                studio._on_test_astar_2d()
                studio._switch_workspace_mode("3d")
                studio.active_mode_var.set("3d")
                studio._on_procgen_3d("alpine_peaks")
                studio._on_export_to_editor()
                self.assertEqual(len(exported), 1)
                self.assertIn(".suragl.init", exported[0])
                self.assertTrue(mock_mb.showinfo.called)
                studio.root.destroy()

                # Check editor method exists & opens cleanly
                editor = SuraScriptCodeEditor(root)
                self.assertTrue(hasattr(editor, "open_world_builder"))
                editor.open_world_builder(initial_mode="2d")
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
