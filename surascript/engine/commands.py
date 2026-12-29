"""
Next-Generation Modular Command Architecture for SuraScript.
Comprehensive command registry supporting the modern dot-and-slash syntax:
  .category.action/[arg1]/[arg2]...
  .category.action arg1, arg2...
Covers all 31+ engine domains across 2D and 3D (SuraGL, Physics, FPS, Chunks,
ARG/Breakwall, Shadow Memory DRM, UI, Audio, AI, and OS components).
"""

import os
import sys
import re
import time
import math
import json
import shutil
from typing import Callable, Dict, Any, List, Optional, Tuple

from surascript.engine.security import (
    ShadowMemory, ProjectSecurity, SecuritySandbox, safe_eval_math,
    resolve_safe_path, validate_safe_url
)


class SuraScriptCommands:
    """Central registry and dispatch hub for the redesigned SuraScript command suite."""

    def __init__(self):
        # canonical_name -> handler
        self.registry: Dict[str, Callable] = {}
        self.descriptions: Dict[str, str] = {}
        # Legacy uppercase mapping to new canonical names
        self.legacy_aliases: Dict[str, str] = {}

    def register(self, canonical_name: str, doc: str = "", legacy_name: Optional[str] = None):
        """Decorator to register a canonical SuraScript command handler."""
        def decorator(func: Callable):
            norm_name = self._normalize_name(canonical_name)
            self.registry[norm_name] = func
            self.descriptions[norm_name] = doc or func.__doc__ or ""
            if legacy_name:
                leg = legacy_name.upper().strip()
                self.registry[leg] = func
                self.legacy_aliases[leg] = norm_name
            return func
        return decorator

    def get_handler(self, name: str) -> Optional[Callable]:
        """Retrieves command handler by canonical or legacy name."""
        norm = self._normalize_name(name)
        upper = name.strip().upper()
        return (
            self.registry.get(norm)
            or self.registry.get(upper)
            or self.registry.get(name)
            or self.registry.get(self.legacy_aliases.get(upper, ""))
        )

    @staticmethod
    def _normalize_name(name: str) -> str:
        clean = name.strip().lower()
        if not clean.startswith("."):
            clean = "." + clean
        return clean

    def parse_command_line(self, raw_line: str) -> Tuple[str, List[str]]:
        """
        Parses modern SuraScript syntax into (command_name, arguments_list).
        Supports:
          .category.action/arg1/arg2
          .category.action/[arg1]/[arg2]
          .category.action arg1, arg2
          CATEGORY:ACTION arg1, arg2
        """
        line = raw_line.strip()
        if not line:
            return "", []

        # Remove trailing slash
        if line.endswith("/") and not line.endswith("//"):
            line = line[:-1]

        # Case 1: Slash-separated notation: .cmd.name/arg1/arg2 or .cmd.name/[arg1]/[arg2]
        if line.startswith(".") and "/" in line:
            parts = []
            current = []
            in_quote = False
            quote_char = ''
            in_bracket = False
            for char in line:
                if not in_quote and not in_bracket and char in ('"', "'"):
                    in_quote = True
                    quote_char = char
                    current.append(char)
                elif in_quote and char == quote_char:
                    in_quote = False
                    current.append(char)
                elif not in_quote and char == '[':
                    in_bracket = True
                    current.append(char)
                elif not in_quote and in_bracket and char == ']':
                    in_bracket = False
                    current.append(char)
                elif not in_quote and not in_bracket and char == '/':
                    parts.append(''.join(current).strip())
                    current = []
                else:
                    current.append(char)
            if current:
                parts.append(''.join(current).strip())

            cmd_part = parts[0].strip()
            raw_args = parts[1:]
            args = []
            for a in raw_args:
                clean_arg = a.strip()
                # Strip wrapping brackets [val] if present
                if clean_arg.startswith("[") and clean_arg.endswith("]"):
                    clean_arg = clean_arg[1:-1].strip()
                # Strip quotes
                if (clean_arg.startswith('"') and clean_arg.endswith('"')) or (clean_arg.startswith("'") and clean_arg.endswith("'")):
                    clean_arg = clean_arg[1:-1]
                args.append(clean_arg)
            return self._normalize_name(cmd_part), args

        # Case 2: Space / comma separated notation: .cmd.name arg1, arg2 or CMD:ACTION arg1, arg2
        parts = line.split(None, 1)
        cmd_part = parts[0].strip()
        args_str = parts[1] if len(parts) > 1 else ""

        args = []
        if args_str:
            pattern = r'''((?:[^,"']|"[^"]*"|'[^']*')+)'''
            tokens = re.findall(pattern, args_str)
            for t in tokens:
                a = t.strip()
                if a.startswith("[") and a.endswith("]"):
                    a = a[1:-1].strip()
                if (a.startswith('"') and a.endswith('"')) or (a.startswith("'") and a.endswith("'")):
                    a = a[1:-1]
                args.append(a)

        return self._normalize_name(cmd_part), args

    def execute(self, command_expr: str, context: Dict[str, Any], *args) -> Any:
        """Execute a SuraScript command with given context and arguments."""
        # Ensure shadow memory and security sandbox exist in context
        if "shadow_memory" not in context:
            context["shadow_memory"] = ShadowMemory()
        if "security_sandbox" not in context:
            context["security_sandbox"] = SecuritySandbox()

        # Check if full expression needs parsing
        if "/" in command_expr or (not args and " " in command_expr.strip()):
            parsed_cmd, parsed_args = self.parse_command_line(command_expr)
            cmd_name = parsed_cmd
            exec_args = parsed_args
        else:
            cmd_name = self._normalize_name(command_expr)
            exec_args = list(args)

        # Check in primary registry
        if cmd_name in self.registry:
            return self.registry[cmd_name](context, *exec_args)

        # Check with dots <-> underscores fallback (e.g. .gameplay.set.max_hp <-> .gameplay.set.max.hp)
        dot_alt = cmd_name.replace("_", ".")
        if dot_alt in self.registry:
            return self.registry[dot_alt](context, *exec_args)

        # Check underscore variants for keys containing underscores
        for reg_key in self.registry:
            if "_" in reg_key and reg_key.replace("_", ".") == cmd_name:
                return self.registry[reg_key](context, *exec_args)

        # Check legacy alias (both parsed head like ".gameplay:set_hp" -> "GAMEPLAY:SET_HP" and raw expression)
        legacy_head = cmd_name.lstrip(".").upper()
        if legacy_head in self.legacy_aliases:
            alias_cmd = self.legacy_aliases[legacy_head]
            return self.registry[alias_cmd](context, *exec_args)
        if legacy_head in self.registry:
            return self.registry[legacy_head](context, *exec_args)

        upper_raw = command_expr.upper().strip()
        if upper_raw in self.legacy_aliases:
            alias_cmd = self.legacy_aliases[upper_raw]
            return self.registry[alias_cmd](context, *exec_args)

        # Check dynamic pattern handlers (e.g. .gameplay.add.<currency>)
        if cmd_name.startswith(".gameplay.add."):
            currency_name = cmd_name.replace(".gameplay.add.", "")
            return cmd_gameplay_add_currency(context, currency_name, *exec_args)

        raise KeyError(f"Bilinmeyen SuraScript komutu: '{command_expr}' (Normal: '{cmd_name}')")


commands_hub = SuraScriptCommands()


# ==============================================================================
# 1. SURASCRIPT DATA (Hafıza, Global Veri ve Shadow Memory Komutları)
# ==============================================================================

@commands_hub.register(".surascript.gameplaydata.coin", "Set/Get player coin in secure memory")
@commands_hub.register(".gameplaydata.coin", "Alias for coin memory")
@commands_hub.register(".data.coin", "Alias for coin memory")
def cmd_data_coin(ctx, amount=None):
    sm: Optional[ShadowMemory] = ctx.get("shadow_memory")
    gp = ctx.get("gameplay")
    if amount is not None:
        if sm:
            sm.set_value("coin", int(amount))
        if gp:
            gp.gold = int(amount)
    if sm and "coin" in sm._shadow_store:
        return sm.get_value("coin", gp.gold if gp else 0)
    return gp.gold if gp else 0

@commands_hub.register(".surascript.gameplaydata.item", "Ensure inventory items persist across scenes")
@commands_hub.register(".gameplaydata.item", "Alias for item memory")
@commands_hub.register(".data.item", "Alias for item memory")
def cmd_data_item(ctx, item_id, name="", qty=1):
    gp = ctx.get("gameplay")
    if gp:
        gp.add_item(str(item_id), str(name or item_id), "misc", int(qty))

@commands_hub.register(".surascript.gameplaydata.player", "Persist player basic stats (hp, max_hp, level)")
@commands_hub.register(".gameplaydata.player", "Alias for player stats memory")
@commands_hub.register(".data.player", "Alias for player stats memory")
def cmd_data_player(ctx, hp=None, max_hp=None, level=None):
    sm: Optional[ShadowMemory] = ctx.get("shadow_memory")
    gp = ctx.get("gameplay")
    if hp is not None:
        if gp:
            gp.set_hp(int(hp))
        if sm:
            sm.set_value("hp", int(hp))
    if max_hp is not None:
        if gp:
            gp.max_hp = int(max_hp)
        if sm:
            sm.set_value("max_hp", int(max_hp))
    if level is not None:
        if gp:
            gp.level = int(level)
        if sm:
            sm.set_value("level", int(level))

@commands_hub.register(".surascript.gameplaydata.quest", "Persist quests state")
@commands_hub.register(".gameplaydata.quest", "Alias for quest state memory")
@commands_hub.register(".data.quest", "Alias for quest state memory")
def cmd_data_quest(ctx, quest_id, title="", target=1):
    gp = ctx.get("gameplay")
    if gp:
        gp.start_quest(str(quest_id), str(title or quest_id), target_count=int(target))

@commands_hub.register(".surascript.gameplaydata.xp", "Persist XP in secure memory")
@commands_hub.register(".gameplaydata.xp", "Alias for XP memory")
@commands_hub.register(".data.xp", "Alias for XP memory")
def cmd_data_xp(ctx, amount=None):
    sm: Optional[ShadowMemory] = ctx.get("shadow_memory")
    gp = ctx.get("gameplay")
    if amount is not None:
        if sm:
            sm.set_value("xp", int(amount))
        if gp:
            gp.xp = int(amount)
    if sm and "xp" in sm._shadow_store:
        return sm.get_value("xp", gp.xp if gp else 0)
    return gp.xp if gp else 0

@commands_hub.register(".surascript.gameplaydata.flag", "Persist checkpoint/event triggers")
@commands_hub.register(".gameplaydata.flag", "Alias for flag memory")
@commands_hub.register(".data.flag", "Alias for flag memory")
def cmd_data_flag(ctx, key, value="1"):
    ctx["gameplay"].set_flag(str(key), value)

@commands_hub.register(".surascript.assetdata.map", "Persist active map structure in memory")
@commands_hub.register(".assetdata.map", "Alias for map memory")
@commands_hub.register(".data.map", "Alias for map memory")
def cmd_data_map(ctx, map_name):
    ctx["persisted_map"] = str(map_name)

@commands_hub.register(".surascript.enemydata.enemy", "Persist scene enemy state")
@commands_hub.register(".enemydata.enemy", "Alias for enemy state memory")
@commands_hub.register(".data.enemy", "Alias for enemy state memory")
def cmd_data_enemy(ctx, enemy_id, x=0, y=0, hp=25):
    ctx["enemy_engine"].spawn(str(enemy_id), str(enemy_id), int(x), int(y), hp=int(hp))

@commands_hub.register(".surascript.enemydata.enemyaitoken", "Persist external LLM/AI session token")
@commands_hub.register(".enemydata.enemyaitoken", "Alias for AI token memory")
@commands_hub.register(".data.enemyaitoken", "Alias for AI token memory")
def cmd_data_enemyaitoken(ctx, token):
    ctx["enemy_ai_token"] = str(token)

@commands_hub.register(".surascript.assetdata.sprite", "Pre-cache character or object sprite")
@commands_hub.register(".assetdata.sprite", "Alias for sprite memory")
@commands_hub.register(".data.sprite", "Alias for sprite memory")
def cmd_data_sprite(ctx, name, path_or_lines):
    ctx["assets"].register_sprite(str(name), [str(path_or_lines)])

@commands_hub.register(".surascript.musicdata.sfx", "Pre-cache sound effect in RAM")
@commands_hub.register(".musicdata.sfx", "Alias for sfx memory")
@commands_hub.register(".data.sfx", "Alias for sfx memory")
def cmd_data_sfx(ctx, name):
    ctx["audio"].preload_sfx(str(name)) if hasattr(ctx["audio"], "preload_sfx") else None

@commands_hub.register(".surascript.musicdata.bgm", "Persist BGM playback state across scenes")
@commands_hub.register(".musicdata.bgm", "Alias for bgm memory")
@commands_hub.register(".data.bgm", "Alias for bgm memory")
def cmd_data_bgm(ctx, name):
    ctx["persisted_bgm"] = str(name)

@commands_hub.register(".surascript.imagedata.image", "Persist static image data in memory")
@commands_hub.register(".imagedata.image", "Alias for image memory")
@commands_hub.register(".data.image", "Alias for image memory")
def cmd_data_image(ctx, name, path):
    ctx.setdefault("persisted_images", {})[str(name)] = str(path)

@commands_hub.register(".surascript.inputdata.bindkeys", "Persist custom key bindings")
@commands_hub.register(".inputdata.bindkeys", "Alias for bindkeys memory")
@commands_hub.register(".data.bindkeys", "Alias for bindkeys memory")
def cmd_data_bindkeys(ctx, key, action):
    ctx["key_bindings"][str(key).lower()] = str(action)

@commands_hub.register(".surascript.inputdata.questions", "Store puzzle or dialogue questions")
@commands_hub.register(".inputdata.questions", "Alias for questions memory")
@commands_hub.register(".data.questions", "Alias for questions memory")
def cmd_data_questions(ctx, q_id, question_text):
    ctx.setdefault("questions", {})[str(q_id)] = str(question_text)

@commands_hub.register(".surascript.inputdata.answers", "Store answers for questions")
@commands_hub.register(".inputdata.answers", "Alias for answers memory")
@commands_hub.register(".data.answers", "Alias for answers memory")
def cmd_data_answers(ctx, a_id, q_id, answer_text, target_label=""):
    ctx.setdefault("answers", {})[str(a_id)] = {
        "question": str(q_id), "answer": str(answer_text), "label": str(target_label)
    }

@commands_hub.register(".surascript.suragldata.suragl", "Persist SuraGL 3D lighting and graphics settings")
@commands_hub.register(".suragldata.suragl", "Alias for SuraGL settings memory")
@commands_hub.register(".data.suragl", "Alias for SuraGL settings memory")
@commands_hub.register(".suragl.data", "Alias for SuraGL settings memory")
def cmd_data_suragl(ctx, key, value):
    ctx.setdefault("suragl_persisted_settings", {})[str(key)] = value

@commands_hub.register(".surascript.physicsdata.world", "Persist gravity and physics settings")
@commands_hub.register(".physicsdata.world", "Alias for physics world memory")
@commands_hub.register(".data.physics.world", "Alias for physics world memory")
@commands_hub.register(".physics.world", "Alias for physics world memory")
def cmd_data_physics_world(ctx, gx=0.0, gy=-9.8, gz=0.0):
    ctx.setdefault("physics", {})["gravity"] = [float(gx), float(gy), float(gz)]

@commands_hub.register(".surascript.worlddata.weather", "Persist world weather state (rain, snow, fog)")
@commands_hub.register(".worlddata.weather", "Alias for weather memory")
@commands_hub.register(".data.weather", "Alias for weather memory")
@commands_hub.register(".weather.set", "Alias for weather setting")
def cmd_data_weather(ctx, weather_type, intensity=1.0):
    ctx.setdefault("weather", {})["type"] = str(weather_type)
    ctx["weather"]["intensity"] = float(intensity)

@commands_hub.register(".surascript.data.save_physics_state", "Save current room physics objects state")
@commands_hub.register(".data.save_physics_state", "Alias for save physics state")
@commands_hub.register(".physics.save_state", "Alias for save physics state")
def cmd_data_save_physics_state(ctx, room_id="current"):
    ctx.setdefault("saved_physics_states", {})[str(room_id)] = dict(ctx.get("physics_objects", {}))

@commands_hub.register(".surascript.data.clear_physics_state", "Reset room physics objects state")
@commands_hub.register(".data.clear_physics_state", "Alias for clear physics state")
@commands_hub.register(".physics.clear_state", "Alias for clear physics state")
def cmd_data_clear_physics_state(ctx, room_id="current"):
    ctx.get("saved_physics_states", {}).pop(str(room_id), None)
    ctx.setdefault("physics_objects", {}).clear()

@commands_hub.register(".surascript.data.flag.set", "Set persistent story flag: .surascript.data.flag.set/koyu_kurtardi/true")
@commands_hub.register(".data.flag.set", "Alias for flag.set")
@commands_hub.register(".flag.set", "Alias for flag.set")
def cmd_data_flag_set(ctx, flag_name, value="true"):
    ctx["gameplay"].set_flag(str(flag_name), str(value))

@commands_hub.register(".surascript.data.flag.check", "Check persistent story flag and jump to label if match")
@commands_hub.register(".data.flag.check", "Alias for flag.check")
@commands_hub.register(".flag.check", "Alias for flag.check")
def cmd_data_flag_check(ctx, flag_name, expected_value, target_label):
    val = str(ctx["gameplay"].get_flag(str(flag_name), "false")).lower()
    if val == str(expected_value).lower() and "runner" in ctx:
        ctx["runner"].jump_to_label(str(target_label))

@commands_hub.register(".surascript.data.array.create", "Create unlimited capacity array")
@commands_hub.register(".data.array.create", "Alias for array create")
@commands_hub.register(".array.create", "Alias for array create")
def cmd_data_array_create(ctx, array_name):
    ctx.setdefault("arrays", {})[str(array_name)] = []

@commands_hub.register(".surascript.data.array.push", "Push element to array")
@commands_hub.register(".data.array.push", "Alias for array push")
@commands_hub.register(".array.push", "Alias for array push")
def cmd_data_array_push(ctx, array_name, item_value):
    arr = ctx.setdefault("arrays", {}).setdefault(str(array_name), [])
    arr.append(item_value)

@commands_hub.register(".surascript.data.array.remove", "Remove element from array")
@commands_hub.register(".data.array.remove", "Alias for array remove")
@commands_hub.register(".array.remove", "Alias for array remove")
def cmd_data_array_remove(ctx, array_name, item_value):
    arr = ctx.setdefault("arrays", {}).get(str(array_name), [])
    if item_value in arr:
        arr.remove(item_value)

@commands_hub.register(".surascript.data.json.parse", "Parse JSON string and extract specific field into variable")
@commands_hub.register(".data.json.parse", "Alias for json parse")
@commands_hub.register(".json.parse", "Alias for json parse")
def cmd_data_json_parse(ctx, json_str, key_path, target_var):
    try:
        data = json.loads(str(json_str))
        val = data.get(str(key_path), "")
        ctx["variables"][str(target_var)] = val
    except Exception as e:
        ctx["variables"][str(target_var)] = ""

@commands_hub.register(".surascript.appdata.save_prefs", "Save application preferences (Dark mode, window size) to disk")
@commands_hub.register(".appdata.save_prefs", "Alias for save prefs")
@commands_hub.register(".app.save_prefs", "Alias for save prefs")
def cmd_data_save_prefs(ctx, *args):
    prefs = ctx.setdefault("app_prefs", {})
    file_path = "prefs.json"
    if len(args) == 1:
        if str(args[0]).endswith(".json"):
            file_path = str(args[0])
        else:
            prefs[str(args[0])] = True
    elif len(args) == 2:
        k, v = str(args[0]), args[1]
        prefs[k] = v
    elif len(args) >= 3:
        file_path = str(args[0])
        prefs[str(args[1])] = args[2]

    try:
        sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
        safe_file = sandbox.resolve_path(file_path)
        with open(safe_file, "w", encoding="utf-8") as f:
            json.dump(prefs, f, indent=2)
    except Exception as e:
        if "gameplay" in ctx:
            ctx["gameplay"].log(f"Ayarlar kaydedilemedi: {e}")

@commands_hub.register(".surascript.data.encrypt.write", "Encrypt variable/data and save to disk (Anti-cheat/DRM)")
@commands_hub.register(".data.encrypt.write", "Alias for encrypt write")
@commands_hub.register(".encrypt.write", "Alias for encrypt write")
def cmd_data_encrypt_write(ctx, file_path, data_or_var, passcode=""):
    sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
    try:
        safe_path = sandbox.resolve_path(str(file_path))
    except Exception as e:
        if "gameplay" in ctx:
            ctx["gameplay"].log(f"[Security] Şifreli dosya yazma engellendi: {e}")
        return False
    val = ctx["variables"].get(str(data_or_var), str(data_or_var)).encode("utf-8")
    enc = ProjectSecurity.encrypt_data(val, passcode or "SuraDefaultKey")
    with open(safe_path, "wb") as f:
        f.write(enc)
    return True

@commands_hub.register(".surascript.data.decrypt.read", "Decrypt file from disk and store into variable")
@commands_hub.register(".data.decrypt.read", "Alias for decrypt read")
@commands_hub.register(".decrypt.read", "Alias for decrypt read")
def cmd_data_decrypt_read(ctx, file_path, target_var, passcode=""):
    sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
    try:
        safe_path = sandbox.resolve_path(str(file_path))
    except Exception as e:
        if "gameplay" in ctx:
            ctx["gameplay"].log(f"[Security] Şifreli dosya okuma engellendi: {e}")
        ctx.setdefault("variables", {})[str(target_var)] = ""
        return
    if not os.path.exists(safe_path):
        ctx.setdefault("variables", {})[str(target_var)] = ""
        return
    with open(safe_path, "rb") as f:
        raw = f.read()
    dec = ProjectSecurity.decrypt_data(raw, passcode or "SuraDefaultKey")
    ctx["variables"][str(target_var)] = dec.decode("utf-8", errors="ignore")

@commands_hub.register(".surascript.networkdata.packet.build", "Build 60Hz multiplayer compressed sync packet")
@commands_hub.register(".networkdata.packet.build", "Alias for network packet build")
@commands_hub.register(".network.packet.build", "Alias for network packet build")
def cmd_network_packet_build(ctx, target_var):
    player_data = {
        "x": ctx.get("player_x", 0), "y": ctx.get("player_y", 0), "hp": ctx["gameplay"].hp
    }
    ctx["variables"][str(target_var)] = json.dumps(player_data)

@commands_hub.register(".surascript.networkdata.project", "Persist multiplayer session configuration")
@commands_hub.register(".networkdata.project", "Alias for network project configuration")
@commands_hub.register(".network.project", "Alias for network project configuration")
def cmd_network_project(ctx, server_ip, port=7777):
    ctx.setdefault("network", {})["server_ip"] = str(server_ip)
    ctx["network"]["port"] = int(port)

@commands_hub.register(".data.memory.secure", "Put a sensitive variable into XOR-obfuscated Shadow Memory")
def cmd_data_memory_secure(ctx, var_name):
    sm: Optional[ShadowMemory] = ctx.get("shadow_memory")
    if sm:
        sm.mark_secured(str(var_name))
        val = ctx.get("variables", {}).get(str(var_name), 0)
        sm.set_value(str(var_name), val)

@commands_hub.register(".surascript.3d.data", "Persist entire 3D scene data")
@commands_hub.register(".3d.data", "Alias for 3d scene data")
@commands_hub.register(".data.3d", "Alias for 3d scene data")
def cmd_data_3d_data(ctx, key, val):
    ctx.setdefault("data_3d", {})[str(key)] = val


# ==============================================================================
# 2. OYUN İÇİ MEKANİKLER (Gameplay Engine)
# ==============================================================================

@commands_hub.register(".gameplay.set.hp", "Set player HP", legacy_name="GAMEPLAY:SET_HP")
def cmd_gameplay_set_hp(ctx, value):
    ctx["gameplay"].set_hp(int(value))
    ctx["shadow_memory"].set_value("hp", int(value))

@commands_hub.register(".gameplay.set.max.hp", "Set player Max HP", legacy_name="GAMEPLAY:SET_MAX_HP")
@commands_hub.register(".gameplay.set.max_hp", "Set player Max HP")
def cmd_gameplay_set_max_hp(ctx, value):
    ctx["gameplay"].max_hp = int(value)
    ctx["shadow_memory"].set_value("max_hp", int(value))

@commands_hub.register(".gameplay.heal", "Heal player", legacy_name="GAMEPLAY:HEAL")
def cmd_gameplay_heal(ctx, amount):
    res = ctx["gameplay"].heal(int(amount))
    ctx["shadow_memory"].set_value("hp", ctx["gameplay"].hp)
    return res

@commands_hub.register(".gameplay.take.damage", "Player takes damage", legacy_name="GAMEPLAY:TAKE_DAMAGE")
def cmd_gameplay_take_damage(ctx, amount):
    res = ctx["gameplay"].take_damage(int(amount))
    ctx["shadow_memory"].set_value("hp", ctx["gameplay"].hp)
    return res

def cmd_gameplay_add_currency(ctx, currency_name, amount):
    """Handles dynamic .gameplay.add.<currency_name>/<amount>"""
    val = int(amount)
    clean_curr = str(currency_name).lower()
    if clean_curr in ("gold", "coin", "altin"):
        ctx["gameplay"].add_gold(val)
        ctx["shadow_memory"].modify_numeric("coin", val)
    else:
        ctx.setdefault("currencies", {})
        ctx["currencies"][clean_curr] = ctx["currencies"].get(clean_curr, 0) + val
    ctx["gameplay"].log(f"{val} {clean_curr.capitalize()} eklendi!")

@commands_hub.register(".gameplay.add.coin", "Add coin to wallet", legacy_name="GAMEPLAY:ADD_GOLD")
@commands_hub.register(".gameplay.add.coin", "Add coin to wallet (alias)", legacy_name="GAMEPLAY:ADD_COIN")
def cmd_gameplay_add_coin(ctx, amount):
    return cmd_gameplay_add_currency(ctx, "coin", amount)

@commands_hub.register(".gameplay.add.xp", "Add XP to player", legacy_name="GAMEPLAY:ADD_XP")
def cmd_gameplay_add_xp(ctx, amount):
    ctx["gameplay"].add_xp(int(amount))
    ctx["shadow_memory"].set_value("xp", ctx["gameplay"].xp)

@commands_hub.register(".gameplay.add.item", "Add item to inventory", legacy_name="GAMEPLAY:ADD_ITEM")
def cmd_gameplay_add_item(ctx, item_id, name="", item_type="misc", qty=1):
    ctx["gameplay"].add_item(str(item_id), str(name or item_id), str(item_type), int(qty))

@commands_hub.register(".gameplay.remove.item", "Remove item from inventory", legacy_name="GAMEPLAY:REMOVE_ITEM")
def cmd_gameplay_remove_item(ctx, item_id, qty=1):
    ctx["gameplay"].remove_item(str(item_id), int(qty))

@commands_hub.register(".gameplay.use.item", "Use item by id", legacy_name="GAMEPLAY:USE_ITEM")
def cmd_gameplay_use_item(ctx, item_id):
    ctx["gameplay"].use_item(str(item_id))

@commands_hub.register(".gameplay.start.quest", "Start a quest", legacy_name="GAMEPLAY:START_QUEST")
def cmd_gameplay_start_quest(ctx, q_id, title="", target=1):
    ctx["gameplay"].start_quest(str(q_id), str(title or q_id), target_count=int(target))

commands_hub.register(".quest.start", "Alias for .gameplay.start.quest")(cmd_gameplay_start_quest)

@commands_hub.register(".gameplay.complete.quest", "Complete a quest", legacy_name="GAMEPLAY:COMPLETE_QUEST")
def cmd_gameplay_complete_quest(ctx, q_id):
    ctx["gameplay"].complete_quest(str(q_id))

commands_hub.register(".quest.complete", "Alias for .gameplay.complete.quest")(cmd_gameplay_complete_quest)

@commands_hub.register(".gameplay.set.flag", "Set game flag", legacy_name="GAMEPLAY:SET_FLAG")
def cmd_gameplay_set_flag(ctx, key, value):
    ctx["gameplay"].set_flag(str(key), value)

@commands_hub.register(".gameplay.save", "Save game state to file", legacy_name="GAMEPLAY:SAVE_STATE")
def cmd_gameplay_save(ctx, filepath="savegame.json"):
    ctx["gameplay"].save_state(str(filepath))

@commands_hub.register(".gameplay.load.save", "Load game state from file", legacy_name="GAMEPLAY:LOAD_STATE")
def cmd_gameplay_load_save(ctx, filepath="savegame.json"):
    ctx["gameplay"].load_state(str(filepath))

@commands_hub.register(".gameplay.log", "Log message to debug console", legacy_name="GAMEPLAY:LOG")
def cmd_gameplay_log(ctx, msg):
    ctx["gameplay"].log(str(msg))

@commands_hub.register(".gameplay.add.buff", "Give player temporary buff effect: .gameplay.add.buff/zehir/10s")
def cmd_gameplay_add_buff(ctx, buff_name, duration="10s"):
    sec = float(str(duration).lower().replace("s", "")) if "s" in str(duration).lower() else float(duration)
    ctx.setdefault("buffs", {})[str(buff_name)] = time.time() + sec
    ctx["gameplay"].log(f"Buff eklendi: {buff_name} ({sec}s)")

