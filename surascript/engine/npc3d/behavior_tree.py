# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine - Visual & Runtime Behavior Tree System
Supports Composites, Decorators, Actions, Conditions, and JSON node graph serialization.
Lead Architect: Supra | © 2026 Sura Project
"""

import time
import math
import random
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class NodeStatus(Enum):
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    RUNNING = "RUNNING"


class BehaviorNode:
    """Base class for all Behavior Tree nodes."""
    def __init__(self, name: str = "Node", node_id: Optional[str] = None):
        self.name: str = name
        self.node_id: str = node_id or f"{self.__class__.__name__}_{id(self)}"
        self.status: NodeStatus = NodeStatus.FAILURE
        self.children: List['BehaviorNode'] = []
        self.position: Tuple[float, float] = (0.0, 0.0)  # Canvas UI coords (x, y)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        raise NotImplementedError("Subclasses must implement tick()")

    def reset(self) -> None:
        self.status = NodeStatus.FAILURE
        for child in self.children:
            child.reset()

    def add_child(self, child: 'BehaviorNode') -> 'BehaviorNode':
        self.children.append(child)
        return self

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.node_id,
            "type": self.__class__.__name__,
            "name": self.name,
            "position": list(self.position),
            "children": [c.to_dict() for c in self.children]
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BehaviorNode':
        node_type = data.get("type", "BehaviorNode")
        factory = NODE_REGISTRY.get(node_type, BehaviorNode)

        kwargs = {"name": data.get("name", node_type), "node_id": data.get("id")}
        if node_type == "CheckBlackboardCondition":
            kwargs["key"] = data.get("key", "")
            kwargs["expected_value"] = data.get("expected_value")
            kwargs["operator"] = data.get("operator", "equals")
        elif node_type == "WaitAction":
            kwargs["duration"] = data.get("duration", 2.0)
        elif node_type == "MoveToTargetAction":
            kwargs["target_key"] = data.get("target_key", "target_pos")
            kwargs["arrival_dist"] = data.get("arrival_dist", 1.5)
        elif node_type == "AttackAction":
            kwargs["damage"] = data.get("damage", 15.0)
            kwargs["cooldown"] = data.get("cooldown", 1.2)
        elif node_type == "FleeAction":
            kwargs["threat_key"] = data.get("threat_key", "threat_pos")
            kwargs["safe_dist"] = data.get("safe_dist", 20.0)
        elif node_type == "SetBlackboardAction":
            kwargs["key"] = data.get("key", "")
            kwargs["value"] = data.get("value")
            kwargs["ttl"] = data.get("ttl", 0.0)
        elif node_type == "Cooldown":
            kwargs["cooldown_duration"] = data.get("cooldown_duration", 3.0)
        elif node_type == "Timeout":
            kwargs["max_duration"] = data.get("max_duration", 5.0)
        elif node_type == "Repeater":
            kwargs["max_repeats"] = data.get("max_repeats", 0)
        elif node_type == "Parallel":
            kwargs["policy"] = data.get("policy", "REQUIRE_ALL")
        elif node_type == "IsHealthLowCondition":
            kwargs["threshold"] = data.get("threshold", 0.25)
        elif node_type == "RetryUntilSuccess":
            kwargs["max_retries"] = data.get("max_retries", 0)
        elif node_type == "IsTargetInRangeCondition":
            kwargs["target_key"] = data.get("target_key", "target_pos")
            kwargs["max_range"] = data.get("max_range", 5.0)
        elif node_type == "HasLineOfSightCondition":
            kwargs["target_key"] = data.get("target_key", "target_pos")
        elif node_type == "RandomChanceCondition":
            kwargs["chance"] = data.get("chance", 0.5)
        elif node_type == "FollowTargetAction":
            kwargs["target_key"] = data.get("target_key", "target_pos")
            kwargs["follow_dist"] = data.get("follow_dist", 2.0)
        elif node_type == "PlayAnimationAction":
            kwargs["anim_name"] = data.get("anim_name", "idle")
        elif node_type == "RotateTowardsAction":
            kwargs["target_key"] = data.get("target_key", "target_pos")
            kwargs["turn_speed"] = data.get("turn_speed", 180.0)
        elif node_type == "TakeCoverAction":
            kwargs["threat_key"] = data.get("threat_key", "threat_pos")
        elif node_type == "InteractAction":
            kwargs["target_key"] = data.get("target_key", "interact_target")
        elif node_type == "PlaySoundAction":
            kwargs["sound_id"] = data.get("sound_id", "alert")
        elif node_type == "UtilitySelector":
            kwargs["score_prefix"] = data.get("score_prefix", "utility_")
        elif node_type == "WeightedRandomSelector":
            kwargs["seed"] = data.get("seed", 0)
        elif node_type == "ProbabilityDecorator":
            kwargs["probability"] = data.get("probability", 0.75)
        elif node_type == "LoopUntilDecorator":
            kwargs["max_loops"] = data.get("max_loops", 3)
            kwargs["target_status"] = data.get("target_status", "SUCCESS")
        elif hasattr(factory, "DEFAULT_PARAMS"):
            params = dict(getattr(factory, "DEFAULT_PARAMS", {}))
            if isinstance(data.get("params"), dict):
                params.update(data["params"])
            for pk in list(params.keys()):
                if pk in data:
                    params[pk] = data[pk]
            kwargs["params"] = params

        node = factory(**kwargs)
        node.position = tuple(data.get("position", [data.get("x", 0.0), data.get("y", 0.0)]))
        for child_data in data.get("children", []):
            if isinstance(child_data, dict):
                child_node = BehaviorNode.from_dict(child_data)
                node.add_child(child_node)
        return node


# ============================================================================
# COMPOSITES
# ============================================================================

class Selector(BehaviorNode):
    """
    Fallback/Selector composite: Ticks children sequentially.
    Returns SUCCESS on first SUCCESS or RUNNING on first RUNNING.
    Returns FAILURE only if all children fail.
    """
    def __init__(self, name: str = "Selector", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.current_child_index: int = 0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        while self.current_child_index < len(self.children):
            child = self.children[self.current_child_index]
            status = child.tick(character, blackboard, dt)
            if status == NodeStatus.RUNNING:
                self.status = NodeStatus.RUNNING
                return NodeStatus.RUNNING
            elif status == NodeStatus.SUCCESS:
                self.status = NodeStatus.SUCCESS
                self.current_child_index = 0
                return NodeStatus.SUCCESS
            self.current_child_index += 1

        self.current_child_index = 0
        self.status = NodeStatus.FAILURE
        return NodeStatus.FAILURE

    def reset(self) -> None:
        super().reset()
        self.current_child_index = 0


class Sequence(BehaviorNode):
    """
    Sequence composite: Ticks children sequentially.
    Returns FAILURE on first FAILURE or RUNNING on first RUNNING.
    Returns SUCCESS only if all children succeed.
    """
    def __init__(self, name: str = "Sequence", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.current_child_index: int = 0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        while self.current_child_index < len(self.children):
            child = self.children[self.current_child_index]
            status = child.tick(character, blackboard, dt)
            if status == NodeStatus.RUNNING:
                self.status = NodeStatus.RUNNING
                return NodeStatus.RUNNING
            elif status == NodeStatus.FAILURE:
                self.status = NodeStatus.FAILURE
                self.current_child_index = 0
                return NodeStatus.FAILURE
            self.current_child_index += 1

        self.current_child_index = 0
        self.status = NodeStatus.SUCCESS
        return NodeStatus.SUCCESS

    def reset(self) -> None:
        super().reset()
        self.current_child_index = 0


class Parallel(BehaviorNode):
    """
    Ticks all children concurrently.
    Policy: 'REQUIRE_ALL' (requires all to succeed) or 'REQUIRE_ONE' (succeeds if any succeeds).
    """
    def __init__(self, name: str = "Parallel", policy: str = "REQUIRE_ALL", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.policy = policy  # "REQUIRE_ALL" or "REQUIRE_ONE"

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        success_count = 0
        failure_count = 0
        running_count = 0

        for child in self.children:
            status = child.tick(character, blackboard, dt)
            if status == NodeStatus.SUCCESS:
                success_count += 1
            elif status == NodeStatus.FAILURE:
                failure_count += 1
            elif status == NodeStatus.RUNNING:
                running_count += 1

        if self.policy == "REQUIRE_ONE":
            if success_count > 0:
                self.status = NodeStatus.SUCCESS
                return NodeStatus.SUCCESS
            if running_count > 0:
                self.status = NodeStatus.RUNNING
                return NodeStatus.RUNNING
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        else:  # REQUIRE_ALL
            if failure_count > 0:
                self.status = NodeStatus.FAILURE
                return NodeStatus.FAILURE
            if running_count > 0:
                self.status = NodeStatus.RUNNING
                return NodeStatus.RUNNING
            self.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["policy"] = self.policy
        return d


class RandomSelector(BehaviorNode):
    """Executes children in a randomized sequence."""
    def __init__(self, name: str = "RandomSelector", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.order: List[int] = []
        self.order_idx: int = 0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not self.order:
            self.order = list(range(len(self.children)))
            random.shuffle(self.order)
            self.order_idx = 0

        while self.order_idx < len(self.order):
            child = self.children[self.order[self.order_idx]]
            status = child.tick(character, blackboard, dt)
            if status == NodeStatus.RUNNING:
                self.status = NodeStatus.RUNNING
                return NodeStatus.RUNNING
            elif status == NodeStatus.SUCCESS:
                self.status = NodeStatus.SUCCESS
                self.order.clear()
                return NodeStatus.SUCCESS
            self.order_idx += 1

        self.order.clear()
        self.status = NodeStatus.FAILURE
        return NodeStatus.FAILURE


# ============================================================================
# DECORATORS
# ============================================================================

class Inverter(BehaviorNode):
    """Inverts SUCCESS to FAILURE and FAILURE to SUCCESS. Keeps RUNNING."""
    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not self.children:
            return NodeStatus.FAILURE
        res = self.children[0].tick(character, blackboard, dt)
        if res == NodeStatus.SUCCESS:
            self.status = NodeStatus.FAILURE
        elif res == NodeStatus.FAILURE:
            self.status = NodeStatus.SUCCESS
        else:
            self.status = NodeStatus.RUNNING
        return self.status


class Repeater(BehaviorNode):
    """Repeats child execution up to max_repeats (0 = infinite)."""
    def __init__(self, name: str = "Repeater", max_repeats: int = 0, node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.max_repeats = max_repeats
        self.count = 0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not self.children:
            return NodeStatus.FAILURE
        res = self.children[0].tick(character, blackboard, dt)
        if res != NodeStatus.RUNNING:
            self.count += 1
            self.children[0].reset()
            if 0 < self.max_repeats <= self.count:
                self.count = 0
                self.status = NodeStatus.SUCCESS
                return NodeStatus.SUCCESS
        self.status = NodeStatus.RUNNING
        return NodeStatus.RUNNING

    def reset(self) -> None:
        super().reset()
        self.count = 0

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["max_repeats"] = self.max_repeats
        return d


class Cooldown(BehaviorNode):
    """Prevents child from running more frequently than cooldown_duration."""
    def __init__(self, name: str = "Cooldown", cooldown_duration: float = 3.0, node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.cooldown_duration = cooldown_duration
        self.last_run_time = -9999.0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        now = time.time()
        if now - self.last_run_time < self.cooldown_duration:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        if not self.children:
            return NodeStatus.FAILURE

        res = self.children[0].tick(character, blackboard, dt)
        if res in (NodeStatus.SUCCESS, NodeStatus.RUNNING):
            self.last_run_time = now
        self.status = res
        return res

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["cooldown_duration"] = self.cooldown_duration
        return d


class Timeout(BehaviorNode):
    """Fails if child spends longer than max_duration in RUNNING status."""
    def __init__(self, name: str = "Timeout", max_duration: float = 5.0, node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.max_duration = max_duration
        self.elapsed = 0.0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not self.children:
            return NodeStatus.FAILURE
        res = self.children[0].tick(character, blackboard, dt)
        if res == NodeStatus.RUNNING:
            self.elapsed += dt
            if self.elapsed >= self.max_duration:
                self.elapsed = 0.0
                self.children[0].reset()
                self.status = NodeStatus.FAILURE
                return NodeStatus.FAILURE
        else:
            self.elapsed = 0.0
        self.status = res
        return res

    def reset(self) -> None:
        super().reset()
        self.elapsed = 0.0

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["max_duration"] = self.max_duration
        return d


# ============================================================================
# CONDITIONS
# ============================================================================

class CheckBlackboardCondition(BehaviorNode):
    """Evaluates whether a blackboard key matches expected value or is truthy."""
    def __init__(self, key: str = "", expected_value: Any = None, operator: str = "equals", name: str = "CheckBB", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.key = key
        self.expected_value = expected_value
        self.operator = operator  # "equals", "not_equals", "exists", "greater", "less"

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        val = blackboard.get_value(self.key)
        passed = False
        if self.operator == "exists":
            passed = val is not None
        elif self.operator == "equals":
            passed = (val == self.expected_value)
        elif self.operator == "not_equals":
            passed = (val != self.expected_value)
        elif self.operator == "greater":
            passed = val is not None and float(val) > float(self.expected_value)
        elif self.operator == "less":
            passed = val is not None and float(val) < float(self.expected_value)
        else:
            passed = bool(val)

        self.status = NodeStatus.SUCCESS if passed else NodeStatus.FAILURE
        return self.status

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["key"] = self.key
        d["expected_value"] = self.expected_value
        d["operator"] = self.operator
        return d


class IsTargetSeenCondition(BehaviorNode):
    """Evaluates if the NPC perception currently sees its active target."""
    def __init__(self, name: str = "IsTargetSeen", node_id: Optional[str] = None):
        super().__init__(name, node_id)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        target = blackboard.get_value("target")
        if not target or not hasattr(character, "perception"):
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        
        seen = character.perception.has_active_visual(target)
        self.status = NodeStatus.SUCCESS if seen else NodeStatus.FAILURE
        return self.status


class IsHealthLowCondition(BehaviorNode):
    """Evaluates whether NPC health is below threshold ratio."""
    def __init__(self, threshold: float = 0.25, name: str = "IsHealthLow", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.threshold = threshold

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        hp = getattr(character, "health", 100.0)
        max_hp = getattr(character, "max_health", 100.0)
        ratio = hp / max(1.0, max_hp)
        self.status = NodeStatus.SUCCESS if ratio <= self.threshold else NodeStatus.FAILURE
        return self.status

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["threshold"] = self.threshold
        return d


# ============================================================================
# ACTIONS
# ============================================================================

class WaitAction(BehaviorNode):
    """Waits for specified duration in seconds."""
    def __init__(self, duration: float = 2.0, name: str = "Wait", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.duration = duration
        self.elapsed = 0.0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        self.elapsed += dt
        if self.elapsed >= self.duration:
            self.elapsed = 0.0
            self.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS
        self.status = NodeStatus.RUNNING
        return NodeStatus.RUNNING

    def reset(self) -> None:
        super().reset()
        self.elapsed = 0.0

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["duration"] = self.duration
        return d


class MoveToTargetAction(BehaviorNode):
    """Steers character towards target position or entity using navigation."""
    def __init__(self, target_key: str = "target_pos", arrival_dist: float = 1.5, name: str = "MoveToTarget", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.target_key = target_key
        self.arrival_dist = arrival_dist

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        target = blackboard.get_value(self.target_key)
        if target is None:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        # Target can be a 3D tuple/list or an entity with position
        pos = target if isinstance(target, (tuple, list)) else getattr(target, "position", None)
        if pos is None:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        curr_pos = getattr(character, "position", (0.0, 0.0, 0.0))
        dx = pos[0] - curr_pos[0]
        dy = pos[1] - curr_pos[1]
        dz = pos[2] - curr_pos[2]
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)

        if dist <= self.arrival_dist:
            if hasattr(character, "navigation"):
                character.navigation.stop()
            self.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS

        if hasattr(character, "navigation"):
            character.navigation.set_destination((pos[0], pos[1], pos[2]))
            character.navigation.step(dt)
        self.status = NodeStatus.RUNNING
        return NodeStatus.RUNNING

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["target_key"] = self.target_key
        d["arrival_dist"] = self.arrival_dist
        return d


class PatrolAction(BehaviorNode):
    """Steps along the character's patrol route."""
    def __init__(self, name: str = "Patrol", node_id: Optional[str] = None):
        super().__init__(name, node_id)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not hasattr(character, "navigation"):
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        character.navigation.update_patrol(dt)
        self.status = NodeStatus.RUNNING
        return NodeStatus.RUNNING


