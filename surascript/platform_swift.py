"""
Official Swift 6.x Compatibility Layer for SuraScript Studio & Cross-Platform Deployment.
Handles:
  - Runtime detection & audit of local Swift toolchain (Windows / macOS / Linux)
  - Generating spec-compliant SwiftPM 6.0 packages from SuraScript (.ss / .sproj / .sart)
  - Cross-platform pure-Swift SuraRuntimeCore interpreter (supporting Windows, macOS, Linux, Android)
  - Apple SwiftUI (@main App) + SpriteKit (2D) / RealityKit (3D) project sources (no deprecated SceneKit)
  - C ABI bridge (@_cdecl) & SuraNative header modulemap
  - Real `swift build`, `swift test`, and compiled binary execution when Swift toolchain is installed
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple


# ==============================================================================
# TOOLCHAIN & PLATFORM DETECTION
# ==============================================================================
def find_swift_executable() -> Optional[str]:
    """Locate the `swift` compiler/driver executable without inventing paths."""
    found = shutil.which("swift")
    if found and os.path.isfile(found):
        return found
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA", "")
        toolchains_dir = os.path.join(local_app, "Programs", "Swift", "Toolchains")
        if os.path.isdir(toolchains_dir):
            try:
                for entry in sorted(os.listdir(toolchains_dir), reverse=True):
                    cand = os.path.join(toolchains_dir, entry, "usr", "bin", "swift.exe")
                    if os.path.isfile(cand):
                        return cand
            except OSError:
                pass
    elif sys.platform == "darwin":
        for cand in ("/usr/bin/swift", "/Library/Developer/Toolchains/swift-latest.xctoolchain/usr/bin/swift"):
            if os.path.isfile(cand):
                return cand
    else:
        for cand in ("/usr/bin/swift", "/usr/local/bin/swift"):
            if os.path.isfile(cand):
                return cand
    return None


def _parse_swift_version_output(raw: str) -> Dict[str, str]:
    version = ""
    target = ""
    for line in (raw or "").splitlines():
        s = line.strip()
        m_ver = re.search(r"Swift version\s+([0-9]+\.[0-9]+(?:\.[0-9]+)?[^\s]*)", s)
        if m_ver and not version:
            version = m_ver.group(1)
        if s.lower().startswith("target:"):
            target = s.split(":", 1)[1].strip()
    return {"version": version, "target_triple": target}


def get_swift_support_report() -> Dict[str, Any]:
    """
    Audits host readiness for Swift 6 compilation, SwiftPM packaging, and Apple deployment.
    Honesty rule: Never claims iOS/macOS SwiftUI compilation is available on non-macOS hosts.
    """
    swift_exe = find_swift_executable()
    swiftc_exe = shutil.which("swiftc")
    if not swiftc_exe and swift_exe:
        cand_swiftc = os.path.join(os.path.dirname(swift_exe), "swiftc.exe" if sys.platform == "win32" else "swiftc")
        if os.path.isfile(cand_swiftc):
            swiftc_exe = cand_swiftc

    xcodebuild_exe = shutil.which("xcodebuild") if sys.platform == "darwin" else None

    version = ""
    target_triple = ""
    version_raw = ""
    if swift_exe:
        try:
            proc = subprocess.run(
                [swift_exe, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                encoding="utf-8",
                errors="replace",
            )
            version_raw = (proc.stdout or proc.stderr or "").strip()
            parsed = _parse_swift_version_output(version_raw)
            version = parsed["version"]
            target_triple = parsed["target_triple"]
        except Exception as exc:
            version_raw = str(exc)

    # Probe native C stdlib / SDK headers required by `swift build`
    windows_sdk_ready = True
    android_sdk_dir: Optional[str] = None
    if sys.platform == "win32":
        has_include_env = bool(os.environ.get("INCLUDE", "").strip())
        wk_inc = r"C:\Program Files (x86)\Windows Kits\10\Include"
        has_wk = os.path.isdir(wk_inc) and bool(os.listdir(wk_inc))
        windows_sdk_ready = has_include_env or has_wk
        if swift_exe:
            cand_and = os.path.abspath(
                os.path.join(os.path.dirname(swift_exe), "..", "..", "..", "..", "Platforms", version or "6.4.3", "Android.platform")
            )
            if os.path.isdir(cand_and):
                android_sdk_dir = cand_and

    host_apple = sys.platform == "darwin"
    can_compile_host = bool(swift_exe) and (windows_sdk_ready if sys.platform == "win32" else True)
    can_compile_apple_ui = bool(host_apple and (xcodebuild_exe or swift_exe))

    limitations: List[str] = []
    if not swift_exe:
        limitations.append("Yerel sistemde `swift` araç zinciri (Swift 6.x) bulunamadı.")
    elif sys.platform == "win32" and not windows_sdk_ready:
        limitations.append(
            "Windows SDK / Visual Studio C++ Build Tools (ucrt/stdlib.h) bulunamadı; "
            "`swiftc -parse` sözdizimi doğrulaması ve SwiftPM/Apple dışa aktarımı çalışır, "
            "ancak `swift build` ile EXE derlemek için Desktop C++ Windows SDK kurulmalıdır."
        )
    if not host_apple:
        limitations.append(
            "SwiftUI, SpriteKit ve RealityKit ikili derlemesi macOS + Xcode gerektirir; "
            "Windows/Linux üzerinde Apple kaynak kodları ve çapraz platform SwiftPM paketi üretilir."
        )

    return {
        "platform": sys.platform,
        "swift_available": bool(swift_exe),
        "swift_executable": swift_exe,
        "swiftc_executable": swiftc_exe,
        "swift_version": version,
        "target_triple": target_triple,
        "version_raw": version_raw,
        "swiftpm_available": bool(swift_exe),
        "syntax_check_available": bool(swiftc_exe),
        "windows_sdk_ready": windows_sdk_ready,
        "android_swift_platform": android_sdk_dir,
        "xcodebuild_available": bool(xcodebuild_exe),
        "can_compile_host_native": can_compile_host,
        "can_compile_apple_frameworks": can_compile_apple_ui,
        "recommended_apple_2d_framework": "SpriteKit + Metal",
        "recommended_apple_3d_framework": "RealityKit + Metal (SceneKit deprecated)",
        "swift_tools_version": "6.0",
        "limitations": limitations,
    }


# ==============================================================================
# SURASCRIPT PROJECT ANALYSIS & SWIFT CODE GENERATION
# ==============================================================================
def _sanitize_swift_identifier(raw: str, fallback: str = "SuraGame") -> str:
    tr_map = str.maketrans({
        "ç": "c", "Ç": "C", "ğ": "g", "Ğ": "G",
        "ı": "i", "I": "I", "İ": "I", "ö": "o", "Ö": "O",
        "ş": "s", "Ş": "S", "ü": "u", "Ü": "U",
    })
    cleaned = re.sub(r"[^A-Za-z0-9_]", "", (raw or "").translate(tr_map))
    if not cleaned or cleaned[0].isdigit():
        cleaned = fallback + cleaned
    return cleaned


def _swift_string_literal(val: str) -> str:
    escaped = (
        val.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", "")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def _read_script_text_safe(path: str) -> str:
    try:
        from surascript.engine.file_registry import read_sura_script_text
        return read_sura_script_text(path)
    except Exception:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()


def analyze_sura_target(
    script_or_project_path: str,
    app_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Inspect a .ss file or SuraScript project folder and resolve mode (2D/3D), scripts, and SART trees."""
    target = os.path.abspath(script_or_project_path)
    if not os.path.exists(target):
        raise FileNotFoundError(f"Hedef bulunamadı: {target}")

    if os.path.isdir(target):
        project_dir = target
        main_ss = os.path.join(project_dir, "main.ss")
        proj_meta: Dict[str, Any] = {}
        pjson = os.path.join(project_dir, "project.json")
        if os.path.isfile(pjson):
            try:
                with open(pjson, "r", encoding="utf-8") as f:
                    proj_meta = json.load(f)
                cand_ms = proj_meta.get("main_script")
                if cand_ms and os.path.isfile(os.path.join(project_dir, cand_ms)):
                    main_ss = os.path.join(project_dir, cand_ms)
            except Exception:
                pass
        if not os.path.isfile(main_ss):
            for fn in sorted(os.listdir(project_dir)):
                if fn.endswith(".ss"):
                    main_ss = os.path.join(project_dir, fn)
                    break
        raw_name = app_name or proj_meta.get("title") or proj_meta.get("name") or os.path.basename(project_dir)
    else:
        main_ss = target
        project_dir = os.path.dirname(target)
        proj_meta = {}
        raw_name = app_name or os.path.splitext(os.path.basename(target))[0]

    script_text = _read_script_text_safe(main_ss) if os.path.isfile(main_ss) else ""
    lines = [ln.strip() for ln in script_text.splitlines()]
    non_empty_lines = [ln for ln in lines if ln and not ln.startswith("//") and not ln.startswith("#")]

    # Mode detection (2D vs 3D)
    lower_src = script_text.lower()
    engine_mode = str(proj_meta.get("engine_mode", "") or "").lower()
    if engine_mode not in ("2d", "3d"):
        if ".suragl." in lower_src or "suragl:" in lower_src or ".world3d." in lower_src or "model.load" in lower_src:
            engine_mode = "3d"
        else:
            engine_mode = "2d"

    # Discover .sart files
    sart_names: List[str] = []
    for root_dir, _dirs, files in os.walk(project_dir):
        for fn in sorted(files):
            if fn.endswith(".sart"):
                sart_names.append(os.path.splitext(fn)[0])

    safe_name = _sanitize_swift_identifier(raw_name, fallback="SuraGame")
    return {
        "app_name": safe_name,
        "display_name": raw_name or safe_name,
        "project_dir": project_dir,
        "main_script": main_ss if os.path.isfile(main_ss) else "",
        "engine_mode": engine_mode,
        "script_lines": non_empty_lines,
        "sart_names": sart_names,
        "project_meta": proj_meta,
    }


