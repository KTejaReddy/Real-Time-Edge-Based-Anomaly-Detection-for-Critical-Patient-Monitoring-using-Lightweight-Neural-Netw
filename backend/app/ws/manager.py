"""WebSocket connection manager: channel-based broadcast + user scoping."""
import asyncio
import json
import logging
from typing import Any, Optional

from fastapi import WebSocket

logger = logging.getLogger("edgecare.ws")

CHANNELS = {
    "vitals",       # real-time patient vitals (all monitoring views)
    "alerts",       # alert lifecycle events
    "devices",      # device/edge telemetry
    "inference",    # ML inference results
    "notifications",  # user notifications
    "system",       # system-level events (simulations, deployments)
}


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = {ch: set() for ch in CHANNELS}
        self._users: dict[int, set[WebSocket]] = {}

    async def connect(self, ws: WebSocket, channels: Optional[list[str]] = None, user_id: Optional[int] = None) -> None:
        await ws.accept()
        for ch in channels or ["system"]:
            if ch in self._connections:
                self._connections[ch].add(ws)
        if user_id is not None:
            self._users.setdefault(user_id, set()).add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        for ch in self._connections:
            self._connections[ch].discard(ws)
        for uid in self._users:
            self._users[uid].discard(ws)

    async def broadcast(self, channel: str, event: str, data: Any, exclude: Optional[WebSocket] = None) -> None:
        if channel not in self._connections:
            return
        payload = json.dumps({"event": event, "data": data}, default=str)
        dead: list[WebSocket] = []
        for ws in list(self._connections[channel]):
            if ws is exclude:
                continue
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def send_to_user(self, user_id: int, event: str, data: Any) -> None:
        payload = json.dumps({"event": event, "data": data}, default=str)
        for ws in list(self._users.get(user_id, set())):
            try:
                await ws.send_text(payload)
            except Exception:
                self.disconnect(ws)


manager = ConnectionManager()
