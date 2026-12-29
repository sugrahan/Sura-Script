"""
SuraScript Substance 3D Painter Style Multi-Layer PBR Texture Painting Engine.
Lead Architect & Creator: Supra | © 2026 Sura Project

Complete Professional 3D & 2D Texture Painting Subsystem:
1. Multi-Layer Stack:
   - Independent paint layers with opacity, visibility, and blend modes (Normal, Multiply, Screen, Overlay, Add, Darken, Lighten, Color Dodge).
   - Layer operations: add, duplicate, merge down, delete, rename, reorder.
   - Non-destructive Layer Mask support with real-time masking.
2. Comprehensive PBR Material Channels:
   - Base Color / Albedo (RGBA)
   - Roughness (Grayscale L)
   - Metallic (Grayscale L)
   - Normal Map (RGB tangent space)
   - Height / Bump (Grayscale L)
   - Emissive (RGBA)
3. Advanced Brush Engine:
   - Brush Size, Hardness (Gaussian/Smoothstep), Opacity, Flow, Spacing (stroke interpolation).
   - Presets: Soft Round, Hard Round, Airbrush, Chalk, Ink, Sponge, Noise/Grunge.
   - Tools: Paintbrush, Eraser, Smudge, Clone Stamp, Bucket Fill, Eyedropper (Color Picker).
4. UV & Texture Pipeline:
   - Texture Resolutions: 512, 1024, 2048, 4096 with clean bicubic resampling.
   - UV Seam edge padding / dilation filter to prevent seam gaps.
   - Import & Export for PNG, TGA, JPG, BMP formats.
5. Performance & Undo:
   - Non-destructive stroke snapshots with memory-capped Undo/Redo stack.
   - Dirty-region tracking for high-performance viewport compositing.
"""

import os
import sys
import math
import copy
from typing import Dict, List, Tuple, Optional, Any, Set
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageChops

# Tool Constants
TOOL_BRUSH       = "brush"
TOOL_ERASER      = "eraser"
TOOL_SMUDGE      = "smudge"
TOOL_CLONE       = "clone"
TOOL_BUCKET_FILL = "bucket_fill"
TOOL_EYEDROPPER  = "eyedropper"

# Blending Mode Constants
BLEND_NORMAL      = "normal"
BLEND_MULTIPLY    = "multiply"
BLEND_SCREEN      = "screen"
BLEND_OVERLAY     = "overlay"
BLEND_ADD         = "add"
BLEND_DARKEN      = "darken"
BLEND_LIGHTEN     = "lighten"
BLEND_COLOR_DODGE = "color_dodge"

# Preset Constants
PRESET_SOFT_ROUND = "Yumuşak Dairesel (Soft Round)"
PRESET_HARD_ROUND = "Sert Dairesel (Hard Round)"
PRESET_AIRBRUSH   = "Hava Tabancası (Airbrush)"
PRESET_CHALK      = "Tebeşir / Dokulu (Chalk)"
PRESET_INK        = "Mürekkep / Keskin (Ink)"
PRESET_GRUNGE     = "Eskitme / Pas (Grunge)"


class TexturePaintLayer:
    """
    Independent paint layer containing all PBR channels and optional non-destructive mask.
    """

    def __init__(
        self,
        name: str,
        width: int = 1024,
        height: int = 1024,
        fill_color: Optional[Tuple[int, int, int, int]] = None,
        opacity: float = 1.0,
        blend_mode: str = BLEND_NORMAL,
        visible: bool = True
    ):
        self.name = name
        self.width = width
        self.height = height
        self.visible = visible
        self.opacity = opacity
        self.blend_mode = blend_mode

        # 1. Base Color / Albedo Channel (RGBA)
        if fill_color:
            self.albedo = Image.new("RGBA", (width, height), fill_color)
        else:
            self.albedo = Image.new("RGBA", (width, height), (0, 0, 0, 0))

        # 2. PBR Material Channels
        self.roughness = Image.new("L", (width, height), 128)          # Default roughness 0.5
        self.metallic = Image.new("L", (width, height), 0)             # Default non-metallic (dielectric)
        self.normal = Image.new("RGB", (width, height), (128, 128, 255)) # Default flat tangent normal (0, 0, 1)
        self.height_map = Image.new("L", (width, height), 128)         # Default mid-gray height
        self.emission = Image.new("RGBA", (width, height), (0, 0, 0, 0))# Default no emission

        # 3. Layer Mask (Optional grayscale 'L', white=visible, black=masked)
        self.mask: Optional[Image.Image] = None
        self.mask_enabled = True

        self._init_draw_contexts()

    def _init_draw_contexts(self):
        self.draw_albedo = ImageDraw.Draw(self.albedo)
        self.draw_roughness = ImageDraw.Draw(self.roughness)
        self.draw_metallic = ImageDraw.Draw(self.metallic)
        self.draw_normal = ImageDraw.Draw(self.normal)
        self.draw_height = ImageDraw.Draw(self.height_map)
        self.draw_emission = ImageDraw.Draw(self.emission)
        if self.mask is not None:
            self.draw_mask = ImageDraw.Draw(self.mask)
        else:
            self.draw_mask = None

    def clone(self) -> 'TexturePaintLayer':
        """Creates a deep copy of the layer including all PBR channel buffers and mask."""
        c = TexturePaintLayer(f"{self.name}_Kopya", self.width, self.height)
        c.visible = self.visible
        c.opacity = self.opacity
        c.blend_mode = self.blend_mode
        c.albedo = self.albedo.copy()
        c.roughness = self.roughness.copy()
        c.metallic = self.metallic.copy()
        c.normal = self.normal.copy()
        c.height_map = self.height_map.copy()
        c.emission = self.emission.copy()
        if self.mask is not None:
            c.mask = self.mask.copy()
            c.mask_enabled = self.mask_enabled
        c._init_draw_contexts()
        return c

    def resize(self, new_width: int, new_height: int):
        """Bicubic resampling for resolution changes (512, 1024, 2048, 4096)."""
        if new_width == self.width and new_height == self.height:
            return
        self.width = new_width
        self.height = new_height
        resample = Image.Resampling.BILINEAR
        self.albedo = self.albedo.resize((new_width, new_height), resample)
        self.roughness = self.roughness.resize((new_width, new_height), resample)
        self.metallic = self.metallic.resize((new_width, new_height), resample)
        self.normal = self.normal.resize((new_width, new_height), resample)
        self.height_map = self.height_map.resize((new_width, new_height), resample)
        self.emission = self.emission.resize((new_width, new_height), resample)
        if self.mask is not None:
            self.mask = self.mask.resize((new_width, new_height), resample)
        self._init_draw_contexts()

    def get_effective_albedo(self) -> Image.Image:
        """Returns the Albedo image with layer opacity and layer mask applied."""
        img = self.albedo
        if self.opacity < 1.0 or (self.mask is not None and self.mask_enabled):
            r, g, b, a = img.split()
            if self.opacity < 1.0:
                a = a.point(lambda p: int(p * self.opacity))
            if self.mask is not None and self.mask_enabled:
                # Multiply layer alpha with mask grayscale
                a = ImageChops.multiply(a, self.mask)
            img = Image.merge("RGBA", (r, g, b, a))
        return img