def _render_package_swift(pkg_name: str, exe_target: str, include_c_bridge: bool = True) -> str:
    c_target_decl = ""
    c_dep = ""
    if include_c_bridge:
        c_target_decl = (
            '        .target(\n'
            '            name: "SuraNativeC",\n'
            '            publicHeadersPath: "include"\n'
            '        ),\n'
        )
        c_dep = '"SuraNativeC"'
    return f'''// swift-tools-version:6.0
import PackageDescription

let package = Package(
    name: {_swift_string_literal(pkg_name)},
    platforms: [
        .macOS(.v13),
        .iOS(.v16),
    ],
    products: [
        .library(
            name: "SuraRuntimeCore",
            targets: ["SuraRuntimeCore"]
        ),
        .executable(
            name: {_swift_string_literal(exe_target)},
            targets: [{_swift_string_literal(exe_target)}]
        ),
    ],
    targets: [
{c_target_decl}        .target(
            name: "SuraRuntimeCore",
            dependencies: [{c_dep}]
        ),
        .executableTarget(
            name: {_swift_string_literal(exe_target)},
            dependencies: ["SuraRuntimeCore"]
        ),
        .testTarget(
            name: "SuraRuntimeCoreTests",
            dependencies: ["SuraRuntimeCore"]
        ),
    ]
)
'''


