# -*- coding: utf-8 -*-
"""
SuraScript — AI Code Intelligence, Context Prediction & Smart Debugger Core.
Lead Architect & Creator: Supra | © 2026 Sura Project

100% Local, Deterministic & Grounded in Official SuraScript Commands (`commands_hub`).
Zero external LLM latency, zero fabricated commands:
  1. SuraCommandKnowledgeBase: Dynamically indexes all commands, signatures,
     parameter types, docstrings, domain systems, tiers, and relationships.
  2. SuraIntelligenceEngine:
     - Semantic & structural analyzer (14 bug/perf/compatibility categories)
     - Whole-script Purpose & Mechanics understanding (honest confidence scoring)
     - Context-aware Code Completion & Parameter Prediction
     - 3-Mode Repair Engine (Analyze-Only / Proposed Fix Diff / Confirmed Auto-Repair + Backup)
     - Debounced incremental file/content hash caching for large projects
"""

import os
import re
import time
import shutil
import hashlib
import inspect
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Set

from surascript.engine.commands import commands_hub
from surascript.engine.bug_engine import (
    bug_engine, _separate_inline_comment, _count_singles_outside_doubles,
    COMMAND_SHORTHANDS, COLOR_MAP, TURKISH_NUMBER_WORDS, LEGACY_COMMAND_MAP
)
from surascript.engine.runner import (
    CATEGORY_HIERARCHY_TIERS, TIER_NAMES, OUTPUT_VAR_COMMANDS, extract_category
)


# ==============================================================================
# 1. DATA STRUCTURES
# ==============================================================================

SEVERITY_LEVELS = ("Kritik", "Yüksek", "Orta", "Düşük", "Bilgilendirme")

FLOW_KEYWORDS = {
    "LABEL", "GOTO", "CALL", "RETURN", "SLEEP", "EXIT", "VAR", "IF", "ELSE", "ENDIF"
}

DOMAIN_SYSTEM_MAP: Dict[str, str] = {
    "data": "Data / ShadowMemory",
    "gameplaydata": "GameplayData",
    "gameplay": "GameplayEngine",
    "quest": "GameplayEngine (Quests)",
    "needs": "MiniWar / Needs",
    "alchemy": "AlchemyEngine",
    "assetdata": "AssetData",
    "assets": "AssetEngine",
    "sprite": "2D Sprite",
    "sprite2d": "2D Sprite",
    "imagedata": "ImageData",
    "image": "Image / Render2D",
    "draw": "Draw2D",
    "draw2d": "Draw2D",
    "light2d": "Lighting2D",
    "engine2d": "Engine2D Pro",
    "surascriptengine": "Engine2D",
    "camera2d": "Camera2D",
    "tilemap": "Tilemap2D",
    "tilemap2d": "Tilemap2D",
    "particle": "Particle2D",
    "particle2d": "Particle2D",
    "particles2d": "Particle2D",
    "physics": "PhysicsEngine",
    "physicsdata": "PhysicsData",
    "suragl": "SuraGL 3D",
    "suragldata": "SuraGLData / 3D.Data",
    "3d": "3D Engine",
    "model": "3D Model",
    "chunk": "Voxel World / Chunk",
    "worlddata": "WorldData",
    "weather": "WeatherSystem",
    "procgen": "ProceduralGen",
    "enemy": "EnemyData / EnemyAI",
    "enemydata": "EnemyData",
    "boss": "BossAI",
    "npc": "NPC3D System",
    "behavior": "BehaviorTree AI",
    "ai": "AI Engine",
    "unit": "Unit / Squad AI",
    "ui": "UI System",
    "dialogue": "Dialogue System",
    "music": "Audio / Music",
    "musicdata": "MusicData",
    "audio": "AudioEngine",
    "input": "InputSystem",
    "inputdata": "InputData",
    "mobile": "MobileControls",
    "weapon": "Weapon / FPS",
    "fps": "FPS Controller",
    "time": "TimeEngine",
    "timescale": "TimeEngine",
    "network": "NetworkSystem",
    "networkdata": "NetworkData",
    "web": "WebAPI",
    "bugengine": "BugEngine",
    "var": "Variables",
    "flag": "StoryFlags",
    "array": "Arrays",
    "math": "Math",
    "json": "JSON",
    "file": "FileIO",
    "system": "System",
    "app": "App / Window",
    "appdata": "AppData",
    "label": "FlowControl",
    "goto": "FlowControl",
    "if": "FlowControl",
}

# Prerequisite relationships: cmd_prefix -> (required_prefixes_any, human_description)
COMMAND_PREREQUISITES: List[Tuple[str, Tuple[str, ...], str]] = [
    (".suragl.add.light", (".suragl.init",), "3D ışık eklenmeden önce `.suragl.init` ile 3D sahne başlatılmalıdır."),
    (".suragl.set.camera", (".suragl.init",), "3D kamera ayarlanmadan önce `.suragl.init` ile 3D sahne başlatılmalıdır."),
    (".suragl.run.loop", (".suragl.init",), "3D döngüsü başlatılmadan önce `.suragl.init` çağrılmalıdır."),
    (".suragl.material.", (".suragl.init",), "3D PBR materyal uygulanmadan önce `.suragl.init` ile sahne başlatılmalıdır."),
    (".npc.move.to", (".npc.create",), "NPC hareket ettirilmeden önce `.npc.create` ile oluşturulmalıdır."),
    (".npc.behavior.assign", (".npc.create",), "NPC davranışı atanmadan önce `.npc.create` ile oluşturulmalıdır."),
    (".npc.patrol.", (".npc.create",), "NPC devriye noktası eklenmeden önce `.npc.create` ile oluşturulmalıdır."),
    (".behavior.tree.tick", (".behavior.tree.bind",), "Davranış ağacı çalıştırılmadan (`.behavior.tree.tick`) önce `.behavior.tree.bind` ile bağlanmalıdır."),
    (".tilemap.draw", (".tilemap.create", ".tilemap.from_ascii", ".tilemap2d.create", ".tilemap2d.from_ascii"),
     "Tilemap çizilmeden önce `.tilemap.create` veya `.tilemap.from_ascii` ile oluşturulmalıdır."),
    (".tilemap.set_tile", (".tilemap.create", ".tilemap.from_ascii", ".tilemap2d.create", ".tilemap2d.from_ascii"),
     "Tile yerleştirilmeden önce `.tilemap.create` ile harita oluşturulmalıdır."),
    (".engine2d.physics.impulse", (".engine2d.physics.body.add", ".engine2d.physics.circle.add"),
     "Fiziksel itki uygulanmadan önce gövde `.engine2d.physics.body.add` ile eklenmelidir."),
]

# Contextual next-line recommendations after a given command prefix
NEXT_COMMAND_SUGGESTIONS: Dict[str, List[Tuple[str, str]]] = {
    ".suragl.init": [
        (".suragl.set.camera/0.0/2.0/6.0/-5.0/-90.0", "3D sahne kamerasını konumlandır"),
        (".suragl.set.skybox/day", "Gökyüzü atmosferi (day/sunset/night/cyberpunk) ayarla"),
        (".suragl.add.light/sun/10.0/25.0/10.0/1.0/0.95/0.85/4.0/60.0", "Sahneye dinamik PBR ışık ekle"),
        (".suragl.run.loop", "3D render döngüsünü başlat"),
    ],
    ".npc.create": [
        (".behavior.tree.bind/{id}/GuardBT", "NPC'ye davranış ağacı bağla"),
        (".npc.perception.set/{id}/25.0/90.0/15.0", "NPC görüş ve duyma algısını ayarla"),
        (".npc.patrol.add_waypoint/{id}/10/0/10", "NPC devriye noktası ekle"),
        (".npc.move.to/{id}/10/0/10", "NPC'yi hedef koordinata yürüt"),
    ],
    ".assets.register.sprite": [
        (".image.add.assets/{id}/100/100/0", "Kayıtlı sprite'ı sahneye yerleştir"),
        (".physics.hitbox.box/{id}/32/32", "Sprite için 2D çarpışma kutusu tanımla"),
        (".behavior.tree.bind/{id}/PatrolAI", "Sprite karakterine davranış ağacı bağla"),
    ],
    ".sprite.create": [
        (".engine2d.physics.body.add/{id}_body/dynamic/100/100/32/32/1.0", "Sprite'a fiziksel gövde ekle"),
        (".engine2d.scene.entity.add/{id}/100/100/{id}/{id}_body", "Sprite'ı Scene2D sahnesine ekle"),
        (".sprite.draw/{id}/100/100/1.0/0/1.0", "Sprite'ı ekrana çiz"),
    ],
    ".engine2d.init": [
        (".engine2d.clear/#10141e", "2D tuvali temizle"),
        (".camera2d.pos/640/360", "2D kamerayı konumlandır"),
        (".engine2d.render", "Kareyi donanım tamponuna çiz"),
    ],
    ".engine2d.physics.body.add": [
        (".engine2d.physics.gravity/0/980", "2D yerçekimi vektörünü ayarla"),
        (".engine2d.physics.impulse/{id}/0/-300", "Gövdeye zıplama / hareket itkisi uygula"),
    ],
    ".enemy.spawn": [
        (".gameplay.log/\"Düşman sahneye çıktı!\"", "Olay günlüğüne mesaj yaz"),
        (".ai.enemy.set_behavior/{id}/\"Oyuncuyu takip et ve saldır.\"", "Düşman AI davranışı tanımla"),
    ],
    ".behavior.tree.bind": [
        (".behavior.tree.set_blackboard/{id}/alert_level/0", "Karakter Blackboard başlangıç değeri ata"),
        (".behavior.tree.tick/{id}/0.016", "Davranış ağacını bir kare yürüt"),
    ],
    ".data.memory.secure": [
        (".gameplay.set.hp/100", "Başlangıç can değerini ayarla"),
        (".gameplay.add.coin/50", "Başlangıç altın/puan değerini ayarla"),
    ],
    ".tilemap.from_ascii": [
        (".tilemap.draw/{id}", "Oluşturulan tilemap haritasını çiz"),
    ],
}


@dataclass
class ParamSpec:
    name: str
    required: bool
    default: Any = None
    inferred_type: str = "str"  # int, float, bool, color, path, id, var, str
    has_varargs: bool = False


@dataclass
class CommandSpec:
    name: str
    description: str
    domain: str
    system: str
    tier: Optional[int]
    params: List[ParamSpec] = field(default_factory=list)
    accepts_varargs: bool = False
    is_legacy: bool = False
    canonical_target: Optional[str] = None
    output_var_index: int = -1

    @property
    def min_args(self) -> int:
        if self.accepts_varargs and not self.params:
            return 0
        return sum(1 for p in self.params if p.required and not p.has_varargs)

    @property
    def signature_text(self) -> str:
        if not self.params:
            return self.name
        parts = []
        for p in self.params:
            if p.has_varargs:
                parts.append(f"[{p.name}...]")
            elif p.required:
                parts.append(f"<{p.name}>")
            else:
                parts.append(f"[{p.name}={p.default}]")
        return f"{self.name}/" + "/".join(parts)


@dataclass
class DiagnosticIssue:
    rule_id: str
    title: str
    line: int
    severity: str  # Kritik, Yüksek, Orta, Düşük, Bilgilendirme
    category: str
    reason: str
    impact: str
    solution: str
    original_line: str = ""
    fixed_line: str = ""
    auto_fixable: bool = False
    confidence: float = 1.0
    is_unknown_command: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "line": self.line,
            "severity": self.severity,
            "category": self.category,
            "reason": self.reason,
            "impact": self.impact,
            "solution": self.solution,
            "original_line": self.original_line,
            "fixed_line": self.fixed_line,
            "auto_fixable": self.auto_fixable,
            "confidence": self.confidence,
            "is_unknown_command": self.is_unknown_command,
        }


