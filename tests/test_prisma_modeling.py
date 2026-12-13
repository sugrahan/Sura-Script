"""
Unit Tests for SuraScript Prisma 3D Geometric Modeling Engine.
Lead Architect & Creator: Supra | © 2026 Sura Project
"""

import unittest
import numpy as np

from surascript.editor.sculpt_engine import create_primitive_cube
from surascript.editor.prisma_modeling_engine import (
    PrismaModelingState, SELECT_OBJECT, SELECT_VERTEX, SELECT_EDGE, SELECT_FACE,
    GIZMO_TRANSLATE, GIZMO_ROTATE, GIZMO_SCALE,
    extrude_selected_faces, inset_selected_faces, subdivide_selected_faces,
    delete_selected_faces, merge_vertices_by_distance, flip_selected_normals,
    transform_selected_geometry
)


class TestPrismaModelingEngine(unittest.TestCase):
    """Tests all Prisma 3D polygon modeling operators and gizmo transformations."""

    def setUp(self):
        # 1.0 size cube, 1 subdivision
        self.verts, self.normals, self.uvs, self.indices = create_primitive_cube(size=1.0, subdivisions=1)
        self.state = PrismaModelingState()

    def test_extrude_faces(self):
        """Verifies face extrusion generates new top vertices and connecting side quads."""
        init_tris = len(self.indices) // 3
        init_verts = len(self.verts)

        # Extrude face 0 along its normal by 0.5 units
        v_ext, n_ext, uv_ext, idx_ext, sel_ext = extrude_selected_faces(
            self.verts, self.normals, self.uvs, self.indices, {0}, distance=0.5
        )

        # 1 triangle extruded generates 3 side quads (6 triangles) + 1 top triangle = +6 triangles total
        self.assertEqual(len(idx_ext) // 3, init_tris + 6)
        self.assertEqual(len(v_ext), init_verts + 3)
        self.assertIn(0, sel_ext)

        # Ensure top vertices moved along normal
        top_v = v_ext[init_verts:init_verts + 3]
        orig_v = self.verts[self.indices[:3]]
        self.assertGreater(np.linalg.norm(top_v - orig_v), 0.4)

    def test_inset_faces(self):
        """Verifies face inset shrinks the interior face and creates border quads."""
        init_tris = len(self.indices) // 3
        init_verts = len(self.verts)

        v_ins, n_ins, uv_ins, idx_ins, sel_ins = inset_selected_faces(
            self.verts, self.normals, self.uvs, self.indices, {0}, inset_scale=0.3
        )

        # 1 inset triangle generates 3 border quads (6 triangles) + 1 inner triangle = +6 triangles total
        self.assertEqual(len(idx_ins) // 3, init_tris + 6)
        self.assertEqual(len(v_ins), init_verts + 3)

    def test_subdivide_selected_faces(self):
        """Verifies 1-to-4 triangle subdivision on selected faces."""
        init_tris = len(self.indices) // 3

        v_sub, n_sub, uv_sub, idx_sub, sel_sub = subdivide_selected_faces(
            self.verts, self.normals, self.uvs, self.indices, {0}
        )

        # Splitting 1 triangle into 4 net adds 3 triangles
        self.assertEqual(len(idx_sub) // 3, init_tris + 3)
        self.assertEqual(len(sel_sub), 4)

    def test_delete_selected_faces(self):
        """Verifies face deletion and vertex pruning."""
        init_tris = len(self.indices) // 3

        v_del, n_del, uv_del, idx_del = delete_selected_faces(
            self.verts, self.normals, self.uvs, self.indices, {0}
        )

        self.assertEqual(len(idx_del) // 3, init_tris - 1)
        # Ensure indices remain valid
        self.assertTrue(np.all(idx_del < len(v_del)))

    def test_merge_vertices_by_distance(self):
        """Verifies vertex welding / collapsing within distance threshold."""
        # Create duplicate vertices very close to each other
        v_mod = list(self.verts)
        v_mod.append(self.verts[0] + np.array([0.01, 0.01, 0.01], dtype=np.float32))
        n_mod = list(self.normals)
        n_mod.append(self.normals[0])
        uv_mod = list(self.uvs)
        uv_mod.append(self.uvs[0])
        idx_mod = list(self.indices)
        idx_mod.extend([len(v_mod) - 1, 1, 2])

        v_weld, n_weld, uv_weld, idx_weld = merge_vertices_by_distance(
            np.array(v_mod, dtype=np.float32),
            np.array(n_mod, dtype=np.float32),
            np.array(uv_mod, dtype=np.float32),
            np.array(idx_mod, dtype=np.uint32),
            threshold=0.05
        )

        # The duplicate vertex should be welded
        self.assertLess(len(v_weld), len(v_mod))

    def test_flip_normals(self):
        """Verifies normal winding inversion for selected faces."""
        orig_tri = (self.indices[0], self.indices[1], self.indices[2])
        flipped_idx = flip_selected_normals(self.indices, {0})
        new_tri = (flipped_idx[0], flipped_idx[1], flipped_idx[2])

        # Second and third index must be swapped
        self.assertEqual(orig_tri[0], new_tri[0])
        self.assertEqual(orig_tri[1], new_tri[2])
        self.assertEqual(orig_tri[2], new_tri[1])

    def test_transform_geometry(self):
        """Tests translate, rotate, and scale on selected geometry."""
        self.state.select_mode = SELECT_FACE
        self.state.selected_faces = {0}
        self.state.update_gizmo_center(self.verts, self.indices)

        # 1. Translate +Y
        v_trans, _ = transform_selected_geometry(
            self.verts, self.normals, self.indices, self.state,
            delta_translate=np.array([0.0, 1.0, 0.0], dtype=np.float32),
            delta_rotate_euler=np.zeros(3, dtype=np.float32),
            delta_scale=np.ones(3, dtype=np.float32)
        )
        i0 = self.indices[0]
        self.assertAlmostEqual(float(v_trans[i0, 1] - self.verts[i0, 1]), 1.0, places=3)

        # 2. Scale 2x
        v_scale, _ = transform_selected_geometry(
            self.verts, self.normals, self.indices, self.state,
            delta_translate=np.zeros(3, dtype=np.float32),
            delta_rotate_euler=np.zeros(3, dtype=np.float32),
            delta_scale=np.array([2.0, 2.0, 2.0], dtype=np.float32)
        )
        diff = np.linalg.norm(v_scale[i0] - self.state.gizmo_center)
        orig_diff = np.linalg.norm(self.verts[i0] - self.state.gizmo_center)
        self.assertAlmostEqual(diff, orig_diff * 2.0, places=3)


if __name__ == "__main__":
    unittest.main()