@commands_hub.register(".gameplay.remove.buff", "Remove buff effect")
def cmd_gameplay_remove_buff(ctx, buff_name):
    ctx.setdefault("buffs", {}).pop(str(buff_name), None)
    ctx["gameplay"].log(f"Buff kaldırıldı: {buff_name}")

@commands_hub.register(".gameplay.teleport", "Teleport player in 2D or 3D world: .gameplay.teleport/x/y/[z]")
def cmd_gameplay_teleport(ctx, x, y, z=None):
    ctx["player_x"] = int(float(x))
    ctx["player_y"] = int(float(y))
    if z is not None:
        ctx["player_z"] = float(z)
        if "suragl" in ctx:
            ctx["suragl"].camera.position[0] = float(x)
            ctx["suragl"].camera.position[1] = float(y)
            ctx["suragl"].camera.position[2] = float(z)
            ctx["suragl"].camera.update_vectors()
    ctx["gameplay"].log(f"Işınlanıldı -> ({x}, {y}, {z if z is not None else 0})")

@commands_hub.register(".gameplay.set.time", "Set in-game time (e.g. 23:00)")
def cmd_gameplay_set_time(ctx, time_str="12:00"):
    ctx.setdefault("world_time", str(time_str))
    ctx["gameplay"].log(f"Oyun Saati: {time_str}")

# Special 2D/3D Movement Moves
@commands_hub.register(".move.slide", "Perform slide movement (2D/3D)")
def cmd_move_slide(ctx):
    ctx["player_sliding"] = True
    ctx["gameplay"].log("KAYMA (Slide) Hareketi yapıldı!")

@commands_hub.register(".move.wall.jump", "Perform wall jump (2D/3D)")
def cmd_move_wall_jump(ctx):
    ctx["player_wall_jumping"] = True
    ctx["gameplay"].log("DUVARDAN SIÇRAMA (Wall Jump) yapıldı!")

@commands_hub.register(".move.dash", "Perform dash movement (2D/3D)")
def cmd_move_dash(ctx):
    ctx["player_dashing"] = True
    ctx["gameplay"].log("ATILMA (Dash) yapıldı!")

@commands_hub.register(".move.grapple", "Grapple hook to target point (2D/3D)")
def cmd_move_grapple(ctx, tx=None, ty=None, tz=None):
    ctx["player_grappling"] = True
    ctx["gameplay"].log("KANCA ATILDI (Grapple Hook)!")


# ==============================================================================
# 3. MOTOR, RENDER VE KAMERA (Engine 2D/3D & SuraGL)
# ==============================================================================

@commands_hub.register(".surascriptengine.init.screen", "Initialize screen: .surascriptengine.init.screen/width/height", legacy_name="ENGINE2D:INIT_SCREEN")
def cmd_engine_init_screen(ctx, width=80, height=24):
    ctx["renderer"].resize(int(width), int(height))
    e2d = ctx.get("engine2d")
    if e2d is not None:
        w = int(width)
        h = int(height)
        if w > 80 or h > 50:
            e2d.ensure_window(width=w, height=h)

@commands_hub.register(".surascriptengine.clear.screen", "Clear the screen", legacy_name="ENGINE2D:CLEAR_SCREEN")
def cmd_engine_clear_screen(ctx):
    ctx["renderer"].clear_screen()
    e2d = ctx.get("engine2d")
    if e2d is not None and getattr(e2d, "canvas", None) is not None:
        e2d.clear()

@commands_hub.register(".surascriptengine.reload.screen", "Reload screen to stabilize FPS")
def cmd_engine_reload_screen(ctx):
    ctx["renderer"].clear_buffer(clear_char=' ')
    ctx["renderer"].render(force_full=True)

@commands_hub.register(".surascriptengine.render", "Render double buffer", legacy_name="ENGINE2D:RENDER")
@commands_hub.register(".engine2d.render", "Render 2D hardware graphics frame")
@commands_hub.register(".engine.render", "Render active engine frame")
def cmd_engine_render(ctx):
    if "renderer" in ctx and ctx["renderer"] is not None:
        try:
            ctx["renderer"].render()
        except Exception:
            pass
    e2d = ctx.get("engine2d")
    if e2d is not None and getattr(e2d, "canvas", None) is not None:
        try:
            runner = ctx.get("runner")

            # 1. Process Runtime Key Bindings (e.g. W, A, S, D, N)
            e2d.poll_events()
            if runner is not None and ctx.get("key_bindings"):
                for key_pattern, action in list(ctx["key_bindings"].items()):
                    k_clean = str(key_pattern).strip("[]").lower()
                    if e2d.is_key_down(k_clean) or (ctx.get("input") and ctx["input"].is_key_pressed(k_clean)):
                        runner.execute_line(str(action).strip("[]"))

            # 2. Check Runtime AABB Collisions & Trigger on_hit Labels
            collision_pairs = ctx.get("collision_pairs", set())
            placed_dict = ctx.get("placed_assets_dict", {})
            hitboxes = ctx.get("hitboxes", {})
            on_hit_triggers = ctx.get("on_hit_triggers", {})

            if runner is not None and collision_pairs and placed_dict:
                for obj1, obj2 in list(collision_pairs):
                    pos1 = placed_dict.get(obj1)
                    pos2 = placed_dict.get(obj2)
                    hb1 = hitboxes.get(obj1)
                    hb2 = hitboxes.get(obj2)
                    if pos1 and pos2 and hb1 and hb2:
                        w1 = hb1.get("w", 32)
                        h1 = hb1.get("h", 32)
                        w2 = hb2.get("w", 32)
                        h2 = hb2.get("h", 32)
                        r1_x, r1_y = pos1["x"], pos1["y"]
                        r2_x, r2_y = pos2["x"], pos2["y"]

                        if (r1_x < r2_x + w2 and r1_x + w1 > r2_x and
                            r1_y < r2_y + h2 and r1_y + h1 > r2_y):
                            target_label = on_hit_triggers.get((obj1, obj2)) or on_hit_triggers.get((obj2, obj1))
                            if target_label:
                                runner.jump_to_label(str(target_label))
                                break

            # 3. Render Placed Assets (Map, Player Car, Opponent Car, etc.)
            for asset in ctx.get("placed_assets", []):
                aname = asset.get("name")
                ax = asset.get("x", 0)
                ay = asset.get("y", 0)
                scale = ctx.get("asset_scales", {}).get(aname, 1.0)
                opacity = ctx.get("asset_opacities", {}).get(aname, 100) / 100.0

                sprite = e2d.get_sprite(aname)
                if sprite is not None:
                    orig_anchor = sprite.anchor
                    sprite.anchor = "topleft"
                    sprite.draw(e2d.canvas, ax, ay, scale_x=scale, scale_y=scale, alpha=opacity)
                    sprite.anchor = orig_anchor

            # 4. Render Floating Notifications (e.g. Hazır ol, 3, 2, 1, BAŞLA!)
            from surascript.engine.engine_2d import Draw2D
            now = time.time()
            active_notifs = [n for n in ctx.get("notifications", []) if now - n.get("time", 0) < n.get("duration", 3)]
            if active_notifs:
                latest = active_notifs[-1]
                n_text = str(latest["text"])
                box_w = max(200, len(n_text) * 14 + 40)
                bx = (e2d.virtual_width - box_w) // 2
                Draw2D.rect(e2d.canvas, bx, 20, box_w, 42, color=(10, 15, 25, 235), fill=True, border_radius=8)
                Draw2D.rect(e2d.canvas, bx, 20, box_w, 42, color="#00e5ff", fill=False, border_radius=8)
                Draw2D.text(e2d.canvas, bx + 20, 30, n_text, font_size=18, color="#ffd700")

            # 5. Render Active Dialogue & Handle Choices if present
            active_dialogue = ctx.get("active_dialogue")
            dialogue_choices = ctx.get("dialogue_choices", [])
            if active_dialogue:
                speaker = active_dialogue.get("speaker", "BİLGİ")
                message = active_dialogue.get("message", "")
                dw = min(460, e2d.virtual_width - 40)
                dh = 110 + len(dialogue_choices) * 36
                dx = (e2d.virtual_width - dw) // 2
                dy = (e2d.virtual_height - dh) // 2

                # Dark backdrop overlay
                Draw2D.rect(e2d.canvas, 0, 0, e2d.virtual_width, e2d.virtual_height, color=(0, 0, 0, 150), fill=True)
                # Main panel
                border_col = "#ff0055" if "Kaybettin" in message else "#00e5ff"
                Draw2D.rect(e2d.canvas, dx, dy, dw, dh, color=(14, 20, 35, 245), fill=True, border_radius=12)
                Draw2D.rect(e2d.canvas, dx, dy, dw, dh, color=border_col, fill=False, border_radius=12, width=2)

                # Title & text
                Draw2D.text(e2d.canvas, dx + 20, dy + 16, f"★ {speaker} ★", font_size=18, color="#ffd700")
                Draw2D.text(e2d.canvas, dx + 20, dy + 44, message, font_size=15, color="#ffffff")

                # Interactive Options
                chosen_idx = None
                for idx, choice in enumerate(dialogue_choices):
                    opt_y = dy + 76 + idx * 34
                    opt_label = choice.get("text", f"Seçenek {idx+1}")
                    btn_text = f"[{idx + 1}]  {opt_label}"
                    Draw2D.rect(e2d.canvas, dx + 20, opt_y, dw - 40, 28, color=(24, 38, 62, 230), fill=True, border_radius=6)
                    Draw2D.text(e2d.canvas, dx + 32, opt_y + 5, btn_text, font_size=14, color="#00ffcc")

                    if e2d.is_key_pressed(str(idx + 1)):
                        chosen_idx = idx
                    elif idx == 0 and (e2d.is_key_pressed("return") or e2d.is_key_pressed("enter")):
                        chosen_idx = 0
                    elif idx == 1 and e2d.is_key_pressed("escape"):
                        chosen_idx = 1

                if chosen_idx is not None and chosen_idx < len(dialogue_choices):
                    target_label = dialogue_choices[chosen_idx].get("label")
                    ctx.pop("active_dialogue", None)
                    ctx["dialogue_choices"] = []
                    if target_label and runner is not None:
                        runner.jump_to_label(str(target_label))

            e2d.update()
            e2d.render()
        except Exception:
            pass

@commands_hub.register(".surascriptengine.spawn.tile", "Spawn world tile", legacy_name="ENGINE2D:SPAWN_TILE")
def cmd_engine_spawn_tile(ctx, x, y, char, color="white", solid=False):
    pos = (int(x), int(y))
    ctx["world_grid"][pos] = char
    if str(solid).lower() in ("true", "1", "yes"):
        ctx["solid_tiles"].add(pos)

@commands_hub.register(".surascriptengine.spawn.moveable.player2d", "Spawn moveable 2D player")
def cmd_engine_spawn_player2d(ctx, x=5, y=5, char="@", color="bright_yellow"):
    ctx["player_x"] = int(x)
    ctx["player_y"] = int(y)
    ctx["player_char"] = str(char)
    ctx["player_color"] = str(color)

@commands_hub.register(".surascriptengine.spawn.moveable.player3d", "Spawn moveable 3D player in SuraGL")
def cmd_engine_spawn_player3d(ctx, x=0.0, y=1.8, z=5.0):
    ctx["player_x"] = float(x)
    ctx["player_y"] = float(y)
    ctx["player_z"] = float(z)
    if "suragl" in ctx:
        ctx["suragl"].camera.position = [float(x), float(y), float(z)]
        ctx["suragl"].camera.update_vectors()

@commands_hub.register(".surascriptengine.set.camera", "Set 2D/3D camera coordinates", legacy_name="ENGINE2D:SET_CAMERA")
def cmd_engine_set_camera(ctx, x, y, z=None):
    ctx["renderer"].camera_x = int(float(x))
    ctx["renderer"].camera_y = int(float(y))
    if z is not None and "suragl" in ctx:
        ctx["suragl"].camera.position = [float(x), float(y), float(z)]
        ctx["suragl"].camera.update_vectors()

@commands_hub.register(".surascriptengine.set.timescale", "Slow-motion or fast-forward timescale")
@commands_hub.register(".engine2d.timescale", "Set 2D engine time scale: .engine2d.timescale/0.5")
def cmd_engine_set_timescale(ctx, timescale=1.0):
    ts = float(timescale)
    ctx["timescale"] = ts
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "time"):
        e2d.time.set_time_scale(ts)

@commands_hub.register(".engine2d.hitstop", "Freeze 2D gameplay briefly for impact juice: .engine2d.hitstop/0.08")
def cmd_engine2d_hitstop(ctx, duration=0.08):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "time"):
        e2d.time.trigger_hitstop(float(duration))

@commands_hub.register(".engine.set.resolution", "Set 2D terminal resolution: .engine.set.resolution/width/height")
@commands_hub.register(".surascriptengine.set.resolution", "Set 2D terminal resolution")
def cmd_engine_set_resolution(ctx, width=80, height=24):
    if "renderer" in ctx:
        ctx["renderer"].width = int(width)
        ctx["renderer"].height = int(height)
        if hasattr(ctx["renderer"], "_reinit_buffers"):
            ctx["renderer"]._reinit_buffers()

@commands_hub.register(".engine.set.framerate", "Set target engine FPS: .engine.set.framerate/60")
@commands_hub.register(".surascriptengine.set.framerate", "Set target engine FPS")
def cmd_engine_set_framerate(ctx, fps=60):
    ctx["target_fps"] = int(fps)

@commands_hub.register(".surascriptengine.spawn.particle", "Spawn particle effect at x,y")
def cmd_engine_spawn_particle(ctx, effect_name, x, y, z=0):
    ctx.setdefault("particles", []).append({
        "effect": str(effect_name), "x": float(x), "y": float(y), "z": float(z), "time": time.time()
    })

@commands_hub.register(".suragl.set.fog", "Set atmospheric fog: .suragl.set.fog/color/density")
def cmd_suragl_set_fog(ctx, color="0.1,0.15,0.2", density=0.08):
    if "suragl" in ctx:
        if isinstance(color, str) and "," in color:
            rgb = [float(c) for c in color.split(",")]
        else:
            rgb = [0.1, 0.15, 0.2]
        ctx["suragl"].fog_color = rgb
        ctx["suragl"].fog_density = float(density)

@commands_hub.register(".particle.create.emitter", "Create particle emitter at x,y or with style: .particle.create.emitter/id/x/y or .particle.create.emitter/id/style/count")
def cmd_particle_create_emitter(ctx, emitter_id, *args):
    em_id = str(emitter_id)
    if len(args) >= 1:
        try:
            x = float(args[0])
            y = float(args[1]) if len(args) > 1 else 0.0
            z = float(args[2]) if len(args) > 2 else 0.0
            style = "fire"
            count = 20
        except (ValueError, TypeError):
            x, y, z = 0.0, 0.0, 0.0
            style = str(args[0])
            count = int(args[1]) if len(args) > 1 else 50
    else:
        x, y, z = 0.0, 0.0, 0.0
        style = "fire"
        count = 20

    ctx.setdefault("emitters", {})[em_id] = {
        "x": x, "y": y, "z": z, "style": style, "count": count, "active": True
    }

@commands_hub.register(".particle.set.style", "Set particle emitter style (kan_sicramasi, yagmur, kar, ates)")
def cmd_particle_set_style(ctx, emitter_id, style_name):
    if str(emitter_id) in ctx.get("emitters", {}):
        ctx["emitters"][str(emitter_id)]["style"] = str(style_name)

@commands_hub.register(".particle.burst", "Instant burst of particles: .particle.burst/emitter/count or .particle.burst/x/y/color/count")
def cmd_particle_burst(ctx, *args):
    if not args:
        return
    try:
        x = float(args[0])
        y = float(args[1]) if len(args) > 1 else 0.0
        color = str(args[2]) if len(args) > 2 else "yellow"
        count = int(args[3]) if len(args) > 3 else 20
        emitter = "burst_pos"
    except (ValueError, TypeError):
        emitter = str(args[0])
        count = int(args[1]) if len(args) > 1 else 20
        color = "white"
        x, y = 0.0, 0.0

    ctx.setdefault("particle_bursts", []).append({
        "emitter": emitter, "x": x, "y": y, "color": color, "count": count, "time": time.time()
    })

# SuraGL Core Commands
@commands_hub.register(".suragl.init", "Initialize 3D SuraGL engine: .suragl.init/width/height/title", legacy_name="SURAGL:INIT")
def cmd_suragl_init(ctx, width=1280, height=720, title="SuraGL 3D Hybrid Engine"):
    try:
        from surascript.engine.suragl import SuraGLEngine
        ctx["suragl"] = SuraGLEngine(width=int(width), height=int(height), title=str(title))
        return ctx["suragl"]
    except Exception as e:
        import sys
        print(f"[SuraGL Bilgi] Donanım OpenGL 3.3 başlatılamadı ({e}). 2D/Hibrit mod devrede.", file=sys.stderr)
        from surascript.engine.suragl import SuraGLFallbackEngine
        ctx["suragl"] = SuraGLFallbackEngine(width=int(width), height=int(height), title=str(title))
        return ctx["suragl"]

@commands_hub.register(".suragl.set.camera", "Set SuraGL 3D Camera: .suragl.set.camera/x/y/z/pitch/yaw", legacy_name="SURAGL:SET_CAMERA")
def cmd_suragl_set_camera(ctx, x, y, z, pitch=-5.0, yaw=-90.0):
    if "suragl" in ctx:
        cam = ctx["suragl"].camera
        cam.position[0] = float(x)
        cam.position[1] = float(y)
        cam.position[2] = float(z)
        cam.pitch = float(pitch)
        cam.yaw = float(yaw)
        cam.update_vectors()

@commands_hub.register(".suragl.add.light", "Add dynamic PBR light: .suragl.add.light/id/x/y/z/r/g/b/intensity/radius", legacy_name="SURAGL:ADD_LIGHT")
def cmd_suragl_add_light(ctx, l_id, x, y, z, r=1.0, g=0.7, b=0.3, intensity=3.5, radius=12.0):
    if "suragl" in ctx:
        from surascript.engine.suragl import PointLight
        light = PointLight(
            light_id=str(l_id),
            position=(float(x), float(y), float(z)),
            color=(float(r), float(g), float(b)),
            intensity=float(intensity),
            radius=float(radius),
            flicker=True
        )
        ctx["suragl"].lighting.add_point_light(light)

@commands_hub.register(".suragl.add.light.set.color", "Set light color or add colored light: .suragl.add.light.set.color/id/r/g/b")
@commands_hub.register(".suragl.light.set.color", "Set light color: .suragl.light.set.color/id/r/g/b")
def cmd_suragl_light_set_color(ctx, l_id, r=1.0, g=1.0, b=1.0):
    if "suragl" in ctx:
        rgb = (float(r), float(g), float(b))
        for l in ctx["suragl"].lighting.point_lights:
            if getattr(l, "id", None) == str(l_id) or getattr(l, "light_id", None) == str(l_id):
                l.color = rgb
                return
        from surascript.engine.suragl import PointLight
        pos = ctx["suragl"].camera.position
        light = PointLight(light_id=str(l_id), position=tuple(pos), color=rgb, intensity=3.0, radius=10.0)
        ctx["suragl"].lighting.add_point_light(light)

@commands_hub.register(".suragl.set.lut", "Set Color LUT theme: .suragl.set.lut/theme", legacy_name="SURAGL:SET_LUT")
def cmd_suragl_set_lut(ctx, theme):
    lut_map = {
        "natural": 0, "soft": 0, "bsl": 0, "minecraft": 0, "cozy": 0, "eye_comfort": 0, "goz_yormayan": 0,
        "cyberpunk": 1, "matrix": 2, "noir": 3,
        "dungeon_amber": 4, "blood_boss": 5, "soft_meadow": 6
    }
    idx = lut_map.get(str(theme).lower().strip(), 0)
    if "suragl" in ctx:
        ctx["suragl"].lut_theme = idx

@commands_hub.register(".suragl.set.scene_mode", "Set 3D scene mode: .suragl.set.scene_mode/blank (or infinite_world, cyberpunk, dungeon)")
@commands_hub.register(".suragl.scene.mode", "Alias for scene mode")
@commands_hub.register(".surascript.3d.scene_mode", "Alias for scene mode")
@commands_hub.register(".3d.scene_mode", "Alias for scene mode")
def cmd_suragl_set_scene_mode(ctx, mode="dungeon"):
    from surascript.engine.sura_logger import sura_logger
    sura_logger.info("SURAGL", f"cmd_suragl_set_scene_mode -> {mode}")
    suragl = ctx.get("suragl")
    if suragl:
        suragl.set_scene_mode(mode)
    ctx.setdefault("data_3d", {})["scene_mode"] = str(mode)
    ctx["gameplay"].log(f"3D SAHNE MODU: {mode}")

@commands_hub.register(".suragl.set.skybox", "Set procedural 360-degree Skybox: .suragl.set.skybox/day (or sunset, night, cyberpunk)", legacy_name="SURAGL:SET_SKYBOX")
@commands_hub.register(".suragl.skybox", "Alias for skybox")
@commands_hub.register(".surascript.3d.skybox", "Alias for skybox")
@commands_hub.register(".3d.skybox", "Alias for skybox")
def cmd_suragl_set_skybox(ctx, theme="day"):
    suragl = ctx.get("suragl")
    if suragl:
        suragl.set_skybox(theme)
    ctx.setdefault("data_3d", {})["skybox_theme"] = str(theme)
    ctx["gameplay"].log(f"3D SKYBOX TEMASI: {theme}")

@commands_hub.register(".suragl.set.post", "Set Post-processing options", legacy_name="SURAGL:SET_POST")
def cmd_suragl_set_post(ctx, bloom=1, godrays=1, ssao=1, ascii_hybrid=1):
    if "suragl" in ctx:
        ctx["suragl"].enable_bloom = bool(int(bloom))
        ctx["suragl"].enable_godrays = bool(int(godrays))
        ctx["suragl"].enable_ssao = bool(int(ssao))
        ctx["suragl"].enable_ascii_hybrid = bool(int(ascii_hybrid))

@commands_hub.register(".suragl.set.bloom", "Toggle HDR Bloom: .suragl.set.bloom/true")
def cmd_suragl_set_bloom(ctx, enabled=True):
    if "suragl" in ctx:
        ctx["suragl"].enable_bloom = str(enabled).lower() in ("true", "1")

@commands_hub.register(".suragl.set.ssao", "Toggle SSAO: .suragl.set.ssao/true")
def cmd_suragl_set_ssao(ctx, enabled=True):
    if "suragl" in ctx:
        ctx["suragl"].enable_ssao = str(enabled).lower() in ("true", "1")

@commands_hub.register(".suragl.set.godrays", "Toggle Volumetric God Rays: .suragl.set.godrays/true")
def cmd_suragl_set_godrays(ctx, enabled=True):
    if "suragl" in ctx:
        ctx["suragl"].enable_godrays = str(enabled).lower() in ("true", "1")

@commands_hub.register(".suragl.set.quality", "Set visual & performance preset: .suragl.set.quality/high (ultra, high, medium, fast)")
def cmd_suragl_set_quality(ctx, preset="high"):
    if "suragl" in ctx:
        ctx["suragl"].set_quality(str(preset))

@commands_hub.register(".suragl.set.render_scale", "Set internal render resolution scale: .suragl.set.render_scale/0.85")
def cmd_suragl_set_render_scale(ctx, scale=0.85):
    if "suragl" in ctx:
        ctx["suragl"].set_render_scale(float(scale))

@commands_hub.register(".suragl.run.loop", "Start SuraGL interactive 60+ FPS loop", legacy_name="SURAGL:RUN_LOOP")
def cmd_suragl_run_loop(ctx):
    if "suragl" in ctx:
        ctx["suragl"].run()

commands_hub.register(".surascript.3d.init", "Initialize 3D SuraGL engine: .surascript.3d.init/width/height/title")(cmd_suragl_init)
commands_hub.register(".surascript.3d.run", "Start SuraGL interactive 60+ FPS loop")(cmd_suragl_run_loop)


# ==============================================================================
# 4. GÖRSEL VE VARLIK YÖNETİMİ (Assets & Image)
# ==============================================================================

@commands_hub.register(".assets.create.map", "Create new empty map")
def cmd_assets_create_map(ctx, map_name, width=40, height=20):
    ctx.setdefault("custom_maps", {})[str(map_name)] = {
        "width": int(width), "height": int(height), "tiles": {}
    }

@commands_hub.register(".assets.load.map", "Load map by name from assets folder or registered maps", legacy_name="ASSETS:LOAD_MAP")
def cmd_assets_load_map(ctx, name):
    tile_grid, solid_tiles, spawns = ctx["assets"].parse_map(str(name))
    ctx["world_grid"] = tile_grid
    ctx["solid_tiles"] = solid_tiles
    if spawns.get("player"):
        ctx["player_x"], ctx["player_y"] = spawns["player"][0]
    for idx, (gx, gy) in enumerate(spawns.get("goblin", [])):
        ctx["enemy_engine"].spawn(f"goblin_{idx}", "Goblin", gx, gy, char="g", color="bright_green", hp=20, attack=4)
    for idx, (sx, sy) in enumerate(spawns.get("skeleton", [])):
        ctx["enemy_engine"].spawn(f"skel_{idx}", "Skeleton", sx, sy, char="S", color="bright_white", hp=35, attack=6)

@commands_hub.register(".assets.register.sprite", "Register sprite file or data without ANSI conversion", legacy_name="ASSETS:REGISTER_SPRITE")
def cmd_assets_register_sprite(ctx, name, path_or_lines, *args, color="white"):
    if args:
        known_colors = {"white", "black", "red", "green", "blue", "yellow", "cyan", "magenta", "gray", "gold"}
        if len(args) >= 1 and args[-1].lower() in known_colors and "." not in args[-1]:
            color = args[-1]
            path_or_lines = "/".join([str(path_or_lines)] + [str(a) for a in args[:-1]])
        else:
            path_or_lines = "/".join([str(path_or_lines)] + [str(a) for a in args])

    p_str = str(path_or_lines).strip().strip('"\'')
    is_img = any(p_str.lower().endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".bmp"))

    # Resolve sprite image path across possible locations
    found_path = None
    candidates = [
        p_str,
        os.path.join(ctx.get("script_dir", ""), p_str),
        os.path.join("projects", "araba", p_str),
        os.path.join("projects", "araba", "assets", "sprites", os.path.basename(p_str)),
    ]
    for c in candidates:
        if c and os.path.exists(c):
            found_path = os.path.abspath(c)
            break

    if is_img and found_path:
        ctx.setdefault("registered_image_assets", {})[str(name)] = found_path
        e2d = ctx.get("engine2d")
        if e2d is not None:
            from surascript.engine.engine_2d import Sprite2D
            s = Sprite2D.from_file(found_path, name=str(name))
            if s is not None:
                e2d.register_sprite(str(name), s)
    else:
        lines_list = [l.strip() for l in p_str.split("|")]
        ctx["assets"].register_sprite(str(name), lines_list, color=str(color))

@commands_hub.register(".assets.register.map", "Register ASCII map", legacy_name="ASSETS:REGISTER_MAP")
def cmd_assets_register_map(ctx, name, map_text):
    ctx["assets"].register_map(str(name), str(map_text))

@commands_hub.register(".assets.register.animation", "Register multi-frame animation", legacy_name="ASSETS:REGISTER_ANIMATION")
def cmd_assets_register_animation(ctx, name, frames_data, fps_ticks=10, color="white"):
    frame_chunks = str(frames_data).split("#")
    sprites = []
    for idx, chunk in enumerate(frame_chunks):
        lines = [r.rstrip() for r in chunk.split("|")]
        sprite = ctx["assets"].register_sprite(f"{name}_f{idx}", lines, color=str(color))
        sprites.append(sprite)
    ctx["assets"].register_animation(str(name), sprites, frame_rate_ticks=int(fps_ticks))

@commands_hub.register(".image.draw.box", "Draw bordered box", legacy_name="IMAGE:DRAW_BOX")
def cmd_image_draw_box(ctx, x, y, w, h, title="", fg="white"):
    if "renderer" in ctx and ctx["renderer"] is not None:
        ctx["renderer"].draw_box(int(x), int(y), int(w), int(h), title=str(title), fg=str(fg))
    e2d = ctx.get("engine2d")
    if e2d is not None and getattr(e2d, "canvas", None) is not None:
        try:
            from surascript.engine.engine_2d import Draw2D, Color2D
            cw, ch = 16, 28
            bx, by = int(x) * cw, int(y) * ch
            bw, bh = int(w) * cw, int(h) * ch
            # Draw sleek translucent panel
            Draw2D.rect(e2d.canvas, bx, by, bw, bh, color=(16, 20, 30, 220), fill=True, border_radius=6)
            Draw2D.rect(e2d.canvas, bx, by, bw, bh, color=str(fg), fill=False, border_radius=6)
            if title:
                t_str = f" {title} "
                Draw2D.text(e2d.canvas, bx + 16, by + 6, t_str, font_size=18, color=str(fg))
        except Exception:
            pass

@commands_hub.register(".surascriptengine.move.player", "Move player delta: dx, dy", legacy_name="ENGINE2D:MOVE_PLAYER")
def cmd_engine_move_player(ctx, dx, dy):
    new_x = ctx["player_x"] + int(dx)
    new_y = ctx["player_y"] + int(dy)
    if (new_x, new_y) not in ctx.get("solid_tiles", set()):
        ctx["player_x"] = new_x
        ctx["player_y"] = new_y
        return True
    return False

@commands_hub.register(".music.beep", "Play audio tone", legacy_name="MUSIC:BEEP")
def cmd_music_beep(ctx, freq=440, duration_ms=100):
    ctx["audio"].beep(int(freq), int(duration_ms))

