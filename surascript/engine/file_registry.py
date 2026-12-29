# -*- coding: utf-8 -*-
"""
Sura Script — File Format Registry & Large-File Binary Container (SURABIN1)
===========================================================================

Central registry, common header standard, per-format schema validators,
large-file chunked binary serializer (`SURABIN1`), ecosystem scanner, and
runtime evaluation tools for the 8 core Sura Ecosystem file formats:

  DEVELOPMENT
    - .sproj   (Sura Project)      : Ana proje ve yapılandırma
    (+ .ss SuraScript Source, .sart Sura Artificial Runtime Tree)

  DEBUGGING & ANALYSIS
    - .sreplay (Sura Replay)       : Oyun oturumu tekrar oynatma  [Binary-enabled]
    - .sprof   (Sura Profiler)     : Performans kayıtları           [Binary-enabled]
    - .strace  (Sura Trace)        : Kod ve sistem izleme
    - .sdiag   (Sura Diagnostics)  : Hata teşhisi
    - .sbench  (Sura Benchmark)    : Performans karşılaştırması
    - .sassert (Sura Assertions)   : Otomatik doğrulama kuralları
    - .ssnap   (Sura Snapshot)     : Durum anlık görüntüleri        [Binary-enabled]

  EXPORT
    - Windows EXE, Android APK
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import struct
import time
import uuid
import zlib
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple, Union


FORMAT_VERSION = "1.0"
ENGINE_NAME = "Sura Script"
ENGINE_VERSION = "1.0.0"

SURABIN_MAGIC = b"SURABIN1"
SURAEXCL_MAGIC = b"SURAEXCL1:"
EXCLUSIVE_LOCK_FILENAME = ".sura_exclusive.lock"
_EXCLUSIVE_PROGRAM_KEY = "SuraScript::ExclusiveProgramLock::2027.01::Supra"

SURABIN_CONTAINER_VERSION = 1
FLAG_COMPRESSED = 0x0001
FLAG_CHUNKED = 0x0002
FLAG_CHECKSUM = 0x0004
DEFAULT_CHUNK_SIZE = 1024 * 1024  # 1 MiB per chunk for huge replay/prof/snap streams

BINARY_PREFERRED_EXTENSIONS = frozenset({".sreplay", ".ssnap", ".sprof"})
VALID_PROJECT_MODES = frozenset({"2d", "3d", "hybrid"})
VALID_DIAG_SEVERITIES = frozenset({"info", "warning", "error", "critical"})
VALID_TRACE_PHASES = frozenset({"B", "E", "X", "I", "M", "C"})
VALID_ASSERT_OPERATORS = frozenset({
    "==", "!=", "<", "<=", ">", ">=",
    "contains", "not_contains", "exists", "not_empty", "matches", "type_is",
})


class SuraProjectIntegrityError(RuntimeError):
    """Raised when a Sura project is missing any of the 8 required formats or fails exclusive verification."""
    pass


@dataclass(frozen=True)
class SuraFormatSpec:
    """Metadata and schema definition for an official Sura Ecosystem file format."""

    extension: str
    official_name: str
    category: str          # "DEVELOPMENT" | "DEBUGGING & ANALYSIS"
    studio_name: str       # e.g. "Replay Studio", "Performance Lab"
    role_tr: str           # Short Turkish role
    description_tr: str    # Detailed Turkish purpose
    required_sections: Tuple[str, ...]
    supports_binary: bool = False
    binary_recommended: bool = False


FORMAT_REGISTRY: Dict[str, SuraFormatSpec] = {
    ".sproj": SuraFormatSpec(
        extension=".sproj",
        official_name="Sura Project",
        category="DEVELOPMENT",
        studio_name="Project Center",
        role_tr="Ana proje ve yapılandırma",
        description_tr="Bütün dosyaları, sahneleri, derleme hedeflerini ve proje bağımlılıklarını yönetir.",
        required_sections=("project", "files", "dependencies", "build"),
        supports_binary=True,
        binary_recommended=False,
    ),
    ".sreplay": SuraFormatSpec(
        extension=".sreplay",
        official_name="Sura Replay",
        category="DEBUGGING & ANALYSIS",
        studio_name="Replay Studio",
        role_tr="Oyun oturumu tekrar oynatma",
        description_tr="Oyun oturumlarını deterministik kareler ve giriş olaylarıyla kaydeder ve tekrar oynatır.",
        required_sections=("session", "initial_state", "frames", "events"),
        supports_binary=True,
        binary_recommended=True,
    ),
    ".sprof": SuraFormatSpec(
        extension=".sprof",
        official_name="Sura Profiler",
        category="DEBUGGING & ANALYSIS",
        studio_name="Performance Lab",
        role_tr="Performans kayıtları",
        description_tr="Kare süresi, FPS, CPU/GPU maliyeti ve bellek kullanımını yüksek hacimli olarak ölçer.",
        required_sections=("capture", "summary", "samples", "scopes"),
        supports_binary=True,
        binary_recommended=True,
    ),
    ".strace": SuraFormatSpec(
        extension=".strace",
        official_name="Sura Trace",
        category="DEBUGGING & ANALYSIS",
        studio_name="Diagnostic Center",
        role_tr="Kod ve sistem izleme",
        description_tr="Komut yürütme zaman çizelgelerini, iş parçacığı olaylarını ve sistem çalışma izlerini inceler.",
        required_sections=("trace_meta", "events"),
        supports_binary=True,
        binary_recommended=False,
    ),
    ".sdiag": SuraFormatSpec(
        extension=".sdiag",
        official_name="Sura Diagnostics",
        category="DEBUGGING & ANALYSIS",
        studio_name="Diagnostic Center",
        role_tr="Hata teşhisi",
        description_tr="Proje sağlık puanı, statik/çalışma zamanı hata raporları ve çözüm önerilerini sunar.",
        required_sections=("target", "health_score", "diagnostics", "summary"),
        supports_binary=True,
        binary_recommended=False,
    ),
    ".sbench": SuraFormatSpec(
        extension=".sbench",
        official_name="Sura Benchmark",
        category="DEBUGGING & ANALYSIS",
        studio_name="Performance Lab",
        role_tr="Performans karşılaştırması",
        description_tr="Farklı motor veya proje sürümlerinin hız, gecikme ve verimlilik değerlerini karşılaştırır.",
        required_sections=("benchmark_suite", "cases", "comparison"),
        supports_binary=True,
        binary_recommended=False,
    ),
    ".sassert": SuraFormatSpec(
        extension=".sassert",
        official_name="Sura Assertions",
        category="DEBUGGING & ANALYSIS",
        studio_name="Validation Engine",
        role_tr="Otomatik doğrulama kuralları",
        description_tr="Projenin belirlenen kalite, şema ve performans kurallarına uygunluğunu otomatik denetler.",
        required_sections=("policy", "rules"),
        supports_binary=True,
        binary_recommended=False,
    ),
    ".ssnap": SuraFormatSpec(
        extension=".ssnap",
        official_name="Sura Snapshot",
        category="DEBUGGING & ANALYSIS",
        studio_name="Snapshot Manager",
        role_tr="Durum anlık görüntüleri",
        description_tr="Proje dosyaları, varlık sağlama toplamları ve çalışma zamanı durumlarını anlık olarak saklar.",
        required_sections=("snapshot", "runtime_state", "project_state"),
        supports_binary=True,
        binary_recommended=True,
    ),
}


ECOSYSTEM_TREE: Dict[str, List[str]] = {
    "DEVELOPMENT": [".ss", ".sart", ".sproj"],
    "DEBUGGING & ANALYSIS": [
        ".sreplay",
        ".sprof",
        ".strace",
        ".sdiag",
        ".sbench",
        ".sassert",
        ".ssnap",
    ],
    "EXPORT": ["Windows EXE", "Android APK"],
}


@dataclass
class ValidationResult:
    """Structured result returned by validating any Sura Ecosystem document."""

    valid: bool
    extension: str
    format_name: str
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    stats: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "valid": self.valid,
            "extension": self.extension,
            "format_name": self.format_name,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "stats": dict(self.stats),
        }


def normalize_extension(ext_or_path: str) -> str:
    """Extract and normalize a Sura format extension such as '.sproj'."""
    val = str(ext_or_path or "").strip()
    if not val:
        return ""
    if os.sep in val or "/" in val or (len(val) > 2 and "." in val and not val.startswith(".")):
        _, ext = os.path.splitext(val)
        return ext.lower()
    if not val.startswith("."):
        val = "." + val
    return val.lower()


def get_format_spec(ext_or_path: str) -> Optional[SuraFormatSpec]:
    """Return the SuraFormatSpec for a given extension or filename, if registered."""
    return FORMAT_REGISTRY.get(normalize_extension(ext_or_path))


def list_registered_formats() -> List[SuraFormatSpec]:
    """Return all 8 registered Sura format specs in canonical order."""
    return list(FORMAT_REGISTRY.values())


def get_ecosystem_tree() -> Dict[str, List[str]]:
    """Return a copy of the canonical SURA SCRIPT ECOSYSTEM hierarchy."""
    return {k: list(v) for k, v in ECOSYSTEM_TREE.items()}


def build_common_header(
    extension: str,
    format_version: str = FORMAT_VERSION,
    engine_version: str = ENGINE_VERSION,
) -> Dict[str, str]:
    """Build the standardized 5-field Sura Script Ecosystem file header."""
    ext = normalize_extension(extension)
    spec = FORMAT_REGISTRY.get(ext)
    if spec is None:
        raise ValueError(f"Desteklenmeyen Sura dosya uzantısı: {extension!r}")
    return {
        "format": spec.official_name,
        "extension": spec.extension,
        "format_version": str(format_version),
        "engine": ENGINE_NAME,
        "engine_version": str(engine_version),
    }


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def create_template_document(
    extension: str,
    name: str = "SuraDemo",
    engine_mode: str = "3d",
) -> Dict[str, Any]:
    """Create a complete, valid starter document for any of the 8 Sura formats."""
    ext = normalize_extension(extension)
    header = build_common_header(ext)
    mode = engine_mode.lower() if engine_mode.lower() in VALID_PROJECT_MODES else "3d"
    now = _now_iso()

    if ext == ".sproj":
        body = {
            "project": {
                "id": f"sproj_{uuid.uuid4().hex[:10]}",
                "name": name,
                "version": "1.0.0",
                "mode": mode,
                "entry_script": "main.ss",
                "description": f"{name} — Sura Script projesi",
                "created_at": now,
                "updated_at": now,
            },
            "files": {
                "scripts": ["main.ss"],
                "assets": ["assets/sprites/hero.png"],
                "behavior_trees": [],
                "scenes": ["scenes/default_scene.json"],
            },
            "dependencies": [
                {"name": "sura_core", "version": ">=1.0.0", "optional": False},
                {"name": "suragl" if mode != "2d" else "engine2d_pro", "version": ">=1.0.0", "optional": False},
            ],
            "build": {
                "targets": ["windows_exe", "android_apk"],
                "strict_mode": False,
                "optimization": "release",
            },
        }
    elif ext == ".sreplay":
        frames = [
            {"tick": 0, "dt": 0.0167, "inputs": ["KEY_W"], "entities": [{"id": "player", "pos": [0.0, 0.0, 0.0]}]},
            {"tick": 1, "dt": 0.0167, "inputs": ["KEY_W", "SPACE"], "entities": [{"id": "player", "pos": [0.0, 0.5, -1.0]}]},
            {"tick": 2, "dt": 0.0167, "inputs": [], "entities": [{"id": "player", "pos": [0.0, 0.0, -2.0]}]},
        ]
        body = {
            "session": {
                "session_id": f"rep_{uuid.uuid4().hex[:10]}",
                "project_name": name,
                "seed": 202701,
                "tick_rate_hz": 60,
                "duration_sec": round(len(frames) / 60.0, 4),
                "engine_mode": mode,
                "recorded_at": now,
            },
            "initial_state": {"scene": "karacabey_3d" if mode != "2d" else "dungeon_2d", "player_hp": 100},
            "frames": frames,
            "events": [
                {"tick": 1, "type": "jump", "actor": "player"},
            ],
        }
    elif ext == ".sprof":
        samples = [
            {"frame": i, "frame_ms": round(11.2 + (i % 5) * 0.85, 2), "cpu_ms": round(6.1 + (i % 3) * 0.4, 2), "gpu_ms": round(4.8 + (i % 4) * 0.35, 2), "memory_mb": round(142.0 + i * 0.25, 2)}
            for i in range(1, 13)
        ]
        body = {
            "capture": {
                "capture_id": f"prof_{uuid.uuid4().hex[:10]}",
                "target": name,
                "started_at": now,
                "duration_ms": round(sum(s["frame_ms"] for s in samples), 2),
                "sample_count": len(samples),
            },
            "summary": compute_profiler_summary(samples),
            "samples": samples,
            "scopes": [
                {"name": "SuraGL.DeferredPass", "total_ms": 54.2, "self_ms": 38.0, "calls": 12},
                {"name": "Physics.Step", "total_ms": 18.4, "self_ms": 14.2, "calls": 12},
                {"name": "AI.BehaviorTreeTick", "total_ms": 9.6, "self_ms": 9.6, "calls": 12},
            ],
        }
    elif ext == ".strace":
        body = {
            "trace_meta": {
                "trace_id": f"tr_{uuid.uuid4().hex[:10]}",
                "script": "main.ss",
                "category_strict": False,
                "started_at": now,
            },
            "events": [
                {"ts_us": 0, "category": "app", "name": ".app.window.title", "phase": "X", "thread": "main", "line": 1, "args": {"dur_us": 420}},
                {"ts_us": 480, "category": "world", "name": ".world.load.terrain", "phase": "B", "thread": "main", "line": 4},
                {"ts_us": 2650, "category": "world", "name": ".world.load.terrain", "phase": "E", "thread": "main", "line": 4},
                {"ts_us": 2700, "category": "gameplay", "name": ".gameplay.spawn.player", "phase": "I", "thread": "main", "line": 8},
            ],
        }
    elif ext == ".sdiag":
        diagnostics = [
            {
                "code": "SURA_W102",
                "severity": "warning",
                "line": 14,
                "message": "Shader sis mesafesi (fog_far) 1500m altında tutulduğunda ufuk daha net görünür.",
                "suggestion": "set_fog_range(160.0, 1200.0) kullanın.",
            },
            {
                "code": "SURA_I010",
                "severity": "info",
                "line": 1,
                "message": "SuraScript standart başlık doğrulaması başarılı.",
                "suggestion": "",
            },
        ]
        body = {
            "target": {
                "project_or_file": f"{name}/main.ss",
                "engine_mode": mode,
                "scanned_at": now,
            },
            "health_score": compute_diagnostics_health(diagnostics),
            "diagnostics": diagnostics,
            "summary": count_diagnostic_severities(diagnostics),
        }
    elif ext == ".sbench":
        cases = [
            {"name": "TerrainChunkBuild_10k", "baseline_ms": 48.5, "candidate_ms": 19.2, "unit": "ms"},
            {"name": "SuraGL_DrawCallBatch", "baseline_ms": 14.8, "candidate_ms": 6.4, "unit": "ms"},
            {"name": "SartTree_Eval_1000NPC", "baseline_ms": 22.0, "candidate_ms": 9.8, "unit": "ms"},
        ]
        body = {
            "benchmark_suite": {
                "suite_name": f"{name} Performance Suite",
                "baseline_version": "0.9.5",
                "candidate_version": ENGINE_VERSION,
                "platform": "Windows-x64",
                "run_at": now,
            },
            "cases": cases,
            "comparison": compute_benchmark_comparison(cases),
        }
    elif ext == ".sassert":
        body = {
            "policy": {
                "name": f"{name} Quality Gate",
                "strict": True,
                "target_project": name,
                "updated_at": now,
            },
            "rules": [
                {
                    "id": "RULE_ENGINE_MATCH",
                    "description": "Tüm Sura dosyaları engine='Sura Script' başlığı taşımalıdır.",
                    "target": "engine",
                    "operator": "==",
                    "expected": ENGINE_NAME,
                    "severity": "error",
                    "enabled": True,
                },
                {
                    "id": "RULE_FORMAT_VER",
                    "description": "Biçim sürümü boş olmamalıdır.",
                    "target": "format_version",
                    "operator": "not_empty",
                    "expected": True,
                    "severity": "error",
                    "enabled": True,
                },
                {
                    "id": "RULE_ENTRY_SCRIPT",
                    "description": "Proje giriş betiği tanımlı olmalıdır.",
                    "target": "project.entry_script",
                    "operator": "not_empty",
                    "expected": True,
                    "severity": "warning",
                    "enabled": True,
                },
            ],
            "last_run": {"passed": 0, "failed": 0, "results": []},
        }
    elif ext == ".ssnap":
        body = {
            "snapshot": {
                "snapshot_id": f"snap_{uuid.uuid4().hex[:10]}",
                "label": f"{name} Checkpoint",
                "trigger": "manual",
                "captured_at": now,
                "state_hash": "",
            },
            "runtime_state": {
                "tick": 1240,
                "scene": "karacabey_center" if mode != "2d" else "main_stage",
                "mode": mode,
                "entities": [
                    {"id": "player", "type": "Hero", "pos": [12.5, 0.0, -4.0], "hp": 100},
                    {"id": "npc_guide", "type": "NPC", "pos": [18.0, 0.0, -2.5], "hp": 80},
                ],
                "globals": {"score": 450, "weather": "clear", "time_of_day": 13.5},
            },
            "project_state": {
                "files_count": 3,
                "open_scripts": ["main.ss"],
                "checksums": {},
            },
        }
        body["snapshot"]["state_hash"] = compute_dict_sha256(body["runtime_state"])
    else:
        raise ValueError(f"Desteklenmeyen uzantı: {ext}")

    return {**header, **body}


REQUIRED_PROJECT_FORMATS: Tuple[str, ...] = tuple(FORMAT_REGISTRY.keys())


def compute_dict_sha256(data: Any) -> str:
    """Compute canonical SHA-256 hex digest of any JSON-serializable object."""
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def compute_profiler_summary(samples: List[Dict[str, Any]]) -> Dict[str, float]:
    """Calculate FPS percentiles and memory peak from `.sprof` samples."""
    frame_times = sorted(
        max(0.001, float(s.get("frame_ms", 0.0)))
        for s in samples
        if isinstance(s, dict) and isinstance(s.get("frame_ms"), (int, float))
    )
    if not frame_times:
        return {
            "avg_fps": 0.0,
            "min_fps": 0.0,
            "max_fps": 0.0,
            "avg_frame_ms": 0.0,
            "p95_frame_ms": 0.0,
            "p99_frame_ms": 0.0,
            "peak_memory_mb": 0.0,
        }
    avg_ms = sum(frame_times) / len(frame_times)
    p95_idx = min(len(frame_times) - 1, int(0.95 * (len(frame_times) - 1)))
    p99_idx = min(len(frame_times) - 1, int(0.99 * (len(frame_times) - 1)))
    mems = [float(s.get("memory_mb", 0.0)) for s in samples if isinstance(s, dict) and isinstance(s.get("memory_mb"), (int, float))]
    return {
        "avg_fps": round(1000.0 / avg_ms, 2),
        "min_fps": round(1000.0 / frame_times[-1], 2),
        "max_fps": round(1000.0 / frame_times[0], 2),
        "avg_frame_ms": round(avg_ms, 3),
        "p95_frame_ms": round(frame_times[p95_idx], 3),
        "p99_frame_ms": round(frame_times[p99_idx], 3),
        "peak_memory_mb": round(max(mems) if mems else 0.0, 2),
    }


def count_diagnostic_severities(diagnostics: List[Dict[str, Any]]) -> Dict[str, int]:
    """Count info, warning, error, and critical items in `.sdiag` diagnostics."""
    counts = {"critical": 0, "error": 0, "warning": 0, "info": 0}
    for d in diagnostics:
        if not isinstance(d, dict):
            continue
        sev = str(d.get("severity", "info")).lower()
        if sev in counts:
            counts[sev] += 1
        else:
            counts["info"] += 1
    return counts


def compute_diagnostics_health(diagnostics: List[Dict[str, Any]]) -> float:
    """Compute 0-100 health score from diagnostics list."""
    c = count_diagnostic_severities(diagnostics)
    penalty = c["critical"] * 30.0 + c["error"] * 15.0 + c["warning"] * 5.0 + c["info"] * 0.0
    return round(max(0.0, min(100.0, 100.0 - penalty)), 1)


def compute_benchmark_comparison(cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute speedup ratios, improvements, and regressions for `.sbench`."""
    ratios: List[float] = []
    improvements: List[str] = []
    regressions: List[str] = []
    for case in cases:
        if not isinstance(case, dict):
            continue
        b = float(case.get("baseline_ms", 0.0) or 0.0)
        c = float(case.get("candidate_ms", 0.0) or 0.0)
        if b > 0 and c > 0:
            ratio = round(b / c, 3)
            case["speedup_ratio"] = ratio
            ratios.append(ratio)
            name = str(case.get("name", "unnamed"))
            if ratio >= 1.05:
                improvements.append(f"{name} ({ratio}x)")
            elif ratio < 0.95:
                regressions.append(f"{name} ({ratio}x)")
            case["passed"] = ratio >= 0.95
    avg_speedup = round(sum(ratios) / len(ratios), 3) if ratios else 1.0
    return {
        "avg_speedup": avg_speedup,
        "improvements": improvements,
        "regressions": regressions,
    }