def _render_sura_runtime_swift(info: Dict[str, Any], has_c_bridge: bool) -> str:
    sart_array = ", ".join(_swift_string_literal(s) for s in info["sart_names"])
    script_array = ",\n        ".join(_swift_string_literal(ln) for ln in info["script_lines"])
    if not script_array:
        script_array = _swift_string_literal('.app.window.title/"SuraSwift"')
    c_import = "#if canImport(SuraNativeC)\nimport SuraNativeC\n#endif\n" if has_c_bridge else ""

    return f'''import Foundation
{c_import}
public enum SuraEngineMode: String, Codable, Sendable {{
    case mode2D = "2d"
    case mode3D = "3d"
}}

public struct SuraProjectManifest: Codable, Sendable {{
    public let appName: String
    public let displayName: String
    public let engineMode: SuraEngineMode
    public let sartBehaviors: [String]
    public let swiftRuntimeVersion: String

    public init(
        appName: String,
        displayName: String,
        engineMode: SuraEngineMode,
        sartBehaviors: [String],
        swiftRuntimeVersion: String = "6.0-SuraBridge"
    ) {{
        self.appName = appName
        self.displayName = displayName
        self.engineMode = engineMode
        self.sartBehaviors = sartBehaviors
        self.swiftRuntimeVersion = swiftRuntimeVersion
    }}

    public static func defaultManifest() -> SuraProjectManifest {{
        SuraProjectManifest(
            appName: {_swift_string_literal(info["app_name"])},
            displayName: {_swift_string_literal(info["display_name"])},
            engineMode: SuraEngineMode(rawValue: {_swift_string_literal(info["engine_mode"])}) ?? .mode2D,
            sartBehaviors: [{sart_array}]
        )
    }}
}}

public enum SuraValue: Equatable, Sendable {{
    case number(Double)
    case text(String)

    public var asString: String {{
        switch self {{
        case .number(let n):
            if n.rounded() == n && abs(n) < 1e12 {{
                return String(Int64(n))
            }}
            return String(n)
        case .text(let s):
            return s
        }}
    }}

    public var asDouble: Double {{
        switch self {{
        case .number(let n):
            return n
        case .text(let s):
            return Double(s) ?? 0.0
        }}
    }}
}}

public struct SuraExecutionReport: Codable, Sendable {{
    public let hostOS: String
    public let appName: String
    public let engineMode: String
    public let executedSteps: Int
    public let variables: [String: String]
    public let outputs: [String]
    public let sceneEntities: [String]
    public let activeFrameworkHint: String
}}

/// Pure-Swift cross-platform SuraScript interpreter & runtime bridge (Windows / macOS / Linux / Android).
public final class SuraScriptRuntime {{
    public private(set) var variables: [String: SuraValue] = [
        "hp": .number(100),
        "score": .number(0),
        "level": .number(1)
    ]
    public private(set) var outputs: [String] = []
    public private(set) var sceneEntities: [String] = []
    public private(set) var executedSteps: Int = 0
    public let manifest: SuraProjectManifest

    public init(manifest: SuraProjectManifest = .defaultManifest()) {{
        self.manifest = manifest
    }}

    public static var bundledLines: [String] {{
        [
        {script_array}
        ]
    }}

    public static func hostOperatingSystemName() -> String {{
        #if os(Windows)
        return "Windows"
        #elseif os(macOS)
        return "macOS"
        #elseif os(iOS)
        return "iOS"
        #elseif os(Linux)
        return "Linux"
        #elseif os(Android)
        return "Android"
        #else
        return "Unknown"
        #endif
    }}

    private func interpolate(_ text: String) -> String {{
        var res = text
        for (k, v) in variables {{
            res = res.replacingOccurrences(of: "$\\(k)", with: v.asString)
        }}
        return res
    }}

    private func parseNumericArg(_ text: String) -> Double {{
        let cleaned = text.trimmingCharacters(in: CharacterSet(charactersIn: " \\"'"))
        if let v = Double(cleaned) {{ return v }}
        if cleaned.hasPrefix("$"), let sv = variables[String(cleaned.dropFirst())] {{ return sv.asDouble }}
        return 0.0
    }}

    @discardableResult
    public func run(lines: [String] = SuraScriptRuntime.bundledLines, maxSteps: Int = 50000) -> SuraExecutionReport {{
        var labels: [String: Int] = [:]
        for (idx, raw) in lines.enumerated() {{
            let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
            if trimmed.uppercased().hasPrefix("LABEL ") {{
                let lbl = trimmed.dropFirst(6).trimmingCharacters(in: .whitespacesAndNewlines)
                labels[lbl] = idx
            }} else if trimmed.hasPrefix(":") && trimmed.count > 1 && !trimmed.hasPrefix("::") {{
                labels[String(trimmed.dropFirst()).trimmingCharacters(in: .whitespacesAndNewlines)] = idx
            }} else if trimmed.lowercased().hasPrefix(".label/") {{
                labels[String(trimmed.dropFirst(7)).trimmingCharacters(in: .whitespacesAndNewlines)] = idx
            }}
        }}

        var pc = 0
        var callStack: [Int] = []
        executedSteps = 0

        while pc < lines.count && executedSteps < maxSteps {{
            executedSteps += 1
            let line = lines[pc].trimmingCharacters(in: .whitespacesAndNewlines)
            if line.isEmpty || line.hasPrefix("//") || line.hasPrefix("#") || line.uppercased().hasPrefix("LABEL ") || line.lowercased().hasPrefix(".label/") || (line.hasPrefix(":") && !line.hasPrefix("::")) {{
                pc += 1
                continue
            }}

            let upper = line.uppercased()
            if upper == "EXIT" {{
                break
            }} else if upper == "RETURN" {{
                if let retAddr = callStack.popLast() {{
                    pc = retAddr
                    continue
                }}
                break
            }} else if upper.hasPrefix("GOTO ") {{
                let target = String(line.dropFirst(5)).trimmingCharacters(in: CharacterSet(charactersIn: " :"))
                if let dest = labels[target] {{
                    pc = dest + 1
                    continue
                }}
            }} else if upper.hasPrefix("CALL ") {{
                let target = String(line.dropFirst(5)).trimmingCharacters(in: CharacterSet(charactersIn: " :"))
                if let dest = labels[target] {{
                    callStack.append(pc + 1)
                    pc = dest + 1
                    continue
                }}
            }} else if upper.hasPrefix("VAR ") || (line.hasPrefix("$") && line.contains("=")) {{
                let expr = upper.hasPrefix("VAR ") ? String(line.dropFirst(4)) : line
                if let eqIdx = expr.firstIndex(of: "=") {{
                    var name = String(expr[..<eqIdx]).trimmingCharacters(in: .whitespacesAndNewlines)
                    if name.hasPrefix("$") {{ name.removeFirst() }}
                    let rawVal = String(expr[expr.index(after: eqIdx)...]).trimmingCharacters(in: .whitespacesAndNewlines)
                    let unquoted = rawVal.trimmingCharacters(in: CharacterSet(charactersIn: "\\"'"))
                    if let num = Double(unquoted) {{
                        variables[name] = .number(num)
                    }} else {{
                        variables[name] = .text(interpolate(unquoted))
                    }}
                }}
            }} else if !line.hasPrefix(".") && line.contains(":") {{
                let sp = line.split(separator: " ", maxSplits: 1).map {{ String($0) }}
                let head = sp.first?.uppercased() ?? ""
                let argPart = sp.count > 1 ? sp[1] : ""
                let legArgs = argPart.split(separator: ",").map {{ $0.trimmingCharacters(in: CharacterSet(charactersIn: " \\"'")) }}
                if head == "GAMEPLAY:SET_HP" {{
                    variables["hp"] = .number(parseNumericArg(legArgs.first ?? "100"))
                }} else if head == "GAMEPLAY:HEAL" {{
                    let cur = (variables["hp"]?.asDouble ?? 100.0) + parseNumericArg(legArgs.first ?? "0")
                    variables["hp"] = .number(cur)
                }} else if head == "GAMEPLAY:TAKE_DAMAGE" {{
                    let cur = max(0.0, (variables["hp"]?.asDouble ?? 100.0) - parseNumericArg(legArgs.first ?? "0"))
                    variables["hp"] = .number(cur)
                }} else if head == "GAMEPLAY:ADD_GOLD" || head == "GAMEPLAY:ADD_COIN" {{
                    let cur = (variables["score"]?.asDouble ?? 0.0) + parseNumericArg(legArgs.first ?? "0")
                    variables["score"] = .number(cur)
                }} else if head == "GAMEPLAY:LOG" || head == "UI:SHOW_DIALOGUE" {{
                    outputs.append(interpolate(legArgs.joined(separator: ": ")))
                }} else if head.hasPrefix("ENGINE2D:") || head.hasPrefix("SURAGL:") || head.hasPrefix("ASSETS:") || head.hasPrefix("IMAGE:") {{
                    sceneEntities.append(line)
                }} else {{
                    outputs.append("[Legacy] \\(line)")
                }}
            }} else if line.contains(".print/") || line.lowercased().hasPrefix(".ui.text") || line.lowercased().hasPrefix("yazdir ") {{
                let payload: String
                if let slash = line.firstIndex(of: "/") {{
                    payload = String(line[line.index(after: slash)...])
                }} else {{
                    payload = String(line.dropFirst(7))
                }}
                let cleaned = interpolate(payload.trimmingCharacters(in: CharacterSet(charactersIn: " \\"'")))
                outputs.append(cleaned)
            }} else if line.lowercased().hasPrefix(".gameplay.") {{
                let parts = line.split(separator: "/").map {{ String($0) }}
                let cmd = parts.first?.lowercased() ?? ""
                let arg1 = parts.count > 1 ? parseNumericArg(parts[1]) : 0.0
                if cmd.contains("set.hp") {{
                    variables["hp"] = .number(arg1)
                }} else if cmd.contains("heal") {{
                    let cur = (variables["hp"]?.asDouble ?? 100.0) + arg1
                    variables["hp"] = .number(cur)
                }} else if cmd.contains("damage") {{
                    let cur = max(0.0, (variables["hp"]?.asDouble ?? 100.0) - arg1)
                    variables["hp"] = .number(cur)
                }} else if cmd.contains("coin") || cmd.contains("gold") || cmd.contains("score") {{
                    let cur = (variables["score"]?.asDouble ?? 0.0) + arg1
                    variables["score"] = .number(cur)
                }} else if cmd.contains("log") && parts.count > 1 {{
                    outputs.append(interpolate(parts[1].trimmingCharacters(in: CharacterSet(charactersIn: " \\"'"))))
                }} else {{
                    outputs.append("[Gameplay] \\(line)")
                }}
            }} else if line.lowercased().hasPrefix(".engine2d.") || line.lowercased().hasPrefix(".suragl.") || line.lowercased().hasPrefix(".world3d.") {{
                sceneEntities.append(line)
            }} else if line.hasPrefix(".") {{
                outputs.append("[Cmd] \\(line)")
            }}
            pc += 1
        }}

        var strVars: [String: String] = [:]
        for (k, v) in variables {{
            strVars[k] = v.asString
        }}

        let fwHint = manifest.engineMode == .mode3D ? "RealityKit + Metal" : "SpriteKit + Metal"
        return SuraExecutionReport(
            hostOS: SuraScriptRuntime.hostOperatingSystemName(),
            appName: manifest.appName,
            engineMode: manifest.engineMode.rawValue,
            executedSteps: executedSteps,
            variables: strVars,
            outputs: outputs,
            sceneEntities: sceneEntities,
            activeFrameworkHint: fwHint
        )
    }}
}}

@_cdecl("sura_swift_runtime_version")
public func suraSwiftRuntimeVersion() -> Int32 {{
    60403
}}
'''


