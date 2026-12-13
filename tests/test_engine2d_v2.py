"""
SuraScript 2D Engine 2.0 — Comprehensive System Test Suite
Lead Architect & Creator: Supra | © 2026 Sura Project

Validates all 5 core subsystems and supporting infrastructure:
  • Sura Render Core (SpriteBatch, Atlas, Lighting2DPro, PostProcessing)
  • Sura Physics Core (RigidBody, Colliders, Raycasting, PlatformerController)
  • Sura Animation Core (StateMachine, 2-Bone Analytical IK, FrameAnimator)
  • Sura World Core (ChunkManager, Autotiling, Caves, Dungeons, A* Pathfinding)
  • Sura Optimization Core (SpatialHash, ObjectPool, BottleneckProfiler, DRS)
  • Input, Asset, Diagnostics & Engine2D Master Integration
"""

import os
import unittest
import pygame

# Headless mode for automated CI
os.environ["SDL_VIDEODRIVER"] = "dummy"

from surascript.engine.engine2d_pro import (
    SpriteBatch, TextureAtlas, Lighting2DProManager, Light2DPro, PostProcessPipeline,
    PhysicsCore2D, RigidBody2D, BoxCollider2D, CircleCollider2D, PlatformerController2D,
    Bone2D, Skeleton2D, AnimationStateMachine,
    BitmaskAutotiler, ChunkManager2D, CellularAutomataCave, BSPDungeonGenerator,
    Pathfinding2D, Flowfield2D,
    SpatialHashGrid2D, ObjectPool, PerformanceProfiler2D, DynamicResolutionScaler,
    UnifiedInputManager, SmartAssetManager2D, SceneRecoverySystem,
    BenchmarkCenter2D, DiagnosticCenter2D
)
from surascript.engine.engine_2d import Engine2D


