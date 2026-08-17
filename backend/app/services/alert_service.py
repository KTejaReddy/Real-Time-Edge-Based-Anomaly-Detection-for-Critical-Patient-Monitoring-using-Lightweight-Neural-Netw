"""Alert lifecycle: creation, acknowledgement, escalation, assignment, resolution."""
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.core.async_utils import safe_spawn
from app.events.bus import bus
from app.models.alert import Alert
from app.models.user import User
from app.repositories.domain import AlertRepository
from app.services.notification_service import NotificationService
from app.ws.manager import manager

SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


class AlertService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AlertRepository(db)

    def create_alert(
        self,
        *,
        patient_id: int,
        alert_type: str,
        severity: str,
        message: str,
        device_id: Optional[str] = None,
        recommended_action: Optional[str] = None,
        confidence: float = 0.9,
        risk_score: float = 0.5,
        source: str = "edge",
        actor: Optional[User] = None,
        vitals_snapshot: Optional[dict] = None,
    ) -> Alert:
        alert = self.repo.create(
            patient_id=patient_id,
            device_id=device_id,
            alert_type=alert_type,
            severity=severity,
            message=message,
            recommended_action=recommended_action,
            confidence=confidence,
            risk_score=risk_score,
            source=source,
            vitals_snapshot=vitals_snapshot,
        )
        self.repo.add_event(alert, "created", actor)
        self.db.commit()

        payload = self._serialize(alert)
        safe_spawn(lambda: bus.publish("alert.created", payload))
        safe_spawn(lambda: manager.broadcast("alerts", "alert_created", payload))

        nsvc = NotificationService(self.db)
        level = "critical" if severity == "critical" else "warning" if severity in ("high", "medium") else "info"
        nsvc.create(
            title=f"{severity.upper()} alert: {alert_type.replace('_', ' ').title()}",
            message=message,
            level=level,
            category="alert",
            action_url=f"/alerts/{alert.id}",
        )
        return alert

    def acknowledge(self, alert: Alert, actor: User, note: Optional[str] = None) -> Alert:
        alert.status = "acknowledged"
        alert.acknowledged_by_id = actor.id
        alert.acknowledged_at = datetime.utcnow()
        self.repo.add_event(alert, "acknowledged", actor, note)
        self.db.commit()
        self._notify_update(alert)
        return alert

    def escalate(self, alert: Alert, actor: User, note: Optional[str] = None) -> Alert:
        alert.status = "escalated"
        alert.escalation_level += 1
        alert.escalated_at = datetime.utcnow()
        self.repo.add_event(alert, "escalated", actor, note)
        self.db.commit()
        self._notify_update(alert)
        return alert

    def assign(self, alert: Alert, assignee_id: int, actor: User, note: Optional[str] = None) -> Alert:
        alert.assigned_to_id = assignee_id
        if alert.status == "open":
            alert.status = "acknowledged"
        self.repo.add_event(alert, "assigned", actor, note or f"assigned to user #{assignee_id}")
        self.db.commit()
        self._notify_update(alert)
        return alert

    def resolve(self, alert: Alert, actor: User, note: Optional[str] = None) -> Alert:
        alert.status = "resolved"
        alert.resolved_by_id = actor.id
        alert.resolved_at = datetime.utcnow()
        alert.resolution_note = note
        self.repo.add_event(alert, "resolved", actor, note)
        self.db.commit()
        self._notify_update(alert)
        return alert

    def comment(self, alert: Alert, actor: User, note: str) -> Alert:
        self.repo.add_event(alert, "comment", actor, note)
        self.db.commit()
        return alert

    def _notify_update(self, alert: Alert) -> None:
        payload = self._serialize(alert)
        safe_spawn(lambda: bus.publish("alert.updated", payload))
        safe_spawn(lambda: manager.broadcast("alerts", "alert_updated", payload))

    @staticmethod
    def _serialize(alert: Alert) -> dict:
        return {
            "id": alert.id,
            "patient_id": alert.patient_id,
            "device_id": alert.device_id,
            "alert_type": alert.alert_type,
            "severity": alert.severity,
            "status": alert.status,
            "source": alert.source,
            "message": alert.message,
            "recommended_action": alert.recommended_action,
            "confidence": alert.confidence,
            "risk_score": alert.risk_score,
            "escalation_level": alert.escalation_level,
            "assigned_to_id": alert.assigned_to_id,
            "created_at": alert.created_at.isoformat(),
        }


alert_svc = lambda db: AlertService(db)  # noqa: E731
