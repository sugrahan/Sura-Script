"""
SuraScript 2D Engine 2.0 — World Builder 2D (Sura World Core)
Lead Architect & Creator: Supra | © 2026 Sura Project

Delivers advanced 2D world-building and map generation:
  • Multi-Layer Chunk-Based Tilemap with dynamic streaming
  • Terrain Autotiling with 47-Blob & 16-Tile Bitmask Rules
  • Procedural Map Generators: Cellular Automata Caves & BSP Dungeons
  • Orthogonal, Isometric, and Hexagonal Grid projections
  • 2D Navigation: A* Grid Pathfinding & Vector Flowfields
  • Scene Transition Manager (Fade, Wipe, Slide, Dissolve)
"""

import math
import random
import heapq
from typing import Dict, List, Tuple, Optional, Any, Set
import pygame


# -----------------------------------------------------------------------------
# Autotiling & Rule Tiles (47-Blob & 16-Tile)
# -----------------------------------------------------------------------------
class BitmaskAutotiler:
    """Calculates 8-neighbor bitmask for automatic terrain connection."""

    # Neighbor bit positions:
    # 1   2   4    (NW, N, NE)
    # 8       16   (W,     E)
    # 32  64  128  (SW, S, SE)
    NW = 1
    N  = 2
    NE = 4
    W  = 8
    E  = 16
    SW = 32
    S  = 64
    SE = 128

    @classmethod
    def get_4_neighbor_mask(cls, grid: Dict[Tuple[int, int], Any], x: int, y: int, match_val: Any) -> int:
        """Returns 4-neighbor (North, South, East, West) mask (0..15)."""
        mask = 0
        if grid.get((x, y - 1)) == match_val: mask |= 1  # North
        if grid.get((x + 1, y)) == match_val: mask |= 2  # East
        if grid.get((x, y + 1)) == match_val: mask |= 4  # South
        if grid.get((x - 1, y)) == match_val: mask |= 8  # West
        return mask

    @classmethod
    def get_8_neighbor_blob47(cls, grid: Dict[Tuple[int, int], Any], x: int, y: int, match_val: Any) -> int:
        """Calculates 8-neighbor blob bitmask with corner validation."""
        n  = grid.get((x, y - 1)) == match_val
        s  = grid.get((x, y + 1)) == match_val
        w  = grid.get((x - 1, y)) == match_val
        e  = grid.get((x + 1, y)) == match_val

        nw = grid.get((x - 1, y - 1)) == match_val if (n and w) else False
        ne = grid.get((x + 1, y - 1)) == match_val if (n and e) else False
        sw = grid.get((x - 1, y + 1)) == match_val if (s and w) else False
        se = grid.get((x + 1, y + 1)) == match_val if (s and e) else False

        mask = 0
        if nw: mask |= cls.NW
        if n:  mask |= cls.N
        if ne: mask |= cls.NE
        if w:  mask |= cls.W
        if e:  mask |= cls.E
        if sw: mask |= cls.SW
        if s:  mask |= cls.S
        if se: mask |= cls.SE
        return mask


# -----------------------------------------------------------------------------
# Chunk-Based World Loading & Streaming
# -----------------------------------------------------------------------------
class TileChunk2D:
    def __init__(self, chunk_x: int, chunk_y: int, chunk_size: int = 16, tile_size: int = 32):
        self.chunk_x = chunk_x
        self.chunk_y = chunk_y
        self.chunk_size = chunk_size
        self.tile_size = tile_size
        self.tiles: Dict[Tuple[int, int], int] = {}
        self.is_dirty = True
        self._cached_surface: Optional[pygame.Surface] = None

    def set_tile(self, local_x: int, local_y: int, tile_id: int) -> None:
        self.tiles[(local_x, local_y)] = tile_id
        self.is_dirty = True

    def get_tile(self, local_x: int, local_y: int) -> int:
        return self.tiles.get((local_x, local_y), 0)

    def render(self, tile_surfaces: Dict[int, pygame.Surface]) -> pygame.Surface:
        px_size = self.chunk_size * self.tile_size
        if not self.is_dirty and self._cached_surface is not None:
            return self._cached_surface

        self._cached_surface = pygame.Surface((px_size, px_size), pygame.SRCALPHA)
        for (lx, ly), tid in self.tiles.items():
            if tid in tile_surfaces:
                self._cached_surface.blit(tile_surfaces[tid], (lx * self.tile_size, ly * self.tile_size))

        self.is_dirty = False
        return self._cached_surface


