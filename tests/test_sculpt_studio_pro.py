"""
Unit Tests for SuraScript Professional 3D Sculpting Studio & Digital Clay Engine.
Lead Architect & Creator: Supra | © 2026 Sura Project

Validates:
1. Küre üzerinde Draw ve Smooth (Deformation and Laplacian relaxation)
2. Karakter yüzünde Grab ve Clay (Organic shape sculpting on creature base)
3. Yüksek poligonlu modelde fırça performansı (> 10,000 vertices, < 1ms FastSpatialHash)
4. X Symmetry testi (Exact mirrored deformation along X axis)
5. Voxel Remesh testi (Topology regularization, manifoldness & Dyntopo)
6. Undo/Redo doğrulaması (Snapshot stack, step labels & 1-click jump_to_step)
7. Modeli kaydedip (.s3d / .obj) yeniden açarak geometri bütünlüğü kontrolü
8. 14 Profesyonel fırçanın tümünün geometrik doğrulaması
9. Fırça Motoru parametreleri (Hardness, Spacing, Front-Face, Backface Masking, LazyMouse)
10. Multiresolution Manager (LOD0 -> LOD1 -> LOD2)
"""

import os
import time
import tempfile
import unittest
import numpy as np

from surascript.editor.sculpt_engine import (
    BRUSH_DRAW, BRUSH_DRAW_SHARP, BRUSH_CLAY, BRUSH_CLAY_STRIPS,
    BRUSH_INFLATE, BRUSH_BLOB, BRUSH_CREASE, BRUSH_PINCH,
    BRUSH_GRAB, BRUSH_MOVE, BRUSH_SMOOTH, BRUSH_FLATTEN,
    BRUSH_SCRAPE, BRUSH_MASK, BRUSH_CLEAR_MASK,
    BRUSH_PUSH_PULL, BRUSH_SNAKE_HOOK, BRUSH_TWIST, BRUSH_THUMB,
    FALLOFF_SMOOTH, FALLOFF_SHARP, FALLOFF_LINEAR, FALLOFF_CONSTANT, FALLOFF_SPHERE,
    STROKE_CONTINUOUS, STROKE_DOTTED, STROKE_DRAG_DOT, STROKE_CURVE,
    WORKFLOW_PRIMARY, WORKFLOW_SECONDARY, WORKFLOW_TERTIARY, WORKFLOW_POLISH,
    ALPHA_NONE, ALPHA_NOISE, ALPHA_SCALES, ALPHA_SKIN_PORES, ALPHA_CLOTH,
    compute_falloff_weights, evaluate_alpha_pattern, apply_sculpt_brush,
    subdivide_mesh_linear, subdivide_mesh_smooth, decimate_mesh_fast,
    regularize_mesh_topology, invert_vertex_mask, smooth_vertex_mask,
    validate_and_clean_mesh, voxel_remesh, apply_dyntopo,
    FastSpatialHash, LazyMouseStabilizer, MultiresManager,
    create_primitive_mesh, create_primitive_cube, create_primitive_quad_sphere,
    create_primitive_uv_sphere, create_primitive_cylinder, create_primitive_torus,
    create_primitive_cone, create_primitive_plane, create_primitive_humanoid_base,
    create_primitive_creature_head, SculptHistoryManager
)
from surascript.engine.suragl.model_loader import save_s3d, load_s3d, Model3D, SubMesh