@commands_hub.register(".suragl.render.frame", "Render single SuraGL frame", legacy_name="SURAGL:RENDER_FRAME")
def cmd_suragl_render_frame(ctx):
    if "suragl" in ctx:
        ctx["suragl"].update(0.016)
        ctx["suragl"].render_frame()

@commands_hub.register(".image.draw.text", "Draw text at coordinates", legacy_name="IMAGE:DRAW_TEXT")
def cmd_image_draw_text(ctx, x, y, text, fg="white"):
    if "renderer" in ctx and ctx["renderer"] is not None:
        ctx["renderer"].draw_text(int(x), int(y), str(text), fg=str(fg))
    e2d = ctx.get("engine2d")
    if e2d is not None and getattr(e2d, "canvas", None) is not None:
        try:
            from surascript.engine.engine_2d import Draw2D
            cw, ch = 16, 28
            tx = int(x) * cw
            ty = int(y) * ch
            Draw2D.text(e2d.canvas, tx, ty, str(text), font_size=18, color=str(fg), outline_color=(0, 0, 0))
        except Exception:
            pass

@commands_hub.register(".image.draw.bar", "Draw progress bar", legacy_name="IMAGE:DRAW_BAR")
def cmd_image_draw_bar(ctx, x, y, width, current, maximum, color="bright_green", label=""):
    if "renderer" in ctx and ctx["renderer"] is not None:
        ctx["renderer"].draw_bar(int(x), int(y), int(width), int(current), int(maximum), fill_fg=str(color), label=str(label))
    e2d = ctx.get("engine2d")
    if e2d is not None and getattr(e2d, "canvas", None) is not None:
        try:
            from surascript.engine.engine_2d import Draw2D
            cw, ch = 16, 28
            bx = int(x) * cw
            by = int(y) * ch
            bw = int(width) * cw
            bh = 22
            cur = float(current)
            m = max(1.0, float(maximum))
            pct = max(0.0, min(1.0, cur / m))
            # Background
            Draw2D.rect(e2d.canvas, bx, by, bw, bh, color=(30, 34, 45, 230), fill=True, border_radius=4)
            # Fill bar
            if pct > 0:
                Draw2D.rect(e2d.canvas, bx + 2, by + 2, int((bw - 4) * pct), bh - 4, color=str(color), fill=True, border_radius=3)
            # Outline
            Draw2D.rect(e2d.canvas, bx, by, bw, bh, color=(70, 80, 100), fill=False, border_radius=4)
            # Text label
            lbl_text = f"{label} {int(cur)}/{int(m)}" if label else f"{int(cur)}/{int(m)}"
            Draw2D.text(e2d.canvas, bx + 8, by + 2, lbl_text, font_size=14, color="white")
        except Exception:
            pass

@commands_hub.register(".image.add.assets", "Place visual asset at 2D/3D (X, Y, Z) coordinates")
def cmd_image_add_assets(ctx, name, x, y, z=0):
    obj_name = str(name)
    placed_dict = ctx.setdefault("placed_assets_dict", {})
    if obj_name in placed_dict:
        asset = placed_dict[obj_name]
        asset["x"] = float(x)
        asset["y"] = float(y)
        asset["z"] = float(z)
    else:
        asset = {
            "name": obj_name, "x": float(x), "y": float(y), "z": float(z)
        }
        placed_dict[obj_name] = asset
        ctx.setdefault("placed_assets", []).append(asset)

@commands_hub.register(".image.play.anim", "Play animation on sprite: .image.play.anim/player/saldiri")
def cmd_image_play_anim(ctx, sprite_name, anim_name):
    ctx.setdefault("active_animations", {})[str(sprite_name)] = str(anim_name)

@commands_hub.register(".image.set.opacity", "Set asset opacity 0-100")
def cmd_image_set_opacity(ctx, asset_name, opacity=100):
    ctx.setdefault("asset_opacities", {})[str(asset_name)] = max(0, min(100, int(opacity)))

@commands_hub.register(".image.set.scale", "Scale asset dimensions")
def cmd_image_set_scale(ctx, asset_name, scale=1.0):
    ctx.setdefault("asset_scales", {})[str(asset_name)] = float(scale)


# ==============================================================================
# 5. SES VE MÜZİK (Music)
# ==============================================================================

@commands_hub.register(".music.play.sfx", "Play sound effect", legacy_name="MUSIC:PLAY_SFX")
@commands_hub.register(".audio.play.sfx", "Play sound effect")
def cmd_music_play_sfx(ctx, sfx_name):
    ctx["audio"].play_sfx(str(sfx_name))

@commands_hub.register(".music.set.volume", "Set audio volume (0.0 to 1.0 or 0 to 100)", legacy_name="MUSIC:SET_VOLUME")
@commands_hub.register(".audio.set.volume", "Set audio volume")
def cmd_music_set_volume(ctx, volume):
    val = float(volume)
    if val > 1.0:
        val /= 100.0
    ctx["audio"].set_volume(val)

@commands_hub.register(".music.play.bgm", "Play background music", legacy_name="MUSIC:PLAY_BGM")
@commands_hub.register(".audio.play.bgm", "Play background music")
def cmd_music_play_bgm(ctx, bgm_name):
    ctx["audio"].play_bgm(str(bgm_name))

@commands_hub.register(".music.stop.bgm", "Stop background music", legacy_name="MUSIC:STOP_BGM")
@commands_hub.register(".audio.stop.bgm", "Stop background music")
def cmd_music_stop_bgm(ctx):
    ctx["audio"].stop_bgm()

@commands_hub.register(".music.play.3dsfx", "Play spatial 3D audio: .music.play.3dsfx/footstep/x/y/z")
@commands_hub.register(".audio.play.3dsfx", "Play spatial 3D audio")
def cmd_music_play_3dsfx(ctx, sfx_name, x, y, z=0):
    # Calculate distance to player for volume attenuation and panning
    px = ctx.get("player_x", 0)
    py = ctx.get("player_y", 0)
    pz = ctx.get("player_z", 0)
    dist = math.sqrt((float(x) - px)**2 + (float(y) - py)**2 + (float(z) - pz)**2)
    vol = max(0.05, min(1.0, 1.0 / (1.0 + dist * 0.1)))
    ctx["audio"].play_sfx(str(sfx_name))

@commands_hub.register(".audio.play.birds", "Play realistic songbird ambient audio: .audio.play.birds/[loop]")
@commands_hub.register(".audio.birds", "Alias for bird ambient audio")
@commands_hub.register(".surascript.audio.birds", "Alias for bird ambient audio")
@commands_hub.register(".music.ambient.birds", "Alias for bird ambient audio")
@commands_hub.register(".music.play.birds", "Alias for bird ambient audio")
def cmd_audio_play_birds(ctx, loop="true"):
    is_loop = str(loop).lower() in ("true", "1", "yes", "loop")
    if "audio" in ctx:
        ctx["audio"].play_birds(loop=is_loop)
    if "gameplay" in ctx:
        ctx["gameplay"].log("Kuş sesleri ve orman ortamı başlatıldı.")

@commands_hub.register(".music.fade.bgm", "Fade BGM in or out over time: .music.fade.bgm/out/3s")
@commands_hub.register(".audio.fade.bgm", "Fade BGM in or out over time")
def cmd_music_fade_bgm(ctx, direction="out", duration="2s"):
    sec = float(str(duration).lower().replace("s", "")) if "s" in str(duration).lower() else float(duration)
    ctx["audio"].stop_bgm() if str(direction).lower() == "out" else None


# ==============================================================================
# 6. GİRDİ VE ETKİLEŞİM (Input)
# ==============================================================================

@commands_hub.register(".input.bind.key", "Bind keyboard key to action: .input.bind.key/z/.move.slide", legacy_name="INPUT:BIND_KEY")
def cmd_input_bind_key(ctx, key, action):
    ctx["key_bindings"][str(key).lower()] = str(action)

@commands_hub.register(".input.clear.keys", "Clear key bindings", legacy_name="INPUT:CLEAR_KEYS")
def cmd_input_clear_keys(ctx):
    ctx["key_bindings"].clear()

@commands_hub.register(".input.question", "Ask puzzle or dialogue question: .input.question/q1/Kaç elman var?")
def cmd_input_question(ctx, q_id, text):
    ctx.setdefault("active_question", {"id": str(q_id), "text": str(text)})

@commands_hub.register(".input.answer", "Define correct answer and action: .input.answer/ans1/q1/3")
def cmd_input_answer(ctx, a_id, q_id, answer, target_label=""):
    ctx.setdefault("answers", {})[str(a_id)] = {
        "question": str(q_id), "answer": str(answer), "label": str(target_label)
    }

@commands_hub.register(".input.bind.mouse", "Bind mouse click to command: .input.bind.mouse/sol_tik/.weapon.shoot")
def cmd_input_bind_mouse(ctx, mouse_button, command_target):
    ctx.setdefault("mouse_bindings", {})[str(mouse_button).lower()] = str(command_target)

@commands_hub.register(".input.bind.gamepad", "Bind gamepad button to action: .input.bind.gamepad/A/.move.jump")
def cmd_input_bind_gamepad(ctx, button_name, action):
    ctx.setdefault("gamepad_bindings", {})[str(button_name).upper()] = str(action)


# ==============================================================================
# 7. YAPAY ZEKA VE DÜŞMANLAR (Enemy & AI)
# ==============================================================================

@commands_hub.register(".enemy.spawn", "Spawn enemy at 2D/3D coords: .enemy.spawn/x/y/[z] or .enemy.spawn/id/name/x/y/hp/atk", legacy_name="ENEMY:SPAWN")
def cmd_enemy_spawn(ctx, *args):
    if not args:
        return
    try:
        float(args[0])
        is_pos_first = True
    except (ValueError, TypeError):
        is_pos_first = False

    if is_pos_first:
        x = int(float(args[0]))
        y = int(float(args[1])) if len(args) > 1 else 0
        z = int(float(args[2])) if len(args) > 2 and str(args[2]).replace(".", "", 1).isdigit() else 0
        eid = str(args[3]) if len(args) > 3 else f"e_{int(time.time() * 1000) % 10000}"
        name = str(args[4]) if len(args) > 4 else "Enemy"
        char = str(args[5]) if len(args) > 5 else "g"
        color = str(args[6]) if len(args) > 6 else "bright_green"
        hp = int(args[7]) if len(args) > 7 else 25
        atk = int(args[8]) if len(args) > 8 else 5
    else:
        eid = str(args[0])
        name = str(args[1]) if len(args) > 1 else eid
        x = int(float(args[2])) if len(args) > 2 else 0
        y = int(float(args[3])) if len(args) > 3 else 0
        hp = int(args[4]) if len(args) > 4 else 25
        atk = int(args[5]) if len(args) > 5 else 5
        char = "g"
        color = "bright_red"
        aggro = int(args[6]) if len(args) > 6 and str(args[6]).isdigit() else 8
        ai_type = str(args[7]) if len(args) > 7 else "CHASE"

    if "enemy_engine" in ctx:
        ctx["enemy_engine"].spawn(eid, name, x, y, char, color, hp, atk)

@commands_hub.register(".enemy.remove", "Remove enemy by id", legacy_name="ENEMY:REMOVE")
def cmd_enemy_remove(ctx, e_id):
    ctx["enemy_engine"].remove(str(e_id))

@commands_hub.register(".enemy.update.ai", "Update AI cycle for enemies", legacy_name="ENEMY:UPDATE_AI")
def cmd_enemy_update_ai(ctx):
    player_pos = (ctx.get("player_x", 0), ctx.get("player_y", 0))
    ctx["enemy_engine"].update(player_pos, ctx.get("solid_tiles", set()))

@commands_hub.register(".enemy.llm.key", "Connect external LLM (Claude/Gemini/OpenAI) to enemy behavior")
def cmd_enemy_llm_key(ctx, api_key_or_token):
    ctx["enemy_llm_token"] = str(api_key_or_token)

@commands_hub.register(".enemy.set.fov", "Set enemy field of view (FOV): .enemy.set.fov/enemy_id/angle/distance")
def cmd_enemy_set_fov(ctx, enemy_id, fov_angle=90.0, distance=20.0, *extra):
    ctx.setdefault("enemy_fovs", {})[str(enemy_id)] = {
        "angle": float(fov_angle),
        "distance": float(distance)
    }

@commands_hub.register(".enemy.set.patrol", "Set enemy patrol waypoints: .enemy.set.patrol/id/x1/y1/x2/y2")
def cmd_enemy_set_patrol(ctx, enemy_id, x1, y1, x2, y2):
    ctx.setdefault("enemy_patrols", {})[str(enemy_id)] = [
        (int(x1), int(y1)), (int(x2), int(y2))
    ]

@commands_hub.register(".enemy.set.aggro", "Aggro enemy to target object or player")
def cmd_enemy_set_aggro(ctx, enemy_id, target="player"):
    if str(enemy_id) in ctx["enemy_engine"].enemies:
        ctx["enemy_engine"].enemies[str(enemy_id)].state = "CHASE"

@commands_hub.register(".ai.set.navmesh", "Generate AI walkable navmesh from active map")
def cmd_ai_set_navmesh(ctx, map_name):
    ctx.setdefault("navmesh", {})["map"] = str(map_name)

@commands_hub.register(".ai.move_to", "Smart A* navigation avoiding walls to target x,y")
def cmd_ai_move_to(ctx, object_id, target_x, target_y):
    ctx.setdefault("ai_destinations", {})[str(object_id)] = (int(target_x), int(target_y))

@commands_hub.register(".boss.spawn", "Spawn multi-phase boss encounter: .boss.spawn/dragon/Kara_Ejder/25/12/300/3")
@commands_hub.register(".enemy.boss.spawn", "Alias for boss spawn")
def cmd_boss_spawn(ctx, boss_id, name, x, y, hp=200, phases=2):
    ee = ctx.get("enemy_engine")
    if ee:
        boss = ee.spawn(str(boss_id), str(name), int(x), int(y), char="B", color="bright_magenta", hp=int(hp), attack=18, aggro_radius=15, ai_type="CHASE")
        boss.phases = int(phases)
        boss.current_phase = 1
        boss.is_boss = True
    ctx.setdefault("active_bosses", {})[str(boss_id)] = {
        "name": str(name), "hp": int(hp), "max_hp": int(hp), "phases": int(phases), "current_phase": 1
    }
    ctx["gameplay"].log(f"ELEBAŞI SAVAŞI BAŞLADI: {name} ortaya çıktı! (HP: {hp}, Faz Sayısı: {phases})")
    if "audio" in ctx:
        ctx["audio"].play_sfx("POWERUP")
    if "suragl" in ctx:
        ctx["suragl"].set_lut("blood_boss")


# ==============================================================================
# 8. KULLANICI ARAYÜZÜ (UI)
# ==============================================================================

@commands_hub.register(".ui.show.dialogue", "Show dialogue box", legacy_name="UI:SHOW_DIALOGUE")
def cmd_ui_show_dialogue(ctx, speaker, message):
    ctx["active_dialogue"] = {"speaker": str(speaker), "message": str(message)}
    if "renderer" in ctx and ctx["renderer"] is not None:
        w = min(ctx["renderer"].width - 4, 70)
        h = 6
        x = (ctx["renderer"].width - w) // 2
        y = ctx["renderer"].height - h - 1
        ctx["renderer"].draw_box(x, y, w, h, title=str(speaker), fg="bright_cyan", double=True)
        ctx["renderer"].draw_text(x + 2, y + 2, str(message)[:w - 4], fg="white")
        ctx["renderer"].render()

@commands_hub.register(".ui.typewriter.text", "Typewriter text effect", legacy_name="UI:TYPEWRITER_TEXT")
@commands_hub.register(".ui.typewriter.text", "Typewriter text effect (short legacy alias)", legacy_name="UI:TYPEWRITER")
def cmd_ui_typewriter(ctx, x, y, text, fg="white", delay_ms=25):
    delay_sec = max(0.005, int(delay_ms) / 1000.0)
    for i, ch in enumerate(str(text)):
        ctx["renderer"].set_cell(int(x) + i, int(y), ch, fg=str(fg))
        ctx["renderer"].render()
        time.sleep(delay_sec)

@commands_hub.register(".ui.draw.hud", "Draw player status HUD", legacy_name="UI:DRAW_HUD")
def cmd_ui_draw_hud(ctx):
    gp = ctx["gameplay"]
    y = ctx["renderer"].height - 2
    ctx["renderer"].draw_text(2, y, "HP: ", fg="bright_red")
    ctx["renderer"].draw_bar(6, y, 16, gp.hp, gp.max_hp, fill_fg="bright_green", empty_fg="dark_gray", label="")
    info_str = f"LVL: {gp.level}  XP: {gp.xp}/{gp.xp_to_next}  GOLD: {gp.gold}"
    ctx["renderer"].draw_text(26, y, info_str, fg="bright_yellow")

@commands_hub.register(".ui.show.notification", "Show sliding notification popup: .ui.show.notification/Seviye Atladın!/[duration]")
def cmd_ui_show_notification(ctx, text, duration=3):
    ctx.setdefault("notifications", []).append({"text": str(text), "duration": float(duration), "time": time.time()})
    ctx["gameplay"].log(f"🔔 {text}")

@commands_hub.register(".ui.show.inventory", "Open player inventory window")
def cmd_ui_show_inventory(ctx):
    ctx["show_inventory_overlay"] = True

@commands_hub.register(".ui.shake.screen", "Screen shake effect for impactful hits")
def cmd_ui_shake_screen(ctx, intensity=5.0, duration=0.3):
    ctx.setdefault("screen_shake", {})["intensity"] = float(intensity)
    ctx["screen_shake"]["duration"] = float(duration)
    ctx["screen_shake"]["start"] = time.time()
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.camera.shake(float(intensity), float(duration))

@commands_hub.register(".ui.dialogue.show", "Show NPC dialogue")
def cmd_ui_dialogue_show(ctx, npc_name, message):
    return cmd_ui_show_dialogue(ctx, npc_name, message)

commands_hub.register(".dialogue.show", "Alias for .ui.dialogue.show")(cmd_ui_dialogue_show)

@commands_hub.register(".ui.dialogue.choice", "Branching dialogue choice: .ui.dialogue.choice/text/label or .ui.dialogue.choice/id/question/opt1/opt2...")
def cmd_ui_dialogue_choice(ctx, *args):
    if not args:
        return
    if len(args) == 2:
        ctx.setdefault("dialogue_choices", []).append({
            "text": str(args[0]), "label": str(args[1])
        })
    elif len(args) >= 3:
        cid = str(args[0])
        prompt = str(args[1])
        options = [str(a) for a in args[2:]]
        ctx.setdefault("dialogue_choice_menus", {})[cid] = {
            "prompt": prompt, "options": options
        }
        ctx.setdefault("dialogue_choices", []).append({
            "id": cid, "prompt": prompt, "options": options
        })


# ==============================================================================
# 10. FİZİK VE YERÇEKİMİ (Physics)
# ==============================================================================

@commands_hub.register(".physics.set.gravity", "Set world gravity vector: .physics.set.gravity/x/y/z")
def cmd_physics_set_gravity(ctx, x=0.0, y=-9.8, z=0.0):
    ctx.setdefault("physics", {})["gravity"] = [float(x), float(y), float(z)]

@commands_hub.register(".physics.set.jump.force", "Set character jump power")
def cmd_physics_set_jump_force(ctx, force=12.0):
    ctx.setdefault("physics", {})["jump_force"] = float(force)

@commands_hub.register(".physics.set.mass", "Set object mass")
def cmd_physics_set_mass(ctx, object_id, mass=1.0):
    ctx.setdefault("physics_masses", {})[str(object_id)] = float(mass)

@commands_hub.register(".physics.enable.collision", "Enable collision detection between two objects")
def cmd_physics_enable_collision(ctx, obj1, obj2):
    ctx.setdefault("collision_pairs", set()).add((str(obj1), str(obj2)))

@commands_hub.register(".physics.hitbox.box", "Define box hitbox: .physics.hitbox.box/player/32/64")
def cmd_physics_hitbox_box(ctx, obj_id, w, h):
    ctx.setdefault("hitboxes", {})[str(obj_id)] = {"type": "box", "w": float(w), "h": float(h)}

@commands_hub.register(".physics.hitbox.circle", "Define circle hitbox: .physics.hitbox.circle/bullet/15")
def cmd_physics_hitbox_circle(ctx, obj_id, radius):
    ctx.setdefault("hitboxes", {})[str(obj_id)] = {"type": "circle", "radius": float(radius)}

@commands_hub.register(".physics.on.hit", "Trigger label on collision: .physics.on.hit/player/bullet/hasar")
def cmd_physics_on_hit(ctx, obj1, obj2, target_label):
    ctx.setdefault("on_hit_triggers", {})[(str(obj1), str(obj2))] = str(target_label)

@commands_hub.register(".physics.ragdoll", "Activate ragdoll physics on character")
def cmd_physics_ragdoll(ctx, object_id):
    ctx.setdefault("ragdolls", set()).add(str(object_id))

@commands_hub.register(".physics.push", "Apply impulse force vector: .physics.push/zombie/1/0/50")
def cmd_physics_push(ctx, object_id, fx, fy, force=50.0):
    obj_name = str(object_id)
    eff_fx = float(fx) * float(force)
    eff_fy = float(fy) * float(force)
    ctx.setdefault("applied_forces", {})[obj_name] = {
        "fx": eff_fx, "fy": eff_fy
    }
    placed_dict = ctx.get("placed_assets_dict", {})
    if obj_name in placed_dict:
        placed_dict[obj_name]["x"] += eff_fx
        placed_dict[obj_name]["y"] += eff_fy
    else:
        for a in ctx.get("placed_assets", []):
            if a.get("name") == obj_name:
                a["x"] += eff_fx
                a["y"] += eff_fy
                break


# ==============================================================================
# 11. AKILLI MATEMATİK
# ==============================================================================

@commands_hub.register(".var.set", "Set a variable in memory: .var.set/player_dmg/50")
def cmd_var_set(ctx, var_name, value):
    clean_val = str(value).strip().strip('"').strip("'")
    if clean_val.isdigit():
        ctx["variables"][str(var_name)] = int(clean_val)
    else:
        try:
            ctx["variables"][str(var_name)] = float(clean_val)
        except ValueError:
            ctx["variables"][str(var_name)] = clean_val

@commands_hub.register(".math.calc", "Evaluate algebraic math expression safely via AST: .math.calc/res/(dmg*1.5)-def")
def cmd_math_calc(ctx, target_var, expression):
    expr = str(expression)
    # Normalize $var syntax to var for AST resolver
    expr = re.sub(r"\$([a-zA-Z0-9_]+)", r"\1", expr)
    try:
        val = safe_eval_math(expr, ctx.get("variables", {}))
        ctx.setdefault("variables", {})[str(target_var)] = val
    except Exception as e:
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"[Math Error] {e}")
        ctx.setdefault("variables", {})[str(target_var)] = 0

@commands_hub.register(".math.add", "Add value to variable: .math.add/coin/10")
def cmd_math_add(ctx, var_name, amount):
    curr = ctx["variables"].get(str(var_name), 0)
    ctx["variables"][str(var_name)] = float(curr) + float(amount)

@commands_hub.register(".math.sub", "Subtract value from variable: .math.sub/hp/15")
def cmd_math_sub(ctx, var_name, amount):
    curr = ctx["variables"].get(str(var_name), 0)
    ctx["variables"][str(var_name)] = float(curr) - float(amount)

@commands_hub.register(".var.get", "Get a variable value or return default: .var.get/player_dmg/10")
def cmd_var_get(ctx, var_name, default=0):
    return ctx["variables"].get(str(var_name), default)

@commands_hub.register(".var.add", "Add amount to variable: .var.add/counter/1")
def cmd_var_add(ctx, var_name, amount=1):
    return cmd_math_add(ctx, var_name, amount)

@commands_hub.register(".if.eq", "Conditional jump if var equals value: .if.eq/var/val/target_label")
def cmd_if_eq(ctx, var_or_val1, var_or_val2, target_label):
    v1 = ctx["variables"].get(str(var_or_val1), str(var_or_val1))
    v2 = ctx["variables"].get(str(var_or_val2), str(var_or_val2))
    if str(v1).strip().lower() == str(v2).strip().lower():
        if "runner" in ctx:
            ctx["runner"].jump_to_label(str(target_label))

@commands_hub.register(".if.neq", "Conditional jump if var not equals value: .if.neq/var/val/target_label")
def cmd_if_neq(ctx, var_or_val1, var_or_val2, target_label):
    v1 = ctx["variables"].get(str(var_or_val1), str(var_or_val1))
    v2 = ctx["variables"].get(str(var_or_val2), str(var_or_val2))
    if str(v1).strip().lower() != str(v2).strip().lower():
        if "runner" in ctx:
            ctx["runner"].jump_to_label(str(target_label))

@commands_hub.register(".if.gt", "Conditional jump if var > value: .if.gt/var/val/target_label")
def cmd_if_gt(ctx, var_or_val1, var_or_val2, target_label):
    v1 = ctx["variables"].get(str(var_or_val1), var_or_val1)
    v2 = ctx["variables"].get(str(var_or_val2), var_or_val2)
    try:
        if float(v1) > float(v2):
            if "runner" in ctx:
                ctx["runner"].jump_to_label(str(target_label))
    except Exception:
        pass

@commands_hub.register(".if.lt", "Conditional jump if var < value: .if.lt/var/val/target_label")
def cmd_if_lt(ctx, var_or_val1, var_or_val2, target_label):
    v1 = ctx["variables"].get(str(var_or_val1), var_or_val1)
    v2 = ctx["variables"].get(str(var_or_val2), var_or_val2)
    try:
        if float(v1) < float(v2):
            if "runner" in ctx:
                ctx["runner"].jump_to_label(str(target_label))
    except Exception:
        pass

@commands_hub.register(".if.gte", "Conditional jump if var >= value: .if.gte/var/val/target_label")
def cmd_if_gte(ctx, var_or_val1, var_or_val2, target_label):
    v1 = ctx["variables"].get(str(var_or_val1), var_or_val1)
    v2 = ctx["variables"].get(str(var_or_val2), var_or_val2)
    try:
        if float(v1) >= float(v2):
            if "runner" in ctx:
                ctx["runner"].jump_to_label(str(target_label))
    except Exception:
        pass

@commands_hub.register(".if.lte", "Conditional jump if var <= value: .if.lte/var/val/target_label")
def cmd_if_lte(ctx, var_or_val1, var_or_val2, target_label):
    v1 = ctx["variables"].get(str(var_or_val1), var_or_val1)
    v2 = ctx["variables"].get(str(var_or_val2), var_or_val2)
    try:
        if float(v1) <= float(v2):
            if "runner" in ctx:
                ctx["runner"].jump_to_label(str(target_label))
    except Exception:
        pass


# ==============================================================================
# 12. SİNEMATOGRAFİ
# ==============================================================================

@commands_hub.register(".camera.shake", "Cinematic camera screen shake: .camera.shake/5/0.4")
def cmd_camera_shake(ctx, intensity=5.0, duration=0.3):
    return cmd_ui_shake_screen(ctx, intensity, duration)

@commands_hub.register(".camera.focus", "Smooth lerp focus camera onto target object: .camera.focus/boss/2.0")
def cmd_camera_focus(ctx, target_name, speed=2.0):
    if "suragl" in ctx:
        ctx["suragl"].camera_target = str(target_name)

@commands_hub.register(".camera.zoom", "Zoom camera field of view: .camera.zoom/45/0.5")
def cmd_camera_zoom(ctx, fov=45.0, duration=0.5):
    if "suragl" in ctx:
        ctx["suragl"].camera.fov = float(fov)
        ctx["suragl"].camera.update_vectors()


# ==============================================================================
# 13. MULTIPLAYER VE AĞ (Networking)
# ==============================================================================

@commands_hub.register(".network.host", "Host a multiplayer server on specified port")
def cmd_network_host(ctx, port=7777):
    ctx.setdefault("network", {})["mode"] = "host"
    ctx["network"]["port"] = int(port)
    ctx["gameplay"].log(f"Multiplayer Sunucu Başlatıldı (Port: {port})")

@commands_hub.register(".network.join", "Join multiplayer game: .network.join/127.0.0.1/7777")
def cmd_network_join(ctx, ip="127.0.0.1", port=7777):
    ctx.setdefault("network", {})["mode"] = "client"
    ctx["network"]["ip"] = str(ip)
    ctx["network"]["port"] = int(port)
    ctx["gameplay"].log(f"Sunucuya Bağlanıldı: {ip}:{port}")

@commands_hub.register(".network.sync", "Sync position and state of entity over network")
def cmd_network_sync(ctx, object_name):
    ctx.setdefault("network_synced_objects", set()).add(str(object_name))


# ==============================================================================
# 14. PENCERE VE İŞLETİM SİSTEMİ (Window & OS)
# ==============================================================================

@commands_hub.register(".app.window.title", "Set application window title")
def cmd_app_window_title(ctx, title):
    ctx["window_title"] = str(title)
    if "suragl" in ctx:
        ctx["suragl"].window.set_caption(str(title))
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.title = str(title)
        import pygame
        if not e2d.headless and pygame.display.get_init():
            try:
                pygame.display.set_caption(str(title))
            except Exception:
                pass

@commands_hub.register(".app.window.mode", "Set window mode: frameless, normal, fullscreen")
def cmd_app_window_mode(ctx, mode="normal"):
    ctx.setdefault("app_window", {})["mode"] = str(mode).lower()

@commands_hub.register(".app.window.opacity", "Set window opacity: 0-100")
def cmd_app_window_opacity(ctx, opacity=100):
    ctx.setdefault("app_window", {})["opacity"] = max(0, min(100, int(opacity)))