def validate_common_header(doc: Any, expected_extension: Optional[str] = None) -> Tuple[List[str], List[str], str]:
    """Validate the standard 5 header fields and detect/verify extension."""
    errors: List[str] = []
    warnings: List[str] = []
    if not isinstance(doc, dict):
        return ["Belge JSON nesnesi (dict) olmalıdır."], warnings, ""

    ext = normalize_extension(str(doc.get("extension") or expected_extension or ""))
    spec = FORMAT_REGISTRY.get(ext)
    if spec is None:
        errors.append(f"Kayıtlı olmayan veya eksik dosya uzantısı: {doc.get('extension')!r}")
        return errors, warnings, ext

    if expected_extension:
        exp_norm = normalize_extension(expected_extension)
        if ext != exp_norm:
            errors.append(f"Başlıktaki uzantı ({ext}) beklenen uzantı ({exp_norm}) ile uyuşmuyor.")

    required_header = {
        "format": spec.official_name,
        "extension": spec.extension,
        "format_version": FORMAT_VERSION,
        "engine": ENGINE_NAME,
    }
    for key, exp_val in required_header.items():
        actual = doc.get(key)
        if not actual or not isinstance(actual, str):
            errors.append(f"Ortak başlık alanı eksik veya geçersiz: '{key}'")
        elif key == "format" and actual != exp_val:
            errors.append(f"'{key}' alanı '{exp_val}' olmalıdır (bulunan: {actual!r}).")
        elif key == "engine" and actual != ENGINE_NAME:
            warnings.append(f"'engine' değeri standart '{ENGINE_NAME}' yerine {actual!r}.")
        elif key == "format_version" and actual != FORMAT_VERSION:
            warnings.append(f"Farklı format_version tespit edildi: {actual!r} (standart: '{FORMAT_VERSION}').")

    if not doc.get("engine_version") or not isinstance(doc.get("engine_version"), str):
        errors.append("Ortak başlık alanı eksik veya geçersiz: 'engine_version'")

    return errors, warnings, ext


