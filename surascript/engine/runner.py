"""
Lexer, Parser, and Interpreter for SuraScript (.ss).
Executes SuraScript programs with variables, flow control (IF/GOTO/CALL),
and coordinates the 60 FPS real-time interactive game loop.
"""

import os
import re
import sys
import time
from typing import Dict, Any, List, Optional, Tuple

from surascript.engine.commands import commands_hub
from surascript.engine.renderer import ANSIRenderer, Color
from surascript.engine.engine_2d import Engine2D
from surascript.engine.input_engine import InputEngine
from surascript.engine.audio_engine import AudioEngine
from surascript.engine.asset_engine import AssetEngine
from surascript.engine.enemy_engine import EnemyEngine
from surascript.engine.gameplay_engine import GameplayEngine
from surascript.engine.mini_war_engine import MiniWarEngine
from surascript.engine.mobile_controls import MobileControlsManager

from surascript.engine.security import ShadowMemory, SecuritySandbox, safe_eval_math


class SuraCategoryOrderError(Exception):
    """Raised when SuraScript commands violate category hierarchy / pipeline ordering."""
    pass


# SuraScript 2027.01 Resmi 10 Kademeli Kategori Hiyerarşisi
CATEGORY_HIERARCHY_TIERS: Dict[str, int] = {
    # Kademe 1: DATA (Veri, Bellek Güvenliği, Şifreleme) - EN ÜSTTE
    "data": 1,
    "gameplaydata": 1,
    "imagedata": 1,
    "inputdata": 1,
    "musicdata": 1,
    "networkdata": 1,
    "physicsdata": 1,
    "suragldata": 1,
    "worlddata": 1,
    "enemydata": 1,
    "assetdata": 1,
    "encrypt": 1,
    "decrypt": 1,
    "json": 1,
    "security": 1,

    # Kademe 2: GAMEPLAY (Karakter, Can, Para, Envanter, Görevler) - DATA'NIN ALTINDA
    "gameplay": 2,
    "quest": 2,
    "needs": 2,
    "alchemy": 2,

    # Kademe 3: ASSETS (Sprite & Harita Kayıtları)
    "assets": 3,
    "sprite": 3,
    "sprite2d": 3,

    # Kademe 4: DÜNYA, MOTOR, 3D & CHUNK (SuraGL, Voksel, Çevre, Model)
    "suragl": 4,
    "engine": 4,
    "engine2d": 4,
    "surascriptengine": 4,
    "camera2d": 4,
    "tilemap": 4,
    "tilemap2d": 4,
    "3d": 4,
    "surascript": 4,
    "model": 4,
    "chunk": 4,
    "weather": 4,
    "procgen": 4,
    "room": 4,

    # Kademe 5: SES VE MÜZİK
    "audio": 5,
    "music": 5,

    # Kademe 6: GİRDİ VE MOBİL KONTROLLER
    "input": 6,
    "mobile": 6,

    # Kademe 7: FİZİK, MEKANİKLER VE SİLAHLAR
    "physics": 7,
    "weapon": 7,
    "fps": 7,
    "move": 7,
    "particle": 7,
    "particle2d": 7,
    "particles2d": 7,

    # Kademe 8: DÜŞMANLAR, YAPAY ZEKA VE BİRİMLER
    "enemy": 8,
    "ai": 8,
    "boss": 8,
    "unit": 8,
    "sart": 8,

    # Kademe 9: KULLANICI ARAYÜZÜ (UI), GÖRSELLER & EKRAN ÇİZİMİ
    "image": 9,
    "draw": 9,
    "draw2d": 9,
    "light2d": 9,
    "ui": 9,
    "dialogue": 9,
    "app": 9,

    # Kademe 10: ÇALIŞMA ZAMANI, ZAMAN, AĞ VE SİSTEM
    "time": 10,
    "timescale": 10,
    "sleep": 10,
    "network": 10,
    "breakwall": 10,
    "hardware": 10,
    "bugengine": 10,
    "web": 10,
    "os": 10,
    "action": 10,
    "diplomacy": 10,
    "news": 10,
    "puzzle": 10,
}

TIER_NAMES: Dict[int, str] = {
    1: "DATA (Veri, Bellek Güvenliği & Şifreleme)",
    2: "GAMEPLAY (Karakter, Can & Görevler)",
    3: "ASSETS (Sprite & Harita Kayıtları)",
    4: "WORLD & 3D (SuraGL, Voksel Arazi & Motor)",
    5: "AUDIO (Ses Efektleri & Müzik)",
    6: "INPUT (Girdi & Mobil Kontroller)",
    7: "PHYSICS & WEAPONS (Fizik, Silahlar & Balistik)",
    8: "AI & ENEMIES (Yapay Zeka & Düşmanlar)",
    9: "UI (Kullanıcı Arayüzü & Ekran Çizimi)",
    10: "RUNTIME & SYSTEM (Zaman, Ağ & Sistem)",
}

# Çıktı değişkeni alan komutların hedef değişken argüman indeksleri
OUTPUT_VAR_COMMANDS: Dict[str, int] = {
    ".ai.status": 0,
    ".ai.npc.say": 2,
    ".ai.npc.ask": 2,
    ".ai.enemy.decide": 2,
    ".ai.ask": 1,
    ".ai.chat": 1,
    ".math.calc": 0,
    ".data.json.read": 2,
    ".data.enc.decrypt": 1,
    ".system.clipboard.get": 0,
    ".var.set": 0,
    ".var.add": 0,
    ".flag.set": 0,
    ".system.input": 1,
    ".io.input": 1,
    ".input.prompt": 1,
}


