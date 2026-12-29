"""
SART — Sura Artificial Runtime Tree (.sart / .sartc.json)
Core editable behavior & AI ecosystem format for SuraScript.

Sections encapsulated by every editable `.sart` project file:
  1. visual_tree            - Node positions, parent/children graph, zoom/pan, comments
  2. npc_behaviors          - NPC & enemy behavior role bindings and profiles
  3. map_interactions       - World triggers, region/tile anchors, waypoints, interactables
  4. conditions_and_events  - Declarative event listeners & condition triggers
  5. animation_movement     - State -> animation clips & locomotion/navmesh parameters
  6. variables_and_params   - Blackboard schema, defaults, and editable parameters
  7. compatibility          - SuraScript engine min/recommended versions & target runtimes
  8. version_info           - Format version, UUID, author, dependencies

During EXE / APK / Linux packaging and runtime execution, `SartCompiler` validates
and compiles `.sart` files into compact executable runtime bundles (`*.sartc.json`
and `sart_bundle.json`) directly consumable by `BehaviorTree.from_dict`.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from surascript.version import CURRENT_VERSION
from surascript.engine.sura_logger import sura_logger

SART_FORMAT_VERSION = "1.0.0"
SART_MAGIC = "SURA-SART-RUNTIME-v1"
SART_EXTENSION = ".sart"


@dataclass
class SartDocument:
    """Editable SART project document holding all 8 ecosystem sections."""

    name: str = "NewBehaviorTree"
    tree_id: str = field(default_factory=lambda: f"sart_{uuid.uuid4().hex[:10]}")
    # 1. Visual behavior tree data
    visual_tree: Dict[str, Any] = field(default_factory=lambda: {
        "nodes": [],
        "viewport": {"zoom": 1.0, "pan": [80.0, 60.0]},
        "comments": [],
    })
    # 2. NPC & enemy behaviors
    npc_behaviors: List[Dict[str, Any]] = field(default_factory=list)
    # 3. Map interactions
    map_interactions: Dict[str, Any] = field(default_factory=lambda: {
        "triggers": [],
        "waypoints": [],
        "region_anchors": [],
        "interactables": [],
    })
    # 4. Conditions & events
    conditions_and_events: Dict[str, Any] = field(default_factory=lambda: {
        "events": [],
        "global_conditions": [],
    })
    # 5. Animation & movement bindings
    animation_movement: Dict[str, Any] = field(default_factory=lambda: {
        "walk_speed": 4.0,
        "run_speed": 7.5,
        "turn_speed_deg": 180.0,
        "use_navmesh": True,
        "clips": {"idle": "idle", "move": "walk", "attack": "attack", "flee": "run"},
    })
    # 6. Variables & parameters
    variables_and_params: Dict[str, Any] = field(default_factory=lambda: {
        "blackboard": {},
        "exposed_params": {},
    })
    # 7. SuraScript compatibility info
    compatibility: Dict[str, Any] = field(default_factory=lambda: {
        "engine": "SuraScript",
        "min_version": "2026.01",
        "recommended_version": CURRENT_VERSION,
        "targets": ["2d", "3d", "hybrid", "windows", "linux", "android"],
    })
    # 8. Version & dependency info
    version_info: Dict[str, Any] = field(default_factory=lambda: {
        "magic": SART_MAGIC,
        "format": "SART",
        "schema_version": SART_FORMAT_VERSION,
        "tree_version": "1.0.0",
        "dependencies": ["sura_npc3d", "sura_world_framework"],
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    })

    def to_dict(self) -> Dict[str, Any]:
        self.version_info["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        return {
            "magic": SART_MAGIC,
            "name": self.name,
            "tree_id": self.tree_id,
            "visual_tree": self.visual_tree,
            "npc_behaviors": self.npc_behaviors,
            "map_interactions": self.map_interactions,
            "conditions_and_events": self.conditions_and_events,
            "animation_movement": self.animation_movement,
            "variables_and_params": self.variables_and_params,
            "compatibility": self.compatibility,
            "version_info": self.version_info,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SartDocument":
        # Gracefully upgrade legacy .behavior.json dicts to full 8-section SART
        if "visual_tree" not in data and "nodes" in data:
            doc = cls(name=data.get("tree_name") or data.get("name", "ImportedTree"))
            doc.visual_tree = {
                "nodes": list(data.get("nodes", [])),
                "viewport": {"zoom": 1.0, "pan": [80.0, 60.0]},
                "comments": [],
            }
            if isinstance(data.get("blackboard"), dict):
                doc.variables_and_params["blackboard"] = dict(data["blackboard"])
            if data.get("character_id"):
                doc.npc_behaviors.append({
                    "entity_id": data["character_id"],
                    "role": data.get("mode", "3D"),
                    "mode": data.get("mode", "3D"),
                    "active": True,
                })
            return doc

        doc = cls(
            name=str(data.get("name") or data.get("tree_name") or "NewBehaviorTree"),
            tree_id=str(data.get("tree_id") or f"sart_{uuid.uuid4().hex[:10]}"),
        )
        for sec in (
            "visual_tree",
            "npc_behaviors",
            "map_interactions",
            "conditions_and_events",
            "animation_movement",
            "variables_and_params",
            "compatibility",
            "version_info",
        ):
            if sec in data and data[sec] is not None:
                setattr(doc, sec, data[sec])
        return doc

    def validate(self) -> List[str]:
        issues: List[str] = []
        nodes = self.visual_tree.get("nodes", []) if isinstance(self.visual_tree, dict) else []
        node_ids = {n.get("id") for n in nodes if isinstance(n, dict) and n.get("id")}
        for n in nodes:
            if not isinstance(n, dict):
                continue
            for cid in n.get("children", []):
                if isinstance(cid, str) and cid not in node_ids:
                    issues.append(f"Eksik alt düğüm referansı: {n.get('id')} -> {cid}")
        if not self.compatibility.get("engine"):
            issues.append("compatibility.engine alanı eksik.")
        if not self.version_info.get("schema_version"):
            issues.append("version_info.schema_version alanı eksik.")
        return issues

    def save(self, path: str) -> str:
        out_path = path if path.lower().endswith(SART_EXTENSION) else f"{path}{SART_EXTENSION}"
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
        sura_logger.info("SART", f"SART proje dosyası kaydedildi: {out_path}", {"nodes": len(self.visual_tree.get("nodes", []))})
        return out_path

    @classmethod
    def load(cls, path: str) -> "SartDocument":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)


class SartCompiler:
    """Compiles editable `.sart` project files into executable runtime data bundles."""

    @staticmethod
    def compile_document(doc: SartDocument) -> Dict[str, Any]:
        issues = doc.validate()
        nodes = list(doc.visual_tree.get("nodes", [])) if isinstance(doc.visual_tree, dict) else []
        bb = dict(doc.variables_and_params.get("blackboard", {}))
        exposed = dict(doc.variables_and_params.get("exposed_params", {}))
        merged_bb = {**bb, **exposed}

        runtime_tree_dict = {
            "name": doc.name,
            "tree_name": doc.name,
            "nodes": nodes,
            "blackboard": merged_bb,
        }

        # Verify actual BehaviorTree instantiation
        from surascript.engine.npc3d.behavior_tree import BehaviorTree
        rt_tree = BehaviorTree.from_dict(runtime_tree_dict)

        compiled = {
            "compiled_format": "SART_RUNTIME_v1",
            "tree_id": doc.tree_id,
            "name": doc.name,
            "schema_version": doc.version_info.get("schema_version", SART_FORMAT_VERSION),
            "tree_version": doc.version_info.get("tree_version", "1.0.0"),
            "compatibility": dict(doc.compatibility),
            "dependencies": list(doc.version_info.get("dependencies", [])),
            "node_count": len(nodes),
            "validation_warnings": issues,
            "has_root": rt_tree.root is not None,
            "behavior_tree": runtime_tree_dict,
            "npc_behaviors": list(doc.npc_behaviors),
            "map_interactions": dict(doc.map_interactions),
            "event_index": {
                str(ev.get("event", f"ev_{i}")): ev
                for i, ev in enumerate(doc.conditions_and_events.get("events", []))
                if isinstance(ev, dict)
            },
            "global_conditions": list(doc.conditions_and_events.get("global_conditions", [])),
            "animation_movement": dict(doc.animation_movement),
            "blackboard": merged_bb,
            "compiled_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        sura_logger.info("SART", f"SART derlendi: {doc.name} ({len(nodes)} düğüm)", {"tree_id": doc.tree_id, "warnings": len(issues)})
        return compiled

    @classmethod
    def compile_file(cls, sart_path: str, output_path: Optional[str] = None) -> Dict[str, Any]:
        doc = SartDocument.load(sart_path)
        compiled = cls.compile_document(doc)
        if output_path:
            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(compiled, f, indent=2, ensure_ascii=False)
        return compiled

    @classmethod
    def compile_project_sart_files(cls, project_dir: str, out_runtime_dir: str) -> List[str]:
        """Discovers all *.sart files under project_dir and compiles them for EXE/APK distribution."""
        if not project_dir or not os.path.isdir(project_dir):
            return []
        os.makedirs(out_runtime_dir, exist_ok=True)
        compiled_paths: List[str] = []
        bundle: Dict[str, Any] = {
            "format": "SART_BUNDLE_v1",
            "compiled_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "trees": {},
        }

        for cur, dirs, files in os.walk(project_dir):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git", "dist", "holobench", "tests")]
            for fn in sorted(files):
                if fn.lower().endswith(SART_EXTENSION):
                    src = os.path.join(cur, fn)
                    stem = os.path.splitext(fn)[0]
                    dst = os.path.join(out_runtime_dir, f"{stem}.sartc.json")
                    try:
                        c_data = cls.compile_file(src, dst)
                        compiled_paths.append(dst)
                        bundle["trees"][stem] = c_data
                    except Exception as exc:
                        sura_logger.error("SART", f"SART derleme hatası ({fn}): {exc}")

        if bundle["trees"]:
            bundle_path = os.path.join(out_runtime_dir, "sart_bundle.json")
            with open(bundle_path, "w", encoding="utf-8") as bf:
                json.dump(bundle, bf, indent=2, ensure_ascii=False)
            compiled_paths.append(bundle_path)
            sura_logger.info("SART", f"Proje SART paketi derlendi ({len(bundle['trees'])} ağaç)", {"out_dir": out_runtime_dir})

        return compiled_paths
