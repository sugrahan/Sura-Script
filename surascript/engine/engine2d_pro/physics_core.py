"""
SuraScript 2D Engine 2.0 — Advanced Physics Core (Sura Physics Core)
Lead Architect & Creator: Supra | © 2026 Sura Project

Delivers a comprehensive 2D rigid-body and kinematics physics engine:
  • Static, Dynamic, and Kinematic Bodies
  • Box, Circle, Capsule, and Convex Polygon Colliders
  • Bitmask Collision Layers & Masks (Layer Matrix filtering)
  • Raycasting (single and multi-hit with hit normal, point, and distance)
  • Area2D & Trigger Sensor System with enter/exit callbacks
  • Distance, Spring, and Pin Joints
  • Professional Platformer Controller (coyote time, jump buffer, wall jump, slopes, one-way platforms)
  • Continuous Collision Detection (CCD - swept AABB)
  • Physics Debug Visualization overlay
"""

import math
from typing import Dict, List, Tuple, Optional, Any, Set, Callable
import pygame


# -----------------------------------------------------------------------------
# Collision Filtering & Shapes
# -----------------------------------------------------------------------------
class Collider2D:
    BOX = "box"
    CIRCLE = "circle"
    CAPSULE = "capsule"
    POLYGON = "polygon"

    def __init__(self, shape_type: str = BOX, offset_x: float = 0.0, offset_y: float = 0.0, is_trigger: bool = False):
        self.shape_type = shape_type
        self.offset_x = offset_x
        self.offset_y = offset_y
        self.is_trigger = is_trigger
        self.body: Optional["RigidBody2D"] = None

    def get_world_bounds(self) -> pygame.Rect:
        raise NotImplementedError


class BoxCollider2D(Collider2D):
    def __init__(self, width: float, height: float, offset_x: float = 0.0, offset_y: float = 0.0, is_trigger: bool = False):
        super().__init__(Collider2D.BOX, offset_x, offset_y, is_trigger)
        self.width = max(1.0, float(width))
        self.height = max(1.0, float(height))

    def get_world_bounds(self) -> pygame.Rect:
        bx = self.body.x + self.offset_x if self.body else self.offset_x
        by = self.body.y + self.offset_y if self.body else self.offset_y
        return pygame.Rect(int(bx), int(by), int(self.width), int(self.height))


class CircleCollider2D(Collider2D):
    def __init__(self, radius: float, offset_x: float = 0.0, offset_y: float = 0.0, is_trigger: bool = False):
        super().__init__(Collider2D.CIRCLE, offset_x, offset_y, is_trigger)
        self.radius = max(1.0, float(radius))

    def get_world_center(self) -> Tuple[float, float]:
        cx = (self.body.x + self.offset_x if self.body else self.offset_x)
        cy = (self.body.y + self.offset_y if self.body else self.offset_y)
        return cx, cy

    def get_world_bounds(self) -> pygame.Rect:
        cx, cy = self.get_world_center()
        diam = int(self.radius * 2)
        return pygame.Rect(int(cx - self.radius), int(cy - self.radius), diam, diam)


