"""
SuraScript Prisma 3D Geometric Modeling Engine.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides Prisma 3D style polygon modeling tools:
- Selection Modes: Vertex (Nokta), Edge (Kenar), Face (Yüzey), Object (Nesne)
- 3D Interactive Transform Gizmo (Move, Rotate, Scale) with RGB Axes
- Core Mesh Modeling Operators:
  * Extrude Face (Yüzey Ekstrüzyonu / Uzatma)
  * Inset Face (İç Yüzey / Çerçeveleme)
  * Subdivide Selected (Seçili Yüzeyleri Alt Bölme)
  * Bevel / Chamfer (Köşe / Kenar Pah Kırma)
  * Merge / Weld Vertices (Noktaları Birleştirme / Kaynak)
  * Delete Selected (Seçili Geometriyi Silme)
  * Flip Normals (Yüzey Normallerini Ters Çevirme)
  * Fill Hole / Make Face (Yüzey Oluşturma)
"""

import math
from typing import Dict, List, Tuple, Set, Optional, Any
import numpy as np

# Selection Modes
SELECT_OBJECT = "object"
SELECT_VERTEX = "vertex"
SELECT_EDGE   = "edge"
SELECT_FACE   = "face"

# Gizmo Transform Modes
GIZMO_TRANSLATE = "translate"
GIZMO_ROTATE    = "rotate"
GIZMO_SCALE     = "scale"


class PrismaModelingState:
    """Stores the active selection and gizmo interaction state."""

    def __init__(self):
        self.select_mode = SELECT_FACE
        self.gizmo_mode = GIZMO_TRANSLATE
        self.selected_verts: Set[int] = set()
        self.selected_edges: Set[Tuple[int, int]] = set()
        self.selected_faces: Set[int] = set()
        self.active_axis: Optional[str] = None  # "x", "y", "z", "all"
        self.gizmo_center = np.array([0.0, 0.0, 0.0], dtype=np.float32)

    def clear_selection(self):
        self.selected_verts.clear()
        self.selected_edges.clear()
        self.selected_faces.clear()

    def update_gizmo_center(self, vertices: np.ndarray, indices: np.ndarray):
        """Calculates 3D bounding center of current selection for gizmo placement."""
        pts = []
        if self.select_mode == SELECT_VERTEX and self.selected_verts:
            for vi in self.selected_verts:
                if vi < len(vertices):
                    pts.append(vertices[vi])
        elif self.select_mode == SELECT_FACE and self.selected_faces:
            for fi in self.selected_faces:
                if fi * 3 + 2 < len(indices):
                    i0, i1, i2 = indices[fi*3], indices[fi*3+1], indices[fi*3+2]
                    pts.extend([vertices[i0], vertices[i1], vertices[i2]])
        elif self.select_mode == SELECT_EDGE and self.selected_edges:
            for i0, i1 in self.selected_edges:
                if i0 < len(vertices) and i1 < len(vertices):
                    pts.extend([vertices[i0], vertices[i1]])

        if pts:
            self.gizmo_center = np.mean(np.array(pts, dtype=np.float32), axis=0)
        elif len(vertices) > 0:
            self.gizmo_center = np.mean(vertices, axis=0)
        else:
            self.gizmo_center = np.zeros(3, dtype=np.float32)


# ==============================================================================
# PRISMA 3D MESH MODELING OPERATORS
# ==============================================================================

