"""
==============================================================================
HoloBench — SuraScript Bağımsız & Bilimsel Benchmark Suite
Lead Architect & Creator: Supra
Mimari & Tasarım: Supra
==============================================================================
"""

import sys
import os
from pathlib import Path

# Package root definition
HOLOBENCH_DIR = Path(__file__).resolve().parent
RUNNER_DIR = HOLOBENCH_DIR / "runner"

if str(RUNNER_DIR) not in sys.path:
    sys.path.insert(0, str(RUNNER_DIR))

from surascript.holobench.runner.holobench import HoloBenchEngine, main as run_holobench_cli
from surascript.holobench.runner.hardware_info import HardwareDetector, get_system_hardware, get_installed_toolchains
from surascript.holobench.runner.process_monitor import ProcessMonitor, run_monitored_process
from surascript.holobench.runner.reporter import Reporter

__all__ = [
    "HoloBenchEngine",
    "run_holobench_cli",
    "HardwareDetector",
    "get_system_hardware",
    "get_installed_toolchains",
    "ProcessMonitor",
    "run_monitored_process",
    "Reporter",
    "HOLOBENCH_DIR"
]