class AttackAction(BehaviorNode):
    """Executes an attack cycle against target."""
    def __init__(self, damage: float = 15.0, cooldown: float = 1.2, name: str = "Attack", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.damage = damage
        self.cooldown = cooldown
        self.timer = 0.0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        target = blackboard.get_value("target")
        if not target:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        self.timer += dt
        if hasattr(character, "animation_controller"):
            character.animation_controller.set_state("attacking")

        if self.timer >= self.cooldown:
            if hasattr(target, "take_damage"):
                target.take_damage(self.damage)
            self.timer = 0.0
            self.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS

        self.status = NodeStatus.RUNNING
        return NodeStatus.RUNNING

    def reset(self) -> None:
        super().reset()
        self.timer = 0.0

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["damage"] = self.damage
        d["cooldown"] = self.cooldown
        return d


class FleeAction(BehaviorNode):
    """Steers character away from current threat position."""
    def __init__(self, threat_key: str = "threat_pos", safe_dist: float = 20.0, name: str = "Flee", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.threat_key = threat_key
        self.safe_dist = safe_dist

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        threat_pos = blackboard.get_value(self.threat_key)
        if not threat_pos or not hasattr(character, "navigation"):
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        curr_pos = character.position
        dx = curr_pos[0] - threat_pos[0]
        dy = curr_pos[1] - threat_pos[1]
        dz = curr_pos[2] - threat_pos[2]
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)

        if dist >= self.safe_dist:
            character.navigation.stop()
            self.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS

        # Steer away
        force = character.navigation.compute_flee(threat_pos)
        character.navigation.apply_steering(force, dt)
        if hasattr(character, "animation_controller"):
            character.animation_controller.set_state("sprinting")
        self.status = NodeStatus.RUNNING
        return NodeStatus.RUNNING

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["threat_key"] = self.threat_key
        d["safe_dist"] = self.safe_dist
        return d


class SetBlackboardAction(BehaviorNode):
    """Writes a key-value entry into blackboard."""
    def __init__(self, key: str, value: Any, ttl: float = 0.0, name: str = "SetBB", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.key = key
        self.value = value
        self.ttl = ttl

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        blackboard.set_value(self.key, self.value, self.ttl)
        self.status = NodeStatus.SUCCESS
        return NodeStatus.SUCCESS

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["key"] = self.key
        d["value"] = self.value
        d["ttl"] = self.ttl
        return d


class PrioritySelector(BehaviorNode):
    """Executes children in strict priority order (first child has highest priority)."""
    def __init__(self, name: str = "PrioritySelector", node_id: Optional[str] = None):
        super().__init__(name, node_id)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        for child in self.children:
            status = child.tick(character, blackboard, dt)
            if status in (NodeStatus.SUCCESS, NodeStatus.RUNNING):
                self.status = status
                return status
        self.status = NodeStatus.FAILURE
        return NodeStatus.FAILURE


class DynamicSequence(BehaviorNode):
    """Sequence that re-evaluates preceding conditions on every tick to break early if state changes."""
    def __init__(self, name: str = "DynamicSequence", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.running_child_idx = 0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        for i, child in enumerate(self.children):
            status = child.tick(character, blackboard, dt)
            if status == NodeStatus.FAILURE:
                self.running_child_idx = 0
                self.status = NodeStatus.FAILURE
                return NodeStatus.FAILURE
            if status == NodeStatus.RUNNING:
                self.running_child_idx = i
                self.status = NodeStatus.RUNNING
                return NodeStatus.RUNNING
        self.running_child_idx = 0
        self.status = NodeStatus.SUCCESS
        return NodeStatus.SUCCESS


class RetryUntilSuccess(BehaviorNode):
    """Decorator: Keeps retrying its child node until it succeeds."""
    def __init__(self, max_retries: int = 0, name: str = "RetryUntilSuccess", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.max_retries = max_retries  # 0 = infinite
        self.retry_count = 0

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not self.children:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        status = self.children[0].tick(character, blackboard, dt)
        if status == NodeStatus.SUCCESS:
            self.retry_count = 0
            self.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS
        elif status == NodeStatus.RUNNING:
            self.status = NodeStatus.RUNNING
            return NodeStatus.RUNNING
        else:
            self.retry_count += 1
            if self.max_retries > 0 and self.retry_count >= self.max_retries:
                self.retry_count = 0
                self.status = NodeStatus.FAILURE
                return NodeStatus.FAILURE
            self.status = NodeStatus.RUNNING
            return NodeStatus.RUNNING

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["max_retries"] = self.max_retries
        return d


class ForceSuccess(BehaviorNode):
    """Decorator: Always returns SUCCESS regardless of child outcome."""
    def __init__(self, name: str = "ForceSuccess", node_id: Optional[str] = None):
        super().__init__(name, node_id)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if self.children:
            self.children[0].tick(character, blackboard, dt)
        self.status = NodeStatus.SUCCESS
        return NodeStatus.SUCCESS


class ForceFailure(BehaviorNode):
    """Decorator: Always returns FAILURE regardless of child outcome."""
    def __init__(self, name: str = "ForceFailure", node_id: Optional[str] = None):
        super().__init__(name, node_id)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if self.children:
            self.children[0].tick(character, blackboard, dt)
        self.status = NodeStatus.FAILURE
        return NodeStatus.FAILURE


class IsTargetInRangeCondition(BehaviorNode):
    """Checks if distance to target is within specified range."""
    def __init__(self, target_key: str = "target_pos", max_range: float = 5.0, name: str = "IsInRange", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.target_key = target_key
        self.max_range = float(max_range)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        t_pos = blackboard.get_value(self.target_key)
        if not t_pos or not hasattr(character, "position"):
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        c_pos = character.position
        dist = math.dist(c_pos, t_pos) if hasattr(math, "dist") else math.sqrt(sum((a - b)**2 for a, b in zip(c_pos, t_pos)))
        self.status = NodeStatus.SUCCESS if dist <= self.max_range else NodeStatus.FAILURE
        return self.status

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["target_key"] = self.target_key
        d["max_range"] = self.max_range
        return d


class HasLineOfSightCondition(BehaviorNode):
    """Checks if direct line of sight between character and target is unobstructed."""
    def __init__(self, target_key: str = "target_pos", name: str = "HasLOS", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.target_key = target_key

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        t_pos = blackboard.get_value(self.target_key)
        if not t_pos or not hasattr(character, "perception"):
            self.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS
        clear = character.perception.check_line_of_sight(character.position, t_pos) if hasattr(character.perception, "check_line_of_sight") else True
        self.status = NodeStatus.SUCCESS if clear else NodeStatus.FAILURE
        return self.status

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["target_key"] = self.target_key
        return d


class RandomChanceCondition(BehaviorNode):
    """Evaluates to SUCCESS with a given probability (0.0 to 1.0)."""
    def __init__(self, chance: float = 0.5, name: str = "RandomChance", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.chance = float(chance)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        self.status = NodeStatus.SUCCESS if random.random() < self.chance else NodeStatus.FAILURE
        return self.status

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["chance"] = self.chance
        return d


class FollowTargetAction(BehaviorNode):
    """Continuously follows a moving target maintaining standoff distance."""
    def __init__(self, target_key: str = "target_pos", follow_dist: float = 2.0, name: str = "FollowTarget", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.target_key = target_key
        self.follow_dist = float(follow_dist)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        t_pos = blackboard.get_value(self.target_key)
        if not t_pos or not hasattr(character, "navigation"):
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        c_pos = character.position
        dist = math.sqrt(sum((a - b)**2 for a, b in zip(c_pos, t_pos)))
        if dist <= self.follow_dist:
            character.navigation.stop()
            self.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS
        character.navigation.set_destination(t_pos)
        character.navigation.step(dt)
        self.status = NodeStatus.RUNNING
        return NodeStatus.RUNNING

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["target_key"] = self.target_key
        d["follow_dist"] = self.follow_dist
        return d


class PlayAnimationAction(BehaviorNode):
    """Triggers an animation state on the character."""
    def __init__(self, anim_name: str = "idle", name: str = "PlayAnim", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.anim_name = anim_name

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if hasattr(character, "animation_controller"):
            character.animation_controller.set_state(self.anim_name)
        self.status = NodeStatus.SUCCESS
        return NodeStatus.SUCCESS

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["anim_name"] = self.anim_name
        return d


class RotateTowardsAction(BehaviorNode):
    """Aligns character heading towards target position."""
    def __init__(self, target_key: str = "target_pos", turn_speed: float = 180.0, name: str = "RotateTowards", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.target_key = target_key
        self.turn_speed = float(turn_speed)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        t_pos = blackboard.get_value(self.target_key)
        if not t_pos or not hasattr(character, "navigation"):
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        dx = t_pos[0] - character.position[0]
        dz = t_pos[2] - character.position[2]
        target_angle = math.degrees(math.atan2(dx, dz))
        curr_angle = character.navigation.heading
        diff = (target_angle - curr_angle + 180.0) % 360.0 - 180.0
        if abs(diff) < 5.0:
            character.navigation.heading = target_angle
            self.status = NodeStatus.SUCCESS
            return NodeStatus.SUCCESS
        step = math.copysign(min(abs(diff), self.turn_speed * dt), diff)
        character.navigation.heading = (curr_angle + step) % 360.0
        self.status = NodeStatus.RUNNING
        return NodeStatus.RUNNING

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["target_key"] = self.target_key
        d["turn_speed"] = self.turn_speed
        return d


class TakeCoverAction(BehaviorNode):
    """Finds nearest cover obstacle and moves behind it."""
    def __init__(self, threat_key: str = "threat_pos", name: str = "TakeCover", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.threat_key = threat_key

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        self.status = NodeStatus.SUCCESS
        return NodeStatus.SUCCESS


class InteractAction(BehaviorNode):
    """Interacts with target interactable object."""
    def __init__(self, target_key: str = "interact_target", name: str = "Interact", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.target_key = target_key

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        self.status = NodeStatus.SUCCESS
        return NodeStatus.SUCCESS


class PlaySoundAction(BehaviorNode):
    """Plays an audio sound effect."""
    def __init__(self, sound_id: str = "alert", name: str = "PlaySound", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.sound_id = sound_id

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        self.status = NodeStatus.SUCCESS
        return NodeStatus.SUCCESS


# ============================================================================
# EXPANDED BEHAVIOR NETWORK (COMPOSITES, DECORATORS & DOMAIN NODES)
# ============================================================================

class UtilitySelector(BehaviorNode):
    """Selects and executes the child whose blackboard utility score is highest."""
    def __init__(self, score_prefix: str = "utility_", name: str = "UtilitySelector", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.score_prefix = score_prefix

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not self.children:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE

        def _score(child: BehaviorNode) -> float:
            raw = blackboard.get_value(f"{self.score_prefix}{child.name}", None) if blackboard else None
            if raw is None:
                raw = getattr(child, "params", {}).get("utility_weight", 1.0) if hasattr(child, "params") else 1.0
            try:
                return float(raw)
            except (TypeError, ValueError):
                return 0.0

        ordered = sorted(self.children, key=_score, reverse=True)
        for child in ordered:
            st = child.tick(character, blackboard, dt)
            if st in (NodeStatus.SUCCESS, NodeStatus.RUNNING):
                self.status = st
                return st
        self.status = NodeStatus.FAILURE
        return NodeStatus.FAILURE

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["score_prefix"] = self.score_prefix
        return d


class WeightedRandomSelector(BehaviorNode):
    """Picks a child probabilistically using each child's weight (or uniform)."""
    def __init__(self, seed: int = 0, name: str = "WeightedRandomSelector", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.seed = int(seed)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not self.children:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        weights = []
        for c in self.children:
            w = c.params.get("weight", 1.0) if hasattr(c, "params") else 1.0
            weights.append(max(0.01, float(w)))
        chosen = random.choices(self.children, weights=weights, k=1)[0]
        self.status = chosen.tick(character, blackboard, dt)
        return self.status


class ProbabilityDecorator(BehaviorNode):
    """Ticks its single child only with configured probability (0..1)."""
    def __init__(self, probability: float = 0.75, name: str = "ProbabilityDecorator", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.probability = float(probability)

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not self.children:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        if random.random() > self.probability:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        self.status = self.children[0].tick(character, blackboard, dt)
        return self.status

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["probability"] = self.probability
        return d


class LoopUntilDecorator(BehaviorNode):
    """Repeats ticking its child up to max_loops until it matches target_status."""
    def __init__(self, max_loops: int = 3, target_status: str = "SUCCESS", name: str = "LoopUntilDecorator", node_id: Optional[str] = None):
        super().__init__(name, node_id)
        self.max_loops = int(max_loops)
        self.target_status = str(target_status).upper()

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if not self.children:
            self.status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        desired = NodeStatus.SUCCESS if self.target_status == "SUCCESS" else NodeStatus.FAILURE
        last_status = NodeStatus.FAILURE
        for _ in range(max(1, self.max_loops)):
            last_status = self.children[0].tick(character, blackboard, dt)
            if last_status == desired:
                self.status = desired
                return desired
        self.status = last_status
        return self.status

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["max_loops"] = self.max_loops
        d["target_status"] = self.target_status
        return d


class ParametricBehaviorNode(BehaviorNode):
    """
    Unified parametric behavior leaf node supporting Perception, Combat,
    Driving/Traffic, Social/Trade/Needs, and Squad Coordination behaviors.
    """
    NODE_KIND: str = "action"  # "condition" or "action"
    RULE_ID: str = "generic_action"
    DEFAULT_PARAMS: Dict[str, Any] = {}

    def __init__(self, params: Optional[Dict[str, Any]] = None, name: Optional[str] = None, node_id: Optional[str] = None, **kwargs: Any):
        super().__init__(name or self.__class__.__name__, node_id)
        merged = dict(self.DEFAULT_PARAMS)
        if isinstance(params, dict):
            merged.update(params)
        for k, v in kwargs.items():
            if k in self.DEFAULT_PARAMS or k not in ("children", "parent"):
                merged[k] = v
        self.params: Dict[str, Any] = merged

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if self.NODE_KIND == "condition":
            ok = self._eval_condition(character, blackboard)
            self.status = NodeStatus.SUCCESS if ok else NodeStatus.FAILURE
            return self.status
        self._exec_action(character, blackboard, dt)
        self.status = NodeStatus.SUCCESS
        return self.status

    def _eval_condition(self, character: Any, blackboard: Any) -> bool:
        p = self.params
        bb_get = blackboard.get_value if blackboard is not None else (lambda k, d=None: d)
        r = self.RULE_ID

        if r == "hear_noise":
            return float(bb_get(p.get("noise_key", "last_noise_level"), 0.0) or 0.0) >= float(p.get("threshold", 0.4))
        if r == "detect_proximity":
            t_pos = bb_get(p.get("target_key", "target_pos"), None)
            c_pos = getattr(character, "position", None)
            if t_pos and c_pos:
                dist = math.sqrt(sum((float(a) - float(b)) ** 2 for a, b in zip(c_pos, t_pos)))
                return dist <= float(p.get("radius", 12.0))
            return False
        if r == "sense_threat":
            return float(bb_get(p.get("threat_key", "threat_level"), 0.0) or 0.0) >= float(p.get("min_threat", 0.5))
        if r == "time_of_day":
            hour = float(bb_get("world_hour", 12.0) or 12.0) % 24.0
            s_hr = float(p.get("start_hour", 18.0)) % 24.0
            e_hr = float(p.get("end_hour", 6.0)) % 24.0
            return (s_hr <= hour <= e_hr) if s_hr <= e_hr else (hour >= s_hr or hour <= e_hr)
        if r == "weather_check":
            return str(bb_get("weather", "clear")).lower() == str(p.get("expected_weather", "rain")).lower()
        if r == "memory_recall":
            val = bb_get(p.get("memory_key", "known_threat"), None)
            return bool(val)
        if r == "traffic_light":
            sig = str(bb_get(p.get("signal_key", "traffic_signal"), "green")).lower()
            return sig == str(p.get("required_state", "green")).lower()
        if r == "brake_obstacle":
            d = float(bb_get(p.get("obstacle_key", "front_distance"), 999.0) or 999.0)
            return d <= float(p.get("sensor_dist", 14.0))
        if r == "crowd_panic":
            return float(bb_get(p.get("panic_key", "crowd_panic"), 0.0) or 0.0) >= float(p.get("threshold", 0.6))
        return True

    def _exec_action(self, character: Any, blackboard: Any, dt: float) -> None:
        if blackboard is None:
            return
        p = self.params
        r = self.RULE_ID
        blackboard.set_value("last_action", self.__class__.__name__)

        if r == "share_target":
            src = blackboard.get_value(p.get("source_key", "target_pos"), None)
            if src is not None:
                blackboard.set_value(p.get("shared_key", "squad_target"), src)
        elif r == "reload_weapon":
            blackboard.set_value("ammo", int(p.get("mag_size", 30)))
        elif r == "ranged_fire":
            ammo_key = p.get("ammo_key", "ammo")
            cur = int(blackboard.get_value(ammo_key, 10) or 0)
            if cur > 0:
                blackboard.set_value(ammo_key, cur - 1)
        elif r == "broadcast_alert":
            blackboard.set_value("squad_alert", p.get("alert_type", "enemy_spotted"))
        elif r == "assign_role":
            blackboard.set_value("squad_role", p.get("role_name", "flanker"))
        elif r == "signal_turn":
            blackboard.set_value("turn_signal", p.get("indicator", "left"))
        elif r == "eat_drink":
            nk = p.get("need_key", "hunger")
            cur = float(blackboard.get_value(nk, 50.0) or 0.0)
            blackboard.set_value(nk, min(100.0, cur + float(p.get("amount", 35.0))))
        elif r == "rest_sleep":
            cur = float(blackboard.get_value("energy", 50.0) or 0.0)
            blackboard.set_value("energy", min(100.0, cur + float(p.get("restore_rate", 15.0)) * max(dt, 0.1)))

        if hasattr(character, "current_action"):
            character.current_action = self.__class__.__name__

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d["params"] = dict(self.params)
        for k, v in self.params.items():
            if k not in d:
                d[k] = v
        return d


# Data-driven definitions for 36 specialized behavior network leaf nodes
_PARAMETRIC_NODE_SPECS: List[Tuple[str, str, str, Dict[str, Any], str]] = [
    # Perception & Sensors (6)
    ("HearNoiseCondition", "condition", "hear_noise", {"noise_key": "last_noise_level", "threshold": 0.4}, "Evaluates whether nearby sound intensity exceeds threshold."),
    ("DetectPlayerProximityCondition", "condition", "detect_proximity", {"target_key": "target_pos", "radius": 12.0}, "Checks distance to target position against detection radius."),
    ("SenseThreatLevelCondition", "condition", "sense_threat", {"threat_key": "threat_level", "min_threat": 0.5}, "Checks whether perceived threat intensity meets minimum threshold."),
    ("CheckTimeOfDayCondition", "condition", "time_of_day", {"start_hour": 18.0, "end_hour": 6.0}, "Succeeds when current world_hour falls inside configured schedule window."),
    ("CheckWeatherCondition", "condition", "weather_check", {"expected_weather": "rain"}, "Checks if active environment weather matches expected_weather."),
    ("MemoryRecallCondition", "condition", "memory_recall", {"memory_key": "known_threat", "max_age": 15.0}, "Checks if a remembered clue or target entry exists in blackboard."),
    # Combat & Tactics (8)
    ("AimAtTargetAction", "action", "aim_target", {"target_key": "target_pos", "accuracy": 0.85}, "Aligns weapon aim toward target position."),
    ("RangedFireAction", "action", "ranged_fire", {"ammo_key": "ammo", "range": 25.0, "damage": 18.0}, "Fires ranged projectile and decrements magazine counter."),
    ("MeleeComboAction", "action", "melee_combo", {"combo_hits": 3, "damage": 14.0, "stamina_cost": 15.0}, "Executes multi-hit melee combo sequence."),
    ("DodgeRollAction", "action", "dodge_roll", {"direction": "lateral", "stamina_cost": 20.0, "distance": 3.5}, "Performs evasive dodge roll maneuver."),
    ("BlockShieldAction", "action", "block_shield", {"duration": 1.5, "mitigation": 0.8}, "Raises defensive guard/shield stance."),
    ("FlankTargetAction", "action", "flank_target", {"angle_deg": 75.0, "distance": 6.0}, "Moves along lateral flank vector around active target."),
    ("ReloadWeaponAction", "action", "reload_weapon", {"reload_time": 1.8, "mag_size": 30}, "Reloads equipped weapon magazine to full capacity."),
    ("ThrowGrenadeAction", "action", "throw_grenade", {"target_key": "target_pos", "radius": 5.0, "damage": 45.0}, "Launches area-effect explosive toward target coordinates."),
    # Driving & Traffic AI (7)
    ("FollowRoadLaneAction", "action", "follow_lane", {"lane_id": 0, "speed_kmh": 50.0}, "Drives vehicle smoothly along assigned road lane spline."),
    ("ObeyTrafficLightCondition", "condition", "traffic_light", {"signal_key": "traffic_signal", "required_state": "green"}, "Checks intersection traffic light color state."),
    ("OvertakeVehicleAction", "action", "overtake", {"clearance": 8.0, "boost_speed": 75.0}, "Performs lane-change overtake around slower traffic."),
    ("BrakeForObstacleCondition", "condition", "brake_obstacle", {"sensor_dist": 14.0, "obstacle_key": "front_distance"}, "Checks forward lidar/radar obstacle distance."),
    ("ParkVehicleAction", "action", "park_vehicle", {"spot_key": "parking_spot", "precision": 0.6}, "Aligns and parks vehicle cleanly into designated slot."),
    ("SwerveAvoidAction", "action", "swerve_avoid", {"avoid_dir": "right", "steer_angle": 35.0}, "Executes emergency steering avoidance maneuver."),
    ("SignalTurnAction", "action", "signal_turn", {"indicator": "left", "duration": 2.0}, "Activates left/right turn indicator lights."),
    # Social, Trade & Needs (8)
    ("GreetPlayerAction", "action", "greet_player", {"greeting": "Merhaba!", "friendly": True}, "Plays greeting gesture and sets friendly social state."),
    ("StartDialogueAction", "action", "start_dialogue", {"dialogue_id": "intro_01", "camera_focus": True}, "Triggers branching dialogue session with player."),
    ("TradeOfferAction", "action", "trade_offer", {"item_id": "supply_pack", "price": 50}, "Opens trade barter exchange state."),
    ("GiveQuestAction", "action", "give_quest", {"quest_id": "city_delivery", "reward_xp": 250}, "Assigns mission objective and registers reward metadata."),
    ("WorkAtStationAction", "action", "work_station", {"station_key": "workbench", "duration": 4.0}, "Executes daily job/craft cycle at designated station."),
    ("RestSleepAction", "action", "rest_sleep", {"bed_key": "home_bed", "restore_rate": 15.0}, "Restores character energy at rest point."),
    ("EatDrinkAction", "action", "eat_drink", {"need_key": "hunger", "amount": 35.0}, "Satisfies sustenance need and restores hunger/thirst metric."),
    ("FleeCrowdPanicCondition", "condition", "crowd_panic", {"panic_key": "crowd_panic", "threshold": 0.6}, "Checks whether ambient crowd panic exceeds flee threshold."),
    # Squad & Swarm Coordination (7)
    ("BroadcastAlertAction", "action", "broadcast_alert", {"alert_type": "enemy_spotted", "radius": 30.0}, "Broadcasts tactical alert message across nearby squad members."),
    ("FormSquadFormationAction", "action", "form_squad", {"formation": "wedge", "spacing": 3.0}, "Aligns agent slot into tactical squad formation."),
    ("CallBackupAction", "action", "call_backup", {"squad_channel": "alpha", "count": 2}, "Requests backup units on squad radio channel."),
    ("ShareBlackboardTargetAction", "action", "share_target", {"source_key": "target_pos", "shared_key": "squad_target"}, "Publishes local target coordinates to shared squad key."),
    ("AssignRoleAction", "action", "assign_role", {"role_name": "flanker", "priority": 2}, "Assigns tactical combat/support role in squad blackboard."),
    ("HoldPositionAction", "action", "hold_position", {"guard_radius": 4.0, "duration": 5.0}, "Holds defensive perimeter around anchor coordinate."),
    ("EscortVipAction", "action", "escort_vip", {"vip_key": "vip_pos", "escort_dist": 2.5}, "Maintains protective escort offset next to VIP target."),
]

_GENERATED_NODE_CLASSES: Dict[str, Any] = {}
for _cls_name, _kind, _rule, _defaults, _doc in _PARAMETRIC_NODE_SPECS:
    _cls = type(
        _cls_name,
        (ParametricBehaviorNode,),
        {
            "__doc__": _doc,
            "NODE_KIND": _kind,
            "RULE_ID": _rule,
            "DEFAULT_PARAMS": dict(_defaults),
        },
    )
    globals()[_cls_name] = _cls
    _GENERATED_NODE_CLASSES[_cls_name] = _cls


# Node Registry for Deserialization and Studio Palette
NODE_REGISTRY: Dict[str, Any] = {
    "BehaviorNode": BehaviorNode,
    "Selector": Selector,
    "Sequence": Sequence,
    "Parallel": Parallel,
    "RandomSelector": RandomSelector,
    "PrioritySelector": PrioritySelector,
    "DynamicSequence": DynamicSequence,
    "UtilitySelector": UtilitySelector,
    "WeightedRandomSelector": WeightedRandomSelector,
    "Inverter": Inverter,
    "Repeater": Repeater,
    "RetryUntilSuccess": RetryUntilSuccess,
    "Cooldown": Cooldown,
    "Timeout": Timeout,
    "ForceSuccess": ForceSuccess,
    "ForceFailure": ForceFailure,
    "ProbabilityDecorator": ProbabilityDecorator,
    "LoopUntilDecorator": LoopUntilDecorator,
    "CheckBlackboardCondition": CheckBlackboardCondition,
    "IsTargetSeenCondition": IsTargetSeenCondition,
    "IsTargetInRangeCondition": IsTargetInRangeCondition,
    "HasLineOfSightCondition": HasLineOfSightCondition,
    "IsHealthLowCondition": IsHealthLowCondition,
    "RandomChanceCondition": RandomChanceCondition,
    "WaitAction": WaitAction,
    "MoveToTargetAction": MoveToTargetAction,
    "FollowTargetAction": FollowTargetAction,
    "PatrolAction": PatrolAction,
    "AttackAction": AttackAction,
    "FleeAction": FleeAction,
    "PlayAnimationAction": PlayAnimationAction,
    "RotateTowardsAction": RotateTowardsAction,
    "TakeCoverAction": TakeCoverAction,
    "InteractAction": InteractAction,
    "PlaySoundAction": PlaySoundAction,
    "SetBlackboardAction": SetBlackboardAction,
    **_GENERATED_NODE_CLASSES,
}


class BehaviorTree:
    """
    Manages and executes an entire Behavior Tree hierarchy.
    Supports both hierarchical recursive format and visual canvas flat node-list format.
    """
    def __init__(self, root: Optional[BehaviorNode] = None, name: str = "BehaviorTree"):
        self.name: str = name
        self.root: Optional[BehaviorNode] = root
        self.last_status: NodeStatus = NodeStatus.FAILURE
        self.initial_blackboard: Dict[str, Any] = {}

    def tick(self, character: Any, blackboard: Any, dt: float) -> NodeStatus:
        if self.root is None:
            self.last_status = NodeStatus.FAILURE
            return NodeStatus.FAILURE
        self.last_status = self.root.tick(character, blackboard, dt)
        return self.last_status

    def reset(self) -> None:
        if self.root:
            self.root.reset()
        self.last_status = NodeStatus.FAILURE

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "root": self.root.to_dict() if self.root else None,
            "blackboard": self.initial_blackboard
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BehaviorTree':
        tree = cls(name=data.get("tree_name") or data.get("name", "BehaviorTree"))
        if "blackboard" in data and isinstance(data["blackboard"], dict):
            tree.initial_blackboard = dict(data["blackboard"])

        # Format 1: Visual Canvas Graph format (flat list of nodes)
        if "nodes" in data and isinstance(data["nodes"], list):
            nodes_data = data["nodes"]
            node_map: Dict[str, Tuple[BehaviorNode, List[str], Optional[str]]] = {}
            for nd in nodes_data:
                nid = nd.get("id")
                flat_data = dict(nd)
                if "properties" in nd and isinstance(nd["properties"], dict):
                    for pk, pv in nd["properties"].items():
                        if pk not in flat_data:
                            flat_data[pk] = pv
                raw_children = flat_data.get("children", [])
                flat_data["children"] = [c for c in raw_children if isinstance(c, dict)]
                node_inst = BehaviorNode.from_dict(flat_data)
                node_inst.position = (float(nd.get("x", 0.0)), float(nd.get("y", 0.0)))
                node_map[nid] = (node_inst, [str(c) for c in raw_children if isinstance(c, (str, int))], nd.get("parent"))

            root_candidates = []
            for nid, (node_inst, child_ids, parent_id) in node_map.items():
                if not parent_id:
                    root_candidates.append(node_inst)
                for cid in child_ids:
                    if cid in node_map:
                        node_inst.add_child(node_map[cid][0])

            if root_candidates:
                tree.root = root_candidates[0]
            elif nodes_data and nodes_data[0].get("id") in node_map:
                tree.root = node_map[nodes_data[0]["id"]][0]

            return tree

        # Format 2: Hierarchical tree format
        root_data = data.get("root")
        if root_data:
            tree.root = BehaviorNode.from_dict(root_data)
        return tree