def ensure_common_header(doc: Dict[str, Any], extension: str) -> Dict[str, Any]:
    """Repair or inject missing common header fields and required skeleton sections."""
    ext = normalize_extension(extension)
    template = create_template_document(ext)
    merged = dict(template)
    merged.update(doc)
    merged.update(build_common_header(ext))
    return merged


def validate_document(doc: Any, expected_extension: Optional[str] = None) -> ValidationResult:
    """Validate common header + per-extension schema rules for any Sura format."""
    errors, warnings, ext = validate_common_header(doc, expected_extension=expected_extension)
    spec = FORMAT_REGISTRY.get(ext)
    fmt_name = spec.official_name if spec else "Unknown"
    stats: Dict[str, Any] = {}

    if not isinstance(doc, dict) or spec is None:
        return ValidationResult(valid=False, extension=ext, format_name=fmt_name, errors=errors, warnings=warnings)

    for sec in spec.required_sections:
        if sec not in doc:
            errors.append(f"Zorunlu şema bölümü eksik: '{sec}'")

    # Extension-specific schema checks
    if ext == ".sproj":
        proj = doc.get("project")
        if isinstance(proj, dict):
            if not proj.get("name"):
                errors.append("project.name boş olamaz.")
            if not proj.get("entry_script"):
                errors.append("project.entry_script tanımlı olmalıdır.")
            mode = str(proj.get("mode", "")).lower()
            if mode not in VALID_PROJECT_MODES:
                errors.append(f"project.mode '2d', '3d' veya 'hybrid' olmalıdır (bulunan: {mode!r}).")
        elif "project" in doc:
            errors.append("project bölümü sözlük (dict) olmalıdır.")

        files = doc.get("files")
        if isinstance(files, dict):
            total_files = sum(len(v) for v in files.values() if isinstance(v, list))
            stats["managed_files"] = total_files
        elif "files" in doc:
            errors.append("files bölümü sözlük (dict) olmalıdır.")

        deps = doc.get("dependencies")
        if isinstance(deps, list):
            stats["dependencies"] = len(deps)
        elif "dependencies" in doc:
            errors.append("dependencies bölümü liste (list) olmalıdır.")

    elif ext == ".sreplay":
        sess = doc.get("session")
        if isinstance(sess, dict):
            hz = sess.get("tick_rate_hz", 0)
            if not isinstance(hz, (int, float)) or hz <= 0:
                errors.append("session.tick_rate_hz sıfırdan büyük sayı olmalıdır.")
        elif "session" in doc:
            errors.append("session bölümü sözlük (dict) olmalıdır.")

        frames = doc.get("frames")
        if isinstance(frames, list):
            last_tick = -1
            for idx, fr in enumerate(frames):
                if not isinstance(fr, dict):
                    errors.append(f"frames[{idx}] sözlük olmalıdır.")
                    break
                tick = fr.get("tick")
                dt = fr.get("dt", 0.0)
                if not isinstance(tick, int) or tick < 0:
                    errors.append(f"frames[{idx}].tick negatif olmayan tamsayı olmalıdır.")
                    break
                if tick < last_tick:
                    warnings.append(f"frames[{idx}].tick artan sırada değil ({tick} < {last_tick}).")
                last_tick = tick
                if not isinstance(dt, (int, float)) or dt < 0:
                    errors.append(f"frames[{idx}].dt >= 0 olmalıdır.")
                    break
            stats["frame_count"] = len(frames)
            stats["event_count"] = len(doc.get("events", [])) if isinstance(doc.get("events"), list) else 0
        elif "frames" in doc:
            errors.append("frames bölümü liste olmalıdır.")

    elif ext == ".sprof":
        samples = doc.get("samples")
        if isinstance(samples, list):
            for idx, s in enumerate(samples):
                if not isinstance(s, dict):
                    errors.append(f"samples[{idx}] sözlük olmalıdır.")
                    break
                if not isinstance(s.get("frame"), int) or not isinstance(s.get("frame_ms"), (int, float)):
                    errors.append(f"samples[{idx}] içinde sayısal 'frame' (int) ve 'frame_ms' alanları zorunludur.")
                    break
                if s["frame_ms"] < 0:
                    errors.append(f"samples[{idx}].frame_ms negatif olamaz.")
                    break
            stats["sample_count"] = len(samples)
        elif "samples" in doc:
            errors.append("samples bölümü liste olmalıdır.")
        summary = doc.get("summary")
        if isinstance(summary, dict):
            stats["avg_fps"] = summary.get("avg_fps", 0)
            stats["p95_frame_ms"] = summary.get("p95_frame_ms", 0)

    elif ext == ".strace":
        events = doc.get("events")
        if isinstance(events, list):
            for idx, ev in enumerate(events):
                if not isinstance(ev, dict):
                    errors.append(f"events[{idx}] sözlük olmalıdır.")
                    break
                if not ev.get("name"):
                    errors.append(f"events[{idx}].name boş olamaz.")
                    break
                ts = ev.get("ts_us", 0)
                if not isinstance(ts, (int, float)) or ts < 0:
                    errors.append(f"events[{idx}].ts_us >= 0 olmalıdır.")
                    break
                phase = ev.get("phase")
                if phase and str(phase) not in VALID_TRACE_PHASES:
                    warnings.append(f"events[{idx}].phase alışılmadık değer: {phase!r}")
            stats["trace_events"] = len(events)
        elif "events" in doc:
            errors.append("events bölümü liste olmalıdır.")

    elif ext == ".sdiag":
        hs = doc.get("health_score")
        if hs is not None and (not isinstance(hs, (int, float)) or hs < 0 or hs > 100):
            errors.append("health_score 0 ile 100 arasında olmalıdır.")
        diags = doc.get("diagnostics")
        if isinstance(diags, list):
            for idx, d in enumerate(diags):
                if not isinstance(d, dict):
                    errors.append(f"diagnostics[{idx}] sözlük olmalıdır.")
                    break
                if not d.get("code") or not d.get("message"):
                    errors.append(f"diagnostics[{idx}] içinde 'code' ve 'message' zorunludur.")
                    break
                sev = str(d.get("severity", "")).lower()
                if sev not in VALID_DIAG_SEVERITIES:
                    errors.append(f"diagnostics[{idx}].severity geçersiz: {sev!r}")
                    break
            stats["diagnostic_count"] = len(diags)
            stats["health_score"] = hs
        elif "diagnostics" in doc:
            errors.append("diagnostics bölümü liste olmalıdır.")

    elif ext == ".sbench":
        cases = doc.get("cases")
        if isinstance(cases, list):
            for idx, c in enumerate(cases):
                if not isinstance(c, dict):
                    errors.append(f"cases[{idx}] sözlük olmalıdır.")
                    break
                if not c.get("name"):
                    errors.append(f"cases[{idx}].name boş olamaz.")
                    break
                b_ms = c.get("baseline_ms")
                c_ms = c.get("candidate_ms")
                if not isinstance(b_ms, (int, float)) or b_ms <= 0 or not isinstance(c_ms, (int, float)) or c_ms <= 0:
                    errors.append(f"cases[{idx}] pozitif 'baseline_ms' ve 'candidate_ms' değerleri içermelidir.")
                    break
            stats["benchmark_cases"] = len(cases)
        elif "cases" in doc:
            errors.append("cases bölümü liste olmalıdır.")

    elif ext == ".sassert":
        rules = doc.get("rules")
        if isinstance(rules, list):
            seen_ids = set()
            for idx, r in enumerate(rules):
                if not isinstance(r, dict):
                    errors.append(f"rules[{idx}] sözlük olmalıdır.")
                    break
                rid = r.get("id")
                if not rid:
                    errors.append(f"rules[{idx}].id boş olamaz.")
                    break
                if rid in seen_ids:
                    errors.append(f"Tekrarlayan kural id: {rid!r}")
                seen_ids.add(rid)
                op = r.get("operator")
                if op not in VALID_ASSERT_OPERATORS:
                    errors.append(f"rules[{idx}].operator desteklenmiyor: {op!r}")
                if not r.get("target"):
                    errors.append(f"rules[{idx}].target belirtilmelidir.")
            stats["rule_count"] = len(rules)
        elif "rules" in doc:
            errors.append("rules bölümü liste olmalıdır.")

    elif ext == ".ssnap":
        snap = doc.get("snapshot")
        if isinstance(snap, dict) and not snap.get("snapshot_id"):
            errors.append("snapshot.snapshot_id boş olamaz.")
        rt = doc.get("runtime_state")
        if isinstance(rt, dict):
            tick = rt.get("tick", 0)
            if not isinstance(tick, int) or tick < 0:
                errors.append("runtime_state.tick >= 0 tamsayı olmalıdır.")
            if not isinstance(rt.get("entities"), list):
                errors.append("runtime_state.entities liste olmalıdır.")
            if not isinstance(rt.get("globals"), dict):
                errors.append("runtime_state.globals sözlük olmalıdır.")
            stats["entity_count"] = len(rt.get("entities", [])) if isinstance(rt.get("entities"), list) else 0
            stats["tick"] = tick
        elif "runtime_state" in doc:
            errors.append("runtime_state bölümü sözlük olmalıdır.")

    return ValidationResult(
        valid=len(errors) == 0,
        extension=ext,
        format_name=fmt_name,
        errors=errors,
        warnings=warnings,
        stats=stats,
    )


