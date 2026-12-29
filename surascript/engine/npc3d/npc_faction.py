"""
SuraScript 3D Engine — Professional NPC Faction & Relationship System
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides faction alignment and inter-character social dynamics:
  • Multi-Tier Factions (Guards, Bandits, Merchants, Civilians, Wildlife)
  • Faction Reputation Matrix & Alignment (Friendly, Neutral, Hostile)
  • Relationship Memory & Deed Tracking (Helped, Attacked, Traded)
"""

from enum import Enum
from typing import Dict, List, Optional, Any, Tuple


class FactionAlignment(Enum):
    FRIENDLY = "friendly"
    NEUTRAL = "neutral"
    HOSTILE = "hostile"


class NPCFactionManager:
    """Manages global and per-NPC faction memberships and standing."""

    DEFAULT_FACTIONS = ["guards", "bandits", "merchants", "citizens", "wildlife"]

    def __init__(self, primary_faction: str = "citizens"):
        self.primary_faction = primary_faction.lower()
        self.reputation: Dict[str, int] = {f: 0 for f in self.DEFAULT_FACTIONS}
        self.reputation[self.primary_faction] = 100

        # Inter-faction default alignment matrix
        self.faction_relations: Dict[Tuple[str, str], FactionAlignment] = {
            ("guards", "bandits"): FactionAlignment.HOSTILE,
            ("bandits", "guards"): FactionAlignment.HOSTILE,
            ("bandits", "citizens"): FactionAlignment.HOSTILE,
            ("citizens", "bandits"): FactionAlignment.HOSTILE,
            ("guards", "citizens"): FactionAlignment.FRIENDLY,
            ("citizens", "guards"): FactionAlignment.FRIENDLY,
            ("merchants", "citizens"): FactionAlignment.FRIENDLY,
            ("wildlife", "bandits"): FactionAlignment.HOSTILE,
            ("wildlife", "citizens"): FactionAlignment.HOSTILE,
        }

    def get_alignment_towards(self, other_faction: str) -> FactionAlignment:
        of = other_faction.lower()
        if of == self.primary_faction:
            return FactionAlignment.FRIENDLY

        pair = (self.primary_faction, of)
        if pair in self.faction_relations:
            return self.faction_relations[pair]

        # Check reputation score
        score = self.reputation.get(of, 0)
        if score <= -40:
            return FactionAlignment.HOSTILE
        elif score >= 50:
            return FactionAlignment.FRIENDLY
        return FactionAlignment.NEUTRAL

    def get_alignment(self, faction_a: str, faction_b: Optional[str] = None) -> FactionAlignment:
        """Returns alignment between two factions or from primary faction towards other."""
        if faction_b is None:
            return self.get_alignment_towards(faction_a)
        fa, fb = faction_a.lower(), faction_b.lower()
        if fa == fb:
            return FactionAlignment.FRIENDLY
        if (fa, fb) in self.faction_relations:
            return self.faction_relations[(fa, fb)]
        if (fb, fa) in self.faction_relations:
            return self.faction_relations[(fb, fa)]
        return FactionAlignment.NEUTRAL

    def modify_reputation(self, faction: str, delta: int) -> int:
        f = faction.lower()
        self.reputation[f] = max(-100, min(100, self.reputation.get(f, 0) + delta))
        return self.reputation[f]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary_faction": self.primary_faction,
            "reputation": dict(self.reputation)
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCFactionManager":
        fm = cls(primary_faction=data.get("primary_faction", "citizens"))
        fm.reputation = dict(data.get("reputation", {}))
        return fm


class NPCRelationshipManager:
    """Tracks one-on-one relationships, trust, and episodic social memory."""

    def __init__(self):
        # target_id -> relationship score (-100 to +100)
        self.relationships: Dict[str, int] = {"player": 0}
        self.trust_levels: Dict[str, float] = {"player": 0.5}
        self.interaction_history: Dict[str, List[Dict[str, Any]]] = {}

    def get_relationship(self, target_id: str) -> int:
        return self.relationships.get(target_id, 0)

    def modify_relationship(self, target_id: str, delta: int, deed: str = "") -> int:
        current = self.relationships.get(target_id, 0)
        new_val = max(-100, min(100, current + delta))
        self.relationships[target_id] = new_val

        # Update trust
        self.trust_levels[target_id] = max(0.0, min(1.0, 0.5 + (new_val / 200.0)))

        # Log deed
        if deed:
            self.interaction_history.setdefault(target_id, []).append({
                "deed": deed, "delta": delta, "new_score": new_val
            })
        return new_val

    def record_interaction(self, target_id: str, deed_score: float = 0.0, reason: str = "") -> int:
        """Alias for recording interaction with score change."""
        return self.modify_relationship(target_id, int(deed_score), deed=reason)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "relationships": dict(self.relationships),
            "trust_levels": dict(self.trust_levels),
            "history": dict(self.interaction_history)
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCRelationshipManager":
        rm = cls()
        rm.relationships = dict(data.get("relationships", {"player": 0}))
        rm.trust_levels = dict(data.get("trust_levels", {"player": 0.5}))
        rm.interaction_history = dict(data.get("history", {}))
        return rm
