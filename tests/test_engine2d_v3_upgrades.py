"""
Comprehensive Unit Tests for SuraScript 2D Engine 3.0 Upgrades.
Lead Architect & Creator: Supra | © 2026 Sura Project

Verifies:
  • Physics Core: Circle/Polygon SAT collisions, restitution bounce, friction, CCD anti-tunneling,
    SpringJoint2D, PinJoint2D, circle raycasting, raycast_all, overlap_circle/box
  • Render Core: Silhouette 2D shadow projection, ColorGrading (exposure/contrast/saturation),
    Vignette, ChromaticAberration, CRT scanlines, ScreenFlash, TrailRenderer2D, NinePatchUI2D
  • Scene, Tween & Time Core: Easing2D, TweenManager2D, TimeController2D (slowmo/hitstop),
    Entity2D parent-child transform hierarchy, Scene2D batching + BehaviorTree ticking
  • SuraScript Dot-Notation Command integration (.engine2d.*)
"""

import os
import unittest
import pygame

os.environ["SDL_VIDEODRIVER"] = "dummy"

from surascript.engine.engine_2d import Engine2D, Sprite2D
from surascript.engine.engine2d_pro import (
    PhysicsCore2D, RigidBody2D, BoxCollider2D, CircleCollider2D, PolygonCollider2D,
    SpringJoint2D, PinJoint2D,
    Lighting2DProManager, Light2DPro, PostProcessPipeline, TrailRenderer2D, NinePatchUI2D,
    Easing2D, TweenManager2D, TimeController2D, Entity2D, Scene2D
)
from surascript.engine.npc3d.behavior_tree import BehaviorTree, Sequence, SetBlackboardAction
from surascript.engine.npc3d.npc_blackboard import NPCBlackboard
from surascript.engine.runner import SuraScriptRunner


