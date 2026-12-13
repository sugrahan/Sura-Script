"""
Comprehensive verification tests for:
1. Map Gallery & Turkey Piece-by-Piece Region Mapper
2. Expanded Behavior Network (70+ nodes) & Behavior Studio UI
3. Real-Time Live Script Preview Screen (2D / 3D / Hybrid) & Smooth Editor UI
4. SuraGL visual & performance fixes + modernized examples
5. Android APK Builder & Gradle manifest fixes
"""

import os
import sys
import json
import zipfile
import tempfile
import shutil
import unittest
from unittest.mock import patch
import tkinter as tk

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from surascript.engine.turkey_mapper import (
    TURKEY_LOCATIONS,
    TurkeyRegionMapper,
    TurkeyRegionPlan,
    resolve_turkey_location,
    scan_available_maps,
)
from surascript.engine.npc3d.behavior_tree import (
    BehaviorTree,
    BehaviorNode,
    NodeStatus,
    NODE_REGISTRY,
    UtilitySelector,
    WeightedRandomSelector,
    ProbabilityDecorator,
    LoopUntilDecorator,
    HearNoiseCondition,
    DetectPlayerProximityCondition,
    ObeyTrafficLightCondition,
    RangedFireAction,
    ShareBlackboardTargetAction,
    ReloadWeaponAction,
    EatDrinkAction,
)
from surascript.engine.npc3d.npc_blackboard import NPCBlackboard
from surascript.editor.live_preview import (
    parse_live_preview_state,
    LiveScriptPreviewPanel,
)
from surascript.editor.apk_builder import (
    generate_android_manifest,
    _generate_mobile_bootstrap_code,
    build_apk_headless,
)
from surascript.engine.suragl.gl_shaders import RAYMARCH_SDF_FS, SSAO_FS


def _create_hidden_tk():
    root = tk.Tk()
    root.withdraw()
    return root


