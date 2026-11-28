"""
Media keys and power actions for Windows, using only the standard library.
"""

import subprocess
import sys

# Windows virtual-key codes for the media keys on a keyboard
MEDIA_KEYS = {
    "play_pause": 0xB3,
    "next": 0xB0,
    "prev": 0xB1,
    "vol_up": 0xAF,
    "vol_down": 0xAE,
    "mute": 0xAD,
}

POWER_ACTIONS = {"lock", "sleep", "restart", "shutdown"}

_KEYEVENTF_KEYUP = 0x0002


def _require_windows():
    if sys.platform != "win32":
        raise RuntimeError("This control only works on Windows")


def press_media_key(action: str, times: int = 1):
    if action not in MEDIA_KEYS:
        raise ValueError("Unknown media action")
    _require_windows()

    import ctypes
    user32 = ctypes.windll.user32
    vk = MEDIA_KEYS[action]
    for _ in range(max(1, min(times, 10))):  # one volume press = 2%
        user32.keybd_event(vk, 0, 0, 0)
        user32.keybd_event(vk, 0, _KEYEVENTF_KEYUP, 0)


def power_action(action: str):
    if action not in POWER_ACTIONS:
        raise ValueError("Unknown power action")
    _require_windows()

    if action == "lock":
        import ctypes
        ctypes.windll.user32.LockWorkStation()
    elif action == "sleep":
        # Note: if hibernation is enabled on the PC this hibernates instead
        subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
    elif action == "restart":
        # 5 second delay so the phone gets the reply before the PC goes down
        subprocess.Popen(["shutdown", "/r", "/t", "5"])
    elif action == "shutdown":
        subprocess.Popen(["shutdown", "/s", "/t", "5"])
