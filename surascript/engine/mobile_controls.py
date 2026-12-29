"""
SuraScript Mobile Touch & Virtual Controller Engine.
Provides virtual D-Pad, action buttons (A, B, X, Y), menu controls, and haptic feedback
for running SuraScript games on Android and touch-enabled mobile devices.

Designed and engineered by Supra for SuraScript 2027.01 Genesis Edition.
"""

import math
import sys
import time
from typing import Dict, List, Optional, Tuple, Set, Callable, Any


class TouchZone:
    """Represents an interactive on-screen touch zone or virtual button."""

    def __init__(
        self,
        zone_id: str,
        label: str,
        key_name: str,
        cx: float,
        cy: float,
        radius: float = 32.0,
        shape: str = "circle",
        width: float = 64.0,
        height: float = 64.0,
        color_normal: Tuple[int, int, int, int] = (40, 44, 52, 160),
        color_pressed: Tuple[int, int, int, int] = (0, 229, 255, 230),
        text_color: Tuple[int, int, int] = (255, 255, 255),
    ):
        self.zone_id = zone_id
        self.label = label
        self.key_name = key_name
        self.cx = cx
        self.cy = cy
        self.radius = radius
        self.shape = shape
        self.width = width
        self.height = height
        self.color_normal = color_normal
        self.color_pressed = color_pressed
        self.text_color = text_color
        self.is_pressed = False
        self.active_pointer_id: Optional[int] = None

    def contains(self, px: float, py: float) -> bool:
        """Check if pointer coordinate (px, py) lies within this touch zone."""
        if self.shape == "circle":
            dx = px - self.cx
            dy = py - self.cy
            return (dx * dx + dy * dy) <= (self.radius * self.radius)
        elif self.shape == "rect":
            half_w = self.width / 2.0
            half_h = self.height / 2.0
            return (self.cx - half_w <= px <= self.cx + half_w) and (self.cy - half_h <= py <= self.cy + half_h)
        return False


class VirtualDPad:
    """
    Virtual 4-Way / 8-Way Directional Pad.
    Computes directional input (UP, DOWN, LEFT, RIGHT) based on radial touch offset.
    """

    def __init__(self, cx: float, cy: float, outer_radius: float = 80.0, deadzone_radius: float = 18.0):
        self.cx = cx
        self.cy = cy
        self.outer_radius = outer_radius
        self.deadzone_radius = deadzone_radius
        self.active_pointer_id: Optional[int] = None
        self.current_touch_pos: Optional[Tuple[float, float]] = None
        self.active_directions: Set[str] = set()

    def contains(self, px: float, py: float) -> bool:
        dx = px - self.cx
        dy = py - self.cy
        return (dx * dx + dy * dy) <= (self.outer_radius * 1.25) ** 2

    def update_touch(self, px: float, py: float) -> Set[str]:
        """Update touch position and return active directional keys ('w', 's', 'a', 'd')."""
        self.current_touch_pos = (px, py)
        dx = px - self.cx
        dy = py - self.cy
        dist_sq = dx * dx + dy * dy

        self.active_directions.clear()
        if dist_sq < (self.deadzone_radius * self.deadzone_radius):
            return self.active_directions

        # Calculate angle in degrees: 0° is Right (+X), 90° is Down (+Y in screen coords)
        angle = math.degrees(math.atan2(dy, dx))
        if angle < 0:
            angle += 360.0

        # 8-way directional slice resolution (each octant is 45°)
        # Octant boundaries: Right (337.5 to 22.5), Down-Right (22.5 to 67.5), Down (67.5 to 112.5), etc.
        if 337.5 <= angle or angle < 22.5:
            self.active_directions.add("d")
            self.active_directions.add("RIGHT")
        elif 22.5 <= angle < 67.5:
            self.active_directions.add("d")
            self.active_directions.add("RIGHT")
            self.active_directions.add("s")
            self.active_directions.add("DOWN")
        elif 67.5 <= angle < 112.5:
            self.active_directions.add("s")
            self.active_directions.add("DOWN")
        elif 112.5 <= angle < 157.5:
            self.active_directions.add("a")
            self.active_directions.add("LEFT")
            self.active_directions.add("s")
            self.active_directions.add("DOWN")
        elif 157.5 <= angle < 202.5:
            self.active_directions.add("a")
            self.active_directions.add("LEFT")
        elif 202.5 <= angle < 247.5:
            self.active_directions.add("a")
            self.active_directions.add("LEFT")
            self.active_directions.add("w")
            self.active_directions.add("UP")
        elif 247.5 <= angle < 292.5:
            self.active_directions.add("w")
            self.active_directions.add("UP")
        elif 292.5 <= angle < 337.5:
            self.active_directions.add("d")
            self.active_directions.add("RIGHT")
            self.active_directions.add("w")
            self.active_directions.add("UP")

        return self.active_directions

    def release(self):
        self.active_pointer_id = None
        self.current_touch_pos = None
        self.active_directions.clear()


