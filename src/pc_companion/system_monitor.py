import psutil

def cpu_usage():
    return psutil.cpu_percent(interval=None)

def get_ram_usage():
    memory = psutil.virtual_memory()
    return {
        "total_gb" : round(memory.total / (1024 ** 3) , 2),
        "used_gb" : round(memory.used / (1024 ** 3) , 2),
        "usage_percent" : memory.percent
    }

def get_disk_usage():
    disk = psutil.disk_usage("C:\\")

    return {
        "total_gb": round(disk.total / (1024 ** 3), 2),
        "used_gb": round(disk.used / (1024 ** 3), 2),
        "usage_percent": disk.percent
    }

def get_network_usage():
    network = psutil.net_io_counters()

    return{
        "bytes_sent" : network.bytes_sent,
        "bytes_recv" : network.bytes_recv
    }

def get_system_stats():
    return {
        "cpu_usage" : cpu_usage(),
        "ram_usage" : get_ram_usage(),
        "disk_usage" : get_disk_usage(),
        "network" : get_network_usage()
    }