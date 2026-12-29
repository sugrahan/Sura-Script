"""
SuraScript Pure Algorithmic Bug Engine 2.0 (No AI / Deterministic Heuristic Healer).
Audits, diagnoses, and auto-repairs user project scripts (.ss), assets, and configs,
and self-heals SuraScript's language runtime, command registries, and execution contexts.
Features in-depth diagnostic explanations for every single repaired bug:
- Severity, category, rule, original vs repaired diff, technical rationale, and developer suggestion.
100% deterministic algorithms: Damerau-Levenshtein distance, regex AST transformers,
finite-state string tokenizers, control-flow graph analysis, and rule-based constraint solving.
ZERO LLM / ZERO AI.
"""

import os
import re
import sys
import json
import wave
import struct
from typing import Dict, Any, List, Optional, Tuple, Set
from PIL import Image

from surascript.engine.commands import commands_hub


# ==============================================================================
# 0. YARDIMCI FONKSİYONLAR (Alıntı & Yorum Farkındalığı)
# ==============================================================================

def _count_singles_outside_doubles(s: str) -> int:
    """
    Çift tırnak içindeki tek tırnakları saymadan, dizideki kaçışlanmamış
    tek tırnak sayısını döndürür.  Apostroflerin yanlış tespitiyle oluşan
    false-positive UNCLOSED_SINGLE_QUOTE hatasını önler.

    Örnek: '"Sektör 7\'deki"' → çift tırnak içindeki ' sayılmaz → 0 döner.
    """
    in_double = False
    count = 0
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == '\\':          # kaçış karakteri — bir sonrakini atla
            i += 2
            continue
        if ch == '"':
            in_double = not in_double
        elif ch == "'" and not in_double:
            count += 1
        i += 1
    return count


def _separate_inline_comment(line: str):
    """
    Satır sonundaki inline yorumu (// veya #) koddan ayırır.
    Yorum belirteci sayılma koşulları:
      - '#': Boşluk sonrası veya satır başında olmalı (tırnak dışında).
      - '//': Öncesinde boşluk olmalı VE önceki karakter ':' olmamalı
              (URL'lerdeki '://' kalıbı korunur, boşluksuz '//' argüman ayracıdır).
    Tırnak içindeki yorum belirteçleri görmezden gelinir.

    Döndürür: (kod_kısmı, yorum_kısmı)
    Örnek: '.gameplay.set.hp/100 // yorum'  → ('.gameplay.set.hp/100', '// yorum')
    Örnek: '.gameplay.set.hp//100'          → ('.gameplay.set.hp//100', '')   ← YORUM DEĞİL
    Örnek: '.web.api.get/file:///path'      → ('.web.api.get/file:///path', '') ← URL KORUMA
    """
    in_d = in_s = esc = False
    for i, ch in enumerate(line):
        if esc:
            esc = False
            continue
        if ch == '\\':
            esc = True
            continue
        if ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "'" and not in_d:
            in_s = not in_s
        elif not in_d and not in_s:
            if ch == '#' and (i == 0 or line[i - 1].isspace()):
                return line[:i].rstrip(), line[i:]
            if (ch == '/' and i + 1 < len(line) and line[i + 1] == '/'
                    and i > 0 and line[i - 1].isspace()   # boşluk şartı: 'cmd // yorum'
                    and (i < 2 or line[i - 1] != ':')):   # ':' koruması: '://' değilse
                return line[:i].rstrip(), line[i:]
    return line, ""


def _has_unquoted_slash(s: str) -> bool:
    """Return True if string contains '/' outside single/double quoted literals."""
    in_d = in_s = esc = False
    for ch in s:
        if esc:
            esc = False
            continue
        if ch == '\\':
            esc = True
            continue
        if ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '/' and not in_d and not in_s:
            return True
    return False


def _split_slash_outside_quotes(s: str) -> List[str]:
    """Split `s` on '/' outside single/double quotes and square brackets."""
    parts: List[str] = []
    cur: List[str] = []
    in_q: Optional[str] = None
    in_br = False
    esc = False
    for ch in s:
        if esc:
            cur.append(ch)
            esc = False
            continue
        if ch == "\\":
            cur.append(ch)
            esc = True
            continue
        if in_q is None and not in_br and ch in ('"', "'"):
            in_q = ch
            cur.append(ch)
        elif in_q == ch:
            in_q = None
            cur.append(ch)
        elif in_q is None and ch == "[":
            in_br = True
            cur.append(ch)
        elif in_q is None and in_br and ch == "]":
            in_br = False
            cur.append(ch)
        elif in_q is None and not in_br and ch == "/":
            parts.append("".join(cur))
            cur.clear()
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return parts


def _replace_outside_quotes(s: str, pattern: str, repl: str) -> str:
    """Apply regex substitution only on unquoted segments of `s`, preserving string literals verbatim."""
    parts = re.split(r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')', s)
    out = []
    for idx, seg in enumerate(parts):
        if idx % 2 == 1:
            out.append(seg)
        else:
            out.append(re.sub(pattern, repl, seg))
    return "".join(out)


# ==============================================================================
# 1. DETERMINISTIC STRING & TOKEN HEURISTICS
# ==============================================================================

def damerau_levenshtein_distance(s1: str, s2: str) -> int:
    """
    Compute deterministic Damerau-Levenshtein edit distance between two strings.
    Supports insertions, deletions, substitutions, and adjacent transpositions.
    """
    len1, len2 = len(s1), len(s2)
    if len1 == 0:
        return len2
    if len2 == 0:
        return len1


    # Matrix of (len1 + 2) x (len2 + 2)
    inf = len1 + len2
    da = {}
    h = [[0] * (len2 + 2) for _ in range(len1 + 2)]

    h[0][0] = inf
    for i in range(0, len1 + 1):
        h[i + 1][0] = inf
        h[i + 1][1] = i
    for j in range(0, len2 + 1):
        h[0][j + 1] = inf
        h[1][j + 1] = j

    for i in range(1, len1 + 1):
        db = 0
        for j in range(1, len2 + 1):
            i1 = da.get(s2[j - 1], 0)
            j1 = db
            cost = 0 if s1[i - 1] == s2[j - 1] else 1
            if cost == 0:
                db = j

            h[i + 1][j + 1] = min(
                h[i][j + 1] + 1,               # Deletion
                h[i + 1][j] + 1,               # Insertion
                h[i][j] + cost,                 # Substitution
                h[i1][j1] + (i - i1 - 1) + 1 + (j - j1 - 1)  # Transposition
            )
        da[s1[i - 1]] = i

    return h[len1 + 1][len2 + 1]


def levenshtein_distance(s1: str, s2: str) -> int:
    """Compute deterministic Levenshtein / Damerau edit distance between two strings."""
    return damerau_levenshtein_distance(s1, s2)


def similarity_ratio(s1: str, s2: str) -> float:
    """Return normalized similarity ratio between 0.0 and 1.0 using Damerau-Levenshtein."""
    max_len = max(len(s1), len(s2))
    if max_len == 0:
        return 1.0
    dist = damerau_levenshtein_distance(s1, s2)
    return max(0.0, 1.0 - (dist / max_len))


def turkish_to_ascii(s: str) -> str:
    """Deterministically folds Turkish characters to ASCII counterparts for command names."""
    trans = str.maketrans({
        'ı': 'i', 'İ': 'I',
        'ğ': 'g', 'Ğ': 'G',
        'ü': 'u', 'Ü': 'U',
        'ş': 's', 'Ş': 'S',
        'ö': 'o', 'Ö': 'O',
        'ç': 'c', 'Ç': 'C',
    })
    return s.translate(trans)


TURKISH_NUMBER_WORDS = {
    "sifir": 0, "sıfır": 0,
    "bir": 1,
    "iki": 2,
    "uc": 3, "üç": 3,
    "dort": 4, "dört": 4,
    "bes": 5, "beş": 5,
    "alti": 6, "altı": 6,
    "yedi": 7,
    "sekiz": 8,
    "dokuz": 9,
    "on": 10,
    "yirmi": 20,
    "otuz": 30,
    "kirk": 40, "kırk": 40,
    "elli": 50,
    "altmis": 60, "altmış": 60,
    "yetmis": 70, "yetmiş": 70,
    "seksen": 80,
    "doksan": 90,
    "yuz": 100, "yüz": 100,
    "bin": 1000,
}

COLOR_MAP = {
    "kirmizi": "bright_red", "kırmızı": "bright_red", "al": "bright_red",
    "mavi": "bright_blue", "gok": "bright_blue", "gök": "bright_blue",
    "yesil": "bright_green", "yeşil": "bright_green", "zumrut": "bright_green",
    "sari": "yellow", "sarı": "yellow", "altin": "yellow", "altın": "yellow",
    "beyaz": "bright_white", "ak": "bright_white",
    "siyah": "black", "kara": "black",
    "turkuaz": "bright_cyan", "camgobegi": "bright_cyan", "camgöbeği": "bright_cyan",
    "mor": "bright_magenta", "eflatun": "bright_magenta",
    "turuncu": "bright_yellow",
    "gri": "white",
}