class MobileControlsManager:
    """
    Master Mobile Input Controller for SuraScript.
    Coordinates virtual D-Pad, touch buttons, multi-touch tracking,
    and automatic injection into SuraScript's non-blocking InputEngine.
    """

    def __init__(self, screen_width: int = 800, screen_height: int = 480):
        self.enabled: bool = True
        self.screen_width: int = screen_width
        self.screen_height: int = screen_height
        self.orientation: str = "landscape"  # "landscape" or "portrait"
        self.layout_mode: str = "dpad_actions"  # "dpad_actions", "analog_actions", "minimal"
        self.opacity: float = 0.70
        self.haptic_enabled: bool = True

        # Components
        self.dpad: Optional[VirtualDPad] = None
        self.buttons: Dict[str, TouchZone] = {}

        # Multi-touch pointers tracker: {pointer_id: (x, y)}
        self.active_pointers: Dict[int, Tuple[float, float]] = {}

        # Currently pressed keys in mobile manager
        self.pressed_keys: Set[str] = set()

        # External callbacks (e.g. Android JNI vibration)
        self.vibration_callback: Optional[Callable[[int], None]] = None

        # Build initial layout
        self.rebuild_layout(screen_width, screen_height, self.orientation)

    def rebuild_layout(self, width: int, height: int, orientation: str = "landscape"):
        """Arranges D-Pad and action buttons ergonomically according to display dimensions."""
        self.screen_width = width
        self.screen_height = height
        self.orientation = orientation
        self.buttons.clear()

        # Scale elements proportionally based on screen height
        base_h = max(240, height)
        btn_r = min(42.0, max(24.0, base_h * 0.08))
        dpad_r = min(88.0, max(52.0, base_h * 0.17))
        deadzone_r = dpad_r * 0.25

        if orientation == "portrait":
            # Portrait Layout: Viewport on top, controls cluster on bottom third
            dpad_cx = width * 0.28
            dpad_cy = height - dpad_r - 28.0
            self.dpad = VirtualDPad(dpad_cx, dpad_cy, outer_radius=dpad_r, deadzone_radius=deadzone_r)

            # Action Buttons on right side
            act_cx = width * 0.74
            act_cy = height - dpad_r - 28.0

            # Button A (Action / Space)
            self.buttons["btn_a"] = TouchZone(
                "btn_a", "A", "SPACE", act_cx + btn_r * 1.1, act_cy + btn_r * 0.4,
                radius=btn_r, color_normal=(39, 174, 96, 170), color_pressed=(46, 204, 113, 240)
            )
            # Button B (Cancel / Escape / Back)
            self.buttons["btn_b"] = TouchZone(
                "btn_b", "B", "ESCAPE", act_cx, act_cy + btn_r * 1.3,
                radius=btn_r, color_normal=(192, 57, 43, 170), color_pressed=(231, 76, 60, 240)
            )
            # Button X (Interact / Attack / 1)
            self.buttons["btn_x"] = TouchZone(
                "btn_x", "X", "1", act_cx, act_cy - btn_r * 0.6,
                radius=btn_r, color_normal=(41, 128, 185, 170), color_pressed=(52, 152, 219, 240)
            )
            # Button H (Health Potion)
            self.buttons["btn_h"] = TouchZone(
                "btn_h", "♥", "h", act_cx - btn_r * 1.1, act_cy + btn_r * 0.4,
                radius=btn_r * 0.85, color_normal=(142, 68, 173, 170), color_pressed=(155, 89, 182, 240)
            )
        else:
            # Landscape Layout: D-Pad bottom-left corner, Action Buttons bottom-right corner
            margin_left = dpad_r + max(16.0, width * 0.03)
            margin_bottom = dpad_r + max(16.0, height * 0.05)
            self.dpad = VirtualDPad(margin_left, height - margin_bottom, outer_radius=dpad_r, deadzone_radius=deadzone_r)

            # Diamond cluster for A, B, X, Y on right edge
            center_x = width - margin_left + 15.0
            center_y = height - margin_bottom

            # A Button (Primary Action: Space / Enter)
            self.buttons["btn_a"] = TouchZone(
                "btn_a", "A", "SPACE", center_x + btn_r * 1.25, center_y,
                radius=btn_r, color_normal=(39, 174, 96, 170), color_pressed=(46, 204, 113, 240)
            )
            # B Button (Back / Escape)
            self.buttons["btn_b"] = TouchZone(
                "btn_b", "B", "ESCAPE", center_x, center_y + btn_r * 1.25,
                radius=btn_r, color_normal=(192, 57, 43, 170), color_pressed=(231, 76, 60, 240)
            )
            # X Button (Attack / Key 1)
            self.buttons["btn_x"] = TouchZone(
                "btn_x", "X", "1", center_x - btn_r * 1.25, center_y,
                radius=btn_r, color_normal=(41, 128, 185, 170), color_pressed=(52, 152, 219, 240)
            )
            # Y Button / Potion (Health / H)
            self.buttons["btn_h"] = TouchZone(
                "btn_h", "♥", "h", center_x, center_y - btn_r * 1.25,
                radius=btn_r, color_normal=(142, 68, 173, 170), color_pressed=(155, 89, 182, 240)
            )

        # Global Top Utility Bar: Menu / Pause Button
        menu_w, menu_h = 48.0, 36.0
        self.buttons["btn_menu"] = TouchZone(
            "btn_menu", "☰", "ESCAPE",
            cx=width - 34.0, cy=24.0,
            shape="rect", width=menu_w, height=menu_h,
            color_normal=(50, 50, 50, 150), color_pressed=(100, 100, 100, 230)
        )

    def handle_pointer_down(self, px: float, py: float, pointer_id: int = 0) -> List[str]:
        """Called when a finger/pointer touches down."""
        if not self.enabled:
            return []

        self.active_pointers[pointer_id] = (px, py)
        triggered_keys: List[str] = []

        # Check Action Buttons first
        hit_button = False
        for btn in self.buttons.values():
            if btn.contains(px, py):
                btn.is_pressed = True
                btn.active_pointer_id = pointer_id
                self.pressed_keys.add(btn.key_name)
                triggered_keys.append(btn.key_name)
                hit_button = True
                self.trigger_haptic(25)
                break

        # Check D-Pad
        if not hit_button and self.dpad and self.dpad.contains(px, py):
            self.dpad.active_pointer_id = pointer_id
            directions = self.dpad.update_touch(px, py)
            for d in directions:
                self.pressed_keys.add(d)
                triggered_keys.append(d)
            if directions:
                self.trigger_haptic(15)

        return triggered_keys

    def handle_pointer_move(self, px: float, py: float, pointer_id: int = 0) -> List[str]:
        """Called when an active pointer moves/drags."""
        if not self.enabled:
            return []

        self.active_pointers[pointer_id] = (px, py)
        active_keys: List[str] = []

        # Update D-Pad if this pointer controls the D-Pad
        if self.dpad and self.dpad.active_pointer_id == pointer_id:
            # Clear previous dpad directions from pressed_keys
            for prev_dir in self.dpad.active_directions:
                self.pressed_keys.discard(prev_dir)

            directions = self.dpad.update_touch(px, py)
            for d in directions:
                self.pressed_keys.add(d)
                active_keys.append(d)

        # Update button touches
        for btn in self.buttons.values():
            if btn.active_pointer_id == pointer_id:
                if not btn.contains(px, py):
                    btn.is_pressed = False
                    btn.active_pointer_id = None
                    self.pressed_keys.discard(btn.key_name)
            elif btn.contains(px, py) and btn.active_pointer_id is None:
                btn.is_pressed = True
                btn.active_pointer_id = pointer_id
                self.pressed_keys.add(btn.key_name)
                active_keys.append(btn.key_name)

        return active_keys

    def handle_pointer_up(self, pointer_id: int = 0) -> List[str]:
        """Called when a finger/pointer releases."""
        if not self.enabled:
            return []

        self.active_pointers.pop(pointer_id, None)
        released_keys: List[str] = []

        # Release D-Pad if owned by this pointer
        if self.dpad and self.dpad.active_pointer_id == pointer_id:
            for d in self.dpad.active_directions:
                self.pressed_keys.discard(d)
                released_keys.append(d)
            self.dpad.release()

        # Release buttons owned by this pointer
        for btn in self.buttons.values():
            if btn.active_pointer_id == pointer_id:
                btn.is_pressed = False
                btn.active_pointer_id = None
                self.pressed_keys.discard(btn.key_name)
                released_keys.append(btn.key_name)

        return released_keys

    def inject_to_input_engine(self, input_engine: Any):
        """
        Pushes all currently held mobile keys into SuraScript's InputEngine.
        Allows seamless compatibility with any SuraScript game loop!
        """
        if not self.enabled or not self.pressed_keys:
            return

        lock = getattr(input_engine, "_lock", None)
        key_queue = getattr(input_engine, "key_queue", None)

        if key_queue is not None:
            if lock:
                with lock:
                    for k in self.pressed_keys:
                        key_queue.append(k)
            else:
                for k in self.pressed_keys:
                    key_queue.append(k)

    def trigger_haptic(self, duration_ms: int = 30):
        """Triggers vibration feedback if haptic is enabled and callback exists."""
        if self.haptic_enabled and self.vibration_callback:
            try:
                self.vibration_callback(duration_ms)
            except Exception:
                pass

    def get_render_primitives(self) -> List[Dict[str, Any]]:
        """
        Returns serializable render specifications for any graphical frontend
        (Pygame, Pyglet, Android Canvas, WebGL, etc.) to draw virtual controls overlay.
        """
        if not self.enabled:
            return []

        primitives: List[Dict[str, Any]] = []

        # D-Pad Outer Ring & Center
        if self.dpad:
            # Outer Ring
            primitives.append({
                "type": "circle",
                "id": "dpad_outer",
                "cx": self.dpad.cx,
                "cy": self.dpad.cy,
                "radius": self.dpad.outer_radius,
                "color": (28, 32, 40, int(150 * self.opacity)),
                "border_color": (0, 229, 255, int(180 * self.opacity)),
                "border_width": 3,
                "label": ""
            })
            # 4 Direction Indicators (Up, Down, Left, Right)
            r = self.dpad.outer_radius * 0.65
            dirs = [
                ("▲", self.dpad.cx, self.dpad.cy - r, "w" in self.dpad.active_directions),
                ("▼", self.dpad.cx, self.dpad.cy + r, "s" in self.dpad.active_directions),
                ("◀", self.dpad.cx - r, self.dpad.cy, "a" in self.dpad.active_directions),
                ("▶", self.dpad.cx + r, self.dpad.cy, "d" in self.dpad.active_directions),
            ]
            for arrow, ax, ay, active in dirs:
                primitives.append({
                    "type": "text",
                    "id": f"dpad_{arrow}",
                    "cx": ax,
                    "cy": ay,
                    "label": arrow,
                    "color": (0, 229, 255, 255) if active else (200, 200, 200, 180),
                    "font_size": 22
                })

            # Inner Thumb Stick / Touch Feedback
            stick_cx = self.dpad.current_touch_pos[0] if self.dpad.current_touch_pos else self.dpad.cx
            stick_cy = self.dpad.current_touch_pos[1] if self.dpad.current_touch_pos else self.dpad.cy
            # Clamp stick inside outer radius
            dx = stick_cx - self.dpad.cx
            dy = stick_cy - self.dpad.cy
            dist = math.hypot(dx, dy)
            max_stick_r = self.dpad.outer_radius * 0.75
            if dist > max_stick_r:
                stick_cx = self.dpad.cx + (dx / dist) * max_stick_r
                stick_cy = self.dpad.cy + (dy / dist) * max_stick_r

            primitives.append({
                "type": "circle",
                "id": "dpad_thumb",
                "cx": stick_cx,
                "cy": stick_cy,
                "radius": self.dpad.deadzone_radius * 1.4,
                "color": (0, 229, 255, int(220 * self.opacity)) if self.dpad.active_directions else (60, 68, 80, int(180 * self.opacity)),
                "border_color": (255, 255, 255, int(200 * self.opacity)),
                "border_width": 2,
                "label": ""
            })

        # Action & Utility Buttons
        for btn in self.buttons.values():
            color = btn.color_pressed if btn.is_pressed else btn.color_normal
            # Apply global opacity
            c = (color[0], color[1], color[2], int(color[3] * (self.opacity / 0.7)))
            primitives.append({
                "type": btn.shape,
                "id": btn.zone_id,
                "cx": btn.cx,
                "cy": btn.cy,
                "radius": btn.radius,
                "width": btn.width,
                "height": btn.height,
                "color": c,
                "border_color": (255, 255, 255, 200) if btn.is_pressed else (120, 120, 140, 120),
                "border_width": 2 if btn.is_pressed else 1,
                "label": btn.label,
                "font_size": int(btn.radius * 0.7) if btn.shape == "circle" else 14,
                "text_color": btn.text_color
            })

        return primitives
