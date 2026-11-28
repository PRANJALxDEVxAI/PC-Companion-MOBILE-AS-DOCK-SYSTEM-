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

Configure the generated token in `src/pc_companion/launcher.py` before enabling remote application launching.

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
http://127.0.0.1:8000/dashboard
```

On your smartphone:

```text
http://YOUR_PC_IP:8000/dashboard
```

Replace `YOUR_PC_IP` with your computer's local IPv4 address.

Both devices must be connected to the same trusted Wi-Fi network. Windows Firewall must also allow the connection.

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
- [ ] Custom application and game shortcuts.
- [ ] Per-process CPU and RAM monitoring.
- [ ] Remote volume control.
- [ ] Music and media playback controls.
- [ ] Additional dashboard widgets.
- [ ] Improved authentication and encrypted communication.
- [ ] Dedicated Android application (APK).
- [ ] Windows startup integration.

## Project Goal

The long-term goal is to build a lightweight personal companion for Windows that provides useful system information and remote controls through a single dashboard accessible across devices.

Rather than creating multiple separate applications, PC Companion aims to bring monitoring, application launching, media controls, and other useful PC utilities into one unified interface.

## License

This project is currently under development. A license should be selected before public distribution.

---

**Built with Python and a passion for practical projects.**
