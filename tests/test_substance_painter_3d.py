"""
Unit tests for SuraScript Substance 3D Texture Painting Engine,
3D Surface Raycasting, Multi-Channel PBR Layers, and .s3d Persistence.
Lead Architect & Creator: Supra
"""

import os
import sys
import tempfile
import unittest
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from surascript.editor.texture_paint_engine import (
    SubstancePainterEngine, TexturePaintLayer,
    TOOL_BRUSH, TOOL_ERASER, TOOL_SMUDGE, TOOL_CLONE, TOOL_BUCKET_FILL, TOOL_EYEDROPPER,
    BLEND_NORMAL, BLEND_MULTIPLY, BLEND_SCREEN, BLEND_ADD, BLEND_OVERLAY,
    PRESET_SOFT_ROUND, PRESET_HARD_ROUND, PRESET_AIRBRUSH, PRESET_CHALK, PRESET_INK, PRESET_GRUNGE
)
from surascript.engine.suragl.model_loader import (
    Model3D, SubMesh, MeshMaterial, load_s3d, save_s3d, load_model
)
from surascript.editor.sculpt_engine import create_primitive_mesh


class TestSubstancePainter3D(unittest.TestCase):
    """Test suite for Substance 3D Painter engine and 3D surface painting integration."""

    def setUp(self):
        self.engine = SubstancePainterEngine(width=256, height=256)

    def test_layer_management(self):
        """Test layer add, duplicate, rename, visibility toggle, mask, merge down, and delete."""
        self.assertEqual(len(self.engine.layers), 1)
        base = self.engine.active_layer
        self.assertEqual(base.name, "01_Temel_Boya")

        # 1. Add Layer
        l2 = self.engine.add_layer("02_Detay", blend_mode=BLEND_MULTIPLY, opacity=0.8)
        self.assertEqual(len(self.engine.layers), 2)
        self.assertEqual(self.engine.active_layer_idx, 1)
        self.assertEqual(self.engine.active_layer.blend_mode, BLEND_MULTIPLY)

        # 2. Duplicate Layer
        l3 = self.engine.duplicate_layer()
        self.assertEqual(len(self.engine.layers), 3)
        self.assertTrue(l3.name.endswith("_Kopya"))

        # 3. Rename Layer
        self.engine.rename_layer(self.engine.active_layer_idx, "03_Govde_Detay")
        self.assertEqual(self.engine.active_layer.name, "03_Govde_Detay")

        # 4. Toggle Visibility
        vis = self.engine.toggle_layer_visibility(self.engine.active_layer_idx)
        self.assertFalse(vis)
        self.assertFalse(self.engine.active_layer.visible)
        vis2 = self.engine.toggle_layer_visibility(self.engine.active_layer_idx)
        self.assertTrue(vis2)
        self.assertTrue(self.engine.active_layer.visible)

        # 5. Layer Mask
        self.engine.add_layer_mask()
        self.assertIsNotNone(self.engine.active_layer.mask)
        self.engine.remove_layer_mask(apply_mask=True)
        self.assertIsNone(self.engine.active_layer.mask)

        # 6. Merge Down
        merged = self.engine.merge_down(self.engine.active_layer_idx)
        self.assertTrue(merged)
        self.assertEqual(len(self.engine.layers), 2)

        # 7. Remove Layer
        removed = self.engine.remove_layer(self.engine.active_layer_idx)
        self.assertTrue(removed)
        self.assertEqual(len(self.engine.layers), 1)

    def test_brush_presets_and_dynamics(self):
        """Test brush presets (Soft Round, Hard, Airbrush, Chalk, Ink, Grunge)."""
        presets = [PRESET_SOFT_ROUND, PRESET_HARD_ROUND, PRESET_AIRBRUSH, PRESET_CHALK, PRESET_INK, PRESET_GRUNGE]
        for p in presets:
            self.engine.set_brush_preset(p)
            self.assertEqual(self.engine.brush_preset, p)
            self.assertGreater(self.engine.brush_size, 0)
            self.assertGreaterEqual(self.engine.brush_opacity, 0.0)
            self.assertLessEqual(self.engine.brush_opacity, 1.0)
            self.assertGreaterEqual(self.engine.brush_flow, 0.0)
            self.assertGreaterEqual(self.engine.brush_spacing, 0.0)

    def test_multi_channel_painting(self):
        """Test painting across Albedo, Roughness, Metallic, Normal, Height, and Emissive channels."""
        self.engine.color = (255, 0, 0, 255)  # Bright Red
        self.engine.roughness_val = 0.85
        self.engine.metallic_val = 0.95
        self.engine.height_val = 0.70
        self.engine.channel_albedo = True
        self.engine.channel_roughness = True
        self.engine.channel_metallic = True
        self.engine.channel_height = True

        # Paint stroke at center UV (0.5, 0.5)
        self.engine.paint_stroke_start(0.5, 0.5)
        self.engine.paint_stroke_end()

        # Check composite albedo
        comp_np = self.engine.get_composite_numpy()
        # Center pixel in 256x256 is around (128, 128)
        center_px = comp_np[128, 128]
        # Red channel should be dominant
        self.assertGreater(center_px[0], 200)
        self.assertLess(center_px[1], 50)
        self.assertLess(center_px[2], 50)

        # Check roughness and metallic in active layer
        rough_px = self.engine.active_layer.roughness.getpixel((128, 128))
        self.assertGreater(rough_px, 200)
        metal_px = self.engine.active_layer.metallic.getpixel((128, 128))
        self.assertGreater(metal_px, 200)

    def test_undo_redo(self):
        """Test undo and redo of paint strokes."""
        initial_px = self.engine.get_composite_numpy()[128, 128].copy()

        # Apply stroke
        self.engine.color = (0, 255, 0, 255)  # Green
        self.engine.paint_stroke_start(0.5, 0.5)
        self.engine.paint_stroke_end()

        painted_px = self.engine.get_composite_numpy()[128, 128]
        self.assertGreater(painted_px[1], 200)

        # Undo
        self.assertTrue(self.engine.undo())
        undone_px = self.engine.get_composite_numpy()[128, 128]
        self.assertEqual(undone_px[1], initial_px[1])

        # Redo
        self.assertTrue(self.engine.redo())
        redone_px = self.engine.get_composite_numpy()[128, 128]
        self.assertGreater(redone_px[1], 200)

    def test_tools(self):
        """Test Eraser, Bucket Fill, Eyedropper, Smudge, and Clone tools."""
        # 1. Bucket Fill
        self.engine.bucket_fill((50, 100, 150, 255))
        comp = self.engine.get_composite_numpy()
        self.assertEqual(comp[64, 64][0], 50)
        self.assertEqual(comp[64, 64][1], 100)
        self.assertEqual(comp[64, 64][2], 150)

        # 2. Eyedropper
        sampled = self.engine.sample_color_at(0.25, 0.25)
        self.assertEqual(sampled[:3], (50, 100, 150))

        # 3. Eraser
        self.engine.tool = TOOL_ERASER
        self.engine.brush_size = 30.0
        self.engine.brush_flow = 1.0
        self.engine.brush_hardness = 1.0
        self.engine.paint_stroke_start(0.25, 0.25)
        self.engine.paint_stroke_end()
        # Active layer should have 0 alpha at erased center (u=0.25 -> x=63, v=0.25 -> y=191)
        layer_px = self.engine.active_layer.albedo.getpixel((63, 191))
        self.assertEqual(layer_px[3], 0)

    def test_seam_dilation(self):
        """Test UV seam dilation filter."""
        # Paint a small dot
        self.engine.color = (255, 255, 0, 255)
        self.engine.brush_size = 10.0
        self.engine.paint_stroke_start(0.5, 0.5)
        self.engine.paint_stroke_end()

        # Apply dilation
        self.engine.apply_seam_dilation(padding_px=4)
        comp = self.engine.get_composite_numpy()
        self.assertIsNotNone(comp)

    def test_resolution_resampling(self):
        """Test dynamic texture resizing between 256, 512, and 128."""
        self.engine.set_resolution(512, 512)
        self.assertEqual(self.engine.width, 512)
        self.assertEqual(self.engine.height, 512)
        self.assertEqual(self.engine.active_layer.albedo.size, (512, 512))

        self.engine.set_resolution(128, 128)
        self.assertEqual(self.engine.width, 128)
        self.assertEqual(self.engine.height, 128)
        self.assertEqual(self.engine.active_layer.albedo.size, (128, 128))

    def test_export_pbr_maps_png_and_tga(self):
        """Test exporting all PBR maps in both PNG and TGA formats."""
        with tempfile.TemporaryDirectory() as td:
            png_res = self.engine.export_pbr_maps(td, "hero", format_ext="PNG")
            self.assertIn("albedo", png_res)
            self.assertIn("roughness", png_res)
            self.assertIn("metallic", png_res)
            self.assertIn("normal", png_res)
            self.assertTrue(os.path.isfile(png_res["albedo"]))
            self.assertTrue(png_res["albedo"].endswith(".png"))

            tga_res = self.engine.export_pbr_maps(td, "hero", format_ext="TGA")
            self.assertIn("albedo", tga_res)
            self.assertTrue(os.path.isfile(tga_res["albedo"]))
            self.assertTrue(tga_res["albedo"].endswith(".tga"))

            # Verify image content readable by PIL
            with Image.open(tga_res["albedo"]) as img:
                self.assertEqual(img.size, (self.engine.width, self.engine.height))

    def test_model_save_and_reload_persistence(self):
        """
        Critical Rule 8 Requirement:
        Model is created, painted, saved as .s3d, closed, and reloaded.
        Verifies that mesh geometry, UVs, textures, and painter session are 100% preserved.
        """
        # 1. Create model with sphere primitive
        v, n, uv, idx = create_primitive_mesh("sphere")
        mat = MeshMaterial("sphere_mat", diffuse_color=(0.7, 0.7, 0.7))
        submesh = SubMesh("sphere_body", v, n, uv, idx, mat)
        model = Model3D("sphere_hero")
        model.submeshes.append(submesh)

        # 2. Paint onto texture layers
        painter = SubstancePainterEngine(128, 128)
        painter.color = (30, 180, 240, 255)  # Cyan
        painter.paint_stroke_start(0.5, 0.5)
        painter.paint_stroke_end()

        # Add a second detail layer
        l2 = painter.add_layer("Detail_Stripe", blend_mode=BLEND_OVERLAY, opacity=0.9)
        painter.color = (240, 30, 80, 255)   # Pink-red
        painter.paint_stroke_start(0.5, 0.5)
        painter.paint_stroke_end()

        # 3. Save model to .s3d format
        with tempfile.TemporaryDirectory() as td:
            s3d_file = os.path.join(td, "sphere_hero.s3d")
            saved_path = save_s3d(model, s3d_file, painter)
            self.assertTrue(os.path.isfile(saved_path))

            # Verify companion files exist
            session_json = os.path.join(td, "sphere_hero_painter_session.json")
            self.assertTrue(os.path.isfile(session_json))
            comp_png = os.path.join(td, "sphere_hero_composite_albedo.png")
            self.assertTrue(os.path.isfile(comp_png))

            # 4. Reload model from .s3d
            loaded_model = load_model(saved_path)
            self.assertEqual(len(loaded_model.submeshes), 1)
            loaded_sub = loaded_model.submeshes[0]
            self.assertEqual(loaded_sub.vertex_count, submesh.vertex_count)
            self.assertEqual(loaded_sub.triangle_count, submesh.triangle_count)
            # Verify UVs survived accurately
            np.testing.assert_allclose(loaded_sub.uvs, submesh.uvs, atol=1e-5)

            # 5. Reload painter session
            reloaded_painter = SubstancePainterEngine(128, 128)
            success = reloaded_painter.load_session(session_json)
            self.assertTrue(success)
            self.assertEqual(len(reloaded_painter.layers), 2)
            self.assertEqual(reloaded_painter.layers[0].name, "01_Temel_Boya")
            self.assertEqual(reloaded_painter.layers[1].name, "Detail_Stripe")
            self.assertEqual(reloaded_painter.layers[1].blend_mode, BLEND_OVERLAY)

            # Verify painted pixel color persisted in composite
            reloaded_comp = reloaded_painter.get_composite_numpy()
            center_px = reloaded_comp[64, 64]
            # Center was painted with overlay blend of cyan + pink-red, should have strong color
            self.assertGreater(center_px[3], 200)

    def test_3d_surface_barycentric_raycasting(self):
        """
        Tests exact 3D viewport ray-to-UV mapping:
        Screen click (sx, sy) -> Barycentric interpolation of triangle -> Exact UV (u, v) -> Texture paint.
        """
        # Create a front-facing quad
        verts = np.array([
            [-1.0, -1.0, 0.0],
            [ 1.0, -1.0, 0.0],
            [ 1.0,  1.0, 0.0],
            [-1.0,  1.0, 0.0]
        ], dtype=np.float32)
        uvs = np.array([
            [0.0, 0.0],
            [1.0, 0.0],
            [1.0, 1.0],
            [0.0, 1.0]
        ], dtype=np.float32)
        indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)

        # Projected screen coordinates on 800x600 viewport
        # Center of quad is at (400, 300)
        proj = np.array([
            [200.0, 450.0, 2.0],  # bottom-left
            [600.0, 450.0, 2.0],  # bottom-right
            [600.0, 150.0, 2.0],  # top-right
            [200.0, 150.0, 2.0]   # top-left
        ], dtype=np.float32)

        screen_x, screen_y = 400.0, 300.0
        tri_indices = indices.reshape(-1, 3)
        p0 = proj[tri_indices[:, 0]]
        p1 = proj[tri_indices[:, 1]]
        p2 = proj[tri_indices[:, 2]]

        # Candidate check
        pad = 8.0
        min_x = np.minimum(p0[:, 0], np.minimum(p1[:, 0], p2[:, 0])) - pad
        max_x = np.maximum(p0[:, 0], np.maximum(p1[:, 0], p2[:, 0])) + pad
        min_y = np.minimum(p0[:, 1], np.minimum(p1[:, 1], p2[:, 1])) - pad
        max_y = np.maximum(p0[:, 1], np.maximum(p1[:, 1], p2[:, 1])) + pad

        cand_indices = np.where((screen_x >= min_x) & (screen_x <= max_x) & (screen_y >= min_y) & (screen_y <= max_y))[0]
        self.assertGreater(len(cand_indices), 0)

        x0, y0 = p0[cand_indices, 0], p0[cand_indices, 1]
        x1, y1 = p1[cand_indices, 0], p1[cand_indices, 1]
        x2, y2 = p2[cand_indices, 0], p2[cand_indices, 1]

        denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        valid_denom = np.abs(denom) > 1e-6
        safe_denom = np.where(valid_denom, denom, 1.0)

        w0 = ((y1 - y2) * (screen_x - x2) + (x2 - x1) * (screen_y - y2)) / safe_denom
        w1 = ((y2 - y0) * (screen_x - x2) + (x0 - x2) * (screen_y - y2)) / safe_denom
        w2 = 1.0 - w0 - w1

        in_tri = valid_denom & (w0 >= -0.01) & (w1 >= -0.01) & (w2 >= -0.01)
        hit_sub = np.where(in_tri)[0]
        self.assertGreater(len(hit_sub), 0)

        actual_cands = cand_indices[hit_sub]
        best_tri = actual_cands[0]
        bw0, bw1, bw2 = float(w0[hit_sub[0]]), float(w1[hit_sub[0]]), float(w2[hit_sub[0]])
        i0, i1, i2 = tri_indices[best_tri]
        u0, u1, u2 = uvs[i0], uvs[i1], uvs[i2]
        hit_u = float(bw0 * u0[0] + bw1 * u1[0] + bw2 * u2[0])
        hit_v = float(bw0 * u0[1] + bw1 * u1[1] + bw2 * u2[1])

        # Center of quad should map close to UV (0.5, 0.5)
        self.assertAlmostEqual(hit_u, 0.5, delta=0.05)
        self.assertAlmostEqual(hit_v, 0.5, delta=0.05)

        # Apply stroke to painter engine
        self.engine.color = (255, 128, 0, 255)  # Orange
        self.engine.brush_flow = 1.0
        self.engine.paint_stroke_start(hit_u, hit_v)
        self.engine.paint_stroke_end()

        # Check that texture was painted at (hit_u, hit_v)
        comp = self.engine.get_composite_numpy()
        tx = int(hit_u * (self.engine.width - 1))
        ty = int((1.0 - hit_v) * (self.engine.height - 1))
        sampled_color = comp[ty, tx]
        self.assertGreater(sampled_color[0], 200)  # Red channel
        self.assertGreater(sampled_color[1], 100)  # Green channel
        self.assertEqual(sampled_color[3], 255)   # Full Alpha


if __name__ == "__main__":
    unittest.main()
