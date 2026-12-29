"""
SuraGL Dynamic Lighting, PBR Material, and Environment System.
Manages Point Lights, Directional Sun, VXGI indirect bounce approximations,
and provides uniform data packing for GLSL deferred shading.
"""

import math
import random
from typing import List, Tuple, Optional
import numpy as np


class PointLight:
    """Dynamic Point Light with PBR inverse-square attenuation and torch flicker."""

    def __init__(
        self,
        light_id: str,
        position: Tuple[float, float, float],
        color: Tuple[float, float, float] = (1.0, 0.7, 0.3),
        intensity: float = 3.5,
        radius: float = 12.0,
        flicker: bool = False
    ):
        self.light_id = light_id
        self.base_position = np.array(position, dtype=np.float32)
        self.position = np.array(position, dtype=np.float32)
        self.base_color = np.array(color, dtype=np.float32)
        self.color = np.array(color, dtype=np.float32)
        self.base_intensity = float(intensity)
        self.intensity = float(intensity)
        self.radius = float(radius)
        self.flicker = flicker
        self._flicker_phase = random.random() * 100.0

    def update(self, time_sec: float, dt: float):
        """Simulates realistic torch/crystal flicker and micro-movement."""
        if not self.flicker:
            return

        # Micro torch wobble
        wobble_x = math.sin(time_sec * 8.0 + self._flicker_phase) * 0.03
        wobble_z = math.cos(time_sec * 6.5 + self._flicker_phase) * 0.03
        self.position[0] = self.base_position[0] + wobble_x
        self.position[2] = self.base_position[2] + wobble_z

        # Micro intensity jitter
        jitter = (
            math.sin(time_sec * 14.0 + self._flicker_phase) * 0.12 +
            math.cos(time_sec * 27.0 + self._flicker_phase) * 0.08
        )
        self.intensity = max(0.2, self.base_intensity * (1.0 + jitter))


class DirectionalLight:
    """Directional Sunlight / Moonlight for atmospheric lighting."""

    def __init__(
        self,
        direction: Tuple[float, float, float] = (0.45, -0.65, 0.60),
        color: Tuple[float, float, float] = (1.0, 0.94, 0.82),
        intensity: float = 2.4
    ):
        norm = math.sqrt(sum(x * x for x in direction)) or 1.0
        self.direction = np.array([x / norm for x in direction], dtype=np.float32)
        self.color = np.array(color, dtype=np.float32)
        self.intensity = float(intensity)


class LightingEnvironment:
    """Container for scene illumination, ambient global bounce, and PBR lights."""

    def __init__(self):
        # Soft, eye-friendly daylight ambient sky light and warm ground bounce
        self.ambient_color = np.array([0.38, 0.44, 0.52], dtype=np.float32)
        self.ambient_intensity = 0.85
        # VXGI indirect bounce color (warm meadow & earth bounce)
        self.vxgi_bounce_color = np.array([0.28, 0.26, 0.20], dtype=np.float32)
        self.sun = DirectionalLight()
        self.point_lights: List[PointLight] = []

    def add_point_light(self, light: PointLight):
        self.point_lights.append(light)

    def remove_point_light(self, light_id: str):
        self.point_lights = [l for l in self.point_lights if l.light_id != light_id]

    def clear_lights(self):
        self.point_lights.clear()

    def update(self, time_sec: float, dt: float):
        for light in self.point_lights:
            light.update(time_sec, dt)

    def pack_uniform_data(self, max_lights: int = 16) -> Tuple[np.ndarray, np.ndarray, np.ndarray, int]:
        """
        Packs light data into contiguous numpy arrays for GLSL uniform arrays:
        - positions: (max_lights, 3)
        - colors_intensity: (max_lights, 4) -> RGB + Intensity
        - radii: (max_lights,)
        """
        count = min(len(self.point_lights), max_lights)
        pos_array = np.zeros((max_lights, 3), dtype=np.float32)
        col_array = np.zeros((max_lights, 4), dtype=np.float32)
        rad_array = np.zeros((max_lights,), dtype=np.float32)

        for i in range(count):
            l = self.point_lights[i]
            pos_array[i] = l.position
            col_array[i, 0:3] = l.color
            col_array[i, 3] = l.intensity
            rad_array[i] = l.radius

        return pos_array, col_array, rad_array, count