def _render_main_swift(info: Dict[str, Any]) -> str:
    return f'''import Foundation
import SuraRuntimeCore

let runtime = SuraScriptRuntime()
let report = runtime.run()

if CommandLine.arguments.contains("--json") {{
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
    if let data = try? encoder.encode(report), let text = String(data: data, encoding: .utf8) {{
        print(text)
    }}
}} else {{
    print("[SuraSwift 6.x] Uygulama: \\(report.appName) | Mod: \\(report.engineMode.uppercased()) | Host: \\(report.hostOS)")
    print("[SuraSwift 6.x] Apple Hedef Çerçevesi: \\(report.activeFrameworkHint) | Adım: \\(report.executedSteps)")
    if !runtime.manifest.sartBehaviors.isEmpty {{
        print("[SuraSwift 6.x] SART Davranışları: \\(runtime.manifest.sartBehaviors.joined(separator: ", "))")
    }}
    for line in report.outputs {{
        print("  > \\(line)")
    }}
    print("[SuraSwift 6.x] Durum -> HP: \\(report.variables["hp"] ?? "100"), Score: \\(report.variables["score"] ?? "0")")
}}
'''


def _render_swift_tests(info: Dict[str, Any]) -> str:
    return f'''import XCTest
@testable import SuraRuntimeCore

final class SuraRuntimeCoreTests: XCTestCase {{
    func testManifestAndRuntimeExecution() {{
        let runtime = SuraScriptRuntime()
        let report = runtime.run()
        XCTAssertEqual(report.appName, {_swift_string_literal(info["app_name"])})
        XCTAssertEqual(report.engineMode, {_swift_string_literal(info["engine_mode"])})
        XCTAssertGreaterThanOrEqual(report.executedSteps, 0)
    }}

    func testVariablesAndGameplayCommands() {{
        let runtime = SuraScriptRuntime()
        let report = runtime.run(lines: [
            "VAR hero = SuraHero",
            ".gameplay.heal/25",
            ".gameplay.coin/50",
            ".print/Merhaba $hero"
        ])
        XCTAssertEqual(report.variables["hero"], "SuraHero")
        XCTAssertEqual(report.variables["hp"], "125")
        XCTAssertEqual(report.variables["score"], "50")
        XCTAssertTrue(report.outputs.contains("Merhaba SuraHero"))
    }}
}}
'''


