
import asyncio
import time
import platform
import secrets
import socket
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.pc_companion import controls, launcher, media_monitor, process_monitor, volume
from src.pc_companion.config import get_config
from src.pc_companion.gpu_monitor import get_gpu_stats
from src.pc_companion.system_monitor import get_system_stats


# Resolve the correct application directory
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parents[2]

STATIC_DIR = BASE_DIR / "static"
VERSION = "2.0"
STARTED_AT = int(time.time())  # changes every time the server restarts


def get_local_ip() -> str:
    """The PC's address on the Wi-Fi/LAN (what you type into the phone app)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))  # no packets are actually sent
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


# ---------------------------------------------------------------------------
# Background sampler: collects stats once per second and shares the result
# with every connected phone, instead of each connection doing its own work.
# ---------------------------------------------------------------------------

class Sampler:
    def __init__(self):
        self.snapshot = None
        self.clients = 0
        self._processes = {"count": 0, "groups": []}

    def _collect(self, include_processes: bool) -> dict:
        stats = get_system_stats()
        stats["gpu"] = get_gpu_stats()
        if include_processes:
            self._processes = process_monitor.get_processes()
        stats["processes"] = self._processes
        stats["audio"] = volume.get_volume()
        return stats

    async def run(self):
        tick = 0
        await asyncio.to_thread(self._collect, True)  # prime CPU counters
        while True:
            if self.clients > 0:
                # Process list every 2 s - it's the most expensive part
                stats = await asyncio.to_thread(self._collect, tick % 2 == 0)
                stats["media"] = await media_monitor.get_now_playing()
                self.snapshot = stats
                tick += 1
            await asyncio.sleep(1)


sampler = Sampler()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_config()  # create config.json on first run
    task = asyncio.create_task(sampler.run())
    yield
    task.cancel()


# Initialize FastAPI
app = FastAPI(title="PC Companion", lifespan=lifespan)

# Serve dashboard CSS and JavaScript
app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


def require_token(x_token: str | None = Header(default=None)):
    """Actions that change something on the PC need the access code."""
    expected = str(get_config().get("token", ""))
    if not x_token or not expected or not secrets.compare_digest(x_token.strip().upper(), expected.upper()):
        raise HTTPException(status_code=401, detail="Wrong or missing access code")


# --------------------------------- pages -----------------------------------

@app.get("/")
def home():
    return {"Status": "PC Companion is running", "app": "pc-companion", "version": VERSION}


@app.get("/dashboard")
def dashboard():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/dock")
def dock():
    return FileResponse(STATIC_DIR / "dock.html")


# --------------------------------- stats -----------------------------------

@app.get("/stats")
def system_stats():
    stats = get_system_stats()
    stats["gpu"] = get_gpu_stats()
    return stats


@app.get("/api/info")
def info():
    return {
        "hostname": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "ip": get_local_ip(),
        "port": get_config().get("port", 8000),
        "version": VERSION,
        "started_at": STARTED_AT,
    }


@app.websocket("/ws/stats")
async def live_stats(websocket: WebSocket):
    await websocket.accept()
    sampler.clients += 1

    try:
        while True:
            if sampler.snapshot is not None:
                await websocket.send_json(sampler.snapshot)
            await asyncio.sleep(1)

    except (WebSocketDisconnect, RuntimeError):
        print("Phone disconnected")
    finally:
        sampler.clients -= 1


# -------------------------------- actions ----------------------------------

@app.get("/api/auth/check", dependencies=[Depends(require_token)])
def auth_check():
    return {"ok": True}


@app.get("/api/shortcuts")
def shortcuts():
    return launcher.list_shortcuts()


@app.get("/api/shortcuts/{shortcut_id}/icon")
def shortcut_icon(shortcut_id: str):
    icon = launcher.get_icon(shortcut_id)
    if icon is None:
        raise HTTPException(404, "No icon")
    return Response(icon, media_type="image/png")


@app.post("/api/launch/{shortcut_id}", dependencies=[Depends(require_token)])
def launch(shortcut_id: str):
    try:
        name = launcher.launch(shortcut_id)
    except LookupError as error:
        raise HTTPException(404, str(error))
    except (FileNotFoundError, OSError) as error:
        raise HTTPException(400, str(error))
    return {"ok": True, "message": f"Launched {name}"}


@app.get("/api/media/art")
def media_art():
    if media_monitor.album_art is None:
        raise HTTPException(404, "No album art")
    return Response(media_monitor.album_art, media_type="image/jpeg")


@app.post("/api/volume", dependencies=[Depends(require_token)])
def set_volume(level: int):
    try:
        new_level = volume.set_volume(level)
    except Exception as error:
        raise HTTPException(400, str(error))
    return {"ok": True, "level": new_level}


@app.post("/api/volume/mute", dependencies=[Depends(require_token)])
def toggle_mute():
    try:
        muted = volume.toggle_mute()
    except Exception as error:
        raise HTTPException(400, str(error))
    return {"ok": True, "muted": muted}


@app.post("/api/media/{action}", dependencies=[Depends(require_token)])
def media(action: str, times: int = 1):
    try:
        controls.press_media_key(action, times)
    except ValueError as error:
        raise HTTPException(404, str(error))
    except RuntimeError as error:
        raise HTTPException(400, str(error))
    return {"ok": True}


@app.post("/api/power/{action}", dependencies=[Depends(require_token)])
def power(action: str):
    try:
        controls.power_action(action)
    except ValueError as error:
        raise HTTPException(404, str(error))
    except RuntimeError as error:
        raise HTTPException(400, str(error))
    return {"ok": True, "message": f"{action.capitalize()} sent"}


class EndTaskRequest(BaseModel):
    name: str


@app.post("/api/processes/end", dependencies=[Depends(require_token)])
def end_task(request: EndTaskRequest):
    try:
        result = process_monitor.end_process_group(request.name)
    except PermissionError as error:
        raise HTTPException(403, str(error))
    except LookupError as error:
        raise HTTPException(404, str(error))

    if result["denied"] and not result["ended"]:
        raise HTTPException(403, f"Windows denied access to {request.name} (try running PC Companion as admin)")
    return {"ok": True, "message": f"Ended {result['name']} ({result['ended']} process{'es' if result['ended'] != 1 else ''})"}