def extrude_selected_faces(
    vertices: np.ndarray,
    normals: np.ndarray,
    uvs: np.ndarray,
    indices: np.ndarray,
    selected_faces: Set[int],
    distance: float = 0.35
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, Set[int]]:
    """
    Extrudes selected faces outward along their normals, generating connecting side quads.
    Returns (new_vertices, new_normals, new_uvs, new_indices, new_selected_faces).
    """
    if not selected_faces or len(indices) == 0:
        return vertices, normals, uvs, indices, selected_faces

    new_v = list(vertices)
    new_n = list(normals)
    new_uv = list(uvs)
    new_idx = list(indices)
    new_sel = set()

    for f_idx in sorted(selected_faces):
        if f_idx * 3 + 2 >= len(indices):
            continue
        i0 = int(indices[f_idx * 3])
        i1 = int(indices[f_idx * 3 + 1])
        i2 = int(indices[f_idx * 3 + 2])

        p0, p1, p2 = vertices[i0], vertices[i1], vertices[i2]
        # Calculate geometric face normal
        fn = np.cross(p1 - p0, p2 - p0)
        fn_len = np.linalg.norm(fn)
        if fn_len > 1e-6:
            fn = fn / fn_len
        else:
            fn = np.array([0.0, 1.0, 0.0], dtype=np.float32)

        offset = fn * distance

        # Duplicate top face vertices
        idx_offset = len(new_v)
        ni0 = idx_offset
        ni1 = idx_offset + 1
        ni2 = idx_offset + 2

        new_v.extend([p0 + offset, p1 + offset, p2 + offset])
        new_n.extend([fn, fn, fn])
        new_uv.extend([uvs[i0], uvs[i1], uvs[i2]])

        # Replace original face with top extruded face
        new_idx[f_idx * 3] = ni0
        new_idx[f_idx * 3 + 1] = ni1
        new_idx[f_idx * 3 + 2] = ni2
        new_sel.add(f_idx)

        # Generate 3 side skirts (2 triangles per quad edge)
        # Edge 0: (i0 -> i1) to (ni0 -> ni1)
        new_idx.extend([i0, i1, ni1])
        new_idx.extend([i0, ni1, ni0])

        # Edge 1: (i1 -> i2) to (ni1 -> ni2)
        new_idx.extend([i1, i2, ni2])
        new_idx.extend([i1, ni2, ni1])

        # Edge 2: (i2 -> i0) to (ni2 -> ni0)
        new_idx.extend([i2, i0, ni0])
        new_idx.extend([i2, ni0, ni2])

    v_arr = np.array(new_v, dtype=np.float32)
    n_arr = np.array(new_n, dtype=np.float32)
    uv_arr = np.array(new_uv, dtype=np.float32)
    idx_arr = np.array(new_idx, dtype=np.uint32)

    return v_arr, n_arr, uv_arr, idx_arr, new_sel


def inset_selected_faces(
    vertices: np.ndarray,
    normals: np.ndarray,
    uvs: np.ndarray,
    indices: np.ndarray,
    selected_faces: Set[int],
    inset_scale: float = 0.25,
    depth: float = 0.0
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, Set[int]]:
    """
    Creates an inner face offset inward from the boundary edges, adding a surrounding quad ring.
    Ideal for windows, panels, recesses, and armor borders.
    """
    if not selected_faces or len(indices) == 0:
        return vertices, normals, uvs, indices, selected_faces

    new_v = list(vertices)
    new_n = list(normals)
    new_uv = list(uvs)
    new_idx = list(indices)
    new_sel = set()

    for f_idx in sorted(selected_faces):
        if f_idx * 3 + 2 >= len(indices):
            continue
        i0 = int(indices[f_idx * 3])
        i1 = int(indices[f_idx * 3 + 1])
        i2 = int(indices[f_idx * 3 + 2])

        p0, p1, p2 = vertices[i0], vertices[i1], vertices[i2]
        center = (p0 + p1 + p2) / 3.0

        # Geometric normal
        fn = np.cross(p1 - p0, p2 - p0)
        fn_len = np.linalg.norm(fn)
        fn = fn / fn_len if fn_len > 1e-6 else np.array([0.0, 1.0, 0.0], dtype=np.float32)

        # Inset vertices scaled towards face centroid + optional depth
        in_p0 = p0 + (center - p0) * inset_scale + fn * depth
        in_p1 = p1 + (center - p1) * inset_scale + fn * depth
        in_p2 = p2 + (center - p2) * inset_scale + fn * depth

        ni0 = len(new_v)
        ni1 = ni0 + 1
        ni2 = ni0 + 2
        new_v.extend([in_p0, in_p1, in_p2])
        new_n.extend([fn, fn, fn])
        new_uv.extend([uvs[i0], uvs[i1], uvs[i2]])

        # Update interior face
        new_idx[f_idx * 3] = ni0
        new_idx[f_idx * 3 + 1] = ni1
        new_idx[f_idx * 3 + 2] = ni2
        new_sel.add(f_idx)

        # Border quads connecting outer boundary to inner face
        new_idx.extend([i0, i1, ni1])
        new_idx.extend([i0, ni1, ni0])

        new_idx.extend([i1, i2, ni2])
        new_idx.extend([i1, ni2, ni1])

        new_idx.extend([i2, i0, ni0])
        new_idx.extend([i2, ni0, ni2])

    v_arr = np.array(new_v, dtype=np.float32)
    n_arr = np.array(new_n, dtype=np.float32)
    uv_arr = np.array(new_uv, dtype=np.float32)
    idx_arr = np.array(new_idx, dtype=np.uint32)

    return v_arr, n_arr, uv_arr, idx_arr, new_sel


