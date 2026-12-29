# -*- coding: utf-8 -*-
"""
Sura Vehicle Framework — Vehicle Dynamics, 4-Wheel Suspension, Damage & Customization.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass
class WheelSuspension:
    name: str
    local_offset: Tuple[float, float, float]  # (x, y, z)
    steerable: bool = False
    driven: bool = True
    rest_length: float = 0.45
    spring_stiffness: float = 28000.0
    damper_rate: float = 3400.0
    compression: float = 0.15
    prev_compression: float = 0.15
    normal_force: float = 0.0
    spin_angle_rad: float = 0.0
    punctured: bool = False


@dataclass
class VehicleSpec:
    model_id: str = "sedan_default"
    mass_kg: float = 1350.0
    max_engine_force_n: float = 6800.0
    max_brake_force_n: float = 9200.0
    max_speed_mps: float = 52.0  # ~187 km/h
    max_steer_deg: float = 34.0
    wheelbase_m: float = 2.76
    track_width_m: float = 1.62
    drag_coeff: float = 0.34
    lateral_grip: float = 1.0
    suspension_stiffness: float = 28000.0
    suspension_damper: float = 3400.0


@dataclass
class VehicleDamageModel:
    """Zone-based structural damage model affecting engine output, suspension & tire grip."""

    front: float = 100.0
    rear: float = 100.0
    left: float = 100.0
    right: float = 100.0
    engine: float = 100.0
    tires: Dict[str, float] = field(default_factory=lambda: {"FL": 100.0, "FR": 100.0, "RL": 100.0, "RR": 100.0})

    def apply_impact(self, zone: str, impulse_kn: float) -> Dict[str, Any]:
        z = zone.lower().strip()
        dmg = max(0.0, float(impulse_kn) * 2.5)
        if z in ("front", "rear", "left", "right"):
            setattr(self, z, max(0.0, getattr(self, z) - dmg))
        if z == "front":
            self.engine = max(0.0, self.engine - dmg * 0.65)
        elif z in self.tires or z.upper() in self.tires:
            key = z.upper()
            self.tires[key] = max(0.0, self.tires[key] - dmg * 1.2)
        if z in ("left", "front"):
            self.tires["FL"] = max(0.0, self.tires["FL"] - dmg * 0.35)
        if z in ("right", "front"):
            self.tires["FR"] = max(0.0, self.tires["FR"] - dmg * 0.35)
        return self.status()

    def repair_all(self) -> None:
        self.front = self.rear = self.left = self.right = self.engine = 100.0
        for k in self.tires:
            self.tires[k] = 100.0

    @property
    def engine_power_multiplier(self) -> float:
        return 0.0 if self.engine <= 5.0 else max(0.25, self.engine / 100.0)

    @property
    def grip_multiplier(self) -> float:
        avg_tire = sum(self.tires.values()) / max(1, len(self.tires))
        return max(0.30, avg_tire / 100.0)

    def status(self) -> Dict[str, Any]:
        return {
            "front": round(self.front, 1),
            "rear": round(self.rear, 1),
            "left": round(self.left, 1),
            "right": round(self.right, 1),
            "engine": round(self.engine, 1),
            "smoking": self.engine < 40.0,
            "stalled": self.engine <= 5.0,
            "tires": {k: round(v, 1) for k, v in self.tires.items()},
        }


@dataclass
class VehicleCustomization:
    """Visual + mechanical upgrade profile shared across projects."""

    paint_rgb: Tuple[float, float, float] = (0.14, 0.43, 0.82)
    metallic: float = 0.75
    roughness: float = 0.22
    wheel_style: str = "sport_alloy"
    spoiler_enabled: bool = False
    engine_level: int = 1      # 1..5
    suspension_level: int = 1  # 1..5
    brake_level: int = 1       # 1..5
    tire_compound: str = "street"  # street | sport | offroad

    def apply_to_spec(self, base: VehicleSpec) -> VehicleSpec:
        eng_mult = 1.0 + (max(1, self.engine_level) - 1) * 0.14
        brk_mult = 1.0 + (max(1, self.brake_level) - 1) * 0.12
        susp_mult = 1.0 + (max(1, self.suspension_level) - 1) * 0.10
        grip_map = {"street": 1.0, "sport": 1.22, "offroad": 1.08}
        grip_mult = grip_map.get(self.tire_compound, 1.0) + (0.05 if self.spoiler_enabled else 0.0)
        return VehicleSpec(
            model_id=base.model_id,
            mass_kg=base.mass_kg,
            max_engine_force_n=base.max_engine_force_n * eng_mult,
            max_brake_force_n=base.max_brake_force_n * brk_mult,
            max_speed_mps=base.max_speed_mps * (1.0 + (self.engine_level - 1) * 0.08),
            max_steer_deg=base.max_steer_deg,
            wheelbase_m=base.wheelbase_m,
            track_width_m=base.track_width_m,
            drag_coeff=base.drag_coeff,
            lateral_grip=base.lateral_grip * grip_mult,
            suspension_stiffness=base.suspension_stiffness * susp_mult,
            suspension_damper=base.suspension_damper * susp_mult,
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class VehiclePhysicsBody:
    """Real-time 4-wheel vehicle physics, Ackermann steering & spring-damper suspension."""

    def __init__(
        self,
        vehicle_id: str,
        spec: Optional[VehicleSpec] = None,
        customization: Optional[VehicleCustomization] = None,
        pos: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        yaw_rad: float = 0.0,
    ):
        self.vehicle_id = vehicle_id
        self.base_spec = spec or VehicleSpec()
        self.customization = customization or VehicleCustomization()
        self.spec = self.customization.apply_to_spec(self.base_spec)
        self.damage = VehicleDamageModel()

        self.x, self.y, self.z = float(pos[0]), float(pos[1]), float(pos[2])
        self.vx, self.vy, self.vz = 0.0, 0.0, 0.0
        self.yaw = float(yaw_rad)
        self.pitch = 0.0
        self.roll = 0.0
        self.steer_angle = 0.0
        self.rpm = 850.0
        self.gear = 1
        self.lateral_slip = 0.0

        hw = self.spec.track_width_m * 0.5
        hl = self.spec.wheelbase_m * 0.5
        self.wheels: List[WheelSuspension] = [
            WheelSuspension("FL", (-hw, 0.35, hl), steerable=True, driven=True,
                            spring_stiffness=self.spec.suspension_stiffness, damper_rate=self.spec.suspension_damper),
            WheelSuspension("FR", (hw, 0.35, hl), steerable=True, driven=True,
                            spring_stiffness=self.spec.suspension_stiffness, damper_rate=self.spec.suspension_damper),
            WheelSuspension("RL", (-hw, 0.35, -hl), steerable=False, driven=True,
                            spring_stiffness=self.spec.suspension_stiffness, damper_rate=self.spec.suspension_damper),
            WheelSuspension("RR", (hw, 0.35, -hl), steerable=False, driven=True,
                            spring_stiffness=self.spec.suspension_stiffness, damper_rate=self.spec.suspension_damper),
        ]

    @property
    def speed_mps(self) -> float:
        return math.hypot(self.vx, self.vz)

    @property
    def speed_kmh(self) -> float:
        return self.speed_mps * 3.6

    def refresh_customization(self) -> None:
        self.spec = self.customization.apply_to_spec(self.base_spec)
        for w in self.wheels:
            w.spring_stiffness = self.spec.suspension_stiffness
            w.damper_rate = self.spec.suspension_damper

    def step(
        self,
        dt: float,
        throttle: float = 0.0,
        brake: float = 0.0,
        steer_input: float = 0.0,
        handbrake: bool = False,
        ground_height_fn: Optional[Callable[[float, float], float]] = None,
        surface_grip_mult: float = 1.0,
    ) -> Dict[str, Any]:
        dt = max(1e-4, min(0.05, float(dt)))
        throttle = max(-1.0, min(1.0, float(throttle)))
        brake = max(0.0, min(1.0, float(brake)))
        steer_input = max(-1.0, min(1.0, float(steer_input)))

        # Forward and right unit vectors in XZ
        fx, fz = math.sin(self.yaw), math.cos(self.yaw)
        rx, rz = fz, -fx

        # Decompose velocity into forward & lateral speeds
        v_forward = self.vx * fx + self.vz * fz
        v_lateral = self.vx * rx + self.vz * rz

        # Suspension per-wheel spring-damper step
        total_up_force = 0.0
        for w in self.wheels:
            wx = self.x + w.local_offset[0] * rx + w.local_offset[2] * fx
            wz = self.z + w.local_offset[0] * rz + w.local_offset[2] * fz
            ground_y = ground_height_fn(wx, wz) if ground_height_fn else 0.0
            wheel_clear = (self.y + w.local_offset[1]) - ground_y
            comp = max(0.0, min(w.rest_length, w.rest_length - wheel_clear))
            vel_comp = (comp - w.prev_compression) / dt
            w.prev_compression = comp
            w.compression = comp
            f_susp = max(0.0, w.spring_stiffness * comp + w.damper_rate * vel_comp) if comp > 0 else 0.0
            w.normal_force = f_susp
            total_up_force += f_susp
            w.punctured = self.damage.tires.get(w.name, 100.0) <= 10.0
            w.spin_angle_rad = (w.spin_angle_rad + (v_forward / 0.36) * dt) % math.tau

        # Vertical integration against gravity
        gravity_n = self.spec.mass_kg * 9.81
        ay = (total_up_force - gravity_n) / self.spec.mass_kg
        self.vy = (self.vy + ay * dt) * 0.92
        self.y += self.vy * dt
        base_g = ground_height_fn(self.x, self.z) if ground_height_fn else 0.0
        if self.y < base_g:
            self.y = base_g
            self.vy = max(0.0, self.vy)

        # Effective grip (damage + weather/road wetness + handbrake)
        eff_grip = self.spec.lateral_grip * self.damage.grip_multiplier * max(0.15, float(surface_grip_mult))
        if handbrake:
            eff_grip *= 0.45

        # Longitudinal force (engine - braking - aero drag - rolling resistance)
        drive_force = throttle * self.spec.max_engine_force_n * self.damage.engine_power_multiplier * min(1.0, eff_grip)
        if abs(v_forward) >= self.spec.max_speed_mps and throttle > 0:
            drive_force = 0.0

        brake_mag = brake * self.spec.max_brake_force_n + (self.spec.max_brake_force_n * 0.7 if handbrake else 0.0)
        brake_force = -math.copysign(min(abs(v_forward) * self.spec.mass_kg / dt, brake_mag), v_forward) if abs(v_forward) > 0.05 else 0.0
        aero_drag = -0.5 * 1.225 * self.spec.drag_coeff * 2.2 * v_forward * abs(v_forward)
        roll_drag = -v_forward * 18.0
        a_long = (drive_force + brake_force + aero_drag + roll_drag) / self.spec.mass_kg
        v_forward += a_long * dt

        # Lateral tire friction damping
        lat_damping = max(0.0, 1.0 - min(0.95, eff_grip * 6.5 * dt))
        self.lateral_slip = abs(v_lateral)
        v_lateral *= lat_damping

        # Ackermann steering
        max_steer_rad = math.radians(self.spec.max_steer_deg)
        target_steer = steer_input * max_steer_rad
        self.steer_angle += (target_steer - self.steer_angle) * min(1.0, 10.0 * dt)
        if abs(v_forward) > 0.25:
            angular_vel = (v_forward / max(1.0, self.spec.wheelbase_m)) * math.tan(self.steer_angle)
            self.yaw += angular_vel * dt

        # Pitch/roll body visual lean
        self.pitch = max(-0.12, min(0.12, -a_long * 0.012))
        self.roll = max(-0.14, min(0.14, self.steer_angle * (v_forward / max(8.0, self.spec.max_speed_mps)) * 0.35))

        # Reconstruct world XZ velocity & integrate position
        fx, fz = math.sin(self.yaw), math.cos(self.yaw)
        rx, rz = fz, -fx
        self.vx = v_forward * fx + v_lateral * rx
        self.vz = v_forward * fz + v_lateral * rz
        self.x += self.vx * dt
        self.z += self.vz * dt

        # RPM & Automatic 6-speed gearbox simulation
        spd = abs(v_forward)
        self.gear = min(6, max(1, int(spd // 9.0) + 1))
        gear_ratio = 1.0 / (0.35 + self.gear * 0.22)
        self.rpm = max(850.0, min(7200.0, 850.0 + spd * 115.0 * gear_ratio + abs(throttle) * 1400.0))

        return self.telemetry()

    def telemetry(self) -> Dict[str, Any]:
        return {
            "vehicle_id": self.vehicle_id,
            "pos": [round(self.x, 3), round(self.y, 3), round(self.z, 3)],
            "speed_kmh": round(self.speed_kmh, 2),
            "gear": self.gear,
            "rpm": round(self.rpm, 0),
            "yaw_deg": round(math.degrees(self.yaw) % 360.0, 2),
            "lateral_slip": round(self.lateral_slip, 3),
            "suspension_compressions": {w.name: round(w.compression, 3) for w in self.wheels},
            "damage": self.damage.status(),
        }
