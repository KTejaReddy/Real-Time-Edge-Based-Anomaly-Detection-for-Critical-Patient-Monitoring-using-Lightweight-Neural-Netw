from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.models.audit import AuditLog
from app.schemas.common import Page, paginate
from app.schemas.ops import AuditLogOut
from app.services.audit_service import AuditService

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=Page[AuditLogOut])
def list_audit(
    db: DbDep,
    _: User = Depends(require_permission("audit.view")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    actor_id: Optional[int] = None,
):
    filters = {k: v for k, v in {"action": action, "resource_type": resource_type, "actor_id": actor_id}.items() if v}
    total = db.query(AuditLog).filter_by(**filters).count() if filters else db.query(AuditLog).count()
    logs = AuditService(db).list(filters=filters, offset=(page - 1) * page_size, limit=page_size)
    return paginate([AuditLogOut.model_validate(l) for l in logs], total, page, page_size)


@router.get("/summary", response_model=list[dict])
def audit_summary(db: DbDep, _: User = Depends(require_permission("audit.view")), limit: int = Query(1000)):
    """Aggregate action counts for the audit analytics panel."""
    rows = db.query(AuditLog.action, AuditLog.created_at).order_by(AuditLog.created_at.desc()).limit(limit).all()
    counts: dict[str, int] = {}
    for action, _ in rows:
        counts[action] = counts.get(action, 0) + 1
    return [{"action": k, "count": v} for k, v in sorted(counts.items(), key=lambda x: -x[1])]
