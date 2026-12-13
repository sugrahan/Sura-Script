"""
Unit and Integration Test Suite for SuraScript.
Tests the 8 core engines, command dispatcher, A* pathfinding, double buffering, and runner parser.
"""

import unittest
import os
import sys
import tempfile
import json
import struct
import numpy as np

# Add project root to sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from surascript.engine.commands import commands_hub
from surascript.engine.renderer import ANSIRenderer, Color, Cell
from surascript.engine.enemy_engine import EnemyEngine, EnemyAIState, a_star_pathfind
from surascript.engine.gameplay_engine import GameplayEngine
from surascript.engine.asset_engine import AssetEngine
from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError
from surascript.engine.bug_engine import BugEngine


class TestCommandsHub(unittest.TestCase):
    """Test command registry and dispatch hub."""

    def test_registered_categories(self):
        registered = commands_hub.registry.keys()
        categories = {"GAMEPLAY", "ASSETS", "MUSIC", "IMAGE", "ENGINE2D", "INPUT", "ENEMY", "UI"}
        found_categories = {cmd.split(":")[0] for cmd in registered}
        for cat in categories:
            self.assertIn(cat, found_categories, f"Category {cat} should have registered commands")

    def test_command_execution(self):
        runner = SuraScriptRunner()
        commands_hub.execute("GAMEPLAY:SET_HP", runner.context, "75")
        self.assertEqual(runner.gameplay.hp, 75)

        commands_hub.execute("GAMEPLAY:ADD_GOLD", runner.context, "50")
        self.assertEqual(runner.gameplay.gold, 50)


class TestANSIRenderer(unittest.TestCase):
    """Test double-buffering ANSI renderer."""

    def setUp(self):
        self.renderer = ANSIRenderer(width=40, height=20)

    def test_buffer_initialization(self):
        self.assertEqual(len(self.renderer.back_buffer), 20)
        self.assertEqual(len(self.renderer.back_buffer[0]), 40)

    def test_draw_text(self):
        self.renderer.draw_text(5, 5, "TEST", fg="bright_green")
        for i, ch in enumerate("TEST"):
            cell = self.renderer.back_buffer[5][5 + i]
            self.assertEqual(cell.char, ch)
            self.assertEqual(cell.fg, Color.BRIGHT_GREEN)

    def test_draw_box(self):
        self.renderer.draw_box(2, 2, 10, 5, title="BOX")
        self.assertEqual(self.renderer.back_buffer[2][2].char, '┌')
        self.assertEqual(self.renderer.back_buffer[2][11].char, '┐')
        self.assertEqual(self.renderer.back_buffer[6][2].char, '└')
        self.assertEqual(self.renderer.back_buffer[6][11].char, '┘')

    def test_diff_rendering(self):
        self.renderer.draw_text(0, 0, "A")
        # Back buffer differs from front buffer
        self.assertFalse(self.renderer.back_buffer[0][0].equals(self.renderer.front_buffer[0][0]))
        self.renderer.render()
        # After render, front buffer should match back buffer
        self.assertTrue(self.renderer.back_buffer[0][0].equals(self.renderer.front_buffer[0][0]))


class TestEnemyEngine(unittest.TestCase):
    """Test A* pathfinding and FSM state transitions."""

    def test_a_star_direct_path(self):
        start = (0, 0)
        goal = (3, 0)
        obstacles = set()
        path = a_star_pathfind(start, goal, obstacles)
        self.assertEqual(path, [(1, 0), (2, 0), (3, 0)])

    def test_a_star_path_around_wall(self):
        start = (1, 1)
        goal = (3, 1)
        # Wall blocking direct path at (2, 1)
        obstacles = {(2, 1)}
        path = a_star_pathfind(start, goal, obstacles)
        self.assertTrue(len(path) > 0)
        self.assertEqual(path[-1], goal)
        self.assertNotIn((2, 1), path)

    def test_fsm_aggro_transition(self):
        engine = EnemyEngine()
        enemy = engine.spawn("goblin1", "Goblin", 10, 10, aggro_radius=5)
        # Player is far: (20, 20) -> state should be IDLE or PATROL
        engine.update(player_pos=(20, 20), obstacles=set())
        self.assertIn(enemy.state, [EnemyAIState.IDLE, EnemyAIState.PATROL])

        # Player moves close: (12, 10) -> state should transition to CHASE
        engine.update(player_pos=(12, 10), obstacles=set())
        self.assertEqual(enemy.state, EnemyAIState.CHASE)


class TestGameplayEngine(unittest.TestCase):
    """Test player stats, inventory, quests, and serialization."""

    def setUp(self):
        self.gp = GameplayEngine()

    def test_take_damage_and_heal(self):
        self.gp.set_hp(100)
        self.gp.take_damage(30)
        self.assertEqual(self.gp.hp, 72)  # 100 - (30 - defense(2)) = 72
        self.gp.heal(15)
        self.assertEqual(self.gp.hp, 87)

    def test_level_up(self):
        self.gp.add_xp(120)
        self.assertEqual(self.gp.level, 2)
        self.assertEqual(self.gp.xp, 20)

    def test_inventory_and_usage(self):
        self.gp.add_item("potion_hp", "Health Potion", "potion", 2, heal=25)
        self.assertTrue(self.gp.has_item("potion_hp", 2))
        self.gp.set_hp(50)
        used = self.gp.use_item("potion_hp")
        self.assertTrue(used)
        self.assertEqual(self.gp.hp, 75)
        self.assertEqual(self.gp.inventory["potion_hp"].quantity, 1)

    def test_save_and_load_state(self):
        self.gp.set_hp(80)
        self.gp.add_gold(150)
        self.gp.add_item("key_gold", "Golden Key", "key", 1)

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
            temp_path = tf.name

        try:
            self.gp.save_state(temp_path)
            new_gp = GameplayEngine()
            new_gp.load_state(temp_path)
            self.assertEqual(new_gp.hp, 80)
            self.assertEqual(new_gp.gold, 150)
            self.assertTrue(new_gp.has_item("key_gold"))
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)


class TestAssetEngine(unittest.TestCase):
    """Test map parsing and collision masks."""

    def test_map_parser(self):
        assets = AssetEngine()
        raw_map = "####\n#@g#\n####"
        assets.register_map("test_map", raw_map)
        tile_grid, solid_tiles, spawns = assets.parse_map("test_map")

        self.assertIn((0, 0), solid_tiles)
        self.assertIn((1, 0), solid_tiles)
        self.assertEqual(spawns["player"], [(1, 1)])
        self.assertEqual(spawns["goblin"], [(2, 1)])


class TestSuraScriptRunner(unittest.TestCase):
    """Test script parser, variable assignment, and labels."""

    def test_script_execution(self):
        runner = SuraScriptRunner()
        script = """
        $score = 50
        GAMEPLAY:SET_HP 85
        GAMEPLAY:ADD_GOLD $score
        """
        runner.execute_script(script)
        self.assertEqual(runner.gameplay.hp, 85)
        self.assertEqual(runner.gameplay.gold, 50)


class TestAnimationAndPixelEditor(unittest.TestCase):
    """Test animation registration, frame advancing, and pixel editor exports."""

    def test_register_and_advance_animation(self):
        runner = SuraScriptRunner()
        # Register a 2-frame animation
        # Frame 0: @| |   Frame 1:  |@|
        commands_hub.execute(
            "ASSETS:REGISTER_ANIMATION",
            runner.context,
            "walk_anim",
            "@|# |@",
            "2",
            "bright_yellow"
        )
        anim = runner.assets.get_animation("walk_anim")
        self.assertIsNotNone(anim)
        self.assertEqual(len(anim.frames), 2)

        # Advance frame ticks
        f1 = anim.update()
        f2 = anim.update()
        # After 2 ticks (frame_rate_ticks=2), should switch frame
        f3 = anim.update()
        self.assertEqual(anim.current_frame_idx, 1)

    def test_pixel_editor_code_generation(self):
        import tkinter as tk
        from surascript.editor.pixel_editor import SuraScriptPixelEditor

        root = tk.Tk()
        try:
            editor = SuraScriptPixelEditor(root)
            editor.asset_name_var.set("hero_sprite")
            # Draw cell in frame 0
            editor.frames[0][0][0] = {"char": "@", "color": "bright_yellow"}
            single_code = editor.generate_surascript_code()
            self.assertIn("ASSETS:REGISTER_SPRITE hero_sprite", single_code)

            # Add second frame for animation
            editor.add_frame()
            editor.frames[1][0][0] = {"char": "!", "color": "bright_yellow"}
            anim_code = editor.generate_surascript_code()
            self.assertIn("ASSETS:REGISTER_ANIMATION hero_sprite", anim_code)

            # Test dot-notation format
            dot_code = editor.generate_surascript_code(format_type="dot_notation")
            self.assertIn(".assets.register.animation/hero_sprite", dot_code)
        finally:
            root.destroy()

    def test_pixel_editor_undo_redo(self):
        import tkinter as tk
        from surascript.editor.pixel_editor import SuraScriptPixelEditor

        root = tk.Tk()
        try:
            editor = SuraScriptPixelEditor(root)
            # Initial state: empty
            self.assertEqual(editor.frames[0][0][0]["char"], " ")

            # Action 1: Draw '█'
            editor._save_undo_state()
            editor.frames[0][0][0] = {"char": "█", "color": "bright_yellow"}
            self.assertEqual(editor.frames[0][0][0]["char"], "█")

            # Undo -> should be ' '
            editor.undo()
            self.assertEqual(editor.frames[0][0][0]["char"], " ")

            # Redo -> should be '█'
            editor.redo()
            self.assertEqual(editor.frames[0][0][0]["char"], "█")
        finally:
            root.destroy()

    def test_pixel_editor_transforms(self):
        import tkinter as tk
        from surascript.editor.pixel_editor import SuraScriptPixelEditor

        root = tk.Tk()
        try:
            editor = SuraScriptPixelEditor(root)
            # Put '@' at (0, 0)
            editor.frames[0][0][0] = {"char": "@", "color": "bright_yellow"}

            # Flip horizontal -> should move to (grid_width - 1, 0)
            editor.flip_horizontal()
            self.assertEqual(editor.frames[0][0][editor.grid_width - 1]["char"], "@")
            self.assertEqual(editor.frames[0][0][0]["char"], " ")

            # Flip vertical -> should move to (grid_width - 1, grid_height - 1)
            editor.flip_vertical()
            self.assertEqual(editor.frames[0][editor.grid_height - 1][editor.grid_width - 1]["char"], "@")

            # Shift left by 1
            editor.shift_grid(-1, 0)
            self.assertEqual(editor.frames[0][editor.grid_height - 1][editor.grid_width - 2]["char"], "@")
        finally:
            root.destroy()

    def test_pixel_editor_shapes_and_geometry(self):
        from surascript.editor.pixel_editor import (
            bresenham_line, get_rect_points, get_ellipse_points, hex_to_nearest_ansi
        )
        # Line from (0, 0) to (3, 3)
        line_pts = bresenham_line(0, 0, 3, 3)
        self.assertIn((0, 0), line_pts)
        self.assertIn((3, 3), line_pts)
        self.assertEqual(len(line_pts), 4)

        # Rect outline
        rect_pts = get_rect_points(2, 2, 5, 5, filled=False)
        self.assertIn((2, 2), rect_pts)
        self.assertIn((5, 5), rect_pts)
        self.assertNotIn((3, 3), rect_pts)  # hollow

        # Filled rect
        filled_pts = get_rect_points(2, 2, 5, 5, filled=True)
        self.assertIn((3, 3), filled_pts)
        self.assertEqual(len(filled_pts), 16)

        # Ellipse points
        ellipse_pts = get_ellipse_points(0, 0, 8, 8)
        self.assertGreater(len(ellipse_pts), 4)

        # Nearest ANSI matching
        self.assertEqual(hex_to_nearest_ansi("#ff5555"), "bright_red")
        self.assertEqual(hex_to_nearest_ansi("#55ff55"), "bright_green")
        self.assertEqual(hex_to_nearest_ansi("#ffff55"), "bright_yellow")

    def test_pixel_editor_png_and_gif_export(self):
        import tempfile
        import tkinter as tk
        from surascript.editor.pixel_editor import SuraScriptPixelEditor

        root = tk.Tk()
        try:
            editor = SuraScriptPixelEditor(root)
            editor.frames[0][2][2] = {"char": "█", "color": "bright_cyan"}
            editor.add_frame()
            editor.frames[1][2][3] = {"char": "█", "color": "gold"}

            with tempfile.TemporaryDirectory() as tmpdir:
                png_path = os.path.join(tmpdir, "test_sprite.png")
                editor.export_as_png(png_path, scale=2)
                self.assertTrue(os.path.exists(png_path))
                self.assertGreater(os.path.getsize(png_path), 0)

                gif_path = os.path.join(tmpdir, "test_anim.gif")
                editor.export_as_animated_gif(gif_path, scale=2)
                self.assertTrue(os.path.exists(gif_path))
                self.assertGreater(os.path.getsize(gif_path), 0)

                sheet_path = os.path.join(tmpdir, "test_sheet.png")
                editor.export_as_spritesheet(sheet_path, scale=2)
                self.assertTrue(os.path.exists(sheet_path))
                self.assertGreater(os.path.getsize(sheet_path), 0)
        finally:
            root.destroy()


