"""
Gameplay Mechanics, Inventory, Quests, and State Persistence Engine for SuraScript.
Manages player statistics, RPG leveling, equipment, inventory slots, quest progression,
and JSON save/load state.
"""

import json
from typing import Dict, List, Optional, Any

from surascript.engine.security import resolve_safe_path


class Item:
    def __init__(self, item_id: str, name: str, item_type: str = "misc",
                 quantity: int = 1, value: int = 10, properties: Optional[Dict] = None):
        self.id = item_id
        self.name = name
        self.type = item_type
        self.quantity = quantity
        self.value = value
        self.properties = properties or {}

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "quantity": self.quantity,
            "value": self.value,
            "properties": self.properties
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Item':
        return cls(
            item_id=data["id"],
            name=data["name"],
            item_type=data.get("type", "misc"),
            quantity=data.get("quantity", 1),
            value=data.get("value", 0),
            properties=data.get("properties", {})
        )


class Quest:
    def __init__(self, quest_id: str, title: str, description: str = "",
                 target_count: int = 1):
        self.id = quest_id
        self.title = title
        self.description = description
        self.status = "NOT_STARTED"  # NOT_STARTED, ACTIVE, COMPLETED, FAILED
        self.progress = 0
        self.target_count = target_count

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "progress": self.progress,
            "target_count": self.target_count
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Quest':
        q = cls(data["id"], data["title"], data.get("description", ""), data.get("target_count", 1))
        q.status = data.get("status", "NOT_STARTED")
        q.progress = data.get("progress", 0)
        return q


class GameplayEngine:
    """Core Gameplay Engine handling player RPG progression, inventory, and quests."""

    def __init__(self):
        # Player attributes
        self.player_name: str = "Hero"
        self.hp: int = 100
        self.max_hp: int = 100
        self.mp: int = 50
        self.max_mp: int = 50
        self.attack: int = 10
        self.defense: int = 2
        self.level: int = 1
        self.xp: int = 0
        self.xp_to_next: int = 100
        self.gold: int = 0

        # Systems
        self.inventory: Dict[str, Item] = {}
        self.quests: Dict[str, Quest] = {}
        self.flags: Dict[str, Any] = {}
        self.message_log: List[str] = []

    def log(self, message: str):
        """Append a message to the combat/gameplay log."""
        self.message_log.append(message)
        if len(self.message_log) > 50:
            self.message_log.pop(0)

    # --- Health and Mana ---
    def set_hp(self, value: int):
        self.hp = max(0, min(self.max_hp, int(value)))

    def heal(self, amount: int) -> int:
        old_hp = self.hp
        self.hp = min(self.max_hp, self.hp + int(amount))
        healed = self.hp - old_hp
        self.log(f"Healed for {healed} HP.")
        return healed

    def take_damage(self, amount: int) -> int:
        actual = max(1, int(amount) - self.defense)
        self.hp = max(0, self.hp - actual)
        self.log(f"Took {actual} damage! HP: {self.hp}/{self.max_hp}")
        return actual

    def is_alive(self) -> bool:
        return self.hp > 0

    # --- XP and Leveling ---
    def add_xp(self, amount: int):
        self.xp += int(amount)
        self.log(f"Gained {amount} XP.")
        while self.xp >= self.xp_to_next:
            self.level_up()

    def level_up(self):
        self.xp -= self.xp_to_next
        self.level += 1
        self.max_hp += 20
        self.hp = self.max_hp
        self.attack += 3
        self.defense += 1
        self.xp_to_next = int(self.xp_to_next * 1.5)
        self.log(f"★ LEVEL UP! You reached Level {self.level}!")

    # --- Gold ---
    def add_gold(self, amount: int):
        self.gold += int(amount)
        self.log(f"Found {amount} Gold! Total: {self.gold}")

    # --- Inventory Management ---
    def add_item(self, item_id: str, name: str, item_type: str = "misc",
                 quantity: int = 1, value: int = 10, **props) -> Item:
        if item_id in self.inventory:
            self.inventory[item_id].quantity += quantity
        else:
            self.inventory[item_id] = Item(item_id, name, item_type, quantity, value, props)
        self.log(f"Obtained: {name} x{quantity}")
        return self.inventory[item_id]

    def remove_item(self, item_id: str, quantity: int = 1) -> bool:
        if item_id in self.inventory:
            item = self.inventory[item_id]
            if item.quantity >= quantity:
                item.quantity -= quantity
                if item.quantity <= 0:
                    del self.inventory[item_id]
                return True
        return False

    def has_item(self, item_id: str, quantity: int = 1) -> bool:
        return item_id in self.inventory and self.inventory[item_id].quantity >= quantity

    def use_item(self, item_id: str) -> bool:
        """Consume an item (e.g. potion) and trigger its effect."""
        if not self.has_item(item_id, 1):
            return False
        item = self.inventory[item_id]
        if item.type == "potion":
            heal_val = item.properties.get("heal", 30)
            self.heal(heal_val)
            self.remove_item(item_id, 1)
            return True
        return False

    # --- Quest System ---
    def start_quest(self, quest_id: str, title: str, description: str = "", target_count: int = 1) -> Quest:
        q = Quest(quest_id, title, description, target_count)
        q.status = "ACTIVE"
        self.quests[quest_id] = q
        self.log(f"📜 Quest Started: {title}")
        return q

    def advance_quest(self, quest_id: str, amount: int = 1):
        if quest_id in self.quests:
            q = self.quests[quest_id]
            if q.status == "ACTIVE":
                q.progress += amount
                if q.progress >= q.target_count:
                    self.complete_quest(quest_id)

    def complete_quest(self, quest_id: str):
        if quest_id in self.quests:
            q = self.quests[quest_id]
            q.status = "COMPLETED"
            self.log(f"★ Quest Completed: {q.title}!")

    def get_flag(self, flag_name: str, default: Any = None) -> Any:
        return self.flags.get(flag_name, default)

    def set_flag(self, flag_name: str, value: Any):
        self.flags[flag_name] = value

    # --- Save / Load State ---
    def save_state(self, filepath: str):
        state = {
            "player": {
                "name": self.player_name,
                "hp": self.hp,
                "max_hp": self.max_hp,
                "mp": self.mp,
                "max_mp": self.max_mp,
                "attack": self.attack,
                "defense": self.defense,
                "level": self.level,
                "xp": self.xp,
                "xp_to_next": self.xp_to_next,
                "gold": self.gold
            },
            "inventory": {k: v.to_dict() for k, v in self.inventory.items()},
            "quests": {k: v.to_dict() for k, v in self.quests.items()},
            "flags": self.flags
        }
        safe_path = resolve_safe_path(filepath)
        with open(safe_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)

    def load_state(self, filepath: str):
        safe_path = resolve_safe_path(filepath)
        with open(safe_path, "r", encoding="utf-8") as f:
            state = json.load(f)

        p = state.get("player", {})
        self.player_name = p.get("name", "Hero")
        self.hp = p.get("hp", 100)
        self.max_hp = p.get("max_hp", 100)
        self.mp = p.get("mp", 50)
        self.max_mp = p.get("max_mp", 50)
        self.attack = p.get("attack", 10)
        self.defense = p.get("defense", 2)
        self.level = p.get("level", 1)
        self.xp = p.get("xp", 0)
        self.xp_to_next = p.get("xp_to_next", 100)
        self.gold = p.get("gold", 0)

        self.inventory = {k: Item.from_dict(v) for k, v in state.get("inventory", {}).items()}
        self.quests = {k: Quest.from_dict(v) for k, v in state.get("quests", {}).items()}
        self.flags = state.get("flags", {})
