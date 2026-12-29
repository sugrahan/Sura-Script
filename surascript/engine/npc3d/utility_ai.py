# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine - Utility AI System
Mathematical response curves, dynamic consideration scoring, and personality-driven action selection.
Lead Architect: Supra | © 2026 Sura Project
"""

import math
from typing import Callable, Dict, List, Optional, Any, Tuple


class ResponseCurve:
    """Mathematical response curves for mapping raw inputs [0, 1] to utility scores [0, 1]."""
    @staticmethod
    def linear(x: float, slope: float = 1.0, offset: float = 0.0) -> float:
        val = slope * x + offset
        return max(0.0, min(1.0, val))

    @staticmethod
    def polynomial(x: float, exponent: float = 2.0) -> float:
        val = math.pow(max(0.0, min(1.0, x)), exponent)
        return max(0.0, min(1.0, val))

    @staticmethod
    def logistic(x: float, steepness: float = 10.0, midpoint: float = 0.5) -> float:
        try:
            val = 1.0 / (1.0 + math.exp(-steepness * (x - midpoint)))
        except OverflowError:
            val = 0.0 if (x - midpoint) < 0 else 1.0
        return max(0.0, min(1.0, val))

    @staticmethod
    def step(x: float, threshold: float = 0.5) -> float:
        return 1.0 if x >= threshold else 0.0


class UtilityConsideration:
    """An individual factor scoring a situation in the range [0.0, 1.0]."""
    def __init__(
        self,
        name: str,
        evaluator: Callable[[Any, Dict[str, Any]], float],
        curve_type: str = "linear",
        curve_params: Optional[Dict[str, float]] = None
    ):
        self.name = name
        self.evaluator = evaluator
        self.curve_type = curve_type
        self.curve_params = curve_params or {}

    def score(self, character: Any, context: Dict[str, Any]) -> float:
        try:
            raw = self.evaluator(character, context)
            raw = max(0.0, min(1.0, float(raw)))
        except Exception:
            raw = 0.0

        if self.curve_type == "polynomial":
            exp = self.curve_params.get("exponent", 2.0)
            return ResponseCurve.polynomial(raw, exp)
        elif self.curve_type == "logistic":
            k = self.curve_params.get("steepness", 10.0)
            x0 = self.curve_params.get("midpoint", 0.5)
            return ResponseCurve.logistic(raw, k, x0)
        elif self.curve_type == "step":
            th = self.curve_params.get("threshold", 0.5)
            return ResponseCurve.step(raw, th)
        else:  # linear
            m = self.curve_params.get("slope", 1.0)
            c = self.curve_params.get("offset", 0.0)
            return ResponseCurve.linear(raw, m, c)


class UtilityAction:
    """An executable AI action with a set of considerations aggregated into a final utility score."""
    def __init__(self, name: str, weight: float = 1.0):
        self.name = name
        self.weight = weight
        self.considerations: List[UtilityConsideration] = []

    def add_consideration(self, consideration: UtilityConsideration) -> 'UtilityAction':
        self.considerations.append(consideration)
        return self

    def score(self, character: Any, context: Dict[str, Any]) -> float:
        if not self.considerations:
            return 0.0

        # Compensated product calculation (Dave Mark architecture)
        # Prevents score dropping to absolute 0 with multiple considerations
        product = 1.0
        n = len(self.considerations)
        for c in self.considerations:
            s = c.score(character, context)
            if s <= 0.0:
                return 0.0
            product *= s

        # Make up factor
        mod_factor = 1.0 - (1.0 / n)
        make_up = (1.0 - product) * mod_factor
        final_score = product + (make_up * product)

        # Modulate with personality traits if present
        if hasattr(character, "personality"):
            p = character.personality
            if self.name == "flee":
                final_score *= (0.65 + 0.5 * p.fear + 0.3 * p.caution - 0.35 * p.confidence)
            elif self.name == "attack":
                final_score *= (0.4 + 0.6 * p.aggression + 0.4 * p.confidence - 0.4 * p.fear)
            elif self.name == "investigate":
                final_score *= (0.5 + 0.5 * p.curiosity + 0.3 * p.intelligence - 0.3 * p.caution)
            elif self.name == "socialize" or self.name == "talk":
                final_score *= (0.4 + 0.6 * p.sociability + 0.4 * p.friendliness - 0.4 * p.hostility)

        return max(0.0, final_score * self.weight)


class UtilityAI:
    """
    Utility AI decision engine. Evaluates all registered actions and selects
    the highest-utility action with inertia hysteresis to prevent thrashing.
    """
    def __init__(self, inertia_bonus: float = 0.15):
        self.actions: Dict[str, UtilityAction] = {}
        self.current_action: Optional[str] = None
        self.inertia_bonus: float = inertia_bonus  # Prevents frequent oscillation

    def register_action(self, action: UtilityAction) -> None:
        self.actions[action.name] = action

    def select_action(self, character: Any, context: Optional[Dict[str, Any]] = None) -> Tuple[Optional[str], float]:
        ctx = context or {}
        best_action: Optional[str] = None
        best_score: float = -1.0

        for name, action in self.actions.items():
            base_score = action.score(character, ctx)
            effective_score = base_score
            # Apply inertia to currently active action
            if name == self.current_action:
                effective_score += self.inertia_bonus

            if effective_score > best_score:
                best_score = effective_score
                best_action = name

        self.current_action = best_action
        return best_action, max(0.0, best_score)
