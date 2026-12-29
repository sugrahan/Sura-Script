"""
SuraScript 2D Graphic Engine (Engine2D) — Professional GPU/Pygame Hardware-Accelerated Viewport.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides a complete, modern 2D gaming pipeline:
  • Resizable, VSync-enabled 60/120 FPS hardware window with letterbox virtual canvas
  • Smooth 2D Camera with lerp follow, zoom, rotation, trauma-based screen shake, and frustum culling
  • High-performance Sprite & Spritesheet animation system with rotation, scale, tint, and alpha blending
  • Multi-layer Tilemaps with parallax scrolling, solid tile collisions, and ASCII-to-tilemap generator
  • Advanced 2D Particle System with presets (fire, smoke, explosion, sparks, blood, magic, rain, snow)
  • Primitive Vector Drawing (anti-aliased lines, circles, rounded rects, gradients, font rendering)
  • Dynamic 2D Lighting & Shadows (ambient darkness overlay, radial point lights, flicker effects)
  • 2D AABB / Circle Physics & Collision query engine
  • Clean headless fallback for headless/CI/server testing without an attached display
"""

import os
import sys
import math
import random
import time
from typing import Dict, List, Tuple, Optional, Set, Any, Union

import pygame


# -----------------------------------------------------------------------------
# Color Utility & Palette
# -----------------------------------------------------------------------------
class Color2D:
    """Color conversion and 2D palette lookup."""

    PALETTE: Dict[str, Tuple[int, int, int, int]] = {
        "black": (0, 0, 0, 255),
        "white": (255, 255, 255, 255),
        "red": (220, 50, 50, 255),
        "bright_red": (255, 75, 75, 255),
        "crimson": (180, 20, 40, 255),
        "green": (50, 200, 75, 255),
        "bright_green": (80, 255, 110, 255),
        "forest_green": (34, 139, 34, 255),
        "lime": (180, 255, 30, 255),
        "blue": (50, 120, 230, 255),
        "bright_blue": (80, 160, 255, 255),
        "navy": (20, 30, 80, 255),
        "yellow": (240, 210, 40, 255),
        "bright_yellow": (255, 235, 60, 255),
        "gold": (255, 215, 0, 255),
        "orange": (255, 140, 20, 255),
        "magenta": (220, 60, 200, 255),
        "bright_magenta": (255, 100, 240, 255),
        "purple": (150, 50, 200, 255),
        "cyan": (40, 210, 230, 255),
        "bright_cyan": (80, 240, 255, 255),
        "gray": (128, 128, 128, 255),
        "dark_gray": (60, 64, 75, 255),
        "light_gray": (190, 195, 205, 255),
        "brown": (139, 69, 19, 255),
        "pink": (255, 105, 180, 255),
        "neon_cyan": (0, 240, 255, 255),
        "neon_purple": (180, 0, 255, 255),
        "neon_green": (57, 255, 20, 255),
        "dark_slate": (16, 20, 30, 255),
        "transparent": (0, 0, 0, 0),
    }

    @classmethod
    def parse(cls, val: Any) -> Tuple[int, int, int, int]:
        """Parses hex (#RRGGBB or #RRGGBBAA), name string, or RGB/RGBA tuple into RGBA."""
        if isinstance(val, (tuple, list)):
            if len(val) == 3:
                return (int(val[0]), int(val[1]), int(val[2]), 255)
            elif len(val) >= 4:
                return (int(val[0]), int(val[1]), int(val[2]), int(val[3]))
        if isinstance(val, str):
            val_clean = val.strip().lower()
            if val_clean.startswith("#"):
                hex_str = val_clean[1:]
                if len(hex_str) == 6:
                    r = int(hex_str[0:2], 16)
                    g = int(hex_str[2:4], 16)
                    b = int(hex_str[4:6], 16)
                    return (r, g, b, 255)
                elif len(hex_str) == 8:
                    r = int(hex_str[0:2], 16)
                    g = int(hex_str[2:4], 16)
                    b = int(hex_str[4:6], 16)
                    a = int(hex_str[6:8], 16)
                    return (r, g, b, a)
            if val_clean in cls.PALETTE:
                return cls.PALETTE[val_clean]
        # Default fallback: White
        return (255, 255, 255, 255)