def _render_apple_swiftui_app(info: Dict[str, Any]) -> str:
    app_struct = f"{info['app_name']}AppleApp"
    scene_view = "Sura3DRealityContainerView()" if info["engine_mode"] == "3d" else "Sura2DSpriteContainerView()"
    fw_label = "RealityKit + Metal (3D)" if info["engine_mode"] == "3d" else "SpriteKit + Metal (2D)"
    return f'''#if canImport(SwiftUI)
import SwiftUI
import SuraRuntimeCore

@main
struct {app_struct}: App {{
    @State private var report: SuraExecutionReport = SuraScriptRuntime().run()

    var body: some Scene {{
        WindowGroup({_swift_string_literal(info["display_name"])}) {{
            VStack(spacing: 12) {{
                Text("SuraScript — \\(report.appName)")
                    .font(.headline)
                Text("Motor: {fw_label} | Adım: \\(report.executedSteps)")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                {scene_view}
            }}
            .padding()
        }}
    }}
}}
#endif
'''


def _render_apple_2d_spritekit(info: Dict[str, Any]) -> str:
    return '''#if canImport(SwiftUI) && canImport(SpriteKit)
import SwiftUI
import SpriteKit

final class Sura2DSpriteScene: SKScene {
    override func didMove(to view: SKView) {
        backgroundColor = SKColor(red: 0.08, green: 0.11, blue: 0.16, alpha: 1.0)
        let label = SKLabelNode(text: "SuraScript 2D — SpriteKit + Metal")
        label.fontSize = 18
        label.position = CGPoint(x: size.width / 2.0, y: size.height / 2.0)
        addChild(label)
    }
}

struct Sura2DSpriteContainerView: View {
    private var scene: SKScene {
        let s = Sura2DSpriteScene(size: CGSize(width: 640, height: 360))
        s.scaleMode = .aspectFit
        return s
    }

    var body: some View {
        SpriteView(scene: scene)
            .frame(minWidth: 480, minHeight: 300)
            .clipShape(RoundedRectangle(cornerRadius: 12))
    }
}
#endif
'''


