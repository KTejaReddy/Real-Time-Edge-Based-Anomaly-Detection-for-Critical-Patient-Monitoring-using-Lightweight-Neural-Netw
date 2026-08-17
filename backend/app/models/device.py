from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow


class EdgeDevice(Base, TimestampMixin):
    __tablename__ = "edge_devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    device_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    device_type: Mapped[str] = mapped_column(String(64), default="wearable_band", nullable=False)
    # wearable_band | bedside_monitor | pulse_oximeter | ecg_patch | infusion_pump | gateway
    hardware_model: Mapped[str] = mapped_column(String(64), default="EdgeBand-2000", nullable=False)
    firmware_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    mac_address: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    location: Mapped[str] = mapped_column(String(128), default="ICU-1", nullable=False)

    battery_percent: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    signal_strength: Mapped[int] = mapped_column(Integer, default=-45, nullable=False)  # dBm
    cpu_usage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    memory_usage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    temperature: Mapped[float] = mapped_column(Float, default=36.5, nullable=False)
    power_mw: Mapped[float] = mapped_column(Float, default=120.0, nullable=False)

    edge_status: Mapped[str] = mapped_column(String(24), default="online", index=True, nullable=False)
    # online | offline | low_battery | error | provisioning
    is_connected: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(), default=utcnow, nullable=False)
    mqtt_topic: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)

    assigned_model_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    patient_id: Mapped[Optional[int]] = mapped_column(ForeignKey("patients.id"), index=True, nullable=True)

    patient: Mapped[Optional["Patient"]] = relationship(back_populates="devices")  # noqa: F821

    @property
    def battery_status(self) -> str:
        if self.battery_percent <= 15:
            return "critical"
        if self.battery_percent <= 35:
            return "warning"
        return "good"
