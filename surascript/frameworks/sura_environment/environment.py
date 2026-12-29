# -*- coding: utf-8 -*-
"""
Sura Environment Framework — Day/Night Astronomical Cycle, Dynamic Weather,
Traffic/NPC Population Director & 3D Positional Spatial Audio.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


WEATHER_PRESETS: Dict[str, Dict[str, Any]] = {
    "clear":  {"fog_density": 0.008, "rain_intensity": 0.0, "road_grip": 1.00, "sun_mult": 1.00, "wind_mps": 2.0},
    "cloudy": {"fog_density": 0.015, "rain_intensity": 0.0, "road_grip": 0.96, "sun_mult": 0.70, "wind_mps": 5.0},
    "rain":   {"fog_density": 0.028, "rain_intensity": 0.7, "road_grip": 0.68, "sun_mult": 0.48, "wind_mps": 9.5},
    "storm":  {"fog_density": 0.042, "rain_intensity": 1.0, "road_grip": 0.55, "sun_mult": 0.30, "wind_mps": 16.0},
    "fog":    {"fog_density": 0.075, "rain_intensity": 0.0, "road_grip": 0.88, "sun_mult": 0.55, "wind_mps": 1.5},
    "snow":   {"fog_density": 0.035, "rain_intensity": 0.6, "road_grip": 0.50, "sun_mult": 0.65, "wind_mps": 7.0},
}


class DayNightCycle:
    """24-hour astronomical solar lighting & skybox synchronizer."""

    def __init__(self, time_of_day_hours: float = 12.0, time_scale_hours_per_sec: float = 0.005):
        self.time_of_day = float(time_of_day_hours) % 24.0
        self.time_scale = float(time_scale_hours_per_sec)

    def step(self, dt: float) -> Dict[str, Any]:
        self.time_of_day = (self.time_of_day + float(dt) * self.time_scale) % 24.0
        return self.lighting_state()

    def lighting_state(self) -> Dict[str, Any]:
        # Sun angle: 06:00 sunrise (0 rad), 12:00 zenith (pi/2), 18:00 sunset (pi)
        solar_angle = ((self.time_of_day - 6.0) / 24.0) * math.tau
        elevation = math.sin(solar_angle)
        azimuth = math.cos(solar_angle)

        sun_dir = (round(azimuth * 0.7, 3), round(-max(-0.95, min(0.95, elevation)), 3), 0.35)
        is_day = 6.0 <= self.time_of_day <= 18.5
        if 5.5 <= self.time_of_day < 7.5 or 17.0 <= self.time_of_day < 19.5:
            skybox = "sunset"
            sun_col = (1.0, 0.68, 0.42)
            sun_int = 1.6
            amb_int = 0.55
        elif is_day:
            skybox = "day"
            sun_col = (1.0, 0.95, 0.86)
            sun_int = 2.4
            amb_int = 0.85
        else:
            skybox = "night"
            sun_col = (0.35, 0.45, 0.72)  # moonlight
            sun_int = 0.55
            amb_int = 0.25

        return {
            "time_of_day": round(self.time_of_day, 2),
            "skybox": skybox,
            "is_day": is_day,
            "sun_direction": sun_dir,
            "sun_color": sun_col,
            "sun_intensity": sun_int,
            "ambient_intensity": amb_int,
        }


class DynamicWeatherSystem:
    """Blended weather simulation syncing fog, wind, rain & road grip to vehicle/render systems."""

    def __init__(self, initial_weather: str = "clear"):
        w = initial_weather if initial_weather in WEATHER_PRESETS else "clear"
        self.current_weather = w
        self.target_weather = w
        self.blend = 1.0
        self.fog_density = WEATHER_PRESETS[w]["fog_density"]
        self.rain_intensity = WEATHER_PRESETS[w]["rain_intensity"]
        self.road_grip_multiplier = WEATHER_PRESETS[w]["road_grip"]
        self.wind_speed_mps = WEATHER_PRESETS[w]["wind_mps"]
        self.lightning_flash = 0.0

    def set_weather(self, weather_name: str, immediate: bool = False) -> None:
        w = weather_name.lower().strip()
        if w not in WEATHER_PRESETS:
            raise ValueError(f"Geçersiz hava durumu '{weather_name}'. Geçerliler: {list(WEATHER_PRESETS)}")
        self.target_weather = w
        if immediate:
            self.current_weather = w
            self.blend = 1.0
            self.step(0.01)
        else:
            self.blend = 0.0

    def step(self, dt: float, transition_speed: float = 0.25) -> Dict[str, Any]:
        if self.blend < 1.0:
            self.blend = min(1.0, self.blend + float(dt) * transition_speed)
            if self.blend >= 1.0:
                self.current_weather = self.target_weather

        src = WEATHER_PRESETS[self.current_weather]
        dst = WEATHER_PRESETS[self.target_weather]
        t = self.blend
        self.fog_density = src["fog_density"] + (dst["fog_density"] - src["fog_density"]) * t
        self.rain_intensity = src["rain_intensity"] + (dst["rain_intensity"] - src["rain_intensity"]) * t
        self.road_grip_multiplier = src["road_grip"] + (dst["road_grip"] - src["road_grip"]) * t
        self.wind_speed_mps = src["wind_mps"] + (dst["wind_mps"] - src["wind_mps"]) * t
        self.lightning_flash = 1.0 if (self.target_weather == "storm" and int(dt * 1000) % 7 == 0) else max(0.0, self.lightning_flash - float(dt) * 2.0)

        return {
            "weather": self.target_weather,
            "fog_density": round(self.fog_density, 4),
            "rain_intensity": round(self.rain_intensity, 3),
            "road_grip_multiplier": round(self.road_grip_multiplier, 3),
            "wind_speed_mps": round(self.wind_speed_mps, 2),
        }

    def sync_to_suragl(self, suragl_engine: Any, cycle: Optional[DayNightCycle] = None) -> None:
        if suragl_engine is None:
            return
        suragl_engine.fog_density = float(self.fog_density)
        if cycle is not None:
            lit = cycle.lighting_state()
            if hasattr(suragl_engine, "set_skybox"):
                suragl_engine.set_skybox(lit["skybox"])
            if hasattr(suragl_engine, "lighting") and suragl_engine.lighting is not None:
                suragl_engine.lighting.sun.intensity = lit["sun_intensity"] * WEATHER_PRESETS[self.target_weather]["sun_mult"]


class DynamicPopulationController:
    """Computes real-time target NPC & Traffic densities based on hour, weather & FPS."""

    def compute_targets(
        self,
        time_of_day: float,
        weather: str,
        current_fps: float = 60.0,
        max_traffic: int = 40,
        max_npcs: int = 80,
    ) -> Dict[str, Any]:
        # Peak hours: 08-10 and 17-20
        is_rush = (7.5 <= time_of_day <= 10.0) or (16.5 <= time_of_day <= 20.0)
        is_night = time_of_day < 6.0 or time_of_day >= 22.0
        time_mult = 1.0 if is_rush else (0.35 if is_night else 0.72)

        weather_npc_mult = 0.25 if weather in ("rain", "storm") else (0.55 if weather in ("fog", "snow") else 1.0)
        weather_traf_mult = 0.85 if weather in ("rain", "storm", "snow") else 1.0
        perf_scale = max(0.35, min(1.0, float(current_fps) / 55.0))

        return {
            "target_traffic": max(1, int(round(max_traffic * time_mult * weather_traf_mult * perf_scale))),
            "target_npcs": max(2, int(round(max_npcs * time_mult * weather_npc_mult * perf_scale))),
            "perf_scale": round(perf_scale, 2),
        }


@dataclass
class AudioSource3D:
    source_id: str
    position: Tuple[float, float, float]
    velocity: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    base_volume: float = 1.0
    min_dist: float = 3.0
    max_dist: float = 65.0


class SpatialAudioEngine:
    """3D Positional Audio mixer computing distance rolloff, stereo pan & Doppler shift."""

    SPEED_OF_SOUND = 343.0

    def __init__(self):
        self.listener_pos: Tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.listener_yaw_rad: float = 0.0
        self.listener_vel: Tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.sources: Dict[str, AudioSource3D] = {}

    def set_listener(
        self,
        pos: Tuple[float, float, float],
        yaw_rad: float = 0.0,
        vel: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.listener_pos = pos
        self.listener_yaw_rad = float(yaw_rad)
        self.listener_vel = vel

    def upsert_source(self, src: AudioSource3D) -> None:
        self.sources[src.source_id] = src

    def evaluate_source(self, source_id: str) -> Dict[str, float]:
        src = self.sources[source_id]
        dx = src.position[0] - self.listener_pos[0]
        dy = src.position[1] - self.listener_pos[1]
        dz = src.position[2] - self.listener_pos[2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)

        if dist >= src.max_dist:
            gain = 0.0
        elif dist <= src.min_dist:
            gain = src.base_volume
        else:
            norm = (dist - src.min_dist) / max(1e-4, src.max_dist - src.min_dist)
            gain = src.base_volume * max(0.0, (1.0 - norm) ** 2)

        # Stereo pan via listener right vector
        rx, rz = math.cos(self.listener_yaw_rad), -math.sin(self.listener_yaw_rad)
        pan = ((dx * rx + dz * rz) / dist) if dist > 1e-4 else 0.0
        pan = max(-1.0, min(1.0, pan))
        left_gain = gain * math.sqrt(0.5 * (1.0 - pan))
        right_gain = gain * math.sqrt(0.5 * (1.0 + pan))

        # Radial Doppler pitch shift
        if dist > 1e-4:
            ux, uy, uz = dx / dist, dy / dist, dz / dist
            v_ls = self.listener_vel[0] * ux + self.listener_vel[1] * uy + self.listener_vel[2] * uz
            v_sr = src.velocity[0] * ux + src.velocity[1] * uy + src.velocity[2] * uz
            doppler = (self.SPEED_OF_SOUND + v_ls) / max(50.0, self.SPEED_OF_SOUND + v_sr)
        else:
            doppler = 1.0

        return {
            "distance": round(dist, 3),
            "gain": round(gain, 4),
            "pan": round(pan, 4),
            "left_gain": round(left_gain, 4),
            "right_gain": round(right_gain, 4),
            "doppler_pitch": round(max(0.5, min(2.0, doppler)), 4),
        }
