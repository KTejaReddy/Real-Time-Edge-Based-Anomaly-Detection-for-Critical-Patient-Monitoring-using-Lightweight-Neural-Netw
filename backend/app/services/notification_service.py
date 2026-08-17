"""Notification service: persistence + real-time delivery over WebSockets."""
from typing import Optional

from sqlalchemy.orm import Session

from app.core.async_utils import safe_spawn
from app.events.bus import bus
from app.models.notification import Notification
from app.ws.manager import manager


class NotificationService:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        *,
        title: str,
        message: str,
        level: str = "info",
        category: str = "system",
        user_id: Optional[int] = None,  # None => broadcast to all subscribers
        action_url: Optional[str] = None,
    ) -> Notification:
        note = Notification(
            user_id=user_id,
            title=title,
            message=message,
            level=level,
            category=category,
            action_url=action_url,
        )
        self.db.add(note)
        self.db.flush()

        payload = {
            "id": note.id,
            "user_id": note.user_id,
            "title": note.title,
            "message": note.message,
            "level": note.level,
            "category": note.category,
            "action_url": note.action_url,
            "created_at": note.created_at.isoformat(),
        }
        safe_spawn(lambda: bus.publish("notification.created", payload))
        safe_spawn(lambda: self._deliver(payload))
        return note

    async def _deliver(self, payload: dict) -> None:
        try:
            if payload["user_id"]:
                await manager.send_to_user(payload["user_id"], "notification", payload)
            else:
                await manager.broadcast("notifications", "notification", payload)
        except Exception:  # noqa: BLE001
            pass

    def mark_read(self, ids: Optional[list[int]] = None, user_id: Optional[int] = None) -> int:
        from app.models.notification import Notification

        q = self.db.query(Notification)
        if ids:
            q = q.filter(Notification.id.in_(ids))
        elif user_id:
            q = q.filter(Notification.user_id == user_id)
        count = 0
        for n in q.all():
            n.read = True
            count += 1
        self.db.flush()
        return count


notify = lambda db: NotificationService(db)  # noqa: E731
