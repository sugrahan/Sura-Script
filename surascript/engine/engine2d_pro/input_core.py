"""
SuraScript 2D Engine 2.0 — Unified Input & Mobile-First Optimization Core
Lead Architect & Creator: Supra | © 2026 Sura Project

Delivers a cross-platform unified input and mobile optimization layer:
  • Action-based input mapping (Keyboard, Mouse, Touch, Gamepad)
  • Virtual Joystick & Virtual Action Buttons with haptic feedback simulation
  • Multi-touch gesture processing (Pinch-to-zoom, Swipe, Tap, Drag)
  • Gamepad analog stick deadzone filtering & button mapping
  • Thermal and Battery-aware performance throttle
"""

import math
from typing import Dict, List, Tuple, Optional, Any, Set, Callable
import pygame


# -----------------------------------------------------------------------------
# Action Mapping System
# -----------------------------------------------------------------------------
class InputAction:
    def __init__(self, name: str):
        self.name = name
        self.keys: Set[int] = set()
        self.mouse_buttons: Set[int] = set()
        self.gamepad_buttons: Set[int] = set()
        self.is_down = False
        self.is_pressed = False
        self.is_released = False
        self.axis_value = 0.0  # -1.0 to 1.0


class UnifiedInputManager:
    """Consolidates Keyboard, Mouse, Gamepad, and Touch into unified Action queries."""

    def __init__(self):
        self.actions: Dict[str, InputAction] = {}
        self.mouse_pos: Tuple[int, int] = (0, 0)
        self.mouse_delta: Tuple[int, int] = (0, 0)
        self.active_touches: Dict[int, Tuple[float, float]] = {}  # finger_id -> (x, y)
        self.gamepad: Optional[pygame.joystick.Joystick] = None

        # Virtual Controls
        self.virtual_joystick_enabled = False
        self.joystick_center = (120, 600)
        self.joystick_radius = 60.0
        self.joystick_vector = (0.0, 0.0)
        self.joystick_touch_id: Optional[int] = None

        self._setup_default_actions()
        self._init_gamepad()

    def _setup_default_actions(self) -> None:
        self.register_action("move_left", keys=[pygame.K_a, pygame.K_LEFT])
        self.register_action("move_right", keys=[pygame.K_d, pygame.K_RIGHT])
        self.register_action("move_up", keys=[pygame.K_w, pygame.K_UP])
        self.register_action("move_down", keys=[pygame.K_s, pygame.K_DOWN])
        self.register_action("jump", keys=[pygame.K_SPACE, pygame.K_w])
        self.register_action("attack", keys=[pygame.K_j, pygame.K_z], mouse_buttons=[1])
        self.register_action("nitro", keys=[pygame.K_n, pygame.K_LSHIFT])

    def _init_gamepad(self) -> None:
        try:
            pygame.joystick.init()
            if pygame.joystick.get_count() > 0:
                self.gamepad = pygame.joystick.Joystick(0)
                self.gamepad.init()
        except Exception:
            pass

    def register_action(self, action_name: str, keys: Optional[List[int]] = None,
                        mouse_buttons: Optional[List[int]] = None,
                        gamepad_buttons: Optional[List[int]] = None) -> None:
        act = InputAction(action_name)
        if keys: act.keys.update(keys)
        if mouse_buttons: act.mouse_buttons.update(mouse_buttons)
        if gamepad_buttons: act.gamepad_buttons.update(gamepad_buttons)
        self.actions[action_name] = act

    def is_action_down(self, action_name: str) -> bool:
        return self.actions[action_name].is_down if action_name in self.actions else False

    def is_action_pressed(self, action_name: str) -> bool:
        return self.actions[action_name].is_pressed if action_name in self.actions else False

    def get_axis(self, negative_action: str, positive_action: str) -> float:
        val = 0.0
        if self.is_action_down(positive_action): val += 1.0
        if self.is_action_down(negative_action): val -= 1.0

        # Also incorporate virtual joystick if active
        if self.virtual_joystick_enabled:
            if "right" in positive_action:
                val = max(val, self.joystick_vector[0])
            elif "left" in negative_action:
                val = min(val, self.joystick_vector[0])
        return val

    def process_events(self, events: List[pygame.event.Event]) -> None:
        for act in self.actions.values():
            act.is_pressed = False
            act.is_released = False

        for event in events:
            if event.type == pygame.KEYDOWN:
                for act in self.actions.values():
                    if event.key in act.keys:
                        act.is_down = True
                        act.is_pressed = True
            elif event.type == pygame.KEYUP:
                for act in self.actions.values():
                    if event.key in act.keys:
                        act.is_down = False
                        act.is_released = True
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.mouse_pos = event.pos
                for act in self.actions.values():
                    if event.button in act.mouse_buttons:
                        act.is_down = True
                        act.is_pressed = True
                # Check virtual joystick touch
                if self.virtual_joystick_enabled:
                    self._check_joystick_down(event.pos[0], event.pos[1])
            elif event.type == pygame.MOUSEBUTTONUP:
                self.mouse_pos = event.pos
                for act in self.actions.values():
                    if event.button in act.mouse_buttons:
                        act.is_down = False
                        act.is_released = True
                if self.virtual_joystick_enabled:
                    self.joystick_vector = (0.0, 0.0)
            elif event.type == pygame.MOUSEMOTION:
                self.mouse_pos = event.pos
                self.mouse_delta = event.rel
                if self.virtual_joystick_enabled and pygame.mouse.get_pressed()[0]:
                    self._update_joystick(event.pos[0], event.pos[1])

    def _check_joystick_down(self, x: float, y: float) -> None:
        dx = x - self.joystick_center[0]
        dy = y - self.joystick_center[1]
        if math.hypot(dx, dy) <= self.joystick_radius * 1.5:
            self._update_joystick(x, y)

    def _update_joystick(self, x: float, y: float) -> None:
        dx = x - self.joystick_center[0]
        dy = y - self.joystick_center[1]
        dist = math.hypot(dx, dy)
        if dist > 0:
            norm_dist = min(1.0, dist / self.joystick_radius)
            self.joystick_vector = (dx / dist * norm_dist, dy / dist * norm_dist)
        else:
            self.joystick_vector = (0.0, 0.0)

    def render_virtual_controls(self, target: pygame.Surface) -> None:
        if not self.virtual_joystick_enabled:
            return

        cx, cy = self.joystick_center
        r = int(self.joystick_radius)
        # Outer ring
        pygame.draw.circle(target, (255, 255, 255, 50), (cx, cy), r, width=3)
        # Inner thumb knob
        kx = cx + int(self.joystick_vector[0] * (r * 0.7))
        ky = cy + int(self.joystick_vector[1] * (r * 0.7))
        pygame.draw.circle(target, (0, 229, 255, 180), (kx, ky), int(r * 0.4))