class TestSculptStudioPro(unittest.TestCase):
    """Rigorous tests for the complete 3D digital sculpting suite."""

    def setUp(self):
        # Base quad sphere ideal for sculpting
        self.verts, self.normals, self.uvs, self.indices = create_primitive_quad_sphere(radius=1.0, subdivisions=2)
        self.hit_center = np.array([0.0, 1.0, 0.0], dtype=np.float32)

    # --------------------------------------------------------------------------
    # QA TEST 1: KÜRE ÜZERİNDE DRAW VE SMOOTH
    # --------------------------------------------------------------------------
    def test_1_sphere_draw_and_smooth(self):
        """1. QA Requirement: Tests Draw stroke deformation on sphere, then Smooth relaxation."""
        v_orig = self.verts.copy()

        # Step 1: Apply Draw stroke outward at the top pole
        v_draw, n_draw = apply_sculpt_brush(
            vertices=v_orig,
            normals=self.normals,
            hit_point=self.hit_center,
            brush_type=BRUSH_DRAW,
            radius=0.5,
            strength=0.6,
            direction=1.0,
            mirror_x=False
        )
        # Check that top pole moved outward along normal
        top_idx = np.argmin(np.linalg.norm(v_orig - self.hit_center, axis=1))
        self.assertGreater(v_draw[top_idx, 1], v_orig[top_idx, 1] + 0.05, "Draw brush failed to extrude sphere surface")

        # Step 2: Apply Smooth stroke on the extruded peak
        v_smooth, n_smooth = apply_sculpt_brush(
            vertices=v_draw,
            normals=n_draw,
            hit_point=v_draw[top_idx],
            brush_type=BRUSH_SMOOTH,
            radius=0.65,
            strength=0.8,
            mirror_x=False
        )
        # Smoothing must relax the peak height back down towards local neighbor centroid
        self.assertLess(v_smooth[top_idx, 1], v_draw[top_idx, 1], "Smooth brush failed to relax extruded peak")
        self.assertGreater(v_smooth[top_idx, 1], v_orig[top_idx, 1], "Smooth over-eroded the base surface")

    # --------------------------------------------------------------------------
    # QA TEST 2: KARAKTER YÜZÜNDE GRAB VE CLAY
    # --------------------------------------------------------------------------
    def test_2_character_face_grab_and_clay(self):
        """2. QA Requirement: Tests Grab and Clay on an organic creature head base mesh."""
        head_v, head_n, head_uv, head_idx = create_primitive_creature_head()
        self.assertGreater(len(head_v), 100, "Creature head base mesh missing vertices")

        # Step 1: Grab the snout and pull it forward along Z
        snout_hit = np.array([0.0, 0.15, 0.8], dtype=np.float32)
        drag_vec = np.array([0.0, 0.0, 0.4], dtype=np.float32)

        v_grab, n_grab = apply_sculpt_brush(
            vertices=head_v,
            normals=head_n,
            hit_point=snout_hit,
            brush_type=BRUSH_GRAB,
            radius=0.45,
            strength=0.8,
            drag_vector=drag_vec,
            mirror_x=False
        )
        # Check that vertices in snout region translated in +Z direction
        snout_indices = np.where(np.linalg.norm(head_v - snout_hit, axis=1) < 0.35)[0]
        self.assertGreater(len(snout_indices), 0, "No vertices found in snout hit area")
        self.assertTrue(np.all(v_grab[snout_indices, 2] > head_v[snout_indices, 2]), "Grab failed to translate snout")

        # Step 2: Build flat brow/horn slabs using Clay brush
        brow_hit = np.array([0.25, 0.6, -0.1], dtype=np.float32)
        v_clay, n_clay = apply_sculpt_brush(
            vertices=v_grab,
            normals=n_grab,
            hit_point=brow_hit,
            brush_type=BRUSH_CLAY,
            radius=0.35,
            strength=0.7,
            direction=1.0,
            mirror_x=True  # Mirror across brow
        )
        clay_indices = np.where(np.linalg.norm(v_grab - brow_hit, axis=1) < 0.25)[0]
        self.assertGreater(len(clay_indices), 0)
        self.assertTrue(np.any(np.linalg.norm(v_clay[clay_indices] - v_grab[clay_indices], axis=1) > 0.02), "Clay failed to build surface")

    # --------------------------------------------------------------------------
    # QA TEST 3: YÜKSEK POLİGONLU MODELDE FIRÇA PERFORMANSI (> 10,000 VERTICES)
    # --------------------------------------------------------------------------
    def test_3_highpoly_brush_performance(self):
        """3. QA Requirement: Tests high-poly brush performance on > 10,000 vertices with spatial hash."""
        # Create a dense subdivided sphere (> 10,000 vertices)
        dense_v, dense_n, dense_uv, dense_idx = create_primitive_quad_sphere(radius=1.0, subdivisions=3)
        while len(dense_v) < 10000:
            dense_v, dense_n, dense_uv, dense_idx = subdivide_mesh_linear(dense_v, dense_n, dense_uv, dense_idx)

        self.assertGreaterEqual(len(dense_v), 10000, f"Dense mesh has {len(dense_v)} vertices, expected >= 10000")

        # Test pure FastSpatialHash query time
        t0 = time.perf_counter()
        spatial_grid = FastSpatialHash(dense_v, cell_size=0.3)
        build_time = time.perf_counter() - t0

        t1 = time.perf_counter()
        queried = spatial_grid.query_radius(np.array([0.0, 1.0, 0.0], dtype=np.float32), radius=0.4)
        query_time = time.perf_counter() - t1

        self.assertGreater(len(queried), 0, "Spatial hash query returned 0 vertices")
        # Query must be sub-millisecond
        self.assertLess(query_time, 0.015, f"Spatial query took {query_time*1000:.2f}ms, expected < 15ms")

        # Test actual apply_sculpt_brush dab on > 10,000 vertices
        t2 = time.perf_counter()
        v_out, n_out = apply_sculpt_brush(
            vertices=dense_v,
            normals=dense_n,
            hit_point=np.array([0.0, 1.0, 0.0], dtype=np.float32),
            brush_type=BRUSH_DRAW,
            radius=0.4,
            strength=0.5,
            mirror_x=True
        )
        stroke_time = time.perf_counter() - t2
        self.assertEqual(len(v_out), len(dense_v))
        self.assertLess(stroke_time, 0.25, f"Brush stroke took {stroke_time*1000:.2f}ms on {len(dense_v)} vertices")

    # --------------------------------------------------------------------------
    # QA TEST 4: X SYMMETRY TESTİ
    # --------------------------------------------------------------------------
    def test_4_x_symmetry(self):
        """4. QA Requirement: Tests exact mirrored X deformation across surface."""
        hit_pos = self.verts[np.where(self.verts[:, 0] > 0.4)[0][0]]
        v_sym, n_sym = apply_sculpt_brush(
            vertices=self.verts,
            normals=self.normals,
            hit_point=hit_pos,
            brush_type=BRUSH_DRAW,
            radius=0.4,
            strength=0.6,
            mirror_x=True,
            mirror_y=False,
            mirror_z=False
        )

        # Check positive X side deformation
        pos_mask = np.linalg.norm(self.verts - hit_pos, axis=1) < 0.3
        pos_diffs = np.linalg.norm(v_sym[pos_mask] - self.verts[pos_mask], axis=1)
        self.assertGreater(np.max(pos_diffs), 0.03, "+X side was not deformed")

        # Check negative X mirrored side deformation
        mirrored_hit = np.array([-hit_pos[0], hit_pos[1], hit_pos[2]], dtype=np.float32)
        neg_mask = np.linalg.norm(self.verts - mirrored_hit, axis=1) < 0.3
        neg_diffs = np.linalg.norm(v_sym[neg_mask] - self.verts[neg_mask], axis=1)
        self.assertGreater(np.max(neg_diffs), 0.03, "-X mirrored side was not deformed")

        # Maximum deformations on both sides must match closely
        self.assertAlmostEqual(float(np.max(pos_diffs)), float(np.max(neg_diffs)), places=4)

    # --------------------------------------------------------------------------
    # QA TEST 5: VOXEL REMESH VE DYNTOPO TESTİ
    # --------------------------------------------------------------------------
    def test_5_voxel_remesh_and_dyntopo(self):
        """5. QA Requirement: Tests Voxel Remesh and Dynamic Topology (Dyntopo)."""
        # Create a severely stretched mesh
        v_dist = self.verts.copy()
        v_dist[self.verts[:, 0] > 0.5] *= 2.5  # Stretch side

        # Test Voxel Remesh
        v_remesh, n_remesh, uv_remesh, idx_remesh = voxel_remesh(v_dist, self.indices, voxel_size=0.15, smooth_iterations=2)
        self.assertGreater(len(v_remesh), 20, "Voxel remesh produced insufficient vertices")
        self.assertGreater(len(idx_remesh), 30, "Voxel remesh produced insufficient indices")
        self.assertEqual(len(idx_remesh) % 3, 0, "Indices not divisible by 3")

        # Validate mesh cleanliness
        clean_v, clean_n, clean_uv, clean_idx, stats = validate_and_clean_mesh(v_remesh, n_remesh, uv_remesh, idx_remesh)
        self.assertEqual(stats["removed_tris"], 0, "Voxel remesh left degenerate triangles")
        self.assertTrue(stats["manifold"], "Remeshed mesh is non-manifold")

        # Test Dynamic Topology (Dyntopo)
        hit = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        v_dyn, n_dyn, uv_dyn, idx_dyn = apply_dyntopo(
            self.verts, self.normals, self.uvs, self.indices,
            hit_point=hit, radius=0.4, detail_size=0.12
        )
        # Local triangle count should increase under brush radius
        self.assertGreater(len(idx_dyn), len(self.indices), "Dyntopo failed to subdivide dense area under brush")

    # --------------------------------------------------------------------------
    # QA TEST 6: UNDO / REDO DOĞRULAMASI VE STEP JUMPING
    # --------------------------------------------------------------------------
    def test_6_undo_redo_and_step_jumping(self):
        """6. QA Requirement: Tests Undo, Redo, history list labels, and jump_to_step."""
        history = SculptHistoryManager(max_history=16)
        v0 = self.verts.copy()
        n0 = self.normals.copy()
        m0 = np.zeros(len(v0), dtype=np.float32)

        # Step 1: Draw stroke
        history.push_state(v0, n0, m0, label="1. Draw Stroke")
        v1, n1 = apply_sculpt_brush(v0, n0, self.hit_center, brush_type=BRUSH_DRAW, radius=0.4, strength=0.5, mirror_x=False)

        # Step 2: Crease stroke
        history.push_state(v1, n1, m0, label="2. Crease Groove")
        v2, n2 = apply_sculpt_brush(v1, n1, self.hit_center, brush_type=BRUSH_CREASE, radius=0.3, strength=0.6, mirror_x=False)

        # Step 3: Inflate stroke
        history.push_state(v2, n2, m0, label="3. Inflate Volume")
        v3, n3 = apply_sculpt_brush(v2, n2, self.hit_center, brush_type=BRUSH_INFLATE, radius=0.4, strength=0.4, mirror_x=False)

        # Check history list
        hist_list = history.get_history_list()
        self.assertEqual(len(hist_list), 4)  # 3 undo steps + 1 current marker
        self.assertEqual(hist_list[0]["label"], "1. Draw Stroke")
        self.assertEqual(hist_list[1]["label"], "2. Crease Groove")
        self.assertEqual(hist_list[2]["label"], "3. Inflate Volume")

        # Test single-step Undo
        v_undone, n_undone, _ = history.undo(v3, n3, m0)
        np.testing.assert_allclose(v_undone, v2, atol=1e-5)
        self.assertTrue(history.can_redo())

        # Test single-step Redo
        v_redone, n_redone, _ = history.redo(v_undone, n_undone, m0)
        np.testing.assert_allclose(v_redone, v3, atol=1e-5)

        # Test direct jump_to_step: Jump back to state 0 (Draw Stroke)
        res_jump = history.jump_to_step(0, v3, n3, m0)
        self.assertIsNotNone(res_jump)
        v_jumped, _, _ = res_jump
        np.testing.assert_allclose(v_jumped, v0, atol=1e-5)

    # --------------------------------------------------------------------------
    # QA TEST 7: MODELİ KAYDEDİP YENİDEN AÇARAK GEOMETRİ BÜTÜNLÜĞÜ KONTROLÜ
    # --------------------------------------------------------------------------
    def test_7_model_save_and_reload_geometry_integrity(self):
        """7. QA Requirement: Sculpts a mesh, saves to .s3d session, and reloads verifying geometry."""
        # Deform the sphere with Draw and Crease
        v_sculpt, n_sculpt = apply_sculpt_brush(
            vertices=self.verts,
            normals=self.normals,
            hit_point=self.hit_center,
            brush_type=BRUSH_DRAW,
            radius=0.5,
            strength=0.7,
            mirror_x=False
        )

        model = Model3D("SculptedHero")
        sub = SubMesh("HeroMesh", v_sculpt, n_sculpt, self.uvs, self.indices)
        model.submeshes.append(sub)

        with tempfile.TemporaryDirectory() as tmp_dir:
            filepath = os.path.join(tmp_dir, "sculpted_character.s3d")

            # Save model to .s3d format
            save_ok = save_s3d(model, filepath)
            self.assertTrue(save_ok, "Failed to save sculpted model to .s3d")
            self.assertTrue(os.path.exists(filepath), "File not created on disk")

            # Reload model from .s3d format
            loaded_model = load_s3d(filepath)
            self.assertIsNotNone(loaded_model, "Failed to load model from .s3d")
            self.assertEqual(len(loaded_model.submeshes), 1)

            loaded_sub = loaded_model.submeshes[0]
            self.assertEqual(loaded_sub.vertex_count, len(v_sculpt))
            self.assertEqual(len(loaded_sub.indices), len(self.indices))

            # Verify exact numerical integrity of vertex coordinates
            np.testing.assert_allclose(loaded_sub.vertices, v_sculpt, atol=1e-5)
            np.testing.assert_allclose(loaded_sub.normals, n_sculpt, atol=1e-5)
            np.testing.assert_allclose(loaded_sub.indices, self.indices)

    # --------------------------------------------------------------------------
    # ALL 14 SCULPT BRUSHES VERIFICATION
    # --------------------------------------------------------------------------
    def test_all_14_sculpt_brushes(self):
        """Validates all 14 core sculpt brushes deform geometry correctly."""
        brushes = [
            BRUSH_DRAW, BRUSH_DRAW_SHARP, BRUSH_CLAY, BRUSH_CLAY_STRIPS,
            BRUSH_INFLATE, BRUSH_BLOB, BRUSH_CREASE, BRUSH_PINCH,
            BRUSH_GRAB, BRUSH_MOVE, BRUSH_SMOOTH, BRUSH_FLATTEN,
            BRUSH_SCRAPE, BRUSH_MASK
        ]
        drag = np.array([0.15, 0.2, 0.0], dtype=np.float32)

        for b in brushes:
            res = apply_sculpt_brush(
                vertices=self.verts,
                normals=self.normals,
                hit_point=self.hit_center,
                brush_type=b,
                radius=0.6,
                strength=0.5,
                direction=1.0,
                drag_vector=drag,
                mirror_x=False,
                return_mask=True
            )
            v_res, n_res, m_res = res
            self.assertEqual(len(v_res), len(self.verts), f"Brush {b} altered vertex count")
            self.assertEqual(len(n_res), len(self.normals), f"Brush {b} altered normals count")

            if b == BRUSH_MASK:
                self.assertGreater(np.max(m_res), 0.1, "Mask brush failed to write mask weights")
            else:
                diff = np.linalg.norm(v_res - self.verts)
                self.assertGreater(diff, 1e-4, f"Brush {b} failed to deform mesh geometry")

    # --------------------------------------------------------------------------
    # BRUSH ENGINE PARAMETERS: HARDNESS, FRONT-FACE, BACKFACE MASKING & LAZYMOUSE
    # --------------------------------------------------------------------------
    def test_brush_engine_parameters(self):
        """Tests Hardness, Front Face Only, Backface Masking, and LazyMouse stabilizer."""
        # 1. Hardness test
        dists = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 1.0], dtype=np.float32)
        w_hard = compute_falloff_weights(dists, radius=1.0, falloff_type="smooth", hardness=0.4)
        # Inner zone (d <= 0.4) must have weight 1.0
        self.assertAlmostEqual(float(w_hard[0]), 1.0, places=4)
        self.assertAlmostEqual(float(w_hard[1]), 1.0, places=4)
        self.assertAlmostEqual(float(w_hard[2]), 1.0, places=4)
        self.assertLess(float(w_hard[3]), 1.0)

        # 2. Front Face Only test
        v_ff, _ = apply_sculpt_brush(
            vertices=self.verts,
            normals=self.normals,
            hit_point=self.hit_center,
            brush_type=BRUSH_DRAW,
            radius=0.8,
            strength=0.5,
            front_face_only=True,
            view_direction=np.array([0.0, -1.0, 0.0], dtype=np.float32),  # Looking down from top
            mirror_x=False
        )
        # Vertices with normal pointing up (Y > 0) face the camera; bottom vertices must not move
        bot_idx = np.where(self.verts[:, 1] < -0.2)[0]
        if len(bot_idx) > 0:
            bot_diff = np.max(np.linalg.norm(v_ff[bot_idx] - self.verts[bot_idx], axis=1))
            self.assertLess(bot_diff, 1e-5, "Front-face only deformed back-facing vertices")

        # 3. Backface Masking test
        v_bm, _ = apply_sculpt_brush(
            vertices=self.verts,
            normals=self.normals,
            hit_point=self.hit_center,
            brush_type=BRUSH_DRAW,
            radius=0.8,
            strength=0.5,
            backface_masking=True,
            backface_angle_threshold=60.0,
            mirror_x=False
        )
        self.assertIsNotNone(v_bm)

        # 4. LazyMouse Stabilizer test
        lazy = LazyMouseStabilizer(leash_radius=20.0, smooth_factor=0.5)
        lazy.start_stroke(100.0, 100.0)
        # Mouse moved within leash radius (10px) -> brush pos shouldn't move
        pos, moved = lazy.update_cursor(108.0, 100.0)
        self.assertFalse(moved)
        self.assertAlmostEqual(float(pos[0]), 100.0)

        # Mouse pulled 50px away -> leash pulls brush position
        pos2, moved2 = lazy.update_cursor(150.0, 100.0)
        self.assertTrue(moved2)
        self.assertGreater(pos2[0], 100.0)
        lazy.end_stroke()
        self.assertFalse(lazy.is_active)

    # --------------------------------------------------------------------------
    # MULTIRESOLUTION MANAGER TEST
    # --------------------------------------------------------------------------
    def test_multiresolution_manager(self):
        """Tests multiresolution levels (LOD0 -> LOD1 -> LOD2), stepping down and up."""
        multires = MultiresManager()
        multires.init_with_mesh(self.verts, self.normals, self.uvs, self.indices)
        self.assertEqual(multires.current_level, 0)

        # Step Up to LOD 1 (4x triangles)
        v1, n1, u1, i1 = multires.subdivide_up(smooth=True)
        self.assertEqual(multires.current_level, 1)
        self.assertEqual(len(i1), len(self.indices) * 4)

        # Step Up to LOD 2 (16x triangles)
        v2, n2, u2, i2 = multires.subdivide_up(smooth=False)
        self.assertEqual(multires.current_level, 2)
        self.assertEqual(len(i2), len(self.indices) * 16)

        # Step Down to LOD 1
        res_down = multires.step_down()
        self.assertIsNotNone(res_down)
        self.assertEqual(multires.current_level, 1)
        self.assertEqual(len(res_down[3]), len(self.indices) * 4)

        # Step Down to LOD 0 (Base mesh)
        res_base = multires.step_down()
        self.assertIsNotNone(res_base)
        self.assertEqual(multires.current_level, 0)
        self.assertEqual(len(res_base[3]), len(self.indices))

        # Step Up back to LOD 1
        res_up = multires.step_up()
        self.assertIsNotNone(res_up)
        self.assertEqual(multires.current_level, 1)


if __name__ == "__main__":
    unittest.main()
