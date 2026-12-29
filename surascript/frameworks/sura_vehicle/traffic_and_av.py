# -*- coding: utf-8 -*-
"""
Sura Vehicle Framework — Lane-Based Traffic Simulation, Follow Camera & RPM Audio.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class TrafficAgent:
    agent_id: str
    lane_id: str
    progress_m: float
    speed_mps: float
    max_speed_mps: float = 13.8  # ~50 km/h city speed
    x: float = 0.0
    z: float = 0.0
    yaw_rad: float = 0.0
    stopped_for_signal: bool = False


class TrafficManager:
    """Deterministic city traffic simulation operating over GIS/procedural road polylines."""

    def __init__(self, min_safe_gap_m: float = 8.0, signal_cycle_sec: float = 16.0):
        self.lanes: Dict[str, List[Tuple[float, float]]] = {}
        self.lane_lengths: Dict[str, float] = {}
        self.agents: Dict[str, TrafficAgent] = {}
        self.min_safe_gap_m = max(3.0, float(min_safe_gap_m))
        self.signal_cycle_sec = max(4.0, float(signal_cycle_sec))
        self.clock_sec = 0.0
        self.signal_state = "green"  # green | amber | red

    def add_lane(self, lane_id: str, polyline_xz: List[Tuple[float, float]]) -> float:
        if len(polyline_xz) < 2:
            return 0.0
        total = 0.0
        for i in range(len(polyline_xz) - 1):
            total += math.hypot(polyline_xz[i + 1][0] - polyline_xz[i][0], polyline_xz[i + 1][1] - polyline_xz[i][1])
        self.lanes[lane_id] = list(polyline_xz)
        self.lane_lengths[lane_id] = total
        return total

    def spawn_agent(self, agent_id: str, lane_id: str, progress_m: float = 0.0, max_speed_kmh: float = 50.0) -> TrafficAgent:
        if lane_id not in self.lanes:
            raise KeyError(f"Şerit bulunamadı: {lane_id}")
        ag = TrafficAgent(
            agent_id=agent_id,
            lane_id=lane_id,
            progress_m=float(progress_m),
            speed_mps=float(max_speed_kmh) / 3.6 * 0.5,
            max_speed_mps=float(max_speed_kmh) / 3.6,
        )
        self.agents[agent_id] = ag
        self._update_agent_pose(ag)
        return ag

    def _update_agent_pose(self, ag: TrafficAgent) -> None:
        pts = self.lanes[ag.lane_id]
        total = max(1e-3, self.lane_lengths[ag.lane_id])
        dist = ag.progress_m % total
        acc = 0.0
        for i in range(len(pts) - 1):
            x0, z0 = pts[i]
            x1, z1 = pts[i + 1]
            seg = math.hypot(x1 - x0, z1 - z0)
            if acc + seg >= dist and seg > 1e-4:
                t = (dist - acc) / seg
                ag.x = x0 + (x1 - x0) * t
                ag.z = z0 + (z1 - z0) * t
                ag.yaw_rad = math.atan2(x1 - x0, z1 - z0)
                return
            acc += seg
        ag.x, ag.z = pts[-1]

    def step(self, dt: float, traffic_density_scale: float = 1.0) -> Dict[str, Any]:
        dt = max(1e-4, float(dt))
        self.clock_sec += dt
        phase = self.clock_sec % self.signal_cycle_sec
        if phase < self.signal_cycle_sec * 0.55:
            self.signal_state = "green"
        elif phase < self.signal_cycle_sec * 0.70:
            self.signal_state = "amber"
        else:
            self.signal_state = "red"

        # Group agents per lane sorted by progress for gap braking
        by_lane: Dict[str, List[TrafficAgent]] = {}
        for ag in self.agents.values():
            by_lane.setdefault(ag.lane_id, []).append(ag)

        for lane_id, lane_agents in by_lane.items():
            lane_len = max(1.0, self.lane_lengths[lane_id])
            lane_agents.sort(key=lambda a: a.progress_m % lane_len)
            for idx, ag in enumerate(lane_agents):
                must_brake = False
                # Signal stop near end of lane
                rem = lane_len - (ag.progress_m % lane_len)
                if self.signal_state in ("red", "amber") and rem < 12.0:
                    must_brake = True
                    ag.stopped_for_signal = True
                else:
                    ag.stopped_for_signal = False

                # Vehicle ahead spacing check
                if len(lane_agents) > 1:
                    nxt = lane_agents[(idx + 1) % len(lane_agents)]
                    gap = ((nxt.progress_m % lane_len) - (ag.progress_m % lane_len)) % lane_len
                    if 0.0 < gap < self.min_safe_gap_m:
                        must_brake = True

                target_v = 0.0 if must_brake else ag.max_speed_mps * max(0.3, min(1.2, traffic_density_scale))
                accel = -9.0 if must_brake else 3.5
                ag.speed_mps = max(0.0, min(target_v if not must_brake else ag.max_speed_mps, ag.speed_mps + accel * dt))
                if must_brake and ag.speed_mps < 0.2:
                    ag.speed_mps = 0.0
                ag.progress_m = (ag.progress_m + ag.speed_mps * dt) % lane_len
                self._update_agent_pose(ag)

        return {
            "signal": self.signal_state,
            "active_vehicles": len(self.agents),
            "moving_vehicles": sum(1 for a in self.agents.values() if a.speed_mps > 0.2),
        }


class VehicleCameraRig:
    """Chase, hood, and orbit vehicle camera with speed-reactive FOV."""

    def __init__(self, mode: str = "chase", follow_distance: float = 6.5, height_offset: float = 2.4):
        self.mode = mode  # chase | hood | orbit
        self.follow_distance = follow_distance
        self.height_offset = height_offset
        self.cam_pos: List[float] = [0.0, 2.4, -6.5]
        self.look_at: List[float] = [0.0, 0.8, 0.0]
        self.fov_deg: float = 65.0

    def update(self, vx: float, vy: float, vz: float, yaw_rad: float, speed_kmh: float, dt: float) -> Dict[str, Any]:
        fx, fz = math.sin(yaw_rad), math.cos(yaw_rad)
        if self.mode == "hood":
            tx, ty, tz = vx + fx * 0.9, vy + 1.35, vz + fz * 0.9
            lx, ly, lz = vx + fx * 15.0, vy + 1.1, vz + fz * 15.0
        else:
            tx = vx - fx * self.follow_distance
            ty = vy + self.height_offset
            tz = vz - fz * self.follow_distance
            lx, ly, lz = vx + fx * 4.0, vy + 0.9, vz + fz * 4.0

        alpha = min(1.0, max(0.05, float(dt) * 8.0))
        self.cam_pos[0] += (tx - self.cam_pos[0]) * alpha
        self.cam_pos[1] += (ty - self.cam_pos[1]) * alpha
        self.cam_pos[2] += (tz - self.cam_pos[2]) * alpha
        self.look_at = [lx, ly, lz]
        self.fov_deg = min(92.0, 65.0 + max(0.0, speed_kmh) * 0.14)
        return {"cam_pos": list(self.cam_pos), "look_at": list(self.look_at), "fov": round(self.fov_deg, 2)}


class VehicleAudioController:
    """Synthesizes engine RPM pitch/amplitude & tire squeal telemetry (integrates safely with AudioEngine)."""

    def __init__(self, audio_engine: Optional[Any] = None):
        self.audio_engine = audio_engine
        self.engine_pitch_hz: float = 65.0
        self.tire_squeal_level: float = 0.0

    def update(self, rpm: float, lateral_slip: float, emit_beep: bool = False) -> Dict[str, Any]:
        self.engine_pitch_hz = round(50.0 + (max(600.0, rpm) / 7200.0) * 190.0, 1)
        self.tire_squeal_level = round(max(0.0, min(1.0, (lateral_slip - 1.5) / 6.0)), 3)
        if emit_beep and self.audio_engine is not None and hasattr(self.audio_engine, "beep"):
            self.audio_engine.beep(int(self.engine_pitch_hz), 40)
        return {
            "engine_pitch_hz": self.engine_pitch_hz,
            "tire_squeal_level": self.tire_squeal_level,
        }