class PolygonCollider2D(Collider2D):
    """Convex polygon collider in local space resolved via Separating Axis Theorem (SAT)."""

    def __init__(self, vertices: List[Tuple[float, float]], offset_x: float = 0.0, offset_y: float = 0.0, is_trigger: bool = False):
        super().__init__(Collider2D.POLYGON, offset_x, offset_y, is_trigger)
        self.vertices: List[Tuple[float, float]] = [(float(vx), float(vy)) for vx, vy in vertices] if vertices else [
            (-16.0, -16.0), (16.0, -16.0), (16.0, 16.0), (-16.0, 16.0)
        ]

    def get_world_vertices(self) -> List[Tuple[float, float]]:
        bx = (self.body.x + self.offset_x) if self.body else self.offset_x
        by = (self.body.y + self.offset_y) if self.body else self.offset_y
        rot = getattr(self.body, "rotation", 0.0) if self.body else 0.0
        if abs(rot) < 1e-4:
            return [(bx + vx, by + vy) for vx, vy in self.vertices]
        rad = math.radians(rot)
        ca, sa = math.cos(rad), math.sin(rad)
        return [(bx + vx * ca - vy * sa, by + vx * sa + vy * ca) for vx, vy in self.vertices]

    def get_world_bounds(self) -> pygame.Rect:
        verts = self.get_world_vertices()
        xs = [v[0] for v in verts]
        ys = [v[1] for v in verts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        return pygame.Rect(int(min_x), int(min_y), max(1, int(max_x - min_x)), max(1, int(max_y - min_y)))


# -----------------------------------------------------------------------------
# Rigid Body 2D
# -----------------------------------------------------------------------------
class RigidBody2D:
    BODY_STATIC = "static"
    BODY_DYNAMIC = "dynamic"
    BODY_KINEMATIC = "kinematic"

    def __init__(self, name: str, body_type: str = BODY_DYNAMIC, x: float = 0.0, y: float = 0.0, mass: float = 1.0):
        self.name = name
        self.body_type = body_type
        self.x = float(x)
        self.y = float(y)
        self.prev_x = float(x)
        self.prev_y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.ax = 0.0
        self.ay = 0.0
        self.mass = max(0.001, float(mass))
        self.inv_mass = 0.0 if body_type == RigidBody2D.BODY_STATIC else 1.0 / self.mass
        self.friction = 0.2
        self.restitution = 0.0  # Bounciness
        self.gravity_scale = 1.0
        self.linear_damping = 0.02
        self.collision_layer = 1  # Bit 0
        self.collision_mask = 0xFFFFFFFF  # Collide with everything by default
        self.colliders: List[Collider2D] = []
        self.is_grounded = False
        self.is_on_wall = False
        self.wall_normal = 0
        self.enabled = True
        self.one_way_platform = False
        self.ignore_one_way_duration = 0.0
        self.rotation = 0.0
        self.angular_velocity = 0.0
        self.ccd = False  # Continuous Collision Detection for fast projectiles/bodies
        self.user_data: Dict[str, Any] = {}

    def add_collider(self, collider: Collider2D) -> None:
        collider.body = self
        self.colliders.append(collider)

    def apply_force(self, fx: float, fy: float) -> None:
        if self.body_type == RigidBody2D.BODY_DYNAMIC:
            self.ax += fx * self.inv_mass
            self.ay += fy * self.inv_mass

    def apply_impulse(self, ix: float, iy: float) -> None:
        if self.body_type == RigidBody2D.BODY_DYNAMIC:
            self.vx += ix * self.inv_mass
            self.vy += iy * self.inv_mass

    def set_position(self, x: float, y: float) -> None:
        self.x = float(x)
        self.y = float(y)
        self.prev_x = float(x)
        self.prev_y = float(y)


# -----------------------------------------------------------------------------
# Raycasting
# -----------------------------------------------------------------------------
class RaycastHit:
    __slots__ = ("hit", "point_x", "point_y", "normal_x", "normal_y", "distance", "body", "collider")

    def __init__(self, hit: bool = False, point_x: float = 0.0, point_y: float = 0.0,
                 normal_x: float = 0.0, normal_y: float = 0.0, distance: float = 0.0,
                 body: Optional[RigidBody2D] = None, collider: Optional[Collider2D] = None):
        self.hit = hit
        self.point_x = point_x
        self.point_y = point_y
        self.normal_x = normal_x
        self.normal_y = normal_y
        self.distance = distance
        self.body = body
        self.collider = collider


# -----------------------------------------------------------------------------
# Area 2D / Triggers
# -----------------------------------------------------------------------------
class Area2D:
    """Non-solid sensor area with enter, exit, and overlap event dispatches."""

    def __init__(self, name: str, x: float, y: float, w: float, h: float):
        self.name = name
        self.x = float(x)
        self.y = float(y)
        self.width = float(w)
        self.height = float(h)
        self.overlapping_bodies: Set[str] = set()
        self.on_body_enter_cb: Optional[Callable[[str], None]] = None
        self.on_body_exit_cb: Optional[Callable[[str], None]] = None

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), int(self.width), int(self.height))


# -----------------------------------------------------------------------------
# Joints
# -----------------------------------------------------------------------------
class DistanceJoint2D:
    def __init__(self, body_a: RigidBody2D, body_b: RigidBody2D, length: Optional[float] = None, stiffness: float = 1.0):
        self.body_a = body_a
        self.body_b = body_b
        dx = body_b.x - body_a.x
        dy = body_b.y - body_a.y
        self.length = math.hypot(dx, dy) if length is None else float(length)
        self.stiffness = min(1.0, max(0.01, float(stiffness)))

    def solve(self) -> None:
        dx = self.body_b.x - self.body_a.x
        dy = self.body_b.y - self.body_a.y
        current_len = math.hypot(dx, dy)
        if current_len <= 1e-4:
            return

        diff = (current_len - self.length) / current_len
        nx = dx * diff * 0.5 * self.stiffness
        ny = dy * diff * 0.5 * self.stiffness

        if self.body_a.body_type == RigidBody2D.BODY_DYNAMIC:
            self.body_a.x += nx
            self.body_a.y += ny
        if self.body_b.body_type == RigidBody2D.BODY_DYNAMIC:
            self.body_b.x -= nx
            self.body_b.y -= ny


