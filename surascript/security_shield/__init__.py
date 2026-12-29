# -*- coding: utf-8 -*-
"""
Sura Shield Architecture (SSA v1.0) — Enterprise Security Framework for Sura Script
=================================================================================

Modular subsystems:
  - core.py            : Sura Security Core (SSC) — Default-deny policy, auth & audit log
  - vault.py           : Sura Vault (SV) — AES-256-GCM, Argon2id, HKDF-SHA-256, Ed25519
  - hardware_bridge.py : Sura Hardware Security Bridge (SHSB) — Win/macOS/Android/Linux
  - file_guard.py      : Sura File Guard — Native 10-format verification & AEAD protection
  - trust_manager.py   : Sura Trust Manager (STM) — Ed25519 publishers & revocation
  - runtime_guard.py   : Sura Runtime Guard (SRG) — Integrity, manifests & OS sandbox
  - ai_gate.py         : Sura AI Gate (SAIG) — Least-privilege, redaction & AI isolation
  - security_lab.py    : Sura Security Lab (SSL) — Automated crypto/boundary verification
"""

from surascript.security_shield.core import (
    SSA_VERSION,
    SecurityPolicyError,
    SecurityTamperError,
    PolicyDecision,
    SecurityPolicyConfig,
    SecurityAuditLogger,
    SuraSecurityCore,
    get_security_core,
)

__all__ = [
    "SSA_VERSION",
    "SecurityPolicyError",
    "SecurityTamperError",
    "PolicyDecision",
    "SecurityPolicyConfig",
    "SecurityAuditLogger",
    "SuraSecurityCore",
    "get_security_core",
]
