# -*- coding: utf-8 -*-
"""Sura Vehicle Framework (v1.0.0) — Public API Exports."""

__version__ = "1.0.0"

from surascript.frameworks.sura_vehicle.physics import (
    WheelSuspension,
    VehicleSpec,
    VehicleDamageModel,
    VehicleCustomization,
    VehiclePhysicsBody,
)
from surascript.frameworks.sura_vehicle.traffic_and_av import (
    TrafficAgent,
    TrafficManager,
    VehicleCameraRig,
    VehicleAudioController,
)

__all__ = [
    "__version__",
    "WheelSuspension",
    "VehicleSpec",
    "VehicleDamageModel",
    "VehicleCustomization",
    "VehiclePhysicsBody",
    "TrafficAgent",
    "TrafficManager",
    "VehicleCameraRig",
    "VehicleAudioController",
]
