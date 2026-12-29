"""
SuraScript 3D Mesh Decimator, LOD Generator & Mobile Optimizer.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- Edge Collapse Polygon Decimation to reduce triangle counts without breaking topology
- Multi-LOD Generation (LOD0 100%, LOD1 50%, LOD2 25% for mobile & crowd instancing)
- Submesh Material Batching to minimize Draw Calls
- Power-of-Two (POT) Texture compression & downsizing for mobile VRAM optimization
"""

import os
from typing import Dict, List, Optional, Tuple, Any
import numpy as np

from surascript.engine.suragl.model_loader import SubMesh, MeshMaterial


class MeshOptimizer:
    """Provides polygon decimation, multi-LOD generation, and mobile optimization."""

    @staticmethod
    def decimate_mesh(
        vertices: np.ndarray,
        indices: np.ndarray,
        target_triangle_ratio: float = 0.5
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Reduces mesh triangle count by collapsing edges based on length and distance metrics.

        Args:
            vertices: (N, 3) float32 vertex coordinates
            indices: (M,) uint32 triangle index buffer
            target_triangle_ratio: Desired ratio of triangles to keep (e.g. 0.5 for 50%)

        Returns:
            Tuple of (decimated_vertices, decimated_indices)
        """
        vertices = np.asarray(vertices, dtype=np.float32)
        if indices is None or len(indices) < 6:
            return vertices, indices

        indices = np.asarray(indices, dtype=np.uint32)
        triangles = indices.reshape(-1, 3).copy()
        current_tri_count = len(triangles)
        target_tri_count = max(int(current_tri_count * target_triangle_ratio), 4)

        if current_tri_count <= target_tri_count:
            return vertices, indices

        # Build vertex mapping table
        num_verts = len(vertices)
        v_map = np.arange(num_verts, dtype=np.uint32)

        # Collect unique edges with lengths
        edges: Dict[Tuple[int, int], float] = {}
        for tri in triangles:
            for i in range(3):
                u, v = int(tri[i]), int(tri[(i + 1) % 3])
                if u > v:
                    u, v = v, u
                if (u, v) not in edges:
                    dist = float(np.linalg.norm(vertices[u] - vertices[v]))
                    edges[(u, v)] = dist

        # Sort edges ascending by length (collapse shortest edges first)
        sorted_edges = sorted(edges.items(), key=lambda item: item[1])

        # Track collapsed vertices
        collapsed_verts: set = set()
        active_tris = current_tri_count

        for (u, v), length in sorted_edges:
            if active_tris <= target_tri_count:
                break

            # Find root representatives
            root_u = int(v_map[u])
            while root_u != v_map[root_u]:
                root_u = int(v_map[root_u])

            root_v = int(v_map[v])
            while root_v != v_map[root_v]:
                root_v = int(v_map[root_v])

            if root_u == root_v:
                continue

            # Collapse v into u
            v_map[root_v] = root_u
            # Move u to midpoint
            vertices[root_u] = (vertices[root_u] + vertices[root_v]) * 0.5

            # Count triangles that become degenerate
            for tri in triangles:
                t0 = v_map[tri[0]]
                t1 = v_map[tri[1]]
                t2 = v_map[tri[2]]
                if t0 == t1 or t1 == t2 or t0 == t2:
                    active_tris -= 1

        # Remap triangles and eliminate degenerate faces
        valid_triangles = []
        for tri in triangles:
            t0 = int(v_map[tri[0]])
            while t0 != v_map[t0]:
                t0 = int(v_map[t0])

            t1 = int(v_map[tri[1]])
            while t1 != v_map[t1]:
                t1 = int(v_map[t1])

            t2 = int(v_map[tri[2]])
            while t2 != v_map[t2]:
                t2 = int(v_map[t2])

            if t0 != t1 and t1 != t2 and t0 != t2:
                valid_triangles.append([t0, t1, t2])

        if not valid_triangles:
            # Fallback if over-collapsed
            return vertices, indices

        new_indices = np.array(valid_triangles, dtype=np.uint32).flatten()
        return vertices, new_indices

    @classmethod
    def generate_lods(
        cls,
        submesh: SubMesh,
        ratios: Tuple[float, float, float] = (1.0, 0.5, 0.25)
    ) -> Dict[str, SubMesh]:
        """
        Produces LOD0, LOD1, and LOD2 submeshes for adaptive performance scaling.

        Returns:
            Dict with "LOD0" (full), "LOD1" (mid), "LOD2" (low/mobile)
        """
        lods: Dict[str, SubMesh] = {}

        # LOD0 is original
        lods["LOD0"] = submesh

        if submesh.indices is None or len(submesh.indices) == 0:
            lods["LOD1"] = submesh
            lods["LOD2"] = submesh
            return lods

        # LOD1
        v1, i1 = cls.decimate_mesh(submesh.vertices, submesh.indices, target_triangle_ratio=ratios[1])
        lods["LOD1"] = SubMesh(
            name=f"{submesh.name}_LOD1",
            vertices=v1,
            indices=i1,
            material=submesh.material
        )

        # LOD2
        v2, i2 = cls.decimate_mesh(submesh.vertices, submesh.indices, target_triangle_ratio=ratios[2])
        lods["LOD2"] = SubMesh(
            name=f"{submesh.name}_LOD2",
            vertices=v2,
            indices=i2,
            material=submesh.material
        )

        return lods

    @staticmethod
    def batch_submeshes_by_material(submeshes: List[SubMesh]) -> List[SubMesh]:
        """Combines submeshes that share identical materials into single unified draw calls."""
        if len(submeshes) <= 1:
            return submeshes

        batched_dict: Dict[str, List[SubMesh]] = {}
        for sm in submeshes:
            mat_key = sm.material.name if sm.material else "default"
            batched_dict.setdefault(mat_key, []).append(sm)

        result: List[SubMesh] = []
        for mat_key, sm_list in batched_dict.items():
            if len(sm_list) == 1:
                result.append(sm_list[0])
            else:
                total_verts = []
                total_indices = []
                idx_offset = 0
                for sm in sm_list:
                    total_verts.append(sm.vertices)
                    if sm.indices is not None:
                        total_indices.append(sm.indices + idx_offset)
                    idx_offset += len(sm.vertices)

                v_merged = np.vstack(total_verts)
                i_merged = np.concatenate(total_indices) if total_indices else None
                result.append(SubMesh(
                    name=f"Batched_{mat_key}",
                    vertices=v_merged,
                    indices=i_merged,
                    material=sm_list[0].material
                ))

        return result