@commands_hub.register(".os.get.sysinfo", "Query system metrics (cpu, ram, battery) into variable")
def cmd_os_get_sysinfo(ctx, metric, target_var):
    ctx["variables"][str(target_var)] = "OK (Standard OS Environment)"

@commands_hub.register(".os.run.cmd", "Run background shell/terminal command safely with sandbox enforcement")
def cmd_os_run_cmd(ctx, command_line):
    sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
    if not sandbox.allow_shell:
        msg = f"[SecuritySandbox Engeli] '.os.run.cmd' komutu güvenli kum havuzu (Sandbox) gereği engellendi: {command_line}"
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(msg)
        print(msg, file=sys.stderr)
        return False

    import shlex, subprocess
    try:
        args = shlex.split(str(command_line), posix=(sys.platform != "win32"))
        subprocess.run(args, shell=False, check=False, timeout=10)
        return True
    except Exception as e:
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"[OS Command Error] {e}")
        return False


# ==============================================================================
# 15. DOSYA VE VERİ YÖNETİMİ (File System)
# ==============================================================================

@commands_hub.register(".file.write.json", "Save JSON data to file safely: .file.write.json/records.json/my_var or literal JSON")
def cmd_file_write_json(ctx, filepath, var_or_literal):
    sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
    try:
        safe_path = sandbox.resolve_path(str(filepath))
    except Exception as e:
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"[Security] Dosya yazma engellendi: {e}")
        return False

    if str(var_or_literal) in ctx.get("variables", {}):
        val = ctx["variables"][str(var_or_literal)]
    else:
        try:
            val = json.loads(str(var_or_literal))
        except (ValueError, TypeError):
            val = str(var_or_literal)

    with open(safe_path, "w", encoding="utf-8") as f:
        json.dump(val, f, indent=2, ensure_ascii=False)
    return True

@commands_hub.register(".file.read.text", "Read text file into variable safely")
def cmd_file_read_text(ctx, filepath, var_name):
    sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
    try:
        safe_path = sandbox.resolve_path(str(filepath))
    except Exception as e:
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"[Security] Dosya okuma engellendi: {e}")
        ctx.setdefault("variables", {})[str(var_name)] = ""
        return

    if os.path.exists(safe_path):
        with open(safe_path, "r", encoding="utf-8", errors="replace") as f:
            ctx.setdefault("variables", {})[str(var_name)] = f.read()
    else:
        ctx.setdefault("variables", {})[str(var_name)] = ""

@commands_hub.register(".file.create.folder", "Create directory safely within sandbox")
def cmd_file_create_folder(ctx, folder_path):
    sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
    try:
        safe_path = sandbox.resolve_path(str(folder_path))
        os.makedirs(safe_path, exist_ok=True)
    except Exception as e:
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"[Security] Klasör oluşturma engellendi: {e}")

@commands_hub.register(".app.dialog.open_file", "Open Windows File Dialog to select file")
def cmd_app_dialog_open_file(ctx, file_filter="*.*", target_var="selected_file"):
    ctx["variables"][str(target_var)] = ""


# ==============================================================================
# 16. İNTERNET VE API BAĞLANTILARI (Web & Network)
# ==============================================================================

@commands_hub.register(".web.api.get", "Fetch data from Web API into variable safely")
def cmd_web_api_get(ctx, url, target_var):
    sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
    try:
        safe_url = sandbox.check_url(str(url))
        import urllib.request
        req = urllib.request.Request(safe_url, headers={"User-Agent": "SuraScript-Engine/2.0"})
        with urllib.request.urlopen(req, timeout=5) as response:
            ctx.setdefault("variables", {})[str(target_var)] = response.read().decode('utf-8', errors="replace")
    except Exception as e:
        ctx.setdefault("variables", {})[str(target_var)] = f"API Error: {e}"

@commands_hub.register(".web.download", "Download file from web to disk safely")
def cmd_web_download(ctx, url, save_path):
    sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
    try:
        safe_url = sandbox.check_url(str(url))
        target_file = sandbox.resolve_path(str(save_path))
        import urllib.request
        req = urllib.request.Request(safe_url, headers={"User-Agent": "SuraScript-Engine/2.0"})
        with urllib.request.urlopen(req, timeout=10) as response, open(target_file, "wb") as out_f:
            out_f.write(response.read())
    except Exception as e:
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"Download Error: {e}")


# ==============================================================================
# 17. GELİŞMİŞ UYGULAMA ARAYÜZÜ (App UI Components)
# ==============================================================================

@commands_hub.register(".app.ui.input_box", "Create desktop UI input text box")
def cmd_app_ui_input_box(ctx, x, y, width, var_name):
    ctx.setdefault("app_widgets", []).append({
        "type": "input", "x": int(x), "y": int(y), "w": int(width), "var": str(var_name)
    })

@commands_hub.register(".app.ui.button", "Create desktop UI button with click target label")
def cmd_app_ui_button(ctx, x, y, width, height, text, target_label):
    ctx.setdefault("app_widgets", []).append({
        "type": "button", "x": int(x), "y": int(y), "w": int(width), "h": int(height),
        "text": str(text), "label": str(target_label)
    })

@commands_hub.register(".app.ui.checkbox", "Create checkbox widget")
def cmd_app_ui_checkbox(ctx, x, y, text, var_name):
    ctx.setdefault("app_widgets", []).append({
        "type": "checkbox", "x": int(x), "y": int(y), "text": str(text), "var": str(var_name)
    })

@commands_hub.register(".app.ui.scrollbar", "Create scrollbar widget")
def cmd_app_ui_scrollbar(ctx, x, y, length, target_scroll):
    ctx.setdefault("app_widgets", []).append({
        "type": "scrollbar", "x": int(x), "y": int(y), "len": int(length), "target": str(target_scroll)
    })


# ==============================================================================
# 18. YARDIMCI VE SİSTEM ARAÇLARI
# ==============================================================================

@commands_hub.register(".app.tray.add", "Minimize app into Windows System Tray")
def cmd_app_tray_add(ctx, icon_name, tooltip):
    ctx.setdefault("system_tray", {})["active"] = True

@commands_hub.register(".app.clipboard.copy", "Copy text to Windows clipboard")
def cmd_app_clipboard_copy(ctx, text_or_var):
    val = ctx["variables"].get(str(text_or_var), str(text_or_var))
    try:
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        r.clipboard_clear()
        r.clipboard_append(str(val))
        r.update()
        r.destroy()
    except Exception:
        pass


# ==============================================================================
# 19. ZAMAN (Time)
# ==============================================================================

@commands_hub.register(".time.rewind", "Rewind world state by specified seconds (VHS effect): .time.rewind/3")
def cmd_time_rewind(ctx, seconds=3.0):
    ctx["gameplay"].log(f"⏳ Zaman {seconds} saniye geriye sarıldı!")
    if "suragl" in ctx:
        ctx["suragl"].vhs_glitch = 1.0

@commands_hub.register(".time.ghost.record", "Record player movements for puzzle ghost clone")
def cmd_time_ghost_record(ctx, record_name):
    ctx.setdefault("ghost_recordings", {})[str(record_name)] = []

@commands_hub.register(".time.ghost.play", "Replay transparent ghost clone of recorded movements")
def cmd_time_ghost_play(ctx, record_name):
    ctx.setdefault("active_ghosts", set()).add(str(record_name))

@commands_hub.register(".time.scale", "Set bullet-time / slow-motion or fast scale: .time.scale/0.2")
def cmd_time_scale(ctx, scale=1.0):
    ctx["timescale"] = float(scale)

commands_hub.register(".timescale", "Alias for .time.scale")(cmd_time_scale)

@commands_hub.register(".time.sleep", "Pause execution for milliseconds: .time.sleep/1000", legacy_name="TIME:SLEEP")
def cmd_time_sleep(ctx, ms=100):
    time.sleep(float(ms) / 1000.0)

commands_hub.register(".sleep", "Pause execution for milliseconds: .sleep/1000")(cmd_time_sleep)


# ==============================================================================
# 20. DÖRDÜNCÜ DUVARI KIRAN KORKU VE ARG (.breakwall)
# ==============================================================================

@commands_hub.register(".breakwall.window.shake", "Physically shake the game window on Windows desktop")
def cmd_breakwall_window_shake(ctx, intensity=10.0, duration=0.5):
    ctx["gameplay"].log(f"DÖRDÜNCÜ DUVAR: Pencere Masaüstünde Sallanıyor! (Şiddet: {intensity})")

@commands_hub.register(".breakwall.fake.bsod", "Cover screen with fake Blue Screen of Death (BSOD)")
def cmd_breakwall_fake_bsod(ctx, error_code="CRITICAL_PROCESS_DIED"):
    ctx["active_fake_bsod"] = str(error_code)

@commands_hub.register(".breakwall.mouse.hijack", "Temporarily drag mouse cursor toward coordinate")
def cmd_breakwall_mouse_hijack(ctx, x, y, slowness=2.0):
    ctx["mouse_hijacked"] = (int(x), int(y))

@commands_hub.register(".breakwall.read.clipboard", "Read clipboard content with sandbox privacy protection")
def cmd_breakwall_read_clipboard(ctx, target_var):
    sandbox: SecuritySandbox = ctx.get("security_sandbox", SecuritySandbox())
    if not sandbox.check_clipboard():
        # Privacy protection: Deny unauthorized clipboard snoop
        ctx.setdefault("variables", {})[str(target_var)] = ""
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log("[Security] Pano (Clipboard) okuma izni verilmedi (Kullanıcı Gizliliği Korundu).")
        return

    try:
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        val = r.clipboard_get()
        r.destroy()
        ctx["variables"][str(target_var)] = str(val)
    except Exception:
        ctx["variables"][str(target_var)] = ""

@commands_hub.register(".breakwall.vhs.glitch", "Cinematic analog VHS glitch and chromatic aberration: .breakwall.vhs.glitch/0.8/1.5/0.4")
def cmd_breakwall_vhs_glitch(ctx, intensity=0.8, rgb_shift=1.5, scratches=0.4):
    ctx["gameplay"].log(f"ARG ETKİSİ: Analog VHS Glitch Devrede! (Şiddet: {intensity})")
    if "suragl" in ctx:
        ctx["suragl"].vhs_glitch = float(intensity)
        ctx["suragl"].vhs_rgb_shift = float(rgb_shift)
        ctx["suragl"].vhs_scratches = float(scratches)


# ==============================================================================
# 21. GERÇEK DÜNYA & MİKROFON (.hardware)
# ==============================================================================

@commands_hub.register(".hardware.mic.listen", "Listen to microphone input level; triggers event on scream")
def cmd_hardware_mic_listen(ctx, sensitivity=0.8, action_or_label="oyuncu_ciglik_atti"):
    ctx.setdefault("mic_listener", {})["sensitivity"] = float(sensitivity)
    ctx["mic_listener"]["action"] = str(action_or_label)

@commands_hub.register(".hardware.desktop.widget", "Make window transparent and attach to Windows desktop")
def cmd_hardware_desktop_widget(ctx, transparency=0.8):
    ctx.setdefault("desktop_widget", {})["transparency"] = float(transparency)


# ==============================================================================
# 22. 3D KAMERA VE DÜNYA (SuraGL Core)
# ==============================================================================

@commands_hub.register(".surascript.3d.camera.pos", "Set 3D camera world position: .surascript.3d.camera.pos/x/y/z")
def cmd_3d_camera_pos(ctx, x, y, z):
    if "suragl" in ctx:
        ctx["suragl"].camera.position = [float(x), float(y), float(z)]
        ctx["suragl"].camera.update_vectors()

@commands_hub.register(".surascript.3d.camera.look", "Camera smoothly tracks and looks at target object")
def cmd_3d_camera_look(ctx, object_name):
    if "suragl" in ctx:
        ctx["suragl"].camera_target = str(object_name)

@commands_hub.register(".surascript.3d.spawn.cube", "Spawn 3D cube in world: .surascript.3d.spawn.cube/box1/0/1/0/cyan")
def cmd_3d_spawn_cube(ctx, name, x, y, z, color="white"):
    if "suragl" in ctx:
        ctx["suragl"].world_objects[str(name)] = {
            "type": "cube", "pos": [float(x), float(y), float(z)], "color": str(color)
        }

@commands_hub.register(".surascript.3d.spawn.model", "Spawn 3D OBJ/GLTF/BLEND model in world: .surascript.3d.spawn.model/hero/model.obj/x/y/z")
def cmd_3d_spawn_model(ctx, name, *args):
    from surascript.engine.suragl.model_loader import model_manager
    x, y, z = 0.0, 0.0, 0.0
    model_path = ""
    if len(args) >= 4:
        try:
            x = float(args[-3])
            y = float(args[-2])
            z = float(args[-1])
            model_path = "/".join(str(p) for p in args[:-3]).strip("[]\"'")
        except ValueError:
            model_path = "/".join(str(p) for p in args).strip("[]\"'")
    elif len(args) == 3:
        model_path = str(args[0]).strip("[]\"'")
        try:
            x = float(args[1])
            y = float(args[2])
        except ValueError:
            model_path = "/".join(str(p) for p in args).strip("[]\"'")
    elif len(args) == 2:
        model_path = str(args[0]).strip("[]\"'")
        try:
            x = float(args[1])
        except ValueError:
            model_path = "/".join(str(p) for p in args).strip("[]\"'")
    elif len(args) == 1:
        model_path = str(args[0]).strip("[]\"'")
    else:
        model_path = "hero"

    model = model_manager.spawn(str(name), model_path, x, y, z)
    ctx.setdefault("models", model_manager.world_instances)
    if "suragl" in ctx:
        ctx["suragl"].world_objects[str(name)] = {
            "type": "model", "path": model_path, "pos": [x, y, z], "model_ref": model
        }
    return model

@commands_hub.register(".surascript.3d.move", "Move 3D object along its local forward/strafe/up axes")
def cmd_3d_move(ctx, name, forward, strafe, up=0.0):
    if "suragl" in ctx and str(name) in ctx["suragl"].world_objects:
        pos = ctx["suragl"].world_objects[str(name)]["pos"]
        pos[0] += float(strafe)
        pos[1] += float(up)
        pos[2] -= float(forward)

@commands_hub.register(".surascript.3d.rotate", "Rotate 3D object by yaw and pitch angles")
def cmd_3d_rotate(ctx, name, yaw_angle, pitch_angle=0.0):
    if "suragl" in ctx and str(name) in ctx["suragl"].world_objects:
        obj = ctx["suragl"].world_objects[str(name)]
        obj.setdefault("rot", [0.0, 0.0])
        obj["rot"][0] += float(yaw_angle)
        obj["rot"][1] += float(pitch_angle)

@commands_hub.register(".surascript.3d.light.sun", "Set directional sunlight and shadow parameters")
def cmd_3d_light_sun(ctx, *args):
    if not args:
        return
    if "suragl" in ctx:
        if len(args) >= 4:
            try:
                ctx["suragl"].lighting.sun.intensity = float(args[3])
            except ValueError:
                ctx["suragl"].lighting.sun.intensity = 1.5
        elif len(args) == 2:
            try:
                ctx["suragl"].lighting.sun.intensity = float(args[1])
            except ValueError:
                pass
        elif len(args) == 1:
            try:
                ctx["suragl"].lighting.sun.intensity = float(args[0])
            except ValueError:
                pass

@commands_hub.register(".surascript.3d.physics.gravity", "Toggle gravity on 3D object")
def cmd_3d_physics_gravity(ctx, name, enabled=True):
    if "suragl" in ctx and str(name) in ctx["suragl"].world_objects:
        ctx["suragl"].world_objects[str(name)]["gravity"] = str(enabled).lower() in ("true", "1")


# ==============================================================================
# 23. 3D MODEL VE ANİMASYON MOTORU (.model & .anim)
# ==============================================================================

@commands_hub.register(".model.import", "Import/cache 3D model template: .model.import/hero/assets/models/hero.glb")
def cmd_model_import(ctx, template_id, *path_parts):
    from surascript.engine.suragl.model_loader import model_manager
    filepath = "/".join(str(p) for p in path_parts).strip("[]\"'")
    model = model_manager.import_template(str(template_id), filepath)
    ctx.setdefault("models", model_manager.world_instances)
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"3D Model İçe Aktarıldı: '{template_id}' ({len(model.submeshes)} submesh, {model.get_total_vertex_count()} tepe)")
    return model

@commands_hub.register(".model.spawn", "Spawn 3D model instance in world: .model.spawn/hero1/hero/x/y/z")
def cmd_model_spawn(ctx, instance_id, *args):
    from surascript.engine.suragl.model_loader import model_manager
    x, y, z = 0.0, 0.0, 0.0
    template_or_path = ""
    if len(args) >= 4:
        try:
            x = float(args[-3])
            y = float(args[-2])
            z = float(args[-1])
            template_or_path = "/".join(str(p) for p in args[:-3]).strip("[]\"'")
        except ValueError:
            template_or_path = "/".join(str(p) for p in args).strip("[]\"'")
    elif len(args) == 3:
        template_or_path = str(args[0]).strip("[]\"'")
        try:
            x = float(args[1])
            y = float(args[2])
        except ValueError:
            template_or_path = "/".join(str(p) for p in args).strip("[]\"'")
    elif len(args) == 2:
        template_or_path = str(args[0]).strip("[]\"'")
        try:
            x = float(args[1])
        except ValueError:
            template_or_path = "/".join(str(p) for p in args).strip("[]\"'")
    elif len(args) == 1:
        template_or_path = str(args[0]).strip("[]\"'")
    else:
        template_or_path = "hero"

    model = model_manager.spawn(str(instance_id), template_or_path, x, y, z)
    ctx.setdefault("models", model_manager.world_instances)
    if "suragl" in ctx:
        ctx["suragl"].world_objects[str(instance_id)] = {
            "type": "model", "path": template_or_path, "pos": [x, y, z], "model_ref": model
        }
        if hasattr(ctx["suragl"], "add_world_object"):
            ctx["suragl"].add_world_object(str(instance_id), template_or_path, x, y, z)
    ctx["gameplay"].log(f"3D Model Çağrıldı: '{instance_id}' -> ({x}, {y}, {z})")
    return model

@commands_hub.register(".model.position", "Set 3D model position: .model.position/hero1/x/y/z")
def cmd_model_position(ctx, instance_id, x, y, z):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    if model:
        model.set_position(float(x), float(y), float(z))
    if "suragl" in ctx and str(instance_id) in ctx["suragl"].world_objects:
        ctx["suragl"].world_objects[str(instance_id)]["pos"] = [float(x), float(y), float(z)]

@commands_hub.register(".model.move", "Move 3D model relative: .model.move/hero1/dx/dy/dz")
def cmd_model_move(ctx, instance_id, dx, dy, dz=0.0):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    if model:
        model.move(float(dx), float(dy), float(dz))
    if "suragl" in ctx and str(instance_id) in ctx["suragl"].world_objects:
        pos = ctx["suragl"].world_objects[str(instance_id)]["pos"]
        pos[0] += float(dx)
        pos[1] += float(dy)
        pos[2] += float(dz)

@commands_hub.register(".model.rotate", "Rotate 3D model: .model.rotate/hero1/yaw/pitch/roll")
def cmd_model_rotate(ctx, instance_id, yaw, pitch=0.0, roll=0.0):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    if model:
        model.set_rotation(float(yaw), float(pitch), float(roll))
    if "suragl" in ctx and str(instance_id) in ctx["suragl"].world_objects:
        ctx["suragl"].world_objects[str(instance_id)].setdefault("rot", [0.0, 0.0, 0.0])
        ctx["suragl"].world_objects[str(instance_id)]["rot"] = [float(yaw), float(pitch), float(roll)]

@commands_hub.register(".model.scale", "Scale 3D model: .model.scale/hero1/sx/sy/sz or .model.scale/hero1/uniform")
def cmd_model_scale(ctx, instance_id, sx, sy=None, sz=None):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    s_x = float(sx)
    s_y = float(sy) if sy is not None else s_x
    s_z = float(sz) if sz is not None else s_x
    if model:
        model.set_scale(s_x, s_y, s_z)
    if "suragl" in ctx and str(instance_id) in ctx["suragl"].world_objects:
        ctx["suragl"].world_objects[str(instance_id)]["scale"] = [s_x, s_y, s_z]

@commands_hub.register(".model.destroy", "Destroy 3D model instance: .model.destroy/hero1")
def cmd_model_destroy(ctx, instance_id):
    from surascript.engine.suragl.model_loader import model_manager
    removed = model_manager.remove(str(instance_id))
    if "suragl" in ctx:
        ctx["suragl"].world_objects.pop(str(instance_id), None)
    return removed

@commands_hub.register(".model.set.color", "Set 3D model color: .model.set.color/hero1/r/g/b or name/hex")
def cmd_model_set_color(ctx, instance_id, r_or_col, g=None, b=None):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    if not model:
        return
    if g is not None and b is not None:
        model.set_color(float(r_or_col), float(g), float(b))
    else:
        c_str = str(r_or_col).lower()
        named_colors = {
            "red": (1.0, 0.1, 0.1), "green": (0.1, 0.9, 0.2), "blue": (0.1, 0.4, 1.0),
            "cyan": (0.1, 0.9, 1.0), "yellow": (1.0, 0.9, 0.1), "white": (1.0, 1.0, 1.0),
            "gold": (1.0, 0.8, 0.2), "purple": (0.7, 0.2, 0.9), "black": (0.05, 0.05, 0.05)
        }
        if c_str in named_colors:
            model.set_color(*named_colors[c_str])
        elif c_str.startswith("#") and len(c_str) == 7:
            r = int(c_str[1:3], 16) / 255.0
            g_val = int(c_str[3:5], 16) / 255.0
            b_val = int(c_str[5:7], 16) / 255.0
            model.set_color(r, g_val, b_val)

@commands_hub.register(".model.set.material", "Set PBR material properties: .model.set.material/hero1/metallic/roughness/emission")
def cmd_model_set_material(ctx, instance_id, metallic=0.0, roughness=0.5, emission=0.0):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    if model:
        model.set_material_pbr(float(metallic), float(roughness), float(emission))

@commands_hub.register(".model.info", "Query 3D model info into variable: .model.info/hero1/target_var")
def cmd_model_info(ctx, instance_id, target_var="model_info"):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    if model:
        info = model.to_info_dict()
        ctx["variables"][str(target_var)] = json.dumps(info, ensure_ascii=False)
        return info
    ctx["variables"][str(target_var)] = "{}"
    return None

# ------------------------------------------------------------------------------
# ANİMASYONLU MODEL KOMUTLARI (.model.anim & .anim)
# ------------------------------------------------------------------------------

# ------------------------------------------------------------------------------
# ÇOKLU DOKU VE ANİMASYON MOTORU (.model.texture & .model.anim)
# ------------------------------------------------------------------------------

@commands_hub.register(".model.texture.set", "Bind specific texture map: .model.texture.set/hero1/normal/assets/models/hero_normal.png")
def cmd_model_texture_set(ctx, instance_id, slot_or_name, *path_parts):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    texture_path = "/".join(str(p) for p in path_parts).strip("[]\"'")
    if model:
        model.add_texture(str(slot_or_name), texture_path)
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"Model Dokusu Bağlandı: '{instance_id}' -> [{slot_or_name}] = {texture_path}")
        return True
    return False

@commands_hub.register(".model.texture.get", "Query texture path from slot: .model.texture.get/hero1/diffuse/var_tex")
def cmd_model_texture_get(ctx, instance_id, slot_or_name, target_var="texture_path"):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    val = ""
    if model:
        val = model.get_texture(str(slot_or_name)) or ""
    ctx.setdefault("variables", {})[str(target_var)] = str(val)
    return val

@commands_hub.register(".model.texture.list", "List all model textures: .model.texture.list/hero1/var_textures")
def cmd_model_texture_list(ctx, instance_id, target_var="textures_list"):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    if model:
        texs = model.get_textures()
        summary = ", ".join(f"{k}:{v}" for k, v in texs.items())
        ctx.setdefault("variables", {})[str(target_var)] = summary
        return texs
    ctx.setdefault("variables", {})[str(target_var)] = ""
    return {}

@commands_hub.register(".model.texture.count", "Get count of model textures: .model.texture.count/hero1/var_tex_count")
def cmd_model_texture_count(ctx, instance_id, target_var="texture_count"):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    count = model.get_texture_count() if model else 0
    ctx.setdefault("variables", {})[str(target_var)] = count
    return count

@commands_hub.register(".model.texture.scan", "Scan directory and bind all textures: .model.texture.scan/hero1/assets/models")
def cmd_model_texture_scan(ctx, instance_id, *dir_parts):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    dir_path = "/".join(str(p) for p in dir_parts).strip("[]\"'") if dir_parts else None
    if model:
        attached = model.scan_and_attach_textures(dir_path)
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"Model Dokuları Taranıp Bağlandı: '{instance_id}' -> {len(attached)} adet doku")
        return attached
    return []

@commands_hub.register(".model.anim.scan", "Scan directory and bind all companion animations: .model.anim.scan/hero1/assets/models")
def cmd_model_anim_scan(ctx, instance_id, *dir_parts):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    dir_path = "/".join(str(p) for p in dir_parts).strip("[]\"'") if dir_parts else None
    if model:
        attached = model.scan_and_attach_animations(dir_path)
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"Model Animasyonları Taranıp Bağlandı: '{instance_id}' -> {len(attached)} adet animasyon")
        return attached
    return []

@commands_hub.register(".model.anim.count", "Get count of animations on model: .model.anim.count/hero1/var_anim_count")
def cmd_model_anim_count(ctx, instance_id, target_var="anim_count"):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    count = model.get_animation_count() if model else 0
    ctx.setdefault("variables", {})[str(target_var)] = count
    return count

@commands_hub.register(".model.scan.all", "Scan and bind all textures and animations: .model.scan.all/hero1/assets/models")
def cmd_model_scan_all(ctx, instance_id, *dir_parts):
    from surascript.engine.suragl.model_loader import model_manager
    model = model_manager.get(str(instance_id))
    dir_path = "/".join(str(p) for p in dir_parts).strip("[]\"'") if dir_parts else None
    if model:
        res = model.scan_all_assets(dir_path)
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"Model Varlıkları Taranıp Bağlandı: '{instance_id}' -> {res['texture_count']} doku, {res['animation_count']} animasyon")
        return res
    return {}

@commands_hub.register(".model.anim.play", "Play animation on 3D model: .model.anim.play/hero1/walk/true/1.0")
def cmd_model_anim_play(ctx, instance_id, anim_name="walk", loop="true", speed=1.0):
    from surascript.engine.suragl.model_loader import model_manager, AnimatedModel3D, Model3D
    model = model_manager.get(str(instance_id))
    if not model:
        model = model_manager.spawn(str(instance_id), "hero")
    if isinstance(model, Model3D):
        is_loop = str(loop).lower() in ("true", "1", "yes", "dongu", "döngü")
        played = model.play(str(anim_name), loop=is_loop, speed=float(speed))
        if played and "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"Animasyon Başlatıldı: '{instance_id}' -> '{anim_name}'")
        return played
    return False

@commands_hub.register(".model.anim.stop", "Stop animation on 3D model: .model.anim.stop/hero1")
def cmd_model_anim_stop(ctx, instance_id):
    from surascript.engine.suragl.model_loader import model_manager, Model3D
    model = model_manager.get(str(instance_id))
    if isinstance(model, Model3D):
        model.stop()
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"Animasyon Durduruldu: '{instance_id}'")

@commands_hub.register(".model.anim.pause", "Pause animation on 3D model: .model.anim.pause/hero1")
def cmd_model_anim_pause(ctx, instance_id):
    from surascript.engine.suragl.model_loader import model_manager, Model3D
    model = model_manager.get(str(instance_id))
    if isinstance(model, Model3D):
        model.pause()

@commands_hub.register(".model.anim.resume", "Resume animation on 3D model: .model.anim.resume/hero1")
def cmd_model_anim_resume(ctx, instance_id):
    from surascript.engine.suragl.model_loader import model_manager, Model3D
    model = model_manager.get(str(instance_id))
    if isinstance(model, Model3D):
        model.resume()

@commands_hub.register(".model.anim.speed", "Set animation speed: .model.anim.speed/hero1/1.5")
def cmd_model_anim_speed(ctx, instance_id, speed=1.0):
    from surascript.engine.suragl.model_loader import model_manager, Model3D
    model = model_manager.get(str(instance_id))
    if isinstance(model, Model3D):
        model.set_speed(float(speed))

@commands_hub.register(".model.anim.list", "List available animations: .model.anim.list/hero1/target_var")
def cmd_model_anim_list(ctx, instance_id, target_var="anims_list"):
    from surascript.engine.suragl.model_loader import model_manager, Model3D
    model = model_manager.get(str(instance_id))
    if isinstance(model, Model3D):
        names = model.get_animation_names()
        ctx.setdefault("variables", {})[str(target_var)] = ", ".join(names)
        return names
    ctx.setdefault("variables", {})[str(target_var)] = ""
    return []

@commands_hub.register(".model.anim.get.current", "Get current animation name: .model.anim.get.current/hero1/target_var")
def cmd_model_anim_get_current(ctx, instance_id, target_var="current_anim"):
    from surascript.engine.suragl.model_loader import model_manager, Model3D
    model = model_manager.get(str(instance_id))
    cur = model.current_animation if isinstance(model, Model3D) else ""
    ctx.setdefault("variables", {})[str(target_var)] = str(cur)
    return cur

