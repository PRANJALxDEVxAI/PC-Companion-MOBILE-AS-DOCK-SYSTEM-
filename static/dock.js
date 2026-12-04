const params = new URLSearchParams(window.location.search);
const token = params.get("token") || localStorage.getItem("pc_companion_token");

if (token) {
  localStorage.setItem("pc_companion_token", token);
}

const $ = (id) => document.getElementById(id);

function setClock() {
  const now = new Date();
  $("clock").textContent = now.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit"
  });
}

function setBar(id, value) {
  const safe = Math.max(0, Math.min(100, Number(value || 0)));
  $(id).style.width = `${safe}%`;
}

function setRing(value) {
  const safe = Math.max(0, Math.min(100, Number(value || 0)));
  $("cpuRing").textContent = `${Math.round(safe)}%`;
  document.querySelector(".ring").style.background =
    `radial-gradient(circle at center, #101223 58%, transparent 59%),
     conic-gradient(var(--accent) ${safe * 3.6}deg, rgba(255,255,255,.12) 0deg)`;
}

function updateStatus(data) {
  const cpu = data.cpu?.percent ?? 0;
  const ram = data.ram?.percent ?? 0;
  const disk = data.disk?.percent ?? 0;
  const battery = data.battery?.percent;

  $("connection").textContent = "Connected to PC";
  $("cpu").textContent = `${Math.round(cpu)}%`;
  $("ram").textContent = `${Math.round(ram)}%`;
  $("disk").textContent = `${Math.round(disk)}%`;
  $("battery").textContent = battery == null ? "N/A" : `${Math.round(battery)}%`;

  setBar("cpuBar", cpu);
  setBar("ramBar", ram);
  setBar("diskBar", disk);
  setBar("batteryBar", battery || 0);
  setRing(cpu);

  const processes = data.top_processes || [];
  $("processes").innerHTML = processes.map((p) => `
    <div class="process">
      <b>${escapeHtml(p.name)}</b>
      <span>${p.ram_mb} MB</span>
    </div>
  `).join("");
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function loadApps() {
  if (!token) return;

  const response = await fetch(`/api/apps?token=${encodeURIComponent(token)}`);
  const data = await response.json();

  $("apps").innerHTML = data.apps.map((app) => `
    <button class="app-btn" data-app="${escapeHtml(app.name)}">${escapeHtml(app.name)}</button>
  `).join("");

  document.querySelectorAll(".app-btn").forEach((button) => {
    button.addEventListener("click", async () => {
      const name = button.dataset.app;
      button.disabled = true;
      try {
        await fetch(`/api/launch/${encodeURIComponent(name)}?token=${encodeURIComponent(token)}`, {
          method: "POST"
        });
      } finally {
        setTimeout(() => button.disabled = false, 600);
      }
    });
  });
}

function connectWebSocket() {
  if (!token) {
    $("connection").textContent = "Missing access token";
    return;
  }

  const protocol = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${protocol}://${location.host}/ws?token=${encodeURIComponent(token)}`);

  ws.onopen = () => {
    $("connection").textContent = "Connected to PC";
  };

  ws.onmessage = (event) => {
    updateStatus(JSON.parse(event.data));
  };

  ws.onclose = () => {
    $("connection").textContent = "Reconnecting...";
    setTimeout(connectWebSocket, 1200);
  };

  ws.onerror = () => {
    $("connection").textContent = "Connection error";
    ws.close();
  };
}

$("refreshApps").addEventListener("click", loadApps);

setClock();
setInterval(setClock, 1000);
loadApps();
connectWebSocket();