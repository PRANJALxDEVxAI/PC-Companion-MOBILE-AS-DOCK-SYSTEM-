# Read and change the Windows volume using the "pycaw" library.

try:
    import comtypes
    from pycaw.pycaw import AudioUtilities
except ImportError:
    AudioUtilities = None  # pycaw is only installed on Windows


def get_speakers():
    # Windows audio needs this line in every thread that uses it
    comtypes.CoInitialize()
    return AudioUtilities.GetSpeakers().EndpointVolume


def get_volume():
    try:
        speakers = get_speakers()
        level = round(speakers.GetMasterVolumeLevelScalar() * 100)
        muted = bool(speakers.GetMute())
        return {"level": level, "muted": muted}
    except Exception:
        return None  # no audio device, or not on Windows


def set_volume(level):
    if AudioUtilities is None:
        raise RuntimeError("Volume control only works on Windows")
    level = max(0, min(100, level))  # keep it between 0 and 100
    speakers = get_speakers()
    speakers.SetMasterVolumeLevelScalar(level / 100, None)
    return level


def toggle_mute():
    if AudioUtilities is None:
        raise RuntimeError("Volume control only works on Windows")
    speakers = get_speakers()
    muted = not speakers.GetMute()
    speakers.SetMute(muted, None)
    return muted