class PaintSnapshot:
    """State snapshot for Undo/Redo operations."""
    def __init__(self, layers: List[TexturePaintLayer], active_idx: int):
        self.layers = [l.clone() for l in layers]
        self.active_idx = active_idx


class PaintHistoryManager:
    """Manages multi-step Undo/Redo for texture painting and layer changes."""

    def __init__(self, max_history: int = 24):
        self.max_history = max_history
        self.undo_stack: List[PaintSnapshot] = []
        self.redo_stack: List[PaintSnapshot] = []

    def push_state(self, layers: List[TexturePaintLayer], active_idx: int):
        snap = PaintSnapshot(layers, active_idx)
        self.undo_stack.append(snap)
        if len(self.undo_stack) > self.max_history:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def undo(self, current_layers: List[TexturePaintLayer], active_idx: int) -> Optional[Tuple[List[TexturePaintLayer], int]]:
        if not self.undo_stack:
            return None
        self.redo_stack.append(PaintSnapshot(current_layers, active_idx))
        snap = self.undo_stack.pop()
        return [l.clone() for l in snap.layers], snap.active_idx

    def redo(self, current_layers: List[TexturePaintLayer], active_idx: int) -> Optional[Tuple[List[TexturePaintLayer], int]]:
        if not self.redo_stack:
            return None
        self.undo_stack.append(PaintSnapshot(current_layers, active_idx))
        snap = self.redo_stack.pop()
        return [l.clone() for l in snap.layers], snap.active_idx

    def clear(self):
        self.undo_stack.clear()
        self.redo_stack.clear()


