// PC Companion Dock - live dashboard served by the PC, shown in the phone app
// (or any browser at http://PC_IP:8000/dock).

const $ = (id) => document.getElementById(id);
const HISTORY = 60; // seconds of sparkline history

const state = {
    history: { cpu: [], ram: [], gpu: [], net: [] },
    processes: [],
    sort: "cpu",
    filter: "",
    lastStats: null,
};

// ---------------------------------------------------------------- storage
const store = {
    get(key) { try { return localStorage.getItem(key); } catch { return null; } },
    set(key, value) { try { localStorage.setItem(key, value); } catch { /* ignore */ } },
    remove(key) { try { localStorage.removeItem(key); } catch { /* ignore */ } },
};

// ---------------------------------------------------------------- helpers
function setRing(id, percent) {
    const p = Math.max(0, Math.min(100, Number(percent) || 0));
    $(id).style.strokeDasharray = `${p} 100`;
}

function pushHistory(key, value) {
    const list = state.history[key];
    list.push(Number(value) || 0);
    if (list.length > HISTORY) list.shift();
}

function drawSpark(id, values, max) {
    if (!values.length) return;
    const top = max ?? Math.max(...values, 1);
    const step = 60 / (HISTORY - 1);
    const offset = HISTORY - values.length;
    const points = values.map((v, i) => {
        const x = (offset + i) * step;
        const y = 19.5 - (Math.min(v, top) / top) * 18;
        return `${x.toFixed(2)},${y.toFixed(2)}`;
    });
    $(id).setAttribute("points", points.join(" "));
}

function formatSpeed(kbps) {
    if (kbps >= 1024) return [(kbps / 1024).toFixed(1), "MB/s"];
    return [kbps.toFixed(kbps < 10 ? 1 : 0), "KB/s"];
}

