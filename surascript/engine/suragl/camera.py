"""
SuraGL 3D Camera & MVP Matrix Mathematics.
Provides hardware-accelerated 4x4 matrix calculations (Model, View, Projection)
and smooth 3D camera controllers (First-person, Orbit, and Free-fly).
"""

import math
import numpy as np
from typing import Tuple, Optional


def normalize(v: np.ndarray) -> np.ndarray:
    """Safely normalizes a 3D vector."""
    norm = np.linalg.norm(v)
    if norm < 1e-7:
        return np.array([0.0, 0.0, 0.0], dtype=np.float32)
    return (v / norm).astype(np.float32)


def matrix_look_at(eye: np.ndarray, target: np.ndarray, up: np.ndarray) -> np.ndarray:
    """
    Constructs a 4x4 View Matrix looking from `eye` towards `target` with `up` reference.
    Standard Right-Handed coordinate system.
    """
    f = normalize(target - eye)
    s = normalize(np.cross(f, normalize(up)))
    u = np.cross(s, f)

    m = np.identity(4, dtype=np.float32)
    m[0, 0:3] = s
    m[1, 0:3] = u
    m[2, 0:3] = -f
    m[0, 3] = -np.dot(s, eye)
    m[1, 3] = -np.dot(u, eye)
    m[2, 3] = np.dot(f, eye)
    return m


def matrix_perspective(fov_deg: float, aspect_ratio: float, near: float, far: float) -> np.ndarray:
    """
    Constructs a 4x4 Perspective Projection Matrix.
    """
    f = 1.0 / math.tan(math.radians(fov_deg) / 2.0)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = f / aspect_ratio
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def matrix_translation(x: float, y: float, z: float) -> np.ndarray:
    """Constructs a 4x4 Translation Matrix."""
    m = np.identity(4, dtype=np.float32)
    m[0, 3] = x
    m[1, 3] = y
    m[2, 3] = z
    return m


def matrix_scale(sx: float, sy: float, sz: float) -> np.ndarray:
    """Constructs a 4x4 Scale Matrix."""
    m = np.identity(4, dtype=np.float32)
    m[0, 0] = sx
    m[1, 1] = sy
    m[2, 2] = sz
    return m


class Camera3D:
    """
    3D Camera with 6DOF orientation, View/Projection matrix synthesis,
    and raymarching ray generation.
    """

    def __init__(
        self,
        position: Tuple[float, float, float] = (0.0, 1.5, 4.0),
        pitch: float = -5.0,
        yaw: float = -90.0,
        fov: float = 60.0,
        aspect_ratio: float = 16.0 / 9.0,
        near: float = 0.1,
        far: float = 100.0
    ):
        self.position = np.array(position, dtype=np.float32)
        self.pitch = pitch
        self.yaw = yaw
        self.fov = fov
        self.aspect_ratio = aspect_ratio
        self.near = near
        self.far = far

        self.front = np.array([0.0, 0.0, -1.0], dtype=np.float32)
        self.right = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        self.up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        self.world_up = np.array([0.0, 1.0, 0.0], dtype=np.float32)

        self.movement_speed = 3.5
        self.mouse_sensitivity = 0.15

        self.update_vectors()

    def update_vectors(self):
        """Calculates front, right, and up vectors from pitch and yaw."""
        yaw_rad = math.radians(self.yaw)
        pitch_rad = math.radians(self.pitch)

        front = np.array([
            math.cos(yaw_rad) * math.cos(pitch_rad),
            math.sin(pitch_rad),
            math.sin(yaw_rad) * math.cos(pitch_rad)
        ], dtype=np.float32)

        self.front = normalize(front)
        self.right = normalize(np.cross(self.front, self.world_up))
        self.up = normalize(np.cross(self.right, self.front))

    def rotate(self, dx: float, dy: float, constrain_pitch: bool = True):
        """Applies mouse delta angles."""
        self.yaw += dx * self.mouse_sensitivity
        self.pitch += dy * self.mouse_sensitivity

        if constrain_pitch:
            self.pitch = max(-89.0, min(89.0, self.pitch))

        self.update_vectors()

    def move_forward(self, delta_time: float, factor: float = 1.0):
        self.position += self.front * (self.movement_speed * factor * delta_time)

    def move_backward(self, delta_time: float, factor: float = 1.0):
        self.position -= self.front * (self.movement_speed * factor * delta_time)

    def move_left(self, delta_time: float, factor: float = 1.0):
        self.position -= self.right * (self.movement_speed * factor * delta_time)

    def move_right(self, delta_time: float, factor: float = 1.0):
        self.position += self.right * (self.movement_speed * factor * delta_time)

    def move_up(self, delta_time: float, factor: float = 1.0):
        self.position += self.world_up * (self.movement_speed * factor * delta_time)

    def move_down(self, delta_time: float, factor: float = 1.0):
        self.position -= self.world_up * (self.movement_speed * factor * delta_time)

    def get_view_matrix(self) -> np.ndarray:
        """Returns 4x4 View Matrix."""
        return matrix_look_at(self.position, self.position + self.front, self.up)

    def get_projection_matrix(self) -> np.ndarray:
        """Returns 4x4 Perspective Projection Matrix."""
        return matrix_perspective(self.fov, self.aspect_ratio, self.near, self.far)

    def set_aspect_ratio(self, width: int, height: int):
        if height > 0:
            self.aspect_ratio = float(width) / float(height)
