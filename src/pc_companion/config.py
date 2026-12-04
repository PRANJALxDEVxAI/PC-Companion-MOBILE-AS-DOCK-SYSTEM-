"""
Settings for PC Companion, stored in a JSON file the user can edit.

Windows: %APPDATA%\\PCCompanion\\config.json
Other:   ~/PCCompanion/config.json

The file is created on first run with a random access code and the
default shortcut list. Edit it (tray menu -> "Open config file") to add
your own apps and games, then restart PC Companion.
"""

import json
import os
import secrets
from pathlib import Path

APP_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "PCCompanion"
CONFIG_PATH = APP_DIR / "config.json"

# Letters/digits that are hard to confuse when typing on a phone
_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

DEFAULT_SHORTCUTS = [
    {"id": "steam", "name": "Steam", "icon": "🎮",
     "target": r"C:\Program Files (x86)\Steam\steam.exe"},
    {"id": "chrome", "name": "Chrome", "icon": "🌐",
     "target": r"C:\Program Files\Google\Chrome\Application\chrome.exe"},
    {"id": "obs", "name": "OBS Studio", "icon": "🎥",
     "target": r"C:\Program Files\obs-studio\bin\64bit\obs64.exe"},
    {"id": "explorer", "name": "File Explorer", "icon": "📁",
     "target": "explorer.exe"},
    {"id": "taskmgr", "name": "Task Manager", "icon": "📊",
     "target": "taskmgr.exe"},
    {"id": "calc", "name": "Calculator", "icon": "🧮",
     "target": "calc.exe"},
]


def _new_code(length: int = 8) -> str:
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(length))


def _defaults() -> dict:
    return {
        "port": 8000,
        "token": _new_code(),
        "shortcuts": DEFAULT_SHORTCUTS,
    }


_config = None


def get_config() -> dict:
    """Load config.json (creating it on first run) and cache it."""
    global _config
    if _config is not None:
        return _config

    APP_DIR.mkdir(parents=True, exist_ok=True)
    data = {}
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            # Keep a copy of the broken file instead of silently losing it
            CONFIG_PATH.replace(CONFIG_PATH.with_suffix(".broken.json"))
            data = {}

    changed = False
    for key, value in _defaults().items():
        if key not in data:
            data[key] = value
            changed = True

    if changed:
        CONFIG_PATH.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    _config = data
    return _config