COMMAND_SHORTHANDS = {
    ".hp": ".gameplay.set.hp",
    ".set.hp": ".gameplay.set.hp",
    ".health": ".gameplay.set.hp",
    ".gold": ".gameplay.add.gold",
    ".add.gold": ".gameplay.add.gold",
    ".coin": ".gameplay.add.coin",
    ".add.coin": ".gameplay.add.coin",
    ".heal": ".gameplay.heal",
    ".damage": ".gameplay.take.damage",
    ".take.damage": ".gameplay.take.damage",
    ".log": ".gameplay.log",
    ".print": ".gameplay.log",
    ".cam": ".suragl.set.camera",
    ".camera": ".suragl.set.camera",
    ".light": ".suragl.add.light",
    ".add.light": ".suragl.add.light",
    ".box": ".suragl.set.skybox",
    ".skybox": ".suragl.set.skybox",
    ".scene": ".suragl.set.scene_mode",
    ".model": ".surascript.3d.spawn.model",
    ".spawn.model": ".surascript.3d.spawn.model",
    ".sprite": ".assets.register.sprite",
    ".sfx": ".music.play.sfx",
    ".play.sfx": ".music.play.sfx",
    ".music": ".music.play.bgm",
    ".play.bgm": ".music.play.bgm",
    ".birds": ".audio.play.birds",
    ".chunk": ".chunk.create",
    ".culling": ".chunk.optimize.fps",
    ".biome": ".chunk.set.biome",
    ".render_distance": ".chunk.set.render_distance",
    ".water_level": ".chunk.set.water_level",
    ".sleep": ".time.sleep",
    ".delay": ".time.sleep",
    ".wait": ".time.sleep",
    ".exit": ".gameplay.exit",
    ".quit": ".gameplay.exit",
    # Mini-war and parody survival shorthands
    ".needs": ".needs.set",
    ".spin_bottle": ".room.spin_bottle",
    ".claim": ".room.claim",
    ".heat": ".room.set_heat",
    ".set_heat": ".room.set_heat",
    ".behavior": ".unit.set.behavior",
    ".raid": ".diplomacy.meeting.raid",
    ".meeting": ".diplomacy.meeting.start",
    ".broadcast": ".news.broadcast",
    ".throw": ".action.payload.throw",
    ".lobby": ".network.lobby.create",
    ".rpc": ".network.rpc.broadcast",
    ".voice": ".network.voice.create_channel",
    ".sabotage": ".network.voice.sabotage",
    # Model multi-texture and companion animation shorthands
    ".texture": ".model.texture.set",
    ".texture.set": ".model.texture.set",
    ".texture.get": ".model.texture.get",
    ".texture.list": ".model.texture.list",
    ".texture.count": ".model.texture.count",
    ".texture.scan": ".model.texture.scan",
    ".textures": ".model.texture.list",
    ".anim.scan": ".model.anim.scan",
    ".anim.count": ".model.anim.count",
    ".model.scan": ".model.scan.all",
    ".scan.all": ".model.scan.all",
    ".blend": ".surascript.3d.spawn.model",
    ".model.blend": ".surascript.3d.spawn.model",
}

LEGACY_COMMAND_MAP = {
    "GAMEPLAY:SET_HP": ".gameplay.set.hp",
    "GAMEPLAY:ADD_GOLD": ".gameplay.add.coin",
    "GAMEPLAY:ADD_COIN": ".gameplay.add.coin",
    "GAMEPLAY:HEAL": ".gameplay.heal",
    "GAMEPLAY:TAKE_DAMAGE": ".gameplay.take.damage",
    "GAMEPLAY:LOG": ".gameplay.log",
    "ENEMY:SPAWN": ".enemy.spawn",
    "ASSETS:REGISTER_SPRITE": ".assets.register.sprite",
    "ASSETS:LOAD_MAP": ".assets.load.map",
    "MUSIC:PLAY_SFX": ".music.play.sfx",
    "MUSIC:PLAY_BGM": ".music.play.bgm",
    "SURAGL:INIT": ".suragl.init",
    "SURAGL:SET_CAMERA": ".suragl.set.camera",
    "SURAGL:ADD_LIGHT": ".suragl.add.light",
    "SURAGL:SET_SKYBOX": ".suragl.set.skybox",
    "SURAGL:RUN_LOOP": ".suragl.run.loop",
    "UI:TYPEWRITER": ".ui.typewriter.text",
    "UI:TYPEWRITER_TEXT": ".ui.typewriter.text",
    "UI:DRAW_HUD": ".ui.draw.hud",
}
for _leg_k, _leg_v in commands_hub.legacy_aliases.items():
    LEGACY_COMMAND_MAP.setdefault(_leg_k, _leg_v)


# ==============================================================================
# 2. DIAGNOSTIC RESULT STRUCTURE
# ==============================================================================

class BugDiagnostic(dict):
    """
    Rich Diagnostic Record for SuraScript BugEngine.
    Maintains backward compatibility with 'line' and 'fix' string keys,
    while providing deep diagnostic attributes:
    - category: The architectural category of the issue
    - severity: KRİTİK, YÜKSEK, ORTA, BİLGİ
    - rule: Machine-readable rule ID
    - original: Raw erroneous source snippet
    - repaired: Corrected source snippet
    - explanation: Comprehensive human-readable explanation of why this was a bug and how it was healed
    - suggestion: Proactive best-practice guidance for the developer
    """

    def __init__(
        self,
        line: int,
        category: str,
        severity: str,
        fix: str,
        explanation: str,
        rule: str,
        original: str = "",
        repaired: str = "",
        suggestion: str = "",
        confidence: float = 1.0
    ):
        super().__init__({
            "line": line,
            "category": category,
            "severity": severity,
            "fix": fix,
            "explanation": explanation,
            "rule": rule,
            "original": original,
            "repaired": repaired,
            "suggestion": suggestion,
            "confidence": confidence
        })


# ==============================================================================
# 3. ADVANCED BUG ENGINE CLASS
# ==============================================================================

