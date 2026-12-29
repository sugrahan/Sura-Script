"""
==============================================================================
HoloBench — Bağımsız Benchmark Süreci ve Telemetri İzleyici
Mimari & Tasarım: Supra
Lead Architect & Creator: Supra

Windows Win32 API (psapi.dll, kernel32.dll) üzerinden sıfır-yanlılık (unbiased) ile
çalışma zamanı süresi, kullanıcı/çekirdek CPU süresi ve Peak RSS bellek kullanımını ölçer.
==============================================================================
"""

import os
import sys
import time
import subprocess
import ctypes
from ctypes import wintypes
from typing import Dict, Any, Optional

# Win32 API Tipleri
class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]

class FILETIME(ctypes.Structure):
    _fields_ = [
        ("dwLowDateTime", wintypes.DWORD),
        ("dwHighDateTime", wintypes.DWORD)
    ]

def _filetime_to_seconds(ft: FILETIME) -> float:
    val = (ft.dwHighDateTime << 32) | ft.dwLowDateTime
    return val / 10000000.0

def run_monitored_process(cmd: list, cwd: Optional[str] = None, timeout: float = 60.0) -> Dict[str, Any]:
    """
    Belirtilen komutu bağımsız bir alt süreç olarak çalıştırır ve
    mikrosaniye hassasiyetli süre ile Peak RSS bellek kullanımını kaydeder.
    """
    start_ns = time.perf_counter_ns()
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=cwd
        )
    except Exception as e:
        return {
            "success": False,
            "exit_code": 1,
            "error": f"Süreç başlatılamadı: {e}",
            "elapsed_ms": 0.0,
            "cpu_user_s": 0.0,
            "cpu_kernel_s": 0.0,
            "peak_rss_mb": 0.0,
            "stdout": "",
            "stderr": str(e)
        }

    handle = proc._handle
    peak_rss_bytes = 0

    # Süreç tamamlanana kadar telemetri topla
    while proc.poll() is None:
        try:
            mem_counters = PROCESS_MEMORY_COUNTERS()
            mem_counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
            if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(mem_counters), mem_counters.cb):
                if mem_counters.PeakWorkingSetSize > peak_rss_bytes:
                    peak_rss_bytes = mem_counters.PeakWorkingSetSize
        except Exception:
            pass
        time.sleep(0.001)

    end_ns = time.perf_counter_ns()
    stdout, stderr = proc.communicate()
    exit_code = proc.returncode

    # Süreç bittikten sonra da nihai bellek bilgisini doğrula
    try:
        mem_counters = PROCESS_MEMORY_COUNTERS()
        mem_counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(mem_counters), mem_counters.cb):
            if mem_counters.PeakWorkingSetSize > peak_rss_bytes:
                peak_rss_bytes = mem_counters.PeakWorkingSetSize
    except Exception:
        pass

    # CPU Zamanları
    creation_time = FILETIME()
    exit_time = FILETIME()
    kernel_time = FILETIME()
    user_time = FILETIME()
    u_sec = 0.0
    k_sec = 0.0

    if ctypes.windll.kernel32.GetProcessTimes(
        handle,
        ctypes.byref(creation_time),
        ctypes.byref(exit_time),
        ctypes.byref(kernel_time),
        ctypes.byref(user_time)
    ):
        u_sec = _filetime_to_seconds(user_time)
        k_sec = _filetime_to_seconds(kernel_time)

    wall_ms = (end_ns - start_ns) / 1000000.0
    peak_mb = peak_rss_bytes / (1024.0 * 1024.0)

    checksum_str = ""
    for line in stdout.splitlines():
        if "CHECKSUM:" in line:
            checksum_str = line.split("CHECKSUM:", 1)[1].strip()
            break

    return {
        "success": (exit_code == 0),
        "exit_code": exit_code,
        "elapsed_ms": wall_ms,
        "cpu_user_s": u_sec,
        "cpu_kernel_s": k_sec,
        "peak_rss_mb": round(peak_mb, 2),
        "checksum": checksum_str,
        "stdout": stdout,
        "stderr": stderr
    }

class ProcessMonitor:
    @staticmethod
    def run_monitored(cmd: list, cwd: Optional[str] = None, timeout_sec: float = 60.0) -> Dict[str, Any]:
        res = run_monitored_process(cmd, cwd=cwd, timeout=timeout_sec)
        return {
            "exit_code": res["exit_code"] if res["success"] else 1,
            "wall_time_ms": res["elapsed_ms"],
            "cpu_user_time_ms": res["cpu_user_s"] * 1000.0,
            "cpu_kernel_time_ms": res["cpu_kernel_s"] * 1000.0,
            "peak_rss_mb": res["peak_rss_mb"],
            "stdout": res["stdout"],
            "stderr": res["stderr"]
        }
