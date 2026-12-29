# -*- coding: utf-8 -*-
"""
Sura Security Core (SSC) — Centralized Security Policy, Default-Deny Authorization & Audit Log.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


SSA_VERSION = "1.0.0"

_SECRET_REDACT_PATTERNS = [
    (re.compile(r"(sk-[A-Za-z0-9_\-]{12,})"), "[REDACTED:API_KEY]"),
    (re.compile(r"(AIza[0-9A-Za-z\-_]{16,})"), "[REDACTED:GOOGLE_KEY]"),
    (re.compile(r"(-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----)"), "[REDACTED:PRIVATE_KEY]"),
    (re.compile(r'("?(?:api_key|passcode|secret|token|private_key|dek|kek|password)"?\s*[:=]\s*["\']?)([^\s"\',}]+)', re.IGNORECASE), r"\1[REDACTED]"),
]


class SecurityPolicyError(PermissionError):
    """Raised when Sura Security Core rejects an operation under fail-closed policy."""


class SecurityTamperError(ValueError):
    """Raised when an integrity, authentication tag, or signature check fails."""


@dataclass(frozen=True)
class PolicyDecision:
    """Auditable authorization outcome from Sura Security Core."""

    allowed: bool
    actor: str
    action: str
    resource: str
    reason: str
    rule_id: str = "DEFAULT_DENY"
    timestamp: str = field(default_factory=lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


@dataclass
class SecurityPolicyConfig:
    """Central security configuration with fail-closed secure defaults."""

    default_deny: bool = True
    fail_closed: bool = True
    strict_tls: bool = True
    allow_legacy_file_read: bool = True
    enforce_no_crypto_downgrade: bool = True
    ai_default_read_only: bool = True
    ai_require_explicit_files: bool = True
    ai_require_human_write_approval: bool = True
    ai_require_egress_approval: bool = True
    plugin_require_signature: bool = True
    plugin_sandbox_required: bool = True
    automation_require_shell_grant: bool = True
    automation_require_python_grant: bool = True
    automation_require_network_grant: bool = True
    native_dll_verify_integrity: bool = True
    audit_log_enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SecurityPolicyConfig":
        valid_fields = cls.__dataclass_fields__.keys()
        clean = {k: v for k, v in (data or {}).items() if k in valid_fields}
        return cls(**clean)


def redact_sensitive_text(text: str) -> str:
    """Mask API keys, PEM private keys, and secrets before logging or display."""
    out = str(text or "")
    for pat, repl in _SECRET_REDACT_PATTERNS:
        out = pat.sub(repl, out)
    return out


class SecurityAuditLogger:
    """Structured JSONL security audit trail with automatic secret redaction."""

    def __init__(self, log_path: Optional[str] = None, max_memory_events: int = 500):
        base = os.path.abspath(os.path.join(os.path.expanduser("~"), ".surascript", "security"))
        self.log_path = os.path.abspath(log_path or os.path.join(base, "sura_shield_audit.jsonl"))
        self._max_memory = max(50, int(max_memory_events))
        self._events: List[Dict[str, Any]] = []
        self._lock = threading.Lock()

    def record(
        self,
        category: str,
        actor: str,
        action: str,
        resource: str,
        allowed: bool,
        reason: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        safe_meta = {}
        for k, v in (metadata or {}).items():
            kl = str(k).lower()
            if any(tok in kl for tok in ("key", "secret", "passcode", "password", "token", "private")):
                safe_meta[k] = "[REDACTED]"
            else:
                safe_meta[k] = redact_sensitive_text(str(v))

        event = {
            "event_id": uuid.uuid4().hex[:12],
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "category": str(category),
            "actor": str(actor),
            "action": str(action),
            "resource": redact_sensitive_text(str(resource)),
            "decision": "ALLOW" if allowed else "DENY",
            "reason": redact_sensitive_text(str(reason)),
            "metadata": safe_meta,
        }
        with self._lock:
            self._events.append(event)
            if len(self._events) > self._max_memory:
                self._events = self._events[-self._max_memory :]
            try:
                os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(event, ensure_ascii=False) + "\n")
            except OSError:
                pass
        return event

    def get_recent(self, limit: int = 100, category: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self._events)
        if not items and os.path.isfile(self.log_path):
            try:
                with open(self.log_path, "r", encoding="utf-8", errors="replace") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            items.append(json.loads(line))
            except Exception:
                pass
        if category:
            items = [e for e in items if e.get("category") == category]
        return items[-max(1, int(limit)) :]


class SuraSecurityCore:
    """
    2.1 Sura Security Core (SSC)
    Central default-deny authorization coordinator, capability registry, and audit hub.
    """

    def __init__(
        self,
        state_dir: Optional[str] = None,
        policy: Optional[SecurityPolicyConfig] = None,
    ):
        self.state_dir = os.path.abspath(
            state_dir or os.path.join(os.path.expanduser("~"), ".surascript", "security")
        )
        os.makedirs(self.state_dir, exist_ok=True)
        self.config_path = os.path.join(self.state_dir, "shield_policy.json")
        self.policy = policy or self._load_policy()
        self.audit = SecurityAuditLogger(os.path.join(self.state_dir, "sura_shield_audit.jsonl"))
        self._lock = threading.Lock()
        # (actor, action) -> set of resource prefixes or "*"
        self._grants: Dict[Tuple[str, str], Set[str]] = {}
        self._authenticated_actors: Dict[str, str] = {"sura_studio_core": "local_user"}

    def _load_policy(self) -> SecurityPolicyConfig:
        if os.path.isfile(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    return SecurityPolicyConfig.from_dict(json.load(f))
            except Exception:
                # Fail closed: invalid policy config reverts to hardened defaults
                return SecurityPolicyConfig()
        return SecurityPolicyConfig()

    def save_policy(self) -> str:
        os.makedirs(self.state_dir, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.policy.to_dict(), f, ensure_ascii=False, indent=2)
        self.audit.record("POLICY", "sura_studio_core", "save_policy", self.config_path, True, "Güvenlik politikası kaydedildi")
        return self.config_path

    def update_policy(self, **kwargs: Any) -> SecurityPolicyConfig:
        valid = SecurityPolicyConfig.__dataclass_fields__.keys()
        for k, v in kwargs.items():
            if k not in valid:
                raise SecurityPolicyError(f"Geçersiz güvenlik politikası alanı: {k!r}")
            setattr(self.policy, k, v)
        self.save_policy()
        return self.policy

    def register_authentication(self, actor: str, principal: str) -> None:
        with self._lock:
            self._authenticated_actors[str(actor)] = str(principal)
        self.audit.record("AUTH", actor, "authenticate", principal, True, "Kimlik doğrulama kaydedildi")

    def is_authenticated(self, actor: str) -> bool:
        with self._lock:
            return actor in self._authenticated_actors

    def grant_capability(self, actor: str, action: str, resource: str = "*") -> None:
        with self._lock:
            self._grants.setdefault((str(actor), str(action)), set()).add(str(resource))
        self.audit.record("POLICY", "user", f"grant:{action}", f"{actor} -> {resource}", True, "Açık yetki verildi")

    def revoke_capability(self, actor: str, action: str, resource: Optional[str] = None) -> None:
        with self._lock:
            key = (str(actor), str(action))
            if resource is None:
                self._grants.pop(key, None)
            elif key in self._grants:
                self._grants[key].discard(str(resource))
        self.audit.record("POLICY", "user", f"revoke:{action}", f"{actor} -> {resource or '*'}", True, "Yetki iptal edildi")

    def authorize(
        self,
        actor: str,
        action: str,
        resource: str = "*",
        require_auth: bool = False,
        raise_on_deny: bool = False,
    ) -> PolicyDecision:
        """
        Evaluate access request under default-deny policy.
        Only explicitly granted `(actor, action, resource)` tuples or trusted core actions pass.
        """
        actor_s = str(actor)
        action_s = str(action)
        res_s = str(resource or "*")

        if require_auth and not self.is_authenticated(actor_s):
            dec = PolicyDecision(False, actor_s, action_s, res_s, "Kimlik doğrulaması gerekli", "AUTH_REQUIRED")
            self.audit.record("AUTHZ", actor_s, action_s, res_s, False, dec.reason)
            if raise_on_deny:
                raise SecurityPolicyError(dec.reason)
            return dec

        allowed = False
        reason = "Varsayılan red politikası (Default-Deny): Açık izin yok."
        rule_id = "DEFAULT_DENY"

        with self._lock:
            granted_resources = set(self._grants.get((actor_s, action_s), ()))
            granted_resources |= self._grants.get((actor_s, "*"), set())

        if "*" in granted_resources:
            allowed = True
            reason = "Açık joker yetkisi mevcut."
            rule_id = "EXPLICIT_GRANT_ALL"
        else:
            is_path = (os.sep in res_s or "/" in res_s or (len(res_s) > 2 and res_s[1] == ":"))
            norm_res = os.path.realpath(os.path.abspath(res_s)).lower() if is_path else res_s
            for g in granted_resources:
                g_is_path = (os.sep in g or "/" in g or (len(g) > 2 and g[1] == ":"))
                g_norm = os.path.realpath(os.path.abspath(g)).lower() if g_is_path else g
                if norm_res == g_norm:
                    allowed = True
                elif is_path and g_is_path and g_norm:
                    try:
                        allowed = (os.path.commonpath([g_norm, norm_res]) == g_norm)
                    except ValueError:
                        allowed = False
                if allowed:
                    reason = "Açık kaynak yetkisi doğrulandı."
                    rule_id = "EXPLICIT_GRANT_RESOURCE"
                    break

        if not allowed and not self.policy.default_deny:
            allowed = True
            reason = "Default-deny devre dışı olduğu için izin verildi."
            rule_id = "PERMISSIVE_MODE"

        dec = PolicyDecision(allowed, actor_s, action_s, res_s, reason, rule_id)
        self.audit.record("AUTHZ", actor_s, action_s, res_s, allowed, reason, {"rule_id": rule_id})
        if not allowed and raise_on_deny:
            raise SecurityPolicyError(f"[{actor_s}] '{action_s}' işlemi '{res_s}' için reddedildi: {reason}")
        return dec

    def get_status_summary(self) -> Dict[str, Any]:
        recent = self.audit.get_recent(limit=200)
        denied = sum(1 for e in recent if e.get("decision") == "DENY")
        return {
            "ssa_version": SSA_VERSION,
            "default_deny": self.policy.default_deny,
            "fail_closed": self.policy.fail_closed,
            "strict_tls": self.policy.strict_tls,
            "enforce_no_crypto_downgrade": self.policy.enforce_no_crypto_downgrade,
            "recent_events_count": len(recent),
            "recent_denials_count": denied,
            "audit_log_path": self.audit.log_path,
        }


_global_core: Optional[SuraSecurityCore] = None


def get_security_core() -> SuraSecurityCore:
    global _global_core
    if _global_core is None:
        _global_core = SuraSecurityCore()
    return _global_core