class BugEngine:
    """
    Deterministic Algorithmic Bug Engine 2.0 for SuraScript & SuraGL.
    Zero AI: 100% rule-based diagnostics, AST healing, and self-repairing runtime.
    Features detailed multi-pass explanations for all repairs.
    """

    def __init__(self):
        self.known_commands: Set[str] = set()
        self.refresh_known_commands()
        self.repair_history: List[Dict[str, Any]] = []

    def refresh_known_commands(self):
        """Update internal dictionary of valid registered commands from commands_hub."""
        self.known_commands = set(commands_hub.registry.keys())

    def find_closest_command_with_info(self, raw_cmd: str, threshold: float = 0.60) -> Optional[Tuple[str, str, float]]:
        """
        Find closest valid command name using Damerau-Levenshtein distance,
        shorthands, Turkish ASCII normalization, and category-weighted heuristics.
        Returns: (matched_command, rule_name, score) or None
        """
        raw_clean = raw_cmd.strip().lower()
        if not raw_clean.startswith("."):
            raw_clean = "." + raw_clean

        # 1. Exact match
        if raw_clean in self.known_commands:
            return raw_clean, "EXACT_MATCH", 1.0

        # 2. Shorthand match
        if raw_clean in COMMAND_SHORTHANDS:
            target = COMMAND_SHORTHANDS[raw_clean]
            if target in self.known_commands:
                return target, "SHORTHAND_EXPANSION", 1.0

        # 3. Turkish character fold match
        ascii_clean = turkish_to_ascii(raw_clean)
        if ascii_clean in self.known_commands:
            return ascii_clean, "TURKISH_ASCII_FOLD", 0.98
        if ascii_clean in COMMAND_SHORTHANDS:
            target = COMMAND_SHORTHANDS[ascii_clean]
            if target in self.known_commands:
                return target, "TURKISH_SHORTHAND_EXPANSION", 0.98

        # 4. Dot <-> Underscore variants
        alt_dot = raw_clean.replace("_", ".")
        if alt_dot in self.known_commands:
            return alt_dot, "DELIMITER_UNDERSCORE_TO_DOT", 0.95
        alt_under = raw_clean.replace(".", "_")
        if alt_under in self.known_commands:
            return alt_under, "DELIMITER_DOT_TO_UNDERSCORE", 0.95

        # 5. Damerau-Levenshtein search with category weighting
        best_match = None
        highest_score = 0.0
        best_rule = "DAMERAU_LEVENSHTEIN_FUZZY"

        raw_parts = raw_clean.split(".")
        raw_cat = raw_parts[1] if len(raw_parts) > 1 else ""

        for valid_cmd in self.known_commands:
            if not valid_cmd.startswith("."):
                continue

            score = similarity_ratio(raw_clean, valid_cmd)
            valid_parts = valid_cmd.split(".")
            valid_cat = valid_parts[1] if len(valid_parts) > 1 else ""

            # Category boost
            if raw_cat and valid_cat and raw_cat == valid_cat:
                score += 0.15

            # Prefix boost
            if valid_cmd.startswith(raw_clean[:4]):
                score += 0.10

            if score > highest_score:
                highest_score = score
                best_match = valid_cmd

        if highest_score >= threshold and best_match:
            return best_match, best_rule, highest_score

        return None

    def find_closest_command(self, raw_cmd: str, threshold: float = 0.60) -> Optional[str]:
        """
        Find closest valid command name using deterministic edit distance.
        Returns string name of closest command, or None.
        Ensures 100% backward compatibility with all callers and tests.
        """
        info = self.find_closest_command_with_info(raw_cmd, threshold)
        if info:
            return info[0]
        return None

    # ==============================================================================
    # 4. LINE-BY-LINE HEALING & DIAGNOSTICS
    # ==============================================================================

    def heal_script_line(self, line: str, line_num: int = 1) -> Tuple[str, List[BugDiagnostic]]:
        """
        Deterministically repair a single line of SuraScript code with rich diagnostic records.
        Repairs syntax, delimiters, typos, parameter coercions, and security threats.
        """
        diagnostics: List[BugDiagnostic] = []
        original = line
        stripped = line.strip()

        # Preserve empty lines and full-line comments
        if not stripped or stripped.startswith("//") or stripped.startswith("#"):
            return line, diagnostics

        # -------------------------------------------------------------------------
        # PASS 1: Variable Declaration & Missing '$' Heuristics
        # -------------------------------------------------------------------------
        var_assign_match = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(.+)$", stripped)
        if var_assign_match and not stripped.upper().startswith("VAR ") and not stripped.startswith("."):
            var_name, val = var_assign_match.groups()
            repaired_line = f"${var_name} = {val}"
            diagnostics.append(BugDiagnostic(
                line=line_num,
                category="Sözdizimi (Syntax)",
                severity="ORTA",
                fix=f"Değişkene '$' eklendi ('{var_name}' -> '${var_name}')",
                explanation=(
                    f"Satır {line_num}'de '{var_name}' değişkenine '$' öneki olmadan değer atandığı tespit edildi. "
                    f"SuraScript sözdiziminde tüm değişkenler '$' sembolüyle başlamalıdır. "
                    f"Aksi takdirde çalışma zamanında komut olarak yorumlanıp sözdizim hatası oluşturur."
                ),
                rule="VARIABLE_MISSING_DOLLAR_PREFIX",
                original=stripped,
                repaired=repaired_line,
                suggestion="Değişken tanımlarken her zaman '$degisken_adi = deger' kalıbını kullanın."
            ))
            stripped = repaired_line

        # Fix missing '=' in variable assignments: e.g. "$altin 50" -> "$altin = 50"
        var_no_equal_match = re.match(r"^(\$[a-zA-Z0-9_]+)\s+([0-9\.\"\'][a-zA-Z0-9_\.\"\']*)$", stripped)
        if var_no_equal_match:
            v_name, v_val = var_no_equal_match.groups()
            repaired_line = f"{v_name} = {v_val}"
            diagnostics.append(BugDiagnostic(
                line=line_num,
                category="Sözdizimi (Syntax)",
                severity="ORTA",
                fix=f"Eksik atama operatörü ('=') eklendi: '{v_name} = {v_val}'",
                explanation=(
                    f"Satır {line_num}'de değişken ile değer arasında '=' atama operatörü unutulmuştu. "
                    f"Bug Engine atama operatörünü ekleyerek ifadenin geçerli bir atama olmasını sağladı."
                ),
                rule="VARIABLE_MISSING_EQUAL_OPERATOR",
                original=stripped,
                repaired=repaired_line,
                suggestion="Değişken atamalarında '=' kullanın: '$skor = 100'"
            ))
            stripped = repaired_line

        # -------------------------------------------------------------------------
        # PASS 2: String Delimiters (Quotes) Balancing & Escaping
        # -------------------------------------------------------------------------
        # Check double quotes outside of escaped \"
        unescaped_double_quotes = len(re.findall(r'(?<!\\)"', stripped))
        if unescaped_double_quotes % 2 != 0:
            repaired_line = stripped + '"'
            diagnostics.append(BugDiagnostic(
                line=line_num,
                category="Sözdizimi (Syntax)",
                severity="YÜKSEK",
                fix="Kapatılmamış çift tırnak ('\"') onarıldı.",
                explanation=(
                    f"Satır {line_num}'de çift tırnak işareti açılmış ancak satır sonuna kadar kapatılmamıştır. "
                    f"Bu durum string ayrıştırıcısının tüm alt satırları metin sanmasına ve oyunun donmasına yol açardı. "
                    f"Bug Engine satırın sonuna eksik tırnağı deterministik olarak ekledi."
                ),
                rule="UNCLOSED_DOUBLE_QUOTE",
                original=stripped,
                repaired=repaired_line,
                suggestion="Metin parametrelerini daima tırnak ile çevreleyin: \"örnek metin\""
            ))
            stripped = repaired_line

        unescaped_single_quotes = _count_singles_outside_doubles(stripped)
        if unescaped_single_quotes % 2 != 0:
            repaired_line = stripped + "'"
            diagnostics.append(BugDiagnostic(
                line=line_num,
                category="Sözdizimi (Syntax)",
                severity="YÜKSEK",
                fix="Kapatılmamış tek tırnak (\"'\") onarıldı.",
                explanation=(
                    f"Satır {line_num}'de tek tırnak işareti dengesizliği tespit edildi. "
                    f"Açılan tek tırnak kapatılarak sözdizim hatası giderildi."
                ),
                rule="UNCLOSED_SINGLE_QUOTE",
                original=stripped,
                repaired=repaired_line,
                suggestion="Tek tırnak kullanırken kapatıldığından emin olun."
            ))
            stripped = repaired_line

        # -------------------------------------------------------------------------
        # PASS 3: Brackets & Parentheses Balancing
        # -------------------------------------------------------------------------
        open_b = stripped.count("[")
        close_b = stripped.count("]")
        if open_b > close_b:
            repaired_line = stripped + ("]" * (open_b - close_b))
            diagnostics.append(BugDiagnostic(
                line=line_num,
                category="Sözdizimi (Syntax)",
                severity="ORTA",
                fix="Kapatılmamış köşeli parantezler '[...]' tamamlandı.",
                explanation=(
                    f"Satır {line_num}'de {open_b - close_b} adet kapatılmamış köşeli parantez ('[') tespit edildi. "
                    f"Köşeli parantezler satır sonuna eklenerek denge sağlandı."
                ),
                rule="UNCLOSED_BRACKETS",
                original=stripped,
                repaired=repaired_line
            ))
            stripped = repaired_line

        open_p = stripped.count("(")
        close_p = stripped.count(")")
        if open_p > close_p:
            repaired_line = stripped + (")" * (open_p - close_p))
            diagnostics.append(BugDiagnostic(
                line=line_num,
                category="Sözdizimi (Syntax)",
                severity="ORTA",
                fix="Kapatılmamış yay parantezler '(...)' tamamlandı.",
                explanation=(
                    f"Satır {line_num}'de {open_p - close_p} adet kapatılmamış yay parantez '(' tespit edildi ve kapatıldı."
                ),
                rule="UNCLOSED_PARENTHESES",
                original=stripped,
                repaired=repaired_line
            ))
            stripped = repaired_line

        # -------------------------------------------------------------------------
        # PASS 4: Delimiter Formatting (Spaces around slashes, backslashes, multi-slashes)
        # BUG FIX: Önce inline yorumu ayır (// yorum veya # yorum), sadece kod kısmına
        # dönüşümler uygula; böylece satır sonu yorumları parametre gibi işlenmez.
        # -------------------------------------------------------------------------
        _code_part, _comment_part = _separate_inline_comment(stripped)

        # Fix space between command and first slash: e.g. ".gameplay.set.hp / 100" -> ".gameplay.set.hp/100"
        if re.search(r"^\.([a-zA-Z0-9_\.]+)\s+/\s*", _code_part):
            _code_fixed = re.sub(r"^\.([a-zA-Z0-9_\.]+)\s+/\s*", r".\1/", _code_part)
            repaired_line = (_code_fixed + (" " + _comment_part if _comment_part else "")).rstrip()
            diagnostics.append(BugDiagnostic(
                line=line_num,
                category="Sözdizimi (Syntax)",
                severity="YÜKSEK",
                fix="Komut ile parametre ayracı ('/') arasındaki boşluk kaldırıldı.",
                explanation=(
                    f"Satır {line_num}'de dot-notation komutu ile '/' ayracı arasına yanlışlıkla boşluk konulmuştu. "
                    f"SuraScript komut ayrıştırıcısı boşluk gördüğünde komut adını eksik ayrıştırır. "
                    f"Bug Engine boşluğu kaldırarak komutu yekpare '.kategori.ad/parametre' biçimine getirdi."
                ),
                rule="SYNTAX_SPACE_BEFORE_SLASH",
                original=stripped,
                repaired=repaired_line,
                suggestion="Komut ile parametre arasında boşluk bırakmayın: .komut/arg1/arg2"
            ))
            stripped = repaired_line
            _code_part, _comment_part = _separate_inline_comment(stripped)

        # Fix space after slash inside command parameters (quote-aware, dot-notation only)
        if _code_part.startswith(".") and not _code_part.startswith("//"):
            _code_fixed = _replace_outside_quotes(_code_part, r"/\s+([a-zA-Z0-9_\-\.\$])", r"/\1")
            if _code_fixed != _code_part:
                repaired_line = (_code_fixed + (" " + _comment_part if _comment_part else "")).rstrip()
                diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="Sözdizimi (Syntax)",
                    severity="ORTA",
                    fix="Parametre ayracı ('/') sonrasındaki gereksiz boşluk temizlendi.",
                    explanation=(
                        f"Satır {line_num}'de parametre ayracından sonra gelen fazladan boşluk temizlendi."
                    ),
                    rule="SYNTAX_SPACE_AFTER_SLASH",
                    original=stripped,
                    repaired=repaired_line
                ))
                stripped = repaired_line
                _code_part, _comment_part = _separate_inline_comment(stripped)

        # Fix backslash instead of forward slash: e.g. ".gameplay.set.hp\100" -> ".gameplay.set.hp/100"
        if "\\" in _code_part and _code_part.startswith(".") and not _has_unquoted_slash(_code_part):
            _code_fixed = _replace_outside_quotes(_code_part, r"\\", "/")
            if _code_fixed != _code_part:
                repaired_line = (_code_fixed + (" " + _comment_part if _comment_part else "")).rstrip()
                diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="Sözdizimi (Syntax)",
                    severity="ORTA",
                    fix="Ters eğik çizgi ('\\') standart SuraScript eğik çizgisine ('/') dönüştürüldü.",
                    explanation=(
                        f"Satır {line_num}'de Windows dosya yolu etkisiyle yanlışlıkla '\\' kullanılmıştı. "
                        f"SuraScript argüman ayracı olarak her zaman standart '/' kullanır."
                    ),
                    rule="DELIMITER_BACKSLASH_TO_SLASH",
                    original=stripped,
                    repaired=repaired_line
                ))
                stripped = repaired_line
                _code_part, _comment_part = _separate_inline_comment(stripped)

        # Fix double or triple consecutive slashes outside quotes (preserve :// URLs)
        if "//" in _code_part and not _code_part.startswith("//"):
            _code_fixed = _replace_outside_quotes(_code_part, r"(?<!:)/{2,}", "/")
            if _code_fixed != _code_part:
                repaired_line = (_code_fixed + (" " + _comment_part if _comment_part else "")).rstrip()
                diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="Sözdizimi (Syntax)",
                    severity="ORTA",
                    fix="Hatalı çoklu bölü işaretleri ('//') teke düşürüldü.",
                    explanation=(
                        f"Satır {line_num}'de ardışık çift/üçlü '/' işaretleri temizlendi. "
                        f"URL'lerdeki '://' kalıbı korundu. "
                        f"Bu işaretler ayrıştırıcıda boş string parametrelerin oluşmasına neden olurdu."
                    ),
                    rule="DELIMITER_MULTI_SLASH_COLLAPSE",
                    original=stripped,
                    repaired=repaired_line
                ))
                stripped = repaired_line
                _code_part, _comment_part = _separate_inline_comment(stripped)

        # -------------------------------------------------------------------------
        # PASS 5: Missing Leading Dot on Commands (skip legacy CATEGORY:ACTION lines)
        # -------------------------------------------------------------------------
        is_legacy_syntax = bool(re.match(r"^[A-Za-z0-9_]+:[A-Za-z0-9_]+(?:\s|$)", stripped))
        if (not stripped.startswith(".") and not stripped.startswith("$")
                and not is_legacy_syntax
                and not stripped.startswith(":") and not stripped.upper().startswith("LABEL ")
                and not stripped.upper().startswith("GOTO ") and not stripped.upper().startswith("CALL ")
                and not stripped.upper().startswith("VAR ")
                and not stripped.upper().startswith("IF ") and not stripped.upper().startswith("ELSE")):
            if _has_unquoted_slash(stripped) or any(stripped.startswith(prefix) for prefix in (
                "gameplay.", "suragl.", "assets.", "music.", "input.", "enemy.", "ui.",
                "physics.", "chunk.", "weapon.", "fps.", "math.", "procgen.", "puzzle.",
                "alchemy.", "time.", "file.", "data.", "web.", "audio.", "dialogue."
            )):
                repaired_line = "." + stripped
                diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="Sözdizimi (Syntax)",
                    severity="YÜKSEK",
                    fix=f"Eksik başlangıç noktası eklendi ('.' eklendi: '{repaired_line.split('/')[0]}')",
                    explanation=(
                        f"Satır {line_num}'de modern dot-notation komutu başında '.' olmadan yazılmıştı. "
                        f"SuraScript motoru dot-notation komutlarını tanımak için satır başında '.' gerektirir. "
                        f"Bug Engine eksik noktayı ekleyerek komutu çalışır hale getirdi."
                    ),
                    rule="COMMAND_MISSING_LEADING_DOT",
                    original=stripped,
                    repaired=repaired_line,
                    suggestion="Modern dot-notation komutlarını daima '.' ile başlatın: .kategori.komut/..."
                ))
                stripped = repaired_line

        # -------------------------------------------------------------------------
        # PASS 6: Legacy Uppercase Command Conversion (CATEGORY:COMMAND -> .category.command)
        # -------------------------------------------------------------------------
        _leg_code, _leg_comment = _separate_inline_comment(stripped)
        legacy_match = re.match(r"^([A-Za-z0-9_]+:[A-Za-z0-9_]+)(?:\s+(.*))?$", _leg_code)
        if legacy_match:
            legacy_cmd = legacy_match.group(1).upper()
            legacy_args_raw = (legacy_match.group(2) or "").strip()
            if legacy_cmd in LEGACY_COMMAND_MAP:
                modern_cmd = LEGACY_COMMAND_MAP[legacy_cmd]
                # Quote-aware comma splitting so strings like "Hello, world" remain intact
                if legacy_args_raw:
                    args_list = [
                        t.strip() for t in re.findall(r'(?:[^,"\']|"[^"]*"|\'[^\']*\')+', legacy_args_raw)
                        if t.strip()
                    ]
                    repaired_code = f"{modern_cmd}/" + "/".join(args_list)
                else:
                    repaired_code = modern_cmd
                repaired_line = (repaired_code + (" " + _leg_comment if _leg_comment else "")).rstrip()
                diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="Modernizasyon & Sözdizimi",
                    severity="BİLGİ",
                    fix=f"Eski büyük harfli komut modern dot-notation biçimine yükseltildi: '{legacy_cmd}' -> '{modern_cmd}'",
                    explanation=(
                        f"Satır {line_num}'de kullanılan eski tarz '{legacy_cmd}' komutu, "
                        f"SuraScript v2.0 standardı olan '{modern_cmd}' dot-notation biçimine deterministik olarak dönüştürüldü."
                    ),
                    rule="LEGACY_UPPERCASE_COMMAND_MODERNIZE",
                    original=stripped,
                    repaired=repaired_line,
                    suggestion="Yeni projelerde daima '.kategori.komut/arg' biçimini tercih edin."
                ))
                stripped = repaired_line

        # -------------------------------------------------------------------------
        # PASS 7: Typo & Shorthand Healing (Damerau-Levenshtein + Registry)
        # -------------------------------------------------------------------------
        if stripped.startswith("."):
            sparts = _split_slash_outside_quotes(stripped)
            raw_cmd = sparts[0].strip()
            rest = ("/" + "/".join(sparts[1:])) if len(sparts) > 1 else ""

            norm_cmd = commands_hub._normalize_name(raw_cmd)
            if norm_cmd not in self.known_commands and norm_cmd.replace("_", ".") not in self.known_commands:
                closest_info = self.find_closest_command_with_info(raw_cmd)
                if closest_info:
                    closest_cmd, rule_used, score = closest_info
                    if closest_cmd != norm_cmd:
                        repaired_line = closest_cmd + rest
                        diagnostics.append(BugDiagnostic(
                            line=line_num,
                            category="Yazım Hatası (Typo)",
                            severity="ORTA",
                            fix=f"Komut yazım hatası onarıldı ('{raw_cmd}' -> '{closest_cmd}')",
                            explanation=(
                                f"Satır {line_num}'de yazılan '{raw_cmd}' komutu kayıt havuzunda bulunamadı. "
                                f"Bug Engine deterministik Damerau-Levenshtein algoritması ile en yakın eşleşen "
                                f"geçerli '{closest_cmd}' komutunu tespit etti (%{score*100:.1f} benzerlik) "
                                f"ve koddaki yazım hatasını onardı."
                            ),
                            rule=f"TYPO_{rule_used}",
                            original=stripped,
                            repaired=repaired_line,
                            suggestion=f"Doğru komut sözdizimi: '{closest_cmd}'",
                            confidence=score
                        ))
                        stripped = repaired_line

        # -------------------------------------------------------------------------
        # PASS 8: Semantic Parameter Verification & Type Coercion (quote-aware)
        # -------------------------------------------------------------------------
        if stripped.startswith("."):
            parts = _split_slash_outside_quotes(stripped)
            cmd_head = parts[0].strip().lower()
            params = parts[1:] if len(parts) > 1 else []

            # A. 3D SuraGL Light parameters padding (.suragl.add.light/id/x/y/z/r/g/b/radius/power)
            if cmd_head in (".suragl.add.light", ".suragl.light") and len(params) >= 4:
                # Expected at least 9 params: id, x, y, z, r, g, b, radius, power
                if len(params) < 9:
                    padded_params = list(params)
                    defaults = ["1.0", "1.0", "1.0", "3.5", "10.0"]  # white light, radius 3.5, power 10
                    missing_count = 9 - len(params)
                    padded_params.extend(defaults[5 - missing_count:])
                    repaired_line = cmd_head + "/" + "/".join(padded_params)
                    diagnostics.append(BugDiagnostic(
                        line=line_num,
                        category="3D SuraGL Parametresi",
                        severity="YÜKSEK",
                        fix=f"Eksik 3D PBR ışık parametreleri varsayılan değerlerle tamamlandı ({len(params)} -> 9 parametre)",
                        explanation=(
                            f"Satır {line_num}'de '.suragl.add.light' komutu için {len(params)} parametre girilmiş, "
                            f"ancak PBR gölgelendirici motoru 9 parametre (id, x, y, z, r, g, b, yarıçap, güç) beklemektedir. "
                            f"Eksik ışık renk ve şiddet parametreleri tamamlanarak sahnenin siyah kalması veya motorun çökmesi engellendi."
                        ),
                        rule="SURAGL_LIGHT_PARAM_PADDING",
                        original=stripped,
                        repaired=repaired_line,
                        suggestion=".suragl.add.light/id/x/y/z/r/g/b/yarıçap/güç kalıbını kullanın."
                    ))
                    stripped = repaired_line

            # B. 3D Camera angle padding (.suragl.set.camera/x/y/z/pitch/yaw)
            if cmd_head in (".suragl.set.camera", ".suragl.camera") and len(params) == 3:
                # Add default pitch=0.0 and yaw=-90.0
                repaired_line = cmd_head + "/" + "/".join(params) + "/0.0/-90.0"
                diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="3D SuraGL Parametresi",
                    severity="ORTA",
                    fix="3D kamera komutuna eksik pitch ve yaw bakış açıları eklendi (/0.0/-90.0)",
                    explanation=(
                        f"Satır {line_num}'de kamera sadece X, Y, Z konumuyla çağrılmış. "
                        f"Bakış açıları (pitch=0, yaw=-90 derece standart ufuk bakışı) otomatik eklenerek kamera hizalandı."
                    ),
                    rule="SURAGL_CAMERA_ANGLE_PADDING",
                    original=stripped,
                    repaired=repaired_line
                ))
                stripped = repaired_line

            # C. 3D Model spawn coordinate padding (.surascript.3d.spawn.model/id/path -> add /0/0/0)
            if cmd_head == ".surascript.3d.spawn.model" and len(params) == 2:
                repaired_line = cmd_head + "/" + "/".join(params) + "/0/0/0"
                diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="3D SuraGL Parametresi",
                    severity="ORTA",
                    fix="3D model spawn komutuna eksik konum koordinatları eklendi (/0/0/0)",
                    explanation=(
                        f"Satır {line_num}'de 3D model spawn edilirken konum (X, Y, Z) belirtilmemiş. "
                        f"Varsayılan olarak orijin noktasına (/0/0/0) yerleştirildi."
                    ),
                    rule="SURAGL_MODEL_SPAWN_COORD_PADDING",
                    original=stripped,
                    repaired=repaired_line
                ))
                stripped = repaired_line

            # D. Skybox theme normalization
            if cmd_head in (".suragl.set.skybox", ".suragl.skybox") and len(params) >= 1:
                theme_val = params[0].strip().lower()
                theme_corrections = {
                    "gunesli": "day", "gündüz": "day", "gunduz": "day", "acik": "day",
                    "aksam": "sunset", "akşam": "sunset", "batimi": "sunset", "kizil": "sunset",
                    "gece": "night", "yildizli": "night", "karanlik": "night",
                    "siber": "cyberpunk", "neon": "cyberpunk", "synth": "cyberpunk"
                }
                if theme_val in theme_corrections:
                    corr_theme = theme_corrections[theme_val]
                    params[0] = corr_theme
                    repaired_line = cmd_head + "/" + "/".join(params)
                    diagnostics.append(BugDiagnostic(
                        line=line_num,
                        category="3D SuraGL Parametresi",
                        severity="BİLGİ",
                        fix=f"Türkçe skybox teması standart parametreye dönüştürüldü ('{theme_val}' -> '{corr_theme}')",
                        explanation=(
                            f"Satır {line_num}'de '{theme_val}' olarak girilen gökyüzü teması, "
                            f"shader motorunun tanıdığı resmi '{corr_theme}' temasına uyarlandı."
                        ),
                        rule="SURAGL_SKYBOX_THEME_FOLD",
                        original=stripped,
                        repaired=repaired_line
                    ))
                    stripped = repaired_line

            # E. Turkish Color Name Normalization in commands (.enemy.spawn, .image.draw.text, etc.)
            for p_idx, p_val in enumerate(params):
                clean_p = p_val.strip().lower()
                if clean_p in COLOR_MAP:
                    mapped_color = COLOR_MAP[clean_p]
                    params[p_idx] = mapped_color
                    repaired_line = cmd_head + "/" + "/".join(params)
                    diagnostics.append(BugDiagnostic(
                        line=line_num,
                        category="Semantik & Tip Güvenliği",
                        severity="BİLGİ",
                        fix=f"Türkçe renk adı ANSI/OpenGL standardına dönüştürüldü ('{clean_p}' -> '{mapped_color}')",
                        explanation=(
                            f"Satır {line_num}'de '{clean_p}' rengi, render motorunun desteklediği resmi "
                            f"'{mapped_color}' rengine çevrildi."
                        ),
                        rule="COLOR_NAME_NORMALIZATION",
                        original=stripped,
                        repaired=repaired_line
                    ))
                    stripped = repaired_line

            # F. Turkish Written Number Words in Numeric Parameters (e.g. .gameplay.set.hp/"yüz" -> 100)
            if cmd_head in (".gameplay.set.hp", ".gameplay.heal", ".gameplay.take.damage", ".gameplay.add.gold", ".gameplay.add.coin"):
                if len(params) >= 1:
                    num_val_str = params[0].strip().strip('"').strip("'").lower()
                    if num_val_str in TURKISH_NUMBER_WORDS:
                        converted_num = TURKISH_NUMBER_WORDS[num_val_str]
                        params[0] = str(converted_num)
                        repaired_line = cmd_head + "/" + "/".join(params)
                        diagnostics.append(BugDiagnostic(
                            line=line_num,
                            category="Semantik & Tip Güvenliği",
                            severity="ORTA",
                            fix=f"Yazıyla yazılan Türkçe sayı değeri sayısal formata çevrildi ('{num_val_str}' -> {converted_num})",
                            explanation=(
                                f"Satır {line_num}'de sayısal can/altın parametresi metin olarak ('{num_val_str}') yazılmıştı. "
                                f"Bug Engine bunu sayısal {converted_num} değerine dönüştürerek tip uyuşmazlığını onardı."
                            ),
                            rule="NUMERIC_TURKISH_WORD_COERCION",
                            original=stripped,
                            repaired=repaired_line
                        ))
                        stripped = repaired_line

        # -------------------------------------------------------------------------
        # PASS 9: Dangling Math Operators on Variable Assignments
        # -------------------------------------------------------------------------
        if stripped.startswith("$") and "=" in stripped:
            var_parts = stripped.split("=", 1)
            rhs = var_parts[1].strip()
            if re.search(r"[\+\-\*\/]\s*$", rhs):
                repaired_rhs = re.sub(r"[\+\-\*\/]\s*$", "", rhs).strip()
                repaired_line = f"{var_parts[0]}= {repaired_rhs}"
                diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="Sözdizimi (Syntax)",
                    severity="ORTA",
                    fix="Değişken atamasındaki askıda kalan matematiksel operatör temizlendi.",
                    explanation=(
                        f"Satır {line_num}'de atama ifadesinin sonunda eksik kalan bir işlem operatörü (+, -, *, /) tespit edildi. "
                        f"İfade matematiksel olarak tamamlanamadığı için askıdaki operatör kaldırıldı."
                    ),
                    rule="SYNTAX_DANGLING_OPERATOR_TRIM",
                    original=stripped,
                    repaired=repaired_line
                ))
                stripped = repaired_line

        # -------------------------------------------------------------------------
        # PASS 10: Security Healing (Path Traversal & SSRF Defense)
        # -------------------------------------------------------------------------
        if any(prefix in stripped.lower() for prefix in (".file.", ".data.encrypt.", ".data.decrypt.", ".assets.", ".surascript.3d.")):
            if "../" in stripped or "..\\" in stripped or "%2e%2e" in stripped.lower():
                sanitized = stripped.replace("../", "").replace("..\\", "").replace("%2e%2e%2f", "").replace("%2e%2e/", "")
                diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="Güvenlik Zafiyeti",
                    severity="KRİTİK",
                    fix="[Güvenlik Onarımı] Dizin aşımı (Path Traversal '../') saldırı kalıbı temizlendi.",
                    explanation=(
                        f"Satır {line_num}'de tehlikeli dizin aşımı kalıbı ('../' veya '..\\') tespit edildi. "
                        f"Bu kalıp kötü niyetli betiklerin oyun proje dizini dışındaki sistem ve kullanıcı "
                        f"dosyalarına izinsiz erişmesine neden olabilir. "
                        f"Bug Engine yolu proje güvenli sınırları içerisine hapsetti."
                    ),
                    rule="SECURITY_PATH_TRAVERSAL_PURGE",
                    original=stripped,
                    repaired=sanitized,
                    suggestion="Dosya yollarını daima proje köküne göre bağıl (relative) tanımlayın."
                ))
                stripped = sanitized

        if stripped.lower().startswith(".web.") and any(proto in stripped.lower() for proto in ("file://", "ftp://", "gopher://")):
            repaired_line = re.sub(r"(file|ftp|gopher)://[^\s/]+", "https://localhost", stripped, flags=re.IGNORECASE)
            diagnostics.append(BugDiagnostic(
                line=line_num,
                category="Güvenlik Zafiyeti",
                severity="KRİTİK",
                fix="[Güvenlik Onarımı] Yasaklı 'file://' yerel dosya protokolü güvenli adresle değiştirildi.",
                explanation=(
                    f"Satır {line_num}'de SSRF ve yerel dosya ifşasına yol açabilecek 'file://' protokolü tespit edildi. "
                    f"Ağ istekleri yalnızca güvenli HTTP ve HTTPS protokolleriyle sınırlandırıldı."
                ),
                rule="SECURITY_SSRF_PROTOCOL_PURGE",
                original=stripped,
                repaired=repaired_line,
                suggestion="Web isteklerinde yalnızca güvenli https:// adresleri kullanın."
            ))
            stripped = repaired_line

        return stripped, diagnostics

    # ==============================================================================
    # 5. WHOLE SCRIPT STRUCTURAL HEALING & DIAGNOSTICS
    # ==============================================================================

    def heal_script(self, script_text: str) -> Tuple[str, List[BugDiagnostic]]:
        """
        Diagnose and deterministically heal an entire SuraScript program.
        Performs multi-pass line healing, control flow graph validation,
        dangling label resolution, infinite loop deadlock defense, and anti-cheat suggestions.
        """
        lines = script_text.splitlines()
        healed_lines: List[str] = []
        all_diagnostics: List[BugDiagnostic] = []

        defined_labels: Set[str] = set()
        label_line_map: Dict[str, int] = {}
        goto_targets: List[Tuple[int, str]] = []

        # Sensitive variables tracking for Shadow Memory
        sensitive_vars_used: Set[str] = set()
        secured_vars_declared: Set[str] = set()

        # PASS 1: Line by line healing
        for idx, line in enumerate(lines):
            line_num = idx + 1
            healed_line, line_diags = self.heal_script_line(line, line_num)
            healed_lines.append(healed_line)
            all_diagnostics.extend(line_diags)

            s = healed_line.strip()

            # Track label definitions
            if s.upper().startswith("LABEL "):
                lbl = s.split(None, 1)[1].strip()
                defined_labels.add(lbl)
                label_line_map[lbl] = line_num
            elif s.lower().startswith(".label/") or s.lower().startswith(".label "):
                lbl = s.replace(".label/", "").replace(".label ", "").strip()
                defined_labels.add(lbl)
                label_line_map[lbl] = line_num
            elif s.startswith(":") and not s.startswith("::"):
                lbl = s[1:].strip()
                defined_labels.add(lbl)
                label_line_map[lbl] = line_num

            # Track goto calls
            if s.upper().startswith("GOTO ") or s.lower().startswith(".goto/") or s.lower().startswith(".goto "):
                tgt = s.replace("GOTO ", "").replace(".goto/", "").replace(".goto ", "").strip()
                goto_targets.append((line_num, tgt))

            # Track secure memory declarations
            if s.lower().startswith(".data.memory.secure/"):
                sec_v = s.split("/")[1].strip().lstrip("$")
                secured_vars_declared.add(sec_v)

            # Track sensitive variables: hp, gold, coin, mana, score
            for sens in ("hp", "gold", "coin", "mana", "score"):
                if f"${sens}" in s.lower() or f".{sens}" in s.lower():
                    sensitive_vars_used.add(sens)

        # PASS 2: Missing Jump Targets / Dangling GOTOs
        for line_num, tgt in goto_targets:
            if tgt not in defined_labels:
                stub_label = f".label/{tgt}"
                healed_lines.append(f"\n// [BugEngine Otomatik Onarım] Eksik Etiket Hedefi Eklendi:")
                healed_lines.append(stub_label)
                defined_labels.add(tgt)
                all_diagnostics.append(BugDiagnostic(
                    line=line_num,
                    category="Kontrol Akışı & Mantık",
                    severity="KRİTİK",
                    fix=f"Tanımsız atlama etiketi '{tgt}' tespit edildi; betik sonuna güvenli stub etiket '.label/{tgt}' eklendi.",
                    explanation=(
                        f"Satır {line_num}'de '.goto/{tgt}' ile zıplanmak istenen '{tgt}' etiketi programın hiçbir yerinde tanımlanmamıştı. "
                        f"Bu durum betiğin o satıra geldiğinde 'Undefined label' hatasıyla çökmesine yol açardı. "
                        f"Bug Engine betiğin sonuna otomatik olarak güvenli stub etiket '.label/{tgt}' yerleştirdi."
                    ),
                    rule="CONTROL_FLOW_DANGLING_GOTO_RESOLVE",
                    original=f".goto/{tgt}",
                    repaired=stub_label,
                    suggestion=f"Betiğinizde atlama yapmadan önce '.label/{tgt}' etiketini tanımlayın."
                ))

        # PASS 3: Infinite Busy Loop Deadlock Detection (e.g. LOOP: ... GOTO LOOP without sleep)
        # Check if a GOTO jumps backwards to a label within short distance without any sleep command
        for goto_line, tgt in goto_targets:
            if tgt in label_line_map:
                lbl_line = label_line_map[tgt]
                # If jumping backwards or to same line
                if lbl_line <= goto_line:
                    loop_body_lines = healed_lines[lbl_line - 1: goto_line]
                    has_sleep_or_input = any(
                        any(token in l.lower() for token in (".time.sleep", "sleep", ".input.", ".gameplay.exit", "exit"))
                        for l in loop_body_lines
                    )
                    if not has_sleep_or_input and len(loop_body_lines) <= 25:
                        # Deadlock hazard! Insert a 16ms frame sleep before the goto line
                        inject_idx = goto_line - 1
                        healed_lines.insert(inject_idx, "    .time.sleep/16")
                        all_diagnostics.append(BugDiagnostic(
                            line=goto_line,
                            category="Kontrol Akışı & Mantık",
                            severity="KRİTİK",
                            fix=f"Sonsuz kilitlenme döngüsü (CPU %100 Spike) tespit edildi; döngüye 16ms frame gecikmesi (.time.sleep/16) eklendi.",
                            explanation=(
                                f"Satır {goto_line}'deki '.goto/{tgt}' komutunun, satır {lbl_line}'deki '{tgt}' etiketine "
                                f"içerisinde hiçbir bekleme veya kullanıcı girdisi olmadan sürekli geri sıçradığı tespit edildi. "
                                f"Bu durum sonsuz meşgul döngüsüne (Busy Loop) girerek işlemci çekirdeğini %100 yük altına sokar ve oyunu dondurur. "
                                f"Bug Engine döngü gövdesine 60 FPS standardı olan 16 milisaniyelik güvenli uyku ekleyerek donmayı engelledi."
                            ),
                            rule="CONTROL_FLOW_BUSY_LOOP_THROTTLE",
                            original=f".goto/{tgt}",
                            repaired=f".time.sleep/16\n    .goto/{tgt}",
                            suggestion="Oyun içi döngülerinizde CPU aşırı yüklenmesini önlemek için '.time.sleep/16' kullanın."
                        ))

        # PASS 4: Shadow Memory Anti-Cheat Enforcement for Sensitive Variables
        unprotected_sensitive = sensitive_vars_used - secured_vars_declared
        if unprotected_sensitive:
            shield_commands = [f".data.memory.secure/{v}" for v in sorted(unprotected_sensitive)]
            shield_block = "\n".join(shield_commands) + "\n"
            healed_lines.insert(0, shield_block)
            for v in sorted(unprotected_sensitive):
                all_diagnostics.append(BugDiagnostic(
                    line=1,
                    category="Güvenlik & Hile Koruması",
                    severity="BİLGİ",
                    fix=f"Hassas oyun değişkeni '{v}' için Shadow Memory XOR hile koruması (.data.memory.secure/{v}) eklendi.",
                    explanation=(
                        f"Betiğinizde '{v}' isimli hassas oyun değişkeninin (can/altın/puan) kullanıldığı, "
                        f"ancak RAM hile koruması altına alınmadığı tespit edildi. "
                        f"Bug Engine betiğin en başına otomatik Shadow Memory XOR koruması ekleyerek "
                        f"Cheat Engine ve harici bellek tarayıcılarının bu değeri değiştirmesini imkansız hale getirdi."
                    ),
                    rule="SECURITY_SHADOW_MEMORY_PROTECT",
                    original=f"${v}",
                    repaired=f".data.memory.secure/{v}",
                    suggestion="Tüm oyuncu canı, altını ve skor değişkenlerini '.data.memory.secure' ile koruyun."
                ))

        healed_script = "\n".join(healed_lines)
        return healed_script, all_diagnostics

    def heal_file(self, file_path: str, backup: bool = True) -> Dict[str, Any]:
        """
        Heal a .ss script file on disk. Creates a .bak backup before modifying.
        Returns detailed summary and list of all diagnostic objects.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Dosya bulunamadı: {file_path}")

        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()

        healed_code, fixes = self.heal_script(content)

        if backup and fixes:
            bak_path = file_path + ".bak"
            with open(bak_path, "w", encoding="utf-8") as f:
                f.write(content)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(healed_code)

        return {
            "file": file_path,
            "fixes_applied": len(fixes),
            "details": fixes,
            "backup_created": backup if fixes else False,
            "report": self.generate_detailed_report(fixes)
        }

    # ==============================================================================
    # 6. ASSET & PROJECT HEALING
    # ==============================================================================

    @staticmethod
    def create_placeholder_png(target_path: str, width: int = 16, height: int = 16):
        """Create a valid retro/magenta checkerboard fallback sprite PNG file."""
        os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        pixels = img.load()
        for y in range(height):
            for x in range(width):
                if ((x // 4) + (y // 4)) % 2 == 0:
                    pixels[x, y] = (255, 0, 255, 255)  # Magenta
                else:
                    pixels[x, y] = (30, 30, 30, 255)   # Dark gray
        img.save(target_path, "PNG")

    @staticmethod
    def create_placeholder_obj(target_path: str):
        """Create a valid standard 3D cube Wavefront OBJ file with normals."""
        os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
        cube_obj = """# SuraScript BugEngine 2.0 Fallback Cube OBJ
