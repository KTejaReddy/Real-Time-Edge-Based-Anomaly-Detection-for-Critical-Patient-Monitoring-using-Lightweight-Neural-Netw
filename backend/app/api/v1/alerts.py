from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.repositories.domain import AlertRepository
from app.schemas.clinical import AlertAction, AlertCreate, AlertOut, AlertUpdate
from app.schemas.common import Message, Page, paginate
from app.services.alert_service import AlertService
from app.services.audit_service import AuditService

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=Page[AlertOut])
def list_alerts(
    db: DbDep,
    user: User = Depends(require_permission("alerts.view")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    severity: Optional[str] = None,
    status_: Optional[str] = Query(None, alias="status"),
    alert_type: Optional[str] = None,
    patient_id: Optional[int] = None,
):
    repo = AlertRepository(db)
    filters = {k: v for k, v in {
        "severity": severity, "status": status_, "alert_type": alert_type, "patient_id": patient_id
    }.items() if v}
    total = repo.count(filters)
    alerts = repo.list(offset=(page - 1) * page_size, limit=page_size, filters=filters,
                       order_by=AlertRepository.model.created_at.desc())
    return paginate([AlertOut.model_validate(a) for a in alerts], total, page, page_size)


@router.post("", response_model=AlertOut, status_code=status.HTTP_201_CREATED)
def create_alert(payload: AlertCreate, db: DbDep, user: User = Depends(require_permission("alerts.manage"))):
    alert = AlertService(db).create_alert(
        patient_id=payload.patient_id,
        device_id=payload.device_id,
        alert_type=payload.alert_type,
        severity=payload.severity,
        message=payload.message,
        recommended_action=payload.recommended_action,
        confidence=payload.confidence,
        risk_score=payload.risk_score,
        source=payload.source,
        actor=user,
    )
    AuditService(db).record(action="alert.create", resource_type="alert", actor=user,
                            resource_id=str(alert.id), details={"type": alert.alert_type})
    db.commit()
    return AlertOut.model_validate(alert)


@router.get("/{alert_id}", response_model=AlertOut)
def get_alert(alert_id: int, db: DbDep, user: User = Depends(require_permission("alerts.view"))):
    alert = AlertRepository(db).get(alert_id)
    if not alert:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    return AlertOut.model_validate(alert)


@router.patch("/{alert_id}", response_model=AlertOut)
def update_alert(
    alert_id: int, payload: AlertUpdate, db: DbDep, user: User = Depends(require_permission("alerts.manage"))
):
    repo = AlertRepository(db)
    alert = repo.get(alert_id)
    if not alert:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    svc = AlertService(db)
    if payload.status == "acknowledged":
        svc.acknowledge(alert, user)
    elif payload.status == "escalated":
        svc.escalate(alert, user)
    elif payload.status == "resolved":
        svc.resolve(alert, user, payload.resolution_note)
    else:
        repo.update(alert, **payload.model_dump(exclude_unset=True, exclude={"status"}))
        db.commit()
    AuditService(db).record(action="alert.update", resource_type="alert", actor=user,
                            resource_id=str(alert_id), details=payload.model_dump(exclude_none=True))
    db.commit()
    return AlertOut.model_validate(alert)


@router.post("/{alert_id}/action", response_model=AlertOut)
def alert_action(
    alert_id: int, payload: AlertAction, db: DbDep, user: User = Depends(require_permission("alerts.manage"))
):
    repo = AlertRepository(db)
    alert = repo.get(alert_id)
    if not alert:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    svc = AlertService(db)
    action = payload.action
    if action == "acknowledge":
        svc.acknowledge(alert, user, payload.note)
    elif action == "escalate":
        svc.escalate(alert, user, payload.note)
    elif action == "assign":
        if payload.assigned_to_id is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "assigned_to_id required")
        svc.assign(alert, payload.assigned_to_id, user, payload.note)
    elif action == "resolve":
        svc.resolve(alert, user, payload.note)
    elif action == "comment":
        if not payload.note:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "note required for comment")
        svc.comment(alert, user, payload.note)
    else:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown action {action}")
    AuditService(db).record(action=f"alert.{action}", resource_type="alert", actor=user,
                            resource_id=str(alert_id), details={"note": payload.note})
    db.commit()
    return AlertOut.model_validate(alert)


@router.get("/{alert_id}/events", response_model=list)
def alert_events(alert_id: int, db: DbDep, user: User = Depends(require_permission("alerts.view"))):
    from app.schemas.clinical import AlertEventOut

    alert = AlertRepository(db).get(alert_id)
    if not alert:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    return [AlertEventOut.model_validate(e) for e in alert.events]


@router.delete("/{alert_id}", response_model=Message)
def delete_alert(alert_id: int, db: DbDep, user: User = Depends(require_permission("alerts.manage"))):
    repo = AlertRepository(db)
    alert = repo.get(alert_id)
    if not alert:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    repo.delete(alert)
    db.commit()
    return Message(message="Alert deleted")
