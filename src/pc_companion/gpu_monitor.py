
import pynvml


def get_gpu_stats():
    try:
        pynvml.nvmlInit()

        handle = pynvml.nvmlDeviceGetHandleByIndex(0)

        utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
        temperature = pynvml.nvmlDeviceGetTemperature(
            handle, pynvml.NVML_TEMPERATURE_GPU
        )
        memory = pynvml.nvmlDeviceGetMemoryInfo(handle)
        power = pynvml.nvmlDeviceGetPowerUsage(handle)

        return {
            "name": pynvml.nvmlDeviceGetName(handle),
            "usage_percent": utilization.gpu,
            "temperature_c": temperature,
            "vram_used_gb": round(memory.used / (1024 ** 3), 2),
            "vram_total_gb": round(memory.total / (1024 ** 3), 2),
            "power_w": round(power / 1000, 2)
        }

    except pynvml.NVMLError:
        return {"error": "GPU monitoring unavailable"}