@dataclass
class ScriptIntentReport:
    primary_purpose: str
    is_certain: bool
    confidence: float
    systems_used: List[str]
    detected_mechanics: List[str]
    missing_components: List[str]
    potential_issues: List[str]
    entity_summary: Dict[str, List[str]]
    stats: Dict[str, int]


@dataclass
class PredictionItem:
    kind: str  # "command", "param", "next_line", "variable", "asset", "label"
    label: str
    insert_text: str
    detail: str
    score: float = 1.0


@dataclass
class AnalysisResult:
    diagnostics: List[DiagnosticIssue]
    intent: ScriptIntentReport
    performance_notes: List[DiagnosticIssue]
    unknown_commands: List[DiagnosticIssue]
    proposed_code: str
    diff_lines: List[Tuple[int, str, str]]  # (line_num, original, proposed)
    analysis_ms: float
    from_cache: bool = False

    @property
    def severity_counts(self) -> Dict[str, int]:
        counts = {s: 0 for s in SEVERITY_LEVELS}
        for d in self.diagnostics:
            counts[d.severity] = counts.get(d.severity, 0) + 1
        return counts


# ==============================================================================
# 2. SURASCRIPT COMMAND KNOWLEDGE BASE (DYNAMIC INTROSPECTION)
# ==============================================================================