function formatUptime(seconds) {
    const d = Math.floor(seconds / 86400);
    const h = Math.floor((seconds % 86400) / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    return d ? `${d}d ${h}h ${m}m` : `${h}h ${m}m`;
}

function formatRam(mb) {
    return mb >= 1024 ? `${(mb / 1024).toFixed(1)} GB` : `${Math.round(mb)} MB`;
}

let toastTimer;
function toast(message, isError = false) {
    const el = $("toast");
    el.textContent = message;
    el.classList.toggle("error", isError);
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
}

// ---------------------------------------------------------------- modal
function openModal({ title, text = "", input = null, okText = "OK", danger = false, extra = null }) {
    return new Promise((resolve) => {
        $("modal-title").textContent = title;
        $("modal-text").textContent = text;
        const field = $("modal-input");
        field.hidden = input === null;
        field.value = input?.value ?? "";
        field.placeholder = input?.placeholder ?? "";
        const ok = $("modal-ok");
        ok.textContent = okText;
        ok.classList.toggle("danger", danger);
        const extraBtn = $("modal-extra");
        extraBtn.hidden = !extra;
        if (extra) extraBtn.textContent = extra.text;

        $("modal").hidden = false;
        if (input !== null) setTimeout(() => field.focus(), 50);

        const close = (result) => {
            $("modal").hidden = true;
            ok.onclick = $("modal-cancel").onclick = extraBtn.onclick = field.onkeydown = null;
            resolve(result);
        };
        ok.onclick = () => close(input !== null ? field.value.trim() : true);
        $("modal-cancel").onclick = () => close(null);
        extraBtn.onclick = () => { close(null); extra.action(); };
        field.onkeydown = (e) => { if (e.key === "Enter") ok.click(); };
    });
}

// ---------------------------------------------------------------- API (with access code)
async function askForCode(message) {
    const code = await openModal({
        title: "Access code",
        text: message || "Enter the access code from your PC.\nTray icon → Phone pairing info.",
        input: { value: store.get("pcc_token") || "", placeholder: "ABCD2345" },
        okText: "Save",
    });
    if (code) store.set("pcc_token", code.toUpperCase());
    return code;
}

async function api(path, { method = "POST", body = null, retry = true } = {}) {
    let token = store.get("pcc_token");
    if (!token) {
        token = await askForCode();
        if (!token) return null;
    }

    const response = await fetch(path, {
        method,
        headers: { "X-Token": store.get("pcc_token") || "", ...(body ? { "Content-Type": "application/json" } : {}) },
        body: body ? JSON.stringify(body) : null,
    });

    if (response.status === 401 && retry) {
        store.remove("pcc_token");
        const code = await askForCode("That access code didn't work. Check it in the tray icon → Phone pairing info.");
        return code ? api(path, { method, body, retry: false }) : null;
    }

    let data = {};
    try { data = await response.json(); } catch { /* empty */ }
    if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
    return data;
}

async function runAction(path, options) {
    try {
        const result = await api(path, options);
        if (result?.message) toast(result.message);
        return result;
    } catch (error) {
        toast(error.message, true);
        return null;
    }
}

// ---------------------------------------------------------------- live stats
function renderStats(stats) {
    state.lastStats = stats;

    // CPU
    $("cpu-val").textContent = `${Math.round(stats.cpu_usage)}%`;
    setRing("cpu-ring", stats.cpu_usage);
    const cpu = stats.cpu || {};
    $("cpu-sub").textContent = [cpu.freq_ghz ? `${cpu.freq_ghz} GHz` : null, cpu.logical_cores ? `${cpu.logical_cores} threads` : null]
        .filter(Boolean).join(" · ") || "--";
    const cores = cpu.cores || [];
    const coreBox = $("cpu-cores");
    if (coreBox.children.length !== cores.length) {
        coreBox.innerHTML = cores.map(() => "<i><b></b></i>").join("");
    }
    cores.forEach((value, i) => { coreBox.children[i].firstChild.style.height = `${Math.max(4, value)}%`; });
    pushHistory("cpu", stats.cpu_usage);
    drawSpark("cpu-spark", state.history.cpu, 100);

    // RAM
    const ram = stats.ram_usage;
    $("ram-val").textContent = `${Math.round(ram.usage_percent)}%`;
    setRing("ram-ring", ram.usage_percent);
    $("ram-sub").textContent = `${ram.total_gb} GB`;
    $("ram-used").textContent = ram.used_gb.toFixed(1);
    $("ram-free").textContent = (ram.total_gb - ram.used_gb).toFixed(1);
    pushHistory("ram", ram.usage_percent);
    drawSpark("ram-spark", state.history.ram, 100);

    // GPU
    const gpu = stats.gpu || {};
    if (!gpu.error) {
        $("gpu-name").textContent = (gpu.name || "GPU").replace(/^NVIDIA\s+(GeForce\s+)?/i, "");
        $("gpu-val").textContent = `${gpu.usage_percent}%`;
        setRing("gpu-ring", gpu.usage_percent);
        $("gpu-temp").textContent = gpu.temperature_c;
        $("gpu-vram").textContent = `${gpu.vram_used_gb}/${gpu.vram_total_gb}`;
        $("gpu-power").textContent = gpu.power_w;
        $("gpu-sub").textContent = gpu.fan_percent != null ? `fan ${gpu.fan_percent}%` : `${gpu.temperature_c} °C`;
        pushHistory("gpu", gpu.usage_percent);
        drawSpark("gpu-spark", state.history.gpu, 100);
    } else {
        $("gpu-val").textContent = "—";
        $("gpu-sub").textContent = "unavailable";
    }

    // Network
    const net = stats.network || {};
    const [down, downUnit] = formatSpeed(net.down_kbps || 0);
    const [up, upUnit] = formatSpeed(net.up_kbps || 0);
    $("net-down").textContent = down; $("net-down-unit").textContent = downUnit;
    $("net-up").textContent = up; $("net-up-unit").textContent = upUnit;
    pushHistory("net", (net.down_kbps || 0) + (net.up_kbps || 0));
    drawSpark("net-spark", state.history.net);

    // Disks
    const realDisks = (stats.disks || []).filter((d) => d.total_gb > 0);
    const disks = realDisks.length ? realDisks : [{ name: "C:", ...stats.disk_usage }];
    $("disks").innerHTML = "";
    disks.slice(0, 4).forEach((disk) => {
        const row = document.createElement("div");
        row.className = "disk-row";
        row.innerHTML = `<div><b></b><span></span></div><div class="bar"><i></i></div>`;
        row.querySelector("b").textContent = disk.name;
        row.querySelector("span").textContent = `${Math.round(disk.used_gb)} / ${Math.round(disk.total_gb)} GB`;
        row.querySelector("i").style.width = `${disk.usage_percent}%`;
        $("disks").appendChild(row);
    });

    // Battery (laptops only)
    $("battery").textContent = stats.battery ? `🔋 ${stats.battery.percent}%${stats.battery.plugged ? " ⚡" : ""}` : "";

    // Uptime
    if (stats.uptime_s != null) $("uptime").textContent = `Up ${formatUptime(stats.uptime_s)}`;

    // Processes
    if (stats.processes) {
        state.processes = stats.processes.groups || [];
        $("task-count").textContent = `${stats.processes.count} processes`;
        renderTopList();
        renderTasks();
    }
}

function renderTopList() {
    const list = $("top-list");
    list.innerHTML = "";
    [...state.processes].sort((a, b) => b.cpu - a.cpu).slice(0, 5).forEach((p) => {
        const li = document.createElement("li");
        li.innerHTML = "<span></span><span></span>";
        li.children[0].textContent = p.name.replace(/\.exe$/i, "");
        li.children[1].textContent = `${p.cpu.toFixed(1)}%`;
        list.appendChild(li);
    });
}

const END_ICON = '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>';

function renderTasks() {
    if (!$("view-tasks").classList.contains("active")) return;

    const filter = state.filter.toLowerCase();
    let rows = state.processes.filter((p) => !filter || p.name.toLowerCase().includes(filter));
    if (state.sort === "cpu") rows.sort((a, b) => b.cpu - a.cpu || b.ram_mb - a.ram_mb);
    else if (state.sort === "ram") rows.sort((a, b) => b.ram_mb - a.ram_mb);
    else rows.sort((a, b) => a.name.localeCompare(b.name));

    const maxCpu = Math.max(...rows.map((p) => p.cpu), 1);
    const list = $("task-list");
    list.innerHTML = "";
    rows.forEach((p) => {
        const row = document.createElement("div");
        row.className = "task-row";
        row.innerHTML = `
            <div class="task-name"></div>
            <div class="task-cpu"><div class="bar"><i></i></div><span></span></div>
            <div class="task-ram"></div>
            <button class="end-btn" aria-label="End task">${END_ICON}</button>`;
        const name = row.querySelector(".task-name");
        name.textContent = p.name;
        if (p.count > 1) {
            const count = document.createElement("em");
            count.textContent = `×${p.count}`;
            name.appendChild(count);
        }
        row.querySelector(".task-cpu i").style.width = `${(p.cpu / maxCpu) * 100}%`;
        row.querySelector(".task-cpu span").textContent = `${p.cpu.toFixed(1)}%`;
        row.querySelector(".task-ram").textContent = formatRam(p.ram_mb);
        const btn = row.querySelector(".end-btn");
        btn.disabled = p.protected;
        btn.onclick = () => endTask(p);
        list.appendChild(row);
    });
}

async function endTask(p) {
    const ok = await openModal({
        title: `End ${p.name}?`,
        text: p.count > 1
            ? `This closes all ${p.count} ${p.name} processes. Unsaved work in it will be lost.`
            : "Unsaved work in this app will be lost.",
        okText: "End task",
        danger: true,
    });
    if (ok) runAction("/api/processes/end", { body: { name: p.name } });
}

// ---------------------------------------------------------------- websocket
let socket;
let retryDelay = 1000;

function setStatus(kind, text) {
    const el = $("status");
    el.className = `status ${kind}`;
    el.querySelector("b").textContent = text;
}

function connect() {
    const protocol = location.protocol === "https:" ? "wss" : "ws";
    socket = new WebSocket(`${protocol}://${location.host}/ws/stats`);

    socket.onopen = () => {
        retryDelay = 1000;
        setStatus("ok", "Live");
        loadInfo();
    };
    socket.onmessage = (event) => {
        try { renderStats(JSON.parse(event.data)); } catch (error) { console.error(error); }
    };
    socket.onclose = () => {
        setStatus("bad", "Reconnecting");
        setTimeout(connect, retryDelay);
        retryDelay = Math.min(retryDelay * 2, 10000);
    };
    socket.onerror = () => socket.close();
}

async function loadInfo() {
    try {
        const info = await (await fetch("/api/info")).json();
        $("hostname").textContent = info.hostname;
    } catch { /* not critical */ }
    loadShortcuts();
}

// ---------------------------------------------------------------- shortcuts
async function loadShortcuts() {
    try {
        const items = await (await fetch("/api/shortcuts")).json();
        const tiles = $("tiles");
        tiles.innerHTML = "";
        if (!items.length) tiles.innerHTML = '<p class="muted">No shortcuts configured yet.</p>';
        items.forEach((s) => {
            const tile = document.createElement("button");
            tile.className = `tile${s.available ? "" : " off"}`;
            tile.innerHTML = '<span class="emoji"></span><span class="name"></span>';
            tile.querySelector(".emoji").textContent = s.icon;
            tile.querySelector(".name").textContent = s.name;
            if (!s.available) {
                const note = document.createElement("small");
                note.textContent = "Not found";
                tile.appendChild(note);
            }
            tile.onclick = () => s.available
                ? runAction(`/api/launch/${encodeURIComponent(s.id)}`)
                : toast(`${s.name} isn't installed at the path in config.json`, true);
            tiles.appendChild(tile);
        });
    } catch {
        $("tiles").innerHTML = '<p class="muted">Couldn\'t load shortcuts.</p>';
    }
}

// ---------------------------------------------------------------- clock
function tickClock() {
    const now = new Date();
    $("clock").textContent = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    $("date").textContent = now.toLocaleDateString([], { weekday: "long", day: "numeric", month: "short" });
}

// ---------------------------------------------------------------- navigation & controls
function showView(name) {
    document.querySelectorAll(".rail-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${name}`));
    store.set("pcc_view", name);
    if (name === "tasks") renderTasks();
}

document.querySelectorAll(".rail-btn").forEach((btn) => btn.addEventListener("click", () => showView(btn.dataset.view)));
document.querySelectorAll("[data-goto]").forEach((btn) => btn.addEventListener("click", () => showView(btn.dataset.goto)));

document.querySelectorAll("#sort-seg button").forEach((btn) => btn.addEventListener("click", () => {
    state.sort = btn.dataset.sort;
    document.querySelectorAll("#sort-seg button").forEach((b) => b.classList.toggle("on", b === btn));
    renderTasks();
}));
$("task-filter").addEventListener("input", (e) => { state.filter = e.target.value; renderTasks(); });

document.querySelectorAll("[data-media]").forEach((btn) => btn.addEventListener("click", () => {
    const times = btn.dataset.times ? `?times=${btn.dataset.times}` : "";
    runAction(`/api/media/${btn.dataset.media}${times}`);
}));

const POWER_TEXT = {
    lock: ["Lock PC?", "Locks the PC to the sign-in screen."],
    sleep: ["Put PC to sleep?", "The dock will reconnect when the PC wakes up."],
    restart: ["Restart PC?", "Save your work first. Restarts in 5 seconds."],
    shutdown: ["Shut down PC?", "Save your work first. Shuts down in 5 seconds."],
};
document.querySelectorAll("[data-power]").forEach((btn) => btn.addEventListener("click", async () => {
    const action = btn.dataset.power;
    const [title, text] = POWER_TEXT[action];
    const ok = await openModal({ title, text, okText: btn.querySelector("span").textContent, danger: action !== "lock" });
    if (ok) runAction(`/api/power/${action}`);
}));

$("settings-btn").addEventListener("click", async () => {
    const androidApp = window.AndroidDock;
    const code = await openModal({
        title: "Settings",
        text: `Connected to ${location.host}\nAccess code (tray icon → Phone pairing info):`,
        input: { value: store.get("pcc_token") || "", placeholder: "ABCD2345" },
        okText: "Save",
        extra: androidApp ? { text: "Change PC", action: () => androidApp.changePc() } : null,
    });
    if (code !== null) {
        if (code) store.set("pcc_token", code.toUpperCase()); else store.remove("pcc_token");
        toast("Saved");
    }
});

// ---------------------------------------------------------------- start
tickClock();
setInterval(tickClock, 1000);
showView(store.get("pcc_view") || "overview");
connect();