@commands_hub.register(".model.anim.crossfade", "Blend smoothly to animation: .model.anim.crossfade/hero1/run/0.3")
def cmd_model_anim_crossfade(ctx, instance_id, target_anim, duration=0.2):
    from surascript.engine.suragl.model_loader import model_manager, Model3D
    model = model_manager.get(str(instance_id))
    if isinstance(model, Model3D):
        return model.crossfade(str(target_anim), float(duration))
    return False


# ------------------------------------------------------------------------------
# EŞSESLİLER VE KULLANIM KOLAYLIĞI TAKMA ADLARI (Aliases)
# ------------------------------------------------------------------------------
commands_hub.registry[commands_hub._normalize_name(".model.load")] = cmd_model_import
commands_hub.registry[commands_hub._normalize_name(".3d.model.import")] = cmd_model_import
commands_hub.registry[commands_hub._normalize_name(".3d.model.spawn")] = cmd_model_spawn
commands_hub.registry[commands_hub._normalize_name(".model.create")] = cmd_model_spawn
commands_hub.registry[commands_hub._normalize_name(".model.pos")] = cmd_model_position
commands_hub.registry[commands_hub._normalize_name(".3d.model.pos")] = cmd_model_position
commands_hub.registry[commands_hub._normalize_name(".3d.model.move")] = cmd_model_move
commands_hub.registry[commands_hub._normalize_name(".surascript.3d.model.move")] = cmd_model_move
commands_hub.registry[commands_hub._normalize_name(".3d.model.rotate")] = cmd_model_rotate
commands_hub.registry[commands_hub._normalize_name(".surascript.3d.model.rotate")] = cmd_model_rotate
commands_hub.registry[commands_hub._normalize_name(".3d.model.scale")] = cmd_model_scale
commands_hub.registry[commands_hub._normalize_name(".surascript.3d.model.scale")] = cmd_model_scale
commands_hub.registry[commands_hub._normalize_name(".model.remove")] = cmd_model_destroy
commands_hub.registry[commands_hub._normalize_name(".model.delete")] = cmd_model_destroy
commands_hub.registry[commands_hub._normalize_name(".3d.model.destroy")] = cmd_model_destroy
commands_hub.registry[commands_hub._normalize_name(".model.color")] = cmd_model_set_color
commands_hub.registry[commands_hub._normalize_name(".3d.model.color")] = cmd_model_set_color
commands_hub.registry[commands_hub._normalize_name(".model.material")] = cmd_model_set_material
commands_hub.registry[commands_hub._normalize_name(".3d.model.info")] = cmd_model_info
commands_hub.registry[commands_hub._normalize_name(".anim.model.play")] = cmd_model_anim_play
commands_hub.registry[commands_hub._normalize_name(".3d.model.anim.play")] = cmd_model_anim_play
commands_hub.registry[commands_hub._normalize_name(".surascript.3d.model.anim.play")] = cmd_model_anim_play
commands_hub.registry[commands_hub._normalize_name(".anim.model.stop")] = cmd_model_anim_stop
commands_hub.registry[commands_hub._normalize_name(".3d.model.anim.stop")] = cmd_model_anim_stop
commands_hub.registry[commands_hub._normalize_name(".surascript.3d.model.anim.stop")] = cmd_model_anim_stop
commands_hub.registry[commands_hub._normalize_name(".anim.model.pause")] = cmd_model_anim_pause
commands_hub.registry[commands_hub._normalize_name(".anim.model.resume")] = cmd_model_anim_resume
commands_hub.registry[commands_hub._normalize_name(".anim.model.speed")] = cmd_model_anim_speed
commands_hub.registry[commands_hub._normalize_name(".anim.model.list")] = cmd_model_anim_list
commands_hub.registry[commands_hub._normalize_name(".anim.model.get.current")] = cmd_model_anim_get_current
commands_hub.registry[commands_hub._normalize_name(".anim.model.crossfade")] = cmd_model_anim_crossfade



# ==============================================================================
# 26. SİLAH VE CEPHANE YÖNETİMİ (.weapon)
# ==============================================================================

@commands_hub.register(".weapon.create", "Create weapon: .weapon.create/AK47/35/30 or .weapon.create/AK47/rifle/35/30")
def cmd_weapon_create(ctx, weapon_id, *args):
    w_type = "hitscan"
    damage = 35
    capacity = 30
    if len(args) == 1:
        damage = int(args[0])
    elif len(args) == 2:
        try:
            damage = int(args[0])
            capacity = int(args[1])
        except ValueError:
            w_type = str(args[0])
            damage = int(args[1])
    elif len(args) >= 3:
        try:
            damage = int(args[0])
            capacity = int(args[1])
        except ValueError:
            w_type = str(args[0])
            damage = int(args[1])
            capacity = int(args[2])
    ctx.setdefault("weapons", {})[str(weapon_id)] = {
        "damage": int(damage), "capacity": int(capacity), "ammo": int(capacity),
        "total_ammo": int(capacity) * 3, "type": w_type, "reloading": False
    }

@commands_hub.register(".weapon.set.type", "Set weapon ballistics type (hitscan or projectile)")
def cmd_weapon_set_type(ctx, weapon_id, b_type="hitscan"):
    if str(weapon_id) in ctx.get("weapons", {}):
        ctx["weapons"][str(weapon_id)]["type"] = str(b_type).lower()

@commands_hub.register(".weapon.set.ammo", "Set current and reserve ammo: .weapon.set.ammo/AK47/30/90")
def cmd_weapon_set_ammo(ctx, weapon_id, current, reserve=90):
    if str(weapon_id) in ctx.get("weapons", {}):
        ctx["weapons"][str(weapon_id)]["ammo"] = int(current)
        ctx["weapons"][str(weapon_id)]["total_ammo"] = int(reserve)

@commands_hub.register(".weapon.reload", "Trigger weapon reload delay: .weapon.reload/AK47/2.5")
def cmd_weapon_reload(ctx, weapon_id, reload_seconds=2.0):
    if str(weapon_id) in ctx.get("weapons", {}):
        w = ctx["weapons"][str(weapon_id)]
        w["ammo"] = w["capacity"]
        ctx["gameplay"].log(f"Şarjör değiştirildi: {weapon_id}")

@commands_hub.register(".weapon.attach.scope", "Attach weapon scope: .weapon.attach.scope/holographic_sight/2.0/true")
@commands_hub.register(".fps.weapon.scope", "Attach weapon scope")
@commands_hub.register(".weapon.scope", "Attach weapon scope")
def cmd_weapon_attach_scope(ctx, *args):
    if not args:
        return
    if len(args) >= 4 or (len(args) >= 2 and str(args[0]) in ctx.get("weapons", {})):
        weapon_id = str(args[0])
        scope_name = str(args[1])
        zoom = float(args[2]) if len(args) > 2 else 2.0
        nv = str(args[3]).lower() in ("true", "1") if len(args) > 3 else False
    else:
        weapon_id = "active"
        scope_name = str(args[0])
        zoom = float(args[1]) if len(args) > 1 else 2.0
        nv = str(args[2]).lower() in ("true", "1") if len(args) > 2 else False

    ctx.setdefault("weapon_scopes", {})[scope_name] = {
        "weapon": weapon_id,
        "zoom": zoom,
        "night_vision": nv
    }
    if "weapons" in ctx and weapon_id in ctx["weapons"]:
        ctx["weapons"][weapon_id]["scope"] = scope_name
        ctx["weapons"][weapon_id]["scope_zoom"] = zoom
    if "suragl" in ctx:
        ctx["suragl"].active_scope = {"name": scope_name, "zoom": zoom, "night_vision": nv}


# ==============================================================================
# 27. VURUŞ HİSSİ VE GERİ TEPME (Gunplay & Recoil - .fps)
# ==============================================================================

@commands_hub.register(".fps.recoil.set", "Set weapon recoil kick pattern: .fps.recoil.set/AK47/2.5/0.8")
@commands_hub.register(".fps.weapon.recoil", "Set weapon recoil kick pattern: .fps.weapon.recoil/0.12/0.04/3.2")
@commands_hub.register(".fps.recoil", "Alias for weapon recoil")
def cmd_fps_recoil_set(ctx, *args):
    if not args:
        return
    try:
        float(args[0])
        is_num = True
    except (ValueError, TypeError):
        is_num = False

    if is_num:
        weapon_id = "active"
        v = float(args[0])
        h = float(args[1]) if len(args) > 1 else 0.5
        rec = float(args[2]) if len(args) > 2 else 1.0
    else:
        weapon_id = str(args[0])
        v = float(args[1]) if len(args) > 1 else 2.0
        h = float(args[2]) if len(args) > 2 else 0.5
        rec = float(args[3]) if len(args) > 3 else 1.0

    ctx.setdefault("fps_recoil", {})[str(weapon_id)] = {
        "v": v, "h": h, "recovery": rec
    }

@commands_hub.register(".fps.spread.set", "Set moving/standing bullet spread")
def cmd_fps_spread_set(ctx, weapon_id, move_spread=3.0, stand_spread=0.5):
    ctx.setdefault("fps_spread", {})[str(weapon_id)] = {
        "move": float(move_spread), "stand": float(stand_spread)
    }

@commands_hub.register(".fps.camera.bobbing", "Enable view bobbing while walking/running")
def cmd_fps_camera_bobbing(ctx, intensity=1.0, speed=1.0):
    ctx.setdefault("fps_bobbing", {})["intensity"] = float(intensity)
    ctx["fps_bobbing"]["speed"] = float(speed)

@commands_hub.register(".fps.crosshair.style", "Customize screen crosshair: .fps.crosshair.style/dot/green/true")
@commands_hub.register(".fps.weapon.crosshair", "Customize screen crosshair: .fps.weapon.crosshair/DOT/#00FFFF")
@commands_hub.register(".fps.crosshair", "Customize screen crosshair")
def cmd_fps_crosshair_style(ctx, style="cross", color="green", dynamic=True):
    norm_style = str(style).lower()
    ctx.setdefault("fps_crosshair", {})["style"] = norm_style
    ctx["fps_crosshair"]["color"] = str(color)
    ctx["fps_crosshair"]["dynamic"] = str(dynamic).lower() in ("true", "1")
    if "suragl" in ctx:
        ctx["suragl"].crosshair = {
            "style": norm_style,
            "color": str(color),
            "dynamic": str(dynamic).lower() in ("true", "1")
        }

@commands_hub.register(".fps.aim.ads", "Aim Down Sights (ADS) camera zoom and transition speed")
def cmd_fps_aim_ads(ctx, weapon_id, zoom=2.0, speed_sec=0.2):
    ctx.setdefault("fps_ads", {})[str(weapon_id)] = {
        "zoom": float(zoom), "speed": float(str(speed_sec).replace("s", ""))
    }

@commands_hub.register(".fps.hitbox.multiplier", "Set tactical hitbox multiplier (head: 2.0, leg: 0.5)")
def cmd_fps_hitbox_multiplier(ctx, zone="head", multiplier=2.0):
    ctx.setdefault("hitbox_multipliers", {})[str(zone).lower()] = float(multiplier)

@commands_hub.register(".fps.damage.indicator", "Display directional hit damage indicator indicator")
def cmd_fps_damage_indicator(ctx, enabled=True, duration=1.0):
    ctx.setdefault("damage_indicator", {})["active"] = str(enabled).lower() in ("true", "1")

@commands_hub.register(".fps.ballistics.drop", "Simulate gravity bullet drop over distance")
def cmd_fps_ballistics_drop(ctx, weapon_id, drop_rate=0.05):
    ctx.setdefault("bullet_drop", {})[str(weapon_id)] = float(drop_rate)

@commands_hub.register(".fps.ballistics.penetration", "Set wallbang penetration thickness")
def cmd_fps_ballistics_penetration(ctx, weapon_id, thickness=20.0):
    ctx.setdefault("bullet_penetration", {})[str(weapon_id)] = float(thickness)


# ==============================================================================
# 30. SINIRSIZ CHUNK VE FPS OPTİMİZASYONU (.chunk)
# ==============================================================================

@commands_hub.register(".chunk.create", "Create unlimited chunk world: .chunk.create/dev_zindan/500/100/500 or .chunk.create/ana_dunya/meadow/0/64")
def cmd_chunk_create(ctx, chunk_id, x_size=0, y_size=0, z_size=0):
    # Support both dimension notation (500/100/500) and modern biome notation (meadow/0/64)
    x_str = str(x_size).strip()
    is_named_biome = not (x_str.lstrip('-').isdigit() or x_str in ("0", "unlimited", ""))
    
    if is_named_biome:
        biome = x_str
        seed = int(y_size) if str(y_size).isdigit() else 0
        render_dist = int(z_size) if str(z_size).isdigit() else 64
        is_unlimited = True
        chunk_data = {
            "id": str(chunk_id),
            "unlimited": True,
            "x": 0, "y": 0, "z": 0,
            "biome": biome,
            "seed": seed,
            "render_dist": render_dist,
            "active": True
        }
    else:
        is_unlimited = (x_str in ("0", "unlimited") and str(y_size) in ("0", "unlimited"))
        biome = "meadow"
        render_dist = 64
        chunk_data = {
            "id": str(chunk_id),
            "unlimited": is_unlimited,
            "x": 0 if is_unlimited else int(x_size),
            "y": 0 if is_unlimited else int(y_size),
            "z": 0 if is_unlimited else int(z_size),
            "biome": biome,
            "render_dist": render_dist,
            "active": True
        }

    ctx.setdefault("chunks", {})[str(chunk_id)] = chunk_data
    if "suragl" in ctx:
        ctx["suragl"].chunks[str(chunk_id)] = chunk_data
        if getattr(ctx["suragl"], "scene_mode", 0) == 0:
            ctx["suragl"].set_scene_mode("infinite_world")
        if hasattr(ctx["suragl"], "set_chunk_biome"):
            ctx["suragl"].set_chunk_biome(biome)
        if hasattr(ctx["suragl"], "set_chunk_render_distance"):
            ctx["suragl"].set_chunk_render_distance(render_dist)

    ctx["gameplay"].log(f"CHUNK OLUŞTURULDU: {chunk_id} ({'SINIRSIZ' if is_unlimited else f'{x_size}x{y_size}x{z_size}'}, Biyom: {biome})")

@commands_hub.register(".chunk.optimize.fps", "Enable Frustum & Occlusion Culling with Mesh Batching")
def cmd_chunk_optimize_fps(ctx, chunk_id, render_distance=32, mode="aggressive"):
    if str(chunk_id) in ctx.get("chunks", {}):
        c = ctx["chunks"][str(chunk_id)]
        c["render_dist"] = int(render_distance)
        c["opt_mode"] = str(mode)
    if "suragl" in ctx and hasattr(ctx["suragl"], "set_chunk_render_distance"):
        ctx["suragl"].set_chunk_render_distance(float(render_distance))
    ctx["gameplay"].log(f"CHUNK OPTİMİZASYON: {chunk_id} (Mesafe: {render_distance}, Mod: {mode})")

@commands_hub.register(".chunk.set.biome", "Set chunk world biome: .chunk.set.biome/ana_dunya/alpine (meadow, alpine, autumn, canyon)")
def cmd_chunk_set_biome(ctx, chunk_id, biome="meadow"):
    if str(chunk_id) in ctx.get("chunks", {}):
        ctx["chunks"][str(chunk_id)]["biome"] = str(biome)
    if "suragl" in ctx and hasattr(ctx["suragl"], "set_chunk_biome"):
        ctx["suragl"].set_chunk_biome(str(biome))
    ctx["gameplay"].log(f"CHUNK BİYOM AYARLANDI: {chunk_id} -> {biome}")

@commands_hub.register(".chunk.set.render_distance", "Set chunk render distance: .chunk.set.render_distance/ana_dunya/64")
def cmd_chunk_set_render_distance(ctx, chunk_id, distance=64):
    dist_val = float(distance)
    if str(chunk_id) in ctx.get("chunks", {}):
        ctx["chunks"][str(chunk_id)]["render_dist"] = dist_val
    if "suragl" in ctx and hasattr(ctx["suragl"], "set_chunk_render_distance"):
        ctx["suragl"].set_chunk_render_distance(dist_val)
    ctx["gameplay"].log(f"CHUNK ÇİZİM MESAFESİ: {chunk_id} -> {distance} blok")

@commands_hub.register(".chunk.set.water_level", "Set chunk water level: .chunk.set.water_level/ana_dunya/0.0")
def cmd_chunk_set_water_level(ctx, chunk_id, water_level=0.0):
    lvl = float(water_level)
    if str(chunk_id) in ctx.get("chunks", {}):
        ctx["chunks"][str(chunk_id)]["water_level"] = lvl
    if "suragl" in ctx and hasattr(ctx["suragl"], "set_chunk_water_level"):
        ctx["suragl"].set_chunk_water_level(lvl)
    ctx["gameplay"].log(f"CHUNK SU SEVİYESİ: {chunk_id} -> {lvl}")

@commands_hub.register(".chunk.info", "Print chunk world diagnostic status: .chunk.info/ana_dunya")
def cmd_chunk_info(ctx, chunk_id):
    chunk = ctx.get("chunks", {}).get(str(chunk_id), {})
    biome = chunk.get("biome", "meadow")
    dist = chunk.get("render_dist", 64)
    mode = chunk.get("opt_mode", "aggressive")
    info_str = f"[CHUNK BİLGİ: {chunk_id}] Biyom: {biome} | Çizim Mesafesi: {dist} | GPU Culling: {mode} | Durum: Aktif (60+ FPS)"
    ctx["gameplay"].log(info_str)
    return chunk

@commands_hub.register(".chunk.generate.features", "Enable procedural chunk features: .chunk.generate.features/ana_dunya/true/true/true")
def cmd_chunk_generate_features(ctx, chunk_id, trees="true", flowers="true", rivers="true"):
    if str(chunk_id) in ctx.get("chunks", {}):
        c = ctx["chunks"][str(chunk_id)]
        c["features"] = {
            "trees": str(trees).lower() == "true",
            "flowers": str(flowers).lower() == "true",
            "rivers": str(rivers).lower() == "true"
        }
    ctx["gameplay"].log(f"CHUNK DOĞAL DETAYLAR: {chunk_id} (Ağaçlar: {trees}, Çiçekler: {flowers}, Nehirler: {rivers})")


# ==============================================================================
# 32. SURAGL GELİŞMİŞ AAA MODÜLLERİ (PBR, GI, VOLUMETRICS, SHADERS, POST V2)
# ==============================================================================

@commands_hub.register(".suragl.material.pbr", "Assign PBR textures or parameters: .suragl.material.pbr/nesne/albedo/normal/roughness/metallic")
@commands_hub.register(".surascript.3d.material.pbr", "Assign PBR material properties: .surascript.3d.material.pbr/metal_floor/0.92/0.18/0.0/1.0")
@commands_hub.register(".3d.material.pbr", "Assign PBR material properties")
def cmd_suragl_material_pbr(ctx, object_name, *args):
    mat_dict = {}
    if len(args) >= 1:
        try:
            val0 = float(args[0])
            mat_dict["metallic"] = val0
            mat_dict["roughness"] = float(args[1]) if len(args) > 1 else 0.5
            mat_dict["emission"] = float(args[2]) if len(args) > 2 else 0.0
            mat_dict["ao"] = float(args[3]) if len(args) > 3 else 1.0
        except (ValueError, TypeError):
            mat_dict["albedo"] = str(args[0])
            mat_dict["normal"] = str(args[1]) if len(args) > 1 and args[1] else ""
            mat_dict["roughness"] = float(args[2]) if len(args) > 2 else 0.5
            mat_dict["metallic"] = float(args[3]) if len(args) > 3 else 0.0

    ctx.setdefault("pbr_materials", {})[str(object_name)] = mat_dict
    if "suragl" in ctx:
        ctx["suragl"].pbr_materials[str(object_name)] = mat_dict

@commands_hub.register(".suragl.material.emission", "Set self-illuminating material with HDR bloom: .suragl.material.emission/eye/#ff0055/5.0")
def cmd_suragl_material_emission(ctx, object_name, color_hex="#00e5ff", intensity=4.0):
    if "suragl" in ctx:
        mat = ctx["suragl"].pbr_materials.setdefault(str(object_name), {})
        mat["emission_color"] = str(color_hex)
        mat["emission_intensity"] = float(intensity)

@commands_hub.register(".suragl.material.tessellation", "Enable GPU surface tessellation: .suragl.material.tessellation/floor/1.5")
def cmd_suragl_material_tessellation(ctx, object_name, depth_amount=1.0):
    if "suragl" in ctx:
        mat = ctx["suragl"].pbr_materials.setdefault(str(object_name), {})
        mat["tessellation_depth"] = float(depth_amount)

@commands_hub.register(".suragl.gi.enable", "Enable Global Illumination: .suragl.gi.enable/2/high")
def cmd_suragl_gi_enable(ctx, bounces=2, quality="high"):
    if "suragl" in ctx:
        ctx["suragl"].enable_gi = True
        ctx["suragl"].gi_bounces = int(bounces)

@commands_hub.register(".suragl.ssr.enable", "Enable Screen Space Reflections: .suragl.ssr.enable/high/1.0")
def cmd_suragl_ssr_enable(ctx, quality="high", sharpness=1.0):
    if "suragl" in ctx:
        ctx["suragl"].enable_ssr = True
        ctx["suragl"].ssr_quality = float(sharpness)

@commands_hub.register(".suragl.shadow.softness", "Set PCSS soft shadow blur radius: .suragl.shadow.softness/sun/2.5")
def cmd_suragl_shadow_softness(ctx, light_name, softness_radius=2.0):
    if "suragl" in ctx:
        ctx["suragl"].shadow_softness[str(light_name)] = float(softness_radius)

@commands_hub.register(".suragl.volumetric.fog", "Create 3D interactive volumetric fog: .suragl.volumetric.fog/0.1,0.15,0.2/0.06/true")
def cmd_suragl_volumetric_fog(ctx, color="0.1,0.15,0.2", density=0.06, interactive=True):
    if "suragl" in ctx:
        rgb = [float(c) for c in str(color).split(",")] if "," in str(color) else [0.1, 0.15, 0.2]
        ctx["suragl"].fog_color = rgb
        ctx["suragl"].fog_density = float(density)
        ctx["suragl"].fog_interactive = str(interactive).lower() in ("true", "1")

@commands_hub.register(".suragl.volumetric.light", "Configure volumetric light shaft (God rays)")
def cmd_suragl_volumetric_light(ctx, light_name, dust_amount=0.5, length=20.0):
    if "suragl" in ctx:
        ctx["suragl"].volumetric_lights[str(light_name)] = {
            "dust": float(dust_amount), "length": float(length)
        }

@commands_hub.register(".suragl.fluid.blood_pool", "Spawn realistic fluid blood pool: .suragl.fluid.blood_pool/x/y/z/spread/dry")
def cmd_suragl_fluid_blood_pool(ctx, x, y, z=0, spread_rate=1.0, dry_time=30.0):
    if "suragl" in ctx:
        ctx["suragl"].blood_pools.append({
            "pos": [float(x), float(y), float(z)],
            "spread": float(spread_rate), "dry_time": float(dry_time), "spawn": time.time()
        })

@commands_hub.register(".suragl.shader.inject", "Inject custom GLSL fragment shader into target")
def cmd_suragl_shader_inject(ctx, shader_name, target_object, glsl_source_or_path):
    if "suragl" in ctx:
        ctx["suragl"].custom_shaders[str(shader_name)] = str(glsl_source_or_path)

@commands_hub.register(".suragl.shader.ascii_mode", "Set hybrid ASCII mode charset and palette: .suragl.shader.ascii_mode/true/@%#*+=-:. /green")
def cmd_suragl_shader_ascii_mode(ctx, active=True, charset="@%#*+=-:. ", palette="green"):
    if "suragl" in ctx:
        ctx["suragl"].enable_ascii_hybrid = str(active).lower() in ("true", "1")
        ctx["suragl"].ascii_charset = str(charset)

@commands_hub.register(".suragl.post.vhs_glitch", "Cinematic analog VHS glitch and chromatic aberration: .suragl.post.vhs_glitch/0.8/1.5/0.4")
def cmd_suragl_post_vhs_glitch(ctx, intensity=0.5, rgb_shift=1.0, scratches=0.5):
    if "suragl" in ctx:
        ctx["suragl"].vhs_glitch = float(intensity)
        ctx["suragl"].vhs_rgb_shift = float(rgb_shift)
        ctx["suragl"].vhs_scratches = float(scratches)

@commands_hub.register(".suragl.post.lens_flare", "Anamorphic optical lens flare effect")
def cmd_suragl_post_lens_flare(ctx, light_source="sun", flare_type="anamorphic", intensity=0.7):
    if "suragl" in ctx:
        ctx["suragl"].lens_flare_intensity = float(intensity)

@commands_hub.register(".suragl.post.depth_of_field", "Cinematic Depth of Field (DoF): .suragl.post.depth_of_field/target/1.0/0.3")
def cmd_suragl_post_depth_of_field(ctx, focal_distance=6.0, blur_amount=1.0, focus_speed=0.3):
    if "suragl" in ctx:
        try:
            ctx["suragl"].dof_focal_dist = float(focal_distance)
        except ValueError:
            ctx["suragl"].dof_focal_dist = 6.0
        ctx["suragl"].dof_amount = float(blur_amount)


# ==============================================================================
# 33. AKIŞ VE ETİKET YÖNETİMİ (Flow & Labels)
# ==============================================================================

@commands_hub.register(".label", "Declare jump label: .label/label_name")
def cmd_label(ctx, label_name):
    """Marker for script jump labels."""
    pass

@commands_hub.register(".goto", "Jump to script label: .goto/label_name")
def cmd_goto(ctx, target_label):
    """Jump execution to specified label."""
    if "runner" in ctx:
        ctx["runner"].jump_to_label(str(target_label))


# ==============================================================================
# 34. ZİNDAN, BULMACA VE SİMYA (ProcGen, Puzzle & Alchemy)
# ==============================================================================

@commands_hub.register(".procgen.dungeon.bsp", "Generate procedural BSP dungeon map: .procgen.dungeon.bsp/dungeon1/40/20/6")
def cmd_procgen_dungeon_bsp(ctx, map_name="procgen_dungeon", width=40, height=20, min_room_size=5):
    w = int(width)
    h = int(height)
    min_size = int(min_room_size)

    grid = [['#' for _ in range(w)] for _ in range(h)]
    rooms = []

    class Leaf:
        def __init__(self, x, y, width, height):
            self.x, self.y, self.width, self.height = x, y, width, height
            self.left, self.right = None, None
            self.room = None

        def split(self):
            if self.left or self.right:
                return False
            split_horiz = (self.width / self.height < 1.25) if (self.height / self.width < 1.25) else (self.height > self.width)
            max_size = (self.height if split_horiz else self.width) - min_size
            if max_size <= min_size:
                return False
            split_at = (min_size + max_size) // 2
            if split_horiz:
                self.left = Leaf(self.x, self.y, self.width, split_at)
                self.right = Leaf(self.x, self.y + split_at, self.width, self.height - split_at)
            else:
                self.left = Leaf(self.x, self.y, split_at, self.height)
                self.right = Leaf(self.x + split_at, self.y, self.width - split_at, self.height)
            return True

        def create_rooms(self):
            if self.left or self.right:
                if self.left: self.left.create_rooms()
                if self.right: self.right.create_rooms()
            else:
                rw = max(min_size, self.width - 2)
                rh = max(min_size, self.height - 2)
                rx = self.x + 1
                ry = self.y + 1
                self.room = (rx, ry, rw, rh)
                rooms.append(self.room)

    root = Leaf(0, 0, w, h)
    leaves = [root]
    for _ in range(4):
        new_leaves = []
        for l in leaves:
            if l.split():
                new_leaves.extend([l.left, l.right])
            else:
                new_leaves.append(l)
        leaves = new_leaves

    root.create_rooms()

    for rx, ry, rw, rh in rooms:
        for y in range(ry, min(h - 1, ry + rh)):
            for x in range(rx, min(w - 1, rx + rw)):
                grid[y][x] = '·'

    for i in range(len(rooms) - 1):
        x1 = rooms[i][0] + rooms[i][2] // 2
        y1 = rooms[i][1] + rooms[i][3] // 2
        x2 = rooms[i + 1][0] + rooms[i + 1][2] // 2
        y2 = rooms[i + 1][1] + rooms[i + 1][3] // 2

        cx, cy = x1, y1
        while cx != x2:
            if 0 < cy < h - 1 and 0 < cx < w - 1:
                grid[cy][cx] = '·'
            cx += 1 if x2 > cx else -1
        while cy != y2:
            if 0 < cy < h - 1 and 0 < cx < w - 1:
                grid[cy][cx] = '·'
            cy += 1 if y2 > cy else -1

    map_lines = ["".join(row) for row in grid]
    map_str = "\n".join(map_lines)

    if "assets" in ctx:
        ctx["assets"].register_map(str(map_name), map_str)
        tile_grid, solid_tiles, spawns = ctx["assets"].parse_map(str(map_name))
        ctx["world_grid"] = tile_grid
        ctx["solid_tiles"] = solid_tiles
        if rooms:
            ctx["player_x"] = rooms[0][0] + rooms[0][2] // 2
            ctx["player_y"] = rooms[0][1] + rooms[0][3] // 2
    ctx["gameplay"].log(f"ZİNDAN OLUŞTURULDU (BSP): {map_name} ({w}x{h}, {len(rooms)} oda)")
    return map_str

@commands_hub.register(".puzzle.lever.create", "Create interactive puzzle lever: .puzzle.lever.create/lever1/12/8/door1")
def cmd_puzzle_lever_create(ctx, lever_id, x, y, target_door_id):
    ctx.setdefault("puzzle_levers", {})[str(lever_id)] = {
        "x": int(x), "y": int(y), "target": str(target_door_id), "pulled": False
    }
    if "world_grid" in ctx:
        ctx["world_grid"][(int(x), int(y))] = "/"
    ctx["gameplay"].log(f"BULMACA: Kol oluşturuldu: {lever_id} -> {target_door_id}")