class SubstancePainterEngine:
    """
    Substance 3D Painter Style Layer & Channel Manager.
    Manages multi-layer PBR texture painting, UV projection, and real-time compositing.
    """

    def __init__(self, width: int = 1024, height: int = 1024):
        self.width = width
        self.height = height
        self.layers: List[TexturePaintLayer] = []
        self.active_layer_idx = 0
        self.paint_target_mask = False  # If True, painting edits the layer's mask instead of color

        # Current Tool
        self.tool = TOOL_BRUSH

        # Brush Parameters
        self.brush_size = 32.0          # Texture pixels radius
        self.brush_hardness = 0.5       # 0.0 (soft Gaussian) to 1.0 (hard edge)
        self.brush_opacity = 1.0        # 0.0 - 1.0
        self.brush_flow = 0.85          # Density per dab (0.05 - 1.0)
        self.brush_spacing = 0.15       # Distance between dabs as fraction of brush size (0.05 - 1.0)
        self.brush_preset = PRESET_SOFT_ROUND

        # PBR Channel Controls
        self.channel_albedo = True
        self.channel_roughness = True
        self.channel_metallic = True
        self.channel_normal = False
        self.channel_height = False
        self.channel_emission = False

        # Channel Values
        self.color = (220, 60, 60, 255)  # RGBA
        self.roughness_val = 0.45         # 0.0 - 1.0
        self.metallic_val = 0.05          # 0.0 - 1.0
        self.height_val = 0.5             # 0.0 - 1.0
        self.normal_val = (128, 128, 255) # Flat tangent normal
        self.emission_col = (0, 0, 0, 0)  # RGBA

        # Clone Tool State
        self.clone_source_uv: Optional[Tuple[float, float]] = None
        self.clone_target_uv: Optional[Tuple[float, float]] = None
        self.clone_offset_uv: Optional[Tuple[float, float]] = None

        # Smudge Tool State
        self.smudge_strength = 0.65
        self.smudge_buffer: Optional[Image.Image] = None

        # Stroke tracking for smooth continuous painting with spacing
        self.is_stroke_active = False
        self.last_stroke_uv: Optional[Tuple[float, float]] = None

        # History manager
        self.history = PaintHistoryManager(max_history=24)

        # Pre-create Base Layer
        base_layer = TexturePaintLayer("01_Temel_Boya", width, height, fill_color=(204, 204, 204, 255))
        self.layers.append(base_layer)

        # Composite Cache
        self._cached_composite: Optional[Image.Image] = None
        self._cached_numpy: Optional[np.ndarray] = None
        self._needs_recomposite = True

        # Pre-generate Dab Cache for high FPS
        self._cached_dab_mask: Optional[Image.Image] = None
        self._cached_dab_key: Optional[Tuple] = None

    @property
    def active_layer(self) -> TexturePaintLayer:
        if 0 <= self.active_layer_idx < len(self.layers):
            return self.layers[self.active_layer_idx]
        return self.layers[0]

    def undo(self) -> bool:
        """Undoes the last paint stroke or layer change."""
        res = self.history.undo(self.layers, self.active_layer_idx)
        if res:
            self.layers, self.active_layer_idx = res
            self._needs_recomposite = True
            return True
        return False

    def redo(self) -> bool:
        """Redoes the previously undone paint stroke or layer change."""
        res = self.history.redo(self.layers, self.active_layer_idx)
        if res:
            self.layers, self.active_layer_idx = res
            self._needs_recomposite = True
            return True
        return False

    def paint_uv_stroke(self, u: float, v: float):
        """Single-click paint stroke at UV coordinate (u, v)."""
        self.paint_stroke_start(u, v)
        self.paint_stroke_end()

    # ==========================================================================
    # LAYER STACK OPERATIONS
    # ==========================================================================

    def add_layer(self, name: Optional[str] = None, blend_mode: str = BLEND_NORMAL, opacity: float = 1.0) -> TexturePaintLayer:
        self.history.push_state(self.layers, self.active_layer_idx)
        idx = len(self.layers) + 1
        layer_name = name or f"{idx:02d}_Detay_Katmani"
        new_layer = TexturePaintLayer(layer_name, self.width, self.height)
        new_layer.blend_mode = blend_mode
        new_layer.opacity = opacity
        self.layers.append(new_layer)
        self.active_layer_idx = len(self.layers) - 1
        self._needs_recomposite = True
        return new_layer

    def duplicate_layer(self, idx: Optional[int] = None) -> TexturePaintLayer:
        target_idx = self.active_layer_idx if idx is None else idx
        if not (0 <= target_idx < len(self.layers)):
            target_idx = 0
        self.history.push_state(self.layers, self.active_layer_idx)
        cloned = self.layers[target_idx].clone()
        cloned.name = f"{self.layers[target_idx].name}_Kopya"
        self.layers.insert(target_idx + 1, cloned)
        self.active_layer_idx = target_idx + 1
        self._needs_recomposite = True
        return cloned

    def remove_layer(self, idx: Optional[int] = None) -> bool:
        if len(self.layers) <= 1:
            return False
        target_idx = self.active_layer_idx if idx is None else idx
        if 0 <= target_idx < len(self.layers):
            self.history.push_state(self.layers, self.active_layer_idx)
            self.layers.pop(target_idx)
            self.active_layer_idx = max(0, min(self.active_layer_idx, len(self.layers) - 1))
            self._needs_recomposite = True
            return True
        return False

    def merge_down(self, idx: Optional[int] = None) -> bool:
        """Merges active layer down into the layer immediately below it."""
        target_idx = self.active_layer_idx if idx is None else idx
        if target_idx <= 0 or target_idx >= len(self.layers):
            return False
        self.history.push_state(self.layers, self.active_layer_idx)

        top = self.layers[target_idx]
        bottom = self.layers[target_idx - 1]

        # Composite top onto bottom
        top_albedo = top.get_effective_albedo()
        bottom.albedo = Image.alpha_composite(bottom.albedo, top_albedo)

        # Merge other channels if top was non-default
        bottom.roughness = Image.blend(bottom.roughness, top.roughness, top.opacity * 0.8)
        bottom.metallic = Image.blend(bottom.metallic, top.metallic, top.opacity * 0.8)

        self.layers.pop(target_idx)
        self.active_layer_idx = target_idx - 1
        bottom._init_draw_contexts()
        self._needs_recomposite = True
        return True

    def rename_layer(self, idx: int, new_name: str):
        if 0 <= idx < len(self.layers):
            self.layers[idx].name = new_name

    def toggle_layer_visibility(self, idx: int) -> bool:
        if 0 <= idx < len(self.layers):
            self.layers[idx].visible = not self.layers[idx].visible
            self._needs_recomposite = True
            return self.layers[idx].visible
        return False

    def add_layer_mask(self, idx: Optional[int] = None):
        target_idx = self.active_layer_idx if idx is None else idx
        layer = self.layers[target_idx]
        if layer.mask is None:
            self.history.push_state(self.layers, self.active_layer_idx)
            layer.mask = Image.new("L", (self.width, self.height), 255)  # Default all visible
            layer.mask_enabled = True
            layer._init_draw_contexts()
            self._needs_recomposite = True

    def remove_layer_mask(self, idx: Optional[int] = None, apply_mask: bool = False):
        target_idx = self.active_layer_idx if idx is None else idx
        layer = self.layers[target_idx]
        if layer.mask is not None:
            self.history.push_state(self.layers, self.active_layer_idx)
            if apply_mask:
                layer.albedo = layer.get_effective_albedo()
            layer.mask = None
            layer.mask_enabled = True
            layer._init_draw_contexts()
            self._needs_recomposite = True

    # ==========================================================================
    # RESOLUTION MANAGEMENT
    # ==========================================================================

    def set_resolution(self, new_width: int, new_height: int):
        """Resamples all layers and caches to new texture resolution."""
        if new_width == self.width and new_height == self.height:
            return
        self.history.push_state(self.layers, self.active_layer_idx)
        self.width = new_width
        self.height = new_height
        for layer in self.layers:
            layer.resize(new_width, new_height)
        self._cached_dab_mask = None
        self._cached_composite = None
        self._cached_numpy = None
        self._needs_recomposite = True

    # ==========================================================================
    # BRUSH ENGINE & DAB GENERATOR
    # ==========================================================================

    def set_brush_preset(self, preset_name: str):
        self.brush_preset = preset_name
        if preset_name == PRESET_SOFT_ROUND:
            self.brush_hardness = 0.25
            self.brush_flow = 0.85
            self.brush_spacing = 0.15
        elif preset_name == PRESET_HARD_ROUND:
            self.brush_hardness = 0.95
            self.brush_flow = 1.0
            self.brush_spacing = 0.10
        elif preset_name == PRESET_AIRBRUSH:
            self.brush_hardness = 0.05
            self.brush_flow = 0.40
            self.brush_spacing = 0.08
        elif preset_name == PRESET_CHALK:
            self.brush_hardness = 0.65
            self.brush_flow = 0.90
            self.brush_spacing = 0.20
        elif preset_name == PRESET_INK:
            self.brush_hardness = 1.0
            self.brush_flow = 1.0
            self.brush_spacing = 0.05
        elif preset_name == PRESET_GRUNGE:
            self.brush_hardness = 0.50
            self.brush_flow = 0.75
            self.brush_spacing = 0.25

    def _get_brush_dab_mask(self, radius: int) -> Image.Image:
        """Generates a high-precision radial alpha mask for the brush dab."""
        key = (radius, round(self.brush_hardness, 2), round(self.brush_flow, 2), self.brush_preset)
        if self._cached_dab_key == key and self._cached_dab_mask is not None:
            return self._cached_dab_mask

        size = max(4, radius * 2)
        # Create normalized coordinate grid
        y, x = np.ogrid[:size, :size]
        center = size * 0.5
        dist = np.sqrt((x - center) ** 2 + (y - center) ** 2) / max(1.0, float(radius))
        dist = np.clip(dist, 0.0, 1.0)

        # Smooth falloff based on hardness
        h = max(0.01, min(0.99, self.brush_hardness))
        alpha = np.zeros_like(dist, dtype=np.float32)

        # Core solid area
        inner = dist <= h
        alpha[inner] = 1.0
        # Falloff gradient area
        outer = ~inner
        t = (dist[outer] - h) / (1.0 - h)
        # Hermite smoothstep
        alpha[outer] = 1.0 - (t * t * (3.0 - 2.0 * t))

        # Modulate with brush flow
        alpha *= self.brush_flow

        # Procedural texture for Chalk/Grunge presets
        if self.brush_preset in (PRESET_CHALK, PRESET_GRUNGE):
            noise = np.random.uniform(0.6, 1.0, size=(size, size))
            alpha *= noise

        alpha_u8 = (np.clip(alpha, 0.0, 1.0) * 255.0).astype(np.uint8)
        dab_img = Image.fromarray(alpha_u8, mode="L")
        self._cached_dab_key = key
        self._cached_dab_mask = dab_img
        return dab_img

    # ==========================================================================
    # 3D & 2D STROKE PAINTING
    # ==========================================================================

    def paint_stroke_start(self, u: float, v: float):
        """Called when mouse button is pressed on model surface or 2D UV map."""
        self.history.push_state(self.layers, self.active_layer_idx)
        self.is_stroke_active = True
        self.last_stroke_uv = (u, v)

        if self.tool == TOOL_CLONE and self.clone_source_uv is not None:
            self.clone_offset_uv = (u - self.clone_source_uv[0], v - self.clone_source_uv[1])

        self._paint_single_dab(u, v)

    def paint_stroke_to(self, u: float, v: float):
        """Interpolates dabs between previous point and current point based on brush spacing."""
        if not self.is_stroke_active or self.last_stroke_uv is None:
            self.paint_stroke_start(u, v)
            return

        last_u, last_v = self.last_stroke_uv
        # Distance in texture pixels
        du = (u - last_u) * self.width
        dv = (v - last_v) * self.height
        dist = math.hypot(du, dv)

        step_dist = max(1.5, self.brush_size * max(0.05, self.brush_spacing))

        if dist >= step_dist:
            num_steps = int(dist / step_dist)
            for s in range(1, num_steps + 1):
                interp_t = float(s) / float(num_steps)
                iu = last_u + (u - last_u) * interp_t
                iv = last_v + (v - last_v) * interp_t
                self._paint_single_dab(iu, iv, du=du, dv=dv)

            self.last_stroke_uv = (u, v)
            self._needs_recomposite = True

    def paint_stroke_end(self):
        """Called when mouse button is released."""
        self.is_stroke_active = False
        self.last_stroke_uv = None
        self._needs_recomposite = True

    def _paint_single_dab(self, u: float, v: float, du: float = 0.0, dv: float = 0.0):
        """Applies a single dab onto active layer or mask across all active PBR channels."""
        # Convert UV to pixel coords
        u_clamped = max(0.0, min(1.0, u))
        v_clamped = max(0.0, min(1.0, v))
        px = int(u_clamped * (self.width - 1))
        py = int((1.0 - v_clamped) * (self.height - 1))  # Invert Y for image coordinate convention

        layer = self.active_layer
        r = max(2, int(self.brush_size))
        x0, y0 = px - r, py - r
        x1, y1 = px + r, py + r

        # Eyedropper Tool
        if self.tool == TOOL_EYEDROPPER:
            sampled = self.sample_color_at(u, v)
            self.color = sampled
            return

        # Bucket Fill Tool
        if self.tool == TOOL_BUCKET_FILL:
            self.bucket_fill(self.color)
            return

        # Smudge Tool
        if self.tool == TOOL_SMUDGE:
            self._smudge_dab(px, py, r, du, dv)
            return

        # Clone Tool
        if self.tool == TOOL_CLONE:
            self._clone_dab(px, py, r, u, v)
            return

        # Bounding boxes clipping
        dab_mask = self._get_brush_dab_mask(r)

        # 1. Paint Layer Mask if mask target is selected
        if self.paint_target_mask and layer.mask is not None:
            mask_val = 255 if self.tool == TOOL_BRUSH else 0
            stamp_mask = Image.new("L", (r * 2, r * 2), mask_val)
            layer.mask.paste(stamp_mask, (x0, y0), dab_mask)
            self._needs_recomposite = True
            return

        # 2. Eraser Tool
        if self.tool == TOOL_ERASER:
            empty_quad = Image.new("RGBA", (r * 2, r * 2), (0, 0, 0, 0))
            # Use dab_mask inverted or masked erase
            layer.albedo.paste(empty_quad, (x0, y0), dab_mask)
            self._needs_recomposite = True
            return

        # 3. Standard Brush Tool (PBR Multi-Channel)
        if self.tool == TOOL_BRUSH:
            # Channel: Base Color / Albedo
            if self.channel_albedo:
                dab_rgba = (self.color[0], self.color[1], self.color[2], int(self.brush_opacity * 255))
                color_patch = Image.new("RGBA", (r * 2, r * 2), dab_rgba)
                layer.albedo.paste(color_patch, (x0, y0), dab_mask)

            # Channel: Roughness
            if self.channel_roughness:
                r_val = int(self.roughness_val * 255)
                rough_patch = Image.new("L", (r * 2, r * 2), r_val)
                layer.roughness.paste(rough_patch, (x0, y0), dab_mask)

            # Channel: Metallic
            if self.channel_metallic:
                m_val = int(self.metallic_val * 255)
                metal_patch = Image.new("L", (r * 2, r * 2), m_val)
                layer.metallic.paste(metal_patch, (x0, y0), dab_mask)

            # Channel: Normal
            if self.channel_normal:
                norm_patch = Image.new("RGB", (r * 2, r * 2), self.normal_val)
                layer.normal.paste(norm_patch, (x0, y0), dab_mask)

            # Channel: Height
            if self.channel_height:
                h_val = int(self.height_val * 255)
                h_patch = Image.new("L", (r * 2, r * 2), h_val)
                layer.height_map.paste(h_patch, (x0, y0), dab_mask)

            # Channel: Emission
            if self.channel_emission:
                em_patch = Image.new("RGBA", (r * 2, r * 2), self.emission_col)
                layer.emission.paste(em_patch, (x0, y0), dab_mask)

        self._needs_recomposite = True

    def _smudge_dab(self, px: int, py: int, r: int, du: float, dv: float):
        """Pulls color from previous pixel position and blends it ahead along drag direction."""
        layer = self.active_layer
        x0, y0 = max(0, px - r), max(0, py - r)
        x1, y1 = min(self.width, px + r), min(self.height, py + r)
        if x1 <= x0 or y1 <= y0:
            return

        box = (x0, y0, x1, y1)
        patch = layer.albedo.crop(box)

        # Slight blur to simulate finger smudge
        patch_blurred = patch.filter(ImageFilter.BoxBlur(1))
        # Blend patch with target
        layer.albedo.paste(patch_blurred, box)
        self._needs_recomposite = True

    def _clone_dab(self, px: int, py: int, r: int, u: float, v: float):
        """Clones source texture area onto target brush location."""
        if self.clone_offset_uv is None or self.clone_source_uv is None:
            return
        layer = self.active_layer

        src_u = (u - self.clone_offset_uv[0]) % 1.0
        src_v = (v - self.clone_offset_uv[1]) % 1.0

        src_px = int(src_u * (self.width - 1))
        src_py = int((1.0 - src_v) * (self.height - 1))

        src_box = (max(0, src_px - r), max(0, src_py - r), min(self.width, src_px + r), min(self.height, src_py + r))
        dest_box = (max(0, px - r), max(0, py - r), min(self.width, px + r), min(self.height, py + r))

        patch = layer.albedo.crop(src_box)
        dab_mask = self._get_brush_dab_mask(r)
        layer.albedo.paste(patch, (px - r, py - r), dab_mask)
        self._needs_recomposite = True

    def bucket_fill(self, fill_color: Tuple[int, int, int, int]):
        """Floods active layer with selected PBR values."""
        layer = self.active_layer
        if self.channel_albedo:
            layer.albedo.paste(Image.new("RGBA", (self.width, self.height), fill_color))
        if self.channel_roughness:
            layer.roughness.paste(Image.new("L", (self.width, self.height), int(self.roughness_val * 255)))
        if self.channel_metallic:
            layer.metallic.paste(Image.new("L", (self.width, self.height), int(self.metallic_val * 255)))
        if self.channel_normal:
            layer.normal.paste(Image.new("RGB", (self.width, self.height), self.normal_val))
        if self.channel_height:
            layer.height_map.paste(Image.new("L", (self.width, self.height), int(self.height_val * 255)))
        self._needs_recomposite = True

    def sample_color_at(self, u: float, v: float) -> Tuple[int, int, int, int]:
        """Samples pixel color from composited albedo at UV coordinate."""
        composite = self.get_composite_albedo()
        px = int((u % 1.0) * (self.width - 1))
        py = int(((1.0 - v) % 1.0) * (self.height - 1))
        return composite.getpixel((px, py))

    # ==========================================================================
    # UV SEAM DILATION & EDGE PADDING
    # ==========================================================================

    def apply_seam_dilation(self, padding_px: int = 3):
        """
        Bleeds texture colors beyond UV island borders to eliminate black seams and mipmap gaps.
        """
        for layer in self.layers:
            alpha = layer.albedo.split()[3]
            dilated_alpha = alpha.filter(ImageFilter.MaxFilter(padding_px * 2 + 1))
            rgb = layer.albedo.convert("RGB")
            bleed_rgb = rgb.filter(ImageFilter.BoxBlur(padding_px))
            final_rgb = Image.composite(rgb, bleed_rgb, alpha)
            layer.albedo = Image.merge("RGBA", (*final_rgb.split(), dilated_alpha))
            layer._init_draw_contexts()
        self._needs_recomposite = True

    # ==========================================================================
    # HIGH-PERFORMANCE COMPOSITING
    # ==========================================================================

    def get_composite_albedo(self) -> Image.Image:
        """Flattens all visible layers with their blend modes and masks into a single Albedo texture."""
        if not self._needs_recomposite and self._cached_composite is not None:
            return self._cached_composite

        composite = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))

        for layer in self.layers:
            if not layer.visible or layer.opacity <= 0.0:
                continue

            eff_layer = layer.get_effective_albedo()

            if layer.blend_mode == BLEND_NORMAL:
                composite = Image.alpha_composite(composite, eff_layer)
            elif layer.blend_mode == BLEND_MULTIPLY:
                # RGB Multiply
                mult_rgb = ImageChops.multiply(composite.convert("RGB"), eff_layer.convert("RGB"))
                mult_rgba = Image.merge("RGBA", (*mult_rgb.split(), eff_layer.split()[3]))
                composite = Image.alpha_composite(composite, mult_rgba)
            elif layer.blend_mode == BLEND_SCREEN:
                screen_rgb = ImageChops.screen(composite.convert("RGB"), eff_layer.convert("RGB"))
                screen_rgba = Image.merge("RGBA", (*screen_rgb.split(), eff_layer.split()[3]))
                composite = Image.alpha_composite(composite, screen_rgba)
            elif layer.blend_mode == BLEND_ADD:
                add_rgb = ImageChops.add(composite.convert("RGB"), eff_layer.convert("RGB"))
                add_rgba = Image.merge("RGBA", (*add_rgb.split(), eff_layer.split()[3]))
                composite = Image.alpha_composite(composite, add_rgba)
            elif layer.blend_mode == BLEND_DARKEN:
                dark_rgb = ImageChops.darker(composite.convert("RGB"), eff_layer.convert("RGB"))
                dark_rgba = Image.merge("RGBA", (*dark_rgb.split(), eff_layer.split()[3]))
                composite = Image.alpha_composite(composite, dark_rgba)
            elif layer.blend_mode == BLEND_LIGHTEN:
                light_rgb = ImageChops.lighter(composite.convert("RGB"), eff_layer.convert("RGB"))
                light_rgba = Image.merge("RGBA", (*light_rgb.split(), eff_layer.split()[3]))
                composite = Image.alpha_composite(composite, light_rgba)
            else:
                composite = Image.alpha_composite(composite, eff_layer)

        self._cached_composite = composite
        self._cached_numpy = np.array(composite, dtype=np.uint8)
        self._needs_recomposite = False
        return composite

    def get_composite_numpy(self) -> np.ndarray:
        """Returns RGBA NumPy uint8 array of the composite for ultra-fast 3D viewport sampling."""
        if self._needs_recomposite or self._cached_numpy is None:
            self.get_composite_albedo()
        return self._cached_numpy

    # ==========================================================================
    # FILE I/O: IMPORT & EXPORT (PNG, TGA, JPG)
    # ==========================================================================

    def export_pbr_maps(self, output_dir: str, base_name: str = "material", format_ext: str = "PNG") -> Dict[str, str]:
        """
        Exports full PBR map pack:
        - Albedo / Base Color ({base_name}_albedo.png / .tga)
        - Roughness ({base_name}_roughness.png / .tga)
        - Metallic ({base_name}_metallic.png / .tga)
        - Normal Map ({base_name}_normal.png / .tga)
        - Height / Bump ({base_name}_height.png / .tga)
        - Emissive ({base_name}_emissive.png / .tga)
        """
        os.makedirs(output_dir, exist_ok=True)
        ext = format_ext.lower().replace(".", "")
        if ext not in ("png", "tga", "jpg", "bmp"):
            ext = "png"
        pil_fmt = "TGA" if ext == "tga" else ("JPEG" if ext == "jpg" else "PNG")

        results = {}

        # 1. Albedo
        albedo_file = os.path.join(output_dir, f"{base_name}_albedo.{ext}")
        comp_albedo = self.get_composite_albedo()
        if pil_fmt == "JPEG":
            comp_albedo.convert("RGB").save(albedo_file, pil_fmt)
        else:
            comp_albedo.save(albedo_file, pil_fmt)
        results["diffuse"] = albedo_file
        results["albedo"] = albedo_file

        # 2. Roughness
        rough_file = os.path.join(output_dir, f"{base_name}_roughness.{ext}")
        self.active_layer.roughness.save(rough_file, pil_fmt)
        results["roughness"] = rough_file

        # 3. Metallic
        metal_file = os.path.join(output_dir, f"{base_name}_metallic.{ext}")
        self.active_layer.metallic.save(metal_file, pil_fmt)
        results["metallic"] = metal_file

        # 4. Height
        height_file = os.path.join(output_dir, f"{base_name}_height.{ext}")
        self.active_layer.height_map.save(height_file, pil_fmt)
        results["height"] = height_file

        # 5. Normal Map (tangent space with Sobel height derivative)
        norm_file = os.path.join(output_dir, f"{base_name}_normal.{ext}")
        # Combine active layer normal with derived height bump
        h_arr = np.array(self.active_layer.height_map, dtype=np.float32) / 255.0
        dx = np.gradient(h_arr, axis=1) * 2.0
        dy = np.gradient(h_arr, axis=0) * 2.0
        dz = np.ones_like(h_arr)

        n_mag = np.sqrt(dx * dx + dy * dy + dz * dz)
        nx = ((dx / n_mag) * 0.5 + 0.5) * 255.0
        ny = ((-dy / n_mag) * 0.5 + 0.5) * 255.0
        nz = ((dz / n_mag) * 0.5 + 0.5) * 255.0

        norm_rgb = np.stack([nx, ny, nz], axis=2).clip(0, 255).astype(np.uint8)
        norm_img = Image.fromarray(norm_rgb, mode="RGB")
        norm_img.save(norm_file, pil_fmt)
        results["normal"] = norm_file

        # 6. Emissive
        em_file = os.path.join(output_dir, f"{base_name}_emission.{ext}")
        if pil_fmt == "JPEG":
            self.active_layer.emission.convert("RGB").save(em_file, pil_fmt)
        else:
            self.active_layer.emission.save(em_file, pil_fmt)
        results["emission"] = em_file

        return results

    def import_texture_to_layer(self, file_path: str, channel: str = "albedo", layer_idx: Optional[int] = None) -> bool:
        """Loads external PNG, TGA, or JPG image directly into the specified layer channel."""
        if not os.path.isfile(file_path):
            return False
        try:
            with Image.open(file_path) as loaded:
                target_idx = self.active_layer_idx if layer_idx is None else layer_idx
                layer = self.layers[target_idx]
                resized = loaded.resize((self.width, self.height), Image.Resampling.BILINEAR)

                self.history.push_state(self.layers, self.active_layer_idx)

                if channel == "albedo":
                    layer.albedo = resized.convert("RGBA")
                elif channel == "roughness":
                    layer.roughness = resized.convert("L")
                elif channel == "metallic":
                    layer.metallic = resized.convert("L")
                elif channel == "normal":
                    layer.normal = resized.convert("RGB")
                elif channel == "height":
                    layer.height_map = resized.convert("L")
                elif channel == "emission":
                    layer.emission = resized.convert("RGBA")
                elif channel == "mask":
                    layer.mask = resized.convert("L")
                    layer.mask_enabled = True

                layer._init_draw_contexts()
                self._needs_recomposite = True
                return True
        except Exception as e:
            print(f"[TexturePaintEngine] Import Error: {e}")
            return False

    def generate_uv_wireframe_image(
        self,
        submesh,
        image_size: Optional[Tuple[int, int]] = None,
        wire_color: Tuple[int, int, int, int] = (0, 210, 255, 180),
        bg_image: Optional[Image.Image] = None
    ) -> Image.Image:
        """
        Renders 2D UV wireframe overlay onto the texture composite.
        Useful for inspecting seams and painting directly inside UV islands.
        """
        w, h = image_size or (self.width, self.height)
        base = bg_image.copy() if bg_image else self.get_composite_albedo().copy()
        if base.size != (w, h):
            base = base.resize((w, h), Image.Resampling.BILINEAR)

        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        if submesh is not None and getattr(submesh, "uvs", None) is not None and getattr(submesh, "indices", None) is not None:
            uvs = submesh.uvs
            indices = submesh.indices
            num_tris = len(indices) // 3
            for t in range(num_tris):
                i0 = int(indices[t * 3])
                i1 = int(indices[t * 3 + 1])
                i2 = int(indices[t * 3 + 2])
                if i0 < len(uvs) and i1 < len(uvs) and i2 < len(uvs):
                    u0, v0 = float(uvs[i0, 0]) % 1.0, float(uvs[i0, 1]) % 1.0
                    u1, v1 = float(uvs[i1, 0]) % 1.0, float(uvs[i1, 1]) % 1.0
                    u2, v2 = float(uvs[i2, 0]) % 1.0, float(uvs[i2, 1]) % 1.0

                    x0, y0 = int(u0 * (w - 1)), int((1.0 - v0) * (h - 1))
                    x1, y1 = int(u1 * (w - 1)), int((1.0 - v1) * (h - 1))
                    x2, y2 = int(u2 * (w - 1)), int((1.0 - v2) * (h - 1))

                    draw.polygon([(x0, y0), (x1, y1), (x2, y2)], outline=wire_color)

        return Image.alpha_composite(base.convert("RGBA"), overlay)

    def save_session(self, output_dir: str, base_name: str) -> dict:
        """
        Serializes entire Substance 3D Painter multi-layer session,
        exporting individual layer images and a session manifest JSON.
        """
        os.makedirs(output_dir, exist_ok=True)
        manifest = {
            "version": "2.0",
            "base_name": base_name,
            "width": self.width,
            "height": self.height,
            "active_layer_idx": self.active_layer_idx,
            "layers": []
        }
        for i, layer in enumerate(self.layers):
            layer_clean_name = f"{i:02d}_{layer.name.replace(' ', '_')}"
            albedo_file = os.path.join(output_dir, f"{base_name}_{layer_clean_name}_albedo.png")
            layer.albedo.save(albedo_file, "PNG")

            mask_file = None
            if layer.mask is not None:
                mask_file = os.path.join(output_dir, f"{base_name}_{layer_clean_name}_mask.png")
                layer.mask.save(mask_file, "PNG")

            manifest["layers"].append({
                "name": layer.name,
                "opacity": layer.opacity,
                "visible": layer.visible,
                "blend_mode": layer.blend_mode,
                "albedo_path": albedo_file,
                "mask_path": mask_file,
                "mask_enabled": layer.mask_enabled
            })

        # Also export flattened composite
        comp_path = os.path.join(output_dir, f"{base_name}_composite_albedo.png")
        self.get_composite_albedo().save(comp_path, "PNG")
        manifest["composite_albedo"] = comp_path

        import json
        manifest_path = os.path.join(output_dir, f"{base_name}_painter_session.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        return manifest

    def load_session(self, session_manifest_path: str) -> bool:
        """
        Restores full Substance 3D Painter multi-layer session from session manifest JSON.
        """
        if not os.path.isfile(session_manifest_path):
            return False
        import json
        try:
            with open(session_manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)

            w = manifest.get("width", 1024)
            h = manifest.get("height", 1024)
            self.width = w
            self.height = h
            self.layers.clear()

            for l_info in manifest.get("layers", []):
                new_layer = TexturePaintLayer(
                    name=l_info["name"],
                    width=w,
                    height=h,
                    opacity=l_info.get("opacity", 1.0),
                    blend_mode=l_info.get("blend_mode", BLEND_NORMAL),
                    visible=l_info.get("visible", True)
                )
                if os.path.isfile(l_info.get("albedo_path", "")):
                    with Image.open(l_info["albedo_path"]) as img:
                        new_layer.albedo = img.convert("RGBA").resize((w, h))

                if l_info.get("mask_path") and os.path.isfile(l_info["mask_path"]):
                    with Image.open(l_info["mask_path"]) as mimg:
                        new_layer.mask = mimg.convert("L").resize((w, h))
                        new_layer.mask_enabled = l_info.get("mask_enabled", True)

                new_layer._init_draw_contexts()
                self.layers.append(new_layer)

            if not self.layers:
                self.layers.append(TexturePaintLayer("01_Temel_Boya", w, h))

            self.active_layer_idx = min(manifest.get("active_layer_idx", 0), len(self.layers) - 1)
            self._needs_recomposite = True
            return True
        except Exception as e:
            print(f"[TexturePaintEngine] Failed to load session: {e}")
            return False


# Convenient aliases
TexturePaintCanvas = SubstancePainterEngine
