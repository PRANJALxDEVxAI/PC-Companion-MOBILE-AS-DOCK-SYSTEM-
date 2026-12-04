from __future__ import annotations

import time
from functools import lru_cache

import psutil


_last_snapshot: dict | None = None
_last_snapshot_time = 0.0


def bytes_to_gb(value: int | float) -> float:
    return round(float(value) / (1024 ** 3), 2)


def get_top_processes(limit: int = 8) -> list[dict]:
    processes = []

    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
        try:
            info = proc.info
            mem = info.get("memory_info")
            processes.append({
                "pid": info.get("pid"),
                "name": info.get("name") or "Unknown",
                "cpu": round(float(info.get("cpu_percent") or 0), 1),
                "ram_mb": round((mem.rss if mem else 0) / (1024 ** 2), 1)
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    processes.sort(key=lambda item: item["ram_mb"], reverse=True)
    return processes[:limit]


def get_system_snapshot(cache_ms: int = 750) -> dict:
    global _last_snapshot, _last_snapshot_time

    now = time.monotonic()
    if _last_snapshot and (now - _last_snapshot_time) * 1000 < cache_ms:
        return _last_snapshot

    cpu = psutil.cpu_percent(interval=None)
    per_core = psutil.cpu_percent(interval=None, percpu=True)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    net = psutil.net_io_counters()
    battery = psutil.sensors_battery()

    snapshot = {
        "time": int(time.time()),
        "cpu": {
            "percent": round(cpu, 1),
            "per_core": [round(x, 1) for x in per_core]
        },
        "ram": {
            "percent": round(ram.percent, 1),
            "used_gb": bytes_to_gb(ram.used),
            "total_gb": bytes_to_gb(ram.total)
        },
        "disk": {
            "percent": round(disk.percent, 1),
            "used_gb": bytes_to_gb(disk.used),
            "total_gb": bytes_to_gb(disk.total)
        },
        "network": {
            "sent_mb": round(net.bytes_sent / (1024 ** 2), 1),
            "recv_mb": round(net.bytes_recv / (1024 ** 2), 1)
        },
        "battery": None if battery is None else {
            "percent": round(battery.percent, 1),
            "plugged": battery.power_plugged
        },
        "top_processes": get_top_processes()
    }

    _last_snapshot = snapshot
    _last_snapshot_time = now
    return snapshot