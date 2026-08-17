from fastapi import APIRouter, Depends, Query

from app.core.deps import CurrentUser, DbDep
from app.models.notification import Notification
from app.schemas.common import Message, Page, paginate
from app.schemas.ops import MarkReadRequest, NotificationOut
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=Page[NotificationOut])
def list_notifications(
    db: DbDep,
    user: CurrentUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    unread_only: bool = Query(False),
):
    q = db.query(Notification)
    q = q.filter((Notification.user_id == user.id) | (Notification.user_id.is_(None)))
    if unread_only:
        q = q.filter(Notification.read.is_(False))
    total = q.count()
    items = q.order_by(Notification.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return paginate([NotificationOut.model_validate(n) for n in items], total, page, page_size)


@router.post("/read", response_model=Message)
def mark_read(payload: MarkReadRequest, db: DbDep, user: CurrentUser):
    NotificationService(db).mark_read(payload.ids, user_id=user.id)
    db.commit()
    return Message(message="Notifications marked as read")


@router.post("/read-all", response_model=Message)
def read_all(db: DbDep, user: CurrentUser):
    NotificationService(db).mark_read(user_id=user.id)
    db.commit()
    return Message(message="All notifications marked as read")
