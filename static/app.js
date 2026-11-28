const gpuValue = document.getElementById("gpu-value");
const gpuDetails = document.getElementById("gpu-details");
const gpuPower = document.getElementById("gpu-power");
const status = document.getElementById("connection-status");

const cpuValue = document.getElementById("cpu-value");

const ramValue = document.getElementById("ram-value");
const ramDetails = document.getElementById("ram-details");

const diskValue = document.getElementById("disk-value");
const diskDetails = document.getElementById("disk-details");

const ws = new WebSocket(
    `ws://${window.location.hostname}:8000/ws/stats`
);

ws.onopen = () => {
    status.textContent = "Connected";
    status.style.color = "#3fb950";
};

ws.onmessage = (event) => {
    const stats = JSON.parse(event.data);

    // CPU
    cpuValue.textContent = `${stats.cpu_usage}%`;

    // RAM
    ramValue.textContent = `${stats.ram_usage.usage_percent}%`;
    ramDetails.textContent =
        `${stats.ram_usage.used_gb} / ${stats.ram_usage.total_gb} GB`;

    // Disk
    diskValue.textContent = `${stats.disk_usage.usage_percent}%`;
    diskDetails.textContent =
        `${stats.disk_usage.used_gb} / ${stats.disk_usage.total_gb} GB`;

    // GPU
if (stats.gpu && !stats.gpu.error) {
    gpuValue.textContent = `${stats.gpu.usage_percent}%`;

    gpuDetails.textContent =
        `${stats.gpu.temperature_c} °C | VRAM: ${stats.gpu.vram_used_gb} / ${stats.gpu.vram_total_gb} GB`;

    gpuPower.textContent = `Power: ${stats.gpu.power_w} W`;
} else {
    gpuValue.textContent = "Unavailable";
    gpuDetails.textContent = "GPU monitoring unavailable";
    gpuPower.textContent = "";
}
};

ws.onclose = () => {
    status.textContent = "Disconnected";
    status.style.color = "#f85149";
};

ws.onerror = () => {
    status.textContent = "Connection error";
    status.style.color = "#f85149";
};