class SuraCommandKnowledgeBase:
    """
    Reads and indexes SuraScript's real command library (`commands_hub`) and
    language rules (`CATEGORY_HIERARCHY_TIERS`, `OUTPUT_VAR_COMMANDS`).
    """

    def __init__(self):
        self.commands: Dict[str, CommandSpec] = {}
        self.legacy_commands: Dict[str, CommandSpec] = {}
        self.domains: Dict[str, List[str]] = {}
        self._indexed_count: int = -1
        self.refresh_index()

    def ensure_fresh(self) -> None:
        if len(commands_hub.registry) != self._indexed_count:
            self.refresh_index()

    @staticmethod
    def _infer_param_type(name: str, default: Any, doc: str) -> str:
        nl = name.lower()
        if isinstance(default, bool) or nl.startswith("is_") or nl.startswith("enable") or nl in (
            "loop", "fill", "solid", "visible", "immediate", "flip_x", "flip_y", "ccd", "cast_shadows", "flicker", "shadow"
        ):
            return "bool"
        if isinstance(default, int) and not isinstance(default, bool):
            if any(k in nl for k in ("width", "height", "cols", "rows", "count", "qty", "hp", "max_hp", "gold", "coin", "fps", "size", "opacity", "z_order", "tile_id")):
                return "int"
        if isinstance(default, float) or nl in (
            "x", "y", "z", "gx", "gy", "gz", "vx", "vy", "ix", "iy", "fx", "fy",
            "radius", "mass", "scale", "rot", "rotation", "alpha", "intensity",
            "duration", "dt", "lerp", "zoom", "threshold", "decay", "stiffness",
            "damping", "restitution", "timescale", "speed", "max_dist", "force"
        ):
            return "float"
        if "color" in nl or "tint" in nl:
            return "color"
        if "path" in nl or "file" in nl:
            return "path"
        if "label" in nl or "target_label" in nl:
            return "label"
        if "var" in nl:
            return "var"
        if nl.endswith("_id") or nl in ("id", "name", "sprite_id", "tilemap_id", "npc_id", "character_id", "entity_id", "trail_id"):
            return "id"
        return "str"

    @staticmethod
    def _resolve_domain_and_system(cmd_name: str) -> Tuple[str, str, Optional[int]]:
        parts = cmd_name.lstrip(".").split(".")
        domain = parts[0].lower() if parts else "system"
        if domain == "surascript" and len(parts) > 1:
            sub = parts[1].lower()
            if sub in DOMAIN_SYSTEM_MAP or sub in CATEGORY_HIERARCHY_TIERS:
                domain = sub
        system = DOMAIN_SYSTEM_MAP.get(domain, domain.title())
        tier = CATEGORY_HIERARCHY_TIERS.get(domain)
        return domain, system, tier

    def refresh_index(self) -> None:
        self.commands.clear()
        self.legacy_commands.clear()
        self.domains.clear()

        for key, handler in list(commands_hub.registry.items()):
            is_legacy = not key.startswith(".")
            doc = commands_hub.descriptions.get(key, "")
            params: List[ParamSpec] = []
            accepts_varargs = False

            if callable(handler):
                try:
                    sig = inspect.signature(handler)
                    sig_params = list(sig.parameters.values())[1:]  # skip ctx
                    for p in sig_params:
                        if p.kind == inspect.Parameter.VAR_POSITIONAL:
                            accepts_varargs = True
                            params.append(ParamSpec(name=p.name, required=False, has_varargs=True, inferred_type="str"))
                        elif p.kind == inspect.Parameter.VAR_KEYWORD:
                            continue
                        else:
                            req = p.default is inspect.Parameter.empty
                            default_val = None if req else p.default
                            ptype = self._infer_param_type(p.name, default_val, doc)
                            params.append(ParamSpec(name=p.name, required=req, default=default_val, inferred_type=ptype))
                except Exception:
                    pass

            if is_legacy:
                canonical = commands_hub.legacy_aliases.get(key)
                domain, system, tier = self._resolve_domain_and_system(canonical or f".{key.split(':')[0].lower()}")
                spec = CommandSpec(
                    name=key, description=doc, domain=domain, system=system, tier=tier,
                    params=params, accepts_varargs=accepts_varargs,
                    is_legacy=True, canonical_target=canonical
                )
                self.legacy_commands[key] = spec
            else:
                domain, system, tier = self._resolve_domain_and_system(key)
                out_idx = OUTPUT_VAR_COMMANDS.get(key, -1)
                spec = CommandSpec(
                    name=key, description=doc, domain=domain, system=system, tier=tier,
                    params=params, accepts_varargs=accepts_varargs,
                    is_legacy=False, output_var_index=out_idx
                )
                self.commands[key] = spec
                self.domains.setdefault(domain, []).append(key)

        # Also index built-in control flow & runner-handled dot directives
        builtin_runner_cmds = {
            ".label": ("Akış Kontrolü: Atlama etiketi tanımlar", "label", "FlowControl", None, [ParamSpec("name", True, inferred_type="label")]),
            ".goto": ("Akış Kontrolü: Belirtilen etikete atlar", "goto", "FlowControl", None, [ParamSpec("label", True, inferred_type="label")]),
            ".var.set": ("Değişken değer atar", "var", "Variables", None, [ParamSpec("var_name", True, inferred_type="var"), ParamSpec("value", True)]),
            ".var.add": ("Sayısal değişkene ekleme yapar", "var", "Variables", None, [ParamSpec("var_name", True, inferred_type="var"), ParamSpec("delta", True, inferred_type="float")]),
            ".sleep": ("Belirtilen milisaniye kadar bekler", "sleep", "TimeEngine", 10, [ParamSpec("ms", False, 100, inferred_type="int")]),
        }
        for cname, (cdoc, dom, sys_name, tier, p_list) in builtin_runner_cmds.items():
            if cname not in self.commands:
                self.commands[cname] = CommandSpec(
                    name=cname, description=cdoc, domain=dom, system=sys_name,
                    tier=tier, params=p_list, output_var_index=OUTPUT_VAR_COMMANDS.get(cname, -1)
                )
                self.domains.setdefault(dom, []).append(cname)

        for dom in self.domains:
            self.domains[dom].sort()

        self._indexed_count = len(commands_hub.registry)

    def lookup(self, raw_cmd: str) -> Optional[CommandSpec]:
        self.ensure_fresh()
        stripped = raw_cmd.strip()
        if not stripped:
            return None
        if stripped.startswith("."):
            norm = commands_hub._normalize_name(stripped)
            if norm in self.commands:
                return self.commands[norm]
            dot_alt = norm.replace("_", ".")
            if dot_alt in self.commands:
                return self.commands[dot_alt]
            for k, spec in self.commands.items():
                if "_" in k and k.replace("_", ".") == norm:
                    return spec
            # Dynamic pattern handled by commands_hub.execute: .gameplay.add.<currency>
            if norm.startswith(".gameplay.add.") and len(norm.split(".")) >= 4:
                return CommandSpec(
                    name=norm, description="Dinamik oyun içi para/birim ekleme",
                    domain="gameplay", system="GameplayEngine", tier=2,
                    params=[ParamSpec("amount", False, 1, inferred_type="int")]
                )
            return None
        upper = stripped.upper()
        return self.legacy_commands.get(upper)

    # ------------------------------------------------------------------
    # NATURAL LANGUAGE KEYWORD MAP (Turkish → English → Command Domains)
    # ------------------------------------------------------------------
    NATURAL_KEYWORD_MAP: Dict[str, List[str]] = {
        # Renk / Görsel
        "kırmızı":      ["clear", "draw.rect", "image", "color", "background"],
        "mavi":         ["clear", "draw.rect", "image", "color", "background"],
        "yeşil":        ["clear", "draw.rect", "image", "color", "background"],
        "beyaz":        ["clear", "draw.rect", "image", "color"],
        "siyah":        ["clear", "draw.rect", "image", "color"],
        "renkli":       ["color", "draw", "image", "sprite"],
        "renk":         ["color", "draw", "background", "image", "sprite", "clear"],
        "arkaplan":     ["clear", "background", "skybox", "draw.rect", "canvas", "fill"],
        "arka plan":    ["clear", "background", "skybox", "draw.rect"],
        "ekran":        ["screen", "window", "init", "clear", "render", "surascriptengine"],
        "pencere":      ["window", "screen", "init", "app"],
        "çiz":          ["draw", "image", "sprite", "render"],
        "çizgi":        ["draw.line", "draw", "image"],
        "dikdörtgen":   ["draw.rect", "draw", "image"],
        "daire":        ["draw.circle", "draw", "image"],
        "şekil":        ["draw", "image", "shape"],
        "görsel":       ["sprite", "image", "draw", "assets"],
        "resim":        ["sprite", "image", "assets", "draw"],
        "sprite":       ["sprite", "sprite2d", "assets", "image"],
        "animasyon":    ["sprite", "animation", "anim", "draw"],
        "görüntü":      ["image", "sprite", "draw", "render"],
        "gölge":        ["light2d", "shadow", "suragl"],
        "ışık":         ["light2d", "suragl", "light", "particle"],
        "parıltı":      ["particle", "light2d", "postprocess", "draw"],
        "efekt":        ["particle", "postprocess", "music", "sfx"],
        "parçacık":     ["particle", "particle2d", "particles2d"],
        # Ses / Müzik
        "ses":          ["music", "audio", "sfx", "bgm", "sound"],
        "müzik":        ["music", "bgm", "audio", "musicdata"],
        "bgm":          ["music", "bgm", "musicdata"],
        "sfx":          ["music", "sfx", "audio"],
        "çal":          ["music", "play", "sfx", "bgm", "audio"],
        "ses efekti":   ["sfx", "music", "audio"],
        "durdur":       ["music", "stop", "pause"],
        "sessiz":       ["music", "stop", "mute", "audio"],
        # Fizik / Hareket
        "hareket":      ["physics", "input", "player", "move", "engine2d"],
        "koş":          ["input", "player", "physics", "move"],
        "yürü":         ["input", "player", "physics", "move"],
        "zıpla":        ["physics", "impulse", "jump", "input"],
        "uç":           ["physics", "impulse", "move", "input"],
        "çarpışma":     ["physics", "hitbox", "collider", "engine2d"],
        "fizik":        ["physics", "engine2d", "physicsdata", "body"],
        "yerçekimi":    ["physics", "gravity", "engine2d"],
        "itki":         ["physics", "impulse", "force"],
        "hız":          ["physics", "speed", "velocity", "input"],
        "yavaş":        ["timescale", "time", "slow", "physics"],
        "hızlan":       ["timescale", "time", "speed", "physics"],
        "dön":          ["rotation", "physics", "draw", "sprite"],
        "döndür":       ["rotation", "physics", "draw", "sprite"],
        "ölçek":        ["scale", "sprite", "draw", "image"],
        "büyüt":        ["scale", "zoom", "sprite", "draw", "camera2d"],
        "küçült":       ["scale", "zoom", "sprite", "draw", "camera2d"],
        # Oyuncu / Can / Puan
        "oyuncu":       ["gameplay", "player", "input", "hp", "move"],
        "can":          ["gameplay", "hp", "health", "heal", "damage"],
        "sağlık":       ["gameplay", "hp", "health", "heal"],
        "hasar":        ["gameplay", "damage", "hp", "enemy", "weapon"],
        "iyileştir":    ["gameplay", "heal", "hp"],
        "öl":           ["gameplay", "hp", "death", "enemy"],
        "puan":         ["gameplay", "score", "xp", "coin", "gold"],
        "altın":        ["gameplay", "gold", "coin", "currency"],
        "para":         ["gameplay", "coin", "gold", "currency"],
        "xp":           ["gameplay", "xp", "experience"],
        "deneyim":      ["gameplay", "xp", "experience"],
        "coin":         ["gameplay", "coin", "gold"],
        "envanter":     ["gameplay", "inventory", "item"],
        "eşya":         ["gameplay", "item", "inventory"],
        "silah":        ["weapon", "fps", "gameplay"],
        "mermi":        ["weapon", "bullet", "fps"],
        # Düşman / NPC / Yapay Zeka
        "düşman":       ["enemy", "npc", "spawn", "ai", "behavior", "enemydata"],
        "npc":          ["npc", "behavior", "ai", "enemy"],
        "karakter":     ["npc", "sprite", "player", "character", "gameplay"],
        "yapay zeka":   ["ai", "behavior", "enemy", "npc"],
        "ai":           ["ai", "behavior", "enemy", "npc"],
        "davranış":     ["behavior", "ai", "npc", "enemy"],
        "patron":       ["boss", "enemy", "ai", "behavior"],
        "boss":         ["boss", "enemy", "ai"],
        "yaratık":      ["enemy", "npc", "ai", "behavior"],
        "algı":         ["npc", "perception", "ai", "enemy"],
        "devriye":      ["npc", "patrol", "ai", "behavior"],
        "takip":        ["npc", "ai", "behavior", "enemy", "follow"],
        "saldır":       ["enemy", "ai", "weapon", "behavior", "gameplay"],
        # Kamera
        "kamera":       ["camera2d", "suragl", "camera", "follow"],
        "yaklaştır":    ["camera2d", "zoom", "suragl"],
        "uzaklaştır":   ["camera2d", "zoom", "suragl"],
        "kaydır":       ["camera2d", "move", "scroll"],
        "takip et":     ["camera2d", "follow", "npc"],
        "sarsıntı":     ["camera2d", "shake"],
        "titret":       ["camera2d", "shake"],
        # Metin / Yazı / Diyalog
        "yaz":          ["image", "text", "draw", "ui", "gameplay"],
        "metin":        ["image", "text", "draw", "ui", "typewriter"],
        "yazı":         ["image", "text", "draw", "ui"],
        "mesaj":        ["gameplay", "log", "ui", "text"],
        "diyalog":      ["ui", "dialogue", "typewriter", "gameplay"],
        "konuş":        ["ui", "dialogue", "typewriter", "gameplay"],
        "bildirim":     ["ui", "gameplay", "log", "notification"],
        "font":         ["image", "text", "ui", "draw"],
        # Harita / Dünya / Sahne
        "harita":       ["world", "tilemap", "tilemap2d", "worlddata", "map"],
        "harita yap":   ["world", "tilemap", "procgen", "chunk"],
        "şehir":        ["world", "gis", "city"],
        "kentsel":      ["world", "gis"],
        "gerçek harita": ["gis", "world", "osm", "city"],
        "osm":          ["world", "gis", "city"],
        "harita içe aktar": ["world", "gis", "city"],
        "araç":         ["super", "vehicle", "spawn", "physics"],
        "araba":        ["super", "vehicle", "spawn"],
        "performans":   ["super", "perf", "chunk", "fps"],
        "koordinat":    ["super", "world", "set_origin"],
        "dünya":        ["world", "tilemap", "worlddata", "procgen", "chunk", "engine2d"],
        "dünya yap":    ["world", "chunk", "tilemap", "procgen"],
        "arazi":        ["world", "chunk", "suragl"],
        "terrain":      ["world", "chunk", "suragl"],
        "tile":         ["tilemap", "tilemap2d", "assets"],
        "bölge":        ["world", "tilemap", "worlddata", "chunk", "procgen"],
        "sahne":        ["engine2d", "suragl", "scene", "init"],
        "mağara":       ["procgen", "worlddata", "tilemap", "engine2d"],
        "zindan":       ["procgen", "worlddata", "tilemap"],
        "oda":          ["tilemap", "worlddata", "procgen"],
        "kapı":         ["tilemap", "gameplay", "trigger"],
        # 3D
        "3d":           ["suragl", "model", "suragldata", "3d"],
        "üç boyutlu":   ["suragl", "model", "suragldata"],
        "model":        ["model", "suragl", "assets"],
        "gökyüzü":      ["suragl", "skybox", "weather"],
        "hava":         ["weather", "suragl"],
        "bulut":        ["weather", "particle", "suragl"],
        "yağmur":       ["weather", "particle", "suragl"],
        "kar":          ["weather", "particle", "suragl"],
        # Veri / Dosya
        "kaydet":       ["file", "data", "gameplaydata", "assetdata"],
        "yükle":        ["assets", "file", "data", "assetdata"],
        "veri":         ["data", "gameplaydata", "assetdata", "json", "file"],
        "json":         ["json", "data", "file"],
        "dosya":        ["file", "data", "assets"],
        # Ağ / Çevrimiçi
        "ağ":           ["network", "networkdata", "web"],
        "online":       ["network", "networkdata", "web"],
        "web":          ["web", "network", "networkdata"],
        "api":          ["web", "network", "json"],
        "sunucu":       ["network", "networkdata", "web"],
        # Giriş / Kontrol
        "klavye":       ["input", "inputdata", "mobile"],
        "dokunmatik":   ["mobile", "input", "inputdata"],
        "buton":        ["mobile", "input", "ui", "button"],
        "joystick":     ["mobile", "input", "inputdata"],
        "tıkla":        ["input", "mobile", "ui"],
        "kontrol":      ["input", "inputdata", "mobile", "gameplay"],
        "tuş":          ["input", "inputdata"],
        # Zaman / Sistem
        "zamanlayıcı":  ["time", "sleep", "timescale"],
        "gecikme":      ["sleep", "time", "timescale"],
        "fps":          ["surascriptengine", "engine2d", "time", "app"],
        "debug":        ["bugengine", "gameplay", "log"],
        "log":          ["gameplay", "bugengine", "log"],
        "hata":         ["bugengine", "gameplay", "log"],
        # Math / Değişken
        "değişken":     ["var", "data", "gameplaydata"],
        "sayı":         ["var", "math", "data"],
        "hesap":        ["math", "var"],
        "matematika":   ["math", "var"],
        "rastgele":     ["math", "random", "procgen"],
        "dizi":         ["array", "var", "data"],
        # Güç / Yetenek
        "büyü":         ["gameplay", "ability", "weapon", "ai"],
        "yetenek":      ["gameplay", "ability", "weapon"],
        "beceri":       ["gameplay", "ability", "weapon"],
    }

    def keyword_search(self, query: str, limit: int = 10) -> List["CommandSpec"]:
        """
        Natural-language / Turkish keyword → real CommandSpec list.
        Works even when the user types plain words like "arkaplan kırmızı",
        "ses efekti çal", "düşman hareket", etc.
        Returns up to `limit` matching CommandSpec objects from the real registry.
        """
        self.ensure_fresh()
        q = query.strip().lower()
        if not q:
            return []

        # Accumulate domain/keyword tokens from the keyword map
        matched_tokens: List[str] = []

        # 1. Exact phrase match first
        if q in self.NATURAL_KEYWORD_MAP:
            matched_tokens.extend(self.NATURAL_KEYWORD_MAP[q])

        # 2. Token-level match (split by space and check each word)
        words = re.split(r"[\s,;]+", q)
        for w in words:
            if w in self.NATURAL_KEYWORD_MAP:
                matched_tokens.extend(self.NATURAL_KEYWORD_MAP[w])

        # 3. Substring match against keys (e.g. "kırm" → "kırmızı")
        for key, tokens in self.NATURAL_KEYWORD_MAP.items():
            if key in q or q in key:
                matched_tokens.extend(tokens)

        # 4. Fallback: try the raw query as a command substring search
        if not matched_tokens:
            return self.search(q, limit=limit)

        # Score every command by how many matched tokens appear in its name/system/desc
        scored: Dict[str, float] = {}
        for token in matched_tokens:
            for name, spec in self.commands.items():
                hit = 0.0
                name_lower = name.lower()
                desc_lower = spec.description.lower()
                sys_lower = spec.system.lower()
                dom_lower = spec.domain.lower()
                if token in name_lower:
                    hit += 3.0
                if token in dom_lower:
                    hit += 2.0
                if token in sys_lower:
                    hit += 1.5
                if token in desc_lower:
                    hit += 1.0
                if hit > 0:
                    scored[name] = scored.get(name, 0.0) + hit

        if not scored:
            # Last resort: direct substring search with original query
            return self.search(q, limit=limit)

        ranked = sorted(scored.items(), key=lambda kv: (-kv[1], kv[0]))
        return [self.commands[n] for n, _ in ranked[:limit] if n in self.commands]

    def search(self, query: str = "", domain: str = "", limit: int = 40) -> List[CommandSpec]:
        self.ensure_fresh()
        q = query.strip().lower()
        dom = domain.strip().lower()
        results: List[Tuple[float, CommandSpec]] = []
        for name, spec in self.commands.items():
            if dom and spec.domain != dom:
                continue
            if not q:
                results.append((1.0, spec))
                continue
            if name == q:
                score = 100.0
            elif name.startswith(q):
                score = 50.0 - len(name) * 0.01
            elif q in name:
                score = 20.0 - len(name) * 0.01
            elif q in spec.description.lower() or q in spec.system.lower():
                score = 10.0
            else:
                continue
            results.append((score, spec))
        results.sort(key=lambda item: (-item[0], item[1].name))
        return [spec for _, spec in results[:limit]]


# ==============================================================================
# 3. SURA INTELLIGENCE ENGINE (ANALYZER, PREDICTOR & REPAIRER)
# ==============================================================================

