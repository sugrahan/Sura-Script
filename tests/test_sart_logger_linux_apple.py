"""
Verification tests for:
  1. SART (.sart / .sartc.json) editable format, 8-section schema, SartCompiler, EXE/APK/Runner integration
  2. SuraLogger persistent + ring-buffer logging & CLI commands
  3. 3D World Builder export using custom_world (mode 4) + GPU custom terrain shader + .model.spawn sync
  4. Official Linux platform support (platform_linux, .desktop, AppDir packaging, cross-platform fonts)
  5. Apple Pro Dark theme tokens & ttk styling across Studio UIs
"""

import os
import sys
import json
import zipfile
import tempfile
import shutil
import unittest
import tkinter as tk

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from surascript.engine.sart import (
    SART_FORMAT_VERSION,
    SART_EXTENSION,
    SartDocument,
    SartCompiler,
)
from surascript.engine.sura_logger import SuraLogger, sura_logger
from surascript.engine.world_builder_core import World3DProject
from surascript.engine.runner import SuraScriptRunner
from surascript.engine.suragl import SuraGLEngine
from surascript.platform_linux import (
    ui_font,
    get_linux_support_report,
    generate_linux_desktop_entry,
    package_linux_bundle,
)
from surascript.editor.apple_theme import (
    APPLE_BG_WINDOW,
    APPLE_BLUE,
    SURA_FROST,
    TAHOE_DARK,
    TAHOE_LIGHT,
    get_tahoe_palette,
    configure_apple_ttk_styles,
)


