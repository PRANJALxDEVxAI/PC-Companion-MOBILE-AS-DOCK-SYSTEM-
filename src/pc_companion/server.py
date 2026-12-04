from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import load_config
from .launcher import launch_app, list_allowed_apps
from .network_utils import get_local_ip
from .rate_limit import RateLimiter
from .security import (
    require_lan_request,
    require_lan_websocket,
    require_token_request,
    require_token_websocket,
)
from .system_monitor import get_system_snapshot


ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = ROOT / "static"

app = FastAPI(
    title="PC Companion",
    version="2.0.0",
    docs_url=None,
    redoc_url=None
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

command_limiter = RateLimiter(max_requests=20, window_seconds=10)


@app.get("/")
async def root():
    return {"name": "PC Companion", "status": "running", "dock": "/dock"}


@app.get("/health")
async def health():
    cfg = load_config()
    return {
        "ok": True,
        "name": "PC Companion",
        "local_ip": get_local_ip(),
        "port": cfg["port"]
    }


@app.get("/dock")
async def dock(request: Request):
    require_lan_request(request)
    require_token_request(request)
    return FileResponse(STATIC_DIR / "dock.html")


@app.get("/dashboard")
async def dashboard(request: Request):
    require_lan_request(request)
    require_token_request(request)
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/status")
async def api_status(request: Request):
    require_lan_request(request)
    require_token_request(request)

    cfg = load_config()
    return JSONResponse(get_system_snapshot(cache_ms=int(cfg.get("status_cache_ms", 750))))


@app.get("/api/apps")
async def api_apps(request: Request):
    require_lan_request(request)
    require_token_request(request)
    return {"apps": list_allowed_apps()}


@app.post("/api/launch/{app_name}")
async def api_launch(app_name: str, request: Request):
    require_lan_request(request)
    require_token_request(request)

    client_key = request.client.host if request.client else "unknown"
    if not command_limiter.allow(client_key):
        return JSONResponse(
            {"ok": False, "error": "Too many commands. Please slow down."},
            status_code=429
        )

    result = launch_app(app_name)
    return JSONResponse(result)


@app.websocket("/ws")
async def websocket_status(websocket: WebSocket):
    if not await require_lan_websocket(websocket):
        await websocket.close(code=1008)
        return

    if not await require_token_websocket(websocket):
        await websocket.close(code=1008)
        return

    await websocket.accept()

    cfg = load_config()
    interval = max(0.5, int(cfg.get("websocket_interval_ms", 1000)) / 1000)

    try:
        while True:
            snapshot = get_system_snapshot(cache_ms=int(cfg.get("status_cache_ms", 750)))
            await websocket.send_json(snapshot)
            await asyncio.sleep(interval)
    except WebSocketDisconnect:
        return