# ---------------------------------------------------------------------------
# Large-File Chunked Binary Container (`SURABIN1`) + JSON Unified I/O
# ---------------------------------------------------------------------------

def is_binary_sura_bytes(raw: bytes) -> bool:
    """Return True if raw bytes start with the SURABIN1 binary container magic."""
    return len(raw) >= len(SURABIN_MAGIC) and raw[: len(SURABIN_MAGIC)] == SURABIN_MAGIC


def is_binary_sura_file(path: str) -> bool:
    """Inspect file header bytes to determine whether it is SURABIN1 binary."""
    with open(path, "rb") as f:
        magic = f.read(len(SURABIN_MAGIC))
    return magic == SURABIN_MAGIC


def encode_sura_binary(
    doc: Dict[str, Any],
    extension: Optional[str] = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    compress_level: int = 6,
) -> bytes:
    """
    Serialize any Sura document into the large-file `SURABIN1` chunked binary container:
      [SURABIN1: 8B]
      [container_ver: uint16][flags: uint16][header_len: uint32]
      [header_json UTF-8 bytes]
      [chunk_count: uint32]
      Repeat chunk_count times:
        [raw_len: uint32][comp_len: uint32][crc32: uint32][zlib_bytes]
    """
    ext = normalize_extension(extension or str(doc.get("extension") or ""))
    if not ext or ext not in FORMAT_REGISTRY:
        raise ValueError(f"İkili kodlama için geçerli uzantı gerekli: {ext!r}")

    payload_bytes = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    payload_sha256 = hashlib.sha256(payload_bytes).hexdigest()
    eff_chunk_size = max(4096, int(chunk_size))

    chunks: List[Tuple[int, int, int, bytes]] = []
    if len(payload_bytes) == 0:
        comp = zlib.compress(b"{}", level=compress_level)
        chunks.append((2, len(comp), zlib.crc32(b"{}") & 0xFFFFFFFF, comp))
    else:
        for offset in range(0, len(payload_bytes), eff_chunk_size):
            raw_chunk = payload_bytes[offset : offset + eff_chunk_size]
            comp_chunk = zlib.compress(raw_chunk, level=compress_level)
            crc = zlib.crc32(raw_chunk) & 0xFFFFFFFF
            chunks.append((len(raw_chunk), len(comp_chunk), crc, comp_chunk))

    header_obj = {
        **build_common_header(
            ext,
            format_version=str(doc.get("format_version") or FORMAT_VERSION),
            engine_version=str(doc.get("engine_version") or ENGINE_VERSION),
        ),
        "container": "SURABIN1",
        "encoding": "binary+zlib-chunked",
        "chunk_size": eff_chunk_size,
        "chunk_count": len(chunks),
        "uncompressed_size": len(payload_bytes),
        "payload_sha256": payload_sha256,
    }
    header_bytes = json.dumps(header_obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    out = io.BytesIO()
    out.write(SURABIN_MAGIC)
    flags = FLAG_COMPRESSED | FLAG_CHUNKED | FLAG_CHECKSUM
    out.write(struct.pack("<HHI", SURABIN_CONTAINER_VERSION, flags, len(header_bytes)))
    out.write(header_bytes)
    out.write(struct.pack("<I", len(chunks)))
    for raw_len, comp_len, crc, comp_data in chunks:
        out.write(struct.pack("<III", raw_len, comp_len, crc))
        out.write(comp_data)
    return out.getvalue()


def inspect_binary_header(raw_or_path: Union[bytes, str]) -> Dict[str, Any]:
    """Read only the SURABIN1 header metadata without decompressing large payload chunks."""
    if isinstance(raw_or_path, str):
        with open(raw_or_path, "rb") as f:
            magic = f.read(len(SURABIN_MAGIC))
            if magic != SURABIN_MAGIC:
                raise ValueError("Geçerli bir SURABIN1 ikili dosyası değil.")
            ver, flags, header_len = struct.unpack("<HHI", f.read(8))
            header_bytes = f.read(header_len)
    else:
        if not is_binary_sura_bytes(raw_or_path):
            raise ValueError("Geçerli bir SURABIN1 ikili verisi değil.")
        ver, flags, header_len = struct.unpack("<HHI", raw_or_path[8:16])
        header_bytes = raw_or_path[16 : 16 + header_len]

    header = json.loads(header_bytes.decode("utf-8"))
    header["_container_version"] = ver
    header["_flags"] = flags
    return header


def decode_sura_binary(raw: bytes) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Decode a SURABIN1 binary container, verifying per-chunk CRC32 and SHA-256."""
    if not is_binary_sura_bytes(raw):
        raise ValueError("SURABIN1 sihirli başlığı bulunamadı.")

    pos = len(SURABIN_MAGIC)
    ver, flags, header_len = struct.unpack("<HHI", raw[pos : pos + 8])
    pos += 8
    if ver != SURABIN_CONTAINER_VERSION:
        raise ValueError(f"Desteklenmeyen SURABIN sürümü: {ver}")

    header = json.loads(raw[pos : pos + header_len].decode("utf-8"))
    pos += header_len

    (chunk_count,) = struct.unpack("<I", raw[pos : pos + 4])
    pos += 4

    decompressed = io.BytesIO()
    for idx in range(chunk_count):
        raw_len, comp_len, expected_crc = struct.unpack("<III", raw[pos : pos + 12])
        pos += 12
        comp_chunk = raw[pos : pos + comp_len]
        pos += comp_len
        raw_chunk = zlib.decompress(comp_chunk) if (flags & FLAG_COMPRESSED) else comp_chunk
        if len(raw_chunk) != raw_len:
            raise ValueError(f"Bozuk parça boyutu (parça {idx}): beklenen {raw_len}, okunan {len(raw_chunk)}")
        if flags & FLAG_CHECKSUM:
            actual_crc = zlib.crc32(raw_chunk) & 0xFFFFFFFF
            if actual_crc != expected_crc:
                raise ValueError(f"CRC32 bütünlük hatası (parça {idx}).")
        decompressed.write(raw_chunk)

    payload_bytes = decompressed.getvalue()
    expected_sha = header.get("payload_sha256")
    if expected_sha:
        actual_sha = hashlib.sha256(payload_bytes).hexdigest()
        if actual_sha != expected_sha:
            raise ValueError("SURABIN1 SHA-256 bütünlük doğrulaması başarısız oldu.")

    doc = json.loads(payload_bytes.decode("utf-8"))
    return doc, header


def save_sura_file(
    path: str,
    doc: Dict[str, Any],
    binary: Optional[bool] = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    exclusive: Optional[bool] = None,
    passcode: str = "",
) -> Dict[str, Any]:
    """
    Save a Sura Ecosystem document cleanly as UTF-8 JSON or SURABIN1 binary,
    optionally wrapped in Sura Script's program-exclusive `SURAEXCL1:` encrypted container.
    If `exclusive is None`, preserves/enables exclusive sealing automatically when inside an
    exclusive project or overwriting a `SURAEXCL1:` file.
    """
    abs_path = os.path.abspath(path)
    ext = normalize_extension(abs_path) or normalize_extension(str(doc.get("extension") or ""))
    if ext in FORMAT_REGISTRY:
        doc = ensure_common_header(doc, ext)

    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    json_bytes = json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8")

    use_bin = binary
    if use_bin is None:
        use_bin = (ext in BINARY_PREFERRED_EXTENSIONS and len(json_bytes) >= 512 * 1024)

    if use_bin:
        inner_bytes = encode_sura_binary(doc, extension=ext, chunk_size=chunk_size)
        base_encoding = "SURABIN1"
    else:
        inner_bytes = json_bytes
        base_encoding = "JSON"

    use_exclusive = exclusive
    if use_exclusive is None:
        if os.path.isfile(abs_path) and is_exclusive_file(abs_path):
            use_exclusive = True
        else:
            proj_root = find_project_root(abs_path)
            use_exclusive = bool(proj_root and os.path.isfile(os.path.join(proj_root, EXCLUSIVE_LOCK_FILENAME)))

    if use_exclusive:
        out_bytes = seal_exclusive_bytes(inner_bytes, passcode=passcode)
        encoding = f"SURAEXCL1+{base_encoding}"
    else:
        out_bytes = inner_bytes
        encoding = base_encoding

    with open(abs_path, "wb") as f:
        f.write(out_bytes)

    return {
        "path": abs_path,
        "extension": ext,
        "encoding": encoding,
        "exclusive": bool(use_exclusive),
        "bytes_written": len(out_bytes),
        "json_bytes": len(json_bytes),
        "sha256": hashlib.sha256(out_bytes).hexdigest(),
    }


def _derive_exclusive_key(passcode: str = "") -> str:
    if passcode:
        return hashlib.sha256(f"{_EXCLUSIVE_PROGRAM_KEY}:{passcode}".encode("utf-8")).hexdigest()
    return hashlib.sha256(_EXCLUSIVE_PROGRAM_KEY.encode("utf-8")).hexdigest()


def is_exclusive_bytes(raw: bytes) -> bool:
    """Return True if bytes start with Sura Script's exclusive program lock container."""
    return len(raw) >= len(SURAEXCL_MAGIC) and raw[: len(SURAEXCL_MAGIC)] == SURAEXCL_MAGIC


def is_exclusive_file(path: str) -> bool:
    """Check whether file on disk is sealed with `SURAEXCL1:`."""
    try:
        with open(path, "rb") as f:
            head = f.read(len(SURAEXCL_MAGIC))
        return head == SURAEXCL_MAGIC
    except OSError:
        return False


def seal_exclusive_bytes(raw: bytes, passcode: str = "") -> bytes:
    """Encrypt & authenticate raw bytes so external IDEs/tools cannot parse or edit them."""
    from surascript.engine.security import ProjectSecurity
    key = _derive_exclusive_key(passcode=passcode)
    encrypted = ProjectSecurity.encrypt_data(raw, key)
    return SURAEXCL_MAGIC + encrypted


def unseal_exclusive_bytes(blob: bytes, passcode: str = "") -> bytes:
    """Authenticate & decrypt `SURAEXCL1:` bytes inside Sura Script runtime/tools."""
    if not is_exclusive_bytes(blob):
        return blob
    from surascript.security_shield.ide_guard import assert_authorized_sura_environment
    assert_authorized_sura_environment(project_dir=None, check_windows=False)
    from surascript.engine.security import ProjectSecurity
    payload = blob[len(SURAEXCL_MAGIC) :]
    keys = [_derive_exclusive_key(passcode=passcode)]
    if passcode:
        keys.append(_derive_exclusive_key(passcode=""))
    last_err: Optional[Exception] = None
    for k in keys:
        try:
            return ProjectSecurity.decrypt_data(payload, k)
        except Exception as exc:
            last_err = exc
    raise SuraProjectIntegrityError(
        f"Dosya Sura Script özel kilidiyle çözülemedi veya değiştirilmiş: {last_err}"
    )


def write_sura_script_text(
    path: str,
    code: str,
    exclusive: bool = True,
    passcode: str = "",
) -> Dict[str, Any]:
    """Write a `.ss` script, optionally sealing it in `SURAEXCL1:` so external IDEs cannot read/open it."""
    abs_path = os.path.abspath(path)
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    raw = str(code).encode("utf-8")
    out_bytes = seal_exclusive_bytes(raw, passcode=passcode) if exclusive else raw
    with open(abs_path, "wb") as f:
        f.write(out_bytes)
    return {
        "path": abs_path,
        "exclusive": bool(exclusive),
        "bytes_written": len(out_bytes),
    }


def read_sura_script_text(path: str, passcode: str = "", game_name: str = "") -> str:
    """Read `.ss` script text, transparently unsealing `SURAEXCL1:` or `SURADRM:` inside Sura Script."""
    abs_path = os.path.abspath(path)
    with open(abs_path, "rb") as f:
        raw_data = f.read()

    if is_exclusive_bytes(raw_data):
        return unseal_exclusive_bytes(raw_data, passcode=passcode).decode("utf-8")

    if raw_data.startswith(b"SURADRM:"):
        from surascript.engine.security import ProjectSecurity
        gn = game_name
        if not gn:
            base = os.path.basename(abs_path)
            for ext in (".ss.vault", ".vault", ".ss"):
                if base.lower().endswith(ext):
                    base = base[: -len(ext)]
                    break
            gn = base
        try:
            return ProjectSecurity.unseal_script(raw_data, gn, passcode)
        except Exception:
            if passcode:
                return ProjectSecurity.decrypt_data(raw_data, passcode).decode("utf-8", errors="replace")
            raise

    return raw_data.decode("utf-8", errors="replace")


def load_sura_file(path: str, passcode: str = "") -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Load any Sura Ecosystem file (auto-detecting `SURAEXCL1:`, `SURABIN1` binary, and UTF-8 JSON).
    Returns `(document_dict, file_metadata)`.
    """
    abs_path = os.path.abspath(path)
    with open(abs_path, "rb") as f:
        disk_raw = f.read()

    exclusive = is_exclusive_bytes(disk_raw)
    raw = unseal_exclusive_bytes(disk_raw, passcode=passcode) if exclusive else disk_raw

    ext = normalize_extension(abs_path)
    if is_binary_sura_bytes(raw):
        doc, container_hdr = decode_sura_binary(raw)
        enc_label = "SURAEXCL1+SURABIN1" if exclusive else "SURABIN1"
        meta = {
            "path": abs_path,
            "extension": normalize_extension(doc.get("extension") or ext),
            "encoding": enc_label,
            "exclusive": exclusive,
            "file_size": len(disk_raw),
            "uncompressed_size": container_hdr.get("uncompressed_size", 0),
            "chunk_count": container_hdr.get("chunk_count", 1),
            "sha256": hashlib.sha256(disk_raw).hexdigest(),
        }
    else:
        doc = json.loads(raw.decode("utf-8"))
        enc_label = "SURAEXCL1+JSON" if exclusive else "JSON"
        meta = {
            "path": abs_path,
            "extension": normalize_extension((doc.get("extension") if isinstance(doc, dict) else "") or ext),
            "encoding": enc_label,
            "exclusive": exclusive,
            "file_size": len(disk_raw),
            "uncompressed_size": len(raw),
            "chunk_count": 1,
            "sha256": hashlib.sha256(disk_raw).hexdigest(),
        }
    return doc, meta


def convert_sura_storage(
    source_path: str,
    target_path: Optional[str] = None,
    to_binary: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    Convert an existing Sura file between JSON and SURABIN1 binary container (or
    auto-toggle if `to_binary is None`).
    """
    doc, meta = load_sura_file(source_path)
    dst = os.path.abspath(target_path or source_path)
    target_bin = (meta["encoding"] != "SURABIN1") if to_binary is None else bool(to_binary)
    result = save_sura_file(dst, doc, binary=target_bin)
    result["source_encoding"] = meta["encoding"]
    result["source_bytes"] = meta["file_size"]
    return result


# ---------------------------------------------------------------------------
# Ecosystem Intelligence: Project Scanner, Snapshot Capture & Assertions
# ---------------------------------------------------------------------------

def scan_project_to_sproj(project_dir: str) -> Dict[str, Any]:
    """Scan an existing SuraScript project folder (e.g. `projects/araba`) into a `.sproj` doc."""
    root = os.path.abspath(project_dir)
    proj_name = os.path.basename(root)
    mode = "3d"
    entry = "main.ss"
    desc = f"{proj_name} projesi"

    legacy_json = os.path.join(root, "project.json")
    if os.path.isfile(legacy_json):
        try:
            with open(legacy_json, "r", encoding="utf-8") as f:
                pj = json.load(f)
            proj_name = pj.get("name") or proj_name
            raw_mode = str(pj.get("engine_mode") or pj.get("mode") or "3d").lower()
            mode = raw_mode if raw_mode in VALID_PROJECT_MODES else ("2d" if "2d" in raw_mode else "3d")
            entry = pj.get("entry") or pj.get("entry_script") or entry
            desc = pj.get("description") or desc
        except Exception:
            pass

    scripts: List[str] = []
    assets: List[str] = []
    behavior_trees: List[str] = []
    scenes: List[str] = []

    for cur, _, files in os.walk(root):
        for fn in sorted(files):
            full = os.path.join(cur, fn)
            rel = os.path.relpath(full, root).replace("\\", "/")
            low = fn.lower()
            if low.endswith(".ss"):
                scripts.append(rel)
            elif low.endswith((".sart", ".behavior.json")):
                behavior_trees.append(rel)
            elif low.endswith((".scene.json", ".map.json")) or "maps/" in rel:
                scenes.append(rel)
            elif low != "project.json" and not low.endswith(".sproj"):
                assets.append(rel)

    doc = create_template_document(".sproj", name=proj_name, engine_mode=mode)
    doc["project"]["entry_script"] = entry
    doc["project"]["description"] = desc
    doc["files"] = {
        "scripts": scripts or ["main.ss"],
        "assets": assets,
        "behavior_trees": behavior_trees,
        "scenes": scenes,
    }
    return doc


def capture_project_snapshot(project_dir: str, label: str = "Workspace Snapshot") -> Dict[str, Any]:
    """Create a `.ssnap` snapshot capturing file checksums and metadata of `project_dir`."""
    root = os.path.abspath(project_dir)
    checksums: Dict[str, str] = {}
    scripts: List[str] = []
    for cur, _, files in os.walk(root):
        for fn in sorted(files):
            full = os.path.join(cur, fn)
            rel = os.path.relpath(full, root).replace("\\", "/")
            try:
                with open(full, "rb") as f:
                    checksums[rel] = hashlib.sha256(f.read()).hexdigest()[:16]
            except OSError:
                continue
            if rel.lower().endswith(".ss"):
                scripts.append(rel)

    doc = create_template_document(".ssnap", name=os.path.basename(root))
    doc["snapshot"]["label"] = label
    doc["snapshot"]["trigger"] = "manual"
    doc["project_state"] = {
        "files_count": len(checksums),
        "open_scripts": scripts[:10],
        "checksums": checksums,
    }
    doc["snapshot"]["state_hash"] = compute_dict_sha256(
        {"runtime_state": doc["runtime_state"], "project_state": doc["project_state"]}
    )
    return doc


def _resolve_dotted_path(obj: Any, dotted_path: str) -> Tuple[bool, Any]:
    cur = obj
    for part in str(dotted_path).split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return False, None
    return True, cur


def evaluate_assertions(assert_doc: Dict[str, Any], target_doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate `.sassert` rules against a target Sura document (such as `.sproj`, `.sprof`, `.sdiag`).
    Returns detailed pass/fail per rule and updates `assert_doc["last_run"]`.
    """
    rules = assert_doc.get("rules", []) if isinstance(assert_doc, dict) else []
    results: List[Dict[str, Any]] = []
    passed = 0
    failed = 0

    for rule in rules:
        if not isinstance(rule, dict) or rule.get("enabled", True) is False:
            continue
        rid = str(rule.get("id", "RULE"))
        target = str(rule.get("target", ""))
        op = str(rule.get("operator", "exists"))
        expected = rule.get("expected")
        found, actual = _resolve_dotted_path(target_doc, target)

        ok = False
        try:
            if op == "exists":
                ok = found is bool(expected if expected is not None else True)
            elif op == "not_empty":
                ok = found and bool(actual)
            elif not found:
                ok = False
            elif op == "==":
                ok = actual == expected
            elif op == "!=":
                ok = actual != expected
            elif op == "<":
                ok = float(actual) < float(expected)
            elif op == "<=":
                ok = float(actual) <= float(expected)
            elif op == ">":
                ok = float(actual) > float(expected)
            elif op == ">=":
                ok = float(actual) >= float(expected)
            elif op == "contains":
                ok = expected in actual
            elif op == "not_contains":
                ok = expected not in actual
            elif op == "matches":
                ok = re.search(str(expected), str(actual)) is not None
            elif op == "type_is":
                ok = type(actual).__name__ == str(expected)
        except Exception:
            ok = False

        if ok:
            passed += 1
        else:
            failed += 1

        results.append({
            "id": rid,
            "target": target,
            "operator": op,
            "expected": expected,
            "actual": actual if found else "<MISSING>",
            "passed": ok,
            "severity": rule.get("severity", "error"),
            "description": rule.get("description", ""),
        })

    summary = {"passed": passed, "failed": failed, "total": passed + failed, "all_passed": failed == 0, "results": results}
    if isinstance(assert_doc, dict):
        assert_doc["last_run"] = summary
    return summary


def find_project_root(target_path: str) -> Optional[str]:
    """
    Locate the enclosing Sura project directory (containing `.sura_exclusive.lock`, `*.sproj`,
    or `project.json`). Returns None for standalone example scripts without project markers.
    """
    cur = os.path.abspath(target_path)
    if os.path.isfile(cur):
        cur = os.path.dirname(cur)

    for _ in range(5):
        if not cur or not os.path.isdir(cur):
            break
        base = os.path.basename(cur).lower()
        # Never treat top-level container folders as an individual project
        if base in ("projects", "examples", "surascript_project"):
            break
        try:
            entries = os.listdir(cur)
        except OSError:
            break
        if (
            EXCLUSIVE_LOCK_FILENAME in entries
            or "project.json" in entries
            or any(fn.lower().endswith(".sproj") for fn in entries)
        ):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return None


def _write_external_ide_lockout_files(project_dir: str, project_name: str, slug: str) -> None:
    """Create Sura-exclusive lock metadata and external-IDE lockout configuration."""
    lock_doc = {
        **build_common_header(".sproj"),
        "lock_type": "SURA_EXCLUSIVE_PROJECT",
        "allowed_program": ENGINE_NAME,
        "external_ide_blocked": True,
        "project_name": project_name,
        "slug": slug,
        "required_formats": list(REQUIRED_PROJECT_FORMATS),
        "locked_at": _now_iso(),
    }
    with open(os.path.join(project_dir, EXCLUSIVE_LOCK_FILENAME), "wb") as f:
        f.write(seal_exclusive_bytes(json.dumps(lock_doc, ensure_ascii=False, indent=2).encode("utf-8")))

    from surascript.security_shield.ide_guard import write_ide_lockout_manifests
    write_ide_lockout_manifests(project_dir, project_name, REQUIRED_PROJECT_FORMATS)


def provision_project_ecosystem_files(
    project_dir: str,
    name: Optional[str] = None,
    engine_mode: str = "3d",
    entry_script: str = "main.ss",
    exclusive: bool = True,
    seal_scripts: bool = True,
    overwrite_existing: bool = False,
    passcode: str = "",
) -> Dict[str, str]:
    """
    Ensure ALL 8 official Sura Ecosystem format files (`.sproj`, `.sreplay`, `.sprof`,
    `.strace`, `.sdiag`, `.sbench`, `.sassert`, `.ssnap`) exist inside `project_dir`
    for BOTH 2D and 3D projects.

    When `exclusive=True`, seals all 8 ecosystem files (and `entry_script` when
    `seal_scripts=True`) using `SURAEXCL1:` + `SURABIN1`, preventing other IDEs or
    external editors from opening/parsing the project.
    """
    root = os.path.abspath(project_dir)
    os.makedirs(root, exist_ok=True)
    raw_name = name or os.path.basename(root) or "SuraProject"
    slug = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in raw_name.lower()).strip("_") or "project"
    mode = engine_mode.lower() if str(engine_mode).lower() in VALID_PROJECT_MODES else "3d"

    if exclusive:
        _write_external_ide_lockout_files(root, raw_name, slug)

    # Optionally seal entry script & extra .ss scripts inside project
    if exclusive and seal_scripts:
        entry_abs = os.path.join(root, entry_script)
        if os.path.isfile(entry_abs) and not is_exclusive_file(entry_abs) and not entry_abs.endswith(".vault"):
            with open(entry_abs, "r", encoding="utf-8", errors="replace") as sf:
                code_txt = sf.read()
            write_sura_script_text(entry_abs, code_txt, exclusive=True, passcode=passcode)

    created_paths: Dict[str, str] = {}
    existing_by_ext: Dict[str, str] = {}
    for fn in os.listdir(root):
        ext = os.path.splitext(fn)[1].lower()
        if ext in FORMAT_REGISTRY and ext not in existing_by_ext:
            existing_by_ext[ext] = os.path.join(root, fn)

    # 1. Create the 7 non-.ssnap/.sproj or core formats cleanly first, then .sproj & .ssnap
    order = (".sreplay", ".sprof", ".strace", ".sdiag", ".sbench", ".sassert", ".sproj", ".ssnap")
    for ext in order:
        if not overwrite_existing and ext in existing_by_ext:
            created_paths[ext] = existing_by_ext[ext]
            continue

        target_path = os.path.join(root, f"{slug}{ext}")
        if ext == ".sproj":
            doc = scan_project_to_sproj(root)
            doc["project"]["name"] = raw_name
            doc["project"]["mode"] = mode
            doc["project"]["entry_script"] = entry_script
            doc["project"]["exclusive_lock"] = bool(exclusive)
            doc["project"]["allowed_program"] = ENGINE_NAME
            doc["project"]["required_formats"] = list(REQUIRED_PROJECT_FORMATS)
        elif ext == ".ssnap":
            doc = capture_project_snapshot(root, label=f"{raw_name} Initial Snapshot")
            doc["runtime_state"]["mode"] = mode
        else:
            doc = create_template_document(ext, name=raw_name, engine_mode=mode)
            if ext == ".sassert":
                doc["rules"].append({
                    "id": "RULE_EXCLUSIVE_PROGRAM",
                    "description": "Proje yalnızca Sura Script tarafından açılabilir olmalıdır.",
                    "target": "project.allowed_program",
                    "operator": "==",
                    "expected": ENGINE_NAME,
                    "severity": "error",
                    "enabled": True,
                })

        use_bin = ext in BINARY_PREFERRED_EXTENSIONS
        res = save_sura_file(target_path, doc, binary=use_bin, exclusive=exclusive, passcode=passcode)
        created_paths[ext] = res["path"]

    return created_paths


def verify_project_ecosystem_integrity(
    project_dir: str,
    raise_on_error: bool = False,
    passcode: str = "",
) -> Dict[str, Any]:
    """
    Strictly verify that ALL 8 required Sura Ecosystem format files exist inside `project_dir`
    and are structurally & cryptographically valid.
    If EVEN ONE of the 8 formats is missing or invalid, marks `valid=False` and (when
    `raise_on_error=True`) raises `SuraProjectIntegrityError` so the project cannot run.
    """
    root = os.path.abspath(project_dir)
    missing: List[str] = []
    invalid: List[str] = []
    present: Dict[str, str] = {}

    if not os.path.isdir(root):
        msg = f"Proje klasörü bulunamadı: {root}"
        if raise_on_error:
            raise SuraProjectIntegrityError(msg)
        return {
            "valid": False,
            "project_dir": root,
            "missing_formats": list(REQUIRED_PROJECT_FORMATS),
            "invalid_formats": [],
            "present_formats": {},
            "exclusive_locked": False,
            "error_message": msg,
        }

    # Discover files per extension directly in project root (or 1 level deep)
    found_by_ext: Dict[str, List[str]] = {ext: [] for ext in REQUIRED_PROJECT_FORMATS}
    for fn in sorted(os.listdir(root)):
        full = os.path.join(root, fn)
        if os.path.isfile(full):
            ext = os.path.splitext(fn)[1].lower()
            if ext in found_by_ext:
                found_by_ext[ext].append(full)

    # Also verify exclusive lock file integrity and enforce External IDE lockout
    lock_path = os.path.join(root, EXCLUSIVE_LOCK_FILENAME)
    exclusive_locked = os.path.isfile(lock_path)
    if exclusive_locked:
        from surascript.security_shield.ide_guard import (
            SuraExternalIDEBlockedError,
            assert_authorized_sura_environment,
        )
        try:
            assert_authorized_sura_environment(project_dir=root, check_windows=True)
        except SuraExternalIDEBlockedError as exc:
            if raise_on_error:
                raise
            invalid.append(str(exc))
        try:
            with open(lock_path, "rb") as lf:
                raw_lock = lf.read()
            unseal_exclusive_bytes(raw_lock, passcode=passcode)
        except Exception as exc:
            invalid.append(f"{EXCLUSIVE_LOCK_FILENAME} ({exc})")

    for ext in REQUIRED_PROJECT_FORMATS:
        cands = found_by_ext.get(ext, [])
        if not cands:
            missing.append(ext)
            continue
        target_file = cands[0]
        try:
            doc, _meta = load_sura_file(target_file, passcode=passcode)
            val = validate_document(doc, expected_extension=ext)
            if not val.valid:
                invalid.append(f"{ext} ({'; '.join(val.errors)})")
            else:
                present[ext] = target_file
        except Exception as exc:
            invalid.append(f"{ext} ({exc})")

    valid = (len(missing) == 0) and (len(invalid) == 0)
    parts: List[str] = []
    if missing:
        parts.append(f"Eksik zorunlu Sura formatları ({len(missing)}/8): {', '.join(missing)}")
    if invalid:
        parts.append(f"Bozuk/geçersiz format dosyaları: {', '.join(invalid)}")
    error_message = (
        " | ".join(parts)
        + " — Proje çalıştırılamaz ve açılamaz!"
    ) if not valid else ""

    if not valid and raise_on_error:
        raise SuraProjectIntegrityError(error_message)

    return {
        "valid": valid,
        "project_dir": root,
        "missing_formats": missing,
        "invalid_formats": invalid,
        "present_formats": present,
        "exclusive_locked": exclusive_locked,
        "error_message": error_message,
    }


def scan_sura_directory(root_dir: str) -> List[Dict[str, Any]]:
    """Scan a directory recursively for Sura Ecosystem files (.ss, .sart, and the 8 registry formats)."""
    target = os.path.abspath(root_dir)
    if not os.path.isdir(target):
        return []
    supported = set(FORMAT_REGISTRY.keys()) | {".ss", ".sart"}
    found: List[Dict[str, Any]] = []
    for cur, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if d not in {"__pycache__", ".git", "node_modules", "dist"}]
        for fn in sorted(files):
            ext = os.path.splitext(fn)[1].lower()
            if ext not in supported:
                continue
            full = os.path.join(cur, fn)
            rel = os.path.relpath(full, target).replace("\\", "/")
            try:
                size = os.path.getsize(full)
                is_excl = is_exclusive_file(full)
                if is_excl:
                    enc = "SURAEXCL1"
                elif ext in FORMAT_REGISTRY and is_binary_sura_file(full):
                    enc = "SURABIN1"
                elif ext == ".ss":
                    enc = "TEXT"
                else:
                    enc = "JSON"
            except OSError:
                size = 0
                enc = "UNKNOWN"
            spec = FORMAT_REGISTRY.get(ext)
            found.append({
                "name": fn,
                "rel_path": rel,
                "path": full,
                "extension": ext,
                "official_name": spec.official_name if spec else ("SuraScript Source" if ext == ".ss" else "Sura Behavior Tree"),
                "category": spec.category if spec else "DEVELOPMENT",
                "studio": spec.studio_name if spec else "Code / Behavior Studio",
                "encoding": enc,
                "size_bytes": size,
            })
    return found


__all__ = [
    "FORMAT_VERSION",
    "ENGINE_NAME",
    "ENGINE_VERSION",
    "SURABIN_MAGIC",
    "SURAEXCL_MAGIC",
    "EXCLUSIVE_LOCK_FILENAME",
    "FORMAT_REGISTRY",
    "REQUIRED_PROJECT_FORMATS",
    "ECOSYSTEM_TREE",
    "BINARY_PREFERRED_EXTENSIONS",
    "SuraFormatSpec",
    "ValidationResult",
    "SuraProjectIntegrityError",
    "normalize_extension",
    "get_format_spec",
    "list_registered_formats",
    "get_ecosystem_tree",
    "build_common_header",
    "create_template_document",
    "compute_dict_sha256",
    "compute_profiler_summary",
    "count_diagnostic_severities",
    "compute_diagnostics_health",
    "compute_benchmark_comparison",
    "validate_common_header",
    "ensure_common_header",
    "validate_document",
    "is_binary_sura_bytes",
    "is_binary_sura_file",
    "is_exclusive_bytes",
    "is_exclusive_file",
    "seal_exclusive_bytes",
    "unseal_exclusive_bytes",
    "read_sura_script_text",
    "write_sura_script_text",
    "encode_sura_binary",
    "inspect_binary_header",
    "decode_sura_binary",
    "save_sura_file",
    "load_sura_file",
    "convert_sura_storage",
    "scan_project_to_sproj",
    "capture_project_snapshot",
    "evaluate_assertions",
    "find_project_root",
    "provision_project_ecosystem_files",
    "verify_project_ecosystem_integrity",
    "scan_sura_directory",
]
