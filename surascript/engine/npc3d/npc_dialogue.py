"""
SuraScript 3D Engine — Professional NPC Dialogue Tree System
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides branching interactive dialogue systems:
  • Multi-Branching Dialogue Graph with Conditional Choices
  • Personality, Relationship & Faction Gated Responses
  • Interactive Dialogue Events (Quests, Item Exchange, Trade, Combat)
  • Localization & Voice Clip Metadata
"""

from typing import Dict, List, Optional, Any, Callable


class DialogueChoice:
    def __init__(
        self,
        text: str,
        target_node_id: str,
        condition: Optional[Dict[str, Any]] = None,
        action: Optional[Dict[str, Any]] = None,
        actions: Optional[Dict[str, Any]] = None
    ):
        self.text = text
        self.target_node_id = target_node_id
        self.condition = condition or {}  # e.g. {"trait": "friendliness", "min": 0.4}
        act = actions if actions is not None else (action or {})
        self.action = act
        self.actions = act        # e.g. {"type": "give_item", "item_id": "sword"}

    def is_available(self, npc: Any, player_rel_score: float = 0.5) -> bool:
        if not self.condition:
            return True
        c = self.condition
        # Trait check
        if "trait" in c:
            trait_val = npc.personality.get_trait(c["trait"])
            if trait_val < c.get("min", 0.0) or trait_val > c.get("max", 1.0):
                return False
        # Relationship check
        if "min_relationship" in c and player_rel_score < c["min_relationship"]:
            return False
        if "max_relationship" in c and player_rel_score > c["max_relationship"]:
            return False
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "target_node_id": self.target_node_id,
            "condition": dict(self.condition),
            "action": dict(self.action)
        }


class DialogueNode:
    def __init__(
        self,
        node_id: str,
        speaker: str,
        text: str,
        choices: Optional[List[DialogueChoice]] = None,
        voice_clip: Optional[str] = None,
        facial_expression: str = "neutral"
    ):
        self.node_id = node_id
        self.speaker = speaker
        self.text = text
        self.choices: List[DialogueChoice] = choices or []
        self.voice_clip = voice_clip
        self.facial_expression = facial_expression

    def add_choice(self, text: str, target_node_id: str, condition=None, action=None) -> None:
        self.choices.append(DialogueChoice(text, target_node_id, condition, action))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "speaker": self.speaker,
            "text": self.text,
            "choices": [c.to_dict() for c in self.choices],
            "voice_clip": self.voice_clip,
            "facial_expression": self.facial_expression
        }


class NPCDialogueTree:
    """Complete branching dialogue tree for an NPC character."""

    def __init__(self, root_node_id: str = "root"):
        self.root_node_id = root_node_id
        self.nodes: Dict[str, DialogueNode] = {}
        self.current_node_id: str = root_node_id

    def add_node(self, node: DialogueNode) -> None:
        self.nodes[node.node_id] = node

    def get_current_node(self) -> Optional[DialogueNode]:
        return self.nodes.get(self.current_node_id)

    def start_dialogue(self, node_id: Optional[str] = None) -> Optional[DialogueNode]:
        """Starts dialogue at given node or root."""
        if node_id and node_id in self.nodes:
            self.current_node_id = node_id
        return self.get_current_node()

    def choose_option(self, choice_index: int, npc: Optional[Any] = None) -> Optional[DialogueChoice]:
        """Executes choice and advances dialogue, returning chosen DialogueChoice."""
        node = self.get_current_node()
        if not node or choice_index < 0 or choice_index >= len(node.choices):
            return None
        choice = node.choices[choice_index]
        self.select_choice(choice_index, npc)
        return choice

    def select_choice(self, choice_index: int, npc: Optional[Any] = None) -> Optional[DialogueNode]:
        node = self.get_current_node()
        if not node or choice_index < 0 or choice_index >= len(node.choices):
            return None

        choice = node.choices[choice_index]
        # Execute choice action if any
        if choice.action:
            self._execute_action(choice.action, npc)

        # Transition to next node
        if choice.target_node_id in self.nodes:
            self.current_node_id = choice.target_node_id
            return self.nodes[self.current_node_id]
        elif choice.target_node_id in ("exit", "end", "close"):
            self.current_node_id = self.root_node_id
            return None
        return None

    def _execute_action(self, action: Dict[str, Any], npc: Any) -> None:
        act_type = action.get("type", "")
        if act_type == "give_item" and hasattr(npc, "inventory"):
            npc.inventory.add_item(action.get("item_id", "misc"), count=action.get("count", 1))
        elif act_type == "modify_relationship" and hasattr(npc, "relationship_manager"):
            npc.relationship_manager.modify_relationship("player", action.get("delta", 0.1))
        elif act_type == "trigger_combat" and hasattr(npc, "perception"):
            npc.perception.awareness = getattr(npc.perception, "AwarenessState", None).COMBAT if hasattr(npc.perception, "AwarenessState") else None

    def reset(self) -> None:
        self.current_node_id = self.root_node_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "root_node_id": self.root_node_id,
            "nodes": {nid: n.to_dict() for nid, n in self.nodes.items()}
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCDialogueTree":
        tree = cls(root_node_id=data.get("root_node_id", "root"))
        for nid, ndata in data.get("nodes", {}).items():
            choices = []
            for cdata in ndata.get("choices", []):
                choices.append(DialogueChoice(
                    text=cdata.get("text", ""),
                    target_node_id=cdata.get("target_node_id", ""),
                    condition=cdata.get("condition"),
                    action=cdata.get("action")
                ))
            node = DialogueNode(
                node_id=nid,
                speaker=ndata.get("speaker", "NPC"),
                text=ndata.get("text", ""),
                choices=choices,
                voice_clip=ndata.get("voice_clip"),
                facial_expression=ndata.get("facial_expression", "neutral")
            )
            tree.add_node(node)
        return tree