class ChunkManager2D:
    """Streams tile chunks based on camera view distance to bound memory usage."""

    def __init__(self, chunk_size: int = 16, tile_size: int = 32, view_radius_chunks: int = 2):
        self.chunk_size = chunk_size
        self.tile_size = tile_size
        self.view_radius = view_radius_chunks
        self.chunks: Dict[Tuple[int, int], TileChunk2D] = {}
        self.tile_surfaces: Dict[int, pygame.Surface] = {}

    def get_chunk_coords(self, world_x: int, world_y: int) -> Tuple[int, int, int, int]:
        cx = world_x // self.chunk_size
        cy = world_y // self.chunk_size
        lx = world_x % self.chunk_size
        ly = world_y % self.chunk_size
        return cx, cy, lx, ly

    def set_tile(self, world_x: int, world_y: int, tile_id: int) -> None:
        cx, cy, lx, ly = self.get_chunk_coords(world_x, world_y)
        if (cx, cy) not in self.chunks:
            self.chunks[(cx, cy)] = TileChunk2D(cx, cy, self.chunk_size, self.tile_size)
        self.chunks[(cx, cy)].set_tile(lx, ly, tile_id)

    def get_tile(self, world_x: int, world_y: int) -> int:
        cx, cy, lx, ly = self.get_chunk_coords(world_x, world_y)
        if (cx, cy) in self.chunks:
            return self.chunks[(cx, cy)].get_tile(lx, ly)
        return 0

    def render(self, target: pygame.Surface, cam_x: float, cam_y: float) -> int:
        """Renders only visible chunks intersecting camera view frustum."""
        chunk_px = self.chunk_size * self.tile_size
        center_cx = int(cam_x) // chunk_px
        center_cy = int(cam_y) // chunk_px

        rendered_count = 0
        for dx in range(-self.view_radius, self.view_radius + 1):
            for dy in range(-self.view_radius, self.view_radius + 1):
                c_key = (center_cx + dx, center_cy + dy)
                if c_key in self.chunks:
                    chunk = self.chunks[c_key]
                    surf = chunk.render(self.tile_surfaces)
                    world_px = chunk.chunk_x * chunk_px - int(cam_x)
                    world_py = chunk.chunk_y * chunk_px - int(cam_y)
                    target.blit(surf, (world_px, world_py))
                    rendered_count += 1
        return rendered_count


# -----------------------------------------------------------------------------
# Procedural Map Generators
# -----------------------------------------------------------------------------
class CellularAutomataCave:
    """Generates natural organic caves via 4-5 Rule Cellular Automata."""

    @staticmethod
    def generate(width: int, height: int, fill_prob: float = 0.45, steps: int = 4, seed: Optional[int] = None) -> List[List[int]]:
        if seed is not None:
            random.seed(seed)

        # 1. Initialize random grid (1 = Wall, 0 = Floor)
        grid = [[1 if random.random() < fill_prob or x == 0 or x == width - 1 or y == 0 or y == height - 1 else 0
                 for x in range(width)] for y in range(height)]

        # 2. Simulation steps
        for _ in range(steps):
            new_grid = [[1 for _ in range(width)] for _ in range(height)]
            for y in range(1, height - 1):
                for x in range(1, width - 1):
                    # Count 8-neighbor walls
                    walls = sum(grid[ny][nx] for ny in range(y - 1, y + 2) for nx in range(x - 1, x + 2))
                    # 4-5 Rule
                    new_grid[y][x] = 1 if walls >= 5 else 0
            grid = new_grid

        return grid


class BSPDungeonGenerator:
    """Binary Space Partitioning room & corridor dungeon layout."""

    class Room:
        def __init__(self, x: int, y: int, w: int, h: int):
            self.x = x
            self.y = y
            self.w = w
            self.h = h
            self.cx = x + w // 2
            self.cy = y + h // 2

    @classmethod
    def generate(cls, width: int, height: int, min_room_size: int = 6, max_leaf_size: int = 20) -> List[List[int]]:
        grid = [[1 for _ in range(width)] for _ in range(height)]
        rooms: List[cls.Room] = []

        def split(x, y, w, h):
            if w <= max_leaf_size and h <= max_leaf_size:
                rw = random.randint(min_room_size, max(min_room_size, w - 2))
                rh = random.randint(min_room_size, max(min_room_size, h - 2))
                rx = x + random.randint(1, max(1, w - rw - 1))
                ry = y + random.randint(1, max(1, h - rh - 1))
                rooms.append(cls.Room(rx, ry, rw, rh))
                return

            split_horiz = random.random() > 0.5 if w == h else (h > w)
            if split_horiz:
                split_at = random.randint(min_room_size, max(min_room_size, h - min_room_size))
                split(x, y, w, split_at)
                split(x, y + split_at, w, h - split_at)
            else:
                split_at = random.randint(min_room_size, max(min_room_size, w - min_room_size))
                split(x, y, split_at, h)
                split(x + split_at, y, w - split_at, h)

        split(1, 1, width - 2, height - 2)

        # Carve rooms
        for r in rooms:
            for py in range(r.y, r.y + r.h):
                for px in range(r.x, r.x + r.w):
                    if 0 < px < width - 1 and 0 < py < height - 1:
                        grid[py][px] = 0

        # Carve corridors between sequential rooms
        for i in range(len(rooms) - 1):
            r1 = rooms[i]
            r2 = rooms[i + 1]
            for cx in range(min(r1.cx, r2.cx), max(r1.cx, r2.cx) + 1):
                grid[r1.cy][cx] = 0
            for cy in range(min(r1.cy, r2.cy), max(r1.cy, r2.cy) + 1):
                grid[cy][r2.cx] = 0

        return grid