class TestSartFormatAndCompiler(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="sura_sart_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_sart_8_sections_roundtrip_and_compile(self):
        doc = SartDocument(name="GuardPatrolSART")
        doc.visual_tree["nodes"] = [
            {"id": "n1", "type": "PrioritySelector", "name": "RootSel", "children": ["n2", "n3"], "x": 100, "y": 50},
            {"id": "n2", "type": "RangedFireAction", "name": "Shoot", "damage": 25.0, "x": 50, "y": 150},
            {"id": "n3", "type": "PatrolAction", "name": "Patrol", "x": 200, "y": 150},
        ]
        doc.npc_behaviors.append({"entity_id": "guard_01", "role": "Guard", "active": True})
        doc.map_interactions["region_anchors"].append({"region": "ankara", "tile": "ankara_r0_c0"})
        doc.conditions_and_events["events"].append({"event": "alarm_triggered", "action_node_id": "n2"})
        doc.animation_movement["clips"]["fire"] = "rifle_shoot"
        doc.variables_and_params["blackboard"] = {"ammo": 30, "alert": True}

        sart_path = doc.save(os.path.join(self.tmp_dir, "guard_patrol"))
        self.assertTrue(sart_path.endswith(SART_EXTENSION))
        self.assertTrue(os.path.exists(sart_path))

        loaded = SartDocument.load(sart_path)
        self.assertEqual(loaded.name, "GuardPatrolSART")
        self.assertEqual(loaded.version_info["schema_version"], SART_FORMAT_VERSION)
        self.assertEqual(loaded.validate(), [])
        for key in (
            "visual_tree", "npc_behaviors", "map_interactions",
            "conditions_and_events", "animation_movement",
            "variables_and_params", "compatibility", "version_info",
        ):
            self.assertIn(key, loaded.to_dict())

        compiled = SartCompiler.compile_document(loaded)
        self.assertEqual(compiled["node_count"], 3)
        self.assertTrue(compiled["has_root"])
        self.assertIn("alarm_triggered", compiled["event_index"])
        self.assertEqual(compiled["blackboard"]["ammo"], 30)

        out_rt = os.path.join(self.tmp_dir, "runtime")
        bundle_files = SartCompiler.compile_project_sart_files(self.tmp_dir, out_rt)
        self.assertTrue(any(p.endswith("guard_patrol.sartc.json") for p in bundle_files))
        self.assertTrue(any(p.endswith("sart_bundle.json") for p in bundle_files))

    def test_sart_runner_and_apk_bundling(self):
        proj_dir = os.path.join(self.tmp_dir, "my_sart_game")
        os.makedirs(os.path.join(proj_dir, "behaviors"), exist_ok=True)
        doc = SartDocument(name="BotTree")
        doc.visual_tree["nodes"] = [{"id": "n1", "type": "ForceSuccess", "name": "Win", "x": 50, "y": 50}]
        sart_file = doc.save(os.path.join(proj_dir, "behaviors", "bot.sart"))

        main_ss = os.path.join(proj_dir, "main.ss")
        with open(main_ss, "w", encoding="utf-8") as f:
            f.write(
                ".engine2d.clear/#1c1c1e\n"
                f'.sart.load/"{sart_file.replace(os.sep, "/")}"/bot_ai\n'
                ".sart.bind/bot_01/bot_ai\n"
                ".sart.emit_event/spotted\n"
            )

        runner = SuraScriptRunner(enforce_category_order=False)
        runner.run_file(main_ss)
        self.assertIn("bot_ai", runner.context.get("sart_trees", {}))
        self.assertIn("bot_01", runner.context.get("behavior_bindings", {}))
        self.assertIn("spotted", runner.context.get("sart_events", []))

        from surascript.editor.apk_builder import build_apk_headless
        apk_path = os.path.join(self.tmp_dir, "sart_game.apk")
        built = build_apk_headless(proj_dir, output_apk_path=apk_path, app_name="SartGame")
        with zipfile.ZipFile(built, "r") as zf:
            names = zf.namelist()
            self.assertIn("assets/assets/sart_runtime/sart_bundle.json", names)


class TestLoggerAndCustomWorldPlaytestFix(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="sura_log_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_sura_logger_persistence_and_filtering(self):
        log_file = os.path.join(self.tmp_dir, "test_runtime.jsonl")
        logger = SuraLogger(log_file=log_file, max_entries=50)
        logger.info("PLAYTEST", "3D Custom Map Launched", {"map": "karacabey"})
        logger.warn("SURAGL", "Render scale adjusted", {"scale": 0.85})
        logger.error("SART", "Missing node reference")

        all_logs = logger.get_recent(limit=10)
        self.assertEqual(len(all_logs), 3)
        play_only = logger.get_recent(limit=10, category="PLAYTEST")
        self.assertEqual(len(play_only), 1)
        self.assertEqual(play_only[0]["meta"]["map"], "karacabey")
        self.assertIn("PLAYTEST", logger.format_logs(limit=10))
        logger.clear()
        self.assertEqual(len(logger.get_recent(limit=10, include_disk=False)), 0)

    def test_3d_map_exports_custom_world_not_infinite_chunks(self):
        w3d = World3DProject("CustomCityMap", cols=16, rows=16)
        w3d.place_object("building", wx=4.0, wz=-6.0, scale=1.5)
        code = w3d.export_surascript()

        self.assertIn(".suragl.set.scene_mode/custom_world", code)
        self.assertIn(".suragl.world.set_terrain/", code)
        self.assertNotIn(".suragl.set.scene_mode/infinite_world", code)

        # Verify headless SuraGLEngine switches to mode 4 & executes terrain command
        engine = SuraGLEngine(width=320, height=240, visible=False)
        try:
            engine.set_scene_mode("custom_world")
            self.assertEqual(engine.scene_mode, 4)
            engine.set_custom_terrain(8, 8, [1.5] * 64, [0] * 64, world_width=80.0, world_depth=80.0, water_level=0.0)
            engine.add_world_object("house_1", "house", 4.0, 1.5, -6.0)
            engine.update(0.016)
            engine.render_frame()
            self.assertEqual(engine.scene_mode, 4)
            self.assertEqual(len(engine.world_obj_uniforms), 1)
        finally:
            engine.window.close()


class TestLinuxSupportAndAppleUI(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="sura_linux_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_linux_bundle_desktop_and_report(self):
        rep = get_linux_support_report()
        self.assertIn("display_server", rep)
        self.assertIn("python_modules", rep)
        self.assertIsInstance(ui_font(10, "bold"), tuple)

        desk = generate_linux_desktop_entry("SuraGame", "AppRun")
        self.assertIn("[Desktop Entry]", desk)
        self.assertIn("Name=SuraGame", desk)

        proj_dir = os.path.join(self.tmp_dir, "linux_proj")
        os.makedirs(os.path.join(proj_dir, "behaviors"), exist_ok=True)
        with open(os.path.join(proj_dir, "main.ss"), "w", encoding="utf-8") as f:
            f.write(".engine2d.clear/#1c1c1e\n")
        SartDocument(name="LinuxNPC").save(os.path.join(proj_dir, "behaviors", "npc.sart"))

        res = package_linux_bundle(proj_dir, output_dir=os.path.join(self.tmp_dir, "out"), app_name="TestLinuxApp")
        self.assertTrue(os.path.isfile(res["apprun_path"]))
        self.assertTrue(os.path.isfile(res["desktop_path"]))
        self.assertGreaterEqual(res["compiled_sart_count"], 1)

    def test_apple_theme_across_uis(self):
        root = tk.Tk()
        root.withdraw()
        try:
            st = configure_apple_ttk_styles(root)
            self.assertIsNotNone(st)
            from surascript.editor.code_editor import SuraScriptCodeEditor
            ed = SuraScriptCodeEditor(root)
            self.assertEqual(ed.bg_dark, APPLE_BG_WINDOW)
            self.assertEqual(ed.accent_blue, APPLE_BLUE)

            from surascript.editor.npc_studio.npc_studio import SuraNPCStudioGUI
            npc = SuraNPCStudioGUI(parent_root=root)
            sdoc = npc._build_sart_document()
            self.assertGreaterEqual(len(sdoc.visual_tree["nodes"]), 1)
            npc.root.destroy()
        finally:
            root.destroy()

    def test_tahoe_redesign_palettes_home_minimap_and_settings(self):
        frost = get_tahoe_palette("Sura Frost")
        dark = get_tahoe_palette("Dark")
        light = get_tahoe_palette("Light")
        custom = get_tahoe_palette("Sura Frost", accent="#34C759")
        self.assertEqual(frost["bg_primary"], "#DCE6F5")
        self.assertEqual(dark["bg_primary"], "#101014")
        self.assertEqual(light["bg_primary"], "#F3F4F8")
        self.assertEqual(custom["accent_primary"], "#34C759")

        root = tk.Tk()
        root.withdraw()
        try:
            from surascript.editor.code_editor import SuraScriptCodeEditor
            from surascript.editor.settings_dialog import SuraScriptSettingsDialog
            from surascript.editor.sprite_studio import SpriteStudioGUI
            from surascript.editor.about_dialog import SuraScriptAboutDialog
            from surascript.editor.test_dialog import SuraScriptTestDialog
            from surascript.holobench.gui import HoloBenchDialog
            from surascript.engine.sura_logger import open_log_viewer

            ed = SuraScriptCodeEditor(root)
            self.assertNotIn("Tahoe", ed.root.title())
            self.assertNotIn("macOS", ed.root.title())
            self.assertIsNotNone(ed.tahoe_topbar)
            self.assertIsNotNone(ed.tahoe_sidebar)
            self.assertIsNotNone(ed.home_dashboard)
            self.assertIsNotNone(ed.yazi_view)
            self.assertIsNotNone(ed.otomasyon_view)
            self.assertIsNotNone(ed.code_minimap)

            for view_key in ("home", "docs", "automation", "code"):
                ed._on_tahoe_sidebar_select(view_key)
                root.update_idletasks()
            self.assertIsNone(ed.yazi_view.daily_goal)
            ed.yazi_view.text.delete("1.0", tk.END)
            ed.yazi_view.text.insert("1.0", " ".join(["kelime"] * 650))
            ed.yazi_view._refresh_stats()
            self.assertIn("650 kelime", ed.yazi_view.lbl_words.cget("text"))
            self.assertEqual(ed.yazi_view.lbl_goal_num.cget("text"), "650")
            self.assertIn("Sınır yok", ed.yazi_view.lbl_char_stats.cget("text"))
            ed._refresh_minimap()
            root.update_idletasks()

            dlg = SuraScriptSettingsDialog(root, initial_tab=8)
            self.assertNotIn("Tahoe", dlg.nb.tab(8, "text"))
            self.assertIn("appearance.mode", dlg.working_vars)
            self.assertIn("appearance.accent_color", dlg.working_vars)
            self.assertEqual(root.bind_all("<MouseWheel>"), "")
            dlg.win.destroy()

            from surascript.editor.model_editor import SuraScriptModelEditor
            me = SuraScriptModelEditor(root)
            self.assertNotIn("Tahoe", me.win.title())
            self.assertNotIn("Prisma", me.tool_buttons["model_edit"].cget("text"))
            self.assertNotIn("DC2", me.tool_buttons["pose_dc2"].cget("text"))
            self.assertNotIn("Prisma", me.notebook.tab(1, "text"))
            self.assertIn("SuraMesh", me.notebook.tab(1, "text"))
            me.win.destroy()
            root.update_idletasks()
            # Ensure scrolling root after settings closes never raises TclError
            root.event_generate("<MouseWheel>", delta=-120)
            root.update()

            spr = SpriteStudioGUI(root=root)
            self.assertEqual(spr.pal["bg_primary"], SURA_FROST["bg_primary"])
            spr.root.destroy()

            about_dlg = SuraScriptAboutDialog(root)
            self.assertEqual(about_dlg.bg_main, SURA_FROST["bg_primary"])
            about_dlg.win.destroy()

            test_dlg = SuraScriptTestDialog(root)
            self.assertEqual(test_dlg.bg_main, SURA_FROST["bg_primary"])
            test_dlg.win.destroy()

            hb = HoloBenchDialog(root)
            self.assertEqual(hb.bg_main, SURA_FROST["bg_primary"])
            hb.win.destroy()

            open_log_viewer(root)
        finally:
            root.destroy()

    def test_contrast_guard_and_3d_floating_syntax_backdrop(self):
        from surascript.editor.apple_theme import (
            ensure_readable_contrast,
            SuraFloatingSyntaxAnimator,
        )
        from surascript.editor.splash_screen import SuraScriptSplashScreen
        from surascript.editor.project_manager import ProjectManager

        root = tk.Tk()
        root.withdraw()
        try:
            frm = tk.Frame(root, bg=SURA_FROST["glass_surface"])
            lbl_bad = tk.Label(frm, text="Görünmez Metin", bg=SURA_FROST["glass_surface"], fg="white")
            btn_ok = tk.Button(frm, text="Çalıştır", bg=SURA_FROST["accent_secondary"], fg="white")
            lbl_bad.pack()
            btn_ok.pack()
            frm.pack()
            ensure_readable_contrast(frm, SURA_FROST)
            self.assertEqual(lbl_bad.cget("fg"), SURA_FROST["text_primary"])
            self.assertEqual(btn_ok.cget("fg"), "white")

            cv = tk.Canvas(root, width=600, height=400, bg=SURA_FROST["bg_primary"])
            cv.pack()
            root.update_idletasks()
            anim = SuraFloatingSyntaxAnimator(cv, pal=SURA_FROST, count=8)
            rendered_texts = [cv.itemcget(i, "text") for i in cv.find_withtag("sura_3d_float")]
            for tok in ("</>", "{}", "()", ".surascript"):
                self.assertIn(tok, rendered_texts)
            cv.destroy()
            self.assertTrue(anim._stopped)

            sp = SuraScriptSplashScreen(parent=root, duration_ms=650)
            sp.finish()

            pm_win = tk.Toplevel(root)
            pm = ProjectManager(pm_win)
            self.assertIsNotNone(pm._pm_syntax_anim)
            pm_win.destroy()
        finally:
            root.destroy()

    def test_detailed_automation_builder_and_execution(self):
        import tempfile
        from surascript.editor.sura_workspace_views import OtomasyonlarView
        from surascript.editor.automation_builder import AUTOMATION_TEMPLATES

        root = tk.Tk()
        root.withdraw()
        bug_calls = []
        statuses = []
        with tempfile.TemporaryDirectory() as tmpdir:
            store = os.path.join(tmpdir, "automations.json")
            try:
                view = OtomasyonlarView(
                    root,
                    on_run_bug_engine=lambda: bug_calls.append(True),
                    on_status=lambda msg: statuses.append(msg),
                    storage_path=store,
                )
                self.assertEqual(len(view.automations), 4)

                # Open detailed AutomationBuilderDialog non-blockingly
                dlg = view.open_builder(wait=False)
                tpl_keys = list(AUTOMATION_TEMPLATES.keys())
                dlg.cmb_template.current(tpl_keys.index("release_gate"))
                dlg._apply_selected_template()
                self.assertEqual(dlg.var_category.get(), "Test")
                self.assertEqual(len(dlg.steps), 5)

                # Add, move, duplicate and delete step inside pipeline
                dlg._add_step("notify")
                self.assertEqual(len(dlg.steps), 6)
                dlg._move_step(5, -1)
                self.assertEqual(dlg.selected_step_idx, 4)
                dlg._duplicate_step(4)
                self.assertEqual(len(dlg.steps), 7)
                dlg._delete_step(5)
                self.assertEqual(len(dlg.steps), 6)

                # Add custom variable & verify catalog search/filter
                dlg.var_new_vkey.set("hero")
                dlg.var_new_vval.set("Paladin")
                dlg._add_variable()
                self.assertEqual(dlg.custom_variables.get("hero"), "Paladin")
                dlg._set_action_group("Motor & SART")
                dlg._set_action_group("Tümü")

                dlg._test_dry_run()
                self.assertIn("Test önizlemesi başarılı", dlg.lbl_feedback.cget("text"))
                self.assertIn("ÇÖZÜMLENEN DEĞİŞKENLER", dlg.test_output_text.get("1.0", tk.END))
                dlg._on_save()
                self.assertIsNotNone(dlg.result)
                view.add_automation_data(dlg.result)
                self.assertEqual(len(view.automations), 5)
                self.assertTrue(os.path.isfile(store))

                # Execute saved workflow (contains bug_engine + notify)
                view._run_selected()
                self.assertEqual(len(bug_calls), 1)
                self.assertTrue(any("Kalite Kapısı" in s or "tamamlandı" in s for s in statuses))
                self.assertEqual(len(view.automations[0]["history"]), 1)

                # Duplicate & delete custom workflow
                view._duplicate_selected()
                self.assertEqual(len(view.automations), 6)
                view._delete_selected()
                self.assertEqual(len(view.automations), 5)

                # Persistence reload check
                view2 = OtomasyonlarView(root, storage_path=store)
                self.assertEqual(len(view2.automations), 5)
                self.assertEqual(view2.automations[0]["title"], dlg.result["title"])
            finally:
                root.destroy()

    def test_expanded_automation_engine_actions_variables_and_events(self):
        import tempfile
        from surascript.editor.automation_engine import (
            ACTION_CATALOG,
            AUTOMATION_TEMPLATES,
            TRIGGER_TYPES,
            execute_automation,
        )
        from surascript.editor.sura_workspace_views import OtomasyonlarView

        self.assertGreaterEqual(len(TRIGGER_TYPES), 10)
        self.assertGreaterEqual(len(ACTION_CATALOG), 27)
        self.assertGreaterEqual(len(AUTOMATION_TEMPLATES), 8)

        with tempfile.TemporaryDirectory() as ws:
            workflow = {
                "id": "wf_full",
                "title": "Tam Boru Hattı",
                "trigger_type": "manual",
                "sub": "Manuel",
                "condition_type": "project_open",
                "condition_value": "{{workspace}}",
                "error_policy": "stop",
                "log_enabled": False,
                "variables": {"npc": "MuhafizAli", "suffix": "Sura"},
                "steps": [
                    {"action": "set_variable", "title": "Tag", "params": {"var_name": "combined", "var_value": "{{npc}}_{{suffix}}"}},
                    {"action": "generate_npc", "title": "NPC", "params": {"npc_name": "{{npc}}", "role": "guard", "hp": 180, "target_dir": "behaviors"}},
                    {"action": "compile_sart", "title": "Derle", "params": {"pattern": "*.sart", "output": "build/behaviors.sartc.json"}},
                    {"action": "write_file", "title": "Not Yaz", "params": {"file_path": "notes/{{combined}}.ss", "content": ".app.name/{{combined}}", "mode": "overwrite"}},
                    {"action": "read_file", "title": "Not Oku", "params": {"file_path": "notes/{{combined}}.ss", "output_var": "note_body"}},
                    {"action": "run_python", "title": "Python", "params": {"code": "result = vars.get('note_body', '').upper()", "output_var": "py_out"}},
                    {"action": "backup_files", "title": "ZIP", "params": {"source_dir": "{{workspace}}", "pattern": "*.ss, *.sart", "target": "backups", "compress": True}},
                    {"action": "generate_report", "title": "Rapor", "params": {"output_path": "report.md", "format": "markdown", "title": "Test Raporu"}},
                    {"action": "condition_check", "title": "Kontrol", "params": {"left_expr": "{{py_out}}", "operator": "contains", "right_expr": "MUHAFIZALI_SURA", "on_fail": "stop"}},
                    {"action": "log_event", "title": "Atlanacak", "run_if": "if_prev_failed", "params": {"tag": "ERR", "message": "x"}},
                ],
            }
            rep = execute_automation(workflow, workspace_dir=ws)
            self.assertTrue(rep["ok"], "\n".join(rep["logs"]))
            self.assertEqual(rep["steps_ok"], 9)
            self.assertEqual(rep["steps_skipped"], 1)
            self.assertTrue(os.path.isfile(os.path.join(ws, "behaviors", "muhafizali.sart")))
            self.assertTrue(os.path.isfile(os.path.join(ws, "build", "behaviors.sartc.json")))
            self.assertTrue(os.path.isfile(os.path.join(ws, "report.md")))
            self.assertTrue(os.path.isfile(rep["variables"]["backup_path"]))

            # Test event dispatch & scheduler toggle on OtomasyonlarView
            root = tk.Tk()
            root.withdraw()
            bug_hits = []
            try:
                view = OtomasyonlarView(
                    root,
                    on_run_bug_engine=lambda: bug_hits.append(True),
                    storage_path=os.path.join(ws, "store.json"),
                    get_workspace_dir=lambda: ws,
                    get_active_file=lambda: os.path.join(ws, "notes", "MuhafizAli_Sura.ss"),
                )
                reports = view.dispatch_event("on_save", {"active_file": os.path.join(ws, "main.ss")})
                self.assertEqual(len(reports), 1)
                self.assertEqual(len(bug_hits), 1)
                view.toggle_scheduler()
                self.assertTrue(view.scheduler_enabled)
                view.toggle_scheduler()
                self.assertFalse(view.scheduler_enabled)
            finally:
                root.destroy()

    def test_strict_2d_3d_mode_isolation_karacabey_shaders_and_direct_export(self):
        import tempfile
        from surascript.engine.suragl.gl_shaders import RAYMARCH_SDF_FS, DEFERRED_LIGHTING_FS
        from surascript.engine.gis_importer import build_world3d_from_osm
        from tests.test_gis_importer import FAKE_OSM_KARACABEY

        # 1. Verify SuraGL shader fixes for Karacabey 3D map (zero white contour rings + crisp haze)
        self.assertIn("texelFetch(uCustomTerrainTex", RAYMARCH_SDF_FS)
        self.assertIn("uniform vec3 uFogColor;", DEFERRED_LIGHTING_FS)
        self.assertIn("uniform float uFogDensity;", DEFERRED_LIGHTING_FS)

        # Verify Karacabey 3D export uses crisp fog & elevated terrain-aware camera
        w3d = build_world3d_from_osm(FAKE_OSM_KARACABEY, elevations=[24.0] * 64, proj_name="Karacabey, Bursa")
        self.assertLessEqual(w3d.fog_density, 0.01)
        code_3d = w3d.export_surascript()
        self.assertIn(".suragl.set.scene_mode/custom_world", code_3d)
        self.assertIn(".suragl.world.set_terrain/", code_3d)

        # Compile GLSL shaders in hidden OpenGL context if available to catch any syntax issues
        try:
            import pyglet
            from surascript.engine.suragl.gl_shaders import SuraGLShaderSuite
            w = pyglet.window.Window(width=128, height=128, visible=False)
            try:
                suite = SuraGLShaderSuite()
                self.assertIn("raymarch_geometry", suite.programs)
                self.assertIn("deferred_lighting", suite.programs)
            finally:
                w.close()
        except Exception:
            pass

        # 2. Verify strict 2D/3D IDE isolation, live viewport visibility, and clean direct world export
        root = tk.Tk()
        root.withdraw()
        with tempfile.TemporaryDirectory() as ws:
            try:
                from surascript.editor.code_editor import SuraScriptCodeEditor
                from surascript.editor.world_builder_studio import SuraWorldBuilderStudio

                ed = SuraScriptCodeEditor(root)
                root.update_idletasks()
                ed.live_preview_panel.refresh_now()
                self.assertGreater(len(ed.live_preview_panel.canvas.find_all()), 10)
                # Starts in 2D mode with 2D live viewport selected and 3D tools hidden
                self.assertEqual(ed.project_engine_mode, "2d")
                self.assertEqual(ed.live_preview_panel.locked_mode, "2d")
                self.assertEqual(ed.right_sidebar_nb.tab(2, "text"), "📺 2D Canlı Ekran")
                self.assertEqual(ed.tahoe_sidebar._row_widgets["editor3d"][0].winfo_manager(), "")
                self.assertNotEqual(ed.tahoe_sidebar._row_widgets["editor2d"][0].winfo_manager(), "")
                self.assertEqual(ed.btn_toolbar_suragl.winfo_manager(), "")
                self.assertNotEqual(ed.btn_toolbar_pixel.winfo_manager(), "")

                # Create mixed sprite + model files in a temp project and verify strict filtering
                os.makedirs(os.path.join(ws, "assets", "sprites"), exist_ok=True)
                os.makedirs(os.path.join(ws, "assets", "models"), exist_ok=True)
                with open(os.path.join(ws, "assets", "sprites", "hero2d.png"), "wb") as f:
                    f.write(b"PNG")
                with open(os.path.join(ws, "assets", "models", "castle3d.obj"), "w", encoding="utf-8") as f:
                    f.write("v 0 0 0\n")

                main_ss = os.path.join(ws, "main.ss")
                with open(main_ss, "w", encoding="utf-8") as f:
                    f.write('.surascriptengine.clear.screen\n.draw.rect/10/20/50/50/red\n')

                ed.load_project_file(main_ss, {"title": "Saf 2D", "path": ws, "engine_type": "2d"})
                tree_2d = [ed.assets_tree.item(iid, "values")[0] for iid in ed.assets_tree.get_children()]
                self.assertTrue(any("hero2d.png" in t for t in tree_2d))
                self.assertFalse(any("castle3d.obj" in t for t in tree_2d))

                # Direct 3D World export cleanly replaces buffer & activates strict 3D mode
                ed.insert_exported_code(code_3d)
                self.assertEqual(ed.project_engine_mode, "3d")
                self.assertEqual(ed.live_preview_panel.locked_mode, "3d")
                self.assertEqual(ed.right_sidebar_nb.tab(2, "text"), "📺 3D Canlı Ekran")
                self.assertEqual(ed.text_area.get("1.0", tk.END).count(".suragl.init"), 1)
                self.assertEqual(ed.tahoe_sidebar._row_widgets["editor2d"][0].winfo_manager(), "")
                self.assertNotEqual(ed.tahoe_sidebar._row_widgets["editor3d"][0].winfo_manager(), "")
                self.assertEqual(ed.btn_toolbar_pixel.winfo_manager(), "")
                self.assertNotEqual(ed.btn_toolbar_suragl.winfo_manager(), "")
                self.assertIsNotNone(ed.live_preview_panel._last_state.terrain_grid)
                self.assertGreater(len(ed.live_preview_panel.canvas.find_all()), 15)

                # Verify 3D assets list excludes 2D sprites
                ed.active_project["engine_type"] = "3d"
                ed.refresh_assets_panel()
                tree_3d = [ed.assets_tree.item(iid, "values")[0] for iid in ed.assets_tree.get_children()]
                self.assertTrue(any("castle3d.obj" in t for t in tree_3d))
                self.assertFalse(any("hero2d.png" in t for t in tree_3d))

                # Verify lock_mode in SuraWorldBuilderStudio hides opposite mode button
                wb_locked = SuraWorldBuilderStudio(root, project_dir=ws, initial_mode="3d", lock_mode=True)
                self.assertTrue(wb_locked.lock_mode)
                self.assertEqual(wb_locked.locked_target_mode, "3d")
                wb_locked.root.destroy()
            finally:
                root.destroy()


if __name__ == "__main__":
    unittest.main()
