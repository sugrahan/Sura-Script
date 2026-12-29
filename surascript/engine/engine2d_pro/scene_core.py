"""
SuraScript 2D Engine 3.0 — Scene Graph, Tweening & Time Control Core
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides unified game object architecture and animation juice:
  • Easing2D: Complete curve library (linear, quad, cubic, back, bounce, elastic)
  • TweenManager2D: Animate numeric properties smoothly with yoyo/loop/on_complete
  • TimeController2D: Global time_scale (slow-motion / fast-forward) & hitstop freeze frames
  • Entity2D & Scene2D: Hierarchical 2D Scene Graph binding Sprites, RigidBodies,
    Lights, Trails, and Behavior Trees with automatic Z-sorted batch rendering
"""

import math
from typing import Dict, List, Tuple, Optional, Any, Callable, Set
import pygame


# -----------------------------------------------------------------------------
# Easing & Tweening System
# -----------------------------------------------------------------------------
class Easing2D:
    """Standard normalized [0..1] -> [0..1] easing curves."""

    @staticmethod
    def linear(t: float) -> float:
        return t

    @staticmethod
    def in_quad(t: float) -> float:
        return t * t

    @staticmethod
    def out_quad(t: float) -> float:
        return 1.0 - (1.0 - t) * (1.0 - t)

    @staticmethod
    def in_out_quad(t: float) -> float:
        return 2.0 * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 2) * 0.5

    @staticmethod
    def in_cubic(t: float) -> float:
        return t * t * t

    @staticmethod
    def out_cubic(t: float) -> float:
        return 1.0 - ((1.0 - t) ** 3)

    @staticmethod
    def out_back(t: float) -> float:
        c1 = 1.70158
        c3 = c1 + 1.0
        return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)

    @staticmethod
    def out_bounce(t: float) -> float:
        n1, d1 = 7.5625, 2.75
        if t < 1.0 / d1:
            return n1 * t * t
        elif t < 2.0 / d1:
            t -= 1.5 / d1
            return n1 * t * t + 0.75
        elif t < 2.5 / d1:
            t -= 2.25 / d1
            return n1 * t * t + 0.9375
        t -= 2.625 / d1
        return n1 * t * t + 0.984375

    @staticmethod
    def out_elastic(t: float) -> float:
        if t <= 0.0 or t >= 1.0:
            return t
        c4 = (2.0 * math.pi) / 3.0
        return (2.0 ** (-10.0 * t)) * math.sin((t * 10.0 - 0.75) * c4) + 1.0

    @classmethod
    def get(cls, name: str) -> Callable[[float], float]:
        curves = {
            "linear": cls.linear,
            "in_quad": cls.in_quad,
            "out_quad": cls.out_quad,
            "in_out_quad": cls.in_out_quad,
            "in_cubic": cls.in_cubic,
            "out_cubic": cls.out_cubic,
            "out_back": cls.out_back,
            "out_bounce": cls.out_bounce,
            "out_elastic": cls.out_elastic,
        }
        return curves.get(str(name).lower().strip(), cls.out_quad)


class Tween2D:
    """Animates a single numeric attribute on a target object over duration."""

    def __init__(self, target: Any, attr: str, end_val: float, duration: float,
                 easing: str = "out_quad", yoyo: bool = False, loops: int = 0,
                 on_complete: Optional[Callable[[], None]] = None):
        self.target = target
        self.attr = attr
        self.start_val = float(getattr(target, attr, 0.0))
        self.end_val = float(end_val)
        self.duration = max(0.001, float(duration))
        self.easing_fn = Easing2D.get(easing)
        self.yoyo = yoyo
        self.remaining_loops = loops  # -1 = infinite
        self.on_complete = on_complete
        self.elapsed = 0.0
        self.reverse = False
        self.finished = False

    def update(self, dt: float) -> bool:
        if self.finished:
            return True
        self.elapsed += dt
        raw_t = min(1.0, self.elapsed / self.duration)
        t = (1.0 - raw_t) if self.reverse else raw_t
        eased = self.easing_fn(t)
        val = self.start_val + (self.end_val - self.start_val) * eased
        setattr(self.target, self.attr, val)

        if self.elapsed >= self.duration:
            if self.yoyo and not self.reverse:
                self.reverse = True
                self.elapsed = 0.0
                return False
            if self.remaining_loops != 0:
                if self.remaining_loops > 0:
                    self.remaining_loops -= 1
                self.reverse = False
                self.elapsed = 0.0
                return False
            self.finished = True
            if self.on_complete:
                self.on_complete()
            return True
        return False


