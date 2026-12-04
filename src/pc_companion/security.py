from __future__ import annotations

from fastapi import HTTPException, Request, WebSocket
from starlette import status

from .config import load_config
from .network_utils import is_private_lan_ip


def _client_ip_from_request(request: Request) -> str:
    if request.client:
        return request.client.host
    return "unknown"


def _client_ip_from_websocket(websocket: WebSocket) -> str:
    if websocket.client:
        return websocket.client.host
    return "unknown"


def require_lan_request(request: Request) -> None:
    cfg = load_config()
    if not cfg.get("lan_only", True):
        return

    ip = _client_ip_from_request(request)
    if not is_private_lan_ip(ip):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only local network devices are allowed."
        )


def require_token_request(request: Request) -> None:
    cfg = load_config()
    expected = cfg.get("access_token")
    given = request.query_params.get("token") or request.headers.get("x-pc-companion-token")

    if not expected or given != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing access token."
        )


async def require_lan_websocket(websocket: WebSocket) -> bool:
    cfg = load_config()
    if not cfg.get("lan_only", True):
        return True

    ip = _client_ip_from_websocket(websocket)
    return is_private_lan_ip(ip)


async def require_token_websocket(websocket: WebSocket) -> bool:
    cfg = load_config()
    expected = cfg.get("access_token")
    given = websocket.query_params.get("token")
    return bool(expected and given == expected)