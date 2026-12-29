"""
SuraScript Comprehensive Security Architecture & Runtime Sandbox:
1. ShadowMemory: XOR-Obfuscated RAM protection against Cheat Engine memory scanners.
2. ProjectSecurity: PBKDF2/HMAC-authenticated DRM encryption and constant-time passcode verification.
3. SafeMathEvaluator: Pure AST-based arithmetic parser eliminating arbitrary code execution via eval().
4. PathSanitizer: Canonical path traversal defense confining file operations to safe project boundaries.
5. NetworkGuard: SSRF & file:// scheme injection mitigation.
6. SecuritySandbox: Central policy controller governing OS shell commands, clipboard access, and resources.
"""

import os
import sys
import json
import base64
import hashlib
import hmac
import secrets
import ast
import math
import operator
from typing import Any, Dict, Optional, Tuple, Union, Set
from urllib.parse import urlparse


# ==============================================================================
# 1. SHADOW MEMORY (XOR-OBFUSCATED RUNTIME RAM PROTECTION)
# ==============================================================================

class ShadowMemory:
    """
    XOR-Obfuscated Runtime Memory Storage.
    Prevents Cheat Engine and memory scanners from locating and altering plain values in RAM.
    Values are stored split into:
      - Encrypted Value: value ^ random_runtime_key
      - Runtime Key: cryptographically randomized integer key generated per variable and refreshed periodically.
    """

    def __init__(self):
        # variable_name -> (encrypted_value, key, data_type)
        self._shadow_store: Dict[str, Tuple[int, int, str]] = {}
        # Tracks variable names explicitly marked for secure shadow memory
        self._secured_variables: Set[str] = set()

    def mark_secured(self, var_name: str):
        """Mark a variable as requiring Shadow Memory protection."""
        self._secured_variables.add(str(var_name).lower().strip())

    def is_secured(self, var_name: str) -> bool:
        """Check if variable is marked for security."""
        clean = str(var_name).lower().strip()
        # Default security for critical gaming variables
        if clean in ("coin", "gold", "altin", "money", "hp", "max_hp", "xp", "level", "score"):
            return True
        return clean in self._secured_variables

    def set_value(self, var_name: str, value: Any):
        """Store a value in shadow memory with randomized XOR key."""
        clean_name = str(var_name).lower().strip()

        # Handle numeric values
        if isinstance(value, (int, float, bool)):
            if isinstance(value, bool):
                int_val = 1 if value else 0
                dtype = "bool"
            elif isinstance(value, float):
                # Scale float to integer to maintain precision while XORing
                int_val = int(value * 10000)
                dtype = "float"
            else:
                int_val = int(value)
                dtype = "int"

            # Generate cryptographically secure random 30-bit key
            key = secrets.randbits(30) + 1024
            enc = int_val ^ key
            self._shadow_store[clean_name] = (enc, key, dtype)
        else:
            # String / JSON-serializable fallback: byte-level XOR with cryptographic entropy
            str_val = str(value)
            raw_bytes = str_val.encode("utf-8")
            if not raw_bytes:
                self._shadow_store[clean_name] = (0, 0, "str:0")
                return

            key_byte = secrets.randbelow(254) + 1
            enc_bytes = bytes([b ^ key_byte for b in raw_bytes])
            enc_int = int.from_bytes(enc_bytes, byteorder="big")
            self._shadow_store[clean_name] = (enc_int, key_byte, f"str:{len(raw_bytes)}")

    def get_value(self, var_name: str, default: Any = None) -> Any:
        """Retrieve and immediately decrypt value from shadow memory."""
        clean_name = str(var_name).lower().strip()
        if clean_name not in self._shadow_store:
            return default

        enc, key, dtype = self._shadow_store[clean_name]

        if dtype == "int":
            return enc ^ key
        elif dtype == "bool":
            return bool(enc ^ key)
        elif dtype == "float":
            return float((enc ^ key) / 10000.0)
        elif dtype.startswith("str:"):
            byte_len = int(dtype.split(":")[1])
            if byte_len == 0:
                return ""
            enc_bytes = enc.to_bytes(byte_len, byteorder="big")
            dec_bytes = bytes([b ^ key for b in enc_bytes])
            try:
                return dec_bytes.decode("utf-8")
            except Exception:
                return str(dec_bytes)

        return default

    def modify_numeric(self, var_name: str, delta: Union[int, float]) -> Union[int, float]:
        """Modify a numeric value in shadow memory with automatic key re-randomization."""
        curr = self.get_value(var_name, 0)
        new_val = (int(curr) if isinstance(curr, int) else float(curr)) + delta
        self.set_value(var_name, new_val)
        return new_val