class TweenManager2D:
    """Manages active tweens across entities, cameras, lights, and UI."""

    def __init__(self):
        self.tweens: List[Tween2D] = []

    def to(self, target: Any, attr: str, end_val: float, duration: float = 0.5,
           easing: str = "out_quad", yoyo: bool = False, loops: int = 0,
           on_complete: Optional[Callable[[], None]] = None) -> Tween2D:
        tw = Tween2D(target, attr, end_val, duration, easing=easing, yoyo=yoyo, loops=loops, on_complete=on_complete)
        self.tweens.append(tw)
        return tw

    def update(self, dt: float) -> None:
        if dt <= 0.0:
            return
        active: List[Tween2D] = []
        for tw in self.tweens:
            if not tw.update(dt):
                active.append(tw)
        self.tweens = active

    def clear(self) -> None:
        self.tweens.clear()


# -----------------------------------------------------------------------------
# Time Scale & Hitstop Controller
# -----------------------------------------------------------------------------
class TimeController2D:
    """Manages global game time scale (slow-motion / fast-forward) and impact hitstop."""

    def __init__(self):
        self.time_scale: float = 1.0
        self.hitstop_remaining: float = 0.0
        self.total_unscaled_time: float = 0.0
        self.total_scaled_time: float = 0.0

    def set_time_scale(self, scale: float) -> None:
        self.time_scale = max(0.0, min(10.0, float(scale)))

    def trigger_hitstop(self, duration: float = 0.08) -> None:
        """Freezes simulation time briefly for crisp melee/impact feedback."""
        self.hitstop_remaining = max(self.hitstop_remaining, max(0.0, float(duration)))

    def step(self, raw_dt: float) -> Tuple[float, float]:
        """Advances timers and returns (scaled_dt, unscaled_dt)."""
        self.total_unscaled_time += raw_dt
        if self.hitstop_remaining > 0.0:
            self.hitstop_remaining = max(0.0, self.hitstop_remaining - raw_dt)
            return 0.0, raw_dt
        scaled = raw_dt * self.time_scale
        self.total_scaled_time += scaled
        return scaled, raw_dt


# -----------------------------------------------------------------------------
# Unified 2D Scene Graph (Entity2D & Scene2D)
# -----------------------------------------------------------------------------
class Entity2D:
    """
    Hierarchical 2D Game Object uniting transform, sprite, rigid body,
    trail, light, and Behavior Tree AI in one coherent node.
    """

    def __init__(self, entity_id: str, x: float = 0.0, y: float = 0.0,
                 rotation: float = 0.0, scale_x: float = 1.0, scale_y: float = 1.0,
                 z_order: int = 0):
        self.id = entity_id
        self.x = float(x)
        self.y = float(y)
        self.rotation = float(rotation)
        self.scale_x = float(scale_x)
        self.scale_y = float(scale_y)
        self.z_order = int(z_order)
        self.visible = True
        self.active = True
        self.tags: Set[str] = set()

        # Hierarchy
        self.parent: Optional["Entity2D"] = None
        self.children: List["Entity2D"] = []

        # Cached World Transform
        self.world_x = self.x
        self.world_y = self.y
        self.world_rotation = self.rotation
        self.world_scale_x = self.scale_x
        self.world_scale_y = self.scale_y

        # Attached Subsystem Components
        self.sprite: Optional[Any] = None
        self.body: Optional[Any] = None
        self.light: Optional[Any] = None
        self.trail_id: Optional[str] = None
        self.behavior_tree: Optional[Any] = None
        self.blackboard: Optional[Any] = None

    def add_child(self, child: "Entity2D") -> None:
        if child.parent is self:
            return
        if child.parent is not None:
            child.parent.remove_child(child)
        child.parent = self
        self.children.append(child)

    def remove_child(self, child: "Entity2D") -> None:
        if child in self.children:
            self.children.remove(child)
            child.parent = None

    def update_transforms(self) -> None:
        if self.parent is None:
            self.world_x = self.x
            self.world_y = self.y
            self.world_rotation = self.rotation
            self.world_scale_x = self.scale_x
            self.world_scale_y = self.scale_y
        else:
            rad = math.radians(self.parent.world_rotation)
            ca, sa = math.cos(rad), math.sin(rad)
            lx = self.x * self.parent.world_scale_x
            ly = self.y * self.parent.world_scale_y
            self.world_x = self.parent.world_x + (lx * ca - ly * sa)
            self.world_y = self.parent.world_y + (lx * sa + ly * ca)
            self.world_rotation = (self.parent.world_rotation + self.rotation) % 360.0
            self.world_scale_x = self.parent.world_scale_x * self.scale_x
            self.world_scale_y = self.parent.world_scale_y * self.scale_y

        for ch in self.children:
            ch.update_transforms()