@commands_hub.register(".puzzle.lever.toggle", "Toggle lever and unlock connected door: .puzzle.lever.toggle/lever1")
def cmd_puzzle_lever_toggle(ctx, lever_id):
    levers = ctx.setdefault("puzzle_levers", {})
    if str(lever_id) in levers:
        lev = levers[str(lever_id)]
        lev["pulled"] = not lev["pulled"]
        target = lev["target"]
        ctx["gameplay"].log(f"BULMACA: Kol çekildi! {lever_id} (Durum: {'ÇEKİLİ' if lev['pulled'] else 'BOŞTA'}) -> {target} AÇILDI!")
        if "audio" in ctx:
            ctx["audio"].play_sfx("POWERUP")
        return True
    return False

@commands_hub.register(".alchemy.brew", "Brew potion or craft item: .alchemy.brew/health_elixir/red_herb/flask/SUPER_HEAL")
def cmd_alchemy_brew(ctx, potion_id, ingr1, ingr2, result_item):
    gp = ctx.get("gameplay")
    if gp:
        gp.add_item(str(result_item), f"Simya İksiri ({potion_id})", "consumable", 1)
        if "shadow_memory" in ctx:
            ctx["shadow_memory"].set_value(f"crafted_{potion_id}", 1)
        ctx["gameplay"].log(f"SİMYA: {ingr1} + {ingr2} birleştirildi -> {result_item} üretildi!")
        if "audio" in ctx:
            ctx["audio"].play_sfx("POWERUP")
        return True
    return False


# ==============================================================================
# 32. MINI-WAR, NEEDS, ROOM DRAFT, DIPLOMACY, AND PARODY MULTIPLAYER COMMANDS
# ==============================================================================

def _get_mini_war(ctx):
    """Retrieves or instantiates the MiniWarEngine within context."""
    if "mini_war" not in ctx:
        from surascript.engine.mini_war_engine import MiniWarEngine
        ctx["mini_war"] = MiniWarEngine(ctx)
    return ctx["mini_war"]

# --- 1. İhtiyaç ve Hayatta Kalma Sistemi (.needs) ---

@commands_hub.register(".needs.set", "Set player survival need level: .needs.set/player1/tuvalet/85")
def cmd_needs_set(ctx, player_id, need_type, value):
    mw = _get_mini_war(ctx)
    val = mw.needs.set_need(str(player_id), str(need_type), float(value))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"İHTİYAÇ BELİRLENDİ: {player_id} -> {need_type}: {val:.1f}")
    return val

@commands_hub.register(".needs.drain_rate", "Set room need drain multiplier: .needs.drain_rate/toilet/hunger/1.5")
def cmd_needs_drain_rate(ctx, room_type, need_type, multiplier):
    mw = _get_mini_war(ctx)
    mw.needs.set_drain_rate(str(room_type), str(need_type), float(multiplier))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"TÜKETİM ÇARPANI: Oda '{room_type}' -> {need_type} x{float(multiplier):.2f}")
    return True

@commands_hub.register(".needs.check_penalty", "Check need penalty: .needs.check_penalty/player1/tuvalet/ceza_label")
def cmd_needs_check_penalty(ctx, player_id, need_type, target_label=""):
    mw = _get_mini_war(ctx)
    penalized, msg = mw.needs.check_penalty(str(player_id), str(need_type), str(target_label) if target_label else None)
    if penalized and msg and "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"İHTİYAÇ CEZASI: {msg}")
    return penalized

@commands_hub.register(".needs.get", "Get need value into variable: .needs.get/player1/tuvalet/var_bladder")
def cmd_needs_get(ctx, player_id, need_type, target_var):
    mw = _get_mini_war(ctx)
    p = mw.needs.get_player(str(player_id))
    val = p.get(str(need_type).strip().lower(), 0.0)
    v_name = str(target_var).replace("$", "").strip()
    ctx.setdefault("variables", {})[v_name] = val
    return val

@commands_hub.register(".needs.info", "Log all need stats: .needs.info/player1")
def cmd_needs_info(ctx, player_id):
    mw = _get_mini_war(ctx)
    p = mw.needs.get_player(str(player_id))
    info_str = f"Oyuncu: {player_id} | Açlık: {p.get('hunger', 100):.1f} | Uyku: {p.get('sleep', 100):.1f} | Tuvalet: {p.get('toilet', 0):.1f} | Sıcaklık: {p.get('warmth', 100):.1f} | Moral: {p.get('morale', 100):.1f}"
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(info_str)
    return p

# --- 2. Oda Seçimi ve Şişe Çevirme Sistemi (.room) ---

@commands_hub.register(".room.spin_bottle", "Spin bottle among players: .room.spin_bottle/p1,p2,p3/chosen_p")
def cmd_room_spin_bottle(ctx, player_list, target_var="selected_player"):
    mw = _get_mini_war(ctx)
    if isinstance(player_list, str):
        candidates = [p.strip() for p in re.split(r"[,;|+ ]+", player_list) if p.strip()]
    else:
        candidates = list(player_list)
    chosen = mw.rooms.spin_bottle(candidates, str(target_var))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"🍾 ŞİŞE DÖNDÜRÜLDÜ: Masadaki şişe durdu -> Seçilen Oyuncu: {chosen}!")
    return chosen

@commands_hub.register(".room.claim", "Claim room and acquire radiator perks: .room.claim/player1/mutfak")
def cmd_room_claim(ctx, player_id, room_name):
    mw = _get_mini_war(ctx)
    mw.rooms.claim_room(str(player_id), str(room_name))
    room_data = mw.rooms.rooms.get(str(room_name).lower(), {})
    heat = room_data.get("heat", 75)
    perk = room_data.get("bonus", "Standart Oda")
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"ODA TESCİLLENDİ: {player_id} artık '{room_name}' odasının sahibi! (Kalorifer: {heat}°, Bonus: {perk})")
    return True

@commands_hub.register(".room.set_heat", "Set radiator heat in room: .room.set_heat/kazan_dairesi/100")
def cmd_room_set_heat(ctx, room_name, heat_level):
    mw = _get_mini_war(ctx)
    mw.rooms.set_radiator_level(str(room_name), int(heat_level))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"KALORİFER VANASI: '{room_name}' sıcaklığı {heat_level}° olarak ayarlandı.")
    return True

# --- 3. Asker Keko ve Otonom Sürü Davranışları (.unit) ---

@commands_hub.register(".unit.set.behavior", "Set soldier AI behavior: .unit.set.behavior/soldier1/keko_corridor")
def cmd_unit_set_behavior(ctx, unit_id, behavior_type):
    mw = _get_mini_war(ctx)
    success = mw.units.set_behavior(str(unit_id), str(behavior_type))
    if success and "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"BİRLİK DAVRANIŞI: {unit_id} -> {behavior_type}")
    return success

@commands_hub.register(".unit.spawn_timer", "Automate unit spawn timer: .unit.spawn_timer/mutfak/10/2/player1")
def cmd_unit_spawn_timer(ctx, room_id, interval_sec=10, count=1, owner_id="player1"):
    mw = _get_mini_war(ctx)
    mw.units.setup_spawn_timer(str(room_id), float(interval_sec), int(count), str(owner_id))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"OTOMATİK ASKER ÜRETİMİ: '{room_id}' odasından her {interval_sec} saniyede {count} mini asker doğacak.")
    return True

@commands_hub.register(".unit.spawn", "Instantly spawn unit: .unit.spawn/keko1/player1/koridor/keko_corridor")
def cmd_unit_spawn(ctx, unit_id, owner_id="player1", room_id="koridor", behavior="keko_corridor"):
    mw = _get_mini_war(ctx)
    u = mw.units.spawn_unit(str(unit_id), str(owner_id), str(room_id), str(behavior))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"ASKER SAHAYA İNDİ: {unit_id} ({behavior}) -> {room_id}")
    return u

# --- 4. Diplomatik Toplantı ve Baskın Sistemleri (.diplomacy) ---

@commands_hub.register(".diplomacy.meeting.start", "Start summit in room: .diplomacy.meeting.start/salon/player1")
def cmd_diplomacy_meeting_start(ctx, room_id, host_id="player1"):
    mw = _get_mini_war(ctx)
    mw.diplomacy.start_meeting(str(room_id), str(host_id))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"🏛️ DİPLOMATİK ZİRVE BAŞLADI: '{room_id}' odasında sesli/yazılı müzakere masası kuruldu! (Lider: {host_id})")
    return True

@commands_hub.register(".diplomacy.meeting.raid", "Raid meeting: .diplomacy.meeting.raid/keko_lider/salon/kaka_firlat")
def cmd_diplomacy_meeting_raid(ctx, raider_id, target_room_id, action_type="kaka_firlat"):
    mw = _get_mini_war(ctx)
    success, desc = mw.diplomacy.raid_meeting(str(raider_id), str(target_room_id), str(action_type))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(desc)
    if "audio" in ctx and hasattr(ctx["audio"], "play_sfx"):
        ctx["audio"].play_sfx("EXPLOSION")
    return success

@commands_hub.register(".diplomacy.meeting.end", "End summit: .diplomacy.meeting.end/salon")
def cmd_diplomacy_meeting_end(ctx, room_id):
    mw = _get_mini_war(ctx)
    mw.diplomacy.end_meeting(str(room_id))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"ZİRVE SONA ERDİ: '{room_id}' odasındaki toplantı kapandı.")
    return True

# --- 5. Küresel Haber Akışı ve Propaganda Sistemi (.news) ---

@commands_hub.register(".news.broadcast", "Broadcast global news: .news.broadcast/GeneralAli/Kazan dairesini ele geçirdik!")
def cmd_news_broadcast(ctx, author_id, *text_parts):
    mw = _get_mini_war(ctx)
    raw_text = " ".join(str(p) for p in text_parts)
    entry = mw.news.broadcast(str(author_id), raw_text)
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(entry["formatted"])
    return entry

@commands_hub.register(".news.filter.profanity", "Toggle profanity filter: .news.filter.profanity/true")
def cmd_news_filter_profanity(ctx, enabled="true"):
    mw = _get_mini_war(ctx)
    is_on = str(enabled).lower() in ("true", "1", "yes", "acik", "açık", "on")
    mw.news.set_filter(is_on)
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"KÜFÜR FİLTRESİ: {'DEVREDE (Komik sesler aktif)' if is_on else 'DEVRE DIŞI'}")
    return is_on

# --- 6. Absürt ve Biyolojik Eylem Komutları (.action) ---

@commands_hub.register(".action.payload.throw", "Throw biological or absurd payload: .action.payload.throw/player1/player2/kaka")
def cmd_action_payload_throw(ctx, source_id, target_id, payload_type="kaka"):
    mw = _get_mini_war(ctx)
    success, desc = mw.actions.throw_payload(str(source_id), str(target_id), str(payload_type))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(desc)
    if "audio" in ctx and hasattr(ctx["audio"], "play_sfx"):
        ctx["audio"].play_sfx("HIT")
    return success

# --- 7. Gelişmiş Multiplayer Ağ Komutları (.network) ---

@commands_hub.register(".network.lobby.create", "Host authoritative multiplayer lobby: .network.lobby.create/SuraBaskini/8/7777")
def cmd_network_lobby_create(ctx, lobby_name="MainDraftLobby", max_players=8, port=7777):
    mw = _get_mini_war(ctx)
    lobby = mw.network.create_lobby(str(lobby_name), int(max_players), int(port))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"🌐 LOBİ OLUŞTURULDU: '{lobby_name}' (Port: {port}, Maks Oyuncu: {max_players})")
    return lobby

@commands_hub.register(".network.lobby.set_slot", "Lock player room slot in lobby: .network.lobby.set_slot/player1/mutfak")
def cmd_network_lobby_set_slot(ctx, player_id, chosen_room_type):
    mw = _get_mini_war(ctx)
    mw.network.set_slot(str(player_id), str(chosen_room_type))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"LOBİ YUVASI KİLİTLENDİ: {player_id} -> {chosen_room_type}")
    return True

@commands_hub.register(".network.lobby.start_draft", "Synchronize room selection draft: .network.lobby.start_draft/30")
def cmd_network_lobby_start_draft(ctx, duration_sec=30):
    mw = _get_mini_war(ctx)
    mw.network.start_draft(float(duration_sec))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"🎲 ODA SEÇİM DRAFTI BAŞLADI: Şişe dönüyor, süre {duration_sec} saniye!")
    return True

@commands_hub.register(".network.rpc.send", "Send direct RPC packet to client: .network.rpc.send/client2/SHAKE_SCREEN/5.0")
def cmd_network_rpc_send(ctx, target_client_id, cmd_name, *params):
    mw = _get_mini_war(ctx)
    pkt = mw.network.rpc_send(str(target_client_id), str(cmd_name), *params)
    return pkt

@commands_hub.register(".network.rpc.broadcast", "Broadcast RPC event to all clients: .network.rpc.broadcast/TITAN_SPAWNED/kazan_dairesi")
def cmd_network_rpc_broadcast(ctx, cmd_name, *params):
    mw = _get_mini_war(ctx)
    pkt = mw.network.rpc_broadcast(str(cmd_name), *params)
    return pkt

@commands_hub.register(".network.sync.transform", "Sync entity position at frequency: .network.sync.transform/unit_12/30/14.5/2.0/8.0")
def cmd_network_sync_transform(ctx, object_id, update_hz=30, x=0, y=0, z=0):
    mw = _get_mini_war(ctx)
    data = mw.network.sync_transform(str(object_id), float(update_hz), float(x), float(y), float(z))
    return data

@commands_hub.register(".network.authority.transfer", "Transfer room or entity network authority: .network.authority.transfer/banyo/player2")
def cmd_network_authority_transfer(ctx, object_id, new_owner_id):
    mw = _get_mini_war(ctx)
    success = mw.network.transfer_authority(str(object_id), str(new_owner_id))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"AĞ YETKİSİ DEVREDİLDİ: '{object_id}' yetkisi artık {new_owner_id} üzerinde!")
    return success

@commands_hub.register(".network.voice.create_channel", "Create virtual voice room channel: .network.voice.create_channel/toplanti_salon")
def cmd_network_voice_create_channel(ctx, room_id):
    mw = _get_mini_war(ctx)
    ch = mw.network.create_voice_channel(str(room_id))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"🎙️ SES KANALI AÇILDI: {ch['id']} aktif.")
    return ch

@commands_hub.register(".network.voice.sabotage", "Sabotage voice channel stream: .network.voice.sabotage/troll1/meeting_salon")
def cmd_network_voice_sabotage(ctx, raider_id, channel_id):
    mw = _get_mini_war(ctx)
    success = mw.network.sabotage_voice_channel(str(raider_id), str(channel_id))
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"⚠️ SES SABOTAJI: {raider_id}, '{channel_id}' kanalına parazit ve gürültü bastı!")
    return success


# ==============================================================================
# 28. SURASCRIPT MOBILE & TOUCH VIRTUAL CONTROLLER ENGINE (Android & Dokunmatik)
# ==============================================================================

def _get_mobile_mgr(ctx):
    from surascript.engine.mobile_controls import MobileControlsManager
    mgr = ctx.get("mobile_controls")
    if not mgr:
        mgr = MobileControlsManager()
        ctx["mobile_controls"] = mgr
    return mgr

@commands_hub.register(".mobile.controls.enable", "Enable or disable on-screen mobile virtual controls: .mobile.controls.enable/true")
@commands_hub.register(".mobile.touch.enable", "Alias for mobile virtual controls enable")
def cmd_mobile_controls_enable(ctx, enabled=True):
    mgr = _get_mobile_mgr(ctx)
    val = str(enabled).lower() in ("true", "1", "yes", "on", "aktif")
    mgr.enabled = val
    return mgr.enabled

@commands_hub.register(".mobile.controls.layout", "Set mobile layout mode ('dpad_actions', 'portrait', 'minimal'): .mobile.controls.layout/portrait")
def cmd_mobile_controls_layout(ctx, mode="dpad_actions"):
    mgr = _get_mobile_mgr(ctx)
    mgr.layout_mode = str(mode)
    is_portrait = "portrait" in str(mode).lower() or "dikey" in str(mode).lower()
    orient = "portrait" if is_portrait else "landscape"
    mgr.rebuild_layout(mgr.screen_width, mgr.screen_height, orientation=orient)
    return mgr.layout_mode

@commands_hub.register(".mobile.controls.opacity", "Set mobile overlay opacity: .mobile.controls.opacity/0.75")
def cmd_mobile_controls_opacity(ctx, opacity=0.7):
    mgr = _get_mobile_mgr(ctx)
    try:
        mgr.opacity = max(0.0, min(1.0, float(opacity)))
    except Exception:
        pass
    return mgr.opacity

@commands_hub.register(".mobile.vibrate", "Trigger mobile device haptic vibration feedback: .mobile.vibrate/50")
@commands_hub.register(".mobile.haptic", "Alias for mobile vibration")
def cmd_mobile_vibrate(ctx, duration_ms=40):
    mgr = _get_mobile_mgr(ctx)
    dur = int(duration_ms) if str(duration_ms).isdigit() else 40
    mgr.trigger_haptic(dur)
    return dur

@commands_hub.register(".mobile.orientation", "Query or lock mobile orientation ('landscape', 'portrait'): .mobile.orientation/landscape")
def cmd_mobile_orientation(ctx, orientation=None):
    mgr = _get_mobile_mgr(ctx)
    if orientation:
        orient = "portrait" if "port" in str(orientation).lower() or "dik" in str(orientation).lower() else "landscape"
        mgr.rebuild_layout(mgr.screen_width, mgr.screen_height, orientation=orient)
    return mgr.orientation

@commands_hub.register(".mobile.touch.simulate", "Simulate a pointer touch down/up for testing: .mobile.touch.simulate/100/100/down")
def cmd_mobile_touch_simulate(ctx, x=100, y=100, action="down", pointer_id=0):
    mgr = _get_mobile_mgr(ctx)
    px = float(x)
    py = float(y)
    pid = int(pointer_id)
    if action == "down":
        return mgr.handle_pointer_down(px, py, pointer_id=pid)
    elif action == "move":
        return mgr.handle_pointer_move(px, py, pointer_id=pid)
    else:
        return mgr.handle_pointer_up(pointer_id=pid)


# ==============================================================================
# 35. YAPAY ZEKA API ENTEGRASYONu (AI Integration - Kademe 8)
# Kullanıcı herhangi bir AI sağlayıcısının API anahtarını Ayarlar'dan girerek
# NPC, düşman ve oyun diyalog sistemlerinde yapay zekayı kullanabilir.
# Desteklenen: OpenAI, Anthropic, Google Gemini, Özel/Yerel endpoint
# ==============================================================================

def _get_ai_engine():
    """AI engine singleton'ını import eder."""
    from surascript.engine.ai_engine import ai_engine
    return ai_engine


@commands_hub.register(".ai.npc.set_personality",
    "NPC kişiliğini/karakter talimatını tanımla: .ai.npc.set_personality/npc_id/\"Kişilik açıklaması\"")
@commands_hub.register(".ai.npc.personality",
    "Alias: .ai.npc.personality/npc_id/\"Talimat\"")
def cmd_ai_npc_set_personality(ctx, npc_id="npc", personality="Sen bir oyun NPC'sisin."):
    """NPC için yapay zeka kişilik talimatı tanımlar."""
    clean_id = str(npc_id).strip().strip('"\'[]')
    clean_p = str(personality).strip().strip('"\'')
    _get_ai_engine().set_npc_personality(clean_id, clean_p)
    return clean_p


@commands_hub.register(".ai.npc.say",
    "NPC'ye mesaj gönder, yanıtı değişkene kaydet: .ai.npc.say/npc_id/\"Mesaj\"/yanit_degiskeni")
@commands_hub.register(".ai.npc.ask",
    "Alias: .ai.npc.ask/npc_id/\"Mesaj\"/degisken")
def cmd_ai_npc_say(ctx, npc_id="npc", message="Merhaba", result_var="ai_response",
                   fallback="..."):
    """
    NPC'ye mesaj gönder, yapay zeka yanıtını belirtilen değişkene yaz.
    .ai.npc.say/kasaba_demircisi/"Bu kılıcı tamir edebilir misin?"/yanit
    """
    clean_id = str(npc_id).strip().strip('"\'[]')
    clean_msg = str(message).strip().strip('"\'')
    clean_var = str(result_var).strip().lstrip("$").strip('"\'[]') or "ai_response"
    clean_fb = str(fallback).strip().strip('"\'')
    response = _get_ai_engine().npc_say(clean_id, clean_msg, fallback_text=clean_fb)
    # Yanıtı script değişkenine yaz
    if "variables" not in ctx:
        ctx["variables"] = {}
    ctx["variables"][clean_var] = response
    return response


@commands_hub.register(".ai.npc.reset",
    "NPC sohbet geçmişini sıfırla: .ai.npc.reset/npc_id")
def cmd_ai_npc_reset(ctx, npc_id="npc"):
    """NPC'nin konuşma hafızasını temizler, yeni sohbet başlar."""
    clean_id = str(npc_id).strip().strip('"\'[]')
    _get_ai_engine().npc_reset_history(clean_id)


@commands_hub.register(".ai.enemy.set_behavior",
    "Düşman taktik/davranış talimatı tanımla: .ai.enemy.set_behavior/enemy_id/\"Talimat\"")
@commands_hub.register(".ai.enemy.behavior",
    "Alias: .ai.enemy.behavior/enemy_id/\"Talimat\"")
def cmd_ai_enemy_set_behavior(ctx, enemy_id="enemy", behavior="Sen bir oyun düşmanısın."):
    """Düşman için yapay zeka davranış talimatı tanımlar."""
    clean_id = str(enemy_id).strip().strip('"\'[]')
    clean_b = str(behavior).strip().strip('"\'')
    _get_ai_engine().set_enemy_behavior(clean_id, clean_b)
    return clean_b


@commands_hub.register(".ai.enemy.decide",
    "Düşman taktik kararı al: .ai.enemy.decide/enemy_id/\"Oyun durumu\"/karar_degiskeni")
def cmd_ai_enemy_decide(ctx, enemy_id="enemy", game_context="Oyuncu yaklaşıyor.",
                         result_var="ai_decision", fallback="Saldır!"):
    """
    Düşman için yapay zekadan taktik karar alır.
    game_context: Oyun durumu açıklaması (oyuncu HP, konum, durum, vb.)
    .ai.enemy.decide/goblin_boss/"Oyuncu 30 HP, yakın mesafede"/goblin_karar
    """
    clean_id = str(enemy_id).strip().strip('"\'[]')
    clean_c = str(game_context).strip().strip('"\'')
    clean_var = str(result_var).strip().lstrip("$").strip('"\'[]') or "ai_decision"
    clean_fb = str(fallback).strip().strip('"\'')
    response = _get_ai_engine().enemy_decision(clean_id, clean_c, fallback_text=clean_fb)
    if "variables" not in ctx:
        ctx["variables"] = {}
    ctx["variables"][clean_var] = response
    return response


@commands_hub.register(".ai.ask",
    "Genel yapay zeka sorgusu: .ai.ask/\"Kullanıcı mesajı\"/degisken/\"Sistem talimatı\"")
@commands_hub.register(".ai.chat",
    "Alias genel AI sorgusu: .ai.chat/\"Mesaj\"/degisken")
def cmd_ai_ask(ctx, message="", result_var="ai_response",
               system_prompt="", fallback="Yanıt alınamadı."):
    """
    Yapay zekaya genel sorgu gönderir, yanıtı değişkene yazar.
    .ai.ask/"Bu zindanda ne gizli?"/hazine_ipucu/"Sen bir zindan rehberisin."
    """
    clean_msg = str(message).strip().strip('"\'')
    clean_var = str(result_var).strip().lstrip("$").strip('"\'[]') or "ai_response"
    clean_sys = str(system_prompt).strip().strip('"\'')
    clean_fb = str(fallback).strip().strip('"\'')
    response = _get_ai_engine().ask(
        clean_msg,
        system_prompt=clean_sys,
        fallback_text=clean_fb
    )
    if "variables" not in ctx:
        ctx["variables"] = {}
    ctx["variables"][clean_var] = response
    return response


@commands_hub.register(".ai.cache.clear",
    "Yapay zeka yanıt önbelleğini temizle: .ai.cache.clear")
def cmd_ai_cache_clear(ctx):
    """AI yanıt önbelleğini temizler."""
    _get_ai_engine().clear_cache()


@commands_hub.register(".ai.status",
    "Yapay zeka durumunu değişkene yaz: .ai.status/durum_degiskeni")
def cmd_ai_status(ctx, result_var="ai_status"):
    """AI entegrasyonunun aktif olup olmadığını ve sağlayıcısını bildirir."""
    from surascript.config import settings_mgr
    clean_var = str(result_var).strip().lstrip("$").strip('"\'[]') or "ai_status"
    enabled = bool(settings_mgr.get("ai", "ai_enabled", False))
    provider = str(settings_mgr.get("ai", "ai_provider", "openai"))
    has_key = bool(str(settings_mgr.get("ai", "ai_api_key", "")).strip())
    # Özel/yerel modellerde (Ollama, LM Studio) API anahtarı zorunlu değildir
    if provider == "custom":
        has_key = True
    status = f"{'Aktif' if enabled and has_key else 'Devre Dışı'} | Sağlayıcı: {provider}"
    if "variables" not in ctx:
        ctx["variables"] = {}
    ctx["variables"][clean_var] = status
    return status


# ==============================================================================
# CANLI CHATBOT VE KONSOL GİRİŞ/ÇIKIŞ KOMUTLARI
# ==============================================================================

@commands_hub.register(".ai.chatbot", "Canlı Yapay Zeka Chatbotunu Başlat: .ai.chatbot")
@commands_hub.register(".ai.chat.interactive", "Alias: .ai.chat.interactive")
def cmd_ai_chatbot(ctx, personality="", npc_name="SuraScript Asistanı"):
    """
    SuraScript interaktif terminal yapay zeka chatbot modunu başlatır.
    Kullanıcı canlı olarak mesaj yazar ve NPC/asistan yanıt verir.
    """
    from surascript.engine.ai_engine import launch_ai_chatbot
    clean_p = str(personality).strip().strip('"\'')
    clean_n = str(npc_name).strip().strip('"\'') or "SuraScript Asistanı"
    launch_ai_chatbot(personality=clean_p, npc_name=clean_n)


@commands_hub.register(".system.input", "Konsoldan kullanıcı girdisi oku: .system.input/\"Mesajınız: \"/hedef_degisken")
@commands_hub.register(".io.input", "Alias konsol girdisi: .io.input/prompt/degisken")
@commands_hub.register(".input.prompt", "Alias konsol girdisi: .input.prompt/prompt/degisken")
def cmd_system_input(ctx, prompt="> ", result_var="user_input", default_val=""):
    """
    Kullanıcıdan konsol üzerinden metin girdisi alır ve değişkene yazar.
    Non-interactive veya test ortamlarında kilitlenmeden default_val döndürür.
    Argüman sırası esnektir: ("prompt", "var") veya ("var", "prompt").
    """
    import sys
    p_str = str(prompt).strip()
    r_str = str(result_var).strip()

    # Eğer 2. parametre tırnaklı metin ise ve 1. parametre değişken adıysa sırayı düzelt
    if (r_str.startswith('"') or r_str.startswith("'") or " " in r_str) and not (p_str.startswith('"') or p_str.startswith("'")):
        clean_var = p_str.lstrip("$").strip('"\'[]') or "user_input"
        clean_prompt = r_str.strip('"\'')
    else:
        clean_prompt = p_str.strip('"\'')
        clean_var = r_str.lstrip("$").strip('"\'[]') or "user_input"

    if not sys.stdin or not hasattr(sys.stdin, "isatty") or not sys.stdin.isatty():
        val = default_val or "Merhaba"
    else:
        try:
            val = input(clean_prompt).strip()
        except (EOFError, KeyboardInterrupt):
            val = "cikis"
    if "variables" not in ctx:
        ctx["variables"] = {}
    ctx["variables"][clean_var] = val
    return val


@commands_hub.register(".system.print", "Konsola renkli yazı yazdır: .system.print/\"Mesaj\"/renk")
@commands_hub.register(".io.print", "Alias konsola yazdır: .io.print/\"Mesaj\"/renk")
@commands_hub.register(".console.log", "Alias konsola yazdır: .console.log/\"Mesaj\"")
def cmd_system_print(ctx, text="", color=""):
    """Konsola standart veya renkli metin satırı yazdırır."""
    clean_text = str(text).strip().strip('"\'')
    clean_col = str(color).strip().strip('"\'').lower()
    from surascript.engine.renderer import Color
    fg = Color.get_fg(clean_col) if clean_col else ""
    reset = Color.RESET if fg else ""
    print(f"{fg}{clean_text}{reset}")


# =============================================================================
# SURASCRIPT 2D GRAPHIC ENGINE (ENGINE2D) COMMAND SUITE
# Lead Architect & Creator: Supra | © 2026 Sura Project
# =============================================================================

# --- 1. Window & Engine Lifecycle ---
@commands_hub.register(".engine2d.init", "Init 2D graphical window: .engine2d.init/width/height/title", legacy_name="ENGINE2D:INIT")
@commands_hub.register(".engine2d.window", "Set window dimensions: .engine2d.window/width/height/title")
def cmd_engine2d_init(ctx, width=1280, height=720, title="SuraScript 2D Studio"):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.ensure_window(width=int(width), height=int(height), title=str(title))
    return True

