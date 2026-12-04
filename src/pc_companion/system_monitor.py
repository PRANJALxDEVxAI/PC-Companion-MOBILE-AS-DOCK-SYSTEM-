import sys
import time

import psutil

_last_net = None  # (time, bytes_sent, bytes_recv) for speed calculation


def cpu_usage():
    return psutil.cpu_percent(interval=None)


def get_cpu_details():
    try:
        freq = psutil.cpu_freq()
        freq_ghz = round(freq.current / 1000, 2) if freq else None
    except Exception:
        freq_ghz = None

    return {
        "cores": psutil.cpu_percent(interval=None, percpu=True),
        "freq_ghz": freq_ghz,
        "logical_cores": psutil.cpu_count(),
    }


def get_ram_usage():
    memory = psutil.virtual_memory()
    return {
        "total_gb": round(memory.total / (1024 ** 3), 2),
        "used_gb": round(memory.used / (1024 ** 3), 2),
        "usage_percent": memory.percent
    }


def get_disk_usage():
    disk = psutil.disk_usage("C:\\" if sys.platform == "win32" else "/")

    return {
        "total_gb": round(disk.total / (1024 ** 3), 2),
        "used_gb": round(disk.used / (1024 ** 3), 2),
        "usage_percent": disk.percent
    }


def get_all_disks():
    disks = []
    for part in psutil.disk_partitions(all=False):
        if "cdrom" in part.opts or not part.fstype:
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            continue
        disks.append({
            "name": part.device.rstrip("\\") if sys.platform == "win32" else part.mountpoint,
            "total_gb": round(usage.total / (1024 ** 3), 1),
            "used_gb": round(usage.used / (1024 ** 3), 1),
            "usage_percent": usage.percent,
        })
    return disks


def get_network_usage():
    global _last_net
    network = psutil.net_io_counters()
    now = time.time()

    up_kbps = down_kbps = 0.0
    if _last_net is not None:
        elapsed = max(now - _last_net[0], 0.001)
        up_kbps = (network.bytes_sent - _last_net[1]) / 1024 / elapsed
        down_kbps = (network.bytes_recv - _last_net[2]) / 1024 / elapsed
    _last_net = (now, network.bytes_sent, network.bytes_recv)

    return {
        "bytes_sent": network.bytes_sent,
        "bytes_recv": network.bytes_recv,
        "up_kbps": round(max(up_kbps, 0), 1),
        "down_kbps": round(max(down_kbps, 0), 1),
    }


def get_battery():
    try:
        battery = psutil.sensors_battery()
    except Exception:
        battery = None
    if battery is None:
        return None
    return {"percent": round(battery.percent), "plugged": battery.power_plugged}


def get_system_stats():
    return {
        "cpu_usage": cpu_usage(),
        "cpu": get_cpu_details(),
        "ram_usage": get_ram_usage(),
        "disk_usage": get_disk_usage(),
        "disks": get_all_disks(),
        "network": get_network_usage(),
        "battery": get_battery(),
        "uptime_s": int(time.time() - psutil.boot_time()),
    }
