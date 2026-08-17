"""Audit logging service - every state change is recorded."""
from typing import Any, Optional

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.user import User
from app.repositories.domain import AuditLogRepository


class AuditService:
    def __init__(self, db: Session):
        self.db = db

    def record(
        self,
        *,
        action: str,
        resource_type: str,
        actor: Optional[User] = None,
        resource_id: Optional[str] = None,
        details: Optional[dict] = None,
        request: Optional[Request] = None,
        outcome: str = "success",
        actor_name: Optional[str] = None,
        actor_role: Optional[str] = None,
    ) -> AuditLog:
        entry = AuditLog(
            actor_id=actor.id if actor else None,
            actor_name=actor.full_name if actor else actor_name,
            actor_role=actor.role if actor else actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            details=details,
            ip_address=request.client.host if request and request.client else None,
            user_agent=request.headers.get("user-agent") if request else None,
            outcome=outcome,
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def list(self, *, filters: Optional[dict] = None, offset: int = 0, limit: int = 100) -> list[AuditLog]:
        return AuditLogRepository(self.db).list(offset=offset, limit=limit, filters=filters,
                                                order_by=AuditLog.created_at.desc())


audit = lambda db: AuditService(db)  # noqa: E731
