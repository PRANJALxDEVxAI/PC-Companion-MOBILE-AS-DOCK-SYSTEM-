"""
Task-manager style process list: groups processes by name (like Windows
Task Manager does for chrome.exe etc.) and reports CPU % and RAM.
"""

import os

import psutil

# Never allow ending these from the phone - killing them crashes/locks Windows
PROTECTED = {
    "system", "system idle process", "idle", "registry", "smss.exe",
    "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe", "lsass.exe",
    "svchost.exe", "fontdrvhost.exe", "dwm.exe", "memory compression",
    "secure system", "lsaiso.exe", "explorer.exe",
}

try:
    _OWN_NAME = psutil.Process(os.getpid()).name().lower()
except psutil.Error:
    _OWN_NAME = ""

_CPU_COUNT = psutil.cpu_count() or 1


def _is_protected(name: str) -> bool:
    lower = name.lower()
    return lower in PROTECTED or lower == _OWN_NAME


def get_processes(limit: int = 60):
    """
    Return the top process groups. psutil.process_iter() caches Process
    objects between calls, so cpu_percent() measures usage since the
    previous call (the first call returns 0 for every process).
    """
    groups = {}
    for proc in psutil.process_iter(["name", "memory_info"]):
        if proc.pid == 0:
            continue  # System Idle Process - its "CPU" is free CPU
        try:
            cpu = proc.cpu_percent(interval=None) / _CPU_COUNT
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

        name = proc.info.get("name") or f"pid {proc.pid}"
        mem = proc.info.get("memory_info")
        ram_mb = mem.rss / (1024 ** 2) if mem else 0.0

        group = groups.setdefault(name, {"name": name, "cpu": 0.0, "ram_mb": 0.0, "count": 0})
        group["cpu"] += cpu
        group["ram_mb"] += ram_mb
        group["count"] += 1

    result = []
    for group in groups.values():
        group["cpu"] = round(group["cpu"], 1)
        group["ram_mb"] = round(group["ram_mb"], 1)
        group["protected"] = _is_protected(group["name"])
        result.append(group)

    # Keep the busiest processes by CPU and by RAM so either sort is useful
    by_cpu = sorted(result, key=lambda g: g["cpu"], reverse=True)[:limit]
    by_ram = sorted(result, key=lambda g: g["ram_mb"], reverse=True)[:limit]
    merged = {g["name"]: g for g in by_cpu + by_ram}
    return {"count": sum(g["count"] for g in result), "groups": list(merged.values())}


def end_process_group(name: str) -> dict:
    """Terminate every process with this name (like 'End task')."""
    if _is_protected(name):
        raise PermissionError(f"{name} is a protected system process")

    targets = []
    for proc in psutil.process_iter(["name"]):
        if proc.info.get("name") == name:
            targets.append(proc)

    if not targets:
        raise LookupError(f"No running process named {name}")

    denied = 0
    for proc in targets:
        try:
            proc.terminate()
        except psutil.AccessDenied:
            denied += 1
        except psutil.NoSuchProcess:
            pass

    _, alive = psutil.wait_procs(targets, timeout=3)
    for proc in alive:
        try:
            proc.kill()
        except psutil.Error:
            pass

    return {"name": name, "ended": len(targets) - denied, "denied": denied}
