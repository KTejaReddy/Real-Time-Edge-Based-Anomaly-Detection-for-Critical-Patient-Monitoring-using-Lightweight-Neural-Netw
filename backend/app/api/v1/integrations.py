from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.schemas.common import Message, Page, paginate
from app.schemas.ops import IntegrationCreate, IntegrationLogOut, IntegrationOut, IntegrationTestOut, IntegrationUpdate
from app.services.audit_service import AuditService
from app.services.integration_service import IntegrationService

router = APIRouter(prefix="/integrations", tags=["integrations"])


def _get(db, integration_id: int):
    svc = IntegrationService(db)
    obj = svc.repo.get(integration_id)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Integration not found")
    return obj


@router.get("", response_model=Page[IntegrationOut])
def list_integrations(
    db: DbDep,
    _: User = Depends(require_permission("integrations.manage")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    provider: Optional[str] = None,
):
    svc = IntegrationService(db)
    filters = {"provider": provider} if provider else None
    from app.models.integration import Integration

    total = svc.repo.count(filters)
    items = svc.repo.list(offset=(page - 1) * page_size, limit=page_size, filters=filters,
                          order_by=Integration.created_at.desc())
    return paginate([IntegrationOut(**svc.to_out(i)) for i in items], total, page, page_size)


@router.post("", response_model=IntegrationOut, status_code=status.HTTP_201_CREATED)
def create_integration(payload: IntegrationCreate, db: DbDep, user: User = Depends(require_permission("integrations.manage"))):
    svc = IntegrationService(db)
    integration = svc.create(payload)
    AuditService(db).record(action="integration.create", resource_type="integration", actor=user,
                            resource_id=str(integration.id), details={"provider": integration.provider})
    db.commit()
    return IntegrationOut(**svc.to_out(integration))


@router.get("/{integration_id}", response_model=IntegrationOut)
def get_integration(integration_id: int, db: DbDep, _: User = Depends(require_permission("integrations.manage"))):
    svc = IntegrationService(db)
    return IntegrationOut(**svc.to_out(_get(db, integration_id)))


@router.patch("/{integration_id}", response_model=IntegrationOut)
def update_integration(
    integration_id: int, payload: IntegrationUpdate, db: DbDep, user: User = Depends(require_permission("integrations.manage"))
):
    svc = IntegrationService(db)
    integration = svc.update(_get(db, integration_id), payload)
    AuditService(db).record(action="integration.update", resource_type="integration", actor=user,
                            resource_id=str(integration_id))
    db.commit()
    return IntegrationOut(**svc.to_out(integration))


@router.delete("/{integration_id}", response_model=Message)
def delete_integration(integration_id: int, db: DbDep, user: User = Depends(require_permission("integrations.manage"))):
    svc = IntegrationService(db)
    svc.delete(_get(db, integration_id))
    AuditService(db).record(action="integration.delete", resource_type="integration", actor=user,
                            resource_id=str(integration_id))
    db.commit()
    return Message(message="Integration removed")


@router.post("/{integration_id}/test", response_model=IntegrationTestOut)
async def test_integration(integration_id: int, db: DbDep, user: User = Depends(require_permission("integrations.manage"))):
    svc = IntegrationService(db)
    result = await svc.test_connection(_get(db, integration_id))
    AuditService(db).record(action="integration.test", resource_type="integration", actor=user,
                            resource_id=str(integration_id), details={"success": result["success"]})
    db.commit()
    return IntegrationTestOut(**result)


@router.get("/{integration_id}/logs", response_model=Page[IntegrationLogOut])
def integration_logs(
    integration_id: int,
    db: DbDep,
    _: User = Depends(require_permission("integrations.manage")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    svc = IntegrationService(db)
    logs = svc.logs(integration_id, limit=page_size)
    return paginate([IntegrationLogOut.model_validate(l) for l in logs], len(logs), page, page_size)
