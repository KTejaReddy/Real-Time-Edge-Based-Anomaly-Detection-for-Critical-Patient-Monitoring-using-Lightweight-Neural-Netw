"""Domain repositories: patient, device, alert, model, inference, vitals."""
from datetime import datetime
from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.alert import Alert, AlertEvent
from app.models.audit import AuditLog
from app.models.device import EdgeDevice
from app.models.inference import InferenceLog
from app.models.integration import Integration
from app.models.model import EdgeModel
from app.models.patient import Patient
from app.models.user import User
from app.models.vitals import VitalsReading
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User


class PatientRepository(BaseRepository[Patient]):
    model = Patient

    def search(self, query: str, limit: int = 20) -> Sequence[Patient]:
        q = f"%{query}%"
        stmt = (
            select(Patient)
            .where(Patient.first_name.ilike(q) | Patient.last_name.ilike(q) | Patient.mrn.ilike(q))
            .order_by(Patient.status.asc(), Patient.last_name.asc())
            .limit(limit)
        )
        return self.db.execute(stmt).scalars().all()

    def latest_vitals(self, patient_id: int) -> Optional[VitalsReading]:
        stmt = (
            select(VitalsReading)
            .where(VitalsReading.patient_id == patient_id)
            .order_by(VitalsReading.measured_at.desc())
            .limit(1)
        )
        return self.db.execute(stmt).scalars().first()


class DeviceRepository(BaseRepository[EdgeDevice]):
    model = EdgeDevice

    def list_online(self) -> Sequence[EdgeDevice]:
        stmt = select(EdgeDevice).where(EdgeDevice.is_connected.is_(True))
        return self.db.execute(stmt).scalars().all()


class AlertRepository(BaseRepository[Alert]):
    model = Alert

    def add_event(self, alert: Alert, action: str, actor: Optional[User], note: Optional[str] = None) -> AlertEvent:
        event = AlertEvent(
            alert_id=alert.id,
            action=action,
            actor_id=actor.id if actor else None,
            actor_name=actor.full_name if actor else "system",
            note=note,
        )
        self.db.add(event)
        self.db.flush()
        return event

    def open_alerts(self) -> Sequence[Alert]:
        stmt = (
            select(Alert)
            .where(Alert.status.in_(["open", "acknowledged", "escalated"]))
            .order_by(Alert.severity.asc(), Alert.created_at.desc())
        )
        return self.db.execute(stmt).scalars().all()


class ModelRepository(BaseRepository[EdgeModel]):
    model = EdgeModel


class IntegrationRepository(BaseRepository[Integration]):
    model = Integration


class AuditLogRepository(BaseRepository[AuditLog]):
    model = AuditLog


class InferenceRepository(BaseRepository[InferenceLog]):
    model = InferenceLog

    def recent(self, limit: int = 200) -> Sequence[InferenceLog]:
        stmt = select(InferenceLog).order_by(InferenceLog.created_at.desc()).limit(limit)
        return self.db.execute(stmt).scalars().all()

    def stats(self) -> dict:
        total = self.db.execute(select(func.count()).select_from(InferenceLog)).scalar_one()
        anomalies = self.db.execute(
            select(func.count()).select_from(InferenceLog).where(InferenceLog.anomaly_detected.is_(True))
        ).scalar_one()
        avg_latency = self.db.execute(
            select(func.avg(InferenceLog.latency_ms)).select_from(InferenceLog)
        ).scalar_one() or 0.0
        edge_only = self.db.execute(
            select(func.count()).select_from(InferenceLog).where(InferenceLog.edge_executed.is_(True))
        ).scalar_one()
        return {
            "total": total,
            "anomalies": anomalies,
            "anomaly_rate": round(anomalies / total, 4) if total else 0.0,
            "avg_latency_ms": round(avg_latency, 2),
            "edge_executed": edge_only,
            "cloud_requests_saved": total - edge_only,
        }


class VitalsRepository(BaseRepository[VitalsReading]):
    model = VitalsReading

    def recent_vitals(self, patient_id: int, window_s: int = 600, limit: int = 500) -> Sequence[VitalsReading]:
        from datetime import timedelta

        cutoff = datetime.utcnow().replace(tzinfo=None) - timedelta(seconds=window_s)
        stmt = (
            select(VitalsReading)
            .where(VitalsReading.patient_id == patient_id, VitalsReading.measured_at >= cutoff)
            .order_by(VitalsReading.measured_at.asc())
            .limit(limit)
        )
        return self.db.execute(stmt).scalars().all()