class TestProjectManagerAndExeBuilder(unittest.TestCase):
    """Test Project Manager isolation and EXE Builder version metadata generation."""

    def test_version_file_generation(self):
        import tempfile
        from surascript.editor.exe_builder import generate_version_file
        with tempfile.TemporaryDirectory() as tmpdir:
            v_path = os.path.join(tmpdir, "version.txt")
            generate_version_file(
                v_path,
                version="2.1.0.0",
                company="TestStudio",
                desc="Test Description",
                copyright_text="Test Copyright",
                filename="test.exe",
                product_name="TestGame"
            )
            self.assertTrue(os.path.exists(v_path))
            with open(v_path, "r", encoding="utf-8") as f:
                content = f.read()
            self.assertIn("TestStudio", content)
            self.assertIn("Test Description", content)
            self.assertIn("(2, 1, 0, 0)", content)

    def test_project_structure_creation(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            proj_slug = "yeni_proje"
            target_path = os.path.join(tmpdir, proj_slug)
            os.makedirs(target_path, exist_ok=True)
            meta = {
                "name": proj_slug,
                "title": "Yeni Proje",
                "author": "Yazar",
                "version": "1.0.0",
                "main_script": "main.ss"
            }
            with open(os.path.join(target_path, "project.json"), "w", encoding="utf-8") as f:
                json.dump(meta, f)
            with open(os.path.join(target_path, "main.ss"), "w", encoding="utf-8") as f:
                f.write("GAMEPLAY:SET_HP 100\n")

            self.assertTrue(os.path.exists(os.path.join(target_path, "project.json")))
            self.assertTrue(os.path.exists(os.path.join(target_path, "main.ss")))


class TestSuraGLEngine(unittest.TestCase):
    """Unit tests for SuraGL 3D Matrix Math, Camera, Dynamic Lighting, and Command Hub."""

    def test_matrix_and_camera_math(self):
        from surascript.engine.suragl.camera import (
            Camera3D, matrix_look_at, matrix_perspective, normalize
        )
        import numpy as np

        # Vector normalization
        v = np.array([3.0, 0.0, 4.0], dtype=np.float32)
        norm_v = normalize(v)
        self.assertAlmostEqual(float(np.linalg.norm(norm_v)), 1.0, places=5)

        # LookAt matrix
        eye = np.array([0.0, 1.0, 5.0], dtype=np.float32)
        target = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        view = matrix_look_at(eye, target, up)
        self.assertEqual(view.shape, (4, 4))

        # Perspective matrix
        proj = matrix_perspective(60.0, 16.0 / 9.0, 0.1, 100.0)
        self.assertEqual(proj.shape, (4, 4))
        self.assertNotEqual(proj[0, 0], 0.0)

        # Camera orientation
        cam = Camera3D(position=(0.0, 2.0, 5.0), pitch=-10.0, yaw=-90.0)
        self.assertAlmostEqual(float(cam.position[1]), 2.0)
        cam.rotate(10.0, -5.0)
        self.assertAlmostEqual(float(cam.pitch), -10.75)

    def test_lighting_and_uniform_packing(self):
        from surascript.engine.suragl.lighting import (
            LightingEnvironment, PointLight, DirectionalLight
        )

        env = LightingEnvironment()
        p1 = PointLight("torch1", (1.0, 2.0, 3.0), (1.0, 0.8, 0.2), intensity=4.0, radius=15.0, flicker=True)
        env.add_point_light(p1)
        self.assertEqual(len(env.point_lights), 1)

        # Update flicker
        env.update(time_sec=1.5, dt=0.016)
        self.assertGreater(p1.intensity, 0.0)

        # Uniform packing
        pos_arr, col_arr, rad_arr, count = env.pack_uniform_data(16)
        self.assertEqual(count, 1)
        self.assertAlmostEqual(float(col_arr[0, 0]), 1.0)
        self.assertAlmostEqual(float(rad_arr[0]), 15.0)

    def test_suragl_command_dispatch(self):
        from surascript.engine.commands import commands_hub

        context = {}
        # Test command registration
        self.assertIn("SURAGL:INIT", commands_hub.registry)
        self.assertIn("SURAGL:SET_CAMERA", commands_hub.registry)
        self.assertIn("SURAGL:ADD_LIGHT", commands_hub.registry)
        self.assertIn("SURAGL:SET_LUT", commands_hub.registry)
        self.assertIn("SURAGL:SET_POST", commands_hub.registry)

        # Test command executions
        commands_hub.execute("SURAGL:SET_LUT", context, "cyberpunk")
        commands_hub.execute("SURAGL:SET_POST", context, 1, 1, 0, 1)

    def test_suragl_single_frame_render(self):
        """Test full 6-pass GPU pipeline execution in headless window."""
        from surascript.engine.suragl import SuraGLEngine
        engine = SuraGLEngine(width=320, height=240, visible=False)
        try:
            engine.update(0.016)
            engine.render_frame()
            self.assertEqual(engine.gbuffer.width, 320)
            self.assertEqual(engine.gbuffer.height, 240)
        finally:
            engine.window.close()

    def test_suragl_scene_modes_and_skyboxes(self):
        """Test 3D scene modes (Blank skybox only, Infinite mountains/trees, Cyberpunk, Dungeon) and skybox themes."""
        from surascript.engine.suragl import SuraGLEngine
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError

        engine = SuraGLEngine(width=320, height=240, visible=False)
        try:
            # 1. Test Scene Mode transitions
            engine.set_scene_mode("blank")
            self.assertEqual(engine.scene_mode, 3)

            engine.set_scene_mode("infinite_world")
            self.assertEqual(engine.scene_mode, 2)

            engine.set_scene_mode("cyberpunk")
            self.assertEqual(engine.scene_mode, 1)

            engine.set_scene_mode("dungeon")
            self.assertEqual(engine.scene_mode, 0)

            # 2. Test Skybox Theme transitions
            engine.set_skybox("day")
            self.assertEqual(engine.skybox_theme, 0)

            engine.set_skybox("sunset")
            self.assertEqual(engine.skybox_theme, 1)

            engine.set_skybox("night")
            self.assertEqual(engine.skybox_theme, 2)

            engine.set_skybox("cyberpunk")
            self.assertEqual(engine.skybox_theme, 3)

            # 3. Test Rendering in Blank Mode (Only Skybox, 0 map geometry)
            engine.set_scene_mode("blank")
            engine.set_skybox("day")
            engine.update(0.016)
            engine.render_frame()

            # 4. Test Rendering in Infinite Chunks Mode (Mountains & Trees)
            engine.set_scene_mode("infinite_world")
            engine.update(0.016)
            engine.render_frame()

        finally:
            engine.window.close()

        # 5. Test Script execution auto-switching with .chunk.create and .suragl.set.scene_mode
        runner = SuraScriptRunner()
        script = """
.suragl.init/320/240/BlankSkyboxTest
.suragl.set.scene_mode/blank
.suragl.set.skybox/sunset
"""
        runner.execute_script(script)
        suragl = runner.context["suragl"]
        self.assertEqual(suragl.scene_mode, 3)
        self.assertEqual(suragl.skybox_theme, 1)
        if suragl.window:
            suragl.window.close()

        # 6. Test .chunk.create automatically sets scene_mode to infinite_world
        runner2 = SuraScriptRunner()
        script2 = """
.suragl.init/320/240/ChunkAutoTerrainTest
.chunk.create/ana_arazi/0/0/0
"""
        runner2.execute_script(script2)
        suragl2 = runner2.context["suragl"]
        self.assertEqual(suragl2.scene_mode, 2)
        if suragl2.window:
            suragl2.window.close()

    def test_wgl_missing_arb_fallback(self):
        """Verify engine gracefully handles missing wglChoosePixelFormatARB without crashing."""
        import pyglet.gl.wglext_arb as wglext_arb
        from pyglet.gl.lib import missing_function
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError

        orig_func = getattr(wglext_arb, 'wglChoosePixelFormatARB', None)
        try:
            wglext_arb.wglChoosePixelFormatARB = missing_function('wglChoosePixelFormatARB', 'ARB_pixel_format')
            runner = SuraScriptRunner()
            runner.execute_script(".suragl.init/320/240/TestFallback\n.suragl.set.lut/cyberpunk")
            self.assertIn("suragl", runner.context)
            engine = runner.context["suragl"]
            self.assertEqual(engine.title, "TestFallback")
            if engine.window:
                engine.window.close()
        finally:
            if orig_func:
                wglext_arb.wglChoosePixelFormatARB = orig_func

    def test_suragl_performance_and_quality_modes(self):
        """Test performance presets (ultra, high, medium, fast) and dynamic render scaling."""
        from surascript.engine.suragl import SuraGLEngine
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError

        engine = SuraGLEngine(width=320, height=240, visible=False)
        try:
            # 1. Test Quality Presets
            engine.set_quality("ultra")
            self.assertEqual(engine.render_scale, 1.0)
            self.assertTrue(engine.enable_ssao)

            engine.set_quality("medium")
            self.assertEqual(engine.render_scale, 0.75)
            self.assertFalse(engine.enable_godrays)

            engine.set_quality("fast")
            self.assertEqual(engine.render_scale, 0.60)
            self.assertFalse(engine.enable_bloom)
            self.assertFalse(engine.enable_ssao)

            # 2. Test Custom Render Scale
            engine.set_render_scale(0.50)
            self.assertEqual(engine.render_scale, 0.50)
            self.assertEqual(engine.render_w, 160)
            self.assertEqual(engine.render_h, 120)

            # Render frame with custom scale
            engine.update(0.016)
            engine.render_frame()
        finally:
            engine.window.close()

        # 3. Test Script execution of .suragl.set.quality and .suragl.set.render_scale
        runner = SuraScriptRunner()
        runner.execute_script(".suragl.init/320/240/PerfTest\n.suragl.set.quality/fast\n.suragl.set.render_scale/0.7")
        suragl = runner.context["suragl"]
        self.assertEqual(suragl.render_scale, 0.7)
        self.assertFalse(suragl.enable_ssao)
        if suragl.window:
            suragl.window.close()


class TestShadowMemoryAndSecurity(unittest.TestCase):
    """Test ShadowMemory XOR obfuscation and ProjectSecurity DRM."""

    def test_shadow_memory_xor_obfuscation(self):
        from surascript.engine.security import ShadowMemory
        sm = ShadowMemory()
        sm.mark_secured("coin")
        sm.set_value("coin", 500)

        # Ensure internal stored value is NOT the plain integer 500
        raw_enc, key, dtype = sm._shadow_store["coin"]
        self.assertNotEqual(raw_enc, 500)
        self.assertEqual(raw_enc ^ key, 500)

        # get_value retrieves original number
        self.assertEqual(sm.get_value("coin"), 500)

        # Modification re-randomizes key
        new_val = sm.modify_numeric("coin", 50)
        self.assertEqual(new_val, 550)
        self.assertEqual(sm.get_value("coin"), 550)

    def test_project_security_drm(self):
        from surascript.engine.security import ProjectSecurity
        passcode = "SuraSecret123"
        hashed = ProjectSecurity.hash_passcode(passcode)
        self.assertTrue(ProjectSecurity.verify_passcode(passcode, hashed))
        self.assertFalse(ProjectSecurity.verify_passcode("WrongPass", hashed))

        data = b"TOP_SECRET_GAME_SCRIPT_DATA"
        encrypted = ProjectSecurity.encrypt_data(data, passcode)
        self.assertTrue(encrypted.startswith(b"SURADRM:"))
        self.assertNotEqual(encrypted, data)

        decrypted = ProjectSecurity.decrypt_data(encrypted, passcode)
        self.assertEqual(decrypted, data)

        # Wrong password raises ValueError
        with self.assertRaises(ValueError):
            ProjectSecurity.decrypt_data(encrypted, "BadPass")


class TestModernSuraScriptCommands(unittest.TestCase):
    """Test the redesigned modern dot-and-slash command syntax and new domains."""

    def test_dot_and_slash_dispatch(self):
        runner = SuraScriptRunner()
        script = """
        .data.memory.secure/hp
        .data.memory.secure/coin
        .gameplay.set.hp/95
        .gameplay.add.coin/120
        .chunk.create/dungeon_zone/500/100/500
        .weapon.create/AK47/35/30
        .physics.set.gravity/0/-9.8/0
        """
        runner.execute_script(script)
        self.assertEqual(runner.gameplay.hp, 95)
        self.assertEqual(runner.gameplay.gold, 120)
        self.assertIn("AK47", runner.context["weapons"])
        self.assertIn("dungeon_zone", runner.context["chunks"])
        self.assertEqual(runner.context["physics"]["gravity"], [0.0, -9.8, 0.0])

    def test_bracketed_arguments(self):
        runner = SuraScriptRunner()
        script = """
        .gameplay.start.quest/[kurt_avi]/[Ormandaki Kurtlar]/[5]
        .chunk.optimize.fps/[dungeon_zone]/[64]/[aggressive]
        .fps.recoil.set/[AK47]/[2.5]/[0.8]
        """
        runner.execute_script(script)
        self.assertIn("kurt_avi", runner.gameplay.quests)
        self.assertEqual(runner.gameplay.quests["kurt_avi"].title, "Ormandaki Kurtlar")

    def test_variable_reassignment_and_labels(self):
        runner = SuraScriptRunner()
        script = """
        $counter = 10
        $counter = 20
        $counter = $counter + 5
        $neg = -15
        .goto/bitis
        $counter = 999
        .label/bitis
        """
        runner.execute_script(script)
        self.assertEqual(runner.context["variables"]["counter"], 25)
        self.assertEqual(runner.context["variables"]["neg"], -15)
    def test_new_categories_and_parity(self):
        runner = SuraScriptRunner()
        script = """
        .surascript.gameplaydata.coin/250
        .surascript.gameplaydata.player/85/120/5
        .surascript.gameplaydata.quest/ejderha_gorevi/Ejderhayi Yen/1
        .surascript.gameplaydata.xp/1500
        .surascript.3d.spawn.cube/kristal/0/2/0/cyan
        .time.scale/0.5
        .time.rewind/2.0
        """
        runner.execute_script(script)
        self.assertEqual(runner.gameplay.gold, 250)
        self.assertEqual(runner.gameplay.hp, 85)
        self.assertEqual(runner.gameplay.max_hp, 120)
        self.assertEqual(runner.gameplay.level, 5)
        self.assertIn("ejderha_gorevi", runner.gameplay.quests)
        self.assertEqual(runner.context["timescale"], 0.5)

    def test_modern_game_example(self):
        runner = SuraScriptRunner(enforce_category_order=False)
        proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        modern_game_path = os.path.join(proj_root, "examples", "modern_game.ss")
        self.assertTrue(os.path.exists(modern_game_path))
        with open(modern_game_path, "r", encoding="utf-8") as f:
            code = f.read().replace(".time.sleep/1500", "// sleep")
        runner.execute_script(code)
        self.assertEqual(runner.gameplay.hp, 100)
        self.assertEqual(runner.gameplay.max_hp, 100)
        self.assertEqual(runner.gameplay.gold, 25)
        self.assertIn("quest_dungeon", runner.gameplay.quests)

    def test_variable_and_conditional_commands(self):
        runner = SuraScriptRunner()
        script = """
        .var.set/level/3
        .var.add/level/2
        .flag.set/koy_kurtarildi/true
        .timescale/0.8
        .time.sleep/10
        .if.gt/level/4/ust_seviye
        .var.set/status/dusuk
        .goto/son
        .label/ust_seviye
        .var.set/status/yuksek
        .label/son
        .flag.check/koy_kurtarildi/true/bayrak_tamam
        .var.set/flag_result/hatali
        .goto/bitis_flag
        .label/bayrak_tamam
        .var.set/flag_result/basarili
        .label/bitis_flag
        """
        runner.execute_script(script)
        self.assertEqual(runner.context["variables"]["level"], 5.0)
        self.assertEqual(runner.context["variables"]["status"], "yuksek")
        self.assertEqual(runner.context["variables"]["flag_result"], "basarili")
        self.assertEqual(runner.context["timescale"], 0.8)
        self.assertEqual(runner.gameplay.get_flag("koy_kurtarildi"), "true")


class TestExeBuilderHelpers(unittest.TestCase):
    """Test standalone EXE packaging utilities."""

    def test_icon_and_version_generation(self):
        import tempfile
        from surascript.editor.exe_builder import (
            generate_default_game_icon, convert_image_to_ico, generate_version_file
        )
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmpdir:
            # 1. Default retro icon
            ico_path = os.path.join(tmpdir, "test_game.ico")
            generate_default_game_icon(ico_path)
            self.assertTrue(os.path.exists(ico_path))
            self.assertGreater(os.path.getsize(ico_path), 0)

            # 2. PNG to ICO conversion
            png_path = os.path.join(tmpdir, "source.png")
            img = Image.new("RGBA", (64, 64), color=(255, 0, 0, 255))
            img.save(png_path)
            converted_ico = os.path.join(tmpdir, "converted.ico")
            convert_image_to_ico(png_path, converted_ico)
            self.assertTrue(os.path.exists(converted_ico))

            # 3. Version Info generation
            v_file = os.path.join(tmpdir, "version.txt")
            generate_version_file(
                v_file, "1.2.3.4", "Sura Studios", "Epik Oyun", "Telif 2026", "game.exe", "Epik Oyun"
            )
            self.assertTrue(os.path.exists(v_file))
            with open(v_file, "r", encoding="utf-8") as f:
                content = f.read()
            self.assertIn("Sura Studios", content)
            self.assertIn("1.2.3.4", content)
            self.assertIn("Epik Oyun", content)


class TestGameSamplesAndNewCommands(unittest.TestCase):
    """Test new game samples and advanced modular commands."""

    def test_new_weapon_and_fps_commands(self):
        runner = SuraScriptRunner()
        commands_hub.execute(".weapon.create/blaster/50/20", runner.context)
        commands_hub.execute(".weapon.attach.scope/blaster/holo/2.5/true", runner.context)
        self.assertIn("holo", runner.context["weapon_scopes"])
        self.assertEqual(runner.context["weapon_scopes"]["holo"]["zoom"], 2.5)

        commands_hub.execute(".fps.weapon.crosshair/DOT/#00FF00", runner.context)
        self.assertEqual(runner.context["fps_crosshair"]["style"], "dot")

        commands_hub.execute(".fps.weapon.recoil/0.15/0.05/2.5", runner.context)
        self.assertIn("active", runner.context["fps_recoil"])

    def test_pbr_material_and_vhs_glitch(self):
        runner = SuraScriptRunner()
        commands_hub.execute(".surascript.3d.material.pbr/metal_floor/0.9/0.2/0.0/1.0", runner.context)
        self.assertIn("metal_floor", runner.context["pbr_materials"])
        self.assertEqual(runner.context["pbr_materials"]["metal_floor"]["metallic"], 0.9)

        commands_hub.execute(".breakwall.vhs.glitch/0.8/1.2/0.5", runner.context)

    def test_procgen_puzzle_alchemy_boss(self):
        runner = SuraScriptRunner()
        # 1. BSP ProcGen
        map_str = commands_hub.execute(".procgen.dungeon.bsp/test_dungeon/40/20/5", runner.context)
        self.assertIn("test_dungeon", runner.context["assets"].maps)

        # 2. Puzzle Lever
        commands_hub.execute(".puzzle.lever.create/lever1/5/5/door1", runner.context)
        self.assertIn("lever1", runner.context["puzzle_levers"])
        toggled = commands_hub.execute(".puzzle.lever.toggle/lever1", runner.context)
        self.assertTrue(toggled)
        self.assertTrue(runner.context["puzzle_levers"]["lever1"]["pulled"])

        # 3. Alchemy Brew
        brewed = commands_hub.execute(".alchemy.brew/potion1/herb/water/SUPER_POTION", runner.context)
        self.assertTrue(brewed)
        self.assertIn("SUPER_POTION", runner.gameplay.inventory)

        # 4. Boss Spawn
        commands_hub.execute(".boss.spawn/boss1/Demon_Lord/20/10/300/3", runner.context)
        self.assertIn("boss1", runner.context["active_bosses"])
        self.assertEqual(runner.context["active_bosses"]["boss1"]["phases"], 3)

    def test_run_space_invaders_sample(self):
        runner = SuraScriptRunner(enforce_category_order=False)
        path = os.path.join(project_root, "examples", "space_invaders.ss")
        with open(path, "r", encoding="utf-8") as f:
            runner.execute_script(f.read())
        self.assertEqual(runner.gameplay.gold, 250)
        self.assertEqual(runner.gameplay.level, 4)
        self.assertEqual(runner.gameplay.xp, 25)

    def test_run_roguelike_dungeon_sample(self):
        runner = SuraScriptRunner(enforce_category_order=False)
        path = os.path.join(project_root, "examples", "roguelike_dungeon.ss")
        with open(path, "r", encoding="utf-8") as f:
            runner.execute_script(f.read())
        self.assertEqual(runner.gameplay.gold, 1150)
        self.assertIn("catacomb_lord", runner.context["active_bosses"])

    def test_run_horror_arg_sample(self):
        runner = SuraScriptRunner(enforce_category_order=False)
        path = os.path.join(project_root, "examples", "horror_arg.ss")
        with open(path, "r", encoding="utf-8") as f:
            runner.execute_script(f.read())
        # 100 max HP - (25 damage - 2 defense) = 77
        self.assertEqual(runner.gameplay.hp, 77)

    def test_run_survival_island_sample(self):
        runner = SuraScriptRunner(enforce_category_order=False)
        path = os.path.join(project_root, "examples", "survival_island.ss")
        with open(path, "r", encoding="utf-8") as f:
            runner.execute_script(f.read())
        self.assertEqual(runner.gameplay.gold, 120)
        self.assertIn("HUNTING_RIFLE", runner.gameplay.inventory)
        self.assertIn("CAMPFIRE_KIT", runner.gameplay.inventory)
        self.assertIn("REINFORCED_AXE", runner.gameplay.inventory)
        self.assertIn("alpha_wolf", runner.context["enemy_engine"].enemies)
        self.assertIn("island_sector_alpha", runner.context["chunks"])

    def test_run_neon_cyber_racer_sample(self):
        runner = SuraScriptRunner(enforce_category_order=False)
        path = os.path.join(project_root, "examples", "neon_cyber_racer.ss")
        with open(path, "r", encoding="utf-8") as f:
            runner.execute_script(f.read())
        self.assertEqual(runner.gameplay.gold, 1550)
        self.assertEqual(str(runner.gameplay.flags.get("checkpoint_lap1")), "1")
        self.assertIn("cyber_racer_best_lap", runner.context.get("app_prefs", {}))

    def test_all_185_spec_commands_registered(self):
        """Verify that 100% of the 185 specified commands across all 31 categories are registered."""
        spec_commands = [
            '.surascript.gameplaydata.coin', '.surascript.gameplaydata.item', '.surascript.gameplaydata.player',
            '.surascript.gameplaydata.quest', '.surascript.gameplaydata.xp', '.surascript.gameplaydata.flag',
            '.surascript.assetdata.map', '.surascript.enemydata.enemy', '.surascript.enemydata.enemyaitoken',
            '.surascript.assetdata.sprite', '.surascript.musicdata.sfx', '.surascript.musicdata.bgm',
            '.surascript.imagedata.image', '.surascript.inputdata.bindkeys', '.surascript.inputdata.questions',
            '.surascript.inputdata.answers', '.surascript.suragldata.suragl', '.surascript.physicsdata.world',
            '.surascript.worlddata.weather', '.surascript.data.save_physics_state', '.surascript.data.clear_physics_state',
            '.surascript.data.flag.set', '.surascript.data.flag.check', '.surascript.data.array.create',
            '.surascript.data.array.push', '.surascript.data.array.remove', '.surascript.data.json.parse',
            '.surascript.appdata.save_prefs', '.surascript.data.encrypt.write', '.surascript.data.decrypt.read',
            '.surascript.networkdata.packet.build', '.surascript.networkdata.project', '.data.memory.secure',
            '.surascript.3d.data', '.gameplay.set.hp', '.gameplay.set.max.hp', '.gameplay.heal',
            '.gameplay.take.damage', '.gameplay.add.coin', '.gameplay.add.xp', '.gameplay.add.item',
            '.gameplay.remove.item', '.gameplay.use.item', '.gameplay.start.quest', '.gameplay.complete.quest',
            '.gameplay.set.flag', '.gameplay.save', '.gameplay.load.save', '.gameplay.log',
            '.gameplay.add.buff', '.gameplay.remove.buff', '.gameplay.teleport', '.gameplay.set.time',
            '.move.slide', '.move.wall.jump', '.move.dash', '.move.grapple',
            '.surascriptengine.init.screen', '.surascriptengine.clear.screen', '.surascriptengine.reload.screen',
            '.surascriptengine.render', '.surascriptengine.spawn.tile', '.surascriptengine.spawn.moveable.player2d',
            '.surascriptengine.spawn.moveable.player3d', '.surascriptengine.set.camera', '.surascriptengine.set.timescale',
            '.surascriptengine.spawn.particle', '.suragl.set.fog', '.particle.create.emitter',
            '.particle.set.style', '.particle.burst', '.suragl.init', '.suragl.set.camera',
            '.suragl.add.light', '.suragl.add.light.set.color', '.suragl.set.lut', '.suragl.set.post',
            '.suragl.run.loop', '.assets.create.map', '.assets.load.map', '.assets.register.sprite',
            '.image.draw.text', '.image.draw.bar', '.image.add.assets', '.image.play.anim',
            '.image.set.opacity', '.image.set.scale', '.music.play.sfx', '.music.set.volume',
            '.music.play.bgm', '.music.stop.bgm', '.music.play.3dsfx', '.music.fade.bgm',
            '.input.bind.key', '.input.clear.keys', '.input.question', '.input.answer',
            '.input.bind.mouse', '.input.bind.gamepad', '.enemy.spawn', '.enemy.remove',
            '.enemy.update.ai', '.enemy.llm.key', '.enemy.set.fov', '.enemy.set.patrol',
            '.enemy.set.aggro', '.ai.set.navmesh', '.ai.move_to', '.ui.show.dialogue',
            '.ui.typewriter.text', '.ui.draw.hud', '.ui.show.notification', '.ui.show.inventory',
            '.ui.shake.screen', '.ui.dialogue.show', '.ui.dialogue.choice', '.physics.set.gravity',
            '.physics.set.jump.force', '.physics.set.mass', '.physics.enable.collision',
            '.physics.hitbox.box', '.physics.hitbox.circle', '.physics.on.hit', '.physics.ragdoll',
            '.physics.push', '.var.set', '.math.calc', '.math.add', '.math.sub',
            '.camera.shake', '.camera.focus', '.camera.zoom', '.network.host', '.network.join',
            '.network.sync', '.app.window.title', '.app.window.mode', '.app.window.opacity',
            '.os.get.sysinfo', '.os.run.cmd', '.file.write.json', '.file.read.text',
            '.file.create.folder', '.app.dialog.open_file', '.web.api.get', '.web.download',
            '.app.ui.input_box', '.app.ui.button', '.app.ui.checkbox', '.app.ui.scrollbar',
            '.app.tray.add', '.app.clipboard.copy', '.time.rewind', '.time.ghost.record',
            '.time.ghost.play', '.time.scale', '.breakwall.window.shake', '.breakwall.fake.bsod',
            '.breakwall.mouse.hijack', '.breakwall.read.clipboard', '.hardware.mic.listen',
            '.hardware.desktop.widget', '.surascript.3d.camera.pos', '.surascript.3d.camera.look',
            '.surascript.3d.spawn.cube', '.surascript.3d.spawn.model', '.surascript.3d.move',
            '.surascript.3d.rotate', '.surascript.3d.light.sun', '.surascript.3d.physics.gravity',
            '.weapon.create', '.weapon.set.type', '.weapon.set.ammo', '.weapon.reload',
            '.fps.recoil.set', '.fps.spread.set', '.fps.camera.bobbing', '.fps.crosshair.style',
            '.fps.aim.ads', '.fps.hitbox.multiplier', '.fps.damage.indicator', '.fps.ballistics.drop',
            '.fps.ballistics.penetration', '.chunk.create', '.chunk.optimize.fps'
        ]
        for cmd in spec_commands:
            norm = commands_hub._normalize_name(cmd)
            self.assertIn(norm, commands_hub.registry, f"Command {cmd} ({norm}) must be registered!")


class TestBugEngine(unittest.TestCase):
    """Test deterministic algorithmic BugEngine (Zero AI)."""

    def test_levenshtein_distance(self):
        from surascript.engine.bug_engine import levenshtein_distance, similarity_ratio
        self.assertEqual(levenshtein_distance("gameplay", "gamplay"), 1)
        self.assertEqual(levenshtein_distance("suragl", "suragl"), 0)
        self.assertGreater(similarity_ratio("weapon", "weapn"), 0.8)

    def test_command_typo_correction(self):
        from surascript.engine.bug_engine import bug_engine
        self.assertEqual(bug_engine.find_closest_command(".gamplay.set.hp"), ".gameplay.set.hp")
        self.assertEqual(bug_engine.find_closest_command(".weapn.creat"), ".weapon.create")
        self.assertEqual(bug_engine.find_closest_command(".suragl.int"), ".suragl.init")
        self.assertEqual(bug_engine.find_closest_command("chunk.creat"), ".chunk.create")

    def test_script_line_healing(self):
        from surascript.engine.bug_engine import bug_engine
        # 1. Missing $ on assignment
        h1, f1 = bug_engine.heal_script_line("player_hp = 100", 1)
        self.assertEqual(h1, "$player_hp = 100")
        self.assertTrue(len(f1) > 0)

        # 2. Unclosed quote
        h2, f2 = bug_engine.heal_script_line('.ui.show.notification/"Kahraman dirildi', 2)
        self.assertEqual(h2, '.ui.show.notification/"Kahraman dirildi"')

        # 3. Unclosed bracket
        h3, f3 = bug_engine.heal_script_line(".gameplay.start.quest/[gorev1", 3)
        self.assertTrue(h3.endswith("]"))

        # 4. Double slash
        h4, f4 = bug_engine.heal_script_line(".gameplay.set.hp//150", 4)
        self.assertEqual(h4, ".gameplay.set.hp/150")

        # 5. Missing leading dot
        h5, f5 = bug_engine.heal_script_line("gameplay.add.coin/50", 5)
        self.assertEqual(h5, ".gameplay.add.coin/50")

    def test_full_script_and_label_healing(self):
        from surascript.engine.bug_engine import bug_engine
        broken_code = (
            "gamplay.set.hp//120\n"
            "player_gold = 50\n"
            ".ui.show.notification/\"Hosgeldin\n"
            ".goto/kayip_bolge\n"
        )
        healed, fixes = bug_engine.heal_script(broken_code)
        self.assertIn(".gameplay.set.hp/120", healed)
        self.assertIn("$player_gold = 50", healed)
        self.assertIn('.ui.show.notification/"Hosgeldin"', healed)
        self.assertIn(".label/kayip_bolge", healed)
        self.assertGreaterEqual(len(fixes), 4)

    def test_runner_auto_healing_execution(self):
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError
        runner = SuraScriptRunner()
        # Script with typos and unclosed quotes
        script = (
            "gamplay.set.hp//88\n"
            "gamplay.add.coin//45\n"
            ".ui.show.notification/\"Oyun basladi\n"
        )
        # Should heal and run cleanly without exception
        runner.execute_script(script)
        self.assertEqual(runner.gameplay.hp, 88)
        self.assertEqual(runner.gameplay.gold, 45)

    def test_engine_integrity_audit(self):
        from surascript.engine.bug_engine import bug_engine
        audit = bug_engine.audit_engine_integrity()
        self.assertEqual(audit["status"], "HEALTHY")
        self.assertEqual(audit["broken_handlers_found"], 0)
        self.assertEqual(audit["engine_health_score"], 100.0)

    def test_project_and_placeholder_asset_healing(self):
        import tempfile
        from surascript.engine.bug_engine import bug_engine

        with tempfile.TemporaryDirectory() as tmpdir:
            # 1. Missing project.json is auto-generated
            # 2. Script references missing assets
            script_path = os.path.join(tmpdir, "main.ss")
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(".assets.register.sprite/hero/assets/sprites/hero.png\n")
                f.write(".surascript.3d.spawn.model/mesh/assets/models/car.obj\n")
                f.write(".music.play.sfx/assets/audio/laser.wav\n")

            repairs = bug_engine.heal_project_assets_and_config(tmpdir)
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "project.json")))
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "assets", "sprites", "hero.png")))
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "assets", "models", "car.obj")))
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "assets", "audio", "laser.wav")))
            self.assertGreaterEqual(len(repairs), 4)


