from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow


class Alert(Base, TimestampMixin):
    __tablename__ = "alerts"
    __table_args__ = (Index("ix_alerts_status_severity", "status", "severity"), Index("ix_alerts_patient_time", "patient_id", "created_at"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True, nullable=False)
    device_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    alert_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    # bradycardia | tachycardia | hypoxia | hyperthermia | hypothermia |
    # arrhythmia | irregular_ecg | device_failure | sensor_failure |
    # low_battery | disconnection | respiratory_failure | cardiac_arrest
    severity: Mapped[str] = mapped_column(String(16), default="medium", index=True, nullable=False)
    # critical | high | medium | low
    status: Mapped[str] = mapped_column(String(24), default="open", index=True, nullable=False)
    # open | acknowledged | escalated | resolving | resolved
    source: Mapped[str] = mapped_column(String(16), default="edge", nullable=False)  # edge | cloud | system

    message: Mapped[str] = mapped_column(String(512), nullable=False)
    recommended_action: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    vitals_snapshot: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    assigned_to_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    acknowledged_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(), nullable=True)
    escalated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(), nullable=True)
    resolved_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(), nullable=True)
    resolution_note: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    escalation_level: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    patient: Mapped["Patient"] = relationship(back_populates="alerts")  # noqa: F821
    events: Mapped[list["AlertEvent"]] = relationship(
        back_populates="alert", cascade="all, delete-orphan", lazy="selectin", order_by="AlertEvent.created_at"
    )


class AlertEvent(Base):
    __tablename__ = "alert_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id"), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    # created | acknowledged | escalated | assigned | resolved | comment | notified
    actor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    actor_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    note: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(), default=utcnow, index=True, nullable=False)

    alert: Mapped["Alert"] = relationship(back_populates="events")