class SpringJoint2D:
    """Damped spring constraint connecting two rigid bodies (Hooke's law)."""

    def __init__(self, body_a: RigidBody2D, body_b: RigidBody2D, rest_length: Optional[float] = None,
                 stiffness: float = 120.0, damping: float = 6.0):
        self.body_a = body_a
        self.body_b = body_b
        dx = body_b.x - body_a.x
        dy = body_b.y - body_a.y
        self.rest_length = math.hypot(dx, dy) if rest_length is None else float(rest_length)
        self.stiffness = max(0.1, float(stiffness))
        self.damping = max(0.0, float(damping))

    def solve(self) -> None:
        dx = self.body_b.x - self.body_a.x
        dy = self.body_b.y - self.body_a.y
        dist = math.hypot(dx, dy)
        if dist <= 1e-4:
            return
        nx, ny = dx / dist, dy / dist
        displacement = dist - self.rest_length
        rel_vx = self.body_b.vx - self.body_a.vx
        rel_vy = self.body_b.vy - self.body_a.vy
        vel_along_normal = rel_vx * nx + rel_vy * ny
        force_mag = self.stiffness * displacement + self.damping * vel_along_normal
        fx, fy = nx * force_mag, ny * force_mag
        if self.body_a.body_type == RigidBody2D.BODY_DYNAMIC:
            self.body_a.apply_force(fx, fy)
        if self.body_b.body_type == RigidBody2D.BODY_DYNAMIC:
            self.body_b.apply_force(-fx, -fy)


class PinJoint2D:
    """Pins a dynamic rigid body to a fixed world anchor point or another body's center."""

    def __init__(self, body: RigidBody2D, anchor_x: float, anchor_y: float, max_distance: float = 0.0, stiffness: float = 0.9):
        self.body = body
        self.anchor_x = float(anchor_x)
        self.anchor_y = float(anchor_y)
        self.max_distance = max(0.0, float(max_distance))
        self.stiffness = min(1.0, max(0.05, float(stiffness)))

    def solve(self) -> None:
        if self.body.body_type != RigidBody2D.BODY_DYNAMIC:
            return
        dx = self.body.x - self.anchor_x
        dy = self.body.y - self.anchor_y
        dist = math.hypot(dx, dy)
        if dist <= self.max_distance or dist <= 1e-4:
            return
        excess = dist - self.max_distance
        nx, ny = dx / dist, dy / dist
        self.body.x -= nx * excess * self.stiffness
        self.body.y -= ny * excess * self.stiffness
        # Cancel outward radial velocity when taut
        v_rad = self.body.vx * nx + self.body.vy * ny
        if v_rad > 0:
            self.body.vx -= nx * v_rad * self.stiffness
            self.body.vy -= ny * v_rad * self.stiffness


# -----------------------------------------------------------------------------
# Platformer Character Controller
# -----------------------------------------------------------------------------
class PlatformerController2D:
    """Robust 2D platformer kinematics with coyote time, jump buffering, wall jumping, and slopes."""

    def __init__(self, body: RigidBody2D):
        self.body = body
        self.speed = 220.0
        self.jump_force = 450.0
        self.coyote_time_max = 0.12  # Seconds
        self.coyote_timer = 0.0
        self.jump_buffer_max = 0.12
        self.jump_buffer_timer = 0.0
        self.wall_jump_force_x = 240.0
        self.wall_jump_force_y = 400.0
        self.max_fall_speed = 650.0
        self.is_jumping = False

    def update(self, dt: float, move_dir: float, jump_pressed: bool, jump_held: bool, drop_down: bool = False) -> None:
        if drop_down and self.body.is_grounded:
            self.body.ignore_one_way_duration = 0.25

        # Horizontal movement
        self.body.vx = move_dir * self.speed

        # Coyote time logic
        if self.body.is_grounded:
            self.coyote_timer = self.coyote_time_max
            self.is_jumping = False
        else:
            self.coyote_timer = max(0.0, self.coyote_timer - dt)

        # Jump buffering
        if jump_pressed:
            self.jump_buffer_timer = self.jump_buffer_max
        else:
            self.jump_buffer_timer = max(0.0, self.jump_buffer_timer - dt)

        # Perform Grounded / Coyote Jump
        if self.jump_buffer_timer > 0.0 and self.coyote_timer > 0.0:
            self.body.vy = -self.jump_force
            self.coyote_timer = 0.0
            self.jump_buffer_timer = 0.0
            self.is_jumping = True

        # Perform Wall Jump
        elif self.jump_buffer_timer > 0.0 and self.body.is_on_wall and not self.body.is_grounded:
            self.body.vx = self.body.wall_normal * self.wall_jump_force_x
            self.body.vy = -self.wall_jump_force_y
            self.jump_buffer_timer = 0.0
            self.is_jumping = True

        # Variable jump height cut
        if not jump_held and self.body.vy < -100.0 and self.is_jumping:
            self.body.vy *= 0.55  # Fast descent on button release

        # Clamp max fall speed
        if self.body.vy > self.max_fall_speed:
            self.body.vy = self.max_fall_speed


