# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine — Professional NPC Inventory & Equipment System
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides realistic inventory, equipment, bartering, and loot drops:
  • Slot-based inventory with weight and stack limits
  • Equipment Slots: Head, Chest, MainHand, OffHand
  • Dynamic Trading & Barter Price Calculations with Sociability Modifiers
  • Loot Drop Tables with Probability Percentages
"""

import random
from typing import Dict, List, Optional, Any, Tuple, Union


class InventoryItem:
    def __init__(
        self,
        item_id: str,
        name: str,
        category: str = "misc",
        weight: float = 0.5,
        value: float = 10.0,
        count: int = 1,
        quantity: int = 1,
        stats: Optional[Dict[str, Any]] = None
    ):
        self.item_id = item_id
        self.id = item_id
        self.name = name
        self.category = category  # "weapon", "armor", "consumable", "quest", "trade", "misc"
        self.count = max(1, int(quantity if quantity > 1 else count))
        self.weight = max(0.0, float(weight))
        self.value = max(0.0, float(value))
        self.stats = stats or {}
        self.is_equipped: bool = False

    @property
    def quantity(self) -> int:
        return self.count

    @quantity.setter
    def quantity(self, v: int) -> None:
        self.count = max(0, int(v))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self.item_id,
            "id": self.item_id,
            "name": self.name,
            "category": self.category,
            "count": self.count,
            "quantity": self.count,
            "weight": self.weight,
            "value": self.value,
            "stats": dict(self.stats),
            "is_equipped": self.is_equipped
        }


class NPCInventory:
    """Manages an NPC's carried items, equipped gear, and trade economics."""

    def __init__(
        self,
        max_weight: float = 60.0,
        initial_gold: float = 50.0,
        capacity_weight: Optional[float] = None
    ):
        self.max_weight = float(capacity_weight if capacity_weight is not None else max_weight)
        self.gold = float(initial_gold)
        self.items: List[InventoryItem] = []
        self.equipment: Dict[str, Optional[InventoryItem]] = {
            "head": None,
            "chest": None,
            "main_hand": None,
            "off_hand": None
        }
        self.loot_table: List[Dict[str, Any]] = []

    @property
    def capacity_weight(self) -> float:
        return self.max_weight

    @capacity_weight.setter
    def capacity_weight(self, v: float) -> None:
        self.max_weight = float(v)

    @property
    def currency(self) -> float:
        return self.gold

    @currency.setter
    def currency(self, v: float) -> None:
        self.gold = float(v)

    @property
    def current_weight(self) -> float:
        return sum(item.weight * item.count for item in self.items)

    def get_item(self, item_id: str) -> Optional[InventoryItem]:
        for it in self.items:
            if it.item_id == item_id or it.id == item_id:
                return it
        return None

    def add_item(
        self,
        item_or_id: Union[str, InventoryItem],
        name: str = "",
        category: str = "misc",
        count: int = 1,
        weight: float = 0.5,
        value: float = 10.0,
        quantity: int = 1,
        stats: Optional[Dict[str, Any]] = None
    ) -> bool:
        if isinstance(item_or_id, InventoryItem):
            item = item_or_id
            add_weight = item.weight * item.count
            if self.current_weight + add_weight > self.max_weight:
                return False
            # Check existing to stack
            existing = self.get_item(item.item_id)
            if existing:
                existing.count += item.count
            else:
                self.items.append(item)
            return True

        item_id = str(item_or_id)
        effective_count = quantity if quantity > 1 else count
        existing = self.get_item(item_id)
        if existing:
            if self.current_weight + (existing.weight * effective_count) > self.max_weight:
                return False
            existing.count += effective_count
            return True

        add_weight = weight * effective_count
        if self.current_weight + add_weight > self.max_weight:
            return False

        item = InventoryItem(item_id, name or item_id, category, weight, value, effective_count, stats=stats)
        self.items.append(item)
        return True

    def remove_item(self, item_id: str, count: int = 1) -> bool:
        item = self.get_item(item_id)
        if not item:
            return False
        if item.count <= count:
            self.items.remove(item)
            # Unequip if was equipped
            for slot, eq in self.equipment.items():
                if eq == item:
                    self.equipment[slot] = None
        else:
            item.count -= count
        return True

    def equip_item(self, item_id: str, slot: str) -> bool:
        clean_slot = slot.lower()
        if clean_slot not in self.equipment:
            return False
        item = self.get_item(item_id)
        if not item:
            return False
        item.is_equipped = True
        self.equipment[clean_slot] = item
        return True

    def unequip_item(self, slot: str) -> None:
        clean_slot = slot.lower()
        if clean_slot in self.equipment and self.equipment[clean_slot]:
            self.equipment[clean_slot].is_equipped = False
            self.equipment[clean_slot] = None

    def calculate_buy_price(
        self,
        item_or_value: Union[float, int, InventoryItem],
        buyer_sociability: float = 0.5,
        relationship_score: float = 0.5
    ) -> float:
        """Player buys from NPC: Friendly/Sociable NPCs offer discounts."""
        val = item_or_value.value if isinstance(item_or_value, InventoryItem) else float(item_or_value)
        # Normalize relationship score (-100 to +100 -> 0 to 1)
        rel_norm = relationship_score / 100.0 if abs(relationship_score) > 1.0 else relationship_score
        discount = (buyer_sociability * 0.15) + (rel_norm * 0.25)
        multiplier = max(0.4, 1.05 - discount)
        return round(val * multiplier, 2)

    def calculate_sell_price(
        self,
        item_or_value: Union[float, int, InventoryItem],
        seller_sociability: float = 0.5,
        relationship_score: float = 0.5
    ) -> float:
        """Player sells to NPC: NPC pays more if friendly/sociable."""
        val = item_or_value.value if isinstance(item_or_value, InventoryItem) else float(item_or_value)
        rel_norm = relationship_score / 100.0 if abs(relationship_score) > 1.0 else relationship_score
        bonus = (seller_sociability * 0.15) + (rel_norm * 0.25)
        multiplier = min(0.9, 0.4 + bonus)
        return round(val * multiplier, 2)

    def generate_loot_drops(self) -> List[Tuple[str, int]]:
        """Rolls probabilities for item drops upon death."""
        drops = []
        for entry in self.loot_table:
            chance = entry.get("chance", 1.0)
            if random.random() <= chance:
                qty = random.randint(entry.get("min", 1), entry.get("max", 1))
                drops.append((entry.get("item_id", "misc"), qty))
        return drops

    def to_dict(self) -> Dict[str, Any]:
        return {
            "max_weight": self.max_weight,
            "gold": self.gold,
            "currency": self.gold,
            "items": [itm.to_dict() for itm in self.items],
            "equipment": {slot: itm.to_dict() if itm else None for slot, itm in self.equipment.items()},
            "loot_table": list(self.loot_table)
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        self.max_weight = data.get("max_weight", data.get("capacity_weight", 60.0))
        self.gold = data.get("gold", data.get("currency", 50.0))
        self.items.clear()
        raw_items = data.get("items", [])
        if isinstance(raw_items, dict):
            raw_items = list(raw_items.values())

        for idata in raw_items:
            itm = InventoryItem(
                item_id=idata.get("item_id", idata.get("id", "item")),
                name=idata.get("name", "Item"),
                category=idata.get("category", "misc"),
                weight=idata.get("weight", 0.5),
                value=idata.get("value", 10.0),
                count=idata.get("count", idata.get("quantity", 1)),
                stats=idata.get("stats")
            )
            itm.is_equipped = idata.get("is_equipped", False)
            self.items.append(itm)

        self.loot_table = list(data.get("loot_table", []))

    @classmethod
    def load_from_dict(cls, data: Dict[str, Any]) -> "NPCInventory":
        inv = cls()
        inv.from_dict(data)
        return inv