class Scene2D:
    """Manages hierarchical Entity2D graph, component syncing, AI ticking, and batched drawing."""

    def __init__(self, name: str = "MainScene"):
        self.name = name
        self.entities: Dict[str, Entity2D] = {}

    def add_entity(self, entity: Entity2D, parent_id: Optional[str] = None) -> Entity2D:
        self.entities[entity.id] = entity
        if parent_id and parent_id in self.entities:
            self.entities[parent_id].add_child(entity)
        entity.update_transforms()
        return entity

    def get_entity(self, entity_id: str) -> Optional[Entity2D]:
        return self.entities.get(entity_id)

    def remove_entity(self, entity_id: str) -> None:
        ent = self.entities.pop(entity_id, None)
        if ent:
            if ent.parent:
                ent.parent.remove_child(ent)
            for ch in list(ent.children):
                ch.parent = None

    def find_by_tag(self, tag: str) -> List[Entity2D]:
        return [e for e in self.entities.values() if tag in e.tags]

    def update(self, dt: float, trail_renderer: Optional[Any] = None) -> None:
        # 1. Sync physics -> local transforms for root entities with rigid bodies
        for ent in self.entities.values():
            if not ent.active:
                continue
            if ent.body is not None:
                ent.x = ent.body.x
                ent.y = ent.body.y
                if hasattr(ent.body, "rotation") and abs(ent.body.rotation) > 1e-4:
                    ent.rotation = ent.body.rotation

        # 2. Propagate world transforms from roots down
        for ent in self.entities.values():
            if ent.parent is None:
                ent.update_transforms()

        # 3. Sync attached lights, trails, and tick Behavior Trees
        for ent in self.entities.values():
            if not ent.active:
                continue
            if ent.light is not None:
                ent.light.x = ent.world_x
                ent.light.y = ent.world_y
            if trail_renderer is not None and ent.trail_id:
                trail_renderer.emit_point(ent.trail_id, ent.world_x, ent.world_y)
            if ent.behavior_tree is not None and ent.blackboard is not None:
                if hasattr(ent.blackboard, "set_value"):
                    ent.blackboard.set_value("pos", [ent.world_x, ent.world_y])
                ent.behavior_tree.tick(ent, ent.blackboard, dt)

    def render(self, target: pygame.Surface, batch: Any, camera: Optional[Any] = None) -> int:
        if not self.entities:
            return 0

        cam_ox, cam_oy = (0.0, 0.0)
        viewport_rect = None
        if camera is not None:
            cam_ox = camera.x - camera.viewport_width * 0.5
            cam_oy = camera.y - camera.viewport_height * 0.5
            viewport_rect = pygame.Rect(0, 0, camera.viewport_width, camera.viewport_height)

        batch.begin()
        submitted = 0
        for ent in self.entities.values():
            if not ent.visible or ent.sprite is None:
                continue
            surf = getattr(ent.sprite, "surface", None)
            if surf is None:
                continue
            sx = ent.world_x - cam_ox
            sy = ent.world_y - cam_oy
            if getattr(ent.sprite, "anchor", "center") == "center":
                sx -= surf.get_width() * abs(ent.world_scale_x) * 0.5
                sy -= surf.get_height() * abs(ent.world_scale_y) * 0.5

            batch.draw(
                surf,
                sx,
                sy,
                rotation=ent.world_rotation,
                scale_x=ent.world_scale_x,
                scale_y=ent.world_scale_y,
                color=getattr(ent.sprite, "color_tint", (255, 255, 255, 255)),
                alpha=getattr(ent.sprite, "alpha", 1.0),
                z_order=ent.z_order,
            )
            submitted += 1

        if submitted == 0:
            return 0
        return batch.flush(target, viewport_rect=viewport_rect)