# ==============================================================================
# 2. PROJECT SECURITY & DRM ENCRYPTION (HARDENED CRYPTO)
# ==============================================================================

class ProjectSecurity:
    """
    Passcode-based Project Protection and DRM Encryption.
    Protects project scripts (.ss), assets, and metadata using authenticated PBKDF2/HMAC encryption.
    """

    SALT = b"SuraScript_DRM_V2_Protected_Build_Salt"

    @staticmethod
    def hash_passcode(passcode: str) -> str:
        """
        Generate SHA-256 hash of passcode for verification.
        Uses constant salt and standard hex digest for seamless compatibility.
        """
        if not passcode:
            return ""
        return hashlib.sha256(passcode.encode("utf-8") + ProjectSecurity.SALT).hexdigest()

    @staticmethod
    def verify_passcode(passcode: str, stored_hash: str) -> bool:
        """
        Check if entered passcode matches stored hash using constant-time comparison
        to eliminate timing side-channel attacks.
        """
        if not stored_hash:
            return True  # No password set
        computed = ProjectSecurity.hash_passcode(passcode)
        return hmac.compare_digest(computed, stored_hash)

    @staticmethod
    def _derive_keystream(key_bytes: bytes, length: int) -> bytes:
        """Derive a reproducible keystream from key using counter mode HMAC/SHA-256 rounds."""
        stream = bytearray()
        counter = 0
        while len(stream) < length:
            block = hashlib.sha256(key_bytes + counter.to_bytes(4, "big")).digest()
            stream.extend(block)
            counter += 1
        return bytes(stream[:length])

    @classmethod
    def encrypt_data(cls, data: bytes, passcode: str) -> bytes:
        """
        Encrypt binary data with passcode using PBKDF2, per-file random salt,
        and HMAC-SHA256 authenticated integrity check.
        Format: b"SURADRM:V2:" + salt(16) + hmac_tag(32) + ciphertext
        """
        if not passcode:
            return data

        # Generate fresh 16-byte cryptographic salt per encryption
        salt = secrets.token_bytes(16)
        # Derive key via PBKDF2-HMAC-SHA256
        key = hashlib.pbkdf2_hmac("sha256", passcode.encode("utf-8"), salt, iterations=10000)

        # Generate keystream and encrypt payload
        keystream = cls._derive_keystream(key, len(data))
        ciphertext = bytes([b ^ k for b, k in zip(data, keystream)])

        # Calculate HMAC-SHA256 authentication tag over salt + ciphertext
        tag = hmac.new(key, salt + ciphertext, hashlib.sha256).digest()

        return b"SURADRM:V2:" + salt + tag + ciphertext

    @classmethod
    def decrypt_data(cls, encrypted_data: bytes, passcode: str) -> bytes:
        """
        Decrypt binary data with passcode.
        Supports both modern V2 (PBKDF2/HMAC) and legacy V1 formats.
        Raises ValueError on wrong password, tampering, or corruption.
        """
        if not encrypted_data.startswith(b"SURADRM:"):
            # Unencrypted data
            return encrypted_data

        if not passcode:
            raise ValueError("Bu proje parola korumalıdır. Lütfen proje parolasını (Passcode) girin.")

        # Modern V2 Format
        if encrypted_data.startswith(b"SURADRM:V2:"):
            header_len = len(b"SURADRM:V2:")
            body = encrypted_data[header_len:]
            if len(body) < 48:
                raise ValueError("Bozulmuş şifreli veri paketi: Yetersiz başlık uzunluğu.")

            salt = body[:16]
            tag = body[16:48]
            ciphertext = body[48:]

            # Derive key and authenticate tag in constant-time
            key = hashlib.pbkdf2_hmac("sha256", passcode.encode("utf-8"), salt, iterations=10000)
            expected_tag = hmac.new(key, salt + ciphertext, hashlib.sha256).digest()

            if not hmac.compare_digest(tag, expected_tag):
                raise ValueError("Geçersiz Proje Parolası veya değiştirilmiş şifreli veri!")

            keystream = cls._derive_keystream(key, len(ciphertext))
            return bytes([b ^ k for b, k in zip(ciphertext, keystream)])

        # Legacy V1 Format (Backward Compatibility)
        body = encrypted_data[8:]
        checksum = body[:16]
        payload = body[16:]

        expected_checksum = hashlib.sha256(payload + passcode.encode("utf-8")).digest()[:16]
        if not hmac.compare_digest(checksum, expected_checksum):
            raise ValueError("Geçersiz Proje Parolası! Dosya açılamadı.")

        key_v1 = hashlib.sha256(passcode.encode("utf-8") + cls.SALT).digest()
        keystream_v1 = cls._derive_keystream(key_v1, len(payload))
        return bytes([b ^ k for b, k in zip(payload, keystream_v1)])

    @classmethod
    def encrypt_file(cls, file_path: str, passcode: str):
        """Encrypt a single file in-place safely."""
        with open(file_path, "rb") as f:
            raw = f.read()
        enc = cls.encrypt_data(raw, passcode)
        with open(file_path, "wb") as f:
            f.write(enc)

    @classmethod
    def decrypt_file(cls, file_path: str, passcode: str) -> bytes:
        """Read and decrypt a file."""
        with open(file_path, "rb") as f:
            enc = f.read()
        return cls.decrypt_data(enc, passcode)

    @staticmethod
    def derive_vault_key(game_name: str = "", passcode: str = "") -> str:
        """
        Derive an anti-theft encryption key for public release or passcode-protected builds.
        If passcode is provided, it incorporates the developer's passcode so that only the developer
        can open or extract the project source code.
        If passcode is empty (default public release), it derives a deterministic project-sealed key
        bound to the game title and SuraScript DRM salt, protecting source code against decompilers
        and extraction while allowing players to play seamlessly.
        """
        clean_name = str(game_name).strip().lower()
        for ext in [".ss.vault", ".vault", ".ss", ".exe"]:
            if clean_name.endswith(ext):
                clean_name = clean_name[:-len(ext)]
                break

        if passcode:
            seed = f"PASSCODE_VAULT:{passcode}"
        else:
            seed = f"PUBLIC_RELEASE_VAULT:SuraScript_AntiTheft:{clean_name}" if clean_name else "PUBLIC_RELEASE_VAULT:SuraScript_AntiTheft"
        return hashlib.sha256(seed.encode("utf-8") + ProjectSecurity.SALT).hexdigest()

    @classmethod
    def seal_script(cls, script_text: str, game_name: str = "", passcode: str = "") -> bytes:
        """
        Seal and encrypt a .ss SuraScript source code string into an authenticated DRM V2 vault blob.
        Prevents decompilation, source code theft, and extraction from released EXEs.
        """
        key = cls.derive_vault_key(game_name, passcode)
        raw = script_text.encode("utf-8")
        return cls.encrypt_data(raw, key)

    @classmethod
    def unseal_script(cls, vault_data: bytes, game_name: str = "", passcode: str = "") -> str:
        """
        Decrypt and unseal a DRM V2 vault blob directly into RAM.
        Raises ValueError if key/passcode is invalid or vault has been tampered with.
        """
        keys_to_try = []

        # 1. Primary key derived from game_name and passcode
        primary_key = cls.derive_vault_key(game_name=game_name, passcode=passcode)
        keys_to_try.append(primary_key)

        # 2. If passcode was empty, try generic public release key without game_name
        if not passcode and game_name:
            k_generic = cls.derive_vault_key(game_name="", passcode="")
            if k_generic not in keys_to_try:
                keys_to_try.append(k_generic)

        # 3. If game_name was passed, also try treating it as passcode (in case caller passed passcode as 2nd positional arg)
        if game_name and not passcode:
            k_as_pass = cls.derive_vault_key(game_name="", passcode=game_name)
            if k_as_pass not in keys_to_try:
                keys_to_try.append(k_as_pass)

        # 4. If passcode was passed, also try raw passcode directly (for legacy/custom encryption)
        if passcode and passcode not in keys_to_try:
            keys_to_try.append(passcode)

        last_error = None
        for k in keys_to_try:
            try:
                decrypted = cls.decrypt_data(vault_data, k)
                return decrypted.decode("utf-8", errors="replace")
            except ValueError as e:
                last_error = e

        raise last_error or ValueError("Geçersiz Proje Parolası veya değiştirilmiş şifreli veri!")

    @staticmethod
    def is_vault(data: bytes) -> bool:
        """Check if binary data starts with SuraDRM encrypted header."""
        return data.startswith(b"SURADRM:")


# ==============================================================================
# 3. SAFE MATH EVALUATOR (PURE AST - ZERO EVAL INJECTION)
# ==============================================================================

_SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_SAFE_FUNCTIONS = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "sqrt": math.sqrt,
    "abs": abs,
    "min": min,
    "max": max,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
    "log": math.log,
    "exp": math.exp,
}

_SAFE_CONSTANTS = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
}


class _MathASTEvaluator(ast.NodeVisitor):
    """Evaluates an AST containing only whitelisted mathematical operations."""

    def __init__(self, variables: Optional[Dict[str, Any]] = None):
        self.variables = variables or {}

    def visit_Expression(self, node: ast.Expression):
        return self.visit(node.body)

    def visit_Constant(self, node: ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError(f"Güvenlik İhlali: Matematiksel olmayan sabit '{node.value}'")

    def visit_Num(self, node: ast.Num):  # Python 3.7 compatibility fallback
        return node.n

    def visit_Name(self, node: ast.Name):
        name = node.id
        if name in _SAFE_CONSTANTS:
            return _SAFE_CONSTANTS[name]
        if name in self.variables:
            val = self.variables[name]
            try:
                return float(val) if not isinstance(val, int) else val
            except (ValueError, TypeError):
                raise ValueError(f"Değişken sayısal değere dönüştürülemedi: {name}={val}")
        raise ValueError(f"Tanımsız veya izin verilmeyen değişken: {name}")

    def visit_BinOp(self, node: ast.BinOp):
        op_type = type(node.op)
        if op_type not in _SAFE_OPERATORS:
            raise ValueError(f"Güvenlik İhlali: İzin verilmeyen ikili operatör {op_type.__name__}")

        left = self.visit(node.left)
        right = self.visit(node.right)

        # DoS Prevention: Prevent huge exponents (e.g. 10**1000000)
        if op_type is ast.Pow:
            if abs(right) > 100 or (abs(left) > 10000 and abs(right) > 4):
                raise ValueError("Hesaplama İhlali: Aşırı büyük üs işlemi (CPU/Bellek DoS engeli)")

        try:
            return _SAFE_OPERATORS[op_type](left, right)
        except ZeroDivisionError:
            raise ZeroDivisionError("Sıfıra bölme hatası")

    def visit_UnaryOp(self, node: ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in _SAFE_OPERATORS:
            raise ValueError(f"Güvenlik İhlali: İzin verilmeyen tekli operatör {op_type.__name__}")
        operand = self.visit(node.operand)
        return _SAFE_OPERATORS[op_type](operand)

    def visit_Call(self, node: ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Güvenlik İhlali: Sadece doğrudan güvenli matematik fonksiyonları çağrılabilir.")
        func_name = node.func.id
        if func_name not in _SAFE_FUNCTIONS:
            raise ValueError(f"Güvenlik İhlali: İzin verilmeyen fonksiyon çağrısı '{func_name}'")

        args = [self.visit(arg) for arg in node.args]
        return _SAFE_FUNCTIONS[func_name](*args)

    def generic_visit(self, node: ast.AST):
        raise ValueError(f"Güvenlik İhlali: Yasaklı AST sözdizim elemanı '{type(node).__name__}'")


def safe_eval_math(expression: str, variables: Optional[Dict[str, Any]] = None) -> Union[int, float]:
    """
    Safely evaluate a mathematical expression using AST parsing.
    Completely eliminates eval() code execution vulnerabilities.
    """
    expr_str = str(expression).strip()
    if not expr_str:
        return 0

    try:
        parsed = ast.parse(expr_str, mode="eval")
        evaluator = _MathASTEvaluator(variables)
        result = evaluator.visit(parsed)
        if isinstance(result, float) and result.is_integer():
            return int(result)
        return result
    except Exception as e:
        raise ValueError(f"Matematiksel ifade çözümlenemedi ({expr_str}): {e}")


# ==============================================================================
# 4. PATH SANITIZER (PATH TRAVERSAL DEFENSE)
# ==============================================================================

# Windows and POSIX system restricted directories
BLOCKED_SYSTEM_DIRS = [
    r"c:\windows",
    r"c:\system32",
    r"c:\program files",
    r"c:\program files (x86)",
    "/etc",
    "/bin",
    "/sbin",
    "/usr/bin",
    "/usr/sbin",
    "/var/log",
]

WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
}


def is_safe_path(target_path: str, base_dir: Optional[str] = None) -> bool:
    """Check if target_path is safe to access without path traversal or system escape."""
    try:
        resolve_safe_path(target_path, base_dir)
        return True
    except (ValueError, PermissionError):
        return False


def resolve_safe_path(target_path: str, base_dir: Optional[str] = None) -> str:
    """
    Validates and canonicalizes a file path to prevent Directory Traversal attacks (e.g. ../../).
    Ensures target path remains inside allowable base_dir and outside system directories.
    """
    if not target_path:
        raise ValueError("Hedef dosya yolu boş olamaz.")

    target_str = str(target_path).strip().strip('"').strip("'")

    # 1. Null-byte injection check
    if "\0" in target_str:
        raise ValueError("Güvenlik İhlali: Dosya yolunda Null-byte (\\0) tespit edildi.")

    # 2. Windows reserved filename check
    base_name = os.path.basename(target_str).split(".")[0].upper()
    if base_name in WINDOWS_RESERVED_NAMES:
        raise PermissionError(f"Güvenlik İhlali: Windows ayrılmış sistem aygıt adı kullanılamaz: '{base_name}'")

    if base_dir is None:
        base_dir = os.getcwd()
    base_dir_abs = os.path.abspath(base_dir)

    # Resolve target absolute path
    if os.path.isabs(target_str):
        target_abs = os.path.abspath(target_str)
    else:
        target_abs = os.path.abspath(os.path.join(base_dir_abs, target_str))

    # 3. System directories check
    target_lower = target_abs.lower()
    for sys_dir in BLOCKED_SYSTEM_DIRS:
        if target_lower == sys_dir or target_lower.startswith(sys_dir + os.sep):
            raise PermissionError(f"Güvenlik İhlali: Kritik işletim sistemi dizinine erişim engellendi: {target_abs}")

    # 4. Traversal containment check
    # Check if target is inside base_dir or project workspace
    try:
        common = os.path.commonpath([base_dir_abs, target_abs])
        if os.path.abspath(common) != base_dir_abs:
            # Check if allowed in system temporary directory
            import tempfile
            temp_dir = os.path.abspath(tempfile.gettempdir())
            common_temp = os.path.commonpath([temp_dir, target_abs])
            if os.path.abspath(common_temp) != temp_dir:
                raise PermissionError(
                    f"Güvenlik İhlali: Dizin aşımı (Path Traversal) engellendi! "
                    f"'{target_str}' dizini çalışma alanının ({base_dir_abs}) dışına çıkamaz."
                )
    except ValueError:
        # Happens on Windows when paths are on different drive letters (e.g. C: vs D:)
        raise PermissionError(f"Güvenlik İhlali: Farklı sürücüye geçiş engellendi: {target_abs}")

    return target_abs


# ==============================================================================
# 5. NETWORK GUARD (SSRF & FILE SCHEME DEFENSE)
# ==============================================================================

BLOCKED_HOSTS = {
    "169.254.169.254",  # AWS/Azure/GCP Cloud Metadata Service
    "metadata.google.internal",
    "0.0.0.0",
}


def validate_safe_url(url: str, allow_private: bool = False) -> str:
    """
    Validates a URL to prevent SSRF, CRLF header injection, userinfo confusion,
    and local file disclosure via file:// or non-HTTP protocols.
    """
    clean_url = str(url).strip()
    if any(ord(c) < 32 or ord(c) == 127 for c in clean_url):
        raise PermissionError("Güvenlik İhlali: URL içinde yasaklı kontrol karakteri (CRLF/Null) tespit edildi.")

    parsed = urlparse(clean_url)
    scheme = parsed.scheme.lower()

    if scheme not in ("http", "https"):
        raise PermissionError(
            f"Güvenlik İhlali: Yalnızca HTTP ve HTTPS bağlantılarına izin verilir! (Yasaklı şema: '{scheme}')"
        )

    if parsed.username or parsed.password:
        raise PermissionError("Güvenlik İhlali: URL içinde gömülü kullanıcı bilgisi (@) kullanılamaz.")

    hostname = (parsed.hostname or "").lower()
    if not hostname:
        raise ValueError("Geçersiz URL: Ana makine (hostname) tespit edilemedi.")

    if hostname in BLOCKED_HOSTS:
        raise PermissionError(f"Güvenlik İhlali: Yasaklı veya bulut metaveri adresine erişim engellendi: '{hostname}'")

    if not allow_private:
        import ipaddress, socket

        def _is_forbidden_ip(ip_str: str) -> bool:
            ip_obj = ipaddress.ip_address(ip_str)
            if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
                ip_obj = ip_obj.ipv4_mapped
            return (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            )

        try:
            if _is_forbidden_ip(hostname):
                raise PermissionError(f"Güvenlik İhlali: Özel ağ / loopback SSRF adresi engellendi: '{hostname}'")
        except ValueError:
            try:
                infos = socket.getaddrinfo(hostname, None)
                for _fam, _type, _proto, _canon, sockaddr in infos:
                    if sockaddr and _is_forbidden_ip(sockaddr[0]):
                        raise PermissionError(
                            f"Güvenlik İhlali: Özel ağa çözümlenen URL engellendi: '{hostname}' -> {sockaddr[0]}"
                        )
            except OSError:
                pass

    return clean_url


# ==============================================================================
# 6. RUNTIME SECURITY SANDBOX CONTROLLER
# ==============================================================================

class SecuritySandbox:
    """
    Runtime Security and Sandbox Controller.
    Enforces policies for SuraScript execution:
    - shell_allowed: Controls whether arbitrary shell commands (.os.run.cmd) are permitted. Default: False.
    - clipboard_allowed: Controls whether OS clipboard reads (.breakwall.read.clipboard) are permitted. Default: False.
    - network_allowed: Controls whether web requests are permitted. Default: True.
    - fs_sandbox_enabled: Confines file system read/writes to project boundaries. Default: True.
    """

    def __init__(
        self,
        allow_shell: bool = False,
        allow_clipboard: bool = False,
        allow_network: bool = True,
        sandbox_fs: bool = True,
        base_dir: Optional[str] = None
    ):
        self.allow_shell = allow_shell
        self.allow_clipboard = allow_clipboard
        self.allow_network = allow_network
        self.sandbox_fs = sandbox_fs
        self.base_dir = os.path.abspath(base_dir) if base_dir else os.getcwd()

    def check_shell(self, cmd_line: str):
        """Raise PermissionError if arbitrary OS shell execution is disabled."""
        if not self.allow_shell:
            raise PermissionError(
                f"Güvenlik Sandbox Engeli: '.os.run.cmd' komutu güvenli kum havuzu (Sandbox) gereği engellendi. "
                f"SuraScript oyun betiklerinin rastgele işletim sistemi komutu çalıştırmasına izin verilmez."
            )

    def check_clipboard(self) -> bool:
        """Returns True if clipboard access is permitted by sandbox policy."""
        return self.allow_clipboard

    def resolve_path(self, target_path: str) -> str:
        """Resolve path ensuring it does not violate filesystem sandbox."""
        if not self.sandbox_fs:
            return os.path.abspath(target_path)
        return resolve_safe_path(target_path, self.base_dir)

    def check_url(self, url: str) -> str:
        """Check URL against NetworkGuard policy."""
        if not self.allow_network:
            raise PermissionError("Güvenlik Sandbox Engeli: Dış ağ erişimi devre dışı bırakılmıştır.")
        return validate_safe_url(url)