@commands_hub.register(".engine2d.clear", "Clear 2D canvas with color: .engine2d.clear/#10141e", legacy_name="ENGINE2D:CLEAR")
def cmd_engine2d_clear(ctx, color="#10141e"):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.clear(color)

@commands_hub.register(".engine2d.poll", "Poll 2D engine events and update input: .engine2d.poll")
def cmd_engine2d_poll(ctx):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        return e2d.poll_events()
    return True

@commands_hub.register(".engine2d.target_fps", "Set target FPS: .engine2d.target_fps/60")
def cmd_engine2d_target_fps(ctx, fps=60):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.target_fps = max(1, int(fps))

@commands_hub.register(".engine2d.bg_color", "Set background clear color: .engine2d.bg_color/#10141e")
def cmd_engine2d_bg_color(ctx, color="#10141e"):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        from surascript.engine.engine_2d import Color2D
        e2d.bg_color = Color2D.parse(color)

@commands_hub.register(".engine2d.screenshot", "Save canvas screenshot: .engine2d.screenshot/path.png")
def cmd_engine2d_screenshot(ctx, path="screenshot.png"):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.save_screenshot(str(path))

@commands_hub.register(".engine2d.close", "Close 2D graphic window: .engine2d.close")
def cmd_engine2d_close(ctx):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.close()


# --- 2. 2D Camera ---
@commands_hub.register(".camera2d.pos", "Set camera position: .camera2d.pos/x/y", legacy_name="CAMERA2D:POS")
def cmd_camera2d_pos(ctx, x, y):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.camera.set_position(float(x), float(y))

@commands_hub.register(".camera2d.follow", "Smooth camera target follow: .camera2d.follow/target_x/target_y/lerp", legacy_name="CAMERA2D:FOLLOW")
def cmd_camera2d_follow(ctx, target_x, target_y, lerp=0.1):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.camera.follow(float(target_x), float(target_y), float(lerp))

@commands_hub.register(".camera2d.zoom", "Set camera zoom: .camera2d.zoom/factor/immediate", legacy_name="CAMERA2D:ZOOM")
def cmd_camera2d_zoom(ctx, factor=1.0, immediate=False):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        imm = str(immediate).lower() in ("true", "1", "yes")
        e2d.camera.set_zoom(float(factor), immediate=imm)

@commands_hub.register(".camera2d.shake", "Trigger camera shake: .camera2d.shake/intensity/duration", legacy_name="CAMERA2D:SHAKE")
def cmd_camera2d_shake(ctx, intensity=8.0, duration=0.3):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.camera.shake(float(intensity), float(duration))

@commands_hub.register(".camera2d.bounds", "Set camera bounds: .camera2d.bounds/min_x/min_y/max_x/max_y")
def cmd_camera2d_bounds(ctx, min_x, min_y, max_x, max_y):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.camera.set_bounds(float(min_x), float(min_y), float(max_x), float(max_y))

@commands_hub.register(".camera2d.reset", "Reset camera: .camera2d.reset")
def cmd_camera2d_reset(ctx):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.camera.set_position(e2d.virtual_width // 2, e2d.virtual_height // 2)
        e2d.camera.set_zoom(1.0, immediate=True)
        e2d.camera.clear_bounds()


# --- 3. Sprites & Animations ---
@commands_hub.register(".sprite.create", "Create color block sprite: .sprite.create/id/w/h/color", legacy_name="SPRITE:CREATE")
@commands_hub.register(".sprite2d.create", "Alias create sprite")
def cmd_sprite_create(ctx, sprite_id, width, height, color="white"):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        from surascript.engine.engine_2d import Sprite2D
        s = Sprite2D.create_colored(int(width), int(height), color, name=str(sprite_id))
        e2d.register_sprite(str(sprite_id), s)

@commands_hub.register(".sprite.load", "Load sprite from file: .sprite.load/id/path", legacy_name="SPRITE:LOAD")
@commands_hub.register(".sprite2d.load", "Alias load sprite")
def cmd_sprite_load(ctx, sprite_id, file_path):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        from surascript.engine.engine_2d import Sprite2D
        s = Sprite2D.from_file(str(file_path), name=str(sprite_id))
        if s is not None:
            e2d.register_sprite(str(sprite_id), s)
            return True
    return False

@commands_hub.register(".sprite.sheet", "Load spritesheet: .sprite.sheet/id/path/frame_w/frame_h", legacy_name="SPRITE:SHEET")
@commands_hub.register(".sprite2d.sheet", "Alias load spritesheet")
def cmd_sprite_sheet(ctx, sheet_id, file_path, frame_w, frame_h, spacing=0, margin=0):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        from surascript.engine.engine_2d import SpriteSheet2D
        ss = SpriteSheet2D.from_file(str(file_path), int(frame_w), int(frame_h), int(spacing), int(margin))
        if ss is not None:
            e2d.register_spritesheet(str(sheet_id), ss)
            return True
    return False

@commands_hub.register(".sprite.anim", "Register animation: .sprite.anim/sheet_id/anim_name/0,1,2,3/fps/loop", legacy_name="SPRITE:ANIM")
@commands_hub.register(".sprite2d.anim", "Alias register animation")
def cmd_sprite_anim(ctx, sheet_id, anim_name, frames_str, fps=10, loop=True):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        from surascript.engine.engine_2d import Animation2D
        sheet = e2d.spritesheets.get(str(sheet_id))
        if sheet is not None:
            indices = [int(x.strip()) for x in str(frames_str).split(",") if x.strip().isdigit()]
            frames = [sheet.get_frame(idx) for idx in indices if sheet.get_frame(idx) is not None]
            is_loop = str(loop).lower() in ("true", "1", "yes")
            anim = Animation2D(str(anim_name), frames, fps=float(fps), loop=is_loop)
            e2d.register_animation(str(anim_name), anim)
            return True
    return False

@commands_hub.register(".sprite.draw", "Draw sprite screen space: .sprite.draw/id/x/y/scale/rot/alpha", legacy_name="SPRITE:DRAW")
@commands_hub.register(".sprite2d.draw", "Alias draw sprite")
def cmd_sprite_draw(ctx, sprite_id, x, y, scale=1.0, rot=0.0, alpha=1.0, flip_x=False, flip_y=False):
    e2d = ctx.get("engine2d")
    if e2d is not None and e2d.canvas is not None:
        s = e2d.sprites.get(str(sprite_id))
        if s is not None:
            fx = str(flip_x).lower() in ("true", "1", "yes")
            fy = str(flip_y).lower() in ("true", "1", "yes")
            s.draw(e2d.canvas, float(x), float(y), scale_x=float(scale), scale_y=float(scale),
                   rotation=float(rot), alpha=float(alpha), flip_x=fx, flip_y=fy, camera=None)

@commands_hub.register(".sprite.draw_world", "Draw sprite in world space with camera: .sprite.draw_world/id/x/y/scale/rot/alpha", legacy_name="SPRITE:DRAW_WORLD")
@commands_hub.register(".sprite2d.draw_world", "Alias draw sprite world")
def cmd_sprite_draw_world(ctx, sprite_id, x, y, scale=1.0, rot=0.0, alpha=1.0, flip_x=False, flip_y=False):
    e2d = ctx.get("engine2d")
    if e2d is not None and e2d.canvas is not None:
        s = e2d.sprites.get(str(sprite_id))
        if s is not None:
            fx = str(flip_x).lower() in ("true", "1", "yes")
            fy = str(flip_y).lower() in ("true", "1", "yes")
            s.draw(e2d.canvas, float(x), float(y), scale_x=float(scale), scale_y=float(scale),
                   rotation=float(rot), alpha=float(alpha), flip_x=fx, flip_y=fy, camera=e2d.camera)

@commands_hub.register(".sprite.tint", "Set sprite color tint: .sprite.tint/id/color")
def cmd_sprite_tint(ctx, sprite_id, color):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        s = e2d.sprites.get(str(sprite_id))
        if s is not None:
            from surascript.engine.engine_2d import Color2D
            s.color_tint = Color2D.parse(color)

@commands_hub.register(".sprite.anchor", "Set sprite anchor: .sprite.anchor/id/center")
def cmd_sprite_anchor(ctx, sprite_id, anchor="center"):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        s = e2d.sprites.get(str(sprite_id))
        if s is not None:
            s.anchor = str(anchor).lower().strip()


# --- 4. Multi-Layer Tilemaps ---
@commands_hub.register(".tilemap.create", "Create tilemap: .tilemap.create/id/cols/rows/tile_size", legacy_name="TILEMAP:CREATE")
@commands_hub.register(".tilemap2d.create", "Alias create tilemap")
def cmd_tilemap_create(ctx, tilemap_id, cols=60, rows=40, tile_size=32):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        from surascript.engine.engine_2d import Tilemap2D
        tm = Tilemap2D(tile_size=int(tile_size))
        tm.add_layer("main", cols=int(cols), rows=int(rows))
        e2d.register_tilemap(str(tilemap_id), tm)

@commands_hub.register(".tilemap.set_tile", "Set tile: .tilemap.set_tile/id/layer/col/row/tile_id", legacy_name="TILEMAP:SET_TILE")
@commands_hub.register(".tilemap2d.set_tile", "Alias set tile")
def cmd_tilemap_set_tile(ctx, tilemap_id, layer_name, col, row, tile_id):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        tm = e2d.tilemaps.get(str(tilemap_id))
        if tm is not None:
            tm.set_tile(str(layer_name), int(col), int(row), int(tile_id))

@commands_hub.register(".tilemap.set_solid", "Set tile collision property: .tilemap.set_solid/id/tile_id/is_solid", legacy_name="TILEMAP:SET_SOLID")
@commands_hub.register(".tilemap2d.set_solid", "Alias set solid")
def cmd_tilemap_set_solid(ctx, tilemap_id, tile_id, is_solid=True):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        tm = e2d.tilemaps.get(str(tilemap_id))
        if tm is not None:
            solid_bool = str(is_solid).lower() in ("true", "1", "yes")
            if solid_bool:
                tm.solid_tile_ids.add(int(tile_id))
            else:
                tm.solid_tile_ids.discard(int(tile_id))

@commands_hub.register(".tilemap.from_ascii", "Create graphical tilemap from ASCII: .tilemap.from_ascii/id/ascii_str/tile_size", legacy_name="TILEMAP:FROM_ASCII")
@commands_hub.register(".tilemap2d.from_ascii", "Alias from ascii")
def cmd_tilemap_from_ascii(ctx, tilemap_id, ascii_str, tile_size=32):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        from surascript.engine.engine_2d import Tilemap2D
        clean_str = str(ascii_str).replace("\\n", "\n")
        tm = Tilemap2D.from_ascii(clean_str, tile_size=int(tile_size))
        e2d.register_tilemap(str(tilemap_id), tm)

@commands_hub.register(".tilemap.draw", "Draw tilemap: .tilemap.draw/id", legacy_name="TILEMAP:DRAW")
@commands_hub.register(".tilemap2d.draw", "Alias draw tilemap")
def cmd_tilemap_draw(ctx, tilemap_id):
    e2d = ctx.get("engine2d")
    if e2d is not None and e2d.canvas is not None:
        tm = e2d.tilemaps.get(str(tilemap_id))
        if tm is not None:
            tm.draw(e2d.canvas, camera=e2d.camera)

@commands_hub.register(".tilemap.check_collision", "Check rect collision against solid tiles: .tilemap.check_collision/id/x/y/w/h/result_var")
def cmd_tilemap_check_collision(ctx, tilemap_id, x, y, w, h, result_var="hit"):
    e2d = ctx.get("engine2d")
    is_hit = False
    if e2d is not None:
        tm = e2d.tilemaps.get(str(tilemap_id))
        if tm is not None:
            hits = tm.check_rect_collision(float(x), float(y), float(w), float(h))
            is_hit = len(hits) > 0
    ctx.setdefault("variables", {})[str(result_var).lstrip("$")] = 1 if is_hit else 0
    return is_hit


# --- 5. Advanced Particle System ---
@commands_hub.register(".particle.emit", "Emit particle preset: .particle.emit/preset/x/y/count", legacy_name="PARTICLE:EMIT")
@commands_hub.register(".particle2d.emit", "Alias emit preset")
@commands_hub.register(".particles2d.emit", "Alias emit preset")
def cmd_particle_emit(ctx, preset, x, y, count=25):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.particles.emit_preset(str(preset), float(x), float(y), count=int(count))

@commands_hub.register(".particle.custom", "Emit custom particles: .particle.custom/x/y/count/speed_min/speed_max/color/end_color")
def cmd_particle_custom(ctx, x, y, count=15, speed_min=30, speed_max=90, color="white", end_color=None):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.particles.emit(float(x), float(y), count=int(count), speed_min=float(speed_min),
                           speed_max=float(speed_max), color=color, end_color=end_color)

@commands_hub.register(".particle.update", "Update particles: .particle.update", legacy_name="PARTICLE:UPDATE")
def cmd_particle_update(ctx, dt=0.016):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.particles.update(float(dt))

@commands_hub.register(".particle.draw", "Draw particles: .particle.draw", legacy_name="PARTICLE:DRAW")
def cmd_particle_draw(ctx):
    e2d = ctx.get("engine2d")
    if e2d is not None and e2d.canvas is not None:
        e2d.particles.draw(e2d.canvas, camera=e2d.camera)

@commands_hub.register(".particle.clear", "Clear all particles: .particle.clear", legacy_name="PARTICLE:CLEAR")
def cmd_particle_clear(ctx):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.particles.clear()


# --- 6. 2D Vector Primitives (Draw2D) ---
@commands_hub.register(".draw2d.rect", "Draw rectangle: .draw2d.rect/x/y/w/h/color/fill/radius", legacy_name="DRAW2D:RECT")
@commands_hub.register(".draw.rect", "Alias draw rectangle")
def cmd_draw2d_rect(ctx, x, y, w, h, color="white", fill=True, radius=0):
    e2d = ctx.get("engine2d")
    if e2d is not None and e2d.canvas is not None:
        from surascript.engine.engine_2d import Draw2D
        is_fill = str(fill).lower() in ("true", "1", "yes")
        Draw2D.rect(e2d.canvas, float(x), float(y), float(w), float(h), color=color, fill=is_fill, border_radius=int(radius))

@commands_hub.register(".draw2d.circle", "Draw circle: .draw2d.circle/x/y/r/color/fill", legacy_name="DRAW2D:CIRCLE")
@commands_hub.register(".draw.circle", "Alias draw circle")
def cmd_draw2d_circle(ctx, x, y, r, color="white", fill=True):
    e2d = ctx.get("engine2d")
    if e2d is not None and e2d.canvas is not None:
        from surascript.engine.engine_2d import Draw2D
        is_fill = str(fill).lower() in ("true", "1", "yes")
        Draw2D.circle(e2d.canvas, float(x), float(y), float(r), color=color, fill=is_fill)

@commands_hub.register(".draw2d.line", "Draw line: .draw2d.line/x1/y1/x2/y2/color/width", legacy_name="DRAW2D:LINE")
@commands_hub.register(".draw.line", "Alias draw line")
def cmd_draw2d_line(ctx, x1, y1, x2, y2, color="white", width=1):
    e2d = ctx.get("engine2d")
    if e2d is not None and e2d.canvas is not None:
        from surascript.engine.engine_2d import Draw2D
        Draw2D.line(e2d.canvas, float(x1), float(y1), float(x2), float(y2), color=color, width=int(width))

@commands_hub.register(".draw2d.text", "Draw text: .draw2d.text/x/y/text/size/color/shadow", legacy_name="DRAW2D:TEXT")
@commands_hub.register(".draw.text", "Alias draw text")
def cmd_draw2d_text(ctx, x, y, text, size=18, color="white", shadow=None):
    e2d = ctx.get("engine2d")
    if e2d is not None and e2d.canvas is not None:
        from surascript.engine.engine_2d import Draw2D
        Draw2D.text(e2d.canvas, float(x), float(y), str(text), font_size=int(size), color=color, outline_color=shadow)


# --- 7. Dynamic Lighting ---
@commands_hub.register(".light2d.ambient", "Set ambient light: .light2d.ambient/color/alpha", legacy_name="LIGHT2D:AMBIENT")
def cmd_light2d_ambient(ctx, color="#0e111a", alpha=0.85):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.lighting.ambient_color = color
        e2d.lighting.ambient_alpha = float(alpha)

@commands_hub.register(".light2d.point", "Add point light: .light2d.point/x/y/radius/color/intensity/flicker", legacy_name="LIGHT2D:POINT")
def cmd_light2d_point(ctx, x, y, radius=140, color="#ffd27f", intensity=1.0, flicker=False):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        is_flicker = str(flicker).lower() in ("true", "1", "yes")
        e2d.lighting.add_point_light(float(x), float(y), radius=float(radius), color=color, intensity=float(intensity), flicker=is_flicker)

@commands_hub.register(".light2d.clear", "Clear all lights: .light2d.clear", legacy_name="LIGHT2D:CLEAR")
def cmd_light2d_clear(ctx):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.lighting.clear()


# =============================================================================
# 8. SuraScript 2D Engine 2.0 — Pro Subsystem Commands
# =============================================================================

# --- Post-Processing ---
@commands_hub.register(".engine2d.postprocess.bloom", "Configure bloom: .engine2d.postprocess.bloom/enable/threshold/intensity")
def cmd_e2d_postprocess_bloom(ctx, enable=True, threshold=0.7, intensity=0.8):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "post_process"):
        e2d.post_process.enable_bloom = str(enable).lower() in ("true", "1", "yes")
        e2d.post_process.bloom.threshold = float(threshold)
        e2d.post_process.bloom.intensity = float(intensity)

@commands_hub.register(".engine2d.postprocess.motionblur", "Configure motion blur: .engine2d.postprocess.motionblur/enable/decay")
def cmd_e2d_postprocess_motionblur(ctx, enable=True, decay=0.4):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "post_process"):
        e2d.post_process.enable_motion_blur = str(enable).lower() in ("true", "1", "yes")
        e2d.post_process.motion_blur.decay = float(decay)

@commands_hub.register(".engine2d.postprocess.lut", "Set color grading LUT preset: .engine2d.postprocess.lut/name")
def cmd_e2d_postprocess_lut(ctx, lut_name="cyberpunk"):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "post_process"):
        e2d.post_process.enable_color_grading = True
        e2d.post_process.color_grading.set_lut(str(lut_name))

@commands_hub.register(".engine2d.postprocess.vignette", "Configure cinematic vignette: .engine2d.postprocess.vignette/enable/intensity/color")
def cmd_e2d_postprocess_vignette(ctx, enable=True, intensity=0.45, color="#000000"):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "post_process"):
        from surascript.engine.engine2d_pro.render_core import parse_color
        e2d.post_process.enable_vignette = str(enable).lower() in ("true", "1", "yes")
        e2d.post_process.vignette.intensity = float(intensity)
        e2d.post_process.vignette.color = parse_color(color)

@commands_hub.register(".engine2d.postprocess.chromatic", "Configure chromatic aberration: .engine2d.postprocess.chromatic/enable/offset_px")
def cmd_e2d_postprocess_chromatic(ctx, enable=True, offset_px=3):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "post_process"):
        e2d.post_process.enable_chromatic_aberration = str(enable).lower() in ("true", "1", "yes")
        e2d.post_process.chromatic_aberration.offset_px = int(offset_px)

@commands_hub.register(".engine2d.postprocess.crt", "Configure retro CRT scanlines: .engine2d.postprocess.crt/enable/opacity")
def cmd_e2d_postprocess_crt(ctx, enable=True, opacity=45):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "post_process"):
        e2d.post_process.enable_crt = str(enable).lower() in ("true", "1", "yes")
        e2d.post_process.crt.opacity = int(opacity)

@commands_hub.register(".engine2d.postprocess.flash", "Trigger screen impact flash: .engine2d.postprocess.flash/color/duration/alpha")
def cmd_e2d_postprocess_flash(ctx, color="#ffffff", duration=0.15, alpha=180):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "post_process"):
        e2d.post_process.flash.trigger(color, float(duration), int(alpha))

# --- Lighting Pro & Trails ---
@commands_hub.register(".engine2d.light.ambient", "Set Pro 2D ambient lighting: .engine2d.light.ambient/r/g/b/a")
def cmd_e2d_light_ambient(ctx, r=25, g=25, b=35, a=255):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "lighting_pro"):
        e2d.lighting_pro.ambient_color = (int(r), int(g), int(b), int(a))

@commands_hub.register(".engine2d.light.add", "Add Pro 2D dynamic light: .engine2d.light.add/x/y/radius/color/intensity/cast_shadows")
def cmd_e2d_light_add(ctx, x=0, y=0, radius=200, color="#ffd27f", intensity=1.0, cast_shadows=False):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "lighting_pro"):
        from surascript.engine.engine2d_pro import Light2DPro
        shadows = str(cast_shadows).lower() in ("true", "1", "yes")
        light = Light2DPro(Light2DPro.LIGHT_POINT, float(x), float(y), radius=float(radius),
                           color=color, intensity=float(intensity), cast_shadows=shadows)
        e2d.lighting_pro.add_light(light)
        return light

@commands_hub.register(".engine2d.light.occluder", "Add shadow-casting occluder rect: .engine2d.light.occluder/x/y/w/h")
def cmd_e2d_light_occluder(ctx, x, y, w, h):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "lighting_pro"):
        import pygame as _pg
        e2d.lighting_pro.add_shadow_occluder(_pg.Rect(int(float(x)), int(float(y)), int(float(w)), int(float(h))))

@commands_hub.register(".engine2d.trail.add", "Register motion trail ribbon: .engine2d.trail.add/id/color/width/lifetime")
def cmd_e2d_trail_add(ctx, trail_id, color="#00e5ff", width=10.0, lifetime=0.35):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "trails"):
        e2d.trails.register_trail(str(trail_id), color=color, width=float(width), lifetime=float(lifetime))

@commands_hub.register(".engine2d.trail.emit", "Emit trail point: .engine2d.trail.emit/id/x/y")
def cmd_e2d_trail_emit(ctx, trail_id, x, y):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "trails"):
        e2d.trails.emit_point(str(trail_id), float(x), float(y))

# --- Advanced Physics ---
@commands_hub.register(".engine2d.physics.body.add", "Add pro rigid body: .engine2d.physics.body.add/name/type/x/y/w/h/mass/restitution/ccd")
def cmd_e2d_physics_body_add(ctx, name, body_type="dynamic", x=0, y=0, w=32, h=32, mass=1.0, restitution=0.0, ccd=False):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "physics_core"):
        from surascript.engine.engine2d_pro import RigidBody2D, BoxCollider2D
        b = RigidBody2D(str(name), str(body_type).lower(), float(x), float(y), float(mass))
        b.restitution = float(restitution)
        b.ccd = str(ccd).lower() in ("true", "1", "yes")
        b.add_collider(BoxCollider2D(float(w), float(h)))
        e2d.physics_core.add_body(b)
        return b

@commands_hub.register(".engine2d.physics.circle.add", "Add pro circle rigid body: .engine2d.physics.circle.add/name/type/x/y/radius/mass/restitution")
def cmd_e2d_physics_circle_add(ctx, name, body_type="dynamic", x=0, y=0, radius=16, mass=1.0, restitution=0.6):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "physics_core"):
        from surascript.engine.engine2d_pro import RigidBody2D, CircleCollider2D
        b = RigidBody2D(str(name), str(body_type).lower(), float(x), float(y), float(mass))
        b.restitution = float(restitution)
        b.add_collider(CircleCollider2D(float(radius)))
        e2d.physics_core.add_body(b)
        return b

@commands_hub.register(".engine2d.physics.gravity", "Set physics gravity vector: .engine2d.physics.gravity/gx/gy")
def cmd_e2d_physics_gravity(ctx, gx=0.0, gy=980.0):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "physics_core"):
        e2d.physics_core.gravity_x = float(gx)
        e2d.physics_core.gravity_y = float(gy)

@commands_hub.register(".engine2d.physics.impulse", "Apply impulse to body: .engine2d.physics.impulse/name/ix/iy")
def cmd_e2d_physics_impulse(ctx, name, ix=0.0, iy=0.0):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "physics_core"):
        b = e2d.physics_core.bodies.get(str(name))
        if b is not None:
            b.apply_impulse(float(ix), float(iy))

@commands_hub.register(".engine2d.physics.spring_joint", "Connect two bodies with spring joint: .engine2d.physics.spring_joint/a/b/stiffness/damping")
def cmd_e2d_physics_spring_joint(ctx, body_a, body_b, stiffness=120.0, damping=6.0):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "physics_core"):
        from surascript.engine.engine2d_pro import SpringJoint2D
        ba = e2d.physics_core.bodies.get(str(body_a))
        bb = e2d.physics_core.bodies.get(str(body_b))
        if ba and bb:
            e2d.physics_core.add_joint(SpringJoint2D(ba, bb, stiffness=float(stiffness), damping=float(damping)))
            return True
    return False

@commands_hub.register(".engine2d.physics.pin_joint", "Pin body to anchor point: .engine2d.physics.pin_joint/body/ax/ay/max_dist")
def cmd_e2d_physics_pin_joint(ctx, body_name, ax, ay, max_dist=0.0):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "physics_core"):
        from surascript.engine.engine2d_pro import PinJoint2D
        b = e2d.physics_core.bodies.get(str(body_name))
        if b:
            e2d.physics_core.add_joint(PinJoint2D(b, float(ax), float(ay), max_distance=float(max_dist)))
            return True
    return False

@commands_hub.register(".engine2d.physics.raycast", "Cast 2D ray: .engine2d.physics.raycast/ox/oy/dx/dy/max_dist/result_var/ignore_body")
def cmd_e2d_physics_raycast(ctx, ox, oy, dx, dy, max_dist=1000.0, result_var="ray_hit", ignore_body=""):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "physics_core"):
        ig = e2d.physics_core.bodies.get(str(ignore_body)) if ignore_body else None
        hit = e2d.physics_core.raycast(float(ox), float(oy), float(dx), float(dy), max_dist=float(max_dist), ignore_body=ig)
        info = {
            "hit": hit.hit,
            "body": hit.body.name if hit.body else "",
            "distance": round(hit.distance, 3),
            "x": round(hit.point_x, 3),
            "y": round(hit.point_y, 3),
        }
        ctx.setdefault("variables", {})[str(result_var).lstrip("$")] = hit.body.name if hit.hit and hit.body else ""
        return info
    return {"hit": False}

@commands_hub.register(".engine2d.physics.debug", "Toggle physics collider wireframes: .engine2d.physics.debug/true")
def cmd_e2d_physics_debug(ctx, enabled=True):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "physics_core"):
        e2d.physics_core.debug_draw = str(enabled).lower() in ("true", "1", "yes")

# --- Scene2D Graph & Tweens ---
@commands_hub.register(".engine2d.scene.entity.add", "Add unified Entity2D to Scene2D: .engine2d.scene.entity.add/id/x/y/sprite_id/body_name/parent_id")
def cmd_e2d_scene_entity_add(ctx, entity_id, x=0.0, y=0.0, sprite_id="", body_name="", parent_id=""):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "scene"):
        from surascript.engine.engine2d_pro import Entity2D
        ent = Entity2D(str(entity_id), float(x), float(y))
        if sprite_id and str(sprite_id) in e2d.sprites:
            ent.sprite = e2d.sprites[str(sprite_id)]
        if body_name and str(body_name) in e2d.physics_core.bodies:
            ent.body = e2d.physics_core.bodies[str(body_name)]
        e2d.scene.add_entity(ent, parent_id=str(parent_id) if parent_id else None)
        return ent

@commands_hub.register(".engine2d.scene.entity.bind_behavior", "Bind Behavior Tree to Scene2D Entity: .engine2d.scene.entity.bind_behavior/entity_id/tree_name")
def cmd_e2d_scene_entity_bind_behavior(ctx, entity_id, tree_name="DefaultAI"):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "scene"):
        ent = e2d.scene.get_entity(str(entity_id))
        if ent is not None:
            cmd_behavior_tree_bind(ctx, str(entity_id), str(tree_name))
            bs = _get_behavior_system(ctx)
            ent.behavior_tree = bs["trees"].get(str(entity_id))
            ent.blackboard = bs["blackboards"].get(str(entity_id))
            return True
    return False

@commands_hub.register(".engine2d.tween.to", "Animate entity or camera attribute smoothly: .engine2d.tween.to/target_id/attr/end_val/duration/easing")
def cmd_e2d_tween_to(ctx, target_id, attr, end_val, duration=0.5, easing="out_quad"):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "tweens"):
        tid = str(target_id)
        target_obj = e2d.camera if tid == "camera" else e2d.scene.get_entity(tid)
        if target_obj is not None and hasattr(target_obj, str(attr)):
            e2d.tweens.to(target_obj, str(attr), float(end_val), duration=float(duration), easing=str(easing))
            return True
    return False

@commands_hub.register(".engine2d.update", "Step Engine2D subsystems (time, tweens, physics, scene): .engine2d.update")
def cmd_e2d_update(ctx):
    e2d = ctx.get("engine2d")
    if e2d is not None:
        return e2d.update()
    return 0.0

# --- World Procedural Generation ---
@commands_hub.register(".engine2d.world.generate.cave", "Generate cellular automata cave: .engine2d.world.generate.cave/w/h/fill_prob/steps")
def cmd_e2d_world_generate_cave(ctx, width=64, height=48, fill_prob=0.45, steps=4):
    from surascript.engine.engine2d_pro import CellularAutomataCave
    grid = CellularAutomataCave.generate(int(width), int(height), float(fill_prob), int(steps))
    ctx["generated_cave"] = grid
    return grid

