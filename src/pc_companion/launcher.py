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

from src.pc_companion.config import APP_DIR, get_config

ICON_DIR = APP_DIR / "icons"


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


def find_shortcut(shortcut_id):
    for shortcut in get_config().get("shortcuts", []):
        if shortcut.get("id") == shortcut_id:
            return shortcut
    return None


def get_icon(shortcut_id):
    """
    Returns the app's real icon as PNG bytes, or None.
    The icon is taken out of the .exe file once and saved in the icons folder.
    You can also set "icon_file" in config.json to your own .png or .ico file.
    """
    shortcut = find_shortcut(shortcut_id)
    if shortcut is None:
        return None

    ICON_DIR.mkdir(parents=True, exist_ok=True)
    saved_icon = ICON_DIR / f"{shortcut_id}.png"
    if saved_icon.exists():
        return saved_icon.read_bytes()

    try:
        from PIL import Image

        if shortcut.get("icon_file"):
            image = Image.open(shortcut["icon_file"])
        else:
            from icoextract import IconExtractor

            exe_path = _resolve(shortcut.get("target", ""))
            icon_data = IconExtractor(exe_path).get_icon()  # the .exe's icon as an .ico
            image = Image.open(icon_data)
            image.size = max(image.ico.sizes())  # pick the biggest size inside the .ico

        image = image.convert("RGBA").resize((128, 128))
        image.save(saved_icon)
        return saved_icon.read_bytes()
    except Exception:
        return None  # no icon found - the phone shows the emoji instead


def launch(shortcut_id: str) -> str:
    shortcut = find_shortcut(shortcut_id)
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