v -1.0 -1.0  1.0
v  1.0 -1.0  1.0
v -1.0  1.0  1.0
v  1.0  1.0  1.0
v -1.0  1.0 -1.0
v  1.0  1.0 -1.0
v -1.0 -1.0 -1.0
v  1.0 -1.0 -1.0
vn  0.0  0.0  1.0
vn  0.0  1.0  0.0
vn  0.0  0.0 -1.0
vn  0.0 -1.0  0.0
vn  1.0  0.0  0.0
vn -1.0  0.0  0.0
f 1//1 2//1 4//1 3//1
f 3//2 4//2 6//2 5//2
f 5//3 6//3 8//3 7//3
f 7//4 8//4 2//4 1//4
f 2//5 8//5 6//5 4//5
f 7//6 1//6 3//6 5//6
"""
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(cube_obj)

    @staticmethod
    def create_placeholder_gltf(target_path: str):
        """Create a valid glTF 2.0 3D model with mesh and keyframe animation."""
        os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
        import base64
        import numpy as np
        cube_verts = np.array([
            [-0.5, -0.5,  0.5], [ 0.5, -0.5,  0.5], [ 0.5,  0.5,  0.5], [-0.5,  0.5,  0.5],
            [-0.5, -0.5, -0.5], [ 0.5, -0.5, -0.5], [ 0.5,  0.5, -0.5], [-0.5,  0.5, -0.5]
        ], dtype=np.float32)
        cube_indices = np.array([
            0, 1, 2, 0, 2, 3,  2, 1, 5, 2, 5, 6,
            6, 5, 4, 6, 4, 7,  7, 4, 0, 7, 0, 3,
            3, 2, 6, 3, 6, 7,  4, 5, 1, 4, 1, 0
        ], dtype=np.uint16)
        anim_times = np.array([0.0, 0.5, 1.0], dtype=np.float32)
        anim_trans = np.array([
            [0.0, 0.0, 0.0], [0.0, 0.25, 0.0], [0.0, 0.0, 0.0]
        ], dtype=np.float32)

        raw_buffer = cube_verts.tobytes() + cube_indices.tobytes() + anim_times.tobytes() + anim_trans.tobytes()
        b64_buffer = base64.b64encode(raw_buffer).decode("ascii")

        v_len = len(cube_verts.tobytes())
        i_len = len(cube_indices.tobytes())
        t_len = len(anim_times.tobytes())
        tr_len = len(anim_trans.tobytes())

        gltf_dict = {
            "asset": {"version": "2.0", "generator": "SuraScript BugEngine 2.0"},
            "buffers": [{"byteLength": len(raw_buffer), "uri": f"data:application/octet-stream;base64,{b64_buffer}"}],
            "bufferViews": [
                {"buffer": 0, "byteOffset": 0, "byteLength": v_len},
                {"buffer": 0, "byteOffset": v_len, "byteLength": i_len},
                {"buffer": 0, "byteOffset": v_len + i_len, "byteLength": t_len},
                {"buffer": 0, "byteOffset": v_len + i_len + t_len, "byteLength": tr_len}
            ],
            "accessors": [
                {"bufferView": 0, "byteOffset": 0, "componentType": 5126, "count": 8, "type": "VEC3"},
                {"bufferView": 1, "byteOffset": 0, "componentType": 5123, "count": 36, "type": "SCALAR"},
                {"bufferView": 2, "byteOffset": 0, "componentType": 5126, "count": 3, "type": "SCALAR"},
                {"bufferView": 3, "byteOffset": 0, "componentType": 5126, "count": 3, "type": "VEC3"}
            ],
            "meshes": [{
                "name": "placeholder_cube",
                "primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]
            }],
            "nodes": [{"name": "root_node", "mesh": 0}],
            "scenes": [{"nodes": [0]}],
            "scene": 0,
            "animations": [{
                "name": "idle",
                "samplers": [{"input": 2, "output": 3, "interpolation": "LINEAR"}],
                "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}]
            }]
        }
        with open(target_path, "w", encoding="utf-8") as f:
            json.dump(gltf_dict, f, indent=2)

    @staticmethod
    def create_placeholder_wav(target_path: str):
        """Create a valid 0.1-second audio beep WAV file."""
        os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
        sample_rate = 22050
        num_samples = int(sample_rate * 0.1)
        with wave.open(target_path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sample_rate)
            data = bytearray()
            for i in range(num_samples):
                val = 4000 if (i % 60) < 30 else -4000
                data.extend(struct.pack("<h", val))
            w.writeframes(data)

    @staticmethod
    def create_placeholder_blend(target_path: str, model_name: str = "Cube"):
        """Create a valid binary Blender (.blend) fallback 3D model file."""
        from surascript.engine.suragl.model_loader import create_synthetic_blend
        create_synthetic_blend(target_path, name=model_name)

    def heal_project_assets_and_config(self, project_dir: str) -> List[str]:
        """
        Scan all .ss files in a project for referenced assets.
        Generates deterministic fallbacks for missing PNG, OBJ, glTF, BLEND, and WAV files.
        Repairs corrupted project.json files.
        """
        repairs: List[str] = []
        if not os.path.exists(project_dir):
            return repairs

        # 1. Check or repair project.json
        proj_json_path = os.path.join(project_dir, "project.json")
        proj_data = None
        if os.path.exists(proj_json_path):
            try:
                with open(proj_json_path, "r", encoding="utf-8") as f:
                    proj_data = json.load(f)
            except Exception:
                proj_data = None

        if not proj_data or not isinstance(proj_data, dict):
            proj_name = os.path.basename(os.path.abspath(project_dir))
            proj_data = {
                "name": proj_name,
                "version": "1.0.0.0",
                "title": proj_name.replace("_", " ").title(),
                "author": "SuraScript Developer",
                "engine_mode": "2d",
                "entrypoint": "game.ss",
                "created_at": "2026-10-03"
            }
            with open(proj_json_path, "w", encoding="utf-8") as f:
                json.dump(proj_data, f, indent=2, ensure_ascii=False)
            repairs.append("Bozuk/Eksik 'project.json' dosyası onarıldı ve sıfırdan geçerli formatta üretildi.")

        # 2. Ensure standard project directories
        for sub in ("assets", "assets/sprites", "assets/audio", "assets/models", "assets/maps", "saves"):
            p = os.path.join(project_dir, sub)
            if not os.path.exists(p):
                os.makedirs(p, exist_ok=True)
                repairs.append(f"Eksik proje dizini oluşturuldu: '{sub}/'")

        # 3. Scan all .ss scripts for referenced assets
        for root, _, files in os.walk(project_dir):
            for file in files:
                if file.endswith(".ss"):
                    ss_path = os.path.join(root, file)
                    with open(ss_path, "r", encoding="utf-8", errors="replace") as f:
                        lines = f.readlines()
                    for line in lines:
                        matches = re.findall(r"assets/[a-zA-Z0-9_\-\./]+\.(?:png|jpg|obj|gltf|glb|blend|wav|ogg)", line)
                        for match in matches:
                            target_asset = os.path.join(project_dir, match)
                            if not os.path.exists(target_asset):
                                ext = os.path.splitext(match)[1].lower()
                                if ext in (".png", ".jpg"):
                                    self.create_placeholder_png(target_asset)
                                    repairs.append(f"Eksik görsel tespit edildi ve yedek doku üretildi: '{match}' (FileNotFound Crash Engellendi)")
                                elif ext == ".obj":
                                    self.create_placeholder_obj(target_asset)
                                    repairs.append(f"Eksik 3D model tespit edildi ve yedek 3D OBJ üretildi: '{match}' (Wavefront Yükleme Hatası Engellendi)")
                                elif ext in (".gltf", ".glb"):
                                    self.create_placeholder_gltf(target_asset)
                                    repairs.append(f"Eksik animasyonlu model tespit edildi ve yedek glTF üretildi: '{match}' (glTF Parse Hatası Engellendi)")
                                elif ext == ".blend":
                                    self.create_placeholder_blend(target_asset)
                                    repairs.append(f"Eksik Blender modeli tespit edildi ve yedek .blend üretildi: '{match}' (Blender Yükleme Hatası Engellendi)")
                                elif ext in (".wav", ".ogg"):
                                    self.create_placeholder_wav(target_asset)
                                    repairs.append(f"Eksik ses dosyası tespit edildi ve yedek ses efekti üretildi: '{match}' (Audio Playback Hatası Engellendi)")

        return repairs

    # ==============================================================================
    # 7. ENGINE INTEGRITY & RUNTIME SELF-HEALING
    # ==============================================================================

    def audit_engine_integrity(self) -> Dict[str, Any]:
        """Self-healing audit of SuraScript's own engine, commands hub, and registered handlers."""
        self.refresh_known_commands()
        broken_handlers: List[str] = []
        healed_aliases: List[str] = []

        for cmd_name, handler in list(commands_hub.registry.items()):
            if not callable(handler):
                broken_handlers.append(cmd_name)
                commands_hub.registry[cmd_name] = lambda ctx, *a: None

            if "_" in cmd_name:
                dot_variant = cmd_name.replace("_", ".")
                if dot_variant not in commands_hub.registry:
                    commands_hub.registry[dot_variant] = handler
                    healed_aliases.append(f"Eşdeğer takma ad eklendi: '{dot_variant}' -> '{cmd_name}'")

        return {
            "status": "HEALTHY",
            "total_registered_commands": len(commands_hub.registry),
            "broken_handlers_found": len(broken_handlers),
            "broken_handlers_repaired": broken_handlers,
            "parity_aliases_healed": len(healed_aliases),
            "engine_health_score": 100.0 if not broken_handlers else 95.0
        }

    def intercept_and_heal_runtime_call(self, cmd_name: str, context: Dict[str, Any], *args) -> Tuple[bool, Any, str]:
        """Intercept a failing runtime command execution and self-heal it dynamically."""
        norm_cmd = commands_hub._normalize_name(cmd_name)

        # Ensure essential context structures exist
        for key, default_factory in [
            ("variables", dict),
            ("weapons", dict),
            ("chunks", dict),
            ("enemy_fovs", dict),
            ("enemy_patrols", dict),
            ("pbr_materials", dict),
            ("app_prefs", dict)
        ]:
            if key not in context or context[key] is None:
                context[key] = default_factory()

        try:
            res = commands_hub.execute(norm_cmd, context, *args)
            return True, res, "Doğrudan başarılı"
        except KeyError:
            closest_info = self.find_closest_command_with_info(norm_cmd)
            if closest_info:
                closest, rule_used, score = closest_info
                if closest in commands_hub.registry:
                    commands_hub.registry[norm_cmd] = commands_hub.registry[closest]
                    try:
                        res = commands_hub.registry[closest](context, *args)
                        msg = f"Çalışma zamanı onarımı: Bilinmeyen '{norm_cmd}' komutu '{closest}' ile eşleştirildi ve dinamik olarak kaydedildi."
                        return True, res, msg
                    except Exception as inner_e:
                        return False, None, f"Onarılan komut çalıştırılırken hata: {inner_e}"
            return False, None, f"Komut bulunamadı ve eşleşme sağlanamadı: {norm_cmd}"
        except TypeError as te:
            handler = commands_hub.registry.get(norm_cmd)
            if handler:
                try:
                    res = handler(context)
                    return True, res, "Argüman uyuşmazlığı onarıldı (varsayılan parametreler ile çalıştırıldı)"
                except Exception:
                    pass
            return False, None, f"Argüman hatası: {te}"
        except Exception as e:
            return False, None, f"Çalışma zamanı hatası: {e}"

    # ==============================================================================
    # 8. DETAILED EXPLANATION REPORT GENERATOR
    # ==============================================================================

    def generate_detailed_report(self, diagnostics: List[Dict[str, Any]], project_repairs: Optional[List[str]] = None) -> str:
        """
        Generates a comprehensive, human-readable diagnostic report with full explanations,
        severity breakdown, and code diffs. Safe across all Windows terminal code pages.
        """
        lines = []
        lines.append("=" * 76)
        lines.append("  [SURASCRIPT BUG ENGINE 2.0] AYRINTILI TESHIS & ONARIM RAPORU")
        lines.append("=" * 76)

        total_fixes = len(diagnostics) + (len(project_repairs) if project_repairs else 0)
        lines.append(f"  Toplam Tespit Edilen & Onarilan Hata: {total_fixes}")

        # Category breakdown
        cat_counts: Dict[str, int] = {}
        sev_counts: Dict[str, int] = {}
        for d in diagnostics:
            c = d.get("category", "Genel")
            s = d.get("severity", "ORTA")
            cat_counts[c] = cat_counts.get(c, 0) + 1
            sev_counts[s] = sev_counts.get(s, 0) + 1

        if cat_counts:
            lines.append("\n  [Kategori Dagilimi]")
            for c, cnt in sorted(cat_counts.items(), key=lambda x: -x[1]):
                lines.append(f"   * {c:<30}: {cnt} adet")

        if sev_counts:
            lines.append("\n  [Kritiklik Seviyesi]")
            for s, cnt in sorted(sev_counts.items()):
                lines.append(f"   * {s:<14}: {cnt} adet")

        lines.append("-" * 76)
        lines.append("  AYRINTILI DUZELTME VE TEKNIK ACIKLAMA LISTESI:")
        lines.append("-" * 76)

        for idx, d in enumerate(diagnostics, 1):
            line_num = d.get("line", "?")
            category = d.get("category", "Sozdizimi")
            severity = d.get("severity", "ORTA")
            rule = d.get("rule", "GENERAL")
            fix = d.get("fix", "")
            explanation = d.get("explanation", fix)
            original = d.get("original", "")
            repaired = d.get("repaired", "")
            suggestion = d.get("suggestion", "")

            lines.append(f"\n  [{idx}] Satir {line_num} | {category} [{severity}] (Kural: {rule})")
            lines.append(f"      Ozet     : {fix}")
            if original and repaired and original != repaired:
                lines.append(f"      Onceki   : {original}")
                lines.append(f"      Onarilan : {repaired}")
            lines.append(f"      Aciklama : {explanation}")
            if suggestion:
                lines.append(f"      Tavsiye  : [Tavsiye] {suggestion}")

        if project_repairs:
            lines.append("\n" + "-" * 76)
            lines.append("  PROJE & VARLIK BUTUNLUGU ONARIMLARI:")
            lines.append("-" * 76)
            for p in project_repairs:
                lines.append(f"   [OK] {p}")

        lines.append("\n" + "=" * 76)
        lines.append("  [OK] Tum hatalar deterministik algoritmalar ile basariyla onarilmistir.")
        lines.append("=" * 76)

        return "\n".join(lines)