@commands_hub.register(".engine2d.world.generate.dungeon", "Generate BSP dungeon layout: .engine2d.world.generate.dungeon/w/h/min_room")
def cmd_e2d_world_generate_dungeon(ctx, width=64, height=48, min_room=6):
    from surascript.engine.engine2d_pro import BSPDungeonGenerator
    grid = BSPDungeonGenerator.generate(int(width), int(height), int(min_room))
    ctx["generated_dungeon"] = grid
    return grid

# --- Developer Inspector & Benchmarks ---
@commands_hub.register(".engine2d.inspector.toggle", "Toggle Developer Runtime Inspector: .engine2d.inspector.toggle")
def cmd_e2d_inspector_toggle(ctx):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "inspector"):
        e2d.inspector.toggle()

@commands_hub.register(".engine2d.inspector.show", "Show or hide Runtime Inspector: .engine2d.inspector.show/true")
def cmd_e2d_inspector_show(ctx, visible=True):
    e2d = ctx.get("engine2d")
    if e2d is not None and hasattr(e2d, "inspector"):
        e2d.inspector.visible = str(visible).lower() in ("true", "1", "yes")

@commands_hub.register(".engine2d.benchmark.run", "Run 10-Suite 2D Benchmark: .engine2d.benchmark.run")
def cmd_e2d_benchmark_run(ctx):
    from surascript.engine.engine2d_pro import BenchmarkCenter2D
    b = BenchmarkCenter2D()
    res = b.run_all()
    ctx["benchmark_results"] = [r.to_dict() for r in res]
    return ctx["benchmark_results"]

@commands_hub.register(".engine2d.diagnostic.audit", "Run 2D Project Diagnostic Audit: .engine2d.diagnostic.audit")
def cmd_e2d_diagnostic_audit(ctx, project_dir=None):
    from surascript.engine.engine2d_pro import DiagnosticCenter2D
    diag = DiagnosticCenter2D(project_dir or ctx.get("script_dir") or os.getcwd())
    rep = diag.audit_project()
    ctx["diagnostic_report"] = rep
    return rep


# ============================================================================
# SURA PROFESSIONAL 3D NPC & BEHAVIOR CREATOR COMMAND SUITE
# Lead Architect: Supra | © 2026 Sura Project
# ============================================================================

def _get_npc_manager(ctx):
    if "npc_manager_3d" not in ctx:
        from surascript.engine.npc3d import NPCManager3D
        ctx["npc_manager_3d"] = NPCManager3D()
    return ctx["npc_manager_3d"]

@commands_hub.register(".npc.create", "Create 3D NPC from template: .npc.create/id/name/template")
def cmd_npc_create(ctx, npc_id="npc_01", name="NPC", template="Civilian"):
    from surascript.engine.npc3d import NPCTemplateLibrary, TEMPLATES
    mgr = _get_npc_manager(ctx)
    factory = TEMPLATES.get(str(template), NPCTemplateLibrary.create_civilian)
    npc = factory(str(npc_id), str(name))
    mgr.add_npc(npc)
    ctx[f"npc_{npc_id}"] = npc
    return npc.to_dict()

@commands_hub.register(".npc.personality.set", "Set NPC personality trait: .npc.personality.set/id/trait/val")
def cmd_npc_personality_set(ctx, npc_id, trait, value):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc and hasattr(npc.personality, str(trait)):
        setattr(npc.personality, str(trait), max(0.0, min(1.0, float(value))))
        return getattr(npc.personality, str(trait))
    return None

@commands_hub.register(".npc.perception.set", "Configure perception: .npc.perception.set/id/range/fov/hearing")
def cmd_npc_perception_set(ctx, npc_id, v_range=25.0, v_fov=90.0, hearing=15.0):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc:
        npc.perception.vision_range = float(v_range)
        npc.perception.vision_fov_degrees = float(v_fov)
        npc.perception.hearing_radius = float(hearing)
        return True
    return False

@commands_hub.register(".npc.behavior.assign", "Assign behavior tree or archetype: .npc.behavior.assign/id/template")
def cmd_npc_behavior_assign(ctx, npc_id, template="Guard"):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc:
        from surascript.engine.npc3d.npc_templates import build_guard_behavior, build_civilian_behavior
        if str(template).lower() in ("guard", "soldier", "bandit"):
            npc.behavior_tree = build_guard_behavior()
        else:
            npc.behavior_tree = build_civilian_behavior()
        return True
    return False

@commands_hub.register(".npc.move.to", "Command NPC to move to 3D coordinate: .npc.move.to/id/x/y/z")
def cmd_npc_move_to(ctx, npc_id, x, y, z):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc:
        target_pos = (float(x), float(y), float(z))
        npc.navigation.set_destination(target_pos)
        npc.blackboard.set_value("target_pos", target_pos)
        return True
    return False

@commands_hub.register(".npc.patrol.add_waypoint", "Add patrol waypoint: .npc.patrol.add_waypoint/id/x/y/z")
def cmd_npc_patrol_add_waypoint(ctx, npc_id, x, y, z):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc:
        npc.navigation.add_waypoint((float(x), float(y), float(z)))
        return len(npc.navigation.patrol_waypoints)
    return False

@commands_hub.register(".npc.blackboard.set", "Set blackboard entry: .npc.blackboard.set/id/key/value/ttl")
def cmd_npc_blackboard_set(ctx, npc_id, key, value, ttl=0.0):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc:
        npc.blackboard.set_value(str(key), value, ttl=float(ttl))
        return True
    return False

@commands_hub.register(".npc.blackboard.get", "Get blackboard entry: .npc.blackboard.get/id/key")
def cmd_npc_blackboard_get(ctx, npc_id, key):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc:
        return npc.blackboard.get_value(str(key))
    return None

@commands_hub.register(".npc.group.create", "Create tactical squad: .npc.group.create/group_id/formation")
def cmd_npc_group_create(ctx, group_id, formation="wedge", spacing=3.0):
    mgr = _get_npc_manager(ctx)
    grp = mgr.create_group(str(group_id), str(formation), float(spacing))
    return grp.group_id

@commands_hub.register(".npc.group.add_member", "Add NPC to squad: .npc.group.add_member/group_id/npc_id")
def cmd_npc_group_add_member(ctx, group_id, npc_id, is_leader=False):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    grp = mgr.groups.get(str(group_id))
    if npc and grp:
        grp.add_member(npc, is_leader=bool(is_leader))
        return True
    return False

@commands_hub.register(".npc.group.broadcast_threat", "Broadcast threat to squad: .npc.group.broadcast_threat/group_id/x/y/z")
def cmd_npc_group_broadcast_threat(ctx, group_id, x, y, z):
    mgr = _get_npc_manager(ctx)
    grp = mgr.groups.get(str(group_id))
    if grp:
        class DummyThreat:
            def __init__(self, pos):
                self.position = pos
        t = DummyThreat((float(x), float(y), float(z)))
        grp.broadcast_threat(t, t.position)
        return True
    return False

@commands_hub.register(".npc.studio.open", "Open Sura Professional NPC & Behavior Studio: .npc.studio.open")
def cmd_npc_studio_open(ctx):
    import threading
    from surascript.editor.npc_studio import launch_npc_studio
    t = threading.Thread(target=launch_npc_studio, daemon=True)
    t.start()
    return "NPC Studio launched"

@commands_hub.register(".npc.appearance.randomize", "Procedurally randomize NPC VRoid appearance: .npc.appearance.randomize/id/gender")
def cmd_npc_appearance_randomize(ctx, npc_id, gender="female"):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc and hasattr(npc, "appearance"):
        npc.appearance.randomize(gender_preference=str(gender))
        return npc.appearance.to_dict()
    return None

@commands_hub.register(".npc.appearance.set_hair", "Set NPC hairstyle & color: .npc.appearance.set_hair/id/preset/color")
def cmd_npc_appearance_set_hair(ctx, npc_id, preset="anime_spiky", color="#e6c280"):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc and hasattr(npc, "appearance"):
        npc.appearance.hair.preset_id = str(preset)
        npc.appearance.hair.color_base = str(color)
        return True
    return False

@commands_hub.register(".npc.appearance.set_outfit", "Set NPC outfit: .npc.appearance.set_outfit/id/outfit/color")
def cmd_npc_appearance_set_outfit(ctx, npc_id, outfit="school_uniform", color="#1e293b"):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc and hasattr(npc, "appearance"):
        npc.appearance.outfit.outfit_id = str(outfit)
        npc.appearance.outfit.color_primary = str(color)
        return True
    return False

@commands_hub.register(".npc.appearance.export_vroid", "Export NPC appearance to VRoid JSON: .npc.appearance.export_vroid/id/path")
def cmd_npc_appearance_export_vroid(ctx, npc_id, file_path="character.vroid.json"):
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(str(npc_id))
    if npc and hasattr(npc, "appearance"):
        npc.appearance.save_to_file(str(file_path))
        return os.path.abspath(str(file_path))
    return None


# ============================================================================
# SURA ADVANCED BEHAVIOR CREATOR - RUNTIME BINDING & EXECUTION SUITE (2D & 3D)
# Lead Architect & Creator: Supra | © 2026 Sura Project
# ============================================================================

def _get_behavior_system(ctx):
    if "behavior_system" not in ctx:
        ctx["behavior_system"] = {
            "trees": {},
            "blackboards": {},
            "status": {}
        }
    return ctx["behavior_system"]

@commands_hub.register(".behavior.tree.bind", "Bind behavior tree to 2D/3D character: .behavior.tree.bind/char_id/tree_name_or_file")
def cmd_behavior_tree_bind(ctx, character_id, tree_name="DefaultAI"):
    from surascript.engine.npc3d.behavior_tree import BehaviorTree
    from surascript.engine.npc3d.npc_blackboard import NPCBlackboard
    from surascript.engine.npc3d.npc_templates import build_guard_behavior, build_civilian_behavior

    cid = str(character_id).strip()
    tname = str(tree_name).strip()
    bs = _get_behavior_system(ctx)
    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(cid)

    # 1. Search for a persisted behavior JSON file
    found_file = None
    search_dirs = [
        ctx.get("project_dir", ""),
        ctx.get("script_dir", ""),
        os.path.abspath("."),
        os.path.join(os.path.abspath("."), "projects", "araba"),
        os.path.join(os.path.abspath("."), "projects", "yeni_macera")
    ]
    if os.path.isabs(tname) and os.path.isfile(tname):
        found_file = tname
    else:
        for sdir in search_dirs:
            if not sdir:
                continue
            f1 = os.path.join(sdir, "behaviors", f"{cid}.behavior.json")
            f2 = os.path.join(sdir, f"{cid}.behavior.json")
            f3 = os.path.join(sdir, "behaviors", f"{tname}.behavior.json")
            f4 = os.path.join(sdir, f"{tname}.json")
            for f_cand in (f1, f2, f3, f4):
                if os.path.isfile(f_cand):
                    found_file = f_cand
                    break
            if found_file:
                break

    tree = None
    if found_file:
        try:
            with open(found_file, "r", encoding="utf-8") as f:
                tree_data = json.load(f)
            tree = BehaviorTree.from_dict(tree_data)
        except Exception:
            tree = None

    if tree is None:
        if tname.lower() in ("guard", "soldier", "bandit"):
            tree = build_guard_behavior()
        elif "civilian" in tname.lower():
            tree = build_civilian_behavior()
        else:
            from surascript.engine.npc3d.behavior_tree import Sequence, WaitAction
            tree = BehaviorTree(Sequence(tname), name=tname)
            tree.root.add_child(WaitAction(0.1))

    # 2. Register tree and blackboard
    bs["trees"][cid] = tree
    if npc:
        npc.behavior_tree = tree
        bs["blackboards"][cid] = npc.blackboard
    else:
        if cid not in bs["blackboards"]:
            bb = NPCBlackboard()
            if hasattr(tree, "initial_blackboard"):
                for k, v in tree.initial_blackboard.items():
                    bb.set_value(k, v)
            bb.set_value("character_id", cid)
            bs["blackboards"][cid] = bb

    bs["status"][cid] = "BOUND"
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"DAVRANIŞ AĞACI BAĞLANDI: {cid} -> {tree.name}")
    return tree.name

@commands_hub.register(".behavior.tree.tick", "Tick behavior tree for character: .behavior.tree.tick/char_id/[dt]")
@commands_hub.register(".behavior.tree.run", "Alias: Run behavior tree tick")
def cmd_behavior_tree_tick(ctx, character_id, dt=0.016):
    cid = str(character_id).strip()
    bs = _get_behavior_system(ctx)
    tree = bs["trees"].get(cid)
    if not tree:
        return "NO_TREE"

    bb = bs["blackboards"].get(cid)
    if not bb:
        from surascript.engine.npc3d.npc_blackboard import NPCBlackboard
        bb = NPCBlackboard()
        bs["blackboards"][cid] = bb

    try:
        dt_val = float(dt)
    except Exception:
        dt_val = 0.016

    if hasattr(bb, "clear_expired"):
        bb.clear_expired()
    elif hasattr(bb, "tick"):
        bb.tick(dt_val)

    mgr = _get_npc_manager(ctx)
    npc = mgr.get_npc(cid)
    if npc:
        st = tree.tick(npc, bb, dt_val)
    else:
        st = tree.tick(None, bb, dt_val)

    status_str = st.name if hasattr(st, "name") else str(st)
    bs["status"][cid] = status_str
    return status_str

@commands_hub.register(".behavior.tree.tick_all", "Tick all bound behavior trees: .behavior.tree.tick_all/[dt]")
def cmd_behavior_tree_tick_all(ctx, dt=0.016):
    bs = _get_behavior_system(ctx)
    results = {}
    for cid in list(bs["trees"].keys()):
        results[cid] = cmd_behavior_tree_tick(ctx, cid, dt)
    return results

@commands_hub.register(".behavior.tree.set_blackboard", "Set blackboard entry for character: .behavior.tree.set_blackboard/char_id/key/value/[ttl]")
def cmd_behavior_tree_set_blackboard(ctx, character_id, key, value, ttl=0.0):
    cid = str(character_id).strip()
    bs = _get_behavior_system(ctx)
    bb = bs["blackboards"].get(cid)
    if not bb:
        from surascript.engine.npc3d.npc_blackboard import NPCBlackboard
        bb = NPCBlackboard()
        bs["blackboards"][cid] = bb

    try:
        ttl_val = float(ttl)
    except Exception:
        ttl_val = 0.0

    bb.set_value(str(key), value, ttl=ttl_val)
    return True

@commands_hub.register(".behavior.tree.get_blackboard", "Get blackboard entry for character: .behavior.tree.get_blackboard/char_id/key")
def cmd_behavior_tree_get_blackboard(ctx, character_id, key):
    cid = str(character_id).strip()
    bs = _get_behavior_system(ctx)
    bb = bs["blackboards"].get(cid)
    if bb:
        return bb.get_value(str(key))
    return None

@commands_hub.register(".behavior.tree.status", "Get behavior status for character: .behavior.tree.status/char_id")
def cmd_behavior_tree_status(ctx, character_id):
    cid = str(character_id).strip()
    bs = _get_behavior_system(ctx)
    tree = bs["trees"].get(cid)
    bb = bs["blackboards"].get(cid)
    return {
        "character_id": cid,
        "tree_name": tree.name if tree else None,
        "last_status": bs["status"].get(cid, "UNINITIALIZED"),
        "blackboard": bb.to_dict() if bb else {}
    }


# ==============================================================================
# 36. WORLD BUILDING & MAP MAKER (.world.*)
# ==============================================================================

@commands_hub.register(".world.studio.open", "Open SuraScript World Building Studio (2D/3D): .world.studio.open/[2d|3d]")
def cmd_world_studio_open(ctx, initial_mode="2d"):
    import threading
    from surascript.editor.world_builder_studio import launch_world_builder
    p_dir = ctx.get("project_dir") or ctx.get("script_dir")
    t = threading.Thread(target=launch_world_builder, args=(p_dir, str(initial_mode)), daemon=True)
    t.start()
    return "World Building Studio launched"


@commands_hub.register(".world.load.2d", "Load a .sworld.json 2D world file into Engine2D & world_grid: .world.load.2d/path/[level_idx]")
def cmd_world_load_2d(ctx, file_path, level_idx=0):
    from surascript.engine.world_builder_core import World2DProject
    proj = World2DProject.load_json(str(file_path).strip("\"'"))
    idx = max(0, min(int(level_idx), len(proj.levels) - 1))
    proj.active_level_idx = idx
    lvl = proj.active_level

    ascii_lines = lvl.to_ascii_lines(include_entities=False)
    ascii_str = "\n".join(ascii_lines)

    if "assets" in ctx and ctx["assets"] is not None:
        ctx["assets"].register_map(lvl.level_id, ascii_str)
        tile_grid, solid_tiles, _ = ctx["assets"].parse_map(lvl.level_id)
        ctx["world_grid"] = tile_grid
        ctx["solid_tiles"] = solid_tiles

    e2d = ctx.get("engine2d")
    if e2d is not None:
        tm = proj.build_runtime_tilemap()
        e2d.register_tilemap(lvl.level_id, tm)

    for ent in lvl.entities:
        if ent.kind == "PlayerStart":
            ctx["player_x"] = ent.col
            ctx["player_y"] = ent.row
        elif ent.kind == "EnemySpawn" and "enemy_engine" in ctx:
            eid = str(ent.props.get("id", ent.entity_id))
            ename = str(ent.props.get("name", "Muhafız"))
            hp = int(ent.props.get("hp", 50))
            atk = int(ent.props.get("atk", 10))
            ctx["enemy_engine"].spawn(eid, ename, ent.col, ent.row, "g", "bright_red", hp, atk)
        elif ent.kind == "NPCSpawn":
            cmd_npc_create(ctx, str(ent.props.get("id", ent.entity_id)), str(ent.props.get("name", "Köylü")), str(ent.props.get("template", "Civilian")))

    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"2D Dünya yüklendi: {proj.name} -> {lvl.name} ({lvl.cols}x{lvl.rows})")
    return lvl.level_id


@commands_hub.register(".world.load.3d", "Load a .sworld3d.json 3D world & terrain into SuraGL: .world.load.3d/path")
def cmd_world_load_3d(ctx, file_path):
    from surascript.engine.world_builder_core import World3DProject
    proj = World3DProject.load_json(str(file_path).strip("\"'"))
    sgl = ctx.get("suragl")
    if sgl is not None:
        if hasattr(sgl, "set_scene_mode"):
            sgl.set_scene_mode("infinite_world")
        if hasattr(sgl, "set_chunk_biome"):
            sgl.set_chunk_biome(proj.biome)
        if hasattr(sgl, "set_skybox"):
            sgl.set_skybox(proj.skybox)
        if hasattr(sgl, "set_chunk_water_level"):
            sgl.set_chunk_water_level(proj.water_level)
        if hasattr(sgl, "set_chunk_render_distance"):
            sgl.set_chunk_render_distance(proj.render_distance)
        sgl.fog_color = list(proj.fog_color)
        sgl.fog_density = float(proj.fog_density)
    ctx["world3d_project"] = proj
    for obj in proj.objects:
        if obj.kind == "player_spawn":
            ctx["player_x"] = obj.x
            ctx["player_y"] = obj.y + 1.8
            ctx["player_z"] = obj.z
        elif obj.kind == "npc_spawn":
            cmd_npc_create(ctx, obj.obj_id, str(obj.props.get("name", obj.obj_id)), str(obj.props.get("template", "Civilian")))
        elif obj.kind == "enemy_spawn" and "enemy_engine" in ctx:
            ctx["enemy_engine"].spawn(obj.obj_id, str(obj.props.get("name", obj.obj_id)), int(obj.x), int(obj.z), "g", "bright_red", 60, 12)
    if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
        ctx["gameplay"].log(f"3D Dünya yüklendi: {proj.name} (Biyom: {proj.biome}, Objeler: {len(proj.objects)})")
    return proj.name


@commands_hub.register(".world.procgen.island", "Generate procedural island biome map: .world.procgen.island/name/cols/rows/seed")
def cmd_world_procgen_island(ctx, map_name="island_world", cols=36, rows=22, seed=42):
    from surascript.engine.world_builder_core import World2DProject, Level2D
    proj = World2DProject(str(map_name))
    proj.levels = [Level2D(str(map_name), str(map_name), cols=int(cols), rows=int(rows))]
    proj.generate_procedural("island", seed=int(seed))
    ascii_str = "\n".join(proj.active_level.to_ascii_lines(include_entities=False))
    if "assets" in ctx and ctx["assets"] is not None:
        ctx["assets"].register_map(str(map_name), ascii_str)
        tile_grid, solid_tiles, _ = ctx["assets"].parse_map(str(map_name))
        ctx["world_grid"] = tile_grid
        ctx["solid_tiles"] = solid_tiles
    e2d = ctx.get("engine2d")
    if e2d is not None:
        e2d.register_tilemap(str(map_name), proj.build_runtime_tilemap())
    return str(map_name)


# ==============================================================================
# 37. GERÇEK DÜNYA GIS HARİTA İÇE AKTARMA (.world.import.*)
# ==============================================================================

@commands_hub.register(
    ".world.import.city",
    'Import real city map from OpenStreetMap (free, no API key): .world.import.city/"Karacabey, Bursa"/0.5/2d',
)
def cmd_world_import_city(ctx, city_name, radius_km=0.5, mode="2d"):
    from surascript.engine.gis_importer import import_city
    from surascript.engine.world_builder_core import World2DProject, World3DProject

    clean_city = str(city_name).strip().strip("\"'")
    clean_mode = str(mode).strip().strip("\"'").lower()
    proj = import_city(clean_city, radius_km=float(radius_km), mode=clean_mode)

    if isinstance(proj, World2DProject):
        ctx["world2d_project"] = proj
        lvl = proj.active_level
        ascii_str = "\n".join(lvl.to_ascii_lines(include_entities=False))
        if "assets" in ctx and ctx["assets"] is not None:
            ctx["assets"].register_map(lvl.level_id, ascii_str)
            tile_grid, solid_tiles, _ = ctx["assets"].parse_map(lvl.level_id)
            ctx["world_grid"] = tile_grid
            ctx["solid_tiles"] = solid_tiles
        e2d = ctx.get("engine2d")
        if e2d is not None:
            e2d.register_tilemap(lvl.level_id, proj.build_runtime_tilemap())
        for ent in lvl.entities:
            if ent.kind == "PlayerStart":
                ctx["player_x"] = ent.col
                ctx["player_y"] = ent.row
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"Gerçek Şehir 2D Haritası Yüklendi: {clean_city} ({lvl.cols}x{lvl.rows})")
    elif isinstance(proj, World3DProject):
        ctx["world3d_project"] = proj
        sgl = ctx.get("suragl")
        if sgl is not None:
            if hasattr(sgl, "set_scene_mode"):
                sgl.set_scene_mode("infinite_world")
            if hasattr(sgl, "set_chunk_biome"):
                sgl.set_chunk_biome(proj.biome)
            if hasattr(sgl, "set_skybox"):
                sgl.set_skybox(proj.skybox)
            if hasattr(sgl, "set_chunk_water_level"):
                sgl.set_chunk_water_level(proj.water_level)
        for obj in proj.objects:
            if obj.kind == "player_spawn":
                ctx["player_x"] = obj.x
                ctx["player_y"] = obj.y + 1.8
                ctx["player_z"] = obj.z
        if "gameplay" in ctx and hasattr(ctx["gameplay"], "log"):
            ctx["gameplay"].log(f"Gerçek Şehir 3D Dünyası Yüklendi: {clean_city} ({len(proj.objects)} obje)")

    return clean_city


# ==============================================================================
# 38. SUPER GAME MASTER INFRASTRUCTURE COMMANDS (.super.*)
# ==============================================================================

@commands_hub.register(
    ".super.world.set_origin",
    "Anchor real-world metric GeoOrigin: .super.world.set_origin/40.2159/28.3590/38.0",
)
def cmd_super_world_set_origin(ctx, lat, lon, alt_m=0.0):
    from surascript.frameworks.sura_world import GeoOrigin
    origin = GeoOrigin(origin_lat=float(lat), origin_lon=float(lon), origin_alt_m=float(alt_m))
    ctx["super_geo_origin"] = origin
    return origin.utm_zone


@commands_hub.register(
    ".super.vehicle.spawn",
    "Spawn physics-enabled vehicle: .super.vehicle.spawn/car1/0/0/0",
)
def cmd_super_vehicle_spawn(ctx, vehicle_id="player_car", x=0.0, y=0.0, z=0.0):
    from surascript.frameworks.sura_vehicle import VehiclePhysicsBody
    car = VehiclePhysicsBody(str(vehicle_id), pos=(float(x), float(y), float(z)))
    ctx.setdefault("super_vehicles", {})[str(vehicle_id)] = car
    return car.vehicle_id


@commands_hub.register(
    ".super.env.set_weather",
    "Set dynamic weather & sync SuraGL: .super.env.set_weather/rain/14.5",
)
def cmd_super_env_set_weather(ctx, weather="clear", hour=12.0):
    from surascript.frameworks.sura_environment import DayNightCycle, DynamicWeatherSystem
    env_state = ctx.setdefault("super_env", {
        "cycle": DayNightCycle(float(hour)),
        "weather": DynamicWeatherSystem(str(weather)),
    })
    env_state["cycle"].time_of_day = float(hour) % 24.0
    env_state["weather"].set_weather(str(weather), immediate=True)
    if "suragl" in ctx:
        env_state["weather"].sync_to_suragl(ctx["suragl"], env_state["cycle"])
    return env_state["weather"].target_weather


@commands_hub.register(
    ".super.perf.report",
    "Capture performance summary into variable: .super.perf.report/perf_var",
)
def cmd_super_perf_report(ctx, target_var="super_perf"):
    from surascript.frameworks.sura_performance import FPSProfiler
    profiler = ctx.setdefault("super_profiler", FPSProfiler())
    summary = profiler.summary()
    ctx.setdefault("variables", {})[str(target_var).lstrip("$")] = summary
    return summary


# ==============================================================================
# 36. CUSTOM 3D WORLD TERRAIN & SART (Sura Artificial Runtime Tree) KOMUTLARI
# ==============================================================================
@commands_hub.register(
    ".suragl.world.set_terrain",
    "Load sculpted/city custom terrain heightmap into SuraGL GPU shader: .suragl.world.set_terrain/cols/rows/w/d/water/b64",
)
def cmd_suragl_world_set_terrain(ctx, cols, rows, world_w=120.0, world_d=120.0, water_level=-100.0, b64_payload=""):
    import base64
    import json as _json
    import zlib
    from surascript.engine.sura_logger import sura_logger

    c = int(cols)
    r = int(rows)
    raw = zlib.decompress(base64.urlsafe_b64decode(str(b64_payload).encode("ascii"))).decode("utf-8")
    data = _json.loads(raw)
    heights = [float(v) for v in data.get("h", [])]
    splats = [int(v) for v in data.get("s", [])]
    suragl = ctx.get("suragl")
    if suragl and hasattr(suragl, "set_custom_terrain"):
        suragl.set_custom_terrain(c, r, heights, splats, float(world_w), float(world_d), float(water_level))
    sura_logger.info("WORLD", f"3D özel arazi yüklendi ({c}x{r}, {world_w}x{world_d}m)")
    return True


@commands_hub.register(".sart.load", "Load editable or compiled SART behavior tree: .sart.load/path/alias")
def cmd_sart_load(ctx, sart_path, alias=""):
    from surascript.engine.sart import SartDocument, SartCompiler
    from surascript.engine.npc3d.behavior_tree import BehaviorTree
    from surascript.engine.sura_logger import sura_logger

    doc = SartDocument.load(str(sart_path).strip('"').strip("'"))
    compiled = SartCompiler.compile_document(doc)
    tree = BehaviorTree.from_dict(compiled["behavior_tree"])
    key = str(alias).strip() or doc.name
    ctx.setdefault("sart_trees", {})[key] = {"compiled": compiled, "tree": tree}
    sura_logger.info("SART", f"SART yüklendi: {key} ({compiled['node_count']} düğüm)")
    return key


@commands_hub.register(".sart.compile", "Compile .sart file to executable runtime JSON: .sart.compile/src.sart/dst.sartc.json")
def cmd_sart_compile(ctx, src_path, dst_path=""):
    from surascript.engine.sart import SartCompiler
    src = str(src_path).strip('"').strip("'")
    dst = str(dst_path).strip('"').strip("'") or (os.path.splitext(src)[0] + ".sartc.json")
    return SartCompiler.compile_file(src, dst)


@commands_hub.register(".sart.bind", "Bind loaded or file SART behavior to NPC/entity: .sart.bind/entity_id/tree_or_path")
def cmd_sart_bind(ctx, entity_id, tree_or_path):
    from surascript.engine.npc3d.behavior_tree import BehaviorTree
    sart_map = ctx.setdefault("sart_trees", {})
    key = str(tree_or_path).strip('"').strip("'")
    if key not in sart_map and os.path.isfile(key):
        key = cmd_sart_load(ctx, key)
    entry = sart_map.get(key)
    if entry:
        ctx.setdefault("behavior_bindings", {})[str(entity_id)] = entry["tree"]
        return True
    # Fallback minimal empty tree reference
    ctx.setdefault("behavior_bindings", {})[str(entity_id)] = BehaviorTree(name=key)
    return False


@commands_hub.register(".sart.emit_event", "Trigger a SART condition/event hook: .sart.emit_event/event_name")
def cmd_sart_emit_event(ctx, event_name):
    ctx.setdefault("sart_events", []).append(str(event_name))
    return str(event_name)








