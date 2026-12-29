# -*- coding: utf-8 -*-
"""
SuraScript 3D Engine - NPC Blackboard Architecture
Central typed memory store for AI decision making, behavior trees, and squad coordination.
Lead Architect: Supra | © 2026 Sura Project
"""

import time
from typing import Any, Dict, Optional, Callable, List, Tuple


class BlackboardEntry:
    def __init__(self, value: Any, ttl: float = 0.0):
        self.value = value
        self.ttl = ttl  # 0.0 means infinite / permanent until changed
        self.created_at = time.time()
        self.last_modified = self.created_at

    def is_expired(self, current_time: Optional[float] = None) -> bool:
        if self.ttl <= 0.0:
            return False
        now = current_time if current_time is not None else time.time()
        return (now - self.last_modified) > self.ttl

    def to_dict(self) -> Dict[str, Any]:
        return {
            "value": self.value,
            "ttl": self.ttl,
            "created_at": self.created_at,
            "last_modified": self.last_modified
        }


class NPCBlackboard:
    """
    Hierarchical typed blackboard for AI nodes, sensory events, and inter-NPC communication.
    Supports time-to-live (TTL) expiration, listener hooks, and parent blackboard delegation.
    """
    def __init__(self, parent: Optional['NPCBlackboard'] = None):
        self.parent: Optional['NPCBlackboard'] = parent
        self._entries: Dict[str, BlackboardEntry] = {}
        self._listeners: Dict[str, List[Callable[[str, Any, Any], None]]] = {}

    def set_value(self, key: str, value: Any, ttl: float = 0.0) -> None:
        """Stores a value with optional expiration TTL in seconds."""
        old_val = self.get_value(key)
        entry = BlackboardEntry(value, ttl)
        self._entries[key] = entry
        
        # Fire change listeners
        if key in self._listeners and old_val != value:
            for listener in self._listeners[key]:
                try:
                    listener(key, old_val, value)
                except Exception:
                    pass

    def get_value(self, key: str, default: Any = None) -> Any:
        """Retrieves a value, delegating to parent if not found or expired."""
        now = time.time()
        if key in self._entries:
            entry = self._entries[key]
            if entry.is_expired(now):
                del self._entries[key]
            else:
                return entry.value
                
        if self.parent is not None:
            return self.parent.get_value(key, default)
            
        return default

    def has_key(self, key: str) -> bool:
        val = self.get_value(key, default=None)
        return val is not None

    def clear_key(self, key: str) -> bool:
        if key in self._entries:
            old_val = self._entries[key].value
            del self._entries[key]
            if key in self._listeners:
                for listener in self._listeners[key]:
                    try:
                        listener(key, old_val, None)
                    except Exception:
                        pass
            return True
        return False

    def clear_expired(self) -> int:
        """Purges all expired entries and returns count purged."""
        now = time.time()
        expired_keys = [k for k, v in self._entries.items() if v.is_expired(now)]
        for k in expired_keys:
            self.clear_key(k)
        return len(expired_keys)

    # Typed convenience accessors
    def get_bool(self, key: str, default: bool = False) -> bool:
        val = self.get_value(key, default)
        return bool(val)

    def get_float(self, key: str, default: float = 0.0) -> float:
        val = self.get_value(key, default)
        try:
            return float(val)
        except (ValueError, TypeError):
            return default

    def get_int(self, key: str, default: int = 0) -> int:
        val = self.get_value(key, default)
        try:
            return int(val)
        except (ValueError, TypeError):
            return default

    def get_str(self, key: str, default: str = "") -> str:
        val = self.get_value(key, default)
        return str(val) if val is not None else default

    def get_vec3(self, key: str, default: Tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Tuple[float, float, float]:
        val = self.get_value(key, default)
        if isinstance(val, (tuple, list)) and len(val) >= 3:
            return (float(val[0]), float(val[1]), float(val[2]))
        return default

    def add_listener(self, key: str, callback: Callable[[str, Any, Any], None]) -> None:
        """Registers a callback whenever key changes: callback(key, old_value, new_value)."""
        if key not in self._listeners:
            self._listeners[key] = []
        if callback not in self._listeners[key]:
            self._listeners[key].append(callback)

    def remove_listener(self, key: str, callback: Callable[[str, Any, Any], None]) -> None:
        if key in self._listeners and callback in self._listeners[key]:
            self._listeners[key].remove(callback)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes non-expired entries."""
        now = time.time()
        return {
            k: v.to_dict()
            for k, v in self._entries.items()
            if not v.is_expired(now)
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        self._entries.clear()
        for k, v in data.items():
            if isinstance(v, dict) and "value" in v:
                entry = BlackboardEntry(v["value"], v.get("ttl", 0.0))
                entry.created_at = v.get("created_at", time.time())
                entry.last_modified = v.get("last_modified", time.time())
                self._entries[k] = entry
            else:
                self.set_value(k, v)