def extract_category(raw_line: str) -> Optional[str]:
    """Extracts canonical category identifier from a SuraScript line."""
    line = raw_line.strip()
    if not line or line.startswith("//") or line.startswith("#"):
        return None
    # Skip labels and flow control keywords
    if line.startswith(":") or line.upper().startswith("LABEL ") or line.lower().startswith(".label/") or line.lower().startswith(".label "):
        return None
    if line.upper().startswith("GOTO ") or line.lower().startswith(".goto/") or line.lower().startswith(".goto "):
        return None
    if line.upper().startswith("CALL ") or line.lower().startswith(".call/") or line.lower().startswith(".call "):
        return None
    if line.upper() == "RETURN" or line.lower() == ".return":
        return None
    if line.upper().startswith("IF ") or line.lower().startswith(".if.") or line.lower().startswith(".if/"):
        return None

    # Dynamic variables, expressions and flags can appear at any runtime logic step
    if re.match(r"^(?:VAR\s+)?\$[a-zA-Z0-9_]+\s*=", line, re.IGNORECASE):
        return None
    if line.startswith(".var.") or line.startswith(".flag.") or line.startswith(".array."):
        return None
    # Frame swap / render buffer flushes naturally occur at the end of draw cycles
    if line.lower().startswith(".engine2d.render") or line.lower().startswith(".surascriptengine.render") or line.upper().startswith("ENGINE2D:RENDER"):
        return None

    if line.startswith("."):
        parts = line.split("/")[0].split(" ")[0].split(".")
        if len(parts) > 1:
            cat = parts[1].lower()
            if cat == "surascript" and len(parts) > 2:
                sub = parts[2].lower()
                if sub in CATEGORY_HIERARCHY_TIERS:
                    return sub
            return cat
    elif ":" in line and not line.startswith(":"):
        cat = line.split(":")[0].strip().lower()
        return "assets" if cat == "asset" else cat

    return None


def validate_category_order(script_code: str, warn_only: bool = False) -> None:
    """
    SuraScript komutlarının kategori hiyerarşisine uyup uymadığını doğrular:
      Kademe 1 : DATA (En üstte zorunlu)
      Kademe 2 : GAMEPLAY (Data'nın hemen altında)
      Kademe 3 : ASSETS
      Kademe 4 : WORLD & 3D (SuraGL, Chunks, Engine)
      Kademe 5 : AUDIO & MUSIC
      Kademe 6 : INPUT & MOBILE
      Kademe 7 : PHYSICS & WEAPONS
      Kademe 8 : AI & ENEMIES
      Kademe 9 : UI & DIALOGUE
      Kademe 10: RUNTIME & SYSTEM

    warn_only=False (varsayılan): İhlal bulunursa SuraCategoryOrderError fırlatır.
    warn_only=True             : İhlal bulunursa yalnızca stderr'e uyarı yazar, çalışmaya devam eder.
    """
    lines = script_code.splitlines()
    curr_tier = 0
    curr_cat = None

    for idx, raw_line in enumerate(lines):
        line_num = idx + 1
        line_str = raw_line.strip()

        # Etiket satırları kategori takibini sıfırlar (alt-rutin başlangıçları)
        if (line_str.startswith(":")
                or line_str.upper().startswith("LABEL ")
                or line_str.lower().startswith(".label/")
                or line_str.lower().startswith(".label ")):
            curr_tier = 0
            curr_cat = None
            continue

        cat = extract_category(line_str)
        if not cat or cat not in CATEGORY_HIERARCHY_TIERS:
            continue

        tier = CATEGORY_HIERARCHY_TIERS[cat]
        if tier < curr_tier:
            msg = (
                f"[SuraScript Kategori Sıralama Hatası] Satır {line_num}: '{line_str}'\n"
                f"Hata Detayı: '{cat}' kategorisindeki komut (Kademe {tier}: {TIER_NAMES.get(tier, 'Bilinmeyen')}), "
                f"daha önce yazılmış olan '{curr_cat}' kategorisindeki komuttan "
                f"(Kademe {curr_tier}: {TIER_NAMES.get(curr_tier, 'Bilinmeyen')}) sonra gelemez!\n"
                f"Kural: SuraScript mimarisinde komutlar kategori hiyerarşisine uygun sıralanmalıdır. "
                f"En üstte '.data' komutları (Kademe 1), altında '.gameplay' komutları (Kademe 2) ve sırasıyla "
                f"dünya, ses, girdi, fizik, yapay zeka, kullanıcı arayüzü (UI) ve sistem komutları yer almalıdır.\n"
                f"İpucu: Sıralamayı düzeltmek için --strict olmadan çalıştırın (sadece uyarı verir)."
            )
            if warn_only:
                print(f"[SuraScript Uyarı] Satır {line_num}: '{line_str}' (Kademe {tier} '{cat}', Kademe {curr_tier} '{curr_cat}' sonrasında)", file=sys.stderr)
                # İhlalden sonra mevcut tier'ı güncelle (sıradaki ihlaller için doğru bağlam)
                curr_tier = tier
                curr_cat = cat
                continue
            raise SuraCategoryOrderError(msg)

        curr_tier = tier
        curr_cat = cat


