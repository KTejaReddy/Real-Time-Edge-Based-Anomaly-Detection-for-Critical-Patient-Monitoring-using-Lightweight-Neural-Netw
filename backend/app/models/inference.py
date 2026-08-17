from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow


class InferenceLog(Base):
    __tablename__ = "inference_logs"
    __table_args__ = (Index("ix_inference_patient_time", "patient_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    patient_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    device_id: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)
    model_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    model_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)

    input_signature: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # vitals window hash/shape
    anomaly_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    anomaly_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    decision: Mapped[str] = mapped_column(String(16), default="normal", nullable=False)  # normal | warning | critical

    latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cpu_usage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    power_mw: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    memory_kb: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    edge_executed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(), default=utcnow, index=True, nullable=False)