# -----------------------------------------------------------------------------
# 2D Navigation: A* Grid Pathfinding & Flowfields
# -----------------------------------------------------------------------------
class Pathfinding2D:
    """A* algorithm for 2D grids with 8-directional movement and diagonal corner checks."""

    @staticmethod
    def find_path(grid: Dict[Tuple[int, int], bool], start: Tuple[int, int], goal: Tuple[int, int],
                  max_iterations: int = 5000) -> List[Tuple[int, int]]:
        """grid: (x, y) -> is_solid bool."""
        if grid.get(goal, False) or start == goal:
            return []

        def heuristic(a: Tuple[int, int], b: Tuple[int, int]) -> float:
            dx = abs(a[0] - b[0])
            dy = abs(a[1] - b[1])
            # Octile distance
            return 1.414 * min(dx, dy) + abs(dx - dy)

        open_set: List[Tuple[float, Tuple[int, int]]] = []
        heapq.heappush(open_set, (0.0, start))
        came_from: Dict[Tuple[int, int], Tuple[int, int]] = {}
        g_score: Dict[Tuple[int, int], float] = {start: 0.0}

        iterations = 0
        dirs = [
            (0, 1, 1.0), (1, 0, 1.0), (0, -1, 1.0), (-1, 0, 1.0),
            (1, 1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (-1, -1, 1.414)
        ]

        while open_set and iterations < max_iterations:
            iterations += 1
            _, current = heapq.heappop(open_set)

            if current == goal:
                # Reconstruct path
                path = [current]
                while current in came_from:
                    current = came_from[current]
                    path.append(current)
                path.reverse()
                return path

            cx, cy = current
            for dx, dy, cost in dirs:
                neighbor = (cx + dx, cy + dy)
                if grid.get(neighbor, False):
                    continue

                # Prevent cutting solid corners diagonally
                if dx != 0 and dy != 0:
                    if grid.get((cx + dx, cy), False) or grid.get((cx, cy + dy), False):
                        continue

                tentative_g = g_score[current] + cost
                if tentative_g < g_score.get(neighbor, float("inf")):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score = tentative_g + heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_score, neighbor))

        return []  # No path found


class Flowfield2D:
    """Calculates vector flow directions toward target cell for massive crowd pathfinding."""

    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.integration_field: Dict[Tuple[int, int], int] = {}
        self.vectors: Dict[Tuple[int, int], Tuple[float, float]] = {}

    def calculate(self, solid_cells: Set[Tuple[int, int]], goal: Tuple[int, int]) -> None:
        self.integration_field.clear()
        self.vectors.clear()

        # 1. Breadth-First Integration Field
        queue = [goal]
        self.integration_field[goal] = 0

        dirs4 = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        while queue:
            curr = queue.pop(0)
            cur_dist = self.integration_field[curr]

            for dx, dy in dirs4:
                nx, ny = curr[0] + dx, curr[1] + dy
                neighbor = (nx, ny)
                if 0 <= nx < self.width and 0 <= ny < self.height and neighbor not in solid_cells:
                    if neighbor not in self.integration_field:
                        self.integration_field[neighbor] = cur_dist + 1
                        queue.append(neighbor)

        # 2. Vector gradient derivation
        for y in range(self.height):
            for x in range(self.width):
                pos = (x, y)
                if pos in solid_cells or pos not in self.integration_field:
                    continue

                best_dir = (0.0, 0.0)
                lowest = self.integration_field[pos]

                for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)]:
                    npos = (x + dx, y + dy)
                    if npos in self.integration_field and self.integration_field[npos] < lowest:
                        lowest = self.integration_field[npos]
                        length = math.hypot(dx, dy)
                        best_dir = (dx / length, dy / length)

                self.vectors[pos] = best_dir


# -----------------------------------------------------------------------------
# Scene Transition Manager
# -----------------------------------------------------------------------------
class SceneTransitionManager:
    """Handles visual scene transitions: Fade, Wipe, Slide, and Dissolve."""

    FADE = "fade"
    WIPE = "wipe"
    SLIDE = "slide"

    def __init__(self):
        self.mode = self.FADE
        self.duration = 0.5
        self.progress = 1.0  # 1.0 = completed/idle
        self.is_active = False

    def start(self, mode: str = FADE, duration: float = 0.5) -> None:
        self.mode = mode
        self.duration = max(0.05, duration)
        self.progress = 0.0
        self.is_active = True

    def update(self, dt: float) -> bool:
        if not self.is_active:
            return False
        self.progress += dt / self.duration
        if self.progress >= 1.0:
            self.progress = 1.0
            self.is_active = False
            return True
        return False

    def render(self, target: pygame.Surface) -> None:
        if not self.is_active:
            return

        w, h = target.get_size()
        alpha = int(clamp(1.0 - abs(self.progress - 0.5) * 2.0, 0.0, 1.0) * 255)

        if self.mode == self.FADE:
            overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, alpha))
            target.blit(overlay, (0, 0))
        elif self.mode == self.WIPE:
            wipe_w = int(w * self.progress)
            pygame.draw.rect(target, (0, 0, 0), (0, 0, wipe_w, h))