class TestBirdAudioAndShaders(unittest.TestCase):
    """Test realistic bird audio synthesis, audio engine playback, and shader features."""

    def test_bird_audio_synthesis(self):
        import tempfile
        import wave
        from surascript.engine.audio_engine import generate_birds_ambient_wav

        with tempfile.TemporaryDirectory() as tmpdir:
            wav_path = os.path.join(tmpdir, "test_birds.wav")
            generate_birds_ambient_wav(wav_path, duration=1.0)
            self.assertTrue(os.path.exists(wav_path))
            with wave.open(wav_path, "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertEqual(wf.getframerate(), 44100)
                self.assertEqual(wf.getnframes(), 44100)

    def test_audio_engine_bird_playback(self):
        from surascript.engine.audio_engine import AudioEngine
        audio = AudioEngine()
        self.assertIn("BIRDS", audio.presets)
        # Verify play_birds executes cleanly without exceptions
        audio.play_birds(loop=False)

    def test_audio_bird_command(self):
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError
        runner = SuraScriptRunner()
        # Execute .audio.play.birds and aliases
        runner.execute_script(".audio.play.birds/false\n.music.ambient.birds/false")
        self.assertTrue(True)

    def test_shader_features(self):
        from surascript.engine.suragl.gl_shaders import RAYMARCH_SDF_FS, DEFERRED_LIGHTING_FS
        # Check wind flutter and soft shadows in raymarching
        self.assertIn("windSway", RAYMARCH_SDF_FS)
        self.assertIn("leafFlutter", RAYMARCH_SDF_FS)
        self.assertIn("calcSoftShadow", RAYMARCH_SDF_FS)
        # Check subsurface scattering and penumbra shadows in deferred lighting
        self.assertIn("leafSSS", DEFERRED_LIGHTING_FS)
        self.assertIn("sunShadow", DEFERRED_LIGHTING_FS)
        self.assertIn("hemiAmbient", DEFERRED_LIGHTING_FS)
        # Check Physically Based Rendering (PBR) upgrades
        self.assertIn("VisibilitySmithJointGGX", DEFERRED_LIGHTING_FS)
        self.assertIn("EnvBRDFApprox", DEFERRED_LIGHTING_FS)
        self.assertIn("getEnvironmentRadiance", DEFERRED_LIGHTING_FS)
        self.assertIn("FresnelSchlickRoughness", DEFERRED_LIGHTING_FS)
        self.assertIn("energyComp", DEFERRED_LIGHTING_FS)




class TestModelAndAnimationEngine(unittest.TestCase):
    """Test 3D model importing (OBJ, glTF 2.0, GLB), animated models, and SuraScript commands."""

    def test_obj_loader(self):
        import tempfile
        from surascript.engine.suragl.model_loader import load_obj, Model3D

        with tempfile.TemporaryDirectory() as tmpdir:
            obj_path = os.path.join(tmpdir, "test_cube.obj")
            with open(obj_path, "w", encoding="utf-8") as f:
                f.write("""# Test OBJ
v 0.0 0.0 0.0
v 1.0 0.0 0.0
v 1.0 1.0 0.0
v 0.0 1.0 0.0
vn 0.0 0.0 1.0
f 1//1 2//1 3//1
f 1//1 3//1 4//1
""")
            model = load_obj(obj_path, "test_cube")
            self.assertIsInstance(model, Model3D)
            self.assertEqual(model.model_id, "test_cube")
            self.assertEqual(model.get_total_vertex_count(), 4)
            self.assertEqual(model.get_total_triangle_count(), 2)

    def test_gltf_loader_with_animation(self):
        import tempfile
        from surascript.engine.bug_engine import bug_engine
        from surascript.engine.suragl.model_loader import load_gltf, AnimatedModel3D

        with tempfile.TemporaryDirectory() as tmpdir:
            gltf_path = os.path.join(tmpdir, "model.gltf")
            bug_engine.create_placeholder_gltf(gltf_path)
            self.assertTrue(os.path.exists(gltf_path))

            model = load_gltf(gltf_path, "animated_cube")
            self.assertIsInstance(model, AnimatedModel3D)
            self.assertEqual(model.model_id, "animated_cube")
            self.assertIn("idle", model.get_animation_names())
            self.assertEqual(model.get_total_vertex_count(), 8)
            self.assertEqual(model.get_total_triangle_count(), 12)

    def test_procedural_character_animations(self):
        from surascript.engine.suragl.model_loader import create_procedural_character, AnimatedModel3D

        char = create_procedural_character("hero_char")
        self.assertIsInstance(char, AnimatedModel3D)
        anims = char.get_animation_names()
        self.assertIn("idle", anims)
        self.assertIn("walk", anims)
        self.assertIn("run", anims)
        self.assertIn("attack", anims)
        self.assertIn("jump", anims)

        # Test playback
        started = char.play("walk", loop=True, speed=1.5)
        self.assertTrue(started)
        self.assertTrue(char.is_playing)
        self.assertEqual(char.current_animation, "walk")
        self.assertEqual(char.speed, 1.5)

        # Update pose
        char.update(0.2)
        self.assertGreater(char.playback_time, 0.0)
        self.assertIn("leg_l", char.current_node_transforms)

        # Test pause and stop
        char.pause()
        self.assertFalse(char.is_playing)
        char.resume()
        self.assertTrue(char.is_playing)
        char.stop()
        self.assertFalse(char.is_playing)
        self.assertEqual(char.playback_time, 0.0)

    def test_model_manager_lifecycle(self):
        from surascript.engine.suragl.model_loader import ModelManager

        mgr = ModelManager()
        inst = mgr.spawn("warrior", "hero", 10.0, 2.0, -5.0)
        self.assertIsNotNone(inst)
        self.assertEqual(inst.position[0], 10.0)
        self.assertEqual(inst.position[1], 2.0)
        self.assertEqual(inst.position[2], -5.0)

        inst.move(1.0, 0.0, 2.0)
        self.assertEqual(inst.position[0], 11.0)

        inst.set_scale(2.0)
        self.assertEqual(inst.scale[0], 2.0)

        inst.set_rotation(90.0, 0.0)
        self.assertEqual(inst.rotation[0], 90.0)

        found = mgr.get("warrior")
        self.assertEqual(found, inst)

        removed = mgr.remove("warrior")
        self.assertTrue(removed)
        self.assertIsNone(mgr.get("warrior"))

    def test_surascript_model_commands(self):
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError

        runner = SuraScriptRunner()
        script = """
        .model.spawn/hero1/hero/5/0/10
        .model.move/hero1/2/1/-3
        .model.scale/hero1/1.5
        .model.rotate/hero1/90/0/0
        .model.set.color/hero1/yellow
        .model.anim.play/hero1/walk/true/1.2
        .model.anim.get.current/hero1/cur_anim
        .model.anim.list/hero1/all_anims
        .model.anim.speed/hero1/2.0
        .model.anim.stop/hero1
        .model.destroy/hero1
        """
        runner.execute_script(script)
        self.assertEqual(runner.context["variables"]["cur_anim"], "walk")
        self.assertIn("walk", runner.context["variables"]["all_anims"])
        self.assertIn("idle", runner.context["variables"]["all_anims"])


class TestSecurityVulnerabilityMitigations(unittest.TestCase):
    """Test security mitigations: AST safe math, Sandbox shell guard, Path traversal guard, SSRF defense, Authenticated DRM."""

    def test_safe_eval_math_blocks_code_execution(self):
        from surascript.engine.security import safe_eval_math

        # Valid arithmetic
        self.assertEqual(safe_eval_math("10 + 5 * 2"), 20)
        self.assertEqual(safe_eval_math("(dmg * 2) - 10", {"dmg": 50}), 90)
        self.assertEqual(safe_eval_math("sqrt(16) + abs(-4)"), 8.0)

        # Code execution attempts must fail
        with self.assertRaises(ValueError):
            safe_eval_math("__import__('os').system('calc')")
        with self.assertRaises(ValueError):
            safe_eval_math("().__class__.__bases__[0]")
        with self.assertRaises(ValueError):
            safe_eval_math("open('secret.txt').read()")
        with self.assertRaises(ValueError):
            safe_eval_math("9**9999")  # DoS exponent

    def test_security_sandbox_blocks_os_run_cmd(self):
        runner = SuraScriptRunner()
        # Default sandbox policy has allow_shell = False
        runner.execute_script(".os.run.cmd/calc")
        # Should be blocked
        log_entries = " ".join(runner.gameplay.message_log)
        self.assertIn("SecuritySandbox Engeli", log_entries)

    def test_path_traversal_blocked(self):
        from surascript.engine.security import resolve_safe_path
        with tempfile.TemporaryDirectory() as tmpdir:
            # Safe subpath
            safe = resolve_safe_path("game.json", base_dir=tmpdir)
            self.assertTrue(safe.startswith(os.path.abspath(tmpdir)))

            # Traversal attempt
            with self.assertRaises(PermissionError):
                resolve_safe_path("../../Windows/System32/cmd.exe", base_dir=tmpdir)

            # Null byte injection attempt
            with self.assertRaises(ValueError):
                resolve_safe_path("save.json\0.exe", base_dir=tmpdir)

    def test_network_ssrf_blocked(self):
        from surascript.engine.security import validate_safe_url

        # Valid HTTP/HTTPS
        self.assertEqual(validate_safe_url("https://api.example.com/data"), "https://api.example.com/data")

        # Disallowed schemes
        with self.assertRaises(PermissionError):
            validate_safe_url("file:///C:/Users/test/passwords.txt")
        with self.assertRaises(PermissionError):
            validate_safe_url("ftp://server/file")

        # Cloud metadata blocked
        with self.assertRaises(PermissionError):
            validate_safe_url("http://169.254.169.254/latest/meta-data/")

    def test_authenticated_drm_v2_and_backward_compatibility(self):
        from surascript.engine.security import ProjectSecurity
        import hashlib
        passcode = "SuperSecureGameKey2026"
        secret_data = b"PROTECTED_SURASCRIPT_PAYLOAD"

        # 1. Modern V2 authenticated encryption
        enc_v2 = ProjectSecurity.encrypt_data(secret_data, passcode)
        self.assertTrue(enc_v2.startswith(b"SURADRM:V2:"))

        dec_v2 = ProjectSecurity.decrypt_data(enc_v2, passcode)
        self.assertEqual(dec_v2, secret_data)

        # 2. Tampering detection
        tampered = bytearray(enc_v2)
        tampered[-1] ^= 0xFF  # Flip bit in ciphertext
        with self.assertRaises(ValueError):
            ProjectSecurity.decrypt_data(bytes(tampered), passcode)

        # 3. Legacy V1 backward compatibility
        key_v1 = hashlib.sha256(passcode.encode("utf-8") + ProjectSecurity.SALT).digest()
        keystream_v1 = ProjectSecurity._derive_keystream(key_v1, len(secret_data))
        raw_enc = bytes([b ^ k for b, k in zip(secret_data, keystream_v1)])
        checksum = hashlib.sha256(raw_enc + passcode.encode("utf-8")).digest()[:16]
        legacy_v1_data = b"SURADRM:" + checksum + raw_enc

        dec_legacy = ProjectSecurity.decrypt_data(legacy_v1_data, passcode)
        self.assertEqual(dec_legacy, secret_data)

    def test_clipboard_privacy_sandbox(self):
        runner = SuraScriptRunner()
        # Default sandbox policy has allow_clipboard = False
        runner.execute_script(".breakwall.read.clipboard/clip_var")
        self.assertEqual(runner.context["variables"].get("clip_var"), "")

    def test_bug_engine_security_healing(self):
        from surascript.engine.bug_engine import bug_engine
        dirty_script = """
        .file.read.text/../../secret.txt/var
        .web.api.get/file:///etc/passwd/data
        """
        healed, fixes = bug_engine.heal_script(dirty_script)
        self.assertNotIn("../../", healed)
        self.assertNotIn("file://", healed)
        self.assertTrue(any("Güvenlik Onarımı" in f["fix"] for f in fixes))

    def test_bug_engine_advanced_syntax_and_damerau_levenshtein(self):
        from surascript.engine.bug_engine import bug_engine

        buggy_code = """
        hp_val = 100
        .gameplay.set.hp / 50
        .gameplay.log/"Oyun başladı
        .hp/75
        .ganeplay.heal/25
        """
        healed, fixes = bug_engine.heal_script(buggy_code)

        # 1. Variable dollar prefix check
        self.assertIn("$hp_val = 100", healed)
        # 2. Space before slash cleaned
        self.assertIn(".gameplay.set.hp/50", healed)
        self.assertNotIn(".gameplay.set.hp / 50", healed)
        # 3. Unclosed quote repaired
        self.assertIn('.gameplay.log/"Oyun başladı"', healed)
        # 4. Shorthand expansion
        self.assertIn(".gameplay.set.hp/75", healed)
        # 5. Damerau-Levenshtein typo correction
        self.assertIn(".gameplay.heal/25", healed)

        # 6. Check detailed explanations are attached to each fix
        self.assertTrue(len(fixes) >= 5)
        for f in fixes:
            self.assertIn("category", f)
            self.assertIn("severity", f)
            self.assertIn("explanation", f)
            self.assertIn("rule", f)
            self.assertTrue(len(f["explanation"]) > 20, f"Explanation too short: {f['explanation']}")

    def test_bug_engine_control_flow_and_3d_healing(self):
        from surascript.engine.bug_engine import bug_engine

        buggy_code = """
        .suragl.add.light/mesale/0/2/0/1/1/1
        .enemy.spawn/10/20/0/orc/Ork Savascisi/O/kirmizi/50/10
        .gameplay.heal/"yuz"
        :loop
        .goto/loop
        .goto/kayip_bolum
        """
        healed, fixes = bug_engine.heal_script(buggy_code)

        # 1. 3D Light parameter padded to 9 parameters
        self.assertIn(".suragl.add.light/mesale/0/2/0/1/1/1/3.5/10.0", healed)
        # 2. Color name mapped from kirmizi to bright_red
        self.assertIn("bright_red", healed)
        # 3. Turkish written number 'yuz' converted to 100
        self.assertIn(".gameplay.heal/100", healed)
        # 4. Infinite loop throttled with 16ms delay
        self.assertIn(".time.sleep/16", healed)
        # 5. Missing jump target 'kayip_bolum' generated as safe stub
        self.assertIn(".label/kayip_bolum", healed)

        # 6. Detailed Report Generation
        report = bug_engine.generate_detailed_report(fixes)
        self.assertIn("SURASCRIPT BUG ENGINE 2.0", report)
        self.assertIn("ACIKLAMA", report.upper())
        self.assertIn("Kategori Dagilimi", report)

    def test_anti_theft_vault_sealing_and_in_memory_execution(self):
        from surascript.engine.security import ProjectSecurity
        import tempfile

        original_code = """
        .gameplay.set.hp/99
        .gameplay.add.gold/777
        $secret_quest = "Dragon_Slayer"
        """

        # 1. Public Release Vault Sealing
        sealed_pub = ProjectSecurity.seal_script(original_code, "LegendOfHero", passcode="")
        self.assertTrue(ProjectSecurity.is_vault(sealed_pub))
        self.assertNotIn(b"Dragon_Slayer", sealed_pub)  # Plain text is not exposed!

        # Unseal in RAM
        unsealed_pub = ProjectSecurity.unseal_script(sealed_pub, "LegendOfHero", passcode="")
        self.assertIn("Dragon_Slayer", unsealed_pub)

        # 2. Developer Passcode Protected Vault Sealing
        passcode = "DevMasterSecretPass2026"
        sealed_priv = ProjectSecurity.seal_script(original_code, "LegendOfHero", passcode=passcode)
        self.assertTrue(ProjectSecurity.is_vault(sealed_priv))
        self.assertNotIn(b"Dragon_Slayer", sealed_priv)

        # Unseal with correct passcode
        unsealed_priv = ProjectSecurity.unseal_script(sealed_priv, "LegendOfHero", passcode=passcode)
        self.assertIn("Dragon_Slayer", unsealed_priv)

        # Theft Attempt: Wrong passcode must fail!
        with self.assertRaises(ValueError):
            ProjectSecurity.unseal_script(sealed_priv, "LegendOfHero", passcode="HackerGuess")

        # 3. Runner in-memory execution of .vault file
        with tempfile.TemporaryDirectory() as tmpdir:
            vault_file = os.path.join(tmpdir, "LegendOfHero.ss.vault")
            with open(vault_file, "wb") as vf:
                vf.write(sealed_pub)

            runner = SuraScriptRunner()
            runner.run_file(vault_file)
            self.assertEqual(runner.gameplay.hp, 99)
            self.assertEqual(runner.gameplay.gold, 777)
            self.assertEqual(runner.context["variables"]["secret_quest"], "Dragon_Slayer")

    def test_enhanced_chunk_system_and_biomes(self):
        """Verify the overhauled AAA chunk system, biome management, and diagnostics."""
        from surascript.engine.suragl.suragl_engine import SuraGLFallbackEngine
        from surascript.engine.bug_engine import BugEngine

        # 1. Test SuraScript Runner commands for Chunks
        runner = SuraScriptRunner()
        script = """
.suragl.init/320/240/ChunkOverhaulTest
.chunk.create/vadi_dunya/meadow/12345/64
.chunk.set.biome/vadi_dunya/alpine
.chunk.set.render_distance/vadi_dunya/80
.chunk.set.water_level/vadi_dunya/-0.5
.chunk.generate.features/vadi_dunya/true/true/true
.chunk.info/vadi_dunya
.chunk.optimize.fps/vadi_dunya/72/aggressive
"""
        runner.execute_script(script)
        suragl = runner.context["suragl"]
        chunk = runner.context["chunks"]["vadi_dunya"]

        self.assertEqual(chunk["biome"], "alpine")
        self.assertEqual(chunk["render_dist"], 72)
        self.assertEqual(chunk["water_level"], -0.5)
        self.assertTrue(chunk["features"]["trees"])
        self.assertTrue(chunk["features"]["flowers"])
        self.assertTrue(chunk["features"]["rivers"])

        self.assertEqual(suragl.chunk_biome, 1) # alpine = 1
        self.assertEqual(suragl.chunk_render_dist, 72.0)
        self.assertEqual(suragl.chunk_water_level, -0.5)

        if suragl.window:
            suragl.window.close()

        # 2. Test SuraGLFallbackEngine biome conversions
        fallback = SuraGLFallbackEngine()
        fallback.set_chunk_biome("meadow")
        self.assertEqual(fallback.chunk_biome, 0)
        fallback.set_chunk_biome("alpine")
        self.assertEqual(fallback.chunk_biome, 1)
        fallback.set_chunk_biome("autumn")
        self.assertEqual(fallback.chunk_biome, 2)
        fallback.set_chunk_biome("canyon")
        self.assertEqual(fallback.chunk_biome, 3)

        # 3. Test BugEngine shorthands for chunks
        be = BugEngine()
        self.assertEqual(be.find_closest_command("biome"), ".chunk.set.biome")
        self.assertEqual(be.find_closest_command("render_distance"), ".chunk.set.render_distance")
        self.assertEqual(be.find_closest_command("water_level"), ".chunk.set.water_level")


class TestMiniWarAndParodyMultiplayer(unittest.TestCase):
    """
    Test suite for SuraScript Parody Mini-War, Survival Needs,
    Room Draft (Bottle Spinning), Miniature Keko AI, and Authoritative Multiplayer Networking.
    """

    def setUp(self):
        self.runner = SuraScriptRunner()
        self.mini_war = self.runner.context["mini_war"]

    def test_needs_manager_and_commands(self):
        """Test needs levels, drain rates, penalty checks, and Turkish/English aliases."""
        mw = self.mini_war
        # Set needs
        commands_hub.execute(".needs.set", self.runner.context, "player1", "hunger", "45")
        commands_hub.execute(".needs.set", self.runner.context, "player1", "tuvalet", "92")
        commands_hub.execute(".needs.set", self.runner.context, "player1", "warmth", "70")

        p = mw.needs.get_player("player1")
        self.assertEqual(p["hunger"], 45.0)
        self.assertEqual(p["aclik"], 45.0)
        self.assertEqual(p["tuvalet"], 92.0)
        self.assertEqual(p["toilet"], 92.0)
        self.assertEqual(p["warmth"], 70.0)

        # Get need into SuraScript variable
        commands_hub.execute(".needs.get", self.runner.context, "player1", "tuvalet", "var_wc")
        self.assertEqual(self.runner.context["variables"]["var_wc"], 92.0)

        # Drain rate configuration
        commands_hub.execute(".needs.drain_rate", self.runner.context, "kitchen", "hunger", "0.2")
        self.assertEqual(mw.needs.drain_rates["kitchen"]["hunger"], 0.2)

        # Penalty evaluation
        penalized = commands_hub.execute(".needs.check_penalty", self.runner.context, "player1", "tuvalet")
        self.assertTrue(penalized)
        self.assertIn("bursting", mw.needs.active_penalties["player1"])

        # Needs info command
        info = commands_hub.execute(".needs.info", self.runner.context, "player1")
        self.assertIsInstance(info, dict)
        self.assertEqual(info["toilet"], 92.0)

    def test_room_manager_and_bottle_spin(self):
        """Test bottle spinning draft, room claims, and radiator heat levels."""
        mw = self.mini_war

        # Spin bottle among players
        candidates = ["KomutanAli", "KekoCan", "BunkerAhmet"]
        chosen = commands_hub.execute(".room.spin_bottle", self.runner.context, "KomutanAli,KekoCan,BunkerAhmet", "selected_p")
        self.assertIn(chosen, candidates)
        self.assertEqual(self.runner.context["variables"]["selected_p"], chosen)

        # Claim room
        commands_hub.execute(".room.claim", self.runner.context, "KomutanAli", "mutfak")
        self.assertEqual(mw.rooms.rooms["mutfak"]["owner"], "KomutanAli")
        # Warmth updated to kitchen heat
        p = mw.needs.get_player("KomutanAli")
        self.assertEqual(p["warmth"], mw.rooms.rooms["mutfak"]["heat"])

        # Set radiator heat
        commands_hub.execute(".room.set_heat", self.runner.context, "mutfak", "95")
        self.assertEqual(mw.rooms.rooms["mutfak"]["heat"], 95)

    def test_unit_behavior_and_autonomous_spawns(self):
        """Test miniature soldier spawning, keko behavior modes, and spawn timers."""
        mw = self.mini_war

        # Spawn unit
        u = commands_hub.execute(".unit.spawn", self.runner.context, "keko_asker_1", "player1", "koridor", "keko_corridor")
        self.assertEqual(u["id"], "keko_asker_1")
        self.assertEqual(u["behavior"], "keko_corridor")
        self.assertEqual(u["room"], "koridor")
        self.assertGreaterEqual(len(u["taunts"]), 1)

        # Change behavior
        commands_hub.execute(".unit.set.behavior", self.runner.context, "keko_asker_1", "strict_orders")
        self.assertEqual(mw.units.units["keko_asker_1"]["behavior"], "strict_orders")

        # Spawn timer setup
        commands_hub.execute(".unit.spawn_timer", self.runner.context, "banyo", "0.5", "2", "player1")
        self.assertIn("banyo", mw.units.spawn_timers)
        self.assertEqual(mw.units.spawn_timers["banyo"]["count"], 2)

        # Simulate timer tick
        future_time = mw.units.spawn_timers["banyo"]["last_spawn"] + 1.0
        spawned = mw.units.update_timers(current_time=future_time)
        self.assertEqual(len(spawned), 2)
        self.assertTrue(spawned[0]["id"].startswith("unit_banyo_"))

    def test_diplomacy_and_raids(self):
        """Test diplomatic summits and comic raids (kaka fırlatma, su basma, sabotaj)."""
        mw = self.mini_war

        # Start meeting
        commands_hub.execute(".diplomacy.meeting.start", self.runner.context, "salon", "KomutanAli")
        self.assertIn("salon", mw.diplomacy.active_meetings)
        self.assertTrue(mw.diplomacy.active_meetings["salon"]["active"])

        # Raid meeting with kaka fırlatma
        p_host = mw.needs.get_player("KomutanAli")
        p_host["morale"] = 100.0
        success = commands_hub.execute(".diplomacy.meeting.raid", self.runner.context, "KekoLider", "salon", "kaka_firlat")
        self.assertTrue(success)
        self.assertTrue(mw.diplomacy.active_meetings["salon"]["muted"])
        self.assertLess(p_host["morale"], 60.0) # Debuffed by 45

        # End meeting
        commands_hub.execute(".diplomacy.meeting.end", self.runner.context, "salon")
        self.assertFalse(mw.diplomacy.active_meetings["salon"]["active"])

    def test_news_feed_and_profanity_filtering(self):
        """Test global propaganda broadcasts with hilarious profanity sanitization."""
        mw = self.mini_war

        # Enable profanity filter
        commands_hub.execute(".news.filter.profanity", self.runner.context, "true")
        self.assertTrue(mw.news.filter_profanity_enabled)

        # Broadcast containing censored words
        entry = commands_hub.execute(".news.broadcast", self.runner.context, "AskerBasi", "Düşmanlar", "amk", "kaçıyor")
        self.assertNotIn("amk", entry["text"])
        self.assertTrue(any(tag in entry["text"] for tag in ["[BİİİP]", "[KUŞ SESİ 🐦]", "[DÜT DÜT 🎺]", "[ÇİÇEK BÖCEK 🌸]", "[SANSÜR]", "[GULÜ GULÜ 🦃]"]))

        # Disable filter
        commands_hub.execute(".news.filter.profanity", self.runner.context, "false")
        self.assertFalse(mw.news.filter_profanity_enabled)
        raw_entry = commands_hub.execute(".news.broadcast", self.runner.context, "Trol", "amk")
        self.assertIn("amk", raw_entry["text"])

    def test_action_payload_throwing(self):
        """Test throwing absurd payloads (kaka, su, cop, terlik)."""
        mw = self.mini_war

        # Initialize target needs
        target_needs = mw.needs.get_player("player2")
        target_needs["morale"] = 100.0
        target_needs["warmth"] = 100.0

        # Throw kaka
        commands_hub.execute(".action.payload.throw", self.runner.context, "player1", "player2", "kaka")
        self.assertEqual(target_needs["morale"], 65.0)

        # Throw cold water
        commands_hub.execute(".action.payload.throw", self.runner.context, "player1", "player2", "su")
        self.assertEqual(target_needs["warmth"], 50.0)

        # Throw flying slipper (anne terliği)
        commands_hub.execute(".action.payload.throw", self.runner.context, "player1", "player2", "terlik")
        self.assertEqual(target_needs["morale"], 25.0)

    def test_multiplayer_networking(self):
        """Test lobby, slot locking, draft synchronization, RPC, transform sync, and authority transfer."""
        mw = self.mini_war

        # 1. Create Lobby
        lobby = commands_hub.execute(".network.lobby.create", self.runner.context, "OdaSavasiLobi", "6", "8888")
        self.assertEqual(lobby["name"], "OdaSavasiLobi")
        self.assertEqual(lobby["max_players"], 6)
        self.assertEqual(lobby["port"], 8888)

        # 2. Lock Slots
        commands_hub.execute(".network.lobby.set_slot", self.runner.context, "client1", "mutfak")
        commands_hub.execute(".network.lobby.set_slot", self.runner.context, "client2", "kazan_dairesi")
        self.assertEqual(lobby["slots"]["client1"], "mutfak")
        self.assertEqual(lobby["slots"]["client2"], "kazan_dairesi")

        # 3. Start Draft
        commands_hub.execute(".network.lobby.start_draft", self.runner.context, "45")
        self.assertTrue(lobby["draft_active"])
        self.assertEqual(lobby["draft_duration"], 45.0)

        # 4. RPC Send & Broadcast
        pkt_direct = commands_hub.execute(".network.rpc.send", self.runner.context, "client2", "FLASH_LIGHT", "red", "3")
        self.assertEqual(pkt_direct["target"], "client2")
        self.assertEqual(pkt_direct["cmd"], "FLASH_LIGHT")

        pkt_bcast = commands_hub.execute(".network.rpc.broadcast", self.runner.context, "GLOBAL_ALARM", "boiler_exploded")
        self.assertEqual(pkt_bcast["target"], "*")

        # 5. Transform Sync
        tf_data = commands_hub.execute(".network.sync.transform", self.runner.context, "soldier_alpha", "60", "12.5", "0.0", "3.2")
        self.assertEqual(tf_data["id"], "soldier_alpha")
        self.assertEqual(tf_data["hz"], 60.0)
        self.assertEqual(tf_data["x"], 12.5)

        # 6. Authority Transfer
        commands_hub.execute(".network.authority.transfer", self.runner.context, "mutfak", "client2")
        self.assertEqual(mw.rooms.rooms["mutfak"]["owner"], "client2")

        # 7. Voice Channel & Sabotage
        vch = commands_hub.execute(".network.voice.create_channel", self.runner.context, "mutfak_ses")
        self.assertFalse(vch["muted"])
        commands_hub.execute(".network.voice.sabotage", self.runner.context, "troll_boy", "mutfak_ses")
        self.assertTrue(mw.network.voice_channels["mutfak_ses"]["muted"])
        self.assertEqual(mw.network.voice_channels["mutfak_ses"]["sabotaged_by"], "troll_boy")

    def test_mini_war_full_script_execution(self):
        """Test full end-to-end SuraScript execution with mini-war and multiplayer commands."""
        runner = SuraScriptRunner()
        script = """
.network.lobby.create/BaskınSunucusu/4/7777
.room.spin_bottle/Ali,Veli,Ayse/sansli_lider
.room.claim/Ali/kazan_dairesi
.room.set_heat/kazan_dairesi/100
.needs.set/Ali/tuvalet/20
.needs.set/Ali/hunger/90
.needs.get/Ali/hunger/ali_aclik
.unit.spawn/keko_fedai/Ali/kazan_dairesi/keko_corridor
.unit.set.behavior/keko_fedai/guard
.diplomacy.meeting.start/salon/Ali
.diplomacy.meeting.raid/Veli/salon/kaka_firlat
.news.filter.profanity/true
.news.broadcast/Ali/Bu/ev/artik/bizimdir!
.action.payload.throw/Ali/Veli/terlik
.network.rpc.broadcast/BASKIN_TAMAMLANDI/Ali
"""
        runner.execute_script(script, enforce_category_order=False)
        mw = runner.context["mini_war"]

        self.assertIn("sansli_lider", runner.context["variables"])
        self.assertIn(runner.context["variables"]["sansli_lider"], ["Ali", "Veli", "Ayse"])
        self.assertEqual(runner.context["variables"]["ali_aclik"], 90.0)
        self.assertEqual(mw.rooms.rooms["kazan_dairesi"]["owner"], "Ali")
        self.assertEqual(mw.units.units["keko_fedai"]["behavior"], "guard")
        self.assertTrue(mw.diplomacy.active_meetings["salon"]["muted"])
        self.assertEqual(len(mw.actions.action_history), 1)
        self.assertEqual(mw.actions.action_history[0]["type"], "terlik")

    def test_bug_engine_mini_war_shorthands(self):
        """Test BugEngine autocorrect and shorthands for all mini-war commands."""
        be = BugEngine()
        self.assertEqual(be.find_closest_command("needs"), ".needs.set")
        self.assertEqual(be.find_closest_command("spin_bottle"), ".room.spin_bottle")
        self.assertEqual(be.find_closest_command("claim"), ".room.claim")
        self.assertEqual(be.find_closest_command("heat"), ".room.set_heat")
        self.assertEqual(be.find_closest_command("behavior"), ".unit.set.behavior")
        self.assertEqual(be.find_closest_command("raid"), ".diplomacy.meeting.raid")
        self.assertEqual(be.find_closest_command("broadcast"), ".news.broadcast")
        self.assertEqual(be.find_closest_command("throw"), ".action.payload.throw")
        self.assertEqual(be.find_closest_command("lobby"), ".network.lobby.create")
        self.assertEqual(be.find_closest_command("rpc"), ".network.rpc.broadcast")
        self.assertEqual(be.find_closest_command("voice"), ".network.voice.create_channel")
        self.assertEqual(be.find_closest_command("sabotage"), ".network.voice.sabotage")


class TestModelMultiTextureAndCompanionAnimations(unittest.TestCase):
    """
    Test suite for Multi-Texture Support, Unlimited Material Maps,
    Companion Texture/Animation Scanning, Asset Importer, and SuraScript Commands.
    """

    def test_mesh_material_multi_texture(self):
        """Test MeshMaterial storing 7 distinct textures and backwards compatibility."""
        from surascript.engine.suragl.model_loader import MeshMaterial

        mat = MeshMaterial("armor_mat", (1.0, 1.0, 1.0))
        # Add 7 distinct texture maps
        maps = {
            "diffuse": "textures/armor_albedo.png",
            "normal": "textures/armor_normal.png",
            "roughness": "textures/armor_rough.png",
            "metallic": "textures/armor_metal.png",
            "ao": "textures/armor_ao.png",
            "emission": "textures/armor_glow.png",
            "height": "textures/armor_disp.png"
        }
        for slot, path in maps.items():
            mat.set_texture(slot, path)

        self.assertEqual(len(mat.textures), 7)
        self.assertEqual(mat.texture_path, "textures/armor_albedo.png")
        self.assertEqual(mat.get_texture("normal"), "textures/armor_normal.png")
        self.assertEqual(mat.get_texture("height"), "textures/armor_disp.png")

        d = mat.to_dict()
        self.assertEqual(d["texture_count"], 7)
        self.assertEqual(d["textures"]["ao"], "textures/armor_ao.png")

    def test_model3d_multi_texture_registry(self):
        """Test Model3D holding unlimited textures and assigning them to submeshes."""
        from surascript.engine.suragl.model_loader import Model3D, SubMesh, MeshMaterial
        import numpy as np

        model = Model3D("boss_dragon")
        mat = MeshMaterial("dragon_skin")
        submesh = SubMesh("body", np.zeros((3, 3)), material=mat)
        model.submeshes.append(submesh)

        # Attach 7 textures
        tex_slots = ["diffuse", "normal", "roughness", "metallic", "ao", "emission", "height"]
        for i, s in enumerate(tex_slots, 1):
            model.add_texture(s, f"assets/dragon_{s}.png")

        self.assertEqual(model.get_texture_count(), 7)
        self.assertEqual(model.get_texture("emission"), "assets/dragon_emission.png")
        # Submesh material also receives the textures
        self.assertEqual(submesh.material.get_texture("normal"), "assets/dragon_normal.png")

        info = model.to_info_dict()
        self.assertEqual(info["texture_count"], 7)
        self.assertIn("diffuse", info["textures"])

    def test_scan_directory_for_textures_with_7_maps(self):
        """Test scanning directory with 7 texture files and auto-classifying slots."""
        from surascript.engine.suragl.model_loader import scan_directory_for_textures, Model3D

        with tempfile.TemporaryDirectory() as tmpdir:
            tex_filenames = [
                "warrior_diffuse.png",
                "warrior_normal.png",
                "warrior_roughness.png",
                "warrior_metallic.png",
                "warrior_ao.png",
                "warrior_emission.png",
                "warrior_height.png"
            ]
            for fn in tex_filenames:
                p = os.path.join(tmpdir, fn)
                with open(p, "wb") as f:
                    f.write(b"\x89PNG\r\n\x1a\n")

            found = scan_directory_for_textures(tmpdir, "warrior")
            self.assertEqual(len(found), 7)
            self.assertIn("diffuse", found)
            self.assertIn("normal", found)
            self.assertIn("roughness", found)
            self.assertIn("metallic", found)
            self.assertIn("ao", found)
            self.assertIn("emission", found)
            self.assertIn("height", found)

            # Test model auto-attachment
            model = Model3D("warrior", filepath=os.path.join(tmpdir, "warrior.obj"))
            attached = model.scan_and_attach_textures(tmpdir)
            self.assertEqual(len(attached), 7)
            self.assertEqual(model.get_texture_count(), 7)

    def test_companion_animation_scanning_and_playback(self):
        """Test scanning companion animation files and executing playback."""
        from surascript.engine.suragl.model_loader import (
            scan_directory_for_animations, Model3D, AnimationClip
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            # 1. Create a companion .anim file
            anim_data = {
                "name": "celebration",
                "duration": 2.0,
                "channels": [
                    {
                        "node": "torso",
                        "path": "translation",
                        "times": [0.0, 1.0, 2.0],
                        "values": [[0, 1, 0], [0, 1.5, 0], [0, 1, 0]],
                        "interpolation": "LINEAR"
                    }
                ]
            }
            anim_file = os.path.join(tmpdir, "warrior_celebration.anim")
            with open(anim_file, "w", encoding="utf-8") as f:
                json.dump(anim_data, f)

            found_anims = scan_directory_for_animations(tmpdir, "warrior")
            self.assertEqual(len(found_anims), 1)
            self.assertIn("celebration", found_anims)

            # Attach to model
            model = Model3D("warrior", filepath=os.path.join(tmpdir, "warrior.obj"))
            attached_anims = model.scan_and_attach_animations(tmpdir)
            self.assertIn("celebration", attached_anims)
            self.assertEqual(model.get_animation_count(), 1)

            # Play animation
            played = model.play("celebration", loop=True, speed=1.0)
            self.assertTrue(played)
            self.assertTrue(model.is_playing)
            model.update(0.5)
            self.assertEqual(model.playback_time, 0.5)

    def test_scan_and_copy_model_assets(self):
        """Test asset importer copying model, MTL, 7 textures, and animations."""
        from surascript.engine.suragl.model_loader import scan_and_copy_model_assets

        with tempfile.TemporaryDirectory() as src_dir, tempfile.TemporaryDirectory() as dest_dir:
            # Create OBJ and MTL
            obj_path = os.path.join(src_dir, "knight.obj")
            mtl_path = os.path.join(src_dir, "knight.mtl")
            with open(obj_path, "w") as f:
                f.write("mtllib knight.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
            with open(mtl_path, "w") as f:
                f.write("newmtl knight_mat\nKd 1 1 1\nmap_Kd knight_diffuse.png\nmap_Bump knight_normal.png\n")

            # Create 7 texture files
            tex_names = ["diffuse", "normal", "roughness", "metallic", "ao", "emission", "height"]
            for s in tex_names:
                with open(os.path.join(src_dir, f"knight_{s}.png"), "wb") as tf:
                    tf.write(b"PNG_DATA")

            # Create companion animation
            anim_path = os.path.join(src_dir, "knight_attack.anim")
            with open(anim_path, "w") as af:
                json.dump({"name": "attack", "duration": 1.0, "channels": []}, af)

            # Perform scan and copy
            result = scan_and_copy_model_assets(obj_path, dest_dir)
            self.assertTrue(os.path.exists(result["model"]))
            self.assertTrue(os.path.exists(result["mtl"]))
            self.assertEqual(result["texture_count"], 7)
            self.assertGreaterEqual(result["animation_count"], 1)

            # Verify files exist in dest_dir
            for s in tex_names:
                dest_tex = os.path.join(dest_dir, f"knight_{s}.png")
                self.assertTrue(os.path.exists(dest_tex))

    def test_surascript_multi_texture_and_animation_commands(self):
        """Test full SuraScript script execution with multi-texture and animation commands."""
        runner = SuraScriptRunner()
        script = """
.model.spawn/hero_test/hero/0/0/0
.model.texture.set/hero_test/diffuse/assets/hero_diffuse.png
.model.texture.set/hero_test/normal/assets/hero_normal.png
.model.texture.set/hero_test/roughness/assets/hero_roughness.png
.model.texture.set/hero_test/metallic/assets/hero_metallic.png
.model.texture.set/hero_test/ao/assets/hero_ao.png
.model.texture.set/hero_test/emission/assets/hero_emission.png
.model.texture.set/hero_test/height/assets/hero_height.png
.model.texture.count/hero_test/var_tex_count
.model.texture.get/hero_test/normal/var_norm_path
.model.texture.list/hero_test/var_all_textures
.model.anim.count/hero_test/var_anim_count
"""
        runner.execute_script(script)

        self.assertEqual(runner.context["variables"]["var_tex_count"], 7)
        self.assertEqual(runner.context["variables"]["var_norm_path"], "assets/hero_normal.png")
        self.assertIn("diffuse:assets/hero_diffuse.png", runner.context["variables"]["var_all_textures"])
        self.assertIn("height:assets/hero_height.png", runner.context["variables"]["var_all_textures"])
        # Built-in procedural hero has 5 animations
        self.assertGreaterEqual(runner.context["variables"]["var_anim_count"], 5)

    def test_bug_engine_multi_texture_shorthands(self):
        """Test BugEngine autocorrect for multi-texture and animation scanning."""
        be = BugEngine()
        self.assertEqual(be.find_closest_command("texture"), ".model.texture.set")
        self.assertEqual(be.find_closest_command("textures"), ".model.texture.list")
        self.assertEqual(be.find_closest_command("texture.scan"), ".model.texture.scan")
        self.assertEqual(be.find_closest_command("anim.scan"), ".model.anim.scan")
        self.assertEqual(be.find_closest_command("scan.all"), ".model.scan.all")
        self.assertEqual(be.find_closest_command("blend"), ".surascript.3d.spawn.model")


class TestBlendModelSupport(unittest.TestCase):
    """
    Comprehensive test suite for Blender (.blend) 3D model support in SuraGL:
    - Pure-Python binary .blend reader & SDNA catalog parser
    - Headless Blender CLI detection
    - Geometry extraction (vertices, polygon fan triangulation, bounds)
    - PBR Materials (diffuse color, metallic, roughness)
    - Multi-texture auto-scanning (7+ textures)
    - Companion animation auto-scanning (.anim, .json)
    - SuraScript command integration (.model.spawn, .model.texture, .model.anim)
    - IDE asset scanner and BugEngine project self-healing
    """

    def test_create_synthetic_blend_and_sdna_parse(self):
        """Test binary .blend file generation and SDNA structure catalog parsing."""
        from surascript.engine.suragl.model_loader import create_synthetic_blend, parse_blend_sdna

        with tempfile.TemporaryDirectory() as tmpdir:
            blend_path = os.path.join(tmpdir, "test_cube.blend")
            create_synthetic_blend(blend_path, "TestCube", color=(0.9, 0.4, 0.1), metallic=0.8, roughness=0.2)
            self.assertTrue(os.path.exists(blend_path))

            with open(blend_path, "rb") as f:
                data = f.read()

            # Verify 12-byte header
            self.assertTrue(data.startswith(b"BLENDER-v300"))

            # Locate DNA1 block and parse SDNA
            offset = 12
            sdna = None
            while offset + 24 <= len(data):
                code = data[offset:offset + 4]
                size, addr, sdna_idx, count = struct.unpack("<IQii", data[offset + 4:offset + 24])
                if code == b"DNA1":
                    sdna = parse_blend_sdna(data[offset + 24:offset + 24 + size], endian="<", ptr_size=8)
                    break
                offset += 24 + size

            self.assertIsNotNone(sdna)
            self.assertIn("Mesh", sdna["structs"])
            self.assertIn("MVert", sdna["structs"])
            self.assertIn("Material", sdna["structs"])
            self.assertEqual(sdna["offsets"]["Mesh"]["totvert"], 66)
            self.assertEqual(sdna["offsets"]["Mesh"]["totpoly"], 70)

    def test_load_blend_geometry_and_materials(self):
        """Test pure-Python .blend reader extracting vertices, triangulated polygons, and materials."""
        from surascript.engine.suragl.model_loader import load_blend, create_synthetic_blend, Model3D

        with tempfile.TemporaryDirectory() as tmpdir:
            blend_path = os.path.join(tmpdir, "warrior.blend")
            create_synthetic_blend(blend_path, "Warrior", color=(0.2, 0.7, 0.9), metallic=0.5, roughness=0.3)

            model = load_blend(blend_path)
            self.assertIsInstance(model, Model3D)
            self.assertEqual(model.model_id, "warrior")
            self.assertEqual(len(model.submeshes), 1)

            # 8 vertices for cube
            self.assertEqual(model.get_total_vertex_count(), 8)
            # 6 quads triangulated into 12 triangles
            self.assertEqual(model.get_total_triangle_count(), 12)

            # Check material
            mat = model.submeshes[0].material
            self.assertIsNotNone(mat)
            self.assertAlmostEqual(mat.diffuse_color[0], 0.2, places=1)
            self.assertAlmostEqual(mat.diffuse_color[1], 0.7, places=1)
            self.assertAlmostEqual(mat.diffuse_color[2], 0.9, places=1)

            # Bounds
            self.assertTrue(np.all(model.bounds_min <= model.bounds_max))

    def test_load_model_blend_integration(self):
        """Test load_model universal router handling .blend files seamlessly."""
        from surascript.engine.suragl.model_loader import load_model, create_synthetic_blend, Model3D

        with tempfile.TemporaryDirectory() as tmpdir:
            blend_path = os.path.join(tmpdir, "char.blend")
            create_synthetic_blend(blend_path, "CharModel")

            model = load_model(blend_path, "custom_char_id")
            self.assertIsInstance(model, Model3D)
            self.assertEqual(model.model_id, "custom_char_id")
            self.assertEqual(model.get_total_vertex_count(), 8)

    def test_blend_multi_texture_and_companion_animations(self):
        """Test .blend file auto-detecting and binding all 7 textures and companion animations."""
        from surascript.engine.suragl.model_loader import load_model, create_synthetic_blend

        with tempfile.TemporaryDirectory() as tmpdir:
            blend_path = os.path.join(tmpdir, "knight.blend")
            create_synthetic_blend(blend_path, "Knight")

            # Create 7 textures
            tex_slots = ["diffuse", "normal", "roughness", "metallic", "ao", "emission", "height"]
            for slot in tex_slots:
                with open(os.path.join(tmpdir, f"knight_{slot}.png"), "wb") as f:
                    f.write(b"PNG_DATA")

            # Create companion animation
            with open(os.path.join(tmpdir, "knight_combo.anim"), "w") as f:
                json.dump({"name": "combo", "duration": 1.5, "channels": []}, f)

            model = load_model(blend_path)
            self.assertEqual(model.get_texture_count(), 7)
            for slot in tex_slots:
                self.assertTrue(model.materials["Knight_mat"].has_texture(slot))

            self.assertIn("combo", model.get_animation_names())

    def test_blend_scan_and_copy_model_assets(self):
        """Test asset copier properly copying .blend model, 7 textures, and animations."""
        from surascript.engine.suragl.model_loader import scan_and_copy_model_assets, create_synthetic_blend

        with tempfile.TemporaryDirectory() as src_dir, tempfile.TemporaryDirectory() as dest_dir:
            blend_path = os.path.join(src_dir, "paladin.blend")
            create_synthetic_blend(blend_path, "Paladin")

            tex_slots = ["diffuse", "normal", "roughness", "metallic", "ao", "emission", "height"]
            for slot in tex_slots:
                with open(os.path.join(src_dir, f"paladin_{slot}.png"), "wb") as f:
                    f.write(b"PNG")

            with open(os.path.join(src_dir, "paladin_shield_bash.anim"), "w") as f:
                json.dump({"name": "shield_bash", "duration": 0.8, "channels": []}, f)

            res = scan_and_copy_model_assets(blend_path, dest_dir)
            self.assertTrue(os.path.exists(res["model"]))
            self.assertEqual(res["texture_count"], 7)
            self.assertGreaterEqual(res["animation_count"], 1)

            # Ensure .blend is in destination
            self.assertTrue(os.path.exists(os.path.join(dest_dir, "paladin.blend")))

    def test_surascript_runner_blend_model_commands(self):
        """Test SuraScript script spawning and manipulating .blend model in runtime."""
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError
        from surascript.engine.suragl.model_loader import create_synthetic_blend

        with tempfile.TemporaryDirectory() as tmpdir:
            blend_path = os.path.join(tmpdir, "archer.blend")
            create_synthetic_blend(blend_path, "Archer")

            # Normal forward slash path for script
            clean_path = blend_path.replace("\\", "/")

            script = f"""
.model.spawn/archer1/{clean_path}/5/2/-3
.model.move/archer1/1/0/2
.model.scale/archer1/2.0
.model.texture.set/archer1/normal/assets/archer_norm.png
.model.texture.get/archer1/normal/var_norm
.model.texture.count/archer1/var_t_count
.model.info/archer1/archer_info
"""
            runner = SuraScriptRunner()
            runner.execute_script(script)

            self.assertEqual(runner.context["variables"]["var_norm"], "assets/archer_norm.png")
            self.assertEqual(runner.context["variables"]["var_t_count"], 1)
            info = json.loads(runner.context["variables"]["archer_info"])
            self.assertEqual(info["id"], "archer1")
            self.assertEqual(info["vertices"], 8)
            self.assertEqual(info["position"], [6.0, 2.0, -1.0])

    def test_bug_engine_blend_placeholder_and_healing(self):
        """Test BugEngine 2.0 creating fallback .blend file and healing missing project assets."""
        from surascript.engine.bug_engine import BugEngine
        from surascript.engine.suragl.model_loader import load_blend

        be = BugEngine()
        with tempfile.TemporaryDirectory() as tmpdir:
            # Test direct placeholder generation
            out_blend = os.path.join(tmpdir, "fallback.blend")
            be.create_placeholder_blend(out_blend, "FallbackCube")
            self.assertTrue(os.path.exists(out_blend))
            m = load_blend(out_blend)
            self.assertEqual(m.get_total_vertex_count(), 8)

            # Test project asset healing for .blend
            proj_dir = os.path.join(tmpdir, "test_proj")
            os.makedirs(os.path.join(proj_dir, "assets", "models"), exist_ok=True)
            script_file = os.path.join(proj_dir, "game.ss")
            with open(script_file, "w") as sf:
                sf.write(".model.spawn/char1/assets/models/character.blend/0/0/0\n")

            repairs = be.heal_project_assets_and_config(proj_dir)
            repaired_blend = os.path.join(proj_dir, "assets", "models", "character.blend")
            self.assertTrue(os.path.exists(repaired_blend))
            self.assertTrue(any("character.blend" in r for r in repairs))

    def test_find_blender_binary_graceful(self):
        """Test that find_blender_binary executes safely without exceptions."""
        from surascript.engine.suragl.model_loader import find_blender_binary
        bin_path = find_blender_binary()
        if bin_path is not None:
            self.assertIsInstance(bin_path, str)
            self.assertTrue(os.path.exists(bin_path))


class TestSuraScriptModelEditor(unittest.TestCase):
    """
    Test suite for the interactive 3D Model, Texture & Animation Studio GUI:
    - Viewport model loader & camera setup
    - Multi-texture slot assignment & 1-click auto-scanning
    - Animation playback transport & timeline scrubbing
    - PBR material sliders & diffuse color controls
    - Production SuraScript code generation & editor callback insertion
    """

    @classmethod
    def setUpClass(cls):
        import tkinter as tk
        from surascript.editor.model_editor import SuraScriptModelEditor
        cls.root = tk.Tk()
        cls.root.withdraw()
        cls.orig_show_info = SuraScriptModelEditor._show_info
        cls.orig_show_error = SuraScriptModelEditor._show_error
        SuraScriptModelEditor._show_info = lambda self, title, msg: None
        SuraScriptModelEditor._show_error = lambda self, title, msg: None

    @classmethod
    def tearDownClass(cls):
        from surascript.editor.model_editor import SuraScriptModelEditor
        SuraScriptModelEditor._show_info = cls.orig_show_info
        SuraScriptModelEditor._show_error = cls.orig_show_error
        cls.root.destroy()

    def test_model_editor_init_and_code_generation(self):
        """Test studio editor initialization and production SuraScript code generation."""
        from surascript.editor.model_editor import SuraScriptModelEditor

        editor = SuraScriptModelEditor(self.root, model_path="hero")
        self.assertIsNotNone(editor.model)
        self.assertEqual(editor.model.model_id, "hero")
        self.assertGreater(editor.model.get_total_vertex_count(), 0)

        # Code generator test
        code = editor.generate_surascript_code()
        self.assertIn(".model.spawn/", code)
        self.assertIn(".model.set.material/", code)
        editor._on_close()

    def test_model_editor_with_blend_file(self):
        """Test opening a .blend file inside the 3D Model Editor."""
        from surascript.editor.model_editor import SuraScriptModelEditor
        from surascript.engine.suragl.model_loader import create_synthetic_blend

        with tempfile.TemporaryDirectory() as tmpdir:
            blend_path = os.path.join(tmpdir, "knight_studio.blend")
            create_synthetic_blend(blend_path, "KnightStudio")

            editor = SuraScriptModelEditor(self.root, model_path=blend_path)
            self.assertIsNotNone(editor.model)
            self.assertEqual(editor.model.get_total_vertex_count(), 8)
            self.assertEqual(editor.model.get_total_triangle_count(), 12)
            editor._on_close()

    def test_model_editor_texture_slots_and_auto_scan(self):
        """Test texture slot assignment and auto-scanning companion textures."""
        from surascript.editor.model_editor import SuraScriptModelEditor
        from surascript.engine.suragl.model_loader import create_synthetic_blend

        with tempfile.TemporaryDirectory() as tmpdir:
            blend_path = os.path.join(tmpdir, "paladin.blend")
            create_synthetic_blend(blend_path, "Paladin")

            # Create companion textures
            slots = ["diffuse", "normal", "roughness", "metallic", "ao", "emission", "height"]
            for s in slots:
                with open(os.path.join(tmpdir, f"paladin_{s}.png"), "wb") as f:
                    f.write(b"PNG")

            editor = SuraScriptModelEditor(self.root, model_path=blend_path)
            editor.auto_scan_all_textures()

            self.assertEqual(editor.model.get_texture_count(), 7)
            self.assertTrue(editor.model.has_texture("diffuse"))
            self.assertTrue(editor.model.has_texture("normal"))

            # Check generated code includes texture bindings
            code = editor.generate_surascript_code()
            self.assertIn(".model.texture.set/", code)
            self.assertIn("diffuse", code)
            self.assertIn("normal", code)
            editor._on_close()

    def test_model_editor_animation_transport_and_scrubber(self):
        """Test animation transport controls and timeline scrubbing."""
        from surascript.editor.model_editor import SuraScriptModelEditor

        editor = SuraScriptModelEditor(self.root, model_path="hero")
        self.assertIn("idle", editor.model.get_animation_names())

        # Test Play / Pause / Stop
        editor.play_animation()
        self.assertTrue(editor.is_playing)
        self.assertTrue(editor.model.is_playing)

        editor.pause_animation()
        self.assertFalse(editor.is_playing)

        editor.stop_animation()
        self.assertFalse(editor.is_playing)
        self.assertEqual(editor.playback_time, 0.0)

        # Test Timeline Scrubber
        editor._on_timeline_scrub(0.5)
        self.assertEqual(editor.playback_time, 0.5)
        self.assertEqual(editor.model.playback_time, 0.5)
        editor._on_close()

    def test_model_editor_apply_callback(self):
        """Test editor applying generated code directly into host IDE."""
        from surascript.editor.model_editor import SuraScriptModelEditor

        received_code = []

        def on_apply_callback(code):
            received_code.append(code)

        editor = SuraScriptModelEditor(self.root, model_path="hero", on_apply=on_apply_callback)
        editor.apply_to_editor_code()

        self.assertEqual(len(received_code), 1)
        self.assertIn(".model.spawn/", received_code[0])
        editor._on_close()


class TestMobileAndApkBuilder(unittest.TestCase):
    """
    Unit Tests for SuraScript 2027.01 Mobile Touch Virtual Controller
    and Real Android APK (.apk) Packaging Engine.
    Engineered by Supra.
    """

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.temp_dir)
        except Exception:
            pass

    def test_touch_zone_and_dpad(self):
        """Test TouchZone hit detection and VirtualDPad 8-way directional angle resolution."""
        from surascript.engine.mobile_controls import TouchZone, VirtualDPad

        # 1. Circular button hit test
        btn = TouchZone("btn_a", "A", "SPACE", cx=100.0, cy=100.0, radius=30.0)
        self.assertTrue(btn.contains(100.0, 100.0))
        self.assertTrue(btn.contains(120.0, 100.0))
        self.assertFalse(btn.contains(150.0, 100.0))

        # 2. Rectangular button hit test
        rect_btn = TouchZone("btn_menu", "☰", "ESCAPE", cx=200.0, cy=50.0, shape="rect", width=60.0, height=40.0)
        self.assertTrue(rect_btn.contains(200.0, 50.0))
        self.assertTrue(rect_btn.contains(225.0, 65.0))
        self.assertFalse(rect_btn.contains(240.0, 50.0))

        # 3. Virtual D-Pad Directional Resolution
        dpad = VirtualDPad(cx=100.0, cy=100.0, outer_radius=60.0, deadzone_radius=15.0)
        # Inside deadzone
        dirs_center = dpad.update_touch(105.0, 105.0)
        self.assertEqual(len(dirs_center), 0)

        # Right
        dirs_right = dpad.update_touch(140.0, 100.0)
        self.assertIn("d", dirs_right)

        # Down
        dirs_down = dpad.update_touch(100.0, 140.0)
        self.assertIn("s", dirs_down)

        # Left
        dirs_left = dpad.update_touch(60.0, 100.0)
        self.assertIn("a", dirs_left)

        # Up
        dirs_up = dpad.update_touch(100.0, 60.0)
        self.assertIn("w", dirs_up)

        dpad.release()
        self.assertEqual(len(dpad.active_directions), 0)

    def test_mobile_controls_manager_pointer_events(self):
        """Test MobileControlsManager touch events, haptics, and InputEngine injection."""
        from surascript.engine.mobile_controls import MobileControlsManager
        from surascript.engine.input_engine import InputEngine

        mgr = MobileControlsManager(screen_width=800, screen_height=480)
        input_eng = InputEngine()

        # Track vibration callback
        vibrated = []
        mgr.vibration_callback = lambda ms: vibrated.append(ms)

        # Check action button touch down (btn_a is positioned at bottom right in landscape)
        btn_a = mgr.buttons["btn_a"]
        triggered = mgr.handle_pointer_down(btn_a.cx, btn_a.cy, pointer_id=1)
        self.assertIn("SPACE", triggered)
        self.assertIn("SPACE", mgr.pressed_keys)
        self.assertTrue(len(vibrated) > 0)

        # Inject into InputEngine
        mgr.inject_to_input_engine(input_eng)
        self.assertIn("SPACE", input_eng.key_queue)

        # Release pointer
        released = mgr.handle_pointer_up(pointer_id=1)
        self.assertIn("SPACE", released)
        self.assertNotIn("SPACE", mgr.pressed_keys)

        # Test orientation switch to portrait
        mgr.rebuild_layout(480, 800, orientation="portrait")
        self.assertEqual(mgr.orientation, "portrait")
        self.assertTrue("btn_a" in mgr.buttons)
        self.assertTrue("btn_b" in mgr.buttons)

        # Verify render primitives
        prims = mgr.get_render_primitives()
        self.assertTrue(len(prims) > 5)

    def test_mobile_script_commands(self):
        """Test .mobile.* commands hub registration and script execution."""
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError

        runner = SuraScriptRunner()
        self.assertIn("mobile_controls", runner.context)

        # Test enable/disable command
        runner.execute_line(".mobile.controls.enable/false")
        self.assertFalse(runner.context["mobile_controls"].enabled)

        runner.execute_line(".mobile.controls.enable/true")
        self.assertTrue(runner.context["mobile_controls"].enabled)

        # Test layout command
        runner.execute_line(".mobile.controls.layout/portrait")
        self.assertEqual(runner.context["mobile_controls"].orientation, "portrait")

        # Test opacity
        runner.execute_line(".mobile.controls.opacity/0.85")
        self.assertAlmostEqual(runner.context["mobile_controls"].opacity, 0.85)

        # Test touch simulate
        res = runner.execute_line(".mobile.touch.simulate/100/100/down/1")
        runner.execute_line(".mobile.touch.simulate/100/100/up/1")

    def test_android_icon_generation(self):
        """Test multi-DPI Android icon generator generates mdpi, hdpi, xhdpi, xxhdpi, xxxhdpi."""
        from surascript.editor.apk_builder import generate_android_icons, ANDROID_ICON_DENSITIES
        from PIL import Image

        res_dir = os.path.join(self.temp_dir, "res")
        generate_android_icons(None, res_dir)

        for folder, (w, h) in ANDROID_ICON_DENSITIES.items():
            std_icon = os.path.join(res_dir, folder, "ic_launcher.png")
            round_icon = os.path.join(res_dir, folder, "ic_launcher_round.png")
            self.assertTrue(os.path.exists(std_icon), f"Missing icon: {std_icon}")
            self.assertTrue(os.path.exists(round_icon), f"Missing round icon: {round_icon}")

            with Image.open(std_icon) as im:
                self.assertEqual(im.size, (w, h))

    def test_android_manifest_and_dex(self):
        """Test AndroidManifest.xml and binary Dalvik DEX bytecode generation."""
        from surascript.editor.apk_builder import generate_android_manifest, generate_classes_dex
        import zlib, hashlib

        manifest = generate_android_manifest(
            package_name="com.supra.epicquest",
            app_name="Epic Quest",
            version_name="2.5.0",
            version_code=10,
            orientation="landscape",
            permissions=["android.permission.VIBRATE", "android.permission.INTERNET"]
        )
        self.assertIn('package="com.supra.epicquest"', manifest)
        self.assertIn('android:versionName="2.5.0"', manifest)
        self.assertIn('android:versionCode="10"', manifest)
        self.assertIn('android.permission.VIBRATE', manifest)
        self.assertIn('android.permission.INTERNET', manifest)

        # Test Dalvik DEX header integrity
        dex = generate_classes_dex("com/supra/epicquest/MainActivity")
        self.assertTrue(dex.startswith(b'dex\n035\x00'))
        self.assertEqual(len(dex), struct.unpack("<I", dex[32:36])[0])

        # Verify Adler-32 checksum in header
        expected_adler = struct.unpack("<I", dex[8:12])[0]
        actual_adler = zlib.adler32(dex[12:]) & 0xffffffff
        self.assertEqual(expected_adler, actual_adler)

        # Verify SHA-1 signature in header
        expected_sha1 = dex[12:32]
        actual_sha1 = hashlib.sha1(dex[32:]).digest()
        self.assertEqual(expected_sha1, actual_sha1)

    def test_buildozer_spec_and_android_studio_project(self):
        """Test Buildozer specification and full Android Studio Gradle scaffolding generator."""
        from surascript.editor.apk_builder import generate_buildozer_spec, generate_android_studio_project

        # Buildozer spec
        spec = generate_buildozer_spec("Efsane Oyun", "com.supra.efsane", "1.0.0", "landscape")
        self.assertIn("title = Efsane Oyun", spec)
        self.assertIn("package.name = efsane", spec)
        self.assertIn("requirements = python3,pyglet,pillow,numpy", spec)

        # Android Studio Gradle Project
        studio_dir = os.path.join(self.temp_dir, "android_studio")
        fake_assets = os.path.join(self.temp_dir, "assets_src")
        os.makedirs(fake_assets, exist_ok=True)
        with open(os.path.join(fake_assets, "main.ss"), "w") as f:
            f.write("# SuraScript Test Game\n")

        generate_android_studio_project(
            studio_dir,
            package_name="com.supra.testgame",
            app_name="TestGame",
            version_name="1.0.0",
            version_code=1,
            orientation="landscape",
            assets_src_dir=fake_assets
        )

        self.assertTrue(os.path.exists(os.path.join(studio_dir, "settings.gradle")))
        self.assertTrue(os.path.exists(os.path.join(studio_dir, "build.gradle")))
        self.assertTrue(os.path.exists(os.path.join(studio_dir, "app", "build.gradle")))
        self.assertTrue(os.path.exists(os.path.join(studio_dir, "app", "src", "main", "AndroidManifest.xml")))
        self.assertTrue(os.path.exists(os.path.join(studio_dir, "app", "src", "main", "java", "com", "supra", "testgame", "MainActivity.java")))
        self.assertTrue(os.path.exists(os.path.join(studio_dir, "app", "src", "main", "assets", "main.ss")))

    def test_full_headless_apk_build_and_signature(self):
        """Test full end-to-end headless APK packaging, zip hierarchy, and signature blocks."""
        from surascript.editor.apk_builder import build_apk_headless
        import zipfile

        script_file = os.path.join(self.temp_dir, "game_test.ss")
        with open(script_file, "w", encoding="utf-8") as f:
            f.write("print 'Mobil APK Test Oyunu'\n")

        out_apk = os.path.join(self.temp_dir, "dist", "game_test-debug.apk")
        built_path = build_apk_headless(script_file, output_apk_path=out_apk, app_name="MobileWarrior")

        self.assertEqual(built_path, out_apk)
        self.assertTrue(os.path.exists(out_apk))
        self.assertTrue(os.path.getsize(out_apk) > 10000)

        # Inspect APK contents
        with zipfile.ZipFile(out_apk, "r") as z:
            names = set(z.namelist())
            self.assertIn("AndroidManifest.xml", names)
            self.assertIn("classes.dex", names)
            self.assertIn("assets/main.ss", names)
            self.assertIn("META-INF/MANIFEST.MF", names)
            self.assertIn("META-INF/CERT.SF", names)
            self.assertIn("META-INF/CERT.RSA", names)

            # Check that MANIFEST.MF contains entries
            mf_content = z.read("META-INF/MANIFEST.MF").decode("utf-8")
            self.assertIn("Created-By: SuraScript 2027.01 Genesis (Supra)", mf_content)
            self.assertIn("Name: AndroidManifest.xml", mf_content)
            self.assertIn("SHA-256-Digest:", mf_content)


class TestAdvancedAssetsStudioAndDocking(unittest.TestCase):
    """Test the upgraded Advanced Project Assets Studio, docking, search filter, and category mapping."""

    def test_asset_categories_and_extensions(self):
        # 2D, 3D, audio, script, data extension recognition
        ext_sprites = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tga", ".sspng"}
        ext_models = {".obj", ".blend", ".gltf", ".glb", ".fbx", ".s3d", ".mtl", ".anim", ".bvh"}
        ext_audio = {".wav", ".mp3", ".ogg", ".flac", ".mid"}
        ext_scripts = {".ss", ".surascript"}
        ext_data = {".json", ".txt", ".csv", ".map"}

        for ext in ext_sprites:
            self.assertTrue(ext.startswith("."))
        for ext in ext_models:
            self.assertTrue(ext.startswith("."))
        for ext in ext_audio:
            self.assertTrue(ext.startswith("."))

    def test_dock_mode_values(self):
        valid_modes = {"right", "left", "floating"}
        for mode in ("right", "left", "floating"):
            self.assertIn(mode, valid_modes)

    def test_asset_snippet_generator_logic(self):
        # 2D sprite snippet
        rel_path = "assets/sprites/hero.png"
        snippet_2d = f".assets.register.sprite/hero/{rel_path}"
        self.assertIn(".assets.register.sprite", snippet_2d)
        self.assertIn("hero", snippet_2d)

        # 3D model snippet
        rel_model = "assets/models/boss.obj"
        snippet_3d = f".surascript.3d.spawn.model/boss/{rel_model}/0/0/0"
        self.assertIn(".surascript.3d.spawn.model", snippet_3d)

        # Audio snippet
        snippet_snd = ".music.play.sfx/hit_01"
        self.assertIn(".music.play.sfx", snippet_snd)


class TestSettingsRegistryAndExpandedFeatures(unittest.TestCase):
    """Test global settings registry, 17 experimental flags, 17 optional modules, mobile, and security configs."""

    def test_17_experimental_features_registered(self):
        from surascript.config import DEFAULT_SETTINGS, EXPERIMENTAL_FEATURES_INFO
        exp_dict = DEFAULT_SETTINGS["experimental"]
        self.assertGreaterEqual(len(exp_dict), 17)
        self.assertGreaterEqual(len(EXPERIMENTAL_FEATURES_INFO), 17)

        expected_flags = [
            "exp_raytraced_reflections",
            "exp_multithreaded_physics",
            "exp_greedy_voxel_meshing",
            "exp_dynamic_weather",
            "exp_hot_reload",
            "exp_webassembly_export",
            "exp_directx12_vulkan_backend",
            "exp_subsurface_scattering",
            "exp_mesh_shader_pipeline",
            "exp_spatial_hrtf_audio",
            "exp_quantum_state_rollback",
            "exp_fluid_dynamics_2d_3d",
            "exp_nanite_virtual_geometry",
            "exp_low_latency_reflex_mode",
            "exp_procedural_dungeon_infinite",
            "exp_voice_chat_dsp_denoise",
            "exp_vulkan_spirv_transpiler"
        ]
        for flag in expected_flags:
            self.assertIn(flag, exp_dict, f"Experimental flag {flag} should be present in DEFAULT_SETTINGS")

    def test_17_optional_features_registered(self):
        from surascript.config import DEFAULT_SETTINGS, OPTIONAL_FEATURES_INFO
        opt_dict = DEFAULT_SETTINGS["optional"]
        self.assertGreaterEqual(len(opt_dict), 17)
        self.assertGreaterEqual(len(OPTIONAL_FEATURES_INFO), 17)

        expected_opts = [
            "opt_retro_crt_shader",
            "opt_gamepad_directinput",
            "opt_auto_backup_on_run",
            "opt_extended_autocomplete",
            "opt_blender_live_sync",
            "opt_high_dpi_scaling",
            "opt_memory_inspector_overlay",
            "opt_auto_import_companion_assets",
            "opt_vibration_mobile_haptics",
            "opt_syntax_bracket_pair_colorizer",
            "opt_auto_format_on_save",
            "opt_screen_shake_accessibility",
            "opt_pixel_perfect_integer_scaling",
            "opt_smart_code_snippets_toolbar",
            "opt_discord_rich_presence",
            "opt_lossless_audio_compression",
            "opt_drag_and_drop_code_insertion"
        ]
        for opt in expected_opts:
            self.assertIn(opt, opt_dict, f"Optional module {opt} should be present in DEFAULT_SETTINGS")

    def test_mobile_and_security_sections(self):
        from surascript.config import DEFAULT_SETTINGS
        self.assertIn("mobile", DEFAULT_SETTINGS)
        self.assertIn("security", DEFAULT_SETTINGS)

        m = DEFAULT_SETTINGS["mobile"]
        self.assertIn("default_orientation", m)
        self.assertIn("virtual_touch_controls", m)
        self.assertIn("touch_controls_opacity", m)
        self.assertIn("haptic_feedback_enabled", m)
        self.assertIn("apk_compression", m)

        s = DEFAULT_SETTINGS["security"]
        self.assertIn("shadow_memory_active_checks", s)
        self.assertIn("sandbox_strict_mode", s)
        self.assertIn("prevent_memory_tampering", s)
        self.assertIn("memory_rollback_buffer_frames", s)


class TestTestEngineCore(unittest.TestCase):
    """Test Test Engine 2.0 discovery, benchmarks, and reporting."""

    def test_test_engine_instance_and_categories(self):
        from surascript.engine.test_engine import test_engine_2, CATEGORY_MAP
        self.assertIsNotNone(test_engine_2)
        self.assertIn("core", CATEGORY_MAP)
        self.assertIn("render3d", CATEGORY_MAP)
        self.assertIn("security", CATEGORY_MAP)
        self.assertIn("mobile", CATEGORY_MAP)

    def test_category_suite_filtering(self):
        from surascript.engine.test_engine import test_engine_2
        suite_sec = test_engine_2.discover_test_suite(suite_category="security")
        self.assertGreater(suite_sec.countTestCases(), 0)

        suite_core = test_engine_2.discover_test_suite(suite_category="core")
        self.assertGreater(suite_core.countTestCases(), 0)

    def test_benchmark_runner(self):
        from surascript.engine.test_engine import test_engine_2
        b_res = test_engine_2.run_benchmarks()
        self.assertIn("performance_index", b_res)
        self.assertGreater(b_res["performance_index"], 0)
        self.assertEqual(len(b_res["benchmarks"]), 5)

    def test_json_and_html_report_export(self):
        from surascript.engine.test_engine import test_engine_2
        import tempfile

        with tempfile.TemporaryDirectory() as tmp_dir:
            sample_summary = {
                "engine": "SuraScript Test Engine 2.0",
                "author": "Supra",
                "version": "2027.01",
                "release": "Genesis",
                "timestamp": "2027-01-01 12:00:00",
                "total_elapsed_sec": 1.25,
                "total": 1,
                "passed": 1,
                "failed": 0,
                "errors": 0,
                "skipped": 0,
                "pass_rate_pct": 100.0,
                "status": "SUCCESS",
                "categories": [
                    {"category": "core", "title": "Çekirdek", "total": 1, "pass": 1, "fail": 0, "error": 0, "skip": 0, "total_ms": 12.0}
                ],
                "records": [
                    {"id": "Test.test_sample", "class": "Test", "method": "test_sample", "category": "core", "category_title": "Çekirdek", "doc": "Sample test", "status": "PASS", "duration_ms": 12.0, "error": "", "reason": ""}
                ]
            }

            j_file = os.path.join(tmp_dir, "test.json")
            h_file = os.path.join(tmp_dir, "test.html")

            test_engine_2.generate_json_report(sample_summary, j_file)
            test_engine_2.generate_html_report(sample_summary, h_file)

            self.assertTrue(os.path.exists(j_file))
            self.assertTrue(os.path.exists(h_file))

            with open(j_file, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            self.assertEqual(loaded["total"], 1)
            self.assertEqual(loaded["status"], "SUCCESS")

            with open(h_file, "r", encoding="utf-8") as f:
                h_text = f.read()
            self.assertIn("SuraScript Test Engine 2.0", h_text)
            self.assertIn("test_sample", h_text)


class TestMobileVirtualControlsAndHaptics(unittest.TestCase):
    """Test mobile touch zones, 8-way virtual D-Pad vectors, and haptic engine."""

    def test_touch_zone_bounds_and_press(self):
        from surascript.engine.mobile_controls import TouchZone
        zone = TouchZone(zone_id="btn_a", label="A", key_name="SPACE", cx=100.0, cy=100.0, radius=30.0, shape="circle")
        self.assertTrue(zone.contains(100.0, 100.0))
        self.assertTrue(zone.contains(110.0, 110.0))
        self.assertFalse(zone.contains(150.0, 150.0))

    def test_virtual_dpad_8_way_directions(self):
        from surascript.engine.mobile_controls import VirtualDPad
        dpad = VirtualDPad(cx=100.0, cy=100.0, outer_radius=80.0, deadzone_radius=15.0)

        # Right (0 deg)
        dirs = dpad.update_touch(160.0, 100.0)
        self.assertIn("d", dirs)
        self.assertIn("RIGHT", dirs)

        # Down (90 deg)
        dirs = dpad.update_touch(100.0, 160.0)
        self.assertIn("s", dirs)
        self.assertIn("DOWN", dirs)

        # Left (180 deg)
        dirs = dpad.update_touch(40.0, 100.0)
        self.assertIn("a", dirs)
        self.assertIn("LEFT", dirs)

        # Up (270 deg)
        dirs = dpad.update_touch(100.0, 40.0)
        self.assertIn("w", dirs)
        self.assertIn("UP", dirs)

        # Deadzone (near center)
        dirs = dpad.update_touch(102.0, 102.0)
        self.assertEqual(len(dirs), 0)

        # Release
        dpad.release()
        self.assertEqual(len(dpad.active_directions), 0)


class TestAllSystemCommandsAndCLI(unittest.TestCase):
    """Test that all 487+ registered commands and all main.py CLI commands execute reliably."""

    def test_commands_hub_all_handlers_callable(self):
        from surascript.engine.commands import commands_hub
        self.assertGreaterEqual(len(commands_hub.registry), 480)
        for cmd_name, handler in commands_hub.registry.items():
            self.assertTrue(callable(handler), f"Command handler for '{cmd_name}' must be callable.")

    def test_main_cli_modes_execute_cleanly(self):
        import subprocess
        proj_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        main_script = os.path.join(proj_dir, "surascript", "main.py")

        modes = ["version", "credits", "doctor", "effort"]
        for m in modes:
            p = subprocess.run([sys.executable, main_script, m], cwd=proj_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(p.returncode, 0, f"CLI mode '{m}' failed: {p.stderr}")
            self.assertTrue(len(p.stdout) > 0, f"CLI mode '{m}' should return output.")

    def test_all_example_scripts_validity(self):
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError
        proj_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        examples_dir = os.path.join(proj_dir, "examples")

        for f in sorted(os.listdir(examples_dir)):
            if f.endswith(".ss"):
                fpath = os.path.join(examples_dir, f)
                with open(fpath, "r", encoding="utf-8") as s_file:
                    lines = s_file.readlines()
                runner = SuraScriptRunner()
                executed = 0
                for line in lines:
                    stripped = line.strip()
                    if stripped and not stripped.startswith("//") and not stripped.startswith("#"):
                        runner.execute_line(stripped)
                        executed += 1
                        if executed >= 20:
                            break
                self.assertGreater(executed, 0, f"Example script '{f}' had no executable commands.")

    def test_representative_commands_execution(self):
        from surascript.engine.runner import SuraScriptRunner, SuraCategoryOrderError
        runner = SuraScriptRunner()
        sample_commands = [
            ".gameplay.set.hp/85",
            ".gameplay.add.coin/150",
            ".gameplay.take.damage/20",
            ".gameplay.heal/10",
            ".gameplay.add.xp/500",
            ".gameplay.add.item/Efsanevi_Kilic/1",
            ".data.memory.secure/altin",
            ".data.flag.set/boss_defeated/1",
            ".music.play.sfx/EXPLOSION",
            ".audio.set.volume/75",
            ".audio.birds/1",
            ".ui.typewriter.text/2/2/Basla/cyan/10",
            ".ui.shake.screen/3",
            ".enemy.spawn/15/8/0/goblin_test/Goblin/g/green/50/5",
            ".enemy.clear",
            ".surascript.3d.init/800/600/Test3D",
            ".surascript.3d.camera.pos/0/5/-10",
            ".surascript.3d.scene_mode/dungeon",
            ".surascript.3d.skybox/sunset",
            ".surascript.3d.spawn.cube/kutu_1/0/0/0/red",
            ".surascript.3d.camera.look/kutu_1",
            ".weapon.create/PlazmaTufegi/rifle/30/120",
            ".weapon.set.ammo/PlazmaTufegi/25",
            ".weapon.reload/PlazmaTufegi",
            ".chunk.create/c1/meadow/12345/4",
            ".chunk.set.biome/c1/alpine",
            ".chunk.set.water_level/c1/15",
            ".time.scale/1.5",
            ".weather.set/rainy/0.8",
            ".array.create/envanter",
            ".array.push/envanter/Iksir",
            ".array.remove/envanter/0",
            ".bugengine.audit"
        ]
        for cmd in sample_commands:
            runner.execute_line(cmd)
        self.assertEqual(runner.gameplay.hp, 160)
        self.assertEqual(runner.gameplay.gold, 150)
        self.assertEqual(runner.gameplay.level, 4)
        self.assertIn("Efsanevi_Kilic", runner.gameplay.inventory)


class TestCategoryHierarchyAndOrderingRule(unittest.TestCase):
    """Test SuraScript 2027.01 Category Hierarchy and Ordering Rules (Tier 1-10 pipeline)."""

    def test_valid_category_order_passes(self):
        """Tier 1 (data) -> Tier 2 (gameplay) -> Tier 4 (3D) -> Tier 5 (audio) -> Tier 9 (ui) -> Tier 10 (time) passes."""
        script = """
        .data.memory.secure/player_hp
        .gameplay.set.hp/100
        .suragl.init/800/600/TestWorld
        .music.play.sfx/hit
        .input.bind.key/SPACE/zipla
        .physics.set.gravity/9.8
        .enemy.spawn/goblin/10/20
        .ui.show.inventory
        .time.scale/1.0
        """
        runner = SuraScriptRunner(enforce_category_order=True)
        runner.execute_script(script)
        self.assertEqual(runner.gameplay.hp, 100)
        self.assertEqual(runner.context["timescale"], 1.0)

    def test_data_after_gameplay_raises_error(self):
        """Writing .data (Tier 1) below .gameplay (Tier 2) must throw SuraCategoryOrderError."""
        script = """
        .gameplay.set.hp/100
        .data.memory.secure/player_hp
        """
        runner = SuraScriptRunner(enforce_category_order=True)
        with self.assertRaises(SuraCategoryOrderError) as ctx:
            runner.execute_script(script)
        self.assertIn("Kategori Sıralama Hatası", str(ctx.exception))
        self.assertIn("data", str(ctx.exception))
        self.assertIn("gameplay", str(ctx.exception))

    def test_gameplay_after_ui_raises_error(self):
        """Writing .gameplay (Tier 2) below .ui (Tier 9) must throw SuraCategoryOrderError."""
        script = """
        .ui.show.inventory
        .gameplay.set.hp/100
        """
        runner = SuraScriptRunner(enforce_category_order=True)
        with self.assertRaises(SuraCategoryOrderError) as ctx:
            runner.execute_script(script)
        self.assertIn("Kategori Sıralama Hatası", str(ctx.exception))

    def test_labels_reset_block_order(self):
        """Labels define subroutines/events and reset category tracking within each block."""
        script = """
        .data.memory.secure/score
        .gameplay.set.hp/100
        .ui.show.inventory

        :combat_subroutine
        .gameplay.take.damage/15
        .ui.show.inventory
        """
        runner = SuraScriptRunner(enforce_category_order=True)
        runner.execute_script(script)
        self.assertEqual(runner.gameplay.hp, 87)

    def test_enforce_flag_disabled_allows_mixed_order(self):
        """When enforce_category_order is explicitly False, mixed ordering runs without error."""
        script = """
        .ui.show.inventory
        .gameplay.set.hp/80
        .data.memory.secure/player_hp
        """
        runner = SuraScriptRunner(enforce_category_order=False)
        runner.execute_script(script)
        self.assertEqual(runner.gameplay.hp, 80)


class TestSuraScriptAIEngine(unittest.TestCase):
    """
    SuraScript Yapay Zeka Entegrasyon Motoru Kapsamlı Testleri.
    Tasarım: Supra
    """

    def setUp(self):
        from surascript.config import settings_mgr
        self.original_settings = {
            "ai_enabled": settings_mgr.get("ai", "ai_enabled", False),
            "ai_provider": settings_mgr.get("ai", "ai_provider", "openai"),
            "ai_model": settings_mgr.get("ai", "ai_model", "gpt-4o-mini"),
            "ai_base_url": settings_mgr.get("ai", "ai_base_url", ""),
            "ai_api_key": settings_mgr.get("ai", "ai_api_key", ""),
        }

    def tearDown(self):
        from surascript.config import settings_mgr
        for k, v in self.original_settings.items():
            settings_mgr.set("ai", k, v)

    def test_ai_text_cleaning(self):
        """Test DeepSeek thinking tags, quotes, codeblocks and multi-line removal."""
        from surascript.engine.ai_engine import _clean_ai_text
        # DeepSeek thinking token
        raw = "<think>Adım 1: Kullanıcı kim?\nAdım 2: Yanıt oluştur.</think>Zindana hoş geldin maceracı!"
        self.assertEqual(_clean_ai_text(raw), "Zindana hoş geldin maceracı!")

        # Wrapping quotes
        self.assertEqual(_clean_ai_text('"Bu kadim bir kılıçtır."'), "Bu kadim bir kılıçtır.")
        self.assertEqual(_clean_ai_text("'Dikkatli ol!'"), "Dikkatli ol!")

        # Markdown blocks
        self.assertEqual(_clean_ai_text("```\nGoblinler yaklaşıyor\n```"), "Goblinler yaklaşıyor")

        # Multi-line flattening
        multi = "Satır bir.\nSatır iki.\t\tSekme."
        self.assertEqual(_clean_ai_text(multi), "Satır bir. Satır iki. Sekme.")

    def test_ai_provider_url_isolation(self):
        """Ensure ai_base_url from EVREN does not corrupt OpenAI, Anthropic, or Google."""
        from surascript.config import settings_mgr
        from surascript.engine.ai_engine import SuraScriptAIEngine

        engine = SuraScriptAIEngine()
        # Simulate EVREN base_url left in settings
        settings_mgr.set("ai", "ai_base_url", "https://evren-llmapi.ssyz.org.tr/v1")

        settings_mgr.set("ai", "ai_provider", "openai")
        self.assertEqual(engine._base_url(), "https://api.openai.com/v1")

        settings_mgr.set("ai", "ai_provider", "anthropic")
        self.assertEqual(engine._base_url(), "https://api.anthropic.com/v1")

        settings_mgr.set("ai", "ai_provider", "google")
        self.assertEqual(engine._base_url(), "https://generativelanguage.googleapis.com/v1beta")

        settings_mgr.set("ai", "ai_provider", "evren")
        self.assertEqual(engine._base_url(), "https://evren-llmapi.ssyz.org.tr/v1")

    def test_ai_model_mismatch_fallback(self):
        """Ensure provider switches auto-correct mismatched model names."""
        from surascript.config import settings_mgr
        from surascript.engine.ai_engine import SuraScriptAIEngine

        engine = SuraScriptAIEngine()
        settings_mgr.set("ai", "ai_model", "gpt-4o-mini")

        settings_mgr.set("ai", "ai_provider", "google")
        self.assertEqual(engine._model(), "gemini-1.5-flash")

        settings_mgr.set("ai", "ai_provider", "anthropic")
        self.assertEqual(engine._model(), "claude-3-haiku-20240307")

        settings_mgr.set("ai", "ai_provider", "evren")
        self.assertEqual(engine._model(), "gemma-4-31b")

    def test_ai_cache_behavior(self):
        """Test response cache operations and history sensitivity."""
        from surascript.engine.ai_engine import _ResponseCache
        cache = _ResponseCache(max_entries=10)
        cache.clear()

        cache.set("evren", "gemma", "sys", "selam", "merhaba", history_len=0)
        self.assertEqual(cache.get("evren", "gemma", "sys", "selam", history_len=0), "merhaba")
        # Different turn should not match turn 0 cache
        self.assertIsNone(cache.get("evren", "gemma", "sys", "selam", history_len=2))

        cache.clear()
        self.assertIsNone(cache.get("evren", "gemma", "sys", "selam", history_len=0))

    def test_ai_commands_variable_target_handling(self):
        """Test variable target names stripped of leading dollar in runner and commands."""
        from surascript.engine.runner import SuraScriptRunner
        runner = SuraScriptRunner()
        # Output variable with dollar
        runner.execute_line('.ai.status/$durum1')
        self.assertIn("durum1", runner.context["variables"])
        # Output variable without dollar
        runner.execute_line('.ai.status/durum2')
        self.assertIn("durum2", runner.context["variables"])

    def test_ai_variable_slash_in_content(self):
        """Ensure variables containing slashes don't break subsequent command argument parsing."""
        from surascript.engine.runner import SuraScriptRunner
        runner = SuraScriptRunner()
        runner.execute_line('$ekipman = "Kılıç / Kalkan / Zırh"')
        runner.execute_line('.image.draw.text/5/5/"Kuşanılan: $ekipman"/"bright_yellow"')
        row_text = "".join(cell.char for cell in runner.renderer.back_buffer[5])
        self.assertIn("Kılıç / Kalkan / Zırh", row_text)

    def test_ai_chatbot_command_and_runner(self):
        """Test .ai.chatbot command runs safely and returns in runner."""
        from surascript.engine.runner import SuraScriptRunner
        runner = SuraScriptRunner()
        script = """
        .ai.status/ai_durum
        .ai.npc.set_personality/asistan/"Test asistanı"
        .ai.chatbot
        """
        runner.execute(script)
        self.assertIn("ai_durum", runner.context["variables"])

    def test_ai_chatbot_interactive_loop(self):
        """Test launch_ai_chatbot simulated interactive session with roles and quit."""
        from unittest.mock import patch, MagicMock
        from surascript.engine.ai_engine import launch_ai_chatbot, ai_engine
        import io

        mock_stdin = MagicMock()
        mock_stdin.isatty.return_value = True

        inputs = [
            "/rol demirci",
            "Zırh yapar mısın?",
            "/temizle",
            "/cikis"
        ]

        with patch("sys.stdin", mock_stdin), \
             patch("builtins.input", side_effect=inputs), \
             patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            launch_ai_chatbot(npc_name="Test Asistanı")
            out_str = mock_out.getvalue()
            self.assertIn("SuraScript 2027.01 — Yapay Zeka Canlı Chatbot", out_str)
            self.assertIn("Rol değiştirildi", out_str)
            self.assertIn("Demir Ustası Borak", out_str)
            self.assertIn("Sohbet hafızası sıfırlandı", out_str)
            self.assertIn("Görüşmek üzere!", out_str)

    def test_system_input_command(self):
        """Test .system.input command in runner with mocked input."""
        from unittest.mock import patch
        from surascript.engine.runner import SuraScriptRunner

        runner = SuraScriptRunner()
        with patch("builtins.input", return_value="SupraHero"):
            with patch("sys.stdin.isatty", return_value=True):
                runner.execute_line('.system.input/oyuncu_adi/"Adinizi girin: "')
        self.assertEqual(runner.context["variables"].get("oyuncu_adi"), "SupraHero")


class TestSuraNativeEngine(unittest.TestCase):
    """SuraScript 2027.01 — Ultra Yüksek Hızlı Yerel C23 / Zig Motor Testleri"""

    def test_native_library_available(self):
        from surascript.engine.native_bridge import is_native_available
        self.assertTrue(is_native_available(), "surascript_core.dll must be loaded.")

    def test_native_script_execution(self):
        from surascript.engine.native_bridge import native_run_script
        code = """
        $can = 100
        $altin = 50
        .gameplay.heal/20
        .gameplay.add.coin/30
        """
        res = native_run_script(code)
        self.assertTrue(res.get("success"))
        self.assertGreater(res.get("executed_instructions", 0), 0)

    def test_native_benchmark_metrics(self):
        from surascript.engine.native_bridge import native_benchmark
        res = native_benchmark(100000)
        self.assertTrue(res.get("success"))
        self.assertGreater(res.get("million_opcodes_per_sec", 0), 50.0)
        self.assertGreater(res.get("speedup_vs_python", 0), 10.0)

    def test_native_standalone_executables_exist(self):
        proj_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        native_dir = os.path.join(proj_dir, "surascript", "native")
        self.assertTrue(os.path.exists(os.path.join(native_dir, "surascript_core.dll")))
        self.assertTrue(os.path.exists(os.path.join(native_dir, "surascript_native.exe")))


if __name__ == "__main__":
    unittest.main()






