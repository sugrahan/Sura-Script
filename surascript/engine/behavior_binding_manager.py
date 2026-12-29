# -*- coding: utf-8 -*-
"""
SuraScript 2D & 3D Project Character & Behavior Binding Manager.
Lead Architect & Creator: Supra | © 2026 Sura Project

Provides:
- Deep project scanner discovering all 2D sprites, enemies, characters and 3D NPCs in SuraScript projects
- Persistent behavior binding registry (<project>/behaviors/<character_id>.behavior.json and bindings.json)
- Script-level binding synchronization with main.ss (.behavior.tree.bind/<char_id>/<tree_name>)
- Real-time persistence and loading of bound behavior trees per character
"""

import os
import re
import json
import time
from typing import Dict, List, Optional, Tuple, Any


class BehaviorBindingManager:
    """Manages discovery and real persistence of 2D/3D character behavior bindings."""

    @staticmethod
    def get_all_projects(base_dir: Optional[str] = None) -> List[Dict[str, Any]]:
        """Scans the workspace projects directory for all valid SuraScript projects."""
        if not base_dir:
            # Detect default projects directory
            candidates = [
                os.path.abspath("projects"),
                r"C:\Users\Asus\.gemini\antigravity\scratch\surascript_project\projects",
                os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "projects"))
            ]
            for c in candidates:
                if os.path.isdir(c):
                    base_dir = c
                    break

        if not base_dir or not os.path.isdir(base_dir):
            return []

        projects = []
        for item in sorted(os.listdir(base_dir)):
            p_path = os.path.join(base_dir, item)
            if os.path.isdir(p_path):
                p_json = os.path.join(p_path, "project.json")
                engine_type = "2d"
                title = item
                description = ""
                if os.path.isfile(p_json):
                    try:
                        with open(p_json, "r", encoding="utf-8") as f:
                            data = json.load(f)
                            engine_type = data.get("engine_type", "2d").lower()
                            title = data.get("title", item)
                            description = data.get("description", "")
                    except Exception:
                        pass
                projects.append({
                    "id": item,
                    "title": title,
                    "path": p_path,
                    "engine_type": engine_type,
                    "description": description
                })
        return projects

    @classmethod
    def scan_project_characters(cls, project_dir: str) -> List[Dict[str, Any]]:
        """
        Scans a project's scripts and configuration to find all REAL 2D sprites/characters and 3D NPCs.
        Only returns characters that actually exist in the project scripts or have real saved bindings.
        Never injects fake/unrelated characters.
        """
        if not os.path.isdir(project_dir):
            return []

        # Determine engine mode (2D or 3D)
        engine_type = "2d"
        p_json = os.path.join(project_dir, "project.json")
        if os.path.isfile(p_json):
            try:
                with open(p_json, "r", encoding="utf-8") as f:
                    engine_type = json.load(f).get("engine_type", "2d").lower()
            except Exception:
                pass

        # Load existing bindings
        bindings = cls.load_project_bindings(project_dir)

        characters_dict: Dict[str, Dict[str, Any]] = {}

        non_character_exclusions = {
            "harita", "map", "pist", "track", "zemin", "ground", "floor", "sky", "skybox",
            "bg", "background", "arkaplan", "duvar", "wall", "duvar_sol", "duvar_sag",
            "duvar_alt", "duvar_ust", "bitis", "finish", "sensor", "trigger", "hud", "ui",
            "camera", "light", "isik", "ses", "sound", "music", "partikul", "particle",
            "bos", "blank", "empty", "tile", "tiles", "tileset", "btn", "button",
            "engel", "obstacle", "border", "kenar", "checkpoint", "portal", "icon", "cursor"
        }

        def _is_character_id(cid: str) -> bool:
            c = cid.lower().strip()
            if not c or c in non_character_exclusions:
                return False
            for pfx in ("duvar_", "wall_", "bg_", "sensor_", "trigger_", "tile_", "btn_", "ui_", "ses_", "sound_"):
                if c.startswith(pfx):
                    return False
            for sfx in ("_duvar", "_wall", "_bg", "_sensor", "_trigger", "_tile", "_btn", "_ui"):
                if c.endswith(sfx):
                    return False
            return True

        # Scan main.ss and other .ss files in project
        ss_files = [f for f in os.listdir(project_dir) if f.endswith(".ss") or f.endswith(".sura")]
        for sf in ss_files:
            file_path = os.path.join(project_dir, sf)
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()

                # 1. AI NPC Detection
                for m in re.finditer(r"\.ai\.npc\.(?:set_personality|create|spawn|chat|dialogue|behavior)/([a-zA-Z0-9_]+)/", content):
                    cid = m.group(1)
                    characters_dict[cid] = {
                        "id": cid,
                        "name": f"Yapay Zeka ({cid.replace('_', ' ').title()})",
                        "mode": engine_type.upper(),
                        "category": "Yapay Zeka Karakteri (AI NPC)",
                        "source_file": sf
                    }

                # 2. 2D Enemy / Boss Detection
                for m in re.finditer(r"\.enemy\.(?:boss\.)?spawn/([a-zA-Z0-9_]+)/", content):
                    cid = m.group(1)
                    characters_dict[cid] = {
                        "id": cid,
                        "name": f"Düşman ({cid.replace('_', ' ').title()})",
                        "mode": "2D",
                        "category": "2D Düşman / AI",
                        "source_file": sf
                    }

                # 3. 2D Player / Unit / Character Detection
                for m in re.finditer(r"\.(?:player|unit|character)\.(?:create|spawn)/([a-zA-Z0-9_]+)/", content):
                    cid = m.group(1)
                    characters_dict[cid] = {
                        "id": cid,
                        "name": cid.replace("_", " ").title(),
                        "mode": "2D",
                        "category": "2D Karakter / Birim",
                        "source_file": sf
                    }

                # 4. 3D NPC Detection
                for m in re.finditer(r"\.npc\.(?:create|spawn|behavior\.assign|move\.to|appearance)/([a-zA-Z0-9_]+)/?", content):
                    cid = m.group(1)
                    characters_dict[cid] = {
                        "id": cid,
                        "name": cid.replace("_", " ").title(),
                        "mode": "3D",
                        "category": "3D SuraGL NPC",
                        "source_file": sf
                    }

                # 5. 3D Character Creation
                for m in re.finditer(r"\.suragl\.(?:character\.create|npc\.spawn)/([a-zA-Z0-9_]+)/?", content):
                    cid = m.group(1)
                    characters_dict[cid] = {
                        "id": cid,
                        "name": cid.replace("_", " ").title(),
                        "mode": "3D",
                        "category": "3D Karakter",
                        "source_file": sf
                    }

                # 6. Explicit Behavior Tree Bindings in Script
                for m in re.finditer(r"\.behavior\.tree\.bind/([a-zA-Z0-9_]+)/", content):
                    cid = m.group(1)
                    if cid not in characters_dict:
                        characters_dict[cid] = {
                            "id": cid,
                            "name": cid.replace("_", " ").title(),
                            "mode": engine_type.upper(),
                            "category": "Bağlı Karakter / Varlık",
                            "source_file": sf
                        }

                # 7. 2D Sprites (Excluding scenery, walls, sensors, triggers, hud)
                for m in re.finditer(r"\.assets\.register\.sprite/([a-zA-Z0-9_]+)/", content):
                    cid = m.group(1)
                    if _is_character_id(cid):
                        if cid not in characters_dict:
                            characters_dict[cid] = {
                                "id": cid,
                                "name": cid.replace("_", " ").title(),
                                "mode": "2D",
                                "category": "2D Sprite / Araç / Karakter",
                                "source_file": sf
                            }

                # 8. 2D Dynamic Physics Bodies (hitbox with physics push / control)
                for m in re.finditer(r"\.physics\.hitbox\.[a-z]+/([a-zA-Z0-9_]+)/", content):
                    cid = m.group(1)
                    if _is_character_id(cid):
                        if cid not in characters_dict:
                            characters_dict[cid] = {
                                "id": cid,
                                "name": cid.replace("_", " ").title(),
                                "mode": "2D",
                                "category": "2D Fizik Varlığı",
                                "source_file": sf
                            }
            except Exception:
                pass

        # 9. If project has existing bindings WITH REAL ON-DISK BEHAVIOR FILES, include them
        for b_cid, b_info in bindings.items():
            if b_cid not in characters_dict:
                tree_rel = b_info.get("tree_file", f"behaviors/{b_cid}.behavior.json")
                tree_full = os.path.join(project_dir, tree_rel)
                # Only include if the behavior file actually exists in this project
                if os.path.isfile(tree_full):
                    characters_dict[b_cid] = {
                        "id": b_cid,
                        "name": b_info.get("name", b_cid),
                        "mode": b_info.get("mode", engine_type.upper()),
                        "category": b_info.get("category", "Kayıtlı Varlık"),
                        "source_file": "bindings.json"
                    }

        # Merge binding status into character records
        character_list: List[Dict[str, Any]] = []
        for cid, char in characters_dict.items():
            binding = bindings.get(cid)
            if binding:
                char["has_binding"] = True
                char["bound_tree_name"] = binding.get("tree_name", "BoundBT")
                char["bound_at"] = binding.get("bound_at", "")
                char["tree_file"] = os.path.join(project_dir, "behaviors", f"{cid}.behavior.json")
            else:
                char["has_binding"] = False
                char["bound_tree_name"] = None
                char["bound_at"] = None
                char["tree_file"] = None
            character_list.append(char)

        return character_list

    @classmethod
    def load_project_bindings(cls, project_dir: str) -> Dict[str, Any]:
        """Loads bindings.json from the project behaviors directory."""
        b_file = os.path.join(project_dir, "behaviors", "bindings.json")
        if os.path.isfile(b_file):
            try:
                with open(b_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    @classmethod
    def load_character_behavior_tree(cls, project_dir: str, character_id: str) -> Optional[Dict[str, Any]]:
        """Loads the persistent behavior tree JSON or editable .sart bound to a specific character."""
        sart_file = os.path.join(project_dir, "behaviors", f"{character_id}.sart")
        if os.path.isfile(sart_file):
            try:
                from surascript.engine.sart import SartDocument, SartCompiler
                compiled = SartCompiler.compile_document(SartDocument.load(sart_file))
                return compiled.get("behavior_tree")
            except Exception:
                pass
        c_file = os.path.join(project_dir, "behaviors", f"{character_id}.behavior.json")
        if os.path.isfile(c_file):
            try:
                with open(c_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return None
        return None

    @classmethod
    def save_character_behavior_tree(
        cls,
        project_dir: str,
        character_id: str,
        character_name: str,
        mode: str,
        tree_name: str,
        tree_data: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """
        Binds and persistently saves a behavior tree to a character in the project.
        Updates behaviors/<character_id>.behavior.json, behaviors/bindings.json,
        and synchronizes with main.ss.
        """
        if not os.path.isdir(project_dir):
            return False, f"Proje dizini mevcut değil: {project_dir}"

        behaviors_dir = os.path.join(project_dir, "behaviors")
        os.makedirs(behaviors_dir, exist_ok=True)

        # 1. Save character behavior tree JSON + Editable SART (.sart) project package
        c_file = os.path.join(behaviors_dir, f"{character_id}.behavior.json")
        sart_file = os.path.join(behaviors_dir, f"{character_id}.sart")
        try:
            with open(c_file, "w", encoding="utf-8") as f:
                json.dump(tree_data, f, indent=2, ensure_ascii=False)
            from surascript.engine.sart import SartDocument
            sart_doc = SartDocument.from_dict({
                **tree_data,
                "name": tree_name,
                "character_id": character_id,
                "mode": mode.upper(),
            })
            sart_doc.save(sart_file)
        except Exception as e:
            return False, f"Davranış ağacı dosyası yazılamadı: {e}"

        # 2. Update bindings.json
        bindings = cls.load_project_bindings(project_dir)
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        bindings[character_id] = {
            "character_id": character_id,
            "name": character_name,
            "mode": mode.upper(),
            "tree_name": tree_name,
            "tree_file": f"behaviors/{character_id}.behavior.json",
            "sart_file": f"behaviors/{character_id}.sart",
            "bound_at": now_str
        }

        b_file = os.path.join(behaviors_dir, "bindings.json")
        try:
            with open(b_file, "w", encoding="utf-8") as f:
                json.dump(bindings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            return False, f"Bağlantı indeksi kaydedilemedi: {e}"

        # 3. Synchronize with main.ss if present
        main_ss = os.path.join(project_dir, "main.ss")
        if os.path.isfile(main_ss):
            try:
                with open(main_ss, "r", encoding="utf-8") as f:
                    ss_content = f.read()

                bind_cmd = f".behavior.tree.bind/{character_id}/{tree_name}"
                if bind_cmd not in ss_content:
                    # Append binding command to main script
                    with open(main_ss, "a", encoding="utf-8") as f:
                        f.write(f"\n\n// SuraScript Otomatik Davranış Ağacı Bağlantısı ({now_str})\n")
                        f.write(f"{bind_cmd}\n")
            except Exception:
                pass

        return True, f"'{tree_name}' davranışı '{character_name}' ({character_id}) karakterine başarıyla bağlandı ve kaydedildi!"
