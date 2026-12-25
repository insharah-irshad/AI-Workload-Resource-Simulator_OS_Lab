"""Real system stats and stress-ng control. Owner: Aiman."""
import os
import shutil
import subprocess

import psutil

MB = 1024 * 1024
_process: subprocess.Popen | None = None


def _running() -> bool:
    return _process is not None and _process.poll() is None


def get_live_stats() -> dict:
    """Current CPU, RAM, swap and load of the real machine."""
    per_core = psutil.cpu_percent(interval=0.5, percpu=True)
    ram = psutil.virtual_memory()
    return {"cpu_percent": round(sum(per_core) / len(per_core), 1),
            "per_core": per_core,
            "ram_total_mb": ram.total // MB, "ram_used_mb": ram.used // MB,
            "ram_percent": ram.percent,
            "swap_percent": psutil.swap_memory().percent,
            "load_avg": [round(x, 2) for x in os.getloadavg()],
            "stress_running": _running()}


def check_limits(cpu: int, vm: int, vm_mb: int, seconds: int, total_mb: int) -> None:
    """Raise ValueError if a request is unsafe for a shared machine."""
    if not 0 <= cpu <= 4:
        raise ValueError("cpu workers must be 0 to 4")
    if not 0 <= vm <= 2:
        raise ValueError("memory workers must be 0 to 2")
    if cpu == 0 and vm == 0:
        raise ValueError("choose at least one worker")
    if vm and vm_mb < 1:
        raise ValueError("vm_mb must be at least 1")
    if vm * vm_mb > total_mb // 2:
        raise ValueError("memory must be at most 50% of total RAM")
    if not 1 <= seconds <= 60:
        raise ValueError("seconds must be 1 to 60")


def start_stress(cpu: int, vm: int, vm_mb: int, seconds: int) -> dict:
    """Start one stress-ng run that stops by itself."""
    global _process
    if shutil.which("stress-ng") is None:
        return {"available": False, "reason": "stress-ng is not installed"}
    check_limits(cpu, vm, vm_mb, seconds, psutil.virtual_memory().total // MB)
    if _running():
        raise ValueError("a stress test is already running")
    command = ["stress-ng", "--timeout", f"{seconds}s"]
    if cpu:  # "--cpu 0" would mean one worker per core, so leave it out
        command += ["--cpu", str(cpu)]
    if vm:
        command += ["--vm", str(vm), "--vm-bytes", f"{vm_mb}M"]
    _process = subprocess.Popen(command, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
    return {"available": True, "running": True}


def stop_stress() -> dict:
    """Stop the run if there is one. Safe to call any time."""
    global _process
    if _running():
        _process.terminate()
        _process.wait(timeout=5)
    _process = None
    return {"available": True, "running": False}