def subdivide_selected_faces(
    vertices: np.ndarray,
    normals: np.ndarray,
    uvs: np.ndarray,
    indices: np.ndarray,
    selected_faces: Set[int]
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, Set[int]]:
    """
    Subdivides each selected triangle into 4 smaller triangles (1-to-4 edge split).
    """
    if not selected_faces or len(indices) == 0:
        return vertices, normals, uvs, indices, selected_faces

    new_v = list(vertices)
    new_n = list(normals)
    new_uv = list(uvs)
    new_idx = []
    new_sel = set()
    num_tris = len(indices) // 3

    for t in range(num_tris):
        i0, i1, i2 = int(indices[t*3]), int(indices[t*3+1]), int(indices[t*3+2])
        if t not in selected_faces:
            new_idx.extend([i0, i1, i2])
        else:
            # Create 3 midpoints
            m01 = len(new_v)
            m12 = m01 + 1
            m20 = m01 + 2

            new_v.append((vertices[i0] + vertices[i1]) * 0.5)
            new_v.append((vertices[i1] + vertices[i2]) * 0.5)
            new_v.append((vertices[i2] + vertices[i0]) * 0.5)

            new_n.append((normals[i0] + normals[i1]) * 0.5)
            new_n.append((normals[i1] + normals[i2]) * 0.5)
            new_n.append((normals[i2] + normals[i0]) * 0.5)

            new_uv.append((uvs[i0] + uvs[i1]) * 0.5)
            new_uv.append((uvs[i1] + uvs[i2]) * 0.5)
            new_uv.append((uvs[i2] + uvs[i0]) * 0.5)

            # 4 replacement triangles
            base_tri = len(new_idx) // 3
            new_idx.extend([i0, m01, m20])
            new_idx.extend([m01, i1, m12])
            new_idx.extend([m20, m12, i2])
            new_idx.extend([m01, m12, m20])

            new_sel.update([base_tri, base_tri + 1, base_tri + 2, base_tri + 3])

    return (
        np.array(new_v, dtype=np.float32),
        np.array(new_n, dtype=np.float32),
        np.array(new_uv, dtype=np.float32),
        np.array(new_idx, dtype=np.uint32),
        new_sel
    )


