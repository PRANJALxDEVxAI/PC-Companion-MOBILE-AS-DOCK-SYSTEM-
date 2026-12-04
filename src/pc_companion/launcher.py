from __future__ import annotations

import subprocess
import webbrowser

from .config import load_config


def list_allowed_apps() -> list[dict[str, str]]:
    cfg = load_config()
    apps = cfg.get("allowed_apps", {})
    return [{"name": name, "target": target} for name, target in apps.items()]


def launch_app(name: str) -> dict[str, str]:
    cfg = load_config()
    apps = cfg.get("allowed_apps", {})

    if name not in apps:
        return {
            "ok": "false",
            "error": "App is not in the allow-list."
        }

    target = apps[name]

    try:
        if target.startswith("http://") or target.startswith("https://"):
            webbrowser.open(target)
        else:
            subprocess.Popen(
                target,
                shell=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

        return {
            "ok": "true",
            "name": name
        }

    except Exception as exc:
        return {
            "ok": "false",
            "error": str(exc)
        }