class SuraScriptRunner:
    """
    SuraScript Execution Engine.
    Interprets script lines and manages the real-time double-buffered game loop.
    """

    def __init__(self, screen_width: int = 80, screen_height: int = 24, enforce_category_order: bool = False):
        # Initialize engines
        self.enforce_category_order = enforce_category_order
        self.renderer = ANSIRenderer(screen_width, screen_height)
        self.engine2d = Engine2D(1280, 720, lazy=True)
        self.input = InputEngine()
        self.audio = AudioEngine()
        self.assets = AssetEngine()
        self.enemy_engine = EnemyEngine()
        self.gameplay = GameplayEngine()
        self.shadow_memory = ShadowMemory()
        self.sandbox = SecuritySandbox()
        self.mini_war = MiniWarEngine()
        self.mobile_controls = MobileControlsManager()

        # Shared game state context
        self.context: Dict[str, Any] = {
            "renderer": self.renderer,
            "engine2d": self.engine2d,
            "camera2d": self.engine2d.camera,
            "particles2d": self.engine2d.particles,
            "lighting2d": self.engine2d.lighting,
            "input": self.input,
            "audio": self.audio,
            "assets": self.assets,
            "enemy_engine": self.enemy_engine,
            "gameplay": self.gameplay,
            "shadow_memory": self.shadow_memory,
            "security_sandbox": self.sandbox,
            "mini_war": self.mini_war,
            "mobile_controls": self.mobile_controls,
            "runner": self,
            "world_grid": {},
            "solid_tiles": set(),
            "player_x": 5,
            "player_y": 5,
            "player_char": "@",
            "player_color": "bright_yellow",
            "variables": {},
            "key_bindings": {},
            "running": True,
            "auto_heal": True
        }
        self.mini_war.context = self.context

        self.auto_heal: bool = True

        # Setup enemy attack reaction
        self.enemy_engine.on_attack_callback = self._on_enemy_attack

        self.labels: Dict[str, int] = {}
        self.call_stack: List[int] = []
        self.pc: int = 0

    def _on_enemy_attack(self, enemy, dmg):
        """Callback when an enemy attacks the player."""
        actual = self.gameplay.take_damage(dmg)
        self.audio.play_sfx("HIT")
        self.gameplay.log(f"{enemy.name} hits you for {actual} damage!")

    def parse_args(self, args_str: str) -> List[str]:
        """Parse comma-separated argument string, respecting quotes."""
        if not args_str.strip():
            return []
        pattern = r'''((?:[^,"']|"[^"]*"|'[^']*')+)'''
        tokens = re.findall(pattern, args_str)
        cleaned = []
        for t in tokens:
            arg = t.strip()
            if (arg.startswith('"') and arg.endswith('"')) or (arg.startswith("'") and arg.endswith("'")):
                arg = arg[1:-1]
            arg = self.substitute_variables(arg)
            cleaned.append(arg)
        return cleaned

    def substitute_variables(self, text: str) -> str:
        """Substitutes $var, $(var), and ${var} using runner context variables."""
        if not text or "$" not in text:
            return text
        res = str(text)
        variables = self.context.get("variables", {})
        for var_name, var_val in variables.items():
            val_str = str(var_val)
            res = res.replace(f"$({var_name})", val_str)
            res = res.replace(f"${{{var_name}}}", val_str)
            res = res.replace(f"${var_name}", val_str)
        return res

    def jump_to_label(self, label_name: str):
        """Jump execution to a labeled line."""
        clean_lbl = str(label_name).strip().lstrip(":").strip()
        if clean_lbl in self.labels:
            self.pc = self.labels[clean_lbl]

    def _eval_if_condition(self, cond_expr: str) -> bool:
        """Evaluate simple IF conditions safely (e.g., '$hp <= 0', '$key == 1', '$name == \"Ali\"')."""
        expr = cond_expr.strip()
        for op_str in ("<=", ">=", "==", "!=", "<", ">"):
            if op_str in expr:
                lhs_raw, rhs_raw = expr.split(op_str, 1)
                lhs = self._resolve_condition_operand(lhs_raw)
                rhs = self._resolve_condition_operand(rhs_raw)
                try:
                    ln, rn = float(lhs), float(rhs)
                    if op_str == "==": return ln == rn
                    if op_str == "!=": return ln != rn
                    if op_str == "<=": return ln <= rn
                    if op_str == ">=": return ln >= rn
                    if op_str == "<": return ln < rn
                    if op_str == ">": return ln > rn
                except (TypeError, ValueError):
                    ls, rs = str(lhs), str(rhs)
                    if op_str == "==": return ls == rs
                    if op_str == "!=": return ls != rs
                    if op_str == "<=": return ls <= rs
                    if op_str == ">=": return ls >= rs
                    if op_str == "<": return ls < rs
                    if op_str == ">": return ls > rs
        val = self._resolve_condition_operand(expr)
        return str(val).strip().lower() not in ("", "0", "false", "none", "hayir")

    def _resolve_condition_operand(self, raw: str) -> Any:
        s = raw.strip()
        if s.startswith("$"):
            vname = s[1:].strip("{}").strip()
            if vname == "hp":
                return self.gameplay.hp
            if vname in ("gold", "coin"):
                return self.gameplay.gold
            if vname == "xp":
                return self.gameplay.xp
            if vname == "level":
                return self.gameplay.level
            if vname in self.context.get("variables", {}):
                return self.context["variables"][vname]
        s = self.substitute_variables(s).strip().strip('"').strip("'")
        return s

    def execute_line(self, line: str, line_num: int = 0) -> Optional[str]:
        """Execute a single SuraScript line."""
        line = line.strip()
        if not line or line.startswith("//") or line.startswith("#"):
            return None

        # 0. Label declarations are no-op during line execution
        if line.upper().startswith("LABEL ") or line.lower().startswith(".label/") or line.lower().startswith(".label ") or (line.startswith(":") and not line.startswith("::")):
            return None

        # 1. Variable Assignment: VAR $x = 10 or $x = 10 (Parsed BEFORE substituting $x on left-hand side!)
        var_match = re.match(r"^(?:VAR\s+)?\$([a-zA-Z0-9_]+)\s*=\s*(.+)$", line, re.IGNORECASE)
        if var_match:
            name, raw_val = var_match.groups()
            raw_val = raw_val.strip().strip('"').strip("'")
            raw_val = self.substitute_variables(raw_val)

            # Safe AST-based arithmetic evaluation (Zero eval injection vulnerability)
            try:
                eval_val = safe_eval_math(raw_val, self.context["variables"])
                self.context["variables"][name] = eval_val
                return None
            except Exception:
                pass

            if raw_val.isdigit() or (raw_val.startswith("-") and raw_val[1:].isdigit()):
                self.context["variables"][name] = int(raw_val)
            else:
                self.context["variables"][name] = raw_val
            return None

        # 2. Modern Dot-Notation SuraScript Command (.category.action/arg1/arg2 or .category.action arg1)
        if line.startswith("."):
            try:
                cmd_name, raw_args = commands_hub.parse_command_line(line)
                target_idx = OUTPUT_VAR_COMMANDS.get(cmd_name, -1)
                args = []
                for idx, a in enumerate(raw_args):
                    if idx == target_idx and (a.startswith("$") or a.startswith("[") or a.isidentifier()):
                        clean_target = a.strip().lstrip("$").strip("[]")
                        args.append(clean_target)
                    else:
                        args.append(self.substitute_variables(a))

                commands_hub.execute(cmd_name, self.context, *args)
            except Exception as e:
                healed = False
                if getattr(self, "auto_heal", True):
                    from surascript.engine.bug_engine import bug_engine
                    success, res, heal_msg = bug_engine.intercept_and_heal_runtime_call(cmd_name, self.context, *args)
                    if success:
                        healed = True
                        if "gameplay" in self.context and hasattr(self.context["gameplay"], "log"):
                            self.context["gameplay"].log(f"[BugEngine] {heal_msg}")
                if not healed:
                    print(f"[SuraScript Error] Satır {line_num}: {line} -> {e}", file=sys.stderr)
            return None

        # Substitute variables in remaining commands/lines if present ($var, $(var), ${var})
        line = self.substitute_variables(line)

        # 3. Legacy Uppercase/Case-insensitive Command: CATEGORY:COMMAND arg1, arg2...
        cmd_match = re.match(r"^([A-Za-z0-9_]+:[A-Za-z0-9_]+)(?:\s+(.*))?$", line)
        if cmd_match:
            cmd_name = cmd_match.group(1).upper()
            args_str = cmd_match.group(2) or ""
            args = self.parse_args(args_str)

            try:
                commands_hub.execute(cmd_name, self.context, *args)
            except Exception as e:
                print(f"[SuraScript Error] Satır {line_num}: {cmd_name} -> {e}", file=sys.stderr)
            return None

        # 4. Flow control commands
        parts = line.split(None, 1)
        keyword = parts[0].upper()
        remainder = parts[1] if len(parts) > 1 else ""

        if keyword == "SLEEP":
            ms = int(remainder.strip() or 100)
            time.sleep(ms / 1000.0)
        elif keyword == "EXIT":
            self.context["running"] = False

        return None

    def validate_category_order(self, script_code: str) -> None:
        """Validates that commands in script_code adhere to SuraScript category hierarchy."""
        enforce = getattr(self, "enforce_category_order", True)
        # enforce=True → exception fırlat; enforce=False → sadece uyarı ver
        validate_category_order(script_code, warn_only=not enforce)

    def execute_script(self, script_code: str, auto_heal: Optional[bool] = None, enforce_category_order: Optional[bool] = None):
        """Execute a SuraScript script from source string."""
        if enforce_category_order is None:
            enforce_category_order = getattr(self, "enforce_category_order", True)

        # enforce=True → exception (strict mod); enforce=False → sadece uyarı ver (tolerant mod)
        validate_category_order(script_code, warn_only=not enforce_category_order)

        if auto_heal is None:
            auto_heal = getattr(self, "auto_heal", True)
        if auto_heal:
            from surascript.engine.bug_engine import bug_engine
            script_code, fixes = bug_engine.heal_script(script_code)
            if fixes and "gameplay" in self.context and hasattr(self.context["gameplay"], "log"):
                self.context["gameplay"].log(f"[BugEngine] Betik otomatik onarıldı ({len(fixes)} düzeltme).")

        lines = script_code.splitlines()
        self.labels = {}
        self.call_stack = []

        # Pass 1: Index labels (Support: LABEL hedef, .label/hedef, .label hedef, :hedef)
        for idx, line in enumerate(lines):
            line_str = line.strip()
            if line_str.upper().startswith("LABEL "):
                label_name = line_str.split(None, 1)[1].strip().lstrip(":")
                self.labels[label_name] = idx
            elif line_str.lower().startswith(".label/") or line_str.lower().startswith(".label "):
                label_name = line_str.replace(".label/", "").replace(".label ", "").strip().lstrip(":")
                self.labels[label_name] = idx
            elif line_str.startswith(":") and len(line_str) > 1 and not line_str.startswith("::"):
                label_name = line_str[1:].strip()
                self.labels[label_name] = idx

        # Pass 2: Execution
        self.pc = 0
        total_lines = len(lines)
        while self.pc < total_lines and self.context["running"]:
            raw_line = lines[self.pc]
            line_num = self.pc + 1
            line = raw_line.strip()
            upper_line = line.upper()

            # Conditional jump: IF <cond> GOTO <label>
            if upper_line.startswith("IF ") and " GOTO " in upper_line:
                m_if = re.match(r"^IF\s+(.+?)\s+GOTO\s+(.+)$", line, re.IGNORECASE)
                if m_if:
                    cond_part, goto_tgt = m_if.groups()
                    if self._eval_if_condition(cond_part):
                        clean_tgt = goto_tgt.strip().lstrip(":").strip()
                        if clean_tgt in self.labels:
                            self.pc = self.labels[clean_tgt] + 1
                            continue
                        print(f"[SuraScript Error] Undefined label '{clean_tgt}' at line {line_num}", file=sys.stderr)
                    self.pc += 1
                    continue

            if upper_line.startswith("GOTO ") or line.lower().startswith(".goto/") or line.lower().startswith(".goto "):
                target = line.replace("GOTO ", "").replace("goto ", "").replace(".goto/", "").replace(".goto ", "").strip().lstrip(":").strip()
                if target in self.labels:
                    self.pc = self.labels[target] + 1
                    continue
                else:
                    print(f"[SuraScript Error] Undefined label '{target}' at line {line_num}", file=sys.stderr)

            if upper_line.startswith("CALL ") or line.lower().startswith(".call/") or line.lower().startswith(".call "):
                target = line.replace("CALL ", "").replace("call ", "").replace(".call/", "").replace(".call ", "").strip().lstrip(":").strip()
                if target in self.labels:
                    self.call_stack.append(self.pc + 1)
                    self.pc = self.labels[target] + 1
                    continue
                else:
                    print(f"[SuraScript Error] Undefined CALL label '{target}' at line {line_num}", file=sys.stderr)

            if upper_line == "RETURN" or line.lower() == ".return":
                if self.call_stack:
                    self.pc = self.call_stack.pop()
                    continue
                break

            self.execute_line(raw_line, line_num)
            self.pc += 1

    execute = execute_script

    def run_file(self, file_path: str, passcode: str = "", game_name: str = ""):
        """Load and run a .ss or encrypted .ss.vault SuraScript file in-memory.
        If encrypted with ProjectSecurity DRM, decrypts directly in RAM without writing to disk.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"SuraScript file not found: {file_path}")
        abs_path = os.path.abspath(file_path)
        script_dir = os.path.dirname(abs_path)
        self.context["script_dir"] = script_dir
        self.context["current_script_path"] = abs_path

        from surascript.engine.file_registry import (
            find_project_root,
            read_sura_script_text,
            verify_project_ecosystem_integrity,
        )
        proj_root = find_project_root(abs_path)
        if proj_root:
            verify_project_ecosystem_integrity(proj_root, raise_on_error=True, passcode=passcode)

        from surascript.engine.sura_logger import sura_logger
        sura_logger.info("ENGINE", f"Script başlatılıyor: {os.path.basename(abs_path)}", {"path": abs_path})

        # Auto-load precompiled SART runtime bundle if packaged inside assets/sart_runtime/
        sart_bundle = os.path.join(script_dir, "assets", "sart_runtime", "sart_bundle.json")
        if os.path.isfile(sart_bundle):
            try:
                import json as _json
                from surascript.engine.npc3d.behavior_tree import BehaviorTree
                with open(sart_bundle, "r", encoding="utf-8") as bf:
                    bdata = _json.load(bf)
                sart_map = self.context.setdefault("sart_trees", {})
                for tname, tcompiled in bdata.get("trees", {}).items():
                    sart_map[tname] = {
                        "compiled": tcompiled,
                        "tree": BehaviorTree.from_dict(tcompiled.get("behavior_tree", {})),
                    }
                sura_logger.info("SART", f"Derlenmiş SART paketi yüklendi ({len(bdata.get('trees', {}))} ağaç)")
            except Exception as exc:
                sura_logger.warn("SART", f"SART paketi yüklenemedi: {exc}")
        if hasattr(self, "sandbox"):
            self.sandbox.base_dir = script_dir

        code = read_sura_script_text(abs_path, passcode=passcode, game_name=game_name)

        # Auto-detect 3D SuraGL mode
        code_upper = code.upper()
        if any(token in code_upper for token in (
            "SURAGL:INIT", "SURAGL:RUN_LOOP", ".SURAGL.INIT", ".SURAGL.RUN.LOOP", ".SURASCRIPT.3D."
        )):
            self.execute_script(code)
            return

        self.execute_script(code)

    def run_game_loop(self, target_fps: int = 60, gui: Optional[bool] = None):
        """
        Runs the interactive 60 FPS game loop.
        Seamlessly supports:
          1. Modern Hardware-Accelerated 2D Graphical Window (Pygame / SDL)
          2. Double-Buffering ANSI Terminal Window (fallback / headless / --terminal)
        """
        is_headless = os.environ.get("SDL_VIDEODRIVER") == "dummy"
        if gui is None:
            gui = not is_headless and ("--terminal" not in sys.argv) and not getattr(self.engine2d, "headless", False)

        if gui:
            try:
                self.run_game_loop_2d(target_fps=target_fps)
                return
            except Exception as e:
                # If display window cannot open, gracefully fall back to terminal
                pass

        self.run_game_loop_terminal(target_fps=target_fps)

    def run_game_loop_2d(self, target_fps: int = 60):
        """
        Runs high-performance Hardware-Accelerated 2D Graphical Game Loop.
        Features:
          - Dynamic 2D camera with smooth lerp tracking & trauma shake
          - Textured tilemap with lighting cutouts and torches
          - Animated particle effects (blood splatter, level-up magic, explosion debris)
          - Sleek vector HUD with smooth health bars and gold count
        """
        e2d = self.engine2d
        e2d.ensure_window(width=1280, height=720, title="SuraScript 2D Studio — Kadim Zindan RPG")
        tile_size = 36

        # Convert world_grid to graphical Tilemap2D if not already loaded
        from surascript.engine.engine_2d import Tilemap2D, Draw2D, Sprite2D
        tm = e2d.tilemaps.get("dungeon_main")
        if tm is None and self.context.get("world_grid"):
            max_x = max((x for x, y in self.context["world_grid"].keys()), default=40)
            max_y = max((y for x, y in self.context["world_grid"].keys()), default=20)
            grid_lines = []
            for y in range(max_y + 1):
                row = "".join(self.context["world_grid"].get((x, y), ' ') for x in range(max_x + 1))
                grid_lines.append(row)
            ascii_map = "\n".join(grid_lines)
            tm = Tilemap2D.from_ascii(ascii_map, tile_size=tile_size)
            e2d.register_tilemap("dungeon_main", tm)

        # Setup dynamic ambient lighting
        e2d.lighting.ambient_color = "#0a0d16"
        e2d.lighting.ambient_alpha = 0.82

        # Floating damage/reward texts: [(x, y, text, color, life, max_life)]
        floating_texts: List[List[Any]] = []

        frame_time = 1.0 / target_fps
        self.input.start()

        try:
            while self.context["running"] and self.gameplay.is_alive() and e2d.running:
                start_time = time.perf_counter()

                # 1. Event Polling & Input
                if not e2d.poll_events():
                    self.context["running"] = False
                    break

                self.mobile_controls.inject_to_input_engine(self.input)
                self.input.update()
                dx, dy = 0, 0

                # Check both Engine2D keys and InputEngine keys
                if (e2d.is_key_pressed("w") or e2d.is_key_pressed("up") or
                    self.input.is_key_pressed("w") or self.input.is_key_pressed("UP")):
                    dy -= 1
                elif (e2d.is_key_pressed("s") or e2d.is_key_pressed("down") or
                      self.input.is_key_pressed("s") or self.input.is_key_pressed("DOWN")):
                    dy += 1
                elif (e2d.is_key_pressed("a") or e2d.is_key_pressed("left") or
                      self.input.is_key_pressed("a") or self.input.is_key_pressed("LEFT")):
                    dx -= 1
                elif (e2d.is_key_pressed("d") or e2d.is_key_pressed("right") or
                      self.input.is_key_pressed("d") or self.input.is_key_pressed("RIGHT")):
                    dx += 1
                elif (e2d.is_key_pressed("h") or e2d.is_key_pressed("1") or
                      self.input.is_key_pressed("h") or self.input.is_key_pressed("1")):
                    if self.gameplay.use_item("potion_hp"):
                        self.audio.play_sfx("POTION")
                        px = self.context["player_x"] * tile_size + tile_size // 2
                        py = self.context["player_y"] * tile_size + tile_size // 2
                        e2d.particles.emit_preset("magic", px, py, count=25)
                        floating_texts.append([px, py - 10, "+35 HP", "#00ff88", 1.2, 1.2])
                elif (e2d.is_key_pressed("escape") or e2d.is_key_pressed("q") or
                      self.input.is_key_pressed("ESCAPE") or self.input.is_key_pressed("q")):
                    self.context["running"] = False
                    break

                # 2. Player Movement & World Interaction
                if dx != 0 or dy != 0:
                    target_x = self.context["player_x"] + dx
                    target_y = self.context["player_y"] + dy
                    target_pos = (target_x, target_y)

                    enemy_at_tile = None
                    for e in self.enemy_engine.enemies.values():
                        if (e.x, e.y) == target_pos and e.hp > 0:
                            enemy_at_tile = e
                            break

                    ex_pixel = target_x * tile_size + tile_size // 2
                    ey_pixel = target_y * tile_size + tile_size // 2

                    if enemy_at_tile:
                        # Attack Enemy!
                        dmg = self.gameplay.attack
                        dead = enemy_at_tile.take_damage(dmg)
                        self.audio.play_sfx("ATTACK")
                        e2d.camera.shake(intensity=6.0, duration=0.25)
                        e2d.particles.emit_preset("blood", ex_pixel, ey_pixel, count=22)
                        floating_texts.append([ex_pixel, ey_pixel - 10, f"-{dmg}", "#ff3344", 1.0, 1.0])
                        self.gameplay.log(f"Hit {enemy_at_tile.name} for {dmg} damage!")
                        if dead:
                            self.audio.play_sfx("EXPLOSION")
                            e2d.camera.shake(intensity=12.0, duration=0.4)
                            e2d.particles.emit_preset("explosion", ex_pixel, ey_pixel, count=45)
                            floating_texts.append([ex_pixel, ey_pixel - 25, "+25 XP", "#ffd700", 1.5, 1.5])
                            self.gameplay.add_xp(25)
                            self.gameplay.add_gold(15)
                            self.gameplay.log(f"{enemy_at_tile.name} defeated!")
                    elif target_pos not in self.context["solid_tiles"]:
                        self.context["player_x"] = target_x
                        self.context["player_y"] = target_y
                        self.audio.play_sfx("STEP")

                        # Items
                        tile_char = self.context["world_grid"].get(target_pos)
                        if tile_char == '$':
                            self.context["world_grid"][target_pos] = '·'
                            if tm:
                                tm.set_tile("main", target_x, target_y, 2)
                            self.gameplay.add_gold(50)
                            self.audio.play_sfx("COIN")
                            e2d.particles.emit_preset("sparks", ex_pixel, ey_pixel, count=30)
                            floating_texts.append([ex_pixel, ey_pixel - 10, "+50 ALTIN", "#ffd700", 1.2, 1.2])
                        elif tile_char == 'H':
                            self.context["world_grid"][target_pos] = '·'
                            if tm:
                                tm.set_tile("main", target_x, target_y, 2)
                            self.gameplay.add_item("potion_hp", "Health Potion", "potion", 1, heal=35)
                            self.audio.play_sfx("POTION")
                            e2d.particles.emit_preset("magic", ex_pixel, ey_pixel, count=20)
                            floating_texts.append([ex_pixel, ey_pixel - 10, "+1 ŞİFA İKSİRİ", "#ff3366", 1.2, 1.2])

                # 3. Enemy AI
                player_pos = (self.context["player_x"], self.context["player_y"])
                self.enemy_engine.update(player_pos, self.context["solid_tiles"])

                # 4. Update Engine Subsystems
                dt = e2d.update()

                # Camera smoothly tracks player
                player_px = self.context["player_x"] * tile_size + tile_size // 2
                player_py = self.context["player_y"] * tile_size + tile_size // 2
                e2d.camera.follow(player_px, player_py, lerp=0.15)

                # Update floating texts
                for ft in floating_texts:
                    ft[1] -= 24 * dt  # float upwards
                    ft[4] -= dt       # decrement life
                floating_texts = [ft for ft in floating_texts if ft[4] > 0]

                # Update Lighting (player torch light)
                e2d.lighting.clear()
                e2d.lighting.add_point_light(player_px, player_py, radius=240, color="#ffd27f", intensity=1.0, flicker=True)

                # 5. Render Hardware Graphics Frame
                e2d.clear("#0b0e14")

                # A. Draw Tilemap
                if tm is not None:
                    tm.draw(e2d.canvas, camera=e2d.camera)
                else:
                    for (wx, wy), ch in self.context["world_grid"].items():
                        c_col = "#444b6e" if ch == '#' else "#25283d"
                        Draw2D.rect(e2d.canvas, wx * tile_size, wy * tile_size, tile_size, tile_size, color=c_col, camera=e2d.camera)

                # B. Draw Items on floor if any
                for (wx, wy), ch in self.context["world_grid"].items():
                    if ch == '$':
                        Draw2D.circle(e2d.canvas, wx * tile_size + tile_size // 2, wy * tile_size + tile_size // 2, 7, color="#ffd700", camera=e2d.camera)
                    elif ch == 'H':
                        Draw2D.circle(e2d.canvas, wx * tile_size + tile_size // 2, wy * tile_size + tile_size // 2, 6, color="#ff3366", camera=e2d.camera)

                # C. Draw Enemies
                for enemy in self.enemy_engine.enemies.values():
                    if enemy.hp > 0:
                        ex = enemy.x * tile_size + tile_size // 2
                        ey = enemy.y * tile_size + tile_size // 2
                        e_col = "#e63946" if "goblin" in enemy.name.lower() else "#f1faee"
                        Draw2D.circle(e2d.canvas, ex, ey, tile_size // 2 - 2, color=e_col, camera=e2d.camera)
                        if enemy.hp < enemy.max_hp:
                            bar_w = 28
                            pct = max(0.0, enemy.hp / max(1, enemy.max_hp))
                            Draw2D.rect(e2d.canvas, ex - bar_w // 2, ey - tile_size // 2 - 8, bar_w, 4, color="#333333", camera=e2d.camera)
                            Draw2D.rect(e2d.canvas, ex - bar_w // 2, ey - tile_size // 2 - 8, int(bar_w * pct), 4, color="#00ff88", camera=e2d.camera)

                # D. Draw Player
                Draw2D.circle(e2d.canvas, player_px, player_py, tile_size // 2 - 1, color="#ffe600", camera=e2d.camera)
                Draw2D.circle(e2d.canvas, player_px, player_py, 6, color="#ffffff", camera=e2d.camera)

                # E. Draw Floating Damage & Reward Texts
                for ft in floating_texts:
                    Draw2D.text(e2d.canvas, ft[0], ft[1], ft[2], font_size=16, color=ft[3], outline_color=(0, 0, 0), camera=e2d.camera)

                # F. Composite Particles and Dynamic Lighting
                e2d.particles.draw(e2d.canvas, camera=e2d.camera)
                e2d.lighting.render(e2d.canvas, camera=e2d.camera)

                # G. Vector HUD Overlay (Screen Space)
                gp = self.gameplay
                bar_w, bar_h = 240, 22
                hp_pct = max(0.0, min(1.0, gp.hp / max(1, gp.max_hp)))
                Draw2D.rect(e2d.canvas, 20, 20, bar_w, bar_h, color=(20, 24, 35, 230), fill=True, border_radius=6)
                if hp_pct > 0:
                    Draw2D.rect(e2d.canvas, 22, 22, int((bar_w - 4) * hp_pct), bar_h - 4, color="#00e575", fill=True, border_radius=4)
                Draw2D.rect(e2d.canvas, 20, 20, bar_w, bar_h, color="#404c66", fill=False, border_radius=6)
                Draw2D.text(e2d.canvas, 30, 22, f"CAN: {gp.hp}/{gp.max_hp}  [LVL {gp.level}]", font_size=15, color="white", outline_color=(0, 0, 0))

                Draw2D.rect(e2d.canvas, 20, 50, 160, 26, color=(20, 24, 35, 200), fill=True, border_radius=6)
                Draw2D.circle(e2d.canvas, 34, 63, 6, color="#ffd700")
                Draw2D.text(e2d.canvas, 48, 54, f"Altın: {gp.gold}", font_size=15, color="#ffd700")

                if gp.message_log:
                    recent = gp.message_log[-1]
                    Draw2D.rect(e2d.canvas, 20, e2d.virtual_height - 48, e2d.virtual_width - 40, 32, color=(16, 20, 30, 210), fill=True, border_radius=6)
                    Draw2D.text(e2d.canvas, 32, e2d.virtual_height - 42, f"✦ {recent}", font_size=15, color="#00e5ff")

                tip = "WASD / Oklar: Hareket & Saldırı | H: Şifa İksiri | Q: Çıkış"
                Draw2D.text(e2d.canvas, e2d.virtual_width - 460, 22, tip, font_size=13, color="#8892b0")

                # H. Push to physical window & VSync flip
                e2d.render()

                elapsed = time.perf_counter() - start_time
                if elapsed < frame_time:
                    time.sleep(frame_time - elapsed)

            # Game Over screen
            if not self.gameplay.is_alive():
                self.audio.play_sfx("GAME_OVER")
                e2d.clear("#180000")
                Draw2D.rect(e2d.canvas, e2d.virtual_width // 2 - 200, e2d.virtual_height // 2 - 60, 400, 120, color=(40, 0, 10, 240), fill=True, border_radius=8)
                Draw2D.rect(e2d.canvas, e2d.virtual_width // 2 - 200, e2d.virtual_height // 2 - 60, 400, 120, color="#ff2244", fill=False, border_radius=8)
                Draw2D.text(e2d.canvas, e2d.virtual_width // 2 - 110, e2d.virtual_height // 2 - 35, "OYUN BİTTİ", font_size=32, color="#ff3344")
                Draw2D.text(e2d.canvas, e2d.virtual_width // 2 - 130, e2d.virtual_height // 2 + 15, "Yenildiniz... Bir dahaki sefere!", font_size=16, color="white")
                e2d.render()
                time.sleep(2.0)

        finally:
            self.input.stop()
            e2d.close()

    def run_game_loop_terminal(self, target_fps: int = 60):
        """
        Runs the ANSI Double-Buffering terminal game loop.
        """
        self.input.start()
        self.renderer.clear_screen()
        frame_time = 1.0 / target_fps

        try:
            while self.context["running"] and self.gameplay.is_alive():
                start_time = time.perf_counter()

                # 1. Non-blocking Input Processing
                self.mobile_controls.inject_to_input_engine(self.input)
                self.input.update()
                dx, dy = 0, 0

                if self.input.is_key_pressed("w") or self.input.is_key_pressed("UP"):
                    dy -= 1
                elif self.input.is_key_pressed("s") or self.input.is_key_pressed("DOWN"):
                    dy += 1
                elif self.input.is_key_pressed("a") or self.input.is_key_pressed("LEFT"):
                    dx -= 1
                elif self.input.is_key_pressed("d") or self.input.is_key_pressed("RIGHT"):
                    dx += 1
                elif self.input.is_key_pressed("h") or self.input.is_key_pressed("1"):
                    # Use Health Potion
                    if self.gameplay.use_item("potion_hp"):
                        self.audio.play_sfx("POTION")
                elif self.input.is_key_pressed("ESCAPE") or self.input.is_key_pressed("q"):
                    self.context["running"] = False
                    break

                # 2. Player Movement & World Interaction
                if dx != 0 or dy != 0:
                    target_x = self.context["player_x"] + dx
                    target_y = self.context["player_y"] + dy
                    target_pos = (target_x, target_y)

                    # Check for Enemy at target tile (Combat!)
                    enemy_at_tile = None
                    for e in self.enemy_engine.enemies.values():
                        if (e.x, e.y) == target_pos and e.hp > 0:
                            enemy_at_tile = e
                            break

                    if enemy_at_tile:
                        # Attack Enemy
                        dmg = self.gameplay.attack
                        dead = enemy_at_tile.take_damage(dmg)
                        self.audio.play_sfx("ATTACK")
                        self.gameplay.log(f"Hit {enemy_at_tile.name} for {dmg} damage!")
                        if dead:
                            self.audio.play_sfx("EXPLOSION")
                            self.gameplay.add_xp(25)
                            self.gameplay.add_gold(15)
                            self.gameplay.log(f"{enemy_at_tile.name} defeated!")
                    elif target_pos not in self.context["solid_tiles"]:
                        # Move to tile
                        self.context["player_x"] = target_x
                        self.context["player_y"] = target_y
                        self.audio.play_sfx("STEP")

                        # Check Items on tile
                        tile_char = self.context["world_grid"].get(target_pos)
                        if tile_char == '$':
                            self.context["world_grid"][target_pos] = '·'
                            self.gameplay.add_gold(50)
                            self.audio.play_sfx("COIN")
                        elif tile_char == 'H':
                            self.context["world_grid"][target_pos] = '·'
                            self.gameplay.add_item("potion_hp", "Health Potion", "potion", 1, heal=35)
                            self.audio.play_sfx("POTION")

                # 3. Update Enemy AI
                player_pos = (self.context["player_x"], self.context["player_y"])
                self.enemy_engine.update(player_pos, self.context["solid_tiles"])

                # 4. Rendering Cycle (Double Buffering)
                self.renderer.clear_buffer(clear_char=' ')

                # A. Draw World Tiles
                for (wx, wy), ch in self.context["world_grid"].items():
                    prop = self.assets.tile_properties.get(ch, {})
                    color = prop.get("color", "white")
                    self.renderer.set_world_cell(wx, wy, ch, fg=color)

                # B. Draw Enemies
                for enemy in self.enemy_engine.enemies.values():
                    if enemy.hp > 0:
                        self.renderer.set_world_cell(enemy.x, enemy.y, enemy.char, fg=enemy.color)

                # C. Draw Player
                self.renderer.set_world_cell(
                    self.context["player_x"],
                    self.context["player_y"],
                    self.context["player_char"],
                    fg=self.context["player_color"]
                )

                # D. Draw UI & HUD
                commands_hub.execute("UI:DRAW_HUD", self.context)

                # Draw recent message log
                log_y = self.renderer.height - 3
                if self.gameplay.message_log:
                    recent = self.gameplay.message_log[-1]
                    self.renderer.draw_text(2, log_y, f"> {recent[:70]}", fg="bright_cyan")

                # E. Push buffer to terminal
                self.renderer.render()

                # Frame limiter
                elapsed = time.perf_counter() - start_time
                if elapsed < frame_time:
                    time.sleep(frame_time - elapsed)

            # Game Over screen if player died
            if not self.gameplay.is_alive():
                self.audio.play_sfx("GAME_OVER")
                self.renderer.clear_screen()
                self.renderer.draw_box(20, 8, 40, 7, title="GAME OVER", fg="bright_red", double=True)
                self.renderer.draw_text(25, 11, "You were defeated...", fg="bright_white")
                self.renderer.render(force_full=True)
                time.sleep(2.5)

        finally:
            self.input.stop()
            self.renderer.cleanup()