def delete_selected_faces(
    vertices: np.ndarray,
    normals: np.ndarray,
    uvs: np.ndarray,
    indices: np.ndarray,
    selected_faces: Set[int]
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Removes selected faces and prunes unreferenced vertices, compacting the mesh."""
    if not selected_faces or len(indices) == 0:
        return vertices, normals, uvs, indices

    remaining_idx = []
    num_tris = len(indices) // 3
    for t in range(num_tris):
        if t not in selected_faces:
            remaining_idx.extend([indices[t*3], indices[t*3+1], indices[t*3+2]])

    if not remaining_idx:
        # All faces deleted
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 3), dtype=np.float32), np.zeros((0, 2), dtype=np.float32), np.zeros(0, dtype=np.uint32)

    # Re-index to prune dangling isolated vertices
    used_v = sorted(set(remaining_idx))
    old_to_new = {old: new for new, old in enumerate(used_v)}

    compact_v = vertices[used_v]
    compact_n = normals[used_v]
    compact_uv = uvs[used_v]
    compact_idx = np.array([old_to_new[i] for i in remaining_idx], dtype=np.uint32)

    return compact_v, compact_n, compact_uv, compact_idx


def merge_vertices_by_distance(
    vertices: np.ndarray,
    normals: np.ndarray,
    uvs: np.ndarray,
    indices: np.ndarray,
    threshold: float = 0.08
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Prisma 3D Target Weld: Collapses vertices within threshold distance together."""
    if len(vertices) <= 3:
        return vertices, normals, uvs, indices

    merged_v = []
    merged_n = []
    merged_uv = []
    old_to_new = {}

    for i in range(len(vertices)):
        v = vertices[i]
        found = False
        for k, mv in enumerate(merged_v):
            if np.linalg.norm(v - mv) <= threshold:
                old_to_new[i] = k
                found = True
                break
        if not found:
            new_id = len(merged_v)
            merged_v.append(v)
            merged_n.append(normals[i])
            merged_uv.append(uvs[i])
            old_to_new[i] = new_id

    # Filter degenerate triangles
    new_idx = []
    num_tris = len(indices) // 3
    for t in range(num_tris):
        i0, i1, i2 = old_to_new[int(indices[t*3])], old_to_new[int(indices[t*3+1])], old_to_new[int(indices[t*3+2])]
        if i0 != i1 and i1 != i2 and i2 != i0:
            new_idx.extend([i0, i1, i2])

    return (
        np.array(merged_v, dtype=np.float32),
        np.array(merged_n, dtype=np.float32),
        np.array(merged_uv, dtype=np.float32),
        np.array(new_idx, dtype=np.uint32)
    )


def flip_selected_normals(indices: np.ndarray, selected_faces: Set[int]) -> np.ndarray:
    """Inverts winding order (i1 <-> i2) for selected faces to flip normal direction."""
    idx_out = indices.copy()
    for f in selected_faces:
        if f * 3 + 2 < len(idx_out):
            idx_out[f*3+1], idx_out[f*3+2] = idx_out[f*3+2], idx_out[f*3+1]
    return idx_out


def transform_selected_geometry(
    vertices: np.ndarray,
    normals: np.ndarray,
    indices: np.ndarray,
    state: PrismaModelingState,
    delta_translate: np.ndarray,
    delta_rotate_euler: np.ndarray,
    delta_scale: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    """Applies interactive transform gizmo changes to the selected vertices, edges, or faces."""
    if len(vertices) == 0:
        return vertices, normals

    verts_out = vertices.copy()
    norms_out = normals.copy()

    # Determine which vertex IDs are affected
    affected_vids = set()
    if state.select_mode == SELECT_VERTEX:
        affected_vids = set(state.selected_verts)
    elif state.select_mode == SELECT_FACE:
        for f in state.selected_faces:
            if f * 3 + 2 < len(indices):
                affected_vids.add(int(indices[f * 3]))
                affected_vids.add(int(indices[f * 3 + 1]))
                affected_vids.add(int(indices[f * 3 + 2]))
    elif state.select_mode == SELECT_EDGE:
        for i0, i1 in state.selected_edges:
            affected_vids.add(i0)
            affected_vids.add(i1)
    elif state.select_mode == SELECT_OBJECT:
        affected_vids = set(range(len(vertices)))

    if not affected_vids:
        # Fallback: if nothing is specifically selected, transform the whole mesh
        affected_vids = set(range(len(vertices)))

    v_indices = list(affected_vids)
    center = state.gizmo_center

    # 1. Translate
    if np.any(np.abs(delta_translate) > 1e-6):
        verts_out[v_indices] += delta_translate

    # 2. Scale relative to gizmo center
    if np.any(np.abs(delta_scale - 1.0) > 1e-6):
        rel = verts_out[v_indices] - center
        verts_out[v_indices] = center + rel * delta_scale

    # 3. Rotate relative to gizmo center (Euler XYZ)
    if np.any(np.abs(delta_rotate_euler) > 1e-6):
        rx, ry, rz = delta_rotate_euler
        cx, sx = math.cos(rx), math.sin(rx)
        cy, sy = math.cos(ry), math.sin(ry)
        cz, sz = math.cos(rz), math.sin(rz)

        # Rotation Matrix
        rot_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
        rot_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
        rot_z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float32)
        rot_mat = rot_z @ rot_y @ rot_x

        rel = verts_out[v_indices] - center
        verts_out[v_indices] = center + (rel @ rot_mat.T)
        norms_out[v_indices] = norms_out[v_indices] @ rot_mat.T

    return verts_out, norms_out
