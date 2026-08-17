from datetime import date, datetime
from typing import Optional

from sqlalchemy import JSON, Date, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow


class Patient(Base, TimestampMixin):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    mrn: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    first_name: Mapped[str] = mapped_column(String(128), nullable=False)
    last_name: Mapped[str] = mapped_column(String(128), nullable=False)
    gender: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date(), nullable=True)
    blood_type: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    height_cm: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float(), nullable=True)
    allergies: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    conditions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    medications: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)

    ward: Mapped[str] = mapped_column(String(64), default="ICU-1", nullable=False)
    room: Mapped[str] = mapped_column(String(16), default="A-101", nullable=False)
    bed: Mapped[str] = mapped_column(String(16), default="01", nullable=False)

    status: Mapped[str] = mapped_column(String(32), default="stable", index=True, nullable=False)
    # stable | recovering | high_risk | critical | discharged
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    primary_doctor_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    nurse_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    photo_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    admitted_at: Mapped[datetime] = mapped_column(DateTime(), default=utcnow, nullable=False)
    discharged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(), nullable=True)

    devices: Mapped[list["EdgeDevice"]] = relationship(  # noqa: F821
        back_populates="patient", cascade="all, delete-orphan", lazy="selectin"
    )
    alerts: Mapped[list["Alert"]] = relationship(back_populates="patient", lazy="selectin")  # noqa: F821
    vitals: Mapped[list["VitalsReading"]] = relationship(  # noqa: F821
        back_populates="patient", lazy="dynamic"
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self) -> Optional[int]:
        if not self.date_of_birth:
            return None
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )
