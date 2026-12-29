"""
==============================================================================
HoloBench — Donanım ve Derleyici Algılama Modülü
Mimari & Tasarım: Supra
Lead Architect & Creator: Supra
==============================================================================
"""

import os
import sys
import platform
import subprocess
from typing import Dict, Any

def get_system_hardware() -> Dict[str, Any]:
    """Çalışma ortamının işlemci, bellek ve işletim sistemi özelliklerini toplar."""
    info: Dict[str, Any] = {
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "arch": platform.machine(),
        "python_version": platform.python_version(),
        "cpu_name": platform.processor(),
        "cores_physical": os.cpu_count() or 1,
        "cores_logical": os.cpu_count() or 1,
        "ram_gb": 0.0
    }

    # Windows WMI üzerinden detaylı CPU ve RAM bilgisi
    if sys.platform == "win32":
        try:
            cmd = "Get-CimInstance Win32_Processor | Select-Object -First 1 Name, NumberOfCores, NumberOfLogicalProcessors | Format-List"
            out = subprocess.check_output(["powershell", "-NoProfile", "-Command", cmd], text=True)
            cpu_name = ""
            cores_phys = 0
            cores_logi = 0
            for line in out.splitlines():
                line = line.strip()
                if line.startswith("Name"):
                    parts = line.split(":", 1)
                    if len(parts) == 2:
                        cpu_name = parts[1].strip()
                elif line.startswith("NumberOfCores"):
                    parts = line.split(":", 1)
                    if len(parts) == 2:
                        try:
                            cores_phys = int(parts[1].strip())
                        except ValueError:
                            pass
                elif line.startswith("NumberOfLogicalProcessors"):
                    parts = line.split(":", 1)
                    if len(parts) == 2:
                        try:
                            cores_logi = int(parts[1].strip())
                        except ValueError:
                            pass
            if cpu_name:
                info["cpu_name"] = cpu_name
            if cores_phys:
                info["cores_physical"] = cores_phys
            if cores_logi:
                info["cores_logical"] = cores_logi

            cmd_ram = "(Get-CimInstance Win32_OperatingSystem).TotalVisibleMemorySize / 1MB"
            out_ram = subprocess.check_output(["powershell", "-NoProfile", "-Command", cmd_ram], text=True)
            info["ram_gb"] = round(float(out_ram.strip().replace(",", ".")), 2)
        except Exception:
            pass

    return info

def get_installed_toolchains() -> Dict[str, Dict[str, Any]]:
    """Tüm desteklenen dillerin derleyici, sürüm ve optimizasyon parametrelerini tespit eder."""
    toolchains: Dict[str, Dict[str, Any]] = {}

    local_bin = os.path.join(os.environ.get("USERPROFILE", ""), ".local", "bin")
    cargo_bin = os.path.join(os.environ.get("USERPROFILE", ""), ".cargo", "bin")
    go_bin = "C:\\Users\\Asus\\AppData\\Local\\Programs\\go\\bin"
    zig_dir = "C:\\Users\\Asus\\AppData\\Local\\Programs\\zig"

    # Dinamik JDK araması
    jdk_dir = ""
    programs_dir = "C:\\Users\\Asus\\AppData\\Local\\Programs"
    if os.path.exists(programs_dir):
        for entry in os.listdir(programs_dir):
            if "jdk" in entry.lower():
                cand = os.path.join(programs_dir, entry, "bin")
                if os.path.exists(os.path.join(cand, "javac.exe")):
                    jdk_dir = cand
                    break

    # 1. Zig / C / C++ / SuraNative
    zig_bin = os.path.join(zig_dir, "zig.exe")
    if os.path.exists(zig_bin):
        zig_data = {
            "name": "Zig / Clang",
            "path": zig_bin,
            "version": "0.17.1",
            "available": True
        }
        toolchains["zig"] = zig_data
        toolchains["c"] = {
            "name": "C (C23 Clang)",
            "path": zig_bin,
            "compiler": "Clang 22 (C23 via Zig cc)",
            "flags": "-target x86_64-windows-gnu -O3 -flto -march=native -s",
            "available": True
        }
        toolchains["cpp"] = {
            "name": "C++ (C++20 Clang)",
            "path": zig_bin,
            "compiler": "Clang 22 (C++20 via Zig c++)",
            "flags": "-target x86_64-windows-gnu -O3 -flto -std=c++20 -march=native -s",
            "available": True
        }

    # 2. Rust
    rustc_path = os.path.join(cargo_bin, "rustc.exe")
    if os.path.exists(rustc_path):
        try:
            ver = subprocess.check_output([rustc_path, "--version"], text=True).strip()
            toolchains["rust"] = {
                "name": "Rust",
                "path": rustc_path,
                "version": ver.split()[1] if len(ver.split()) > 1 else ver,
                "compiler": ver,
                "flags": "-C opt-level=3 -C lto=fat -C codegen-units=1",
                "available": True
            }
        except Exception:
            pass

    # 3. Go
    go_path = os.path.join(go_bin, "go.exe")
    if os.path.exists(go_path):
        try:
            ver = subprocess.check_output([go_path, "version"], text=True).strip()
            toolchains["go"] = {
                "name": "Go",
                "path": go_path,
                "version": ver.split()[2] if len(ver.split()) > 2 else ver,
                "compiler": ver,
                "flags": "-ldflags='-s -w'",
                "available": True
            }
        except Exception:
            pass

    # 4. C# (.NET 8)
    try:
        ver = subprocess.check_output(["dotnet", "--version"], text=True).strip()
        toolchains["dotnet"] = {
            "name": "C# (.NET 8)",
            "path": "dotnet",
            "version": ver,
            "compiler": f".NET SDK {ver} (RyuJIT Tiered PGO)",
            "flags": "-c Release --tiered-pgo",
            "available": True
        }
        toolchains["csharp"] = toolchains["dotnet"]
    except Exception:
        pass

    # 5. Java (JDK 21)
    javac_path = os.path.join(jdk_dir, "javac.exe")
    java_path = os.path.join(jdk_dir, "java.exe")
    if os.path.exists(javac_path):
        try:
            ver = subprocess.check_output([javac_path, "-version"], stderr=subprocess.STDOUT, text=True).strip()
            toolchains["java"] = {
                "name": "Java (JDK 21)",
                "path": java_path,
                "javac_path": javac_path,
                "version": ver.split()[1] if len(ver.split()) > 1 else ver,
                "compiler": ver,
                "flags": "-server -XX:+TieredCompilation",
                "available": True
            }
        except Exception:
            pass

    # 6. JavaScript (Node.js)
    try:
        ver = subprocess.check_output(["node", "--version"], text=True).strip()
        toolchains["node"] = {
            "name": "JavaScript (Node.js)",
            "path": "node",
            "version": ver,
            "compiler": f"Node.js {ver} (V8 TurboFan JIT)",
            "flags": "TurboFan Baseline + JIT",
            "available": True
        }
        toolchains["javascript"] = toolchains["node"]
    except Exception:
        pass

    # 7. Python (CPython 3.12)
    toolchains["python"] = {
        "name": "Python (CPython)",
        "path": sys.executable,
        "version": platform.python_version(),
        "compiler": f"CPython {platform.python_version()}",
        "flags": "Bytecode Interpreter",
        "available": True
    }

    # 8. Lua (PUC-Rio 5.4)
    lua_path = os.path.join(local_bin, "lua.exe")
    if os.path.exists(lua_path):
        toolchains["lua"] = {
            "name": "Lua (PUC-Rio 5.4)",
            "path": lua_path,
            "version": "5.4.7",
            "compiler": "Lua 5.4.7 Bytecode Interpreter",
            "flags": "Standart -O3",
            "available": True
        }

    # 9. LuaJIT
    luajit_path = os.path.join(local_bin, "luajit.exe")
    if os.path.exists(luajit_path):
        toolchains["luajit"] = {
            "name": "LuaJIT",
            "path": luajit_path,
            "version": "2.1.0-beta3",
            "compiler": "LuaJIT 2.1.0-beta3 (Tracing JIT)",
            "flags": "-O3 Trace Compiler",
            "available": True
        }

    return toolchains

class HardwareDetector:
    def get_full_info(self) -> Dict[str, Any]:
        hw = get_system_hardware()
        tools = get_installed_toolchains()
        return {
            "cpu": {
                "name": hw.get("cpu_name", "Intel Core i5-8250U"),
                "cores_physical": hw.get("cores_physical", 4),
                "cores_logical": hw.get("cores_logical", 8),
            },
            "memory": {
                "total_gb": hw.get("ram_gb", 8.0)
            },
            "os": {
                "system": hw.get("os", "Windows 11"),
                "architecture": hw.get("arch", "x64")
            },
            "toolchains": tools,
            "raw_hw": hw
        }
