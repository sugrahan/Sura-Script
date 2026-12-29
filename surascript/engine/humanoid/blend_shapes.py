"""
SuraScript Facial Blend Shapes & Morph Target System.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- Standard VRM & ARKit 52 compatible facial blend shape registry
- Emotion presets (Joy, Angry, Sorrow, Fun, Surprised)
- Eye controls (Blink, Blink_L, Blink_R, LookUp, LookDown, LookLeft, LookRight)
- Speech & LipSync Visemes (A, I, U, E, O)
- Vectorized CPU/GPU morph target delta deformation
"""

from typing import Dict, List, Optional, Tuple, Any
import numpy as np


class FacialBlendShapeManager:
    """Manages facial expression weights and morph target deformations."""

    # Standard Humanoid & VRM Facial Expressions
    EXPRESSIONS = [
        # Emotions
        "Joy", "Angry", "Sorrow", "Fun", "Surprised",
        # Eyes
        "Blink", "Blink_L", "Blink_R",
        "LookUp", "LookDown", "LookLeft", "LookRight",
        # LipSync Visemes
        "Viseme_A", "Viseme_I", "Viseme_U", "Viseme_E", "Viseme_O",
        # Mouth Morphs
        "Smile", "Mouth_Open", "Puff"
    ]

    def __init__(self):
        self.weights: Dict[str, float] = {exp: 0.0 for exp in self.EXPRESSIONS}
        # Delta vertex buffers: exp_name -> np.ndarray of shape (N, 3)
        self.deltas: Dict[str, np.ndarray] = {}

    def set_weight(self, expression_name: str, weight: float):
        """Sets expression weight clamped to [0.0, 1.0]."""
        clean = expression_name.strip()
        clamped = max(0.0, min(1.0, float(weight)))
        self.weights[clean] = clamped

    def get_weight(self, expression_name: str) -> float:
        return self.weights.get(expression_name.strip(), 0.0)

    def register_delta(self, expression_name: str, delta_vertices: np.ndarray):
        """Registers a morph target delta vertex displacement array."""
        self.deltas[expression_name.strip()] = np.asarray(delta_vertices, dtype=np.float32)

    def reset_all(self):
        """Resets all expression weights to zero (neutral face)."""
        for k in self.weights:
            self.weights[k] = 0.0

    def apply_preset(self, preset_name: str, intensity: float = 1.0):
        """Applies high-level emotional presets."""
        self.reset_all()
        name = preset_name.lower().strip()
        intensity = max(0.0, min(1.0, float(intensity)))

        if name == "happy" or name == "joy":
            self.set_weight("Joy", intensity)
            self.set_weight("Smile", intensity * 0.8)
        elif name == "angry":
            self.set_weight("Angry", intensity)
        elif name == "sad" or name == "sorrow":
            self.set_weight("Sorrow", intensity)
        elif name == "surprised":
            self.set_weight("Surprised", intensity)
            self.set_weight("Mouth_Open", intensity * 0.6)
        elif name == "blink":
            self.set_weight("Blink", intensity)

    def evaluate_mesh(self, base_vertices: np.ndarray) -> np.ndarray:
        """
        Deforms base vertices using active blend shape deltas:
        V_deformed = V_base + Sum(weight_i * delta_i)
        """
        if not self.deltas:
            return base_vertices

        result = np.array(base_vertices, dtype=np.float32, copy=True)
        for exp_name, w in self.weights.items():
            if w > 0.001 and exp_name in self.deltas:
                delta = self.deltas[exp_name]
                if delta.shape == base_vertices.shape:
                    result += delta * w
        return result

    def to_dict(self) -> Dict[str, float]:
        """Serializes non-zero weights for save/export."""
        return {k: round(v, 3) for k, v in self.weights.items() if v > 0.001}
