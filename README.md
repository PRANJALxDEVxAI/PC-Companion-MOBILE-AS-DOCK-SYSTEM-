# PC Companion

**Your PC. Your dashboard. Your control.**

PC Companion is a lightweight, self-hosted Windows PC monitoring and remote-control dashboard. It allows you to monitor system performance and interact with your computer remotely through a web browser on your laptop or smartphone.

Built with Python, FastAPI, WebSockets, HTML, CSS, and JavaScript, the project aims to provide a simple and responsive way to keep track of your PC without running a resource-heavy monitoring application.

## Features

### System Monitoring
- Live CPU utilization.
- RAM usage and total memory.
- Disk usage and available storage information.
- NVIDIA GPU utilization.
- GPU temperature.
- VRAM usage.
- GPU power consumption.

### Quick Launch
- Launch configured Windows applications remotely.
- Initial shortcuts for Steam, Google Chrome, OBS Studio, File Explorer, Task Manager, and Calculator.
- Application availability detection.
- Token-protected application launching.

### Cross-Device Dashboard
- Access the dashboard through a web browser.
- Connect from a smartphone and Windows PC using the same local Wi-Fi network.
- Responsive interface for desktop and mobile screens.
- Live statistics through WebSocket communication.

### Phone Dock (Android app)
- Turns an old or spare phone into a full-screen, always-on PC dock.
- Live widgets: clock, CPU (per-core), RAM, GPU, network speed, storage, battery and top apps.
- Task manager: per-app CPU and RAM usage, sorting, filtering and **End task**.
- Shortcuts: launch apps and Steam games from the phone.
- Music player: song, artist, album art and progress from Spotify, YouTube, VLC and others, with play/pause, next and previous.
- Volume slider that shows and sets the real PC volume, plus mute.
- Power controls (lock, sleep, restart, shut down).
- The dock UI is served by the PC at `/dock`, so dashboard updates don't need a new APK.

### Windows System Tray
- Run PC Companion in the background.
- Access the dashboard from the system tray.
- Start and stop the monitoring server through the tray application.
- Standalone Windows executable built using PyInstaller.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python |
| API Framework | FastAPI |
| Live Communication | WebSockets |
| System Monitoring | psutil |
| NVIDIA GPU Monitoring | NVIDIA Management Library |
| Frontend | HTML, CSS, JavaScript |
| Windows Tray | pystray |
| Image Handling | Pillow |
| Executable Packaging | PyInstaller |

## Project Structure

```text
PC-Companion/
│
├── src/
│   └── pc_companion/
│       ├── __init__.py
│       ├── server.py
│       ├── system_monitor.py
│       ├── gpu_monitor.py
│       ├── launcher.py
│       └── tray_app.py
│
├── static/
│   ├── index.html
│   ├── style.css
│   └── app.js
│
├── tests/
│
├── requirements.txt
├── .gitignore
├── README.md
└── start_pc_companion.bat
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/PC-Companion.git
cd PC-Companion
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Install dependencies

On Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Configure the access token

Generate a secure token:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
```

PC Companion now generates an access code automatically on first run (see **Access code and custom shortcuts** below). You can replace it with your own in `config.json`.

### 5. Start PC Companion

```powershell
.\.venv\Scripts\python.exe -m src.pc_companion.tray_app
```

Alternatively, run the development server directly:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.pc_companion.server:app --host 0.0.0.0 --port 8000
```

## Accessing the Dashboard

On your Windows PC:

```text
http://127.0.0.1:8000/dock
```

On your smartphone (or use the Android app):

```text
http://YOUR_PC_IP:8000/dock
```

The original simple dashboard is still available at `/dashboard`.

Replace `YOUR_PC_IP` with your computer's local IPv4 address.

Both devices must be connected to the same trusted Wi-Fi network. Windows Firewall must also allow the connection.

## Phone Dock App (APK)

The APK is built automatically by GitHub Actions whenever something in `android/` changes.

1. Open the repository's **Releases** page on your phone and download `PC-Companion-Dock.apk` from **PC Companion Dock - latest build**.
   (It's also attached to each run in the **Actions** tab.)
2. Install it (allow "Install unknown apps" for your browser when Android asks).
3. On the PC, right-click the tray icon → **Phone pairing info** to see the PC address and access code.
4. In the app, enter the PC address. Enter the access code the first time you use a control.

To rebuild by hand: **Actions → Build Android APK → Run workflow**.

### Access code and custom shortcuts

On first run PC Companion creates `%APPDATA%\PCCompanion\config.json` with a random access code and the default shortcuts.
Open it from the tray menu (**Open config file**), edit, then restart PC Companion. Example entries:

```json
{ "id": "valorant", "name": "Valorant", "icon": "🎯", "target": "C:\\Riot Games\\Riot Client\\RiotClientServices.exe", "args": "--launch-product=valorant --launch-patchline=live" },
{ "id": "cs2", "name": "Counter-Strike 2", "icon": "🔫", "target": "steam://rungameid/730" }
```

Shortcut tiles show each app's real icon, taken from its .exe automatically. For a URL shortcut (like a Steam game) or to use your own picture, add `"icon_file": "C:\\path\\to\\icon.png"` to that shortcut. Icons are saved in `%APPDATA%\PCCompanion\icons` - delete a file there to refresh it.

Only shortcuts in this file can be launched. Ending tasks, media and power controls all require the access code.
Core Windows processes (explorer, svchost, csrss and so on) can't be ended from the phone.

## Building the Windows Executable

PC Companion can be packaged into a standalone Windows executable using PyInstaller.

Install PyInstaller:

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
```

Build:

```powershell
.\.venv\Scripts\pyinstaller.exe --noconfirm --onefile --windowed --name PC-Companion --paths . --add-data "static;static" --collect-all uvicorn --collect-all fastapi --collect-all starlette src\pc_companion\tray_app.py
```

The executable will be generated inside:

```text
dist/PC-Companion.exe
```

## Security

PC Companion is currently designed for use on a trusted local network.

- Application launching requires an access token.
- Only applications explicitly configured in the launcher allowlist can be launched.
- Do not expose the development server directly to the public internet.
- HTTP does not encrypt the access token or dashboard traffic.
- Authentication, secure transport, and stronger access controls should be implemented before using the application outside a trusted LAN.

## Roadmap

The project is actively being developed. Planned features include:

- [x] Live CPU monitoring.
- [x] RAM monitoring.
- [x] Disk monitoring.
- [x] NVIDIA GPU monitoring.
- [x] WebSocket-based live updates.
- [x] Windows system-tray application.
- [x] Standalone Windows executable.
- [x] Initial remote application shortcuts.
- [x] Custom application and game shortcuts.
- [x] Per-process CPU and RAM monitoring.
- [x] Remote volume control.
- [x] Music and media playback controls.
- [x] Additional dashboard widgets.
- [ ] Improved authentication and encrypted communication.
- [x] Dedicated Android application (APK).
- [ ] Windows startup integration.

## Project Goal

The long-term goal is to build a lightweight personal companion for Windows that provides useful system information and remote controls through a single dashboard accessible across devices.

Rather than creating multiple separate applications, PC Companion aims to bring monitoring, application launching, media controls, and other useful PC utilities into one unified interface.

## License

This project is currently under development. A license should be selected before public distribution.

---

**Built with Python and a passion for practical projects.**