def _render_apple_3d_realitykit(info: Dict[str, Any]) -> str:
    # Uses modern RealityKit ECS (never deprecated SceneKit)
    return '''#if canImport(SwiftUI) && canImport(RealityKit)
import SwiftUI
import RealityKit

@available(macOS 15.0, iOS 18.0, visionOS 1.0, *)
struct Sura3DRealityContainerView: View {
    var body: some View {
        RealityView { content in
            let mesh = MeshResource.generateBox(size: 0.35, cornerRadius: 0.04)
            let material = SimpleMaterial(color: .systemBlue, roughness: 0.25, isMetallic: true)
            let entity = ModelEntity(mesh: mesh, materials: [material])
            content.add(entity)
        }
        .frame(minWidth: 480, minHeight: 300)
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }
}
#endif
'''


def _render_apple_info_plist(info: Dict[str, Any]) -> str:
    bundle_id = f"com.supra.{info['app_name'].lower()}"
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key>
    <string>{info["display_name"]}</string>
    <key>CFBundleIdentifier</key>
    <string>{bundle_id}</string>
    <key>CFBundleVersion</key>
    <string>1.0.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>LSMinimumSystemVersion</key>
    <string>13.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
'''


# ==============================================================================
# SWIFT PACKAGE PACKAGING, COMPILATION & EXECUTION
# ==============================================================================
def verify_swift_syntax(package_dir: str, timeout_sec: int = 30) -> Dict[str, Any]:
    """Run `swiftc -parse` across all generated `.swift` files to verify valid Swift 6 syntax."""
    swift_exe = find_swift_executable()
    swiftc_exe = shutil.which("swiftc")
    if not swiftc_exe and swift_exe:
        cand = os.path.join(os.path.dirname(swift_exe), "swiftc.exe" if sys.platform == "win32" else "swiftc")
        if os.path.isfile(cand):
            swiftc_exe = cand

    swift_files: List[str] = []
    for root_dir, _dirs, files in os.walk(os.path.abspath(package_dir)):
        if ".build" in root_dir.split(os.sep):
            continue
        for fn in sorted(files):
            if fn.endswith(".swift"):
                swift_files.append(os.path.join(root_dir, fn))

    if not swiftc_exe:
        return {
            "success": False,
            "parsed_files": len(swift_files),
            "error": "swiftc bulunamadı.",
            "stdout": "",
            "stderr": "",
        }
    if not swift_files:
        return {"success": False, "parsed_files": 0, "error": "Hiç .swift dosyası bulunamadı.", "stdout": "", "stderr": ""}

    proc = subprocess.run(
        [swiftc_exe, "-parse"] + swift_files,
        cwd=os.path.abspath(package_dir),
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        encoding="utf-8",
        errors="replace",
    )
    return {
        "success": proc.returncode == 0,
        "returncode": proc.returncode,
        "parsed_files": len(swift_files),
        "files": swift_files,
        "stdout": proc.stdout or "",
        "stderr": proc.stderr or "",
    }


def package_swift_project(
    script_or_project_path: str,
    output_dir: Optional[str] = None,
    app_name: Optional[str] = None,
    compile_native: bool = False,
    run_tests: bool = False,
    verify_syntax: bool = True,
) -> Dict[str, Any]:
    """
    Exports a SuraScript (.ss / project directory) into a full Swift 6.0 SwiftPM package
    plus Apple SwiftUI + SpriteKit/RealityKit sources and compiled SART assets.
    """
    info = analyze_sura_target(script_or_project_path, app_name=app_name)
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    out_base = os.path.abspath(output_dir or os.path.join(repo_root, "dist"))
    pkg_dir = os.path.join(out_base, f"{info['app_name']}_SwiftPM")
    if os.path.exists(pkg_dir):
        shutil.rmtree(pkg_dir, ignore_errors=True)

    exe_target = f"{info['app_name']}App"
    core_dir = os.path.join(pkg_dir, "Sources", "SuraRuntimeCore")
    exe_dir = os.path.join(pkg_dir, "Sources", exe_target)
    test_dir = os.path.join(pkg_dir, "Tests", "SuraRuntimeCoreTests")
    apple_dir = os.path.join(pkg_dir, "AppleApp")
    c_inc_dir = os.path.join(pkg_dir, "Sources", "SuraNativeC", "include")
    sart_out = os.path.join(pkg_dir, "Assets", "sart_runtime")

    for d in (core_dir, exe_dir, test_dir, apple_dir):
        os.makedirs(d, exist_ok=True)

    # Include SuraNative C bridge header + modulemap if suranative.h exists
    suranative_h = os.path.join(repo_root, "surascript", "native", "suranative.h")
    has_c_bridge = os.path.isfile(suranative_h)
    if has_c_bridge:
        os.makedirs(c_inc_dir, exist_ok=True)
        shutil.copy2(suranative_h, os.path.join(c_inc_dir, "suranative.h"))
        with open(os.path.join(c_inc_dir, "module.modulemap"), "w", encoding="utf-8", newline="\n") as f:
            f.write('module SuraNativeC {\n    header "suranative.h"\n    export *\n}\n')
        # SwiftPM requires at least one source file inside C target directory
        with open(os.path.join(pkg_dir, "Sources", "SuraNativeC", "shim.c"), "w", encoding="utf-8", newline="\n") as f:
            f.write('#include "suranative.h"\nint sura_swift_c_bridge_ready(void) { return 1; }\n')

    # Package.swift + Core + CLI Executable + XCTests
    files_written: Dict[str, str] = {
        os.path.join(pkg_dir, "Package.swift"): _render_package_swift(info["app_name"], exe_target, include_c_bridge=has_c_bridge),
        os.path.join(core_dir, "SuraRuntime.swift"): _render_sura_runtime_swift(info, has_c_bridge=has_c_bridge),
        os.path.join(exe_dir, "main.swift"): _render_main_swift(info),
        os.path.join(test_dir, "SuraRuntimeCoreTests.swift"): _render_swift_tests(info),
        os.path.join(apple_dir, f"{info['app_name']}App.swift"): _render_apple_swiftui_app(info),
        os.path.join(apple_dir, "Info.plist"): _render_apple_info_plist(info),
    }
    if info["engine_mode"] == "3d":
        files_written[os.path.join(apple_dir, "Sura3DRealityScene.swift")] = _render_apple_3d_realitykit(info)
    else:
        files_written[os.path.join(apple_dir, "Sura2DSpriteScene.swift")] = _render_apple_2d_spritekit(info)

    for fpath, content in files_written.items():
        with open(fpath, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)

    # Compile .sart behavior trees alongside Swift assets if present
    from surascript.engine.sart import SartCompiler
    compiled_sart = SartCompiler.compile_project_sart_files(info["project_dir"], sart_out)

    result: Dict[str, Any] = {
        "package_dir": pkg_dir,
        "package_swift_path": os.path.join(pkg_dir, "Package.swift"),
        "app_name": info["app_name"],
        "exe_target": exe_target,
        "engine_mode": info["engine_mode"],
        "apple_framework": "RealityKit + Metal" if info["engine_mode"] == "3d" else "SpriteKit + Metal",
        "compiled_sart_count": len(compiled_sart),
        "c_bridge_included": has_c_bridge,
        "syntax_valid": None,
        "parsed_files": 0,
        "syntax_errors": "",
        "compiled": False,
        "executable_path": None,
        "build_stdout": "",
        "build_stderr": "",
        "tests_passed": None,
        "test_output": "",
    }

    if verify_syntax:
        syn = verify_swift_syntax(pkg_dir)
        result["syntax_valid"] = syn.get("success")
        result["parsed_files"] = syn.get("parsed_files", 0)
        result["syntax_errors"] = (syn.get("stderr") or syn.get("error") or "").strip()

    if compile_native:
        build_res = build_swift_package(pkg_dir, exe_target=exe_target)
        result["compiled"] = build_res["success"]
        result["executable_path"] = build_res.get("executable_path")
        result["build_stdout"] = build_res.get("stdout", "")
        result["build_stderr"] = build_res.get("stderr", "")

    if run_tests:
        test_res = test_swift_package(pkg_dir)
        result["tests_passed"] = test_res["success"]
        result["test_output"] = (test_res.get("stdout", "") + "\n" + test_res.get("stderr", "")).strip()

    return result


def build_swift_package(
    package_dir: str,
    configuration: str = "debug",
    exe_target: Optional[str] = None,
    timeout_sec: int = 180,
) -> Dict[str, Any]:
    """Run `swift build` on a generated SwiftPM package and return binary location and logs."""
    swift_exe = find_swift_executable()
    if not swift_exe:
        return {"success": False, "error": "Swift araç zinciri (swift.exe / swift) kurulu değil.", "executable_path": None}

    pkg_abs = os.path.abspath(package_dir)
    cmd = [swift_exe, "build", "-c", configuration]
    proc = subprocess.run(
        cmd,
        cwd=pkg_abs,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        encoding="utf-8",
        errors="replace",
    )

    bin_path: Optional[str] = None
    if proc.returncode == 0:
        # Query SwiftPM for exact bin path
        bp = subprocess.run(
            [swift_exe, "build", "-c", configuration, "--show-bin-path"],
            cwd=pkg_abs,
            capture_output=True,
            text=True,
            timeout=30,
            encoding="utf-8",
            errors="replace",
        )
        bin_dir = (bp.stdout or "").strip().splitlines()[-1].strip() if bp.returncode == 0 and bp.stdout.strip() else ""
        if bin_dir and os.path.isdir(bin_dir):
            ext = ".exe" if sys.platform == "win32" else ""
            if exe_target and os.path.isfile(os.path.join(bin_dir, exe_target + ext)):
                bin_path = os.path.join(bin_dir, exe_target + ext)
            else:
                for fn in sorted(os.listdir(bin_dir)):
                    if (sys.platform == "win32" and fn.endswith(".exe")) or (sys.platform != "win32" and os.access(os.path.join(bin_dir, fn), os.X_OK)):
                        bin_path = os.path.join(bin_dir, fn)
                        break

    return {
        "success": proc.returncode == 0,
        "returncode": proc.returncode,
        "executable_path": bin_path,
        "stdout": proc.stdout or "",
        "stderr": proc.stderr or "",
    }


def test_swift_package(package_dir: str, timeout_sec: int = 180) -> Dict[str, Any]:
    """Run `swift test` on a generated SwiftPM package."""
    swift_exe = find_swift_executable()
    if not swift_exe:
        return {"success": False, "error": "Swift araç zinciri kurulu değil."}
    proc = subprocess.run(
        [swift_exe, "test"],
        cwd=os.path.abspath(package_dir),
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        encoding="utf-8",
        errors="replace",
    )
    return {
        "success": proc.returncode == 0,
        "returncode": proc.returncode,
        "stdout": proc.stdout or "",
        "stderr": proc.stderr or "",
    }


def run_swift_executable(executable_path: str, args: Optional[List[str]] = None, timeout_sec: int = 30) -> Dict[str, Any]:
    """Execute a compiled Swift binary cleanly and return stdout/stderr/exit code."""
    exe = os.path.abspath(executable_path)
    if not os.path.isfile(exe):
        raise FileNotFoundError(f"Derlenmiş Swift ikili dosyası bulunamadı: {exe}")
    proc = subprocess.run(
        [exe] + list(args or []),
        cwd=os.path.dirname(exe),
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        encoding="utf-8",
        errors="replace",
    )
    return {
        "success": proc.returncode == 0,
        "returncode": proc.returncode,
        "stdout": proc.stdout or "",
        "stderr": proc.stderr or "",
    }