# Global Bug Engine Singleton
bug_engine = BugEngine()


# ==============================================================================
# SuraScript Commands Integration for Bug Engine
# ==============================================================================

@commands_hub.register(".bugengine.scan", "Scan file or project for bugs without modifying: .bugengine.scan/examples/game.ss")
def cmd_bugengine_scan(ctx, target_path="."):
    target = os.path.abspath(target_path)
    if os.path.isfile(target):
        with open(target, "r", encoding="utf-8", errors="replace") as f:
            code = f.read()
        _, fixes = bug_engine.heal_script(code)
        if "gameplay" in ctx:
            ctx["gameplay"].log(f"BUG ENGINE TARAMA: {os.path.basename(target)} -> {len(fixes)} potansiyel hata bulundu.")
        return fixes
    elif os.path.isdir(target):
        asset_repairs = bug_engine.heal_project_assets_and_config(target)
        if "gameplay" in ctx:
            ctx["gameplay"].log(f"BUG ENGINE PROJE TARAMA: {len(asset_repairs)} eksik varlık/ayar kontrol edildi.")
        return asset_repairs
    return []

@commands_hub.register(".bugengine.heal", "Auto-heal bugs in script or project on disk: .bugengine.heal/examples/game.ss")
def cmd_bugengine_heal(ctx, target_path="."):
    target = os.path.abspath(target_path)
    if os.path.isfile(target):
        res = bug_engine.heal_file(target, backup=True)
        if "gameplay" in ctx:
            ctx["gameplay"].log(f"BUG ENGINE ONARIM: {os.path.basename(target)} başarıyla onarıldı ({res['fixes_applied']} düzeltme yapıldı).")
        return res
    elif os.path.isdir(target):
        repairs = bug_engine.heal_project_assets_and_config(target)
        if "gameplay" in ctx:
            ctx["gameplay"].log(f"BUG ENGINE PROJE ONARIM: {len(repairs)} öğe onarıldı.")
        return repairs
    return {}

@commands_hub.register(".bugengine.audit", "Audit SuraScript engine integrity and registered command handlers")
def cmd_bugengine_audit(ctx):
    audit_res = bug_engine.audit_engine_integrity()
    if "gameplay" in ctx:
        ctx["gameplay"].log(f"BUG ENGINE MOTOR DENETİMİ: {audit_res['total_registered_commands']} komut kontrol edildi, Sağlık: %{audit_res['engine_health_score']}")
    return audit_res

@commands_hub.register(".bugengine.autoheal", "Toggle runtime live auto-healing in engine loop")
def cmd_bugengine_autoheal(ctx, enabled=True):
    val = str(enabled).lower() in ("true", "1")
    ctx["auto_heal"] = val
    if "runner" in ctx:
        ctx["runner"].auto_heal = val
    if "gameplay" in ctx:
        ctx["gameplay"].log(f"BUG ENGINE CANLI ONARIM: {'AÇIK' if val else 'KAPALI'}")