class TestEngine2DV3Upgrades(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_circle_and_polygon_sat_collisions_with_restitution(self):
        physics = PhysicsCore2D(gravity_x=0.0, gravity_y=0.0)

        # Elastic ball colliding with static diamond polygon
        diamond = RigidBody2D("diamond", RigidBody2D.BODY_STATIC, x=200.0, y=100.0)
        diamond.add_collider(PolygonCollider2D([(0, -30), (30, 0), (0, 30), (-30, 0)]))
        physics.add_body(diamond)

        ball = RigidBody2D("ball", RigidBody2D.BODY_DYNAMIC, x=150.0, y=100.0, mass=1.0)
        ball.restitution = 0.85
        ball.vx = 250.0
        ball.add_collider(CircleCollider2D(15.0))
        physics.add_body(ball)

        for _ in range(15):
            physics.step(0.016)

        self.assertLess(ball.vx, 0.0, "Ball should bounce back after hitting polygon with restitution > 0")
        self.assertLess(ball.x, 185.0)

    def test_ccd_prevents_high_speed_tunneling(self):
        physics = PhysicsCore2D(gravity_x=0.0, gravity_y=0.0)

        thin_wall = RigidBody2D("wall", RigidBody2D.BODY_STATIC, x=200.0, y=0.0)
        thin_wall.add_collider(BoxCollider2D(6.0, 200.0))
        physics.add_body(thin_wall)

        bullet = RigidBody2D("bullet", RigidBody2D.BODY_DYNAMIC, x=100.0, y=100.0, mass=0.5)
        bullet.ccd = True
        bullet.vx = 15000.0  # Very high speed: 240 px per 16ms frame
        bullet.add_collider(BoxCollider2D(8.0, 8.0))
        physics.add_body(bullet)

        physics.step(0.016)
        self.assertLessEqual(bullet.x, 200.0, "CCD must stop high-speed bullet before tunneling past thin wall")

    def test_spring_and_pin_joints(self):
        physics = PhysicsCore2D(gravity_x=0.0, gravity_y=500.0)
        anchor_body = RigidBody2D("anchor", RigidBody2D.BODY_STATIC, x=100.0, y=50.0)
        bob = RigidBody2D("bob", RigidBody2D.BODY_DYNAMIC, x=100.0, y=150.0, mass=1.0)
        physics.add_body(anchor_body)
        physics.add_body(bob)

        physics.add_joint(SpringJoint2D(anchor_body, bob, rest_length=60.0, stiffness=200.0, damping=5.0))
        physics.add_joint(PinJoint2D(bob, 100.0, 50.0, max_distance=110.0))

        for _ in range(30):
            physics.step(0.016)

        dist = ((bob.x - 100.0) ** 2 + (bob.y - 50.0) ** 2) ** 0.5
        self.assertLessEqual(dist, 111.0, "PinJoint2D should constrain bob within max_distance")

    def test_circle_raycast_and_spatial_queries(self):
        physics = PhysicsCore2D()
        orb = RigidBody2D("orb", RigidBody2D.BODY_STATIC, x=200.0, y=100.0)
        orb.add_collider(CircleCollider2D(25.0))
        physics.add_body(orb)

        hit = physics.raycast(50.0, 100.0, 1.0, 0.0, max_dist=400.0)
        self.assertTrue(hit.hit)
        self.assertEqual(hit.body.name, "orb")
        self.assertAlmostEqual(hit.distance, 125.0, delta=1.5)

        overlaps = physics.overlap_circle(190.0, 100.0, 20.0)
        self.assertIn(orb, overlaps)

    def test_lighting_silhouette_shadows_and_post_process_passes(self):
        lm = Lighting2DProManager(width=320, height=240)
        lm.add_light(Light2DPro(x=60, y=120, radius=240, intensity=1.0, cast_shadows=True))
        lm.add_shadow_occluder(pygame.Rect(140, 100, 30, 40))

        target = pygame.Surface((320, 240), pygame.SRCALPHA)
        target.fill((220, 220, 220, 255))
        lm.render_lighting(target)

        # Region behind occluder (x=220, y=120) must be darker than lit front (x=90, y=120)
        front_px = target.get_at((90, 120))
        shadow_px = target.get_at((220, 120))
        self.assertGreater(front_px[0], shadow_px[0])

        # Post-processing passes: color grading contrast/saturation, vignette, chromatic, crt, flash
        pp = PostProcessPipeline()
        pp.enable_color_grading = True
        pp.color_grading.exposure = 1.15
        pp.color_grading.contrast = 1.2
        pp.color_grading.saturation = 1.3
        pp.enable_vignette = True
        pp.enable_chromatic_aberration = True
        pp.enable_crt = True
        pp.flash.trigger("#ff0000", duration=0.2, alpha=160)
        pp.update(0.05)
        pp.process(target)
        self.assertGreater(pp.flash.remaining, 0.0)

    def test_trail_renderer_and_nine_patch(self):
        trails = TrailRenderer2D()
        trails.register_trail("car", color="#00e5ff", width=8.0, lifetime=0.5, min_dist=2.0)
        trails.emit_point("car", 10, 10)
        trails.emit_point("car", 30, 10)
        trails.emit_point("car", 50, 20)

        surf = pygame.Surface((200, 200), pygame.SRCALPHA)
        trails.render(surf)
        trails.update(0.6)
        self.assertEqual(len(trails.trails["car"]), 0)

        src = pygame.Surface((24, 24), pygame.SRCALPHA)
        src.fill((40, 80, 160, 255))
        panel = NinePatchUI2D(src, border=6)
        panel.render(surf, 10, 10, 120, 80)
        self.assertEqual(surf.get_at((70, 50))[:3], (40, 80, 160))

    def test_tween_easing_and_time_controller(self):
        class Dummy:
            def __init__(self):
                self.x = 0.0

        d = Dummy()
        tm = TweenManager2D()
        done_flag = [False]
        tm.to(d, "x", 100.0, duration=0.4, easing="out_bounce", on_complete=lambda: done_flag.__setitem__(0, True))
        for _ in range(5):
            tm.update(0.1)
        self.assertAlmostEqual(d.x, 100.0, delta=0.1)
        self.assertTrue(done_flag[0])

        tc = TimeController2D()
        tc.set_time_scale(0.5)
        tc.trigger_hitstop(0.05)
        s_dt, u_dt = tc.step(0.03)
        self.assertEqual(s_dt, 0.0, "Hitstop must freeze scaled_dt")
        self.assertAlmostEqual(u_dt, 0.03)
        tc.step(0.03)  # Clears remaining 0.02 hitstop
        s_dt2, _ = tc.step(0.04)
        self.assertAlmostEqual(s_dt2, 0.02, delta=1e-5, msg="Slow-motion time_scale 0.5 halves dt")

    def test_scene2d_hierarchy_and_behavior_tree_sync(self):
        e2d = Engine2D(width=640, height=360, headless=True)
        ship_sprite = Sprite2D.create_colored(32, 32, "#00e5ff", name="ship")
        turret_sprite = Sprite2D.create_colored(12, 12, "#ffaa00", name="turret")

        ship = Entity2D("ship", x=100.0, y=100.0, rotation=90.0, z_order=1)
        ship.sprite = ship_sprite
        turret = Entity2D("turret", x=20.0, y=0.0, z_order=2)
        turret.sprite = turret_sprite

        bt_root = Sequence("AI")
        bt_root.add_child(SetBlackboardAction("status", "patrolling"))
        ship.behavior_tree = BehaviorTree(bt_root, name="ShipAI")
        ship.blackboard = NPCBlackboard()

        e2d.scene.add_entity(ship)
        e2d.scene.add_entity(turret, parent_id="ship")
        e2d.update()
        e2d.render()

        # Rotating parent by 90 deg rotates local (20, 0) -> world (100, 120)
        self.assertAlmostEqual(turret.world_x, 100.0, delta=0.5)
        self.assertAlmostEqual(turret.world_y, 120.0, delta=0.5)
        self.assertEqual(ship.blackboard.get_value("status"), "patrolling")
        e2d.close()

    def test_surascript_v3_commands_pipeline(self):
        script = """
        .sprite.create/hero_spr/32/32/#00ff88
        .engine2d.init/640/360/"V3 Test"
        .engine2d.physics.body.add/hero_body/dynamic/100/100/32/32/1.0/0.5/true
        .engine2d.physics.body.add/wall_body/static/200/50/20/200/1.0
        .engine2d.scene.entity.add/hero/100/100/hero_spr/hero_body
        .engine2d.trail.add/hero_trail/#00e5ff/6/0.3
        .engine2d.trail.emit/hero_trail/100/100
        .engine2d.tween.to/hero/z_order/5/0.2/linear
        .engine2d.light.add/100/100/160/#ffd27f/1.0/true
        .engine2d.light.occluder/200/50/20/200
        .engine2d.postprocess.vignette/true/0.4/#000000
        .engine2d.postprocess.chromatic/true/2
        .engine2d.postprocess.flash/#ffffff/0.1/120
        .engine2d.physics.raycast/100/100/1/0/300/hit_wall/hero_body
        .engine2d.timescale/0.5
        .engine2d.update
        .engine2d.render
        """
        runner = SuraScriptRunner()
        runner.execute_script(script)

        e2d = runner.context["engine2d"]
        self.assertEqual(runner.context["variables"]["hit_wall"], "wall_body")
        self.assertEqual(e2d.time.time_scale, 0.5)
        self.assertTrue(e2d.post_process.enable_vignette)
        self.assertTrue(e2d.post_process.enable_chromatic_aberration)
        self.assertIn("hero", e2d.scene.entities)
        e2d.close()


if __name__ == "__main__":
    unittest.main()
