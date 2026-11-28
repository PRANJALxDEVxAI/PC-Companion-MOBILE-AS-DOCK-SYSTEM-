"""
Allowlisted app/game shortcuts. Only entries in config.json can be launched.

A shortcut "target" can be:
  - a full path:      C:\\Program Files\\...\\app.exe
  - a program on PATH: calc.exe
  - a URL / protocol:  steam://rungameid/730   (launches a Steam game)
Optional "args": "--some-flag" passes arguments to the program.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

from src.pc_companion.config import get_config


def _is_url(target: str) -> bool:
    return "://" in target


def _resolve(target: str):
    if _is_url(target):
        return target
    expanded = os.path.expandvars(target)
    path = Path(expanded)
    if path.is_absolute():
        return str(path) if path.exists() else None
    return shutil.which(expanded)


def list_shortcuts():
    items = []
    for shortcut in get_config().get("shortcuts", []):
        items.append({
            "id": shortcut.get("id"),
            "name": shortcut.get("name", shortcut.get("id")),
            "icon": shortcut.get("icon", "🚀"),
            "available": _resolve(shortcut.get("target", "")) is not None,
        })
    return items


def launch(shortcut_id: str) -> str:
    shortcut = next(
        (s for s in get_config().get("shortcuts", []) if s.get("id") == shortcut_id),
        None,
    )
    if shortcut is None:
        raise LookupError("Unknown shortcut")

    resolved = _resolve(shortcut.get("target", ""))
    if resolved is None:
        raise FileNotFoundError(f"{shortcut.get('name')} is not installed at the configured path")

    args = shortcut.get("args", "")

    if sys.platform == "win32":
        if _is_url(resolved):
            os.startfile(resolved)
        else:
            # Run from the app's own folder - some apps (like OBS) need this.
            # os.startfile also handles apps that ask for admin (Task Manager).
            os.startfile(resolved, "open", args, str(Path(resolved).parent))
    else:
        # Non-Windows fallback, handy for testing the server elsewhere
        command = [resolved] + (args.split() if args else [])
        subprocess.Popen(command, start_new_session=True)

    return shortcut.get("name", shortcut_id)
