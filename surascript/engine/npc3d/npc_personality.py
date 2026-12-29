# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine — Professional NPC Personality & Emotion System
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides realistic psychological modeling:
  • 12 Normalized Core Personality Traits
  • Dynamic Emotional State Machine (Happy, Sad, Angry, Afraid, Curious, etc.)
  • Psychological Utility Modifiers affecting tactical decision making
"""

from enum import Enum
from typing import Dict, Any, Tuple, Optional


class NPCEmotion(Enum):
    NEUTRAL = "neutral"
    HAPPY = "happy"
    SAD = "sad"
    ANGRY = "angry"
    AFRAID = "afraid"
    SURPRISED = "surprised"
    CURIOUS = "curious"
    CONFUSED = "confused"
    SUSPICIOUS = "suspicious"

    # Aliases
    CALM = "neutral"
    SCARED = "afraid"
    AGGRESSIVE = "angry"
    PAINED = "sad"
    ALERT = "suspicious"


class NPCPersonality:
    """Represents the psychological profile and emotional state of an NPC."""

    def __init__(
        self,
        aggression: float = 0.2,
        confidence: float = 0.5,
        intelligence: float = 0.5,
        curiosity: float = 0.4,
        friendliness: float = 0.6,
        fear: float = 0.3,
        patience: float = 0.6,
        loyalty: float = 0.7,
        sociability: float = 0.5,
        caution: float = 0.5,
        trust: float = 0.5,
        hostility: float = 0.1
    ):
        # 12 Core traits clamped between 0.0 and 1.0
        self.traits: Dict[str, float] = {
            "aggression": self._clamp(aggression),
            "confidence": self._clamp(confidence),
            "intelligence": self._clamp(intelligence),
            "curiosity": self._clamp(curiosity),
            "friendliness": self._clamp(friendliness),
            "fear": self._clamp(fear),
            "patience": self._clamp(patience),
            "loyalty": self._clamp(loyalty),
            "sociability": self._clamp(sociability),
            "caution": self._clamp(caution),
            "trust": self._clamp(trust),
            "hostility": self._clamp(hostility)
        }
        self.current_emotion: NPCEmotion = NPCEmotion.NEUTRAL
        self.emotion_intensity: float = 0.5  # 0.0 to 1.0
        self.stress_level: float = 0.0       # 0.0 to 1.0

    @staticmethod
    def _clamp(v: float) -> float:
        return max(0.0, min(1.0, float(v)))

    # Direct Property Accessors for the 12 traits
    @property
    def aggression(self) -> float:
        return self.traits["aggression"]

    @aggression.setter
    def aggression(self, v: float) -> None:
        self.traits["aggression"] = self._clamp(v)

    @property
    def confidence(self) -> float:
        return self.traits["confidence"]

    @confidence.setter
    def confidence(self, v: float) -> None:
        self.traits["confidence"] = self._clamp(v)

    @property
    def intelligence(self) -> float:
        return self.traits["intelligence"]

    @intelligence.setter
    def intelligence(self, v: float) -> None:
        self.traits["intelligence"] = self._clamp(v)

    @property
    def curiosity(self) -> float:
        return self.traits["curiosity"]

    @curiosity.setter
    def curiosity(self, v: float) -> None:
        self.traits["curiosity"] = self._clamp(v)

    @property
    def friendliness(self) -> float:
        return self.traits["friendliness"]

    @friendliness.setter
    def friendliness(self, v: float) -> None:
        self.traits["friendliness"] = self._clamp(v)

    @property
    def fear(self) -> float:
        return self.traits["fear"]

    @fear.setter
    def fear(self, v: float) -> None:
        self.traits["fear"] = self._clamp(v)

    @property
    def patience(self) -> float:
        return self.traits["patience"]

    @patience.setter
    def patience(self, v: float) -> None:
        self.traits["patience"] = self._clamp(v)

    @property
    def loyalty(self) -> float:
        return self.traits["loyalty"]

    @loyalty.setter
    def loyalty(self, v: float) -> None:
        self.traits["loyalty"] = self._clamp(v)

    @property
    def sociability(self) -> float:
        return self.traits["sociability"]

    @sociability.setter
    def sociability(self, v: float) -> None:
        self.traits["sociability"] = self._clamp(v)

    @property
    def caution(self) -> float:
        return self.traits["caution"]

    @caution.setter
    def caution(self, v: float) -> None:
        self.traits["caution"] = self._clamp(v)

    @property
    def trust(self) -> float:
        return self.traits["trust"]

    @trust.setter
    def trust(self, v: float) -> None:
        self.traits["trust"] = self._clamp(v)

    @property
    def hostility(self) -> float:
        return self.traits["hostility"]

    @hostility.setter
    def hostility(self, v: float) -> None:
        self.traits["hostility"] = self._clamp(v)

    def get_trait(self, trait_name: str) -> float:
        return self.traits.get(trait_name.lower(), 0.5)

    def set_trait(self, trait_name: str, value: float) -> None:
        key = trait_name.lower()
        if key in self.traits:
            self.traits[key] = self._clamp(value)

    def set_emotion(self, emotion: Any, intensity: float = 0.8) -> None:
        if isinstance(emotion, str):
            try:
                emotion = NPCEmotion(emotion)
            except ValueError:
                emotion = NPCEmotion.NEUTRAL
        self.current_emotion = emotion
        self.emotion_intensity = self._clamp(intensity)

    def trigger_emotion(self, emotion: Any, intensity: float = 0.8) -> None:
        self.set_emotion(emotion, intensity)
        self.stress_level = min(1.0, self.stress_level + float(intensity) * 0.7)

    def update_emotions(self, dt: float) -> None:
        """Gradually decays intense emotions back toward baseline neutral."""
        if self.current_emotion != NPCEmotion.NEUTRAL:
            self.emotion_intensity = max(0.0, self.emotion_intensity - dt * 0.05)
            if self.emotion_intensity <= 0.05:
                self.current_emotion = NPCEmotion.NEUTRAL

        # Decay stress
        self.stress_level = max(0.0, self.stress_level - dt * 0.02)

    def update(self, dt: float) -> None:
        """Alias for update_emotions."""
        self.update_emotions(dt)

    def calculate_flee_utility(
        self,
        current_health_ratio: float = 1.0,
        threat_power: float = 0.0,
        health_percent: Optional[float] = None,
        threat_level: Optional[float] = None
    ) -> float:
        """Calculates utility score for fleeing based on fear, confidence, and caution."""
        if health_percent is not None:
            current_health_ratio = health_percent
        if threat_level is not None:
            threat_power = threat_level

        health_factor = 1.0 - current_health_ratio
        fear_factor = self.get_trait("fear")
        confidence_factor = self.get_trait("confidence")
        caution_factor = self.get_trait("caution")

        raw_score = (
            health_factor * 0.45 +
            fear_factor * 0.35 +
            caution_factor * 0.20 +
            threat_power * 0.30 -
            confidence_factor * 0.40
        )
        return self._clamp(raw_score)

    def calculate_attack_utility(
        self,
        current_health_ratio: float = 1.0,
        threat_power: float = 0.0,
        health_percent: Optional[float] = None,
        target_threat: Optional[float] = None
    ) -> float:
        """Calculates utility score for attacking based on aggression, confidence, and hostility."""
        if health_percent is not None:
            current_health_ratio = health_percent
        if target_threat is not None:
            threat_power = target_threat

        aggression = self.get_trait("aggression")
        confidence = self.get_trait("confidence")
        hostility = self.get_trait("hostility")
        fear = self.get_trait("fear")

        raw_score = (
            aggression * 0.40 +
            confidence * 0.35 +
            hostility * 0.30 +
            current_health_ratio * 0.20 -
            threat_power * 0.25 -
            fear * 0.30
        )
        return self._clamp(raw_score)

    def calculate_investigate_utility(self, distance_to_clue: float) -> float:
        """Calculates utility for investigating an unknown sound or object."""
        curiosity = self.get_trait("curiosity")
        caution = self.get_trait("caution")
        fear = self.get_trait("fear")

        dist_factor = max(0.0, 1.0 - (distance_to_clue / 50.0))
        raw_score = (curiosity * 0.55 + dist_factor * 0.30) - (caution * 0.20 + fear * 0.25)
        return self._clamp(raw_score)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "traits": dict(self.traits),
            "current_emotion": self.current_emotion.value,
            "emotion_intensity": round(self.emotion_intensity, 2),
            "stress_level": round(self.stress_level, 2)
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        if "traits" in data:
            for k, v in data["traits"].items():
                self.set_trait(k, v)
        if "current_emotion" in data:
            self.set_emotion(data["current_emotion"])
        self.emotion_intensity = data.get("emotion_intensity", 0.5)
        self.stress_level = data.get("stress_level", 0.0)
