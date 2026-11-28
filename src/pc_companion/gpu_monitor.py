try:
    import pynvml  # provided by the "nvidia-ml-py" package
except ImportError:
    pynvml = None

_handle = None
_ready = None  # None = not tried yet, True/False after first attempt


def _init() -> bool:
    """Initialise NVML once instead of on every call."""
    global _handle, _ready
    if _ready is not None:
        return _ready
    try:
        pynvml.nvmlInit()
        _handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        _ready = True
    except Exception:
        _ready = False
    return _ready


def get_gpu_stats():
    if pynvml is None or not _init():
        return {"error": "GPU monitoring unavailable"}

    try:
        utilization = pynvml.nvmlDeviceGetUtilizationRates(_handle)
        temperature = pynvml.nvmlDeviceGetTemperature(
            _handle, pynvml.NVML_TEMPERATURE_GPU
        )
        memory = pynvml.nvmlDeviceGetMemoryInfo(_handle)
        power = pynvml.nvmlDeviceGetPowerUsage(_handle)

        name = pynvml.nvmlDeviceGetName(_handle)
        if isinstance(name, bytes):
            name = name.decode()

        try:
            fan = pynvml.nvmlDeviceGetFanSpeed(_handle)
        except pynvml.NVMLError:
            fan = None  # laptops often don't report fan speed

        return {
            "name": name,
            "usage_percent": utilization.gpu,
            "temperature_c": temperature,
            "vram_used_gb": round(memory.used / (1024 ** 3), 2),
            "vram_total_gb": round(memory.total / (1024 ** 3), 2),
            "power_w": round(power / 1000, 2),
            "fan_percent": fan,
        }

    except pynvml.NVMLError:
        return {"error": "GPU monitoring unavailable"}