class TestEngine2DV2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_sprite_batch_and_culling(self):
        batch = SpriteBatch(capacity=100)
        target = pygame.Surface((400, 300))
        surf = pygame.Surface((32, 32))

        batch.begin()
        # Item inside viewport
        batch.draw(surf, 50, 50, z_order=1)
        # Item outside viewport (should be culled)
        batch.draw(surf, 500, 500, z_order=0)

        viewport = pygame.Rect(0, 0, 400, 300)
        flushed = batch.flush(target, viewport_rect=viewport)

        self.assertEqual(flushed, 1)
        self.assertEqual(batch.culled_count, 1)

    def test_texture_atlas_compilation(self):
        atlas = TextureAtlas(max_width=512, max_height=512, padding=2)
        s1 = pygame.Surface((16, 16))
        s2 = pygame.Surface((32, 32))
        atlas.add_texture("tile1", s1)
        atlas.add_texture("tile2", s2)

        compiled = atlas.compile()
        self.assertIsNotNone(compiled)
        self.assertIn("tile1", atlas.regions)
        self.assertIn("tile2", atlas.regions)

        sub1 = atlas.get_subsurface("tile1")
        self.assertEqual(sub1.get_size(), (16, 16))

    def test_dynamic_lighting_and_shadows(self):
        lm = Lighting2DProManager(width=320, height=240)
        light = Light2DPro(x=160, y=120, radius=80, intensity=1.0)
        lm.add_light(light)

        target = pygame.Surface((320, 240))
        target.fill((200, 200, 200))
        lm.render_lighting(target)

        # Ensure target was modulated by lighting
        px = target.get_at((0, 0))
        self.assertLess(px[0], 200)

    def test_post_process_pipeline(self):
        frame = pygame.Surface((100, 100))
        frame.fill((200, 200, 200))

        pipeline = PostProcessPipeline()
        pipeline.enable_color_grading = True
        pipeline.color_grading.set_lut("sepia")
        pipeline.process(frame)

        # Check color change from tint (sepia reduces blue channel more than red)
        col = frame.get_at((50, 50))
        self.assertGreater(col[0], col[2])

    def test_physics_core_and_spatial_hash(self):
        physics = PhysicsCore2D(gravity_x=0.0, gravity_y=980.0)
        floor = RigidBody2D("floor", RigidBody2D.BODY_STATIC, x=0, y=200)
        floor.add_collider(BoxCollider2D(400, 50))
        physics.add_body(floor)

        box = RigidBody2D("box", RigidBody2D.BODY_DYNAMIC, x=100, y=100)
        box.add_collider(BoxCollider2D(32, 32))
        physics.add_body(box)

        # Step physics for ~0.8 sec (box lands on floor at y=168 around step 33)
        for _ in range(50):
            physics.step(0.016)

        # Box should fall onto floor and become grounded
        self.assertGreater(box.y, 100)
        self.assertTrue(box.is_grounded)
        self.assertLessEqual(box.y, 200)

    def test_physics_raycasting(self):
        physics = PhysicsCore2D()
        wall = RigidBody2D("target_wall", RigidBody2D.BODY_STATIC, x=300, y=50)
        wall.add_collider(BoxCollider2D(20, 200))
        physics.add_body(wall)

        # Ray towards wall
        hit = physics.raycast(origin_x=50, origin_y=100, dir_x=1.0, dir_y=0.0, max_dist=500.0)
        self.assertTrue(hit.hit)
        self.assertEqual(hit.body.name, "target_wall")
        self.assertAlmostEqual(hit.point_x, 300.0, delta=2.0)
        self.assertAlmostEqual(hit.normal_x, -1.0, delta=0.1)

    def test_platformer_controller(self):
        body = RigidBody2D("player", RigidBody2D.BODY_DYNAMIC, x=50, y=100)
        body.add_collider(BoxCollider2D(16, 32))
        body.is_grounded = True

        controller = PlatformerController2D(body)
        # Trigger jump
        controller.update(dt=0.016, move_dir=1.0, jump_pressed=True, jump_held=True)
        self.assertLess(body.vy, 0.0)  # Upward velocity
        self.assertGreater(body.vx, 0.0)  # Rightward velocity

    def test_skeletal_2_bone_ik(self):
        root = Bone2D("root", length=20.0, local_angle=90.0)
        upper = Bone2D("upper", length=40.0, local_angle=0.0)
        lower = Bone2D("lower", length=40.0, local_angle=0.0)
        root.add_child(upper)
        upper.add_child(lower)

        skel = Skeleton2D(root)
        skel.update_transforms(root_x=100.0, root_y=100.0)

        # Solve IK towards target (140, 160)
        success = skel.solve_two_bone_ik("upper", "lower", target_x=140.0, target_y=160.0)
        self.assertTrue(success)

    def test_animation_state_machine(self):
        sm = AnimationStateMachine(default_state="idle")
        sm.add_transition("idle", "run", lambda s: s.get_param("speed", 0) > 0.1)
        sm.add_transition("run", "idle", lambda s: s.get_param("speed", 0) <= 0.1)

        self.assertEqual(sm.current_state, "idle")
        sm.set_param("speed", 5.0)
        sm.update()
        self.assertEqual(sm.current_state, "run")

        sm.set_param("speed", 0.0)
        sm.update()
        self.assertEqual(sm.current_state, "idle")

    def test_world_chunks_and_autotiling(self):
        cm = ChunkManager2D(chunk_size=8, tile_size=16, view_radius_chunks=1)
        cm.set_tile(10, 10, 5)
        self.assertEqual(cm.get_tile(10, 10), 5)

        # Test bitmask autotiler: North (1, 0) and South (1, 2) around (1, 1) -> mask = 1 | 4 = 5
        grid = {(1, 0): 1, (1, 2): 1}
        mask = BitmaskAutotiler.get_4_neighbor_mask(grid, 1, 1, match_val=1)
        self.assertEqual(mask, 5)

    def test_procedural_map_generators(self):
        cave = CellularAutomataCave.generate(32, 32, fill_prob=0.45, steps=2, seed=42)
        self.assertEqual(len(cave), 32)
        self.assertEqual(len(cave[0]), 32)

        dungeon = BSPDungeonGenerator.generate(32, 32, min_room_size=4, max_leaf_size=10)
        self.assertEqual(len(dungeon), 32)
        self.assertEqual(len(dungeon[0]), 32)

    def test_pathfinding_a_star(self):
        grid = {}
        # Simple obstacle wall
        for y in range(0, 8):
            grid[(5, y)] = True
        # Gap at y=4
        grid[(5, 4)] = False

        path = Pathfinding2D.find_path(grid, start=(2, 4), goal=(8, 4))
        self.assertTrue(len(path) > 0)
        self.assertEqual(path[0], (2, 4))
        self.assertEqual(path[-1], (8, 4))

    def test_optimization_pool_and_drs(self):
        pool = ObjectPool(lambda: {"val": 0}, initial_size=10)
        obj = pool.acquire()
        self.assertEqual(pool.active_count, 1)
        pool.release(obj)
        self.assertEqual(pool.active_count, 0)

        drs = DynamicResolutionScaler(1280, 720, min_scale=0.5)
        # 3 frame drops
        drs.evaluate(current_fps=30.0, target_fps=60.0)
        drs.evaluate(current_fps=30.0, target_fps=60.0)
        w, h, scale = drs.evaluate(current_fps=30.0, target_fps=60.0)
        self.assertLess(scale, 1.0)
        self.assertLess(w, 1280)

    def test_unified_input_and_joystick(self):
        inp = UnifiedInputManager()
        inp.virtual_joystick_enabled = True
        inp._update_joystick(150, 600)  # Move joystick to the right
        axis_x = inp.get_axis("move_left", "move_right")
        self.assertGreater(axis_x, 0.0)

    def test_smart_asset_and_recovery(self):
        mgr = SmartAssetManager2D()
        fallback = mgr.load_texture_safe("non_existent_sprite.png")
        self.assertEqual(fallback.get_size(), (32, 32))

        # Check recovery snapshot
        rec = SceneRecoverySystem(project_root=".")
        snap_path = rec.create_snapshot("test_scene", {"player": {"x": 10, "y": 20}})
        self.assertTrue(os.path.isfile(snap_path))
        loaded = rec.get_latest_snapshot("test_scene")
        self.assertEqual(loaded["player"]["x"], 10)
        # Cleanup
        try:
            os.remove(snap_path)
        except Exception:
            pass

    def test_engine2d_master_integration(self):
        """Verifies that Engine2D master class initializes and executes pro cores."""
        e2d = Engine2D(width=640, height=360, headless=True)
        self.assertIsNotNone(e2d.batch)
        self.assertIsNotNone(e2d.physics_core)
        self.assertIsNotNone(e2d.profiler)
        self.assertIsNotNone(e2d.inspector)

        # Run update and render cycles
        dt = e2d.update()
        self.assertGreater(dt, 0.0)
        e2d.render()

        # Toggle inspector
        is_vis = e2d.inspector.toggle()
        self.assertTrue(is_vis)
        e2d.render()
        e2d.close()


if __name__ == "__main__":
    unittest.main()
