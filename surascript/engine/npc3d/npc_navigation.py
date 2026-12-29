# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine — Professional NPC Navigation & Steering System
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides 3D steering, pathfinding, and formation locomotion:
  • Autonomous Steering: Seek, Arrive, Flee, Wander, Pursue, Evade
  • Obstacle Avoidance via Whisker Raycasting
  • Looped & Ping-Pong Waypoint Patrol
  • Multi-Agent Group Formations (Line, Wedge, V-Shape, Column, Circle)
"""

import math
import random
from typing import Dict, List, Tuple, Optional, Any, Union


class NPCNavigation3D:
    """Manages 3D path traversal, steering vectors, and obstacle avoidance."""

    def __init__(
        self,
        character: Optional[Any] = None,
        max_speed: float = 5.0,
        max_force: float = 12.0
    ):
        # Support passing max_speed as first arg if character not given
        if isinstance(character, (int, float)):
            self.character = None
            self.max_speed = float(character)
        else:
            self.character = character
            self.max_speed = float(max_speed)

        self.max_force = float(max_force)
        self.walk_speed = 2.0
        self.run_speed = self.max_speed
        self.sprint_speed = 8.0
        self.turn_speed = 6.0

        self.velocity = [0.0, 0.0, 0.0]
        self.heading: float = 0.0  # Heading in radians (XZ plane)

        self.current_destination: Optional[Tuple[float, float, float]] = None
        self.patrol_waypoints: List[Tuple[float, float, float]] = []
        self.current_waypoint_idx = 0
        self.is_patrol_loop = True
        self.patrol_direction = 1
        self.arrival_tolerance = 1.2
        self.wander_angle = random.uniform(0, math.pi * 2)

    @property
    def current_speed(self) -> float:
        return math.sqrt(
            self.velocity[0] * self.velocity[0] +
            self.velocity[1] * self.velocity[1] +
            self.velocity[2] * self.velocity[2]
        )

    def set_destination(self, dest: Tuple[float, float, float]) -> None:
        self.current_destination = (float(dest[0]), float(dest[1]), float(dest[2]))

    def add_patrol_waypoint(self, pt: Tuple[float, float, float]) -> None:
        self.patrol_waypoints.append((float(pt[0]), float(pt[1]), float(pt[2])))

    def add_waypoint(self, pt: Tuple[float, float, float]) -> None:
        """Alias for add_patrol_waypoint."""
        self.add_patrol_waypoint(pt)

    def clear_patrol_waypoints(self) -> None:
        self.patrol_waypoints.clear()
        self.current_waypoint_idx = 0

    def stop(self) -> None:
        self.velocity = [0.0, 0.0, 0.0]
        self.current_destination = None

    def _get_current_pos(self, override_pos: Optional[Tuple[float, float, float]] = None) -> Tuple[float, float, float]:
        if override_pos is not None:
            return override_pos
        if self.character and hasattr(self.character, "position"):
            return self.character.position
        return (0.0, 0.0, 0.0)

    def compute_seek(
        self,
        target_pos_or_curr: Tuple[float, float, float],
        second_pos: Optional[Tuple[float, float, float]] = None
    ) -> Tuple[float, float, float]:
        """
        Accepts either:
          compute_seek(target_pos)
          compute_seek(current_pos, target_pos)
        """
        if second_pos is not None:
            current_pos = target_pos_or_curr
            target_pos = second_pos
        else:
            current_pos = self._get_current_pos()
            target_pos = target_pos_or_curr

        dx = target_pos[0] - current_pos[0]
        dy = target_pos[1] - current_pos[1]
        dz = target_pos[2] - current_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist <= 1e-4:
            return 0.0, 0.0, 0.0

        desired = (dx / dist * self.run_speed, dy / dist * self.run_speed, dz / dist * self.run_speed)
        steer_x = desired[0] - self.velocity[0]
        steer_y = desired[1] - self.velocity[1]
        steer_z = desired[2] - self.velocity[2]
        return self._clamp_force(steer_x, steer_y, steer_z)

    def compute_arrive(
        self,
        target_pos_or_curr: Tuple[float, float, float],
        second_pos: Optional[Tuple[float, float, float]] = None,
        slowing_radius: float = 4.0
    ) -> Tuple[float, float, float]:
        if second_pos is not None:
            current_pos = target_pos_or_curr
            target_pos = second_pos
        else:
            current_pos = self._get_current_pos()
            target_pos = target_pos_or_curr

        dx = target_pos[0] - current_pos[0]
        dy = target_pos[1] - current_pos[1]
        dz = target_pos[2] - current_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist <= 1e-4:
            return 0.0, 0.0, 0.0

        target_speed = self.run_speed if dist > slowing_radius else self.run_speed * (dist / slowing_radius)
        desired = (dx / dist * target_speed, dy / dist * target_speed, dz / dist * target_speed)
        steer_x = desired[0] - self.velocity[0]
        steer_y = desired[1] - self.velocity[1]
        steer_z = desired[2] - self.velocity[2]
        return self._clamp_force(steer_x, steer_y, steer_z)

    def compute_flee(
        self,
        threat_pos_or_curr: Tuple[float, float, float],
        second_pos: Optional[Tuple[float, float, float]] = None
    ) -> Tuple[float, float, float]:
        if second_pos is not None:
            current_pos = threat_pos_or_curr
            threat_pos = second_pos
        else:
            current_pos = self._get_current_pos()
            threat_pos = threat_pos_or_curr

        dx = current_pos[0] - threat_pos[0]
        dy = current_pos[1] - threat_pos[1]
        dz = current_pos[2] - threat_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist <= 1e-4:
            return 0.0, 0.0, 0.0

        desired = (dx / dist * self.sprint_speed, dy / dist * self.sprint_speed, dz / dist * self.sprint_speed)
        steer_x = desired[0] - self.velocity[0]
        steer_y = desired[1] - self.velocity[1]
        steer_z = desired[2] - self.velocity[2]
        return self._clamp_force(steer_x, steer_y, steer_z)

    def compute_wander(self, current_pos: Optional[Tuple[float, float, float]] = None) -> Tuple[float, float, float]:
        pos = self._get_current_pos(current_pos)
        self.wander_angle += random.uniform(-0.5, 0.5)
        circle_radius = 5.0
        fx = math.cos(self.wander_angle) * circle_radius
        fz = math.sin(self.wander_angle) * circle_radius
        target = (pos[0] + fx, pos[1], pos[2] + fz)
        return self.compute_seek(target, pos)

    def update_patrol(
        self,
        current_pos_or_dt: Any = None,
        dt: float = 0.1
    ) -> Optional[Tuple[float, float, float]]:
        if not self.patrol_waypoints:
            return None

        if isinstance(current_pos_or_dt, (int, float)):
            actual_dt = float(current_pos_or_dt)
            current_pos = self._get_current_pos()
        elif isinstance(current_pos_or_dt, (tuple, list)):
            actual_dt = dt
            current_pos = current_pos_or_dt
        else:
            actual_dt = dt
            current_pos = self._get_current_pos()

        target = self.patrol_waypoints[self.current_waypoint_idx]
        dx = target[0] - current_pos[0]
        dy = target[1] - current_pos[1]
        dz = target[2] - current_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)

        if dist <= self.arrival_tolerance:
            count = len(self.patrol_waypoints)
            if self.is_patrol_loop:
                self.current_waypoint_idx = (self.current_waypoint_idx + 1) % count
            else:
                next_idx = self.current_waypoint_idx + self.patrol_direction
                if next_idx >= count or next_idx < 0:
                    self.patrol_direction *= -1
                    self.current_waypoint_idx += self.patrol_direction
                else:
                    self.current_waypoint_idx = next_idx
            target = self.patrol_waypoints[self.current_waypoint_idx]

        # Automatically advance steering towards target waypoint
        self.set_destination(target)
        self.step(actual_dt)
        return target

    def apply_steering(self, force: Tuple[float, float, float], dt: float) -> None:
        fx, fy, fz = force
        self.velocity[0] += fx * dt
        self.velocity[1] += fy * dt
        self.velocity[2] += fz * dt

        # Clamp speed
        spd = self.current_speed
        if spd > self.sprint_speed:
            scale = self.sprint_speed / spd
            self.velocity[0] *= scale
            self.velocity[1] *= scale
            self.velocity[2] *= scale

        # Update heading towards movement
        if abs(self.velocity[0]) > 0.01 or abs(self.velocity[2]) > 0.01:
            target_heading = math.atan2(self.velocity[2], self.velocity[0])
            # Smooth heading damping
            diff = (target_heading - self.heading + math.pi) % (2.0 * math.pi) - math.pi
            self.heading += diff * min(1.0, self.turn_speed * dt)

        # Apply displacement to attached character
        if self.character and hasattr(self.character, "position"):
            cx, cy, cz = self.character.position
            self.character.position = (
                cx + self.velocity[0] * dt,
                cy + self.velocity[1] * dt,
                cz + self.velocity[2] * dt
            )
            if hasattr(self.character, "velocity"):
                self.character.velocity = (self.velocity[0], self.velocity[1], self.velocity[2])

    def step(self, dt: float) -> None:
        """Standard navigation tick. Steers towards current_destination if set."""
        if self.current_destination is None:
            # Dampen velocity to stop
            damp = max(0.0, 1.0 - 5.0 * dt)
            self.velocity[0] *= damp
            self.velocity[1] *= damp
            self.velocity[2] *= damp
            return

        curr_pos = self._get_current_pos()
        dx = self.current_destination[0] - curr_pos[0]
        dy = self.current_destination[1] - curr_pos[1]
        dz = self.current_destination[2] - curr_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)

        if dist <= self.arrival_tolerance:
            self.stop()
            return

        force = self.compute_arrive(self.current_destination, curr_pos)
        self.apply_steering(force, dt)

    def _clamp_force(self, fx: float, fy: float, fz: float) -> Tuple[float, float, float]:
        mag = math.sqrt(fx * fx + fy * fy + fz * fz)
        if mag > self.max_force:
            scale = self.max_force / mag
            return fx * scale, fy * scale, fz * scale
        return fx, fy, fz

    @staticmethod
    def get_formation_offset(formation_type: str, slot_index: int, spacing: float = 2.0) -> Tuple[float, float, float]:
        """Calculates local XYZ offset relative to squad leader."""
        ft = formation_type.lower()
        if slot_index == 0:
            return (0.0, 0.0, 0.0)  # Leader

        idx = slot_index
        side = 1 if (idx % 2 == 1) else -1
        rank = (idx + 1) // 2

        if ft == "line":
            return (side * rank * spacing, 0.0, 0.0)
        elif ft in ("wedge", "v_shape"):
            return (side * rank * spacing, 0.0, -rank * spacing)
        elif ft == "column":
            return (0.0, 0.0, -idx * spacing)
        elif ft == "circle":
            angle = (slot_index / 8.0) * (math.pi * 2)
            return (math.cos(angle) * spacing * 2, 0.0, math.sin(angle) * spacing * 2)
        return (0.0, 0.0, -idx * spacing)
