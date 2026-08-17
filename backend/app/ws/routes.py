"""WebSocket endpoint: channel subscription for real-time streams."""
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.deps import get_optional_user
from app.ws.manager import manager

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    user = None
    try:
        # token can be passed as ?token= or via the first message
        query_token = ws.query_params.get("token")
        user = None
        if query_token:
            from app.core.security import decode_token
            from app.db.session import SessionLocal
            from app.models.user import User

            try:
                payload = decode_token(query_token)
                with SessionLocal() as db:
                    user = db.get(User, int(payload.get("sub", 0)))
            except Exception:
                user = None

        # Channels: subscribe via query param ?channels=vitals,alerts
        channels = [c for c in (ws.query_params.get("channels") or "vitals,alerts,devices,inference,notifications,system").split(",") if c]
        await manager.connect(ws, channels=channels, user_id=user.id if user else None)

        first = True
        while True:
            raw = await ws.receive_text()
            if first and not query_token and not user:
                # allow token auth via first message: {"token": "..."}
                import json

                try:
                    data = json.loads(raw)
                    if isinstance(data, dict) and data.get("token"):
                        from app.core.security import decode_token
                        from app.db.session import SessionLocal
                        from app.models.user import User

                        payload = decode_token(data["token"])
                        with SessionLocal() as db:
                            user = db.get(User, int(payload.get("sub", 0)))
                        manager.disconnect(ws)
                        await manager.connect(ws, channels=channels, user_id=user.id if user else None)
                except Exception:
                    pass
            first = False
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(ws)
