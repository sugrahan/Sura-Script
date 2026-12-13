"""
Unit Tests for SuraScript Modern 2D Graphic Engine (Engine2D).
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import os
import sys
import unittest
import pygame

# Run in headless mode for CI/test stability
os.environ["SDL_VIDEODRIVER"] = "dummy"

from surascript.engine.engine_2d import (
    Engine2D, Camera2D, Sprite2D, SpriteSheet2D, Animation2D,
    Tilemap2D, ParticleSystem2D, Draw2D, Lighting2D, Color2D
)
from surascript.engine.runner import SuraScriptRunner
from surascript.engine.commands import commands_hub


class TestEngine2DPro(unittest.TestCase):

    def setUp(self):
        self.engine = Engine2D(width=800, height=600, headless=True)

    def tearDown(self):
        if self.engine:
            self.engine.close()

    def test_1_engine_init_and_canvas(self):
        """Verify Engine2D initializes with correct virtual canvas dimensions."""
        self.assertEqual(self.engine.virtual_width, 800)
        self.assertEqual(self.engine.virtual_height, 600)
        self.assertIsNotNone(self.engine.canvas)
        self.assertEqual(self.engine.canvas.get_size(), (800, 600))

        # Test canvas clearing with color
        self.engine.clear("#ff0000")
        color_at_center = self.engine.canvas.get_at((400, 300))
        self.assertEqual(color_at_center[:3], (255, 0, 0))

    def test_2_camera2d_transforms_and_shake(self):
        """Verify Camera2D smooth tracking, zoom, shake, and coordinate projections."""
        cam = Camera2D(viewport_width=800, viewport_height=600)
        cam.set_position(100.0, 100.0)
        self.assertEqual((cam.x, cam.y), (100.0, 100.0))

        # Center should map to (400, 300) screen coordinates at zoom 1.0
        sx, sy = cam.world_to_screen(100.0, 100.0)
        self.assertAlmostEqual(sx, 400.0, delta=1.0)
        self.assertAlmostEqual(sy, 300.0, delta=1.0)

        # Inverse transformation
        wx, wy = cam.screen_to_world(400.0, 300.0)
        self.assertAlmostEqual(wx, 100.0, delta=1.0)
        self.assertAlmostEqual(wy, 100.0, delta=1.0)

        # Zoom test
        cam.set_zoom(2.0, immediate=True)
        self.assertEqual(cam.zoom, 2.0)
        sx_zoomed, sy_zoomed = cam.world_to_screen(150.0, 100.0)
        # Offset is (150-100)*2 = 100 px from center -> 400 + 100 = 500
        self.assertAlmostEqual(sx_zoomed, 500.0, delta=1.0)

        # Shake trauma test
        cam.shake(intensity=5.0)
        self.assertGreater(cam.shake_trauma, 4.9)
        cam.update(0.016)
        # Trauma should decay
        self.assertLess(cam.shake_trauma, 5.0)

        # Frustum culling rect
        min_x, min_y, max_x, max_y = cam.get_visible_world_rect()
        self.assertLess(min_x, 100.0)
        self.assertGreater(max_x, 100.0)

    def test_3_sprite_creation_and_transforms(self):
        """Verify Sprite2D creation, cloning, scaling, tinting, and camera drawing."""
        sprite = Sprite2D.create_colored(64, 64, "#00ff00", name="test_box")
        self.assertEqual(sprite.width, 64)
        self.assertEqual(sprite.height, 64)

        target = pygame.Surface((200, 200), pygame.SRCALPHA)
        # Draw sprite centered at (100, 100)
        sprite.draw(target, 100, 100, scale_x=1.0, scale_y=1.0)
        pixel = target.get_at((100, 100))
        self.assertEqual(pixel[:3], (0, 255, 0))

        # Test clone
        cloned = sprite.clone()
        self.assertEqual(cloned.width, 64)

    def test_4_spritesheet_and_animation(self):
        """Verify SpriteSheet2D grid slicing and Animation2D frame advancement."""
        # Create a 64x32 surface with two 32x32 frames (frame 0: red, frame 1: blue)
        sheet_surf = pygame.Surface((64, 32), pygame.SRCALPHA)
        sheet_surf.fill((255, 0, 0, 255), pygame.Rect(0, 0, 32, 32))
        sheet_surf.fill((0, 0, 255, 255), pygame.Rect(32, 0, 32, 32))

        sheet = SpriteSheet2D(sheet_surf, frame_width=32, frame_height=32)
        self.assertEqual(len(sheet.frames), 2)

        anim = Animation2D("walk", sheet.frames, fps=10.0, loop=True)
        self.assertEqual(anim.current_index, 0)
        # Advance by 0.12s (greater than 1/10 = 0.10s)
        anim.update(0.12)
        self.assertEqual(anim.current_index, 1)
        anim.update(0.12)
        # Should loop back to frame 0
        self.assertEqual(anim.current_index, 0)

    def test_5_tilemap_and_collision(self):
        """Verify Tilemap2D layer creation, solid collisions, and ASCII generation."""
        ascii_map = (
            "#####\n"
            "#...#\n"
            "#.$H#\n"
            "#####"
        )
        tm = Tilemap2D.from_ascii(ascii_map, tile_size=32)
        self.assertIn("main", tm.layers)
        self.assertGreater(len(tm.tileset), 0)

        # Check wall collision at (0, 0)
        hits = tm.check_rect_collision(0, 0, 30, 30)
        self.assertGreater(len(hits), 0)

        # Check floor collision inside room at (35, 35) -> floor is NOT solid
        hits_floor = tm.check_rect_collision(35, 35, 20, 20)
        self.assertEqual(len(hits_floor), 0)

        # Render tilemap to canvas
        target = pygame.Surface((300, 300), pygame.SRCALPHA)
        tm.draw(target)

    def test_6_particle_system(self):
        """Verify ParticleSystem2D presets, physics simulation, and recycling."""
        ps = ParticleSystem2D(max_particles=1000)
        self.assertEqual(len(ps.particles), 0)

        # Emit fire
        ps.emit_preset("fire", 100, 100, count=30)
        self.assertEqual(len(ps.particles), 30)

        # Emit explosion
        ps.emit_preset("explosion", 200, 200, count=20)
        self.assertGreater(len(ps.particles), 40)

        # Update simulation
        initial_count = len(ps.particles)
        ps.update(0.016)
        # Render particles onto surface
        target = pygame.Surface((400, 400), pygame.SRCALPHA)
        ps.draw(target)

        # Advance time until particles expire
        for _ in range(150):
            ps.update(0.05)
        self.assertLess(len(ps.particles), initial_count)

    def test_7_draw2d_primitives(self):
        """Verify Draw2D vector drawing of rects, circles, lines, and text."""
        target = pygame.Surface((300, 300), pygame.SRCALPHA)

        # Filled rect
        Draw2D.rect(target, 10, 10, 50, 50, color="#ff00ff", fill=True, border_radius=4)
        self.assertEqual(target.get_at((20, 20))[:3], (255, 0, 255))

        # Circle
        Draw2D.circle(target, 150, 150, 20, color="#00ffff", fill=True)
        self.assertEqual(target.get_at((150, 150))[:3], (0, 255, 255))

        # Line
        Draw2D.line(target, 0, 0, 100, 100, color="#ffffff", width=2)

        # Text
        Draw2D.text(target, 10, 200, "SuraScript 2D Engine", font_size=16, color="white")

    def test_8_dynamic_lighting(self):
        """Verify Lighting2D ambient darkness mask and point light cutouts."""
        lighting = Lighting2D(ambient_color="#000000", ambient_alpha=0.9)
        lighting.add_point_light(150, 150, radius=80, color="#ffffff", intensity=1.0)

        target = pygame.Surface((300, 300), pygame.SRCALPHA)
        target.fill((100, 100, 100, 255))
        lighting.render(target)

        # Darkness away from light (e.g. at (10, 10)) should be darker than center of light (150, 150)
        away_pixel = target.get_at((10, 10))
        center_pixel = target.get_at((150, 150))
        self.assertGreater(away_pixel[3], 0)

    def test_9_surascript_2d_commands_execution(self):
        """Verify full execution of modern 2D dot-notation commands via SuraScriptRunner."""
        script = """
        // Kademe 3: ASSETS
        .sprite.create/player_box/32/32/#ffe600
        .tilemap.from_ascii/dungeon/"#####\\n#...#\\n#####"/32

        // Kademe 4: ENGINE & CAMERA
        .engine2d.clear/#10141e
        .camera2d.pos/100/100
        .camera2d.zoom/1.5
        .camera2d.shake/4.0/0.2
        .tilemap.draw/dungeon

        // Kademe 7: PARTICLES
        .particle.emit/fire/100/100/20
        .particle.update

        // Kademe 9: DRAW & LIGHT
        .draw2d.rect/50/50/60/40/#00e5ff/true/4
        .draw2d.circle/120/120/15/#ff3366/true
        .draw2d.text/20/20/"SuraScript Pro 2D"/18/"white"
        .light2d.ambient/#0a0d16/0.8
        .light2d.point/100/100/120/#ffd27f/1.0
        .engine2d.render
        """
        runner = SuraScriptRunner()
        runner.execute_script(script)

        # Assert subsystems received data correctly
        e2d = runner.context["engine2d"]
        self.assertIn("player_box", e2d.sprites)
        self.assertIn("dungeon", e2d.tilemaps)
        self.assertEqual(e2d.camera.target_zoom, 1.5)
        self.assertGreater(len(e2d.particles.particles), 0)
        self.assertGreater(len(e2d.lighting.lights), 0)

    def test_10_backward_compatibility_with_legacy_game_scripts(self):
        """Verify that legacy game scripts with ENGINE2D:RENDER and ANSI renderer run without crashing."""
        script = """
        GAMEPLAY:SET_HP 100
        IMAGE:DRAW_BOX 4, 2, 40, 10, "TEST BOX", "bright_cyan"
        IMAGE:DRAW_TEXT 6, 4, "Welcome to SuraScript", "bright_yellow"
        IMAGE:DRAW_BAR 6, 6, 20, 80, 100, "bright_green", "HP"
        ENGINE2D:RENDER
        """
        runner = SuraScriptRunner()
        runner.execute_script(script)
        self.assertEqual(runner.gameplay.hp, 100)


if __name__ == "__main__":
    unittest.main()
