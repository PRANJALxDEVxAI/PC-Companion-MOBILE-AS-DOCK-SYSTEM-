
import asyncio
import sys
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from src.pc_companion.gpu_monitor import get_gpu_stats
from src.pc_companion.system_monitor import get_system_stats


# Resolve the correct application directory
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parents[2]

STATIC_DIR = BASE_DIR / "static"


# Initialize FastAPI
app = FastAPI(title="PC Companion")

# Serve dashboard CSS and JavaScript
app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


@app.get("/")
def home():
    return {"Status": "PC Companion is running"}


@app.get("/stats")
def system_stats():
    stats = get_system_stats()
    stats["gpu"] = get_gpu_stats()
    return stats


@app.websocket("/ws/stats")
async def live_stats(websocket: WebSocket):
    await websocket.accept()

    # Initialize CPU measurement
    get_system_stats()

    try:
        while True:
            stats = get_system_stats()
            stats["gpu"] = get_gpu_stats()

            await websocket.send_json(stats)
            await asyncio.sleep(1)

    except WebSocketDisconnect:
        print("Phone disconnected")


@app.get("/dashboard")
def dashboard():
    return FileResponse(STATIC_DIR / "index.html")
