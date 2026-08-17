from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utcnow


class VitalsReading(Base):
    __tablename__ = "vitals_readings"
    __table_args__ = (Index("ix_vitals_patient_time", "patient_id", "measured_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True, nullable=False)
    device_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    hr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)          # bpm
    spo2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)        # %
    temperature: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # C
    respiration: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # breaths/min
    systolic: Mapped[Optional[float]] = mapped_column(Float, nullable=True)    # mmHg
    diastolic: Mapped[Optional[float]] = mapped_column(Float, nullable=True)   # mmHg
    stress_index: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # 0-100
    ecg_hrv: Mapped[Optional[float]] = mapped_column(Float, nullable=True)     # ms

    risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    anomaly: Mapped[bool] = mapped_column(default=False, nullable=False)

    measured_at: Mapped[datetime] = mapped_column(DateTime(), default=utcnow, index=True, nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(), default=utcnow, nullable=False)

    patient: Mapped["Patient"] = relationship(back_populates="vitals")  # noqa: F821