class SuraIntelligenceEngine:
    """
    Central SuraScript Code Intelligence & Smart Debugger.
    Operates locally using indexed `commands_hub` knowledge and structural/semantic graphs.
    """

    def __init__(self, kb: Optional[SuraCommandKnowledgeBase] = None):
        self.kb = kb or SuraCommandKnowledgeBase()
        self._cache: Dict[str, AnalysisResult] = {}
        self._max_cache = 24

    # --------------------------------------------------------------------------
    # Helpers: Variable, Value Type & Parsing
    # --------------------------------------------------------------------------
    @staticmethod
    def _is_number(val: str) -> bool:
        s = val.strip()
        if s.startswith("$"):
            return True  # variable resolved at runtime
        try:
            float(s)
            return True
        except ValueError:
            return False

    @staticmethod
    def _is_bool_like(val: str) -> bool:
        s = val.strip().lower()
        return s.startswith("$") or s in ("true", "false", "1", "0", "yes", "no", "evet", "hayır")

    @staticmethod
    def _extract_var_refs(text: str) -> List[str]:
        if "$" not in text:
            return []
        refs: List[str] = []
        for m in re.finditer(r"\$\{([a-zA-Z0-9_]+)\}|\$\(([a-zA-Z0-9_]+)\)|\$([a-zA-Z0-9_]+)", text):
            name = m.group(1) or m.group(2) or m.group(3)
            if name:
                refs.append(name)
        return refs

    @staticmethod
    def _find_closest_known(raw_cmd: str) -> Optional[Tuple[str, float]]:
        info = bug_engine.find_closest_command_with_info(raw_cmd)
        if info:
            return info[0], float(info[2])
        return None

    # --------------------------------------------------------------------------
    # Core Analysis Entry Point (Cached & Incremental-Safe)
    # --------------------------------------------------------------------------
    def analyze(self, script_code: str, project_dir: Optional[str] = None, use_cache: bool = True) -> AnalysisResult:
        t0 = time.perf_counter()
        self.kb.ensure_fresh()

        cache_key = hashlib.sha1(f"{project_dir or ''}\n{script_code}".encode("utf-8", errors="ignore")).hexdigest()
        if use_cache and cache_key in self._cache:
            cached = self._cache[cache_key]
            return AnalysisResult(
                diagnostics=cached.diagnostics,
                intent=cached.intent,
                performance_notes=cached.performance_notes,
                unknown_commands=cached.unknown_commands,
                proposed_code=cached.proposed_code,
                diff_lines=cached.diff_lines,
                analysis_ms=cached.analysis_ms,
                from_cache=True
            )

        lines = script_code.splitlines()
        diagnostics: List[DiagnosticIssue] = []
        unknown_commands: List[DiagnosticIssue] = []
        performance_notes: List[DiagnosticIssue] = []

        # Tracked symbol tables for semantic verification
        defined_vars: Dict[str, Tuple[int, str]] = {}  # var -> (line, inferred_type)
        used_vars: Set[str] = set()
        defined_labels: Dict[str, int] = {}
        jump_refs: List[Tuple[int, str, str]] = []  # (line, label_name, context_cmd)

        registered_sprites: Dict[str, int] = {}
        registered_tilemaps: Dict[str, int] = {}
        registered_bodies: Dict[str, int] = {}
        created_npcs: Dict[str, int] = {}
        spawned_enemies: Dict[str, int] = {}
        behavior_bindings: Dict[str, List[Tuple[int, str]]] = {}  # char_id -> [(line, tree)]
        gameplay_max_hp: Optional[float] = None
        secured_vars: Set[str] = set()
        flags_set: Set[str] = set()
        flags_checked: List[Tuple[int, str]] = []

        seen_systems: Set[str] = set()
        seen_commands: List[Tuple[int, str]] = []
        detected_mechanics: List[str] = []
        loop_blocks: List[Tuple[str, int, int]] = []  # (label, start_line, end_line)
        prev_effective_line: Optional[Tuple[int, str]] = None

        has_2d_pipeline = False
        has_3d_pipeline = False
        has_suragl_init = False
        suragl_init_line = 0
        has_engine2d_init = False

        # Pass 1: Pre-index labels and loop spans
        for idx, raw_line in enumerate(lines, 1):
            code_part, _ = _separate_inline_comment(raw_line.strip())
            s = code_part.strip()
            if not s:
                continue
            up = s.upper()
            if up.startswith("LABEL "):
                lbl = s.split(None, 1)[1].strip()
                defined_labels[lbl] = idx
            elif s.lower().startswith(".label/") or s.lower().startswith(".label "):
                lbl = s.split("/", 1)[1].strip() if "/" in s else s.split(None, 1)[1].strip()
                defined_labels[lbl] = idx
            elif s.startswith(":") and len(s) > 1 and not s.startswith("::"):
                lbl = s[1:].strip()
                defined_labels[lbl] = idx
            elif up.startswith("GOTO ") or s.lower().startswith(".goto/") or s.lower().startswith(".goto "):
                tgt = s.split("/", 1)[1].strip() if "/" in s else s.split(None, 1)[1].strip()
                if tgt in defined_labels and defined_labels[tgt] < idx:
                    loop_blocks.append((tgt, defined_labels[tgt], idx))

        def _is_inside_loop(ln: int) -> Optional[str]:
            for lbl, start_l, end_l in loop_blocks:
                if start_l < ln < end_l:
                    return lbl
            return None

        # Pre-check each loop span for SLEEP / .time.sleep / FPS pacing
        for lbl, start_l, end_l in loop_blocks:
            body_slice = lines[start_l:end_l - 1]
            has_sleep = any(
                b.strip().upper().startswith("SLEEP")
                or b.strip().lower().startswith((".time.sleep", ".sleep", ".engine2d.render", ".surascriptengine.render"))
                for b in body_slice
            )
            if not has_sleep:
                iss = DiagnosticIssue(
                    rule_id="PERF_TIGHT_LOOP_NO_SLEEP",
                    title="Döngüde Bekleme (SLEEP) Eksik",
                    line=start_l,
                    severity="Yüksek",
                    category="Performans",
                    reason=f"'{lbl}' döngüsü ({start_l}-{end_l}. satırlar) içinde kare sınırlayıcı `SLEEP` veya `.time.sleep` bulunmuyor.",
                    impact="Döngü CPU'yu %100 tüketerek oyun penceresinin veya editörün donmasına yol açabilir.",
                    solution="Döngü sonuna `SLEEP 16` (yaklaşık 60 FPS) veya `.time.sleep/16` ekleyin.",
                    original_line=lines[end_l - 1].strip(),
                    fixed_line=f"SLEEP 16\n{lines[end_l - 1].strip()}",
                    auto_fixable=False,
                    confidence=0.95
                )
                diagnostics.append(iss)
                performance_notes.append(iss)

        # Tier tracking for SuraScript 10-tier hierarchy
        curr_tier = 0
        curr_cat: Optional[str] = None
        after_terminal_flow = False

        # Pass 2: Deep line-by-line inspection
        proposed_lines: List[str] = list(lines)

        for idx, raw_line in enumerate(lines, 1):
            stripped_full = raw_line.strip()
            if not stripped_full or stripped_full.startswith("//") or stripped_full.startswith("#"):
                continue

            code_part, comment_part = _separate_inline_comment(stripped_full)
            s = code_part.strip()
            if not s:
                continue

            # Reset dead-code & tier tracker on label declaration
            up = s.upper()
            is_label_decl = (
                up.startswith("LABEL ") or s.lower().startswith(".label/")
                or s.lower().startswith(".label ") or (s.startswith(":") and not s.startswith("::"))
            )
            if is_label_decl:
                curr_tier = 0
                curr_cat = None
                after_terminal_flow = False
                continue

            if after_terminal_flow:
                diagnostics.append(DiagnosticIssue(
                    rule_id="LOGIC_DEAD_CODE",
                    title="Erişilemeyen (Ölü) Kod Satırı",
                    line=idx,
                    severity="Düşük",
                    category="Mantık Hatası",
                    reason=f"Satır {idx}, önceki `EXIT` veya koşulsuz `GOTO` akışından hemen sonra geldiği için çalıştırılmayabilir.",
                    impact="Bir `LABEL` ile atlanmadığı sürece bu komut oyun akışında asla çalışmaz.",
                    solution="Kodu atlama komutundan önceye taşıyın veya başına bir `LABEL` etiketi ekleyin.",
                    original_line=s,
                    auto_fixable=False,
                    confidence=0.88
                ))

            # Duplicate consecutive command check
            if prev_effective_line is not None and prev_effective_line[1] == s and not s.startswith(("SLEEP", ".time.sleep")):
                diagnostics.append(DiagnosticIssue(
                    rule_id="REDUNDANT_DUPLICATE_LINE",
                    title="Tekrarlanan Gereksiz Kod Satırı",
                    line=idx,
                    severity="Düşük",
                    category="Tekrarlanan Kod",
                    reason=f"Satır {idx}, hemen üstündeki {prev_effective_line[0]}. satır ile birebir aynıdır: `{s}`.",
                    impact="Aynı işlemin gereksiz yere iki kez yürütülmesine neden olur.",
                    solution="Gereksiz tekrar satırını kaldırabilirsiniz.",
                    original_line=s,
                    fixed_line="",
                    auto_fixable=False,
                    confidence=0.95
                ))
            prev_effective_line = (idx, s)

            # Check quote closure
            if s.count('"') % 2 != 0:
                fixed = s + '"'
                diagnostics.append(DiagnosticIssue(
                    rule_id="SYNTAX_UNCLOSED_QUOTE",
                    title="Kapatılmamış Çift Tırnak",
                    line=idx,
                    severity="Kritik",
                    category="Komut Hatası",
                    reason=f"Satır {idx} içinde açılan çift tırnak (`\"`) kapatılmamış.",
                    impact="SuraScript ayrıştırıcısı sonraki parametreleri veya satırları hatalı okur.",
                    solution="Metin ifadesinin sonuna kapatıcı `\"` ekleyin.",
                    original_line=s,
                    fixed_line=fixed + (f" {comment_part}" if comment_part else ""),
                    auto_fixable=True,
                    confidence=1.0
                ))
                proposed_lines[idx - 1] = proposed_lines[idx - 1].replace(s, fixed, 1)

            if _count_singles_outside_doubles(s) % 2 != 0:
                fixed = s + "'"
                diagnostics.append(DiagnosticIssue(
                    rule_id="SYNTAX_UNCLOSED_SINGLE_QUOTE",
                    title="Kapatılmamış Tek Tırnak",
                    line=idx,
                    severity="Kritik",
                    category="Komut Hatası",
                    reason=f"Satır {idx} içinde açılan tek tırnak (`'`) kapatılmamış.",
                    impact="Parametre ayrıştırması bozulur.",
                    solution="Tek tırnak ifadesini `'` ile kapatın.",
                    original_line=s,
                    fixed_line=fixed,
                    auto_fixable=True,
                    confidence=1.0
                ))
                proposed_lines[idx - 1] = proposed_lines[idx - 1].replace(s, fixed, 1)

            # Variable assignment: $x = expr or VAR $x = expr
            var_match = re.match(r"^(?:VAR\s+)?\$([a-zA-Z0-9_]+)\s*=\s*(.+)$", s, re.IGNORECASE)
            if var_match:
                v_name, v_rhs = var_match.groups()
                v_rhs_clean = v_rhs.strip()
                # Check division by zero
                if re.search(r"/\s*0(?:\.0+)?(?:\s|$)", v_rhs_clean):
                    diagnostics.append(DiagnosticIssue(
                        rule_id="LOGIC_DIVISION_BY_ZERO",
                        title="Sıfıra Bölme Hatası",
                        line=idx,
                        severity="Kritik",
                        category="Mantık Hatası",
                        reason=f"`${v_name}` değişkeni hesaplanırken 0'a bölme ifadesi tespit edildi.",
                        impact="Matematiksel değerlendirme çalışma zamanında hata verecektir.",
                        solution="Bölen değerin sıfır olmadığından emin olun.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.98
                    ))
                # Check RHS referenced variables BEFORE adding LHS
                for ref in self._extract_var_refs(v_rhs_clean):
                    used_vars.add(ref)
                    if ref != v_name and ref not in defined_vars:
                        diagnostics.append(DiagnosticIssue(
                            rule_id="VAR_UNDEFINED_REFERENCE",
                            title=f"Tanımlanmamış Değişken: `${ref}`",
                            line=idx,
                            severity="Yüksek",
                            category="Değişken & Tür",
                            reason=f"`${ref}` değişkeni daha önce tanımlanmadan `${v_name}` atamasında kullanılmış.",
                            impact="Çalışma zamanında `${ref}` yerine ham metin kalır ve hesaplama başarısız olur.",
                            solution=f"Kullanımdan önce `${ref} = 0` şeklinde başlangıç değeri tanımlayın.",
                            original_line=s,
                            auto_fixable=False,
                            confidence=0.95
                        ))
                v_type = "number" if self._is_number(v_rhs_clean.strip('"').strip("'")) else "string"
                defined_vars[v_name] = (idx, v_type)
                continue

            # Flow statements (GOTO, SLEEP, EXIT, etc.)
            first_tok = s.split(None, 1)[0].upper()
            if first_tok in FLOW_KEYWORDS and not s.startswith("."):
                if first_tok == "GOTO":
                    tgt = s.split(None, 1)[1].strip() if len(s.split(None, 1)) > 1 else ""
                    jump_refs.append((idx, tgt, "GOTO"))
                    after_terminal_flow = True
                elif first_tok == "EXIT":
                    after_terminal_flow = True
                elif first_tok == "SLEEP":
                    arg = s.split(None, 1)[1].strip() if len(s.split(None, 1)) > 1 else ""
                    if arg and not self._is_number(arg):
                        diagnostics.append(DiagnosticIssue(
                            rule_id="TYPE_SLEEP_NON_NUMERIC",
                            title="SLEEP Parametre Türü Hatalı",
                            line=idx,
                            severity="Yüksek",
                            category="Değişken & Tür",
                            reason=f"`SLEEP` milisaniye cinsinden sayısal bir süre bekler, ancak `{arg}` verilmiş.",
                            impact="Çalışma zamanında `ValueError` hatası oluşur.",
                            solution="Örnek kullanım: `SLEEP 16` veya `SLEEP 1000`.",
                            original_line=s,
                            auto_fixable=False
                        ))
                continue

            # Detect missing leading dot (e.g. "gameplay.set.hp/100" -> ".gameplay.set.hp/100")
            if not s.startswith(".") and ":" not in s:
                head_candidate = s.split("/")[0].split()[0].lower()
                if "." in head_candidate and self.kb.lookup("." + head_candidate) is not None:
                    fixed = "." + s
                    diagnostics.append(DiagnosticIssue(
                        rule_id="SYNTAX_MISSING_LEADING_DOT",
                        title="Komut Başında Eksik Nokta (`.`)",
                        line=idx,
                        severity="Yüksek",
                        category="Komut Hatası",
                        reason=f"SuraScript komutları `.` ile başlamalıdır; `{head_candidate}` başında nokta olmadan yazılmış.",
                        impact="SuraScript yorumlayıcısı bu satırı komut olarak tanıyamaz ve yoksayar.",
                        solution=f"Komutun başına `.` ekleyin: `{fixed}`",
                        original_line=s,
                        fixed_line=fixed,
                        auto_fixable=True,
                        confidence=1.0
                    ))
                    proposed_lines[idx - 1] = proposed_lines[idx - 1].replace(s, fixed, 1)
                    s = fixed

            # Multi-slash error: ".gameplay.set.hp//100" (ignoring ://)
            if "//" in s and not s.startswith("//"):
                s_fixed = re.sub(r"(?<!:)/{2,}", "/", s)
                if s_fixed != s:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="SYNTAX_DOUBLE_SLASH",
                        title="Ardışık Çift Bölü İşareti (`//`)",
                        line=idx,
                        severity="Orta",
                        category="Komut Hatası",
                        reason="Parametre ayracı olarak birden fazla `/` kullanılmış.",
                        impact="Ayrıştırıcı araya boş parametreler ekler ve parametre sıralamasını kaydırır.",
                        solution=f"Fazla `/` işaretlerini teke düşürün: `{s_fixed}`",
                        original_line=s,
                        fixed_line=s_fixed,
                        auto_fixable=True,
                        confidence=1.0
                    ))
                    proposed_lines[idx - 1] = proposed_lines[idx - 1].replace(s, s_fixed, 1)
                    s = s_fixed

            # Parse SuraScript command line (dot-notation or legacy)
            cmd_name, args = commands_hub.parse_command_line(s)
            if not cmd_name:
                continue

            is_legacy = ":" in s.split()[0] and not s.startswith(".")
            raw_cmd_head = s.split("/")[0].split()[0].strip()
            spec = self.kb.lookup(raw_cmd_head if is_legacy else cmd_name)

            # Unknown Command Check (Strict Rule 1 & 10)
            if spec is None:
                # Check known shorthand or close match in real SuraScript registry
                closest = self._find_closest_known(cmd_name)
                if closest and closest[1] >= 0.72:
                    closest_cmd, score = closest
                    rest = s[len(raw_cmd_head):]
                    fixed = closest_cmd + rest
                    iss = DiagnosticIssue(
                        rule_id="CMD_TYPO_OR_SHORTHAND",
                        title=f"Geçersiz veya Hatalı Yazılmış Komut: `{raw_cmd_head}`",
                        line=idx,
                        severity="Yüksek",
                        category="Komut Hatası",
                        reason=f"`{raw_cmd_head}` resmi SuraScript komut kütüphanesinde bulunamadı. En yakın gerçek komut: `{closest_cmd}` (%{score*100:.0f}).",
                        impact="Komut çalıştırılırken `KeyError` (Bilinmeyen Komut) fırlatır veya çalışmaz.",
                        solution=f"Resmi SuraScript komutunu kullanın: `{closest_cmd}`",
                        original_line=s,
                        fixed_line=fixed,
                        auto_fixable=score >= 0.80,
                        confidence=score,
                        is_unknown_command=False
                    )
                    diagnostics.append(iss)
                    if iss.auto_fixable:
                        proposed_lines[idx - 1] = proposed_lines[idx - 1].replace(s, fixed, 1)
                    spec = self.kb.lookup(closest_cmd)
                    cmd_name = closest_cmd
                else:
                    # Truly unknown command — NEVER pretend to know what it does!
                    suggestion_txt = (
                        f"En yakın olası komut: `{closest[0]}` (%{closest[1]*100:.0f}). "
                        if closest else ""
                    ) + "Bu komut resmi SuraScript komut havuzunda kayıtlı değil; başka bir dile ait olabilir veya henüz tanımlanmamıştır."
                    iss = DiagnosticIssue(
                        rule_id="CMD_UNKNOWN",
                        title=f"Bilinmeyen Komut: `{raw_cmd_head}`",
                        line=idx,
                        severity="Kritik",
                        category="Bilinmeyen Komut",
                        reason=f"`{raw_cmd_head}` SuraScript'in resmi komut kütüphanesinde yer almıyor.",
                        impact="Motor bu komutu çalıştıramaz. Başka bir programlama dili sözdizimi yazılmış olabilir.",
                        solution=suggestion_txt + " Komut Referansları sekmesinden geçerli bir SuraScript komutu seçin.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.95,
                        is_unknown_command=True
                    )
                    diagnostics.append(iss)
                    unknown_commands.append(iss)
                    continue

            # Track domain & system
            seen_systems.add(spec.system)
            seen_commands.append((idx, spec.name))

            # Track 2D vs 3D system usage
            if spec.domain in ("suragl", "suragldata", "3d", "model", "chunk"):
                has_3d_pipeline = True
            if spec.domain in ("engine2d", "surascriptengine", "sprite", "sprite2d", "tilemap", "tilemap2d", "draw2d", "light2d"):
                has_2d_pipeline = True

            # Check Hierarchy Tier ordering
            cat = extract_category(s)
            if cat and cat in CATEGORY_HIERARCHY_TIERS:
                tier = CATEGORY_HIERARCHY_TIERS[cat]
                if tier < curr_tier:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="HIERARCHY_TIER_ORDER",
                        title="Komut Kademe Sıralaması Uyumsuz",
                        line=idx,
                        severity="Bilgilendirme",
                        category="2D/3D Uyumsuzluğu" if tier in (3, 4) else "Uyumsuz Kombinasyon",
                        reason=(
                            f"`{cat}` komutu (Kademe {tier}: {TIER_NAMES.get(tier, '')}), "
                            f"daha yüksek kademedeki `{curr_cat}` komutundan (Kademe {curr_tier}) sonra yazılmış."
                        ),
                        impact="Strict modda (`enforce_category_order=True`) `SuraCategoryOrderError` hatası verir; normal modda uyarı üretir.",
                        solution="Kademe 1 (`.data`/`.gameplaydata`) -> Kademe 2 (`.gameplay`) -> Kademe 3 (`.assets`) -> Kademe 4+ sırasını koruyun.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.9
                    ))
                curr_tier = tier
                curr_cat = cat

            # Check Variable References in Arguments (excluding output-var slots)
            for a_idx, a_val in enumerate(args):
                if a_idx == spec.output_var_index:
                    v_out = a_val.strip().lstrip("$")
                    if v_out:
                        defined_vars[v_out] = (idx, "any")
                    continue
                for ref in self._extract_var_refs(a_val):
                    used_vars.add(ref)
                    if ref not in defined_vars:
                        diagnostics.append(DiagnosticIssue(
                            rule_id="VAR_UNDEFINED_IN_CMD",
                            title=f"Tanımlanmamış Değişken: `${ref}`",
                            line=idx,
                            severity="Yüksek",
                            category="Değişken & Tür",
                            reason=f"`{spec.name}` komutunda kullanılan `${ref}` değişkeni betikte daha önce tanımlanmamış.",
                            impact="Değişken yerine `$` işaretli ham metin gönderilir ve sayısal/mantıksal işlemler bozulur.",
                            solution=f"Komuttan önce `${ref} = <değer>` satırı ekleyin.",
                            original_line=s,
                            auto_fixable=False,
                            confidence=0.95
                        ))

            # Check Missing Required Parameters (against real inspect.signature!)
            if len(args) < spec.min_args:
                missing_names = [p.name for p in spec.params[len(args):spec.min_args]]
                diagnostics.append(DiagnosticIssue(
                    rule_id="PARAM_MISSING_REQUIRED",
                    title=f"Eksik Parametre ({spec.name})",
                    line=idx,
                    severity="Kritik",
                    category="Parametre Hatası",
                    reason=(
                        f"`{spec.name}` komutu en az {spec.min_args} zorunlu parametre bekliyor, "
                        f"ancak {len(args)} adet verilmiş. Eksik: {', '.join(missing_names)}."
                    ),
                    impact="Çalışma zamanında `TypeError: missing required positional argument` hatası oluşur.",
                    solution=f"Beklenen imza: `{spec.signature_text}`",
                    original_line=s,
                    auto_fixable=False,
                    confidence=1.0
                ))

            # Check Parameter Types & Wrong Parameter Order
            for p_idx, p_spec in enumerate(spec.params):
                if p_spec.has_varargs or p_idx >= len(args):
                    break
                val = args[p_idx].strip()
                if not val or val.startswith("$"):
                    continue
                if p_spec.inferred_type in ("int", "float") and not self._is_number(val):
                    # Check if arguments look swapped (next arg IS numeric while current id/str slot expected numeric)
                    swapped_hint = ""
                    if p_idx + 1 < len(args) and self._is_number(args[p_idx + 1]):
                        swapped_hint = f" `{val}` ile `{args[p_idx + 1]}` parametrelerinin sırası karışmış olabilir!"
                    diagnostics.append(DiagnosticIssue(
                        rule_id="PARAM_TYPE_OR_ORDER_MISMATCH",
                        title=f"Hatalı Parametre Türü/Sıralaması (`{p_spec.name}`)",
                        line=idx,
                        severity="Yüksek",
                        category="Parametre Hatası",
                        reason=f"`{spec.name}` komutunun `{p_spec.name}` parametresi `{p_spec.inferred_type}` türünde sayısal değer bekliyor; gelen: `{val}`.{swapped_hint}",
                        impact="Komut çalıştırılırken `ValueError` fırlatır veya fizik/koordinat bozulur.",
                        solution=f"Beklenen imza: `{spec.signature_text}`.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.92
                    ))
                elif p_spec.inferred_type == "bool" and not self._is_bool_like(val):
                    diagnostics.append(DiagnosticIssue(
                        rule_id="PARAM_BOOL_EXPECTED",
                        title=f"Mantıksal (true/false) Parametre Bekleniyor (`{p_spec.name}`)",
                        line=idx,
                        severity="Orta",
                        category="Parametre Hatası",
                        reason=f"`{spec.name}` komutundaki `{p_spec.name}` parametresi `true` veya `false` bekler; gelen: `{val}`.",
                        impact="Varsayılan olarak `false` yorumlanabilir.",
                        solution=f"`{p_spec.name}` yerine `true` veya `false` yazın.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.9
                    ))

            # Track & Validate Domain-Specific References, Assets, NPCs, GameplayData, Loops
            cname = spec.name
            if cname in (".suragl.init",):
                has_suragl_init = True
                suragl_init_line = idx
            elif cname in (".engine2d.init", ".engine2d.window", ".surascriptengine.init.screen"):
                has_engine2d_init = True

            # Check Prerequisites
            for pref, reqs, desc in COMMAND_PREREQUISITES:
                if cname.startswith(pref):
                    prior_cmds = {c for _, c in seen_commands[:-1]}
                    if not any(any(pc.startswith(r) for r in reqs) for pc in prior_cmds):
                        diagnostics.append(DiagnosticIssue(
                            rule_id="COMPAT_MISSING_PREREQUISITE",
                            title=f"Ön Koşul Komut Eksik (`{cname}`)",
                            line=idx,
                            severity="Yüksek",
                            category="Uyumsuz Kombinasyon",
                            reason=desc,
                            impact="Hedef nesne/sahne henüz oluşturulmadığı için komut etkisiz kalır veya hata verir.",
                            solution=f"`{cname}` öncesinde ilgili başlatma komutunu (`{reqs[0]}`) çağırın.",
                            original_line=s,
                            auto_fixable=False,
                            confidence=0.9
                        ))
                    break

            # Asset Registration & Disk Check
            if cname in (".assets.register.sprite", ".sprite.load", ".sprite2d.load") and len(args) >= 2:
                spr_id = args[0]
                path_parts = list(args[1:])
                if len(path_parts) > 1 and path_parts[-1].lower() in ("white", "black", "red", "green", "blue", "yellow", "cyan", "magenta", "gray", "gold"):
                    path_parts = path_parts[:-1]
                spr_path = "/".join(path_parts)
                registered_sprites[spr_id] = idx
                if project_dir and any(spr_path.lower().endswith(e) for e in (".png", ".jpg", ".jpeg", ".bmp", ".tga")):
                    cand_p = os.path.join(project_dir, spr_path) if not os.path.isabs(spr_path) else spr_path
                    if not os.path.isfile(cand_p):
                        diagnostics.append(DiagnosticIssue(
                            rule_id="ASSET_FILE_NOT_FOUND",
                            title=f"Eksik Görsel Dosyası: `{spr_path}`",
                            line=idx,
                            severity="Yüksek",
                            category="Referans & Varlık",
                            reason=f"`{spr_id}` sprite'ı için belirtilen `{spr_path}` dosyası proje dizininde bulunamadı.",
                            impact="Görsel yüklenemez; oyun içinde eksik/boş doku olarak görünür.",
                            solution="Dosya yolunu kontrol edin veya Varlık Stüdyosu'ndan görseli projeye aktarın.",
                            original_line=s,
                            auto_fixable=False,
                            confidence=0.92
                        ))
            elif cname in (".sprite.create", ".sprite2d.create") and len(args) >= 1:
                registered_sprites[args[0]] = idx
            elif cname in (".image.add.assets", ".sprite.draw", ".sprite2d.draw", ".sprite.draw_world", ".sprite2d.draw_world") and len(args) >= 1:
                ref_id = args[0]
                if ref_id not in registered_sprites:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="ASSET_UNREGISTERED_SPRITE",
                        title=f"Kayıtsız Sprite Referansı: `{ref_id}`",
                        line=idx,
                        severity="Yüksek",
                        category="Referans & Varlık",
                        reason=f"`{cname}` komutunda kullanılan `{ref_id}` daha önce `.assets.register.sprite` veya `.sprite.create` ile kaydedilmemiş.",
                        impact="Ekrana çizilecek görsel bulunamaz.",
                        solution=f"Üst satırlara `.assets.register.sprite/{ref_id}/<dosya_yolu>` veya `.sprite.create/{ref_id}/32/32/white` ekleyin.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.93
                    ))

            # Tilemap tracking
            if cname in (".tilemap.create", ".tilemap.from_ascii", ".tilemap2d.create", ".tilemap2d.from_ascii") and len(args) >= 1:
                registered_tilemaps[args[0]] = idx
            elif cname in (".tilemap.draw", ".tilemap2d.draw", ".tilemap.set_tile") and len(args) >= 1:
                if args[0] not in registered_tilemaps:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="ASSET_UNREGISTERED_TILEMAP",
                        title=f"Tanımsız Tilemap Referansı: `{args[0]}`",
                        line=idx,
                        severity="Yüksek",
                        category="Referans & Varlık",
                        reason=f"`{args[0]}` tilemap haritası henüz oluşturulmamış.",
                        impact="Harita çizilemez.",
                        solution=f"Önce `.tilemap.from_ascii/{args[0]}/\"###\\n#.#\\n###\"/32` ile haritayı oluşturun.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.95
                    ))

            # Physics bodies & collision tracking
            if cname in (".physics.hitbox.box", ".physics.hitbox.circle", ".engine2d.physics.body.add", ".engine2d.physics.circle.add") and len(args) >= 1:
                registered_bodies[args[0]] = idx
            elif cname == ".physics.on.hit" and len(args) >= 3:
                jump_refs.append((idx, args[2], ".physics.on.hit"))
            elif cname == ".physics.push" and len(args) >= 1:
                if args[0] not in registered_bodies and args[0] not in registered_sprites:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="REF_UNREGISTERED_PHYSICS_OBJ",
                        title=f"Tanımsız Fizik Nesnesi: `{args[0]}`",
                        line=idx,
                        severity="Orta",
                        category="Referans & Varlık",
                        reason=f"`.physics.push` uygulanan `{args[0]}` için önceden hitbox/gövde tanımlanmamış.",
                        impact="Nesne fizik motorunda kayıtlı değilse kuvvet etki etmez.",
                        solution=f"Üst satırlarda `.physics.hitbox.box/{args[0]}/32/32` tanımlayın.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.88
                    ))

            # NPC, Enemy & Behavior Conflict Tracking
            if cname == ".npc.create" and len(args) >= 1:
                nid = args[0]
                if nid in created_npcs:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="NPC_DUPLICATE_ID",
                        title=f"Yinelenen NPC Kimliği: `{nid}`",
                        line=idx,
                        severity="Orta",
                        category="NPC & Davranış",
                        reason=f"`{nid}` kimliğine sahip 3D NPC {created_npcs[nid]}. satırda zaten oluşturulmuş.",
                        impact="Önceki NPC nesnesinin üzerine yazılır ve referanslar çakışır.",
                        solution="Her NPC için benzersiz bir ID kullanın.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.95
                    ))
                created_npcs[nid] = idx
            elif cname in (".npc.move.to", ".npc.behavior.assign", ".npc.patrol.add_waypoint") and len(args) >= 1:
                nid = args[0]
                if nid not in created_npcs:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="NPC_MISSING_CREATE",
                        title=f"Oluşturulmamış NPC Referansı: `{nid}`",
                        line=idx,
                        severity="Yüksek",
                        category="NPC & Davranış",
                        reason=f"`{nid}` NPC'si `.npc.create` ile oluşturulmadan `{cname}` çağrılmış.",
                        impact="NPC yöneticisi `{nid}` kimliğini bulamayacağı için komut etkisiz kalır.",
                        solution=f"Önce `.npc.create/{nid}/Karakter/Guard` komutunu ekleyin.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.95
                    ))
            elif cname == ".enemy.spawn" and len(args) >= 1:
                eid = args[3] if len(args) >= 4 else args[0]
                spawned_enemies[eid] = idx
            elif cname in (".behavior.tree.bind", ".npc.behavior.assign") and len(args) >= 2:
                cid, tname = args[0], args[1]
                prev_b = behavior_bindings.get(cid, [])
                if prev_b and prev_b[-1][1] != tname:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="NPC_BEHAVIOR_CONFLICT",
                        title=f"NPC Davranış Çakışması: `{cid}`",
                        line=idx,
                        severity="Yüksek",
                        category="NPC & Davranış",
                        reason=(
                            f"`{cid}` karakterine {prev_b[-1][0]}. satırda `{prev_b[-1][1]}` atanmışken "
                            f"{idx}. satırda farklı bir davranış (`{tname}`) atanarak üzerine yazılmış."
                        ),
                        impact="İlk atanan davranış ağacı iptal olur ve beklenmedik yapay zeka davranışına yol açar.",
                        solution="Aynı karaktere tek bir davranış ağacı bağlayın veya durum geçişlerini tek ağaçta birleştirin.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.95
                    ))
                behavior_bindings.setdefault(cid, []).append((idx, tname))
            elif cname in (".behavior.tree.tick", ".behavior.tree.run") and len(args) >= 1:
                cid = args[0]
                if cid not in behavior_bindings:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="NPC_TICK_UNBOUND",
                        title=f"Bağlı Davranışı Olmayan Karakter Ticked: `{cid}`",
                        line=idx,
                        severity="Yüksek",
                        category="NPC & Davranış",
                        reason=f"`{cid}` için `.behavior.tree.bind` çağrılmadan `.behavior.tree.tick` yürütülmüş.",
                        impact="Komut `NO_TREE` döner ve karakter hareket etmez.",
                        solution=f"Döngüden önce `.behavior.tree.bind/{cid}/<DavranışAdı>` ekleyin.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.95
                    ))

            # GameplayData / Flag tracking
            if cname in (".data.memory.secure", ".surascript.data.memory.secure") and len(args) >= 1:
                secured_vars.add(args[0])
            elif cname in (".gameplay.set.max_hp",) and len(args) >= 1 and self._is_number(args[0]) and not args[0].startswith("$"):
                gameplay_max_hp = float(args[0])
            elif cname in (".gameplay.set.hp",) and len(args) >= 1 and self._is_number(args[0]) and not args[0].startswith("$"):
                hp_val = float(args[0])
                if gameplay_max_hp is not None and hp_val > gameplay_max_hp:
                    diagnostics.append(DiagnosticIssue(
                        rule_id="GAMEPLAYDATA_HP_EXCEEDS_MAX",
                        title="HP Değeri Maksimum HP'yi Aşıyor",
                        line=idx,
                        severity="Orta",
                        category="GameplayData",
                        reason=f"`.gameplay.set.hp/{int(hp_val)}` değeri önceden ayarlanan maksimum candan ({int(gameplay_max_hp)}) büyük.",
                        impact="Can değeri maksimum sınıra kırpılır.",
                        solution=f"Önce `.gameplay.set.max_hp/{int(hp_val)}` ayarlayın veya can değerini düşürün.",
                        original_line=s,
                        auto_fixable=False,
                        confidence=0.92
                    ))
            elif cname in (".surascript.data.flag.set", ".data.flag.set", ".flag.set", ".gameplaydata.flag") and len(args) >= 1:
                flags_set.add(args[0])
            elif cname in (".surascript.data.flag.check", ".data.flag.check", ".flag.check") and len(args) >= 3:
                flags_checked.append((idx, args[0]))
                jump_refs.append((idx, args[2], cname))
            elif cname == ".ui.dialogue.choice" and len(args) >= 2:
                jump_refs.append((idx, args[1], cname))

            # Performance Checks: Heavy Allocation Inside Loop
            in_loop_lbl = _is_inside_loop(idx)
            if in_loop_lbl and cname in (
                ".assets.register.sprite", ".sprite.load", ".tilemap.from_ascii",
                ".suragl.init", ".engine2d.init", ".chunk.create",
                ".engine2d.world.generate.cave", ".engine2d.world.generate.dungeon"
            ):
                iss = DiagnosticIssue(
                    rule_id="PERF_HEAVY_INIT_IN_LOOP",
                    title=f"Oyun Döngüsü İçinde Ağır Yükleme (`{cname}`)",
                    line=idx,
                    severity="Kritik",
                    category="Performans",
                    reason=f"`{cname}` her karede tekrar eden `{in_loop_lbl}` döngüsünün içine yazılmış.",
                    impact="Her karede diskten varlık veya harita yeniden üretileceği için ciddi FPS düşüşüne ve bellek şişmesine yol açar.",
                    solution="Bu yükleme komutunu `LABEL` döngüsünün dışına (kurulum bölümüne) taşıyın.",
                    original_line=s,
                    auto_fixable=False,
                    confidence=0.98
                )
                diagnostics.append(iss)
                performance_notes.append(iss)

        # Pass 3: Cross-Script Structural Checks
        # Missing Jump Labels
        for ref_line, target_lbl, ctx_cmd in jump_refs:
            if target_lbl and not target_lbl.startswith("$") and target_lbl not in defined_labels:
                diagnostics.append(DiagnosticIssue(
                    rule_id="REF_UNDEFINED_LABEL",
                    title=f"Tanımsız Etiket Hedefi: `{target_lbl}`",
                    line=ref_line,
                    severity="Kritik",
                    category="Referans & Varlık",
                    reason=f"`{ctx_cmd}` komutu `{target_lbl}` etiketine atlamak istiyor ancak betikte bu `LABEL` tanımlanmamış.",
                    impact="Atlama gerçekleşemez (`Undefined label`) ve oyun akışı bozulur.",
                    solution=f"Uygun bir satıra `LABEL {target_lbl}` tanımlayın.",
                    original_line=lines[ref_line - 1].strip(),
                    auto_fixable=False,
                    confidence=1.0
                ))

        # 2D & 3D Pipeline Clash Check
        if has_2d_pipeline and has_3d_pipeline:
            diagnostics.append(DiagnosticIssue(
                rule_id="COMPAT_2D_3D_MIXED",
                title="2D ve 3D Motor Komutları Aynı Betikte Karışmış",
                line=suragl_init_line or 1,
                severity="Orta",
                category="2D/3D Uyumsuzluğu",
                reason="Betik içinde hem SuraGL 3D (`.suragl.*`/`.chunk.*`) hem de 2D Grafik Motoru (`.engine2d.*`/`.sprite.*`) komutları birlikte kullanılmış.",
                impact="`.suragl.run.loop` ayrı 3D penceresi açarken `.engine2d.render` 2D penceresini hedefler; çakışma veya yanlış pencere seçimi olabilir.",
                solution="Projeniz 3D ise `.suragl.*` + `.npc.*` hattını; 2D ise `.engine2d.*` + `.sprite.*` hattını kullanın.",
                auto_fixable=False,
                confidence=0.9
            ))

        # GameplayData Flag Check Without Set
        for fl_line, fl_name in flags_checked:
            if fl_name not in flags_set:
                diagnostics.append(DiagnosticIssue(
                    rule_id="GAMEPLAYDATA_UNSET_FLAG",
                    title=f"Hiç Atanmamış Hikâye Bayrağı Kontrolü: `{fl_name}`",
                    line=fl_line,
                    severity="Düşük",
                    category="GameplayData",
                    reason=f"`{fl_name}` bayrağı kontrol ediliyor ancak betikte `.data.flag.set/{fl_name}/...` ile başlangıç değeri verilmemiş.",
                    impact="Bayrak varsayılan `false` döner; `true` dalına asla girilemez.",
                    solution=f"Kurulumda `.data.flag.set/{fl_name}/false` tanımlayın.",
                    auto_fixable=False,
                    confidence=0.88
                ))

        # Unused Variables Notice
        for v_name, (v_line, _) in defined_vars.items():
            if v_name not in used_vars:
                diagnostics.append(DiagnosticIssue(
                    rule_id="REDUNDANT_UNUSED_VAR",
                    title=f"Kullanılmayan Değişken: `${v_name}`",
                    line=v_line,
                    severity="Bilgilendirme",
                    category="Tekrarlanan Kod",
                    reason=f"`${v_name}` değişkeni {v_line}. satırda tanımlanmış ancak başka hiçbir satırda kullanılmamış.",
                    impact="Çalışmayı bozmaz ancak gereksiz kod kalabalığı oluşturur.",
                    solution=f"İhtiyaç yoksa `${v_name}` satırını kaldırabilirsiniz.",
                    original_line=lines[v_line - 1].strip(),
                    auto_fixable=False,
                    confidence=0.85
                ))

        # Sort diagnostics by severity priority then line number
        sev_rank = {s_name: i for i, s_name in enumerate(SEVERITY_LEVELS)}
        diagnostics.sort(key=lambda d: (sev_rank.get(d.severity, 9), d.line))

        # Build proposed code & line diffs
        proposed_code = "\n".join(proposed_lines)
        diff_lines: List[Tuple[int, str, str]] = []
        for idx, (orig, prop) in enumerate(zip(lines, proposed_lines), 1):
            if orig != prop:
                diff_lines.append((idx, orig, prop))

        # Build honest Script Intent Report
        intent = self._analyze_intent(
            script_code=script_code,
            seen_systems=seen_systems,
            seen_commands=seen_commands,
            registered_sprites=registered_sprites,
            registered_bodies=registered_bodies,
            created_npcs=created_npcs,
            spawned_enemies=spawned_enemies,
            behavior_bindings=behavior_bindings,
            has_suragl_init=has_suragl_init,
            has_engine2d_init=has_engine2d_init,
            has_2d_pipeline=has_2d_pipeline,
            has_3d_pipeline=has_3d_pipeline,
            loop_blocks=loop_blocks,
            defined_vars=defined_vars,
            diagnostics=diagnostics,
        )

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        result = AnalysisResult(
            diagnostics=diagnostics,
            intent=intent,
            performance_notes=performance_notes,
            unknown_commands=unknown_commands,
            proposed_code=proposed_code,
            diff_lines=diff_lines,
            analysis_ms=round(elapsed_ms, 2),
            from_cache=False
        )

        if use_cache:
            if len(self._cache) >= self._max_cache:
                self._cache.pop(next(iter(self._cache)))
            self._cache[cache_key] = result

        return result

    # --------------------------------------------------------------------------
    # Purpose & Mechanics Understanding (Section 2 & 5)
    # --------------------------------------------------------------------------
    def _analyze_intent(
        self,
        script_code: str,
        seen_systems: Set[str],
        seen_commands: List[Tuple[int, str]],
        registered_sprites: Dict[str, int],
        registered_bodies: Dict[str, int],
        created_npcs: Dict[str, int],
        spawned_enemies: Dict[str, int],
        behavior_bindings: Dict[str, List[Tuple[int, str]]],
        has_suragl_init: bool,
        has_engine2d_init: bool,
        has_2d_pipeline: bool,
        has_3d_pipeline: bool,
        loop_blocks: List[Tuple[str, int, int]],
        defined_vars: Dict[str, Tuple[int, str]],
        diagnostics: List[DiagnosticIssue],
    ) -> ScriptIntentReport:
        cmd_names = [c for _, c in seen_commands]
        cmd_count = len(cmd_names)
        mechanics: List[str] = []
        missing_components: List[str] = []

        # Detect concrete mechanics ONLY from observed commands
        if any(c.startswith((".input.", ".mobile.")) for c in cmd_names):
            mechanics.append("Oyuncu tuş/girdi kontrolü")
        if any(c.startswith((".physics.", ".engine2d.physics.")) for c in cmd_names):
            mechanics.append("Fizik ve çarpışma simülasyonu")
        if any(c.startswith((".npc.", ".behavior.")) for c in cmd_names):
            mechanics.append("NPC & Davranış Ağacı (AI) kontrolü")
        if any(c.startswith((".enemy.", ".ai.enemy")) for c in cmd_names):
            mechanics.append("Düşman spawn ve AI takibi")
        if any(c.startswith(".suragl.") for c in cmd_names):
            mechanics.append("SuraGL 3D sahne ve aydınlatma")
        if any(c.startswith(".chunk.") for c in cmd_names):
            mechanics.append("Prosedürel voksel/arazi dünyası")
        if any(c.startswith((".tilemap.", ".assets.register.map", ".engine2d.world.")) for c in cmd_names):
            mechanics.append("2D harita / zindan katmanı")
        if any(c.startswith((".ui.show.dialogue", ".dialogue.", ".ui.typewriter")) for c in cmd_names):
            mechanics.append("Diyalog / hikâye arayüzü")
        if any(c.startswith((".data.memory.secure", ".gameplaydata.")) for c in cmd_names):
            mechanics.append("Shadow Memory güvenli oyun verisi")
        if loop_blocks:
            mechanics.append(f"Gerçek zamanlı oyun döngüsü ({', '.join(l[0] for l in loop_blocks)})")

        # Determine primary purpose with honest confidence
        if cmd_count == 0:
            purpose = "Belirsiz — Betikte henüz tanınabilir SuraScript komutu bulunamadı."
            is_certain = False
            confidence = 0.0
        elif has_3d_pipeline and (created_npcs or behavior_bindings):
            purpose = "3D SuraGL NPC ve Davranış Ağacı Sistemi"
            is_certain = True
            confidence = 0.92
        elif has_3d_pipeline:
            purpose = "SuraGL 3D Sahne / Açık Dünya Uygulaması"
            is_certain = True
            confidence = 0.90
        elif any(c.startswith(".ai.chatbot") for c in cmd_names):
            purpose = "Yapay Zeka Etkileşimli Sohbet (AI Chatbot) Uygulaması"
            is_certain = True
            confidence = 0.95
        elif has_2d_pipeline and any(c.startswith((".physics.", ".engine2d.physics.")) for c in cmd_names):
            if any("araba" in k or "rakip" in k for k in registered_sprites):
                purpose = "2D Fizik Tabanlı Yarış / Araç Oyunu"
            else:
                purpose = "2D Fizik Tabanlı Aksiyon / Platformer Oyunu"
            is_certain = True
            confidence = 0.90
        elif spawned_enemies or behavior_bindings:
            purpose = "Düşman / NPC Davranış ve Takip Sistemi"
            is_certain = True
            confidence = 0.88
        elif has_2d_pipeline:
            purpose = "2D Grafik / Görsel Sahne Uygulaması"
            is_certain = True
            confidence = 0.84
        elif any(c.startswith((".gameplay.", ".gameplaydata.")) for c in cmd_names):
            purpose = "Temel Oyun İstatistikleri / RPG Veri Akışı"
            is_certain = cmd_count >= 3
            confidence = 0.72 if cmd_count >= 3 else 0.50
        else:
            purpose = "Kesin değil — Sınırlı veya genel amaçlı komut dizisi"
            is_certain = False
            confidence = 0.40

        # Check missing architectural components relative to detected purpose
        if has_3d_pipeline and not has_suragl_init:
            missing_components.append("`.suragl.init` ile 3D pencere ve bağlam başlatma komutu eksik")
        if has_2d_pipeline and not any(c in cmd_names for c in (".engine2d.render", ".surascriptengine.render")):
            missing_components.append("Çizilen nesneleri ekrana basmak için `.engine2d.render` eksik")
        if (created_npcs or behavior_bindings) and not any(c.startswith(".behavior.tree.tick") or c == ".suragl.run.loop" for c in cmd_names):
            missing_components.append("Bağlı davranışları kare kare çalıştıracak `.behavior.tree.tick` veya döngü adımı eksik")
        if registered_sprites and not any(c.startswith((".image.add.assets", ".sprite.draw", ".engine2d.scene.entity.add")) for c in cmd_names):
            missing_components.append("Kayıtlı sprite'ları sahneye yerleştiren çizim/varlık komutu eksik")

        potential_issues = [f"Satır {d.line}: {d.title}" for d in diagnostics[:5]]

        return ScriptIntentReport(
            primary_purpose=purpose,
            is_certain=is_certain,
            confidence=confidence,
            systems_used=sorted(seen_systems),
            detected_mechanics=mechanics,
            missing_components=missing_components,
            potential_issues=potential_issues,
            entity_summary={
                "sprites": sorted(registered_sprites.keys()),
                "physics_bodies": sorted(registered_bodies.keys()),
                "npcs": sorted(created_npcs.keys()),
                "enemies": sorted(spawned_enemies.keys()),
                "behaviors": sorted(behavior_bindings.keys()),
                "variables": sorted(defined_vars.keys()),
            },
            stats={
                "lines": len(script_code.splitlines()),
                "commands": cmd_count,
                "issues": len(diagnostics),
            }
        )

    # --------------------------------------------------------------------------
    # Live Context-Aware Code Prediction Engine (Section 7)
    # --------------------------------------------------------------------------
    def predict_completions(
        self,
        code_before_cursor: str,
        current_line: str,
        project_dir: Optional[str] = None,
        limit: int = 12
    ) -> List[PredictionItem]:
        self.kb.ensure_fresh()
        predictions: List[PredictionItem] = []

        # Collect context symbols from preceding lines
        prior_vars: Set[str] = set()
        prior_ids: Set[str] = set()
        prior_labels: Set[str] = set()
        prior_domains: Set[str] = set()
        last_cmd_info: Optional[Tuple[str, List[str]]] = None

        for raw in code_before_cursor.splitlines():
            cp, _ = _separate_inline_comment(raw.strip())
            s = cp.strip()
            if not s:
                continue
            vm = re.match(r"^(?:VAR\s+)?\$([a-zA-Z0-9_]+)\s*=", s, re.IGNORECASE)
            if vm:
                prior_vars.add(vm.group(1))
            if s.upper().startswith("LABEL "):
                prior_labels.add(s.split(None, 1)[1].strip())
            elif s.startswith(":") and len(s) > 1:
                prior_labels.add(s[1:].strip())
            if s.startswith("."):
                c_name, c_args = commands_hub.parse_command_line(s)
                if c_name:
                    last_cmd_info = (c_name, c_args)
                    dom = c_name.lstrip(".").split(".")[0]
                    prior_domains.add(dom)
                    if c_name in (
                        ".assets.register.sprite", ".sprite.create", ".npc.create",
                        ".engine2d.physics.body.add", ".physics.hitbox.box", ".tilemap.from_ascii"
                    ) and c_args:
                        prior_ids.add(c_args[0])

        line_l = current_line.lstrip()

        # Case A: Typing parameter values after `/` on a known command
        if line_l.startswith(".") and "/" in line_l:
            parts = line_l.split("/")
            cmd_head = parts[0].strip().lower()
            arg_idx = max(0, len(parts) - 2)
            cur_arg_prefix = parts[-1].strip().lower()
            spec = self.kb.lookup(cmd_head)

            if spec is not None:
                if arg_idx < len(spec.params):
                    p = spec.params[arg_idx]
                    predictions.append(PredictionItem(
                        kind="param",
                        label=f"Parametre [{arg_idx+1}]: <{p.name}> ({p.inferred_type})",
                        insert_text=str(p.default) if p.default is not None else "",
                        detail=f"İmza: {spec.signature_text} | {spec.description}",
                        score=100.0
                    ))
                    # Suggest contextual values based on inferred parameter type
                    if cur_arg_prefix.startswith("$") or p.inferred_type in ("int", "float", "var"):
                        for vn in sorted(prior_vars):
                            if not cur_arg_prefix or f"${vn}".startswith(cur_arg_prefix):
                                predictions.append(PredictionItem(
                                    kind="variable", label=f"${vn}", insert_text=f"${vn}",
                                    detail="Betikte tanımlı değişken", score=92.0
                                ))
                    if p.inferred_type == "id":
                        for eid in sorted(prior_ids):
                            if not cur_arg_prefix or eid.lower().startswith(cur_arg_prefix):
                                predictions.append(PredictionItem(
                                    kind="asset", label=eid, insert_text=eid,
                                    detail="Betikte kayıtlı varlık/karakter ID", score=95.0
                                ))
                    elif p.inferred_type == "label":
                        for lbl in sorted(prior_labels):
                            if not cur_arg_prefix or lbl.lower().startswith(cur_arg_prefix):
                                predictions.append(PredictionItem(
                                    kind="label", label=lbl, insert_text=lbl,
                                    detail="Tanımlı LABEL hedefi", score=95.0
                                ))
                    elif p.inferred_type == "bool":
                        for bv in ("true", "false"):
                            predictions.append(PredictionItem(kind="param", label=bv, insert_text=bv, detail="Mantıksal değer", score=90.0))
                    elif p.inferred_type == "color":
                        for col in ("white", "bright_cyan", "bright_green", "bright_red", "yellow", "#00e5ff"):
                            predictions.append(PredictionItem(kind="param", label=col, insert_text=col, detail="Renk sabiti", score=88.0))
                return predictions[:limit]

        # Case B: Typing a `.command` prefix -> rank matching SuraScript commands boosted by active context domains
        if line_l.startswith("."):
            q = line_l.lower()
            matches = self.kb.search(q, limit=limit * 2)
            scored: List[Tuple[float, CommandSpec]] = []
            for idx_m, spec in enumerate(matches):
                sc = 100.0 - idx_m
                if spec.domain in prior_domains:
                    sc += 15.0  # Context boost!
                scored.append((sc, spec))
            scored.sort(key=lambda x: -x[0])
            for sc, spec in scored[:limit]:
                predictions.append(PredictionItem(
                    kind="command",
                    label=spec.name,
                    insert_text=spec.name + ("/" if spec.params else ""),
                    detail=f"[{spec.system}] {spec.signature_text} — {spec.description}",
                    score=sc
                ))
            return predictions

        # Case C: Empty / new line -> suggest next logical SuraScript command from preceding lines
        if not line_l and last_cmd_info is not None:
            last_cmd, last_args = last_cmd_info
            last_id = last_args[0] if last_args else "nesne_01"
            for prefix, sugg_list in NEXT_COMMAND_SUGGESTIONS.items():
                if last_cmd.startswith(prefix):
                    for tmpl, desc in sugg_list:
                        filled = tmpl.replace("{id}", last_id)
                        predictions.append(PredictionItem(
                            kind="next_line",
                            label=filled,
                            insert_text=filled,
                            detail=f"Bağlamsal Sonraki Adım ({last_cmd} sonrası): {desc}",
                            score=98.0
                        ))
                    break

        # Fallback: suggest top relevant domain starters if line is empty
        if not predictions and not line_l:
            starters = [
                (".data.memory.secure/hp", "Shadow Memory güvenli değişken tanımla"),
                (".gameplay.set.hp/100", "Oyuncu canını ayarla"),
                (".assets.register.sprite/oyuncu/assets/sprites/player.png", "2D sprite görseli kaydet"),
                (".engine2d.init/1280/720/\"Sura Oyun\"", "2D Grafik penceresi başlat"),
                (".suragl.init/1280/720/\"SuraGL 3D\"", "3D SuraGL sahnesi başlat"),
                (".npc.create/muhafiz_01/Muhafız/Guard", "3D NPC oluştur"),
            ]
            for cmd_ex, desc in starters:
                predictions.append(PredictionItem(kind="next_line", label=cmd_ex, insert_text=cmd_ex, detail=desc, score=70.0))

        return predictions[:limit]

    # --------------------------------------------------------------------------
    # 3-Mode Operation: Analyze-Only / Proposed Fix / Confirmed Auto-Repair
    # --------------------------------------------------------------------------
    def apply_safe_auto_repair(
        self,
        script_code: str,
        file_path: Optional[str] = None,
        user_confirmed: bool = False,
        create_backup: bool = True
    ) -> Dict[str, Any]:
        """
        Mode C: Applies ONLY verified, safe auto-repairs after explicit user confirmation.
        Never deletes working logic, preserves comments, creates a timestamped backup if file_path exists.
        """
        analysis = self.analyze(script_code, project_dir=os.path.dirname(file_path) if file_path else None)
        if not user_confirmed:
            return {
                "applied": False,
                "reason": "Kullanıcı onayı verilmeden proje kodu değiştirilmez.",
                "proposed_code": analysis.proposed_code,
                "diff_lines": analysis.diff_lines,
                "backup_path": None,
            }

        backup_path: Optional[str] = None
        if file_path and os.path.isfile(file_path) and create_backup:
            ts = int(time.time())
            backup_path = f"{file_path}.bak.{ts}"
            shutil.copy2(file_path, backup_path)

        return {
            "applied": True,
            "repaired_code": analysis.proposed_code,
            "diff_lines": analysis.diff_lines,
            "repaired_count": len(analysis.diff_lines),
            "backup_path": backup_path,
        }


# Global Intelligence Engine Singleton
sura_intelligence = SuraIntelligenceEngine()
