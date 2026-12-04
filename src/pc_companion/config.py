from __future__ import annotations

import json
import os
import secrets
from pathlib import Path
from typing import Any


APP_NAME = "PC Companion"
APP_DIR = Path(os.environ.get("APPDATA", ".")) / "PC Companion"
APP_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_PATH = APP_DIR / "config.json"


DEFAULT_CONFIG: dict[str, Any] = {
    "host": "0.0.0.0",
    "port": 8000,
    "access_token": "",
    "lan_only": True,
    "status_cache_ms": 750,
    "websocket_interval_ms": 1000,
    "allow_power_controls": False,
    "allow_task_kill": False,
    "allowed_apps": {
        "Calculator": "calc.exe",
        "Notepad": "notepad.exe",
        "File Explorer": "explorer.exe",
        "Task Manager": "taskmgr.exe"
    }
}


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        cfg = DEFAULT_CONFIG.copy()
        cfg["access_token"] = secrets.token_urlsafe(32)
        save_config(cfg)
        return cfg

    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        saved = json.load(file)

    cfg = DEFAULT_CONFIG.copy()
    cfg.update(saved)

    if not cfg.get("access_token"):
        cfg["access_token"] = secrets.token_urlsafe(32)
        save_config(cfg)

    return cfg


def save_config(config: dict[str, Any]) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as file:
        json.dump(config, file, indent=2)


def get_access_url(local_ip: str | None = None) -> str:
    cfg = load_config()
    host = local_ip or "127.0.0.1"
    return f"http://{host}:{cfg['port']}/dock?token={cfg['access_token']}"