class TestTurkeyMapperAndGallery(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="sura_turkey_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_locations_and_grid_planning(self):
        self.assertGreaterEqual(len(TURKEY_LOCATIONS), 81)
        name, lat, lon = resolve_turkey_location("İstanbul - Kadıköy")
        self.assertIn("Kadıköy", name)
        self.assertGreater(lat, 40.0)
        self.assertGreater(lon, 28.0)

        mapper = TurkeyRegionMapper(storage_root=self.tmp_dir)
        plan = mapper.plan_region_grid("Ankara", grid_cols=2, grid_rows=3, tile_radius_km=0.4)
        self.assertEqual(len(plan.tiles), 6)
        ids = {t.tile_id for t in plan.tiles}
        self.assertEqual(len(ids), 6)
        self.assertTrue(plan.utm_zone.startswith("36"))
        manifest_path = os.path.join(mapper.region_dir(plan), "region_manifest.json")
        self.assertTrue(os.path.exists(manifest_path))

        with open(manifest_path, "r", encoding="utf-8") as f:
            loaded = TurkeyRegionPlan.from_dict(json.load(f))
        self.assertEqual(loaded.grid_cols, 2)
        self.assertEqual(loaded.grid_rows, 3)

    def test_mocked_tile_batch_and_gallery_scan(self):
        mapper = TurkeyRegionMapper(storage_root=self.tmp_dir)
        plan = mapper.plan_region_grid("İzmir", grid_cols=2, grid_rows=1, tile_radius_km=0.35)

        def fake_fetch(lat, lon, radius_km=0.35, use_cache=True):
            return {
                "bbox": (lat - 0.002, lon - 0.002, lat + 0.002, lon + 0.002),
                "center": (lat, lon),
                "elements": [
                    {
                        "type": "way",
                        "id": 1001,
                        "tags": {"building": "yes", "height": "12"},
                        "geometry": [
                            {"lat": lat - 0.0005, "lon": lon - 0.0005},
                            {"lat": lat + 0.0005, "lon": lon - 0.0005},
                            {"lat": lat + 0.0005, "lon": lon + 0.0005},
                            {"lat": lat - 0.0005, "lon": lon + 0.0005},
                        ],
                    }
                ],
            }

        with patch("surascript.engine.turkey_mapper.fetch_osm_data", side_effect=fake_fetch):
            done = mapper.import_region_batch(plan, mode="2d")

        self.assertEqual(len(done), 2)
        for t in done:
            self.assertEqual(t.status, "imported")
            self.assertTrue(os.path.exists(t.file_2d))

        entries = scan_available_maps(extra_dirs=[self.tmp_dir])
        file_paths = [e["path"] for e in entries]
        self.assertTrue(any(p.endswith(".sworld.json") for p in file_paths))
        self.assertTrue(any(e["mode"] == "region" for e in entries))


class TestMassiveBehaviorNetwork(unittest.TestCase):
    def test_registry_size_and_roundtrip(self):
        self.assertGreaterEqual(len(NODE_REGISTRY), 70)

        tree_dict = {
            "name": "MegaRoundTrip",
            "nodes": [
                {"id": "n1", "type": "UtilitySelector", "name": "RootSel", "children": ["n2", "n3"], "x": 100, "y": 50},
                {"id": "n2", "type": "ProbabilityDecorator", "name": "ProbGate", "probability": 0.99, "children": ["n4"], "x": 100, "y": 150},
                {"id": "n3", "type": "ReloadWeaponAction", "name": "Reload", "mag_size": 45, "x": 300, "y": 150},
                {"id": "n4", "type": "RangedFireAction", "name": "Fire", "ammo_key": "ammo", "damage": 22.0, "x": 100, "y": 250},
            ],
        }
        tree = BehaviorTree.from_dict(tree_dict)
        self.assertIsInstance(tree.root, UtilitySelector)
        bb = NPCBlackboard()
        bb.set_value("ammo", 5)
        st = tree.tick(None, bb, 0.016)
        self.assertIn(st, (NodeStatus.SUCCESS, NodeStatus.RUNNING))
        self.assertIn(bb.get_value("ammo"), (4, 45))

    def test_parametric_conditions_and_actions(self):
        bb = NPCBlackboard()
        bb.set_value("last_noise_level", 0.85)
        self.assertEqual(HearNoiseCondition(threshold=0.5).tick(None, bb, 0.016), NodeStatus.SUCCESS)
        bb.set_value("traffic_signal", "red")
        self.assertEqual(ObeyTrafficLightCondition(required_state="green").tick(None, bb, 0.016), NodeStatus.FAILURE)
        bb.set_value("target_pos", [3.0, 0.0, 4.0])
        ShareBlackboardTargetAction(source_key="target_pos", shared_key="squad_target").tick(None, bb, 0.016)
        self.assertEqual(bb.get_value("squad_target"), [3.0, 0.0, 4.0])
        bb.set_value("hunger", 40.0)
        EatDrinkAction(need_key="hunger", amount=30.0).tick(None, bb, 0.016)
        self.assertEqual(bb.get_value("hunger"), 70.0)

        class DummyChar:
            position = (0.0, 0.0, 0.0)

        self.assertEqual(DetectPlayerProximityCondition(radius=10.0).tick(DummyChar(), bb, 0.016), NodeStatus.SUCCESS)

        loop_dec = LoopUntilDecorator(max_loops=2, target_status="SUCCESS")
        loop_dec.add_child(ReloadWeaponAction(mag_size=24))
        self.assertEqual(loop_dec.tick(None, bb, 0.016), NodeStatus.SUCCESS)
        self.assertEqual(bb.get_value("ammo"), 24)

        w_sel = WeightedRandomSelector()
        w_sel.add_child(RangedFireAction())
        self.assertEqual(w_sel.tick(None, bb, 0.016), NodeStatus.SUCCESS)


class TestLivePreviewAndSmoothUI(unittest.TestCase):
    def test_parse_2d_3d_hybrid_scripts(self):
        s2d = """
.engine2d.clear/#101820
.draw.rect/100/120/80/40/red
.draw.circle/300/200/25/yellow
.surascriptengine.spawn.moveable.player2d/5/4/@/bright_yellow
.procgen.dungeon.bsp/catacomb/24/16/4
"""
        st2 = parse_live_preview_state(s2d)
        self.assertEqual(st2.mode, "2d")
        self.assertEqual(len(st2.shapes_2d), 2)
        self.assertGreater(len(st2.tilemap_rows), 0)
        self.assertEqual(len(st2.entities_2d), 1)

        s3d = """
.suragl.set.scene_mode/cyberpunk
.suragl.set.skybox/cyberpunk
.suragl.set.lut/cyberpunk
.suragl.add.light/neon_1/2/3/1/0/1/1/5/12
.model.spawn/hero/0/0/2
.super.env.set_weather/rain
"""
        st3 = parse_live_preview_state(s3d)
        self.assertEqual(st3.mode, "3d")
        self.assertEqual(st3.skybox, "cyberpunk")
        self.assertEqual(len(st3.lights_3d), 1)
        self.assertEqual(len(st3.objects_3d), 1)
        self.assertEqual(st3.weather, "rain")

        st_hyb = parse_live_preview_state(s2d + "\n" + s3d)
        self.assertEqual(st_hyb.mode, "hybrid")

    def test_tkinter_panels_and_templates(self):
        root = _create_hidden_tk()
        try:
            # 1. LiveScriptPreviewPanel render cycle
            panel = LiveScriptPreviewPanel(root, code_getter=lambda: ".suragl.set.skybox/sunset\n.draw.rect/10/10/50/50/cyan")
            panel.pack()
            st = panel.update_from_code()
            self.assertEqual(st.mode, "hybrid")
            self.assertGreater(len(panel.canvas.find_all()), 0)

            # 2. WorldBuilderStudio with gallery tab
            from surascript.editor.world_builder_studio import SuraWorldBuilderStudio
            wb = SuraWorldBuilderStudio(parent=root, initial_mode="gallery")
            self.assertEqual(wb.active_mode_var.get(), "gallery")
            wb.root.destroy()

            # 3. NPC Behavior Studio palette & 4 mega templates
            from surascript.editor.npc_studio.npc_studio import SuraNPCStudioGUI
            npc_ui = SuraNPCStudioGUI(parent_root=root)
            self.assertGreaterEqual(len(npc_ui.palette_items), 70)
            for key in ("combat_tactician", "city_civilian", "traffic_driver", "merchant_quest"):
                npc_ui._load_template(key)
                self.assertGreaterEqual(len(npc_ui.graph_nodes), 6)
            npc_ui.root.destroy()

            # 4. SuraScriptCodeEditor Live Preview tab & smooth viewport highlighting
            from surascript.editor.code_editor import SuraScriptCodeEditor
            editor = SuraScriptCodeEditor(root)
            self.assertIsNotNone(editor.live_preview_panel)
            tab_texts = [editor.right_sidebar_nb.tab(t, "text") for t in editor.right_sidebar_nb.tabs()]
            self.assertTrue(any("Canlı Ekran" in t for t in tab_texts))
            large_script = "\n".join([f".draw.rect/{i}/10/20/20/cyan" for i in range(220)])
            editor.text_area.delete("1.0", tk.END)
            editor.text_area.insert("1.0", large_script)
            editor._update_line_numbers()
            editor._highlight_syntax()
            st_ed = editor.live_preview_panel.update_from_code()
            self.assertEqual(st_ed.mode, "2d")
            self.assertEqual(st_ed.command_count, 220)
        finally:
            root.destroy()


class TestSuraGLAndApkFixes(unittest.TestCase):
    def test_shaders_and_examples(self):
        self.assertIn("const int MAX_STEPS = 96;", RAYMARCH_SDF_FS)
        self.assertIn("const float SURF_DIST = 0.0025;", RAYMARCH_SDF_FS)
        self.assertIn("abs(depth - sampleDepth)", SSAO_FS)

        with open(os.path.join(PROJECT_ROOT, "surascript", "engine", "suragl", "suragl_engine.py"), "r", encoding="utf-8") as f:
            eng_src = f.read()
        self.assertIn("0.85", eng_src)

        for ex_name in ("cyberpunk_3d.ss", "neon_cyber_racer.ss", "horror_arg.ss", "roguelike_dungeon.ss", "survival_island.ss"):
            p = os.path.join(PROJECT_ROOT, "examples", ex_name)
            with open(p, "r", encoding="utf-8") as f:
                content = f.read()
            self.assertIn(".suragl.set.scene_mode/", content, msg=f"{ex_name} missing .suragl.set.scene_mode/")
            self.assertIn(".suragl.set.skybox/", content, msg=f"{ex_name} missing .suragl.set.skybox/")

    def test_apk_manifest_bootstrap_and_headless(self):
        manifest_studio = generate_android_manifest("com.sura.test", "TestApp", "1.0.0", 1, studio_mode=True)
        self.assertNotIn("activity-alias", manifest_studio)
        self.assertIn('android:name=".MainActivity"', manifest_studio)
        manifest_raw = generate_android_manifest("com.sura.test", "TestApp", "1.0.0", 1, studio_mode=False)
        self.assertIn("com.surascript.engine.SuraScriptActivity", manifest_raw)
        self.assertIn("activity-alias", manifest_raw)

        boot = _generate_mobile_bootstrap_code(True, "landscape")
        self.assertIn('runner.context.get("suragl")', boot)
        self.assertIn("runner.engine2d", boot)

        tmp_dir = tempfile.mkdtemp(prefix="sura_apk_test_")
        try:
            script_path = os.path.join(tmp_dir, "şehir_haritası.ss")
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(".engine2d.clear/#0d1117\n.draw.circle/200/200/30/cyan\n")
            out_apk = os.path.join(tmp_dir, "sehir_test.apk")
            built = build_apk_headless(script_path, output_apk_path=out_apk, app_name="Şehir Haritası")
            self.assertTrue(os.path.exists(built))
            with zipfile.ZipFile(built, "r") as zf:
                names = zf.namelist()
                self.assertIn("AndroidManifest.xml", names)
                self.assertIn("classes.dex", names)
                self.assertIn("assets/mobile_bootstrap.py", names)
                self.assertFalse(any("holobench" in n for n in names))
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