# -----------------------------------------------------------------------------
# 2D Camera System
# -----------------------------------------------------------------------------
class Camera2D:
    """
    Smooth 2D Camera with lerp follow, zoom, rotation, trauma-based screen shake,
    frustum culling bounds, and world <-> screen coordinate projections.
    """

    def __init__(self, viewport_width: int = 1280, viewport_height: int = 720):
        self.viewport_width = viewport_width
        self.viewport_height = viewport_height

        self.x: float = float(viewport_width // 2)
        self.y: float = float(viewport_height // 2)
        self.target_x: float = self.x
        self.target_y: float = self.y
        self.lerp_speed: float = 0.1

        self.zoom: float = 1.0
        self.target_zoom: float = 1.0
        self.zoom_lerp: float = 0.1

        self.rotation: float = 0.0
        self.target_rotation: float = 0.0

        # Screen shake
        self.shake_trauma: float = 0.0
        self.shake_decay: float = 0.92
        self.shake_offset_x: float = 0.0
        self.shake_offset_y: float = 0.0

        # Optional world limits: (min_x, min_y, max_x, max_y)
        self.bounds: Optional[Tuple[float, float, float, float]] = None

    def set_position(self, x: float, y: float):
        """Immediately snaps camera to coordinates."""
        self.x = float(x)
        self.y = float(y)
        self.target_x = float(x)
        self.target_y = float(y)
        self._clamp_bounds()

    def follow(self, target_x: float, target_y: float, lerp: Optional[float] = None):
        """Sets target position for smooth camera tracking."""
        self.target_x = float(target_x)
        self.target_y = float(target_y)
        if lerp is not None:
            self.lerp_speed = max(0.01, min(1.0, float(lerp)))

    def set_zoom(self, zoom: float, immediate: bool = False):
        """Sets camera zoom factor (1.0 = 100%, 2.0 = 200%, etc.)."""
        z = max(0.1, min(10.0, float(zoom)))
        self.target_zoom = z
        if immediate:
            self.zoom = z

    def shake(self, intensity: float = 10.0, duration_seconds: float = 0.3):
        """Triggers trauma-based screen shake."""
        self.shake_trauma = max(self.shake_trauma, float(intensity))

    def set_bounds(self, min_x: float, min_y: float, max_x: float, max_y: float):
        """Restricts camera movement inside bounding rectangle."""
        self.bounds = (float(min_x), float(min_y), float(max_x), float(max_y))
        self._clamp_bounds()

    def clear_bounds(self):
        self.bounds = None

    def _clamp_bounds(self):
        if self.bounds:
            min_x, min_y, max_x, max_y = self.bounds
            half_w = (self.viewport_width / 2.0) / self.zoom
            half_h = (self.viewport_height / 2.0) / self.zoom
            if max_x - min_x >= half_w * 2:
                self.x = max(min_x + half_w, min(max_x - half_w, self.x))
            if max_y - min_y >= half_h * 2:
                self.y = max(min_y + half_h, min(max_y - half_h, self.y))

    def update(self, dt: float = 0.016):
        """Advances camera position, zoom, and decay shake."""
        # Lerp position
        self.x += (self.target_x - self.x) * min(1.0, self.lerp_speed * (dt * 60.0))
        self.y += (self.target_y - self.y) * min(1.0, self.lerp_speed * (dt * 60.0))
        self._clamp_bounds()

        # Lerp zoom
        self.zoom += (self.target_zoom - self.zoom) * min(1.0, self.zoom_lerp * (dt * 60.0))

        # Trauma shake decay
        if self.shake_trauma > 0.01:
            shake_amt = self.shake_trauma ** 2
            angle = random.uniform(0, math.tau)
            self.shake_offset_x = math.cos(angle) * shake_amt
            self.shake_offset_y = math.sin(angle) * shake_amt
            self.shake_trauma *= (self.shake_decay ** (dt * 60.0))
        else:
            self.shake_trauma = 0.0
            self.shake_offset_x = 0.0
            self.shake_offset_y = 0.0

    def world_to_screen(self, wx: float, wy: float) -> Tuple[float, float]:
        """Converts world coordinate to screen pixel position."""
        eff_cam_x = self.x + self.shake_offset_x
        eff_cam_y = self.y + self.shake_offset_y

        rel_x = (wx - eff_cam_x) * self.zoom
        rel_y = (wy - eff_cam_y) * self.zoom

        sx = (self.viewport_width / 2.0) + rel_x
        sy = (self.viewport_height / 2.0) + rel_y
        return (sx, sy)

    def screen_to_world(self, sx: float, sy: float) -> Tuple[float, float]:
        """Converts screen pixel coordinate to world coordinate."""
        eff_cam_x = self.x + self.shake_offset_x
        eff_cam_y = self.y + self.shake_offset_y

        rel_x = (sx - (self.viewport_width / 2.0)) / self.zoom
        rel_y = (sy - (self.viewport_height / 2.0)) / self.zoom

        wx = eff_cam_x + rel_x
        wy = eff_cam_y + rel_y
        return (wx, wy)

    def get_visible_world_rect(self) -> Tuple[float, float, float, float]:
        """Returns (min_x, min_y, max_x, max_y) bounding box of visible world frustum."""
        eff_cam_x = self.x + self.shake_offset_x
        eff_cam_y = self.y + self.shake_offset_y
        half_w = (self.viewport_width / 2.0) / self.zoom
        half_h = (self.viewport_height / 2.0) / self.zoom
        return (eff_cam_x - half_w, eff_cam_y - half_h, eff_cam_x + half_w, eff_cam_y + half_h)


# -----------------------------------------------------------------------------
# Sprite & Spritesheet System
# -----------------------------------------------------------------------------
class Sprite2D:
    """
    2D Hardware Graphic Sprite.
    Supports scaling, rotation, anchor alignment, color tinting, and alpha blending.
    """

    def __init__(self, surface: pygame.Surface, name: str = ""):
        self.surface: pygame.Surface = surface.convert_alpha() if pygame.display.get_init() and pygame.display.get_surface() else surface
        self.name: str = name
        self.width: int = self.surface.get_width()
        self.height: int = self.surface.get_height()
        self.anchor: str = "center"  # 'center', 'topleft', 'bottomcenter'

    @classmethod
    def create_colored(cls, width: int, height: int, color: Any, name: str = "") -> 'Sprite2D':
        """Creates a solid colored rectangular sprite."""
        rgba = Color2D.parse(color)
        surf = pygame.Surface((max(1, width), max(1, height)), pygame.SRCALPHA)
        surf.fill(rgba)
        return cls(surf, name=name)

    @classmethod
    def from_file(cls, path: str, name: str = "") -> Optional['Sprite2D']:
        """Loads a sprite image from disk."""
        if not os.path.exists(path):
            return None
        try:
            surf = pygame.image.load(path)
            return cls(surf, name=name or os.path.basename(path))
        except Exception:
            return None

    def clone(self) -> 'Sprite2D':
        return Sprite2D(self.surface.copy(), name=self.name)

    def draw(
        self,
        target_surface: pygame.Surface,
        x: float,
        y: float,
        scale_x: float = 1.0,
        scale_y: float = 1.0,
        rotation: float = 0.0,
        alpha: float = 1.0,
        tint: Optional[Any] = None,
        flip_x: bool = False,
        flip_y: bool = False,
        camera: Optional[Camera2D] = None
    ):
        """Renders sprite to target surface with transforms and camera projection."""
        render_x = x
        render_y = y
        eff_scale_x = scale_x
        eff_scale_y = scale_y

        if camera is not None:
            # Frustum culling check
            min_wx, min_wy, max_wx, max_wy = camera.get_visible_world_rect()
            margin = max(self.width, self.height) * max(abs(scale_x), abs(scale_y))
            if (x < min_wx - margin or x > max_wx + margin or
                y < min_wy - margin or y > max_wy + margin):
                return  # Culled off-screen

            render_x, render_y = camera.world_to_screen(x, y)
            eff_scale_x *= camera.zoom
            eff_scale_y *= camera.zoom

        # Base surface preparation
        surf = self.surface

        # Flipping
        if flip_x or flip_y:
            surf = pygame.transform.flip(surf, flip_x, flip_y)

        # Scaling
        if eff_scale_x != 1.0 or eff_scale_y != 1.0:
            target_w = max(1, int(abs(self.width * eff_scale_x)))
            target_h = max(1, int(abs(self.height * eff_scale_y)))
            surf = pygame.transform.scale(surf, (target_w, target_h))

        # Rotation
        if rotation != 0.0:
            surf = pygame.transform.rotate(surf, -rotation)

        # Alpha & Tint
        if alpha < 0.999 or tint is not None:
            surf = surf.copy()
            if tint is not None:
                tint_rgba = Color2D.parse(tint)
                tint_surf = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
                tint_surf.fill(tint_rgba)
                surf.blit(tint_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            if alpha < 0.999:
                surf.set_alpha(int(max(0.0, min(1.0, alpha)) * 255))

        # Anchor positioning
        w, h = surf.get_size()
        if self.anchor == "center":
            dest = (render_x - w / 2.0, render_y - h / 2.0)
        elif self.anchor == "bottomcenter":
            dest = (render_x - w / 2.0, render_y - h)
        elif self.anchor == "topcenter":
            dest = (render_x - w / 2.0, render_y)
        else:  # 'topleft'
            dest = (render_x, render_y)

        target_surface.blit(surf, dest)


class SpriteSheet2D:
    """Slices a spritesheet image into individual Sprite2D frames."""

    def __init__(self, surface: pygame.Surface, frame_width: int, frame_height: int, spacing: int = 0, margin: int = 0):
        self.surface = surface
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.spacing = spacing
        self.margin = margin
        self.frames: List[Sprite2D] = []
        self._slice()

    def _slice(self):
        w, h = self.surface.get_size()
        y = self.margin
        while y + self.frame_height <= h:
            x = self.margin
            while x + self.frame_width <= w:
                frame_surf = pygame.Surface((self.frame_width, self.frame_height), pygame.SRCALPHA)
                frame_surf.blit(self.surface, (0, 0), pygame.Rect(x, y, self.frame_width, self.frame_height))
                self.frames.append(Sprite2D(frame_surf))
                x += self.frame_width + self.spacing
            y += self.frame_height + self.spacing

    @classmethod
    def from_file(cls, path: str, frame_width: int, frame_height: int, spacing: int = 0, margin: int = 0) -> Optional['SpriteSheet2D']:
        if not os.path.exists(path):
            return None
        try:
            surf = pygame.image.load(path)
            return cls(surf, frame_width, frame_height, spacing, margin)
        except Exception:
            return None

    def get_frame(self, index: int) -> Optional[Sprite2D]:
        if not self.frames:
            return None
        return self.frames[index % len(self.frames)]


class Animation2D:
    """Frame sequence animation with frame duration, loop, and ping-pong modes."""

    def __init__(self, name: str, frames: List[Sprite2D], fps: float = 10.0, loop: bool = True, ping_pong: bool = False):
        self.name = name
        self.frames = frames
        self.fps = max(0.1, fps)
        self.loop = loop
        self.ping_pong = ping_pong

        self.current_index: int = 0
        self.timer: float = 0.0
        self.direction: int = 1
        self.is_finished: bool = False

    def reset(self):
        self.current_index = 0
        self.timer = 0.0
        self.direction = 1
        self.is_finished = False

    def update(self, dt: float) -> Sprite2D:
        if not self.frames:
            return None
        if self.is_finished:
            return self.frames[self.current_index]

        frame_dur = 1.0 / self.fps
        self.timer += dt
        while self.timer >= frame_dur:
            self.timer -= frame_dur
            if self.ping_pong:
                next_idx = self.current_index + self.direction
                if next_idx >= len(self.frames):
                    self.direction = -1
                    self.current_index = len(self.frames) - 2 if len(self.frames) > 1 else 0
                elif next_idx < 0:
                    self.direction = 1
                    self.current_index = 1 if len(self.frames) > 1 else 0
                    if not self.loop:
                        self.is_finished = True
                        break
                else:
                    self.current_index = next_idx
            else:
                next_idx = self.current_index + 1
                if next_idx >= len(self.frames):
                    if self.loop:
                        self.current_index = 0
                    else:
                        self.current_index = len(self.frames) - 1
                        self.is_finished = True
                        break
                else:
                    self.current_index = next_idx

        return self.frames[self.current_index]

    def current_sprite(self) -> Optional[Sprite2D]:
        if not self.frames:
            return None
        return self.frames[self.current_index]


# -----------------------------------------------------------------------------
# Multi-Layer Tilemap Engine
# -----------------------------------------------------------------------------
class TilemapLayer:
    """A single tile grid layer with parallax, opacity, and auto-scroll."""

    def __init__(self, name: str, cols: int, rows: int, tile_size: int):
        self.name = name
        self.cols = cols
        self.rows = rows
        self.tile_size = tile_size
        self.grid: Dict[Tuple[int, int], int] = {}  # (col, row) -> tile_id
        self.visible: bool = True
        self.opacity: float = 1.0
        self.parallax_x: float = 1.0
        self.parallax_y: float = 1.0
        self.scroll_vx: float = 0.0
        self.scroll_vy: float = 0.0
        self.offset_x: float = 0.0
        self.offset_y: float = 0.0


class Tilemap2D:
    """
    Multi-layer Tilemap System.
    Provides fast frustum-culled rendering, solid tile collisions, parallax layers,
    and automatic procedural ASCII map importing.
    """

    def __init__(self, tile_size: int = 32):
        self.tile_size = tile_size
        self.layers: Dict[str, TilemapLayer] = {}
        self.tileset: Dict[int, Sprite2D] = {}
        self.solid_tile_ids: Set[int] = set()

    def add_layer(self, name: str, cols: int = 100, rows: int = 100) -> TilemapLayer:
        layer = TilemapLayer(name, cols, rows, self.tile_size)
        self.layers[name] = layer
        return layer

    def register_tile(self, tile_id: int, sprite: Sprite2D, is_solid: bool = False):
        self.tileset[tile_id] = sprite
        if is_solid:
            self.solid_tile_ids.add(tile_id)
        else:
            self.solid_tile_ids.discard(tile_id)

    def set_tile(self, layer_name: str, col: int, row: int, tile_id: int):
        if layer_name not in self.layers:
            self.add_layer(layer_name)
        if tile_id <= 0:
            self.layers[layer_name].grid.pop((col, row), None)
        else:
            self.layers[layer_name].grid[(col, row)] = tile_id

    def get_tile(self, layer_name: str, col: int, row: int) -> int:
        layer = self.layers.get(layer_name)
        if not layer:
            return 0
        return layer.grid.get((col, row), 0)

    def is_solid(self, col: int, row: int) -> bool:
        """Checks if any layer has a solid tile at (col, row)."""
        for layer in self.layers.values():
            tid = layer.grid.get((col, row), 0)
            if tid in self.solid_tile_ids:
                return True
        return False

    def check_rect_collision(self, world_x: float, world_y: float, width: float, height: float) -> List[Tuple[int, int, int]]:
        """Returns list of colliding solid (col, row, tile_id)."""
        hits = []
        min_col = int(math.floor(world_x / self.tile_size))
        max_col = int(math.floor((world_x + width) / self.tile_size))
        min_row = int(math.floor(world_y / self.tile_size))
        max_row = int(math.floor((world_y + height) / self.tile_size))

        for layer in self.layers.values():
            for r in range(min_row, max_row + 1):
                for c in range(min_col, max_col + 1):
                    tid = layer.grid.get((c, r), 0)
                    if tid in self.solid_tile_ids:
                        hits.append((c, r, tid))
        return hits

    def update(self, dt: float):
        """Updates auto-scrolling parallax offsets."""
        for layer in self.layers.values():
            if layer.scroll_vx != 0.0 or layer.scroll_vy != 0.0:
                layer.offset_x += layer.scroll_vx * dt
                layer.offset_y += layer.scroll_vy * dt

    def draw(self, target_surface: pygame.Surface, camera: Optional[Camera2D] = None):
        """Draws all visible layers with viewport frustum culling."""
        if not self.layers:
            return

        ts = self.tile_size

        for layer in self.layers.values():
            if not layer.visible or not layer.grid:
                continue

            if camera is not None:
                # Viewport culling bounding box in world space
                min_wx, min_wy, max_wx, max_wy = camera.get_visible_world_rect()
                min_col = int(math.floor((min_wx - layer.offset_x) / ts)) - 1
                max_col = int(math.ceil((max_wx - layer.offset_x) / ts)) + 1
                min_row = int(math.floor((min_wy - layer.offset_y) / ts)) - 1
                max_row = int(math.ceil((max_wy - layer.offset_y) / ts)) + 1
            else:
                min_col, min_row = 0, 0
                max_col = layer.cols
                max_row = layer.rows

            for (col, row), tid in layer.grid.items():
                if col < min_col or col > max_col or row < min_row or row > max_row:
                    continue  # Frustum culling

                sprite = self.tileset.get(tid)
                if not sprite:
                    continue

                wx = col * ts + (ts / 2.0) + layer.offset_x
                wy = row * ts + (ts / 2.0) + layer.offset_y

                sprite.draw(
                    target_surface,
                    wx,
                    wy,
                    alpha=layer.opacity,
                    camera=camera
                )

    @classmethod
    def from_ascii(cls, ascii_str: str, tile_size: int = 32, mapping: Optional[Dict[str, Tuple[str, bool, Any]]] = None) -> 'Tilemap2D':
        """
        Creates a graphical tilemap directly from an ASCII dungeon or level string!
        Generates textured graphical tiles for '#', '.', 'g', '$', etc.
        """
        tm = cls(tile_size=tile_size)
        layer = tm.add_layer("main")

        # Default ASCII to procedural graphical tile mapping
        # char -> (name, is_solid, color_hex)
        default_map: Dict[str, Tuple[str, bool, str]] = {
            '#': ("wall", True, "#444b6e"),
            '.': ("floor", False, "#25283d"),
            '·': ("floor_dot", False, "#25283d"),
            ' ': ("void", False, "#0d0f18"),
            '+': ("door", True, "#c8963e"),
            '/': ("open_door", False, "#8a6628"),
            '~': ("water", True, "#1a5b8c"),
            '=': ("bridge", False, "#6b4423"),
            '$': ("chest", False, "#ffd700"),
            '!': ("altar", False, "#00e5ff"),
            'H': ("potion_hp", False, "#ff3366"),
            'M': ("potion_mp", False, "#3399ff"),
            '@': ("player_spawn", False, "#25283d"),
            'g': ("goblin_spawn", False, "#25283d"),
            'S': ("skeleton_spawn", False, "#25283d"),
        }
        if mapping:
            default_map.update(mapping)

        # Build procedural tile sprites
        char_to_id: Dict[str, int] = {}
        curr_id = 1
        for ch, (name, is_solid, col) in default_map.items():
            surf = pygame.Surface((tile_size, tile_size), pygame.SRCALPHA)
            base_color = Color2D.parse(col)
            surf.fill(base_color)

            # Add decorative border/pattern to procedural tiles
            if ch == '#':
                # Stone wall bevel
                pygame.draw.rect(surf, (70, 78, 110), (0, 0, tile_size, tile_size), 2)
                pygame.draw.line(surf, (85, 95, 130), (2, 2), (tile_size - 3, 2), 2)
                pygame.draw.line(surf, (25, 28, 45), (2, tile_size - 2), (tile_size - 2, tile_size - 2), 2)
            elif ch in ('.', '·'):
                # Floor tiles with subtle grid
                pygame.draw.rect(surf, (30, 33, 50), (0, 0, tile_size, tile_size), 1)
            elif ch == '$':
                # Gold chest emblem
                pygame.draw.rect(surf, (180, 140, 20), (4, 8, tile_size - 8, tile_size - 12), border_radius=3)
                pygame.draw.circle(surf, (255, 255, 100), (tile_size // 2, tile_size // 2 + 1), 3)
            elif ch == 'H':
                # Red health flask
                pygame.draw.circle(surf, (255, 60, 80), (tile_size // 2, tile_size // 2 + 2), 7)
                pygame.draw.rect(surf, (255, 255, 255), (tile_size // 2 - 2, 6, 4, 6))

            sprite = Sprite2D(surf, name=name)
            tm.register_tile(curr_id, sprite, is_solid=is_solid)
            char_to_id[ch] = curr_id
            curr_id += 1

        lines = ascii_str.strip().splitlines()
        for r, line in enumerate(lines):
            for c, ch in enumerate(line):
                tid = char_to_id.get(ch, 0)
                if tid > 0:
                    layer.grid[(c, r)] = tid

        return tm


# -----------------------------------------------------------------------------
# Advanced 2D Particle System
# -----------------------------------------------------------------------------
class Particle2D:
    """Individual particle state and physics simulation."""

    __slots__ = (
        'x', 'y', 'vx', 'vy', 'ax', 'ay',
        'life', 'max_life', 'size', 'end_size',
        'color', 'end_color', 'alpha', 'end_alpha',
        'rotation', 'rot_speed', 'gravity', 'drag'
    )

    def __init__(
        self,
        x: float, y: float,
        vx: float, vy: float,
        life: float,
        size: float = 4.0,
        end_size: float = 0.0,
        color: Tuple[int, int, int] = (255, 255, 255),
        end_color: Optional[Tuple[int, int, int]] = None,
        alpha: float = 1.0,
        end_alpha: float = 0.0,
        gravity: float = 0.0,
        drag: float = 0.98
    ):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.ax = 0.0
        self.ay = 0.0
        self.life = life
        self.max_life = max(0.001, life)
        self.size = size
        self.end_size = end_size
        self.color = color
        self.end_color = end_color or color
        self.alpha = alpha
        self.end_alpha = end_alpha
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-180, 180)
        self.gravity = gravity
        self.drag = drag

    def update(self, dt: float) -> bool:
        self.life -= dt
        if self.life <= 0:
            return False

        self.vy += self.gravity * dt
        self.vx *= (self.drag ** (dt * 60.0))
        self.vy *= (self.drag ** (dt * 60.0))
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rotation += self.rot_speed * dt
        return True


class ParticleSystem2D:
    """
    High-performance 2D Particle Emitter.
    Supports fire, smoke, explosions, sparks, blood bursts, magic dust, and rain/snow.
    """

    def __init__(self, max_particles: int = 5000):
        self.max_particles = max_particles
        self.particles: List[Particle2D] = []

    def clear(self):
        self.particles.clear()

    def emit(
        self,
        x: float, y: float,
        count: int = 10,
        speed_min: float = 20.0, speed_max: float = 80.0,
        angle_min: float = 0.0, angle_max: float = 360.0,
        life_min: float = 0.4, life_max: float = 1.0,
        size_min: float = 3.0, size_max: float = 6.0, end_size: float = 0.0,
        color: Any = "white", end_color: Optional[Any] = None,
        alpha: float = 1.0, end_alpha: float = 0.0,
        gravity: float = 0.0, drag: float = 0.96
    ):
        """Emits particles with random dispersion."""
        rgba1 = Color2D.parse(color)
        c1 = (rgba1[0], rgba1[1], rgba1[2])
        c2 = c1
        if end_color is not None:
            rgba2 = Color2D.parse(end_color)
            c2 = (rgba2[0], rgba2[1], rgba2[2])

        for _ in range(count):
            if len(self.particles) >= self.max_particles:
                break
            angle = math.radians(random.uniform(angle_min, angle_max))
            speed = random.uniform(speed_min, speed_max)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            life = random.uniform(life_min, life_max)
            sz = random.uniform(size_min, size_max)

            p = Particle2D(
                x=x, y=y, vx=vx, vy=vy, life=life, size=sz, end_size=end_size,
                color=c1, end_color=c2, alpha=alpha, end_alpha=end_alpha,
                gravity=gravity, drag=drag
            )
            self.particles.append(p)

    def emit_preset(self, preset_name: str, x: float, y: float, count: int = 25, **kwargs):
        """Emits specialized game particle presets."""
        p = preset_name.lower().strip()
        if p == "fire":
            self.emit(
                x, y, count=count,
                speed_min=20, speed_max=70, angle_min=240, angle_max=300,
                life_min=0.3, life_max=0.7, size_min=5, size_max=10, end_size=1,
                color="#ffe600", end_color="#ff2200", alpha=0.9, end_alpha=0.0,
                gravity=-30.0, drag=0.94
            )
        elif p == "smoke":
            self.emit(
                x, y, count=count,
                speed_min=10, speed_max=35, angle_min=220, angle_max=320,
                life_min=0.6, life_max=1.4, size_min=6, size_max=14, end_size=20,
                color="#6c757d", end_color="#212529", alpha=0.6, end_alpha=0.0,
                gravity=-15.0, drag=0.95
            )
        elif p == "explosion":
            # Sparks
            self.emit(
                x, y, count=int(count * 1.5),
                speed_min=60, speed_max=220, angle_min=0, angle_max=360,
                life_min=0.2, life_max=0.6, size_min=3, size_max=7, end_size=0,
                color="#fff3b0", end_color="#e63946", alpha=1.0, end_alpha=0.0,
                gravity=60.0, drag=0.92
            )
            # Smoke puff
            self.emit(
                x, y, count=int(count * 0.8),
                speed_min=15, speed_max=50, angle_min=0, angle_max=360,
                life_min=0.5, life_max=1.0, size_min=8, size_max=16, end_size=24,
                color="#495057", end_color="#1a1a1d", alpha=0.7, end_alpha=0.0,
                gravity=-10.0, drag=0.93
            )
        elif p == "sparks":
            self.emit(
                x, y, count=count,
                speed_min=80, speed_max=240, angle_min=kwargs.get("angle_min", 200), angle_max=kwargs.get("angle_max", 340),
                life_min=0.15, life_max=0.45, size_min=2, size_max=4, end_size=0,
                color="#ffffaa", end_color="#ffaa00", alpha=1.0, end_alpha=0.0,
                gravity=150.0, drag=0.90
            )
        elif p in ("blood", "hit"):
            self.emit(
                x, y, count=count,
                speed_min=30, speed_max=140, angle_min=kwargs.get("angle_min", 0), angle_max=kwargs.get("angle_max", 360),
                life_min=0.25, life_max=0.65, size_min=3, size_max=6, end_size=1,
                color="#cc0022", end_color="#550011", alpha=0.95, end_alpha=0.2,
                gravity=180.0, drag=0.92
            )
        elif p in ("magic", "aura"):
            self.emit(
                x, y, count=count,
                speed_min=15, speed_max=60, angle_min=0, angle_max=360,
                life_min=0.5, life_max=1.2, size_min=3, size_max=7, end_size=1,
                color="#00f5d4", end_color="#7b2cbf", alpha=0.9, end_alpha=0.0,
                gravity=-20.0, drag=0.96
            )
        elif p == "rain":
            self.emit(
                x, y, count=count,
                speed_min=300, speed_max=450, angle_min=85, angle_max=95,
                life_min=0.8, life_max=1.2, size_min=2, size_max=3, end_size=2,
                color="#80d0ff", end_color="#4090d0", alpha=0.7, end_alpha=0.7,
                gravity=50.0, drag=1.0
            )
        elif p == "snow":
            self.emit(
                x, y, count=count,
                speed_min=20, speed_max=50, angle_min=75, angle_max=105,
                life_min=1.5, life_max=3.0, size_min=3, size_max=5, end_size=3,
                color="#ffffff", end_color="#d0e5ff", alpha=0.8, end_alpha=0.4,
                gravity=10.0, drag=0.99
            )
        else:
            self.emit(x, y, count=count, color="white", **kwargs)

    def update(self, dt: float):
        """Simulates all active particles and prunes expired ones."""
        alive = []
        for p in self.particles:
            if p.update(dt):
                alive.append(p)
        self.particles = alive

    def draw(self, target_surface: pygame.Surface, camera: Optional[Camera2D] = None):
        """Renders particles onto target surface."""
        if not self.particles:
            return

        for p in self.particles:
            t = 1.0 - (p.life / p.max_life)
            # Size interpolation
            cur_size = p.size + (p.end_size - p.size) * t
            if cur_size < 0.5:
                continue

            # Alpha interpolation
            cur_alpha = max(0.0, min(1.0, p.alpha + (p.end_alpha - p.alpha) * t))
            if cur_alpha < 0.02:
                continue

            # Color lerp
            r = int(p.color[0] + (p.end_color[0] - p.color[0]) * t)
            g = int(p.color[1] + (p.end_color[1] - p.color[1]) * t)
            b = int(p.color[2] + (p.end_color[2] - p.color[2]) * t)

            sx, sy = p.x, p.y
            eff_radius = cur_size / 2.0
            if camera is not None:
                sx, sy = camera.world_to_screen(p.x, p.y)
                eff_radius *= camera.zoom

            # Draw circle or fast rect
            if cur_alpha > 0.95:
                pygame.draw.circle(target_surface, (r, g, b), (int(sx), int(sy)), max(1, int(eff_radius)))
            else:
                rad_int = max(1, int(eff_radius))
                surf_size = rad_int * 2 + 2
                psurf = pygame.Surface((surf_size, surf_size), pygame.SRCALPHA)
                pygame.draw.circle(psurf, (r, g, b, int(cur_alpha * 255)), (surf_size // 2, surf_size // 2), rad_int)
                target_surface.blit(psurf, (sx - surf_size // 2, sy - surf_size // 2))


# -----------------------------------------------------------------------------
# 2D Primitive Drawing Engine (Draw2D)
# -----------------------------------------------------------------------------
class Draw2D:
    """Hardware accelerated 2D vector drawing with alpha and camera coordinates."""

    _font_cache: Dict[int, pygame.font.Font] = {}

    @classmethod
    def get_font(cls, size: int) -> pygame.font.Font:
        if not pygame.font.get_init():
            pygame.font.init()
        sz = max(8, int(size))
        if sz not in cls._font_cache:
            try:
                cls._font_cache[sz] = pygame.font.SysFont("Consolas, Segoe UI, Arial", sz, bold=True)
            except Exception:
                cls._font_cache[sz] = pygame.font.Font(None, sz)
        return cls._font_cache[sz]

    @staticmethod
    def rect(
        surface: pygame.Surface,
        x: float, y: float, width: float, height: float,
        color: Any = "white",
        fill: bool = True,
        border_radius: int = 0,
        camera: Optional[Camera2D] = None
    ):
        rgba = Color2D.parse(color)
        rx, ry = x, y
        rw, rh = width, height
        if camera is not None:
            rx, ry = camera.world_to_screen(x, y)
            rw *= camera.zoom
            rh *= camera.zoom

        width_param = 0 if fill else 2
        r_rect = pygame.Rect(int(rx), int(ry), max(1, int(rw)), max(1, int(rh)))

        if rgba[3] >= 250:
            pygame.draw.rect(surface, (rgba[0], rgba[1], rgba[2]), r_rect, width=width_param, border_radius=border_radius)
        else:
            overlay = pygame.Surface((r_rect.width, r_rect.height), pygame.SRCALPHA)
            local_rect = pygame.Rect(0, 0, r_rect.width, r_rect.height)
            pygame.draw.rect(overlay, rgba, local_rect, width=width_param, border_radius=border_radius)
            surface.blit(overlay, r_rect.topleft)

    @staticmethod
    def circle(
        surface: pygame.Surface,
        x: float, y: float, radius: float,
        color: Any = "white",
        fill: bool = True,
        camera: Optional[Camera2D] = None
    ):
        rgba = Color2D.parse(color)
        cx, cy = x, y
        cr = radius
        if camera is not None:
            cx, cy = camera.world_to_screen(x, y)
            cr *= camera.zoom

        width_param = 0 if fill else 2
        int_r = max(1, int(cr))

        if rgba[3] >= 250:
            pygame.draw.circle(surface, (rgba[0], rgba[1], rgba[2]), (int(cx), int(cy)), int_r, width=width_param)
        else:
            d = int_r * 2 + 4
            overlay = pygame.Surface((d, d), pygame.SRCALPHA)
            pygame.draw.circle(overlay, rgba, (d // 2, d // 2), int_r, width=width_param)
            surface.blit(overlay, (int(cx) - d // 2, int(cy) - d // 2))

    @staticmethod
    def line(
        surface: pygame.Surface,
        x1: float, y1: float, x2: float, y2: float,
        color: Any = "white",
        width: int = 1,
        camera: Optional[Camera2D] = None
    ):
        rgba = Color2D.parse(color)
        p1 = (x1, y1)
        p2 = (x2, y2)
        lw = width
        if camera is not None:
            p1 = camera.world_to_screen(x1, y1)
            p2 = camera.world_to_screen(x2, y2)
            lw = max(1, int(width * camera.zoom))

        pygame.draw.line(surface, rgba[:3], (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), max(1, lw))

    @staticmethod
    def text(
        surface: pygame.Surface,
        x: float, y: float,
        text_str: str,
        font_size: int = 18,
        color: Any = "white",
        outline_color: Optional[Any] = None,
        camera: Optional[Camera2D] = None
    ):
        font = Draw2D.get_font(font_size)
        rgba = Color2D.parse(color)
        sx, sy = x, y
        if camera is not None:
            sx, sy = camera.world_to_screen(x, y)

        if outline_color is not None:
            out_rgba = Color2D.parse(outline_color)
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                out_surf = font.render(str(text_str), True, out_rgba[:3])
                surface.blit(out_surf, (int(sx) + ox, int(sy) + oy))

        txt_surf = font.render(str(text_str), True, rgba[:3])
        surface.blit(txt_surf, (int(sx), int(sy)))


# -----------------------------------------------------------------------------
# Dynamic 2D Lighting System
# -----------------------------------------------------------------------------
class PointLight2D:
    """Radial point light with falloff and optional flicker."""

    def __init__(self, x: float, y: float, radius: float = 140.0, color: Any = "#ffd27f", intensity: float = 1.0, flicker: bool = False):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.intensity = intensity
        self.flicker = flicker
        self._mask: Optional[pygame.Surface] = None
        self._build_mask()

    def _build_mask(self):
        r = max(4, int(self.radius))
        d = r * 2
        surf = pygame.Surface((d, d), pygame.SRCALPHA)
        rgba = Color2D.parse(self.color)
        cr, cg, cb = rgba[0], rgba[1], rgba[2]

        # Draw concentric alpha rings for soft radial glow
        steps = 12
        for i in range(steps, 0, -1):
            rad = int((i / steps) * r)
            pct = 1.0 - (i / steps)
            alpha = int(pct * 255 * self.intensity)
            pygame.draw.circle(surf, (cr, cg, cb, alpha), (r, r), rad)

        self._mask = surf


class Lighting2D:
    """
    Dynamic 2D Lighting Manager.
    Renders ambient darkness with glowing point lights and spot cutouts.
    """

    def __init__(self, ambient_color: Any = "#0e111a", ambient_alpha: float = 0.85):
        self.ambient_color = ambient_color
        self.ambient_alpha = ambient_alpha
        self.lights: List[PointLight2D] = []

    def clear(self):
        self.lights.clear()

    def add_point_light(self, x: float, y: float, radius: float = 140.0, color: Any = "#ffd27f", intensity: float = 1.0, flicker: bool = False) -> PointLight2D:
        light = PointLight2D(x, y, radius=radius, color=color, intensity=intensity, flicker=flicker)
        self.lights.append(light)
        return light

    def render(self, target_surface: pygame.Surface, camera: Optional[Camera2D] = None):
        """Creates darkness overlay, cuts out light gradients, and blends onto target."""
        w, h = target_surface.get_size()
        darkness = pygame.Surface((w, h), pygame.SRCALPHA)
        rgba = Color2D.parse(self.ambient_color)
        alpha_int = int(max(0.0, min(1.0, self.ambient_alpha)) * 255)
        darkness.fill((rgba[0], rgba[1], rgba[2], alpha_int))

        # Cut out lights
        for light in self.lights:
            lx, ly = light.x, light.y
            if camera is not None:
                lx, ly = camera.world_to_screen(light.x, light.y)

            mask = light._mask
            if mask is None:
                continue

            mw, mh = mask.get_size()
            eff_x = int(lx - mw // 2)
            eff_y = int(ly - mh // 2)

            if light.flicker:
                flicker_scale = random.uniform(0.92, 1.08)
                if abs(flicker_scale - 1.0) > 0.03:
                    new_w = int(mw * flicker_scale)
                    new_h = int(mh * flicker_scale)
                    mask = pygame.transform.scale(mask, (max(1, new_w), max(1, new_h)))
                    eff_x = int(lx - new_w // 2)
                    eff_y = int(ly - new_h // 2)

            darkness.blit(mask, (eff_x, eff_y), special_flags=pygame.BLEND_RGBA_SUB)

        target_surface.blit(darkness, (0, 0))


# -----------------------------------------------------------------------------
# Master 2D Graphic Engine (Engine2D)
# -----------------------------------------------------------------------------
class Engine2D:
    """
    Master SuraScript 2D Game Engine.
    Coordinates Pygame window, virtual canvas, camera, sprites, tilemaps,
    particles, primitives, lighting, and frame rate management.
    """

    def __init__(
        self,
        width: int = 1280,
        height: int = 720,
        title: str = "SuraScript 2D Game Studio",
        headless: bool = False,
        lazy: bool = True
    ):
        self.virtual_width = width
        self.virtual_height = height
        self.window_width = width
        self.window_height = height
        self.title = title
        self.headless = headless or ("SDL_VIDEODRIVER" in os.environ and os.environ["SDL_VIDEODRIVER"] == "dummy")
        self.lazy = lazy
        self.window_initialized: bool = False
        self.target_fps: int = 60
        self.bg_color: Tuple[int, int, int, int] = Color2D.parse("#10141e")

        # Subsystems
        self.camera = Camera2D(width, height)
        self.particles = ParticleSystem2D()
        self.lighting = Lighting2D()
        self.draw = Draw2D()

        # Sura 2D Engine 3.0 Pro Cores
        from surascript.engine.engine2d_pro import (
            SpriteBatch, TextureAtlas, Lighting2DProManager, PostProcessPipeline, ParallaxBackground,
            TrailRenderer2D,
            PhysicsCore2D, FrameAnimator2D, AnimationStateMachine,
            ChunkManager2D, SceneTransitionManager,
            SpatialHashGrid2D, PerformanceProfiler2D, DynamicResolutionScaler,
            UnifiedInputManager, SmartAssetManager2D,
            RuntimeInspector2D, BenchmarkCenter2D, DiagnosticCenter2D, HotReload2D,
            TweenManager2D, TimeController2D, Scene2D
        )
        self.batch = SpriteBatch(capacity=5000)
        self.lighting_pro = Lighting2DProManager(width, height)
        self.post_process = PostProcessPipeline()
        self.parallax = ParallaxBackground()
        self.trails = TrailRenderer2D()

        self.physics_core = PhysicsCore2D()
        self.platformers: Dict[str, Any] = {}
        self.animator = FrameAnimator2D()
        self.state_machine = AnimationStateMachine()

        self.scene = Scene2D()
        self.tweens = TweenManager2D()
        self.time = TimeController2D()

        self.chunk_manager = ChunkManager2D()
        self.transition_manager = SceneTransitionManager()

        self.profiler = PerformanceProfiler2D(target_fps=self.target_fps)
        self.drs = DynamicResolutionScaler(width, height)
        self.spatial_grid = SpatialHashGrid2D(cell_size=128)

        self.unified_input = UnifiedInputManager()
        self.asset_manager = SmartAssetManager2D()
        self.inspector = RuntimeInspector2D()
        self.benchmark = BenchmarkCenter2D()
        self.diagnostic = DiagnosticCenter2D()
        self.hot_reload = HotReload2D()

        # Asset registries
        self.sprites: Dict[str, Sprite2D] = {}
        self.spritesheets: Dict[str, SpriteSheet2D] = {}
        self.animations: Dict[str, Animation2D] = {}
        self.tilemaps: Dict[str, Tilemap2D] = {}

        # Pygame handles
        self.window: Optional[pygame.Surface] = None
        self.canvas: Optional[pygame.Surface] = None
        self.clock: Optional[pygame.time.Clock] = None

        # Input state
        self.keys_down: Set[str] = set()
        self.keys_pressed: Set[str] = set()
        self.mouse_x: int = 0
        self.mouse_y: int = 0
        self.mouse_buttons: List[bool] = [False, False, False]
        self.running: bool = True
        self.last_frame_time: float = time.perf_counter()
        self.dt: float = 0.016

        # Allocate virtual canvas
        if not pygame.get_init():
            try:
                pygame.init()
            except Exception:
                pass
        self.canvas = pygame.Surface((self.virtual_width, self.virtual_height), pygame.SRCALPHA)
        self.clock = pygame.time.Clock()
        self.window_initialized = True

        if not self.lazy:
            self._init_display()

    def ensure_window(self, width: Optional[int] = None, height: Optional[int] = None, title: Optional[str] = None):
        """Ensures physical display window is opened."""
        if width is not None:
            self.virtual_width = int(width)
            self.window_width = int(width)
            self.camera.viewport_width = int(width)
            self.canvas = pygame.Surface((self.virtual_width, self.virtual_height), pygame.SRCALPHA)
        if height is not None:
            self.virtual_height = int(height)
            self.window_height = int(height)
            self.camera.viewport_height = int(height)
            self.canvas = pygame.Surface((self.virtual_width, self.virtual_height), pygame.SRCALPHA)
        if title is not None:
            self.title = str(title)

        if not self.window_initialized or self.window is None:
            self._init_display()

    def _init_display(self):
        """Initializes Pygame display or headless surface."""
        if self.headless:
            os.environ["SDL_VIDEODRIVER"] = "dummy"

        try:
            if not pygame.get_init():
                pygame.init()
            if not pygame.font.get_init():
                pygame.font.init()
        except Exception:
            pass

        try:
            pygame.display.set_caption(self.title)
            flags = pygame.DOUBLEBUF | pygame.RESIZABLE
            self.window = pygame.display.set_mode((self.window_width, self.window_height), flags)
        except Exception:
            # Fallback to dummy headless driver
            os.environ["SDL_VIDEODRIVER"] = "dummy"
            try:
                pygame.display.init()
                self.window = pygame.display.set_mode((self.window_width, self.window_height))
            except Exception:
                self.window = pygame.Surface((self.window_width, self.window_height))
            self.headless = True

        self.canvas = pygame.Surface((self.virtual_width, self.virtual_height), pygame.SRCALPHA)
        self.clock = pygame.time.Clock()
        self.window_initialized = True

    def resize_window(self, width: int, height: int):
        """Handles window resize while keeping virtual canvas aspect ratio."""
        self.window_width = max(100, width)
        self.window_height = max(100, height)
        if not self.headless and pygame.display.get_init():
            try:
                self.window = pygame.display.set_mode((self.window_width, self.window_height), pygame.DOUBLEBUF | pygame.RESIZABLE)
            except Exception:
                pass

    def clear(self, color: Optional[Any] = None):
        """Clears the virtual canvas and renders any registered parallax background layers."""
        c = Color2D.parse(color) if color is not None else self.bg_color
        self.canvas.fill(c)
        if hasattr(self, "parallax") and self.parallax and self.parallax.layers:
            self.parallax.render(self.canvas, self.camera.x, self.camera.y)

    def poll_events(self) -> bool:
        """Polls SDL / Pygame events and updates input states."""
        self.keys_pressed.clear()

        try:
            events = pygame.event.get()
        except Exception:
            events = []

        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
                return False
            elif event.type == pygame.VIDEORESIZE:
                self.resize_window(event.w, event.h)
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_F1, pygame.K_F3):
                    self.inspector.toggle()
                key_name = pygame.key.name(event.key).lower()
                self.keys_down.add(key_name)
                self.keys_pressed.add(key_name)
                # Key synonyms
                if event.key == pygame.K_UP:
                    self.keys_pressed.add("up")
                elif event.key == pygame.K_DOWN:
                    self.keys_pressed.add("down")
                elif event.key == pygame.K_LEFT:
                    self.keys_pressed.add("left")
                elif event.key == pygame.K_RIGHT:
                    self.keys_pressed.add("right")
                elif event.key == pygame.K_ESCAPE:
                    self.keys_pressed.add("escape")
                elif event.key == pygame.K_SPACE:
                    self.keys_pressed.add("space")
                elif event.key == pygame.K_RETURN:
                    self.keys_pressed.add("return")
            elif event.type == pygame.KEYUP:
                key_name = pygame.key.name(event.key).lower()
                self.keys_down.discard(key_name)
            elif event.type == pygame.MOUSEMOTION:
                self.mouse_x, self.mouse_y = event.pos
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if 1 <= event.button <= 3:
                    self.mouse_buttons[event.button - 1] = True
            elif event.type == pygame.MOUSEBUTTONUP:
                if 1 <= event.button <= 3:
                    self.mouse_buttons[event.button - 1] = False

        return self.running

    def is_key_down(self, key_name: str) -> bool:
        """Checks if key is held down."""
        k = key_name.lower().strip()
        return k in self.keys_down

    def is_key_pressed(self, key_name: str) -> bool:
        """Checks if key was pressed this frame."""
        k = key_name.lower().strip()
        return k in self.keys_pressed

    def get_mouse_world_pos(self) -> Tuple[float, float]:
        """Translates mouse screen coordinates to world coordinates via camera."""
        # Calculate letterbox scale
        scale_x = self.virtual_width / float(self.window_width)
        scale_y = self.virtual_height / float(self.window_height)
        canvas_x = self.mouse_x * scale_x
        canvas_y = self.mouse_y * scale_y
        return self.camera.screen_to_world(canvas_x, canvas_y)

    def update(self) -> float:
        """Advances time controller, tweens, camera, particles, animations, physics, scene graph, and returns scaled dt."""
        now = time.perf_counter()
        raw_dt = min(0.1, max(0.001, now - self.last_frame_time))
        self.last_frame_time = now

        if hasattr(self, "time") and self.time:
            scaled_dt, unscaled_dt = self.time.step(raw_dt)
        else:
            scaled_dt, unscaled_dt = raw_dt, raw_dt
        self.dt = scaled_dt

        if hasattr(self, "profiler") and self.profiler:
            self.profiler.start_frame()
            self.profiler.begin_section()

        # Camera, UI transitions, and screen flash keep running during hitstop using unscaled_dt
        self.camera.update(unscaled_dt)
        if hasattr(self, "post_process") and self.post_process:
            self.post_process.update(unscaled_dt)
        if hasattr(self, "transition_manager") and self.transition_manager:
            self.transition_manager.update(unscaled_dt)

        if scaled_dt > 0.0:
            if hasattr(self, "tweens") and self.tweens:
                self.tweens.update(scaled_dt)

            self.particles.update(scaled_dt)

            for anim in self.animations.values():
                anim.update(scaled_dt)

            for tm in self.tilemaps.values():
                tm.update(scaled_dt)

            if hasattr(self, "parallax") and self.parallax:
                self.parallax.update(scaled_dt)

            if hasattr(self, "trails") and self.trails:
                self.trails.update(scaled_dt)

        if hasattr(self, "profiler") and self.profiler:
            self.profiler.end_section("update")

        # Step Physics Core (respecting hitstop / time_scale)
        if scaled_dt > 0.0 and hasattr(self, "physics_core") and self.physics_core and self.physics_core.bodies:
            if hasattr(self, "profiler") and self.profiler:
                self.profiler.begin_section()
            self.physics_core.step(scaled_dt)
            if hasattr(self, "profiler") and self.profiler:
                self.profiler.end_section("physics")

        # Update Unified Scene2D Graph (sync physics, transforms, lights, trails, behavior trees)
        if scaled_dt > 0.0 and hasattr(self, "scene") and self.scene and self.scene.entities:
            self.scene.update(scaled_dt, trail_renderer=getattr(self, "trails", None))

        # Hot Reload file polling
        if hasattr(self, "hot_reload") and self.hot_reload:
            self.hot_reload.poll()

        return self.dt

    def render(self):
        """
        Finalizes frame:
        1. Draws chunk maps, motion trails, and Scene2D batched entities
        2. Draws active particles, physics debug wireframes, and lighting onto virtual canvas
        3. Applies post-processing pipeline (Bloom, Motion Blur, Color Grading, Chromatic Aberration, Vignette, CRT, Flash)
        4. Renders Inspector overlay if enabled
        5. Scales virtual canvas to actual window preserving aspect ratio (letterboxing)
        6. Flips display buffer at target FPS
        """
        if self.window is None:
            self.ensure_window()

        if hasattr(self, "profiler") and self.profiler:
            self.profiler.begin_section()

        cam_offset = (int(self.camera.x - self.virtual_width // 2), int(self.camera.y - self.virtual_height // 2))

        # World Chunks, Trails & Scene2D Batch
        if hasattr(self, "chunk_manager") and self.chunk_manager and self.chunk_manager.chunks:
            self.chunk_manager.render(self.canvas, cam_offset[0], cam_offset[1])
        if hasattr(self, "trails") and self.trails and self.trails.trails:
            self.trails.render(self.canvas, camera_offset=cam_offset)
        if hasattr(self, "scene") and self.scene and self.scene.entities:
            self.scene.render(self.canvas, self.batch, camera=self.camera)

        # Composite particles and lights if present
        self.particles.draw(self.canvas, self.camera)
        if hasattr(self, "physics_core") and self.physics_core and self.physics_core.debug_draw:
            self.physics_core.render_debug(self.canvas, camera_offset=cam_offset)

        if self.lighting.lights:
            self.lighting.render(self.canvas, self.camera)

        # Dynamic 2D Lighting Pro
        if hasattr(self, "lighting_pro") and self.lighting_pro and self.lighting_pro.lights:
            self.lighting_pro.render_lighting(self.canvas, camera_offset=cam_offset)

        # Post-Processing Pipeline
        if hasattr(self, "post_process") and self.post_process and self.post_process.has_active_passes:
            self.post_process.process(self.canvas)

        # Scene Transitions
        if hasattr(self, "transition_manager") and self.transition_manager and self.transition_manager.is_active:
            self.transition_manager.render(self.canvas)

        # Virtual Touch Controls
        if hasattr(self, "unified_input") and self.unified_input and self.unified_input.virtual_joystick_enabled:
            self.unified_input.render_virtual_controls(self.canvas)

        # Developer Runtime Inspector Overlay
        if hasattr(self, "inspector") and self.inspector and self.inspector.visible:
            draw_cnt = getattr(self.batch, "draw_calls", 0) if hasattr(self, "batch") else 0
            self.inspector.render(self.canvas, self.profiler, self.physics_core, {"Draw Calls": draw_cnt})

        # Scale canvas to window with letterboxing
        win_w = self.window.get_width()
        win_h = self.window.get_height()

        scale = min(win_w / float(self.virtual_width), win_h / float(self.virtual_height))
        dest_w = int(self.virtual_width * scale)
        dest_h = int(self.virtual_height * scale)
        dest_x = (win_w - dest_w) // 2
        dest_y = (win_h - dest_h) // 2

        scaled_canvas = pygame.transform.scale(self.canvas, (dest_w, dest_h))

        # Clear letterbox margins if any
        if dest_w < win_w or dest_h < win_h:
            self.window.fill((0, 0, 0))

        self.window.blit(scaled_canvas, (dest_x, dest_y))

        # Swap buffers
        if not self.headless and pygame.display.get_init():
            try:
                pygame.display.flip()
            except Exception:
                pass

        if hasattr(self, "profiler") and self.profiler:
            self.profiler.end_section("render")

        if self.clock:
            self.clock.tick(self.target_fps)

    def register_sprite(self, name: str, sprite: Sprite2D) -> Sprite2D:
        self.sprites[name] = sprite
        return sprite

    def get_sprite(self, name: str) -> Optional[Sprite2D]:
        return self.sprites.get(name)

    def register_spritesheet(self, name: str, sheet: SpriteSheet2D) -> SpriteSheet2D:
        self.spritesheets[name] = sheet
        return sheet

    def register_animation(self, name: str, anim: Animation2D) -> Animation2D:
        self.animations[name] = anim
        return anim

    def register_tilemap(self, name: str, tm: Tilemap2D) -> Tilemap2D:
        self.tilemaps[name] = tm
        return tm

    def save_screenshot(self, filepath: str):
        """Captures canvas to an image file (PNG/BMP)."""
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        pygame.image.save(self.canvas, filepath)

    def close(self):
        """Gracefully shuts down graphical window."""
        self.running = False
        try:
            if not self.headless and pygame.display.get_init():
                pygame.display.quit()
        except Exception:
            pass