# -----------------------------------------------------------------------------
# Physics World & Solver
# -----------------------------------------------------------------------------
class PhysicsCore2D:
    """World simulation manager running Verlet/Euler integration, AABB resolution, and joints."""

    def __init__(self, gravity_x: float = 0.0, gravity_y: float = 980.0):
        self.gravity_x = gravity_x
        self.gravity_y = gravity_y
        self.bodies: Dict[str, RigidBody2D] = {}
        self.areas: Dict[str, Area2D] = {}
        self.joints: List[DistanceJoint2D] = []
        self.collision_events: List[Tuple[str, str]] = []
        self.substeps = 4
        self.debug_draw = False

    def add_body(self, body: RigidBody2D) -> None:
        self.bodies[body.name] = body

    def remove_body(self, name: str) -> None:
        if name in self.bodies:
            del self.bodies[name]

    def add_area(self, area: Area2D) -> None:
        self.areas[area.name] = area

    def add_joint(self, joint: DistanceJoint2D) -> None:
        self.joints.append(joint)

    def step(self, dt: float) -> None:
        if dt <= 0:
            return

        sub_dt = dt / float(self.substeps)
        self.collision_events.clear()

        for body in self.bodies.values():
            body.is_grounded = False
            body.is_on_wall = False

        for _ in range(self.substeps):
            # 1. Integrate forces and velocities
            for body in self.bodies.values():
                if not body.enabled or body.body_type != RigidBody2D.BODY_DYNAMIC:
                    continue

                if body.ignore_one_way_duration > 0.0:
                    body.ignore_one_way_duration = max(0.0, body.ignore_one_way_duration - sub_dt)

                body.prev_x = body.x
                body.prev_y = body.y

                # Apply Gravity
                eff_gx = self.gravity_x * body.gravity_scale
                eff_gy = self.gravity_y * body.gravity_scale
                body.vx += (body.ax + eff_gx) * sub_dt
                body.vy += (body.ay + eff_gy) * sub_dt

                # Linear Damping
                body.vx *= (1.0 - body.linear_damping)
                body.vy *= (1.0 - body.linear_damping)

                # Reset single-frame accelerations
                body.ax = 0.0
                body.ay = 0.0

                # Move positions (with optional CCD swept clamp against static bodies)
                dx_step = body.vx * sub_dt
                dy_step = body.vy * sub_dt
                if body.ccd and (abs(dx_step) > 4.0 or abs(dy_step) > 4.0):
                    self._move_with_ccd(body, dx_step, dy_step)
                else:
                    body.x += dx_step
                    body.y += dy_step

                if abs(body.angular_velocity) > 1e-4:
                    body.rotation = (body.rotation + body.angular_velocity * sub_dt) % 360.0

            # 2. Solve Collisions
            self._solve_collisions()

            # 3. Solve Joints
            for joint in self.joints:
                joint.solve()

        # 4. Check Area2D triggers
        self._check_areas()

        # 5. Ground probe for resting dynamic bodies (within 2px of static surface)
        for b in self.bodies.values():
            if b.body_type == RigidBody2D.BODY_DYNAMIC and not b.is_grounded:
                for c in b.colliders:
                    probe = c.get_world_bounds().move(0, 2)
                    for other_b in self.bodies.values():
                        if other_b is b or other_b.body_type != RigidBody2D.BODY_STATIC:
                            continue
                        for oc in other_b.colliders:
                            if probe.colliderect(oc.get_world_bounds()):
                                b.is_grounded = True
                                break
                        if b.is_grounded:
                            break

    def _move_with_ccd(self, body: RigidBody2D, dx: float, dy: float) -> None:
        """Swept-AABB Continuous Collision Detection preventing fast bodies from tunneling."""
        dist = math.hypot(dx, dy)
        if dist <= 1e-5 or not body.colliders:
            body.x += dx
            body.y += dy
            return
        r = body.colliders[0].get_world_bounds()
        cx, cy = float(r.centerx), float(r.centery)
        hit = self.raycast(cx, cy, dx / dist, dy / dist, max_dist=dist + max(r.width, r.height) * 0.5,
                           mask=body.collision_mask, ignore_body=body)
        if hit.hit and hit.body is not None and hit.body.body_type == RigidBody2D.BODY_STATIC:
            # Stop right at surface contact before tunneling
            safe_dist = max(0.0, hit.distance - max(r.width, r.height) * 0.5)
            ratio = min(1.0, safe_dist / dist)
            body.x += dx * ratio
            body.y += dy * ratio
            if abs(hit.normal_x) > 0.5:
                body.vx = -body.vx * body.restitution
                body.is_on_wall = True
                body.wall_normal = hit.normal_x
            if abs(hit.normal_y) > 0.5:
                if hit.normal_y < 0:
                    body.is_grounded = True
                body.vy = -body.vy * body.restitution
        else:
            body.x += dx
            body.y += dy

    def _solve_collisions(self) -> None:
        """Solves collisions using a fast Spatial Hashing Broadphase."""
        cell_size = 64
        grid: Dict[Tuple[int, int], List[RigidBody2D]] = {}

        for b in self.bodies.values():
            if not b.enabled:
                continue
            for c in b.colliders:
                r = c.get_world_bounds()
                min_cx = r.left // cell_size
                max_cx = r.right // cell_size
                min_cy = r.top // cell_size
                max_cy = r.bottom // cell_size
                for cy in range(min_cy, max_cy + 1):
                    for cx in range(min_cx, max_cx + 1):
                        grid.setdefault((cx, cy), []).append(b)

        checked_pairs: Set[Tuple[int, int]] = set()
        for cell_bodies in grid.values():
            cnt = len(cell_bodies)
            if cnt < 2:
                continue
            for i in range(cnt):
                b1 = cell_bodies[i]
                id1 = id(b1)
                for j in range(i + 1, cnt):
                    b2 = cell_bodies[j]
                    id2 = id(b2)
                    pair_key = (min(id1, id2), max(id1, id2))
                    if pair_key in checked_pairs:
                        continue
                    checked_pairs.add(pair_key)

                    # Skip static vs static
                    if b1.body_type == RigidBody2D.BODY_STATIC and b2.body_type == RigidBody2D.BODY_STATIC:
                        continue

                    # Bitmask layer check
                    if not (b1.collision_layer & b2.collision_mask) or not (b2.collision_layer & b1.collision_mask):
                        continue

                    self._check_and_resolve_body_pair(b1, b2)

    @staticmethod
    def _sat_polygon_overlap(verts1: List[Tuple[float, float]], verts2: List[Tuple[float, float]]) -> Optional[Tuple[float, float, float]]:
        """Separating Axis Theorem (SAT) for convex polygons. Returns (nx, ny, depth) pushing poly1 away from poly2."""
        min_overlap = float("inf")
        best_nx, best_ny = 0.0, 0.0

        for verts in (verts1, verts2):
            n_v = len(verts)
            for i in range(n_v):
                p1 = verts[i]
                p2 = verts[(i + 1) % n_v]
                ex, ey = p2[0] - p1[0], p2[1] - p1[1]
                # Edge normal
                nx, ny = -ey, ex
                length = math.hypot(nx, ny)
                if length <= 1e-6:
                    continue
                nx /= length
                ny /= length

                min1 = min(v[0] * nx + v[1] * ny for v in verts1)
                max1 = max(v[0] * nx + v[1] * ny for v in verts1)
                min2 = min(v[0] * nx + v[1] * ny for v in verts2)
                max2 = max(v[0] * nx + v[1] * ny for v in verts2)

                overlap = min(max1, max2) - max(min1, min2)
                if overlap <= 0.0:
                    return None
                if overlap < min_overlap:
                    min_overlap = overlap
                    best_nx, best_ny = nx, ny

        # Ensure normal points from poly2 toward poly1
        c1x = sum(v[0] for v in verts1) / len(verts1)
        c1y = sum(v[1] for v in verts1) / len(verts1)
        c2x = sum(v[0] for v in verts2) / len(verts2)
        c2y = sum(v[1] for v in verts2) / len(verts2)
        if (c1x - c2x) * best_nx + (c1y - c2y) * best_ny < 0.0:
            best_nx, best_ny = -best_nx, -best_ny
        return best_nx, best_ny, min_overlap

    @classmethod
    def _narrowphase_collision(cls, c1: Collider2D, c2: Collider2D) -> Optional[Tuple[float, float, float]]:
        """Returns collision manifold (normal_x, normal_y, penetration) pushing c1 out of c2, or None."""
        # Circle vs Circle
        if isinstance(c1, CircleCollider2D) and isinstance(c2, CircleCollider2D):
            x1, y1 = c1.get_world_center()
            x2, y2 = c2.get_world_center()
            dx, dy = x1 - x2, y1 - y2
            dist = math.hypot(dx, dy)
            r_sum = c1.radius + c2.radius
            if dist >= r_sum:
                return None
            if dist <= 1e-5:
                return 0.0, -1.0, r_sum
            return dx / dist, dy / dist, r_sum - dist

        # Circle vs Box
        if isinstance(c1, CircleCollider2D) and isinstance(c2, BoxCollider2D):
            cx, cy = c1.get_world_center()
            r = c2.get_world_bounds()
            closest_x = max(float(r.left), min(cx, float(r.right)))
            closest_y = max(float(r.top), min(cy, float(r.bottom)))
            dx, dy = cx - closest_x, cy - closest_y
            dist = math.hypot(dx, dy)
            if dist >= c1.radius:
                return None
            if dist <= 1e-5:
                # Center inside box -> push out along minimum axis
                pen_l = abs(cx - r.left)
                pen_r = abs(r.right - cx)
                pen_t = abs(cy - r.top)
                pen_b = abs(r.bottom - cy)
                m = min(pen_l, pen_r, pen_t, pen_b)
                if m == pen_l:
                    return -1.0, 0.0, pen_l + c1.radius
                if m == pen_r:
                    return 1.0, 0.0, pen_r + c1.radius
                if m == pen_t:
                    return 0.0, -1.0, pen_t + c1.radius
                return 0.0, 1.0, pen_b + c1.radius
            return dx / dist, dy / dist, c1.radius - dist

        # Box vs Circle (flip normal)
        if isinstance(c1, BoxCollider2D) and isinstance(c2, CircleCollider2D):
            res = cls._narrowphase_collision(c2, c1)
            if res is None:
                return None
            return -res[0], -res[1], res[2]

        # Polygon SAT (Polygon vs Polygon or Polygon vs Box)
        if isinstance(c1, PolygonCollider2D) or isinstance(c2, PolygonCollider2D):
            def _to_verts(col: Collider2D) -> List[Tuple[float, float]]:
                if isinstance(col, PolygonCollider2D):
                    return col.get_world_vertices()
                rb = col.get_world_bounds()
                return [(float(rb.left), float(rb.top)), (float(rb.right), float(rb.top)),
                        (float(rb.right), float(rb.bottom)), (float(rb.left), float(rb.bottom))]
            return cls._sat_polygon_overlap(_to_verts(c1), _to_verts(c2))

        # Default: Box vs Box (AABB)
        r1 = c1.get_world_bounds()
        r2 = c2.get_world_bounds()
        if not r1.colliderect(r2):
            return None
        overlap_x = min(r1.right - r2.left, r2.right - r1.left)
        overlap_y = min(r1.bottom - r2.top, r2.bottom - r1.top)
        if overlap_x < overlap_y:
            nx = 1.0 if r1.centerx > r2.centerx else -1.0
            return nx, 0.0, float(overlap_x)
        ny = 1.0 if r1.centery > r2.centery else -1.0
        return 0.0, ny, float(overlap_y)

    def _check_and_resolve_body_pair(self, b1: RigidBody2D, b2: RigidBody2D) -> None:
        for c1 in b1.colliders:
            r1 = c1.get_world_bounds()
            for c2 in b2.colliders:
                r2 = c2.get_world_bounds()
                if not r1.colliderect(r2):
                    continue

                manifold = self._narrowphase_collision(c1, c2)
                if manifold is None:
                    continue
                nx, ny, penetration = manifold

                # One-Way platform logic
                if b2.one_way_platform:
                    if b1.ignore_one_way_duration > 0.0 or b1.prev_y + r1.height > r2.top + 4:
                        continue
                if b1.one_way_platform:
                    if b2.ignore_one_way_duration > 0.0 or b2.prev_y + r2.height > r1.top + 4:
                        continue

                # Record collision event
                self.collision_events.append((b1.name, b2.name))

                # If either is a trigger, skip physical pushback
                if c1.is_trigger or c2.is_trigger:
                    continue

                inv_m1 = b1.inv_mass if b1.body_type == RigidBody2D.BODY_DYNAMIC else 0.0
                inv_m2 = b2.inv_mass if b2.body_type == RigidBody2D.BODY_DYNAMIC else 0.0
                inv_mass_sum = inv_m1 + inv_m2
                if inv_mass_sum <= 1e-8:
                    continue

                # Positional correction weighted by inverse mass
                b1.x += nx * penetration * (inv_m1 / inv_mass_sum)
                b1.y += ny * penetration * (inv_m1 / inv_mass_sum)
                b2.x -= nx * penetration * (inv_m2 / inv_mass_sum)
                b2.y -= ny * penetration * (inv_m2 / inv_mass_sum)

                # Ground / wall flags
                if abs(nx) > 0.5:
                    if b1.body_type == RigidBody2D.BODY_DYNAMIC and b2.body_type == RigidBody2D.BODY_STATIC:
                        b1.is_on_wall = True
                        b1.wall_normal = nx
                    elif b2.body_type == RigidBody2D.BODY_DYNAMIC and b1.body_type == RigidBody2D.BODY_STATIC:
                        b2.is_on_wall = True
                        b2.wall_normal = -nx
                if ny < -0.5 and b1.body_type == RigidBody2D.BODY_DYNAMIC and b2.body_type == RigidBody2D.BODY_STATIC:
                    b1.is_grounded = True
                if ny > 0.5 and b2.body_type == RigidBody2D.BODY_DYNAMIC and b1.body_type == RigidBody2D.BODY_STATIC:
                    b2.is_grounded = True

                # Impulse & Restitution (Bounce) + Friction
                rvx = b1.vx - b2.vx
                rvy = b1.vy - b2.vy
                vel_along_normal = rvx * nx + rvy * ny
                if vel_along_normal < 0.0:
                    e = max(b1.restitution, b2.restitution)
                    j = -(1.0 + e) * vel_along_normal / inv_mass_sum
                    imp_x = j * nx
                    imp_y = j * ny
                    if inv_m1 > 0.0:
                        b1.vx += imp_x * inv_m1
                        b1.vy += imp_y * inv_m1
                    if inv_m2 > 0.0:
                        b2.vx -= imp_x * inv_m2
                        b2.vy -= imp_y * inv_m2

                    # Tangential Coulomb friction
                    tx = -ny
                    ty = nx
                    vt = rvx * tx + rvy * ty
                    mu = math.sqrt(b1.friction * b2.friction)
                    jt = max(-abs(j) * mu, min(abs(j) * mu, -vt / inv_mass_sum))
                    if inv_m1 > 0.0:
                        b1.vx += jt * tx * inv_m1
                        b1.vy += jt * ty * inv_m1
                    if inv_m2 > 0.0:
                        b2.vx -= jt * tx * inv_m2
                        b2.vy -= jt * ty * inv_m2

    def _check_areas(self) -> None:
        for area in self.areas.values():
            a_rect = area.get_rect()
            current_overlaps = set()

            for b_name, body in self.bodies.items():
                for c in body.colliders:
                    if a_rect.colliderect(c.get_world_bounds()):
                        current_overlaps.add(b_name)
                        break

            # Check entries
            for entered in current_overlaps - area.overlapping_bodies:
                if area.on_body_enter_cb:
                    area.on_body_enter_cb(entered)

            # Check exits
            for exited in area.overlapping_bodies - current_overlaps:
                if area.on_body_exit_cb:
                    area.on_body_exit_cb(exited)

            area.overlapping_bodies = current_overlaps

    def raycast(self, origin_x: float, origin_y: float, dir_x: float, dir_y: float,
                max_dist: float = 1000.0, mask: int = 0xFFFFFFFF,
                ignore_body: Optional[RigidBody2D] = None) -> RaycastHit:
        hits = self.raycast_all(origin_x, origin_y, dir_x, dir_y, max_dist=max_dist, mask=mask, ignore_body=ignore_body)
        return hits[0] if hits else RaycastHit(False, distance=max_dist)

    def raycast_all(self, origin_x: float, origin_y: float, dir_x: float, dir_y: float,
                    max_dist: float = 1000.0, mask: int = 0xFFFFFFFF,
                    ignore_body: Optional[RigidBody2D] = None) -> List[RaycastHit]:
        """Returns all ray hits sorted by distance ascending."""
        length = math.hypot(dir_x, dir_y)
        if length <= 1e-5:
            return []
        ndx = dir_x / length
        ndy = dir_y / length
        hits: List[RaycastHit] = []

        for body in self.bodies.values():
            if not body.enabled or body is ignore_body:
                continue
            if not (body.collision_layer & mask):
                continue

            for col in body.colliders:
                if isinstance(col, CircleCollider2D):
                    cx, cy = col.get_world_center()
                    hit_dist, n_x, n_y = self._intersect_ray_circle(origin_x, origin_y, ndx, ndy, cx, cy, col.radius, max_dist)
                else:
                    rect = col.get_world_bounds()
                    hit_dist, n_x, n_y = self._intersect_ray_aabb(origin_x, origin_y, ndx, ndy, rect, max_dist)

                if hit_dist is not None and hit_dist <= max_dist:
                    hits.append(RaycastHit(
                        hit=True,
                        point_x=origin_x + ndx * hit_dist,
                        point_y=origin_y + ndy * hit_dist,
                        normal_x=n_x,
                        normal_y=n_y,
                        distance=hit_dist,
                        body=body,
                        collider=col
                    ))

        hits.sort(key=lambda h: h.distance)
        return hits

    def overlap_circle(self, cx: float, cy: float, radius: float, mask: int = 0xFFFFFFFF) -> List[RigidBody2D]:
        """Spatial query returning all enabled bodies intersecting a circle."""
        result: List[RigidBody2D] = []
        r2 = radius * radius
        for body in self.bodies.values():
            if not body.enabled or not (body.collision_layer & mask):
                continue
            for col in body.colliders:
                if isinstance(col, CircleCollider2D):
                    bx, by = col.get_world_center()
                    if math.hypot(bx - cx, by - cy) <= radius + col.radius:
                        result.append(body)
                        break
                else:
                    rb = col.get_world_bounds()
                    qx = max(float(rb.left), min(cx, float(rb.right)))
                    qy = max(float(rb.top), min(cy, float(rb.bottom)))
                    if (cx - qx) ** 2 + (cy - qy) ** 2 <= r2:
                        result.append(body)
                        break
        return result

    def overlap_box(self, x: float, y: float, w: float, h: float, mask: int = 0xFFFFFFFF) -> List[RigidBody2D]:
        """Spatial query returning all enabled bodies intersecting an AABB box."""
        query_rect = pygame.Rect(int(x), int(y), int(w), int(h))
        result: List[RigidBody2D] = []
        for body in self.bodies.values():
            if not body.enabled or not (body.collision_layer & mask):
                continue
            for col in body.colliders:
                if query_rect.colliderect(col.get_world_bounds()):
                    result.append(body)
                    break
        return result

    @staticmethod
    def _intersect_ray_circle(ox: float, oy: float, dx: float, dy: float,
                              cx: float, cy: float, radius: float, max_d: float) -> Tuple[Optional[float], float, float]:
        fx, fy = ox - cx, oy - cy
        b = 2.0 * (fx * dx + fy * dy)
        c = fx * fx + fy * fy - radius * radius
        disc = b * b - 4.0 * c
        if disc < 0.0:
            return None, 0.0, 0.0
        sqrt_disc = math.sqrt(disc)
        t = (-b - sqrt_disc) * 0.5
        if t < 0.0:
            t = (-b + sqrt_disc) * 0.5
        if 0.0 <= t <= max_d:
            hx = ox + dx * t
            hy = oy + dy * t
            nx, ny = (hx - cx) / radius, (hy - cy) / radius
            return t, nx, ny
        return None, 0.0, 0.0

    @staticmethod
    def _intersect_ray_aabb(ox: float, oy: float, dx: float, dy: float, rect: pygame.Rect, max_d: float) -> Tuple[Optional[float], float, float]:
        tmin = 0.0
        tmax = max_d
        nx, ny = 0.0, 0.0

        if abs(dx) > 1e-6:
            tx1 = (rect.left - ox) / dx
            tx2 = (rect.right - ox) / dx
            near_x = min(tx1, tx2)
            far_x = max(tx1, tx2)
            cur_nx = -1.0 if tx1 < tx2 else 1.0

            if near_x > tmin:
                tmin = near_x
                nx, ny = cur_nx, 0.0
            tmax = min(tmax, far_x)
        elif ox < rect.left or ox > rect.right:
            return None, 0.0, 0.0

        if abs(dy) > 1e-6:
            ty1 = (rect.top - oy) / dy
            ty2 = (rect.bottom - oy) / dy
            near_y = min(ty1, ty2)
            far_y = max(ty1, ty2)
            cur_ny = -1.0 if ty1 < ty2 else 1.0

            if near_y > tmin:
                tmin = near_y
                nx, ny = 0.0, cur_ny
            tmax = min(tmax, far_y)
        elif oy < rect.top or oy > rect.bottom:
            return None, 0.0, 0.0

        if tmin <= tmax and tmin >= 0:
            return tmin, nx, ny
        return None, 0.0, 0.0

    def render_debug(self, target: pygame.Surface, camera_offset=(0, 0)) -> None:
        """Renders green/yellow/magenta physics wireframes for Box, Circle, and Polygon colliders."""
        ox, oy = camera_offset
        for body in self.bodies.values():
            for c in body.colliders:
                color = (0, 255, 100) if body.body_type == RigidBody2D.BODY_STATIC else (255, 230, 40)
                if c.is_trigger:
                    color = (255, 50, 200)
                if isinstance(c, CircleCollider2D):
                    cx, cy = c.get_world_center()
                    pygame.draw.circle(target, color, (int(cx - ox), int(cy - oy)), int(c.radius), width=1)
                elif isinstance(c, PolygonCollider2D):
                    pts = [(int(vx - ox), int(vy - oy)) for vx, vy in c.get_world_vertices()]
                    if len(pts) >= 3:
                        pygame.draw.polygon(target, color, pts, width=1)
                else:
                    r = c.get_world_bounds().move(-ox, -oy)
                    pygame.draw.rect(target, color, r, width=1)

                # Draw velocity vector
                if abs(body.vx) > 1 or abs(body.vy) > 1:
                    r = c.get_world_bounds().move(-ox, -oy)
                    cx, cy = r.center
                    pygame.draw.line(target, (0, 220, 255), (cx, cy), (cx + int(body.vx * 0.1), cy + int(body.vy * 0.1)), 2)

        for area in self.areas.values():
            ar = area.get_rect().move(-ox, -oy)
            pygame.draw.rect(target, (180, 50, 255), ar, width=2)
